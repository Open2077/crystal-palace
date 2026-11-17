-- Crystal Palace (client): Night City's doors that ask for a skill (r19b, 0.12.1) -- the game half of server/ncdoors.lua.
--
-- Every player in Open77 is a fresh level-1 character (Body 3), so a Night City door that asks for a skill check
-- (Force Open: Body 6 and up; Technical Ability) only offers that check and stays shut. In this game:
--   * the force key (F by default, the interact key; rebindable under Pause > Settings > KEY BINDINGS) is a key mapping
--     that only observes: the game's own interaction still happens. Pressed while the crosshair is on a shut door of the
--     city within reach, this game waits half a second; when the game itself left the door shut (an ordinary door would
--     be opening by now) it asks the server to force it -- never on the station (the palace's doors are
--     client/doors.lua's: r20 hands the key to it there), never a lift door or a sealed one;
--   * pressed again within 20 s at a door the game's records call open (the game "opened it itself" but the player is
--     still in front of a shut door: seen in game on 2026-11-15, LocKey#2136), it is forced all the same ("stuck");
--   * pressed at something under the crosshair that has no door controller but is named like a door (a scenery door:
--     what /forcedoor drops into the floor), it is moved 3 m down into the floor in this player's game ("static");
--   * a door the server approved (for this player or another one nearby) is forced open here, step by step, each step
--     checked by reading the door back before the next one is tried:
--       toggle  unlock it and open it the way open77_forcedoor's /forcedoor does (the game's own unlock and open actions);
--       reset   the door back to its authored state, then unlock and open again;
--       quest   the game's quest-authority force-open (it unlocks and unseals as it opens);
--       reopen  the quest force-close, then the quest force-open: a door whose records say open while it stands shut on
--               screen is moved again;
--       sink    the door moved 3 m down into the floor, out of the doorway (Open77's fallback for a door that will not
--               open at all).
--     The way that worked is reported to the server, which tells the player what happened and has the other games start
--     with that way. r19 only fired the quest force-open and told the player "Door forced open." before anything had
--     happened; a door that ignored it stayed shut (the owner, 2026-11-15: "gave me splash message but nothing happened").
--   * a door that is not streamed in yet is looked for again every second for a minute.
-- Everything is logged as [crystal_palace] ncdoors: ... in the game's Open77 log: every press (also when nothing
-- door-like is under the crosshair: what is), every door looked at and why it was or was not forced, each step with the
-- door's state read back, the server's answers, every failure (at most once a minute each).
local VERSION = "0.13.0"
local KEY_ID = "crystal_palace.force_door"
local VANILLA_MS = 500            -- the game gets this long to open the door itself
local ANSWER_MS = 3000            -- one request per door in flight
local RETRY_MS = 1000             -- a forced door not streamed in yet: looked for again this often ...
local PENDING_MS = 60000          -- ... for this long
local NEAR_MAX = 80.0             -- Open77.doors.near's widest look
local MATCH_PLACE = 0.6           -- a door at the same place (another id: should not happen) counts as the door
local SETTLE_MS = 700             -- after a step, the door is read back this much later
local SINK_DEPTH = 3.0            -- the last step: this far down into the floor
local STUCK_MS = 20000            -- pressed again within this at a door that reads open: forced all the same
local STEPS = { "toggle", "reset", "quest", "reopen", "sink" }
-- a scenery door has no controller: only its class or name tells it is a door (and never a person, a car or a lift)
local DOORLIKE = { "door", "gate", "shutter", "hatch" }
local NEVER = { "puppet", "npc", "vehicle", "player", "character", "elevator", "lift", "car" }

local D = type(Open77) == "table" and Open77.doors or nil
local settings = { enabled = false, reach = 3.0, key = "F", locked = true }
local asked = {}                  -- door id -> ms of the request in flight
local pending = {}                -- door id -> { rec, why, since, tries }
local working = {}                -- door id -> true while its steps run
local seenOpen = {}               -- door id -> ms this player's key found it open (or the game opened it)
local failNote = {}
local pressNote = 0
local stats = { pressed = 0, looked = 0, asked = 0, vanilla = 0, forced = 0, sunk = 0, failed = 0, refused = 0,
                waited = 0, dropped = 0, nothing = 0 }
local byStep = {}                 -- step -> doors it opened here
local keyState = "not registered"

local function log(fmt, ...)
    print(("[crystal_palace] " .. fmt):format(...))
end

local function nowMs()
    local t = (type(GetGameTimer) == "function" and GetGameTimer()) or (Open77.time.monotonic() * 1000)
    return math.floor(tonumber(t) or 0)
end

local function failed(what, reason)
    local t = nowMs()
    if failNote[what] and t - failNote[what] < 60000 then return end
    failNote[what] = t
    log("ncdoors: %s failed: %s", what, tostring(reason))
end

local function here()
    local x, y, z = Open77.character.position()
    if type(x) ~= "number" then return nil end
    return { x = x, y = y, z = z }
end

local function dist(a, b)
    local dx, dy, dz = a.x - b.x, a.y - b.y, (a.z or 0) - (b.z or 0)
    return math.sqrt(dx * dx + dy * dy + dz * dz)
end

local function label(door) return ("%s '%s'"):format(tostring(door.id), tostring(door.name or door.class or "door")) end

local function doorLike(e)
    local text = (tostring(e.class or "") .. " " .. tostring(e.name or "")):lower()
    for _, w in ipairs(NEVER) do if text:find(w, 1, true) then return false end end
    for _, w in ipairs(DOORLIKE) do if text:find(w, 1, true) then return true end end
    return false
end

local function ask(door, kind, p, d, note)
    stats.asked = stats.asked + 1
    asked[door.id] = nowMs()
    local sent = TriggerServerEvent("crystal_palace:ncdoors:force", {
        id = door.id, x = p.x, y = p.y, z = p.z, name = door.name, class = door.class, kind = kind,
        locked = door.locked == true, sealed = door.sealed == true, lift = door.lift == true })
    log("ncdoors: %s (%s, %.1f m, %s%s): %s -- asked the server to force it (%s)%s", label(door), tostring(door.class), d,
        door.locked == true and "locked" or "unlocked", door.playerAuthorised == false and ", player not authorised" or "",
        note, kind, sent == false and " (SEND FAILED)" or "")
end

local function call(fn, ...)
    if type(fn) ~= "function" then return false, "not in this client" end
    local ok, a, b = pcall(fn, ...)
    if not ok then return false, tostring(a) end
    if a == false or a == nil then return false, tostring(b or "refused") end
    return true, b
end

local function readState(id)
    local ok, s, why = pcall(D.state, id)
    if ok and type(s) == "table" then return s end
    return nil, ok and tostring(why or "no state") or tostring(s)
end

local function stateText(s)
    if type(s) ~= "table" then return "no state" end
    local z = type(s.position) == "table" and tonumber(s.position.z) or nil
    return ("open %s, locked %s, sealed %s, busy %s%s"):format(tostring(s.open), tostring(s.locked), tostring(s.sealed),
        tostring(s.busy), z and (", z %.2f"):format(z) or "")
end

--- What is under the crosshair: Open77.doors.aimed() (a door with a controller), else aimedAny() (any entity: what it is
--- tells a player's log why nothing happened).
local function underCrosshair()
    local ok, door, why = pcall(D.aimed)
    if ok and type(door) == "table" and door.id then return door, nil end
    local whyAimed = ok and tostring(why or "nothing") or tostring(door)
    if type(D.aimedAny) == "function" then
        local ok2, any, why2 = pcall(D.aimedAny)
        if ok2 and type(any) == "table" and any.id then return nil, any, whyAimed end
        return nil, nil, whyAimed .. "; aimedAny: " .. tostring(ok2 and (why2 or "nothing") or any)
    end
    return nil, nil, whyAimed
end

-- the key: look at the door under the crosshair, give the game half a second, then ask the server
local function onPressed()
    stats.pressed = stats.pressed + 1
    local pos = here()
    if pos and CrystalPalace.onStation(pos) then                     -- the palace's doors: client/doors.lua (r20: F opens
        if type(CrystalPalace.stationDoorKey) == "function" then     -- a shut one through the server, for everyone)
            local ok, err = pcall(CrystalPalace.stationDoorKey, pos)
            if not ok then failed("the station door key", err) end
        end
        return
    end
    if not settings.enabled or not D then return end
    if not pos then return end
    local door, other, why = underCrosshair()
    if not door then
        local d = other and type(other.position) == "table" and dist(pos, other.position) or nil
        if other and d and d <= settings.reach + 0.5 and doorLike(other) then
            if asked[other.id] and nowMs() - asked[other.id] < ANSWER_MS then return end
            stats.looked = stats.looked + 1
            ask(other, "static", other.position, d, ("no door controller (%s): a scenery door"):format(tostring(why)))
            return
        end
        stats.nothing = stats.nothing + 1
        local t = nowMs()
        if t - pressNote >= 5000 then                                 -- a press at anything else: at most one line in 5 s
            pressNote = t
            if other then
                log("ncdoors: force key: under the crosshair is %s (class %s%s), not a door the game can open (%s): "
                    .. "nothing done", label(other), tostring(other.class), d and (", %.1f m"):format(d) or "", tostring(why))
            else
                log("ncdoors: force key: no door under the crosshair (%s)", tostring(why))
            end
        end
        return
    end
    stats.looked = stats.looked + 1
    local d = tonumber(door.distance) or 99
    if d > settings.reach then
        log("ncdoors: %s is %.1f m away (reach %.1f): not forced", label(door), d, settings.reach)
        return
    end
    if door.lift == true then return log("ncdoors: %s is a lift door: never forced", label(door)) end
    if door.sealed == true then return log("ncdoors: %s is sealed: left as it is", label(door)) end
    if door.locked == true and not settings.locked then
        return log("ncdoors: %s is locked, and this server forces only unlocked doors", label(door))
    end
    if working[door.id] then return log("ncdoors: %s is being forced already", label(door)) end
    if asked[door.id] and nowMs() - asked[door.id] < ANSWER_MS then return end
    local p = type(door.position) == "table" and door.position or pos
    if door.open == true then
        local t0 = seenOpen[door.id]
        if t0 and nowMs() - t0 <= STUCK_MS then
            seenOpen[door.id] = nil
            ask(door, "stuck", p, d, "the game's records say open, yet the player pressed again")
        else
            seenOpen[door.id] = nowMs()
            log("ncdoors: %s is open already (%.1f m): nothing to force -- if it is shut on screen, press the key again "
                .. "within %.0f s", label(door), d, STUCK_MS / 1000)
        end
        return
    end
    asked[door.id] = nowMs()
    CreateThread(function()
        Wait(VANILLA_MS)
        local live = readState(door.id)
        if live and (live.open == true or live.busy == true) then
            stats.vanilla = stats.vanilla + 1
            asked[door.id] = nil
            seenOpen[door.id] = nowMs()
            log("ncdoors: %s: the game opened it itself (%s) -- nothing to force; if it is still shut on screen, press the "
                .. "key again within %.0f s", label(door), stateText(live), STUCK_MS / 1000)
            return
        end
        ask(door, "door", p, d, "the game left it shut")
    end)
end

--- The door in this game: by its id (Open77.doors.state), else among the doors near the player (by id, then by place).
local function findDoor(rec, pos)
    local s = readState(rec.id)
    if s then return s end
    local far = dist(pos, rec)
    if far > NEAR_MAX + 5 then return nil end                         -- not streamed this far out: when the player comes near
    local ok, list, reason = pcall(D.near, math.min(NEAR_MAX, far + 5))
    if not ok or type(list) ~= "table" then
        failed("Open77.doors.near", ok and reason or list)
        return nil
    end
    for _, cand in ipairs(list) do if cand.id == rec.id then return cand end end
    for _, cand in ipairs(list) do
        if type(cand.position) == "table" and dist(cand.position, rec) <= MATCH_PLACE then
            log("ncdoors: %s: found at its place as %s", label(rec), tostring(cand.id))
            return cand
        end
    end
    return nil
end

-- the game's own unlock and open actions, as /forcedoor sends them: Open77.doors.unlock(id) and open(id) with no force
-- (their second argument is `force`); a client without the aliases gets the same through setLocked/setOpen
local function unlockPlain(id)
    if type(D.unlock) == "function" then return D.unlock(id) end
    return D.setLocked(id, false, false)
end

local function openPlain(id)
    if type(D.open) == "function" then return D.open(id) end
    return D.setOpen(id, true, false)
end

--- One step on the door; returns true when the door reads back open (sink: moved down), and what was seen.
local function step(name, id, before)
    local notes = {}
    local function act(what, fn, ...)
        local ok, why = call(fn, ...)
        notes[#notes + 1] = what .. (ok and "" or (" refused: " .. tostring(why)))
        return ok
    end
    if name == "toggle" then                                          -- open77_forcedoor's /forcedoor: unlock, then open
        act("unlock", unlockPlain, id)
        act("open", openPlain, id)
    elseif name == "reset" then
        act("reset", D.reset, id)
        Wait(120)
        act("unlock", unlockPlain, id)
        act("open", openPlain, id)
    elseif name == "quest" then
        if before.sealed == true then act("unseal (quest)", D.setSealed, id, false, true) end
        act("unlock (quest)", D.setLocked, id, false, true)
        act("open (quest)", D.setOpen, id, true, true)
    elseif name == "reopen" then                                      -- records and screen out of step: move it again
        act("close (quest)", D.setOpen, id, false, true)
        Wait(SETTLE_MS)
        act("open (quest)", D.setOpen, id, true, true)
    elseif name == "sink" then
        if not act(("sink %.1f m"):format(SINK_DEPTH), D.sink, id, SINK_DEPTH) then
            return false, table.concat(notes, ", ")
        end
    end
    Wait(name == "sink" and 150 or SETTLE_MS)
    local s, why = readState(id)
    local seen = s and stateText(s) or ("no state: " .. tostring(why))
    if name == "sink" then
        local z0 = type(before.position) == "table" and tonumber(before.position.z) or nil
        local z1 = s and type(s.position) == "table" and tonumber(s.position.z) or nil
        -- moved when it reads back lower; a door the game no longer lists here went down with the move (sink said ok)
        local moved = (z0 and z1 and z1 < z0 - 1.0) or (s == nil)
        return moved and true or false, table.concat(notes, ", ") .. "; " .. seen
    end
    return s ~= nil and s.open == true, table.concat(notes, ", ") .. "; " .. seen
end

--- Force one door open in this game: true when done (opened, moved aside, or nothing to do), false to try again later.
local function apply(item)
    local rec = item.rec
    if working[rec.id] then return true end
    local pos = here()
    if not pos then return false end
    if CrystalPalace.onStation(pos) then
        log("ncdoors: %s: this player is on the station now -- dropped", label(rec))
        return true
    end
    if rec.kind == "static" then                                      -- a scenery door: no controller, only the sink
        if not item.mine then return true end                         -- (only the game that aims at it can move it)
        working[rec.id] = true
        CreateThread(function()
            local ok, why = call(D.sink, rec.id, SINK_DEPTH)
            working[rec.id] = nil
            if ok then stats.sunk = stats.sunk + 1 byStep.sink = (byStep.sink or 0) + 1 else stats.failed = stats.failed + 1 end
            log("ncdoors: %s (no door controller): %s", label(rec), ok and ("moved %.1f m down into the floor here"):format(SINK_DEPTH)
                or ("could NOT be moved here: " .. tostring(why) .. " (keep the crosshair on it while it is forced)"))
            TriggerServerEvent("crystal_palace:ncdoors:result", { id = rec.id, ok = ok, how = ok and "sink" or "none", tried = "sink",
                mine = true, last = ok and "sink ok" or ("sink refused: " .. tostring(why)):sub(1, 160) })
        end)
        return true
    end
    local n = findDoor(rec, pos)
    if not n then return false end                                     -- not streamed in yet
    if n.open == true and rec.kind ~= "stuck" then
        log("ncdoors: %s already open here (%s)", label(rec), item.why)
        if item.mine then TriggerServerEvent("crystal_palace:ncdoors:result", { id = rec.id, ok = true, how = "open already" }) end
        return true
    end
    if n.lift == true or n.sealed == true then
        log("ncdoors: %s is %s in this game: left as it is", label(rec), n.lift == true and "a lift door" or "sealed")
        if item.mine then
            TriggerServerEvent("crystal_palace:ncdoors:result", { id = rec.id, ok = false, how = "none",
                why = n.lift == true and "a lift door" or "sealed" })
        end
        return true
    end
    working[rec.id] = true
    local id = n.id
    local far = dist(pos, type(n.position) == "table" and n.position or rec)
    CreateThread(function()
        local order = {}
        local first = rec.how or (rec.kind == "stuck" and "reopen") or nil
        if type(first) == "string" then order[1] = first end         -- the way that worked in the requester's game first
        for _, s in ipairs(STEPS) do if s ~= first then order[#order + 1] = s end end
        local tried, done, how, last = {}, false, nil, nil
        local before = n
        for _, name in ipairs(order) do
            local ok, seen = step(name, id, before)
            tried[#tried + 1] = name
            last = seen
            log("ncdoors: %s: step %s: %s -> %s", label(rec), name, seen, ok and "OPEN" or "still shut")
            if ok then done, how = true, name break end
            before = readState(id) or before
        end
        working[rec.id] = nil
        if done then
            if how == "sink" then stats.sunk = stats.sunk + 1 else stats.forced = stats.forced + 1 end
            byStep[how] = (byStep[how] or 0) + 1
            log("ncdoors: %s %s here (%s; %.1f m from this player; tried %s)", label(rec),
                how == "sink" and "moved aside into the floor" or "forced open", item.why, far, table.concat(tried, ", "))
        else
            stats.failed = stats.failed + 1
            log("ncdoors: %s could NOT be forced here (%s; tried %s; last: %s)", label(rec), item.why, table.concat(tried, ", "),
                tostring(last))
        end
        TriggerServerEvent("crystal_palace:ncdoors:result", { id = rec.id, ok = done, how = how or "none",
            tried = table.concat(tried, ","), mine = item.mine == true, last = tostring(last):sub(1, 160) })
    end)
    return true
end

RegisterNetEvent("crystal_palace:ncdoors:open", function(msg)
    if type(msg) ~= "table" or type(msg.doors) ~= "table" or not D then return end
    for _, rec in ipairs(msg.doors) do
        if type(rec) == "table" and type(rec.id) == "string" and type(rec.x) == "number" then
            local mine = asked[rec.id] ~= nil
            asked[rec.id] = nil
            local item = { rec = rec, why = tostring(msg.why or "the server"), since = nowMs(), tries = 0, mine = mine }
            if not apply(item) then
                pending[rec.id] = item
                stats.waited = stats.waited + 1
                log("ncdoors: %s (%s): not streamed in here yet -- looking again every %.0f s for %.0f s", label(rec),
                    item.why, RETRY_MS / 1000, PENDING_MS / 1000)
            end
        end
    end
end)

RegisterNetEvent("crystal_palace:ncdoors:refused", function(msg)
    if type(msg) ~= "table" then return end
    stats.refused = stats.refused + 1
    if msg.id then asked[msg.id] = nil end
    log("ncdoors: the server did not force %s: %s", tostring(msg.id), tostring(msg.why))
end)

RegisterNetEvent("crystal_palace:ncdoors:config", function(c)
    if type(c) ~= "table" then return end
    settings.enabled = c.enabled == true
    settings.reach = tonumber(c.reach) or settings.reach
    settings.locked = c.locked ~= false
    local key = type(c.key) == "string" and c.key or settings.key
    if key ~= settings.key then
        -- the server's own default key (registering the same id again keeps a player's own rebind)
        settings.key = key
        if type(RegisterKeyMapping) == "function" then
            local ok, res, why = pcall(RegisterKeyMapping, KEY_ID, "Force a shut door open (Night City)", key, onPressed)
            keyState = (ok and res == true) and ("key " .. tostring(why)) or ("refused: " .. tostring(ok and why or res))
        end
    end
    log("ncdoors: the server says: forcing doors %s (reach %.1f m, locked doors %s); %s", settings.enabled and "on" or "off",
        settings.reach, settings.locked and "forced too" or "left locked", keyState)
end)

local function hello(why)
    local backend = D and type(D.aimed) == "function" and "present" or "missing"
    if D and type(D.available) == "function" then
        local ok, yes = pcall(D.available)
        backend = ok and (yes and "available" or "unavailable") or ("error: " .. tostring(yes))
    end
    local have = {}
    for _, f in ipairs({ "aimedAny", "unlock", "open", "reset", "setSealed", "sink" }) do
        if D and type(D[f]) == "function" then have[#have + 1] = f end
    end
    TriggerServerEvent("crystal_palace:ncdoors:hello", { version = VERSION, backend = backend, key = keyState,
        natives = table.concat(have, " ") })
    log("ncdoors: hello sent (%s): the game's door backend %s (%s), %s", why, backend, table.concat(have, " "), keyState)
end

-- the key mapping (observing: the game's own F still works)
if type(RegisterKeyMapping) == "function" then
    local ok, res, why = pcall(RegisterKeyMapping, KEY_ID, "Force a shut door open (Night City)", settings.key, onPressed)
    keyState = (ok and res == true) and ("key " .. tostring(why)) or ("refused: " .. tostring(ok and why or res))
else
    keyState = "no RegisterKeyMapping in this client"
end

if not D or type(D.aimed) ~= "function" then
    log("ncdoors: this client has no Open77.doors (door backend) -- Night City's doors cannot be forced in this game (%s)",
        keyState)
    hello("no door backend")
else
    CreateThread(function()
        Wait(2000)
        hello("resource start")
        local lastLine, lastPressed = nowMs(), 0
        while true do
            Wait(RETRY_MS)
            local t = nowMs()
            for id, item in pairs(pending) do
                item.tries = item.tries + 1
                local ok, done = pcall(apply, item)
                if not ok then failed("forcing " .. id, done) done = false end
                if done then
                    pending[id] = nil
                elseif t - item.since > PENDING_MS then
                    pending[id] = nil
                    stats.dropped = stats.dropped + 1
                    log("ncdoors: %s: not streamed in here within %.0f s -- dropped (%s)", label(item.rec), PENDING_MS / 1000, item.why)
                end
            end
            if stats.pressed ~= lastPressed and t - lastLine >= 300000 then
                lastLine, lastPressed = t, stats.pressed
                local ways = {}
                for _, s in ipairs(STEPS) do if byStep[s] then ways[#ways + 1] = s .. " " .. byStep[s] end end
                log("ncdoors: so far: the force key pressed %d time(s), %d at a door, %d at nothing door-like; %d asked, %d "
                    .. "opened by the game itself, %d refused; here %d forced open, %d moved aside, %d not forced (%s); %d "
                    .. "waited for, %d dropped", stats.pressed, stats.looked, stats.nothing, stats.asked, stats.vanilla,
                    stats.refused, stats.forced, stats.sunk, stats.failed, #ways > 0 and table.concat(ways, ", ") or "-",
                    stats.waited, stats.dropped)
            end
        end
    end)
end
