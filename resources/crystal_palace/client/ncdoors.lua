-- Crystal Palace (client): Night City's doors that ask for a skill (r19, 0.12.0) -- the game half of server/ncdoors.lua.
--
-- Every player in Open77 is a fresh level-1 character (Body 3), so a Night City door that asks for a skill check
-- (Force Open: Body 6 and up; Technical Ability) only offers that check and stays shut. In this game:
--   * the force key (F by default, the interact key; rebindable under Pause > Settings > KEY BINDINGS) is a key mapping
--     that only observes: the game's own interaction still happens. Pressed while the crosshair is on a shut door of the
--     city within reach, this game waits half a second; when the game itself left the door shut (an ordinary door would
--     be opening by now) it asks the server to force it -- never on the station (the palace's doors are
--     client/doors.lua's), never a lift door or a sealed one;
--   * a door the server forced (for this player or another one nearby) is forced open here: unlocked if the game
--     still has it locked, then opened with the game's own quest-authority action. A door that is not streamed in yet
--     is tried again every second for a minute.
-- Everything is logged as [crystal_palace] ncdoors: ... in the game's Open77 log: the key, every door looked at and why
-- it was or was not forced, the server's answers, every failure (at most once a minute each).
local VERSION = "0.12.0"
local KEY_ID = "crystal_palace.force_door"
local VANILLA_MS = 500            -- the game gets this long to open the door itself
local ANSWER_MS = 3000            -- one request per door in flight
local RETRY_MS = 1000             -- a forced door not streamed in yet: looked for again this often ...
local PENDING_MS = 60000          -- ... for this long
local NEAR_MAX = 80.0             -- Open77.doors.near's widest look
local MATCH_PLACE = 0.6           -- a door at the same place (another id: should not happen) counts as the door

local D = type(Open77) == "table" and Open77.doors or nil
local settings = { enabled = false, reach = 3.0, key = "F", locked = true }
local asked = {}                  -- door id -> ms of the request in flight
local pending = {}                -- door id -> { rec, by, why, since, tries }
local failNote = {}
local stats = { pressed = 0, looked = 0, asked = 0, vanilla = 0, forced = 0, refused = 0, waited = 0, dropped = 0 }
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

-- the key: look at the door under the crosshair, give the game half a second, then ask the server
local function onPressed()
    stats.pressed = stats.pressed + 1
    if not settings.enabled or not D then return end
    local pos = here()
    if not pos or CrystalPalace.onStation(pos) then return end      -- the palace's doors: client/doors.lua
    local ok, door, reason = pcall(D.aimed)
    if not ok then return failed("Open77.doors.aimed", door) end
    if type(door) ~= "table" or not door.id then return end           -- no door under the crosshair: the key was for something else
    stats.looked = stats.looked + 1
    local d = tonumber(door.distance) or 99
    if door.open == true then return end
    if d > settings.reach then
        log("ncdoors: %s is %.1f m away (reach %.1f): not forced", label(door), d, settings.reach)
        return
    end
    if door.lift == true then return log("ncdoors: %s is a lift door: never forced", label(door)) end
    if door.sealed == true then return log("ncdoors: %s is sealed: left as it is", label(door)) end
    if door.locked == true and not settings.locked then
        return log("ncdoors: %s is locked, and this server forces only unlocked doors", label(door))
    end
    if asked[door.id] and nowMs() - asked[door.id] < ANSWER_MS then return end
    asked[door.id] = nowMs()
    local p = type(door.position) == "table" and door.position or pos
    CreateThread(function()
        Wait(VANILLA_MS)
        local ok2, live = pcall(D.state, door.id)
        if ok2 and type(live) == "table" and (live.open == true or live.busy == true) then
            stats.vanilla = stats.vanilla + 1
            asked[door.id] = nil
            log("ncdoors: %s: the game opened it itself -- nothing to force", label(door))
            return
        end
        stats.asked = stats.asked + 1
        local sent = TriggerServerEvent("crystal_palace:ncdoors:force", {
            id = door.id, x = p.x, y = p.y, z = p.z, name = door.name, class = door.class,
            locked = door.locked == true, sealed = door.sealed == true, lift = door.lift == true })
        log("ncdoors: %s (%s, %.1f m, %s%s): the game left it shut -- asked the server to force it%s", label(door),
            tostring(door.class), d, door.locked == true and "locked" or "unlocked",
            door.playerAuthorised == false and ", player not authorised" or "", sent == false and " (SEND FAILED)" or "")
    end)
end

--- Force one door open in this game; true when done (or nothing to do), false to try again later.
local function apply(item)
    local rec = item.rec
    local pos = here()
    if not pos then return false end
    if CrystalPalace.onStation(pos) then
        log("ncdoors: %s: this player is on the station now -- dropped", label(rec))
        return true
    end
    local far = dist(pos, rec)
    if far > NEAR_MAX + 5 then return false end                       -- not streamed this far out: when the player comes near
    local ok, list, reason = pcall(D.near, math.min(NEAR_MAX, far + 5))
    if not ok or type(list) ~= "table" then
        failed("Open77.doors.near", ok and reason or list)
        return false
    end
    local n
    for _, cand in ipairs(list) do if cand.id == rec.id then n = cand break end end
    if not n then
        for _, cand in ipairs(list) do
            if type(cand.position) == "table" and dist(cand.position, rec) <= MATCH_PLACE then n = cand break end
        end
        if n then log("ncdoors: %s: found at its place as %s", label(rec), tostring(n.id)) end
    end
    if not n then return false end                                     -- not streamed in yet
    if n.open == true then
        log("ncdoors: %s already open here (%s)", label(rec), item.why)
        return true
    end
    if n.lift == true or n.sealed == true then
        log("ncdoors: %s is %s in this game: left as it is", label(rec), n.lift == true and "a lift door" or "sealed")
        return true
    end
    if n.locked == true then
        local okL, resL, whyL = pcall(D.setLocked, n.id, false, true)
        if not okL or resL == false or resL == nil then failed("Open77.doors.setLocked(" .. n.id .. ")", okL and whyL or resL) end
    end
    local okO, resO, whyO = pcall(D.setOpen, n.id, true, true)
    if not okO or resO == false or resO == nil then
        failed("Open77.doors.setOpen(" .. n.id .. ")", okO and whyO or resO)
        return false
    end
    stats.forced = stats.forced + 1
    log("ncdoors: %s forced open here (%s; %.1f m from this player%s)", label(rec), item.why, far,
        n.locked == true and ", it was locked" or "")
    return true
end

RegisterNetEvent("crystal_palace:ncdoors:open", function(msg)
    if type(msg) ~= "table" or type(msg.doors) ~= "table" or not D then return end
    for _, rec in ipairs(msg.doors) do
        if type(rec) == "table" and type(rec.id) == "string" and type(rec.x) == "number" then
            asked[rec.id] = nil
            local item = { rec = rec, why = tostring(msg.why or "the server"), since = nowMs(), tries = 0 }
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
    TriggerServerEvent("crystal_palace:ncdoors:hello", { version = VERSION, backend = backend, key = keyState })
    log("ncdoors: hello sent (%s): the game's door backend %s, %s", why, backend, keyState)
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
                log("ncdoors: so far: the force key pressed %d time(s), %d at a door; %d asked, %d opened by the game "
                    .. "itself, %d refused; %d forced here, %d waited for, %d dropped", stats.pressed, stats.looked,
                    stats.asked, stats.vanilla, stats.refused, stats.forced, stats.waited, stats.dropped)
            end
        end
    end)
end
