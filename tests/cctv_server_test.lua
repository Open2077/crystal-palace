-- crystal_palace server: the palace's CCTV (server/cctv.lua, r28b) -- cameras round the palace, live on six screens of
-- the Head Admin Dome's video wall (r36: and six on the maintenance level's security office's camera wall) through Open77's open77_remote_camera service. Run by run_tests.py after harness.lua,
-- shared/station.lua and shared/config.lua, with server/main.lua, server/monitor.lua and server/cctv.lua.
-- The service is a stand-in that keeps records the way the real one does (cameras, screens, grants; a screen's viewers
-- are the granted players within its radius) and records every call. CCTV_MODE = "missing": the service is not on the
-- server at first (it comes up later).
local cfg = CrystalPalace.config
local L = CrystalPalace.layout
local P = {}             -- playerId -> { pos = {x,y,z}, bucket = n }
local notes = {}
local allowedPerms = {}
local MISSING = CCTV_MODE == "missing"
local svcState = MISSING and "missing" or "running"

-- ------------------------------------------------------------------ the service stand-in
local SVC = { calls = {}, cams = {}, screens = {}, serial = 0 }
local function rec(name, ...) SVC.calls[#SVC.calls + 1] = { name = name, args = table.pack(...), at = H.now } end
local function sid() SVC.serial = SVC.serial + 1 return SVC.serial end
local API = {}
function API.create(d)
    rec("create", d)
    if type(d) ~= "table" or type(d.key) ~= "string" or type(d.position) ~= "table" or type(d.bucket) ~= "number" then
        return nil, "invalid_description"
    end
    for _, c in pairs(SVC.cams) do if c.key == d.key then return nil, "duplicate_key" end end
    local c = { id = sid(), key = d.key, position = d.position, rotation = d.rotation, fov = d.fov, range = d.range,
                bucket = d.bucket, grants = {} }
    SVC.cams[c.id] = c
    return { id = c.id, key = c.key, bucket = c.bucket }
end
function API.remove(id) rec("remove", id) if not SVC.cams[id] then return false, "not_found" end SVC.cams[id] = nil return true end
function API.setAccess(id, player, actions)
    rec("setAccess", id, player, actions)
    local c = SVC.cams[id]
    if not c then return false, "not_found" end
    c.grants[player] = actions.view == true or nil
    return true
end
function API.createScreen(camId, placement)
    rec("createScreen", camId, placement)
    if not SVC.cams[camId] then return nil, "not_found" end
    local s = { id = sid(), cameraId = camId, placement = placement }
    SVC.screens[s.id] = s
    return s.id
end
function API.updateScreen(id, patch)
    rec("updateScreen", id, patch)
    local s = SVC.screens[id]
    if not s then return false, "not_found" end
    if patch.cameraId then
        if not SVC.cams[patch.cameraId] then return false, "not_found" end
        s.cameraId = patch.cameraId
    end
    return true
end
function API.removeScreen(id) rec("removeScreen", id) if not SVC.screens[id] then return false, "not_found" end SVC.screens[id] = nil return true end
function API.getScreen(id)
    local s = SVC.screens[id]
    if not s then return nil, "not_found" end
    local viewers, c = {}, SVC.cams[s.cameraId]
    for pid, p in pairs(P) do
        local dx, dy, dz = p.pos.x - s.placement.position.x, p.pos.y - s.placement.position.y, p.pos.z - s.placement.position.z
        if c and c.grants[pid] and p.bucket == c.bucket then
            if dx * dx + dy * dy + dz * dz <= s.placement.radius ^ 2 then
                viewers[#viewers + 1] = { playerId = pid, state = "active" }
            else
                viewers[#viewers + 1] = { playerId = pid, state = "unavailable", reason = "out_of_range" }
            end
        end
    end
    table.sort(viewers, function(a, b) return a.playerId < b.playerId end)
    return { id = s.id, cameraId = s.cameraId, placement = s.placement, viewers = viewers }
end
function GetResourceState(name)
    if name == "open77_remote_camera" then return svcState end
    return "missing"
end

Open77 = {
    ready = { isReady = function(id) return P[id] ~= nil end },
    time = { unix = function() return 1795000000 + H.now / 1000 end },
    players = {
        position = function(id)
            local p = P[id]
            if not p then return nil end
            return { x = p.pos.x, y = p.pos.y, z = p.pos.z, bucket = p.bucket }
        end,
        positions = function()
            local out = {}
            for id, p in pairs(P) do out[id] = { x = p.pos.x, y = p.pos.y, z = p.pos.z, bucket = p.bucket } end
            return out
        end,
        get = function(id)
            local p = P[id]
            if not p then return nil end
            return { id = id, name = "Officer " .. id, position = { x = p.pos.x, y = p.pos.y, z = p.pos.z } }
        end,
        teleport = function() return nil, "not in this test" end,
    },
    routingBuckets = {
        getPlayer = function(id) return P[id] and P[id].bucket or nil end,
        setPlayer = function(id, b) if not P[id] then return false, "invalid_player" end P[id].bucket = b return true end,
    },
    notifications = { send = function(id, n) notes[id] = notes[id] or {} table.insert(notes[id], n.message) return 1 end },
    acl = { isAllowed = function(id, perm) return allowedPerms[id] ~= nil and allowedPerms[id][perm] == true end },
    environment = { setTime = function() return nil, "environment_unavailable" end },
    exports = {
        callSync = function(resource, name, ...)
            if resource ~= "open77_remote_camera" or svcState ~= "running" then error("resource_not_running: " .. tostring(resource)) end
            local f = API[name]
            if not f then error("no export " .. tostring(name)) end
            return f(...)
        end,
    },
}
function TriggerClientEvent(name, target, payload)
    table.insert(H.sent, { name = name, to = target, payload = payload, at = H.now })
    return true
end

local T = {}
function T.run()
local results = {}
local function check(name, cond, detail)
    results[#results + 1] = { name = name, ok = cond and true or false, detail = detail }
end
local function calls(name, since)
    local out = {}
    for i = (since or 0) + 1, #SVC.calls do if SVC.calls[i].name == name then out[#out + 1] = SVC.calls[i] end end
    return out
end
local CC = L.cctv
local NC, NS = #CC.cameras, #CC.screens
local function lastNote(pid) local n = notes[pid] or {} return n[#n] end
-- a spot in the monitoring office (T2M) and one on the Sky Deck (T1)
local function at(id) local p = L.points[id] or L.points.station return { x = p.x, y = p.y, z = p.z } end
local MO = L.monitorDesks[2] or L.monitorDesks[1]
local DOME = { x = MO.x, y = MO.y, z = MO.z + 0.05 }
local DECK = { x = -15000.0, y = 10470.0, z = 15416.05 }

-- r36: two walls -- the dome's (screens 1..6) and the maintenance level's security office's (7..12)
local WALLN = {}
for _, s in ipairs(CC.screens) do WALLN[s.wall or "dome"] = (WALLN[s.wall or "dome"] or 0) + 1 end
check("r28b cctv: the station list has the cameras round the palace (at least 12, in distinct sectors) and twelve wall "
    .. "screens (r36: the dome's six, the maintenance level's six)",
    NC >= 12 and NS == 12 and WALLN.dome == 6 and WALLN.maintenance == 6 and CC.screens[1].wall == "dome" and
    CC.screens[7].wall == "maintenance", { NC, NS, WALLN })

if MISSING then
    H.run(H.now + 20000)
    check("r28b cctv (no service yet): nothing is created, the reason is logged",
        #SVC.calls == 0 and H.find("cctv: setting up FAILED: open77_remote_camera is missing") ~= nil)
    svcState = "running"
    TriggerEvent("onResourceStart", "open77_remote_camera")
    H.run(H.now + 1000)
    check("r28b cctv (no service yet): when the service starts, the cameras and screens are made",
        #calls("create") == NC and #calls("createScreen") == NS and H.find("cctv: open77_remote_camera started") ~= nil)
    check("r28b cctv (no service yet): no errors", (H.errors or 0) == 0, H.errors)
    return results
end

H.run(H.now + 3000)
local cr, sc = calls("create"), calls("createScreen")
local okCams = #cr == NC
for i, c in ipairs(cr) do
    local d, cam = c.args[1], CC.cameras[i]
    okCams = okCams and d.key == "cp_" .. cam.id:lower() and d.bucket == cfg.bucket and d.position.x == cam.x and
        d.position.z == cam.z and d.rotation.yaw == cam.yaw and d.rotation.pitch == cam.pitch and d.fov == cam.fov
end
check("r28b cctv: one render camera per palace camera at its lens (key cp_<id>, the palace's bucket, yaw, pitch, fov)", okCams,
    cr[1] and cr[1].args[1])
local okScr = #sc == NS
for i, c in ipairs(sc) do
    local pl, s = c.args[2], CC.screens[i]
    local yaw = math.deg(math.atan(s.nx, -s.ny))
    okScr = okScr and pl.model == "surface" and pl.access == "granted" and math.abs(pl.width - s.w) < 1e-9 and
        math.abs(pl.position.x - (s.x + s.nx * 0.02)) < 1e-6 and math.abs(pl.rotation.yaw - yaw) < 1e-6 and
        math.abs(pl.rotation.pitch) < 1e-9 and pl.radius == cfg.cctv.screenRadius     -- (r36: its camera: first[] below)
end
-- the screens start on cameras in turn: the dome's on 1..6, the maintenance level's from the middle of the list on
local first = {}
for i, c in ipairs(sc) do first[i] = c.args[1] end
local M0 = 1 + math.floor(NC / 2)
check("r28b cctv: a frameless panel over each of the walls' twelve CCTV screens (2 cm in front, facing the room, granted "
    .. "access): the dome's on cameras 1..6, the maintenance level's on the next six from the middle of the list",
    okScr and first[1] == 1 and first[6] == 6 and first[7] == M0 and first[12] == M0 + 5, { first, sc[1] and sc[1].args[2] })
check("r28b cctv: the setup is logged (cameras made, the screens and what they show, the walls)",
    H.find("cctv: set up %(start%) with open77_remote_camera: " .. NC .. " of " .. NC .. " camera%(s%) made; 12 of 12 screen%(s%) "
        .. "on the video walls %(dome 1%.%.6, maintenance 7%.%.12%)") ~= nil,
    (select(2, H.find("cctv: set up"))))

-- nobody watching: the wall holds still
local n0 = #SVC.calls
H.run(H.now + 65000)
check("r28b cctv: nobody in the dome: no grants, the wall holds still (no moves)", #calls("updateScreen", n0) == 0 and
    #calls("setAccess", n0) == 0)

-- a staff member walks into the monitoring office: every camera granted
allowedPerms[1] = { ["crystal_palace.staff"] = true }
P[1] = { pos = DOME, bucket = cfg.bucket }
local n1 = #SVC.calls
H.run(H.now + 1500)
local grants = calls("setAccess", n1)
local allYes = #grants == NC
for _, g in ipairs(grants) do allYes = allYes and g.args[2] == 1 and g.args[3].view == true end
check("r28b cctv: staff in the dome: a grant for every camera, logged with the sector and the permission", allYes and
    H.find("cctv: player 1 %(Officer 1%) in the dome %(T2M%), staff %(crystal_palace.staff%): " .. NC .. " camera grant%(s%)") ~= nil,
    { #grants, (select(2, H.find("cctv: player 1"))) })

-- a guest in the dome (the guard would walk them out): no grants
P[2] = { pos = { x = DOME.x + 1, y = DOME.y, z = DOME.z }, bucket = cfg.bucket }
local n2 = #SVC.calls
H.run(H.now + 1500)
local g2 = 0
for _, g in ipairs(calls("setAccess", n2)) do if g.args[2] == 2 then g2 = g2 + 1 end end
check("r28b cctv: a guest in the dome gets no grant", g2 == 0)
P[2] = nil

-- while staff watch, one screen moves on every cycleMs, to a camera not on the wall
local n3 = #SVC.calls
H.run(H.now + 6 * (cfg.cctv.cycleMs or 10000) + 500)
local mv = calls("updateScreen", n3)
-- each wall's cameras (the screens were made in order: the dome's six first)
local function wallCams(a, b)
    local ids_ = {}
    for sidv in pairs(SVC.screens) do ids_[#ids_ + 1] = sidv end
    table.sort(ids_)
    local out = {}
    for k = a, b do out[#out + 1] = SVC.screens[ids_[k]] and SVC.screens[ids_[k]].cameraId end
    table.sort(out)
    return out
end
local function dups(t) for i = 2, #t do if t[i] == t[i - 1] then return true end end return false end
local domeCams, mtCams = wallCams(1, 6), wallCams(7, 12)
check("r28b cctv: while staff watch, a screen of each wall moves on every cycle (twelve in a minute), each to a camera not "
    .. "on its wall: the dome's moved on to 7..12",
    #mv == 12 and not dups(domeCams) and not dups(mtCams) and domeCams[1] == 7 and domeCams[6] == 12, { #mv, domeCams, mtCams })
check("r28b cctv: each move is logged (screen, from, to)", H.find("cctv: screen 1: CAM01 .- %-> CAM07 .- %(cycle%)") ~= nil,
    (select(2, H.find("cctv: screen 1:"))))

-- each viewer's game as the service sees it, every minute while anyone watches
check("r28b cctv: every minute while staff watch: the wall and each viewer's screens (drawn or why not)",
    H.find("cctv: on, open77_remote_camera running; " .. NC .. " camera%(s%), 12 screen%(s%)") ~= nil and
    H.find("cctv:   player 1: 1 active, 2 active, 3 active, 4 active, 5 active, 6 active") ~= nil,
    (select(2, H.find("cctv:   player 1"))))

-- pinning at the desks: staff in the dome pin a camera to a screen; the cycle leaves that screen alone
H.command("cp_cctv", 1, { "pin", "3", "2" })
H.run(H.now + 300)
local function screenCam(n)                -- the camera on wall screen n, as the service has it (screens made in order)
    local ids = {}
    for sidv in pairs(SVC.screens) do ids[#ids + 1] = sidv end
    table.sort(ids)
    local s = SVC.screens[ids[n]]
    return s and s.cameraId
end
check("r28b cctv: /cp_cctv pin 3 2 (staff in the dome): screen 2 shows camera 3, logged",
    screenCam(2) == 3 and H.find("cctv: screen 2 pinned to CAM03") ~= nil, { screenCam(2), (select(2, H.find("pinned"))) })
local n4 = #SVC.calls
H.run(H.now + 12 * (cfg.cctv.cycleMs or 10000))
local moved2 = false
local ids = {}
for sidv in pairs(SVC.screens) do ids[#ids + 1] = sidv end
table.sort(ids)
for _, c in ipairs(calls("updateScreen", n4)) do if c.args[1] == ids[2] then moved2 = true end end
check("r28b cctv: a pinned screen is left alone by the cycle (two minutes)", not moved2 and screenCam(2) == 3)
H.command("cp_cctv", 1, { "unpin", "2" })
local n5 = #SVC.calls
H.run(H.now + 7 * (cfg.cctv.cycleMs or 10000))
moved2 = false
for _, c in ipairs(calls("updateScreen", n5)) do if c.args[1] == ids[2] then moved2 = true end end
check("r28b cctv: /cp_cctv unpin 2: it cycles again", moved2)

-- the command is for staff in the dome (pin, list) and operators: a guest, or staff away from the dome, is refused
P[3] = { pos = DECK, bucket = cfg.bucket }
allowedPerms[3] = { ["crystal_palace.staff"] = true }
H.command("cp_cctv", 3, { "pin", "1" })
H.run(H.now + 300)
check("r28b cctv: staff away from the dome cannot pin (refused, logged)", H.find("cctv: player 3 typed /cp_cctv pin: refused %(not in the dome%)") ~= nil and
    lastNote(3) ~= nil and lastNote(3):find("Head Admin Dome") ~= nil, lastNote(3))
P[3] = nil

-- the staff member leaves the dome: every grant taken back
local n6 = #SVC.calls
P[1].pos = DECK
H.run(H.now + 1500)
local revoked = calls("setAccess", n6)
local allNo = #revoked == NC
for _, g in ipairs(revoked) do allNo = allNo and g.args[3].view == false end
check("r28b cctv: leaving the dome takes every grant back (logged with how long they watched)", allNo and
    H.find("cctv: player 1 %(Officer 1%) left the dome after %d+ s: " .. NC .. " grant%(s%) taken back") ~= nil,
    (select(2, H.find("left the dome"))))
local n7 = #SVC.calls
H.run(H.now + 30000)
check("r28b cctv: nobody watching again: the wall holds still", #calls("updateScreen", n7) == 0)

-- back in, then dropped: grants go with them
P[1].pos = DOME
H.run(H.now + 1500)
local n8 = #SVC.calls
for _, fn in ipairs(H.handlers["playerDropped"] or {}) do source = 1 fn("quit") end
P[1] = nil
H.run(H.now + 1500)
local dropped = 0
for _, g in ipairs(calls("setAccess", n8)) do if g.args[2] == 1 and g.args[3].view == false then dropped = dropped + 1 end end
check("r28b cctv: a staff member who drops in the dome loses the grants", dropped == NC and
    H.find("cctv: player 1 dropped after") ~= nil, dropped)

-- the service restarts: everything it held is gone; set up again, viewers granted again
allowedPerms[4] = { ["crystal_palace.admin"] = true }
P[4] = { pos = DOME, bucket = cfg.bucket }
H.run(H.now + 1500)
svcState = "stopped"
SVC.cams, SVC.screens = {}, {}
TriggerEvent("onResourceStop", "open77_remote_camera", "restart")
H.run(H.now + 500)
svcState = "running"
local n9 = #SVC.calls
TriggerEvent("onResourceStart", "open77_remote_camera")
H.run(H.now + 1500)
local regrant = 0
for _, g in ipairs(calls("setAccess", n9)) do if g.args[2] == 4 and g.args[3].view == true then regrant = regrant + 1 end end
check("r28b cctv: the service restarts: the cameras and screens are made again, the staff in the dome granted again",
    #calls("create", n9) == NC and #calls("createScreen", n9) == NS and regrant == NC and
    H.find("cctv: open77_remote_camera stopped %(restart%)") ~= nil, { #calls("create", n9), regrant })

-- /cp_cctv off (an operator): the screens and cameras go, the grants too; on: back
allowedPerms[5] = { ["command.cp_cctv"] = true }
local n10 = #SVC.calls
H.command("cp_cctv", 5, { "off" })
H.run(H.now + 1500)
check("r28b cctv: /cp_cctv off (operator): screens and cameras removed, grants taken back",
    #calls("removeScreen", n10) == NS and #calls("remove", n10) == NC and H.find("cctv: CCTV turned off by player 5") ~= nil)
local n11 = #SVC.calls
H.command("cp_cctv", 5, { "on" })
H.run(H.now + 2500)
check("r28b cctv: /cp_cctv on: set up again, the watcher granted again", #calls("create", n11) == NC and #calls("createScreen", n11) == NS)

-- the live staff monitor's view of the wall
local wall = CrystalPalace.cctvWall()
check("r28b cctv: the live staff monitor gets the walls: twelve screens with their camera's id and name and their wall",
    #wall == 12 and type(wall[1].name) == "string" and wall[1].name ~= "" and wall[1].cam:match("^CAM%d%d$") ~= nil and
    wall[1].wall == "dome" and wall[7].wall == "maintenance", wall[1])

-- r28b.1: the loop breaker. A game that cannot draw a remote camera has each screen's binding removed the moment it is
-- made and the camera service presents it again at once: its game answers in a loop (present-lost, failed results) until
-- the server drops it for flooding. The CCTV counts those answers per game and takes the grants back.
local function grantsTo(pid, since, view)
    local k = 0
    for _, g in ipairs(calls("setAccess", since)) do if g.args[2] == pid and g.args[3].view == view then k = k + 1 end end
    return k
end
local function storm(pid, n)                -- n answers at once, as the loop sends them: mostly lost, some failed
    for k = 1, n do
        H.deliver("open77:remoteCamera:present-lost", pid, 100 + (k % 6))
        if k % 4 == 0 then H.deliver("open77:remoteCamera:present-result", pid, 100 + (k % 6), 500 + k, false, "binding_timeout") end
    end
end
check("r28b.1 cctv: the start line names the loop breaker and its limit",
    H.find("cctv: on %-%- " .. NC .. " camera%(s%): .*; loop breaker on %(more than 24 answers from one game in 1000 ms%)") ~= nil,
    (select(2, H.find("loop breaker"))))
allowedPerms[6] = { ["crystal_palace.staff"] = true }
P[6] = { pos = { x = DOME.x + 0.5, y = DOME.y, z = DOME.z }, bucket = cfg.bucket }
local n12 = #SVC.calls
H.run(H.now + 1500)
check("r28b.1 cctv: a staff member walks in: granted every camera", grantsTo(6, n12, true) == NC, grantsTo(6, n12, true))
-- a working game: six answers as it walks in, then one each time a screen moves on -- nothing broken
for i = 1, 6 do H.deliver("open77:remoteCamera:present-result", 6, 100 + i, i, true) end
H.run(H.now + 15000)
H.deliver("open77:remoteCamera:present-result", 6, 101, 7, true)
H.run(H.now + 500)
check("r28b.1 cctv: a working game's answers (six as it walks in, one per move) break nothing",
    H.find("LOOP BROKEN for player 6") == nil and grantsTo(6, n12, false) == 0)
-- the broken game: 40 answers at once
local n13 = #SVC.calls
storm(6, 40)
H.run(H.now + 100)
local brk = select(2, H.find("cctv: LOOP BROKEN for player 6"))
check("r28b.1 cctv: a game that answers the camera service in a loop has every grant taken back at once (within the burst)",
    grantsTo(6, n13, false) == NC and brk ~= nil, { grantsTo(6, n13, false), brk })
check("r28b.1 cctv: ... logged with the counts and the reasons its game gave, the player told",
    brk ~= nil and brk:find("its game answered the camera service 25 times in %d+ ms %(%d+ binding%(s%) lost, %d+ failed, %d+ ok%); the reasons it gave: binding_timeout x%d+") ~= nil
    and brk:find(NC .. " grant%(s%) taken back after") ~= nil and brk:find("/cp_cctv clear 6 to try again") ~= nil and
    lastNote(6) ~= nil and lastNote(6):find("feeds are off for your game") ~= nil and lastNote(6):find("Press E at the CCTV screens to watch the cameras full screen") ~= nil, { brk, lastNote(6) })
-- still in the dome, the loop's answers still arriving: not granted again, nothing logged twice
local n14 = #SVC.calls
storm(6, 30)
H.run(H.now + 5000)
check("r28b.1 cctv: still in the dome, the rest of the burst arriving: not granted again, broken once",
    grantsTo(6, n14, true) == 0 and H.count("LOOP BROKEN for player 6") == 1, H.count("LOOP BROKEN for player 6"))
-- out and back in: not given the feeds, said once
P[6].pos = DECK
H.run(H.now + 1500)
P[6].pos = { x = DOME.x + 0.5, y = DOME.y, z = DOME.z }
H.run(H.now + 3500)
check("r28b.1 cctv: back in the dome later: not given the feeds, logged once with why",
    grantsTo(6, n14, true) == 0 and H.count("cctv: player 6 %(Officer 6%) in the dome %(T2M%): not given the feeds %-%- its game looped") == 1,
    (select(2, H.find("not given the feeds"))))
-- the status line counts the loop and names the game kept off
H.command("cp_cctv", 5, { "status" })
H.run(H.now + 300)
check("r28b.1 cctv: /cp_cctv status counts the answers and the loops and names the game kept off",
    H.find("1 loop%(s%) broken; kept off the feeds this session: player 6 %(") ~= nil, (select(2, H.find("loop%(s%) broken"))))
-- an operator lets it try again: granted at the next look
local n15 = #SVC.calls
H.command("cp_cctv", 5, { "clear", "6" })
H.run(H.now + 1500)
check("r28b.1 cctv: /cp_cctv clear 6 (operator): that game is granted again at the next look",
    grantsTo(6, n15, true) == NC and H.find("cctv: 1 game%(s%) may have the feeds again %(6%)") ~= nil, grantsTo(6, n15, true))
-- the loop again, then the player leaves: the block goes with them
storm(6, 30)
H.run(H.now + 200)
for _, fn in ipairs(H.handlers["playerDropped"] or {}) do source = 6 fn("quit") end
P[6] = nil
H.run(H.now + 500)
check("r28b.1 cctv: a second loop is broken too; leaving lifts the block (a new game may try again)",
    H.count("LOOP BROKEN for player 6") == 2 and H.find("cctv: player 6 left: the block on their game's feeds is lifted") ~= nil)
-- answers from a game that holds no grants (another resource's screens, a guest) are counted, nothing is taken back
local n16 = #SVC.calls
P[7] = { pos = DECK, bucket = cfg.bucket }
storm(7, 40)
H.run(H.now + 300)
check("r28b.1 cctv: a storm from a game the CCTV gave nothing: nothing to take back, nothing broken",
    H.find("LOOP BROKEN for player 7") == nil and #calls("setAccess", n16) == 0)
P[7] = nil
check("r28b cctv: no errors", (H.errors or 0) == 0, H.errors)
return results
end
return T
