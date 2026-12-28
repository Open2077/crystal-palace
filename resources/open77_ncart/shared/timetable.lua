-- open77_ncart (shared): NCART in Night City -- the timetable.
--
-- The game's own NCART made one system every player shares: six lines on the city's own rails (shared/network.lua,
-- generated from the game's NCART by tools/network/build_network.py), each run by ONE train on one clock -- the server's (T =
-- seconds since the data's epoch on the server's wall clock: the server's Open77.time.unix, each game's
-- Ncart.clock). Every game and the server reckon the same train in the same place from it, so a train a player
-- sees is the train the server lets them ride, and every player sees it in the same place.
--   * a line is a route round its tracks: the City Loop round and round; a shuttle out to its far end and back, turned
--     round at its ends (and where its rails do: Rancho Coronado), its far end's dwell taking up the rest of its period.
--     The Watson and Santo Domingo lines share the City Loop's period, offset from it so that no two trains are ever on
--     the same rails at once (the generator checks it, and the tests);
--   * between two stops a train speeds up at `accel`, cruises at up to `speed`, slower through the bends (1.2.0), and slows
--     down to stand at the stop: running
--     through, its middle on the stop's spot (the game's own, where its NCART train stands); turned round, its whole
--     length on the side it came from (it leaves the way it came, its last car first);
--   * a train is two units back to back (a cab at each end): it runs either way without turning; `par` (the turns so
--     far) says which unit leads;
--   * 1.2.0: each unit stands on two bogies on the way -- its line's rails, smoothed (CC.wayAt, CC.carAt) -- and turns and
--     climbs with them.
-- CC.trainAt(line, T), CC.unitsAt(line, s, par) (the props), CC.standingAt(station, T), CC.journey(from, to, T) (the
-- legs of a ride, changes included), CC.rideAt(leg, unit, T) (the rider's car).
-- Pure Lua: no native is called here. Both sides load it after shared/network.lua.
Ncart = Ncart or {}
local CC = { VERSION = "1.2.0", ok = false, lines = {}, order = {}, stations = {}, stationOrder = {} }
Ncart.city = CC
local D = Ncart.data
CC.EPOCH = (D and D.epoch) or 1790000000

local function atan2d(dy, dx)
    local a
    if dx > 0 then a = math.atan(dy / dx)
    elseif dx < 0 then a = math.atan(dy / dx) + (dy >= 0 and math.pi or -math.pi)
    elseif dy > 0 then a = math.pi / 2
    elseif dy < 0 then a = -math.pi / 2
    else a = 0 end
    return math.deg(a)
end
CC.atan2d = atan2d

-- the trains' make-up: two of the game's NCART units (public_train_a), back to back
CC.UNITS = 2
CC.UNIT_LEN, CC.GAP = 20.747, 0.5
CC.PIVOT_OFF = (9.706 - 11.041) / 2.0          -- a unit's pivot from its middle, along the way its nose faces
CC.PARTS = {
    "base\\vehicles\\special\\public_train\\entities\\meshes\\public_train_a_back.mesh",
    "base\\vehicles\\special\\public_train\\entities\\meshes\\public_train_a.mesh",
    "base\\vehicles\\special\\public_train\\entities\\meshes\\public_train_a_front.mesh",
}
CC.APPEARANCE = "on"
CC.FLOOR_DROP = 0.04                -- the station decks under the trains: this far under the path (NCWE rays, 2026-12-01)
CC.HALF = (CC.UNIT_LEN + CC.GAP) / 2.0
CC.LENGTH = 2 * CC.UNIT_LEN + CC.GAP
CC.SMOOTH = 4.0                     -- 1.2.0: the way: the rails' polyline, its mean over this far either side (m) ...
CC.BOGIE = 6.5                      -- ... a unit: between two points of it this far ahead of and behind its middle

--- 1.1.8 ("i want the ncart train to be smoothed more"): a change of speed is an S-shaped ramp. A straight ramp switches
--- the acceleration on and off at once -- a jolt as the train pulls away, as it reaches its speed, as it begins to brake
--- and, the one a rider feels most, as it stops. Over a ramp's first and last quarter (RAMP_K) the acceleration now eases
--- in and out in a straight line, between them it is steady (4/3 of `accel`), so the speed leaves and meets each steady
--- stretch without a corner. The S is symmetric: a ramp covers the same metres in the same seconds as the straight one;
--- only where the train is WITHIN a ramp changes (11 m at most at 20 m/s and 1 m/s2).
--- rust/ncart-sync/src/timetable.rs (`s_ramp`, `s_step`, `plan_at`) is the same arithmetic in the same order.
local RAMP_K = 0.25
local RAMP_A = 1.0 / (1.0 - RAMP_K)
--- S: the share of the speed x of the way through a ramp (0..1)
local function sStep(x)
    if x <= 0.0 then return 0.0 elseif x >= 1.0 then return 1.0 end
    if x < RAMP_K then return RAMP_A * x * x / (2.0 * RAMP_K) end
    if x <= 1.0 - RAMP_K then return RAMP_A * (x - RAMP_K / 2.0) end
    local w = 1.0 - x
    return 1.0 - RAMP_A * w * w / (2.0 * RAMP_K)
end
--- the integral of S from 0 to x (1/2 at x = 1)
local function sRamp(x)
    if x <= 0.0 then return 0.0 elseif x >= 1.0 then return x - 0.5 end
    if x < RAMP_K then return RAMP_A * x * x * x / (6.0 * RAMP_K) end
    if x <= 1.0 - RAMP_K then
        return RAMP_A * (RAMP_K * RAMP_K / 6.0 + (x * x - RAMP_K * RAMP_K) / 2.0 - (RAMP_K / 2.0) * (x - RAMP_K))
    end
    local w = 1.0 - x
    return x - 0.5 + RAMP_A * w * w * w / (6.0 * RAMP_K)
end
CC.sStep, CC.sRamp, CC.RAMP_K = sStep, sRamp, RAMP_K

--- 1.2.0: a run's speed ("fix polish ncart ride smoothness fully end to end"): the city's rails turn as tightly as 17 m of
--- radius, and at 20 m/s a car was swung round at over 60 degrees a second there. A run is now a chain of steady stretches and
--- S-shaped changes of speed between them, slower through the bends (at most 20 degrees a second), worked out by
--- tools/network/speed.py and written with the network. list: { seconds, the speed at their end, ... }; d: the run's metres; T:
--- its seconds -> { { t0, t1, s0, v0, v1 }, ... } on the run's own clock and metres, fitted to them exactly
local function speedPlan(list, d, T)
    local st, ss, v = 0.0, 0.0, 0.0
    for i = 1, #list, 2 do
        st, ss, v = st + list[i], ss + (v + list[i + 1]) * 0.5 * list[i], list[i + 1]
    end
    local kt, ks = T / st, d / ss
    local out = {}
    local t, s = 0.0, 0.0
    v = 0.0
    for i = 1, #list, 2 do
        local dur, w = list[i] * kt, list[i + 1] * ks / kt
        out[#out + 1] = { t0 = t, t1 = t + dur, s0 = s, v0 = v, v1 = w }
        t, s, v = t + dur, s + (v + w) * 0.5 * dur, w
    end
    return out
end
CC.speedPlan = speedPlan

--- how far a train is tau seconds into its run, and its speed there
local function planAt(plan, d, tau)
    if tau <= 0.0 then return 0.0, 0.0 end
    local n = #plan
    if tau >= plan[n].t1 then return d, 0.0 end
    local lo, hi = 1, n
    while lo < hi do                                         -- the stretch holding tau (binary search on t1)
        local mid = (lo + hi) // 2
        if plan[mid].t1 <= tau then lo = mid + 1 else hi = mid end
    end
    local p = plan[lo]
    local dur = p.t1 - p.t0
    local x = tau - p.t0
    return p.s0 + p.v0 * x + (p.v1 - p.v0) * dur * sRamp(x / dur), p.v0 + (p.v1 - p.v0) * sStep(x / dur)
end
CC.planAt = planAt

local function prepare()
    if type(D) ~= "table" or type(D.lines) ~= "table" or type(D.stations) ~= "table" then return false end
    local tm = D.timing or {}
    CC.speed, CC.accel = tonumber(tm.speed) or 20.0, tonumber(tm.accel) or 1.0
    CC.dwell, CC.doorsClose = tonumber(tm.dwell) or 20.0, tonumber(tm.doorsClose) or 4.0
    for sid, st in pairs(D.stations) do
        CC.stations[sid] = { id = sid, name = st.name, arrival = st.arrival, exit = st.exit, area = st.area, platforms = st.platforms,
                             lines = st.lines, def = st }
        CC.stationOrder[#CC.stationOrder + 1] = sid
    end
    table.sort(CC.stationOrder)
    for _, def in ipairs(D.lines) do
        local X, Y, Z = { 0.0 }, { 0.0 }, { 0.0 }           -- 1.2.0: the path's integral to each point (CC.wayAt)
        -- the route's path: its tracks in turn (a reversed one backwards), each join once; closed (its end its start)
        local P, cum = {}, { 0.0 }
        local function add(x, y, z)
            local n = #P // 3
            if n > 0 then
                local px, py, pz = P[3 * n - 2], P[3 * n - 1], P[3 * n]
                local d = math.sqrt((x - px) ^ 2 + (y - py) ^ 2 + (z - pz) ^ 2)
                if d < 1e-4 then return end
                cum[#cum + 1] = cum[#cum] + d
                X[n + 1], Y[n + 1], Z[n + 1] = X[n] + (px + x) * 0.5 * d, Y[n] + (py + y) * 0.5 * d, Z[n] + (pz + z) * 0.5 * d
            end
            P[#P + 1], P[#P + 2], P[#P + 3] = x, y, z
        end
        for _, r in ipairs(def.route) do
            local seg = def.segs[r[1]]
            local n = #seg // 3
            if r[2] then
                for i = n, 1, -1 do add(seg[3 * i - 2], seg[3 * i - 1], seg[3 * i]) end
            else
                for i = 1, n do add(seg[3 * i - 2], seg[3 * i - 1], seg[3 * i]) end
            end
        end
        local ln = { id = def.id, name = def.name, color = def.color, kind = def.kind, period = def.period,
                     phase = def.phase or 0.0, P = P, n = #P // 3, cum = cum, X = X, Y = Y, Z = Z, L = cum[#cum], stops = {},
                     events = {}, windows = {}, folds = {}, def = def }
        for i, sp in ipairs(def.stops) do
            ln.stops[i] = { index = i, st = sp.st, plat = sp.plat, s = sp.s, fold = sp.fold == true,
                            name = CC.stations[sp.st] and CC.stations[sp.st].name }
            if sp.fold then ln.folds[#ln.folds + 1] = sp.s end
        end
        for i, e in ipairs(def.events) do
            if e[1] == "dwell" then
                ln.events[i] = { kind = "dwell", stop = e[2], t0 = e[3], t1 = e[4], s = e[5], par = e[6] }
                local w = ln.windows[e[2]]                     -- a stop's dwell: from its first half's start to its last's end
                if not w then ln.windows[e[2]] = { t0 = e[3], t1 = e[4], ev = i } else w.t1 = e[4] end
            else
                ln.events[i] = { kind = "run", from = e[2], t0 = e[3], t1 = e[4], s0 = e[5], d = e[6], par = e[7], to = e[8],
                                 plan = speedPlan(e[9], e[6], e[4] - e[3]) }
            end
        end
        CC.lines[def.id] = ln
        CC.order[#CC.order + 1] = def.id
    end
    return #CC.order > 0
end
CC.ok = prepare()

-- ------------------------------------------------------------------ the paths
-- the stretch of a line's path holding s (0..L): its first point and how far along it (0..1)
local function stretch(ln, s)
    local cum = ln.cum
    local lo, hi = 1, #cum
    while lo < hi do                                         -- (binary search on cum)
        local mid = (lo + hi + 1) // 2
        if cum[mid] <= s then lo = mid else hi = mid - 1 end
    end
    if lo >= #cum then lo = #cum - 1 end
    local seg = cum[lo + 1] - cum[lo]
    return lo, seg, seg > 0 and (s - cum[lo]) / seg or 0.0
end

--- the point s metres along a line's route (round and round): x, y, z
function CC.pathAt(lid, s)
    local ln = CC.lines[lid]
    local P = ln.P
    local a, _, t = stretch(ln, s % ln.L)
    local ax, ay, az = P[3 * a - 2], P[3 * a - 1], P[3 * a]
    local bx, by, bz = P[3 * a + 1], P[3 * a + 2], P[3 * a + 3]
    return ax + (bx - ax) * t, ay + (by - ay) * t, az + (bz - az) * t
end

--- 1.2.0 ("fix polish ncart ride smoothness fully end to end"): the way. The rails' path is a polyline: a car whose ends were
--- on it turned and climbed in small jerks, one at each of its corners, and its middle ran on the corners themselves. The way
--- at s is the path's mean from CC.SMOOTH before s to CC.SMOOTH after it (exact: the difference of the path's integral at the
--- two), which has no corner: its direction turns evenly. Where the rails run straight it is the path; round the city's
--- tightest curves it is 0.2 m inside it at most
local function integral(ln, s)
    local P = ln.P
    local a, l, t = stretch(ln, s)
    local h = t * t * 0.5
    local ax, ay, az = P[3 * a - 2], P[3 * a - 1], P[3 * a]
    return ln.X[a] + (ax * t + (P[3 * a + 1] - ax) * h) * l, ln.Y[a] + (ay * t + (P[3 * a + 2] - ay) * h) * l,
        ln.Z[a] + (az * t + (P[3 * a + 3] - az) * h) * l
end

function CC.wayAt(lid, s)
    local ln = CC.lines[lid]
    local L, r, n = ln.L, CC.SMOOTH, #ln.cum
    local a, b = s - r, s + r
    local na, nb = math.floor(a / L), math.floor(b / L)
    local ax, ay, az = integral(ln, a - na * L)
    local bx, by, bz = integral(ln, b - nb * L)
    local k = nb - na                                        -- (round past the route's end)
    return (bx - ax + k * ln.X[n]) / (2.0 * r), (by - ay + k * ln.Y[n]) / (2.0 * r), (bz - az + k * ln.Z[n]) / (2.0 * r)
end

--- a unit with its middle at place s of a line's way, its nose towards +s: its middle on the rails x, y, z (between its two
--- bogies), its heading (degrees, atan2 of +x) and its pitch (degrees, nose up)
function CC.carAt(lid, s)
    local ax, ay, az = CC.wayAt(lid, s - CC.BOGIE)
    local bx, by, bz = CC.wayAt(lid, s + CC.BOGIE)
    local dx, dy, dz = bx - ax, by - ay, bz - az
    local h = math.sqrt(dx * dx + dy * dy)
    local x, y, z = (ax + bx) * 0.5, (ay + by) * 0.5, (az + bz) * 0.5
    if h < 1e-6 then return x, y, z, 0.0, 0.0 end
    return x, y, z, atan2d(dy, dx), atan2d(dz, h)
end

--- how much rail there is behind a train whose middle is at s (its last car's end to the end of the line it turned round
--- at): metres, or nil on a line that never turns
function CC.railBehind(lid, s)
    local ln = CC.lines[lid]
    local best
    for _, f in ipairs(ln.folds) do
        local d = (s - f) % ln.L
        if not best or d < best then best = d end
    end
    return best and best - CC.LENGTH / 2.0 or nil
end

-- ------------------------------------------------------------------ the trains
local function tauOf(ln, T)
    return (T + ln.phase) % ln.period
end
CC.tauOf = tauOf

--- the line's train at T: { s (its middle along the route), par (the turns so far), state = "dwell"|"run", stop (the
--- route's stop it stands at or runs to), station, left (seconds until it leaves / arrives), doors (open), speed (m/s),
--- ev (event index) }
function CC.trainAt(lid, T)
    local ln = CC.lines[lid]
    if not ln then return nil end
    local tau = tauOf(ln, T)
    local evs = ln.events
    local lo, hi = 1, #evs                                       -- the event holding tau (binary search on t1)
    while lo < hi do
        local mid = (lo + hi) // 2
        if evs[mid].t1 <= tau then lo = mid + 1 else hi = mid end
    end
    local e = evs[lo]
    if e.kind == "dwell" then
        local stp = ln.stops[e.stop]
        local left = ln.windows[e.stop].t1 - tau
        return { s = e.s, par = e.par, state = "dwell", stop = e.stop, station = stp.st, left = left,
                 doors = left > CC.doorsClose, speed = 0.0, ev = lo }
    end
    local dd, sp = planAt(e.plan, e.d, tau - e.t0)
    return { s = (e.s0 + dd) % ln.L, par = e.par, state = "run", stop = e.to, station = ln.stops[e.to].st,
             left = e.t1 - tau, doors = false, speed = sp, ev = lo }
end

--- the train's two units: u 0 leads (nose to +s) while par is even, u 1 behind it nose to -s; turned round (par odd),
--- the other way. For each: its props' pivot x, y, z, yaw (the model's nose along its local +y; the game's yaw: 0 = +Y,
--- counter-clockwise), pitch (nose up), hdg (the way its nose faces, atan2 of +x), mx, my, mz (its middle on the rails), s
--- (that middle's place on the line), sgn (1: its nose towards +s)
function CC.unitsAt(lid, s, par)
    local out = {}
    local lead = ((par or 0) % 2 == 0) and 1 or -1
    for u = 0, CC.UNITS - 1 do
        local sgn = (u == 0) and lead or -lead
        local sm = s + sgn * CC.HALF                          -- the unit's middle
        local mx, my, mz, hdg, pitch = CC.carAt(lid, sm)
        if sgn < 0 then hdg, pitch = (hdg + 180.0) % 360.0, -pitch end
        -- its props' pivot: this far on from its middle, the way its nose faces and climbs
        local h, a = math.rad(hdg), math.rad(pitch)
        local ca = math.cos(a) * CC.PIVOT_OFF
        out[u + 1] = { u = u, x = mx + math.cos(h) * ca, y = my + math.sin(h) * ca, z = mz + math.sin(a) * CC.PIVOT_OFF,
                       yaw = (hdg - 90.0) % 360.0, pitch = pitch, hdg = hdg, s = sm, mx = mx, my = my, mz = mz, sgn = sgn }
    end
    return out
end

--- the trains standing at a station at T: { { line, stop, left, doors }, ... }
function CC.standingAt(sid, T)
    local out = {}
    local st = CC.stations[sid]
    if not st then return out end
    for _, lid in ipairs(st.lines) do
        local tr = CC.trainAt(lid, T)
        if tr and tr.state == "dwell" and tr.station == sid then
            out[#out + 1] = { line = lid, stop = tr.stop, left = tr.left, doors = tr.doors }
        end
    end
    return out
end

local function stopsOf(ln, sid)
    local out = {}
    for _, stp in ipairs(ln.stops) do if stp.st == sid then out[#out + 1] = stp.index end end
    return out
end
CC.stopsOf = stopsOf

--- the wall time, at or after T0, at which the line's train next begins to stand at route stop j (or -- standing --
--- is standing there with its doors open at T0: then T0); and that dwell's first event's index
function CC.nextDwell(lid, j, T0, standing)
    local ln = CC.lines[lid]
    local w = ln.windows[j]
    if not w then return nil end
    local tau = tauOf(ln, T0)
    if standing and tau >= w.t0 and tau < w.t1 - CC.doorsClose then return T0, w.ev end
    local wait = (w.t0 - tau) % ln.period
    if wait < 1e-6 or ln.period - wait < 1e-3 then wait = 0 end
    return T0 + wait, w.ev
end

--- how long the train has stood at a stop's window w at T (on the wall clock; T inside the window). A T reckoned as the
--- window's start can come out a hair before it (floating point): that is 0, not a whole period
local function sinceStart(ln, w, T)
    local off = (tauOf(ln, T) - w.t0) % ln.period
    if ln.period - off < 1e-3 then off = 0.0 end
    return off
end
CC.sinceStart = sinceStart

--- the wall time, after the train's dwell at stop i0 (on the wall clock: it stands there at Tb), at which it next
--- stands at stop j; walking its stops round the route
local function nextStandAfter(ln, i0, Tb, j)
    local wi = ln.windows[i0]
    local base = Tb - sinceStart(ln, wi, Tb)                  -- the moment the train began to stand at i0
    local n = #ln.stops
    local i = i0
    for _ = 1, n do
        i = (i % n) + 1
        if i == j then return base + ((ln.windows[i].t0 - wi.t0) % ln.period) end
    end
    return nil
end

--- one leg: riding line lid from station a (at or after T0) to station b. { line, from, to, Tb (the train stands at a:
--- the rider gets on), Td (it leaves a), Ta (it stands at b), seconds, passed = { station ids on the way } } or nil
function CC.leg(lid, a, b, T0, standingOk)
    local ln = CC.lines[lid]
    if not ln then return nil end
    local best
    local n = #ln.stops
    for _, ja in ipairs(stopsOf(ln, a)) do
        local Tb = CC.nextDwell(lid, ja, T0, standingOk)
        if Tb then
            for _, jb in ipairs(stopsOf(ln, b)) do
                local Ta = nextStandAfter(ln, ja, Tb, jb)
                if Ta and Ta > Tb and (not best or Ta < best.Ta) then
                    local w = ln.windows[ja]
                    local began = Tb - sinceStart(ln, w, Tb)
                    local passed, i = {}, ja
                    for _ = 1, n do
                        i = (i % n) + 1
                        if i == jb then break end
                        passed[#passed + 1] = ln.stops[i].st
                    end
                    best = { line = lid, from = a, to = b, Tb = Tb, Td = began + (w.t1 - w.t0), Ta = Ta, ja = ja, jb = jb,
                             seconds = Ta - Tb, passed = passed }
                end
            end
        end
    end
    return best
end

CC.CHANGE_S = 15.0                 -- a change of trains: at least this long between one train standing and the next leaving

--- a journey from station a to station b at T0: its legs (one per line ridden; changes at stations two lines share),
--- the earliest arrival over every way with at most four legs. { legs = {...}, Ta, seconds, changes } or nil, why
function CC.journey(a, b, T0)
    if not CC.stations[a] or not CC.stations[b] then return nil, "unknown station" end
    if a == b then return nil, "the same station" end
    local best
    local function try(legs, at, T, used, depth)
        if at == b then
            local Ta = legs[#legs].Ta
            if not best or Ta < best.Ta - 1e-6 or (math.abs(Ta - best.Ta) < 1e-6 and #legs < #best.legs) then
                local copy = {}
                for i, g in ipairs(legs) do copy[i] = g end
                best = { legs = copy, Ta = Ta, seconds = Ta - T0, changes = #copy - 1 }
            end
            return
        end
        if depth >= 4 then return end
        for _, lid in ipairs(CC.stations[at].lines) do
            if not used[lid] then
                used[lid] = true
                local ln = CC.lines[lid]
                local seen = {}
                for _, stp in ipairs(ln.stops) do
                    local c = stp.st
                    if c ~= at and not seen[c] then
                        seen[c] = true
                        local g = CC.leg(lid, at, c, T, true)
                        if g and (c == b or #CC.stations[c].lines > 1) then
                            legs[#legs + 1] = g
                            try(legs, c, g.Ta + CC.CHANGE_S, used, depth + 1)
                            legs[#legs] = nil
                        end
                    end
                end
                used[lid] = nil
            end
        end
    end
    try({}, a, T0, {}, 0)
    if not best then return nil, "no way from " .. CC.stations[a].name .. " to " .. CC.stations[b].name end
    return best
end

--- the deck under a unit's middle (one of CC.unitsAt's), square to the car: what its riders' views are measured from
function CC.deckOf(q)
    local h, a = math.rad(q.hdg), math.rad(q.pitch or 0.0)
    local d = CC.FLOOR_DROP
    return q.mx + d * math.sin(a) * math.cos(h), q.my + d * math.sin(a) * math.sin(h), q.mz - d * math.cos(a)
end

--- the rider's car during a leg at T: { x, y, z (the car's middle, on the rails), hdg (the way its nose faces), pitch,
--- px, py, pz, yaw (its props' pivot and yaw), u, s (the train's middle), at (the car's), par, state, floorZ (the deck the
--- body stands on; deckX, deckY, deckZ: CC.deckOf's), line, back (the car runs tail first) }
function CC.rideAt(g, u, T)
    local Tc = math.max(g.Tb, math.min(g.Ta, T))
    local tr = CC.trainAt(g.line, Tc)
    local us = CC.unitsAt(g.line, tr.s, tr.par)
    local q = us[(u or 0) + 1]
    local dx, dy, dz = CC.deckOf(q)
    return { x = q.mx, y = q.my, z = q.mz, hdg = q.hdg, pitch = q.pitch, px = q.x, py = q.y, pz = q.z, yaw = q.yaw, u = q.u,
             s = tr.s, at = q.s, par = tr.par, state = tr.state, speed = tr.speed, floorZ = q.mz - CC.FLOOR_DROP, line = g.line,
             deckX = dx, deckY = dy, deckZ = dz, back = q.sgn < 0, station = tr.station, left = tr.left }
end

--- the station a player at x, y, z is in: its hall (the game's station area and its arrival marker, within r and dz) or
--- on one of its platforms (within the train's length of the spot). sid, how far, where ("hall"/"platform")
CC.HALL_R, CC.HALL_DZ = 32.0, 12.0
CC.PLAT_R, CC.PLAT_DZ = 45.0, 8.0
function CC.stationAt(x, y, z)
    local best, bd, where = nil, math.huge, nil
    for sid, st in pairs(CC.stations) do
        for _, p in ipairs({ st.area, st.arrival }) do
            local d = math.sqrt((x - p[1]) ^ 2 + (y - p[2]) ^ 2)
            if d <= CC.HALL_R and math.abs(z - p[3]) <= CC.HALL_DZ and d < bd then best, bd, where = sid, d, "hall" end
        end
        for _, p in pairs(st.platforms) do
            local d = math.sqrt((x - p[1]) ^ 2 + (y - p[2]) ^ 2)
            if d <= CC.PLAT_R and math.abs(z - p[3]) <= CC.PLAT_DZ and d < bd then best, bd, where = sid, d, "platform" end
        end
    end
    return best, bd, where
end

--- seats. 1.1.4: the car's own benches (1.1.0-1.1.3 put 14 a side a metre apart from 8 m behind the car's middle and
--- 1.2 m from the aisle: in the door bays and in front of the cushions -- "not sitting in an actual seat", 2026-12-09).
--- The game's NCART interior (ue_metro_train_01.ent, its metro_train_body.mesh) has four benches a side between its three
--- door bays, their cushions 1.38..1.98 m from the aisle's middle and 0.46 m over the floor; the game's own metro ride
--- seats V and its passengers with their root on the floor 1.44..1.54 m from the aisle's middle, turned to it
--- (ue_metro_01_train_ride.scene's chair workspots). The benches along the car in its frame (y to its nose, from its
--- middle: the interior's own y + 0.92, where client/trains.lua draws it), the same on both sides:
CC.BENCHES = { { -8.62, -6.14 }, { -4.22, -1.50 }, { 0.42, 3.14 }, { 5.06, 7.60 } }
local SCFG = Ncart and Ncart.config and type(Ncart.config.seats) == "table" and Ncart.config.seats or {}
local PER_BENCH = math.floor(tonumber(SCFG.perBench) or 3)
if PER_BENCH < 2 or PER_BENCH > 4 then PER_BENCH = 3 end
--- x, yaw: the seat view's eyes (over the seated rider's hips) and their turn to the aisle
CC.SEATS = { perBench = PER_BENCH, perSide = #CC.BENCHES * PER_BENCH, x = 1.52, yaw = 70.0 }
--- seat j of a side (0.. from the car's back): its place along the car, evenly along its bench
function CC.seatY(j)
    local per = CC.SEATS.perBench
    j = math.max(0, math.min(CC.SEATS.perSide - 1, math.floor(tonumber(j) or 0)))
    local b = CC.BENCHES[j // per + 1]
    return b[1] + (b[2] - b[1]) * ((j % per) + 0.5) / per
end
--- the order a car's seats are given: each bench's middle seat first, the middle benches first, the two sides in turn,
--- then the seats beside them -- riders spread through the car as people do, not packed at its back
local SEAT_ORDER = {}
do
    local per, ks = CC.SEATS.perBench, {}
    for k = 0, per - 1 do ks[#ks + 1] = k end
    table.sort(ks, function(a, b)
        local da, db = math.abs(a - (per - 1) / 2), math.abs(b - (per - 1) / 2)
        if da ~= db then return da < db end
        return a < b
    end)
    for _, k in ipairs(ks) do
        for _, bi in ipairs({ 2, 3, 1, 4 }) do
            for _, side in ipairs({ 1, -1 }) do SEAT_ORDER[#SEAT_ORDER + 1] = { side, (bi - 1) * per + k } end
        end
    end
end
--- slot (1.. in a car) -> side (1 right, -1 left), j
function CC.seatSlot(slot)
    local o = SEAT_ORDER[math.max(1, math.min(#SEAT_ORDER, math.floor(tonumber(slot) or 1)))]
    return o[1], o[2]
end
CC.SEATS_CAR = 2 * CC.SEATS.perSide
CC.SEATS_TRAIN = CC.UNITS * CC.SEATS_CAR

--- 1.1.5: where a rider who has stood up may walk, in the car's frame -- the floor of the same interior model with what
--- stands on it 0.25..1.8 m up (the benches, their end panels 1.2 m out, the doors 2.0 m out, the car's end walls), less
--- a body's 0.3 m: the aisle the length of the car, and the three door bays to the doors. Benches, walls, doors and the
--- car's ends are hard edges: a rider slides along them, never through.
CC.WALK = { aisle = { x = 0.9, y0 = -8.51, y1 = 7.41 }, bayX = 1.7,
            bays = { { -5.80, -4.52 }, { -1.16, 0.12 }, { 3.48, 4.76 } } }
--- the nearest point a walking rider may stand on: x, y, and whether it was moved there
function CC.walkClamp(x, y)
    local best, bx, by = math.huge, x, y
    local function try(x0, x1, y0, y1)
        local cx, cy = math.max(x0, math.min(x1, x)), math.max(y0, math.min(y1, y))
        local d = (cx - x) ^ 2 + (cy - y) ^ 2
        if d < best then best, bx, by = d, cx, cy end
    end
    local A = CC.WALK.aisle
    try(-A.x, A.x, A.y0, A.y1)
    for _, b in ipairs(CC.WALK.bays) do try(-CC.WALK.bayX, CC.WALK.bayX, b[1], b[2]) end
    return bx, by, best > 1e-10
end

--- the riders in their seats, on every game (Open77's framed placements: `Open77.frames` in the games, `playAt` with a
--- frame on the server). Each game publishes one frame a car of every train it draws, from the same clock as the train's
--- props: the floor under the car's middle, turned and pitched with the car (x to its right, y to its nose, z up). The
--- server seats each rider at their seat's pose inside their car's frame, and every game keeps the body there itself --
--- the seat never trails the car, however the network jitters.
CC.CAR_FLOOR = 0.10                              -- the car's floor over its props' pivot
CC.SEAT_POSE = { x = 1.47, z = 0.02, yaw = 90.0 }  -- a seat in its car's frame: the rider's root this far from the aisle's
                                                   -- middle, this far over the floor, turned this far to the aisle
                                                   -- (config.seats overrides; ncart_seat tunes it live)
function CC.frameName(lid, u) return tostring(lid) .. ":" .. tostring(u) end
--- the frame of the car at q (one of CC.unitsAt's): its props' pose carried to the floor under the car's middle
function CC.carFrame(q)
    local yaw, pitch = math.rad(q.yaw), math.rad(q.pitch or 0.0)
    local cy, sy, cp, sp = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch)
    local a, h = -CC.PIVOT_OFF, CC.CAR_FLOOR     -- the middle: this far on from the pivot towards the nose; the floor: up
    return { x = q.x - sy * cp * a + sy * sp * h, y = q.y + cy * cp * a - cy * sp * h, z = q.z + sp * a + cp * h,
             yaw = q.yaw, pitch = q.pitch or 0.0 }
end
--- a seat's pose in its car's frame: { x, y, z, yaw }. seat: { side (1 right, -1 left), j (0.. from the back) }; pose: a
--- tuned CC.SEAT_POSE
function CC.seatPose(seat, pose)
    pose = pose or CC.SEAT_POSE
    local side = ((seat and seat.side) or 1) >= 0 and 1 or -1
    return { x = side * pose.x, y = CC.seatY((seat and seat.j) or 0), z = pose.z, yaw = side * pose.yaw }
end

function CC.rgb(lid)
    local ln = CC.lines[lid]
    local h = ln and ln.color or "#E8B04A"
    return tonumber(h:sub(2, 3), 16) / 255, tonumber(h:sub(4, 5), 16) / 255, tonumber(h:sub(6, 7), 16) / 255
end
