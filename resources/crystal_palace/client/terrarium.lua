-- Crystal Palace (client): the Terrarium's animals (r23).
--
-- Three snakes slither round the Terrarium (L6) -- a Burmese python along the outer garden by the walk, an emerald tree
-- boa round its own patch of the inner garden, another crossing the walk round the big ramon tree -- and four iguanas
-- dart about and bask: two by the gate, one between the east pond and the glass, one in the far garden. Every game draws
-- them itself as local props (nobody else's game sees this game's props), but where each animal is follows from the
-- server's clock alone, so every player sees every animal in the same place at the same moment.
--
--   * A snake is FRAMES props, the frames of its flipbook (generator/models/m_snake.py: the body in the k-th phase of
--     the wave it slithers with). The frame for the distance d its head has travelled, round(FRAMES d / lam) mod
--     FRAMES, lies at the head turned from its tail to its head (the frame's body runs straight back from the head tip
--     for `chord` metres): the wave then stands still on the ground while the snake moves through it, the way a real
--     snake's body follows its head. The other frames wait out of sight under the floor where they were last shown.
--     The head moves at `speed` round the loop and lies still for `rest` of every `cycle` seconds, from a moment of the
--     cycle drawn from the snake's seed and the cycle's number -- so it stops somewhere else every time.
--   * An iguana is one prop, the game's iguana: darts of a metre or two round its polygon (a quick turn first), a pause
--     after each, now and then a long bask. Its whole round is drawn once from its seed, so the round repeats and every
--     game agrees where it is.
--   * The props exist only while the player is in or near the Terrarium: made when they come within zone.near of it,
--     removed once they are beyond zone.far. Animals farther than NEAR_M from the player move ten times a second, the
--     others every frame.
--   * The clock: the game asks the server for its clock (crystal_palace:terrarium:clock) when the player comes near and
--     every RESYNC_MS while they stay, and keeps the answer with the shortest round trip. The animals come out with the
--     first answer, or after CLOCK_WAIT_MS on this game's own clock (logged; they move to the server's clock when its
--     answer comes).
-- Logged as [crystal_palace] terrarium: ... -- the clock, the animals made and removed, every failure (at most once a
-- minute each), a summary every SUMMARY_MS in the Terrarium. /cp_terrarium prints the state into the game's log.
local VERSION = "0.16.0"
local FRAMES = 12
local SCAN_MS = 500                -- in or out of the Terrarium: looked at this often
local NEAR_M = 40.0                -- animals within this of the player move every frame ...
local FAR_STEP_MS = 100            -- ... the others this often
local RESYNC_MS = 300000           -- the server's clock is asked again this often while the player is near
local CLOCK_WAIT_MS = 4000         -- no answer this long: the animals come out on this game's own clock
local CLOCK_KEEP_S = 1800          -- an answer is kept as the best for at most this long
local SUMMARY_MS = 120000          -- a summary line this often while the animals are out
local EPOCH = 1790000000           -- the animals' clock counts seconds from here (2026-09-21): small numbers

local layout = CrystalPalace and CrystalPalace.layout or {}
local W = layout.wildlife
local PR = type(Open77) == "table" and Open77.props or nil

local function log(fmt, ...)
    print(("[crystal_palace] terrarium: " .. fmt):format(...))
end

local function nowMs()
    local t = (type(GetGameTimer) == "function" and GetGameTimer()) or (Open77.time.monotonic() * 1000)
    return math.floor(tonumber(t) or 0)
end

local function monoS()
    if type(Open77) == "table" and type(Open77.time) == "table" and type(Open77.time.monotonic) == "function" then
        local ok, t = pcall(Open77.time.monotonic)
        if ok and type(t) == "number" then return t end
    end
    return nowMs() / 1000
end

local failNote = {}
local function failed(what, reason)
    local t = nowMs()
    if failNote[what] and t - failNote[what] < 60000 then return end
    failNote[what] = t
    log("%s failed: %s", what, tostring(reason))
end

-- Angle of (dy, dx) in degrees, without relying on math.atan's two-argument form (as shared/station.lua).
local function angle(dy, dx)
    local a
    if dx > 0 then a = math.atan(dy / dx)
    elseif dx < 0 then a = math.atan(dy / dx) + (dy >= 0 and math.pi or -math.pi)
    elseif dy > 0 then a = math.pi / 2
    elseif dy < 0 then a = -math.pi / 2
    else a = 0 end
    return math.deg(a)
end

--- A number in [0, 1) from a seed and a count: the same on every game (every product stays exact in a double).
local function hash01(seed, i)
    i = math.floor(math.abs(i))
    local x = (i % 65536) * 40503 + (math.floor(i / 65536) % 65536) * 30011 + seed * 7919
    x = (x * 69069 + 12345) % 4294967296
    x = (x * 69069 + 12345) % 4294967296
    return x / 4294967296
end

-- ------------------------------------------------------------------ the animals, from the layout
local snakes, iguanas = {}, {}

--- A closed polyline from a flat { x1, y1, x2, y2, ... }: its points, the distance to each point, its length.
local function polyline(flat)
    local pts, cum = {}, { 0.0 }
    for i = 1, #flat - 1, 2 do pts[#pts + 1] = { flat[i], flat[i + 1] } end
    local n = #pts
    for i = 1, n do
        local a, b = pts[i], pts[i % n + 1]
        cum[i + 1] = cum[i] + math.sqrt((b[1] - a[1]) ^ 2 + (b[2] - a[2]) ^ 2)
    end
    return pts, cum, cum[n + 1]
end

--- The point s metres along a closed polyline.
local function along(line, s)
    local pts, cum, total = line.pts, line.cum, line.total
    s = s % total
    local lo, hi = 1, #pts + 1
    while hi - lo > 1 do
        local mid = math.floor((lo + hi) / 2)
        if cum[mid] <= s then lo = mid else hi = mid end
    end
    local a, b = pts[lo], pts[lo % #pts + 1]
    local seg = cum[lo + 1] - cum[lo]
    local u = seg > 0 and (s - cum[lo]) / seg or 0
    return a[1] + (b[1] - a[1]) * u, a[2] + (b[2] - a[2]) * u
end

local function lerp(range, u) return range[1] + (range[2] - range[1]) * u end

--- An iguana's round, drawn once from its seed: darts along each side of its polygon (it stops at every corner), each
--- with its turn, its dart and the pause after it. Returns the moves and the round's length in seconds.
local function iguanaRound(ig)
    local pts = polyline(ig.loop)
    local n = #pts
    local moves, t, count, j = {}, 0.0, 0, 0
    local function rnd() j = j + 1 return hash01(ig.seed, j) end
    local yaw = nil
    for i = 1, n do
        local a, b = pts[i], pts[i % n + 1]
        local dx, dy = b[1] - a[1], b[2] - a[2]
        local len = math.sqrt(dx * dx + dy * dy)
        local ux, uy = dx / len, dy / len
        local legYaw = angle(dy, dx)
        local done = 0.0
        while done < len - 1e-6 do
            local hop = lerp(ig.hop, rnd())
            if len - done - hop < ig.hop[1] * 0.5 then hop = len - done end      -- no crumb of a dart left over
            if hop > len - done then hop = len - done end
            local from = yaw or legYaw
            local d = (legYaw - from + 540) % 360 - 180
            local turn = math.abs(d) > 2 and ig.turn or 0
            count = count + 1
            local pause = (count % ig.baskEvery == 0) and lerp(ig.bask, rnd()) or lerp(ig.pause, rnd())
            local t0 = t + turn
            local t1 = t0 + hop / ig.dart
            moves[#moves + 1] = { ts = t, t0 = t0, t1 = t1, te = t1 + pause, yawFrom = from, turnBy = d, yaw = legYaw,
                                  x0 = a[1] + ux * done, y0 = a[2] + uy * done,
                                  x1 = a[1] + ux * (done + hop), y1 = a[2] + uy * (done + hop) }
            yaw = legYaw
            done = done + hop
            t = t1 + pause
        end
    end
    -- the round starts where it ends: the first turn is from the last side's heading
    local first = moves[1]
    local d = (first.yaw - yaw + 540) % 360 - 180
    first.yawFrom, first.turnBy = yaw, d
    if math.abs(d) > 2 and first.t0 == first.ts then
        local shift = ig.turn
        for _, m in ipairs(moves) do
            m.t0, m.t1, m.te = m.t0 + shift, m.t1 + shift, m.te + shift
            if m ~= first then m.ts = m.ts + shift end
        end
        t = t + shift
    end
    return moves, t
end

if type(W) == "table" then
    for _, s in ipairs(W.snakes or {}) do
        local pts, cum, total = polyline(s.loop)
        snakes[#snakes + 1] = { def = s, line = { pts = pts, cum = cum, total = total }, props = {}, parked = {},
                                shown = nil, pose = nil, nextAt = 0, made = 0, frameSwaps = 0, rests = 0, resting = false }
    end
    for _, ig in ipairs(W.iguanas or {}) do
        local moves, period = iguanaRound(ig)
        iguanas[#iguanas + 1] = { def = ig, moves = moves, period = period, prop = nil, pose = nil, nextAt = 0,
                                  darts = #moves }
    end
end

-- ------------------------------------------------------------------ where each animal is at server time T
local function onWalk(x, y)
    local wk = W.walk
    local dx, dy = x - layout.axis.x, y - layout.axis.y
    local r = math.sqrt(dx * dx + dy * dy)
    return r >= wk.r0 and r <= wk.r1
end

--- A snake at T (seconds since EPOCH on the server's clock): head x, y, z, yaw, frame k, still?
local function snakeAt(sn, T)
    local s = sn.def
    local i = math.floor(T / s.cycle)
    local tau = T - i * s.cycle
    local move = s.cycle - s.rest
    local a = hash01(s.seed, i) * move               -- when, in this cycle, it lies still
    local f, still
    if tau < a then f, still = tau, false
    elseif tau < a + s.rest then f, still = a, true
    else f, still = tau - s.rest, false end
    local d = s.speed * (i * move + f)
    local hx, hy = along(sn.line, d)
    local tx, ty = along(sn.line, d - s.chord)
    local k = math.floor(FRAMES * ((d % s.lam) / s.lam) + 0.5) % FRAMES
    local z = W.floor + ((onWalk(hx, hy) or onWalk(tx, ty)) and W.walk.dz or W.soilDz)
    return hx, hy, z, angle(hy - ty, hx - tx), k, still
end

--- An iguana at T: x, y, z, yaw, what it is doing ("turn", "dart", "pause").
local function iguanaAt(ig, T)
    local ph = T % ig.period
    local mv = ig.moves
    local lo, hi = 1, #mv + 1
    while hi - lo > 1 do
        local mid = math.floor((lo + hi) / 2)
        if mv[mid].ts <= ph then lo = mid else hi = mid end
    end
    local m = mv[lo]
    local x, y, yaw, doing
    if ph < m.t0 then
        local u = (ph - m.ts) / math.max(1e-6, m.t0 - m.ts)
        x, y, yaw, doing = m.x0, m.y0, m.yawFrom + m.turnBy * u, "turn"
    elseif ph < m.t1 then
        local u = (ph - m.t0) / (m.t1 - m.t0)
        u = u * u * (3 - 2 * u)                           -- off quickly, stops quickly
        x, y, yaw, doing = m.x0 + (m.x1 - m.x0) * u, m.y0 + (m.y1 - m.y0) * u, m.yaw, "dart"
    else
        x, y, yaw, doing = m.x1, m.y1, m.yaw, "pause"
    end
    local z = W.floor + (onWalk(x, y) and W.walk.dz or W.soilDz)
    return x, y, z, (yaw + (ig.def.yawOffset or 0) + 720) % 360, doing
end

CrystalPalace.terrarium = { snakeAt = snakeAt, iguanaAt = iguanaAt, snakes = snakes, iguanas = iguanas, hash01 = hash01,
                            EPOCH = EPOCH, version = VERSION }

-- ------------------------------------------------------------------ the server's clock
local clock = { off = nil, rtt = nil, at = nil, asked = 0, answers = 0, kept = 0, seq = 0, own = false, lastAsk = -1e12 }

local function serverT()
    if clock.off then return monoS() + clock.off end
    return nil
end

local function askClock(why)
    clock.seq = clock.seq + 1
    clock.asked = clock.asked + 1
    clock.lastAsk = nowMs()
    local ok, res, reason = pcall(TriggerServerEvent, "crystal_palace:terrarium:clock", { n = clock.seq, t = monoS(), v = VERSION })
    if not ok or res == false then failed("asking the server's clock", ok and reason or res) end
    if clock.asked <= 2 or clock.asked % 20 == 0 then log("clock: asked the server (%s, #%d)", why, clock.asked) end
end

RegisterNetEvent("crystal_palace:terrarium:clock", function(msg)
    local t1 = monoS()
    if type(msg) ~= "table" or type(msg.unix) ~= "number" or type(msg.t) ~= "number" then
        failed("the server's clock answer", "malformed")
        return
    end
    clock.answers = clock.answers + 1
    local rtt = t1 - msg.t
    if rtt < 0 or rtt > 30 then
        log("clock: answer #%s dropped (round trip %.3f s)", tostring(msg.n), rtt)
        return
    end
    local off = (msg.unix - EPOCH) - (msg.t + t1) / 2
    local keep = clock.off == nil or clock.own or rtt <= clock.rtt * 1.5 + 0.02 or (t1 - clock.at) > CLOCK_KEEP_S
    if keep then
        local jump = clock.off and not clock.own and (off - clock.off) or nil
        local wasOwn = clock.own
        clock.off, clock.rtt, clock.at, clock.own = off, rtt, t1, false
        clock.kept = clock.kept + 1
        if clock.kept == 1 or wasOwn then
            log("clock: the server's (round trip %.0f ms)%s", rtt * 1000, wasOwn and " -- the animals move to it from this game's own clock" or "")
        elseif jump and math.abs(jump) > 0.05 then
            log("clock: corrected by %.0f ms (round trip %.0f ms)", jump * 1000, rtt * 1000)
        end
    end
end)

-- ------------------------------------------------------------------ props
local available = type(PR) == "table" and type(PR.create) == "function" and type(PR.setTransform) == "function"
local active = false
local stopping = false
local stats = { made = 0, removed = 0, failed = 0, moves = 0, comes = 0, goes = 0 }
local playerPos = nil

local function place(id, x, y, z, yaw)
    local ok, done, why = pcall(PR.setTransform, id, { position = { x = x, y = y, z = z }, yaw = yaw })
    if not ok or done == false then
        failed("moving a prop", ok and why or done)
        return false
    end
    stats.moves = stats.moves + 1
    return true
end

local function make(model, x, y, z, yaw, extra)
    local opts = { model = model, position = { x = x, y = y, z = z }, yaw = yaw or 0, collision = false }
    for k, v in pairs(extra or {}) do opts[k] = v end
    local ok, id, why = pcall(PR.create, opts)
    if not ok or not id then
        stats.failed = stats.failed + 1
        failed("making a prop", ("%s: %s (%d refused so far)"):format(tostring(model), tostring(ok and why or id), stats.failed))
        return nil
    end
    stats.made = stats.made + 1
    return id
end

local function drop(id)
    if not id then return end
    local ok, done, why = pcall(PR.remove, id)
    if not ok or done == false then failed("removing a prop", ok and why or done) return end
    stats.removed = stats.removed + 1
end

local function comeOut(T)
    local made, wanted = 0, 0
    for _, sn in ipairs(snakes) do
        local hx, hy, z, yaw, k = snakeAt(sn, T)
        sn.props, sn.parked, sn.shown, sn.pose, sn.made = {}, {}, nil, nil, 0
        for f = 0, FRAMES - 1 do
            wanted = wanted + 1
            local id = make(sn.def.frames[f + 1], hx, hy, W.floor + W.parkDz, yaw)
            sn.props[f] = id
            if id then
                made, sn.made = made + 1, sn.made + 1
                sn.parked[f] = true
            end
        end
    end
    for _, ig in ipairs(iguanas) do
        if ig.def.model then
            wanted = wanted + 1
            local x, y, z, yaw = iguanaAt(ig, T)
            local extra = { kind = "prop" }
            if ig.def.appearance and ig.def.appearance ~= "" then extra.appearance = ig.def.appearance end
            ig.prop = make(ig.def.model, x, y, z, yaw, extra)
            ig.pose = ig.prop and { x, y, z, yaw } or nil
            if ig.prop then made = made + 1 end
        end
    end
    active = true
    stats.comes = stats.comes + 1
    log("the animals are out: %d of %d props made (%d snakes x %d frames, %d iguanas%s); clock %s", made, wanted, #snakes,
        FRAMES, #iguanas, (#iguanas > 0 and not iguanas[1].def.model) and ", no iguana model in this build" or "",
        clock.own and "this game's own (no answer from the server yet)" or "the server's")
end

local function goIn(why)
    local n = 0
    for _, sn in ipairs(snakes) do
        for f = 0, FRAMES - 1 do
            if sn.props[f] then drop(sn.props[f]) n = n + 1 end
        end
        sn.props, sn.parked, sn.shown, sn.pose = {}, {}, nil, nil
    end
    for _, ig in ipairs(iguanas) do
        if ig.prop then drop(ig.prop) n = n + 1 end
        ig.prop, ig.pose = nil, nil
    end
    active = false
    stats.goes = stats.goes + 1
    log("the animals are in (%s): %d props removed", why, n)
end

local function moved(pose, x, y, z, yaw)
    if not pose then return true end
    local dyaw = math.abs((yaw - pose[4] + 540) % 360 - 180)
    return math.abs(x - pose[1]) > 0.002 or math.abs(y - pose[2]) > 0.002 or math.abs(z - pose[3]) > 0.002 or dyaw > 0.2
end

local function nearPlayer(x, y)
    if not playerPos then return true end
    local dx, dy = x - playerPos.x, y - playerPos.y
    return dx * dx + dy * dy <= NEAR_M * NEAR_M
end

local function update(now)
    local T = serverT()
    if not T then return end
    for _, sn in ipairs(snakes) do
        if now >= sn.nextAt and sn.made > 0 then
            local hx, hy, z, yaw, k, still = snakeAt(sn, T)
            if still and not sn.resting then sn.rests = sn.rests + 1 end
            sn.resting = still
            if not sn.props[k] then k = sn.shown or k end           -- a frame that failed: hold the one shown
            local id = sn.props[k]
            if id then
                if sn.shown ~= k then
                    local old = sn.shown and sn.props[sn.shown]
                    if old and sn.pose then
                        place(old, sn.pose[1], sn.pose[2], W.floor + W.parkDz, sn.pose[4])
                        sn.parked[sn.shown] = true
                    end
                    place(id, hx, hy, z, yaw)
                    sn.parked[k] = nil
                    sn.shown = k
                    sn.pose = { hx, hy, z, yaw }
                    sn.frameSwaps = sn.frameSwaps + 1
                elseif moved(sn.pose, hx, hy, z, yaw) then
                    place(id, hx, hy, z, yaw)
                    sn.pose = { hx, hy, z, yaw }
                end
            end
            sn.nextAt = nearPlayer(hx, hy) and 0 or now + FAR_STEP_MS
        end
    end
    for _, ig in ipairs(iguanas) do
        if ig.prop and now >= ig.nextAt then
            local x, y, z, yaw = iguanaAt(ig, T)
            if moved(ig.pose, x, y, z, yaw) then
                place(ig.prop, x, y, z, yaw)
                ig.pose = { x, y, z, yaw }
            end
            ig.nextAt = nearPlayer(x, y) and 0 or now + FAR_STEP_MS
        end
    end
end

-- ------------------------------------------------------------------ in or out of the Terrarium
--- Where the player stands against the Terrarium: "in" (within zone.near of it), "out" (beyond zone.far) or "edge".
local function where(x, y, z)
    local Z = W.zone
    local dx, dy = x - layout.axis.x, y - layout.axis.y
    local r, th = math.sqrt(dx * dx + dy * dy), angle(dy, dx)
    local function within(m)
        return th >= Z.a0 - m[1] and th <= Z.a1 + m[1] and r >= Z.r0 - m[2] and r <= Z.r1 + m[2] and z >= Z.z0 - m[3]
            and z <= Z.z1 + m[3]
    end
    if within(Z.near) then return "in" end
    if within(Z.far) then return "edge" end
    return "out"
end

local function describe()
    local T = serverT()
    local parts = {}
    for _, sn in ipairs(snakes) do
        if T then
            local hx, hy, _, _, k, still = snakeAt(sn, T)
            local dx, dy = hx - layout.axis.x, hy - layout.axis.y
            parts[#parts + 1] = ("%s %s at angle %.2f r %.1f frame %d%s"):format(sn.def.id, sn.def.species, angle(dy, dx),
                math.sqrt(dx * dx + dy * dy), k, still and " (still)" or "")
        end
    end
    for _, ig in ipairs(iguanas) do
        if T then
            local x, y, _, _, doing = iguanaAt(ig, T)
            local dx, dy = x - layout.axis.x, y - layout.axis.y
            parts[#parts + 1] = ("%s at angle %.2f r %.1f (%s)"):format(ig.def.id, angle(dy, dx), math.sqrt(dx * dx + dy * dy), doing)
        end
    end
    return table.concat(parts, "; ")
end

local function summary()
    local swaps, rests = 0, 0
    for _, sn in ipairs(snakes) do swaps, rests = swaps + sn.frameSwaps, rests + sn.rests end
    log("summary: %s; props %d made, %d removed, %d failed, %d moves; frames shown %d, snake rests %d; clock %s (round "
        .. "trip %s ms, %d asked, %d answers)", active and "out" or "in", stats.made, stats.removed, stats.failed, stats.moves,
        swaps, rests, clock.off == nil and "none" or (clock.own and "own" or "server's"),
        clock.rtt and ("%.0f"):format(clock.rtt * 1000) or "-", clock.asked, clock.answers)
    if active then log("where: %s", describe()) end
end

if type(RegisterCommand) == "function" then
    RegisterCommand("cp_terrarium", function()
        summary()
        if not active and serverT() then log("where (not shown here): %s", describe()) end
    end, false)
end

CreateThread(function()
    Wait(1500)
    if type(W) ~= "table" or #snakes + #iguanas == 0 then
        log("no animals in this build's layout -- nothing to do")
        return
    end
    if not available then
        log("this game has no Open77 props (Open77.props.create / setTransform) -- the animals stay away")
        return
    end
    log("%s: %d snakes (%s), %d iguanas%s; out within %.0f deg / %.0f m of the Terrarium", VERSION, #snakes,
        (function() local t = {} for _, s in ipairs(snakes) do t[#t + 1] = s.def.id .. " " .. s.def.species end return table.concat(t, ", ") end)(),
        #iguanas, (#iguanas > 0 and not iguanas[1].def.model) and " (no iguana model in this build: they stay in)" or "",
        W.zone.near[1], W.zone.near[2])
    local lastScan, lastSummary, nearSince, wasWhere = -1e12, nowMs(), nil, "out"
    while not stopping do
        local now = nowMs()
        if now - lastScan >= SCAN_MS then
            lastScan = now
            local ok, x, y, z = pcall(Open77.character.position)
            if ok and type(x) == "number" then
                playerPos = { x = x, y = y, z = z }
                local w = where(x, y, z)
                if w ~= "out" and (now - clock.lastAsk >= RESYNC_MS or
                                   ((clock.off == nil or clock.own) and now - clock.lastAsk >= CLOCK_WAIT_MS)) then
                    askClock(wasWhere == "out" and "the player came near" or "again")
                end
                if w == "in" and not active then
                    nearSince = nearSince or now
                    if clock.off == nil and now - nearSince >= CLOCK_WAIT_MS then
                        clock.off, clock.rtt, clock.at, clock.own = 0.0, 1e9, monoS(), true
                        log("clock: no answer from the server in %d ms -- the animals come out on this game's own clock", CLOCK_WAIT_MS)
                    end
                    if clock.off ~= nil then comeOut(serverT()) end
                elseif w == "out" then
                    nearSince = nil
                    if active then goIn("the player left the Terrarium") end
                end
                wasWhere = w
            end
            if active and now - lastSummary >= SUMMARY_MS then
                lastSummary = now
                summary()
            end
        end
        if active then
            update(now)
            Wait(CrystalPalace.frameMs or 0)
        else
            Wait(SCAN_MS)
        end
    end
end)

AddEventHandler("onResourceStop", function(name)
    if name ~= GetCurrentResourceName() then return end
    stopping = true
    if active then goIn("the resource stops") end
end)
