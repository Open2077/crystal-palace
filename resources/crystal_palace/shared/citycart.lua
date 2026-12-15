-- Crystal Palace (shared): NCART in Night City -- the timetable (r33).
--
-- The game's own NCART made one system every player shares: six lines on the city's own rails (shared/citycart_data.lua,
-- generated from the game's NCART by generator/city33_ncart.py), each run by ONE train on one clock -- the server's (T =
-- seconds since the data's epoch on the server's wall clock: the server's Open77.time.unix, each game's
-- CrystalPalace.clock). Every game and the server reckon the same train in the same place from it, so a train a player
-- sees is the train the server lets them ride, and every player sees it in the same place.
--   * a line is a route round its tracks: the City Loop round and round; a shuttle out to its far end and back, turned
--     round at its ends (and where its rails do: Rancho Coronado), its far end's dwell taking up the rest of its period.
--     The Watson and Santo Domingo lines share the City Loop's period, offset from it so that no two trains are ever on
--     the same rails at once (the generator checks it, and the tests);
--   * between two stops a train speeds up at `accel` to `speed`, cruises, and slows down to stand at the stop: running
--     through, its middle on the stop's spot (the game's own, where its NCART train stands); turned round, its whole
--     length on the side it came from (it leaves the way it came, its last car first);
--   * a train is two units back to back (a cab at each end): it runs either way without turning; `par` (the turns so
--     far) says which unit leads.
-- CC.trainAt(line, T), CC.unitsAt(line, s, par) (the props), CC.standingAt(station, T), CC.journey(from, to, T) (the
-- legs of a ride, changes included), CC.rideAt(leg, unit, T) (the rider's car).
-- Pure Lua: no native is called here. Both sides load it after shared/citycart_data.lua.
CrystalPalace = CrystalPalace or {}
local CC = { VERSION = "0.31.0", ok = false, lines = {}, order = {}, stations = {}, stationOrder = {} }
CrystalPalace.city = CC
local D = CrystalPalace.cityData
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

-- the trains' make-up: the palace's NCART units (shared/station.lua's layout.ncart.train), two back to back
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

--- the distance covered tau seconds into a run of d metres (speeding up at a to v, cruising, slowing at a to a stop)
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
CC.sStep, CC.sRamp, CC.RAMP_K = sStep, sRamp, RAMP_K
-- r41 ("i want the ncart train to be smoothed more"): the ramps are S-shaped (speed v * S(x), S = 6x^5 - 15x^4 + 10x^3: no
-- acceleration and no jerk at either end) over the same seconds and the same metres as the straight ramps they replace
-- -- the timetable is untouched; the train no longer jolts as it pulls away and as it stops (shared/ncart.lua says more)
local function runDist(d, a, v, tau)
    if tau <= 0 then return 0.0 end
    local ta = v / a
    local da = 0.5 * a * ta * ta
    if 2.0 * da >= d then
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
CC.runDist = runDist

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
        -- the route's path: its tracks in turn (a reversed one backwards), each join once; closed (its end its start)
        local P, cum = {}, { 0.0 }
        local function add(x, y, z)
            local n = #P // 3
            if n > 0 then
                local px, py, pz = P[3 * n - 2], P[3 * n - 1], P[3 * n]
                local d = math.sqrt((x - px) ^ 2 + (y - py) ^ 2 + (z - pz) ^ 2)
                if d < 1e-4 then return end
                cum[#cum + 1] = cum[#cum] + d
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
                     phase = def.phase or 0.0, P = P, n = #P // 3, cum = cum, L = cum[#cum], stops = {}, events = {},
                     windows = {}, def = def }
        for i, sp in ipairs(def.stops) do
            ln.stops[i] = { index = i, st = sp.st, plat = sp.plat, s = sp.s, fold = sp.fold == true,
                            name = CC.stations[sp.st] and CC.stations[sp.st].name }
        end
        for i, e in ipairs(def.events) do
            if e[1] == "dwell" then
                ln.events[i] = { kind = "dwell", stop = e[2], t0 = e[3], t1 = e[4], s = e[5], par = e[6] }
                local w = ln.windows[e[2]]                     -- a stop's dwell: from its first half's start to its last's end
                if not w then ln.windows[e[2]] = { t0 = e[3], t1 = e[4], ev = i } else w.t1 = e[4] end
            else
                ln.events[i] = { kind = "run", from = e[2], t0 = e[3], t1 = e[4], s0 = e[5], d = e[6], par = e[7], to = e[8] }
            end
        end
        CC.lines[def.id] = ln
        CC.order[#CC.order + 1] = def.id
    end
    return #CC.order > 0
end
CC.ok = prepare()

-- ------------------------------------------------------------------ the paths
--- the point s metres along a line's route (round and round): x, y, z
function CC.pathAt(lid, s)
    local ln = CC.lines[lid]
    local P, cum = ln.P, ln.cum
    s = s % ln.L
    local lo, hi = 1, #cum
    while lo < hi do                                         -- the stretch holding s (binary search on cum)
        local mid = (lo + hi + 1) // 2
        if cum[mid] <= s then lo = mid else hi = mid - 1 end
    end
    if lo >= #cum then lo = #cum - 1 end
    local a, b = lo, lo + 1
    local seg = cum[b] - cum[a]
    local t = seg > 0 and (s - cum[a]) / seg or 0.0
    local ax, ay, az = P[3 * a - 2], P[3 * a - 1], P[3 * a]
    local bx, by, bz = P[3 * b - 2], P[3 * b - 1], P[3 * b]
    return ax + (bx - ax) * t, ay + (by - ay) * t, az + (bz - az) * t
end

--- the route's frame at s: x, y, z, its heading towards +s (degrees, atan2 of +x), its pitch (degrees, up towards +s)
function CC.frameAt(lid, s, half)
    half = half or 6.5
    local ax, ay, az = CC.pathAt(lid, s - half)
    local bx, by, bz = CC.pathAt(lid, s + half)
    local x, y, z = CC.pathAt(lid, s)
    local dx, dy, dz = bx - ax, by - ay, bz - az
    local h = math.sqrt(dx * dx + dy * dy)
    if h < 1e-6 then return x, y, z, 0.0, 0.0 end
    return x, y, z, atan2d(dy, dx), atan2d(dz, h)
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
    local u = tau - e.t0
    local dd = runDist(e.d, CC.accel, CC.speed, u)
    local eps = 0.25
    local sp = (runDist(e.d, CC.accel, CC.speed, u + eps) - dd) / eps
    return { s = (e.s0 + dd) % ln.L, par = e.par, state = "run", stop = e.to, station = ln.stops[e.to].st,
             left = e.t1 - tau, doors = false, speed = sp, ev = lo }
end

--- the train's two units: u 0 leads (nose to +s) while par is even, u 1 behind it nose to -s; turned round (par odd),
--- the other way. For each: its props' pivot x, y, z, yaw (the model's nose along its local +y; the game's yaw: 0 = +Y,
--- counter-clockwise), pitch (nose up), hdg (the way its nose faces, atan2 of +x), mx, my, mz (its middle on the rails)
function CC.unitsAt(lid, s, par)
    local out = {}
    local lead = ((par or 0) % 2 == 0) and 1 or -1
    for u = 0, CC.UNITS - 1 do
        local sgn = (u == 0) and lead or -lead
        local sm = s + sgn * CC.HALF                          -- the unit's middle
        local sp = sm + sgn * CC.PIVOT_OFF                    -- its props' pivot (along the way its nose faces)
        local x, y, z, hdg, pitch = CC.frameAt(lid, sp)
        local mx, my, mz = CC.pathAt(lid, sm)
        if sgn > 0 then
            out[u + 1] = { u = u, x = x, y = y, z = z, yaw = (hdg - 90.0) % 360.0, pitch = pitch, hdg = hdg, s = sp,
                           mx = mx, my = my, mz = mz, sgn = sgn }
        else
            out[u + 1] = { u = u, x = x, y = y, z = z, yaw = (hdg + 90.0) % 360.0, pitch = -pitch, hdg = (hdg + 180.0) % 360.0,
                           s = sp, mx = mx, my = my, mz = mz, sgn = sgn }
        end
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

--- the rider's car during a leg at T: { x, y, z (the car's middle, on the rails), hdg (the way its nose faces), pitch,
--- px, py, pz, yaw (its props' pivot and yaw), u, s, par, state, floorZ (the deck the body stands on), line, back (the
--- car runs tail first) }
function CC.rideAt(g, u, T)
    local Tc = math.max(g.Tb, math.min(g.Ta, T))
    local tr = CC.trainAt(g.line, Tc)
    local us = CC.unitsAt(g.line, tr.s, tr.par)
    local q = us[(u or 0) + 1]
    return { x = q.mx, y = q.my, z = q.mz, hdg = q.hdg, pitch = q.pitch, px = q.x, py = q.y, pz = q.z, yaw = q.yaw, u = q.u,
             s = tr.s, par = tr.par, state = tr.state, speed = tr.speed, floorZ = q.mz - CC.FLOOR_DROP, line = g.line,
             back = q.sgn < 0, station = tr.station, left = tr.left }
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

--- seats: two cars a train, 14 a side each (the palace's NCART cars: config ncart.seats)
CC.SEATS = { perSide = 14, x = 1.25, y0 = -8.0, dy = 1.0, yaw = 70.0 }
function CC.seatSlot(slot)
    local per = CC.SEATS.perSide
    if slot <= per then return 1, slot - 1 end
    return -1, slot - per - 1
end
CC.SEATS_CAR = 2 * CC.SEATS.perSide
CC.SEATS_TRAIN = CC.UNITS * CC.SEATS_CAR

function CC.rgb(lid)
    local ln = CC.lines[lid]
    local h = ln and ln.color or "#E8B04A"
    return tonumber(h:sub(2, 3), 16) / 255, tonumber(h:sub(4, 5), 16) / 255, tonumber(h:sub(6, 7), 16) / 255
end
