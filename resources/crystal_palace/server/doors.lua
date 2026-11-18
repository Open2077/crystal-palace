-- Crystal Palace (server): the station's doors -- one door for everyone.
--
-- Every doorway of the palace has a real door (the world package, r17): a game Door device that opens when a player
-- presses the interact key on it. In Cyberpunk that opens the door in the player's own game only. This file makes it
-- one door for everyone in the same routing bucket:
--   * a game reports the doors its own player opened (client/doors.lua: its door moved open while the server had it
--     shut); the server checks the report -- the player stands in that door's reach, and for a staff door holds the
--     staff guard's permission -- and opens the door in every game of that bucket;
--   * config.doors.closeAfterMs after it opened, once nobody stands in the doorway, the server closes it everywhere;
--   * a game that says hello, or whose player changes bucket, gets the open doors of its bucket and which staff doors
--     it may open (its game keeps the others locked); a player who changes bucket in a doorway -- a hotel room's
--     private copy and the corridor -- takes the open door with them;
--   * a report the server refuses is answered with "keep it shut" to that game alone, and logged;
--   * (r26b) a report against the server's own change of an airlock, while the change still settles in the games (its
--     measured opening or closing and a margin; other doors: config.doors.settleMs, off by default -- a player may open
--     a door again the moment it shut), is the door still moving in the reporting game -- it read the old state before
--     its copy started to move -- not its player (nobody opens an airlock by hand): dropped, logged, and that game told
--     the server's state again. (r26: two such reports shut doors the server had just opened, and one cycled the Sky
--     Deck's airlock again; the games no longer send them -- client/doors.lua -- this is the server's own guard.)
-- Operators: /cp_doors [status | open <id> | close <id> | find <words>].  Doors that open by themselves for a player who
-- walks up (config.doors.autoOpen, by kind of doorway) are opened by the server the same way.
-- Every open, close, carry and refusal is logged as "[crystal_palace] doors: ...", with a summary every logEveryMs.
local cfg = CrystalPalace.config
local dcfg = cfg.doors
local layout = CrystalPalace.layout
local log, notify, fmtPos = CrystalPalace.log, CrystalPalace.notify, CrystalPalace.fmtPos

local doors = {}          -- id -> door (world coordinates, from the generated layout)
local byCell = {}         -- "cx:cy" -> list of doors (16 m cells, for reach and doorway checks)
local CELL = 16.0
local open = {}           -- bucket -> { id -> { by = playerId, at = ms, why = text } }
local bucketOf = {}       -- playerId -> the bucket this file last saw the player in
local access = {}         -- playerId -> { guard = true/false } as last sent
local reports = {}        -- playerId -> list of report times (rate limit)
local holdNoted = {}      -- bucket:id -> true once "held open" was logged for this opening
local changed = {}        -- (r26b) bucket:id -> { open = bool, at = ms }: the server's last change of that door
local stats = { opened = 0, closed = 0, refused = 0, carried = 0, held = 0, snapshots = 0, auto = 0, settling = 0, since = 0 }

local function nowMs() return GetGameTimer() end

local function cellKey(x, y) return math.floor(x / CELL) .. ":" .. math.floor(y / CELL) end

for _, d in ipairs(layout.doors or {}) do
    d.cx, d.cy = d.cx or d.x, d.cy or d.y          -- the middle of the opening (the pivot of a hotel room's panel is beside it)
    doors[d.id] = d
    local k = cellKey(d.cx, d.cy)
    byCell[k] = byCell[k] or {}
    table.insert(byCell[k], d)
end

local function count(t) local n = 0 for _ in pairs(t) do n = n + 1 end return n end

--- Doors within r metres (across) of a position, with their distance.
local function doorsNear(pos, r)
    local out = {}
    local x0, x1 = math.floor((pos.x - r) / CELL), math.floor((pos.x + r) / CELL)
    local y0, y1 = math.floor((pos.y - r) / CELL), math.floor((pos.y + r) / CELL)
    for cx = x0, x1 do
        for cy = y0, y1 do
            for _, d in ipairs(byCell[cx .. ":" .. cy] or {}) do
                local dx, dy = pos.x - d.cx, pos.y - d.cy
                local across = math.sqrt(dx * dx + dy * dy)
                if across <= r and math.abs((pos.z or d.z) - (d.z + 1.0)) <= 3.0 then
                    out[#out + 1] = { door = d, dist = across }
                end
            end
        end
    end
    table.sort(out, function(a, b) return a.dist < b.dist end)
    return out
end

local function describeDoor(d)
    return ("%s %s%s"):format(d.id, d.name, d.guard and (" [" .. d.guard .. "]") or "")
end

--- The palace's buckets: the station's, the hotel rooms' and the private copies'.
local function palaceBucket(b)
    b = tonumber(b)
    if not b then return false end
    if b == cfg.bucket then return true end
    local h = cfg.hotel
    if h and b > h.roomBucketBase and b <= h.roomBucketBase + 500 then return true end
    if h and b > h.privateBucketBase and b <= h.privateBucketBase + (h.maxPlayerId or 4096) then return true end
    return false
end

local function playersIn(bucket)
    local out = {}
    for id, pos in pairs(Open77.players.positions() or {}) do
        if tonumber(pos.bucket) == bucket then out[tonumber(id)] = pos end
    end
    return out
end

local function send(playerId, payload)
    local ok, sent, reason = pcall(TriggerClientEvent, "crystal_palace:doors:set", playerId, payload)
    if not ok or sent == false then
        log("doors: sending %s to player %s failed: %s", payload.why or "a change", tostring(playerId),
            tostring(ok and reason or sent))
    end
end

local function broadcast(bucket, changes, why)
    local n = 0
    for id in pairs(playersIn(bucket)) do
        send(id, { doors = changes, why = why })
        n = n + 1
    end
    return n
end

local function setOpen(bucket, d, isOpen, by, why)
    open[bucket] = open[bucket] or {}
    local cur = open[bucket][d.id]
    if isOpen then
        if cur then
            cur.at, cur.by, cur.why = nowMs(), by, why      -- opened again: the timer starts over
            return false
        end
        open[bucket][d.id] = { by = by, at = nowMs(), why = why }
        stats.opened = stats.opened + 1
    else
        if not cur then return false end
        open[bucket][d.id] = nil
        holdNoted[bucket .. ":" .. d.id] = nil
        stats.closed = stats.closed + 1
    end
    changed[bucket .. ":" .. d.id] = { open = isOpen, at = nowMs() }
    local n = broadcast(bucket, { [d.id] = isOpen }, why)
    log("doors: %s %s in bucket %d (%s) -- sent to %d game(s)", describeDoor(d), isOpen and "OPEN" or "closed", bucket, why, n)
    -- (r26) who else follows the doors: the airlock (server/airlock.lua) plays its release and its seal with them
    for _, fn in ipairs(CrystalPalace.doorListeners or {}) do
        local ok, err = pcall(fn, bucket, d, isOpen, by, why)
        if not ok then log("doors: a listener failed on %s: %s", d.id, tostring(err)) end
    end
    return true
end

--- The staff guards this player may pass (CrystalPalace.allowed: config.guards' permissions).
local function accessOf(playerId)
    local out = {}
    for guard in pairs(cfg.guards or {}) do
        local ok, yes = pcall(CrystalPalace.allowed, playerId, guard)
        out[guard] = ok and yes == true
    end
    return out
end

local function snapshot(playerId, bucket, why)
    local ids = {}
    for id in pairs((bucket and open[bucket]) or {}) do ids[id] = true end
    local acc = accessOf(playerId)
    access[playerId] = acc
    -- (r26) the airlocks: their F and interact ask the server for a cycle (server/airlock.lua), the game's own opening off
    local airlocks = type(CrystalPalace.airlockIds) == "function" and CrystalPalace.airlockIds() or {}
    -- (r26b) and how their sounds are played: each game plays them on the server's cue (the clips to decode ahead)
    local airlockAudio = type(CrystalPalace.airlockAudio) == "function" and CrystalPalace.airlockAudio() or nil
    send(playerId, { snapshot = true, bucket = bucket, doors = ids, access = acc, closeAfterMs = dcfg.closeAfterMs,
                     airlocks = airlocks, airlockAudio = airlockAudio, why = why })
    stats.snapshots = stats.snapshots + 1
    local granted = {}
    for g, yes in pairs(acc) do if yes then granted[#granted + 1] = g end end
    table.sort(granted)
    log("doors: player %d (%s): bucket %s, %d door(s) open there, staff doors: %s", playerId, why, tostring(bucket),
        count(ids), #granted > 0 and table.concat(granted, ", ") or "none")
end

local function refuse(playerId, d, reason, pos)
    stats.refused = stats.refused + 1
    log("doors: REFUSED player %d at %s on %s: %s -- told to keep it shut", playerId, fmtPos(pos), d and describeDoor(d) or "?",
        reason)
    if d then send(playerId, { doors = { [d.id] = false }, why = "refused: " .. reason }) end
end

local function rateOk(playerId)
    local t, list = nowMs(), reports[playerId] or {}
    local keep = {}
    for _, at in ipairs(list) do if t - at < 1000 then keep[#keep + 1] = at end end
    if #keep >= (dcfg.reportsPerSecond or 6) then reports[playerId] = keep return false end
    keep[#keep + 1] = t
    reports[playerId] = keep
    return true
end

--- A game says its player opened (or closed) door `id`.
local function onReport(playerId, id, wantOpen, why)
    local pos = Open77.players.position(playerId)
    local d = doors[id]
    if not d then return refuse(playerId, nil, "no door " .. tostring(id), pos) end
    if not rateOk(playerId) then return refuse(playerId, d, "too many reports", pos) end
    if not pos then return refuse(playerId, d, "no position", pos) end
    local bucket = tonumber(pos.bucket)
    if not palaceBucket(bucket) then return refuse(playerId, d, "bucket " .. tostring(bucket) .. " is not the palace's", pos) end
    local dx, dy = pos.x - d.cx, pos.y - d.cy
    local across = math.sqrt(dx * dx + dy * dy)
    if across > dcfg.reach then
        return refuse(playerId, d, ("%.1f m away (reach %.1f)"):format(across, dcfg.reach), pos)
    end
    -- r18: on another level (e.g. just taken up to the Sky Deck by a guard, right above the door): said as such
    if math.abs(pos.z - (d.z + 1.0)) > 3.0 then
        return refuse(playerId, d, ("%.1f m %s the door's floor (%.1f m across: the door is on another level)"):format(
            math.abs(pos.z - d.z), pos.z > d.z and "above" or "below", across), pos)
    end
    if d.guard then
        local ok, yes, perm = pcall(CrystalPalace.allowed, playerId, d.guard)
        if not (ok and yes) then
            local spec = cfg.guards[d.guard] or {}
            notify(playerId, "warning", (spec.label or "Staff area") .. ": " .. (spec.doorText or "staff only") .. ".", 4000)
            return refuse(playerId, d, "not " .. (spec.who or (d.guard .. " staff")) .. " (" .. tostring(ok and perm or yes) .. ")", pos)
        end
    end
    -- (r26b) against the server's own change, while it settles in the games: the door still moving there, not the player
    local serverHas = (open[bucket] and open[bucket][d.id]) and true or false
    local ch = changed[bucket .. ":" .. d.id]
    if wantOpen ~= serverHas and ch and ch.open == serverHas then
        local settle = (type(CrystalPalace.doorSettleMs) == "function" and CrystalPalace.doorSettleMs(d.id)) or dcfg.settleMs or 0
        local age = nowMs() - ch.at
        if settle > 0 and age < settle then
            stats.settling = stats.settling + 1
            log("doors: player %d's report on %s (%s, %.1f m away) dropped: the server %s it %.1f s ago and that settles for "
                .. "%.1f s -- the door is still moving in their game; told them again", playerId, describeDoor(d), why, across,
                serverHas and "opened" or "shut", age / 1000, settle / 1000)
            send(playerId, { doors = { [d.id] = serverHas }, why = "the server's change is still settling" })
            return
        end
    end
    -- (r26) an airlock opens at the end of its cycle: a game that opened one itself asked for the cycle, and keeps it shut
    if wantOpen and not (open[bucket] and open[bucket][d.id]) and type(CrystalPalace.airlockAsk) == "function"
        and CrystalPalace.airlockAsk(playerId, d.id, "report: " .. why, pos) then
        send(playerId, { doors = { [d.id] = false }, why = "an airlock: it opens when its cycle ends" })
        return
    end
    if wantOpen then
        setOpen(bucket, d, true, playerId, ("player %d %s, %.1f m away"):format(playerId, why, across))
    else
        -- a player shut it in their game: shut it for everyone unless somebody stands in the doorway
        for id2, p2 in pairs(playersIn(bucket)) do
            if id2 ~= playerId then
                local ex, ey = p2.x - d.cx, p2.y - d.cy
                if math.sqrt(ex * ex + ey * ey) <= dcfg.clearRadius and math.abs(p2.z - (d.z + 1.0)) <= 2.5 then
                    log("doors: player %d shut %s in their game, player %d stands in the doorway: kept open", playerId,
                        describeDoor(d), id2)
                    send(playerId, { doors = { [d.id] = true }, why = "somebody stands in the doorway" })
                    return
                end
            end
        end
        if not setOpen(bucket, d, false, playerId, ("player %d shut it in their game"):format(playerId)) then
            log("doors: player %d shut %s in their game (it was shut for everyone)", playerId, describeDoor(d))
        end
    end
end

RegisterNetEvent("crystal_palace:doors:report", function(report)
    local id = tonumber(source)
    if not id or type(report) ~= "table" or type(report.door) ~= "string" then return end
    local how = report.open == false and "shut it" or (report.how == "key" and "pressed F at it (it stayed shut in their game)"
        or "opened it")
    onReport(id, report.door:sub(1, 8), report.open ~= false, how)
end)

-- (r20) once per session a game says how its door scan went on the station: how many game doors it saw, how many it
-- matched to station doors (and how many only loosely, a little off their place), and a few that matched none with
-- where they are and the nearest station door -- the server's log then tells why doors do or do not move in that game.
local diagSeen = {}
RegisterNetEvent("crystal_palace:doors:diag", function(info)
    local id = tonumber(source)
    if not id or type(info) ~= "table" or diagSeen[id] then return end
    diagSeen[id] = true
    local function num(v) return tonumber(v) or 0 end
    log("doors: player %d's game (client %s): %d scan(s) on the station, up to %d game door(s) around, up to %d matched to "
        .. "station doors (%d loosely), up to %d matching none; %d station door(s) found", id, tostring(info.version),
        num(info.scans), num(info.around), num(info.matched), num(info.loose), num(info.unmatched), num(info.found))
    if type(info.sample) == "table" then
        for i = 1, math.min(#info.sample, 8) do
            local u = info.sample[i]
            if type(u) == "table" then
                log("doors:   game door %s '%s' (%s%s) at %s matched none -- nearest station door %s, %s m across, %s m in "
                    .. "height", tostring(u.id):sub(1, 24), tostring(u.name):sub(1, 40), tostring(u.class):sub(1, 40),
                    u.lift and ", a lift door" or "", tostring(u.at):sub(1, 40), tostring(u.nearest or "none"),
                    tostring(u.across or "?"), tostring(u.dz or "?"))
            end
        end
    end
end)
AddEventHandler("playerDropped", function()
    local id = tonumber(source)
    if id then diagSeen[id] = nil end
end)

RegisterNetEvent("crystal_palace:doors:hello", function(info)
    local id = tonumber(source)
    if not id then return end
    local pos = Open77.players.position(id)
    local bucket = pos and tonumber(pos.bucket) or nil
    bucketOf[id] = bucket
    log("doors: player %d's game: %s door(s) in its station list, door backend %s, client %s", id,
        type(info) == "table" and tostring(info.doors) or "?", type(info) == "table" and tostring(info.backend) or "?",
        type(info) == "table" and tostring(info.version) or "?")
    snapshot(id, bucket, "hello")
end)

AddEventHandler("playerDropped", function()
    local id = tonumber(source)
    if not id then return end
    bucketOf[id], access[id], reports[id] = nil, nil, nil
end)

-- ------------------------------------------------------------------ the doors' clock
local lastSummary, lastAccess = 0, 0
CreateThread(function()
    while true do
        Wait(dcfg.tickMs)
        local t = nowMs()
        local positions = Open77.players.positions() or {}
        -- players who changed bucket: the new bucket's open doors, and a door they stand in comes with them
        for idRaw, pos in pairs(positions) do
            local id = tonumber(idRaw)
            local b = tonumber(pos.bucket)
            local before = bucketOf[id]
            if before ~= b and before ~= nil then
                bucketOf[id] = b
                if palaceBucket(b) then
                    if palaceBucket(before) then
                        for _, near in ipairs(doorsNear(pos, dcfg.carryRadius)) do
                            if open[before] and open[before][near.door.id] then
                                stats.carried = stats.carried + 1
                                setOpen(b, near.door, true, id, ("player %d came through it from bucket %d"):format(id, before))
                            end
                        end
                    end
                    snapshot(id, b, ("moved from bucket %d"):format(before))
                end
            elseif before == nil and palaceBucket(b) then
                bucketOf[id] = b         -- first seen on the station before its game said hello: hello sends the snapshot
            end
        end
        -- doors that open by themselves (config.doors.autoOpen) for a permitted player who walks up
        if next(dcfg.autoOpen or {}) then
            for idRaw, pos in pairs(positions) do
                local id, b = tonumber(idRaw), tonumber(pos.bucket)
                if palaceBucket(b) then
                    for _, near in ipairs(doorsNear(pos, dcfg.autoRadius)) do
                        local d = near.door
                        if dcfg.autoOpen[d.kind] and not (open[b] and open[b][d.id]) then
                            local ok, yes = true, true
                            if d.guard then ok, yes = pcall(CrystalPalace.allowed, id, d.guard) end
                            if ok and yes then
                                stats.auto = stats.auto + 1
                                setOpen(b, d, true, id, ("player %d walked up (%.1f m)"):format(id, near.dist))
                            end
                        end
                    end
                end
            end
        end
        -- close what has been open long enough, unless somebody stands in the doorway
        for bucket, list in pairs(open) do
            local here = nil
            for id, o in pairs(list) do
                local after = (type(CrystalPalace.doorHoldMs) == "function" and CrystalPalace.doorHoldMs(id)) or dcfg.closeAfterMs
                if t - o.at >= after then
                    here = here or playersIn(bucket)
                    local d = doors[id]
                    local blocker = nil
                    for pid, p in pairs(here) do
                        local ex, ey = p.x - d.cx, p.y - d.cy
                        if math.sqrt(ex * ex + ey * ey) <= dcfg.clearRadius and math.abs(p.z - (d.z + 1.0)) <= 2.5 then
                            blocker = pid break
                        end
                        if dcfg.autoOpen and dcfg.autoOpen[d.kind] and math.sqrt(ex * ex + ey * ey) <= dcfg.autoRadius then
                            blocker = pid break
                        end
                    end
                    if blocker then
                        if not holdNoted[bucket .. ":" .. id] then
                            holdNoted[bucket .. ":" .. id] = true
                            stats.held = stats.held + 1
                            log("doors: %s held open in bucket %d: player %d stands in the doorway", describeDoor(d), bucket, blocker)
                        end
                    else
                        setOpen(bucket, d, false, nil, ("open %.1f s, the doorway is clear"):format((t - o.at) / 1000))
                    end
                end
            end
            if next(list) == nil then open[bucket] = nil end
        end
        -- a staff member's rights may change while they play: look again every minute
        if t - lastAccess >= 60000 then
            lastAccess = t
            for idRaw, pos in pairs(positions) do
                local id = tonumber(idRaw)
                if access[id] and palaceBucket(tonumber(pos.bucket)) then
                    local now = accessOf(id)
                    for g, yes in pairs(now) do
                        if access[id][g] ~= yes then
                            log("doors: player %d's staff rights changed (%s: %s)", id, g, yes and "granted" or "taken")
                            snapshot(id, tonumber(pos.bucket), "staff rights changed")
                            break
                        end
                    end
                end
            end
        end
        if t - lastSummary >= dcfg.logEveryMs then
            lastSummary = t
            local openNow = 0
            for _, list in pairs(open) do openNow = openNow + count(list) end
            if stats.opened + stats.refused + openNow > stats.since then
                log("doors: %d door(s) on the station; %d opened, %d closed, %d refused, %d carried through a bucket change, %d held by "
                    .. "someone in the doorway, %d opened by walking up, %d snapshot(s) sent, %d report(s) dropped while a "
                    .. "change settled; %d open now", count(doors), stats.opened, stats.closed, stats.refused, stats.carried,
                    stats.held, stats.auto, stats.snapshots, stats.settling, openNow)
                stats.since = stats.opened + stats.refused + openNow
            end
        end
    end
end)

-- ------------------------------------------------------------------ operators
local function findDoor(text)
    if doors[text] then return doors[text] end
    local up = tostring(text):upper()
    if doors[up] then return doors[up] end
    local lower = tostring(text):lower()
    for _, d in pairs(doors) do if d.name:lower() == lower then return d end end
    return nil
end

local function bucketOfCaller(source)
    local pos = source and source ~= 0 and Open77.players.position(source) or nil
    return pos and tonumber(pos.bucket) or cfg.bucket, pos
end

RegisterCommand(dcfg.command, function(source, args)
    local verb = args and args[1] or "status"
    if verb == "open" or verb == "close" then
        local d = findDoor(table.concat(args, " ", 2))
        if not d then
            log("doors: /%s %s %s: no such door", dcfg.command, verb, table.concat(args, " ", 2))
            if source and source ~= 0 then notify(source, "warning", "No such door.") end
            return
        end
        local bucket = bucketOfCaller(source)
        local by = (source and source ~= 0) and ("player " .. source) or "the console"
        local changed = setOpen(bucket, d, verb == "open", tonumber(source), ("/%s %s by %s"):format(dcfg.command, verb, by))
        if not changed then log("doors: /%s %s %s by %s: it already was", dcfg.command, verb, d.id, by) end
        if source and source ~= 0 then notify(source, "info", ("%s %s."):format(d.name, verb == "open" and "opened" or "closed")) end
        return
    end
    if verb == "find" then
        local words = table.concat(args, " ", 2):lower()
        local n = 0
        local pos = select(2, bucketOfCaller(source))
        for _, d in pairs(doors) do
            if words == "" or d.name:lower():find(words, 1, true) or d.id:lower() == words then
                n = n + 1
                if n <= 20 then log("doors: find: %s (%s) at %s%s", describeDoor(d), d.kind or "?", fmtPos(d),
                    pos and ("  (%.0f m from you)"):format(CrystalPalace.distance(pos, d)) or "") end
            end
        end
        log("doors: find '%s': %d door(s)%s", words, n, n > 20 and " (first 20 listed)" or "")
        return
    end
    -- status
    local openNow = 0
    for bucket, list in pairs(open) do
        for id, o in pairs(list) do
            openNow = openNow + 1
            log("doors: status: %s open in bucket %d for %.1f s (%s)", describeDoor(doors[id]), bucket, (nowMs() - o.at) / 1000, o.why)
        end
    end
    CrystalPalace.doorsStatus()
    if source and source ~= 0 then notify(source, "info", ("%d doors, %d open (server log)."):format(count(doors), openNow)) end
end, true)

function CrystalPalace.doorsStatus()
    local openNow, kinds = 0, {}
    for _, list in pairs(open) do openNow = openNow + count(list) end
    for _, d in pairs(doors) do kinds[d.kind or "?"] = (kinds[d.kind or "?"] or 0) + 1 end
    local parts = {}
    for k, n in pairs(kinds) do parts[#parts + 1] = k .. " " .. n end
    table.sort(parts)
    log("status: doors %d (%s); %d open; %d opened, %d closed, %d refused, %d carried, %d held, %d auto, %d dropped while "
        .. "settling; close after %d ms", count(doors), table.concat(parts, ", "), openNow, stats.opened, stats.closed,
        stats.refused, stats.carried, stats.held, stats.auto, stats.settling, dcfg.closeAfterMs)
end

CrystalPalace.doorOpenIn = function(bucket, id) return open[bucket] ~= nil and open[bucket][id] ~= nil end

-- (r26) for server/airlock.lua: the palace's buckets, opening or shutting a door for everyone in a bucket, and every
-- game on the station told the doors again (the airlocks switched on or off)
CrystalPalace.doorsPalaceBucket = palaceBucket
function CrystalPalace.doorsOpen(bucket, id, isOpen, by, why)
    local d = doors[id]
    if not d then return false end
    return setOpen(bucket, d, isOpen, by, why)
end
function CrystalPalace.doorsResnapshot(why)
    local n = 0
    for idRaw, pos in pairs(Open77.players.positions() or {}) do
        local id, b = tonumber(idRaw), tonumber(pos.bucket)
        if id and palaceBucket(b) then
            snapshot(id, b, why)
            n = n + 1
        end
    end
    log("doors: the doors sent again to %d game(s) on the station (%s)", n, tostring(why))
    return n
end

log("doors: %d door(s) on the station (%s); a door shuts again %.1f s after it opened once the doorway is clear; reports "
    .. "count within %.1f m (one against the server's own change of an airlock while it settles is dropped: the door still "
    .. "moving in that game%s); staff doors: %d", count(doors), layout.build, dcfg.closeAfterMs / 1000, dcfg.reach,
    (dcfg.settleMs or 0) > 0 and ("; other doors within %.1f s"):format(dcfg.settleMs / 1000) or "",
    (function() local n = 0 for _, d in pairs(doors) do if d.guard then n = n + 1 end end return n end)())
