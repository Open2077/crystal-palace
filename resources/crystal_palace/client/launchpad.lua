-- Crystal Palace (client): NCX Spaceport's launch mount, as everybody in Night City sees it (r45).
--
-- The owner (2027-01-01): "... we need the actual rocket showing so if somebody is in the server at the og night city map they can see
-- the shuttle take off at tycho terminal". The Orbital Air shuttle stands on the mount by NCX's Tycho terminal, on its legs, its lamps
-- lit, vapour coming off it. When a flight leaves, it is this ship that goes: clouds round the mount, the engines, up through the sky
-- with its trail until it is a spark eleven kilometres high -- seen from the whole city (FLY_R), not only from the spaceport. When
-- riders come home it comes down on its flames and stands there again. So that there always is a ship to leave and a mount to come
-- down on, a second one flies without riders: two minutes after a departure it lands; before an arrival the one that stands there
-- leaves. Ships that are in the sky together fly side by side.
--
-- Which flights there are the server says (server/rocket.lua, crystal_palace:rocket:flights: way, departure, on the palace's clock);
-- the rest every game reckons for itself, alike: PAD.step, pure reckoning. Nothing of it is solid, and a player who flies sees only
-- the ship they sit in (client/rocket.lua). The ship is client/ship.lua's.
-- Logged as "[crystal_palace] launchpad: ..."; /cp_launchpad prints the state.
local VERSION = "1.0.0"
local STAND_R = 3500.0                 -- the ship on the mount is there for a player this close
local FLY_R = 9000.0                   -- ... one that flies this close (the whole city and the near Badlands)
local NEXT_S = 125.0                   -- after a departure the next ship lands this much later
local ENDS_S = 9.0                     -- its trail stays this long after the ship itself is out of sight
local READY_S = 4.0                    -- a flight's ship stands this long before its lift-off, whatever has to be hurried for it
local AWAY_S = 5.0                     -- the ship that makes room for an arrival leaves this long after it is known
local SOUND_MS = 343.0                 -- metres a second: who stands far off hears it later

local RK = CrystalPalace and CrystalPalace.rocket
local SH = CrystalPalace and CrystalPalace.ship
local CLK = CrystalPalace and CrystalPalace.clock
local PAD = { VERSION = VERSION, NEXT_S = NEXT_S, READY_S = READY_S, FLY_R = FLY_R, STAND_R = STAND_R, list = {}, on = false, base = nil,
              stats = { launches = 0, landings = 0, seen = 0, sounds = 0 } }
CrystalPalace.launchpad = PAD

local function log(fmt, ...)
    local ok, line = pcall(string.format, fmt, ...)
    print("[crystal_palace] launchpad: " .. (ok and line or tostring(fmt)))
end
local function nowMs() return math.floor(tonumber(GetGameTimer()) or 0) end

if not RK or not RK.ok or not SH or not SH.ok then
    log("%s: off (%s)", VERSION, (not RK or not RK.ok) and "no rocket in shared/station.lua" or "client/ship.lua is off")
    return
end
local SEEN = RK.SEEN_S

-- ------------------------------------------------------------------ the mount's ships, reckoned
-- A ship (hull): { n, way = "stand" | "up" | "down", T = its lift-off or touch-down (the palace's clock), key = the flight it flies or
-- nil, aside = its lane: 0 the riders' way, 1 to the left of it, -1 to the right (shared/rocket.lua, RK.ASIDE), from, S: the second of
-- the way it started from and when (one that is hurried) }
function PAD.new() return { stand = nil, air = {}, known = {}, n = 0, log = {} } end
local function hull(m, way, T, key)
    m.n = m.n + 1
    return { n = m.n, way = way, T = T, key = key, aside = 0 }
end
local function say(m, fmt, ...) m.log[#m.log + 1] = fmt:format(...) end
--- the seconds of its way: after the lift-off, or still to the touch-down
function PAD.s(h, now)
    if h.way == "down" then
        if h.S then return h.from * (h.T - now) / math.max(0.1, h.T - h.S) end
        return h.T - now
    end
    return h.T and now - h.T or -1e9
end
--- when a ship is to be seen in the sky
local function window(way, T, S) if way == "up" then return T, T + SEEN end return S or T - SEEN, T end
--- the lane a ship takes: the riders' way, or beside it when another is in the sky at the same time
local LANES = { 0, 1, -1, 2, -2 }
local function lane(m, way, T, S, own)
    local a, b = window(way, T, S)
    for _, k in ipairs(LANES) do
        local free = true
        for _, h in ipairs(m.air) do
            local c, d = window(h.way, h.T, h.S)
            if h ~= own and h.aside == k and c < b and a < d then free = false end
        end
        if free then return k end
    end
    return 3
end
--- the ship that comes down next, and when
local function coming(m, before)
    local best = nil
    for _, h in ipairs(m.air) do if h.way == "down" and (not before or h.T <= before) and (not best or h.T < best.T) then best = h end end
    return best
end
local function hurry(m, h, now, T)
    local unseen = PAD.s(h, now) >= SEEN
    h.from, h.S, h.T = math.max(0.0, math.min(SEEN, PAD.s(h, now))), now, math.max(now + 8.0, T)
    if unseen then h.aside = lane(m, "down", h.T, h.S, h) end
end
--- a flight's ship must stand ready by its lift-off
local function boards(m, now, f)
    if m.stand then
        if not m.stand.key or m.stand.key == f.key then m.stand.T, m.stand.key = f.T0, f.key end
        return                                                 -- (it is another flight's: the next ship comes once that has left)
    end
    local T = f.T0 - READY_S
    local h = coming(m)
    if h and h.T <= T then return end                          -- it will have landed
    if h and not h.key then hurry(m, h, now, T) say(m, "the ship without riders hurries down for flight %s", f.key) return end
    h = hull(m, "down", T, nil)
    h.from, h.S, h.aside = SEEN, now, lane(m, "down", T, now)
    m.air[#m.air + 1] = h
    say(m, "a ship comes down for flight %s", f.key)
end
--- riders come home at T: the mount must be free
local function comesHome(m, now, f, T)
    for i = #m.air, 1, -1 do                                   -- the one without riders that nobody sees yet stays away
        local h = m.air[i]
        if h.way == "down" and not h.key and PAD.s(h, now) > SEEN then table.remove(m.air, i) end
    end
    local h = hull(m, "down", T, f.key)
    h.aside = lane(m, "down", T)
    m.air[#m.air + 1] = h
    if m.stand and not m.stand.T then m.stand.T, m.stand.key = now + AWAY_S, nil say(m, "the ship on the mount makes room for flight %s", f.key) end
end
--- the next flight that waits for its ship
local function waiting(m, now)
    local best = nil
    for key, k in pairs(m.known) do if k.dir == "up" and k.T0 > now and not k.left and (not best or k.T0 < best.T0) then best = k best.key = key end end
    return best
end

--- one step: now (the palace's clock), list ({ key, dir, T0 }: the server's flights). Returns the ships there are
function PAD.step(m, now, list)
    if not m.begun then m.begun = true m.stand = hull(m, "stand") end
    local there = {}
    for _, f in ipairs(list) do
        there[f.key] = true
        local k = m.known[f.key]
        if not k then
            k = { dir = f.dir, T0 = f.T0 }
            m.known[f.key] = k
            if f.dir == "up" then
                if now < f.T0 then boards(m, now, f)
                else                                           -- it left before this game heard of it
                    k.left = true
                    if now - f.T0 < NEXT_S then
                        m.stand = nil
                        if now - f.T0 < SEEN then m.air[#m.air + 1] = hull(m, "up", f.T0, f.key) end
                        if not coming(m) then m.air[#m.air + 1] = hull(m, "down", f.T0 + NEXT_S, nil) end
                    end
                end
            elseif now < f.T0 + RK.T1.down then comesHome(m, now, f, f.T0 + RK.T1.down) end
        end
    end
    for key, k in pairs(m.known) do
        if not there[key] then
            if m.stand and m.stand.key == key and now < k.T0 then   -- everybody got out again
                m.stand.T, m.stand.key = nil, nil
                say(m, "flight %s does not leave", key)
            end
            if k.dir == "down" and now < k.T0 then
                for i = #m.air, 1, -1 do if m.air[i].key == key then table.remove(m.air, i) end end
            end
            m.known[key] = nil
        end
    end
    -- away it goes
    local h = m.stand
    if h and h.T and now >= h.T then
        h.way, h.aside, m.stand = "up", lane(m, "up", h.T, nil, h), nil
        m.air[#m.air + 1] = h
        if h.key and m.known[h.key] then m.known[h.key].left = true end
        say(m, "lift-off (%s)", h.key and ("flight " .. h.key) or "without riders")
        local f = waiting(m, now)
        if f then boards(m, now, f) elseif not coming(m) then m.air[#m.air + 1] = hull(m, "down", h.T + NEXT_S, nil) end
    end
    for i = #m.air, 1, -1 do
        local q = m.air[i]
        local s = PAD.s(q, now)
        if q.way == "up" and s > SEEN + ENDS_S then table.remove(m.air, i)
        elseif q.way == "down" and s <= 0.0 then
            table.remove(m.air, i)
            if m.stand then say(m, "a ship came down on one that stood there (%s)", tostring(q.key)) end
            q.way, q.landed, q.T, q.key, q.S, q.from, m.stand = "stand", now, nil, nil, nil, nil, q
            say(m, "down on the mount")
            local f = waiting(m, now)
            if f then q.T, q.key = f.T0, f.key
            else
                local next = coming(m)                         -- riders close behind it: it leaves again
                if next and next.key then q.T = now + 6.0 end
            end
        end
    end
    return m
end

-- ------------------------------------------------------------------ on the screen
RegisterNetEvent("crystal_palace:rocket:flights", function(msg)
    local list = {}
    for _, f in ipairs(type(msg) == "table" and type(msg.list) == "table" and msg.list or {}) do
        if type(f) == "table" and tonumber(f.T0) and (f.dir == "up" or f.dir == "down") then
            list[#list + 1] = { key = tostring(f.key), dir = f.dir, T0 = tonumber(f.T0) }
        end
    end
    PAD.list = list
    PAD.on = type(msg) == "table" and msg.stands ~= false
    PAD.base = (tonumber(type(msg) == "table" and msg.now or nil) or 0.0) - nowMs() / 1000.0
end)
local function clock()
    if CLK and type(CLK.synced) == "function" and CLK.synced() then return CLK.nowOrLocal() end
    return nowMs() / 1000.0 + (PAD.base or 0.0)
end
local function here()
    if type(Open77) ~= "table" or type(Open77.character) ~= "table" or type(Open77.character.position) ~= "function" then return nil end
    local ok, x, y, z = pcall(Open77.character.position)
    if ok and type(x) == "table" then return x.x, x.y, x.z end
    if ok and type(x) == "number" then return x, y, z end
    return nil
end
--- the roar, from the mount: later and lower the further off one stands
local function roar(h, s, away)
    local SND = CrystalPalace.sound
    if h.heard or type(SND) ~= "table" or type(SND.play3D) ~= "function" then return end
    local after = away / SOUND_MS
    local since, file, len
    if h.way == "down" then since, file, len = 30.5 - s - after, "audio/rocket_landing.mp3", 35.0
    else since, file, len = s + 3.4 - after, "audio/rocket_launch.mp3", 38.0 end
    if since < 0.0 then return end
    h.heard = true
    if since > len - 2.0 then return end
    local P = RK.PAD
    local far = away > 1500.0
    local ok, id, why = pcall(SND.play3D, file, { x = P.x, y = P.y, z = P.z },
        { volume = far and 0.45 or 0.9, minDistance = far and 600.0 or 200.0, maxDistance = far and 6500.0 or 3200.0, offset = since })
    if ok and id then h.clip = id PAD.stats.sounds = PAD.stats.sounds + 1 else SH.failed("the roar " .. file, ok and why or id) end
end
local function quiet(h) if h.clip and type(CrystalPalace.sound) == "table" then pcall(CrystalPalace.sound.destroy, h.clip) end h.clip = nil end
local function undraw(h, why)
    if h.ship then
        SH.gone(h.ship)
        h.ship = nil
        log("ship %d goes out of sight (%s)", h.n, why)
    end
    quiet(h)
end

local M = PAD.new()
PAD.M = M
local shown = {}                       -- every ship this game has drawn and not let go: [hull] = true
--- a ship as it is now; true while it moves
local function draw(h, now, away)
    local s = PAD.s(h, now)
    local way = h.way == "down" and "down" or "up"
    if h.way == "stand" then
        if h.landed and now - h.landed < 1.5 then way, s = "down", -(now - h.landed)       -- the flames die down
        elseif not h.T then way, s = "stand", nil end
    end
    local gone = h.way == "up" and s >= SEEN                                                 -- only its trail is left
    if not h.ship then
        if gone or (h.way == "down" and s > SEEN) then return false end
        h.ship = SH.new(h.way == "stand" and "the ship on the mount" or h.way == "up" and ("flight " .. (h.key or "without riders") .. ", leaving")
            or ("flight " .. (h.key or "without riders") .. ", landing"))
        shown[h] = true
        PAD.stats.seen = PAD.stats.seen + 1
        log("ship %d is in sight, %.0f m off: %s", h.n, away, h.way == "stand" and "on the mount" or h.way == "up" and ("%.0f s after its lift-off"):format(s)
            or ("down in %.0f s"):format(s))
    end
    local o = h.ship
    if gone then
        if not o.trailStands then
            o.trailStands = true
            for _, part in ipairs({ "body", "lamps", "legs", "idle", "fire", "brake", "flame" }) do SH.want(o, part, false) end
        end
        return true
    end
    local p = way == "stand" and RK.seen("up", -1e6, 0) or RK.seen(way, s, h.aside)
    SH.dress(o, p, way, s, false)
    local moves = h.way ~= "stand" or (s ~= nil and s > -12.0)
    if moves or not h.put then SH.put(o, p) end
    h.put = not moves and o.looked == true                     -- (a part made late is put with the others)
    SH.look(o)
    -- the clouds: from the engines' start, or the last seconds down
    if away < 4000.0 and not h.clouded and ((way == "up" and s > -3.0 and s < 20.0) or (h.way == "down" and s < 7.0)) then
        h.clouded = true
        SH.burst(way == "up" and "the engines start" or "a landing")
    end
    if h.way == "stand" and way == "stand" then
        h.clouded = nil
        if h.heard and (not h.landed or now - h.landed > 6.0) then h.heard = nil quiet(h) end
    end
    SH.smoke(o, p, away)
    if h.way ~= "stand" or s ~= nil then roar(h, s, away) end
    return moves
end

CreateThread(function()
    local asked = -60000
    local lastLog = 0
    while true do
        local busy = false
        if PAD.base == nil and nowMs() - asked >= 30000 then asked = nowMs() TriggerServerEvent("crystal_palace:rocket:flights?", {}) end
        if PAD.on and PAD.base then
            local now = clock()
            PAD.step(M, now, PAD.list)
            for i = lastLog + 1, #M.log do log("%s", M.log[i]) end
            if #M.log > 60 then M.log = {} end
            lastLog = #M.log
            local flies = CrystalPalace.rocketClient and CrystalPalace.rocketClient.ride ~= nil
            local x, y = here()
            local P = RK.PAD
            local away = x and math.sqrt((x - P.x) ^ 2 + (y - P.y) ^ 2) or 1e9
            local alive = {}
            local function one(h)
                alive[h] = true
                local sees = not flies and away < (h.way == "stand" and (h.T == nil or now < h.T - 15.0) and STAND_R or FLY_R)
                if not sees then undraw(h, flies and "this player flies" or "far away") h.put, h.clouded, h.heard = nil, nil, nil
                else
                    local ok, moves = pcall(draw, h, now, away)
                    if not ok then SH.failed("drawing a ship", moves) elseif moves then busy = true end
                end
            end
            if M.stand then one(M.stand) end
            for _, h in ipairs(M.air) do one(h) end
            for h in pairs(shown) do if not alive[h] then undraw(h, "its flight is over") shown[h] = nil end end
        elseif next(shown) then
            for h in pairs(shown) do undraw(h, "the server shows none") shown[h] = nil end
        end
        local cx, cy = here()
        if cx and (cx - RK.PAD.x) ^ 2 + (cy - RK.PAD.y) ^ 2 > 36.0e6 then SH.clouds(false) end        -- (who has gone away leaves its clouds behind)
        SH.cloudsStep()
        Wait(busy and (CrystalPalace.frameMs or 0) or 400)
    end
end)

if type(RegisterCommand) == "function" then
    RegisterCommand("cp_launchpad", function()
        local now = clock()
        log("%s: %s; %d flight(s) known; %s; %d ship(s) seen, %d roar(s)", VERSION, PAD.on and "on" or "off (the server shows none)", #PAD.list,
            M.stand and ("a ship on the mount" .. (M.stand.T and (", leaves in %.0f s"):format(M.stand.T - now) or "")) or "the mount is empty", PAD.stats.seen, PAD.stats.sounds)
        for _, h in ipairs(M.air) do log("ship %d: %s, %.0f s %s, %s", h.n, h.way, PAD.s(h, now), h.way == "up" and "after its lift-off" or "to its landing", h.key and ("flight " .. h.key) or "without riders") end
    end, false)
end

AddEventHandler("onClientResourceStop", function(name)
    if name ~= GetCurrentResourceName() then return end
    for h in pairs(shown) do undraw(h, "the resource stops") end
end)

log("%s: NCX's mount at %.0f %.0f: ships seen from %.1f km, the one that stands there from %.1f km", VERSION, RK.PAD.x, RK.PAD.y, FLY_R / 1000.0, STAND_R / 1000.0)
