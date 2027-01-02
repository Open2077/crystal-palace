-- crystal_palace client: NCX's launch mount as everybody in Night City sees it (r45: client/launchpad.lua with client/ship.lua,
-- client/clock.lua and shared/rocket.lua). Run by run_tests.py after harness.lua and shared/station.lua.
-- The owner (2027-01-01): "we need the actual rocket showing so if somebody is in the server at the og night city map they can see
-- the shuttle take off at tycho terminal". Measured is what a player sees: is there a ship, where, does it jump, do two fly through
-- each other, is one on the mount when a flight leaves, what is drawn for one who stands kilometres off.
local U0 = 1798800000.5
local body = { x = -3564.8, y = 384.0, z = 32.9 }
local props, nextId = {}, 0
local clips, sent, vfx = {}, {}, {}
local function copy(t) local o = {} for k, v in pairs(t) do o[k] = v end return o end
Open77 = {
    time = { monotonic = function() return H.now / 1000 end },
    character = { position = function() return body.x, body.y, body.z end },
    props = {
        create = function(o)
            assert(type(o.model) == "string" and o.position.x == o.position.x and math.abs(o.position.x) < 16384 and math.abs(o.position.y) < 16384 and math.abs(o.position.z) < 16384)
            nextId = nextId + 1
            local id = tostring(nextId)
            props[id] = { model = o.model, born = H.now, set = { x = o.position.x, y = o.position.y, z = o.position.z, yaw = o.yaw, pitch = o.pitch, roll = o.roll } }
            return id
        end,
        remove = function(id) if not props[id] then return false, "unknown_prop" end props[id] = nil return true end,
        setTransform = function(id, t)
            local p = props[id]
            if not p then return false, "unknown_prop" end
            for _, k in ipairs({ "x", "y", "z" }) do local v = t.position[k] assert(v == v and math.abs(v) < 16384, "a place out of the world") end
            p.set, p.moved = { x = t.position.x, y = t.position.y, z = t.position.z, yaw = t.yaw, pitch = t.pitch, roll = t.roll }, H.now
            return true
        end,
        list = function() local out = {} for id, p in pairs(props) do out[#out + 1] = { id = id, model = p.model, rendered = H.now - p.born > 300 } end return out end,
    },
    vfx = { play = function(name, o) vfx[#vfx + 1] = { name = name, at = H.now, till = H.now + o.duration * 1000 } return #vfx end },
}
CrystalPalace.frameMs = 0
H.frameWaits()
function TriggerServerEvent(name, payload) sent[#sent + 1] = { name = name, payload = payload, at = H.now } return true end
CrystalPalace.sound = { play3D = function(f, at, o) clips[#clips + 1] = { file = f, at = H.now, pos = at, o = o } return "w" .. #clips end,
    destroy = function(h) local c = clips[tonumber(tostring(h):sub(2))] if c then c.stopped = H.now end end }
CrystalPalace.rocketClient = { ride = nil }
local T = {}
function T.run()
local RK, PAD, SH = CrystalPalace.rocket, CrystalPalace.launchpad, CrystalPalace.ship
local results = {}
local function check(name, cond, detail)
    if type(detail) == "table" then
        local parts = {}
        for k, v in pairs(detail) do parts[#parts + 1] = tostring(k) .. "=" .. tostring(v) end
        table.sort(parts)
        detail = table.concat(parts, ", ")
    end
    results[#results + 1] = { name = name, ok = cond and true or false, detail = detail }
end
local P = RK.PAD
local function place(h, now)                                   -- where a ship is: its foot
    local way = h.way == "down" and "down" or "up"
    local s = h.way == "stand" and 0 or PAD.s(h, now)
    local p = RK.seen(way, s, h.aside)
    return { p.x, p.y, p.z }, s
end
local function far(a, b) return math.sqrt((a[1] - b[1]) ^ 2 + (a[2] - b[2]) ^ 2 + (a[3] - b[3]) ^ 2) end

-- 1. the reckoning alone: sequences of flights as the server makes them, a step every 50 ms, watched by a player who never looks away
local function play(flights, till, hear)
    local m = PAD.new()
    local w = { jump = 0, near = 1e9, noShip = {}, landed = 0, hurried = 0, stands = 0, steps = 0, two = 0, left = {}, home = {} }
    local was = {}
    local t = hear or 0.0
    while t < till do
        local list = {}
        for _, f in ipairs(flights) do if t >= f.book and t < (f.gone or f.T0 + RK.T1[f.dir] + 30.0) then list[#list + 1] = { key = f.key, dir = f.dir, T0 = f.T0 } end end
        PAD.step(m, t, list)
        w.steps = w.steps + 1
        local now = {}
        if m.stand then now[m.stand] = place(m.stand, t) w.stands = w.stands + 1 end
        for _, h in ipairs(m.air) do
            local at, s = place(h, t)
            if (h.way == "up" and s < RK.SEEN_S) or (h.way == "down" and s <= RK.SEEN_S) then now[h] = at end
        end
        local inSight = {}
        for h, at in pairs(now) do
            inSight[#inSight + 1] = at
            if was[h] then
                local d = far(at, was[h]) / 0.05
                if d > w.jump then w.jump, w.jumpAt = d, t end
            elseif w.steps > 1 and at[3] < 6000 then w.pop = (w.pop or 0) + 1 w.popAt = t end      -- a ship out of nowhere, low enough to be seen so
        end
        for h in pairs(was) do if not now[h] and was[h][3] < 6000 then w.pop = (w.pop or 0) + 1 w.popAt = t end end
        for i = 1, #inSight do for j = i + 1, #inSight do w.near = math.min(w.near, far(inSight[i], inSight[j])) end end
        for _, f in ipairs(flights) do
            if f.dir == "up" and not f.gone and math.abs(t - (f.T0 - 1.0)) < 0.026 and not w.left[f.key] and t >= f.book then
                w.left[f.key] = m.stand ~= nil and m.stand.key == f.key and "ready" or "no ship"
            end
            if f.dir == "down" and math.abs(t - (f.T0 + RK.T1.down + 0.5)) < 0.026 then w.home[f.key] = m.stand ~= nil and "down" or "not down" end
        end
        was = now
        t = t + 0.05
    end
    w.m = m
    return w
end
local function B(key, dir, book, more) local f = { key = key, dir = dir, book = book, T0 = book + (dir == "up" and 20.0 or 16.0) } for k, v in pairs(more or {}) do f[k] = v end return f end
local CASES = {
    { "one leaves", { B("a", "up", 10) }, 260 },
    { "one comes home", { B("a", "down", 10) }, 260 },
    { "one leaves, one comes home a minute later", { B("a", "up", 10), B("b", "down", 75) }, 400 },
    { "one comes home, and one leaves while it is on its way", { B("a", "down", 10), B("b", "up", 40) }, 400 },
    { "one comes home, one leaves as soon as it is down", { B("a", "down", 10), B("b", "up", 98) }, 400 },
    { "two leave, the second half a minute after the first", { B("a", "up", 10), B("b", "up", 62) }, 400 },
    { "two leave, the second as the next ship is on its way down", { B("a", "up", 10), B("b", "up", 120) }, 400 },
    { "one leaves, one comes home half a minute later, one leaves again", { B("a", "up", 10), B("b", "down", 60), B("c", "up", 100) }, 460 },
    { "two come home one after the other", { B("a", "down", 10), B("b", "down", 60) }, 400 },
    { "an hour of it", { B("a", "up", 10), B("b", "down", 200), B("c", "up", 420), B("d", "down", 470), B("e", "up", 700), B("f", "down", 900), B("g", "down", 1000), B("h", "up", 1200),
                         B("i", "up", 1500), B("j", "down", 1600) }, 3600 },
}
for _, c in ipairs(CASES) do
    local w = play(c[2], c[3])
    local ready, home = true, true
    for _, f in ipairs(c[2]) do
        if f.dir == "up" and w.left[f.key] ~= "ready" then ready = false end
        if f.dir == "down" and w.home[f.key] ~= "down" then home = false end
    end
    check("r45 launchpad: " .. c[1] .. ": a ship stands ready for whoever leaves, whoever comes home is down on time, no ship out of nowhere or into thin air, none through another, and "
        .. "one stands there at the end", ready and home and (w.pop or 0) == 0 and w.near > 60 and w.m.stand ~= nil and #w.m.air == 0, { ready = ready, home = home, pop = w.pop, popAt = w.popAt,
        near = w.near, stand = w.m.stand ~= nil, air = #w.m.air, jump = w.jump, jumpAt = w.jumpAt })
end
do
    local w = play({ B("a", "up", 10) }, 260)
    check("r45 launchpad: it moves as its way has it: never faster than 600 m a second", w.jump < 600 and w.jump > 300, { w.jump })
    w = play({ B("a", "up", 10, { gone = 22 }) }, 120)
    check("r45 launchpad: everybody gets out before the lift-off: the ship stays on the mount", w.m.stand ~= nil and w.m.stand.T == nil and w.stands == w.steps, { w.stands, w.steps })
    -- a player who comes to the server in the middle of it
    w = play({ B("a", "up", 10) }, 60, 45)
    check("r45 launchpad: who joins after the lift-off: the ship in the sky, the mount empty", w.m.stand == nil and #w.m.air == 2, { #w.m.air })
    w = play({ B("a", "up", 10) }, 300, 45)
    check("r45 launchpad: ... and the next one comes down for them too", w.m.stand ~= nil and #w.m.air == 0)
    w = play({ B("a", "down", 10) }, 200, 80)
    check("r45 launchpad: who joins as one comes down: it lands for them", w.m.stand ~= nil and w.home.a == "down")
end

-- 2. on the screen
local function unix() return U0 + H.now / 1000 end
local function deliver(list, stands) for _, fn in ipairs(H.net["crystal_palace:rocket:flights"] or {}) do fn({ list = list, now = unix(), stands = stands }) end end
local function byModel(pat) local out = {} for id, p in pairs(props) do if p.model:find(pat, 1, true) then p.id = id out[#out + 1] = p end end return out end
local function count() local n = 0 for _ in pairs(props) do n = n + 1 end return n end
local fi, DTS = 0, { 16, 17, 16, 33, 16, 21, 50, 16, 17, 28 }
local function pass(ms, each) local t1 = H.now + ms while H.now < t1 do fi = fi + 1 H.frame(DTS[fi % 10 + 1]) if each then each() end end end
local SHIP = "ship\\orbital_air.ent"
local function onMount(p) return p ~= nil and math.abs(p.set.x - P.x) < 0.01 and math.abs(p.set.y - P.y) < 0.01 and math.abs(p.set.z - P.z) < 0.01 end
pass(1500)
check("r45 launchpad: the server is asked which flights there are; until it says, nothing is drawn", sent[1] and sent[1].name == "crystal_palace:rocket:flights?" and count() == 0)
deliver({}, true)
pass(1500)
local b = byModel(SHIP)[1]
check("r45 launchpad: at NCX's terminal the ship stands on the mount, its foot in it, on its legs, its lamps lit, vapour coming off it, its engines off", b and math.abs(b.set.x - P.x) < 0.01
    and math.abs(b.set.y - P.y) < 0.01 and math.abs(b.set.z - P.z) < 0.01 and count() == 4 and #byModel("orbital_air_legs") == 1 and #byModel("orbital_air_lamps") == 1 and #byModel("orbital_air_idle") == 1,
    { n = count(), z = b and b.set.z })
local moves = b.moved
pass(3000)
check("r45 launchpad: ... and is left alone there (it is put once, not every frame)", byModel(SHIP)[1].moved == moves and H.find("launchpad: ship %d+ is in sight, 2%d%d m off: on the mount") ~= nil
    and H.find("ship: the ship on the mount %(ship %d+%): body drawn after %d+ ms, idle drawn after %d+ ms, lamps drawn after %d+ ms, legs drawn after %d+ ms") ~= nil, { b.moved, moves })
local T1 = unix() + 20
deliver({ { key = "up-77", dir = "up", T0 = T1 } }, true)
pass(13000)
check("r45 launchpad: a flight has been booked: its engines are kept ready out of sight", #byModel("orbital_air_fire") == 1 and byModel("orbital_air_fire")[1].set.z == -3000 and onMount(byModel(SHIP)[1]))
local w = { n = 0, last = nil, step = 0, fireAt = nil, apart = 0, trailAt = nil, cloudsAt = nil, top = 0, ids = {}, flame = 0 }
pass(20000 - 13000 + 61000, function()
    local t = unix() - T1
    local s = byModel(SHIP)[1]
    if not s then return end
    w.n = w.n + 1
    w.ids[s.id] = true
    w.top = math.max(w.top, s.set.z)
    if w.last then w.step = math.max(w.step, far({ s.set.x, s.set.y, s.set.z }, w.last)) end
    w.last = { s.set.x, s.set.y, s.set.z }
    local f, tr = byModel("orbital_air_fire")[1], byModel("orbital_air_trail")[1]
    if f and f.set.z == s.set.z then w.fireAt = w.fireAt or t end
    -- our own flames carry their light: out of sight (not only inside the hull) until the engines burn
    local fl = byModel("orbital_air_flame")[1]
    if fl and fl.set.z > -2900 then w.glowAt = w.glowAt or t elseif t > -1.0 and t < 31.0 then w.dark = (w.dark or 0) + 1 end
    if tr then w.trailAt = w.trailAt or t end
    if #byModel("mount_smoke") > 0 then w.cloudsAt = w.cloudsAt or t end
    for _, q in ipairs(byModel("crystal_palace\\ship")) do
        if not q.model:find("mount_smoke", 1, true) and not q.model:find("flame", 1, true) and q.set.z > -2900 and far({ q.set.x, q.set.y, q.set.z }, w.last) > 0.001 then w.apart = w.apart + 1 end
    end
end)
local kinds = 0
for _ in pairs(w.ids) do kinds = kinds + 1 end
check(("r45 launchpad: the lift-off from the terminal: the very ship that stood there goes up (%d frames), to %.0f m, nothing of it left behind, no step over %.0f m a frame"):format(w.n, w.top, w.step),
    kinds == 1 and w.n > 2500 and w.top > 9000 and w.apart == 0 and w.step < 32, w)
check("r45 launchpad: clouds round the mount as the engines start, their flames from two seconds before the lift-off, the trail once it is off the ground",
    w.cloudsAt and math.abs(w.cloudsAt + 3.0) < 0.1 and w.fireAt and w.fireAt > -2.6 and w.fireAt < -1.5 and w.trailAt and w.trailAt > 3 and w.trailAt < 9, w)
check("r45 launchpad: nothing glows in the ship before its engines start", w.glowAt and w.glowAt > -3.1 and w.glowAt < -1.5 and not w.dark, { glowAt = w.glowAt, dark = w.dark })
local c = clips[#clips]
check("r45 launchpad: the roar comes from the mount, a moment late (260 m at 343 m a second)", c and c.file == "audio/rocket_launch.mp3" and math.abs(c.pos.x - P.x) < 1e-6
    and math.abs((c.at / 1000 + U0 - T1) - (-3.4 + 0.78)) < 0.1 and c.o.maxDistance > 3000, c and { c.file, c.at / 1000 + U0 - T1 })
pass(3500)
check("r45 launchpad: out of sight only its trail is left; and high up, a spark, the next ship shows", props[next(w.ids)] == nil and #byModel("orbital_air_trail") == 1 and #byModel(SHIP) == 1
    and byModel(SHIP)[1].set.z > 9000, { #byModel(SHIP), #byModel("orbital_air_trail"), count() })
pass(9000)
check("r45 launchpad: ... and then that is gone; the mount is empty", #byModel(SHIP) == 1 and byModel(SHIP)[1].set.z > 5000 and #byModel("orbital_air_trail") == 0, { count() })
w = { n = 0, brakeAt = nil, clouds = nil, last = nil, step = 0 }
pass(64000, function()
    local s = byModel(SHIP)[1]
    if not s then return end
    w.n = w.n + 1
    if w.last then w.step = math.max(w.step, far({ s.set.x, s.set.y, s.set.z }, w.last)) end
    w.last = { s.set.x, s.set.y, s.set.z }
    local t = PAD.NEXT_S - (unix() - T1)
    local f = byModel("orbital_air_brake")[1]
    if f and f.set.z == s.set.z then w.brakeAt = w.brakeAt or t end
    if #byModel("mount_smoke") > 0 then w.clouds = w.clouds or t end
end)
b = byModel(SHIP)[1]
check("r45 launchpad: two minutes after it the next ship comes down on its landing flames and stands there", b and math.abs(b.set.x - P.x) < 0.01 and math.abs(b.set.z - P.z) < 0.01 and w.n > 2000
    and w.brakeAt and w.brakeAt > 17 and w.brakeAt < 19 and w.step < 32 and #byModel("orbital_air_brake") == 0 and #byModel("orbital_air_idle") == 1 and w.clouds and w.clouds < 7.1, w)

-- 3. from further off
body.x, body.y = P.x + 3000.0, P.y + 2500.0                     -- 3.9 km: no ship on the mount for this player
pass(1500)
check("r45 launchpad: 3.9 km off the ship on the mount is not drawn", #byModel(SHIP) == 0, { count() })
T1 = unix() + 20
deliver({ { key = "up-78", dir = "up", T0 = T1 } }, true)
pass(8000)
check("r45 launchpad: ... but it is there in time for its lift-off", #byModel(SHIP) == 1 and onMount(byModel(SHIP)[1]))
local v0 = #vfx
pass(30000)
b = byModel(SHIP)[1]
c = clips[#clips]
check("r45 launchpad: ... and the launch is seen from there, and heard: eleven seconds late, lower; the smaller smoke is not played so far off", b and b.set.z > 700 and c.file == "audio/rocket_launch.mp3"
    and math.abs((c.at / 1000 + U0 - T1) - (-3.4 + 3905 / 343)) < 0.2 and c.o.volume < 0.5 and c.o.maxDistance > 5000 and #vfx == v0, { z = b and b.set.z, late = c.at / 1000 + U0 - T1, vfx = #vfx - v0 })
body.x, body.y = -15000.0, 10480.0                              -- at the palace
pass(1500)
check("r45 launchpad: at the palace nothing of it is drawn", count() == 0, { count() })
body.x, body.y = -3564.8, 384.0
pass(1500)
check("r45 launchpad: back in the terminal: the ship in the sky again", #byModel(SHIP) == 1 and byModel(SHIP)[1].set.z > 900)
-- 4. a player who flies sees their own ship only
CrystalPalace.rocketClient.ride = { key = "up-78" }
pass(1500)
check("r45 launchpad: in the rocket oneself: none of these", #byModel("orbital_air") == 0, { count() })
CrystalPalace.rocketClient.ride = nil
pass(150000)
check("r45 launchpad: afterwards a ship stands there again", #byModel(SHIP) == 1 and onMount(byModel(SHIP)[1]))
deliver({}, false)
pass(60000)
check("r45 launchpad: a server that shows none (config rocket.seen = false): nothing", count() == 0, { count() })
deliver({}, true)
pass(1500)
H.command("cp_launchpad", nil, {})
H.command("cp_ship", nil, {})
pass(50)
check("r45 launchpad: /cp_launchpad and /cp_ship print the state", H.find("launchpad: 1%.0%.0: on; 0 flight%(s%) known; a ship on the mount; %d+ ship%(s%) seen") ~= nil and H.find("ship: ship %d+, the ship on the mount: in sight at %-3832 381 41: body: drawn") ~= nil)
TriggerEvent("onClientResourceStop", "crystal_palace")
pass(100)
check("r45 launchpad: the resource stopping takes everything away", count() == 0)
check("r45 launchpad: no Lua errors, nothing refused", (H.errors or 0) == 0 and H.find("failed") == nil, { H.errors, H.find("failed") and select(2, H.find("failed")) })
return results
end
return T
