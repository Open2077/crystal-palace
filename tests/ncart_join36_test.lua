-- crystal_palace (shared): r36 -- the train elevator's car onto the other line by itself (shared/ncart.lua NC.joinPlan).
-- The owner (2026-12-01): "towards the end of the ride on the train it seams to be stopping and freezing saying waiting for
-- penthouse line next then afterawile the screen goes black and the cart starts again fix fully in the right way".
-- r30..r35's car waited at the other line's signal for that line's train 1 -- the only one on the spur's track A -- to
-- pass the turnout (up to a whole cycle of the line: 4 to 6.5 minutes) and the rider was cut into its last car under a
-- fade. Now the car backs past the turnout onto the loop, changes ends and runs on by itself: express to the platform, or
-- behind train 1 to couple on as its third car where it stands. Every ride from each station to each station of the
-- other lines, at two boarding times: a plan for each; both kinds used; the wait at the signal short; the car's way
-- continuous; clear of train 1 while alone; coupled exactly behind it; within the server's instruction budget.
-- Run by run_tests.py after harness.lua, shared/station.lua and shared/config.lua, with shared/ncart.lua.
local T = {}
function T.run()
local results = {}
local function check(name, cond, detail)
    results[#results + 1] = { name = name, ok = cond and true or false, detail = detail }
end
local NC = CrystalPalace.ncart
local dbg = H_DEBUG
local function counted(f, ...)
    local n = 0
    if dbg then dbg.sethook(function() n = n + 1 end, "", 1000) end
    local a, b = f(...)
    if dbg then dbg.sethook() end
    return n * 1000, a, b
end
local ids = {}
for sid in pairs(NC.stations) do ids[#ids + 1] = sid end
table.sort(ids)
local n, none, kinds = 0, {}, { express = 0, couple = 0 }
local waits, maxWait, sumWait = 0, 0, 0
local maxInstr, sumInstr = 0, 0
local jumps, worstStep = {}, 0
local close, closest = {}, math.huge
local badCouple, badMarks = {}, {}
local nSlowed, slowestSpur, slowestLift = 0, math.huge, math.huge
local Tbase = 5300000
for ia, a in ipairs(ids) do
    for _, b in ipairs(ids) do
        local sa, sb = NC.stations[a], NC.stations[b]
        if sa.line ~= sb.line then
            for rep = 0, 1 do
                local Tb0 = Tbase + 61.7 * ((ia + rep * 7) % 13) + rep * 997
                local Tb = NC.nextDwellAt(sa.line, 1, Tb0, sa.index) + 1.0
                local instr, sch, why = counted(NC.rideSchedule, a, b, 1, Tb, 1)
                n = n + 1
                if instr > maxInstr then maxInstr = instr end
                sumInstr = sumInstr + instr
                if not sch then
                    none[#none + 1] = a .. ">" .. b .. " (" .. tostring(why) .. ")"
                else
                    kinds[sch.join] = (kinds[sch.join] or 0) + 1
                    if sch.slowed then nSlowed = nSlowed + 1 end
                    local nSp = 0
                    for _, g in ipairs(sch.legs) do
                        if g.kind == "lift" and g.v < slowestLift then slowestLift = g.v end
                        if g.kind == "spur" then
                            nSp = nSp + 1
                            if nSp == 2 then
                                local d = g.d0 - NC.HOLD
                                local vc = d / math.max(1e-6, g.motion.T - 0.0)
                                -- the cruise speed of the run down the other spur (its motion's top speed)
                                local top = 0
                                for k = 0, 40 do local _, v = g.motion.at(g.motion.T * k / 40) if v > top then top = v end end
                                if top < slowestSpur then slowestSpur = top end
                            end
                        end
                    end
                    local w = 0
                    local iHold, iBack, iRun
                    for i, g in ipairs(sch.legs) do
                        if g.kind == "hold" then w = w + (g.t1 - g.t0) iHold = i end
                        if g.kind == "back" then iBack = i end
                        if g.kind == "run" then iRun = i end
                    end
                    waits = waits + 1
                    sumWait = sumWait + w
                    if w > maxWait then maxWait = w end
                    -- the way from the other spur's signal to the end, every 0.1 s: continuous; alone, clear of train 1
                    local lb = sb.line
                    local prev = nil
                    local from = sch.legs[(iHold or iBack) - 1].t1 - 2.0
                    local t = from
                    while t <= sch.T1 do
                        local p = NC.rideAt(sch, t)
                        if prev then
                            local d = math.sqrt((p.x - prev.x) ^ 2 + (p.y - prev.y) ^ 2 + (p.z - prev.z) ^ 2)
                            if d > worstStep then worstStep = d end
                            if d > 2.05 and #jumps < 5 then jumps[#jumps + 1] = ("%s>%s at %.1f s (%s): %.2f m"):format(a, b, t - Tb, p.kind, d) end
                        end
                        prev = p
                        local coupling = sch.join == "couple" and t > sch.legs[iRun].t1 - 6.0
                        if (p.kind == "back" or p.kind == "turn" or p.kind == "run") and not coupling then
                            local tr = NC.trainAt(lb, 1, t)
                            for u = 0, NC.units - 1 do
                                local ux, uy = NC.unitAt(lb, tr.s, u, 1)
                                local dc = math.sqrt((ux - p.x) ^ 2 + (uy - p.y) ^ 2)
                                if dc < closest then closest = dc end
                                if dc < NC.pitch + 2.5 and math.abs(p.z - NC.lines[lb].z) < 1.0 and #close < 5 then
                                    close[#close + 1] = ("%s>%s at %.1f s (%s): %.1f m"):format(a, b, t - Tb, p.kind, dc)
                                end
                            end
                        end
                        t = t + 0.1
                    end
                    if sch.join == "couple" then
                        local g = sch.legs[#sch.legs]
                        local tm = (g.t0 + g.t1) / 2
                        local p = NC.rideAt(sch, tm)
                        local tr = NC.trainAt(lb, 1, tm)
                        local ux, uy = NC.unitAt(lb, tr.s, NC.units, 1)
                        if not (g.kind == "line" and g.k == 1 and g.u == NC.units and p.link and
                                math.abs(p.x - ux) < 1e-6 and math.abs(p.y - uy) < 1e-6) then
                            badCouple[#badCouple + 1] = a .. ">" .. b
                        end
                    end
                    -- the marks: onto the line; express passes stations (no stops), coupled says so and stops with it
                    local mk = {}
                    for _, m in ipairs(sch.marks) do mk[m.kind] = (mk[m.kind] or 0) + 1 end
                    if not mk.line or (sch.join == "couple" and not mk.join) or (sch.join == "express" and mk.join) then
                        badMarks[#badMarks + 1] = a .. ">" .. b
                    end
                end
            end
        end
    end
end
check(("r36 ncart join: every ride to another line has a plan (%d rides)"):format(n), #none == 0, none)
check(("r36 ncart join: both ways onto the other line are used: express %d, coupled %d"):format(kinds.express or 0, kinds.couple or 0),
    (kinds.express or 0) > n / 5 and (kinds.couple or 0) > n / 10, kinds)
check(("r36 ncart join: the car stands at the other line's signal at most %.1f s, %.1f s on average (r30..r35: until that "
    .. "line's train passed, up to a whole cycle: 4 to 6.5 min)"):format(maxWait, sumWait / math.max(1, waits)),
    maxWait <= 15.0 and sumWait / waits < 4.0, maxWait)      -- r41: 12 -> 15 s (the S-shaped ramps: 13.7 s at most)
check(("r36 ncart join: the rest of a wait is taken up by a slower run down the spur and a slower lift (%d ride(s); the "
    .. "slowest spur %.1f m/s, lift %.1f m/s)"):format(nSlowed, slowestSpur, slowestLift),
    nSlowed > n / 20 and slowestSpur >= NC.SLOW_SPUR - 1e-6 and slowestLift >= NC.SLOW_LIFT - 1e-6, { nSlowed, slowestSpur, slowestLift })
check(("r36 ncart join: the car's way onto the line and on is continuous: no jump, no cut (at most %.2f m in 0.1 s)"):format(worstStep),
    #jumps == 0, jumps)
check(("r36 ncart join: alone on the other line the car keeps clear of its train 1 (the cars' middles at least %.1f m apart; "
    .. "a car's length %.1f m)"):format(closest, NC.pitch), #close == 0, close)
check("r36 ncart join: coupled on, the car is train 1's third car exactly (unit " .. NC.units .. ")", #badCouple == 0, badCouple)
check("r36 ncart join: the rider is told: onto the line; the stations passed (express) or the coupling and the stops",
    #badMarks == 0, badMarks)
check(("r36 ncart join: within the server's budget: at most %.2f M instructions a schedule (%.2f M on average; an entry has 10 M)")
    :format(maxInstr / 1e6, sumInstr / math.max(1, n) / 1e6), dbg == nil or maxInstr < 2.5e6, maxInstr)
-- r41 ncart: the ramps are S-shaped ("i want the ncart train to be smoothed more"): the same metres in the same seconds, no
-- jolt at either end of a ramp
do
    local RD, a, v = NC.runDist, NC.accel, NC.speed
    local function straight(d, tau)                          -- the ramps as they were (straight)
        if tau <= 0 then return 0.0 end
        local ta = v / a
        local da = 0.5 * a * ta * ta
        if 2.0 * da >= d then
            ta = math.sqrt(d / a)
            local vp = a * ta
            if tau <= ta then return 0.5 * a * tau * tau end
            local u = math.min(tau - ta, ta)
            return d / 2.0 + vp * u - 0.5 * a * u * u
        end
        local tc = (d - 2.0 * da) / v
        if tau <= ta then return 0.5 * a * tau * tau end
        if tau <= ta + tc then return da + v * (tau - ta) end
        local u = math.min(tau - ta - tc, ta)
        return da + v * tc + v * u - 0.5 * a * u * u
    end
    local worst, back, ends, off, accS, accE, peak = 0.0, 0, 0.0, 0.0, 0.0, 0.0, 0.0
    for _, d in ipairs({ 12.0, 60.0, 400.0, 2500.0 }) do
        local ta = v / a
        local T = (a * ta * ta >= d) and 2.0 * math.sqrt(d / a) or (d / v + v / a)
        local h, prev = T / 4000.0, 0.0
        for i = 1, 4000 do
            local x = RD(d, a, v, i * h)
            if x < prev - 1e-9 then back = back + 1 end
            worst = math.max(worst, math.abs(x - straight(d, i * h)))
            if i >= 2 and i <= 3999 then
                local acc = (RD(d, a, v, (i + 1) * h) - 2.0 * x + RD(d, a, v, (i - 1) * h)) / (h * h)
                peak = math.max(peak, math.abs(acc))
            end
            prev = x
        end
        ends = math.max(ends, math.abs(RD(d, a, v, T) - d), math.abs(RD(d, a, v, T + 5.0) - d))
        off = math.max(off, math.abs(RD(d, a, v, T / 2.0) - d / 2.0))
        accS = math.max(accS, 2.0 * RD(d, a, v, 0.1) / 0.01)                 -- the acceleration over the first 0.1 s
        accE = math.max(accE, 2.0 * (d - RD(d, a, v, T - 0.1)) / 0.01)       -- ... and over the last
    end
    check(("r41 ncart ramps: a run still ends on its metres in its seconds (%.6f m off at most), is half way at half time (%.6f m "
        .. "off), never goes back"):format(ends, off), ends < 1e-6 and off < 1e-6 and back == 0, { ends, off, back })
    check(("r41 ncart ramps: it pulls away and stops without a jolt: the acceleration over the first and the last 0.1 s is %.3f and "
        .. "%.3f m/s2 (a straight ramp: %.2f at once); %.2f at the most in a ramp (4/3 of it); within a ramp the car is at most "
        .. "%.1f m from where the straight ramp put it"):format(accS, accE, a, peak, worst),
        accS < 0.15 * a and accE < 0.15 * a and peak < 1.34 * a + 0.01 and peak > 1.2 * a and worst > 0.5 and
        worst < 0.03 * v * v / a + 0.01, { accS, accE, peak, worst })
end
return results
end
return T
