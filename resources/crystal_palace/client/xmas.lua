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
-- The props come out when the player is within NEAR_M of the tree; beyond FAR_M they are parked (or removed when the
-- resource stops).
-- r36 (0.31.0; the owner: "DEBUG WHETHER THE TRAIN SPAWNING AND DESPAWNING THE ENTITIES IS GIVING LAG TO OTHER AREAS
-- OF SPAWNING OR NOT OR OVERLOADING"): r29 made all 14 props each time a player came within 90 m and removed them at
-- 110 m -- a load and a spawn of 14 entities for the game every time (the Sky Port's arrivals walk past it), each
-- failing for good while the world was still loading at a join (world_unavailable: a car missing until they left and
-- came back) -- and moved 10 of them every 30 ms (~330 moves a second) wherever the player stood within 110 m. Now:
--   * the props are made once and kept: going away PARKS them 3 km east in space (no entity removed or made again;
--     the glows and the lamp switched off) and coming back puts them on the track; they are removed only after
--     POOL_FREE_MS away (or when the resource stops);
--   * a prop the game would not make yet (world_unavailable) is made again every RETRY_MS while near;
--   * the cars and the lamp move every STEP_MS within FINE_M of the tree (every STEP_FAR_MS further), the strands
--     (which turn a few degrees a second) STRAND_MS or more apart: ~260 moves a second close by, ~170 from the deck's
--     far side (r29: ~330 anywhere within 110 m);
--   * /cp_xmas off parks the train in this game (and keeps it parked: to see whether it costs anything), /cp_xmas on
--     lets it out again;
--   * what it costs is measured and logged: the making (ms), each step (average and worst, ms), the moves a second,
--     the parking and the props alive -- in the out and in lines, the summary every SUMMARY_MS and /cp_xmas.
-- Logged as "[crystal_palace] xmas: ..." in the game's Open77 log: the props made, parked and removed and why, the
-- clock (the server's or, while it has not answered, the game's own), every failure (at most once a minute each), a
-- summary every SUMMARY_MS while near. /cp_xmas prints the state.
-- r36.4 (0.31.3): the owner (2026-12-02): low fps and "super hard stutters". The glows' show was not free: Open77 makes
-- a light prop's entity again for every change of its light (despawn, spawn) -- the owner's log of the Sky Deck had 3650
-- light entities made in 35 minutes, 160 a minute, each a load and a spawn for his game, each one Open77's "entity traffic
-- hitch". Now the four glows and the lamp are lit once and never switched (on or off: a parked one is 3 km out in space
-- and lights nothing there), and the props move a little less often (the cars and the lamp every 33 ms close by, 66 ms
-- further; the strands every 100 ms). The summary says how many light changes were spared.
local VERSION = "0.31.3"
local NEAR_M, FAR_M = 90.0, 110.0
local SCAN_MS = 500
local STEP_MS = 33                 -- the train and the lamp move this often within FINE_M (every other frame at 60)
local STEP_FAR_MS = 66             -- ... and this often further away
local FINE_M = 40.0
local STRAND_MS = 100              -- the strands turn 6..11 degrees a second: moved at most this often (r36.4: was 50)
local RETRY_MS = 2000              -- a prop the game would not make yet: tried again this often while near
local POOL_PARK = 3000.0           -- parked this far east of the tree (out in space)
local POOL_FREE_MS = 600000        -- parked this long: removed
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
local XM = { near = false, parked = false, cars = {}, strands = {}, glows = {}, lamp = nil,
             stats = { made = 0, removed = 0, failed = 0, moves = 0, switches = 0, parks = 0, reuses = 0, retries = 0,
                       steps = 0, stepMs = 0.0, stepMax = 0.0, winMoves = 0, winSince = 0, makeMs = 0.0, parkMs = 0.0 },
             show = nil, source = nil }
CrystalPalace.xmas = XM

-- a fine clock for the costs (ms, fractions where the game's monotonic clock has them)
local function fineMs()
    if type(Open77) == "table" and type(Open77.time) == "table" and type(Open77.time.monotonic) == "function" then
        local ok, t = pcall(Open77.time.monotonic)
        if ok and type(t) == "number" then return t * 1000.0 end
    end
    return nowMs() + 0.0
end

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

-- each prop, made where it belongs at T (the ones the game would not make yet are made by retry)
local function makeCar(k, T)
    local x, y, z, yaw = XM.carAt(k, T)
    XM.cars[k] = make({ model = X.train[k].model, position = { x = x, y = y, z = z }, yaw = yaw, collision = false }, "car " .. k)
    return XM.cars[k]
end
local function makeStrand(i, T)
    local s = X.strands[i]
    local spin = SPIN[s.color] or 8.0
    local id = make({ model = s.model, position = { x = X.x, y = X.y, z = X.floor }, yaw = (spin * T) % 360, collision = false },
                    s.color .. " strand")
    XM.strands[i] = { id = id, def = s, spin = spin }
    return id
end
local function makeGlow(i)
    local g = X.glows[i]
    local light = { color = { x = g.rgb[1], y = g.rgb[2], z = g.rgb[3] }, intensity = 160.0, radius = 7.0, spot = false,
                    enabled = true }
    local id = make({ kind = "light", model = "light", position = { x = g.x, y = g.y, z = g.z }, light = light }, g.color .. " glow")
    XM.glows[i] = { id = id, def = g, light = light, on = true }
    return id
end
local function makeLamp(T)
    local lx, ly, lz = XM.lampAt(T)
    XM.lampLight = { color = LAMP.color, intensity = LAMP.intensity, radius = LAMP.radius, spot = false, enabled = true }
    XM.lamp = make({ kind = "light", model = "light", position = { x = lx, y = ly, z = lz }, light = XM.lampLight }, "the lamp")
    return XM.lamp
end

local function alive()
    local n = 0
    for _, id in pairs(XM.cars) do if id then n = n + 1 end end
    for _, s in pairs(XM.strands) do if s.id then n = n + 1 end end
    for _, g in pairs(XM.glows) do if g.id then n = n + 1 end end
    if XM.lamp then n = n + 1 end
    return n
end
local function wanted() return #X.train + #X.strands + #X.glows + 1 end

-- the props a game would not make yet (world_unavailable at a join): made again
local function retry(T)
    local n = 0
    for k = 1, #X.train do if not XM.cars[k] then if makeCar(k, T) then n = n + 1 end end end
    for i = 1, #X.strands do if not (XM.strands[i] and XM.strands[i].id) then if makeStrand(i, T) then n = n + 1 end end end
    for i = 1, #X.glows do if not (XM.glows[i] and XM.glows[i].id) then if makeGlow(i) then n = n + 1 end end end
    if not XM.lamp then if makeLamp(T) then n = n + 1 end end
    if n > 0 then
        XM.stats.retries = XM.stats.retries + n
        log("made %d prop(s) the game had not made yet: %d of %d out", n, alive(), wanted())
    end
    return n
end

local function lampOn(on)
    if not XM.lamp or not XM.lampLight or XM.lampLight.enabled == on then return end
    XM.lampLight.enabled = on
    local ok, done, why = pcall(PR.update, XM.lamp, { light = XM.lampLight })
    if not ok or done == false then failed("switching the lamp", ok and why or done) end
end

-- r36: what the moving costs, measured over a window: steps, their average and worst time, moves a second
local function costLine()
    local st = XM.stats
    local secs = math.max(0.001, (nowMs() - (st.winSince or 0)) / 1000)
    return ("%d step(s), %.2f ms each on average (the worst %.2f ms), %.0f moves a second"):format(st.steps,
        st.steps > 0 and st.stepMs / st.steps or 0, st.stepMax, st.winMoves / secs)
end
local function costReset()
    local st = XM.stats
    st.steps, st.stepMs, st.stepMax, st.winMoves, st.winSince = 0, 0.0, 0.0, 0, nowMs()
end

local step
local function comeOut(why)
    local T, server = clockT()
    XM.source = server and "the server's clock" or "this game's own clock"
    local t0 = fineMs()
    if XM.parked then
        -- r36: the parked props, back on the track: nothing made (r36.4: the glows and the lamp were never switched off)
        XM.parked = false
        XM.near, XM.cameAt, XM.lastSummary, XM.retryAt = true, nowMs(), nowMs(), nowMs()
        costReset()
        step(true)
        XM.stats.reuses = XM.stats.reuses + 1
        local ms = fineMs() - t0
        log("the train is out again (%s): its %d parked props back on the track in %.1f ms (nothing made) on %s; T %.1f",
            why, alive(), ms, XM.source, T)
        if alive() < wanted() then retry(T) end
        return
    end
    for k = 1, #X.train do makeCar(k, T) end
    for i = 1, #X.strands do makeStrand(i, T) end
    for i = 1, #X.glows do makeGlow(i) end
    makeLamp(T)
    local ms = fineMs() - t0
    XM.stats.makeMs = ms
    XM.near, XM.cameAt, XM.lastSummary, XM.retryAt = true, nowMs(), nowMs(), nowMs()
    costReset()
    log("the train is out (%s): %d of %d props made (%d cars, %d strands, %d glows, the lamp) in %.1f ms on %s; T %.1f", why,
        alive(), wanted(), #X.train, #X.strands, #X.glows, ms, XM.source, T)
end

--- r36: away from the tree: every prop parked POOL_PARK m east, nothing removed (r36.4: the glows and the lamp left lit:
--- switching a light makes its entity again)
local function park(why)
    local t0 = fineMs()
    local px, py, pz = X.x + POOL_PARK, X.y, X.floor
    local n = 0
    for k, id in pairs(XM.cars) do if id and place(id, px, py, pz, 0, "car " .. k) then n = n + 1 end end
    for _, s in pairs(XM.strands) do if s.id and place(s.id, px, py, pz, 0, s.def.color .. " strand") then n = n + 1 end end
    for _, g in pairs(XM.glows) do if g.id and place(g.id, px, py, pz, 0, g.def.color .. " glow") then n = n + 1 end end
    if XM.lamp and place(XM.lamp, px, py, pz, 0, "the lamp") then n = n + 1 end
    XM.near, XM.parked, XM.parkedAt = false, true, nowMs()
    XM.stats.parks = XM.stats.parks + 1
    XM.stats.parkMs = fineMs() - t0
    log("the train is parked (%s): %d of %d props parked %.0f m east in %.1f ms (removed after %.0f min away)", why, n, alive(),
        POOL_PARK, XM.stats.parkMs, POOL_FREE_MS / 60000)
end

local function goIn(why)
    local n = 0
    for k, id in pairs(XM.cars) do drop(id, "car " .. k) n = n + 1 end
    for _, s in pairs(XM.strands) do if s.id then drop(s.id, s.def.color .. " strand") n = n + 1 end end
    for _, g in pairs(XM.glows) do if g.id then drop(g.id, g.def.color .. " glow") n = n + 1 end end
    if XM.lamp then drop(XM.lamp, "the lamp") n = n + 1 end
    XM.cars, XM.strands, XM.glows, XM.lamp, XM.near, XM.parked = {}, {}, {}, nil, false, false
    log("the train is in (%s): %d props removed", why, n)
end

local strandAt = 0
step = function(all)
    local t0 = fineMs()
    local m0 = XM.stats.moves
    local T, server = clockT()
    local src = server and "the server's clock" or "this game's own clock"
    if src ~= XM.source then
        log("the train now runs on %s", src)
        XM.source = src
    end
    for k, id in pairs(XM.cars) do
        if id then
            local x, y, z, yaw = XM.carAt(k, T)
            place(id, x, y, z, yaw, "car " .. k)
        end
    end
    if all or nowMs() - strandAt >= STRAND_MS then
        strandAt = nowMs()
        for _, s in pairs(XM.strands) do
            if s.id then place(s.id, X.x, X.y, X.floor, (s.spin * T) % 360, s.def.color .. " strand") end
        end
        if all then
            for _, g in pairs(XM.glows) do
                if g.id then place(g.id, g.def.x, g.def.y, g.def.z, 0, g.def.color .. " glow") end
            end
        end
    end
    if XM.lamp then
        local lx, ly, lz = XM.lampAt(T)
        place(XM.lamp, lx, ly, lz, 0, "the lamp")
    end
    -- r36.4: the glows stay lit: each switch made the light's entity again (counted, not done)
    local lit, phase = XM.showAt(T)
    if phase ~= XM.show then XM.show = phase end
    for i = 1, #XM.glows do
        local g = XM.glows[i]
        if g and g.want ~= lit[i] then
            if g.want ~= nil then XM.stats.spared = (XM.stats.spared or 0) + 1 end
            g.want = lit[i]
        end
    end
    local st = XM.stats
    local ms = fineMs() - t0
    st.steps, st.stepMs = st.steps + 1, st.stepMs + ms
    if ms > st.stepMax then st.stepMax = ms end
    st.winMoves = st.winMoves + (st.moves - m0)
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
    local st = XM.stats
    return ("%s; %s; the locomotive at %.1f %.1f (lap %.1f s); glows: %s; props made %d, removed %d, failed %d, moves %d, "
        .. "switches %d (r36.4: %d light change(s) spared -- each would have made a light entity again); r36: %d of %d alive, "
        .. "made in %.1f ms, parked %d time(s) (%.1f ms), back from the park %d, made again %d; %s"):format(XM.near and
        "near the tree" or (XM.parked and "away from the tree (parked)" or "away from the tree"),
        server and "the server's clock" or "this game's own clock", x, y, CIRC / X.speed,
        XM.show or "-", st.made, st.removed, st.failed, st.moves, st.switches, st.spared or 0, alive(), wanted(), st.makeMs,
        st.parks, st.parkMs, st.reuses, st.retries, costLine())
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
            if XM.off then d = math.huge end            -- r36: /cp_xmas off -- as if far away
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
                log("leaving: %s", costLine())
                park(XM.off and "/cp_xmas off" or ("the player went %.0f m away"):format(d))
                if CLK then CLK.want("xmas", false) end
            elseif not XM.near and d > NEAR_M then
                waitedFrom = nil
                if XM.parked and nowMs() - (XM.parkedAt or 0) >= POOL_FREE_MS then
                    goIn(("parked for %.0f min"):format((nowMs() - XM.parkedAt) / 60000))
                end
            end
            if XM.near then
                local t0 = nowMs()
                local every = d <= FINE_M and STEP_MS or STEP_FAR_MS
                while XM.near and nowMs() - t0 < SCAN_MS do
                    if nowMs() - lastStep >= every then
                        lastStep = nowMs()
                        step()
                    end
                    Wait(CrystalPalace.frameMs or 0)
                end
                if alive() < wanted() and nowMs() - (XM.retryAt or 0) >= RETRY_MS then
                    XM.retryAt = nowMs()
                    retry(clockT())
                end
                if nowMs() - (XM.lastSummary or 0) >= SUMMARY_MS then
                    XM.lastSummary = nowMs()
                    log("summary: %s", XM.describe())
                    costReset()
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
    if XM.near or XM.parked then goIn("the resource stopped") end
    if CLK then CLK.want("xmas", false) end
end)

RegisterCommand("cp_xmas", function(_, args)
    if not X then log("no Christmas tree in this build") return end
    local a = type(args) == "table" and tostring(args[1] or ""):lower() or ""
    if a == "off" then
        XM.off = true
        log("/cp_xmas off: the train parks and stays parked in this game (/cp_xmas on lets it out again)")
    elseif a == "on" then
        XM.off = false
        log("/cp_xmas on: the train comes out again near the tree")
    end
    log("%s%s", XM.describe(), XM.off and " (off)" or "")
end, false)
