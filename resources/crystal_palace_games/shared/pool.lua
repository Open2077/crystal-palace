-- Crystal Palace table games (shared): POOL (r29) -- the table, the balls' physics and the 8-ball rack.
--
-- Everything here is in the table's own frame (metres): x along its length (the head -- the kitchen -- at -x, the foot
-- spot at +x), y across, the felt at z 0 of the frame (CasinoData.kinds.pool.felt over the floor). The server simulates
-- every shot (Pool.simulate) and sends each ball's path as segments -- { t, x, y, vx, vy } from t on, or a pocket -- in
-- which every ball slows at Pool.DECEL m/s^2 along its way until it stops: the games replay them exactly (Pool.at,
-- here for the 3D balls; web/app.js for the screen), so every game shows the same shot, and the server's final
-- positions are what they show at the end.
--
-- The table measured in NCWE Studio (2026-11-27, rays onto billiard_table_a): the felt 0.800 m over the floor; the
-- cushions' noses at x +-1.39 and y +-0.67; the pockets' holes round (+-1.42, +-0.72) and (0, +-0.71). The balls are
-- 57 mm (the game's billiard balls).
--
-- The shot: the cue ball leaves at speed v = VMIN + (VMAX - VMIN) * power^2 along the angle; every ball then slows
-- by DECEL; two balls meet elastically (restitution E_BALL, equal masses, along the line of centres); a cushion
-- returns E_CUSHION of the speed into it and keeps FRICTION_CUSHION of the speed along it; the pockets' jaws are the
-- cushions' ends (a ball meets them as points); a ball whose centre comes within a pocket's capture radius, or
-- crosses a cushion's line in a pocket's mouth, drops. Follow and draw: when the cue ball first meets an object ball
-- it gets spin * FOLLOW of its speed before the hit back along its old way (spin +1 follows, -1 draws back).
-- Events are found exactly between small steps (the time two balls touch, a ball reaches a cushion's line, a jaw, a
-- pocket, or stops), so a fast break does not pass through a ball.
Pool = Pool or {}
local P = Pool

P.R = 0.0285                       -- the ball's radius
P.XL, P.YL = 1.39, 0.67            -- the cushions' noses
P.DECEL = 0.17                     -- rolling: m/s^2
P.E_BALL = 0.95
P.E_CUSHION = 0.76
P.FRICTION_CUSHION = 0.94
P.FOLLOW = 0.45
P.VMIN, P.VMAX = 0.25, 8.6
P.MAX_T = 40.0                     -- a shot never runs longer (seconds)
P.STEP = 0.05                      -- r36: the simulation's step (seconds; r29: 0.005 -- see P.simulate)
P.YIELD_STEPS = 100                -- r36: P.simulate's onStep every this many steps (the server yields there)
P.HEAD_X = -P.XL + 2 * P.XL / 4    -- the head string (the kitchen: x < HEAD_X): -0.695
P.FOOT = { x = P.XL - 2 * P.XL / 4, y = 0.0 }   -- the foot spot: +0.695
P.CORNER_GAP, P.SIDE_GAP = 0.105, 0.07          -- the pockets' mouths along the cushions
local R = P.R
-- the pockets: centre and capture radius; 1-4 corners (head left, head right, foot left, foot right), 5-6 the sides
P.POCKETS = {
    { x = -(P.XL + 0.035), y = -(P.YL + 0.035), r = 0.072, name = "the head left corner" },
    { x = -(P.XL + 0.035), y = (P.YL + 0.035), r = 0.072, name = "the head right corner" },
    { x = (P.XL + 0.035), y = -(P.YL + 0.035), r = 0.072, name = "the foot left corner" },
    { x = (P.XL + 0.035), y = (P.YL + 0.035), r = 0.072, name = "the foot right corner" },
    { x = 0.0, y = -(P.YL + 0.045), r = 0.066, name = "the left side pocket" },
    { x = 0.0, y = (P.YL + 0.045), r = 0.066, name = "the right side pocket" },
}
-- the cushions: the line the ball's centre meets (the nose less R), along which axis, from..to (centre coordinates)
local XC, YC = P.XL - R, P.YL - R
P.CUSHIONS = {
    { axis = "y", at = -YC, n = 1, from = -P.XL + P.CORNER_GAP, to = -P.SIDE_GAP },
    { axis = "y", at = -YC, n = 1, from = P.SIDE_GAP, to = P.XL - P.CORNER_GAP },
    { axis = "y", at = YC, n = -1, from = -P.XL + P.CORNER_GAP, to = -P.SIDE_GAP },
    { axis = "y", at = YC, n = -1, from = P.SIDE_GAP, to = P.XL - P.CORNER_GAP },
    { axis = "x", at = -XC, n = 1, from = -P.YL + P.CORNER_GAP, to = P.YL - P.CORNER_GAP },
    { axis = "x", at = XC, n = -1, from = -P.YL + P.CORNER_GAP, to = P.YL - P.CORNER_GAP },
}
-- the jaws: the cushions' ends on the noses (a ball's centre meets them at R)
P.JAWS = {}
for _, sx in ipairs({ -1, 1 }) do
    for _, sy in ipairs({ -1, 1 }) do
        P.JAWS[#P.JAWS + 1] = { x = sx * (P.XL - P.CORNER_GAP), y = sy * P.YL }
        P.JAWS[#P.JAWS + 1] = { x = sx * P.XL, y = sy * (P.YL - P.CORNER_GAP) }
        P.JAWS[#P.JAWS + 1] = { x = sx * P.SIDE_GAP, y = sy * P.YL }
    end
end

function P.group(n)
    if n == 8 then return "eight" end
    if n >= 1 and n <= 7 then return "solids" end
    if n >= 9 and n <= 15 then return "stripes" end
    return nil
end

function P.speed(power)
    power = math.max(0.0, math.min(1.0, tonumber(power) or 0))
    return P.VMIN + (P.VMAX - P.VMIN) * power * power
end

--- the 8-ball rack: the apex on the foot spot, the 8 in the middle of the third row, a solid and a stripe in the back
--- corners, the rest drawn with rnd(a, b) (the server's dealer); the cue ball at (head, 0). balls[0..15] = { n, x, y, on }
function P.rack(rnd, cueAt)
    rnd = rnd or math.random
    local solids, stripes = { 1, 2, 3, 4, 5, 6, 7 }, { 9, 10, 11, 12, 13, 14, 15 }
    local function draw(list)
        local i = rnd(1, #list)
        return table.remove(list, i)
    end
    -- the 15 spots: row k (0..4) has k + 1 balls; a hair more than touching (no first-step contact)
    local spots = {}
    local dx, dy = 2 * R * math.cos(math.rad(30)) * 1.0005, 2 * R * 1.0005
    for k = 0, 4 do
        for j = 0, k do
            spots[#spots + 1] = { x = P.FOOT.x + k * dx, y = (j - k / 2) * dy, row = k, col = j }
        end
    end
    local at = {}
    -- the 8: row 2, middle (spot 5); the back corners: spots 11 (row 4, col 0) and 15 (row 4, col 4)
    at[5] = 8
    local cornerSolid = rnd(0, 1) == 0
    at[11] = cornerSolid and draw(solids) or draw(stripes)
    at[15] = cornerSolid and draw(stripes) or draw(solids)
    local rest = {}
    for _, n in ipairs(solids) do rest[#rest + 1] = n end
    for _, n in ipairs(stripes) do rest[#rest + 1] = n end
    for i = 1, 15 do
        if not at[i] then at[i] = table.remove(rest, rnd(1, #rest)) end
    end
    local balls = {}
    for i = 1, 15 do
        local n = at[i]
        balls[n] = { n = n, x = spots[i].x, y = spots[i].y, on = true }
    end
    local cx, cy = (cueAt and cueAt.x) or (P.HEAD_X - 0.25), (cueAt and cueAt.y) or 0.0
    balls[0] = { n = 0, x = cx, y = cy, on = true }
    return balls
end

--- may the cue ball go here? (on the felt, clear of every ball, in the kitchen when asked)
function P.placeOk(balls, x, y, kitchen)
    x, y = tonumber(x), tonumber(y)
    if not x or not y or x ~= x or y ~= y then return false, "bad_place" end
    if math.abs(x) > XC - 0.002 or math.abs(y) > YC - 0.002 then return false, "off_table" end
    if kitchen and x > P.HEAD_X then return false, "not_kitchen" end
    for n = 1, 15 do
        local b = balls[n]
        if b and b.on and (b.x - x) ^ 2 + (b.y - y) ^ 2 < (2 * R + 0.002) ^ 2 then return false, "on_a_ball" end
    end
    for _, pk in ipairs(P.POCKETS) do
        if (pk.x - x) ^ 2 + (pk.y - y) ^ 2 < (pk.r + R) ^ 2 then return false, "in_a_pocket" end
    end
    return true
end

--- a free spot for the 8 (or any ball) on the foot spot or behind it along the long axis
function P.spotFree(balls, n)
    local x = P.FOOT.x
    while x < XC - 0.01 do
        local free = true
        for m = 0, 15 do
            local b = balls[m]
            if m ~= n and b and b.on and (b.x - x) ^ 2 + b.y ^ 2 < (2 * R + 0.001) ^ 2 then free = false break end
        end
        if free then return x, 0.0 end
        x = x + 0.01
    end
    return P.FOOT.x, 0.0
end

-- ------------------------------------------------------------------ motion
local DECEL = P.DECEL
local sqrt, abs, min, max = math.sqrt, math.abs, math.min, math.max
-- r36: how far a ball's slowing bends its path from the straight line in a step (one ball; two balls together)
local PAD1 = 0.5 * DECEL * P.STEP * P.STEP + 1e-6
local PAD2 = DECEL * P.STEP * P.STEP + 1e-6

--- where a ball is u seconds into a segment { t, x, y, vx, vy }: x, y (and whether it has stopped)
function P.along(seg, u)
    local vx, vy = seg.vx or 0, seg.vy or 0
    local s = sqrt(vx * vx + vy * vy)
    if s < 1e-12 then return seg.x, seg.y, true end
    local ts = s / DECEL
    local stopped = u >= ts
    if stopped then u = ts end
    local k = 0.5 * DECEL * u * u / s
    return seg.x + vx * u - vx * k, seg.y + vy * u - vy * k, stopped
end

--- ball n of a shot at time t: x, y, on (false once it has dropped), pocket (its index once dropped)
function P.at(shot, n, t)
    local segs = shot.segs[n] or shot.segs[tostring(n)]
    if not segs or #segs == 0 then return nil end
    local seg = segs[1]
    for i = 2, #segs do
        if segs[i].t <= t then seg = segs[i] else break end
    end
    if seg.pocket then return seg.x, seg.y, false, seg.pocket end
    local x, y = P.along(seg, t - seg.t)
    return x, y, true
end

-- ------------------------------------------------------------------ the simulation
local function advance(b, dt)
    local s = sqrt(b.vx * b.vx + b.vy * b.vy)
    if s < 1e-12 then return end
    local ts = s / DECEL
    if dt >= ts - 1e-12 then
        local k = 0.5 * DECEL * ts * ts / s
        b.x, b.y = b.x + b.vx * ts - b.vx * k, b.y + b.vy * ts - b.vy * k
        b.vx, b.vy = 0.0, 0.0
        return
    end
    local k = 0.5 * DECEL * dt * dt / s
    local f = 1.0 - DECEL * dt / s
    b.x, b.y = b.x + b.vx * dt - b.vx * k, b.y + b.vy * dt - b.vy * k
    b.vx, b.vy = b.vx * f, b.vy * f
end

local function moving(b) return b.on and (b.vx ~= 0.0 or b.vy ~= 0.0) end

--- a ball's place and velocity t seconds on (it does not stop before t: the stop is an event of its own)
local function qpos(b, t)
    local s = sqrt(b.vx * b.vx + b.vy * b.vy)
    if s < 1e-12 then return b.x, b.y, 0.0, 0.0 end
    local ux, uy = b.vx / s, b.vy / s
    local k = 0.5 * DECEL * t * t
    return b.x + b.vx * t - ux * k, b.y + b.vy * t - uy * k, b.vx - ux * DECEL * t, b.vy - uy * DECEL * t
end

--- Newton on |a(t) - q(t)|^2 = r^2 from a first guess t (the straight-line answer): the exact touch of two slowing
--- balls (or a ball and a fixed point: b = nil, q = qx, qy)
local function refine(a, b, qx, qy, r, t)
    for _ = 1, 6 do
        local ax, ay, avx, avy = qpos(a, t)
        local bx, by, bvx, bvy = qx, qy, 0.0, 0.0
        if b then bx, by, bvx, bvy = qpos(b, t) end
        local dx, dy, dvx, dvy = ax - bx, ay - by, avx - bvx, avy - bvy
        local f = dx * dx + dy * dy - r * r
        local df = 2 * (dx * dvx + dy * dvy)
        if df >= 0 or abs(f) < 1e-16 then break end
        local nt = t - f / df
        if nt < 0 then nt = 0 end
        if abs(nt - t) < 1e-13 then t = nt break end
        t = nt
    end
    return t
end

--- r36: is the true touch at t one -- the distance r (to a micrometre) and closing?
local function touches(a, b, qx, qy, r, t)
    local ax, ay, avx, avy = qpos(a, t)
    local bx, by, bvx, bvy = qx, qy, 0.0, 0.0
    if b then bx, by, bvx, bvy = qpos(b, t) end
    local dx, dy = ax - bx, ay - by
    local f = dx * dx + dy * dy - r * r
    return abs(f) <= 2e-6 * r + 1e-12 and dx * (avx - bvx) + dy * (avy - bvy) < 0
end

--- the first time in (0, dt] the point p + v t comes within r of q, approaching; nil if not
local function meetPoint(px, py, vx, vy, qx, qy, r, dt)
    local dx, dy = px - qx, py - qy
    local a = vx * vx + vy * vy
    if a < 1e-18 then return nil end
    local b = 2 * (dx * vx + dy * vy)
    if b >= 0 then return nil end
    local c = dx * dx + dy * dy - r * r
    if c <= 0 then return 0.0 end
    local disc = b * b - 4 * a * c
    if disc < 0 then return nil end
    local t = (-b - sqrt(disc)) / (2 * a)
    if t >= 0 and t <= dt then return t end
    return nil
end

--- Simulate a shot. balls[0..15] = { n, x, y, on } (copied); the cue ball leaves at `speed` m/s along `angle` (rad,
--- table frame) with `spin` (-1 draw .. +1 follow). Returns { segs = { [n] = {...} }, balls = final, t = duration,
--- first = the first object ball the cue ball met (or nil), pocketed = { { n, pocket, t } in order }, rails = number of
--- cushion hits after the first contact, cushions = all cushion hits, events = count }.
function P.simulate(balls0, angle, speed, spin, onStep)
    local B = {}
    for n = 0, 15 do
        local b = balls0[n]
        if b then B[n] = { n = n, x = b.x, y = b.y, vx = 0.0, vy = 0.0, on = b.on ~= false } end
    end
    local cue = B[0]
    spin = max(-1.0, min(1.0, tonumber(spin) or 0.0))
    cue.vx, cue.vy = math.cos(angle) * speed, math.sin(angle) * speed
    local res = { segs = {}, first = nil, pocketed = {}, rails = 0, cushions = 0, events = 0, contact = false }
    local function seg(b, t, pocket)
        local s = res.segs[b.n]
        if not s then s = {} res.segs[b.n] = s end
        local rec = { t = t, x = b.x, y = b.y }
        if pocket then rec.pocket = pocket
        elseif b.vx ~= 0.0 or b.vy ~= 0.0 then rec.vx, rec.vy = b.vx, b.vy end
        s[#s + 1] = rec
    end
    for n = 0, 15 do if B[n] then seg(B[n], 0.0) end end
    local T = 0.0
    local guard = 0
    local steps = 0
    while T < P.MAX_T do
        guard = guard + 1
        if guard > 400000 then break end
        steps = steps + 1
        if onStep and steps % P.YIELD_STEPS == 0 then onStep(steps) end      -- r36: the server yields (its budget)
        local vmax = 0.0
        for n = 0, 15 do
            local b = B[n]
            if b and moving(b) then
                local s = sqrt(b.vx * b.vx + b.vy * b.vy)
                if s > vmax then vmax = s end
            end
        end
        if vmax == 0.0 then break end
        -- r36: steps of STEP (r29: 5 ms -- a break took 24 million Lua instructions, over the server's 10 million an
        -- entry: the table's loop died there and the shot never played). Every event is still found exactly: the
        -- swept tests take a radius padded by how far the balls' slowing can bend their straight paths in a step, the
        -- touch is then solved on the true paths (refine) and kept only if it is one (touching, approaching).
        local dt = P.STEP
        -- the earliest stop first: no ball's path is followed past its own stop
        local tE, kind, i, j, extra = dt, nil, nil, nil, nil
        for n = 0, 15 do
            local b = B[n]
            if b and moving(b) then
                local ts = sqrt(b.vx * b.vx + b.vy * b.vy) / DECEL
                if ts < tE then tE, kind, i = ts, "stop", n end
            end
        end
        for n = 0, 15 do
            local b = B[n]
            if b and moving(b) then
                -- the other balls
                for m = 0, 15 do
                    local o = B[m]
                    if m ~= n and o and o.on and (m > n or not moving(o)) then
                        local t = meetPoint(b.x, b.y, b.vx - o.vx, b.vy - o.vy, o.x, o.y, 2 * R + PAD2, tE + 0.001)
                        if t then
                            t = refine(b, o, 0, 0, 2 * R, t)
                            if t < tE and touches(b, o, 0, 0, 2 * R, t) then tE, kind, i, j = t, "ball", n, m end
                        end
                    end
                end
                -- the cushions
                for ci, c in ipairs(P.CUSHIONS) do
                    local p, v, q, w = b.y, b.vy, b.x, b.vx
                    if c.axis == "x" then p, v, q, w = b.x, b.vx, b.y, b.vy end
                    if (c.n > 0 and v < 0) or (c.n < 0 and v > 0) then
                        -- p + v t - (v / s) DECEL t^2 / 2 = at: the smaller root
                        local sp = sqrt(b.vx * b.vx + b.vy * b.vy)
                        local acc = -(v / sp) * DECEL
                        local t
                        if abs(acc) < 1e-12 then t = (c.at - p) / v
                        else
                            local disc = v * v + 2 * acc * (c.at - p)
                            if disc >= 0 then
                                local sq = sqrt(disc)
                                local t1, t2 = (-v - sq) / acc, (-v + sq) / acc
                                if t1 > t2 then t1, t2 = t2, t1 end
                                t = (t1 >= -1e-9) and t1 or t2
                            end
                        end
                        if t and t >= -1e-9 and t < tE then
                            t = max(t, 0)
                            local qq = q + w * t - (w / sp) * 0.5 * DECEL * t * t
                            if qq >= c.from and qq <= c.to then tE, kind, i, extra = t, "cushion", n, ci end
                        end
                    end
                end
                -- the jaws
                for ji, jw in ipairs(P.JAWS) do
                    local t = meetPoint(b.x, b.y, b.vx, b.vy, jw.x, jw.y, R + PAD1, tE + 0.001)
                    if t then
                        t = refine(b, nil, jw.x, jw.y, R, t)
                        if t < tE and touches(b, nil, jw.x, jw.y, R, t) then tE, kind, i, extra = t, "jaw", n, ji end
                    end
                end
                -- the pockets
                for pi_, pk in ipairs(P.POCKETS) do
                    local t = meetPoint(b.x, b.y, b.vx, b.vy, pk.x, pk.y, pk.r + PAD1, tE + 0.001)
                    if t then
                        t = refine(b, nil, pk.x, pk.y, pk.r, t)
                        if t < tE and touches(b, nil, pk.x, pk.y, pk.r, t) then tE, kind, i, extra = t, "pocket", n, pi_ end
                    end
                end
            end
        end
        for n = 0, 15 do
            local b = B[n]
            if b and moving(b) then advance(b, tE) end
        end
        T = T + tE
        if kind then res.events = res.events + 1 end
        if kind == "stop" then
            local b = B[i]
            b.vx, b.vy = 0.0, 0.0
            seg(b, T)
        elseif kind == "ball" then
            local a, b = B[i], B[j]
            local nx, ny = b.x - a.x, b.y - a.y
            local d = sqrt(nx * nx + ny * ny)
            if d < 1e-9 then nx, ny, d = 1.0, 0.0, 1.0 end
            nx, ny = nx / d, ny / d
            local ua, ub = a.vx * nx + a.vy * ny, b.vx * nx + b.vy * ny
            if ua - ub > 0 then
                local cueSpeed, cdx, cdy = nil, nil, nil
                local firstContact = not res.contact and (a.n == 0 or b.n == 0)
                if firstContact then
                    local c = a.n == 0 and a or b
                    cueSpeed = sqrt(c.vx * c.vx + c.vy * c.vy)
                    if cueSpeed > 0 then cdx, cdy = c.vx / cueSpeed, c.vy / cueSpeed end
                end
                local k = (1 + P.E_BALL) / 2 * (ua - ub)
                -- r45: balls that lie against each other in the rack push back and forth; a push too weak to see ends it, and they part a hair
                -- (one dead straight break in ten thousand would run to the guard, 26 seconds of the server's time, otherwise)
                if ua - ub < 0.002 then k = 0.5 * (ua - ub) + 0.0005 end
                a.vx, a.vy = a.vx - k * nx, a.vy - k * ny
                b.vx, b.vy = b.vx + k * nx, b.vy + k * ny
                if firstContact then
                    res.contact = true
                    res.first = (a.n == 0) and b.n or a.n
                    local c = a.n == 0 and a or b
                    if cdx and spin ~= 0 then
                        c.vx = c.vx + spin * P.FOLLOW * cueSpeed * cdx
                        c.vy = c.vy + spin * P.FOLLOW * cueSpeed * cdy
                    end
                elseif not res.contact then
                    res.contact = true
                end
                seg(a, T)
                seg(b, T)
            end
        elseif kind == "cushion" then
            local b, c = B[i], P.CUSHIONS[extra]
            if c.axis == "y" then
                b.vy = -b.vy * P.E_CUSHION
                b.vx = b.vx * P.FRICTION_CUSHION
                b.y = c.at
            else
                b.vx = -b.vx * P.E_CUSHION
                b.vy = b.vy * P.FRICTION_CUSHION
                b.x = c.at
            end
            res.cushions = res.cushions + 1
            if res.contact then res.rails = res.rails + 1 end
            seg(b, T)
        elseif kind == "jaw" then
            local b, jw = B[i], P.JAWS[extra]
            local nx, ny = b.x - jw.x, b.y - jw.y
            local d = sqrt(nx * nx + ny * ny)
            if d < 1e-9 then nx, ny, d = -b.vx, -b.vy, sqrt(b.vx * b.vx + b.vy * b.vy) end
            nx, ny = nx / d, ny / d
            local un = b.vx * nx + b.vy * ny
            if un < 0 then
                local tx, ty = b.vx - un * nx, b.vy - un * ny
                b.vx = tx * P.FRICTION_CUSHION - un * P.E_CUSHION * nx
                b.vy = ty * P.FRICTION_CUSHION - un * P.E_CUSHION * ny
            end
            res.cushions = res.cushions + 1
            if res.contact then res.rails = res.rails + 1 end
            seg(b, T)
        elseif kind == "pocket" then
            local b = B[i]
            b.on, b.vx, b.vy = false, 0.0, 0.0
            res.pocketed[#res.pocketed + 1] = { n = b.n, pocket = extra, t = T }
            seg(b, T, extra)
        end
        -- the safety net: a ball out past the noses (a mouth) drops in the nearest pocket
        for n = 0, 15 do
            local b = B[n]
            if b and b.on and (abs(b.x) > P.XL + 0.02 or abs(b.y) > P.YL + 0.02) then
                local best, bd = 1, math.huge
                for pi_, pk in ipairs(P.POCKETS) do
                    local d = (pk.x - b.x) ^ 2 + (pk.y - b.y) ^ 2
                    if d < bd then best, bd = pi_, d end
                end
                b.on, b.vx, b.vy = false, 0.0, 0.0
                res.pocketed[#res.pocketed + 1] = { n = b.n, pocket = best, t = T }
                seg(b, T, best)
            end
        end
    end
    res.t = T
    res.steps = steps
    res.balls = {}
    for n = 0, 15 do
        local b = B[n]
        if b then res.balls[n] = { n = n, x = b.x, y = b.y, on = b.on } end
    end
    return res
end

--- 8-ball's verdict on a simulated shot. g = { groups = { [seat] = "solids"|"stripes" }, shooter = seat, opponent = seat
--- (nil when practising alone), isBreak = bool, before = the balls before the shot }. Returns
--- { foul = reason or nil, keep = the shooter shoots again, win = seat or nil, lose = seat or nil, assign = group or nil,
---   respot8 = bool, ballInHand = bool (the next shooter places the cue ball), msg = text }
function P.judge(g, res)
    local mine = g.groups and g.groups[g.shooter]
    local function remaining(group, balls)
        local n = 0
        for m = 1, 15 do
            local b = balls[m]
            if b and b.on and P.group(m) == group then n = n + 1 end
        end
        return n
    end
    local clearedBefore = mine ~= nil and remaining(mine, g.before) == 0
    local pottedCue, potted8 = false, false
    local potted = {}
    for _, pk in ipairs(res.pocketed) do
        if pk.n == 0 then pottedCue = true
        elseif pk.n == 8 then potted8 = true
        else potted[#potted + 1] = pk.n end
    end
    local foul
    if pottedCue then foul = "the cue ball dropped (a scratch)"
    elseif not res.first then foul = "the cue ball met no ball"
    elseif mine and not clearedBefore and P.group(res.first) ~= mine then
        foul = ("the first ball the cue ball met was the %d (%s)"):format(res.first, res.first == 8 and "the 8" or "not yours")
    elseif mine and clearedBefore and res.first ~= 8 then
        foul = ("with your group cleared, the 8 must be met first (it met the %d)"):format(res.first)
    elseif not mine and not g.isBreak and res.first == 8 then
        foul = "on an open table the 8 may not be met first"
    elseif not g.isBreak and #res.pocketed == 0 and res.rails == 0 then
        foul = "no ball reached a cushion after the contact"
    end
    local out = { foul = foul, keep = false, ballInHand = foul ~= nil }
    if potted8 then
        if g.isBreak then
            out.respot8 = true
        elseif clearedBefore and not foul then
            out.win = g.shooter
            out.msg = "the 8 down"
            return out
        else
            out.lose = g.shooter
            out.msg = foul and ("the 8 down with a foul: " .. foul) or "the 8 down before the group was cleared"
            return out
        end
    end
    if not mine and not foul and not g.isBreak and #potted > 0 then
        -- the open table: the shooter takes the group of the first ball down
        local first = nil
        for _, pk in ipairs(res.pocketed) do
            if pk.n ~= 0 and pk.n ~= 8 then first = pk.n break end
        end
        out.assign = P.group(first)
        mine = out.assign
    end
    if not foul then
        if g.isBreak then
            out.keep = #potted > 0
        else
            for _, n in ipairs(potted) do
                if P.group(n) == mine then out.keep = true end
            end
        end
    end
    return out
end

return P
