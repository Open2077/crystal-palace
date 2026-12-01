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
-- Pure Lua: no native is called here. Both sides load it after shared/station.lua.
CrystalPalace = CrystalPalace or {}
local NC = { VERSION = "0.29.0", EPOCH = 1790000000, ok = false, lines = {}, stations = {}, order = {} }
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

--- the distance covered tau seconds into a run of d metres (speeding up at a to v, cruising, slowing at a to a stop)
local function runDist(d, a, v, tau)
    if tau <= 0 then return 0.0 end
    local ta = v / a
    local da = 0.5 * a * ta * ta
    if 2.0 * da >= d then                                   -- too short to reach the speed: up half way, down again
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
NC.runDist = runDist

--- the seconds a run of d metres takes
local function runTime(d, a, v)
    if d <= 0 then return 0.0 end
    local ta = v / a
    if a * ta * ta >= d then return 2.0 * math.sqrt(d / a) end
    return d / v + v / a
end
NC.runTime = runTime

--- a track: its polyline (cum: metres to each vertex, L round), its stops (s along it, in the line's order), one train's
--- timeline round it (dwell at stop 1, run to 2, dwell at 2, ... run back to 1) with `dwell` seconds at each stop
local function buildTrack(id, V, stopsS, dwell)
    local cum = { 0.0 }
    for i = 1, #V do
        local a, b = V[i], V[(i % #V) + 1]
        cum[i + 1] = cum[i] + math.sqrt((b[1] - a[1]) ^ 2 + (b[2] - a[2]) ^ 2)
    end
    local tk = { id = id, verts = V, cum = cum, L = cum[#V + 1], stops = {}, dwell = dwell }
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

--- the point s metres along a line's loop (r32: train k's track, A without k): x, y, the heading of the way the trains
--- run (degrees, atan2 of +x)
function NC.pointAt(lineId, s, k)
    local ln = trackOf(NC.lines[lineId], k)
    s = s % ln.L
    local V, cum = ln.verts, ln.cum
    local lo, hi = 1, #V
    while lo < hi do                                         -- the chord holding s (binary search on cum)
        local mid = math.floor((lo + hi + 1) / 2)
        if cum[mid] <= s then lo = mid else hi = mid - 1 end
    end
    local a, b = V[lo], V[(lo % #V) + 1]
    local seg = cum[lo + 1] - cum[lo]
    local f = seg > 0 and (s - cum[lo]) / seg or 0
    return a[1] + (b[1] - a[1]) * f, a[2] + (b[2] - a[2]) * f, atan2d(b[2] - a[2], b[1] - a[1])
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
-- it down to a hold point by the other line's turnout, and when the next train of that line passes the turnout the
-- rider changes into its last car (a cut under a fade: the spur meets the loop facing the way the trains come from)
-- and rides it to the destination. Both sides reckon every moment of it from the boarding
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
    local sm = s + ((NC.units - 1) / 2.0 - u) * NC.pitch
    local ax, ay = NC.pointAt(lineId, sm - 6.5, k)
    local bx, by = NC.pointAt(lineId, sm + 6.5, k)
    local dx, dy = bx - ax, by - ay
    local l = math.sqrt(dx * dx + dy * dy)
    if l < 1e-6 then dx, dy, l = 1, 0, 1 end
    dx, dy = dx / l, dy / l
    local mx, my = (ax + bx) / 2, (ay + by) / 2
    local hdg = atan2d(dy, dx)
    return mx, my, hdg, mx + dx * NC.pivotOff, my + dy * NC.pivotOff, (hdg - 90.0) % 360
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

--- a run of d metres from speed v0 to speed v1 (speeding up or slowing at a, at most vmax): { T = seconds,
--- at = function(t) -> metres run, speed }
function NC.motion(d, v0, v1, vmax, a)
    v0, v1 = math.max(0.0, v0 or 0.0), math.max(0.0, v1 or 0.0)
    local vc = math.sqrt(math.max(0.0, (2.0 * a * d + v0 * v0 + v1 * v1) / 2.0))
    vc = math.min(vc, math.max(vmax, v0, v1))
    local d1 = math.abs(vc * vc - v0 * v0) / (2.0 * a)
    local d3 = math.abs(vc * vc - v1 * v1) / (2.0 * a)
    if d1 + d3 > d + 1e-6 then                    -- too short to change speed fully: straight from v0 to v1
        local T = (v0 + v1) > 1e-6 and 2.0 * d / (v0 + v1) or 0.0
        local acc = T > 0 and (v1 - v0) / T or 0.0
        return { T = T, at = function(t)
            t = math.max(0.0, math.min(t, T))
            return math.min(d, v0 * t + 0.5 * acc * t * t), v0 + acc * t
        end }
    end
    local t1 = math.abs(vc - v0) / a
    local t3 = math.abs(vc - v1) / a
    local t2 = vc > 1e-6 and (d - d1 - d3) / vc or 0.0
    local s1 = vc >= v0 and a or -a
    local s3 = v1 >= vc and a or -a
    local T = t1 + t2 + t3
    return { T = T, at = function(t)
        t = math.max(0.0, math.min(t, T))
        if t <= t1 then return v0 * t + 0.5 * s1 * t * t, v0 + s1 * t end
        if t <= t1 + t2 then return d1 + vc * (t - t1), vc end
        local u = t - t1 - t2
        return math.min(d, d1 + vc * t2 + vc * u + 0.5 * s3 * u * u), vc + s3 * u
    end }
end

-- a spur's path with its horizontal distances: { pts, cum, L }
local spurCache = {}
local function spurOf(lineId)
    if spurCache[lineId] then return spurCache[lineId] end
    local sp = NC.lift and NC.lift.spurs and NC.lift.spurs[lineId]
    if type(sp) ~= "table" or type(sp.path) ~= "table" or #sp.path < 2 then return nil end
    local cum = { 0.0 }
    for i = 2, #sp.path do
        local a, b = sp.path[i - 1], sp.path[i]
        cum[i] = cum[i - 1] + math.sqrt((b.x - a.x) ^ 2 + (b.y - a.y) ^ 2)
    end
    local out = { def = sp, pts = sp.path, cum = cum, L = cum[#cum] }
    spurCache[lineId] = out
    return out
end

local function spurXYZ(sp, d)
    local P, cum = sp.pts, sp.cum
    d = math.max(0.0, math.min(d, sp.L))
    local lo, hi = 1, #P - 1
    while lo < hi do
        local mid = math.floor((lo + hi + 1) / 2)
        if cum[mid] <= d then lo = mid else hi = mid - 1 end
    end
    local a, b = P[lo], P[lo + 1]
    local seg = cum[lo + 1] - cum[lo]
    local f = seg > 0 and (d - cum[lo]) / seg or 0
    return a.x + (b.x - a.x) * f, a.y + (b.y - a.y) * f, a.z + (b.z - a.z) * f
end

-- r34: the car's heading on a spur -- the chord between two points SPUR_HEAD m either side of it (as a car's bogies), not
-- the polyline's segment: the segments' turns (5.8 deg every 4 m on the turnouts' curves) turned the car, and the rider's
-- view on its body, in steps (the owner, 2026-12-01: "when riding in cart it still is shaking around ... on low fps")
local SPUR_HEAD = 3.0
local SPUR_BLEND = 6.0          -- ... and up the spur from the turnout, the line's heading turns into the spur's over 6 m
NC.SPUR_HEAD, NC.SPUR_BLEND = SPUR_HEAD, SPUR_BLEND

--- the point d metres up a line's spur (from its turnout): x, y, z (the deck), the heading up the spur
function NC.spurPoint(lineId, d)
    local sp = spurOf(lineId)
    d = math.max(0.0, math.min(d, sp.L))
    local x, y, z = spurXYZ(sp, d)
    local ax, ay = spurXYZ(sp, d - SPUR_HEAD)
    local bx, by = spurXYZ(sp, d + SPUR_HEAD)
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
    -- 1. this line's train until its last car is at the turnout
    local sTr = NC.trainAt(la.id, k, Tb).s
    local D = (sa.def.junction - (sTr - rearBack())) % la.L
    if D < 1.0 then D = D + la.L end
    local Tdec = NC.timeAfter(la.id, k, Tb, D)
    if not Tdec then return nil, "the timetable has no way to the turnout" end
    local vdec = NC.trainAt(la.id, k, Tdec).speed or 0.0
    legs[#legs + 1] = { kind = "line", line = la.id, k = k, t0 = Tb, t1 = Tdec }
    for _, st in ipairs(stopsBetween(la, k, Tb, Tdec, fromId)) do mark(st.at, "stop", st.name) end
    -- 2. up the spur to the bay
    local stopA = tonumber(sa.def.stop) or (sa.L - 14.0)
    local m1 = NC.motion(stopA, vdec, 0.0, vS, aS)
    local t = Tdec
    -- r34: the car's heading on the line at the turnout (the spur's heading turns from it over its first SPUR_BLEND m)
    local _, _, h0 = NC.unitAt(la.id, NC.trainAt(la.id, k, Tdec).s, u, k)
    legs[#legs + 1] = { kind = "spur", line = la.id, t0 = t, t1 = t + m1.T, motion = m1, d0 = 0.0, dir = 1, h0 = h0 }
    mark(t, "spur", ("Under the %s"):format(sa.def.walkway or "walkway"))
    t = t + m1.T
    -- 3. the bay, the traverser, the lift, the traverser, the other bay (r31: the car keeps facing up the spur it came up:
    --    it runs back down the other spur tail first -- `back` tells the view which way the car goes)
    legs[#legs + 1] = { kind = "bay", z = zA, x = bay.x, hdg = 90.0, t0 = t, t1 = t + dwell }
    t = t + dwell
    local tr = math.abs((bay.liftX or bay.x) - bay.x)
    local tT = runTime(tr, math.min(aS, 1.0), vT)
    legs[#legs + 1] = { kind = "traverse", z = zA, xa = bay.x, xb = bay.liftX or bay.x, hdg = 90.0, t0 = t, t1 = t + tT,
                        a = math.min(aS, 1.0), v = vT }
    t = t + tT
    local dz = math.abs(zB - zA)
    local tL = runTime(dz, aL, vL)
    legs[#legs + 1] = { kind = "lift", za = zA, zb = zB, x = bay.liftX or bay.x, t0 = t, t1 = t + tL, dz = dz, a = aL, v = vL }
    mark(t, "lift", ("Train elevator: %s to the %s"):format(zB > zA and "up" or "down", lb.name))
    t = t + tL
    legs[#legs + 1] = { kind = "traverse", z = zB, xa = bay.liftX or bay.x, xb = bay.x, hdg = 90.0, back = true, t0 = t,
                        t1 = t + tT, a = math.min(aS, 1.0), v = vT }
    t = t + tT
    legs[#legs + 1] = { kind = "bay", z = zB, x = bay.x, hdg = 90.0, back = true, t0 = t, t1 = t + dwell }
    t = t + dwell
    -- 4. down the other spur to the hold point by its turnout
    local stopB = tonumber(sb.def.stop) or (sb.L - 14.0)
    local m2 = NC.motion(stopB - NC.HOLD, 0.0, 0.0, vS, aS)
    legs[#legs + 1] = { kind = "spur", line = lb.id, t0 = t, t1 = t + m2.T, motion = m2, d0 = stopB, dir = -1 }
    mark(t, "spur", ("Under the %s"):format(sb.def.walkway or "walkway"))
    t = t + m2.T
    -- 5. wait at the hold point for the next train of that line to pass the turnout: the rider changes into its last
    --    car (the spur meets the loop facing the way the trains come from: the change is a cut, under a fade)
    local function passAfter(kk, T0)
        local s0 = NC.trainAt(lb.id, kk, T0).s
        local D2 = (sb.def.junction - (s0 - rearBack())) % lb.L
        if D2 < 0.5 then D2 = D2 + lb.L end
        return NC.timeAfter(lb.id, kk, T0, D2)
    end
    local best = nil
    for kk = 1, lb.trains do
        if not lb.double or kk == 1 then                    -- r32: the spur meets track A: its train
            local Tp = passAfter(kk, t + NC.MIN_WAIT)
            if Tp and (not best or Tp < best.Tp) then best = { k = kk, Tp = Tp } end
        end
    end
    if not best then return nil, "the timetable has no train to join on the " .. lb.name end
    legs[#legs + 1] = { kind = "hold", line = lb.id, d = NC.HOLD, t0 = t, t1 = best.Tp }
    mark(t, "hold", ("Waiting for the %s"):format(lb.name))
    -- 6. that train's last car to the destination
    local Ta = NC.nextDwellAt(lb.id, best.k, best.Tp, b.index)
    legs[#legs + 1] = { kind = "line", line = lb.id, k = best.k, t0 = best.Tp, t1 = Ta }
    mark(best.Tp, "join", ("The %s"):format(lb.name))
    for _, st in ipairs(stopsBetween(lb, best.k, best.Tp, Ta, nil)) do mark(st.at, "stop", st.name) end
    sch.k2 = best.k
    sch.T1 = Ta + NC.ARRIVE_S
    return sch
end

--- where the rider's car is at wall time T: { x, y, z (the car's pivot: its deck + dtrain), hdg (the way its nose
--- points, atan2 degrees), leg (index), kind, link (true in the train elevator's car), line, k, floorZ (the deck under
--- it), back (r31: the car runs -- or, standing, will run -- tail first: after the train elevator, down the other spur) }
function NC.rideAt(sch, T)
    local legs = sch.legs
    local i = 1
    while i < #legs and T >= legs[i].t1 do i = i + 1 end
    local g = legs[i]
    local dt = sch.dtrain or 0.58
    if g.kind == "line" then
        local tr = NC.trainAt(g.line, g.k, math.max(g.t0, math.min(T, g.t1)))
        local mx, my, hdg = NC.unitAt(g.line, tr.s, sch.unit or (NC.units - 1), g.k)     -- r31: the rider's car
        local ln = NC.lines[g.line]
        return { x = mx, y = my, z = ln.z, hdg = hdg, leg = i, kind = "line", link = false, line = g.line, k = g.k,
                 floorZ = ln.deck, speed = tr.speed, state = tr.state, station = tr.station }
    elseif g.kind == "spur" or g.kind == "hold" then
        local d, v = g.d or g.d0, 0.0
        if g.kind == "spur" then
            local run, sp = g.motion.at(math.max(0.0, T - g.t0))
            d = g.d0 + g.dir * run
            v = sp
        end
        local x, y, z, h = NC.spurPoint(g.line, d)
        local hdg = h                                       -- r31: the car faces up the spur both ways (no turntable)
        if g.h0 and d < SPUR_BLEND then                     -- r34: off the line's heading, not a turn at the turnout
            local f = math.max(0.0, d / SPUR_BLEND)
            f = f * f * (3.0 - 2.0 * f)
            hdg = g.h0 + ((((h - g.h0) + 180.0) % 360.0) - 180.0) * f
        end
        return { x = x, y = y, z = z + dt, hdg = ((hdg + 180.0) % 360.0) - 180.0, leg = i, kind = g.kind, link = true,
                 line = g.line, floorZ = z, speed = v, back = g.kind == "hold" or (g.dir or 1) < 0 }
    elseif g.kind == "bay" then
        return { x = g.x, y = NC.lift.bay.y, z = g.z + dt, hdg = g.hdg, leg = i, kind = "bay", link = true, floorZ = g.z,
                 speed = 0.0, back = g.back == true }
    elseif g.kind == "traverse" then
        local d = math.abs(g.xb - g.xa)
        local f = d > 0 and runDist(d, g.a or 1.0, g.v or 2.0, math.max(0.0, T - g.t0)) / d or 1.0
        return { x = g.xa + (g.xb - g.xa) * math.min(1.0, f), y = NC.lift.bay.y, z = g.z + dt, hdg = g.hdg, leg = i,
                 kind = "traverse", link = true, floorZ = g.z, speed = 0.0, back = g.back == true }
    else                                                    -- the lift: up or down (r31: not turning -- see the legs)
        local f = g.dz > 0 and runDist(g.dz, g.a, g.v, math.max(0.0, T - g.t0)) / g.dz or 1.0
        f = math.max(0.0, math.min(1.0, f))
        local z = g.za + (g.zb - g.za) * f
        return { x = g.x, y = NC.lift.bay.y, z = z + dt, hdg = 90.0, leg = i, kind = "lift", link = true,
                 floorZ = (f < 0.5) and g.za or g.zb, speed = 0.0, liftF = f }
    end
end

--- r31: a car's seats (shared/config.lua ncart.seats): per side, the first seat's place along the car (y0, from its
--- middle, m; dy between them) and how far out from the aisle (x); a train's seats in all
function NC.seatsOf()
    local c = (CrystalPalace.config and CrystalPalace.config.ncart and CrystalPalace.config.ncart.seats) or {}
    local per = math.max(1, math.floor(tonumber(c.perSide) or 14))
    return { perSide = per, car = 2 * per, train = 2 * per * NC.units, x = tonumber(c.x) or 1.25,
             y0 = tonumber(c.y0) or -8.0, dy = tonumber(c.dy) or 1.0, yaw = tonumber(c.yaw) or 70.0 }
end

--- r31: slot 1..2*perSide of a car -> side (+1 the right, -1 the left, facing the nose) and j (0 at y0)
function NC.seatSlot(slot)
    local per = NC.seatsOf().perSide
    slot = math.floor(tonumber(slot) or 1)
    return (slot <= per) and 1 or -1, (slot - 1) % per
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
