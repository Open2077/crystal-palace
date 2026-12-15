-- crystal_palace: NCART in Night City -- the timetable (r33: shared/citycart_data.lua, shared/citycart.lua). Run by
-- run_tests.py after harness.lua and shared/station.lua, with shared/citycart_data.lua and shared/citycart.lua. Pure:
-- no game, no server -- every line's train over a whole period, the stops, the units, the journeys between every two
-- stations, the stations' halls.
local T = {}

function T.run()
local results = {}
local function check(name, cond, detail) results[#results + 1] = { name = name, ok = cond and true or false, detail = detail } end
local CC = CrystalPalace.city
local D = CrystalPalace.cityData

check("r33 city: the data and the timetable are there: 19 stations, 6 lines", CC and CC.ok and #CC.stationOrder == 19 and
    #CC.order == 6, CC and (#CC.stationOrder .. " stations, " .. #CC.order .. " lines"))
local want = { CL = "loop", WL = "shuttle", SL = "shuttle", PL = "shuttle", AL = "shuttle", KL = "shuttle" }
local okKinds = true
for lid, k in pairs(want) do if not CC.lines[lid] or CC.lines[lid].kind ~= k then okKinds = false end end
check("r33 city: the City Loop runs round, the other five out and back", okKinds)

-- every station served, each by the lines that say they call there
local served, okServe = 0, true
for _, sid in ipairs(CC.stationOrder) do
    local st = CC.stations[sid]
    if #st.lines > 0 then served = served + 1 end
    for _, lid in ipairs(st.lines) do if #CC.stopsOf(CC.lines[lid], sid) == 0 then okServe = false end end
end
check("r33 city: every station has a line, and every line it lists stops there", served == 19 and okServe, served)

-- each line's events: back to back over its period, dwells at its stops, runs between them
local okEv, evNote = true, nil
for _, lid in ipairs(CC.order) do
    local ln = CC.lines[lid]
    local t = 0.0
    for i, e in ipairs(ln.events) do
        if math.abs(e.t0 - t) > 1e-3 or e.t1 < e.t0 then okEv, evNote = false, lid .. " event " .. i end
        t = e.t1
    end
    if math.abs(t - ln.period) > 1e-3 then okEv, evNote = false, lid .. " ends at " .. t .. " of " .. ln.period end
end
check("r33 city: every line's events run back to back over exactly its period", okEv, evNote)
check("r33 city: the Watson and Santo Domingo lines share the City Loop's period (one clock, offset)",
    CC.lines.WL.period == CC.lines.CL.period and CC.lines.SL.period == CC.lines.CL.period and CC.lines.WL.phase ~= CC.lines.SL.phase,
    CC.lines.CL.period)

-- the train over a whole period: no jumps, standing at its stops' spots
local okRun, runNote, okSpot, spotNote, maxSpeed = true, nil, true, nil, 0
for _, lid in ipairs(CC.order) do
    local ln = CC.lines[lid]
    local prev = nil
    for k = 0, math.floor(ln.period * 4) do
        local Tk = 1000.0 + k * 0.25 - ln.phase
        local tr = CC.trainAt(lid, Tk)
        local x, y, z = CC.pathAt(lid, tr.s)
        if prev then
            local d = math.sqrt((x - prev[1]) ^ 2 + (y - prev[2]) ^ 2 + (z - prev[3]) ^ 2)
            if d / 0.25 > maxSpeed then maxSpeed = d / 0.25 end
            if d > CC.speed * 0.25 + 0.6 then okRun, runNote = false, ("%s jumps %.2f m at %.2f"):format(lid, d, Tk) end
        end
        prev = { x, y, z }
        if tr.state == "dwell" then
            local stp = ln.stops[tr.stop]
            local p = CC.stations[stp.st].platforms[stp.plat]
            local sx, sy, sz = CC.pathAt(lid, stp.s)
            local dSpot = math.sqrt((sx - p[1]) ^ 2 + (sy - p[2]) ^ 2 + (sz - p[3]) ^ 2)
            local ds = math.abs(((tr.s - stp.s + ln.L / 2) % ln.L) - ln.L / 2)
            local want = stp.fold and CC.LENGTH / 2.0 or 0.0
            if dSpot > 0.3 or math.abs(ds - want) > 0.6 then
                okSpot, spotNote = false, ("%s at %s: the spot %.2f m off the route, the train's middle %.2f m from it"):format(lid,
                    stp.st, dSpot, ds)
            end
        end
    end
end
check("r33 city: over a whole period every train runs smoothly (never faster than the line's speed, no jump)", okRun,
    runNote or ("%.1f m/s at most"):format(maxSpeed))
check("r33 city: a standing train stands at its platform: running through, its middle on the game's own spot; turned round, "
    .. "its whole length on the side it came from (within 0.6 m)", okSpot, spotNote)

-- the shared rails: the Watson and Santo Domingo trains never near the City Loop's
local function minSep(a, b)
    local best = math.huge
    for k = 0, math.floor(CC.lines[a].period * 2) do
        local Tk = 5000.0 + k * 0.5
        local ta, tb = CC.trainAt(a, Tk), CC.trainAt(b, Tk)
        local ax, ay, az = CC.pathAt(a, ta.s)
        local bx, by, bz = CC.pathAt(b, tb.s)
        local d = math.sqrt((ax - bx) ^ 2 + (ay - by) ^ 2 + (az - bz) ^ 2)
        if d < best then best = d end
    end
    return best
end
local sW, sS, sWS = minSep("CL", "WL"), minSep("CL", "SL"), minSep("WL", "SL")
check("r33 city: on the shared rails no two trains ever meet: the Watson and Santo Domingo trains never within 120 m of "
    .. "the City Loop's (or each other's)", sW >= 120 and sS >= 120 and sWS >= 120,
    ("%.0f m, %.0f m, %.0f m"):format(sW, sS, sWS))

-- the units: back to back, the middles a unit and a gap apart, pitched with the rails -- the train as it runs, every
-- second of its period (standing at a stop it turns round at too: its two halves of that dwell, either way round)
local okU, uNote = true, nil
local maxPitch, maxWhere = 0, ""
for _, lid in ipairs(CC.order) do
    local ln = CC.lines[lid]
    for k = 0, math.floor(ln.period) do
        local Tk = 2000.0 + k - ln.phase
        local tr = CC.trainAt(lid, Tk)
        local s = tr.s
        local us = CC.unitsAt(lid, s, tr.par)
        local d = math.sqrt((us[1].mx - us[2].mx) ^ 2 + (us[1].my - us[2].my) ^ 2 + (us[1].mz - us[2].mz) ^ 2)
        -- the middles a unit and a gap apart along the rails (straight across, a little less on a bend: at least 19 m)
        local alongRails = math.abs(((us[1].s - us[1].sgn * CC.PIVOT_OFF) - (us[2].s - us[2].sgn * CC.PIVOT_OFF)))
        if math.abs(alongRails - (CC.UNIT_LEN + CC.GAP)) > 1e-6 or d > CC.UNIT_LEN + CC.GAP + 0.05 or d < 19.0 then
            okU, uNote = false, ("%s at %.0f: %.2f m apart (%.2f along the rails)"):format(lid, s, d, alongRails)
        end
        -- back to back: each unit's nose faces away from the other's middle (within 40 degrees: the game's rails bend
        -- tightly in places -- by Downtown North, a radius of about 19 m -- and each unit is a rigid 20.7 m body)
        for u = 1, 2 do
            local a, b = us[u], us[3 - u]
            local vx, vy = a.mx - b.mx, a.my - b.my
            local n = math.sqrt(vx * vx + vy * vy)
            local dot = (math.cos(math.rad(a.hdg)) * vx + math.sin(math.rad(a.hdg)) * vy) / n
            if dot < math.cos(math.rad(40.0)) then
                okU, uNote = false, ("%s at %.0f: unit %d's nose %.0f deg off outwards"):format(lid, s, u - 1, math.deg(math.acos(dot)))
            end
        end
        local dy = math.abs((((us[1].yaw - us[2].yaw) % 360.0) - 180.0))
        if dy > 60.0 then okU, uNote = false, ("%s at %.0f: yaws %.1f / %.1f"):format(lid, s, us[1].yaw, us[2].yaw) end
        -- pitched with the rails: nose up where the rails ahead of the unit (the way its nose faces) are higher than behind
        -- it, down where lower, as steeply as the rails between its bogies (6.5 m either side of its pivot) -- whichever
        -- way round it runs
        for u = 1, 2 do
            local q = us[u]
            local ax, ay, az = CC.pathAt(lid, q.s + q.sgn * 6.5)
            local bx, by, bz = CC.pathAt(lid, q.s - q.sgn * 6.5)
            local h = math.sqrt((ax - bx) ^ 2 + (ay - by) ^ 2)
            local want = math.deg(math.atan(az - bz, h))
            if math.abs(q.pitch - want) > 0.05 then
                okU, uNote = false, ("%s at %.0f: unit %d pitched %.2f, its rails %.2f"):format(lid, s, u - 1, q.pitch, want)
            end
        end
        for u = 1, 2 do
            if math.abs(us[u].pitch) > maxPitch then maxPitch, maxWhere = math.abs(us[u].pitch), ("%s at %.0f"):format(lid, s) end
        end
    end
end
check("r33 city: a train's two units back to back (noses outwards, middles a unit and a gap apart along the rails), pitched with "
    .. "the rails, every second of every line's period",
    okU, uNote or ("steepest %.1f deg"):format(maxPitch))
check("r33 city: ...the rails climb and fall and the props follow them (the steepest is the game's own climb from Arasaka Tower "
    .. "to Vista del Rey, about 22 deg; nothing steeper than 25)", maxPitch > 2.0 and maxPitch < 25.0,
    ("%.1f deg (%s)"):format(maxPitch, maxWhere))

-- journeys: every station to every other, at most four legs, each leg's train standing where and when it says
local okJ, jNote, legsMax, pairs_ = true, nil, 0, 0
local T0 = 123456.0
for _, a in ipairs(CC.stationOrder) do
    for _, b in ipairs(CC.stationOrder) do
        if a ~= b then
            pairs_ = pairs_ + 1
            local plan, why = CC.journey(a, b, T0)
            if not plan then okJ, jNote = false, a .. ">" .. b .. ": " .. tostring(why) break end
            if #plan.legs > legsMax then legsMax = #plan.legs end
            local at = a
            local tPrev = T0
            for i, g in ipairs(plan.legs) do
                if g.from ~= at or g.Tb < tPrev - 1e-6 or g.Ta <= g.Tb then okJ, jNote = false, ("%s>%s leg %d"):format(a, b, i) end
                local trb, tra = CC.trainAt(g.line, g.Tb + 0.01), CC.trainAt(g.line, g.Ta + 0.01)
                if trb.state ~= "dwell" or trb.station ~= g.from or tra.state ~= "dwell" or tra.station ~= g.to then
                    okJ, jNote = false, ("%s>%s leg %d: the train not standing at its stations"):format(a, b, i)
                end
                at, tPrev = g.to, g.Ta + CC.CHANGE_S
            end
            if at ~= b then okJ, jNote = false, a .. ">" .. b .. " ends at " .. at end
        end
    end
end
check("r33 city: a journey from every station to every other (342), each leg's train standing at its stations when it says, "
    .. "changes after the last train stands", okJ and pairs_ == 342, jNote or (pairs_ .. " journeys, at most " .. legsMax .. " legs"))
local p1 = CC.journey("C07", "C01", T0)
check("r33 city: Downtown North to Arasaka Waterfront: the Watson Line, no change", p1 and #p1.legs == 1 and p1.legs[1].line == "WL")
local p2 = CC.journey("C01", "C19", T0)
check("r33 city: Arasaka Waterfront to Pacifica Stadium: Watson Line, City Loop, Santo Domingo Line, Pacifica Line",
    p2 and #p2.legs == 4 and p2.legs[1].line == "WL" and p2.legs[2].line == "CL" and p2.legs[3].line == "SL" and p2.legs[4].line == "PL",
    p2 and #p2.legs)
-- a standing train is boarded at once (doors open)
local trS = nil
local Tst = nil
for k = 0, 4000 do
    local tr = CC.trainAt("CL", 777.0 + k)
    if tr.state == "dwell" and tr.left > 10 then trS, Tst = tr, 777.0 + k break end
end
local p3 = trS and CC.journey(trS.station, trS.station == "C07" and "C11" or "C07", Tst)
check("r33 city: the City Loop's train standing with its doors open: boarded at once", p3 and math.abs(p3.legs[1].Tb - Tst) < 1e-6,
    p3 and (p3.legs[1].Tb - Tst))

-- the halls: each station's arrival marker is in its own hall; far from every station, none
local okH = true
for _, sid in ipairs(CC.stationOrder) do
    local a = CC.stations[sid].arrival
    local got, d, where = CC.stationAt(a[1], a[2], a[3])
    if got ~= sid or where ~= "hall" then okH = false end
end
check("r33 city: a player at a station's arrival marker is in its hall", okH)
check("r33 city: ...and nowhere near one, in no station", CC.stationAt(0.0, 0.0, 300.0) == nil)
local pl = CC.stations.C07.platforms.main
local g7, _, w7 = CC.stationAt(pl[1] + 10.0, pl[2], pl[3] + 1.0)
check("r33 city: on Downtown North's platform (by the train's spot): there", g7 == "C07" and w7 == "platform", tostring(w7))

-- the rider's car
local g = p1.legs[1]
local pa = CC.rideAt(g, 1, g.Tb + 0.5)
local pb = CC.rideAt(g, 1, g.Ta - 0.5)
local s0 = CC.stations.C07.platforms.main
check("r33 city: the rider's car: at the start by the boarding platform, at the end by the stop's (both ends turned round: "
    .. "the train its length short of the spot)", math.sqrt((pa.x - s0[1]) ^ 2 + (pa.y - s0[2]) ^ 2) < 35.0 and
    math.sqrt((pb.x - CC.stations.C01.platforms.main[1]) ^ 2 + (pb.y - CC.stations.C01.platforms.main[2]) ^ 2) < 35.0
    and math.abs(pa.floorZ - (pa.z - CC.FLOOR_DROP)) < 1e-6)
check("r33 city: seats: 28 a car, 56 a train; slot 15 is the left side's first", CC.SEATS_CAR == 28 and CC.SEATS_TRAIN == 56 and
    select(1, CC.seatSlot(15)) == -1 and select(2, CC.seatSlot(15)) == 0)
-- r41 city: the ramps are S-shaped ("i want the ncart train to be smoothed more"): the same metres in the same seconds, no
-- jolt at either end of a ramp
do
    local RD, a, v = CC.runDist, CC.accel, CC.speed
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
    check(("r41 city ramps: a run still ends on its metres in its seconds (%.6f m off at most), is half way at half time (%.6f m "
        .. "off), never goes back"):format(ends, off), ends < 1e-6 and off < 1e-6 and back == 0, { ends, off, back })
    check(("r41 city ramps: it pulls away and stops without a jolt: the acceleration over the first and the last 0.1 s is %.3f and "
        .. "%.3f m/s2 (a straight ramp: %.2f at once); %.2f at the most in a ramp (4/3 of it); within a ramp the car is at most "
        .. "%.1f m from where the straight ramp put it"):format(accS, accE, a, peak, worst),
        accS < 0.15 * a and accE < 0.15 * a and peak < 1.34 * a + 0.01 and peak > 1.2 * a and worst > 0.5 and
        worst < 0.03 * v * v / a + 0.01, { accS, accE, peak, worst })
end
return results
end

return T
