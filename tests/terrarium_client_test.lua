-- crystal_palace client: the Terrarium's animals in a player's game (client/terrarium.lua, r23). Run by run_tests.py
-- after harness.lua and shared/station.lua, with client/terrarium.lua. A stand-in for Open77's local props records every
-- prop (model, place, yaw, options, when it last moved); the server's clock is a wall clock U0 seconds ahead of the
-- game's monotonic one, answered after a round trip (symmetric, or lopsided). TERRARIUM_MODE picks a run:
--   nil         the player comes into the Terrarium, the server answers: snakes, iguanas (a stand-in iguana model when
--               the build has none), frames, rests, speeds, the walk, the clock, leaving and coming back, far animals
--   "noanswer"  the server never answers at first: the animals come out on the game's own clock, then the answer moves
--               them onto the server's (lopsided round trip, another monotonic base: still the server's places)
--   "noprops"   a game without Open77.props: nothing happens but one log line
local L = CrystalPalace.layout
local W = L.wildlife
local MODE = TERRARIUM_MODE
local U0 = 1794900000.25            -- the server's wall clock when the game's monotonic clock reads MONO0
local MONO0 = (MODE == "noanswer") and 5000.0 or 0.0
local EPOCH = 1790000000
local player = { x = 0, y = 0, z = 0 }
local props, nextId = {}, 0
local log = { created = 0, removed = 0, moved = 0, refused = 0 }
local sent = {}
local refuseCreateAfter = nil       -- create refuses once this many props exist (quota stand-in)
local answerDelay = { up = 25, down = 25 }
local answering = MODE ~= "noanswer"

local MODEL_IGUANA = nil
for _, ig in ipairs(W.iguanas) do
    if not ig.model then
        ig.model = "base\\characters\\test\\iguana_stand_in.ent"     -- the build has no iguana model yet: a stand-in here
        MODEL_IGUANA = ig.model
    end
end

local function mono() return MONO0 + H.now / 1000 end
local function serverUnix() return U0 + H.now / 1000 end
local function trueT() return serverUnix() - EPOCH end

Open77 = {
    time = { monotonic = mono },
    character = { position = function() return player.x, player.y, player.z end },
}
if MODE ~= "noprops" then
    Open77.props = {
        create = function(o)
            local n = 0
            for _ in pairs(props) do n = n + 1 end
            if refuseCreateAfter and n >= refuseCreateAfter then log.refused = log.refused + 1 return nil, "quota_exceeded" end
            nextId = nextId + 1
            local id = tostring(nextId)
            props[id] = { model = o.model, pos = { x = o.position.x, y = o.position.y, z = o.position.z }, yaw = o.yaw,
                          kind = o.kind, appearance = o.appearance, collision = o.collision, moves = 0, movedAt = H.now }
            log.created = log.created + 1
            return id
        end,
        remove = function(id)
            if not props[id] then return false, "unknown_prop" end
            props[id] = nil
            log.removed = log.removed + 1
            return true
        end,
        setTransform = function(id, t)
            local p = props[id]
            if not p then return false, "unknown_prop" end
            p.pos = { x = t.position.x, y = t.position.y, z = t.position.z }
            p.yaw, p.moves, p.movedAt = t.yaw, p.moves + 1, H.now
            log.moved = log.moved + 1
            return true
        end,
    }
end
CrystalPalace.frameMs = 16            -- the harness's Wait(0) does not move the clock: frames here are 16 ms

function TriggerServerEvent(name, payload)
    sent[#sent + 1] = { name = name, payload = payload, at = H.now }
    if name == "crystal_palace:terrarium:clock" and answering then
        SetTimeout(answerDelay.up, function()
            local unix = serverUnix()
            SetTimeout(answerDelay.down, function()
                for _, fn in ipairs(H.net["crystal_palace:terrarium:clock"] or {}) do
                    fn({ unix = unix, t = payload.t, n = payload.n })
                end
            end)
        end)
    end
    return true
end

-- places: the rings' axis is L.axis; the Terrarium is angles -30..-3, radii 410.5..438.5
local function at(th, r, z)
    local t = math.rad(th)
    return { x = L.axis.x + r * math.cos(t), y = L.axis.y + r * math.sin(t), z = z or (W.floor + 0.05) }
end
local function stand(p) player.x, player.y, player.z = p.x, p.y, p.z end
local function polarOf(x, y)
    local dx, dy = x - L.axis.x, y - L.axis.y
    return math.deg(math.atan(dy, dx)), math.sqrt(dx * dx + dy * dy)
end
local function count(t) local n = 0 for _ in pairs(t) do n = n + 1 end return n end
local function clockAsks(from)
    local n = 0
    for i = (from or 0) + 1, #sent do if sent[i].name == "crystal_palace:terrarium:clock" then n = n + 1 end end
    return n
end

-- a snake's props, by frame: the client's own prop ids (the two boas share their frame models), checked against the model
local function snakeOf(def)
    for _, sn in ipairs(CrystalPalace.terrarium.snakes) do if sn.def == def then return sn end end
end
local function snakeProps(def)
    local out = {}
    local sn = snakeOf(def)
    for k = 0, 11 do
        local id = sn and sn.props[k]
        local p = id and props[id]
        if p and p.model == def.frames[k + 1] then out[k] = { id = id, p = p } end
    end
    return out
end
local function upFrames(def)
    local ups = {}
    for k, e in pairs(snakeProps(def)) do
        if e.p.pos.z > W.floor - 1.0 then ups[#ups + 1] = { k = k, p = e.p } end
    end
    return ups
end
local function iguanaProp(def)
    -- iguanas share the model: tell them apart by where they are (each keeps to its own polygon)
    local best, bestD = nil, math.huge
    local TER = CrystalPalace.terrarium
    for _, ig in ipairs(TER.iguanas) do
        if ig.def == def then
            for id, p in pairs(props) do
                if p.model == def.model then
                    local x, y = TER.iguanaAt(ig, trueT())
                    local d = math.sqrt((p.pos.x - x) ^ 2 + (p.pos.y - y) ^ 2)
                    if d < bestD then best, bestD = p, d end
                end
            end
        end
    end
    return best, bestD
end
local function distToPolyline(flat, x, y, closed)
    local best = math.huge
    local n = #flat / 2
    for i = 1, (closed and n or n - 1) do
        local ax, ay = flat[2 * i - 1], flat[2 * i]
        local j = i % n + 1
        local bx, by = flat[2 * j - 1], flat[2 * j]
        local vx, vy = bx - ax, by - ay
        local l2 = vx * vx + vy * vy
        local u = l2 > 0 and math.max(0, math.min(1, ((x - ax) * vx + (y - ay) * vy) / l2)) or 0
        local d = math.sqrt((ax + vx * u - x) ^ 2 + (ay + vy * u - y) ^ 2)
        if d < best then best = d end
    end
    return best
end
local function yawDiff(a, b) return math.abs((a - b + 540) % 360 - 180) end

local T = {}
function T.run()
local results = {}
local function check(name, cond, detail)
    results[#results + 1] = { name = name, ok = cond and true or false, detail = detail }
end
local TER = CrystalPalace.terrarium
local GATE = at(-29.0, 424.5)                 -- on the walk, just in from the gate
local SKY = at(90.0, 424.5)                   -- far round the ring
local EDGE = at(-33.5, 424.5)                 -- outside, within zone.far but not zone.near

if MODE == "noprops" then
    stand(GATE)
    H.run(H.now + 5000)
    check("r23 client (no props): one log line, nothing made, the clock not asked",
        H.count("terrarium: this game has no Open77 props") == 1 and clockAsks() == 0 and log.created == 0, H.logs[#H.logs])
    return results
end

-- 1. away from the Terrarium: nothing
stand(SKY)
H.run(H.now + 3000)
check("r23 client: the layout has the Terrarium's animals: 3 snakes of 12 frames, 4 iguanas",
    #W.snakes == 3 and #W.iguanas == 4 and #W.snakes[1].frames == 12 and #W.snakes[2].frames == 12 and #W.snakes[3].frames == 12,
    { #W.snakes, #W.iguanas })
check("r23 client: start line names the snakes", H.find("terrarium: 0%.20%.0: 3 snakes %(S1 python, S2 boa, S3 boa%), 4 iguanas") ~= nil,
    H.logs[1])
check("r23 client: far from the Terrarium nothing is made and the clock is not asked", log.created == 0 and clockAsks() == 0)
stand(EDGE)
H.run(H.now + 1500)
check("r23 client: near the gate outside (zone.far, not zone.near): the clock is asked, nothing made yet",
    clockAsks() == 1 and log.created == 0, { clockAsks(), log.created })

-- 2. into the Terrarium
local s0 = #sent
stand(GATE)
H.run(H.now + 1500)
local nProps = count(props)
if MODE == "noanswer" then
    check("r23 client (no answer): nothing comes out before CLOCK_WAIT_MS", nProps == 0, nProps)
    H.run(H.now + 4000)
    nProps = count(props)
    check("r23 client (no answer): the animals come out on the game's own clock after 4 s (logged)",
        nProps == 40 and H.find("clock: no answer from the server in 4000 ms") ~= nil and
        H.find("the animals are out: 40 of 40 props made .-clock this game's own") ~= nil, nProps)
    check("r23 client (no answer): it keeps asking every 4 s meanwhile", clockAsks(s0) >= 1, clockAsks(s0))
    -- the server answers now, lopsided: 10 ms up, 90 ms down (the game takes its clock 40 ms behind the server's)
    answering, answerDelay = true, { up = 10, down = 90 }
    H.run(H.now + 4600)
    check("r23 client (no answer): the answer moves the animals to the server's clock (logged)",
        H.find("clock: the server's %(round trip 100 ms%) %-%- the animals move to it from this game's own clock") ~= nil)
    -- every snake's frame now sits where the server's clock puts it, within the lopsided trip's 40 ms
    local worst = 0
    for _, sn in ipairs(TER.snakes) do
        local ups = upFrames(sn.def)
        if #ups == 1 then
            local p = ups[1].p
            local x, y = TER.snakeAt(sn, U0 + p.movedAt / 1000 - EPOCH)
            worst = math.max(worst, math.sqrt((p.pos.x - x) ^ 2 + (p.pos.y - y) ^ 2))
        else
            worst = math.huge
        end
    end
    check("r23 client (no answer): every snake where the server's clock puts it (within 40 ms of travel: 1.2 cm)",
        worst <= 0.013, worst)
    return results
end

check("r23 client: coming in does not ask again (the answer to the question at the gate is in: round trip 50 ms)",
    clockAsks(s0) == 0 and H.find("clock: the server's %(round trip 50 ms%)") ~= nil, clockAsks(s0))
check("r23 client: the animals come out: 36 snake frames and 4 iguanas, none solid",
    nProps == 40 and log.created == 40 and H.find("the animals are out: 40 of 40 props made") ~= nil, nProps)
local solid, kinds = 0, 0
for _, p in pairs(props) do
    if p.collision ~= false then solid = solid + 1 end
    if p.model:find("%.ent$") and p.kind == "prop" then kinds = kinds + 1 end
end
check("r23 client: every prop is made with collision = false; the iguanas (.ent) with kind = prop", solid == 0 and kinds == 4,
    { solid, kinds })
if MODEL_IGUANA then
    H.logs[#H.logs + 1] = "(test) the build has no iguana model yet: the iguanas ran with a stand-in model"
end
local models = {}
for _, sn in ipairs(W.snakes) do for _, m in ipairs(sn.frames) do models[m] = (models[m] or 0) + 1 end end
local distinct, shared = 0, 0
for _, n in pairs(models) do distinct = distinct + 1 if n > 1 then shared = shared + 1 end end
check("r23 client: the frames: python 12 of its own, the two boas the boa's 12", distinct == 24 and shared == 12, { distinct, shared })

-- 3. twenty minutes in the Terrarium, looked at every second
local samples, stats = 0, {}
for _, sn in ipairs(TER.snakes) do
    stats[sn.def.id] = { travel = 0, still = 0, swaps = 0, oneUp = 0, onLoop = 0, posOk = 0, yawOk = 0, frameOk = 0,
                         parkedOk = 0, walk = 0, soil = 0, zOk = 0, last = nil, lastK = nil, fresh = 0, moving = 0 }
end
local igStats = {}
for _, ig in ipairs(TER.iguanas) do igStats[ig.def.id] = { on = 0, n = 0, still = 0, darting = 0, yawOk = 0, yawN = 0 } end
local moved0 = log.moved
for sec = 1, 1200 do
    H.run(H.now + 1000)
    samples = samples + 1
    for _, sn in ipairs(TER.snakes) do
        local st = stats[sn.def.id]
        local ups = upFrames(sn.def)
        if #ups == 1 then
            st.oneUp = st.oneUp + 1
            local p, k = ups[1].p, ups[1].k
            local tm = U0 + p.movedAt / 1000 - EPOCH
            local x, y, z, yaw, kk, still = TER.snakeAt(sn, tm)
            if math.sqrt((p.pos.x - x) ^ 2 + (p.pos.y - y) ^ 2) <= 0.001 then st.posOk = st.posOk + 1 end
            if yawDiff(p.yaw, yaw) <= 0.05 then st.yawOk = st.yawOk + 1 end
            -- the frame: the same; or the clock's last digit apart at an exact frame boundary (looks here fall on round times)
            local _, _, _, _, kLo = TER.snakeAt(sn, tm - 1e-6)
            local _, _, _, _, kHi = TER.snakeAt(sn, tm + 1e-6)
            if k == kk or k == kLo or k == kHi then st.frameOk = st.frameOk + 1
            elseif (st.badFrames or 0) < 3 then
                st.badFrames = (st.badFrames or 0) + 1
                H.logs[#H.logs + 1] = ("(test) %s frame shown %d, expected %d at T %.6f (moved %d ms ago), still %s"):format(sn.def.id, k, kk,
                    tm, H.now - p.movedAt, tostring(still))
            end
            if math.abs(p.pos.z - z) < 1e-6 then st.zOk = st.zOk + 1 end
            if math.abs(p.pos.z - (W.floor + W.walk.dz)) < 1e-6 then st.walk = st.walk + 1 else st.soil = st.soil + 1 end
            if distToPolyline(sn.def.loop, p.pos.x, p.pos.y, true) <= 0.002 then st.onLoop = st.onLoop + 1 end
            local _, _, _, _, _, stillNow = TER.snakeAt(sn, trueT())
            local _, _, _, _, _, stillBefore = TER.snakeAt(sn, trueT() - 0.25)
            if not stillNow and not stillBefore then
                st.moving = st.moving + 1
                if H.now - p.movedAt <= 120 then st.fresh = st.fresh + 1 end      -- near or far: moved lately
            end
            if st.last then
                local d = math.sqrt((p.pos.x - st.last[1]) ^ 2 + (p.pos.y - st.last[2]) ^ 2)
                st.travel = st.travel + d
                if d < 0.001 then st.still = st.still + 1 end
            end
            st.last = { p.pos.x, p.pos.y }
            -- the frames not shown wait under the floor, near where the head has been lately
            local parkedOk = true
            for kf, e in pairs(snakeProps(sn.def)) do
                if kf ~= k then
                    local dz = math.abs(e.p.pos.z - (W.floor + W.parkDz))
                    local dxy = math.sqrt((e.p.pos.x - p.pos.x) ^ 2 + (e.p.pos.y - p.pos.y) ^ 2)
                    if dz > 1e-6 or (dxy > sn.def.lam * 1.3 and not stillNow) then parkedOk = false end
                end
            end
            if parkedOk then st.parkedOk = st.parkedOk + 1 end
        end
    end
    for _, ig in ipairs(TER.iguanas) do
        local is = igStats[ig.def.id]
        local p = iguanaProp(ig.def)
        if p then
            is.n = is.n + 1
            if distToPolyline(ig.def.loop, p.pos.x, p.pos.y, true) <= 0.002 then is.on = is.on + 1 end
            local _, _, _, yaw = TER.iguanaAt(ig, U0 + p.movedAt / 1000 - EPOCH)
            local _, _, _, _, doing = TER.iguanaAt(ig, trueT())
            if doing == "pause" then is.still = is.still + 1 elseif doing == "dart" then is.darting = is.darting + 1 end
            is.yawN = is.yawN + 1
            if yawDiff(p.yaw, yaw) <= 0.05 then is.yawOk = is.yawOk + 1 end
        end
    end
end
for _, sn in ipairs(TER.snakes) do
    local d, st = sn.def, stats[sn.def.id]
    local avg = d.speed * (d.cycle - d.rest) / d.cycle
    check(("r23 client: %s (%s): exactly one frame up at every look, the others under the floor near the head"):format(d.id, d.species),
        st.oneUp == samples and st.parkedOk == samples, { st.oneUp, st.parkedOk, samples })
    check(("r23 client: %s: the frame up sits on the loop, where and as the server's clock puts it (place, yaw, frame, height)"):format(d.id),
        st.onLoop == samples and st.posOk == samples and st.yawOk == samples and st.frameOk == samples and st.zOk == samples,
        { st.onLoop, st.posOk, st.yawOk, st.frameOk, st.zOk, samples })
    check(("r23 client: %s: travels %.0f m in 20 min (%.3f m/s on average: %.2f m/s, still %d of every %d s)"):format(d.id,
        st.travel, st.travel / 1199, d.speed, d.rest, d.cycle), math.abs(st.travel / 1199 - avg) <= 0.06 * avg, { st.travel, avg * 1199 })
    check(("r23 client: %s: lies still about %d%% of the time"):format(d.id, math.floor(100 * d.rest / d.cycle + 0.5)),
        math.abs(st.still / 1199 - d.rest / d.cycle) <= 0.06, { st.still, 1199 * d.rest / d.cycle })
    check(("r23 client: %s: while it moves, its frame moves with it (looked at within the last frames)"):format(d.id),
        st.fresh == st.moving and st.moving > 0, { st.fresh, st.moving })
    if d.id == "S3" then
        check("r23 client: S3 crosses the walk: on the boards it lies 1.8 cm up, on the soil 0.6 cm", st.walk > 20 and st.soil > 200,
            { st.walk, st.soil })
    else
        check(("r23 client: %s keeps off the walk (always on the soil)"):format(d.id), st.walk == 0, st.walk)
    end
end
local swaps, rests = 0, 0
for _, sn in ipairs(TER.snakes) do swaps, rests = swaps + sn.frameSwaps, rests + sn.rests end
local expectSwaps = 0
for _, sn in ipairs(TER.snakes) do
    expectSwaps = expectSwaps + stats[sn.def.id].travel * 12 / sn.def.lam
end
check(("r23 client: the frames change with the distance travelled (%d swaps, %.0f expected: 12 per wave length)"):format(swaps, expectSwaps),
    math.abs(swaps - expectSwaps) <= 0.04 * expectSwaps + 30, { swaps, expectSwaps })
check("r23 client: the snakes rested every cycle or so", rests >= 25, rests)
for _, ig in ipairs(TER.iguanas) do
    local is = igStats[ig.def.id]
    check(("r23 client: %s: always on its polygon, facing the way it darts, mostly still (%d%% paused)"):format(ig.def.id,
        math.floor(100 * is.still / math.max(1, is.n))), is.n == samples and is.on == samples and is.yawOk == is.yawN and
        is.still >= 0.6 * samples and is.darting >= 1, { is.n, is.on, is.yawOk, is.still, is.darting })
end
-- the iguanas' rounds: hops within their range, pauses and basks within theirs, the round repeats
local roundsOk, detail = true, nil
for _, ig in ipairs(TER.iguanas) do
    local def, bask = ig.def, 0
    for i, m in ipairs(ig.moves) do
        local hop = math.sqrt((m.x1 - m.x0) ^ 2 + (m.y1 - m.y0) ^ 2)
        local pause = m.te - m.t1
        if hop > def.hop[2] + def.hop[1] * 0.5 + 1e-6 or hop <= 0 then roundsOk, detail = false, { def.id, i, "hop", hop } end
        if pause < def.pause[1] - 1e-6 or pause > def.bask[2] + 1e-6 then roundsOk, detail = false, { def.id, i, "pause", pause } end
        if pause > def.pause[2] + 1e-6 then bask = bask + 1 end
        if math.abs((m.t1 - m.t0) - hop / def.dart) > 1e-6 then roundsOk, detail = false, { def.id, i, "dart", m.t1 - m.t0 } end
        if i > 1 and math.abs(m.ts - ig.moves[i - 1].te) > 1e-6 then roundsOk, detail = false, { def.id, i, "gap" } end
    end
    if bask < math.floor(#ig.moves / def.baskEvery) - 1 then roundsOk, detail = false, { def.id, "basks", bask, #ig.moves } end
    local x1, y1, _, yaw1 = TER.iguanaAt(ig, 12345.6)
    local x2, y2, _, yaw2 = TER.iguanaAt(ig, 12345.6 + ig.period)
    if math.abs(x1 - x2) + math.abs(y1 - y2) > 1e-6 or yawDiff(yaw1, yaw2) > 1e-6 then roundsOk, detail = false, { def.id, "repeat" } end
end
check("r23 client: the iguanas' rounds: hops, darts, pauses and basks as drawn, no gaps, the round repeats", roundsOk, detail)
local perSec = (log.moved - moved0) / 1200
check(("r23 client: moving them costs %.0f prop moves a second (the far ones ten times a second)"):format(perSec),
    perSec > 20 and perSec < 300, perSec)

-- 4. the far ones move ten times a second, the near ones every frame
local far = TER.snakes[2]                      -- S2: at the far end of the Terrarium from the gate
local function movesOf(def, ms)
    local before = 0
    for _, e in pairs(snakeProps(def)) do before = before + e.p.moves end
    H.run(H.now + ms)
    local after = 0
    for _, e in pairs(snakeProps(def)) do after = after + e.p.moves end
    return after - before
end
local function stillFor(sn, ms)
    local t0 = trueT()
    for t = 0, ms, 50 do
        local _, _, _, _, _, still = TER.snakeAt(sn, t0 + t / 1000)
        if still then return true end
    end
    return false
end
local tries = 0
while stillFor(far, 10000) and tries < 40 do H.run(H.now + 5000) tries = tries + 1 end
local mFar = movesOf(far.def, 10000)
check(("r23 client: a snake far from the player moves ten times a second (%d moves in 10 s, frame changes count twice)"):format(mFar),
    mFar >= 60 and mFar <= 260, mFar)
local s1 = TER.snakes[1]
tries = 0
while stillFor(s1, 10000) and tries < 40 do H.run(H.now + 5000) tries = tries + 1 end
local hx, hy = TER.snakeAt(s1, trueT())
stand({ x = hx + 3.0, y = hy, z = W.floor + 0.05 })
H.run(H.now + 600)
local mNear = movesOf(s1.def, 10000)
check(("r23 client: a snake near the player moves every frame (%d moves in 10 s at 16 ms frames)"):format(mNear),
    mNear >= 450, mNear)

-- 5. a refused prop: the snake holds the frame it has; logged once a minute
stand(SKY)
H.run(H.now + 1500)
check("r23 client: leaving the Terrarium takes every prop away (logged)", count(props) == 0 and log.removed == 40 and
    H.find("the animals are in %(the player left the Terrarium%): 40 props removed") ~= nil, { count(props), log.removed })
refuseCreateAfter = 30
local asks = clockAsks()
stand(GATE)
H.run(H.now + 1500)
check("r23 client: coming back brings them out at once (the clock is known; not asked again within 5 minutes)",
    count(props) == 30 and clockAsks() == asks and H.find("the animals are out: 30 of 40 props made") ~= nil, { count(props), clockAsks() - asks })
check("r23 client: a refused prop is logged (once a minute, not for every one)",
    H.count("making a prop failed: .-: quota_exceeded") == 1, H.count("making a prop failed"))
H.run(H.now + 60000)
local ok3 = true
for _, sn in ipairs(TER.snakes) do
    local ups = upFrames(sn.def)
    if sn.made > 0 and #ups ~= 1 then ok3 = false end
end
check("r23 client: a snake missing frames still shows one frame (the one it has), never two", ok3)
H.run(H.now + 400000)
check("r23 client: in the Terrarium the clock is asked again every 5 minutes", clockAsks() > asks, clockAsks() - asks)
check("r23 client: a summary every two minutes in the Terrarium, with where the animals are",
    H.count("terrarium: summary: out") >= 3 and H.find("where: S1 python at angle") ~= nil)

-- 6. the resource stops: every prop goes
TriggerEvent("onResourceStop", "crystal_palace")
H.run(H.now + 100)
check("r23 client: the resource stopping takes every prop away", count(props) == 0, count(props))
local errs = H.errors or 0
check("r23 client: no Lua errors", errs == 0, errs)
return results
end

return T
