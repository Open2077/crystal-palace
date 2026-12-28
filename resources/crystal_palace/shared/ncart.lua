-- Crystal Palace (shared): NCART's timetable and geometry (r29, r29b: the train elevator).
--
-- Four hidden lines (layout.ncart, generated with the world build): each a closed loop that its trains run round
-- counter-clockwise, stopping at every station for `dwell` seconds. Every train of a line keeps the same timetable,
-- shifted by a whole cycle over the number of trains, from one clock: the server's wall clock (T = seconds since EPOCH).
-- The server (server/ncart.lua) and every game (client/ncart.lua) compute the same thing from it, so a train a player
-- sees standing at a platform is the train the server lets them board.
--   between two stations a train speeds up at `accel` to `speed`, cruises, and slows down at `accel` to stand with its
--   middle at the next platform's middle;
--   NC.trainAt(line, k, T): where train k of a line is (s along the loop, the station it stands at or runs to, how long);
--   NC.dwellingAt(station, T): the train standing at a station (its doors open until `doorsClose` before it leaves);
--   NC.nextArrival(station, T): seconds until the next train stands there;
--   NC.plan(from, to): a ride -- the same line: the stations passed and the real time of the train; another line: the
--   ride to the line's train elevator junction, the spur under the walkway, the lift, the other spur, the other line.
-- r32: each loop two tracks side by side (layout: verts, A -- the platforms' -- and vertsB, B, across from it), one train
-- on each: train 1 on A, train 2 on B, half a cycle apart. B's train stands across from A's at every station (the far
-- track; boarded with E as every train is) and stands a little longer or shorter so that its cycle is A's: the trains
-- keep their places on the clock. Only A meets the train elevator's spur: a ride to another line boards train 1.
-- r42 (the owner, 2026-12-27: "fix polish ncart ride smoothness fully end to end"): the way a train runs is not its track's
-- polyline any more but that line's mean over NC.SMOOTH metres either side (a curve without corners, from one place on it
-- to the next the heading turns evenly), a car stands with its middle between two points of it NC.BOGIE ahead and behind,
-- turned -- and on a climb pitched -- along them. The train elevator's spur is one way with the last 30 m of the loop
-- before its turnout: the rider's car leaves its train on a stretch where both are the same line, and comes back onto a
-- loop the same way: no blend, no step. The world's tunnels are built round these ways (generator/nc_track.py: the same
-- arithmetic). NC.carAt, NC.unitAt, NC.spurPoint, NC.rideAt.
-- Pure Lua: no native is called here. Both sides load it after shared/station.lua.
CrystalPalace = CrystalPalace or {}
local NC = { VERSION = "0.42.0", EPOCH = 1790000000, ok = false, lines = {}, stations = {}, order = {} }
CrystalPalace.ncart = NC
local LY = CrystalPalace.layout and CrystalPalace.layout.ncart
NC.layout = LY

-- atan2 in degrees without math.atan's two-argument form (as shared/station.lua does)
local function atan2d(dy, dx)
    local a
    if dx > 0 then a = math.atan(dy / dx)
    elseif dx < 0 then a = math.atan(dy / dx) + (dy >= 0 and math.pi or -math.pi)
    elseif dy > 0 then a = math.pi / 2
    elseif dy < 0 then a = -math.pi / 2
    else a = 0 end
    return math.deg(a)
end
NC.atan2d = atan2d

--- r41 (the owner, 2026-12-14: "i want the ncart train to be smoothed more"): the speed no longer changes in straight
--- ramps. A straight ramp switches the acceleration on and off at once -- a jolt as the train pulls away, as it reaches
--- its speed, as it begins to brake and, the one a rider feels most, as it stops. A ramp is an S now: over its first and
--- last quarter (RAMP_K) the acceleration eases in and out in a straight line, between them it is steady (4/3 of the
--- old one), so the speed leaves and meets each steady stretch without a corner. The S is symmetric: a ramp covers the
--- same metres in the same seconds as the straight one, so every run, lift and traverse takes exactly as long as
--- before (runTime, the timetable, the rides' schedules and the server's watch are untouched); only where the car is
--- WITHIN a ramp changes (a few metres on a full ramp).
local RAMP_K = 0.25                                         -- the share of a ramp at each end over which the acceleration eases in / out
local RAMP_A = 1.0 / (1.0 - RAMP_K)
local function sStep(x)                                     -- S: the share of the speed x of the way through a ramp
    if x <= 0.0 then return 0.0 elseif x >= 1.0 then return 1.0 end
    if x < RAMP_K then return RAMP_A * x * x / (2.0 * RAMP_K) end
    if x <= 1.0 - RAMP_K then return RAMP_A * (x - RAMP_K / 2.0) end
    local w = 1.0 - x
    return 1.0 - RAMP_A * w * w / (2.0 * RAMP_K)
end
local function sRamp(x)                                     -- the integral of S from 0 to x (1/2 at x = 1)
    if x <= 0.0 then return 0.0 elseif x >= 1.0 then return x - 0.5 end
    if x < RAMP_K then return RAMP_A * x * x * x / (6.0 * RAMP_K) end
    if x <= 1.0 - RAMP_K then
        return RAMP_A * (RAMP_K * RAMP_K / 6.0 + (x * x - RAMP_K * RAMP_K) / 2.0 - (RAMP_K / 2.0) * (x - RAMP_K))
    end
    local w = 1.0 - x
    return x - 0.5 + RAMP_A * w * w * w / (6.0 * RAMP_K)
end
NC.sStep, NC.sRamp, NC.RAMP_K = sStep, sRamp, RAMP_K

--- the distance covered tau seconds into a run of d metres (speeding up to v over v / a seconds, cruising, slowing to a
--- stop over as long: r41, in S-shaped ramps)
local function runDist(d, a, v, tau)
    if tau <= 0 then return 0.0 end
    local ta = v / a
    local da = 0.5 * a * ta * ta
    if 2.0 * da >= d then                                   -- too short to reach the speed: up half way, down again
        ta = math.sqrt(d / a)
        local vp = a * ta
        if tau <= ta then return vp * ta * sRamp(tau / ta) end
        local u = math.min(tau - ta, ta)
        return d / 2.0 + vp * u - vp * ta * sRamp(u / ta)
    end
    local tc = (d - 2.0 * da) / v
    if tau <= ta then return v * ta * sRamp(tau / ta) end
    if tau <= ta + tc then return da + v * (tau - ta) end
    local u = math.min(tau - ta - tc, ta)
    return da + v * tc + v * u - v * ta * sRamp(u / ta)
end
NC.runDist = runDist

--- the seconds a run of d metres takes
local function runTime(d, a, v)
    if d <= 0 then return 0.0 end
    local ta = v / a
    if a * ta * ta >= d then return 2.0 * math.sqrt(d / a) end
    return d / v + v / a
end
NC.runTime = runTime

-- ------------------------------------------------------------------ r42: the way
local WAY = (LY and LY.way) or {}
NC.SMOOTH = tonumber(WAY.smooth) or 7.5       -- a way: its polyline's mean over this far either side (m) ...
NC.BOGIE = tonumber(WAY.bogie) or 6.5         -- ... a car: between two points of it this far ahead of and behind its middle
NC.LEAD_IN = tonumber(WAY.leadIn) or 16.0     -- a car changes between a loop and a spur this far before the turnout

--- a way: a polyline ({ {x, y[, z]}, ... }; closed: round again to its first point), with its metres to each point (level
--- ones: x, y) and its integral to each point; its places count from u0 (an open one's first point)
local function newWay(P, closed, u0)
    local n = #P
    local m = closed and n or n - 1
    local cum, X, Y, Z = { 0.0 }, { 0.0 }, { 0.0 }, { 0.0 }
    for i = 1, m do
        local a, b = P[i], P[(i % n) + 1]
        local l = math.sqrt((b[1] - a[1]) ^ 2 + (b[2] - a[2]) ^ 2)
        cum[i + 1] = cum[i] + l
        X[i + 1] = X[i] + (a[1] + b[1]) * 0.5 * l
        Y[i + 1] = Y[i] + (a[2] + b[2]) * 0.5 * l
        Z[i + 1] = Z[i] + ((a[3] or 0.0) + (b[3] or 0.0)) * 0.5 * l
    end
    return { P = P, n = n, m = m, closed = closed == true, u0 = u0 or 0.0, cum = cum, X = X, Y = Y, Z = Z, L = cum[m + 1] }
end
NC.newWay = newWay

-- the segment of a way holding place v (0..L) and how far along it (0..1)
local function segOf(w, v)
    local cum = w.cum
    local lo, hi = 1, w.m
    while lo < hi do
        local mid = math.floor((lo + hi + 1) / 2)
        if cum[mid] <= v then lo = mid else hi = mid - 1 end
    end
    local l = cum[lo + 1] - cum[lo]
    return lo, l, l > 0 and (v - cum[lo]) / l or 0.0
end

-- the integral of a way's polyline from its first point to place v (0..L)
local function integral(w, v)
    local i, l, t = segOf(w, v)
    local a, b = w.P[i], w.P[(i % w.n) + 1]
    local h = t * t * 0.5
    local az, bz = a[3] or 0.0, b[3] or 0.0
    return w.X[i] + (a[1] * t + (b[1] - a[1]) * h) * l, w.Y[i] + (a[2] * t + (b[2] - a[2]) * h) * l,
        w.Z[i] + (az * t + (bz - az) * h) * l
end

-- the polyline itself at place v (0..L)
local function rawAt(w, v)
    local i, _, t = segOf(w, v)
    local a, b = w.P[i], w.P[(i % w.n) + 1]
    local az, bz = a[3] or 0.0, b[3] or 0.0
    return a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t, az + (bz - az) * t
end

--- the way at place u: the polyline's mean over u - NC.SMOOTH .. u + NC.SMOOTH (near an open one's ends over what there is,
--- the same either side): x, y, z
local function wayAt(w, u)
    local v, r = u - w.u0, NC.SMOOTH
    if w.closed then
        local a, b = v - r, v + r
        local na, nb = math.floor(a / w.L), math.floor(b / w.L)
        local ax, ay, az = integral(w, a - na * w.L)
        local bx, by, bz = integral(w, b - nb * w.L)
        local n, m = nb - na, w.m + 1
        return (bx - ax + n * w.X[m]) / (2.0 * r), (by - ay + n * w.Y[m]) / (2.0 * r), (bz - az + n * w.Z[m]) / (2.0 * r)
    end
    v = math.max(0.0, math.min(v, w.L))
    r = math.min(r, v, w.L - v)
    if r < 1e-6 then return rawAt(w, v) end
    local ax, ay, az = integral(w, v - r)
    local bx, by, bz = integral(w, v + r)
    return (bx - ax) / (2.0 * r), (by - ay) / (2.0 * r), (bz - az) / (2.0 * r)
end
NC.wayAt = wayAt

--- a car with its middle at place u of a way: its middle on the track (x, y, z), the way its nose points (degrees, atan2 of
--- +x) and its pitch (degrees, nose up)
local function carAt(w, u)
    local ax, ay, az = wayAt(w, u - NC.BOGIE)
    local bx, by, bz = wayAt(w, u + NC.BOGIE)
    local dx, dy, dz = bx - ax, by - ay, bz - az
    local l = math.sqrt(dx * dx + dy * dy)
    if l < 1e-6 then dx, dy, l = 1.0, 0.0, 1.0 end
    return (ax + bx) * 0.5, (ay + by) * 0.5, (az + bz) * 0.5, atan2d(dy, dx), (dz ~= 0.0) and atan2d(dz, l) or 0.0
end
NC.carAt = carAt

--- a track: its polyline (cum: metres to each vertex, L round), its stops (s along it, in the line's order), one train's
--- timeline round it (dwell at stop 1, run to 2, dwell at 2, ... run back to 1) with `dwell` seconds at each stop
local function buildTrack(id, V, stopsS, dwell)
    local way = newWay(V, true, 0.0)                         -- r42: the way its trains run
    local tk = { id = id, verts = V, way = way, cum = way.cum, L = way.L, stops = {}, dwell = dwell }
    for i, q in ipairs(stopsS) do tk.stops[i] = { id = q.id, s = q.s, name = q.name, index = i } end
    local t, events = 0.0, {}
    for i, stp in ipairs(tk.stops) do
        local nx = tk.stops[(i % #tk.stops) + 1]
        local d = (nx.s - stp.s) % tk.L
        if d <= 0 then d = tk.L end
        local tr = runTime(d, NC.accel, NC.speed)
        events[#events + 1] = { kind = "dwell", stop = i, t0 = t, t1 = t + dwell }
        t = t + dwell
        events[#events + 1] = { kind = "run", from = i, to = (i % #tk.stops) + 1, t0 = t, t1 = t + tr, d = d }
        t = t + tr
        stp.dwellAt = events[#events - 1].t0
    end
    tk.events, tk.cycle = events, t
    return tk
end

local function prepare()
    if type(LY) ~= "table" or type(LY.lines) ~= "table" or type(LY.stations) ~= "table" then return false end
    local tm = LY.timing or {}
    NC.speed, NC.accel = tonumber(tm.speed) or 16.0, tonumber(tm.accel) or 1.1
    NC.dwell, NC.doorsClose = tonumber(tm.dwell) or 24.0, tonumber(tm.doorsClose) or 4.0
    for _, def in ipairs(LY.lines) do
        local stopsA, stopsB = {}, {}
        for _, sid in ipairs(def.stations) do
            local st = LY.stations[sid]
            if st then
                stopsA[#stopsA + 1] = { id = sid, s = st.s, sB = st.sB, name = st.name }
                NC.stations[sid] = { id = sid, line = def.id, name = st.name, s = st.s, sB = st.sB, def = st }
            end
        end
        table.sort(stopsA, function(p, q) return p.s < q.s end)
        -- r32: B's stops in A's order round the loop (the same stations side by side: one index for both tracks)
        for i, q in ipairs(stopsA) do stopsB[i] = { id = q.id, s = tonumber(q.sB) or q.s, name = q.name } end
        local A = buildTrack("A", def.verts, stopsA, NC.dwell)
        local ln = { id = def.id, name = def.name, color = def.color, def = def, verts = A.verts, cum = A.cum, L = A.L,
                     trains = tonumber(def.trains) or 1, deck = def.deck, z = def.train, plat = def.plat, stops = A.stops,
                     events = A.events, cycle = A.cycle, tracks = { A } }
        for i, stp in ipairs(ln.stops) do NC.stations[stp.id].index = i end
        -- r32: track B -- its train stands a little longer or shorter at each stop, so that its cycle is A's
        if type(def.vertsB) == "table" and #def.vertsB >= 3 then
            local B0 = buildTrack("B", def.vertsB, stopsB, NC.dwell)
            local dw = NC.dwell + (A.cycle - B0.cycle) / #stopsB
            ln.tracks[2] = (math.abs(dw - NC.dwell) < 1e-9) and B0 or buildTrack("B", def.vertsB, stopsB, dw)
            ln.double, ln.tB, ln.trains = true, tonumber(def.tB) or 0.0, 2
        end
        ln.headway = ln.cycle / ln.trains
        NC.lines[def.id] = ln
        NC.order[#NC.order + 1] = def.id
    end
    NC.lift = LY.lift
    return true
end
NC.ok = prepare()

--- r32: train k's track and its place on the clock (the seconds it runs ahead): a double line's train 1 on A, 2 on B half
--- a cycle on; a single track's trains (an older layout) round it a headway apart
local function trackOf(ln, k)
    k = tonumber(k) or 1
    if ln.double then
        local tk = ln.tracks[(k == 2) and 2 or 1]
        return tk, (k == 2) and (ln.cycle / 2.0) or 0.0
    end
    return ln.tracks[1], (k - 1) * ln.headway
end
NC.trackOf = trackOf

--- r32: the seconds train k of a line stands at a stop; which track it runs on ("A" / "B")
function NC.dwellOf(lineId, k)
    local ln = NC.lines[lineId]
    if not ln then return NC.dwell end
    return (trackOf(ln, k)).dwell
end
function NC.trackName(lineId, k)
    local ln = NC.lines[lineId]
    if not ln then return "A" end
    return (trackOf(ln, k)).id
end

--- the point s metres along a line's loop (r32: train k's track, A without k) on the way its trains run (r42): x, y, the
--- heading of the way there (degrees, atan2 of +x: the mean's own tangent, the chord across what it is the mean of)
function NC.pointAt(lineId, s, k)
    local w = trackOf(NC.lines[lineId], k).way
    local x, y = wayAt(w, s)
    local ax, ay = rawAt(w, (s - NC.SMOOTH) % w.L)
    local bx, by = rawAt(w, (s + NC.SMOOTH) % w.L)
    return x, y, atan2d(by - ay, bx - ax)
end

--- train k (1..trains) of a line at T: { s, state = "dwell"|"run", stop (the stop it stands at or runs to),
--- left (seconds until it leaves / arrives), doors (open), speed }
function NC.trainAt(lineId, k, T)
    local line = NC.lines[lineId]
    if not line then return nil end
    local ln, ph = trackOf(line, k)
    local tau = (T + ph) % ln.cycle
    for _, e in ipairs(ln.events) do
        if tau < e.t1 or e == ln.events[#ln.events] then
            if e.kind == "dwell" then
                local stp = ln.stops[e.stop]
                local left = e.t1 - tau
                return { s = stp.s, state = "dwell", stop = e.stop, station = stp.id, left = left,
                         doors = left > NC.doorsClose, speed = 0.0, track = ln.id }
            end
            local u = tau - e.t0
            local from = ln.stops[e.from]
            local dd = runDist(e.d, NC.accel, NC.speed, u)
            local eps = 0.25
            local sp = (runDist(e.d, NC.accel, NC.speed, u + eps) - dd) / eps
            return { s = (from.s + dd) % ln.L, state = "run", stop = e.to, station = ln.stops[e.to].id, left = e.t1 - tau,
                     doors = false, speed = sp, track = ln.id }
        end
    end
end

--- the train standing at a station at T: k, the seconds before it leaves, whether its doors are open -- or nil
function NC.dwellingAt(stationId, T)
    local st = NC.stations[stationId]
    if not st then return nil end
    local ln = NC.lines[st.line]
    for k = 1, ln.trains do
        local tr = NC.trainAt(st.line, k, T)
        if tr.state == "dwell" and tr.station == stationId then return k, tr.left, tr.doors end
    end
    return nil
end

--- seconds until the next train stands at a station (0 while one does), and which (r32: kOnly -- that train only)
function NC.nextArrival(stationId, T, kOnly)
    local st = NC.stations[stationId]
    if not st then return nil end
    local line = NC.lines[st.line]
    local best, bk = math.huge, nil
    for k = 1, line.trains do
        if kOnly == nil or k == kOnly then
            local ln, ph = trackOf(line, k)
            local stp = ln.stops[st.index]
            local tau = (T + ph) % ln.cycle
            local w = (stp.dwellAt - tau) % ln.cycle
            if tau >= stp.dwellAt and tau < stp.dwellAt + ln.dwell then w = 0 end
            if w < best then best, bk = w, k end
        end
    end
    return best, bk
end

--- seconds a train takes from standing at one stop to standing at another of the same line (dwells on the way)
local function sameLineTime(ln, i, j)
    local t, n = 0.0, #ln.stops
    local k = i
    while k ~= j do
        local e = ln.events[2 * k]                           -- the run from stop k
        t = t + (e.t1 - e.t0)
        k = (k % n) + 1
        if k ~= j then t = t + NC.dwell end
    end
    return t
end

--- an express run along a loop between two places (the shorter way round, no stops): seconds, metres
local function express(ln, s0, s1)
    local d = math.min((s1 - s0) % ln.L, (s0 - s1) % ln.L)
    return runTime(d, NC.accel, NC.speed), d
end

--- a ride: { from, to, same (bool), seconds (the real time), legs = { { what, name, seconds } }, stops = { names passed } }
function NC.plan(fromId, toId)
    local a, b = NC.stations[fromId], NC.stations[toId]
    if not a or not b then return nil, "unknown station" end
    if fromId == toId then return nil, "the same station" end
    local la, lb = NC.lines[a.line], NC.lines[b.line]
    if a.line == b.line then
        local n = #la.stops
        local stops, k = {}, a.index
        while true do
            k = (k % n) + 1
            if k == b.index then break end
            stops[#stops + 1] = la.stops[k].name
        end
        local t = sameLineTime(la, a.index, b.index)
        return { from = fromId, to = toId, same = true, seconds = t, stops = stops,
                 legs = { { what = "line", line = la.id, name = la.name, seconds = t } } }
    end
    local L = NC.lift
    if type(L) ~= "table" or type(L.spurs) ~= "table" or not L.spurs[la.id] or not L.spurs[lb.id] then
        return nil, "no train elevator between the " .. la.name .. " and the " .. lb.name
    end
    local sa, sb = L.spurs[la.id], L.spurs[lb.id]
    local sp = L.speed or {}
    local vS, aS = tonumber(sp.spur) or 15.0, tonumber(sp.accel) or 1.0
    local vT, vL, aL = tonumber(sp.traverse) or 2.0, tonumber(sp.lift) or 8.0, tonumber(sp.liftAccel) or 1.0
    local bay = L.bay or { x = 0, liftX = 8.8 }
    local tA = express(la, a.s, sa.junction)
    local tB = express(lb, sb.junction, b.s)
    local tSa = runTime(sa.stop, aS, vS)
    local tSb = runTime(sb.stop, aS, vS)
    local tr = math.abs((bay.liftX or 0) - (bay.x or 0))
    local tT = runTime(tr, math.min(aS, 1.0), vT)
    local dz = math.abs((L.landings[lb.id] or 0) - (L.landings[la.id] or 0))
    local tL = runTime(dz, aL, vL)
    local dwell = tonumber(sp.dwell) or 6.0
    local legs = {
        { what = "line", line = la.id, name = la.name, seconds = tA },
        { what = "spur", line = la.id, name = sa.walkway, seconds = tSa + dwell },
        { what = "lift", from = la.id, to = lb.id, up = (L.landings[lb.id] or 0) > (L.landings[la.id] or 0), metres = dz,
          seconds = 2 * tT + tL + dwell },
        { what = "spur", line = lb.id, name = sb.walkway, seconds = tSb },
        { what = "line", line = lb.id, name = lb.name, seconds = tB },
    }
    local t = 0.0
    for _, g in ipairs(legs) do t = t + g.seconds end
    return { from = fromId, to = toId, same = false, seconds = t, legs = legs, stops = {} }
end

-- ------------------------------------------------------------------ r30: riding in the real train
-- A rider rides in the train itself (no hidden car): its last car, through the tunnels, standing at every station on
-- the way. To another line that car leaves its train at the line's turnout (the train elevator's spur), runs up the spur
-- to the bay, the traverser takes it into the lift (r31: no turntable -- a 20.7 m car turning in the 8 m wide shaft
-- swept through its walls; it rides up or down facing the way it came and runs BACKWARDS down the other spur), the other spur takes
-- it down to the signal by the other line's turnout -- r36: and on by itself: it backs past the turnout onto that
-- line's loop (the spur meets it facing the way the trains come from), the driver changes ends and it runs express to the
-- destination's platform, or behind that line's train to couple on as its third car where it stands at a station
-- (NC.joinPlan: whichever arrives first, clear of that train all the way; r30..r35 waited at the signal for that train
-- to pass, up to a whole cycle of the line, and cut into its last car under a fade). Both sides reckon every moment of
-- it from the boarding
-- train, the boarding time and the timetable: the server moves the rider's (hidden) body along, the game puts its view
-- and its own car there.
local TRL = (LY and LY.train) or {}
NC.units = tonumber(TRL.units) or 2
NC.pitch = (tonumber(TRL.unitLen) or 20.747) + (tonumber(TRL.gap) or 0.5)
NC.pivotOff = ((tonumber(TRL.back) or 9.706) - (tonumber(TRL.front) or 11.041)) / 2.0
NC.HOLD = 40.0                     -- the link car waits this far up the other line's spur from its turnout
NC.MIN_WAIT = 3.0                  -- ... at least this long
NC.ARRIVE_S = 2.0                  -- a ride ends this long after its train stands at the destination (the doors open)

--- unit u (0 leads) of a train whose middle is s along its line: the unit's middle x, y and heading (atan2 of the way
--- the trains run), and its props' pivot x, y and yaw (the model's nose along its local +y)
function NC.unitAt(lineId, s, u, k)
    local mx, my, _, hdg = carAt(trackOf(NC.lines[lineId], k).way, s + ((NC.units - 1) / 2.0 - u) * NC.pitch)
    local h = math.rad(hdg)
    return mx, my, hdg, mx + math.cos(h) * NC.pivotOff, my + math.sin(h) * NC.pivotOff, (hdg - 90.0) % 360
end

--- r42: the place along its line of the train's own way that lies m metres behind the end of its last car (or of the car
--- of unit u): where a view outside, behind the train, stands
function NC.behindTrain(s, m, u)
    return s + ((NC.units - 1) / 2.0 - (u or (NC.units - 1))) * NC.pitch - (tonumber(TRL.unitLen) or 20.747) / 2.0 - m
end

local function tauOf(line, k, T)
    local ln, ph = trackOf(line, k)
    return (T + ph) % ln.cycle
end

local function evDist(e, u)
    if e.kind ~= "run" then return 0.0 end
    return runDist(e.d, NC.accel, NC.speed, math.max(0.0, math.min(u, e.t1 - e.t0)))
end

--- the wall time at which train k of a line, from where it is at T0, has run D metres further
function NC.timeAfter(lineId, k, T0, D)
    local line = NC.lines[lineId]
    if not line then return nil end
    if D <= 0 then return T0 end
    local tau = tauOf(line, k, T0)
    local ln = trackOf(line, k)
    local i = 1
    while i < #ln.events and tau >= ln.events[i].t1 do i = i + 1 end
    local elapsed, left, u0 = 0.0, D, tau - ln.events[i].t0
    for _ = 1, 4 * #ln.events + 8 do
        local e = ln.events[i]
        local dur = e.t1 - e.t0
        if e.kind == "run" then
            local d0 = evDist(e, u0)
            local rest = e.d - d0
            if left <= rest + 1e-9 then
                local lo, hi = u0, dur
                for _ = 1, 60 do
                    local mid = (lo + hi) / 2
                    if evDist(e, mid) - d0 < left then lo = mid else hi = mid end
                end
                return T0 + elapsed + (hi - u0)
            end
            left = left - rest
        end
        elapsed = elapsed + (dur - u0)
        u0 = 0.0
        i = (i % #ln.events) + 1
    end
    return nil
end

--- the wall time, after T0, at which train k of a line next begins to stand at stop index j
function NC.nextDwellAt(lineId, k, T0, j)
    local line = NC.lines[lineId]
    local ln = trackOf(line, k)
    local w = (ln.stops[j].dwellAt - tauOf(line, k, T0)) % ln.cycle
    if w < 1e-6 then w = ln.cycle end
    return T0 + w
end

--- a run of d metres from speed v0 to speed v1 (speeding up or slowing at a, at most vmax -- r42: entered faster than
--- that it slows to vmax first; it used to keep that speed, through the turnout's curves too): { T = seconds,
--- at = function(t) -> metres run, speed }
function NC.motion(d, v0, v1, vmax, a)
    v0, v1 = math.max(0.0, v0 or 0.0), math.max(0.0, v1 or 0.0)
    local vc = math.sqrt(math.max(0.0, (2.0 * a * d + v0 * v0 + v1 * v1) / 2.0))
    vc = math.min(vc, math.max(vmax, v1))
    local d1 = math.abs(vc * vc - v0 * v0) / (2.0 * a)
    local d3 = math.abs(vc * vc - v1 * v1) / (2.0 * a)
    if d1 + d3 > d + 1e-6 then                    -- too short to change speed fully: from v0 to v1 in one ramp
        local T = (v0 + v1) > 1e-6 and 2.0 * d / (v0 + v1) or 0.0
        return { T = T, at = function(t)
            t = math.max(0.0, math.min(t, T))
            local x = T > 0 and t / T or 1.0
            return math.min(d, v0 * t + (v1 - v0) * T * sRamp(x)), v0 + (v1 - v0) * sStep(x)
        end }
    end
    local t1 = math.abs(vc - v0) / a
    local t3 = math.abs(vc - v1) / a
    local t2 = vc > 1e-6 and (d - d1 - d3) / vc or 0.0
    local T = t1 + t2 + t3
    -- r41: each change of speed an S-shaped ramp over the same seconds (the same metres: see runDist)
    return { T = T, at = function(t)
        t = math.max(0.0, math.min(t, T))
        if t <= t1 then
            local x = t1 > 0 and t / t1 or 1.0
            return v0 * t + (vc - v0) * t1 * sRamp(x), v0 + (vc - v0) * sStep(x)
        end
        if t <= t1 + t2 then return d1 + vc * (t - t1), vc end
        local u = t - t1 - t2
        local x = t3 > 0 and u / t3 or 1.0
        return math.min(d, d1 + vc * t2 + vc * u + (v1 - vc) * t3 * sRamp(x)), vc + (v1 - vc) * sStep(x)
    end }
end

-- r42: a spur as one way: the last `lead` metres of the loop before its turnout (places < 0) and the spur (0 .. L, up to
-- the bay's far end), rounded and pitched like every other: { def, way, L }
local spurCache = {}
local function spurOf(lineId)
    if spurCache[lineId] then return spurCache[lineId] end
    local sp = NC.lift and NC.lift.spurs and NC.lift.spurs[lineId]
    if type(sp) ~= "table" or type(sp.path) ~= "table" or #sp.path < 2 then return nil end
    local P = {}
    for i, q in ipairs(sp.path) do P[i] = { q.x, q.y, q.z } end
    local lead = tonumber(sp.lead) or 0.0
    local w = newWay(P, false, -lead)
    local out = { def = sp, way = w, L = w.L - lead, lead = lead }
    spurCache[lineId] = out
    return out
end

--- a car with its middle d metres up a line's spur (from its turnout; before it, d < 0: still on the loop): its middle on
--- the track x, y, z, the heading up the spur, its pitch (the nose up the climb)
function NC.spurPoint(lineId, d)
    local sp = spurOf(lineId)
    if d >= -NC.LEAD_IN - 1e-6 then return carAt(sp.way, d) end
    local ln = NC.lines[lineId]
    local x, y, _, h = carAt(trackOf(ln, 1).way, sp.def.junction + d)
    return x, y, ln.deck, h, 0.0
end

--- r42: a point of a spur's way itself (a view behind the car): x, y, z, and the heading up it -- further back than its
--- lead: on the loop
function NC.spurWay(lineId, d)
    local sp = spurOf(lineId)
    if d < -sp.lead + NC.SMOOTH then
        local x, y, h = NC.pointAt(lineId, sp.def.junction + d, 1)
        return x, y, NC.lines[lineId].deck, h
    end
    local x, y, z = wayAt(sp.way, d)
    local ax, ay = wayAt(sp.way, d - 1.0)
    local bx, by = wayAt(sp.way, d + 1.0)
    return x, y, z, atan2d(by - ay, bx - ax)
end

local function rearBack()
    return ((NC.units - 1) / 2.0) * NC.pitch            -- the last car's middle is this far behind the train's middle
end

local function stopsBetween(ln, k, Ta, Tb, skip)
    local out = {}
    for j, stp in ipairs(ln.stops) do
        if stp.id ~= skip then
            local t = NC.nextDwellAt(ln.id, k, Ta, j)
            if t < Tb - 1e-6 then out[#out + 1] = { at = t, name = stp.name, id = stp.id } end
        end
    end
    table.sort(out, function(p, q) return p.at < q.at end)
    return out
end

--- a ride in the real train: from a platform where train k stands (or has just left) at wall time Tb, to a station.
--- { from, to, k, Tb, T1 (the end), same, legs = { { kind, t0, t1, ... } }, marks = { { at (s from Tb), kind, text } },
---   dtrain (the car's pivot over its deck) } -- or nil, why
function NC.rideSchedule(fromId, toId, k, Tb, unit)
    local a, b = NC.stations[fromId], NC.stations[toId]
    if not a or not b then return nil, "unknown station" end
    if fromId == toId then return nil, "the same station" end
    local la, lb = NC.lines[a.line], NC.lines[b.line]
    k = tonumber(k)
    if not k or k < 1 or k > la.trains then return nil, "no such train" end
    local legs, marks = {}, {}
    local sch = { from = fromId, to = toId, k = k, Tb = Tb, same = (a.line == b.line), legs = legs, marks = marks,
                  dtrain = la.z - la.deck }
    -- r31: the rider's car (its seat's): any car on the one line; the last on a ride by the train elevator (the car that
    -- leaves the line)
    local u = math.floor(tonumber(unit) or (NC.units - 1))
    if not sch.same or u < 0 or u > NC.units - 1 then u = NC.units - 1 end
    sch.unit = u
    local function mark(t, kind, text) marks[#marks + 1] = { at = t - Tb, kind = kind, text = text } end
    if sch.same then
        local Ta = NC.nextDwellAt(la.id, k, Tb, b.index)
        legs[1] = { kind = "line", line = la.id, k = k, t0 = Tb, t1 = Ta }
        for _, st in ipairs(stopsBetween(la, k, Tb, Ta, fromId)) do mark(st.at, "stop", st.name) end
        sch.T1 = Ta + NC.ARRIVE_S
        return sch
    end
    local L = NC.lift
    local sa, sb = spurOf(la.id), spurOf(lb.id)
    if type(L) ~= "table" or not sa or not sb or type(L.landings) ~= "table" or type(L.bay) ~= "table" then
        return nil, "no train elevator between the " .. la.name .. " and the " .. lb.name
    end
    -- r32: the spurs meet track A: a ride to another line takes train 1 (the near track's)
    if la.double and k ~= 1 then return nil, "far track" end
    local sp = L.speed or {}
    local vS, aS = tonumber(sp.spur) or 15.0, tonumber(sp.accel) or 1.0
    local vT, vL, aL = tonumber(sp.traverse) or 2.0, tonumber(sp.lift) or 8.0, tonumber(sp.liftAccel) or 1.0
    local dwell = tonumber(sp.dwell) or 4.0
    local zA, zB = tonumber(L.landings[la.id]), tonumber(L.landings[lb.id])
    local bay = L.bay
    -- 1. this line's train until its last car is near the turnout. r42: the car is let go there while its train runs on,
    --    just so early that slowing evenly it has the spur's speed at the turnout (r30..r41 let it go at the turnout itself:
    --    it took the spur's bends at up to 18 m/s). It leaves the loop LEAD_IN before the turnout, where loop and spur are
    --    the same line for the whole car: it goes from the one to the other without a step
    local sTr = NC.trainAt(la.id, k, Tb).s
    local D = (sa.def.junction - NC.LEAD_IN - (sTr - rearBack())) % la.L
    if D < 1.0 then D = D + la.L end
    local function slipAt(m)                                -- let go m metres before that place: when, how fast
        local Tm = NC.timeAfter(la.id, k, Tb, D - m)
        return Tm, Tm and NC.trainAt(la.id, k, Tm).speed or 0.0
    end
    local function slipFor(v) return math.max(0.0, (v * v - vS * vS) / (2.0 * aS)) end      -- the metres it needs from there
    local slip = 0.0
    local Tdec, v0 = slipAt(0.0)
    if not Tdec then return nil, "the timetable has no way to the turnout" end
    if slipFor(v0) > 0.5 then
        local lo, hi = 0.0, math.min(D, slipFor(NC.speed) + 1.0)
        for _ = 1, 40 do
            local mid = (lo + hi) / 2
            local _, v = slipAt(mid)
            if mid < slipFor(v) then lo = mid else hi = mid end
        end
        slip = hi
        Tdec = slipAt(slip)
    end
    local vdec = NC.trainAt(la.id, k, Tdec).speed or 0.0
    legs[#legs + 1] = { kind = "line", line = la.id, k = k, t0 = Tb, t1 = Tdec }
    for _, st in ipairs(stopsBetween(la, k, Tb, Tdec, fromId)) do mark(st.at, "stop", st.name) end
    -- 2. up the spur to the bay
    local stopA = tonumber(sa.def.stop) or (sa.L - 14.0)
    local m1 = NC.motion(slip + NC.LEAD_IN + stopA, vdec, 0.0, vS, aS)
    local t = Tdec
    legs[#legs + 1] = { kind = "spur", line = la.id, t0 = t, t1 = t + m1.T, motion = m1, d0 = -NC.LEAD_IN - slip, dir = 1 }
    sch.Tdec, sch.slip = Tdec, slip                         -- r42: from here on the rider's car runs by itself
    sch.key = ("%s-%s-%d"):format(la.id, toId, math.floor(Tdec * 10.0 + 0.5))      -- riders of one key ride in one car
    mark(t, "spur", ("Under the %s"):format(sa.def.walkway or "walkway"))
    t = t + m1.T
    -- 3. the bay, the traverser, the lift, the traverser, the other bay (r31: the car keeps facing up the spur it came up:
    --    it runs back down the other spur tail first -- `back` tells the view which way the car goes)
    -- 4. down the other spur to the signal by its turnout (NC.HOLD m up from it)
    -- (r36: built by upTo at the lift's and the spur's speeds: again slower when the car would wait at the signal)
    local tStart3, nLegs3, nMarks3 = t, #legs, #marks
    local tr = math.abs((bay.liftX or bay.x) - bay.x)
    local tT = runTime(tr, math.min(aS, 1.0), vT)
    local dz = math.abs(zB - zA)
    local stopB = tonumber(sb.def.stop) or (sb.L - 14.0)
    local D2 = stopB - NC.HOLD
    local function upTo(vLift, vSpur)
        for i = #legs, nLegs3 + 1, -1 do legs[i] = nil end
        for i = #marks, nMarks3 + 1, -1 do marks[i] = nil end
        local t3 = tStart3
        legs[#legs + 1] = { kind = "bay", z = zA, x = bay.x, hdg = 90.0, t0 = t3, t1 = t3 + dwell }
        t3 = t3 + dwell
        legs[#legs + 1] = { kind = "traverse", z = zA, xa = bay.x, xb = bay.liftX or bay.x, hdg = 90.0, t0 = t3, t1 = t3 + tT,
                            a = math.min(aS, 1.0), v = vT }
        t3 = t3 + tT
        local tL = runTime(dz, aL, vLift)
        legs[#legs + 1] = { kind = "lift", za = zA, zb = zB, x = bay.liftX or bay.x, t0 = t3, t1 = t3 + tL, dz = dz, a = aL,
                            v = vLift }
        mark(t3, "lift", ("Train elevator: %s to the %s"):format(zB > zA and "up" or "down", lb.name))
        t3 = t3 + tL
        legs[#legs + 1] = { kind = "traverse", z = zB, xa = bay.liftX or bay.x, xb = bay.x, hdg = 90.0, back = true, t0 = t3,
                            t1 = t3 + tT, a = math.min(aS, 1.0), v = vT }
        t3 = t3 + tT
        legs[#legs + 1] = { kind = "bay", z = zB, x = bay.x, hdg = 90.0, back = true, t0 = t3, t1 = t3 + dwell }
        t3 = t3 + dwell
        local m2 = NC.motion(D2, 0.0, 0.0, vSpur, aS)
        legs[#legs + 1] = { kind = "spur", line = lb.id, t0 = t3, t1 = t3 + m2.T, motion = m2, d0 = stopB, dir = -1 }
        mark(t3, "spur", ("Under the %s"):format(sb.def.walkway or "walkway"))
        return t3 + m2.T
    end
    t = upTo(vL, vS)
    -- 5. r36: onto the other line by itself -- its own way, not a change of trains. r31..r35 waited at the signal for
    --    that line's train 1 (the only one on the spur's track A) to pass the turnout, up to a whole cycle of the line
    --    (4..6.5 min), then cut into its last car under a fade (the owner: "towards the end of the ride on the train it
    --    seams to be stopping and freezing saying waiting for penthouse line next then afterawile the screen goes black
    --    and the cart starts again fix fully in the right way"). Now the car backs down the spur past the turnout onto
    --    the loop (the spur meets it facing the way the trains come from), changes ends and runs on by itself: express to
    --    the destination's platform when the line is clear for it, or behind that line's train to couple on as its third
    --    car at a station where it stands, then on with it -- whichever arrives first; it waits at the signal only while
    --    that train is about to pass the turnout. No cut, no fade.
    local join = NC.joinPlan(lb.id, sb.def.junction, b.index, t, u)
    if not join then return nil, "the timetable has no way onto the " .. lb.name end
    -- ... and the car keeps moving: a wait at the signal is taken up first by a slower run down the spur (to NC.SLOW_SPUR
    -- m/s), then by a slower lift (to NC.SLOW_LIFT); only what is left of it stands at the signal
    local W = join.go - NC.SIGNAL_S - t
    if W > 0.5 then
        local tS0, tS1 = NC.motion(D2, 0.0, 0.0, vS, aS).T, NC.motion(D2, 0.0, 0.0, math.min(vS, NC.SLOW_SPUR), aS).T
        local tL0, tL1 = runTime(dz, aL, vL), runTime(dz, aL, math.min(vL, NC.SLOW_LIFT))
        local eS = math.min(W, math.max(0.0, tS1 - tS0))
        local eL = math.min(W - eS, math.max(0.0, tL1 - tL0))
        t = upTo(NC.cruiseFor(dz, aL, tL0 + eL, vL), NC.cruiseFor(D2, aS, tS0 + eS, vS))
        sch.slowed = { spur = eS, lift = eL, left = math.max(0.0, join.go - NC.SIGNAL_S - t) }
    end
    if join.go > t + 0.05 then
        legs[#legs + 1] = { kind = "hold", line = lb.id, d = NC.HOLD, t0 = t, t1 = join.go }
        if join.go - t >= 4.0 then mark(t, "hold", ("Waiting for the signal onto the %s"):format(lb.name)) end
    end
    for _, g in ipairs(join.legs) do legs[#legs + 1] = g end
    mark(join.go, "line", ("Onto the %s"):format(lb.name))
    for _, m in ipairs(join.marks) do mark(m.at, m.kind, m.text) end
    sch.join, sch.k2 = join.how, nil
    sch.T1 = join.T1
    return sch
end

-- ------------------------------------------------------------------ r36: the link car on the other line by itself
-- Every place on a line's track A as a car's middle s: the chord between two points 6.5 m either side (its bogies)
local function carOnLoop(lineId, s)
    local x, y, _, h = carAt(trackOf(NC.lines[lineId], 1).way, s)
    return x, y, h
end
NC.carOnLoop = carOnLoop

NC.REV = NC.LEAD_IN    -- the car backs this far past the turnout onto the loop (its nose clear of the spur), then
NC.TURN_S = 5.0        -- ... stands this long (the driver changes ends; r42: 5 s, 3 before) and runs on nose first
NC.REV_V = 6.0         -- backing down the spur and onto the loop at most this fast (m/s)
NC.RUN_V = 16.0        -- r42: ... and alone along the loop at most this fast (through the stations it passes; 20 before)
NC.GAP_M = 14.0        -- the car keeps at least this far from that line's train (its ends) while it runs alone
NC.GAP_END = 6.0       -- ... and this far as it stands at the platform at the end (the ride over, the screen black)
NC.SIGNAL_S = 2.0      -- at least this long at the signal before it goes
NC.WAIT_MAX = 150.0    -- the plans tried: going at the signal within this long
NC.SLOW_SPUR = 5.0     -- a wait at the signal taken up by running down the spur as slowly as this (m/s) ...
NC.SLOW_LIFT = 3.0     -- ... and by the lift as slowly as this

--- the cruising speed (at most vmax) of a run of d metres from rest to rest at a that takes Tw seconds (as NC.motion and
--- runTime reckon it: d / v + v / a while it cruises)
function NC.cruiseFor(d, a, Tw, vmax)
    if d <= 0 or Tw <= 0 then return vmax end
    local disc = Tw * Tw * a * a - 4.0 * d * a
    if disc < 0 then return vmax end                     -- shorter than it can be: as fast as it may
    local v = (Tw * a - math.sqrt(disc)) / 2.0
    return math.max(0.5, math.min(vmax, v))
end

--- where the car is on a join leg at T: s along track A, its speed, and whether it is still on the spur (d up it)
local function joinS(g, T)
    local run, v = g.motion.at(math.max(0.0, T - g.t0))
    if g.kind == "back" then
        if run < g.d0 then return nil, v, g.d0 - run end         -- still on the spur, d m up it
        return g.sj - (run - g.d0), v, nil
    end
    return g.s0 + run, v, nil
end

local JDT = 0.25       -- the plans are checked every quarter second

--- r36: the way onto line lineId for a car ready at its spur's signal at Tr (up the spur NC.HOLD m from the turnout at
--- sj, along track A), to stop index j of that line: { go (when it leaves the signal), legs, marks, T1, how } -- the plan
--- that arrives first of: express (alone to the platform, clear of train 1 all the way) and couple (behind train 1 to a
--- station where it stands, on as its third car, unit NC.units, to the destination). Train 1's places and the car's are
--- sampled once into arrays (every JDT s) and the candidates compared on them: a few hundred thousand steps at most (the
--- server's entries have 10 million).
function NC.joinPlan(lineId, sj, j, Tr, unit)
    local ln = NC.lines[lineId]
    if not ln then return nil end
    local tk = trackOf(ln, 1)
    local L = tk.L
    local sDest = tk.stops[j].s
    local sr = sj - NC.REV
    local aS = tonumber((NC.lift and NC.lift.speed or {}).accel) or 1.0
    local mb = NC.motion(NC.HOLD + NC.REV, 0.0, 0.0, NC.REV_V, aS)
    local HL, hl = NC.units * NC.pitch / 2.0, NC.pitch / 2.0
    local Dx = (sDest - sr) % L
    if Dx < 1.0 then Dx = Dx + L end
    local vRun = math.min(NC.speed, NC.RUN_V)
    local mx = NC.motion(Dx, 0.0, 0.0, vRun, NC.accel)
    local T0 = Tr + NC.SIGNAL_S
    -- train 1's middle s every JDT s from T0 over the horizon
    local horizon = NC.WAIT_MAX + ln.cycle + mb.T + NC.TURN_S + mx.T + NC.ARRIVE_S + 30.0
    local nT = math.floor(horizon / JDT) + 2
    local tS = {}
    for i = 0, nT do tS[i] = NC.trainAt(lineId, 1, T0 + i * JDT).s end
    -- the car's place along the loop from leaving the signal (index 0), every JDT s: s, or false up the spur clear of the
    -- turnout (more than 34 m up), for a forward run of motion mf; `tail` s standing at its end
    local function profile(mf, tail)
        local out, n = {}, math.floor((mb.T + NC.TURN_S + mf.T + tail) / JDT) + 1
        local tb, tt = mb.T, mb.T + NC.TURN_S
        for i = 0, n do
            local tau = i * JDT
            if tau < tb then
                local run = mb.at(tau)
                if run < NC.HOLD then
                    local d = NC.HOLD - run
                    out[i] = d <= 34.0 and (sj + d) or false
                else
                    out[i] = sj - (run - NC.HOLD)
                end
            elseif tau < tt then
                out[i] = sr
            else
                out[i] = sr + mf.at(tau - tt)
            end
        end
        return out, n
    end
    -- is the car clear of train 1 by gap all along, leaving the signal at sample w? (the last `near` samples: by nearGap
    -- -- coupling on: nothing; standing at the platform as the ride ends: a train rolling in behind may close up)
    local half, ends = L / 2.0, HL + hl
    local function clearStep(w, prof, n, gap, lim, nearGap, step)
        for i = 0, n, step do
            local sc = prof[i]
            local st = tS[w + i]
            if not st then return false end
            if sc then
                local g = (i <= lim) and gap or nearGap
                if g then
                    local dd = (sc - st) % L                -- the car's middle from the train's, either way round
                    if dd > half then dd = L - dd end
                    if dd - ends < g then return false end   -- the gap between their ends (negative: one in the other)
                end
            end
        end
        return true
    end
    local function clearFrom(w, prof, n, gap, near, nearGap)
        local lim = n - (near or 0)
        return clearStep(w, prof, n, gap, lim, nearGap, 4) and clearStep(w, prof, n, gap, lim, nearGap, 1)
    end
    local function legsFrom(go, s1, mf)
        local t = go
        local g1 = { kind = "back", line = lineId, t0 = t, t1 = t + mb.T, motion = mb, d0 = NC.HOLD, sj = sj }
        t = t + mb.T
        local g2 = { kind = "turn", line = lineId, s = sr, t0 = t, t1 = t + NC.TURN_S }
        t = t + NC.TURN_S
        local g3 = { kind = "run", line = lineId, s0 = sr, s1 = s1, t0 = t, t1 = t + mf.T, motion = mf }
        return { g1, g2, g3 }, t + mf.T
    end
    -- r41: the last samples of a run in which the car is as near its end as the straight ramps put it `sec` seconds
    -- before it (0.5 a sec^2 metres), reckoned from the run itself: the ramps are S-shaped now and the car is over its
    -- last metres for longer -- the windows below are the same stretch of track as they were
    local function lastSamples(mf, sec)
        local m = 0.5 * NC.accel * sec * sec
        local total = (mf.at(mf.T))
        local lo, hi = 0.0, mf.T
        for _ = 1, 40 do
            local mid = (lo + hi) / 2
            if total - (mf.at(mid)) > m then lo = mid else hi = mid end
        end
        return math.floor((mf.T - lo) / JDT) + 1
    end
    local best = nil
    local maxW = math.floor(NC.WAIT_MAX / JDT)
    -- express: alone to the destination's platform (its middle at the platform's), clear of train 1 until the ride is
    -- over (and the fade after it)
    local px, nx = profile(mx, NC.ARRIVE_S + 0.5)
    local nearX = math.floor((NC.ARRIVE_S + 0.5) / JDT) + lastSamples(mx, 3.0)
    for w = 0, maxW, 2 do
        if clearFrom(w, px, nx, NC.GAP_M, nearX, NC.GAP_END) then
            local go = T0 + w * JDT
            local gl, Tarr = legsFrom(go, sr + Dx, mx)
            best = { how = "express", go = go, legs = gl, T1 = Tarr + NC.ARRIVE_S, arrive = Tarr }
            break
        end
    end
    -- couple: behind train 1 to a station of the way where it stands, at its rear's coupler; on with it (unit NC.units)
    local coupleOff = (NC.units - (NC.units - 1) / 2.0) * NC.pitch      -- the third car's middle behind the train's
    local Tq = T0
    for _ = 1, #tk.stops + 1 do
        if best and Tq >= best.T1 then break end
        local tr = NC.trainAt(lineId, 1, Tq)
        local idx = tr.stop
        local Td0 = (tr.state == "dwell") and (Tq - (tk.dwell - tr.left)) or NC.nextDwellAt(lineId, 1, Tq, idx)
        local Td1 = Td0 + tk.dwell
        local ds = (tk.stops[idx].s - sr) % L
        if ds <= Dx + 1e-6 and ds > coupleOff + 1.0 then
            local Dc = ds - coupleOff
            local mf = NC.motion(Dc, 0.0, 0.0, vRun, NC.accel)
            local lead = mb.T + NC.TURN_S + mf.T                   -- leaving the signal to standing coupled
            local lo = math.max(0, math.ceil((Td0 + 1.0 - lead - T0) / JDT))
            local hi = math.min(maxW + math.floor(ln.cycle / JDT), math.floor((Td1 - NC.doorsClose - lead - T0) / JDT))
            if lo <= hi then
                local pc, nc = profile(mf, 0.0)
                local nearC = lastSamples(mf, 6.0)
                for w = lo, hi, 2 do
                    if clearFrom(w, pc, nc, NC.GAP_M, nearC) then
                        local go = T0 + w * JDT
                        local gl, Tc = legsFrom(go, sr + Dc, mf)
                        local Ta = (idx == j) and Tc or NC.nextDwellAt(lineId, 1, Td0 + 0.5, j)
                        if not best or Ta + NC.ARRIVE_S < best.T1 - 1e-6 then
                            gl[#gl + 1] = { kind = "line", line = lineId, k = 1, u = NC.units, link = true, t0 = Tc,
                                            t1 = math.max(Tc, Ta), coupled = true }
                            best = { how = "couple", go = go, legs = gl, T1 = Ta + NC.ARRIVE_S, arrive = Ta, at = idx,
                                     coupleT = Tc }
                        end
                        break
                    end
                end
            end
            if best and best.how == "couple" then break end
        end
        Tq = Td1 + 0.5
    end
    if not best then return nil end
    -- the marks: the stations it passes (express) or stands at with the train (coupled)
    local marks = {}
    local runL = best.legs[3]
    if best.how == "express" then
        for _, stp in ipairs(tk.stops) do
            local ds = (stp.s - sr) % L
            if ds > 1.0 and ds < Dx - 1.0 then
                local lo, hi = 0.0, runL.motion.T                -- when the car's middle passes it
                for _ = 1, 40 do
                    local mid = (lo + hi) / 2
                    if runL.motion.at(mid) < ds then lo = mid else hi = mid end
                end
                marks[#marks + 1] = { at = runL.t0 + hi, kind = "pass", text = stp.name }
            end
        end
    else
        marks[#marks + 1] = { at = best.coupleT, kind = "join", text = ("Coupled to the %s's train"):format(ln.name) }
        for _, st in ipairs(stopsBetween(ln, 1, best.coupleT + 1.0, best.arrive, nil)) do
            if st.id ~= tk.stops[j].id then marks[#marks + 1] = { at = st.at, kind = "stop", text = st.name } end
        end
    end
    table.sort(marks, function(p, q) return p.at < q.at end)
    best.marks = marks
    return best
end

--- where the rider's car is at wall time T: { x, y, z (the car's middle at its props' pivot height: dtrain over the deck),
--- hdg (the way its nose points, atan2 degrees), pitch (r42: its nose up, degrees: on the spurs' climbs), deckX, deckY,
--- deckZ (r42: its middle on the track, or on the lift's deck), leg (index), kind, link (true: the rider's car alone, not
--- in a train), line, k, floorZ (the world's floor under it), back (r31: the car runs -- or, standing, will run -- tail
--- first: after the train elevator, down the other spur), at (r42: its place on its way: metres along the line's loop, or
--- up the spur when spur is true) }
function NC.rideAt(sch, T)
    local legs = sch.legs
    local i = 1
    while i < #legs and T >= legs[i].t1 do i = i + 1 end
    local g = legs[i]
    local dt = sch.dtrain or 0.58
    local p = { leg = i, kind = g.kind, line = g.line, link = true, speed = 0.0 }
    local function put(x, y, z, hdg, pitch)              -- the car on its track at x, y, z: its pivot dt over it
        local a, h = math.rad(pitch), math.rad(hdg)
        p.deckX, p.deckY, p.deckZ, p.hdg, p.pitch = x, y, z, hdg, pitch
        p.x, p.y, p.z = x - math.sin(a) * math.cos(h) * dt, y - math.sin(a) * math.sin(h) * dt, z + math.cos(a) * dt
    end
    if g.kind == "line" then
        local tr = NC.trainAt(g.line, g.k, math.max(g.t0, math.min(T, g.t1)))
        -- r31: the rider's car; r36: coupled on behind a train as its third car (g.u: unit NC.units, drawn by the rider's
        -- game only: link)
        local u = g.u or sch.unit or (NC.units - 1)
        local ln = NC.lines[g.line]
        p.at = tr.s + ((NC.units - 1) / 2.0 - u) * NC.pitch
        local x, y, _, hdg = carAt(trackOf(ln, g.k).way, p.at)
        put(x, y, ln.deck, hdg, 0.0)
        p.link, p.k, p.unit, p.floorZ = g.link == true, g.k, u, ln.deck
        p.speed, p.state, p.station, p.coupled = tr.speed, tr.state, tr.station, g.coupled == true
        return p
    elseif g.kind == "spur" or g.kind == "hold" or g.kind == "back" then
        -- the rider's car alone on a spur (r42: from and to LEAD_IN before its turnout: on the loop there); r31: it faces up
        -- the spur both ways (no turntable)
        local d, v = g.d or g.d0, 0.0
        if g.kind ~= "hold" then
            local run, sp = g.motion.at(math.max(0.0, T - g.t0))
            d = (g.kind == "back" or g.dir < 0) and (g.d0 - run) or (g.d0 + run)
            v = sp
        end
        local x, y, z, hdg, pitch = NC.spurPoint(g.line, d)
        put(x, y, z, hdg, pitch)
        p.at, p.spur, p.floorZ, p.speed = d, true, z, v
        p.back = g.kind ~= "spur" or g.dir < 0
        return p
    elseif g.kind == "turn" or g.kind == "run" then
        -- r36: ... and on the other line's loop: the driver changing ends, then running on
        local ln = NC.lines[g.line]
        p.at = g.s
        if g.kind == "run" then
            local run, sp = g.motion.at(math.max(0.0, T - g.t0))
            p.at, p.speed = g.s0 + run, sp
        end
        local x, y, hdg = carOnLoop(g.line, p.at)
        put(x, y, ln.deck, hdg, 0.0)
        p.floorZ, p.s = ln.deck, p.at % ln.L
        return p
    elseif g.kind == "bay" then
        put(g.x, NC.lift.bay.y, g.z, g.hdg, 0.0)
        p.floorZ, p.back = g.z, g.back == true
        return p
    elseif g.kind == "traverse" then
        local d = math.abs(g.xb - g.xa)
        local f = d > 0 and runDist(d, g.a or 1.0, g.v or 2.0, math.max(0.0, T - g.t0)) / d or 1.0
        put(g.xa + (g.xb - g.xa) * math.min(1.0, f), NC.lift.bay.y, g.z, g.hdg, 0.0)
        p.floorZ, p.back = g.z, g.back == true
        return p
    end                                                     -- the lift: up or down (r31: not turning -- see the legs)
    local f = g.dz > 0 and runDist(g.dz, g.a, g.v, math.max(0.0, T - g.t0)) / g.dz or 1.0
    f = math.max(0.0, math.min(1.0, f))
    put(g.x, NC.lift.bay.y, g.za + (g.zb - g.za) * f, 90.0, 0.0)
    p.floorZ, p.liftF = (f < 0.5) and g.za or g.zb, f
    return p
end

--- r42: the car's own benches (as open77_ncart 1.1.4 has them; r31..r41 put 14 a side a metre apart, 1.25 m from the
--- aisle's middle: in the door bays and in front of the cushions). The game's NCART interior (ue_metro_train_01.ent) has four
--- benches a side between its three door bays, their cushions 1.38..1.98 m from the aisle's middle and 0.46 m over the
--- floor; the game's own metro ride seats V and its passengers with their root on the floor 1.44..1.54 m from the
--- aisle's middle, turned to it. The benches along the car in its frame (y to its nose, from its middle), both sides:
NC.BENCHES = { { -8.62, -6.14 }, { -4.22, -1.50 }, { 0.42, 3.14 }, { 5.06, 7.60 } }
NC.CAR_FLOOR = 0.10                                         -- the car's floor over its props' pivot
local seatInfo, seatOrder = nil, nil
--- a car's seats: perBench (the server's config ncart.seats, 2..4; a game gets it with each ride: perBench), perSide, car,
--- train (their numbers); x, yaw: a seated rider's eyes from the aisle's middle (over their hips), their turn to the aisle
function NC.seatsOf(perBench)
    if seatInfo and (perBench == nil or perBench == seatInfo.perBench) then return seatInfo end
    local c = (CrystalPalace.config and CrystalPalace.config.ncart and CrystalPalace.config.ncart.seats) or {}
    local per = math.floor(tonumber(perBench) or tonumber(c.perBench) or 3)
    if per < 2 or per > 4 then per = 3 end
    local side = #NC.BENCHES * per
    seatInfo = { perBench = per, perSide = side, car = 2 * side, train = 2 * side * NC.units, x = 1.52, yaw = 70.0 }
    -- the order a car's seats are given: each bench's middle seat first, the middle benches first, the two sides in turn,
    -- then the seats beside them -- riders spread through the car as people do, not packed at its back
    seatOrder = {}
    local ks = {}
    for k = 0, per - 1 do ks[#ks + 1] = k end
    table.sort(ks, function(p, q)
        local dp, dq = math.abs(p - (per - 1) / 2), math.abs(q - (per - 1) / 2)
        if dp ~= dq then return dp < dq end
        return p < q
    end)
    for _, k in ipairs(ks) do
        for _, bi in ipairs({ 2, 3, 1, 4 }) do
            for _, sd in ipairs({ 1, -1 }) do seatOrder[#seatOrder + 1] = { sd, (bi - 1) * per + k } end
        end
    end
    return seatInfo
end

--- r31: slot 1..seatsOf().car of a car -> side (+1 the right, -1 the left, facing the nose) and j (0.. from the car's back)
function NC.seatSlot(slot)
    NC.seatsOf()
    local o = seatOrder[math.max(1, math.min(#seatOrder, math.floor(tonumber(slot) or 1)))]
    return o[1], o[2]
end

--- r42: seat j of a side (0.. from the car's back): its place along the car, evenly along its bench
function NC.seatY(j)
    local SE = NC.seatsOf()
    j = math.max(0, math.min(SE.perSide - 1, math.floor(tonumber(j) or 0)))
    local bn = NC.BENCHES[math.floor(j / SE.perBench) + 1]
    return bn[1] + (bn[2] - bn[1]) * ((j % SE.perBench) + 0.5) / SE.perBench
end

--- r42: where a rider who has stood up may walk, in the car's frame (x to its right, y to its nose): the floor of the same
--- interior with what stands on it 0.25..1.8 m up, less a body's 0.3 m -- the aisle the length of the car, and the three
--- door bays to the doors
NC.WALK = { aisle = { x = 0.9, y0 = -8.51, y1 = 7.41 }, bayX = 1.7, bays = { { -5.80, -4.52 }, { -1.16, 0.12 }, { 3.48, 4.76 } } }
--- the nearest point a walking rider may stand on: x, y, and whether it was moved there
function NC.walkClamp(x, y)
    local best, bx, by = math.huge, x, y
    local function try(x0, x1, y0, y1)
        local cx, cy = math.max(x0, math.min(x1, x)), math.max(y0, math.min(y1, y))
        local d = (cx - x) ^ 2 + (cy - y) ^ 2
        if d < best then best, bx, by = d, cx, cy end
    end
    local A = NC.WALK.aisle
    try(-A.x, A.x, A.y0, A.y1)
    for _, q in ipairs(NC.WALK.bays) do try(-NC.WALK.bayX, NC.WALK.bayX, q[1], q[2]) end
    return bx, by, best > 1e-10
end

--- r42: the riders seen in the car by everyone (Open77's framed placements: Open77.frames in the games, playAt with a frame
--- on the server). Each game publishes a frame a car, from the same numbers in the same moment as it puts the car's props:
--- the floor under the car's middle, turned and pitched with it (x to its right, y to its nose, z up). A rider who stays
--- on the line rides in their train's car's frame; one bound for another line in a frame of their own car's (sch.key) --
--- the car of their train until it leaves it, then the car alone.
function NC.carName(lineId, k, u) return ("car:%s%d:%d"):format(lineId, k, u) end
function NC.rideName(key) return "ride:" .. tostring(key) end
--- the frame of a car at pose p (NC.rideAt's, or { x, y, z, hdg, pitch } at its props' pivot height)
function NC.carFrame(p)
    local a, h = math.rad(p.pitch or 0.0), math.rad(p.hdg)
    local f = NC.CAR_FLOOR
    return { x = p.x - math.sin(a) * math.cos(h) * f, y = p.y - math.sin(a) * math.sin(h) * f, z = p.z + math.cos(a) * f,
             yaw = (p.hdg - 90.0) % 360, pitch = p.pitch or 0.0 }
end
--- a seat's pose in its car's frame (seat: { side, j }; pose: { x, z, yaw }, config.ncart.seats): { x, y, z, yaw }
NC.SEAT_POSE = { x = 1.47, z = 0.02, yaw = 90.0 }
function NC.seatPose(seat, pose)
    pose = pose or NC.SEAT_POSE
    local side = ((seat and seat.side) or 1) >= 0 and 1 or -1
    return { x = side * pose.x, y = NC.seatY((seat and seat.j) or 0), z = pose.z, yaw = side * pose.yaw }
end

--- r31: the doors of the train standing at a station, from the moment it leaves (L): when they start to open (a second
--- after it stops), when they start to close (doorsClose before it leaves) -- the platform screen doors follow them
NC.DOOR_DELAY = 1.0
function NC.doorTimes(L, dwell)
    dwell = tonumber(dwell) or NC.dwell                     -- r32: track B's train stands its own dwell
    return L - dwell, L - dwell + NC.DOOR_DELAY, L - NC.doorsClose, L
end

--- a line's colour as r, g, b (0..1)
function NC.rgb(lineId)
    local ln = NC.lines[lineId]
    local h = ln and ln.color or "#FFFFFF"
    return tonumber(h:sub(2, 3), 16) / 255, tonumber(h:sub(4, 5), 16) / 255, tonumber(h:sub(6, 7), 16) / 255
end
