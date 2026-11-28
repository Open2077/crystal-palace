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
-- Pure Lua: no native is called here. Both sides load it after shared/station.lua.
CrystalPalace = CrystalPalace or {}
local NC = { VERSION = "0.24.0", EPOCH = 1790000000, ok = false, lines = {}, stations = {}, order = {} }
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

local function prepare()
    if type(LY) ~= "table" or type(LY.lines) ~= "table" or type(LY.stations) ~= "table" then return false end
    local tm = LY.timing or {}
    NC.speed, NC.accel = tonumber(tm.speed) or 16.0, tonumber(tm.accel) or 1.1
    NC.dwell, NC.doorsClose = tonumber(tm.dwell) or 24.0, tonumber(tm.doorsClose) or 4.0
    for _, def in ipairs(LY.lines) do
        local V = def.verts
        local cum = { 0.0 }
        for i = 1, #V do
            local a, b = V[i], V[(i % #V) + 1]
            cum[i + 1] = cum[i] + math.sqrt((b[1] - a[1]) ^ 2 + (b[2] - a[2]) ^ 2)
        end
        local ln = { id = def.id, name = def.name, color = def.color, def = def, verts = V, cum = cum, L = cum[#V + 1],
                     trains = tonumber(def.trains) or 1, deck = def.deck, z = def.train, plat = def.plat, stops = {} }
        for _, sid in ipairs(def.stations) do
            local st = LY.stations[sid]
            if st then
                ln.stops[#ln.stops + 1] = { id = sid, s = st.s, name = st.name }
                NC.stations[sid] = { id = sid, line = def.id, name = st.name, s = st.s, def = st }
            end
        end
        table.sort(ln.stops, function(p, q) return p.s < q.s end)
        -- the timeline of one train: dwell at stop 1, run to 2, dwell at 2, ... run back to 1
        local t, events = 0.0, {}
        for i, stp in ipairs(ln.stops) do
            stp.index = i
            NC.stations[stp.id].index = i
            local nx = ln.stops[(i % #ln.stops) + 1]
            local d = (nx.s - stp.s) % ln.L
            if d <= 0 then d = ln.L end
            local tr = runTime(d, NC.accel, NC.speed)
            events[#events + 1] = { kind = "dwell", stop = i, t0 = t, t1 = t + NC.dwell }
            t = t + NC.dwell
            events[#events + 1] = { kind = "run", from = i, to = (i % #ln.stops) + 1, t0 = t, t1 = t + tr, d = d }
            t = t + tr
            stp.dwellAt = events[#events - 1].t0
        end
        ln.events, ln.cycle = events, t
        ln.headway = t / ln.trains
        NC.lines[def.id] = ln
        NC.order[#NC.order + 1] = def.id
    end
    NC.lift = LY.lift
    return true
end
NC.ok = prepare()

--- the point s metres along a line's loop: x, y, the heading of the way the trains run (degrees, atan2 of +x)
function NC.pointAt(lineId, s)
    local ln = NC.lines[lineId]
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
    local ln = NC.lines[lineId]
    if not ln then return nil end
    local tau = (T + (k - 1) * ln.headway) % ln.cycle
    for _, e in ipairs(ln.events) do
        if tau < e.t1 or e == ln.events[#ln.events] then
            if e.kind == "dwell" then
                local stp = ln.stops[e.stop]
                local left = e.t1 - tau
                return { s = stp.s, state = "dwell", stop = e.stop, station = stp.id, left = left,
                         doors = left > NC.doorsClose, speed = 0.0 }
            end
            local u = tau - e.t0
            local from = ln.stops[e.from]
            local dd = runDist(e.d, NC.accel, NC.speed, u)
            local eps = 0.25
            local sp = (runDist(e.d, NC.accel, NC.speed, u + eps) - dd) / eps
            return { s = (from.s + dd) % ln.L, state = "run", stop = e.to, station = ln.stops[e.to].id, left = e.t1 - tau,
                     doors = false, speed = sp }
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

--- seconds until the next train stands at a station (0 while one does), and which
function NC.nextArrival(stationId, T)
    local st = NC.stations[stationId]
    if not st then return nil end
    local ln = NC.lines[st.line]
    local best, bk = math.huge, nil
    local stp = ln.stops[st.index]
    for k = 1, ln.trains do
        local tau = (T + (k - 1) * ln.headway) % ln.cycle
        local w = (stp.dwellAt - tau) % ln.cycle
        if tau >= stp.dwellAt and tau < stp.dwellAt + NC.dwell then w = 0 end
        if w < best then best, bk = w, k end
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

--- a line's colour as r, g, b (0..1)
function NC.rgb(lineId)
    local ln = NC.lines[lineId]
    local h = ln and ln.color or "#FFFFFF"
    return tonumber(h:sub(2, 3), 16) / 255, tonumber(h:sub(4, 5), 16) / 255, tonumber(h:sub(6, 7), 16) / 255
end
