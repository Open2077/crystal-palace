-- crystal_palace client: r36.5's ray watch (client/vanilla.lua): the base game's trains on the city's NCART rails found by
-- rays across the rails (Open77.world.raycast: dynamic things only, naming what they hit) and the vehicle scan
-- (Open77.vehicles.adoptable: the engine's whole targeting search) run only when a ray finds a vehicle of the game's own
-- there; the check, the proof, the misses, the timed looks when the rays fail or are blind. Run by run_tests.py after
-- harness.lua and shared/station.lua, with shared/citycart_data.lua, shared/citycart.lua and client/vanilla.lua.
-- VANILLA_WATCH_MODE = "blind": the rays never see anything (the trains' physics not in the ray's groups, say).
--
-- The stand-ins behave as Open77's own code does: the ray answers { hit, position, distance, entity = { engineEntity (a
-- number), className, family, vehicleId | propId ... } } for the first thing it crosses; the scan answers the vehicles within
-- its radius (64 examined, the nearest 32) with engineEntity written "0x" and 16 hex digits, and refuses until the world
-- query's layout is proven (Open77.world.nearby). A vehicle is a body along its heading, 1.6 m each side of its middle line,
-- its middle 1.8 m over where it stands (the rails' path for a train). Every ray costs 30 microseconds on
-- Open77.time.monotonic, every scan 1.2 ms (or what the test says: a crowd's 30 ms).
local MODE = VANILLA_WATCH_MODE or "sees"
local sent, scans, rays, released, offered, nearbys, zeroWaits = {}, {}, {}, {}, {}, {}, 0
local cars, order = {}, {}
local layoutProven = false
local MONO, RAY_COST, SCAN_COST = 1000.0, 0.00003, 0.0012
local POS = { x = 0.0, y = 0.0, z = 0.0 }
local rayFail = nil
local function key(n) return ("0x%016X"):format(n) end
local function car(n, record, at, extra)
    local c = { key = key(n), n = n, record = record, className = "vehicleCarBaseObject", x = at.x, y = at.y, z = at.z,
                hx = at.hx or 1.0, hy = at.hy or 0.0, len = 4.5, offer = true }
    for k, v in pairs(extra or {}) do c[k] = v end
    if not cars[c.key] then order[#order + 1] = c.key end
    cars[c.key] = c
    return c
end
local function gone(k)
    cars[k] = nil
    for i, x in ipairs(order) do if x == k then table.remove(order, i) break end end
end
local function dist3(c) return math.sqrt((c.x - POS.x) ^ 2 + (c.y - POS.y) ^ 2 + (c.z - POS.z) ^ 2) end
local function pointSeg(px, py, pz, a, b)
    local dx, dy, dz = b.x - a.x, b.y - a.y, b.z - a.z
    local L2 = dx * dx + dy * dy + dz * dz
    local t = L2 > 0 and ((px - a.x) * dx + (py - a.y) * dy + (pz - a.z) * dz) / L2 or 0.0
    t = math.max(0.0, math.min(1.0, t))
    local qx, qy, qz = a.x + dx * t, a.y + dy * t, a.z + dz * t
    return math.sqrt((px - qx) ^ 2 + (py - qy) ^ 2 + (pz - qz) ^ 2), t, qx, qy, qz
end

Open77 = {
    character = { position = function() return POS.x, POS.y, POS.z end },
    time = { monotonic = function() return MONO end },
    hud = { setVisible = function() return true end },
    input = { setActionBlocked = function() return true end },
    world = {
        setDeviceInteractionEnabled = function() return true end,
        clearDeviceInteraction = function() return true end,
        nearby = function(radius)
            nearbys[#nearbys + 1] = { radius = radius, at = H.now }
            layoutProven = true
            return {}
        end,
        raycast = function(a, b, o)
            rays[#rays + 1] = { a = a, b = b, o = o, at = H.now }
            MONO = MONO + RAY_COST
            if rayFail then return nil, rayFail end
            if MODE == "blind" then return { hit = false } end
            local best
            for _, k in ipairs(order) do
                local c = cars[k]
                local half = c.len / 2
                local s = -half
                while s <= half do
                    local d, t, qx, qy, qz = pointSeg(c.x + c.hx * s, c.y + c.hy * s, c.z + 1.8, a, b)
                    if d <= 1.6 and (best == nil or t < best.t) then best = { t = t, c = c, q = { x = qx, y = qy, z = qz } } end
                    s = s + 1.0
                end
            end
            if not best then return { hit = false } end
            local c = best.c
            local L = math.sqrt((b.x - a.x) ^ 2 + (b.y - a.y) ^ 2 + (b.z - a.z) ^ 2)
            return { hit = true, position = best.q, distance = best.t * L, material = "metal_painted",
                     entity = { engineEntity = c.n, className = c.className, family = c.family or "vehicle",
                                kind = c.kind or "trafficVehicle", position = { x = c.x, y = c.y, z = c.z }, distance = dist3(c),
                                vehicleId = c.vehicleId, propId = c.propId } }
        end,
    },
    vehicles = {
        adoptable = function(o)
            scans[#scans + 1] = { radius = o.radius, limit = o.limit, at = H.now }
            MONO = MONO + SCAN_COST
            if not layoutProven then return nil, "world_query_layout_unknown" end
            local out, examined = {}, 0
            for _, k in ipairs(order) do
                local c = cars[k]
                if c.offer and not c.vehicleId and not c.propId and dist3(c) <= o.radius then
                    if examined >= 64 then break end
                    examined = examined + 1
                    out[#out + 1] = { engineEntity = c.key, record = c.record, recordId = "0x0", distance = dist3(c), speed = 20,
                                      speedKph = 72 }
                    offered[c.key] = H.now
                end
            end
            table.sort(out, function(p, q) return p.distance < q.distance end)
            while #out > math.min(o.limit, 32) do table.remove(out) end
            return out
        end,
        releaseAdopted = function(id)
            if not offered[id] or H.now - offered[id] > 60000 then return false, "not_offered" end
            released[#released + 1] = { id = id, at = H.now }
            offered[id] = nil
            if not (cars[id] and cars[id].sticky) then gone(id) end
            return true
        end,
    },
}
function TriggerServerEvent(name, payload) sent[#sent + 1] = { name = name, payload = payload } return true end
-- the zero waits the watch makes between its rays (2 a frame)
local realWait = Wait
function Wait(ms)
    if (ms or 0) == 0 then zeroWaits = zeroWaits + 1 end
    return realWait(ms)
end

local T = {}
function T.run()
local results = {}
local function check(name, cond, detail) results[#results + 1] = { name = name, ok = cond and true or false, detail = detail } end
local function countReleased(k) local n = 0 for _, r in ipairs(released) do if r.id == k then n = n + 1 end end return n end
local CC = CrystalPalace.city
local LID = CC.order[1]
local L1 = CC.lines[LID]
local ONRAIL = { x = L1.P[1] + 20, y = L1.P[2] + 15, z = L1.P[3] }
local FAR, STATION = { x = 6000.0, y = -6000.0, z = 30.0 }, CrystalPalace.layout.points.skyport
--- a place on the line's path about `want` m from the player (horizontally), its heading: for a train standing there
local function onPath(want, len)
    local best, bs = nil, nil
    local s = 0.0
    while s < L1.L do
        local x, y = CC.pathAt(LID, s)
        local d = math.sqrt((x - POS.x) ^ 2 + (y - POS.y) ^ 2)
        if math.abs(d - want) < 1.0 and (best == nil or s < bs) then best, bs = d, s end
        s = s + 0.5
    end
    local x, y, z = CC.pathAt(LID, bs)
    local ax, ay = CC.pathAt(LID, bs - 2)
    local bx, by = CC.pathAt(LID, bs + 2)
    local h = math.sqrt((bx - ax) ^ 2 + (by - ay) ^ 2)
    return { x = x, y = y, z = z, hx = (bx - ax) / h, hy = (by - ay) / h, len = len }
end
--- the distance from a point to the nearest point of any line's path (horizontally), and that point's height
local function toPaths(x, y)
    local bd, bz = math.huge, nil
    for _, lid in ipairs(CC.order) do
        local P = CC.lines[lid].P
        for i = 1, #P // 3 do
            local d = (P[3 * i - 2] - x) ^ 2 + (P[3 * i - 1] - y) ^ 2
            if d < bd then bd, bz = d, P[3 * i] end
        end
    end
    return math.sqrt(bd), bz
end
local function raysSince(i0) return #rays - i0 end

POS = ONRAIL
if MODE == "blind" then
    -- ------------------------------------------------------------------------------------------------ rays that see nothing
    SCAN_COST = 0.030                                                 -- the checks in a crowd: 30 ms each
    H.run(H.now + 100)
    check("r36.5 watch (blind rays): watched for by the rays at the start", H.find("watched for along the city's NCART rails %(r36%.5%)") ~= nil)
    H.run(H.now + 43000)
    local gaps = {}
    for i = 2, #scans do gaps[#gaps + 1] = scans[i].at - scans[i - 1].at end
    check("r36.5 watch (blind rays): slow checks (30 ms: a crowd) stretch the check's interval -- 6 s, 9 s, then 12 s at most "
        .. "(r36.4: a look every 2.5 s, 5 s at most)",
        #gaps >= 3 and math.abs(gaps[1] - 9000) <= 250 and math.abs(gaps[2] - 12000) <= 250 and math.abs(gaps[3] - 12000) <= 250, gaps)
    SCAN_COST = 0.0012
    -- three trains, one after another, 50 m away on the rails: the checks find them, no ray did: three misses -- blind
    local misses = 0
    for n = 1, 3 do
        local at = onPath(50, 40)
        car(0xB100 + n, "Vehicle.av_public_train", at, { className = "vehicleAVBaseObject", len = at.len, hx = at.hx, hy = at.hy })
        H.run(H.now + 13000)
        if countReleased(key(0xB100 + n)) >= 1 then misses = misses + 1 end
    end
    check("r36.5 watch (blind rays): the checks still remove the trains the rays cannot see (each within a check's interval)",
        misses == 3, misses)
    check("r36.5 watch (blind rays): each such train is a miss (logged: the check, the train, how far, how many so far)",
        H.find("the check %(%d+ m%) found the base game's train Vehicle%.av_public_train %(0x000000000000B101%) %d+ m away that no ray had found %-%- a miss %(1 so far%)") ~= nil and
        H.find("a miss %(3 so far%)") ~= nil)
    check("r36.5 watch (blind rays): three misses and no train found first by a ray: the watch given up, the timed looks back "
        .. "(logged with why)",
        H.find("the ray watch given up %(the rays found none of the 3 trains the checks found close by: they do not see the base game's trains here%): back to the timed looks") ~= nil and
        H.find("never on the station: the timed looks %(the rays found none of the 3 trains") ~= nil)
    local r0, s0 = #rays, #scans
    local at = onPath(70, 40)
    car(0xB200, "Vehicle.av_public_train_b", at, { className = "vehicleAVBaseObject", len = at.len, hx = at.hx, hy = at.hy })
    H.run(H.now + 9000)
    check("r36.5 watch (blind rays): ... no more rays; the timed looks (a tick every 2.5 s) remove the next train",
        #rays == r0 and #scans - s0 >= 2 and countReleased(key(0xB200)) == 1, { rays = #rays - r0, scans = #scans - s0 })
    check("r36.5 watch (blind rays): no Lua errors", (H.errors or 0) == 0, H.errors)
    return results
end

-- ---------------------------------------------------------------------------------------------------- rays that see
H.run(H.now + 100)
local first = {}
for _, r in ipairs(rays) do if r.at == rays[1].at then first[#first + 1] = r end end
check("r36.5 watch: at the start, by a city NCART line: the rails watched by rays (logged: the spots, the rays, the check)",
    H.find("the base game's trains: watched for along the city's NCART rails %(r36%.5%): rays across the rails at %d+ spots %(every 15 m along the lines, the rails they share once; %d+ cells of 50 m%), those within 250 m of the player, 12 rays every 250 ms %(3 a frame%)") ~= nil and
    H.count("near the city's NCART rails %-%- watched for %(the rays%)") == 1)
check("r36.5 watch: 12 rays a tick, 3 a frame (a frame's wait between each three)", #first == 12 and zeroWaits >= 3, { #first, zeroWaits })
local okGeo, worst = true, nil
for _, r in ipairs(first) do
    local mx, my, mz = (r.a.x + r.b.x) / 2, (r.a.y + r.b.y) / 2, (r.a.z + r.b.z) / 2
    local d, pz = toPaths(mx, my)
    local len = math.sqrt((r.b.x - r.a.x) ^ 2 + (r.b.y - r.a.y) ^ 2)
    if d > 2.5 or math.abs(mz - (pz + 1.8)) > 0.6 or math.abs(len - 12.0) > 0.01 or r.a.z ~= r.b.z or r.o.static ~= false or
        r.o.entities ~= true then okGeo, worst = false, { d = d, dz = mz - pz, len = len } end
end
check("r36.5 watch: each ray goes across the rails: 6 m each side of a line's path, 1.8 m over it, level; dynamic things "
    .. "only, naming what it hits", okGeo, worst)
check("r36.5 watch: the check (one look nobody asked for) at once by the rails, 60 m", #scans == 1 and scans[1].radius == 60,
    #scans)
H.run(H.now + 6100)
check("r36.5 watch: nothing on the rails: no look but the check -- every 6 s until a ray finds a vehicle (r36.4: a look "
    .. "every 2.5 s)", #scans == 2 and math.abs(scans[2].at - scans[1].at - 6000) <= 250 and scans[2].radius == 150, #scans)
local mids, both = {}, 0
for _, r in ipairs(rays) do
    local k = ("%.1f:%.1f"):format((r.a.x + r.b.x) / 2, (r.a.y + r.b.y) / 2)
    local dir = r.a.x < r.b.x and 1 or 2
    mids[k] = mids[k] or {}
    mids[k][dir] = true
end
local nm = 0
for _, m in pairs(mids) do nm = nm + 1 if m[1] and m[2] then both = both + 1 end end
check("r36.5 watch: the rays go round every spot near the player in turn, each way in turn",
    nm >= 10 and both == nm and #rays >= 12 * 24, { spots = nm, bothWays = both, rays = #rays })

-- a base game train on the rails 120 m away: a ray finds it, the look it asks for removes it -- the watch proven
local at = onPath(120, 40)
car(0xA1, "Vehicle.av_public_train", at, { className = "vehicleAVBaseObject", len = at.len, hx = at.hx, hy = at.hy })
local s0 = #scans
H.run(H.now + 1600)
check("r36.5 watch: a base game train on the rails 120 m away: a ray finds it within the second, the look it asks for (as "
    .. "tight as the ray's distance: ~140 m) removes it",
    countReleased(key(0xA1)) == 1 and #scans == s0 + 1 and scans[#scans].radius >= 120 and scans[#scans].radius <= 165 and
    released[#released].at - (scans[s0] and scans[s0].at or 0) > 0, { released = countReleased(key(0xA1)), scans = #scans - s0,
    radius = scans[#scans] and scans[#scans].radius })
check("r36.5 watch: ... logged: the ray's vehicle (its class, its id, how far), the removal, the watch proven",
    H.find("a ray found a vehicle of the game's own on the rails 1[0-4]%d m away %(vehicleAVBaseObject, 0x00000000000000A1%): a look") ~= nil and
    H.find("the base game's train Vehicle%.av_public_train %(0x00000000000000A1%) %d+ m away, 72 km/h %(the %d+ m look%): removed from this game") ~= nil and
    H.find("the ray watch is proven %-%- a ray found the base game's train Vehicle%.av_public_train %(0x00000000000000A1%) %d+ m away before any look did, and the %d+ m look it asked for removed it %([%d.]+ ms%): a check every 120 s from now") ~= nil)

-- proven: a minute with nothing on the rails -- the rays only, no look at all
s0 = #scans
local r0 = #rays
H.run(H.now + 60000)
check("r36.5 watch: proven, a minute with nothing on the rails: no look at all (the check every 2 minutes), the rays go on",
    #scans == s0 and #rays - r0 >= 2800, { scans = #scans - s0, rays = #rays - r0 })
check("r36.5 watch: a line a minute: the rays and what they cost, what they found, the looks and the checks",
    H.find("the base game's trains %(the ray watch, proven%): the last minute: %d+ ray%(s%), [%d.]+ ms in all, the longest tick [%d.]+ ms; %d+ vehicle%(s%) found on the rails, %d+ look%(s%) they asked for, %d+ check%(s%) %(one every 120 s now%)") ~= nil)

-- a car on the rails (a level crossing): one look, no train: left alone, its rays ignored for a minute
at = onPath(70, 4.5)
car(0xC1, "Vehicle.v_standard2_archer_hella_player", at, { hx = at.hx, hy = at.hy })
s0 = #scans
H.run(H.now + 30000)
check("r36.5 watch: a car on the rails: one look -- no train: left alone, its rays ignored for a minute (logged)",
    #scans == s0 + 1 and countReleased(key(0xC1)) == 0 and
    H.find("the vehicle a ray found on the rails %(vehicleCarBaseObject, 0x00000000000000C1, %d+ m away%) is no train %(Vehicle%.v_standard2_archer_hella_player%): left alone, its rays ignored for 60 s") ~= nil,
    #scans - s0)
gone(key(0xC1))

-- a vehicle the look does not offer (the scan's 64 examined, say): its rays ignored 3 s (a train coming nearer gets a
-- tighter look), then 10 s, then a minute
at = onPath(50, 4.5)
car(0xC2, "Vehicle.v_sport1_quadra_turbo", at, { hx = at.hx, hy = at.hy, offer = false })
s0 = #scans
local function looks() local n = 0 for i = s0 + 1, #scans do if scans[i].radius ~= 60 and scans[i].radius ~= 150 then n = n + 1 end end return n end
H.run(H.now + 5000)
local two = looks()
H.run(H.now + 20000)
local three = looks()
H.run(H.now + 30000)
check("r36.5 watch: a ray's vehicle the look does not have: looked for again after 3 s, then 10 s, then a minute (logged)",
    two == 2 and three == 3 and looks() == 3 and
    H.find("the vehicle a ray found on the rails %(vehicleCarBaseObject, 0x00000000000000C2, %d+ m away%) was not in the %d+ m look %(%d+ vehicle%(s%) in it; time 1%): its rays ignored for 3 s") ~= nil and
    H.find("%(%d+ vehicle%(s%) in it; time 3%): its rays ignored for 60 s") ~= nil,
    { two = two, three = three, all = looks() })
gone(key(0xC2))

-- a train the population system does not take: removed; its rays ignored 5 s (it is going); still there: looked for again
at = onPath(90, 40)
car(0xD1, "Vehicle.av_public_train_b", at, { className = "vehicleAVBaseObject", len = at.len, hx = at.hx, hy = at.hy, sticky = true })
s0 = #scans
H.run(H.now + 3000)
local afterOne = countReleased(key(0xD1))
H.run(H.now + 6000)
local rel = {}
for _, r in ipairs(released) do if r.id == key(0xD1) then rel[#rel + 1] = r.at end end
check("r36.5 watch: a train that stays after its removal: its rays ignored for 5 s, then looked for and removed again "
    .. "(logged as still there)", afterOne == 1 and #rel == 2 and rel[2] - rel[1] >= 5000 and rel[2] - rel[1] <= 6500 and
    H.find("the base game's train Vehicle%.av_public_train_b %(0x00000000000000D1%) is still there %d+%.%d s after its removal") ~= nil,
    { afterOne = afterOne, released = #rel, gap = rel[2] and rel[2] - rel[1] })
cars[key(0xD1)].sticky = false
gone(key(0xD1))

-- this server's own vehicle and a prop on the rails: never a look
at = onPath(60, 4.5)
car(0xE1, "Vehicle.v_standard2_archer_hella_player", at, { hx = at.hx, hy = at.hy, vehicleId = 7 })
local at2 = onPath(110, 20)
car(0xE2, "", at2, { hx = at2.hx, hy = at2.hy, len = 20, propId = "44", className = "entEntity", family = "entity" })
s0 = #scans
H.run(H.now + 4000)
check("r36.5 watch: this server's own vehicle and a prop on the rails: no look", #scans == s0, #scans - s0)
gone(key(0xE1))
gone(key(0xE2))

-- away from the rails, on the station: no rays
r0, s0 = #rays, #scans
POS = FAR
H.run(H.now + 3000)
POS = STATION
H.run(H.now + 3000)
check("r36.5 watch: away from the rails and on the station: no ray, no look (logged)",
    #rays == r0 and #scans == s0 and H.find("away from the city's NCART rails %-%- not looked for") ~= nil and
    H.find("on the station %-%- not looked for") ~= nil, { rays = #rays - r0, scans = #scans - s0 })
POS = ONRAIL
H.run(H.now + 1200)
check("r36.5 watch: back by the rails: the rays again", #rays > r0, #rays - r0)

-- the server's config: trainWatch = false -- the timed looks; true -- the watch again
H.deliver("crystal_palace:vanilla", 0, { questTracker = false, radioport = false, metroGates = false, metroTrains = false,
                                         trainScanMs = 4000, trainWatch = false })
H.run(H.now + 300)
r0, s0 = #rays, #scans
H.run(H.now + 8100)
check("r36.5 watch: config.vanilla.trainWatch = false: the timed looks (logged with why), no rays, a look every 4 s",
    H.find("never on the station: the timed looks %(config%.vanilla%.trainWatch is false%)") ~= nil and #rays == r0 and
    #scans - s0 >= 2 and #scans - s0 <= 3, { rays = #rays - r0, scans = #scans - s0 })
H.deliver("crystal_palace:vanilla", 0, { questTracker = false, radioport = false, metroGates = false, metroTrains = false,
                                         trainScanMs = 4000, trainWatch = true })
H.run(H.now + 4500)
check("r36.5 watch: ... true again: the watch again (logged)", #rays > r0 and
    H.count("watched for along the city's NCART rails %(r36%.5%)") == 2, #rays - r0)

-- /cp_vanilla: the watch's state
H.command("cp_vanilla", 0, {})
H.run(H.now + 100)
check("r36.5 watch: /cp_vanilla prints the watch (proven, its spots, rays, finds, looks, checks, misses)",
    H.find("the ray watch %(proven%): %d+ spot%(s%) near of %d+, %d+ ray%(s%) %(0 failed%), %d+ vehicle%(s%) found on the rails, %d+ look%(s%) they asked for %(%d+ train%(s%) first, 1 no train, %d+ not in the look%), %d+ check%(s%) %(one every 120 s now%), 0 miss%(es%)") ~= nil)

-- rays that fail: 20 in a row -- the watch given up for the session, the timed looks
rayFail = "ray_entities_unavailable_on_this_host"
H.run(H.now + 1500)
check("r36.5 watch: 20 rays failing in a row: the watch given up, the timed looks (logged: the failure once, why)",
    H.count("a ray failed: ray_entities_unavailable_on_this_host") == 1 and
    H.find("the ray watch given up %(20 rays in a row failed: ray_entities_unavailable_on_this_host%): back to the timed looks") ~= nil and
    H.find("never on the station: the timed looks %(20 rays in a row failed") ~= nil)
rayFail = nil
r0, s0 = #rays, #scans
at = onPath(40, 40)
car(0xF1, "Vehicle.ue_metro_train", at, { className = "vehicleAVBaseObject", len = at.len, hx = at.hx, hy = at.hy })
H.run(H.now + 9000)
check("r36.5 watch: ... for good (no more rays), the timed looks remove the next train",
    #rays == r0 and #scans > s0 and countReleased(key(0xF1)) == 1, { rays = #rays - r0, scans = #scans - s0 })
check("r36.5 watch: no Lua errors", (H.errors or 0) == 0, H.errors)
return results
end
return T
