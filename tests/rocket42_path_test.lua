-- crystal_palace shared: the rocket's way (r42: shared/rocket.lua). Run by run_tests.py after harness.lua and shared/station.lua.
-- What a rider would feel or see wrong is measured: jumps, jerks, turns too fast, a cabin that is not the docked one at the dock,
-- a ship that is not on its mount, a jump that is not veiled, open shades by the docked ship.
local T = {}
function T.run()
local RK, L = CrystalPalace.rocket, CrystalPalace.layout.rocket
local results = {}
local function check(name, cond, detail)
    if type(detail) == "table" then
        local parts = {}
        for k, v in pairs(detail) do parts[#parts + 1] = tostring(k) .. "=" .. tostring(v) end
        table.sort(parts)
        detail = table.concat(parts, ", ")
    end
    results[#results + 1] = { name = name, ok = cond and true or false, detail = detail }
end
local rad, sin, cos, abs, sqrt = math.rad, math.sin, math.cos, math.abs, math.sqrt
local function near(a, b, e) return abs(a - b) <= (e or 1e-6) end
--- the test's own turn: the axes (columns) of Qz(yaw) Qx(pitch) Qy(roll)
local function mul(A, B) local C = {} for i = 1, 3 do C[i] = {} for j = 1, 3 do C[i][j] = A[i][1] * B[1][j] + A[i][2] * B[2][j] + A[i][3] * B[3][j] end end return C end
local function rot(yaw, pitch, roll)
    local a, b, c = rad(yaw), rad(pitch), rad(roll)
    return mul(mul({ { cos(a), -sin(a), 0 }, { sin(a), cos(a), 0 }, { 0, 0, 1 } }, { { 1, 0, 0 }, { 0, cos(b), -sin(b) }, { 0, sin(b), cos(b) } }),
        { { cos(c), 0, sin(c) }, { 0, 1, 0 }, { -sin(c), 0, cos(c) } })
end
local function angleOf(A, B)                                   -- the angle between two turns (degrees)
    local tr = 0
    for i = 1, 3 do for j = 1, 3 do tr = tr + A[i][j] * B[i][j] end end
    return math.deg(math.acos(math.max(-1, math.min(1, (tr - 1) / 2))))
end

-- 1. its own arithmetic against the test's
local worst = 0
for _, q in ipairs({ { 12, 33, -57 }, { -140, -71, 160 }, { 90, 0, 0 }, { -30, 89.9, 3 }, { 200, 5, 90 }, { 45, -89, 170 } }) do
    local M = rot(q[1], q[2], q[3])
    local r1, r2, r3, f1, f2, f3, u1, u2, u3 = RK.axes(q[1], q[2], q[3])
    for i, v in ipairs({ r1 - M[1][1], r2 - M[2][1], r3 - M[3][1], f1 - M[1][2], f2 - M[2][2], f3 - M[3][2], u1 - M[1][3], u2 - M[2][3], u3 - M[3][3] }) do worst = math.max(worst, abs(v)) end
    local y, p, r = RK.angles(r1, r2, r3, f1, f2, f3, u1, u2, u3)
    local B = rot(y, p, r)
    for i = 1, 3 do for j = 1, 3 do worst = math.max(worst, abs(B[i][j] - M[i][j])) end end
    local x, y2, z, w = RK.quat(r1, r2, r3, f1, f2, f3, u1, u2, u3)
    local Q = { { 1 - 2 * (y2 * y2 + z * z), 2 * (x * y2 - z * w), 2 * (x * z + y2 * w) }, { 2 * (x * y2 + z * w), 1 - 2 * (x * x + z * z), 2 * (y2 * z - x * w) },
                { 2 * (x * z - y2 * w), 2 * (y2 * z + x * w), 1 - 2 * (x * x + y2 * y2) } }
    for i = 1, 3 do for j = 1, 3 do worst = math.max(worst, abs(Q[i][j] - M[i][j])) end end
end
check("r42 rocket way: axes, angles and quaternions agree with the engine's Qz(yaw) Qx(pitch) Qy(roll)", worst < 1e-6, { worst = worst })

-- 2. docked, it is the docked cabin; on the mount, the ship stands in it
local d1, d2 = RK.at("up", RK.T1.up + 5), RK.at("down", -6)
local C = L.cabin
local function atDock(p) return near(p.x, C.x, 1e-6) and near(p.y, C.y, 1e-6) and near(p.z, C.z, 1e-6) and near(p.yaw, C.yaw, 1e-6) and near(p.pitch, 0, 1e-6) and near(p.roll, 0, 1e-6) end
check("r42 rocket way: docked, the cabin that flew IS the docked one (to the millimetre), coming and going", atDock(d1) and atDock(d2), d1)
local fx, fy, fz, sy, sp, sr = RK.ship(d1)
check("r42 rocket way: ... and the ship round it lies as the docked ship does (its foot, its nose to -x)", near(fx, C.x + L.along, 1e-6) and near(fy, C.y, 1e-6)
    and near(fz, C.z + L.below, 1e-6) and near(sp, 0, 1e-6) and near(abs(RK.wrap180(sy)), 0, 1e-6) and near(sr, -90, 1e-6), { fx, fy, fz, sy, sp, sr })
for _, q in ipairs({ { "up", -10 }, { "down", RK.T1.down + 3 } }) do
    local p = RK.at(q[1], q[2])
    local x, y, z, yaw, pitch, roll = RK.ship(p)
    local M = rot(yaw, pitch, roll)
    check(("r42 rocket way: on the mount (%s) the ship stands upright in it, its cabin %d m up, its right windows to the city (east by south)"):format(q[1], L.along),
        near(x, RK.PAD.x, 1e-6) and near(y, RK.PAD.y, 1e-6) and near(z, RK.PAD.z, 1e-6) and near(M[3][3], 1, 1e-9) and near(p.z - z, L.along, 1e-6)
        and select(1, RK.axes(p.yaw, p.pitch, p.roll)) > 0.8 and p.state == "pad" and p.v == 0, { x, y, z, yaw, pitch, roll })
end

-- 3. no jumps, no jerks, no whirl: every 1/50 s of both ways
for _, dir in ipairs({ "up", "down" }) do
    local J, T1, dt = RK.JUMP[dir], RK.T1[dir], 0.02
    local vMax, aMax, wMax, vOff, low, jumps, aAt, wAt = 0, 0, 0, 0, 1e9, 0, nil, nil
    local berths, berthBad = 0, 0                            -- r45: into the dock (up) or out of it (down) behind the shut shades
    local p0, v0, M0
    local t = -4.0
    while t < T1 + 4 do
        local p = RK.at(dir, t)
        local M = rot(p.yaw, p.pitch, p.roll)
        if p0 and p0.place == p.place and p0.berthed ~= p.berthed then
            berths = berths + 1
            local q = p.berthed and p or p0
            if p0.shades > 1e-9 or p.shades > 1e-9 or p0.hatch > 0 or p.hatch > 0 or not atDock(q) or angleOf(M, M0) > 1e-4 then berthBad = berthBad + 1 end
            v0 = nil
        elseif p0 and p0.place == p.place then
            local v = { (p.x - p0.x) / dt, (p.y - p0.y) / dt, (p.z - p0.z) / dt }
            local s = sqrt(v[1] ^ 2 + v[2] ^ 2 + v[3] ^ 2)
            vMax = math.max(vMax, s)
            if not p.berthed then vOff = math.max(vOff, abs(s - (p.v + p0.v) / 2) / math.max(5, s)) end
            if v0 then
                local a = sqrt((v[1] - v0[1]) ^ 2 + (v[2] - v0[2]) ^ 2 + (v[3] - v0[3]) ^ 2) / dt
                if a > aMax then aMax, aAt = a, t end
            end
            local w = angleOf(M, M0) / dt
            if w > wMax then wMax, wAt = w, t end
            v0 = v
        else
            if p0 then jumps = jumps + 1 end
            v0 = nil
        end
        if p.place == "city" then low = math.min(low, (select(3, RK.ship(p)))) end
        p0, M0 = p, M
        t = t + dt
    end
    check(("r42 rocket way %s: one jump only (at %.0f s: over the city <-> orbit); at most %.0f m/s, %.1f m/s2, turning %.1f degrees a second; the pace it says is "
        .. "its own; never under the mount"):format(dir, J, vMax, aMax, wMax), jumps == 1 and vMax <= 232 and aMax <= 20 and wMax <= 19 and vOff < 0.02
        and low >= RK.PAD.z - 1e-6, { v = vMax, a = aMax, aAt = aAt, w = wMax, wAt = wAt, off = vOff, low = low, jumps = jumps })
    check(("r45 rocket way %s: once %s the dock while nothing outside can be seen: the shades and the hatch shut, turned alike"):format(dir, dir == "up" and "into" or "out of"),
        berths == 1 and berthBad == 0, { berths, berthBad })
end
-- r45 (issue #4): the flying ship and the one that lies in the dock: the same one, or well clear of each other -- its whole length
-- (176 m, the widest 22 m from its middle)
local function segDist(a, b, c, d)                            -- the least distance of two lines' pieces, looked at every 2 m
    local m = 1e9
    for i = 0, 88 do
        local u = i / 88
        local px, py, pz = a[1] + (b[1] - a[1]) * u, a[2] + (b[2] - a[2]) * u, a[3] + (b[3] - a[3]) * u
        local dx, dy, dz = d[1] - c[1], d[2] - c[2], d[3] - c[3]
        local t = math.max(0, math.min(1, ((px - c[1]) * dx + (py - c[2]) * dy + (pz - c[3]) * dz) / (dx * dx + dy * dy + dz * dz)))
        m = math.min(m, sqrt((px - c[1] - dx * t) ^ 2 + (py - c[2] - dy * t) ^ 2 + (pz - c[3] - dz * t) ^ 2))
    end
    return m
end
local function hull(p)
    local x, y, z = RK.ship(p)
    local _, _, _, ax, ay, az = RK.axes(p.yaw, p.pitch, p.roll)
    return { x + ax * 11, y + ay * 11, z + az * 11 }, { x + ax * 176.4, y + ay * 176.4, z + az * 176.4 }
end
local D0, D1 = hull(RK.at("up", RK.T1.up + 5))
local clearAt, clearM = nil, 1e9
for _, dir in ipairs({ "up", "down" }) do
    for t = -20, RK.T1[dir] + 5, 0.05 do
        local p = RK.at(dir, t)
        if p.place == "space" and not p.berthed then
            local a, b = hull(p)
            local m = segDist(a, b, D0, D1)
            if m < clearM then clearM, clearAt = m, dir .. " " .. string.format("%.1f", t) end
        elseif p.place == "space" and not atDock(p) then clearM, clearAt = -1, "berthed, not at the dock: " .. dir .. " " .. t end
    end
end
check(("r45 rocket way: the flying ship never goes through the one in the dock: %.0f m clear of it, end to end"):format(clearM), clearM > 12.0, { clearM, clearAt })
local lampsBad = 0
for _, dir in ipairs({ "up", "down" }) do
    for t = -30, RK.T1[dir] + 5, 0.1 do
        local p = RK.at(dir, t)
        if p.lamps == false and not p.berthed then lampsBad = lampsBad + 1 end               -- never dark where no other cabin is
        if p.state == "docked" and p.lamps ~= false then lampsBad = lampsBad + 1 end
    end
end
check("r45 rocket way: the flying cabin's own lamps are off only in the dock, where the docked cabin's are on", lampsBad == 0, { lampsBad })

-- 4. the jump is veiled: the picture whole white, black or glowing over it, long enough for the game to bring the place in
local function opacity(dir, t)
    local o = { white = 0, black = 0, glow = 0 }
    local from = { white = 0, black = 0, glow = 0 }
    for _, v in ipairs(RK.VEILS[dir]) do
        if t >= v.at then
            local x = math.min(1, (t - v.at) / (v.ms / 1000))
            o[v.layer] = from[v.layer] + (v.to - from[v.layer]) * x
            if x >= 1 then from[v.layer] = v.to end
        end
    end
    return math.max(o.white, o.black), o
end
for _, dir in ipairs({ "up", "down" }) do
    local J = RK.JUMP[dir]
    local ok, min0 = true, 1
    local t = J - 0.3
    while t <= J + 2.0 do local a = opacity(dir, t) if a < 0.999 then ok = false min0 = math.min(min0, a) end t = t + 0.02 end
    local b, o = opacity(dir, J + 5)
    check(("r42 rocket way %s: the picture is veiled whole from 0.3 s before the jump to 2 s after it, and clear 5 s after"):format(dir),
        ok and b == 0 and o.glow == 0 and opacity(dir, J - 6) == 0, { least = min0, after = b })
end

-- 5. by the dock: shades shut wherever the docked ship could be seen through a window, and no view from outside
local bad, openFar, hatch = 0, 0, 0
for _, dir in ipairs({ "up", "down" }) do
    for t = -20, RK.T1[dir] + 20, 0.05 do
        local p = RK.at(dir, t)
        if p.place == "space" and (p.togo or 0) < RK.CLEAR_M and p.shades > 0.001 then bad = bad + 1 end
        if p.place == "space" and (p.togo or 0) < RK.CLEAR_M and not RK.nearDock(p) then bad = bad + 1 end
        if p.place == "city" and p.shades < 1 then openFar = openFar + 1 end
        if p.hatch > 0 and not (p.place == "space" and (p.togo or 0) < 0.001) then hatch = hatch + 1 end
    end
end
check("r42 rocket way: near the docked ship (200 m) the shades are shut and the view stays inside; over the city they are open", bad == 0 and openFar == 0, { bad, openFar })
check("r42 rocket way: the hatch is open at the dock only, and is open there", hatch == 0 and RK.at("up", RK.T1.up + 4).hatch == 1 and RK.at("down", -9).hatch == 1
    and RK.at("down", -5).hatch == 0, { hatch })

-- 6. the seats: 44, the palace's windows first; each in the cabin
local seen, n = {}, 0
for _, name in ipairs(RK.SEAT_ORDER) do
    local r, c, x, y = RK.seat(name)
    if r and not seen[name] and abs(x) < L.wall and abs(y) < L.half then n = n + 1 seen[name] = true end
end
check("r42 rocket way: 44 seats, each once, the windows to the palace and the city first", n == 44 and #RK.SEAT_ORDER == 44 and RK.SEAT_ORDER[1] == "5A" and RK.SEAT_ORDER[12]:sub(-1) == "D"
    and RK.seat("12A") == nil and RK.seat("nonsense") == nil, { n = n })

-- 7. outside: the camera far enough off to hold the ship, looking at it, over the ground
local lo, hi, off, under = 1e9, 0, 0, 1e9
for _, dir in ipairs({ "up", "down" }) do
    for t = -20, RK.T1[dir] + 10, 0.25 do
        local p = RK.at(dir, t)
        if not RK.nearDock(p) then
            local x, y, z, yaw, up = RK.chase(p)
            local sx, sy2, sz = RK.ship(p)
            local _, _, _, a, b, c = RK.axes(p.yaw, p.pitch, p.roll)
            local mx, my, mz = sx + 88 * a, sy2 + 88 * b, sz + 88 * c
            local dd = sqrt((x - mx) ^ 2 + (y - my) ^ 2 + (z - mz) ^ 2)
            lo, hi = math.min(lo, dd), math.max(hi, dd)
            local M = rot(yaw, up, 0)
            off = math.max(off, math.deg(math.acos(math.min(1, ((mx - x) * M[1][2] + (my - y) * M[2][2] + (mz - z) * M[3][2]) / dd))))
            if p.place == "city" then under = math.min(under, z) end
        end
    end
end
check("r42 rocket way: the view from outside: 180 to 205 m off, straight at the ship's middle, over the ground by the mount", lo > 180 and hi < 205 and off < 0.01 and under > 60,
    { lo = lo, hi = hi, off = off, under = under })

-- 8. the words come in order and in time
for _, dir in ipairs({ "up", "down" }) do
    local prev, ok = -1e9, true
    for _, m in ipairs(RK.MARKS[dir]) do if m.at <= prev or m.at > RK.T1[dir] or #m.text == 0 then ok = false end prev = m.at end
    local last = RK.mark(dir, RK.T1[dir] + 1)
    check(("r42 rocket way %s: the ride's words in order, the last at the arrival"):format(dir), ok and last and last.at == RK.T1[dir])
end
check("r42 rocket way: a flight's name fits Open77's frames", #RK.frameName("up-12") <= 64 and RK.frameName("up-12 x"):find("^[%w_%.:%-]+$") ~= nil)
return results
end
return T
