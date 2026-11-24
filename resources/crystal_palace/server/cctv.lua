-- Crystal Palace (server): the palace's CCTV (r28b, 0.21.0) -- cameras all round the palace, live on the Head Admin
-- Dome's video wall.
--
-- layout.cctv.cameras: the palace's security cameras (an indoor corpo camera on a wall or a ceiling in each area, in the
-- world package), each with the pose of its lens (position, yaw, pitch, fov). Each one is a render camera of Open77's
-- open77_remote_camera service (its server exports): a viewpoint drawn by the viewer's own game, without taking the
-- player's view. layout.cctv.screens: six screens in the middle of the monitoring office's video wall (CCTV 1..6); a
-- world panel lies over each of them showing one camera. The six cycle round all the cameras -- every cycleMs one of
-- them moves on to the next camera not on the wall, in turn -- so each screen changes every 6 x cycleMs.
--
-- Who sees them: staff (config.cctv.permissions) in the dome (config.cctv.sectors). The service draws a screen only
-- for a player who holds a grant for the camera on it and stands within the screen's radius: a staff member who walks
-- into the dome is granted every camera; the grants are taken back when they leave, drop or lose the permission. Nobody
-- else's game draws anything (a remote camera costs a game a render of the scene: only the watchers pay it; the
-- service is experimental in Open77 -- config.cctv.enabled = false, or /cp_cctv off, takes it all away).
--
-- Pinning (the operator desks): /cp_cctv pin <camera> [screen] keeps a camera on a screen (the cycle skips that
-- screen) until /cp_cctv unpin [screen | all]. Staff in the dome may pin and list; operators (command.cp_cctv) may also
-- turn the CCTV off and on, move it on and change the cycle.
-- /cp_cctv [status | list | pin <camera> [screen] | unpin [screen | all] | next | cycle <seconds> | on | off]
--
-- Logged as "[crystal_palace] cctv: ...": the service found or not (and when it comes and goes), every camera and screen
-- created (or why not), every viewer granted and taken back with the reason, every pin, a cycle line per move while
-- anyone watches, and every logEveryMs while anyone watches the wall as each viewer's game reports it (drawn, pending,
-- or why not: no slot left, out of range...).
local cfg = CrystalPalace.config
local cc = cfg.cctv or {}
local layout = CrystalPalace.layout
local log, notify = CrystalPalace.log, CrystalPalace.notify

local function num(v, d) v = tonumber(v) return v == nil and d or v end

local PROVIDER = cc.provider or "open77_remote_camera"
local COMMAND = cc.command or "cp_cctv"
local enabled = cc.enabled ~= false
local CYCLE_MS = math.max(3000, math.floor(num(cc.cycleMs, 10000)))
local ACCESS_MS = math.max(250, math.floor(num(cc.accessMs, 1000)))
local RETRY_MS = math.max(2000, math.floor(num(cc.retryMs, 15000)))
local LOG_EVERY_MS = math.max(10000, math.floor(num(cc.logEveryMs, 60000)))
local RADIUS = num(cc.screenRadius, 30.0)
local RANGE = num(cc.range, 120.0)
local MODEL = cc.model or "surface"
local DEPTH = num(cc.depthM, 0.02)
local PERMS = cc.permissions or { "crystal_palace.staff", "crystal_palace.admin", "command.cp_go" }
local SECTORS = {}
for _, id in ipairs(cc.sectors or { "T2", "T2M", "T2S" }) do SECTORS[id] = true end

local L = type(layout.cctv) == "table" and layout.cctv or {}
local CAMERAS, SCREENS = {}, {}
for i, c in ipairs(L.cameras or {}) do
    if type(c.x) == "number" and type(c.y) == "number" and type(c.z) == "number" then
        CAMERAS[#CAMERAS + 1] = { n = #CAMERAS + 1, id = tostring(c.id or ("CAM" .. i)), name = tostring(c.name or c.id or i),
                                  sector = c.sector, x = c.x, y = c.y, z = c.z, yaw = num(c.yaw, 0), pitch = num(c.pitch, 0),
                                  fov = math.max(20, math.min(110, num(c.fov, 70))) }
    end
end
for i, s in ipairs(L.screens or {}) do
    if type(s.x) == "number" and type(s.nx) == "number" then
        SCREENS[#SCREENS + 1] = { n = tonumber(s.n) or i, x = s.x, y = s.y, z = s.z, nx = s.nx, ny = s.ny, nz = num(s.nz, 0),
                                  w = num(s.w, 1.12), h = num(s.h, 0.63) }
    end
end

local function now() return GetGameTimer() end

-- ------------------------------------------------------------------ the service's calls (synchronous exports)
-- Open77's synchronous export call runs the service's function inline and raises when the call itself fails (the
-- service missing, a bad name); the service answers value or nil, reason (mutators true or false, reason).
local function call(name, ...)
    local args = table.pack(...)
    local ok, a, b = pcall(function()
        if type(Open77) == "table" and type(Open77.exports) == "table" and type(Open77.exports.callSync) == "function" then
            return Open77.exports.callSync(PROVIDER, name, table.unpack(args, 1, args.n))
        end
        local e = exports[PROVIDER]
        return e[name](e, table.unpack(args, 1, args.n))
    end)
    if not ok then return nil, "call failed: " .. tostring(a) end
    return a, b
end

local function providerState()
    if type(GetResourceState) ~= "function" then return "unknown" end
    local ok, st = pcall(GetResourceState, PROVIDER)
    return ok and tostring(st) or "unknown"
end

-- ------------------------------------------------------------------ state
local camIds = {}          -- camera n -> the service's camera id
local scrIds = {}          -- screen n -> the service's screen id
local onScreen = {}        -- screen n -> camera n
local pinned = {}          -- screen n -> true while pinned
local viewers = {}         -- playerId -> { since = ms, why = permission, sector = id }
local ready = false        -- cameras and screens made
local turn = 0             -- the screen that moves next
local lastCycle = 0        -- when a screen last moved on (the first watcher in starts the clock: no jump as they walk in)
local stats = { moves = 0, granted = 0, revoked = 0, failures = 0, setups = 0 }
local failNotes = {}

local function failed(what, why)
    stats.failures = stats.failures + 1
    local key = what .. ": " .. tostring(why)
    if failNotes[key] and now() - failNotes[key] < 60000 then return end
    failNotes[key] = now()
    log("cctv: %s FAILED: %s", what, tostring(why))
end

local function nameOf(playerId)
    local ok, read = pcall(Open77.players.get, playerId)
    local n = ok and type(read) == "table" and type(read.name) == "string" and read.name or nil
    if not n or n == "" then return "#" .. tostring(playerId) end
    return (n:gsub("[%c]", ""))
end

local function camLabel(n)
    local c = CAMERAS[n]
    return c and ("%s %s"):format(c.id, c.name) or "?"
end

-- The lens's view and the panel's pose in the service's terms. A panel's model ("surface", the frameless display) has
-- its front along its local -Y: a panel that faces along the wall's normal N has yaw atan2(N.x, -N.y) and pitch
-- asin(-N.z) (the service's placement editor does the same), and lies DEPTH in front of the screen.
local function viewOf(c)
    return { yaw = c.yaw, pitch = c.pitch, roll = 0 }
end

local function placementOf(s)
    local yaw = math.deg(math.atan(s.nx, -s.ny))
    local pitch = math.deg(math.asin(math.max(-1, math.min(1, -s.nz))))
    return { position = { x = s.x + s.nx * DEPTH, y = s.y + s.ny * DEPTH, z = s.z + s.nz * DEPTH },
             rotation = { yaw = yaw, pitch = pitch, roll = 0 }, width = s.w, height = s.h, model = MODEL,
             radius = RADIUS, access = "granted" }
end

local function grantAll(playerId, view)
    local okN, bad = 0, nil
    for n = 1, #CAMERAS do
        if camIds[n] then
            local ok, why = call("setAccess", camIds[n], playerId, { view = view })
            if ok then okN = okN + 1 else bad = bad or (camLabel(n) .. ": " .. tostring(why)) end
        end
    end
    return okN, bad
end

-- ------------------------------------------------------------------ setting up and taking down
local function teardown(why)
    if not ready and not next(camIds) then return end
    local removed = 0
    for n, id in pairs(scrIds) do
        if call("removeScreen", id) then removed = removed + 1 end
        scrIds[n] = nil
    end
    for n, id in pairs(camIds) do
        call("remove", id)
        camIds[n] = nil
    end
    ready = false
    log("cctv: taken down (%s): %d screen(s) and the cameras removed from the service; the walls' screens are dark",
        why, removed)
end

local function setup(why)
    if ready or not enabled then return ready end
    if #CAMERAS == 0 or #SCREENS == 0 then return false end
    local st = providerState()
    if st ~= "running" and st ~= "unknown" then
        failed("setting up", PROVIDER .. " is " .. st)
        return false
    end
    stats.setups = stats.setups + 1
    local made, refused = 0, {}
    for n, c in ipairs(CAMERAS) do
        if not camIds[n] then
            local snap, why2 = call("create", { key = "cp_" .. c.id:lower(), position = { x = c.x, y = c.y, z = c.z },
                                                rotation = viewOf(c), fov = c.fov, range = RANGE, bucket = cfg.bucket })
            if type(snap) == "table" and snap.id then
                camIds[n] = snap.id
                made = made + 1
            else
                refused[#refused + 1] = ("%s (%s)"):format(c.id, tostring(why2))
            end
        end
    end
    if made == 0 and not next(camIds) then
        failed("creating the cameras", table.concat(refused, "; "))
        return false
    end
    -- the screens: each starts on its own camera (1..6), the cycle moves them on
    local screensMade, screenRefused = 0, {}
    local nextCam = 1
    for _, s in ipairs(SCREENS) do
        if not scrIds[s.n] then
            while nextCam <= #CAMERAS and not camIds[nextCam] do nextCam = nextCam + 1 end
            local cam = onScreen[s.n] and camIds[onScreen[s.n]] and onScreen[s.n] or nextCam
            if cam > #CAMERAS then cam = 1 end
            local id, why3 = call("createScreen", camIds[cam], placementOf(s))
            if id then
                scrIds[s.n], onScreen[s.n] = id, cam
                screensMade = screensMade + 1
            else
                screenRefused[#screenRefused + 1] = ("screen %d (%s)"):format(s.n, tostring(why3))
            end
            nextCam = cam + 1
        end
    end
    ready = screensMade > 0 or next(scrIds) ~= nil
    local wall = {}
    for _, s in ipairs(SCREENS) do wall[#wall + 1] = ("%d %s"):format(s.n, onScreen[s.n] and CAMERAS[onScreen[s.n]].id or "-") end
    log("cctv: set up (%s) with %s: %d of %d camera(s) made%s; %d of %d screen(s) on the video wall%s -- %s; bucket %d, "
        .. "the screens drawn within %.0f m for staff in the dome (%s), a screen moves on every %.0f s",
        why, PROVIDER, made, #CAMERAS, #refused > 0 and (" (refused: " .. table.concat(refused, "; ") .. ")") or "",
        screensMade, #SCREENS, #screenRefused > 0 and (" (refused: " .. table.concat(screenRefused, "; ") .. ")") or "",
        table.concat(wall, ", "), cfg.bucket, RADIUS, table.concat(cc.sectors or { "T2", "T2M", "T2S" }, "/"), CYCLE_MS / 1000)
    -- anyone already watching gets their grants again (a service restart forgot them)
    for id in pairs(viewers) do
        local okN, bad = grantAll(id, true)
        log("cctv: player %d still in the dome: %d camera grant(s) again%s", id, okN, bad and (" (" .. bad .. ")") or "")
    end
    return ready
end

-- ------------------------------------------------------------------ the cycle
local function nextFree(after)
    local used = {}
    for _, c in pairs(onScreen) do used[c] = true end
    for k = 1, #CAMERAS do
        local n = (after + k - 1) % #CAMERAS + 1
        if not used[n] and camIds[n] then return n end
    end
    return nil
end

local function move(screenN, camN, why)
    local id = scrIds[screenN]
    if not id or not camIds[camN] then return false, "not set up" end
    local ok, reason = call("updateScreen", id, { cameraId = camIds[camN] })
    if not ok then
        failed(("moving screen %d to %s"):format(screenN, camLabel(camN)), reason)
        return false, reason
    end
    local was = onScreen[screenN]
    onScreen[screenN] = camN
    stats.moves = stats.moves + 1
    if next(viewers) or why ~= "cycle" then
        log("cctv: screen %d: %s -> %s (%s)", screenN, was and camLabel(was) or "-", camLabel(camN), why)
    end
    return true
end

local function cycleOnce(why)
    if not ready or #CAMERAS <= #SCREENS then return false end
    for _ = 1, #SCREENS do
        turn = turn % #SCREENS + 1
        local s = SCREENS[turn]
        if s and not pinned[s.n] and scrIds[s.n] then
            local cam = nextFree(onScreen[s.n] or 0)
            if cam then return move(s.n, cam, why or "cycle") end
            return false
        end
    end
    return false
end

-- ------------------------------------------------------------------ who watches
local function inDome(playerId, positions)
    local pos = positions and positions[playerId] or Open77.players.position(playerId)
    if not pos then return nil end
    local _, sector = CrystalPalace.describe(pos)
    if sector and SECTORS[sector.id] then return sector.id end
    return nil
end

local function accessPass()
    -- the service down or the CCTV off: nothing to give or take back (the watchers stay; setup() grants them again)
    if not (enabled and ready) then return end
    local ok, positions = pcall(Open77.players.positions)
    if not ok or type(positions) ~= "table" then return end
    local seen = {}
    for id in pairs(positions) do
        id = tonumber(id)
        if id then
            seen[id] = true
            local sector = inDome(id, positions)
            local staff, why = false, nil
            if sector then staff, why = CrystalPalace.permitted(id, PERMS) end
            local v = viewers[id]
            if sector and staff and not v then
                if not next(viewers) then lastCycle = now() end
                local okN, bad = grantAll(id, true)
                viewers[id] = { since = now(), why = why, sector = sector }
                stats.granted = stats.granted + 1
                local wall = {}
                for _, s in ipairs(SCREENS) do wall[#wall + 1] = ("%d %s"):format(s.n, onScreen[s.n] and CAMERAS[onScreen[s.n]].id or "-") end
                log("cctv: player %d (%s) in the dome (%s), staff (%s): %d camera grant(s)%s -- the wall shows %s",
                    id, nameOf(id), sector, tostring(why), okN, bad and (", refused: " .. bad) or "", table.concat(wall, ", "))
            elseif v and not (sector and staff) then
                local okN, bad = grantAll(id, false)
                viewers[id] = nil
                stats.revoked = stats.revoked + 1
                log("cctv: player %d (%s) %s after %.0f s: %d grant(s) taken back%s", id, nameOf(id),
                    sector and "no longer staff" or "left the dome", (now() - v.since) / 1000, okN,
                    bad and (", refused: " .. bad) or "")
            elseif v then
                v.sector = sector
            end
        end
    end
    for id, v in pairs(viewers) do
        if not seen[id] then
            viewers[id] = nil
            log("cctv: player %d is gone (no position) after %.0f s: their grants go with them", id, (now() - v.since) / 1000)
            grantAll(id, false)
        end
    end
end

-- each viewer's game as the service sees it: drawn ("active"), pending, unavailable or refused, with the reason
local function wallReport()
    local per = {}
    for _, s in ipairs(SCREENS) do
        local id = scrIds[s.n]
        if id then
            local snap = call("getScreen", id)
            if type(snap) == "table" and type(snap.viewers) == "table" then
                for _, v in ipairs(snap.viewers) do
                    local p = per[v.playerId] or {}
                    per[v.playerId] = p
                    p[#p + 1] = ("%d %s%s"):format(s.n, tostring(v.state), v.reason and ("(" .. tostring(v.reason) .. ")") or "")
                end
            end
        end
    end
    local parts = {}
    for id in pairs(viewers) do
        parts[#parts + 1] = ("player %d: %s"):format(id, per[id] and table.concat(per[id], ", ") or "no screen record yet")
    end
    table.sort(parts)
    return parts
end

local function status()
    local wall = {}
    for _, s in ipairs(SCREENS) do
        wall[#wall + 1] = ("%d %s%s"):format(s.n, onScreen[s.n] and camLabel(onScreen[s.n]) or "-", pinned[s.n] and " (pinned)" or "")
    end
    log("cctv: %s, %s %s; %d camera(s), %d screen(s): %s; %d watching; %d move(s), %d grant(s), %d taken back, %d failure(s)",
        enabled and "on" or "OFF", PROVIDER, providerState(), #CAMERAS, #SCREENS, table.concat(wall, " | "),
        (function() local k = 0 for _ in pairs(viewers) do k = k + 1 end return k end)(), stats.moves, stats.granted,
        stats.revoked, stats.failures)
end
CrystalPalace.cctvStatus = status

--- r28b: what the CCTV wall shows, for the live staff monitor: { { n, cam, name, pinned } } in screen order
function CrystalPalace.cctvWall()
    local out = {}
    if not enabled or not ready then return out end
    for _, s in ipairs(SCREENS) do
        local c = CAMERAS[onScreen[s.n] or 0]
        out[#out + 1] = { n = s.n, cam = c and c.id or "-", name = c and c.name or "", pinned = pinned[s.n] == true }
    end
    return out
end

CrystalPalace.cctv = { cameras = CAMERAS, screens = SCREENS }

-- ------------------------------------------------------------------ the loops
CreateThread(function()
    Wait(1500)
    if #CAMERAS == 0 or #SCREENS == 0 then
        log("cctv: no cameras or screens in the station list (layout.cctv): off")
        return
    end
    log("cctv: %s -- %d camera(s): %s; %d screen(s) on the monitoring office's video wall; service %s (%s)",
        enabled and "on" or "OFF (config.cctv.enabled)", #CAMERAS,
        (function() local t = {} for _, c in ipairs(CAMERAS) do t[#t + 1] = c.id .. " " .. c.name end return table.concat(t, "; ") end)(),
        #SCREENS, PROVIDER, providerState())
    local lastTry, lastLog, lastAccess = -RETRY_MS, now(), 0
    lastCycle = now()
    while true do
        Wait(250)
        local t = now()
        if enabled and not ready and t - lastTry >= RETRY_MS then
            lastTry = t
            setup("start")
        end
        if t - lastAccess >= ACCESS_MS then
            lastAccess = t
            accessPass()
        end
        -- one screen moves on every cycleMs while anyone watches (nobody watching: the wall holds still)
        if ready and next(viewers) and t - lastCycle >= CYCLE_MS then
            lastCycle = t
            cycleOnce("cycle")
        end
        if t - lastLog >= LOG_EVERY_MS then
            lastLog = t
            if next(viewers) then
                status()
                for _, line in ipairs(wallReport()) do log("cctv:   %s", line) end
            end
        end
    end
end)

AddEventHandler("onResourceStart", function(name)
    if name ~= PROVIDER then return end
    -- the service (re)started: everything it held is gone, ours included
    log("cctv: %s started: setting the cameras and screens up again", PROVIDER)
    camIds, scrIds = {}, {}
    ready = false
    if enabled then setup("the service started") end
end)

AddEventHandler("onResourceStop", function(name, reason)
    if name ~= PROVIDER then return end
    log("cctv: %s stopped (%s): the screens are dark until it is back", PROVIDER, tostring(reason))
    camIds, scrIds = {}, {}
    ready = false
end)

AddEventHandler("playerDropped", function()
    local id = tonumber(source)
    if id and viewers[id] then
        log("cctv: player %d dropped after %.0f s in the dome: their grants go with them", id, (now() - viewers[id].since) / 1000)
        viewers[id] = nil
        grantAll(id, false)
    end
end)

-- ------------------------------------------------------------------ /cp_cctv
local function findCam(arg)
    if not arg then return nil end
    local k = tonumber(arg)
    if k and CAMERAS[k] then return k end
    local a = tostring(arg):lower()
    for n, c in ipairs(CAMERAS) do
        if c.id:lower() == a then return n end
    end
    for n, c in ipairs(CAMERAS) do
        if c.name:lower():find(a, 1, true) then return n end
    end
    return nil
end

RegisterCommand(COMMAND, function(src, args)
    src = tonumber(src) or 0
    local sub = tostring(args and args[1] or "status"):lower()
    local function say(kind, text)
        log("cctv: %s", text)
        if src ~= 0 then notify(src, kind, text, 7000) end
    end
    -- who may: the console and operators (command.cp_cctv) everything; staff in the dome list and pin
    local operator = src == 0 or CrystalPalace.permitted(src, { "command." .. COMMAND })
    local staffHere = src ~= 0 and inDome(src) ~= nil and CrystalPalace.permitted(src, PERMS)
    if not operator and not (staffHere and (sub == "pin" or sub == "unpin" or sub == "list" or sub == "status")) then
        log("cctv: player %d typed /%s %s: refused (%s)", src, COMMAND, sub, inDome(src) and "not staff" or "not in the dome")
        notify(src, "error", "The CCTV is for palace staff in the Head Admin Dome.", 5000)
        return
    end
    if sub == "on" or sub == "off" then
        enabled = sub == "on"
        if enabled then
            setup("/" .. COMMAND .. " on")
        else
            for id in pairs(viewers) do grantAll(id, false) end
            viewers = {}
            teardown("/" .. COMMAND .. " off")
        end
        say("info", ("CCTV turned %s by %s"):format(sub, src == 0 and "the console" or ("player " .. src)))
    elseif sub == "list" then
        local parts = {}
        for n, c in ipairs(CAMERAS) do
            local where = {}
            for s, cam in pairs(onScreen) do if cam == n then where[#where + 1] = "screen " .. s end end
            log("cctv:   %2d  %-6s %-34s %s", n, c.id, c.name, table.concat(where, ", "))
            parts[#parts + 1] = ("%d %s"):format(n, c.name)
        end
        if src ~= 0 then notify(src, "info", "Cameras: " .. table.concat(parts, " · "), 12000) end
    elseif sub == "pin" then
        local cam = findCam(args[2])
        if not cam then say("error", ("no camera %s (/%s list)"):format(tostring(args[2]), COMMAND)) return end
        local screen = tonumber(args[3])
        if not screen then        -- the screen it is on already, else the first one not pinned
            for s, c in pairs(onScreen) do if c == cam then screen = s end end
            if not screen then for _, s in ipairs(SCREENS) do if not pinned[s.n] then screen = s.n break end end end
        end
        if not screen or not scrIds[screen] then say("error", "no such screen (1.." .. #SCREENS .. "), or the CCTV is off") return end
        -- a camera on another screen swaps places with this screen's
        for s, c in pairs(onScreen) do
            if c == cam and s ~= screen then
                if onScreen[screen] then move(s, onScreen[screen], "swapped for the pin") end
            end
        end
        if onScreen[screen] ~= cam then move(screen, cam, "pinned") end
        pinned[screen] = true
        say("success", ("screen %d pinned to %s by %s"):format(screen, camLabel(cam), src == 0 and "the console" or nameOf(src)))
    elseif sub == "unpin" then
        local which = args[2] and tostring(args[2]):lower() or "all"
        if which == "all" then
            pinned = {}
            say("info", "every screen cycles again")
        else
            local s = tonumber(which)
            if not s or not SCREENS[s] then say("error", "no such screen") return end
            pinned[s] = nil
            say("info", ("screen %d cycles again"):format(s))
        end
    elseif sub == "next" then
        local moved = cycleOnce("/" .. COMMAND .. " next")
        say("info", moved and "the next screen moved on" or "nothing to move (every screen pinned, or the CCTV is off)")
    elseif sub == "cycle" then
        local sec = tonumber(args[2])
        if not sec or sec < 3 or sec > 600 then say("error", "cycle <3..600 seconds>") return end
        CYCLE_MS = math.floor(sec * 1000)
        say("info", ("a screen moves on every %.0f s now (until the resource restarts)"):format(sec))
    else
        status()
        for _, line in ipairs(wallReport()) do log("cctv:   %s", line) end
        local wall = {}
        for _, s in ipairs(SCREENS) do wall[#wall + 1] = ("%d %s%s"):format(s.n, onScreen[s.n] and CAMERAS[onScreen[s.n]].name or "-",
            pinned[s.n] and " (pinned)" or "") end
        if src ~= 0 then notify(src, "info", ("CCTV %s: %s"):format(enabled and (ready and "on" or "waiting for " .. PROVIDER) or "off",
            table.concat(wall, " · ")), 9000) end
    end
end, false)
