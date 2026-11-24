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
--   * (r26) the airlocks (the server names them in its snapshot: the Sky Deck's round door): the game's own opening is
--     off on them (Open77.doors.setInteractionAllowed); F or the game's interact at one asks the server for a cycle
--     (crystal_palace:airlock:request) -- the server vents it, the announcer speaks and the door opens for everyone at
--     the cycle's end. This game times the door's opening and closing (from its command to the door at rest) and tells
--     the server, which lines the seal's clunk up with it.
--   * (r26) a change the server sends is shown at once (not at the next scan): the door moves with the server's sounds.
--   * (r26b) a door this game moves is in transit until it is at rest that way (seen moving, or TRANSIT_SETTLE_MS after
--     the command), at most its opening time and a margin (the Cynosure door takes 6.3..6.6 s): no report and no second
--     command meanwhile; a door that came to rest that way and then moves again is the player's. r26 took the door's
--     old state, read in the first scan after its own command (before the door starts to move), for the player's move:
--     it told the server "this player shut it" right after the server opened it (the server shut it again) and "opened
--     it" right after it shut an airlock (the server cycled it again), and sent the same command twice.
--   * (r27b) the slow doors (the server names them: the Sky Port's two Cynosure airlock doors, 5.4 s to slide): every
--     change the server sends is shown, whatever this game's last look said (r27 skipped one when its last look already
--     had it that way -- a door stuck half way read "open" and stayed shut); a change told again (the server repeats it
--     at 3, 7 and 12 s) is shown when this game does not show it yet; a door not at rest that way well after its
--     opening time is told again (up to 3 times); and the server hears when it came to rest that way, or why not
--     (crystal_palace:doors:shown), so its log says in which games each change was shown.
-- Everything is logged as [crystal_palace] doors: ... in the game's Open77 log: the first doors found, every change it
-- makes and why, every report, every failure (at most once a minute each), a summary every minute on the station.
local VERSION = "0.20.0"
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
local ASK_GAP_MS = 1200            -- (r26) an airlock: F and the interact of one press are one ask
local TIME_POLL_MS = 50            -- (r26) an airlock's door is timed this finely after this game moves it ...
local TIME_MAX_MS = 12000          -- ... for at most this long
local TIME_GAP_MS = 20000          -- ... and told to the server at most this often per door and way
local TRANSIT_MARGIN_MS = 1500     -- (r26b) a door this game moved is in transit for its opening time and this ...
local TRANSIT_DEFAULT_MS = 3000    -- ... (this long when the game does not say its opening time) ...
local TRANSIT_MAX_MS = 15000       -- ... at most this long; it ends sooner when the door is at rest that way (seen moving,
local TRANSIT_SETTLE_MS = 600      -- or this long after the command), or moves again after it came to rest (the player)
local FOLLOW_EXTRA_MS = 4000       -- (r27b) a slow door not at rest the server's way this long past its opening time ...
local FOLLOW_RETRIES = 3           -- ... is told again, at most this many times; then the server hears it did not move
local FOLLOW_FIND_MS = 20000       -- ... and one whose copy this game has not found this long after the change (within
local FOLLOW_RADIUS = 45.0         -- this) is reported as not shown
local START_MS = 1500              -- (r27b) a slow door that has not started moving this long after a command: shown again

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
local airlocks = {}                -- (r26) station door id -> true: the server's airlocks
local policy = {}                  -- (r26) station door id -> the game's door id whose own opening this game turned off
local nativeToId = {}              -- (r26) the game's door id -> station door id
local askedAt = {}                 -- (r26) station door id -> when this game last asked for its cycle
local timedAt = {}                 -- (r26) "id:open"/"id:close" -> when this game last told the server a timing
local fieldsNoted = {}             -- (r26) station door id -> true once its live state's fields were logged
local transit = {}                 -- (r26b) station door id -> { open, at, untilMs, sawBusy } while the door this game moved moves
local moveMs = {}                  -- (r26b) "id:open"/"id:close" -> how long this game measured it (ms)
local openingTime = {}             -- (r26b) station door id -> the game's openingTime (seconds) of its door
local stats2 = { asks = 0, timings = 0, transits = 0, transitLate = 0, held = 0 }
local slowDoors = {}               -- (r27b) station door id -> true: the server's slow doors (followed and acknowledged)
local revOf = {}                   -- (r27b) station door id -> the revision of the server's last change this game has
local follow = {}                  -- (r27b) station door id -> { rev, open, at, retries, nextAt, why } until at rest that way
local stats3 = { followed = 0, shown = 0, notShown = 0, retold = 0, again = 0, againShown = 0, stale = 0, notStarted = 0 }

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

--- (r26) the live door's fields that say how it moves (logged once per airlock, sent with a timing)
local function moveFields(st)
    local out = {}
    if type(st) ~= "table" then return out end
    for k, v in pairs(st) do
        if type(k) == "string" and (type(v) == "number" or type(v) == "boolean" or type(v) == "string") then
            local lk = k:lower()
            if lk:find("speed", 1, true) or lk:find("time", 1, true) or lk:find("type", 1, true) or lk:find("side", 1, true)
                or lk:find("auto", 1, true) or lk == "busy" then
                out[k] = v
            end
        end
    end
    return out
end

local function fieldsText(f)
    local parts = {}
    for k, v in pairs(f) do parts[#parts + 1] = k .. "=" .. tostring(v) end
    table.sort(parts)
    return table.concat(parts, ", ")
end

--- the game's own state of door nid: open (bool) and the state table, or nil
local function readOpen(nid)
    if not nid or type(D.state) ~= "function" then return nil end
    local ok, s = pcall(D.state, nid)
    if ok and type(s) == "table" then return s.open == true, s end
    return nil
end

--- (r26) after this game moves an airlock's door: how long until it is at rest the way it was sent (from the command;
--- `moving` from when it was first seen busy), to the server (it lines the seal up with the closing)
local timeTok = {}                 -- (r27b) station door id -> the timing under way (a new command ends the old one)
local function timeDoor(d, nid, wantOpen)
    if type(D.state) ~= "function" then return end
    local tok = {}
    timeTok[d.id] = tok
    CreateThread(function()
        local t0, busyAt, wasBusy = nowMs(), nil, false
        while nowMs() - t0 < TIME_MAX_MS do
            Wait(TIME_POLL_MS)
            if timeTok[d.id] ~= tok then return end     -- (r27b) commanded again: that command is timed instead
            local ok, st = pcall(D.state, nid)
            if not ok or type(st) ~= "table" then return end
            if st.busy == true then
                wasBusy = true
                busyAt = busyAt or nowMs()
            elseif (st.open == true) == wantOpen and (wasBusy or nowMs() - t0 >= 400) then
                local ms = nowMs() - t0
                local way = wantOpen and "open" or "close"
                log("doors: %s %s %s in %d ms in this game (moving %s ms)%s", d.id, d.name, wantOpen and "opened" or "shut",
                    ms, busyAt and tostring(nowMs() - busyAt) or "?", wasBusy and "" or " (never seen busy)")
                local k = d.id .. ":" .. way
                moveMs[k] = ms
                if transit[d.id] and transit[d.id].open == wantOpen then transit[d.id] = nil end   -- (r26b) at rest
                if airlocks[d.id] and (not timedAt[k] or nowMs() - timedAt[k] >= TIME_GAP_MS) then
                    timedAt[k] = nowMs()
                    stats2.timings = stats2.timings + 1
                    TriggerServerEvent("crystal_palace:airlock:timing", { door = d.id, action = way, ms = ms,
                        moving = busyAt and (nowMs() - busyAt) or nil, fields = moveFields(st) })
                end
                return
            end
        end
        if timeTok[d.id] ~= tok then return end
        log("doors: %s %s: not at rest %s after %.1f s in this game", d.id, d.name, wantOpen and "open" or "shut",
            TIME_MAX_MS / 1000)
    end)
end

--- (r26b) how long door d may take to move here: the longer of what this game measured and the game's own openingTime
--- (a short measurement may be wrong: r26 timed the airlock at 0.7 s once), and a margin
local function transitMs(d, nid, wantOpen)
    if not openingTime[d.id] and nid and type(D.state) == "function" then         -- (read again until the game says it)
        local ok, st = pcall(D.state, nid)
        openingTime[d.id] = (ok and type(st) == "table" and tonumber(st.openingTime)) or false
    end
    local m = math.max(moveMs[d.id .. ":" .. (wantOpen and "open" or "close")] or 0,
        (openingTime[d.id] and openingTime[d.id] > 0) and openingTime[d.id] * 1000 or 0)
    if m <= 0 then return TRANSIT_DEFAULT_MS end
    return math.max(1000, math.min(TRANSIT_MAX_MS, math.floor(m + TRANSIT_MARGIN_MS)))
end

local function command(d, nid, wantOpen, why)
    local ok = call(D.setOpen, "Open77.doors.setOpen(" .. d.id .. ")", nid, wantOpen, true)
    commanded[d.id] = { open = wantOpen, at = nowMs(), failed = not ok, graceMs = COMMAND_GRACE_MS }   -- (would not move: again in 2 s)
    if ok then
        -- (r26b) in transit until it has moved and come to rest that way: the scans neither report it nor command it
        -- again meanwhile (r26 set lastSeen here and took the old state of the next scan for the player's move)
        local ms = transitMs(d, nid, wantOpen)
        transit[d.id] = { open = wantOpen, at = nowMs(), untilMs = nowMs() + ms, sawBusy = false }
        commanded[d.id].graceMs = math.max(COMMAND_GRACE_MS, ms + 2000)   -- its end is this game's move too
        stats2.transits = stats2.transits + 1
        applied = applied + 1
        log("doors: %s %s %s (%s) -- in transit up to %.1f s", d.id, d.name, wantOpen and "opened" or "shut", why, ms / 1000)
        if airlocks[d.id] or slowDoors[d.id] then timeDoor(d, nid, wantOpen) end
    end
end

--- (r26) ask the server to cycle airlock d (F, the game's interact, a /cp_door test): one ask per press
local function askAirlock(d, how, dist)
    local t = nowMs()
    if askedAt[d.id] and t - askedAt[d.id] < ASK_GAP_MS then return end
    askedAt[d.id] = t
    stats2.asks = stats2.asks + 1
    local ok = TriggerServerEvent("crystal_palace:airlock:request", { door = d.id, how = how })
    log("doors: %s at %s %s (%.1f m): an airlock -- asked the server to cycle it%s", how, d.id, d.name, dist or -1,
        ok == false and " (SEND FAILED)" or "")
end
CrystalPalace.askAirlock = askAirlock

local function report(d, isOpen, dist)
    if pending[d.id] and pending[d.id].open == isOpen then return end
    pending[d.id] = { open = isOpen, at = nowMs() }
    reported = reported + 1
    local ok = TriggerServerEvent("crystal_palace:doors:report", { door = d.id, open = isOpen })
    log("doors: %s %s: this player %s it here (%.1f m away) -- told the server%s", d.id, d.name, isOpen and "opened" or "shut",
        dist, ok == false and " (SEND FAILED)" or "")
end

--- (r27b) a followed slow door: tell the server it came to rest the server's way here (ok), or that it did not and why
local function ack(d, f, ok, note)
    if f.acked then return end
    f.acked = true
    local t = nowMs()
    local way = f.open and "open" or "close"
    local measuredMs = moveMs[d.id .. ":" .. way]
    if ok then stats3.shown = stats3.shown + 1 else stats3.notShown = stats3.notShown + 1 end
    local sent = TriggerServerEvent("crystal_palace:doors:shown", { door = d.id, rev = f.rev, open = f.open, ok = ok,
        ms = t - f.at, moveMs = ok and measuredMs or nil, retries = f.retries, note = note })
    if ok then
        log("doors: %s %s: at rest %s here %.1f s after the server's change (rev %s)%s -- told the server%s", d.id, d.name,
            f.open and "open" or "shut", (t - f.at) / 1000, tostring(f.rev),
            f.retries > 0 and (", told again %d time(s)"):format(f.retries) or "", sent == false and " (SEND FAILED)" or "")
    else
        log("doors: %s %s: NOT %s here %.1f s after the server's change (rev %s): %s -- told the server%s", d.id, d.name,
            f.open and "open" or "shut", (t - f.at) / 1000, tostring(f.rev), tostring(note), sent == false and " (SEND FAILED)" or "")
    end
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
        -- (r26) the airlocks: a door that is no longer one gets the game's own opening back
        local before = airlocks
        airlocks = {}
        for id, yes in pairs(type(msg.airlocks) == "table" and msg.airlocks or {}) do
            if yes and byId[id] then airlocks[id] = true end
        end
        for id, nid in pairs(policy) do
            if not airlocks[id] then
                policy[id] = nil
                if call(D.setInteractionAllowed, "Open77.doors.setInteractionAllowed(" .. id .. ")", nid, true) then
                    log("doors: %s %s is an ordinary door again: the game's own opening is back", id, byId[id].name)
                end
            end
        end
        local al = {}
        for id in pairs(airlocks) do al[#al + 1] = id end
        table.sort(al)
        -- (r26b) how the airlocks' sounds are played here (client/airlock.lua: the clips, the doors, the distances)
        CrystalPalace.airlockAudio = type(msg.airlockAudio) == "table" and msg.airlockAudio or nil
        -- (r27b) the slow doors and the revisions of the bucket's doors
        slowDoors = {}
        for id, yes in pairs(type(msg.slow) == "table" and msg.slow or {}) do
            if yes and byId[id] then slowDoors[id] = true end
        end
        for id, r in pairs(type(msg.revs) == "table" and msg.revs or {}) do
            if byId[id] and tonumber(r) then revOf[id] = tonumber(r) end
        end
        if #al > 0 or next(before) then log("doors: airlocks (F asks the server for a cycle): %s", #al > 0 and table.concat(al, ", ") or "none") end
        local granted, n = {}, 0
        for g, yes in pairs(accessOk) do if yes then granted[#granted + 1] = g end end
        for _ in pairs(serverOpen) do n = n + 1 end
        table.sort(granted)
        local sl = {}
        for id in pairs(slowDoors) do sl[#sl + 1] = id end
        table.sort(sl)
        log("doors: the server's doors (%s): bucket %s, %d open; this player may open staff doors: %s%s", tostring(msg.why),
            tostring(msg.bucket), n, #granted > 0 and table.concat(granted, ", ") or "none",
            #sl > 0 and ("; slow doors (followed until at rest, the server told): " .. table.concat(sl, ", ")) or "")
        return
    end
    for id, isOpen in pairs(msg.doors or {}) do
        local d = byId[id]
        if d then
            local want, tr = isOpen == true, transit[id]
            local rev = type(msg.revs) == "table" and tonumber(msg.revs[id]) or nil
            local followed = slowDoors[id] or airlocks[id]
            if rev and revOf[id] and rev < revOf[id] then
                -- (r27b) older than a change this game already has (a message overtaken by a newer one): ignored
                stats3.stale = stats3.stale + 1
                log("doors: %s %s: the server's change rev %d (%s, %s) is older than rev %d this game has -- ignored", id,
                    d.name, rev, want and "open" or "shut", tostring(msg.why), revOf[id])
            else
                local again = msg.again == true and rev ~= nil and rev == revOf[id]
                if rev then revOf[id] = rev end
                serverOpen[id] = want or nil
                if pending[id] then
                    log("doors: %s %s: the server %s (%s)", id, d.name, isOpen and "opened it for everyone" or "keeps it shut",
                        tostring(msg.why))
                    pending[id] = nil
                end
                -- (r27b) a slow door is followed until it is at rest that way here, and the server is told
                local f = follow[id]
                if followed and not (again and f and f.rev == rev) then
                    if f and not f.acked then
                        log("doors: %s %s: the server changed it again (rev %s) before rev %s came to rest here", id, d.name,
                            tostring(rev), tostring(f.rev))
                    end
                    follow[id] = { rev = rev, open = want, at = nowMs(), retries = 0, why = tostring(msg.why) }
                    stats3.followed = stats3.followed + 1
                end
                if again then
                    -- (r27b) told again: shown when this game does not show it yet -- not at rest that way, and not seen
                    -- moving there (a command the game took and did nothing with left this game thinking it was moving)
                    stats3.again = stats3.again + 1
                    if onStation and D and native[id] then
                        local isNow, st = readOpen(native[id])
                        local atRest = type(st) == "table" and st.busy ~= true and isNow == want
                        local movingThere = type(st) == "table" and st.busy == true and tr and tr.open == want
                        if not atRest and not movingThere then
                            stats3.againShown = stats3.againShown + 1
                            transit[id] = nil
                            command(d, native[id], want, ("%s: this game did not show it yet (%s)"):format(tostring(msg.why),
                                type(st) == "table" and (st.busy == true and "moving" or (isNow and "open" or "shut")) or "no state"))
                        end
                    end
                elseif onStation and D and native[id] and not (tr and tr.open == want)
                    and (followed or lastSeen[id] ~= want or tr) then
                    -- (r26) shown at once, not at the next scan: the door moves with the server's sounds (the airlock's
                    -- release and seal start with this message). (r26b) Not again while it moves there already. (r27b) A
                    -- slow door whatever this game's last look said: a door stuck half way read "open" and stayed shut.
                    -- (r27b) A repeat of a change this game never had: the first did not reach it -- said so.
                    local why = isOpen and "the server opened it" or "the server shut it"
                    if msg.again == true then why = why .. " -- " .. tostring(msg.why) .. "; the first did not reach this game" end
                    command(d, native[id], want, why)
                elseif onStation and followed and not native[id] then
                    local x, y = Open77.character.position()
                    local dist = type(x) == "number" and math.sqrt((x - d.x) ^ 2 + (y - d.y) ^ 2) or -1
                    log("doors: %s %s: the server %s it (rev %s); this game has not found its copy yet (%.0f m away) -- shown when "
                        .. "it does", id, d.name, want and "opened" or "shut", tostring(rev), dist)
                end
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
            policy, nativeToId = {}, {}      -- (r26) the game's door ids change when the station streams in again
            transit, openingTime = {}, {}    -- (r26b)
            follow = {}                      -- (r27b)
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
            nativeToId[tostring(n.id)] = d.id
            -- (r26) an airlock: the game's own opening off (F and the interact ask the server for a cycle)
            if airlocks[d.id] and policy[d.id] ~= n.id then
                if call(D.setInteractionAllowed, "Open77.doors.setInteractionAllowed(" .. d.id .. ")", n.id, false) then
                    policy[d.id] = n.id
                    log("doors: %s %s (%s) is an airlock: the game's own opening is off -- F or interact asks the server "
                        .. "to cycle it", d.id, d.name, tostring(n.id))
                end
                if not fieldsNoted[d.id] then
                    fieldsNoted[d.id] = true
                    local okS, st = pcall(D.state, n.id)
                    log("doors: %s %s: how it moves here: %s", d.id, d.name, fieldsText(moveFields(okS and st or n)))
                end
            end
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
            -- (r26b) a door this game moved: in transit until it has moved and is at rest that way, or its time is up
            local tr = transit[d.id]
            if tr then
                if n.busy then tr.sawBusy = true end
                local atRest = not n.busy and isOpen == tr.open
                if atRest then tr.reached = true end
                if atRest and (tr.sawBusy or t - tr.at >= TRANSIT_SETTLE_MS) then
                    transit[d.id], tr = nil, nil                 -- arrived
                elseif tr.reached and not n.busy and isOpen ~= tr.open then
                    transit[d.id], tr = nil, nil                 -- it was at rest that way and moved again: the player's
                elseif (slowDoors[d.id] or airlocks[d.id]) and not tr.sawBusy and not n.busy and isOpen ~= tr.open
                    and t - tr.at >= START_MS then
                    -- (r27b) a slow door that never started moving: the game took the command and did nothing with it --
                    -- the server's way is shown again just below (not after the whole transit time)
                    stats3.notStarted = stats3.notStarted + 1
                    log("doors: %s %s: did not start moving %.1f s after this game %s it (still %s) -- shown again", d.id,
                        d.name, (t - tr.at) / 1000, tr.open and "opened" or "shut", isOpen and "open" or "shut")
                    transit[d.id], tr = nil, nil
                elseif t >= tr.untilMs then
                    if isOpen ~= tr.open or n.busy then
                        stats2.transitLate = stats2.transitLate + 1
                        log("doors: %s %s: %s %.1f s after this game %s it%s -- following the server again", d.id, d.name,
                            n.busy and "still moving" or (isOpen and "open" or "shut"), (t - tr.at) / 1000,
                            tr.open and "opened" or "shut", tr.sawBusy and "" or " (never seen moving)")
                    end
                    transit[d.id], tr = nil, nil
                else
                    stats2.held = stats2.held + 1          -- moving: no report, no second command
                end
            end
            if not tr and not n.busy then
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
                    local mine = c and c.open == isOpen and t - c.at < (c.graceMs or COMMAND_GRACE_MS)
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
    -- (r27b) the followed slow doors: at rest the server's way -> the server is told; not, well past the door's own
    -- opening time -> told again (FOLLOW_RETRIES), then the server is told it did not move; a copy this game has not found
    -- near the player FOLLOW_FIND_MS after the change -> the server is told that
    for id, f in pairs(follow) do
        local d = byId[id]
        if d and not f.acked then
            local nid = native[id]
            if nid then
                local isNow, st = readOpen(nid)
                if type(st) == "table" then
                    if st.busy ~= true and isNow == f.open then
                        ack(d, f, true)
                    else
                        local limit = ((openingTime[id] and openingTime[id] > 0) and openingTime[id] * 1000 or TRANSIT_DEFAULT_MS)
                            + FOLLOW_EXTRA_MS
                        f.nextAt = f.nextAt or (f.at + limit)
                        if t >= f.nextAt then
                            local how = st.busy == true and "still moving" or (isNow and "at rest open" or "at rest shut")
                            if f.retries < FOLLOW_RETRIES then
                                f.retries = f.retries + 1
                                stats3.retold = stats3.retold + 1
                                log("doors: %s %s: %s %.1f s after the server's change (rev %s: %s) -- told again (%d of %d)",
                                    id, d.name, how, (t - f.at) / 1000, tostring(f.rev), f.open and "open" or "shut",
                                    f.retries, FOLLOW_RETRIES)
                                transit[id] = nil
                                command(d, nid, f.open, ("told again by this game (%d of %d): %s"):format(f.retries,
                                    FOLLOW_RETRIES, how))
                                f.nextAt = t + limit
                            else
                                ack(d, f, false, ("%s %.1f s after the change, told %d more time(s) (busy %s, open %s)"):format(
                                    how, (t - f.at) / 1000, f.retries, tostring(st.busy), tostring(isNow)))
                            end
                        end
                    end
                end
            elseif t - f.at >= FOLLOW_FIND_MS then
                local dist = math.sqrt((x - d.x) ^ 2 + (y - d.y) ^ 2)
                if dist <= FOLLOW_RADIUS then
                    ack(d, f, false, ("this game has not found its copy of the door (%.0f m away)"):format(dist))
                else
                    f.acked = true                    -- far off: not drawn here, nothing to say
                end
            end
        end
        if f.acked then follow[id] = nil end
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
            .. "%d opened by the game, %d asked of the server, %d refused, %d at no station door; airlocks: %d ask(s), %d "
            .. "timing(s); doors this game moved: %d, %d of them past their time, %d look(s) held while moving; slow doors: "
            .. "%d change(s) followed, %d shown, %d not shown, %d told again by this game, %d repeated by the server (%d shown "
            .. "then), %d old change(s) ignored, %d that did not start moving shown again"):format(
            stats.scans, stats.around, stats.matched, stats.loose, stats.unmatched, found, applied,
            reported, stats.keys, stats.keyOpened, stats.keyReported, stats.keyRefused, stats.keyNothing, stats2.asks,
            stats2.timings, stats2.transits, stats2.transitLate, stats2.held, stats3.followed, stats3.shown, stats3.notShown,
            stats3.retold, stats3.again, stats3.againShown, stats3.stale, stats3.notStarted)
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
    if airlocks[d.id] then                      -- (r26) an airlock: the server cycles it, then opens it for everyone
        askAirlock(d, "F", dist)
        return
    end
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

-- (r26) the game's interact on a door: on an airlock (its own opening off) it is an ask for the cycle
AddEventHandler("open77:doorInteract", function(door, activator, allowed)
    local id = nativeToId[tostring(door)]
    if not id or not airlocks[id] then return end
    local d = byId[id]
    local x, y = Open77.character.position()
    if type(x) ~= "number" then return end
    local dist = math.sqrt((x - d.x) ^ 2 + (y - d.y) ^ 2)
    if dist > KEY_REACH + 1.0 then return end   -- not this player's interact (somebody else's, far off)
    askAirlock(d, "interact (allowed " .. tostring(allowed) .. ")", dist)
end)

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
