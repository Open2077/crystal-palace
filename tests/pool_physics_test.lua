-- crystal_palace_games: pool's physics and 8-ball's verdicts (shared/pool.lua, r29). Run by run_tests.py after
-- harness.lua with shared/pool.lua. Shots with known answers (a straight hit, a stun, follow and draw, a cushion, the
-- pockets, a lone ball's run), the break, determinism, the games' replay against the server's final places, a fuzz of
-- random shots (nothing ever overlaps at rest or leaves the table) and every 8-ball verdict.
local T = {}
function T.run()
local results = {}
local function check(name, cond, detail)
    results[#results + 1] = { name = name, ok = cond and true or false, detail = detail }
end
local P = Pool
local R = P.R
local function setup(list)
    local b = {}
    for _, e in ipairs(list) do b[e[1]] = { n = e[1], x = e[2], y = e[3], on = true } end
    return b
end
local function dist(a, b) return math.sqrt((a.x - b.x) ^ 2 + (a.y - b.y) ^ 2) end
local function restOk(res)
    local bad = {}
    for n = 0, 15 do
        local a = res.balls[n]
        if a and a.on then
            -- past a cushion's line where there is a cushion, out past the mouths, or into a jaw
            local ax, ay = math.abs(a.x), math.abs(a.y)
            local intoCushion = (ax > P.XL - R + 1e-6 and ay <= P.YL - P.CORNER_GAP) or
                (ay > P.YL - R + 1e-6 and ax >= P.SIDE_GAP and ax <= P.XL - P.CORNER_GAP)
            local out = ax > P.XL + 0.02 or ay > P.YL + 0.02
            local jaw = false
            for _, jw in ipairs(P.JAWS) do if (a.x - jw.x) ^ 2 + (a.y - jw.y) ^ 2 < (R - 1e-6) ^ 2 then jaw = true end end
            if intoCushion or out or jaw then bad[#bad + 1] = ("%d off the felt %.6f %.6f"):format(n, a.x, a.y) end
            for m = n + 1, 15 do
                local b = res.balls[m]
                if b and b.on and dist(a, b) < 2 * R - 2e-6 then bad[#bad + 1] = ("%d and %d overlap %.7f"):format(n, m, dist(a, b)) end
            end
        end
    end
    return #bad == 0, bad
end
local function replayOk(res)
    local worst = 0
    for n = 0, 15 do
        local f = res.balls[n]
        if f then
            local x, y, on = P.at(res, n, res.t + 1.0)
            if f.on then
                worst = math.max(worst, math.abs(x - f.x), math.abs(y - f.y))
                if not on then return false, n end
            elseif on then return false, n end
        end
    end
    return worst < 1e-9, worst
end

-- 1. the rack
local rk = P.rack(function(a, b) return a end)
local okRack, n8 = true, nil
for n = 0, 15 do if not rk[n] then okRack = false end end
check("r29 pool: the rack has the cue ball and the fifteen", okRack)
local apex = nil
for n = 1, 15 do if math.abs(rk[n].x - P.FOOT.x) < 1e-9 and math.abs(rk[n].y) < 1e-9 then apex = n end end
local mid = nil
for n = 1, 15 do if math.abs(rk[n].x - (P.FOOT.x + 2 * 2 * R * math.cos(math.rad(30)) * 1.0005)) < 1e-9 and math.abs(rk[n].y) < 1e-9 then mid = n end end
check("r29 pool: a ball on the foot spot, the 8 in the middle of the third row", apex ~= nil and mid == 8, { apex, mid })
local backs = {}
for n = 1, 15 do
    if math.abs(rk[n].x - (P.FOOT.x + 4 * 2 * R * math.cos(math.rad(30)) * 1.0005)) < 1e-9 and math.abs(math.abs(rk[n].y) - 2 * 2 * R * 1.0005) < 1e-9 then
        backs[#backs + 1] = P.group(n)
    end
end
check("r29 pool: the back corners a solid and a stripe", #backs == 2 and backs[1] ~= backs[2], backs)
local okRest = restOk({ balls = rk })
check("r29 pool: nothing in the rack overlaps, all on the felt, the cue ball in the kitchen", okRest and rk[0].x < P.HEAD_X)
-- 2. a lone ball runs v^2 / (2 DECEL) and stops
-- r45: dead straight breaks whose rack pushed back and forth without an end (one in thirteen hundred; the guard stopped them after
-- 400,000 steps, 26 seconds of the server's time)
for _, q in ipairs({ { -0.9, 0.0, 0.0, 0.25 }, { -0.904, 0.0, 0.0, 0.25 }, { -0.748, 0.272, -0.1863, 0.42 } }) do
    local b = P.rack(nil, { x = q[1], y = q[2] })
    local r = P.simulate(b, q[3], P.speed(q[4]), 0)
    check(("r45 pool: a straight break from %.3f %.3f at %.2f of the power comes to its end (%d steps, %.1f s)"):format(q[1], q[2], q[4], r.steps, r.t),
        r.steps < 600 and r.t < 15 and r.first ~= nil, { steps = r.steps, t = r.t })
end
local res = P.simulate(setup({ { 0, -1.0, 0.0 } }), 0.0, 0.6, 0)
local want = 0.6 * 0.6 / (2 * P.DECEL)
check(("r29 pool: a lone ball at 0.6 m/s runs %.3f m and stops"):format(want), math.abs(res.balls[0].x - (-1.0 + want)) < 1e-9 and
    math.abs(res.t - 0.6 / P.DECEL) < 1e-9, res.balls[0].x)
-- 3. a straight stun shot: the object ball takes the speed, the cue ball almost stops
res = P.simulate(setup({ { 0, -0.8, 0.0 }, { 1, 0.0, 0.0 } }), 0.0, 1.0, 0)
local function segAfter(r, n, t) local s = r.segs[n] for i = #s, 1, -1 do if s[i].t <= t + 1e-9 then return s[i] end end end
local hitT = nil
for _, s in ipairs(res.segs[1]) do if s.vx then hitT = s.t break end end
local s0, s1 = segAfter(res, 0, hitT), segAfter(res, 1, hitT)
local vin = 1.0 - P.DECEL * hitT
check("r29 pool: a straight stun shot -- the 1 met first, it leaves at 97.5 % of the cue ball's speed, the cue ball keeps 2.5 %",
    res.first == 1 and math.abs(s1.vx - vin * (1 + P.E_BALL) / 2) < 1e-9 and math.abs(s0.vx - vin * (1 - P.E_BALL) / 2) < 1e-9 and
    math.abs(s1.vy) < 1e-12, { res.first, s1.vx, s0.vx })
check("r29 pool: ...the contact when the centres are 2R apart (to a micrometre)", math.abs((s1.x - s0.x) - 2 * R) < 1e-6, s1.x - s0.x)
-- follow and draw
local rf = P.simulate(setup({ { 0, -0.8, 0.0 }, { 1, 0.0, 0.0 } }), 0.0, 1.0, 1.0)
local rd = P.simulate(setup({ { 0, -0.8, 0.0 }, { 1, 0.0, 0.0 } }), 0.0, 1.0, -1.0)
check("r29 pool: follow carries the cue ball on after the hit, draw brings it back", rf.balls[0].x > 0.2 and rd.balls[0].x < -0.3,
    { rf.balls[0].x, rd.balls[0].x })
-- a cut shot: the object ball leaves along the line of centres
local rc = P.simulate(setup({ { 0, -0.8, 0.0 }, { 2, 0.0, R } }), 0.0, 1.5, 0)
local c2 = nil
for _, s in ipairs(rc.segs[2]) do if s.vx then c2 = s break end end
check("r29 pool: a half-ball cut sends the object ball along the line of centres (30 deg)",
    c2 and math.abs(math.deg(math.atan(c2.vy, c2.vx)) - 30.0) < 0.5, c2 and math.deg(math.atan(c2.vy, c2.vx)))
-- 4. a cushion
local rcu = P.simulate(setup({ { 0, 0.3, 0.0 } }), math.pi / 2, 2.0, 0)
local back = nil
for _, s in ipairs(rcu.segs[0]) do if s.vy and s.vy < 0 then back = s break end end
local vat = 2.0 - P.DECEL * ((P.YL - R) - 0.0) / 2.0     -- close enough to look for the ratio below
check("r29 pool: a ball into a cushion comes back with 76 % of the speed into it, its centre R off the nose",
    back and math.abs(back.y - (P.YL - R)) < 1e-9 and math.abs(-back.vy / math.sqrt(2.0 ^ 2 - 2 * P.DECEL * (P.YL - R)) - P.E_CUSHION) < 1e-6 and
    rcu.cushions >= 1, back and { back.y, back.vy })
-- 5. the pockets: along each corner's diagonal and straight into a side pocket
for k = 1, 4 do
    local pk = P.POCKETS[k]
    local sx, sy = pk.x > 0 and 1 or -1, pk.y > 0 and 1 or -1
    local start = { 0, pk.x - sx * 0.9, pk.y - sy * 0.9 * (P.YL / P.XL) }
    local ang = math.atan(pk.y - start[3], pk.x - start[2])
    local rp = P.simulate(setup({ start }), ang, 2.0, 0)
    check(("r29 pool: a ball rolled into %s drops there"):format(pk.name), #rp.pocketed == 1 and rp.pocketed[1].pocket == k,
        rp.pocketed[1] and rp.pocketed[1].pocket)
end
for k = 5, 6 do
    local pk = P.POCKETS[k]
    local rp = P.simulate(setup({ { 0, 0.0, 0.0 } }), pk.y > 0 and math.pi / 2 or -math.pi / 2, 1.5, 0)
    check(("r29 pool: a ball rolled straight at %s drops there"):format(pk.name), #rp.pocketed == 1 and rp.pocketed[1].pocket == k)
end
-- a ball along a long cushion past a side pocket's mouth: the jaws, not a drop
local rj = P.simulate(setup({ { 0, -1.0, P.YL - R - 0.003 } }), 0.0, 1.2, 0)
check("r29 pool: a ball hugging the long cushion past the side pocket stays on the table or drops in it (no escape)",
    restOk(rj) and (rj.balls[0].on or #rj.pocketed == 1))
-- 6. the break: from the kitchen, full power
local brk = P.rack(function(a, b) return math.floor((a + b) / 2) end)
local clk = H_OS.clock()
local rb = P.simulate(brk, 0.0, P.speed(1.0), 0)
local ms = (H_OS.clock() - clk) * 1000
local moved = 0
for n = 1, 15 do if dist(rb.balls[n], brk[n]) > 0.05 or not rb.balls[n].on then moved = moved + 1 end end
local okB, badB = restOk(rb)
check(("r29 pool: the break (%.1f m/s) spreads the rack (%d of 15 moved), %d events, %.1f s, simulated in %.0f ms"):format(
    P.speed(1.0), moved, rb.events, rb.t, ms), moved >= 12 and rb.t < P.MAX_T and ms < 2000 and rb.first ~= nil, { moved, rb.events, ms })
check("r29 pool: ...nothing overlaps at rest, nothing off the felt", okB, badB)
local okR, worst = replayOk(rb)
check("r29 pool: ...every game's replay of the segments ends exactly where the server's balls are", okR, worst)
-- 7. determinism
local rb2 = P.simulate(brk, 0.0, P.speed(1.0), 0)
local same = rb2.t == rb.t and rb2.events == rb.events
for n = 0, 15 do
    if rb2.balls[n].x ~= rb.balls[n].x or rb2.balls[n].y ~= rb.balls[n].y or rb2.balls[n].on ~= rb.balls[n].on then same = false end
end
check("r29 pool: the same shot twice -- the same to the last bit", same)
-- 8. a fuzz: 300 random shots from random positions
local seed = 2909
local function rnd() seed = (seed * 1103515245 + 12345) % 2147483648 return seed / 2147483648 end
local failsF, maxMsF, eventsF, pottedF = {}, 0, 0, 0
for i = 1, 300 do
    local balls = {}
    local tries = 0
    for n = 0, 15 do
        if n == 0 or rnd() < 0.7 then
            repeat
                tries = tries + 1
                local x, y = (rnd() * 2 - 1) * (P.XL - R - 0.01), (rnd() * 2 - 1) * (P.YL - R - 0.01)
                local ok = P.placeOk(balls, x, y, false)
                if ok and balls[0] and (balls[0].x - x) ^ 2 + (balls[0].y - y) ^ 2 < (2 * R + 0.002) ^ 2 then ok = false end
                if ok then balls[n] = { n = n, x = x, y = y, on = true } end
            until balls[n] or tries > 5000
        end
    end
    local c0 = H_OS.clock()
    local r_ = P.simulate(balls, rnd() * 2 * math.pi, P.speed(rnd()), rnd() * 2 - 1)
    maxMsF = math.max(maxMsF, (H_OS.clock() - c0) * 1000)
    eventsF = eventsF + r_.events
    pottedF = pottedF + #r_.pocketed
    local okx, bad = restOk(r_)
    local okr = replayOk(r_)
    if not okx or not okr then failsF[#failsF + 1] = ("shot %d: %s%s"):format(i, table.concat(bad, "; "), okr and "" or " (replay)") end
end
check(("r29 pool: 300 random shots -- nothing ever overlaps at rest, sits in a cushion or a jaw or leaves the table, every replay exact (%d events, %d balls down, the slowest simulated in %.0f ms)"):format(
    eventsF, pottedF, maxMsF), #failsF == 0 and maxMsF < 2000, failsF[1])
-- 9. the cue ball's place
local bb = setup({ { 0, -1.0, 0.0 }, { 3, 0.2, 0.1 } })
check("r29 pool: ball in hand -- not on a ball, not off the felt, not in a pocket, in the kitchen for the break",
    P.placeOk(bb, -1.0, 0.2, true) and not P.placeOk(bb, 0.2 + R, 0.1, false) and not P.placeOk(bb, 1.5, 0, false) and
    not P.placeOk(bb, 0.0, 0.0, true) and P.placeOk(bb, 0.0, 0.0, false) and not P.placeOk(bb, P.POCKETS[1].x + 0.06, P.POCKETS[1].y + 0.06, false))
-- 10. 8-ball's verdicts
local function J(g, r)
    g.groups = g.groups or {}
    g.shooter = g.shooter or 1
    g.before = g.before or rk
    return P.judge(g, r)
end
local function shot(first, pocketed, rails) return { first = first, pocketed = pocketed or {}, rails = rails or 0 } end
local bef = {}
for n = 0, 15 do bef[n] = { n = n, x = 0, y = 0, on = true } end
local cleared = {}
for n = 0, 15 do cleared[n] = { n = n, x = 0, y = 0, on = not (n >= 1 and n <= 7) } end
local v
v = J({ isBreak = false }, shot(3, { { n = 0, pocket = 1 } }, 1))
check("r29 pool: a scratch is a foul (ball in hand)", v.foul and v.foul:find("scratch") and v.ballInHand and not v.keep)
v = J({ isBreak = false }, shot(nil))
check("r29 pool: meeting no ball is a foul", v.foul and v.foul:find("no ball"))
v = J({ isBreak = false, groups = { "solids", "stripes" }, before = bef }, shot(12, {}, 2))
check("r29 pool: the wrong group first is a foul", v.foul and v.foul:find("first ball"))
v = J({ isBreak = false, before = bef }, shot(8, {}, 2))
check("r29 pool: on an open table the 8 first is a foul", v.foul and v.foul:find("open table"))
v = J({ isBreak = false, groups = { "solids", "stripes" }, before = bef }, shot(2, {}, 0))
check("r29 pool: no cushion after the contact and nothing down is a foul", v.foul and v.foul:find("cushion"))
v = J({ isBreak = false, groups = { "solids", "stripes" }, before = bef }, shot(2, { { n = 2, pocket = 3 } }, 0))
check("r29 pool: your own ball down: no foul, you keep the table", not v.foul and v.keep)
v = J({ isBreak = false, groups = { "solids", "stripes" }, before = bef }, shot(2, { { n = 11, pocket = 3 } }, 1))
check("r29 pool: only the other's ball down: no foul, the turn passes", not v.foul and not v.keep)
v = J({ isBreak = false, before = bef }, shot(5, { { n = 13, pocket = 2 }, { n = 5, pocket = 1 } }, 1))
check("r29 pool: the open table -- the first ball down gives the group (stripes), you keep the table", v.assign == "stripes" and v.keep)
v = J({ isBreak = false, groups = { "solids", "stripes" }, before = bef }, shot(1, { { n = 8, pocket = 4 } }, 1))
check("r29 pool: the 8 down before your group is cleared: you lose", v.lose == 1 and not v.win)
v = J({ isBreak = false, groups = { "solids", "stripes" }, before = cleared }, shot(8, { { n = 8, pocket = 4 } }, 1))
check("r29 pool: the 8 down after clearing your group: you win", v.win == 1)
v = J({ isBreak = false, groups = { "solids", "stripes" }, before = cleared }, shot(8, { { n = 8, pocket = 4 }, { n = 0, pocket = 2 } }, 1))
check("r29 pool: the 8 down with a scratch: you lose", v.lose == 1 and v.msg:find("foul"))
v = J({ isBreak = false, groups = { "solids", "stripes" }, before = cleared }, shot(9, {}, 1))
check("r29 pool: your group cleared, the 8 must be met first", v.foul and v.foul:find("the 8 must be met first"))
v = J({ isBreak = true, before = rk }, shot(1, { { n = 8, pocket = 3 } }, 3))
check("r29 pool: the 8 down on the break is spotted again (no win, no loss)", v.respot8 and not v.win and not v.lose)
v = J({ isBreak = true, before = rk }, shot(1, { { n = 4, pocket = 3 } }, 3))
check("r29 pool: a ball down on the break: the breaker keeps the table, still open", v.keep and not v.assign)
v = J({ isBreak = true, before = rk }, shot(1, {}, 0))
check("r29 pool: a break with nothing down and no cushion is no foul (the turn passes)", not v.foul and not v.keep)
local sx, sy = P.spotFree(rk, 8)
check("r29 pool: the 8's spot: the foot spot or behind it, clear of the balls there", sx >= P.FOOT.x and sy == 0.0 and
    (function() for n = 0, 15 do if n ~= 8 and rk[n].on and (rk[n].x - sx) ^ 2 + rk[n].y ^ 2 < (2 * R) ^ 2 then return false end end return true end)())
-- r36: the server's budget -- Open77 ends an entry after 10,000,000 Lua instructions (its loop never resumes). r29's 5 ms
-- steps took up to 24 million for a break: the table's loop died there. Counted here as the VM counts them: the whole
-- shot, and the most between two of the simulation's yields (onStep: the server Waits there)
local function counted(fn)
    local n = 0
    H_DEBUG.sethook(function() n = n + 1000 end, "", 1000)
    local ok, r_ = pcall(fn)
    H_DEBUG.sethook()
    return n, ok and r_ or nil
end
local worstAll, worstSeg, yields, breaks = 0, 0, 0, 0
local seedB = 3601
local function rndB() seedB = (seedB * 1103515245 + 12345) % 2147483648 return seedB / 2147483648 end
for i = 1, 40 do
    local rk2 = P.rack(function(a, b) return a + math.floor(rndB() * (b - a + 1)) end)
    local ang = math.atan(P.FOOT.y - rk2[0].y, P.FOOT.x - rk2[0].x) + (rndB() - 0.5) * 0.06
    local seg, lastMark = 0, 0
    local nAll = counted(function()
        return P.simulate(rk2, ang, P.speed(1.0), rndB() * 2 - 1, function()
            yields = yields + 1
        end)
    end)
    -- the most between yields: the shot again, its count read at each yield
    local marks = {}
    local n2 = 0
    H_DEBUG.sethook(function() n2 = n2 + 1000 end, "", 1000)
    P.simulate(rk2, ang, P.speed(1.0), 0, function() marks[#marks + 1] = n2 end)
    H_DEBUG.sethook()
    marks[#marks + 1] = n2
    for k = 1, #marks do seg = math.max(seg, marks[k] - (marks[k - 1] or 0)) end
    worstAll, worstSeg, breaks = math.max(worstAll, nAll), math.max(worstSeg, seg), breaks + 1
end
check(("r36 pool: within the server's budget -- 40 full-power breaks: at most %d Lua instructions a shot (r29: 24.5 million), "
    .. "at most %d between two yields (the budget: 10 million an entry); %d yields"):format(worstAll, worstSeg, yields),
    breaks == 40 and worstAll < 6000000 and worstSeg < 2500000, { all = worstAll, seg = worstSeg })
check("r29 pool: no Lua errors", (H.errors or 0) == 0, H.errors)
return results
end

return T
