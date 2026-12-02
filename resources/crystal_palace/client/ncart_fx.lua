-- Crystal Palace (client): NCART's platforms and cars come alive (r31) -- the platform screen doors' leaves, the station
-- boards' countdown, the screens in the rider's car, the game's own NCART sounds; and the trains' doors on the server's word.
--
--   * The doors (crystal_palace:ncart:doors): the server sends every change of every station's doors (its train, open /
--     closing / closed, its time of the change, the moment the train leaves); this game asks for them all when it starts
--     (crystal_palace:ncart:doors?). Until the server's word on a station has come, this game reckons it from the
--     timetable on the server's clock (client/clock.lua). Each change heard is set against this game's own clock: how
--     late it came (the clock's error plus the way over) is summed up in the log every 10 minutes, and a change more than
--     a second off is logged at once (once a minute).
--   * The leaves: the platform screen doors' two glass leaves in each doorway (the world package has the screen and its
--     collision: build31_ncart_psd.py) at the station the player (or the rider's car) is at: they slide open LEAF_S after
--     the train's doors open (NC.doorTimes: a second after it stops) and shut over LEAF_S when they start to close
--     (doorsClose before it leaves) -- timed from the moment the server says the train leaves, on the server's clock, so
--     every game moves them together.
--   * The boards: the station's two boards (r34: the game's own NCART timetable devices again in the world package) get a
--     panel each with this game's own page on it (Open77.screens + the NativeUI document ui/ncart_board.rml): the line, the
--     next train's countdown, its doors, the one after, the clock. The car: while riding, the car's interior's screens show
--     the next stop and the time to it (ui/ncart_car.rml). r34: each screen is watched until it draws (else the web page
--     web/ncart_screen.html instead; else the panels go and the station's own boards show -- never a black board).
--   * The sounds: the game's own NCART sounds -- Wwise events read from the installed game's 2.x metro files (the metro
--     quest phases and scenes, the audio metadata; WolvenKit CLI on the owner's PC, 2026-12-01): the city trains' running
--     sound (v_metro_default_traffic_01_start / _stop) on every train near the player, played on a small prop moving with
--     the train (Open77.props.project + Open77.vfx.resolveTarget: the only way a resource has an entity of its own for
--     Open77.sfx.play); the doors (dev_elevator_01_doors_open / _close) on the standing train; the ride inside (the
--     metro's own v_metro_ue_int_enter, _speed_up, _slow_down, _exit, on the rider); the stop list (ui_metro_open,
--     _browse, _select_destination_and_close, _close). A wrong name is silent in the game -- the log says what was played.
--
-- Logged as "[crystal_palace] ncart fx: ..." in the game's Open77 log; /cp_ncart_fx prints the state.
local VERSION = "0.31.0"
local NC = CrystalPalace and CrystalPalace.ncart
local CLK = CrystalPalace and CrystalPalace.clock
local CFG = (CrystalPalace and CrystalPalace.config and CrystalPalace.config.ncart) or {}
local PR = type(Open77) == "table" and Open77.props or nil
local SC = type(Open77) == "table" and Open77.screens or nil
local SFX = type(Open77) == "table" and Open77.sfx or nil
local VFX = type(Open77) == "table" and Open77.vfx or nil

local LEAF_R, LEAF_DZ = 75.0, 8.0          -- the leaves and the boards of the nearest station this close (and up or down)
local LEAF_S = 1.2                         -- a leaf's slide, open or shut (s)
local GLASS = "base\\environment\\architecture\\common\\int\\int_mlt_jp_arasaka_a\\int_mlt_jp_arasaka_a_glass_wall_a_h600_l600.mesh"
local BOARD_SCREEN = "base\\environment\\decoration\\electronics\\devices\\monitor_device\\monitor_device_c_screen_a.mesh"
local BOARD_W, BOARD_H = 1280, 536         -- the board's page (the panel is 1.396 x 0.585 m)
local BOARD_R = 45.0                       -- a station's boards drawn while one of them is this close (height counts double)
local CAR_W, CAR_H = 1280, 400
local SND_R = 200.0                        -- a train's running sound while its middle is this close
local EMIT_MODEL = "base\\environment\\architecture\\common\\int\\int_mlt_jp_arasaka_a\\int_mlt_jp_arasaka_a_floor_a_l600.mesh"
local EMIT_BASE = 7731000000               -- the emitters' ids (decimal strings, far above any server prop's)
local EMIT_MS = 100                        -- the emitters follow their trains this often
local EV = {                               -- the game's own NCART sounds (see the header); shared/config.lua may rename any
    run = "v_metro_default_traffic_01_start", runStop = "v_metro_default_traffic_01_stop",
    doorOpen = "dev_elevator_01_doors_open", doorClose = "dev_elevator_01_doors_close",
    enter = "v_metro_ue_int_enter", exit = "v_metro_ue_int_exit", speedUp = "v_metro_ue_int_speed_up",
    slowDown = "v_metro_ue_int_slow_down",
    uiOpen = "ui_metro_open", uiBrowse = "ui_metro_browse", uiSelect = "ui_metro_select_destination_and_close",
    uiClose = "ui_metro_close",
}
for k, v in pairs(type(CFG.soundEvents) == "table" and CFG.soundEvents or {}) do if type(v) == "string" then EV[k] = v end end

local FX = { doors = {}, stats = { heard = 0, all = 0, late = { n = 0, sum = 0, min = math.huge, max = -math.huge },
             off = 0, leaves = 0, leafMoves = 0, boards = 0, sounds = 0, soundFails = 0, emitters = 0, resolved = 0,
             screens = 0 }, station = nil, leaves = {}, boardProps = {}, emit = {}, ride = nil }
CrystalPalace.ncartFx = FX
local soundsOn = CFG.sounds ~= false
local screensOn = CFG.screens ~= false

local function log(fmt, ...)
    local ok, line = pcall(string.format, fmt, ...)
    print("[crystal_palace] ncart fx: " .. (ok and line or tostring(fmt)))
end
local function nowMs() return math.floor(tonumber(GetGameTimer()) or 0) end
local note = {}
local function once(key, fmt, ...)
    local t = nowMs()
    if note[key] == nil or t - note[key] >= 60000 then note[key] = t log(fmt, ...) end
end
local function clockT()
    if CLK and NC then
        local t, server = CLK.nowOrLocal()
        return t - NC.EPOCH, server
    end
    return nowMs() / 1000, false
end

-- ------------------------------------------------------------------ the doors, on the server's word
--- what this game reckons from the timetable: k, "open" / "closing" / nil, the moment it leaves
local function reckon(sid, T)
    local k, left, open = NC.dwellingAt(sid, T)
    if not k then return nil, nil, nil end
    return k, open and "open" or "closing", T + left
end

--- the moment of a change: an opening at the train's stop, a closing doorsClose before it leaves, a closing-to-closed as
--- it leaves
local function changeAt(m)
    if m.state == "open" and m.leave then
        local dw = tonumber(m.dwell) or (m.line and m.k and NC.dwellOf(m.line, tonumber(m.k))) or NC.dwell   -- r32: B's own
        return m.leave - dw
    end
    if m.state == "closing" and m.leave then return m.leave - NC.doorsClose end
    if m.state == "closed" and m.lastLeave then return m.lastLeave end
    return nil
end

local function heard(m, snapshot)
    if type(m) ~= "table" or type(m.st) ~= "string" or not NC.stations[m.st] then return end
    local T = clockT()
    local d = { k = tonumber(m.k), state = m.state == "closed" and nil or m.state, leave = tonumber(m.leave),
                lastLeave = tonumber(m.lastLeave), sT = tonumber(m.T), seq = tonumber(m.seq), at = T }
    local prev = FX.doors[m.st]
    if prev and prev.leave and not d.leave then d.lastLeave = d.lastLeave or prev.leave end
    FX.doors[m.st] = d
    if snapshot then return end
    FX.stats.heard = FX.stats.heard + 1
    local at = changeAt(m)
    if at and CLK and CLK.synced and CLK.synced() then           -- set against this game's clock only once it is the server's
        local late = T - at
        local L = FX.stats.late
        L.n, L.sum = L.n + 1, L.sum + late
        if late < L.min then L.min = late end
        if late > L.max then L.max = late end
        if math.abs(late) > 1.0 then
            FX.stats.off = FX.stats.off + 1
            once("late", "doors: the server's change at %s (train %s %s) came %.2f s %s this game's clock reckons it (%s): the "
                .. "clock may be off", m.st, tostring(m.k), tostring(m.state), math.abs(late), late > 0 and "after" or "before",
                CLK and CLK.describe and CLK.describe() or "no clock")
        end
    end
    if FX.onDoors then pcall(FX.onDoors, m) end
end

RegisterNetEvent("crystal_palace:ncart:doors", function(m) heard(m, false) end)
RegisterNetEvent("crystal_palace:ncart:doorsAll", function(msg)
    if type(msg) ~= "table" or type(msg.doors) ~= "table" then return end
    FX.stats.all = FX.stats.all + 1
    for _, m in ipairs(msg.doors) do heard(m, true) end
    log("doors: every station's doors from the server (%d)", #msg.doors)
end)

--- the doors of the train standing at a station now: k, "open" / "closing" / nil, the moment it leaves, and whose word
--- ("server" / "clock")
function FX.doorsAt(sid, T)
    local d = FX.doors[sid]
    if d then                                                -- the server has spoken about this station: its word only
        if d.state and d.leave and T <= d.leave + 0.5 then
            local state = d.state
            if state == "open" and T >= d.leave - NC.doorsClose then state = "closing" end   -- its next word is on the way
            return d.k, state, d.leave, "server"
        end
        return nil, nil, (d.state and d.leave) or d.lastLeave, "server"
    end
    local k, st, L = reckon(sid, T)                          -- not yet: the timetable on the clock
    return k, st, L, "clock"
end

--- how far open a station's doors are now (0 shut .. 1 open), from the moment its train leaves. r32: only for the near
--- track's train (A, along the platform): the far track's (B) stands across it -- the platform screen doors stay shut
local function ease(x) x = math.max(0.0, math.min(1.0, x)) return x * x * (3.0 - 2.0 * x) end
local function openness(sid, T)
    local k, st, L = FX.doorsAt(sid, T)
    if not L then return 0.0 end
    local line = NC.stations[sid].line
    if k and NC.lines[line].double and k ~= 1 then return 0.0 end
    local _, opens, closes = NC.doorTimes(L, k and NC.dwellOf(line, k) or nil)
    if T < opens or T >= closes + LEAF_S then return 0.0 end
    if T < opens + LEAF_S then return ease((T - opens) / LEAF_S) end
    if T < closes then return 1.0 end
    return 1.0 - ease((T - closes) / LEAF_S)
end
FX.openness = openness

-- ------------------------------------------------------------------ the station frame
local function frameOf(sid)
    local st = NC.stations[sid]
    return st and st.def and st.def.frame, st and st.def and st.def.psd
end
local function stXY(f, s, t)
    return f.o[1] + f.u[1] * s + f.n[1] * t, f.o[2] + f.u[2] * s + f.n[2] * t
end

--- the station whose platform is nearest (px, py, pz), within LEAF_R
local function stationNear(px, py, pz)
    local best, bd = nil, math.huge
    for sid, st in pairs(NC.stations) do
        local f, ps = frameOf(sid)
        if f and ps then
            local dx, dy = px - f.o[1], py - f.o[2]
            local s = dx * f.u[1] + dy * f.u[2]
            local t = dx * f.n[1] + dy * f.n[2]
            local ds = math.max(0.0, math.abs(s) - 36.0)
            local d = math.sqrt(ds * ds + t * t)
            if d <= LEAF_R and math.abs(pz - ps.z) <= LEAF_DZ and d < bd then best, bd = sid, d end
        end
    end
    return best, bd
end

--- the station with a board nearest (px, py, pz), within BOARD_R (its platform's two, a penthouse hall's one)
local function boardStationNear(px, py, pz)
    local best, bd = nil, math.huge
    for sid, st in pairs(NC.stations) do
        for _, b in ipairs(st.def.boards or {}) do
            local d = math.sqrt((px - b.x) ^ 2 + (py - b.y) ^ 2 + (2.0 * (pz - b.z)) ^ 2)
            if d <= BOARD_R and d < bd then best, bd = sid, d end
        end
    end
    return best, bd
end

-- ------------------------------------------------------------------ the leaves
-- r35: the leaves are made once and kept: a station's leaves go in by being parked far out in space (LEAF_PARK m east of
-- the station) and the next station takes them back -- no new entities at every station a ride passes (a hitch at a low
-- frame rate). forget: removed for good (the player is away from the stations, the resource stops).
local LEAF_PARK = 3000.0
local leafPool = {}
local function leavesIn(why, forget)
    local n = 0
    for _, lf in ipairs(FX.leaves) do
        if lf.id then
            if forget or lf.scaleKey == nil then
                pcall(PR.remove, lf.id)
            else
                pcall(PR.setTransform, lf.id, { position = { x = (lf.x or 0.0) + LEAF_PARK, y = lf.y or 0.0, z = lf.z or 0.0 }, yaw = 0.0 })
                leafPool[#leafPool + 1] = { id = lf.id, scaleKey = lf.scaleKey }
            end
            n = n + 1
        end
    end
    if forget then
        for _, e in ipairs(leafPool) do pcall(PR.remove, e.id) n = n + 1 end
        leafPool = {}
    end
    FX.leaves = {}
    if n > 0 then log("the platform doors' leaves of %s go in (%s): %d%s", tostring(FX.leafStation), why, n,
        forget and ", removed" or ", kept for the next station") end
    FX.leafStation = nil
end

local function leafPose(f, ps, lf, open)
    -- a leaf's pivot is its -s end (it reaches lw along +s); the left leaf slides to -s, the right to +s
    local half = ps.w / 2.0
    local slide = half - 0.06
    local s0 = lf.side < 0 and (lf.d - half - open * slide) or (lf.d - 0.02 + open * slide)
    local x, y = stXY(f, s0, ps.t + 0.035)
    return x, y, ps.z
end

local function leavesOut(sid)
    local f, ps = frameOf(sid)
    if not f or not ps or type(ps.doors) ~= "table" or not PR then return end
    local yaw = math.deg(math.atan(-f.u[2], -f.u[1])) % 360.0      -- the leaf's local +x along -U: it reaches along +U
    local lw = ps.w / 2.0 + 0.02
    local scale = { x = lw / 3.0, y = 0.2, z = (ps.h or 2.05) / 6.0 }
    local scaleKey = ("%.4f:%.4f"):format(scale.x, scale.z)
    local made, failedN, reused = 0, 0, 0
    for _, d in ipairs(ps.doors) do
        for _, side in ipairs({ -1, 1 }) do
            local lf = { d = d, side = side, open = -1, scaleKey = scaleKey }
            local x, y, z = leafPose(f, ps, lf, 0.0)
            local pooled = nil
            for i = #leafPool, 1, -1 do                       -- r35: a parked leaf of the same size
                if leafPool[i].scaleKey == scaleKey then pooled = table.remove(leafPool, i) break end
            end
            if pooled and select(2, pcall(PR.setTransform, pooled.id, { position = { x = x, y = y, z = z }, yaw = yaw })) ~= false then
                lf.id, lf.open = pooled.id, 0.0
                reused = reused + 1
            else
                if pooled then pcall(PR.remove, pooled.id) end
                local ok, id, why = pcall(PR.create, { model = GLASS, position = { x = x, y = y, z = z }, yaw = yaw,
                    scale = scale, collision = false })
                if ok and id then lf.id = id made = made + 1 else failedN = failedN + 1 once("leaf", "a leaf could not be made: %s", tostring(ok and why or id)) end
            end
            lf.yaw, lf.x, lf.y, lf.z = yaw, x, y, z
            FX.leaves[#FX.leaves + 1] = lf
        end
    end
    FX.leafStation = sid
    FX.stats.leaves = FX.stats.leaves + made
    FX.stats.leavesReused = (FX.stats.leavesReused or 0) + reused
    log("the platform doors' leaves of %s (%s) are out: %d made, %d kept from before (%d failed); %d doorways",
        NC.stations[sid].name, sid, made, reused, failedN, #ps.doors)
end

local function leavesStep(sid, T)
    local f, ps = frameOf(sid)
    if not f then return end
    local open = openness(sid, T)
    for _, lf in ipairs(FX.leaves) do
        if lf.id and math.abs(open - lf.open) > 0.002 then
            local x, y, z = leafPose(f, ps, lf, open)
            local ok, done, why = pcall(PR.setTransform, lf.id, { position = { x = x, y = y, z = z }, yaw = lf.yaw })
            if ok and done ~= false then FX.stats.leafMoves = FX.stats.leafMoves + 1 else once("leafmove", "moving a leaf failed: %s", tostring(ok and why or done)) end
            lf.open = open
        end
    end
    if FX.leafOpen ~= nil and (open > 0.0) ~= (FX.leafOpen > 0.0) then
        local k, st, L, src = FX.doorsAt(sid, T)
        log("%s: the platform doors %s (train %s, on the %s's word; it leaves at %.2f, the clock reads %.2f)", sid,
            open > 0.0 and "open" or "are shut", tostring(k), src or "?", L or -1, T)
    end
    -- r32: the far track's train at the station: its doors open across the near track, the platform's stay shut (once)
    local k2 = FX.doorsAt(sid, T)
    local line = NC.stations[sid].line
    if k2 and k2 ~= 1 and NC.lines[line].double then
        if FX.farNoted ~= sid .. k2 then
            FX.farNoted = sid .. k2
            log("%s: train %d stands on the far track (B): the platform doors stay shut", sid, k2)
        end
    elseif FX.farNoted and FX.farNoted:sub(1, #sid) == sid then
        FX.farNoted = nil
    end
    FX.leafOpen = open
end

-- ------------------------------------------------------------------ the boards and the car's screens
-- r34 (the owner, 2026-12-01: "the ncart tv is now showing a black page"): a world screen shows black until its source
-- draws into it, and black is all it shows when the game never takes the picture (Open77.screens: "a screen with no
-- source, or whose page is hidden or still loading, shows black"; a source that draws nothing is cleared to black once).
-- r31 put its panel up and never looked. Now every screen is watched (Open77.screens.list: its state and how many pictures
-- went into it) from the moment it is put on a panel:
--   * live with pictures (the source draws): it stays -- "the boards' screen is live" in the log;
--   * live but no picture after SRC_WAIT_MS: the NativeUI document draws nothing here -- the same board as a web page
--     (web/ncart_screen.html, WebUI) is tried instead, once;
--   * never live after LIVE_WAIT_MS (the game never took the picture: its state and detail logged): the panels go, the
--     station's own board shows (its own NCART device again, in the world package since r34) -- and this game puts up
--     no more screens until the resource restarts (the car's screens neither): never a black board.
local SRC_WAIT_MS = 5000       -- live, and no picture from its source this long after: the other source
local LIVE_WAIT_MS = 15000     -- never live this long after it was put on a panel: the screens fail on this game
local WATCH_MS = 500
local B = { board = nil, car = nil, off = nil, okOnce = false }
FX.screens = B

local function uiApi() return type(Open77) == "table" and type(Open77.ui) == "table" and type(Open77.ui.create) == "function" end
local function webApi()
    if type(Open77) == "table" and type(Open77.webui) == "table" and type(Open77.webui.create) == "function" then
        return Open77.webui.create
    end
    if type(WebUI) == "table" and type(WebUI.create) == "function" then return WebUI.create end
    return nil
end
local function screensApi()
    return SC and type(SC.create) == "function" and type(SC.attach) == "function" and (uiApi() or webApi() ~= nil)
end

--- the screen's line in Open77.screens.list(): its state ("loading", "idle", "waiting_texture", "live"), detail, how many
--- of its panels have it (applied), how many pictures went in (updates) -- or nil and why
local function screenState(id)
    if type(SC.list) ~= "function" then return nil, "no Open77.screens.list in this game" end
    local ok, list = pcall(SC.list)
    if not ok or type(list) ~= "table" then return nil, "Open77.screens.list: " .. tostring(list) end
    for _, s in ipairs(list) do
        if type(s) == "table" and tostring(s.id) == tostring(id) then return s end
    end
    return nil, "not in Open77.screens.list"
end

local function stateText(s, why)
    if not s then return tostring(why) end
    return ("state %s%s, on %s panel part(s) of %s, %s picture(s) in, source %s"):format(tostring(s.state),
        (s.detail and s.detail ~= "") and (" (" .. tostring(s.detail) .. ")") or "", tostring(s.applied),
        tostring(s.attachments), tostring(s.updates), tostring(s.source))
end

--- a web page for the screen (the NativeUI document draws nothing here): web/ncart_screen.html, its kind's layout
local function makePage(sr)
    local make = webApi()
    if not make then return nil, "no WebUI in this game" end
    local ok, page, why = pcall(make, { entry = "web/ncart_screen.html", width = sr.w, height = sr.h, fps = 4, worldScreen = true,
                                        transparent = false, visible = true })
    if not ok or not page then return nil, tostring(ok and why or page) end
    pcall(page.on, page, "ncart:hello", function(m)
        sr.pageReady = true
        log("%s web page is up (%s)", sr.what, type(m) == "table" and tostring(m.ua or "") or "")
        if sr.last then pcall(page.send, page, "ncart:" .. sr.kind, sr.last) end
    end)
    pcall(page.on, page, "ncart:log", function(m) log("%s web page: %s", sr.what, type(m) == "table" and tostring(m.text) or "?") end)
    return page
end

--- a screen record: { kind ("board" / "car"), what, w, h, doc, page, src ("ui" / "page"), id, targets, verdict, why }
local function makeScreen(kind, what, docPath, w, h, init)
    local sr = { kind = kind, what = what, w = w, h = h, targets = {}, last = init }
    if uiApi() then
        local ok, d, why = pcall(Open77.ui.create, { document = docPath, visible = true, worldScreen = { width = w, height = h },
                                                     models = { [kind] = init } })
        if ok and d then sr.doc, sr.src = d, "ui" else sr.docWhy = tostring(ok and why or d) end
    end
    if not sr.doc then
        local page, why = makePage(sr)
        if not page then return nil, ("the page: %s; the NativeUI document: %s"):format(tostring(why), tostring(sr.docWhy)) end
        sr.page, sr.src = page, "page"
    end
    local opts = { width = w, height = h, brightness = 1.15, audio = false }
    if sr.src == "ui" then opts.ui = sr.doc else opts.page = sr.page end
    local ok, id, why = pcall(SC.create, opts)
    if not ok or not id then return nil, "the screen: " .. tostring(ok and why or id) end
    sr.id = id
    FX.stats.screens = FX.stats.screens + 1
    log("%s screen is made (%dx%d, %s)", what, w, h, sr.src == "ui" and "NativeUI" or "a web page")
    return sr
end

local function screenSet(sr, model)
    if not sr then return end
    sr.last = model
    if sr.src == "ui" and sr.doc then
        pcall(function() sr.doc:merge(sr.kind, model) end)
    elseif sr.page and sr.pageReady then
        pcall(sr.page.send, sr.page, "ncart:" .. sr.kind, model)
    end
end

local function screenAttach(sr, target)
    local ok, done, why = pcall(SC.attach, sr.id, target)
    if not ok or done == false then return false, tostring(ok and why or done) end
    sr.targets[#sr.targets + 1] = target
    sr.watchAt = sr.watchAt or nowMs()
    return true
end

local function screenDetach(sr, target)
    if not sr or not sr.id then return end
    for i = #sr.targets, 1, -1 do
        local t = sr.targets[i]
        if not target or (t.localProp == target.localProp) then
            pcall(SC.detach, sr.id, t)
            table.remove(sr.targets, i)
        end
    end
    if #sr.targets == 0 then sr.watchAt, sr.liveAt, sr.u0 = nil, nil, nil end
end

local boardsIn, carScreenOff
--- the screens fail on this game: every panel gives its own look back, no more screens until the resource restarts
local function screensFail(sr, why)
    sr.verdict, sr.why = "failed", why
    B.off = ("%s screen: %s"):format(sr.what, why)
    log("%s -- the screens are off on this game: the station's own boards and the car's own screens show (until the "
        .. "resource restarts)", B.off)
    if B.board then screenDetach(B.board) end
    if B.car then screenDetach(B.car) end
    if boardsIn then boardsIn("the screens failed") end
    if FX.ride and carScreenOff then carScreenOff(FX.ride) end
end

--- every WATCH_MS while the screen is on a panel: is the picture there? (see the header)
local function screenWatch(sr)
    if not sr or sr.verdict then return end
    if not sr.watchAt or #sr.targets == 0 then sr.lastWatch = nil return end     -- (time off a panel does not count)
    local now = nowMs()
    if sr.lastWatch and now - sr.lastWatch < WATCH_MS then return end
    local dt = sr.lastWatch and math.min(now - sr.lastWatch, 2000) or 0          -- the waits add up from panel to panel
    sr.lastWatch = now
    local s, why = screenState(sr.id)
    if not s then
        if type(SC.list) ~= "function" then screensFail(sr, why) end   -- nothing tells: never risk a black board
        return
    end
    local up = tonumber(s.updates) or 0
    if s.state == "live" then
        if not sr.liveAt then
            sr.liveAt, sr.u0 = now, up
            if not sr.liveSaid then
                sr.liveSaid = true
                log("%s screen took the picture's place %d ms after it went up (%s)", sr.what, now - sr.watchAt, stateText(s))
            end
        end
        if up - sr.u0 >= 3 then
            sr.verdict = "live"
            B.okOnce = true
            log("%s screen is live: the %s draws on it (%s)", sr.what, sr.src == "ui" and "NativeUI document" or "web page",
                stateText(s))
            return
        end
        sr.blankMs = (sr.blankMs or 0) + dt
        if sr.blankMs >= SRC_WAIT_MS + (sr.src == "page" and 3000 or 0) then
            if sr.src == "ui" and not sr.triedPage then
                sr.triedPage = true
                local page, pwhy = makePage(sr)
                local okS, done, swhy = false, false, nil
                if page then okS, done, swhy = pcall(SC.setSource, sr.id, { page = page }) end
                if page and okS and done ~= false then
                    log("%s NativeUI document draws nothing on its screen in %d s (%s): the same as a web page instead",
                        sr.what, SRC_WAIT_MS // 1000, stateText(s))
                    sr.page, sr.src, sr.liveAt, sr.u0, sr.blankMs = page, "page", nil, nil, 0
                else
                    screensFail(sr, ("its NativeUI document draws nothing (%s) and the web page could not take over: %s"):format(
                        stateText(s), tostring(page and (okS and swhy or done) or pwhy)))
                end
            else
                screensFail(sr, ("its %s draws nothing (%s)"):format(sr.src == "ui" and "NativeUI document" or "web page",
                    stateText(s)))
            end
        end
    else
        sr.waitMs = (sr.waitMs or 0) + dt
        if sr.waitMs >= LIVE_WAIT_MS then
            screensFail(sr, ("never live in %d s (%s)"):format(LIVE_WAIT_MS // 1000, stateText(s)))
        end
    end
end

boardsIn = function(why)
    for _, id in ipairs(FX.boardProps) do
        if B.board then screenDetach(B.board, { localProp = id }) end
        pcall(PR.remove, id)
    end
    if #FX.boardProps > 0 then log("the boards' panels of %s go in (%s)", tostring(FX.boardStation), why) end
    FX.boardProps = {}
    FX.boardStation = nil
end

local function chunksNote(target, what)
    if type(SC.chunks) ~= "function" then return end
    local ok, list, why = pcall(SC.chunks, target)
    if ok and type(list) == "table" then
        local n, scr = 0, 0
        for _, c in ipairs(list) do n = n + 1 if c.screen then scr = scr + 1 end end
        log("%s: %d mesh chunk(s), %d with a screen material", what, n, scr)
    else
        log("%s: its mesh chunks not told yet (%s)", what, tostring(ok and why or list))
    end
end

local function boardsOut(sid)
    if not screensOn or B.off then return end
    if not screensApi() then once("noscreens", "no Open77.screens / NativeUI in this game: the boards stay the station's own") return end
    if not B.board and not B.boardWhy then
        local sr, why = makeScreen("board", "the station boards'", "ui/ncart_board.rml", BOARD_W, BOARD_H,
            { line = "", color = "#E8B04A", clock = "", station = "", next = "--:--", now = false, state = "", closing = false,
              away = false, after = "", pct = 0, foot = "" })
        B.board, B.boardWhy = sr, why
        if not sr then log("the station boards' screen could not be made: %s", tostring(why)) return end
    end
    if not B.board then return end
    local st = NC.stations[sid]
    for i, b in ipairs(st.def.boards or {}) do
        local yaw = tonumber(b.yaw) or 0.0
        local r = math.rad(yaw)
        local x, y = b.x - math.cos(r) * 0.004, b.y - math.sin(r) * 0.004   -- 4 mm in front of the board's own panel
        local ok, id, why = pcall(PR.create, { model = BOARD_SCREEN, position = { x = x, y = y, z = b.z }, yaw = yaw,
                                               collision = false })
        if ok and id then
            FX.boardProps[#FX.boardProps + 1] = id
            local okA, whyA = screenAttach(B.board, { localProp = id })
            if not okA then log("board %d of %s: the screen would not attach: %s", i, sid, tostring(whyA)) end
        else
            once("boardprop", "a board's panel could not be made: %s", tostring(ok and why or id))
        end
    end
    FX.boardStation = sid
    FX.boardChunks = FX.boardProps[1] and { at = nowMs() + 3000, id = FX.boardProps[1], sid = sid } or nil
    FX.stats.boards = FX.stats.boards + 1
    log("%s's boards show this game's countdown: %d panel(s)%s", sid, #FX.boardProps,
        B.board.verdict == "live" and "" or " (the screen watched until it draws)")
end

local function mmss(s)
    s = math.max(0, math.floor(s + 0.5))
    return ("%d:%02d"):format(math.floor(s / 60), s % 60)
end
--- r35: the board's clock -- the station's time (UTC), from the palace's clock (client/clock.lua: the server's). r31 read
--- os.date, which the game's Lua has not: the board's every update failed (r34: and the platform's step with it)
local function clockText()
    local ok, t = pcall(function() return CLK and CLK.nowOrLocal and (CLK.nowOrLocal()) end)
    t = ok and tonumber(t) or nil
    if not t or t < 1e9 then return "" end
    local d = math.floor(t) % 86400
    return ("%02d:%02d"):format(d // 3600, (d % 3600) // 60)
end

local function boardsStep(sid, T, server)
    if not B.board or FX.boardStation ~= sid then return end
    screenWatch(B.board)
    if FX.boardChunks and nowMs() >= FX.boardChunks.at then       -- r34: told once the panel had time to come in
        chunksNote({ localProp = FX.boardChunks.id }, ("board 1 of %s"):format(FX.boardChunks.sid))
        FX.boardChunks = nil
    end
    if FX.boardStation ~= sid then return end                     -- the watch took the boards in
    local st = NC.stations[sid]
    local ln = NC.lines[st.line]
    local k, state, L, src = FX.doorsAt(sid, T)
    local w, wk = NC.nextArrival(sid, T)
    w = w or 0
    local nextTxt, now, stTxt, closing, away
    -- r32: which track (a double line's B -- the far track -- said on the board)
    local function farOf(kk) return (ln and ln.double and kk and kk ~= 1) and "  ·  FAR TRACK" or "" end
    if k and state then
        nextTxt, now = "NOW", true
        if state == "open" then stTxt = ("DOORS OPEN  %d s%s"):format(math.max(0, math.floor((L - NC.doorsClose) - T)), farOf(k))
        else stTxt, closing = "DOORS CLOSING" .. farOf(k), true end
    else
        nextTxt, now = mmss(w), false
        stTxt, away = (w <= 25 and "ARRIVING" or "ON ITS WAY") .. farOf(wk), w > 25
    end
    local dwNow = (k and NC.dwellOf(st.line, k)) or (wk and NC.dwellOf(st.line, wk)) or NC.dwell
    local after = NC.nextArrival(sid, T + (k and ((L or T) - T) or w) + dwNow + 1.0)
    local afterT = after and ((k and ((L or T) - T) or w) + dwNow + 1.0 + after) or nil
    local pct = (ln and ln.headway and ln.headway > 0) and math.floor(math.max(0, math.min(1, 1 - w / ln.headway)) * 100) or 0
    if k then pct = 100 end
    screenSet(B.board, { line = (ln and ln.name or ""):upper(), color = ln and ln.color or "#E8B04A", clock = clockText(),
        station = st.name, next = nextTxt, now = now, state = stTxt, closing = closing == true, away = away == true,
        after = afterT and ("THEN  " .. mmss(afterT)) or "", pct = pct,
        foot = ("CRYSTAL PALACE TRANSIT  ·  %s"):format(server and (src == "server" and "DOORS ON THE PALACE'S WORD"
            or "THE PALACE'S CLOCK") or "LOCAL CLOCK") })
end

--- the car's screens while riding: the next stop and the time to it
local function carScreenOn(r)
    if not screensOn or not r.interior or B.off then return end
    if not screensApi() then return end
    if not B.car and not B.carWhy then
        local sr, why = makeScreen("car", "the car's", "ui/ncart_car.rml", CAR_W, CAR_H,
            { line = "", color = "#E8B04A", clock = "", label = "NEXT STOP", next = "", eta = "", pct = 0, route = "" })
        B.car, B.carWhy = sr, why
        if not sr then log("the car's screen could not be made: %s", tostring(why)) return end
    end
    if not B.car then return end
    local ok, why = screenAttach(B.car, { localProp = r.interior })
    if not ok then log("ride #%s: the car's screens would not take the page: %s", tostring(r.id), tostring(why))
    else
        r.fxCarScreen = r.interior
        log("ride #%s: the car's screens show the next stop%s", tostring(r.id),
            B.car.verdict == "live" and "" or " (the screen watched until it draws)")
        r.fxCarChunks = nowMs() + 3000
    end
end

local function carScreenStep(r, T)
    if not B.car or not r.fxCarScreen or not r.sch then return end
    screenWatch(B.car)
    if not r.fxCarScreen then return end                          -- the watch took the car's screens off
    if r.fxCarChunks and nowMs() >= r.fxCarChunks then
        r.fxCarChunks = nil
        chunksNote({ localProp = r.fxCarScreen }, ("ride #%s's car"):format(tostring(r.id)))
    end
    local sch = r.sch
    local el = T - sch.Tb
    local nextName, nextAt, label = NC.stations[sch.to].name, sch.T1 - NC.ARRIVE_S, "NEXT STOP"
    for _, m in ipairs(sch.marks or {}) do
        if m.at > el + 0.5 and (m.kind == "stop" or m.kind == "join" or m.kind == "line") then
            nextName, nextAt = m.text, sch.Tb + m.at
            label = (m.kind == "join" and "COUPLING ON") or (m.kind == "line" and "JOINING") or "NEXT STOP"
            if m.kind == "join" or m.kind == "line" then nextName = NC.lines[NC.stations[sch.to].line].name end
            break
        end
    end
    if nextName == NC.stations[sch.to].name then label = "YOUR STOP" end
    local ln = NC.lines[NC.stations[sch.from].line]
    screenSet(B.car, { line = (ln and ln.name or ""):upper(), color = ln and ln.color or "#E8B04A", clock = clockText(),
        label = label, next = nextName, eta = mmss(math.max(0, nextAt - T)),
        pct = math.floor(math.max(0, math.min(1, el / math.max(1, sch.T1 - sch.Tb))) * 100),
        route = ("%s  >  %s"):format(NC.stations[sch.from].name:upper(), NC.stations[sch.to].name:upper()) })
end

carScreenOff = function(r)
    if r.fxCarScreen and B.car then screenDetach(B.car, { localProp = r.fxCarScreen }) end
    r.fxCarScreen = nil
end

-- ------------------------------------------------------------------ the sounds
local function play(ev, entity, what)
    if not soundsOn or not SFX or type(SFX.play) ~= "function" then return nil end
    local opts = { tag = "crystal_palace_ncart", unique = true }
    if entity then opts.entity = entity end
    local ok, h, why = pcall(SFX.play, ev, opts)
    if (not ok or not h) and entity and type(entity) == "string" then          -- a number, then
        opts.entity = tonumber(entity)
        ok, h, why = pcall(SFX.play, ev, opts)
    end
    if ok and h then
        FX.stats.sounds = FX.stats.sounds + 1
        return h
    end
    FX.stats.soundFails = FX.stats.soundFails + 1
    once("snd:" .. ev, "the sound %s (%s) would not play: %s", ev, what or "?", tostring(ok and why or h))
    return nil
end
local function stopSound(h) if h and SFX and type(SFX.stop) == "function" then pcall(SFX.stop, h) end end

function FX.ui(kind)
    if not soundsOn or not SFX or type(SFX.play2d) ~= "function" then return end
    local ev = ({ open = EV.uiOpen, browse = EV.uiBrowse, select = EV.uiSelect, close = EV.uiClose })[kind]
    if not ev then return end
    local ok, done, why = pcall(SFX.play2d, ev)
    if not ok or done == false then once("ui:" .. kind, "the stop list's sound %s would not play: %s", ev, tostring(ok and why or done))
    else FX.stats.sounds = FX.stats.sounds + 1 end
end

-- the emitters: a small prop per train near the player, moving with it (projected under an id of this resource's own)
local function emitKey(lid, k) return lid .. k end
local function emitId(lid, k)
    local idx = 0
    for i, l in ipairs(NC.order) do if l == lid then idx = i end end
    return tostring(EMIT_BASE + idx * 64 + k)
end

-- r35: the emitter at 0.01 (Open77 takes a prop's scale from 0.01 to 100: r31's 0.002 was refused, invalid_argument --
-- no train had its running sound); 6 cm of floor inside the train's body
local EMIT_SCALE = 0.01
local function emitterOut(e, x, y, z)
    if not PR or type(PR.project) ~= "function" then return false end
    local ok, done, why = pcall(PR.project, e.id, { model = EMIT_MODEL, position = { x = x, y = y, z = z }, yaw = 0.0,
                                                   scale = { x = EMIT_SCALE, y = EMIT_SCALE, z = EMIT_SCALE }, collision = false })
    if not ok or done == false then once("emit", "a train's sound emitter could not be placed: %s", tostring(ok and why or done)) return false end
    if not e.placedOnce then
        e.placedOnce = true
        FX.stats.emitPlaced = (FX.stats.emitPlaced or 0) + 1
    end
    e.parked = false
    return true
end

local function emitterHandle(e)
    if e.h then return e.h end
    if not VFX or type(VFX.resolveTarget) ~= "function" then return nil end
    local ok, h = pcall(VFX.resolveTarget, { kind = "prop", id = e.id })
    if ok and h then
        e.h = h
        FX.stats.resolved = FX.stats.resolved + 1
        return h
    end
    return nil
end

local function emitterIn(e, why)
    if e.playing then play(EV.runStop, e.h, "a train goes in") stopSound(e.playing) e.playing = nil end
    if PR and type(PR.unproject) == "function" then pcall(PR.unproject, e.id) end
end

--- r35: a train out of range: its sound stops and its emitter is parked far out in space (kept: no new entity when it
--- comes back -- the projection moves it in place)
local function emitterPark(e)
    if e.playing then play(EV.runStop, e.h, "a train goes out of range") stopSound(e.playing) e.playing = nil end
    if not e.parked and e.pos then
        local ok = pcall(PR.project, e.id, { model = EMIT_MODEL, position = { x = e.pos.x + 3000.0, y = e.pos.y, z = e.pos.z },
                                             yaw = 0.0, scale = { x = EMIT_SCALE, y = EMIT_SCALE, z = EMIT_SCALE }, collision = false })
        e.parked = ok
    end
end

local lastEmit = 0
local function soundsStep(px, py, pz, T, own)
    if not soundsOn or not SFX then return end
    if nowMs() - lastEmit < EMIT_MS then return end
    lastEmit = nowMs()
    local want = {}
    for _, lid in ipairs(NC.order) do
        local ln = NC.lines[lid]
        if math.abs(pz - ln.plat) < 30.0 then
            for k = 1, ln.trains do
                local key = emitKey(lid, k)
                if not (own and own[key]) then
                    local tr = NC.trainAt(lid, k, T)
                    local x, y = NC.pointAt(lid, tr.s, k)
                    if (x - px) ^ 2 + (y - py) ^ 2 <= SND_R * SND_R then
                        want[key] = true
                        local e = FX.emit[key]
                        if not e then
                            e = { id = emitId(lid, k), line = lid, k = k }
                            FX.emit[key] = e
                            FX.stats.emitters = FX.stats.emitters + 1
                        end
                        if emitterOut(e, x, y, ln.z + 1.6) then e.pos = { x = x, y = y, z = ln.z + 1.6 } end
                        local h = emitterHandle(e)
                        local running = tr.state ~= "dwell"
                        if h and running and not e.playing then
                            e.playing = play(EV.run, h, "train " .. key .. " runs")
                            if e.playing then log("train %d of the %s: its running sound on (%s, %.0f m)", k, ln.name, EV.run,
                                math.sqrt((x - px) ^ 2 + (y - py) ^ 2)) end
                        elseif h and not running and e.playing then
                            play(EV.runStop, h, "train " .. key .. " stops")
                            stopSound(e.playing)
                            e.playing = nil
                        end
                        e.station = tr.state == "dwell" and tr.station or nil
                    end
                end
            end
        end
    end
    for key, e in pairs(FX.emit) do
        if not want[key] then emitterPark(e) end                  -- r35: kept, parked (was: removed)
    end
end

--- a door change heard: the door sound on that train, if it stands near the player
FX.onDoors = function(m)
    if not soundsOn or m.state == "closed" then return end
    local key = m.line and m.k and emitKey(m.line, tonumber(m.k)) or nil
    local e = key and FX.emit[key]
    if e and e.h then
        play(m.state == "open" and EV.doorOpen or EV.doorClose, e.h, "the doors of " .. key .. " at " .. m.st)
    end
end

-- ------------------------------------------------------------------ the ride's sounds
function FX.rideStart(r)
    FX.ride = r
    r.fx = { leg = nil, state = nil, slowFor = nil }
    r.fx.enter = play(EV.enter, nil, "the ride starts")
    log("ride #%s: inside the car: %s%s", tostring(r.id), EV.enter, r.fx.enter and "" or " (not played)")
    carScreenOn(r)
end

function FX.rideFrame(r, p, T)
    if not r.fx then return end
    local F = r.fx
    if p.leg ~= F.leg then
        if F.leg ~= nil and (p.kind == "spur" or p.kind == "line" or p.kind == "back" or p.kind == "run") then
            play(EV.speedUp, nil, "leg " .. tostring(p.kind))
        elseif p.kind == "bay" or p.kind == "turn" then
            play(EV.slowDown, nil, p.kind == "bay" and "into the bay" or "changing ends")
        end
        F.leg = p.leg
    end
    if p.kind == "run" and r.sch and r.sch.legs and r.sch.legs[p.leg] and F.runSlow ~= p.leg
        and r.sch.legs[p.leg].t1 - T < 6.0 then
        F.runSlow = p.leg                                        -- r36: the car alone slowing for the platform / the coupler
        play(EV.slowDown, nil, "the car alone slowing down")
    end
    if p.kind == "line" and p.line and p.k then
        local tr = NC.trainAt(p.line, p.k, T)
        if F.state == "dwell" and tr.state ~= "dwell" then play(EV.speedUp, nil, "leaving " .. tostring(F.station)) end
        if tr.state ~= "dwell" and tr.left and tr.left < 6.0 and F.slowFor ~= tr.station then
            F.slowFor = tr.station
            play(EV.slowDown, nil, "coming into " .. tostring(tr.station))
        end
        F.state, F.station = tr.state, tr.station
    end
    if not F.lastScreen or nowMs() - F.lastScreen >= 500 then
        F.lastScreen = nowMs()
        carScreenStep(r, T)
    end
end

function FX.rideEnd(r, why)
    if r.fx then
        play(EV.exit, nil, "the ride ends")
        stopSound(r.fx.enter)
    end
    carScreenOff(r)
    if FX.ride == r then FX.ride = nil end
    log("ride #%s: the car's sounds and screens off (%s)", tostring(r.id), tostring(why))
end

-- ------------------------------------------------------------------ every step near the stations (and in the ride)
local lastBoard = 0
--- px, py, pz: the player (or the rider's car); own: the ride's own trains (their running sound is the car's own)
function FX.step(px, py, pz, T, server, own)
    if not NC or not NC.ok or not px then return end
    local sid = stationNear(px, py, pz)
    if sid ~= FX.leafStation then
        if FX.leafStation then leavesIn("the player moved on") end
        if sid and PR then leavesOut(sid) end
        FX.leafOpen = nil
    end
    local bsid = boardStationNear(px, py, pz)
    if bsid ~= FX.boardStation then
        if FX.boardStation then boardsIn("the player moved on") end
        if bsid and PR then boardsOut(bsid) lastBoard = 0 end
    end
    if sid then leavesStep(sid, T) end
    if bsid and nowMs() - lastBoard >= 500 then lastBoard = nowMs() boardsStep(bsid, T, server) end
    soundsStep(px, py, pz, T, own)
end

function FX.away(why)
    leavesIn(why, true)                                           -- r35: away from the stations: removed for good
    boardsIn(why)
    for key, e in pairs(FX.emit) do emitterIn(e, why) FX.emit[key] = nil end
end

--- r34: a screen's verdict for the log: live (its source), failed (why), watched, or not made
local function screenWord(sr, made)
    if not sr then return made or "not made" end
    if sr.verdict == "live" then return "live (" .. (sr.src == "ui" and "NativeUI" or "web page") .. ")" end
    if sr.verdict == "failed" then return "failed" end
    return sr.watchAt and "watched" or "made"
end

function FX.describe()
    local L = FX.stats.late
    return ("%s: doors heard %d (snapshots %d; late by %s; %d over a second), leaves %d out (%d moves) at %s, boards at %s "
        .. "(screens made %d; the boards' %s, the car's %s%s), sounds %d played (%d refused), emitters %d (resolved %d), %d now")
        :format(VERSION,
        FX.stats.heard, FX.stats.all, L.n > 0 and ("%.3f s on average, %.3f..%.3f"):format(L.sum / L.n, L.min, L.max) or "-",
        FX.stats.off, FX.stats.leaves, FX.stats.leafMoves, tostring(FX.leafStation), tostring(FX.boardStation),
        FX.stats.screens, screenWord(B.board, B.boardWhy and "refused"), screenWord(B.car, B.carWhy and "refused"),
        B.off and ("; off: " .. B.off) or "", FX.stats.sounds, FX.stats.soundFails, FX.stats.emitters, FX.stats.resolved,
        (function() local n = 0 for _ in pairs(FX.emit) do n = n + 1 end return n end)())
end

CreateThread(function()
    if not NC or not NC.ok then return end
    Wait(2000)
    local ok, res, why = pcall(TriggerServerEvent, "crystal_palace:ncart:doors?", { v = VERSION })
    log("%s: asked the server for every station's doors (%s); screens %s, sounds %s, the emitters %s", VERSION,
        ok and res ~= false and "sent" or tostring(ok and why or res), screensApi() and "on" or "not in this game",
        (soundsOn and SFX) and "on" or "off", (PR and type(PR.project) == "function" and VFX) and "on" or "not in this game")
    local lastSummary = nowMs()
    while true do
        Wait(60000)
        if nowMs() - lastSummary >= 600000 then
            lastSummary = nowMs()
            if FX.stats.heard > 0 or FX.stats.sounds > 0 then log("%s", FX.describe()) end
        end
    end
end)

AddEventHandler("onResourceStop", function(name)
    if name ~= GetCurrentResourceName() then return end
    FX.away("the resource stopped")
    if B.board and B.board.id and SC then pcall(SC.destroy, B.board.id) end
    if B.car and B.car.id and SC then pcall(SC.destroy, B.car.id) end
end)

RegisterCommand("cp_ncart_fx", function() log("%s", FX.describe()) end, false)
