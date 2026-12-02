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
-- /cp_cctv [status | list | pin <camera> [screen] | unpin [screen | all] | next | cycle <seconds> | on | off | clear [id]]
-- r28b.2: /cp_cctv watch [camera | next | prev] and /cp_cctv leave -- the CCTV view (server/cctv_view.lua): any camera full
-- screen in any game, the player's own view at its lens (the wall's feeds need Open77's remote camera renderer).
--
-- r28b.1 (0.21.1): the loop breaker. A game that cannot draw a remote camera -- an Open77 client whose secondary-view
-- renderer is off (it says "Remote Camera secondary-view renderer disabled" when it starts) -- has each screen's binding
-- removed the moment it is made; Open77's camera service (0.3.0) then presents it again at once (present -> lost ->
-- present ...), as fast as the network carries it, six screens at a time, and the server drops that game for flooding it
-- (network_event_rate_limit) a few seconds after it walked into the dome. The service's own answers from each game
-- (open77:remoteCamera:present-result and present-lost) reach every resource that listens for them: this one counts them
-- per game, and a game that sends more than cctv.loopMax of them within cctv.loopWindowMs while it holds the CCTV's grants
-- has them taken back at once (which ends the loop), is not granted again until it rejoins (or /cp_cctv clear), and is
-- told why; the log has the counts and the reasons its game gave.
--
-- r36 (0.31.0): a second wall -- the maintenance level's security office (six screens on its camera wall, CCTV 7..12;
-- layout.cctv.screens[n].wall = "maintenance"); its staff (sector MT, in config.cctv.sectors) are granted the cameras
-- as in the dome. Each wall cycles round all the cameras on its own (one screen of each wall moves on every cycleMs; a
-- camera is on one screen of a wall at most, and may be on both walls); a pin without a screen takes one on the wall
-- of the sector its staff member stands in.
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
for _, id in ipairs(cc.sectors or { "T2", "T2M", "T2S", "MT" }) do SECTORS[id] = true end
local LOOP_BREAK = cc.breakLoops ~= false
local LOOP_WINDOW_MS = math.max(200, math.floor(num(cc.loopWindowMs, 1000)))
local LOOP_MAX = math.max(8, math.floor(num(cc.loopMax, 24)))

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
                                  w = num(s.w, 1.12), h = num(s.h, 0.63), wall = tostring(s.wall or "dome") }
    end
end
-- r36: the walls (in the order their screens come) and each one's screens; the sectors whose staff watch at each
local WALLS, WALL_SCREENS, WALL_OF = {}, {}, {}
for _, s in ipairs(SCREENS) do
    if not WALL_SCREENS[s.wall] then
        WALL_SCREENS[s.wall] = {}
        WALLS[#WALLS + 1] = s.wall
    end
    local ws = WALL_SCREENS[s.wall]
    ws[#ws + 1] = s
    WALL_OF[s.n] = s.wall
end
local WALL_SECTORS = {}
for wl, list in pairs(type(L.walls) == "table" and L.walls or {}) do
    for _, id in ipairs(list) do WALL_SECTORS[tostring(id)] = tostring(wl) end
end
local function wallsLine()
    local parts = {}
    for _, wl in ipairs(WALLS) do
        local ns = {}
        for _, s in ipairs(WALL_SCREENS[wl]) do ns[#ns + 1] = s.n end
        parts[#parts + 1] = ("%s %d..%d"):format(wl, ns[1] or 0, ns[#ns] or 0)
    end
    return table.concat(parts, ", ")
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
local lastCycle = 0        -- when a screen last moved on (the first watcher in starts the clock: no jump as they walk in)
local stats = { moves = 0, granted = 0, revoked = 0, failures = 0, setups = 0, answers = 0, lost = 0, loops = 0 }
local traffic = {}         -- playerId -> this window's answers from that game to the camera service (the loop breaker)
local blocked = {}         -- playerId -> { since = ms, why = text, noted = bool }: no feeds for that game this session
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

-- ------------------------------------------------------------------ the loop breaker (r28b.1)
local function breakLoop(id, s, t)
    local v = viewers[id]
    viewers[id] = nil
    local okN, bad = grantAll(id, false)
    stats.revoked = stats.revoked + 1
    stats.loops = stats.loops + 1
    local rs = {}
    for r, k in pairs(s.reasons) do rs[#rs + 1] = ("%s x%d"):format(r, k) end
    table.sort(rs)
    local why = ("%d times in %.0f ms (%d binding(s) lost, %d failed, %d ok)%s"):format(s.n, t - s.t0, s.lost, s.failed,
        s.ok, #rs > 0 and ("; the reasons it gave: " .. table.concat(rs, ", ")) or "")
    blocked[id] = { since = t, why = why, noted = true }
    log("cctv: LOOP BROKEN for player %d (%s): its game answered the camera service %s -- it cannot draw the feeds (an Open77 "
        .. "client whose remote camera renderer is off loops like this until the server drops it for flooding); %d grant(s) "
        .. "taken back%s after %.1f s in the dome; no feeds for this game until it rejoins (/%s clear %d to try again)",
        id, nameOf(id), why, okN, bad and (" (refused: " .. bad .. ")") or "", v and (t - v.since) / 1000 or 0, COMMAND, id)
    notify(id, "error", "The wall's CCTV feeds are off for your game (its remote camera renderer is not working). Press E at "
        .. "the CCTV screens to watch the cameras full screen.", 12000)
end

-- every answer a game sends the camera service (any resource's presentations): counted per game, per window
local function noteAnswer(src, kind, ok, reason)
    local id = tonumber(src)
    if not id or id <= 0 then return end
    local t = now()
    local s = traffic[id]
    if not s or t - s.t0 > LOOP_WINDOW_MS then
        s = { t0 = t, n = 0, lost = 0, failed = 0, ok = 0, reasons = {} }
        traffic[id] = s
    end
    s.n = s.n + 1
    stats.answers = stats.answers + 1
    if kind == "lost" then
        s.lost = s.lost + 1
        stats.lost = stats.lost + 1
    elseif ok then
        s.ok = s.ok + 1
    else
        s.failed = s.failed + 1
        local r = tostring(reason or "?"):gsub("[%c]", ""):sub(1, 60)
        s.reasons[r] = (s.reasons[r] or 0) + 1
    end
    if LOOP_BREAK and s.n > LOOP_MAX and viewers[id] and not blocked[id] then breakLoop(id, s, t) end
end

RegisterNetEvent("open77:remoteCamera:present-result", function(_, _, ok, reason)
    noteAnswer(source, "result", ok == true, reason)
end)
RegisterNetEvent("open77:remoteCamera:present-lost", function()
    noteAnswer(source, "lost")
end)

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
    -- the screens: each wall's start on cameras in turn (each its own: the dome's 1, 2, 3 ..., the next wall's from
    -- the middle of the list on, so the walls show different cameras), the cycle moves them on
    local screensMade, screenRefused = 0, {}
    for wi, wl in ipairs(WALLS) do
        local nextCam = 1 + (wi - 1) * math.floor(#CAMERAS / #WALLS)
        for _, s in ipairs(WALL_SCREENS[wl]) do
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
            elseif onScreen[s.n] then
                nextCam = onScreen[s.n] + 1
            end
        end
    end
    ready = screensMade > 0 or next(scrIds) ~= nil
    local wall = {}
    for _, s in ipairs(SCREENS) do wall[#wall + 1] = ("%d %s"):format(s.n, onScreen[s.n] and CAMERAS[onScreen[s.n]].id or "-") end
    log("cctv: set up (%s) with %s: %d of %d camera(s) made%s; %d of %d screen(s) on the video walls (%s)%s -- %s; bucket %d, "
        .. "the screens drawn within %.0f m for staff in %s, a screen of each wall moves on every %.0f s",
        why, PROVIDER, made, #CAMERAS, #refused > 0 and (" (refused: " .. table.concat(refused, "; ") .. ")") or "",
        screensMade, #SCREENS, wallsLine(), #screenRefused > 0 and (" (refused: " .. table.concat(screenRefused, "; ") .. ")") or "",
        table.concat(wall, ", "), cfg.bucket, RADIUS, table.concat(cc.sectors or { "T2", "T2M", "T2S", "MT" }, "/"), CYCLE_MS / 1000)
    -- anyone already watching gets their grants again (a service restart forgot them)
    for id in pairs(viewers) do
        local okN, bad = grantAll(id, true)
        log("cctv: player %d still in the dome: %d camera grant(s) again%s", id, okN, bad and (" (" .. bad .. ")") or "")
    end
    return ready
end

-- ------------------------------------------------------------------ the cycle
local function nextFree(after, wl)
    local used = {}
    for n, c in pairs(onScreen) do
        if not wl or WALL_OF[n] == wl then used[c] = true end
    end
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

local turns = {}            -- r36: each wall's screen that moves next
local function cycleWall(wl, why)
    local ws = WALL_SCREENS[wl]
    if not ws or #CAMERAS <= #ws then return false end
    for _ = 1, #ws do
        turns[wl] = (turns[wl] or 0) % #ws + 1
        local s = ws[turns[wl]]
        if s and not pinned[s.n] and scrIds[s.n] then
            local cam = nextFree(onScreen[s.n] or 0, wl)
            if cam then return move(s.n, cam, why or "cycle") end
            return false
        end
    end
    return false
end

-- one screen of each wall moves on
local function cycleOnce(why)
    if not ready then return false end
    local moved = false
    for _, wl in ipairs(WALLS) do
        if cycleWall(wl, why) then moved = true end
    end
    return moved
end

-- ------------------------------------------------------------------ who watches
local function inDome(playerId, positions)
    local pos = positions and positions[playerId] or Open77.players.position(playerId)
    if not pos then return nil end
    local _, sector = CrystalPalace.describe(pos)
    if sector and SECTORS[sector.id] then return sector.id end
    return nil
end

-- r36: where a watcher is, for the log ("in the dome", "in the maintenance level"), and their wall's screens
local function placeOf(sector)
    local wl = sector and WALL_SECTORS[sector]
    if wl and wl ~= "dome" then return "in the " .. wl .. " level" end
    return "in the dome"
end
local function wallShows(sector)
    local out = {}
    local ws = (sector and WALL_SECTORS[sector] and WALL_SCREENS[WALL_SECTORS[sector]]) or WALL_SCREENS[WALLS[1]] or SCREENS
    for _, s in ipairs(ws) do out[#out + 1] = ("%d %s"):format(s.n, onScreen[s.n] and CAMERAS[onScreen[s.n]].id or "-") end
    return table.concat(out, ", ")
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
            local b = blocked[id]
            if b then
                if sector and staff and not b.noted then
                    b.noted = true
                    log("cctv: player %d (%s) %s (%s): not given the feeds -- its game looped on the camera service "
                        .. "%.0f s ago (%s); /%s clear %d to try again", id, nameOf(id), placeOf(sector), sector, (now() - b.since) / 1000,
                        b.why, COMMAND, id)
                elseif not sector then
                    b.noted = false
                end
            end
            if sector and staff and not v and not b then
                if not next(viewers) then lastCycle = now() end
                local okN, bad = grantAll(id, true)
                viewers[id] = { since = now(), why = why, sector = sector }
                stats.granted = stats.granted + 1
                log("cctv: player %d (%s) %s (%s), staff (%s): %d camera grant(s)%s -- the wall shows %s",
                    id, nameOf(id), placeOf(sector), sector, tostring(why), okN, bad and (", refused: " .. bad) or "", wallShows(sector))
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
    local off = {}
    for id, b in pairs(blocked) do off[#off + 1] = ("player %d (%s)"):format(id, b.why) end
    table.sort(off)
    log("cctv: %s, %s %s; %d camera(s), %d screen(s): %s; %d watching; %d move(s), %d grant(s), %d taken back, %d failure(s); "
        .. "%d answer(s) from the games to the camera service (%d lost), %d loop(s) broken%s",
        enabled and "on" or "OFF", PROVIDER, providerState(), #CAMERAS, #SCREENS, table.concat(wall, " | "),
        (function() local k = 0 for _ in pairs(viewers) do k = k + 1 end return k end)(), stats.moves, stats.granted,
        stats.revoked, stats.failures, stats.answers, stats.lost, stats.loops,
        #off > 0 and ("; kept off the feeds this session: " .. table.concat(off, "; ")) or "")
end
CrystalPalace.cctvStatus = status

--- r28b: what the CCTV wall shows, for the live staff monitor: { { n, cam, name, pinned } } in screen order
function CrystalPalace.cctvWall()
    local out = {}
    if not enabled or not ready then return out end
    for _, s in ipairs(SCREENS) do
        local c = CAMERAS[onScreen[s.n] or 0]
        out[#out + 1] = { n = s.n, cam = c and c.id or "-", name = c and c.name or "", pinned = pinned[s.n] == true, wall = s.wall }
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
    log("cctv: %s -- %d camera(s): %s; %d screen(s) on the monitoring office's video wall; service %s (%s); loop breaker %s",
        enabled and "on" or "OFF (config.cctv.enabled)", #CAMERAS,
        (function() local t = {} for _, c in ipairs(CAMERAS) do t[#t + 1] = c.id .. " " .. c.name end return table.concat(t, "; ") end)(),
        #SCREENS, PROVIDER, providerState(),
        LOOP_BREAK and ("on (more than %d answers from one game in %d ms)"):format(LOOP_MAX, LOOP_WINDOW_MS) or "OFF (config.cctv.breakLoops)")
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
    if id and blocked[id] then
        log("cctv: player %d left: the block on their game's feeds is lifted (a new game can try again)", id)
    end
    if id then blocked[id], traffic[id] = nil, nil end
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
    -- r28b.2: the CCTV view (server/cctv_view.lua) checks its own way who may
    if (sub == "watch" or sub == "leave") and CrystalPalace.cctvViewCommand then
        return CrystalPalace.cctvViewCommand(src, args)
    end
    local function say(kind, text)
        log("cctv: %s", text)
        if src ~= 0 then notify(src, kind, text, 7000) end
    end
    -- who may: the console and operators (command.cp_cctv) everything; staff in the dome list and pin
    local operator = src == 0 or CrystalPalace.permitted(src, { "command." .. COMMAND })
    local staffHere = src ~= 0 and inDome(src) ~= nil and CrystalPalace.permitted(src, PERMS)
    if not operator and not (staffHere and (sub == "pin" or sub == "unpin" or sub == "list" or sub == "status")) then
        log("cctv: player %d typed /%s %s: refused (%s)", src, COMMAND, sub, inDome(src) and "not staff" or "not in the dome")
        notify(src, "error", "The CCTV is for palace staff in the Head Admin Dome or the maintenance level's security office.", 5000)
        return
    end
    if sub == "clear" then
        -- r28b.1: let a game the loop breaker kept off the feeds try again (one player, or all)
        local which = args[2] and tostring(args[2]):lower() or "all"
        local n = 0
        for id in pairs(blocked) do
            if which == "all" or tonumber(which) == id then
                blocked[id], traffic[id] = nil, nil
                n = n + 1
            end
        end
        say("info", ("%d game(s) may have the feeds again (%s): they are granted when they are next in the dome"):format(n, which))
    elseif sub == "on" or sub == "off" then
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
        if not screen then        -- the wall where they stand (else the dome's): the screen it is on, else the first not pinned
            local wl = WALLS[1]
            local okP, pos = pcall(Open77.players.position, src)
            if src ~= 0 and okP and pos then
                local _, sec = CrystalPalace.describe(pos)
                if sec and WALL_SECTORS[sec.id] and WALL_SCREENS[WALL_SECTORS[sec.id]] then wl = WALL_SECTORS[sec.id] end
            end
            for s, c in pairs(onScreen) do if c == cam and WALL_OF[s] == wl then screen = s end end
            if not screen then
                for _, s in ipairs(WALL_SCREENS[wl] or {}) do if not pinned[s.n] then screen = s.n break end end
            end
        end
        if not screen or not scrIds[screen] then say("error", "no such screen (1.." .. #SCREENS .. "), or the CCTV is off") return end
        -- a camera on another screen of the same wall swaps places with this screen's
        for s, c in pairs(onScreen) do
            if c == cam and s ~= screen and WALL_OF[s] == WALL_OF[screen] then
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
        if CrystalPalace.cctvViewStatus then CrystalPalace.cctvViewStatus() end
        local wall = {}
        for _, s in ipairs(SCREENS) do wall[#wall + 1] = ("%d %s%s"):format(s.n, onScreen[s.n] and CAMERAS[onScreen[s.n]].name or "-",
            pinned[s.n] and " (pinned)" or "") end
        if src ~= 0 then notify(src, "info", ("CCTV %s: %s"):format(enabled and (ready and "on" or "waiting for " .. PROVIDER) or "off",
            table.concat(wall, " · ")), 9000) end
    end
end, false)
