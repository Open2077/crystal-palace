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
-- Everything is logged as [crystal_palace] doors: ... in the game's Open77 log: the first doors found, every change it
-- makes and why, every report, every failure (at most once a minute each).
local VERSION = "0.12.0"
local SCAN_MS = 250                -- how often the doors around the player are looked at
local NEAR_RADIUS = 45.0           -- Open77.doors.near's radius
local MATCH_ACROSS = 0.9           -- a game door within this of a station door's place (across) is that door
local MATCH_HEIGHT = 1.5           -- ... and within this in height
local REPORT_REACH = 3.5           -- the player opened it: they stand this close to the door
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
    local t, unmatched = nowMs(), 0
    for _, n in ipairs(near) do
        local d = stationDoorAt(n.position)
        if not d then
            unmatched = unmatched + 1
        else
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
end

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
