-- Crystal Palace (client): the lifts this game sees on the station, for the server to adopt (server/lifts.lua).
--
-- A lift the server has not adopted runs in this game alone. Every 2 s on the station this game looks at two lists and
-- sends them to the server when something changed, and every 10 s anyway:
--   * the lifts around it (Open77.elevators.nearby, 300 m from each lift's origin at the foot of its shaft): engine
--     hash, place, floor count, the floor it stood at when this game loaded it, synced or this game's own copy -- the
--     server adopts the station's lifts from these;
--   * the server's lifts this game has (Open77.elevators.all): elevator id, hash, and whether this game has the lift
--     itself loaded and shows the server's state on it -- the server logs which games show each lift synced, and
--     which got its state but cannot show it.
-- Every change is logged here as [crystal_palace] lifts: ... in the game's Open77 log, and the server's lines about this
-- game's lifts as [crystal_palace] server: ...
local VERSION = "0.22.0"
local EVERY_MS = 2000          -- how often this game looks
local RESEND_MS = 10000        -- the view is sent again this often even when nothing changed
local RADIUS = 300.0           -- Open77.elevators.nearby's largest radius
local MAX = 16                 -- at most this many of each list per report (the nearest lifts)

local function log(fmt, ...)
    print(("[crystal_palace] " .. fmt):format(...))
end

local function nowMs()
    local t = (type(GetGameTimer) == "function" and GetGameTimer()) or (Open77.time.monotonic() * 1000)
    return math.floor(tonumber(t) or 0)
end

local seen = {}               -- "lift:<hash>" / "state:<id>" -> what this game last said about it
local lastSent = 0
local onStation = false
local shells = 0              -- lifts loaded without a cabin yet (no floors): skipped until they have one
local sent = 0
local failNote = {}

local function failed(what, reason)
    local t = nowMs()
    if failNote[what] and t - failNote[what] < 60000 then return end
    failNote[what] = t
    log("lifts: %s failed: %s", what, tostring(reason))
end

local function look()
    local x, y, z = Open77.character.position()
    if type(x) ~= "number" then return end
    if not CrystalPalace.onStation({ x = x, y = y, z = z }) then
        if onStation then
            onStation = false
            seen = {}
            log("lifts: off the station -- %d report(s) sent", sent)
        end
        return
    end
    if not onStation then
        onStation = true
        lastSent = 0
        log("lifts: on the station -- the lifts around this game go to the server")
    end
    local E = Open77.elevators
    local view, changed, t = {}, false, nowMs()
    local function remember(key, say, line, ...)
        view[key] = say
        if seen[key] ~= say then
            changed = true
            log(line, ...)
        end
    end

    -- the lifts around this game (adopted or not)
    local lifts, noFloors = {}, 0
    local okN, list = pcall(E.nearby, RADIUS)
    if not okN or type(list) ~= "table" then
        failed("Open77.elevators.nearby", okN and "no list" or list)
        list = {}
    end
    for _, lift in ipairs(list) do
        if #lifts >= MAX then break end
        local p = lift.position
        local fc, af = tonumber(lift.floorCount) or 0, tonumber(lift.activeFloor) or -1
        if type(lift.engineEntity) ~= "string" or type(p) ~= "table" or type(p.x) ~= "number" then
            -- not a lift this game can describe
        elseif fc <= 0 or af < 0 then
            noFloors = noFloors + 1
        else
            local managed = lift.managed == true
            local say = managed and ("synced: the server's elevator " .. tostring(lift.id)) or "this game's own copy"
            remember("lift:" .. lift.engineEntity, say,
                "lifts: %s at %.2f %.2f %.2f (%d floors, at floor %d when this game loaded it, %.0f m away): %s",
                lift.engineEntity, p.x, p.y, p.z, fc, af, tonumber(lift.distance) or -1, say)
            lifts[#lifts + 1] = { e = lift.engineEntity, x = p.x, y = p.y, z = p.z, f = fc, a = af, m = managed,
                                  id = lift.id }
        end
    end
    if noFloors ~= shells then
        shells = noFloors
        if shells > 0 then log("lifts: %d lift(s) around without a cabin loaded yet (no floors): skipped for now", shells) end
    end

    -- the server's lifts this game has, and whether it shows them
    local states = {}
    local okA, all = pcall(E.all)
    if not okA or type(all) ~= "table" then
        failed("Open77.elevators.all", okA and "no list" or all)
        all = {}
    end
    for _, s in ipairs(all) do
        if #states >= MAX then break end
        local id = math.tointeger(tonumber(s.id))
        if id and type(s.engineEntity) == "string" then
            local streamed, applied = s.streamed == true, s.applied == true
            local say = streamed and (applied and "shown on the lift in this game" or "the lift is loaded, the state not shown yet")
                or "this game has no lift with that hash loaded"
            remember("state:" .. id, say, "lifts: the server's elevator %d (%s): %s (%s at floor %s)", id, s.engineEntity,
                say, tostring(s.phase), tostring(s.activeFloor))
            states[#states + 1] = { id = id, e = s.engineEntity, ph = s.phase, a = s.activeFloor, t = s.targetFloor,
                                    s = streamed, ap = applied }
        end
    end

    for key in pairs(seen) do
        if not view[key] then
            changed = true
            log("lifts: %s out of this game's view", (key:gsub("^lift:", ""):gsub("^state:", "the server's elevator ")))
        end
    end
    seen = view
    if (#lifts > 0 or #states > 0 or changed) and (changed or t - lastSent >= RESEND_MS) then
        lastSent = t
        local okSend, err = pcall(TriggerServerEvent, "crystal_palace:lifts:seen", { v = 1, lifts = lifts, states = states })
        if okSend then sent = sent + 1 else failed("sending the lifts", err) end
    end
end

-- the server's lines about this game's lifts (config.lifts.toPlayer)
RegisterNetEvent("crystal_palace:liftlog", function(line)
    if type(line) ~= "string" then return end
    log("server: %s", line)
end)

CreateThread(function()
    local E = type(Open77) == "table" and Open77.elevators or nil
    if type(E) ~= "table" or type(E.nearby) ~= "function" or type(E.all) ~= "function" then
        log("lifts: client %s: this game has no Open77.elevators -- the station's lifts stay this game's own", VERSION)
        return
    end
    if type(Open77.character) ~= "table" or type(Open77.character.position) ~= "function" then
        log("lifts: client %s: no position in this game -- no lift reports", VERSION)
        return
    end
    log("lifts: client %s ready: on the station this game reports the lifts around it every %.0f s", VERSION, EVERY_MS / 1000)
    while true do
        Wait(EVERY_MS)
        local ok, err = pcall(look)
        if not ok then failed("look", err) end
    end
end)
