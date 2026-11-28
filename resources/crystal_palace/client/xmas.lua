-- Crystal Palace (client): the Sky Deck's Christmas tree, alive (r29).
--
-- The tree, its presents, the dais, the track and the warm-white lights are the world's (the crystal_palace_xmas
-- package). What moves is each game's own props, all of it from the server's clock (client/clock.lua), so every player
-- sees the same thing at the same moment:
--   * the red train -- the locomotive, the tender, a gondola of presents, a coach with lit windows and a caboose -- running
--     counter-clockwise round the track (layout.xmas: speed m/s, a lap of 2 pi trackR), each car tangent to the circle at
--     its middle, a warm lamp moving with the locomotive's front;
--   * the four coloured strands of lights (red, green, blue, gold), each turning slowly about the tree (its spiral rises
--     or falls round the tree: a turn is the one cheap change a live prop takes);
--   * four coloured glows inside the tree (light props) switched in a 24 s show: all on, a chase, pairs -- switching a
--     light's `enabled` is written in place (no respawn).
-- The props exist only while the player is within NEAR_M of the tree; they go beyond FAR_M (or when the resource stops).
-- Logged as "[crystal_palace] xmas: ..." in the game's Open77 log: the props made and removed and why, the clock (the
-- server's or, while it has not answered, the game's own), every failure (at most once a minute each), a summary every
-- SUMMARY_MS while near. /cp_xmas prints the state.
local VERSION = "0.24.0"
local NEAR_M, FAR_M = 90.0, 110.0
local SCAN_MS = 500
local STEP_MS = 30                 -- the train and the lamp move this often while near (every other frame at 60)
local CLOCK_WAIT_MS = 4000          -- no answer this long: the train runs on this game's own clock (moves to the server's)
local SUMMARY_MS = 120000
local EPOCH = 1790000000
local SPIN = { red = 9.0, green = -7.0, blue = 6.0, gold = -11.0 }   -- deg/s each coloured strand turns about the tree
local SHOW_S = 24.0
local LAMP = { color = { x = 1.0, y = 0.86, z = 0.6 }, intensity = 55.0, radius = 3.5, spot = false, enabled = true }

local layout = CrystalPalace and CrystalPalace.layout or {}
local X = layout.xmas
local PR = type(Open77) == "table" and Open77.props or nil
local CLK = CrystalPalace and CrystalPalace.clock

local function log(fmt, ...)
    local ok, line = pcall(string.format, fmt, ...)
    print("[crystal_palace] xmas: " .. (ok and line or tostring(fmt)))
end

local function nowMs()
    return math.floor(tonumber(GetGameTimer()) or 0)
end

local failNote = {}
local function failed(what, reason)
    local t = nowMs()
    if failNote[what] == nil or t - failNote[what] >= 60000 then
        failNote[what] = t
        log("%s failed: %s", what, tostring(reason))
    end
end

local available = type(PR) == "table" and type(PR.create) == "function" and type(PR.setTransform) == "function"
    and type(PR.remove) == "function"
local XM = { near = false, cars = {}, strands = {}, glows = {}, lamp = nil, stats = { made = 0, removed = 0, failed = 0,
             moves = 0, switches = 0 }, show = nil, source = nil }
CrystalPalace.xmas = XM

-- ------------------------------------------------------------------ where things are at T (seconds since EPOCH)
local CIRC = X and (2 * math.pi * X.trackR) or 1
--- car k (1 = the locomotive) at T: x, y, z, yaw (degrees, its front +x along the way it runs: counter-clockwise)
function XM.carAt(k, T)
    local d = (X.speed * T) % CIRC
    local back = 0.0
    for i = 1, k - 1 do back = back + X.train[i].length end
    local s = d - back - X.train[k].length / 2
    local th = s / X.trackR
    return X.x + X.trackR * math.cos(th), X.y + X.trackR * math.sin(th), X.railTop, (math.deg(th) + 90.0) % 360
end

--- the locomotive's lamp at T: a point ahead of its middle along its yaw, at the lamp's height
function XM.lampAt(T)
    local x, y, z, yaw = XM.carAt(1, T)
    local a = math.rad(yaw)
    return x + X.headlamp.forward * math.cos(a), y + X.headlamp.forward * math.sin(a), z + X.headlamp.up
end

--- the glows' show at T: which of the four are lit, and the phase's name
function XM.showAt(T)
    local t = T % SHOW_S
    if t < 8 then return { true, true, true, true }, "all" end
    if t < 16 then
        local k = math.floor((t - 8) / 0.5) % 4 + 1
        return { k == 1, k == 2, k == 3, k == 4 }, "chase"
    end
    local a = math.floor(t - 16) % 2 == 0
    return { a, not a, not a, a }, "pairs"
end

-- ------------------------------------------------------------------ props
local function make(opts, what)
    local ok, id, why = pcall(PR.create, opts)
    if not ok or not id then
        XM.stats.failed = XM.stats.failed + 1
        failed("making " .. what, ok and why or id)
        return nil
    end
    XM.stats.made = XM.stats.made + 1
    return id
end

local function place(id, x, y, z, yaw, what)
    local ok, done, why = pcall(PR.setTransform, id, { position = { x = x, y = y, z = z }, yaw = yaw })
    if not ok or done == false then
        failed("moving " .. what, ok and why or done)
        return false
    end
    XM.stats.moves = XM.stats.moves + 1
    return true
end

local function drop(id, what)
    if not id then return end
    local ok, done, why = pcall(PR.remove, id)
    if not ok or done == false then failed("removing " .. what, ok and why or done) return end
    XM.stats.removed = XM.stats.removed + 1
end

local function clockT()
    if CLK then
        local t, server = CLK.nowOrLocal()
        return t - EPOCH, server
    end
    return nowMs() / 1000, false
end

local function setGlow(i, on)
    local g = XM.glows[i]
    if not g or not g.id or g.on == on then return end
    g.light.enabled = on
    local ok, done, why = pcall(PR.update, g.id, { light = g.light })
    if not ok or done == false then
        failed("switching the " .. g.def.color .. " glow", ok and why or done)
        return
    end
    g.on = on
    XM.stats.switches = XM.stats.switches + 1
end

local function comeOut(why)
    local T, server = clockT()
    XM.source = server and "the server's clock" or "this game's own clock"
    local made, wanted = 0, 0
    for k, c in ipairs(X.train) do
        wanted = wanted + 1
        local x, y, z, yaw = XM.carAt(k, T)
        local id = make({ model = c.model, position = { x = x, y = y, z = z }, yaw = yaw, collision = false }, "car " .. k)
        XM.cars[k] = id
        if id then made = made + 1 end
    end
    for i, s in ipairs(X.strands) do
        wanted = wanted + 1
        local id = make({ model = s.model, position = { x = X.x, y = X.y, z = X.floor }, yaw = 0, collision = false },
                        s.color .. " strand")
        XM.strands[i] = { id = id, def = s, spin = SPIN[s.color] or 8.0 }
        if id then made = made + 1 end
    end
    for i, g in ipairs(X.glows) do
        wanted = wanted + 1
        local light = { color = { x = g.rgb[1], y = g.rgb[2], z = g.rgb[3] }, intensity = 160.0, radius = 7.0, spot = false,
                        enabled = true }
        local id = make({ kind = "light", model = "light", position = { x = g.x, y = g.y, z = g.z }, light = light },
                        g.color .. " glow")
        XM.glows[i] = { id = id, def = g, light = light, on = true }
        if id then made = made + 1 end
    end
    wanted = wanted + 1
    local lx, ly, lz = XM.lampAt(T)
    local lamp = { color = LAMP.color, intensity = LAMP.intensity, radius = LAMP.radius, spot = false, enabled = true }
    XM.lamp = make({ kind = "light", model = "light", position = { x = lx, y = ly, z = lz }, light = lamp }, "the lamp")
    if XM.lamp then made = made + 1 end
    XM.near, XM.cameAt, XM.lastSummary = true, nowMs(), nowMs()
    log("the train is out (%s): %d of %d props made (%d cars, %d strands, %d glows, the lamp) on %s; T %.1f", why, made, wanted,
        #X.train, #X.strands, #X.glows, XM.source, T)
end

local function goIn(why)
    local n = 0
    for k, id in pairs(XM.cars) do drop(id, "car " .. k) n = n + 1 end
    for _, s in pairs(XM.strands) do if s.id then drop(s.id, s.def.color .. " strand") n = n + 1 end end
    for _, g in pairs(XM.glows) do if g.id then drop(g.id, g.def.color .. " glow") n = n + 1 end end
    if XM.lamp then drop(XM.lamp, "the lamp") n = n + 1 end
    XM.cars, XM.strands, XM.glows, XM.lamp, XM.near = {}, {}, {}, nil, false
    log("the train is in (%s): %d props removed", why, n)
end

local function step()
    local T, server = clockT()
    local src = server and "the server's clock" or "this game's own clock"
    if src ~= XM.source then
        log("the train now runs on %s", src)
        XM.source = src
    end
    for k, id in pairs(XM.cars) do
        local x, y, z, yaw = XM.carAt(k, T)
        place(id, x, y, z, yaw, "car " .. k)
    end
    for _, s in pairs(XM.strands) do
        if s.id then place(s.id, X.x, X.y, X.floor, (s.spin * T) % 360, s.def.color .. " strand") end
    end
    if XM.lamp then
        local lx, ly, lz = XM.lampAt(T)
        place(XM.lamp, lx, ly, lz, 0, "the lamp")
    end
    local lit, phase = XM.showAt(T)
    if phase ~= XM.show then XM.show = phase end
    for i = 1, #XM.glows do setGlow(i, lit[i]) end
end

local function here()
    if type(Open77) ~= "table" or type(Open77.character) ~= "table" or type(Open77.character.position) ~= "function" then
        return nil
    end
    local ok, x, y, z = pcall(Open77.character.position)
    if ok and type(x) == "number" then return x, y, z end
    return nil
end

function XM.describe()
    local T, server = clockT()
    local x, y = XM.carAt(1, T)
    return ("%s; %s; the locomotive at %.1f %.1f (lap %.1f s); glows: %s; props made %d, removed %d, failed %d, moves %d, "
        .. "switches %d"):format(XM.near and "near the tree" or "away from the tree", server and "the server's clock" or
        "this game's own clock", x, y, CIRC / X.speed, XM.show or "-", XM.stats.made, XM.stats.removed, XM.stats.failed,
        XM.stats.moves, XM.stats.switches)
end

if not X then
    log("%s: this build's layout has no Christmas tree", VERSION)
elseif not available then
    log("%s: this game has no Open77 props (Open77.props.create / setTransform / remove): the train stays in", VERSION)
else
    log("%s: the Christmas tree at %.1f %.1f: a %d-car train round r %.1f at %.2f m/s, %d coloured strands, %d glows",
        VERSION, X.x, X.y, #X.train, X.trackR, X.speed, #X.strands, #X.glows)
    CreateThread(function()
        local waitedFrom = nil
        local lastStep = 0
        while not XM.stopped do
            local px, py, pz = here()
            local d = px and math.sqrt((px - X.x) ^ 2 + (py - X.y) ^ 2 + (pz - X.floor - 6.0) ^ 2) or math.huge
            if not XM.near and d <= NEAR_M then
                if CLK then CLK.want("xmas", true) end
                if CLK and not CLK.synced() then
                    waitedFrom = waitedFrom or nowMs()
                    if nowMs() - waitedFrom >= CLOCK_WAIT_MS then
                        log("the server has not answered for its clock in %d ms: the train comes out on this game's own",
                            nowMs() - waitedFrom)
                        comeOut("the player came near")
                        waitedFrom = nil
                    end
                else
                    comeOut("the player came near")
                    waitedFrom = nil
                end
            elseif XM.near and d > FAR_M then
                goIn(("the player went %.0f m away"):format(d))
                if CLK then CLK.want("xmas", false) end
            elseif not XM.near and d > NEAR_M then
                waitedFrom = nil
            end
            if XM.near then
                local t0 = nowMs()
                while XM.near and nowMs() - t0 < SCAN_MS do
                    if nowMs() - lastStep >= STEP_MS then
                        lastStep = nowMs()
                        step()
                    end
                    Wait(CrystalPalace.frameMs or 0)
                end
                if nowMs() - (XM.lastSummary or 0) >= SUMMARY_MS then
                    XM.lastSummary = nowMs()
                    log("summary: %s", XM.describe())
                end
            else
                Wait(SCAN_MS)
            end
        end
    end)
end

AddEventHandler("onResourceStop", function(name)
    if name ~= GetCurrentResourceName() then return end
    XM.stopped = true
    if XM.near then goIn("the resource stopped") end
    if CLK then CLK.want("xmas", false) end
end)

RegisterCommand("cp_xmas", function()
    if not X then log("no Christmas tree in this build") return end
    log("%s", XM.describe())
end, false)
