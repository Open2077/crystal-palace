-- crystal_palace client: the CCTV view (client/cctv.lua, r28b.2) -- the prompt at the dome's CCTV screens, the keys, the
-- player's own view put at a camera's lens with Open77's scripted camera, the overlay, a camera taken away. Run by
-- run_tests.py after harness.lua and shared/station.lua, with client/cctv.lua. The player's position, the anchors, the
-- scripted camera API (it keeps which camera holds the view, and refuses one more than 250 m from the body as Open77
-- does), the local avatar, NativeUI and the key mappings are stand-ins; every request to the server is recorded.
-- CCTV_CLIENT_MODE = "nocamera": a game whose client has no scripted cameras.
local L = CrystalPalace.layout
local CAMS = L.cctv.cameras
local me = { x = 0, y = 0, z = 0 }
local anchors, nAnchors = {}, 0
local asks = {}
local keys = {}            -- id -> { key, fn }
local doc = nil            -- the overlay stand-in
local puppet = { visible = true, calls = 0 }
local CAM = { cams = {}, n = 0, active = nil, holder = nil, calls = {}, refuse = {} }
local NOCAM = CCTV_CLIENT_MODE == "nocamera"

local function call(name, ...) CAM.calls[#CAM.calls + 1] = { name = name, args = table.pack(...) } end

Open77 = {
    character = { position = function() return me.x, me.y, me.z end },
    anchors = {
        create = function(opts) nAnchors = nAnchors + 1 local h = "a" .. nAnchors anchors[h] = { opts = opts, live = true } return h end,
        update = function(h, patch) local a = anchors[h] if not a then return false end if patch.visible == false then a.live = false end return true end,
        remove = function(h) if anchors[h] then anchors[h].live = false end return true end,
    },
    players = {
        setLocalPuppetVisible = function(v) puppet.visible = v puppet.calls = puppet.calls + 1 return true end,
    },
    ui = {
        create = function(opts)
            doc = { opts = opts, model = {}, shown = false, merges = 0 }
            for k, v in pairs(opts.models.cctv) do doc.model[k] = v end
            function doc.merge(self, name, m) self.merges = self.merges + 1 for k, v in pairs(m) do self.model[k] = v end return true end
            function doc.show(self) self.shown = true return true end
            function doc.hide(self) self.shown = false return true end
            function doc.onEvent() return true end
            return doc
        end,
    },
    time = { monotonic = function() return H.now / 1000 end },
}
if not NOCAM then
    Open77.camera = {
        create = function(opts)
            call("create", opts)
            CAM.n = CAM.n + 1
            CAM.cams[CAM.n] = { position = opts.position, lookAt = opts.lookAt, fov = opts.fov }
            return CAM.n
        end,
        setTransform = function(id, t)
            call("setTransform", id, t)
            local c = CAM.cams[id]
            if not c then return false, "camera_not_found" end
            if t.position then c.position = t.position end
            if t.fov then c.fov = t.fov end
            return true
        end,
        lookAt = function(id, at) call("lookAt", id, at) local c = CAM.cams[id] if not c then return false, "camera_not_found" end c.lookAt = at return true end,
        activate = function(id, opts)
            call("activate", id, opts)
            local c = CAM.cams[id]
            if not c then return false, "camera_not_found" end
            if #CAM.refuse > 0 then return false, table.remove(CAM.refuse, 1) end
            local dx, dy, dz = c.position.x - me.x, c.position.y - me.y, c.position.z - me.z
            if math.sqrt(dx * dx + dy * dy + dz * dz) > 250 then return false, "invalid_argument" end
            if CAM.holder and CAM.holder ~= "crystal_palace" then return false, "camera_held_by:" .. CAM.holder end
            CAM.active, CAM.holder = id, "crystal_palace"
            return true
        end,
        deactivate = function(opts) call("deactivate", opts) if CAM.holder ~= "crystal_palace" then return false, "camera_not_active" end CAM.active, CAM.holder = nil, nil return true end,
        destroy = function(id) call("destroy", id) if CAM.active == id then CAM.active, CAM.holder = nil, nil end CAM.cams[id] = nil return true end,
        cameras = function()
            return { held = CAM.holder ~= nil, holder = CAM.holder, phase = CAM.holder and "holding" or "idle",
                     activeCamera = CAM.holder == "crystal_palace" and CAM.active or nil }
        end,
    }
end
function RegisterKeyMapping(id, desc, key, fn) keys[id] = { key = key, fn = fn, desc = desc } return true, key end
function TriggerServerEvent(name, ...) asks[#asks + 1] = { name = name, args = table.pack(...) } return true end

local T = {}
function T.run()
local results = {}
local function check(name, cond, detail)
    results[#results + 1] = { name = name, ok = cond and true or false, detail = detail }
end
local function live(tag)
    local out = {}
    for _, a in pairs(anchors) do if a.live and a.opts.tag == tag then out[#out + 1] = a end end
    return out
end
local function lastAsk(name)
    for i = #asks, 1, -1 do if asks[i].name == name then return asks[i].args end end
    return nil
end
local function countAsks(name, op)
    local n = 0
    for _, a in ipairs(asks) do if a.name == name and (op == nil or a.args[1] == op) then n = n + 1 end end
    return n
end
local function press(id) keys[id].fn(id) end
local function view(msg) H.deliver("crystal_palace:cctv:view", 0, msg) end
local function camId(id) for n, c in ipairs(CAMS) do if c.id == id then return n end end end
-- a wall's screens' middle (where its prompt stands) and its normal into the room (r36: the dome's; the maintenance
-- level's)
local function wallMid(wall)
    local x, y, z, ax, ay, k = 0, 0, 0, 0, 0, 0
    for _, s in ipairs(L.cctv.screens) do
        if (s.wall or "dome") == wall then x, y, z, ax, ay, k = x + s.x, y + s.y, z + s.z, ax + s.nx, ay + s.ny, k + 1 end
    end
    local l = math.sqrt(ax * ax + ay * ay)
    return x / k, y / k, z / k, ax / l, ay / l, k
end
local sx, sy, sz, nx, ny = wallMid("dome")
local mx, my, mz, mnx, mny, mk = wallMid("maintenance")
local function stand(x, y, z) me.x, me.y, me.z = x, y, z end

H.run(H.now + 500)
check("r28b.2 cctv client: the start line names the cameras, the prompt's place, the camera API, the overlay and the keys",
    H.find("cctv: 0%.45%.0 ready: " .. #CAMS .. " camera%(s%), the prompts dome at %-15%d+%.%d %d+%.%d 154%d%d%.%d %(6 screen%(s%), "
        .. "T2/T2M/T2S%); maintenance at %-150%d%d%.%d 104%d%d%.%d 149%d%d%.%d %(6 screen%(s%), MT%), scripted cameras "
        .. (NOCAM and "NOT available %(no Open77%.camera%.create%)" or "available") .. ", the overlay NativeUI, keys E ok, RIGHT ok, LEFT ok, BACKSPACE ok") ~= nil,
    H.logs[#H.logs])
check("r28b.2 cctv client: four rebindable keys (watch E, next RIGHT, previous LEFT, leave BACKSPACE)",
    keys.cp_cctv_watch and keys.cp_cctv_watch.key == "E" and keys.cp_cctv_next.key == "RIGHT" and keys.cp_cctv_prev.key == "LEFT"
    and keys.cp_cctv_leave.key == "BACKSPACE")

-- far from the screens: no prompt, E does nothing
stand(-15000.0, 10470.0, 15416.05)
H.run(H.now + 600)
press("cp_cctv_watch")
check("r28b.2 cctv client: away from the dome's screens: no prompt, and E asks nothing", #live("cctv-prompt") == 0 and #asks == 0)
-- in front of the CCTV screens: the prompt (Watch the CCTV, E); E asks the server to start
-- (r41: 1.2 m in front of them -- 3 m in front is a VANTA//OS console's desk now, where the console answers E)
stand(sx + nx * 1.2, sy + ny * 1.2, sz - 2.135)     -- the dome's floor (r29: 25 m higher), 2.135 m under the screens
H.run(H.now + 600)
local pr = live("cctv-prompt")[1]
check("r28b.2 cctv client: 1.2 m in front of the CCTV screens: the prompt shows (Watch the CCTV, the E key) in front of them",
    pr ~= nil and pr.opts.presentation.label == "Watch the CCTV" and pr.opts.presentation.key == "E" and
    math.abs(pr.opts.position.x - (sx + nx * 0.6)) < 0.01 and math.abs(pr.opts.position.z - (sz - 0.75)) < 0.01, pr and pr.opts)
press("cp_cctv_watch")
check("r28b.2 cctv client: E there asks the server to start", lastAsk("crystal_palace:cctv:ask") and lastAsk("crystal_palace:cctv:ask")[1] == "start")
press("cp_cctv_next")
check("r28b.2 cctv client: the arrows and Backspace do nothing until the view is open", countAsks("crystal_palace:cctv:ask") == 1)

-- the server opens the view on CAM01 and shows it at once (the body stays in the dome)
view({ op = "open", n = 1, of = #CAMS })
H.run(H.now + 100)
check("r28b.2 cctv client: open: the avatar hidden on this screen, the overlay up (CONNECTING, the camera, the keys), the prompt gone",
    puppet.visible == false and doc and doc.shown and doc.model.state == "CONNECTING" and doc.model.cam == "CAM01" and
    doc.model.hint:find("LEFT / RIGHT") ~= nil and #live("cctv-prompt") == 0 and CrystalPalace.cctvViewing == true, doc and doc.model)
view({ op = "show", n = 1, of = #CAMS, seq = 1, away = false })
H.run(H.now + 100)
local c1 = CAMS[1]
local made = CAM.cams[1]
local shown = lastAsk("crystal_palace:cctv:shown")
if NOCAM then
    check("r28b.2 cctv client (no scripted cameras): the server is told the camera could not be shown, and why",
        shown and shown[1] == 1 and shown[2] == false and tostring(shown[3]):find("no scripted cameras") ~= nil, shown)
    view({ op = "close", why = "their game could not show it" })
    H.run(H.now + 100)
    check("r28b.2 cctv client (no scripted cameras): the close gives the avatar back and takes the overlay down",
        puppet.visible == true and doc and not doc.shown and CrystalPalace.cctvViewing == false)
    check("r28b.2 cctv client: no errors", (H.errors or 0) == 0, H.errors)
    return results
end
local h = math.rad(c1.yaw)
local p_ = math.rad(c1.pitch)
check("r28b.2 cctv client: show: a scripted camera at CAM01's lens looking along its view (yaw, pitch), its field of view, taken as a cut",
    made and made.position.x == c1.x and made.position.z == c1.z and made.fov == c1.fov and
    math.abs(made.lookAt.x - (c1.x - math.sin(h) * math.cos(p_) * 20)) < 1e-6 and
    math.abs(made.lookAt.z - (c1.z + math.sin(p_) * 20)) < 1e-6 and CAM.active == 1 and CAM.calls[#CAM.calls].name == "activate"
    and CAM.calls[#CAM.calls].args[2].blendMs == 0, made)
check("r28b.2 cctv client: the server is told it shows (seq 1, true) with how far the body is from the lens",
    shown and shown[1] == 1 and shown[2] == true and tostring(shown[4]):find("the body %d+ m from the lens") ~= nil, shown)
check("r28b.2 cctv client: the overlay: LIVE, CAM01, its name and area, 1 / N", doc.model.state == "LIVE" and doc.model.cam == "CAM01"
    and doc.model.name == string.upper(c1.name) and doc.model.idx == ("1 / %d"):format(#CAMS) and doc.model.moving == false, doc.model)
H.run(H.now + 5200)
check("r28b.2 cctv client: the clock runs on the overlay", doc.model.clock == "00:05", doc.model.clock)
-- the keys while watching
press("cp_cctv_next")
H.run(H.now + 300)
press("cp_cctv_prev")
H.run(H.now + 300)
press("cp_cctv_leave")
H.run(H.now + 300)
check("r28b.2 cctv client: watching: RIGHT asks next, LEFT previous, BACKSPACE leave",
    countAsks("crystal_palace:cctv:ask", "next") == 1 and countAsks("crystal_palace:cctv:ask", "prev") == 1 and
    countAsks("crystal_palace:cctv:ask", "leave") == 1)
-- a camera on the Sky Port too: the same scripted camera moved and re-aimed, no new one
view({ op = "show", n = 2, of = #CAMS, seq = 2, away = false })
H.run(H.now + 100)
check("r28b.2 cctv client: the next camera: the same scripted camera moved and re-aimed (no second one)",
    CAM.n == 1 and CAM.cams[1].position.x == CAMS[2].x and CAM.active == 1 and lastAsk("crystal_palace:cctv:shown")[1] == 2)
-- a far camera: the server says the body moves; the camera is let go first (no loss reported), then shown at the spot
local sg = camId("CAM07")
view({ op = "moving", n = sg, of = #CAMS, seq = 3 })
H.run(H.now + 600)
check("r28b.2 cctv client: moving: the camera let go before the body moves (not reported as lost), CONNECTING on the overlay",
    CAM.active == nil and countAsks("crystal_palace:cctv:shown") == 2 and doc.model.moving == true and doc.model.cam == "CAM07")
-- shown while the body is still far: Open77 refuses (250 m): the server is told
view({ op = "show", n = sg, of = #CAMS, seq = 4, away = true })
H.run(H.now + 100)
shown = lastAsk("crystal_palace:cctv:shown")
check("r28b.2 cctv client: a camera the platform refuses (more than 250 m from the body): the server is told why",
    shown[1] == 4 and shown[2] == false and tostring(shown[3]):find("activate: invalid_argument") ~= nil, shown)
-- the body by the camera now: shown; a refusal while a perspective change is in flight is retried
local b = CAMS[sg].body
stand(b.x, b.y, b.z)
CAM.refuse = { "camera_unavailable", "camera_unavailable" }
view({ op = "show", n = sg, of = #CAMS, seq = 5, away = true })
H.run(H.now + 1000)
shown = lastAsk("crystal_palace:cctv:shown")
check("r28b.2 cctv client: by the camera: shown (after two 'camera_unavailable' a moment apart), the server told",
    shown[1] == 5 and shown[2] == true and CAM.active ~= nil and CAM.cams[CAM.active].position.x == CAMS[sg].x, shown)
-- another resource takes the view: the server is told it was lost
CAM.holder, CAM.active = "opx_infinity", 99
H.run(H.now + 700)
shown = lastAsk("crystal_palace:cctv:shown")
check("r28b.2 cctv client: another resource takes the view: the server is told (lost, who holds it now)",
    shown[2] == "lost" and tostring(shown[3]):find("held by opx_infinity") ~= nil and H.find("the view was taken from CAM07") ~= nil, shown)
CAM.holder, CAM.active = nil, nil
-- the server closes the view: the camera let go, the avatar back, the overlay down, area names back
view({ op = "close", why = "they left (key)" })
H.run(H.now + 100)
check("r28b.2 cctv client: close: the avatar shown again, the overlay down, the view flag off, logged",
    puppet.visible == true and not doc.shown and CrystalPalace.cctvViewing == false and
    H.find("cctv: view closed %(they left %(key%)%): 3 camera%(s%) shown this session, 1 refused, 1 lost") ~= nil,
    (select(2, H.find("view closed"))))
-- in front of the screens again: the prompt comes back
stand(sx + nx * 1.2, sy + ny * 1.2, sz - 2.135)     -- the dome's floor (r29: 25 m higher), 2.135 m under the screens
H.run(H.now + 600)
check("r28b.2 cctv client: back at the screens after leaving: the prompt again", #live("cctv-prompt") == 1)

-- r36: the maintenance level's security office -- its camera wall's six screens have their own prompt, in the level
check("r36 cctv client: the maintenance wall: six screens (CCTV 7..12) facing into the security office (+x), in sector MT",
    mk == 6 and math.abs(mnx - 1) < 1e-6 and (select(2, CrystalPalace.describe({ x = mx + 1.5, y = my, z = mz - 1.4 })) or {}).id == "MT",
    { mk, mnx, mny })
local nPrompts = nAnchors
stand(mx + mnx * 2.5, my + mny * 2.5, mz - 1.4)     -- the level's floor (MT_Z): the screens' middle is 1.4 m over it
H.run(H.now + 600)
local pm = live("cctv-prompt")[1]
check("r36 cctv client: 2.5 m in front of the maintenance camera wall: the prompt shows there (Watch the CCTV, E), the dome's gone",
    #live("cctv-prompt") == 1 and pm and nAnchors == nPrompts + 1 and math.abs(pm.opts.position.x - (mx + 0.6)) < 0.01 and
    math.abs(pm.opts.position.y - my) < 0.01 and math.abs(pm.opts.position.z - (mz - 0.75)) < 0.01 and
    pm.opts.presentation.sublabel == #CAMS .. " cameras round the palace, live", pm and pm.opts)
local before = countAsks("crystal_palace:cctv:ask", "start")
press("cp_cctv_watch")
check("r36 cctv client: E at the maintenance wall asks the server to start the CCTV view",
    countAsks("crystal_palace:cctv:ask", "start") == before + 1)
H.run(H.now + 300)
-- the same spot one floor up (out of the level's sector, 3 m over its z range): no prompt
stand(mx + mnx * 2.5, my + mny * 2.5, mz - 1.4 + 4.0)
H.run(H.now + 600)
check("r36 cctv client: off the maintenance level (4 m up): no prompt", #live("cctv-prompt") == 0)
-- across the level, 8 m from the wall: no prompt
stand(mx + mnx * 8.0, my + mny * 8.0, mz - 1.4)
H.run(H.now + 600)
check("r36 cctv client: 8 m from the maintenance wall: no prompt", #live("cctv-prompt") == 0)
-- r41: the VANTA//OS consoles stand in front of the CCTV walls; at a console the CCTV's prompt and E stand back
local vst = (CrystalPalace.layout.vantaos or {}).stations or {}
check("r41 cctv client: the layout's five VANTA//OS consoles are known here (the monitoring office's four, the security desk's)",
    #vst == 5 and type(CrystalPalace.cctvAtConsole) == "function", #vst)
local function front(st)
    local r = math.rad(st.yaw)
    return st.x - math.sin(r) * 1.6, st.y + math.cos(r) * 1.6, st.z
end
local sec
for _, st in ipairs(vst) do if st.id == "palace_security_1" then sec = st end end
local fx, fy, fz = front(sec)
local d41 = math.sqrt((fx - (mx + mnx * 0.6)) ^ 2 + (fy - (my + mny * 0.6)) ^ 2)
check(("r41 cctv client: the security desk's console front is %.2f m from the maintenance wall's prompt: inside its 6 m, where E started the CCTV too"):format(d41),
    d41 < 6.0 and d41 > 2.7, { fx, fy })
stand(fx, fy, fz)
H.run(H.now + 600)
local b41 = countAsks("crystal_palace:cctv:ask", "start")
press("cp_cctv_watch")
check("r41 cctv client: at the security desk's VANTA//OS console: no CCTV prompt, and E asks the CCTV nothing (the console's own prompt answers E)",
    #live("cctv-prompt") == 0 and countAsks("crystal_palace:cctv:ask", "start") == b41)
stand(fx - 2.0 * mnx, fy - 2.0 * mny, fz)          -- 2 m nearer the wall: still within the console's 2.6 m
H.run(H.now + 600)
press("cp_cctv_watch")
check("r41 cctv client: 2 m from the console's front towards the wall: still the console's", #live("cctv-prompt") == 0 and
    countAsks("crystal_palace:cctv:ask", "start") == b41)
stand(mx + mnx * 2.0, my + mny * 2.0, mz - 1.4)    -- 2 m in front of the wall: the CCTV's again
H.run(H.now + 600)
press("cp_cctv_watch")
check(("r41 cctv client: 2 m in front of the maintenance wall (%.2f m from the console's front): the CCTV's prompt is back and E starts it"):format(
    math.sqrt((mx + mnx * 2.0 - fx) ^ 2 + (my + mny * 2.0 - fy) ^ 2)),
    #live("cctv-prompt") == 1 and countAsks("crystal_palace:cctv:ask", "start") == b41 + 1)
H.run(H.now + 300)
local dome41, bad41 = 0, {}
for _, st in ipairs(vst) do
    if st.id ~= "palace_security_1" then
        local x, y, z = front(st)
        stand(x, y, z)
        H.run(H.now + 600)
        local n0 = countAsks("crystal_palace:cctv:ask", "start")
        press("cp_cctv_watch")
        if #live("cctv-prompt") == 0 and countAsks("crystal_palace:cctv:ask", "start") == n0 then dome41 = dome41 + 1 else bad41[#bad41 + 1] = st.id end
    end
end
check("r41 cctv client: at each of the monitoring office's four consoles (3.7 to 5.8 m from the dome wall's prompt): no CCTV prompt, E asks nothing",
    dome41 == 4, bad41)
stand(sx + nx * 0.8, sy + ny * 0.8, sz - 2.135)
H.run(H.now + 600)
check("r41 cctv client: at the dome's wall itself the CCTV's prompt still shows", #live("cctv-prompt") == 1)
-- r45: "Watch live" in the palace program of a VANTA//OS console
do
    local used = 0
    AddEventHandler("open77_vantaos:use", function() used = used + 1 end)
    local con
    for _, st in ipairs(vst) do if st.id == "palace_monitoring_3" then con = st end end
    local x, y, z = front(con)
    stand(x, y, z)
    H.run(H.now + 600)
    local n0 = countAsks("crystal_palace:cctv:ask", "start")
    TriggerEvent("open77_vantaos:camera", "CAM11", con.id)
    H.run(H.now + 50)
    check("r45 cctv client: a camera picked on a console: the server is asked for it", countAsks("crystal_palace:cctv:ask", "start") == n0 + 1)
    H.deliver("crystal_palace:cctv:view", 0, { op = "open", n = 11, of = #CAMS })
    H.deliver("crystal_palace:cctv:view", 0, { op = "show", n = 11, seq = 901 })
    H.run(H.now + 9000)
    check("r45 cctv client: while the camera shows, nobody is put back at the console", used == 0, used)
    stand(x + 60.0, y, z)                              -- the body is by the camera; the server brings it back a moment after the close
    H.deliver("crystal_palace:cctv:view", 0, { op = "close", why = "they left (key)" })
    H.run(H.now + 1500)
    check("r45 cctv client: the view closed, the body not back yet: it waits", used == 0, used)
    stand(x, y, z)
    H.run(H.now + 1200)
    check("r45 cctv client: back at the desk: the console opens again, once", used == 1, used)
    H.run(H.now + 8000)
    check("r45 cctv client: ... and only once", used == 1, used)
    TriggerEvent("open77_vantaos:camera", "CAM05", con.id)     -- refused by the server: no view comes
    H.run(H.now + 7000)
    check("r45 cctv client: no view within 6 s (refused): back at the console", used == 2, used)
    TriggerEvent("open77_vantaos:camera", "CAM05", con.id)
    stand(x + 60.0, y, z)
    H.run(H.now + 14000)
    check("r45 cctv client: not back at the desk in time: left alone (logged)", used == 2 and H.find("cctv: not back at the console in time") ~= nil, used)
end
check("r28b.2 cctv client: no errors", (H.errors or 0) == 0, H.errors)
return results
end
return T
