-- Crystal Palace (client): the Orbital Air rocket itself, as this game draws it (r45).
--
-- The owner (2027-01-01): "the shuttle ride is just a box frame and not the actual rocket we need the actual rocket showing so if
-- somebody is in the server at the og night city map they can see the shuttle take off at tycho terminal".
--
-- Until r44 the ship was the game's own entity (ep1\vehicles\special\orbital_air_rocket_basic_01.ent): its parts hang on an animated
-- skeleton behind a vehicle's level-of-detail rule, and made by a script it showed nothing -- only the cabin we fly inside it. Now it
-- is made of entity files of the palace's own (generator/entities/make_parts.py, delivered with the Sky Port's package): the game's very
-- meshes of this rocket, always drawn, from any distance; its lamps; its engines with the game's own launch effect; its trail.
-- client/rocket.lua (the riders' view from outside) and client/launchpad.lua (everybody in Night City) put the same ship.
--
--   CrystalPalace.ship.new(name)          a ship, nothing made yet
--   .want(o, part, on)                    a part of it: body legs lamps idle fire brake flame trail trail2; made or taken away
--   .ready(o, dir)                        everything a rider's flight needs of it, made before the flight, out of sight
--   .put(o, p)                            all of it to the pose p (shared/rocket.lua); .park(o): out of sight, under the ground
--   .dress(o, p, way, s, riding)          the parts this moment of a flight has: legs near the ground, fire, flames, trail, vapour
--   .gone(o)                              all of it away
--   .clouds(on)                           the clouds round NCX's mount
--   .look(o)                              (now and then) what the game has drawn of it: logged; without the palace's files the hull is
--                                         made of the game's three meshes (they show within 200 m only)
-- Every part that is made, drawn, or refused is logged as "[crystal_palace] ship: ..."; /cp_ship prints the state.
local VERSION = "1.0.0"
local DIR = "crystal_palace\\ship\\"
local FILES = { body = DIR .. "orbital_air.ent", legs = DIR .. "orbital_air_legs.ent", lamps = DIR .. "orbital_air_lamps.ent", idle = DIR .. "orbital_air_idle.ent",
                fire = DIR .. "orbital_air_fire.ent", brake = DIR .. "orbital_air_brake.ent", flame = DIR .. "orbital_air_flame.ent", trail = DIR .. "orbital_air_trail.ent",
                trail2 = DIR .. "orbital_air_trail.ent" }
local CLOUDS = DIR .. "mount_smoke.ent"
local MESH = "ep1\\vehicles\\special\\orbital_air_rocket\\entities\\meshes\\orbital_air_rocket_ext01_"
local HULL = { MESH .. "chassis.mesh", MESH .. "boosters.mesh", MESH .. "chassis_stickers.mesh" }      -- without the palace's files
local UNDER = -3000.0                  -- a ship out of sight waits here: under the sea and the city, 18 km under the palace
local FLAME_IN = 66.0                  -- our own flames come out of the bells as the engines start: from this far up in the ship (they are that long)
local LOOK_MS, LATE_MS = 400, 6000     -- what is drawn is looked up this often, until all is or this long after it was made
local CLOUDS_S = 54.0                  -- the clouds thin out by themselves: taken away after this
local SMOKE_MS = 350
local NEAR_FX = 2600.0                 -- the smaller smoke (the platform's effects) for a player this close to the mount

local RK = CrystalPalace and CrystalPalace.rocket
local PR = type(Open77) == "table" and Open77.props or nil
local VFX = type(Open77) == "table" and Open77.vfx or nil
local SH = { VERSION = VERSION, ok = false, FILES = FILES, list = {}, stats = { ships = 0, parts = 0, partFails = 0, drawn = 0, notDrawn = 0, clouds = 0, smoke = 0, smokeFails = 0 } }
CrystalPalace.ship = SH

local function log(fmt, ...)
    local ok, line = pcall(string.format, fmt, ...)
    print("[crystal_palace] ship: " .. (ok and line or tostring(fmt)))
end
local function nowMs() return math.floor(tonumber(GetGameTimer()) or 0) end
local failNote = {}
local function failed(what, reason)
    local t = nowMs()
    if failNote[what] == nil or t - failNote[what] >= 60000 then
        failNote[what] = t
        log("%s failed: %s", what, tostring(reason))
    end
end
SH.failed = failed

if not RK or not RK.ok or type(PR) ~= "table" or type(PR.create) ~= "function" or type(PR.setTransform) ~= "function" or type(PR.remove) ~= "function" then
    log("%s: off (%s)", VERSION, (not RK or not RK.ok) and "no rocket in shared/station.lua" or "this game has no local props (Open77.props)")
    return
end
SH.ok = true

-- ------------------------------------------------------------------ one part
local function make(model, at, what)
    local ok, id, why = pcall(PR.create, { kind = "prop", model = model, position = { x = at.x, y = at.y, z = at.z }, yaw = at.yaw or 0.0, pitch = at.pitch or 0.0, roll = at.roll or 0.0,
                                           collision = false })
    if ok and id then SH.stats.parts = SH.stats.parts + 1 return id end
    SH.stats.partFails = SH.stats.partFails + 1
    failed("making " .. what, ok and why or id)
    return nil, tostring(ok and why or id)
end
local function put(id, x, y, z, yaw, pitch, roll)
    local ok, done, why = pcall(PR.setTransform, id, { position = { x = x, y = y, z = z }, yaw = yaw, pitch = pitch, roll = roll })
    if not ok or done == false then failed("moving the ship", ok and why or done) end
end
local function remove(id) if id then pcall(PR.remove, id) end end

-- ------------------------------------------------------------------ a ship
function SH.new(name)
    SH.stats.ships = SH.stats.ships + 1
    local o = { n = SH.stats.ships, name = name or "a ship", parts = {}, place = { x = RK.PAD.x, y = RK.PAD.y, z = UNDER, yaw = 0.0, pitch = 0.0, roll = 0.0 }, parked = true }
    SH.list[o.n] = o
    return o
end

--- part -> { id, more = { ids }, at = ms it was made, state = nil | "drawn" | "NOT drawn" | "refused" }. under: made out of sight
function SH.want(o, part, on, under)
    local q = o.parts[part]
    if not on then
        if q then
            remove(q.id)
            for _, id in ipairs(q.more or {}) do remove(id) end
            o.parts[part] = nil
        end
        return nil
    end
    if q then return q end
    q = { at = nowMs() }
    o.parts[part] = q
    o.looked = nil
    local id, why = make(FILES[part], under and { x = o.place.x, y = o.place.y, z = UNDER } or o.place, o.name .. "'s " .. part)
    if under then q.hidden, q.under = true, true end
    q.id = id
    if not id then
        q.state, q.why = "refused", why
        if part == "body" then SH.hull(o, q, why) end
    end
    return q
end

--- without the palace's files (an older package): the hull as the game's three meshes
function SH.hull(o, q, why)
    if q.more then return end
    q.more = {}
    for k, m in ipairs(HULL) do
        local id = make(m, o.place, o.name .. "'s hull, mesh " .. k)
        if id then q.more[#q.more + 1] = id end
    end
    log("%s (ship %d): its own file was not taken (%s): its hull is made of %d of the game's meshes, seen within 200 m. Is the Sky Port's package of this release in this game "
        .. "(a full restart of the game after an update)?", o.name, o.n, tostring(why), #q.more)
end

--- all of it to pose p. Our own flames flicker by turning a third of a turn, and slide out of the bells as the engines start
function SH.put(o, p)
    local x, y, z, yaw, pitch, roll = RK.ship(p)
    o.place = { x = x, y = y, z = z, yaw = yaw, pitch = pitch, roll = roll }
    o.parked = false
    for part, q in pairs(o.parts) do
        if o.trailStands and (part == "trail" or part == "trail2") then     -- what it left behind stays where it was
        elseif q.hidden then
            if not q.under then q.under = true if q.id then put(q.id, x, y, UNDER, 0.0, 0.0, 0.0) end end
        elseif part == "flame" then
            q.under = false
            if q.id then
                local rx, ry, rz, fx, fy, fz, ux, uy, uz = RK.axes(p.yaw, p.pitch, p.roll)
                o.turn = ((o.turn or 0) + 1) % 3
                local a = math.rad(120.0 * o.turn)
                local c, s = math.cos(a), math.sin(a)
                local f = p.fire or 0.0
                local back = FLAME_IN * (1.0 - f) - 1.2 * (o.turn - 1) * f
                -- the ship's own axes: x the cabin's up, y its right, z its nose
                put(q.id, x + fx * back, y + fy * back, z + fz * back,
                    RK.angles(ux * c + rx * s, uy * c + ry * s, uz * c + rz * s, rx * c - ux * s, ry * c - uy * s, rz * c - uz * s, fx, fy, fz))
            end
        else
            q.under = false
            if q.id then put(q.id, x, y, z, yaw, pitch, roll) end
            for _, id in ipairs(q.more or {}) do put(id, x, y, z, yaw, pitch, roll) end
        end
    end
end

function SH.park(o)
    if o.parked then return end
    o.parked = true
    o.place = { x = o.place.x, y = o.place.y, z = UNDER, yaw = 0.0, pitch = 0.0, roll = 0.0 }
    for part, q in pairs(o.parts) do
        if q.id then put(q.id, o.place.x, o.place.y, UNDER, 0.0, 0.0, 0.0) end
        for _, id in ipairs(q.more or {}) do put(id, o.place.x, o.place.y, UNDER, 0.0, 0.0, 0.0) end
    end
end

function SH.gone(o)
    if not o then return end
    for part in pairs(o.parts) do SH.want(o, part, false) end
    SH.list[o.n] = nil
end

local function hide(o, part, away)
    local q = o.parts[part]
    if not q or q.hidden == away then return end
    q.hidden = away
    if not away and (part == "fire" or part == "brake") then
        log("%s (ship %d): engines on (%s)", o.name, o.n, part == "brake" and "the landing burn" or "the launch flames")
    end
end

--- Everything a flight's rider sees of it from outside, made while the rider's body still stands (things made while a body is moved
--- every frame may come late, or not before it stands again): out of sight until their time. The trail's effect ends 45 s after it
--- was made: a second one is made when it starts
function SH.ready(o, dir)
    for _, part in ipairs({ "body", "lamps", "legs", "flame", "fire", dir == "down" and "brake" or "trail", dir ~= "down" and "idle" or nil }) do SH.want(o, part, true, true) end
end

--- what a ship wears at this moment. way: "stand", "up" (s: seconds after its lift-off), "down" (s: seconds before its touch-down);
--- riding: its rider looks at it (SH.ready has made its parts: they are only shown and hidden)
function SH.dress(o, p, way, s, riding)
    local city = p.place == "city"
    local f = p.fire or 0.0
    local lit = f > 0.02
    -- the engines: the game's launch effect going up, its landing flames coming down. In space our own flames alone: the game's hang
    -- straight down whichever way the ship lies (seen in the game, 2 January 2027)
    local kind = city and (way == "down" and "brake" or "fire") or nil
    local trail = way == "up" and city and (p.alt or 0.0) > 60.0        -- once it is off the ground
    if riding then
        hide(o, "body", false)
        hide(o, "lamps", false)
        hide(o, "legs", not city)
        hide(o, "idle", not (city and p.state == "pad" and not lit))
        hide(o, "flame", not lit)
        for _, k in ipairs({ "fire", "brake" }) do hide(o, k, not (k == kind and f >= 0.25)) end
        hide(o, "trail", not trail)
        SH.want(o, "trail2", trail)
        return
    end
    SH.want(o, "body", true)
    SH.want(o, "lamps", true)
    SH.want(o, "legs", city)
    SH.want(o, "idle", city and p.state == "pad" and not lit)
    -- an effect starts as it is made: it is made a few seconds early, out of sight, and brought when the engines start
    local soon = city and s ~= nil and ((way == "up" and s > -9.0) or (way == "down" and s < 26.0 and s > -2.0))
    for _, k in ipairs({ "fire", "brake" }) do
        SH.want(o, k, (soon or lit) and k == kind, f < 0.25)
        hide(o, k, f < 0.25)
    end
    SH.want(o, "flame", lit or soon, not lit)           -- (it carries its light: nothing glows before the engines start)
    hide(o, "flame", not lit)
    if trail then SH.want(o, "trail", true) elseif not city then SH.want(o, "trail", false) end
end

-- ------------------------------------------------------------------ what the game made of it
--- now and then, until every part is drawn (or LATE_MS after the last was made): logged once for the ship
function SH.look(o)
    local now = nowMs()
    if o.looked == true or type(PR.list) ~= "function" or (o.lookAt and now - o.lookAt < LOOK_MS) then return end
    o.lookAt = now
    local ok, list = pcall(PR.list)
    if not ok or type(list) ~= "table" then o.looked = true return end
    local by, open, newest = {}, 0, 0
    for _, e in ipairs(list) do if type(e) == "table" and e.id ~= nil then by[tostring(e.id)] = e end end
    for part, q in pairs(o.parts) do
        if q.id and q.state == nil then
            local e = by[tostring(q.id)]
            local late = now - q.at > LATE_MS
            if e and e.failed or (not e and late) then
                q.state, q.why = "NOT drawn", tostring(e and (e.attachmentStatus or e.attachment_status or e.reason or "the game could not make it") or "not in the game's list")
                SH.stats.notDrawn = SH.stats.notDrawn + 1
                if part == "body" then SH.hull(o, q, q.why) end
            elseif e and e.rendered then
                q.state, q.ms = "drawn", now - q.at
                SH.stats.drawn = SH.stats.drawn + 1
            elseif late then q.state, q.why = "NOT drawn", "still on its way after " .. math.floor(LATE_MS / 1000) .. " s" SH.stats.notDrawn = SH.stats.notDrawn + 1
            else open = open + 1 end
        end
        newest = math.max(newest, q.at)
    end
    if open > 0 then return end
    o.looked = true
    local said = {}
    for part, q in pairs(o.parts) do
        local w = part .. " " .. tostring(q.state or "?") .. (q.ms and (" after %d ms"):format(q.ms) or "") .. (q.why and (" (" .. q.why .. ")") or "")
        if (o.saidOf or {})[part] ~= q then said[#said + 1] = w end
        o.saidOf = o.saidOf or {}
        o.saidOf[part] = q
    end
    table.sort(said)
    if #said > 0 then log("%s (ship %d): %s", o.name, o.n, table.concat(said, ", ")) end
end

--- the props it is made of now
function SH.ids(o)
    local out = {}
    for _, q in pairs(o and o.parts or {}) do
        if q.id then out[#out + 1] = q.id end
        for _, id in ipairs(q.more or {}) do out[#out + 1] = id end
    end
    return out
end
function SH.bodyId(o)
    local q = o and o.parts.body
    return q and (q.id or (q.more or {})[1]) or nil
end

-- ------------------------------------------------------------------ the mount's clouds, and smoke near by
local clouds = nil
function SH.clouds(on, why)
    if clouds and (not on or nowMs() - clouds.at > CLOUDS_S * 1000) then
        remove(clouds.id)
        clouds = nil
    end
    if not on or clouds then return end
    local P = RK.PAD
    local id = make(CLOUDS, { x = P.x, y = P.y, z = P.z }, "the clouds round the mount")
    clouds = { id = id, at = nowMs() }
    SH.stats.clouds = SH.stats.clouds + 1
    log("clouds round the mount (%s): %s", tostring(why), id and "on" or "refused")
end
--- a new burst (a launch soon after a landing): the old clouds away first
function SH.burst(why)
    if clouds and nowMs() - clouds.at > 9000 then SH.clouds(false) end
    SH.clouds(true, why)
end
function SH.cloudsStep() if clouds and nowMs() - clouds.at > CLOUDS_S * 1000 then SH.clouds(false) end end

local function puff(name, x, y, z, seconds)
    if type(VFX) ~= "table" or type(VFX.play) ~= "function" then return end
    local ok, h, why = pcall(VFX.play, name, { position = { x = x, y = y, z = z }, orientation = { x = 0, y = 0, z = 0, w = 1 }, duration = seconds })
    if ok and h then SH.stats.smoke = SH.stats.smoke + 1 else SH.stats.smokeFails = SH.stats.smokeFails + 1 failed("the effect " .. name, ok and why or h) end
end
--- steam and smoke of a ship at pose p with its engines on, for a player `away` metres from the mount
function SH.smoke(o, p, away)
    if p.place ~= "city" or (p.fire or 0) < 0.15 or (away or 0) > NEAR_FX then return end
    local now = nowMs()
    if o.smokeAt and now - o.smokeAt < SMOKE_MS then return end
    o.smokeAt = now
    local P = RK.PAD
    if (p.alt or 0) < 160.0 and now - (o.steamAt or -10000) >= 1500 then
        o.steamAt = now
        for k = 0, 2 do
            local a = math.rad(120.0 * k + (now % 360))
            puff("steam.column", P.x + 20.0 * math.cos(a), P.y + 20.0 * math.sin(a), P.z - 3.0, 9)
        end
        puff("weather.dust", P.x, P.y, P.z, 6)
    end
    local x, y, z = RK.ship(p)
    local _, _, _, fx, fy, fz = RK.axes(p.yaw, p.pitch, p.roll)
    if p.state ~= "pad" then puff("race.flare.smoke", x - fx * 30.0, y - fy * 30.0, z - fz * 30.0, 6) end
end

if type(RegisterCommand) == "function" then
    RegisterCommand("cp_ship", function()
        local S = SH.stats
        log("%s: %d ship(s) made, %d part(s), %d refused, %d drawn, %d not; clouds %d; smoke %d (%d refused)", VERSION, S.ships, S.parts, S.partFails, S.drawn, S.notDrawn, S.clouds, S.smoke, S.smokeFails)
        for _, o in pairs(SH.list) do
            local t = {}
            for part, q in pairs(o.parts) do t[#t + 1] = part .. (q.hidden and " (ready)" or "") .. ": " .. tostring(q.state or "on its way") .. (q.why and (" (" .. q.why .. ")") or "") end
            table.sort(t)
            log("ship %d, %s: %s at %.0f %.0f %.0f: %s", o.n, o.name, o.parked and "out of sight" or "in sight", o.place.x, o.place.y, o.place.z, table.concat(t, ", "))
        end
    end, false)
end

AddEventHandler("onClientResourceStop", function(name)
    if name ~= GetCurrentResourceName() then return end
    for _, o in pairs(SH.list) do SH.gone(o) end
    SH.clouds(false)
end)

log("%s: the Orbital Air rocket: %s", VERSION, FILES.body)
