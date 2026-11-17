-- Crystal Palace (client): the station's doors, one door for everyone (server/doors.lua).
--
-- The palace's doors are game Door devices in the world package (r17): the player presses the interact key on one and
-- it slides open -- in this game. Every SCAN_MS on the station this game:
--   * lists the doors around the player (Open77.doors.near) and matches each to the station's door list by its place
--     (CrystalPalace.layout.doors, the same list the server has);
--   * shows every matched door the way the server says: open or shut (Open77.doors.setOpen), and locks the staff doors
--     this player may not pass (their game then offers no "Open");
--   * reports to the server a door this player opened (or shut) here: the door moved while the server had it the other
--     way, with the player standing at it. The door stays as the player left it until the server answers; a refusal
--     (out of reach, staff only) shuts it again.
--   * (r20) F at a shut station door (the force key client/ncdoors.lua maps: the door under the crosshair, else the
--     nearest one within reach) gives the game a moment to open it itself; when it stays shut -- a door whose game record
--     asks for a skill (the owner, 2026-11-17: "they require strength to open") -- it asks the server to open it, and the
--     server opens it for everyone (each game opens its own copy with the quest force, as for any server open).
--   * (r20) a game door a little off its station door's place (within MATCH_LOOSE, and clearly nearer to that one than
--     to any other) is that door too: on 2026-11-15 four doors around the Sky Deck matched none (the log said only
--     that); every game door that matches nothing is now logged once with where it is and the nearest station door, and
--     a summary goes to the server (crystal_palace:doors:diag) so its log tells why as well.
-- Everything is logged as [crystal_palace] doors: ... in the game's Open77 log: the first doors found, every change it
-- makes and why, every report, every failure (at most once a minute each), a summary every minute on the station.
local VERSION = "0.13.0"
local SCAN_MS = 250                -- how often the doors around the player are looked at
local NEAR_RADIUS = 45.0           -- Open77.doors.near's radius
local MATCH_ACROSS = 0.9           -- a game door within this of a station door's place (across) is that door
local MATCH_HEIGHT = 1.5           -- ... and within this in height
local MATCH_LOOSE = 2.0            -- (r20) ... else within this across of ONE station door ...
local LOOSE_MARGIN = 1.2           -- ... nearer to it than to any other station door by this much ...
local MATCH_LOOSE_HEIGHT = 2.5     -- ... and within this in height
local REPORT_REACH = 3.5           -- the player opened it: they stand this close to the door
local KEY_REACH = 3.0              -- (r20) F: the station door under the crosshair within this, else the nearest within it
local KEY_WAIT_MS = 600            -- (r20) F: the game gets this long to open the door itself
local DIAG_LINES = 40              -- (r20) game doors that match no station door: one line each, at most this many
local SUMMARY_MS = 60000           -- (r20) a summary line this often on the station (when anything changed)
local PENDING_MS = 2000            -- a reported door waits this long for the server's answer, then follows the server
local COMMAND_GRACE_MS = 5000      -- a door this game moved itself is not "the player's" for this long

local function log(fmt, ...)
    print(("[crystal_palace] " .. fmt):format(...))
end

local function nowMs()
    local t = (type(GetGameTimer) == "function" and GetGameTimer()) or (Open77.time.monotonic() * 1000)
    return math.floor(tonumber(t) or 0)
end

local D = type(Open77) == "table" and Open77.doors or nil
local list = (CrystalPalace.layout and CrystalPalace.layout.doors) or {}
local byId, grid = {}, {}
local CELL = 8.0
for _, d in ipairs(list) do
    byId[d.id] = d
    local k = math.floor(d.x / CELL) .. ":" .. math.floor(d.y / CELL)
    grid[k] = grid[k] or {}
    table.insert(grid[k], d)
end

local serverOpen = {}      -- door id -> true while the server has it open (this game's bucket)
local accessOk = {}        -- staff guard -> true when this player may open those doors
local haveSnapshot = false
local native = {}          -- door id -> the game's door entity id ("0x...")
local commanded = {}       -- door id -> { open = bool, at = ms } what this game last did to the door itself
local pending = {}         -- door id -> { open = bool, at = ms } reported to the server, no answer yet
local locked = {}          -- door id -> true once this game locked it (staff door, guest)
local lastSeen = {}        -- door id -> open/shut as the last scan saw it (the player's move is a change between scans)
local failNote = {}
local onStation, found, unmatchedNoted = false, 0, false
local applied, reported = 0, 0
local diagNoted, diagLines, looseNoted = {}, 0, {}     -- (r20) game door id -> true once logged
local stats = { scans = 0, around = 0, matched = 0, loose = 0, unmatched = 0, keys = 0, keyOpened = 0, keyReported = 0,
                keyNothing = 0, keyRefused = 0 }
local lastSummary, lastSummaryText, diagSent = 0, "", false
local unmatchedSeen = {}           -- game door id -> { name, class, at, nearest, across, dz } (for the server summary)

local function failed(what, reason)
    local t = nowMs()
    if failNote[what] and t - failNote[what] < 60000 then return end
    failNote[what] = t
    log("doors: %s failed: %s", what, tostring(reason))
end

local function stationDoorAt(p)
    if type(p) ~= "table" or type(p.x) ~= "number" then return nil end
    local best, bestD = nil, MATCH_ACROSS
    local cx, cy = math.floor(p.x / CELL), math.floor(p.y / CELL)
    for gx = cx - 1, cx + 1 do
        for gy = cy - 1, cy + 1 do
            for _, d in ipairs(grid[gx .. ":" .. gy] or {}) do
                local dx, dy = p.x - d.x, p.y - d.y
                local across = math.sqrt(dx * dx + dy * dy)
                if across <= bestD and math.abs((p.z or d.z) - d.z) <= MATCH_HEIGHT then best, bestD = d, across end
            end
        end
    end
    return best
end

--- (r20) The two station doors nearest to P across (any height within MATCH_LOOSE_HEIGHT): nearest, its distance, the
--- second's distance (nil when none).
local function nearestTwo(p, height)
    if type(p) ~= "table" or type(p.x) ~= "number" then return nil end
    local best, bestD, secondD = nil, math.huge, math.huge
    local cx, cy = math.floor(p.x / CELL), math.floor(p.y / CELL)
    for gx = cx - 1, cx + 1 do
        for gy = cy - 1, cy + 1 do
            for _, d in ipairs(grid[gx .. ":" .. gy] or {}) do
                if math.abs((p.z or d.z) - d.z) <= (height or MATCH_LOOSE_HEIGHT) then
                    local dx, dy = p.x - d.x, p.y - d.y
                    local across = math.sqrt(dx * dx + dy * dy)
                    if across < bestD then
                        best, secondD, bestD = d, bestD, across
                    elseif across < secondD then
                        secondD = across
                    end
                end
            end
        end
    end
    return best, best and bestD or nil, secondD < math.huge and secondD or nil
end

--- (r20) A game door a little off its station door's place: within MATCH_LOOSE of exactly one station door.
local function looseDoorAt(p)
    local d, across, second = nearestTwo(p)
    if d and across <= MATCH_LOOSE and (not second or second - across >= LOOSE_MARGIN) then return d, across end
    return nil
end

local function fmt(p)
    if type(p) ~= "table" or type(p.x) ~= "number" then return "?" end
    return ("%.2f %.2f %.2f"):format(p.x, p.y, p.z or 0)
end

local function call(fn, what, ...)
    if type(fn) ~= "function" then failed(what, "not in this client") return false end
    local ok, res, reason = pcall(fn, ...)
    if not ok then failed(what, res) return false end
    if res == false or res == nil then failed(what, reason or "refused") return false end
    return true
end

local function command(d, nid, wantOpen, why)
    local ok = call(D.setOpen, "Open77.doors.setOpen(" .. d.id .. ")", nid, wantOpen, true)
    commanded[d.id] = { open = wantOpen, at = nowMs(), failed = not ok }   -- a door that would not move: again in 2 s
    if ok then
        lastSeen[d.id] = wantOpen        -- the state this game put it in: a change after this is somebody else's
        applied = applied + 1
        log("doors: %s %s %s (%s)", d.id, d.name, wantOpen and "opened" or "shut", why)
    end
end

local function report(d, isOpen, dist)
    if pending[d.id] and pending[d.id].open == isOpen then return end
    pending[d.id] = { open = isOpen, at = nowMs() }
    reported = reported + 1
    local ok = TriggerServerEvent("crystal_palace:doors:report", { door = d.id, open = isOpen })
    log("doors: %s %s: this player %s it here (%.1f m away) -- told the server%s", d.id, d.name, isOpen and "opened" or "shut",
        dist, ok == false and " (SEND FAILED)" or "")
end

local function hello(why)
    local backend = D and type(D.near) == "function" and "present" or "missing"
    if D and type(D.available) == "function" then
        local ok, yes = pcall(D.available)
        backend = ok and (yes and "available" or "unavailable") or ("error: " .. tostring(yes))
    end
    TriggerServerEvent("crystal_palace:doors:hello", { version = VERSION, doors = #list, backend = backend })
    log("doors: hello sent (%s): %d station door(s) known, the game's door backend %s", why, #list, backend)
end

RegisterNetEvent("crystal_palace:doors:set", function(msg)
    if type(msg) ~= "table" then return end
    if msg.snapshot then
        serverOpen = {}
        for id, isOpen in pairs(msg.doors or {}) do if isOpen then serverOpen[id] = true end end
        accessOk = type(msg.access) == "table" and msg.access or {}
        haveSnapshot = true
        locked = {}                 -- look at every staff door again with the new rights
        local granted, n = {}, 0
        for g, yes in pairs(accessOk) do if yes then granted[#granted + 1] = g end end
        for _ in pairs(serverOpen) do n = n + 1 end
        table.sort(granted)
        log("doors: the server's doors (%s): bucket %s, %d open; this player may open staff doors: %s", tostring(msg.why),
            tostring(msg.bucket), n, #granted > 0 and table.concat(granted, ", ") or "none")
        return
    end
    for id, isOpen in pairs(msg.doors or {}) do
        local d = byId[id]
        if d then
            serverOpen[id] = isOpen == true or nil
            if pending[id] then
                log("doors: %s %s: the server %s (%s)", id, d.name, isOpen and "opened it for everyone" or "keeps it shut",
                    tostring(msg.why))
                pending[id] = nil
            end
        end
    end
end)

local function scan()
    local x, y, z = Open77.character.position()
    if type(x) ~= "number" then return end
    local here = { x = x, y = y, z = z }
    if not CrystalPalace.onStation(here) then
        if onStation then
            onStation = false
            native, commanded, pending, locked, lastSeen = {}, {}, {}, {}, {}
            log("doors: off the station -- %d change(s) shown, %d report(s) sent", applied, reported)
        end
        return
    end
    if not onStation then
        onStation = true
        hello("on the station")
    end
    local ok, near = pcall(D.near, NEAR_RADIUS)
    if not ok or type(near) ~= "table" then
        failed("Open77.doors.near", ok and "no list" or near)
        return
    end
    local t, unmatched, matchedNow, looseNow = nowMs(), 0, 0, 0
    stats.scans = stats.scans + 1
    stats.around = math.max(stats.around, #near)
    for _, n in ipairs(near) do
        local d = stationDoorAt(n.position)
        if not d and n.lift ~= true then
            local ld, across = looseDoorAt(n.position)
            if ld then
                d = ld
                looseNow = looseNow + 1
                if not looseNoted[n.id] then
                    looseNoted[n.id] = true
                    local p = n.position
                    log("doors: game door %s '%s' at %s is %.2f m across from %s %s (at %s, %.2f m in height): matched as that "
                        .. "door (no other station door within %.1f m more)", tostring(n.id), tostring(n.name or n.class or "?"),
                        fmt(p), across, d.id, d.name, fmt(d), (p.z or d.z) - d.z, LOOSE_MARGIN)
                end
            end
        end
        if not d then
            unmatched = unmatched + 1
            if not diagNoted[n.id] then
                diagNoted[n.id] = true
                local nd, across, second = nearestTwo(n.position, 30.0)
                unmatchedSeen[n.id] = { name = tostring(n.name or "?"), class = tostring(n.class or "?"), at = fmt(n.position),
                                        lift = n.lift == true, nearest = nd and nd.id or nil,
                                        across = across and math.floor(across * 100 + 0.5) / 100 or nil,
                                        dz = nd and type(n.position) == "table" and n.position.z and
                                            math.floor((n.position.z - nd.z) * 100 + 0.5) / 100 or nil }
                if diagLines < DIAG_LINES then
                    diagLines = diagLines + 1
                    log("doors: game door %s '%s' (%s%s) at %s, %.1f m from the player, matches no station door -- nearest: %s",
                        tostring(n.id), tostring(n.name or "?"), tostring(n.class or "?"), n.lift == true and ", a lift door" or "",
                        fmt(n.position), tonumber(n.distance) or -1,
                        nd and ("%s %s at %s, %.2f m across, %.2f m in height%s"):format(nd.id, nd.name, fmt(nd), across,
                            (n.position.z or nd.z) - nd.z, second and (", the next %.2f m"):format(second) or "") or "none within 30 m")
                end
            end
        else
            matchedNow = matchedNow + 1
            if native[d.id] ~= n.id then
                native[d.id] = n.id
                found = found + 1
                if found <= 3 or found % 50 == 0 then
                    log("doors: found %s %s (%s, %s) -- %d station door(s) found so far", d.id, d.name, tostring(n.id),
                        n.open and "open" or "shut", found)
                end
            end
            -- staff doors stay locked for a player who may not pass them
            if d.guard and haveSnapshot then
                local mayPass = accessOk[d.guard] == true
                if not mayPass and not n.locked then
                    if call(D.setLocked, "Open77.doors.setLocked(" .. d.id .. ")", n.id, true, true) and not locked[d.id] then
                        locked[d.id] = true
                        log("doors: %s %s locked in this game (%s staff only)", d.id, d.name, d.guard)
                    end
                elseif mayPass and n.locked then
                    if call(D.setLocked, "Open77.doors.setLocked(" .. d.id .. ")", n.id, false, true) then
                        locked[d.id] = nil
                        log("doors: %s %s unlocked in this game (%s staff)", d.id, d.name, d.guard)
                    end
                end
            end
            local isOpen = n.open == true
            local before = lastSeen[d.id]
            lastSeen[d.id] = isOpen
            if not n.busy then
                local want = serverOpen[d.id] == true
                local p = pending[d.id]
                if p and t - p.at > PENDING_MS then
                    log("doors: %s %s: no answer from the server in %.1f s -- following the server", d.id, d.name, (t - p.at) / 1000)
                    pending[d.id], p = nil, nil
                end
                if p then
                    want = p.open                       -- waiting for the server: leave it as the player left it
                end
                if isOpen ~= want then
                    local c = commanded[d.id]
                    local mine = c and c.open == isOpen and t - c.at < COMMAND_GRACE_MS
                    local dx, dy = x - d.x, y - d.y
                    local dist = math.sqrt(dx * dx + dy * dy)
                    -- the player's own move: the door changed since the last look, this game did not move it, they stand at it
                    if before ~= nil and before ~= isOpen and not mine and not p and dist <= REPORT_REACH and haveSnapshot then
                        report(d, isOpen, dist)
                    elseif not p and not (c and c.failed and c.open == want and t - c.at < 2000) then   -- (one that would not move: every 2 s)
                        command(d, n.id, want, want and "the server has it open" or "the server has it shut")
                    end
                end
            end
        end
    end
    if unmatched > 0 and not unmatchedNoted then
        unmatchedNoted = true
        log("doors: %d game door(s) near the player match no station door (not the palace's: left alone)", unmatched)
    end
    stats.matched = math.max(stats.matched, matchedNow)
    stats.loose = math.max(stats.loose, looseNow)
    stats.unmatched = math.max(stats.unmatched, unmatched)
    if t - lastSummary >= SUMMARY_MS then
        lastSummary = t
        local text = ("doors: on the station: %d scan(s), up to %d game door(s) around, up to %d matched (%d loosely), up "
            .. "to %d matching none; %d station door(s) found so far; %d change(s) shown, %d report(s); F pressed %d time(s): "
            .. "%d opened by the game, %d asked of the server, %d refused, %d at no station door"):format(stats.scans,
            stats.around, stats.matched, stats.loose, stats.unmatched, found, applied, reported, stats.keys, stats.keyOpened,
            stats.keyReported, stats.keyRefused, stats.keyNothing)
        if text ~= lastSummaryText then
            lastSummaryText = text
            log("%s", text)
        end
        -- once per session, the server hears it too (its log then tells why doors do or do not move)
        if not diagSent and stats.scans >= 8 then
            diagSent = true
            local list = {}
            for id, u in pairs(unmatchedSeen) do
                if #list < 8 then list[#list + 1] = { id = id, name = u.name, class = u.class, at = u.at, lift = u.lift,
                                                      nearest = u.nearest, across = u.across, dz = u.dz } end
            end
            TriggerServerEvent("crystal_palace:doors:diag", { version = VERSION, scans = stats.scans, around = stats.around,
                matched = stats.matched, loose = stats.loose, unmatched = stats.unmatched, found = found, sample = list })
        end
    end
end

--- (r20) F at a station door (client/ncdoors.lua's force key calls this on the station): the door under the crosshair,
--- else the nearest within KEY_REACH; the game gets KEY_WAIT_MS to open it itself; when it stays shut the server is asked
--- to open it for everyone. A staff door this player may not pass: told so, nothing asked.
local function aimedDoor()
    if not D then return nil end
    for _, f in ipairs({ "aimed", "aimedAny" }) do
        if type(D[f]) == "function" then
            local ok, door = pcall(D[f])
            if ok and type(door) == "table" and door.id then return door end
        end
    end
    return nil
end

local function readOpen(nid)
    if not nid or type(D.state) ~= "function" then return nil end
    local ok, s = pcall(D.state, nid)
    if ok and type(s) == "table" then return s.open == true, s end
    return nil
end

function CrystalPalace.stationDoorKey(pos)
    stats.keys = stats.keys + 1
    pos = pos or (function() local x, y, z = Open77.character.position() return type(x) == "number" and { x = x, y = y, z = z } end)()
    if not pos or not D then return end
    local aimed = aimedDoor()
    local d, how, across
    if aimed and type(aimed.position) == "table" then
        local dx, dy = aimed.position.x - pos.x, aimed.position.y - pos.y
        if math.sqrt(dx * dx + dy * dy) <= KEY_REACH + 1.0 then
            d = stationDoorAt(aimed.position)
            how = "under the crosshair"
            if not d then
                d, across = looseDoorAt(aimed.position)
                how = "under the crosshair (loosely)"
            end
        end
    end
    if not d then
        local nd, nAcross = nearestTwo(pos, 2.5)
        if nd and nAcross <= KEY_REACH then d, how = nd, ("the nearest, %.1f m away"):format(nAcross) end
    end
    if not d then
        stats.keyNothing = stats.keyNothing + 1
        log("doors: F: no station door at the player (%s)%s", fmt(pos), aimed and (" -- under the crosshair: %s '%s' at %s"):format(
            tostring(aimed.id), tostring(aimed.name or aimed.class or "?"), fmt(aimed.position)) or "")
        return
    end
    if aimed and aimed.id and how:find("crosshair", 1, true) and native[d.id] ~= aimed.id then
        native[d.id] = aimed.id                              -- learnt: this game's copy of that door
        log("doors: F: %s %s is game door %s here%s", d.id, d.name, tostring(aimed.id),
            across and (" (%.2f m off its place)"):format(across) or "")
    end
    if d.guard and haveSnapshot and accessOk[d.guard] ~= true then
        stats.keyRefused = stats.keyRefused + 1
        log("doors: F at %s %s: %s staff only -- not asked", d.id, d.name, d.guard)
        if Open77.hud and type(Open77.hud.notify) == "function" then pcall(Open77.hud.notify, "Staff only.") end
        return
    end
    if serverOpen[d.id] then
        log("doors: F at %s %s: the server has it open already", d.id, d.name)
        return
    end
    local dx, dy = pos.x - d.x, pos.y - d.y
    local dist = math.sqrt(dx * dx + dy * dy)
    log("doors: F at %s %s (%s, %.1f m): waiting %.1f s for the game to open it", d.id, d.name, how, dist, KEY_WAIT_MS / 1000)
    CreateThread(function()
        Wait(KEY_WAIT_MS)
        local isOpen, s = readOpen(native[d.id])
        if isOpen then
            stats.keyOpened = stats.keyOpened + 1
            log("doors: F at %s %s: the game opened it itself (%s)", d.id, d.name, s and ("locked " .. tostring(s.locked)) or "")
            return
        end
        stats.keyReported = stats.keyReported + 1
        pending[d.id] = { open = true, at = nowMs() }
        reported = reported + 1
        local ok = TriggerServerEvent("crystal_palace:doors:report", { door = d.id, open = true, how = "key" })
        log("doors: F at %s %s: still shut%s -- asked the server to open it for everyone%s", d.id, d.name,
            native[d.id] and (s and (" (locked %s, sealed %s)"):format(tostring(s.locked), tostring(s.sealed)) or "") or
            " (this game has not found its copy yet)", ok == false and " (SEND FAILED)" or "")
    end)
end

-- (r20) /cp_door: what is under the crosshair and the station doors around, in the log and on screen
RegisterCommand("cp_door", function()
    local x, y, z = Open77.character.position()
    local pos = type(x) == "number" and { x = x, y = y, z = z } or nil
    local aimed = aimedDoor()
    local nd, nAcross = nearestTwo(aimed and aimed.position or pos, 30.0)
    local text = ("aimed: %s; nearest station door: %s"):format(
        aimed and ("%s '%s' (%s) at %s, open %s, locked %s"):format(tostring(aimed.id), tostring(aimed.name or "?"),
            tostring(aimed.class or "?"), fmt(aimed.position), tostring(aimed.open), tostring(aimed.locked)) or "nothing",
        nd and ("%s %s at %s, %.2f m across%s"):format(nd.id, nd.name, fmt(nd), nAcross,
            native[nd.id] and (", this game's copy " .. tostring(native[nd.id])) or ", not found in this game yet") or "none within 30 m")
    log("doors: /cp_door at %s: %s", fmt(pos), text)
    if Open77.hud and type(Open77.hud.notify) == "function" then pcall(Open77.hud.notify, text) end
end, false)

if not D or type(D.near) ~= "function" then
    log("doors: this client has no Open77.doors (door backend) -- the palace's doors work in this game alone, unsynced")
    hello("no door backend")
else
    CreateThread(function()
        Wait(1500)
        hello("resource start")
        while true do
            local ok, err = pcall(scan)
            if not ok then failed("the door scan", err) end
            Wait(SCAN_MS)
        end
    end)
end
