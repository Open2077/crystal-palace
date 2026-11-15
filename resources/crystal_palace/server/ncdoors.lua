-- Crystal Palace (server): Night City's doors that ask for a skill (r19, 0.12.0; r19b, 0.12.1: the games report back).
--
-- Open77 starts every player as a fresh level-1 character -- every attribute at its minimum, Body 3 -- and gives server
-- resources no way to raise it. Its client unlocks the city's doors, but a door that asks for a skill check (Force
-- Open: Body 6 and up; Technical Ability) still offers only that check, so it stays shut for every player. This file is
-- the server half of the way round it (client/ncdoors.lua is the game half):
--   * a player presses the force key (F by default) at a shut Night City door; their game waits a moment, and when the
--     game itself left the door shut (an ordinary door would have opened by now) it asks this server to force it;
--   * the server checks the request against what it knows itself: the player stands within config.ncDoors.reach of
--     the door, on its level; they are not on the station or in one of the palace's buckets (the palace's doors are
--     server/doors.lua's: its staff doors stay locked for guests); the door is not a lift door, not sealed, not in an
--     excluded place nor an excluded door; the player holds one of ncDoors.permissions when that list is set; and they
--     ask at most ncDoors.perMinute times a minute, never twice within half a second;
--   * then the door is forced open in the game of every player in the same routing bucket within ncDoors.shareRadius,
--     the requester's included, and remembered for ncDoors.rememberMs: a player who comes near later gets it too.
--   * r19b: a request says what it is: "door" (a shut door the game left shut), "stuck" (the player pressed again at a
--     door the game's records call open: it is shut on their screen), "static" (no door controller, named like a door:
--     a scenery door, moved into the floor in the requester's game only -- no other game can find it by its id;
--     ncDoors.staticDoors = false leaves those alone);
--   * r19b: each game forces it step by step and reports what it saw ("crystal_palace:ncdoors:result": opened by the
--     game's own unlock and open as /forcedoor does them, after a reset, by the quest force-open, or moved aside into the
--     floor; or not at all). The requester is told the outcome then -- r19 said "Door forced open." the moment it agreed,
--     before any game had done anything -- and the way that worked goes to every game told after, first in its list.
-- A refusal is answered to that game alone (with a short notice where it helps the player).
-- Operators: /cp_ncdoors [status | list | on | off | clear]. Everything is logged as "[crystal_palace] ncdoors: ...",
-- with a summary line every logEveryMs when anything happened.
local cfg = CrystalPalace.config
local ncfg = cfg.ncDoors or {}
local log, notify, fmtPos = CrystalPalace.log, CrystalPalace.notify, CrystalPalace.fmtPos

local enabled = ncfg.enabled ~= false
local REACH = tonumber(ncfg.reach) or 3.0
local HEIGHT = 3.0                       -- the player's feet within this of the door's (up or down)
local SHARE = tonumber(ncfg.shareRadius) or 80.0
local REMEMBER_MS = tonumber(ncfg.rememberMs) or 600000
local PER_MINUTE = tonumber(ncfg.perMinute) or 20
local GAP_MS = 500
local LOG_EVERY_MS = tonumber(ncfg.logEveryMs) or 60000
local allowLocked = ncfg.locked ~= false
local allowStatic = ncfg.staticDoors ~= false
local COMMAND = ncfg.command or "cp_ncdoors"

local remembered = {}     -- bucket -> door id -> { id, x, y, z, name, by, at, n }
local sentTo = {}         -- playerId -> { ["bucket|id"] = the forcing (its `at`) last sent to that game }
local asks = {}           -- playerId -> list of request times (ms), the last minute
local stats = { asked = 0, forced = 0, refused = 0, sent = 0, late = 0, forgotten = 0, hellos = 0, reports = 0, opened = 0,
                notOpened = 0, silent = 0 }
local REPORT_MS = 10000      -- the requester's game reports within this (its steps take a few seconds at most)
local ways = {}            -- the way a game opened a door -> count of reports
local reasons = {}        -- refusal reason (its first words) -> count
local lastSummary, summarized = 0, 0

local function nowMs() return GetGameTimer() end
local function count(t) local n = 0 for _ in pairs(t) do n = n + 1 end return n end

--- The palace's buckets (the station's, the hotel rooms' copies, the private copies): the same rule as server/doors.lua.
local function palaceBucket(b)
    b = tonumber(b)
    if not b then return false end
    if b == cfg.bucket then return true end
    local h = cfg.hotel
    if h and b > h.roomBucketBase and b <= h.roomBucketBase + 500 then return true end
    if h and b > h.privateBucketBase and b <= h.privateBucketBase + (h.maxPlayerId or 4096) then return true end
    return false
end

local function finite(v)
    v = tonumber(v)
    if not v or v ~= v or v < -100000 or v > 100000 then return nil end
    return v
end

local function across(a, b)
    local dx, dy = a.x - b.x, a.y - b.y
    return math.sqrt(dx * dx + dy * dy)
end

-- the excluded places and doors (config.ncDoors.exclude)
local excludedIds, excludedAreas = {}, {}
for _, e in ipairs(ncfg.exclude or {}) do
    if type(e) == "string" then
        excludedIds[e:upper()] = true
    elseif type(e) == "table" and finite(e.x) and finite(e.y) and finite(e.z) and finite(e.r) then
        excludedAreas[#excludedAreas + 1] = { x = e.x, y = e.y, z = e.z, r = e.r, name = e.name }
    else
        log("ncdoors: config.ncDoors.exclude has an entry that is neither a door id nor { x, y, z, r }: ignored")
    end
end

local function excluded(id, door)
    if excludedIds[id:upper()] then return "an excluded door (config.ncDoors.exclude)" end
    for i, a in ipairs(excludedAreas) do
        if CrystalPalace.distance(a, door) <= a.r then
            return ("in excluded place %d%s (config.ncDoors.exclude)"):format(i, a.name and (" '" .. a.name .. "'") or "")
        end
    end
    return nil
end

local function permittedHere(playerId)
    local perms = ncfg.permissions
    if type(perms) ~= "table" or #perms == 0 then return true, "everyone" end
    return CrystalPalace.permitted(playerId, perms)
end

local function rateOk(playerId)
    local t = nowMs()
    local keep = {}
    for _, at in ipairs(asks[playerId] or {}) do if t - at < 60000 then keep[#keep + 1] = at end end
    asks[playerId] = keep
    if #keep > 0 and t - keep[#keep] < GAP_MS then return false, "twice within half a second" end
    if #keep >= PER_MINUTE then return false, ("more than %d requests a minute"):format(PER_MINUTE) end
    keep[#keep + 1] = t
    return true
end

local function describe(id, name) return ("%s '%s'"):format(tostring(id), tostring(name or "door")) end

--- A refusal: `kind` is the short word counted in the summary, `reason` the log's words, `tell` the player's notice.
local function refuse(playerId, req, kind, reason, tell)
    stats.refused = stats.refused + 1
    reasons[kind] = (reasons[kind] or 0) + 1
    local pos = Open77.players.position(playerId)
    log("ncdoors: REFUSED player %d at %s: %s: %s", playerId, pos and fmtPos(pos) or "?",
        describe(type(req) == "table" and req.id or "?", type(req) == "table" and req.name or nil), reason)
    TriggerClientEvent("crystal_palace:ncdoors:refused", playerId, { id = type(req) == "table" and req.id or nil, why = reason })
    if tell then notify(playerId, "warning", tell, 3500) end
end

local function sendDoor(playerId, bucket, rec, why)
    TriggerClientEvent("crystal_palace:ncdoors:open", playerId, {
        doors = { { id = rec.id, x = rec.x, y = rec.y, z = rec.z, name = rec.name, how = rec.how, kind = rec.kind } }, by = rec.by,
        why = why })
    sentTo[playerId] = sentTo[playerId] or {}
    sentTo[playerId][bucket .. "|" .. rec.id] = rec.at
end

--- Every game of that bucket within shareRadius of the door: the door is opened there. Returns how many.
local function share(rec, bucket, why)
    if rec.kind == "static" then                -- a scenery door: only the requester's game can move it
        sendDoor(rec.by, bucket, rec, why)
        stats.sent = stats.sent + 1
        return 1
    end
    local n = 0
    for pid, pos in pairs(Open77.players.positions() or {}) do
        pid = tonumber(pid)
        if pid and (tonumber(pos.bucket) or 0) == bucket and CrystalPalace.distance(pos, rec) <= SHARE then
            sendDoor(pid, bucket, rec, why)
            n = n + 1
        end
    end
    stats.sent = stats.sent + n
    return n
end

RegisterNetEvent("crystal_palace:ncdoors:force", function(req)
    local pid = tonumber(source)
    if not pid then return end
    stats.asked = stats.asked + 1
    if type(req) ~= "table" then return refuse(pid, {}, "malformed", "a malformed request (not a table)") end
    local id = type(req.id) == "string" and req.id or nil
    if not id or #id > 20 or not id:match("^0[xX]%x+$") then return refuse(pid, req, "malformed", "a malformed door id") end
    local door = { x = finite(req.x), y = finite(req.y), z = finite(req.z) }
    if not (door.x and door.y and door.z) then return refuse(pid, req, "malformed", "no place for the door") end
    local name = type(req.name) == "string" and req.name:sub(1, 64) or "door"
    local kind = (req.kind == "stuck" or req.kind == "static") and req.kind or "door"
    if not enabled then
        return refuse(pid, req, "off", ("off on this server (/%s on, config.ncDoors.enabled)"):format(COMMAND))
    end
    local okRate, why = rateOk(pid)
    if not okRate then return refuse(pid, req, "rate", "too many requests: " .. why) end
    local pos = Open77.players.position(pid)
    if not pos or not finite(pos.x) then return refuse(pid, req, "position", "no position for the player") end
    local bucket = tonumber(pos.bucket) or 0
    if palaceBucket(bucket) or CrystalPalace.onStation(pos) or CrystalPalace.onStation(door) then
        return refuse(pid, req, "palace", ("the palace (bucket %d): its doors keep their own rules"):format(bucket))
    end
    if kind == "static" and not allowStatic then
        return refuse(pid, req, "static", "a scenery door (no controller): left alone (config.ncDoors.staticDoors = false)")
    end
    if req.lift == true then return refuse(pid, req, "lift", "a lift door (never forced: it would open onto the shaft)") end
    if req.sealed == true then return refuse(pid, req, "sealed", "sealed (left as the game or another resource has it)") end
    if req.locked == true and not allowLocked then
        return refuse(pid, req, "locked", "locked (config.ncDoors.locked = false)", "This door is locked.")
    end
    local yes, perm = permittedHere(pid)
    if not yes then return refuse(pid, req, "permission", "no permission (" .. tostring(perm) .. ")") end
    local d, dz = across(pos, door), pos.z - door.z
    if d > REACH then
        return refuse(pid, req, "far", ("%.1f m away (reach %.1f)"):format(d, REACH), "Too far from the door.")
    end
    if math.abs(dz) > HEIGHT then
        return refuse(pid, req, "level", ("%.1f m %s the door (%.1f m across: another level)"):format(math.abs(dz),
            dz > 0 and "above" or "below", d))
    end
    local ex = excluded(id, door)
    if ex then return refuse(pid, req, "excluded", ex, "Doors can't be forced here.") end

    local t = nowMs()
    remembered[bucket] = remembered[bucket] or {}
    local rec = remembered[bucket][id]
    local again = rec ~= nil
    rec = rec or { id = id, x = door.x, y = door.y, z = door.z, name = name, n = 0 }
    rec.by, rec.at, rec.n, rec.kind = pid, t, rec.n + 1, kind
    rec.reported, rec.silentNoted = nil, nil
    remembered[bucket][id] = rec
    stats.forced = stats.forced + 1
    local n = share(rec, bucket, ("player %d forced it"):format(pid))
    log("ncdoors: player %d forced %s at %s (bucket %d, %.1f m from them; %s, %s%s; %s) -- %s", pid, describe(id, name),
        fmtPos(door), bucket, d, type(req.class) == "string" and req.class:sub(1, 48) or "Door",
        req.locked == true and "it was locked" or "unlocked", again and (", forced " .. rec.n .. " times now") or "",
        kind == "stuck" and "stuck: the game's records say open, the player pressed again" or kind,
        kind == "static" and "moved aside in their game only (a scenery door)"
            or ("opened in %d game(s) within %.0f m"):format(n, SHARE))
    -- r19b: no notice yet -- the player hears the outcome when their game has forced it (crystal_palace:ncdoors:result)
end)

local HOW_TEXT = {
    toggle = "the game's own unlock and open (as /forcedoor)", reset = "a reset, then unlock and open",
    quest = "the quest force-open", reopen = "a quest close, then open", sink = "moved aside into the floor",
    ["open already"] = "it was open already",
}
local lastReport = {}       -- playerId -> door id -> ms of its last report (a game reports a door once per forcing)

-- a game says what came of forcing a door: logged; the requester is told; a way that worked is passed on
RegisterNetEvent("crystal_palace:ncdoors:result", function(r)
    local pid = tonumber(source)
    if not pid or type(r) ~= "table" then return end
    local id = type(r.id) == "string" and r.id or nil
    if not id or #id > 20 or not id:match("^0[xX]%x+$") then return end
    local t = nowMs()
    lastReport[pid] = lastReport[pid] or {}
    if lastReport[pid][id] and t - lastReport[pid][id] < 2000 then return end   -- once per forcing is plenty
    lastReport[pid][id] = t
    local how = type(r.how) == "string" and r.how:sub(1, 24) or "none"
    local ok = r.ok == true
    local pos = Open77.players.position(pid)
    local bucket = pos and (tonumber(pos.bucket) or 0) or 0
    local rec = remembered[bucket] and remembered[bucket][id]
    stats.reports = stats.reports + 1
    if ok then stats.opened = stats.opened + 1 else stats.notOpened = stats.notOpened + 1 end
    ways[ok and how or "not opened"] = (ways[ok and how or "not opened"] or 0) + 1
    log("ncdoors: player %d's game: %s %s (%s; tried %s)%s", pid, describe(id, rec and rec.name or nil),
        ok and (how == "sink" and "MOVED ASIDE" or "OPEN") or "NOT OPENED", HOW_TEXT[how] or how,
        type(r.tried) == "string" and r.tried:sub(1, 48) or "?",
        (not ok and type(r.last) == "string") and (" -- last: " .. r.last:sub(1, 160)) or "")
    if not rec then return end
    if ok and how ~= "open already" and how ~= "none" and rec.how ~= how then
        rec.how = how                     -- the games told from now on start with the way that worked
    end
    if rec.by == pid and rec.reported ~= rec.at then
        rec.reported = rec.at
        if ok and how == "sink" then
            notify(pid, "info", "That door would not open: it was moved out of the way.", 3500)
        elseif ok then
            notify(pid, "info", "Door forced open.", 2500)
        else
            notify(pid, "warning", "This door could not be forced.", 3500)
        end
    end
end)

-- a game says which build of client/ncdoors.lua it runs: it gets the settings it needs
RegisterNetEvent("crystal_palace:ncdoors:hello", function(info)
    local pid = tonumber(source)
    if not pid then return end
    stats.hellos = stats.hellos + 1
    info = type(info) == "table" and info or {}
    TriggerClientEvent("crystal_palace:ncdoors:config", pid,
        { enabled = enabled, reach = REACH, key = ncfg.key or "F", locked = allowLocked })
    log("ncdoors: player %d's game: client %s, door backend %s (%s), force key %s -- told: %s", pid, tostring(info.version),
        tostring(info.backend), type(info.natives) == "string" and info.natives:sub(1, 80) or "?", tostring(info.key),
        enabled and "on" or "off")
end)

AddEventHandler("playerDropped", function()
    local pid = tonumber(source)
    if pid then sentTo[pid], asks[pid], lastReport[pid] = nil, nil, nil end
end)

-- every 2 s: forget old forcings; a player who came near a remembered one gets it (once per forcing)
CreateThread(function()
    while true do
        Wait(2000)
        local t = nowMs()
        for b, list in pairs(remembered) do
            for id, rec in pairs(list) do
                if rec.reported ~= rec.at and not rec.silentNoted and t - rec.at > REPORT_MS then
                    rec.silentNoted = true
                    stats.silent = stats.silent + 1
                    log("ncdoors: player %d's game has not said what came of %s (asked %.0f s ago): an older client "
                        .. "(crystal_palace before 0.12.1), or it left", rec.by, describe(id, rec.name), (t - rec.at) / 1000)
                end
                if t - rec.at > REMEMBER_MS then
                    list[id] = nil
                    stats.forgotten = stats.forgotten + 1
                    log("ncdoors: %s in bucket %d forgotten (forced %.0f min ago by player %d)", describe(id, rec.name), b,
                        (t - rec.at) / 60000, rec.by)
                end
            end
            if next(list) == nil then remembered[b] = nil end
        end
        if next(remembered) ~= nil then
            for pid, pos in pairs(Open77.players.positions() or {}) do
                pid = tonumber(pid)
                local b = tonumber(pos.bucket) or 0
                local list = remembered[b]
                if pid and list and not CrystalPalace.onStation(pos) then
                    for id, rec in pairs(list) do
                        local mine = sentTo[pid]
                        if rec.kind ~= "static" and (not mine or mine[b .. "|" .. id] ~= rec.at)
                            and CrystalPalace.distance(pos, rec) <= SHARE then
                            sendDoor(pid, b, rec, ("forced %.0f s ago by player %d"):format((t - rec.at) / 1000, rec.by))
                            stats.late, stats.sent = stats.late + 1, stats.sent + 1
                            log("ncdoors: player %d came within %.0f m of %s (forced %.0f s ago by player %d): opened in their game",
                                pid, CrystalPalace.distance(pos, rec), describe(id, rec.name), (t - rec.at) / 1000, rec.by)
                        end
                    end
                end
            end
        end
        local activity = stats.asked + stats.late + stats.forgotten
        if activity > summarized and t - lastSummary >= LOG_EVERY_MS then
            lastSummary, summarized = t, activity
            CrystalPalace.ncDoorsStatus()
        end
    end
end)

function CrystalPalace.ncDoorsStatus()
    local nRemembered = 0
    for _, list in pairs(remembered) do nRemembered = nRemembered + count(list) end
    local parts = {}
    for k, n in pairs(reasons) do parts[#parts + 1] = ("%s %d"):format(k, n) end
    table.sort(parts)
    local w = {}
    for k, n in pairs(ways) do w[#w + 1] = ("%s %d"):format(k, n) end
    table.sort(w)
    log("ncdoors: %s; %d request(s): %d forced, %d refused%s; %d game(s) told, %d of them on coming near later; %d "
        .. "report(s): %d opened, %d not%s; %d requester(s) silent; %d remembered now, %d forgotten", enabled and "on" or "OFF",
        stats.asked, stats.forced, stats.refused, #parts > 0 and (" (" .. table.concat(parts, ", ") .. ")") or "", stats.sent,
        stats.late, stats.reports, stats.opened, stats.notOpened, #w > 0 and (" (" .. table.concat(w, ", ") .. ")") or "",
        stats.silent, nRemembered, stats.forgotten)
end

RegisterCommand(COMMAND, function(source, args)
    local verb = args and args[1] or "status"
    local by = (source and source ~= 0) and ("player " .. source) or "the console"
    local function tell(text) if source and source ~= 0 then notify(source, "info", text, 5000) end end
    if verb == "on" or verb == "off" then
        enabled = verb == "on"
        log("ncdoors: /%s %s by %s: forcing Night City's doors is now %s", COMMAND, verb, by, enabled and "ON" or "OFF")
        for pid in pairs(Open77.players.positions() or {}) do
            TriggerClientEvent("crystal_palace:ncdoors:config", tonumber(pid),
                { enabled = enabled, reach = REACH, key = ncfg.key or "F", locked = allowLocked })
        end
        tell("Forcing doors: " .. (enabled and "on." or "off."))
        return
    end
    if verb == "clear" then
        local n = 0
        for _, list in pairs(remembered) do n = n + count(list) end
        remembered, sentTo = {}, {}
        log("ncdoors: /%s clear by %s: %d remembered door(s) forgotten", COMMAND, by, n)
        tell(("%d remembered door(s) forgotten."):format(n))
        return
    end
    if verb == "list" then
        local rows = {}
        for b, list in pairs(remembered) do
            for id, rec in pairs(list) do rows[#rows + 1] = { b = b, rec = rec } end
        end
        table.sort(rows, function(x, y) return x.rec.at > y.rec.at end)
        for i, r in ipairs(rows) do
            if i > 20 then break end
            log("ncdoors: list: %s at %s, bucket %d: forced %.0f s ago by player %d (%d time(s)); %s", describe(r.rec.id, r.rec.name),
                fmtPos(r.rec), r.b, (nowMs() - r.rec.at) / 1000, r.rec.by, r.rec.n,
                r.rec.how and ("the way that worked: " .. (HOW_TEXT[r.rec.how] or r.rec.how)) or "no game has said yet")
        end
        log("ncdoors: list: %d remembered door(s)%s", #rows, #rows > 20 and " (the 20 most recent listed)" or "")
        tell(("%d remembered door(s) (server log)."):format(#rows))
        return
    end
    CrystalPalace.ncDoorsStatus()
    tell(("Forcing doors: %s; %d forced, %d refused (server log)."):format(enabled and "on" or "off", stats.forced, stats.refused))
end, true)

log("ncdoors: Night City's doors that ask for a skill: %s -- a player at a shut door the game leaves shut presses %s to "
    .. "force it open, for every game in the same bucket within %.0f m (remembered %.0f min); reach %.1f m; locked doors: "
    .. "%s; scenery doors: %s; %d request(s) a minute; excluded: %d place(s), %d door(s); who: %s; /%s", enabled and "on" or "OFF",
    ncfg.key or "F", SHARE, REMEMBER_MS / 60000, REACH, allowLocked and "forced too" or "left locked",
    allowStatic and "moved aside for the player" or "left alone", PER_MINUTE,
    #excludedAreas, count(excludedIds),
    (type(ncfg.permissions) == "table" and #ncfg.permissions > 0) and table.concat(ncfg.permissions, ", ") or "everyone",
    COMMAND)
