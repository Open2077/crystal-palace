-- Crystal Palace (client): the CCTV view (r28b.2, 0.22.0) -- any camera of the palace, live and full screen.
--
-- The Head Admin Dome's CCTV screens carry a prompt ("Watch the CCTV", the E key); E asks the server for the CCTV view
-- (server/cctv_view.lua). The server says which camera to show once the player's body is where that camera can be
-- watched from (where they stand, or by the camera: Open77 renders what is streamed round the body and refuses a
-- scripted camera more than 250 m from it); this game puts its own view at the camera's lens -- Open77's scripted camera
-- (camera.script: create, lookAt, activate) -- and draws the CCTV overlay (ui/cctv.rml: the camera and its area, REC and
-- a running clock, the keys). Nothing here needs Open77's remote camera renderer, the second render the dome's wall feeds
-- are drawn with: a game whose renderer is off (Cyberpunk 2.50 with a client whose hooks know 2.31 only) sees the
-- cameras this way too. The arrow keys ask for the next and the previous camera, E or Backspace leaves (all four
-- rebindable: Pause -> Settings -> Key bindings). The player's own avatar is hidden on this screen while it lasts
-- (players.local.visibility). When the view is taken from this game (a death, another resource taking the camera, the
-- world unloading) the server is told and ends it.
-- r36 (0.31.0): two walls of CCTV screens -- the dome's monitoring office and the maintenance level's security office
-- (layout.cctv.screens[n].wall; layout.cctv.walls: the sectors whose staff watch at each). Each wall has its own prompt
-- in front of its screens, shown only in its own sectors.
-- Logged as "[crystal_palace] cctv: ..." in the game's Open77 log: the start line (the camera API, the overlay, the
-- keys, each wall's prompt), every camera shown with what the scripted camera answered, every refusal and loss with its
-- reason.
local VERSION = "0.45.0"
local CAMS = (CrystalPalace.layout and CrystalPalace.layout.cctv and CrystalPalace.layout.cctv.cameras) or {}
local SCREENS = (CrystalPalace.layout and CrystalPalace.layout.cctv and CrystalPalace.layout.cctv.screens) or {}
local WALLS = (CrystalPalace.layout and CrystalPalace.layout.cctv and CrystalPalace.layout.cctv.walls) or {}
local DOC = "ui/cctv.rml"
local PROMPT_R = 6.0            -- the prompt and E work this close to the CCTV screens (across)
local PROMPT_OUT = 0.6          -- the prompt stands this far into the room from the wall ...
local PROMPT_DROP = 0.75        -- ... and this far under the screens' middle
local AIM_M = 20.0              -- the camera looks at a point this far along its view
local SCAN_MS = 250
local RETRY_MS, RETRIES = 200, 12   -- a camera the platform cannot take yet (a perspective change in flight) is retried
local KEYS = {                  -- id, label, default key, what it asks
    { "cp_cctv_watch", "CCTV: watch the cameras / leave", "E", "watch" },
    { "cp_cctv_next", "CCTV: next camera", "RIGHT", "next" },
    { "cp_cctv_prev", "CCTV: previous camera", "LEFT", "prev" },
    { "cp_cctv_leave", "CCTV: leave", "BACKSPACE", "leave" },
}

local function log(fmt, ...)
    print(("[crystal_palace] cctv: " .. fmt):format(...))
end

local function nowMs()
    local t = (type(GetGameTimer) == "function" and GetGameTimer()) or (Open77.time.monotonic() * 1000)
    return math.floor(tonumber(t) or 0)
end

local function myPos()
    local ok, x, y, z = pcall(Open77.character.position)
    if ok and type(x) == "table" then return x end
    if ok and type(x) == "number" then return { x = x, y = y, z = z } end
    return nil
end

-- the prompts' places: in front of the middle of each wall's screens (r36: the dome's six, the maintenance level's six);
-- each prompt's sectors: the walls list's (a station list without one: the dome, every sector T2...)
local PROMPTS = {}
do
    local acc, order = {}, {}
    for _, s in ipairs(SCREENS) do
        if type(s.x) == "number" and type(s.y) == "number" and type(s.z) == "number" then
            local wl = tostring(s.wall or "dome")
            local a = acc[wl]
            if not a then
                a = { k = 0, sx = 0, sy = 0, sz = 0, nx = 0, ny = 0 }
                acc[wl], order[#order + 1] = a, wl
            end
            a.k = a.k + 1
            a.sx, a.sy, a.sz = a.sx + s.x, a.sy + s.y, a.sz + s.z
            a.nx, a.ny = a.nx + (tonumber(s.nx) or 0), a.ny + (tonumber(s.ny) or 0)
        end
    end
    for _, wl in ipairs(order) do
        local a = acc[wl]
        local nx, ny = a.nx, a.ny
        local nl = math.sqrt(nx * nx + ny * ny)
        if nl > 0 then nx, ny = nx / nl, ny / nl end
        local sectors = nil
        if type(WALLS[wl]) == "table" then
            sectors = {}
            for _, id in ipairs(WALLS[wl]) do sectors[tostring(id)] = true end
        end
        PROMPTS[#PROMPTS + 1] = { wall = wl, screens = a.k, sectors = sectors,
                                  x = a.sx / a.k + nx * PROMPT_OUT, y = a.sy / a.k + ny * PROMPT_OUT, z = a.sz / a.k - PROMPT_DROP }
    end
end

-- the lens and a point ahead along its view (yaw 0 looks along +y, 90 along -x; pitch negative looks down)
local function pose(c)
    local h, p = math.rad(tonumber(c.yaw) or 0), math.rad(tonumber(c.pitch) or 0)
    local fx, fy, fz = -math.sin(h) * math.cos(p), math.cos(h) * math.cos(p), math.sin(p)
    return { x = c.x, y = c.y, z = c.z }, { x = c.x + fx * AIM_M, y = c.y + fy * AIM_M, z = c.z + fz * AIM_M }
end

-- ------------------------------------------------------------------ the overlay (NativeUI)
local ui, uiWhy = nil, nil
local function nativeUi()
    return type(Open77) == "table" and type(Open77.ui) == "table" and type(Open77.ui.create) == "function"
end

local function overlay(model, visible)
    if not ui then
        if not nativeUi() then uiWhy = "no NativeUI (Open77.ui) on this client" return false end
        local ok, doc, reason = pcall(Open77.ui.create, {
            document = DOC, layer = "hud", zIndex = 40, visible = false,
            models = { cctv = { cam = "", name = "", area = "", idx = "", clock = "00:00", state = "", rec = true,
                                moving = false, hint = "" } },
        })
        if not ok or not doc then uiWhy = tostring(ok and reason or doc) return false end
        ui, uiWhy = doc, nil
        pcall(function()
            ui:onEvent("error", function(name, detail)
                log("overlay: %s failed: %s", tostring(name), tostring(type(detail) == "table" and detail.message or detail))
            end)
        end)
    end
    local ok, err = pcall(function()
        if model then ui:merge("cctv", model) end
        if visible == true then ui:show() elseif visible == false then ui:hide() end
    end)
    if not ok then uiWhy = tostring(err) end
    return ok
end

-- ------------------------------------------------------------------ the view
local view = nil      -- { n, seq, cam (scripted camera id), live (ms), state = open | moving | showing | live }
local puppetHidden = false
local counts = { shown = 0, refused = 0, lost = 0 }

local function camApi()
    local C = type(Open77) == "table" and Open77.camera or nil
    if type(C) ~= "table" or type(C.create) ~= "function" or type(C.activate) ~= "function" then return nil end
    return C
end

local function hidePuppet(hide)
    local P = type(Open77) == "table" and Open77.players or nil
    if type(P) ~= "table" or type(P.setLocalPuppetVisible) ~= "function" then return end
    if hide == puppetHidden then return end
    local ok, res, reason = pcall(P.setLocalPuppetVisible, not hide)
    if ok and res ~= false then
        puppetHidden = hide
    else
        log("the avatar could not be %s: %s", hide and "hidden" or "shown again", tostring(ok and reason or res))
    end
end

local function releaseCamera(why)
    local C = camApi()
    if not (C and view and view.cam) then return end
    local held = type(C.cameras) == "function" and C.cameras() or nil
    if type(held) == "table" and held.held and held.activeCamera == view.cam and type(C.deactivate) == "function" then
        pcall(C.deactivate, { blendMs = 0 })
    end
    if type(C.destroy) == "function" then pcall(C.destroy, view.cam) end
    view.cam = nil
    log("the scripted camera let go (%s)", why)
end

local function label(n)
    local c = CAMS[n]
    return c and (tostring(c.id) .. " " .. tostring(c.name)) or "?"
end

local function areaOf(c)
    local s = c and c.sector or "-"
    if type(CrystalPalace.layout) == "table" and type(CrystalPalace.layout.sectors) == "table" then
        for _, sec in ipairs(CrystalPalace.layout.sectors) do
            if sec.id == s then return string.upper(tostring(sec.name)) end
        end
    end
    return tostring(s)
end

local function clockText(ms)
    local s = math.max(0, math.floor(ms / 1000))
    return ("%02d:%02d"):format(s // 60, s % 60)
end

-- put this game's view at camera n's lens: true, or false and why
local function showCamera(n)
    local C = camApi()
    if not C then return false, "this client has no scripted cameras (Open77.camera.create)" end
    local c = CAMS[n]
    if not c then return false, "no camera " .. tostring(n) end
    local lens, aim = pose(c)
    local fov = math.max(20, math.min(110, tonumber(c.fov) or 70))
    if not view.cam then
        local ok, id, reason = pcall(C.create, { position = lens, lookAt = aim, fov = fov })
        if not ok then return false, "create raised " .. tostring(id) end
        if not id then return false, "create: " .. tostring(reason) end
        view.cam = id
    else
        local ok, res, reason = pcall(C.setTransform, view.cam, { position = lens, fov = fov })
        if not ok or res == false then return false, "setTransform: " .. tostring(ok and reason or res) end
        local ok2, res2, reason2 = pcall(C.lookAt, view.cam, aim)
        if not ok2 or res2 == false then return false, "lookAt: " .. tostring(ok2 and reason2 or res2) end
    end
    local held = type(C.cameras) == "function" and C.cameras() or nil
    if type(held) == "table" and held.held and held.activeCamera == view.cam then return true end
    local last
    for _ = 1, RETRIES do
        local ok, res, reason = pcall(C.activate, view.cam, { blendMs = 0 })
        if ok and res then return true end
        last = tostring(ok and reason or res)
        -- a perspective change in flight (or the body a moment unreadable after a move): a frame or two later
        if not last:find("camera_unavailable", 1, true) then break end
        Wait(RETRY_MS)
    end
    return false, "activate: " .. tostring(last)
end

local function answer(seq, ok, reason, info)
    TriggerServerEvent("crystal_palace:cctv:shown", seq, ok, reason, info)
end

local function close(why)
    if not view then return end
    releaseCamera(why)
    hidePuppet(false)
    overlay(nil, false)
    log("view closed (%s): %d camera(s) shown this session, %d refused, %d lost", tostring(why), counts.shown, counts.refused,
        counts.lost)
    view = nil
    CrystalPalace.cctvViewing = false
    if CrystalPalace.cctvBackTo then CrystalPalace.cctvBackTo.at, CrystalPalace.cctvBackTo.wait = nowMs(), 700 end
end

-- r45: "Watch live" in the palace program of a VANTA//OS console: the camera asked for, over the whole screen; after it
-- (or when the server showed none) the player sits down at the console again
AddEventHandler("open77_vantaos:camera", function(cam, console)
    CrystalPalace.cctvBackTo = { at = nowMs(), wait = 6000, tries = 0 }
    log("the console %s asks for camera %s", tostring(console), tostring(cam))
    TriggerServerEvent("crystal_palace:cctv:ask", "start", tostring(cam))
end)

RegisterNetEvent("crystal_palace:cctv:view", function(msg)
    if type(msg) ~= "table" then return end
    local op = tostring(msg.op)
    if op == "open" then
        view = view or { n = tonumber(msg.n) or 1, seq = 0, state = "open", since = nowMs() }
        CrystalPalace.cctvViewing = true
        hidePuppet(true)
        local c = CAMS[view.n]
        overlay({ cam = c and c.id or "", name = c and string.upper(tostring(c.name)) or "", area = areaOf(c),
                  idx = ("%d / %d"):format(view.n, #CAMS), clock = "00:00", moving = true, state = "CONNECTING",
                  hint = "LEFT / RIGHT  camera     E / BACKSPACE  leave" }, true)
        log("view opening: %s first (%d cameras)", label(view.n), #CAMS)
    elseif op == "moving" then
        if not view then return end
        view.n, view.seq, view.state = tonumber(msg.n) or view.n, tonumber(msg.seq) or view.seq, "moving"
        -- the body moves: the camera is let go first (a camera left up while the body moves away is released by the
        -- platform as the body goes unreadable, and that is not a loss)
        releaseCamera("the body moves to " .. label(view.n))
        local c = CAMS[view.n]
        overlay({ cam = c and c.id or "", name = c and string.upper(tostring(c.name)) or "", area = areaOf(c),
                  idx = ("%d / %d"):format(view.n, #CAMS), moving = true, state = "CONNECTING" }, true)
    elseif op == "show" then
        if not view then return end
        local n, seq = tonumber(msg.n) or 1, tonumber(msg.seq) or 0
        view.n, view.seq, view.state = n, seq, "showing"
        CreateThread(function()
            local ok, why = showCamera(n)
            if not view or view.seq ~= seq then return end
            if ok then
                counts.shown = counts.shown + 1
                view.state, view.live = "live", nowMs()
                local c = CAMS[n]
                overlay({ cam = c.id, name = string.upper(tostring(c.name)), area = areaOf(c), idx = ("%d / %d"):format(n, #CAMS),
                          clock = "00:00", moving = false, state = "LIVE" }, true)
                local p = myPos()
                local info = p and ("the body %.0f m from the lens"):format(math.sqrt((p.x - c.x) ^ 2 + (p.y - c.y) ^ 2 + (p.z - c.z) ^ 2)) or nil
                log("showing %s (%s)%s", label(n), msg.away and "the body by the camera" or "from where the player stands",
                    info and (": " .. info) or "")
                answer(seq, true, nil, info)
            else
                counts.refused = counts.refused + 1
                log("%s could NOT be shown: %s", label(n), tostring(why))
                answer(seq, false, why)
            end
        end)
    elseif op == "close" then
        close(tostring(msg.why or "the server ended it"))
    end
end)

-- the view taken from this game while it is live: the server ends it (and brings the body back)
CreateThread(function()
    while true do
        Wait(500)
        local back = CrystalPalace.cctvBackTo
        if back and view then
            back.wait, back.at = 1e9, nowMs()                   -- watching: nothing to do until it closes
        elseif back and nowMs() - back.at >= back.wait then
            local p = myPos()
            if p and CrystalPalace.cctvAtConsole and CrystalPalace.cctvAtConsole(p, 3.5) then
                CrystalPalace.cctvBackTo = nil
                log("back to the console")
                TriggerEvent("open77_vantaos:use")
            elseif nowMs() - back.at > back.wait + 6000 then
                CrystalPalace.cctvBackTo = nil
                log("not back at the console in time: left alone")
            end
        end
        if view and view.state == "live" and view.cam then
            local C = camApi()
            local held = C and type(C.cameras) == "function" and C.cameras() or nil
            if type(held) == "table" and not (held.held and held.activeCamera == view.cam) then
                counts.lost = counts.lost + 1
                local who = tostring(held.holder or "nobody")
                log("the view was taken from %s (now held by %s, phase %s)", label(view.n), who, tostring(held.phase))
                view.state = "lost"
                view.cam = nil
                answer(view.seq, "lost", "the view is held by " .. who)
            end
            if view and view.live then overlay({ clock = clockText(nowMs() - view.live), rec = (nowMs() // 500) % 2 == 0 }) end
        end
    end
end)

-- ------------------------------------------------------------------ the prompt and the keys
local AN = type(Open77.anchors) == "table" and Open77.anchors or nil
local promptHandle, promptAt = nil, nil     -- the prompt shown and the wall's (one of PROMPTS)
local nearScreens = false

-- the player stands in one of this wall's sectors
local function inWall(pos, pr)
    if type(CrystalPalace.describe) ~= "function" then return false end
    local ok, _, sector = pcall(CrystalPalace.describe, pos)
    if not ok or type(sector) ~= "table" then return false end
    local id = tostring(sector.id)
    if pr.sectors then return pr.sectors[id] == true end
    return id:find("^T2") ~= nil
end

local function setPrompt(pr)
    if not AN then return end
    if promptHandle and promptAt ~= pr then
        if type(AN.remove) == "function" then pcall(AN.remove, promptHandle) else pcall(AN.update, promptHandle, { visible = false }) end
        promptHandle, promptAt = nil, nil
    end
    if pr and not promptHandle then
        local ok, h = pcall(AN.create, { render = "card", position = { x = pr.x, y = pr.y, z = pr.z },
            maxDistance = PROMPT_R + 3.0, tag = "cctv-prompt",
            presentation = { label = "Watch the CCTV", sublabel = #CAMS .. " cameras round the palace, live", key = "E",
                             color = "#F2F6F8", accent = "#FF4D5E", background = "#0A1220F0" } })
        if ok and h then promptHandle, promptAt = h, pr end
    end
end

-- r41: the VANTA//OS consoles stand on the desks in front of these walls (r37.3: the monitoring office's four, the
-- maintenance security desk's one), 3.7 to 5.8 m from the walls' prompts -- inside this prompt's 6 m. Both answered E: at
-- a console E started the CCTV view as well, and the view took the camera off the console ("vanta os isnt working on
-- the security monitors"); so did every e typed into the console. Now the wall's prompt and its E stay away from a
-- console: within VOS_REACH of a console's front (where its own "Use the console" prompt answers) the CCTV does not.
local VOS = (CrystalPalace.config and CrystalPalace.config.vantaos and CrystalPalace.config.vantaos.enabled == false) and {}
    or ((CrystalPalace.layout and CrystalPalace.layout.vantaos and CrystalPalace.layout.vantaos.stations) or {})
local VOS_FRONT = 1.6           -- open77_vantaos's promptForward: its prompt stands this far in front of the panel
local VOS_REACH = 2.7           -- its prompt answers within 2.6 m of that point: the CCTV keeps 2.7 m off it
local VOS_PTS = {}
for _, st in ipairs(VOS) do
    if type(st.x) == "number" and type(st.y) == "number" and type(st.z) == "number" then
        local r = math.rad(tonumber(st.yaw) or 0)
        VOS_PTS[#VOS_PTS + 1] = { id = tostring(st.id), x = st.x - math.sin(r) * VOS_FRONT, y = st.y + math.cos(r) * VOS_FRONT, z = st.z }
    end
end
local yielded = nil             -- the console the CCTV last stood back for (logged once per console)

local function atConsole(p, reach)
    reach = reach or VOS_REACH
    for _, c in ipairs(VOS_PTS) do
        if math.abs((p.z or 0) - c.z) < 3.0 then
            local dx, dy = p.x - c.x, p.y - c.y
            if dx * dx + dy * dy <= reach * reach then return c end
        end
    end
    return nil
end
CrystalPalace.cctvAtConsole = atConsole

-- the nearest wall whose prompt is within reach (and the player in its sectors)
local function nearWall(p)
    local con = atConsole(p)
    if con then
        if yielded ~= con.id then
            yielded = con.id
            log("at the VANTA//OS console %s: the CCTV's prompt and E stand back (the console answers E here)", con.id)
        end
        return nil
    end
    yielded = nil
    local best, bestD = nil, nil
    for _, pr in ipairs(PROMPTS) do
        if math.abs((p.z or 0) - pr.z) < 3.0 then
            local dx, dy = p.x - pr.x, p.y - pr.y
            local d = math.sqrt(dx * dx + dy * dy)
            if d <= PROMPT_R and (not bestD or d < bestD) and inWall(p, pr) then best, bestD = pr, d end
        end
    end
    return best
end

CreateThread(function()
    while true do
        Wait(SCAN_MS)
        local near = nil
        if #PROMPTS > 0 and not view then
            local p = myPos()
            if p then near = nearWall(p) end
        end
        nearScreens = near ~= nil
        setPrompt(near)
    end
end)

local asked = 0
local function ask(op)
    local t = nowMs()
    if t - asked < 250 then return end       -- a key held down repeats: one ask a quarter second
    asked = t
    TriggerServerEvent("crystal_palace:cctv:ask", op)
end

local function onKey(what)
    if what == "watch" then
        if view then ask("leave") elseif nearScreens then ask("start") end
    elseif view and (what == "next" or what == "prev" or what == "leave") then
        ask(what)
    end
end

local keyState = {}
if type(RegisterKeyMapping) == "function" then
    for _, k in ipairs(KEYS) do
        local what = k[4]
        local ok, res, why = pcall(RegisterKeyMapping, k[1], k[2], k[3], function() onKey(what) end)
        keyState[#keyState + 1] = ("%s %s"):format(k[3], (ok and res) and "ok" or ("refused (" .. tostring(ok and why or res) .. ")"))
    end
else
    keyState[1] = "no RegisterKeyMapping in this client"
end

RegisterCommand("cp_cctv_view", function(_, args)
    local a = type(args) == "table" and tostring(args[1] or ""):lower() or ""
    if a == "next" or a == "prev" or a == "leave" then ask(a) else ask("start") end
end, false)

AddEventHandler("onClientResourceStop", function(name)
    if name ~= GetCurrentResourceName() then return end
    close("the palace stopped")
    setPrompt(nil)
end)

CreateThread(function()
    local where = {}
    for _, pr in ipairs(PROMPTS) do
        local secs = {}
        if pr.sectors then for id in pairs(pr.sectors) do secs[#secs + 1] = id end table.sort(secs) end
        where[#where + 1] = ("%s at %.1f %.1f %.1f (%d screen(s), %s)"):format(pr.wall, pr.x, pr.y, pr.z, pr.screens,
            #secs > 0 and table.concat(secs, "/") or "T2...")
    end
    log("vantaos: %d console(s) in front of the CCTV walls; within %.1f m of a console's front the CCTV's prompt and E stand back",
        #VOS_PTS, VOS_REACH)
    log("%s ready: %d camera(s), the prompt%s %s, scripted cameras %s, the overlay %s, keys %s", VERSION, #CAMS,
        #PROMPTS > 1 and "s" or "", #where > 0 and table.concat(where, "; ") or "nowhere (no screens)",
        camApi() and "available" or "NOT available (no Open77.camera.create)", nativeUi() and "NativeUI" or "not available",
        table.concat(keyState, ", "))
end)
