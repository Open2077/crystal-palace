-- Crystal Palace (shared): the rocket between NCX Spaceport and the Sky Port (r42): its way, on both sides alike.
--
-- The owner (2026-12-28): "also make the rocket ride acutual rocket ride please add that aswell". The rider sits by a window
-- of the Orbital Air shuttle's cabin and rides it: up from NCX's launch mount, Night City falling away, through the clouds
-- into orbit, round to the Crystal Palace and in to its dock at the Sky Port; and down again: out from the dock, a turn
-- before the palace, the burn, the fall back over the city, tail first onto the mount.
--
-- This file is pure reckoning: where the ship is, how it is turned and what its cabin does (shades, hatch, fire, shaking) at
-- a time t -- seconds from the lift-off (up) or the undocking (down), negative during the countdown. The server and every
-- game reckon alike from one departure time on the palace's clock, so what one rider's game shows is where the server
-- looks for the rider's body, and where the other games show the ship.
--
-- The ship is the game's Orbital Air rocket (176 m). Its cabin's own frame: the origin on the floor under its middle, x to
-- the right, y to the nose, z up. Angles as Open77 takes them (degrees): Qz(yaw) Qx(pitch) Qy(roll), yaw 0 facing +y,
-- pitch the nose up, roll the right side down. On the mount the ship stands on its tail (pitch 90): its riders lie on their
-- backs. Docked it lies in its dock (pitch 0), and its cabin is the docked cabin of the world: the two coincide.
--   up:    0 lift-off .. 32 s into the clouds (JUMP: from over the city to orbit) .. 83 s docked
--   down:  0 undocked .. 39 s the entry (JUMP: from orbit to over the city) .. 70 s down on the mount
-- r45: the city sees more of it than its riders do over the city (RK.seen): on up through the clouds until it is a spark eleven
-- kilometres high, and down from there.
local L = CrystalPalace.layout and CrystalPalace.layout.rocket
local RK = { VERSION = "1.2.0", ok = type(L) == "table" and type(L.cabin) == "table" }
CrystalPalace.rocket = RK

local rad, deg, sin, cos, sqrt, abs, max, min, floor = math.rad, math.deg, math.sin, math.cos, math.sqrt, math.abs, math.max, math.min, math.floor

-- NCX Spaceport's launch mount: the ship's foot in it, the way it tips over (degrees from +x): its right windows look over
-- the city
RK.PAD = { x = -3831.6, y = 381.2, z = 40.99, heading = 60.0 }
RK.GROUND = 41.0                       -- the height the climb is counted from
RK.JUMP = { up = 32.0, down = 39.0 }
RK.CLIMB = { V = 220.0, T = 31.0, P = 1.4, PITCH0 = 7.0, PITCH1 = 33.0, PITCH = 42.0, ROLL0 = 9.0, ROLL1 = 24.0, ROLL = 22.0 }
RK.IN = { A = 0.7245, P = 2.15, TAU = 51.0, STRAIGHT = 800.0, R = 520.0, RAMP = 260.0, HIGH = 420.0, HIGH0 = 600.0, HIGH1 = 3100.0,
          ROLL = 12.0, TURN = 5.0, SHADE0 = 18.0, SHADE1 = 14.5 }
RK.OUT = { V = 45.0, T = 16.0, FLIP0 = 13.0, FLIP1 = 31.0, BURN = 27.0, ACC = 14.0, SHADE0 = 12.3, SHADE1 = 15.3 }
-- r45 (the owner's issue #4: "remove any objects/collision props in the shuttles path"): a ship lies in dock 1 of the world already,
-- and the flying cabin slid through its cabin, seat by seat, for the last six seconds -- and out through it again on the way
-- down. Now, as long as the window shades are shut, the cabin stands in the dock: from BERTH.up seconds before the docking, and
-- until BERTH.down seconds after the undocking. Nothing outside can be seen then; the strip's words, the sounds and the shaking go on
-- as if it still flew. The flying ship is never nearer to the docked one than 50 m (up), 14 m (down).
RK.BERTH = { up = 14.3, down = 12.0 }
RK.LAMPS_S = 3.5                       -- the flying cabin's own lamps go out this long after it stands in the dock
RK.LAND_FROM = 31.0                    -- the fall back takes the climb's way from this second of it, backwards
RK.SEEN_S = 62.0                       -- r45: from the ground a ship is seen this long after its lift-off, and this long before its landing
RK.ASIDE = 260.0                       -- ... ships in the sky together fly this far beside each other (m)
RK.T1 = { up = RK.JUMP.up + RK.IN.TAU, down = RK.JUMP.down + RK.LAND_FROM }

-- ------------------------------------------------------------------ small things
local function clamp01(x) return max(0.0, min(1.0, x)) end
local function ss(x) x = clamp01(x) return x * x * (3.0 - 2.0 * x) end                                  -- still at both ends
local function ease(x) x = clamp01(x) return x * x * x * (x * (x * 6.0 - 15.0) + 10.0) end              -- ... and its pace too
local function wrap180(a) return ((a + 180.0) % 360.0) - 180.0 end
RK.ss, RK.ease, RK.wrap180 = ss, ease, wrap180
local function atan2d(dy, dx)
    local a
    if dx > 0 then a = math.atan(dy / dx)
    elseif dx < 0 then a = math.atan(dy / dx) + (dy >= 0 and math.pi or -math.pi)
    elseif dy > 0 then a = math.pi / 2
    elseif dy < 0 then a = -math.pi / 2
    else a = 0 end
    return deg(a)
end
RK.atan2d = atan2d

--- the axes of a turn: right, forward, up (each x, y, z)
function RK.axes(yaw, pitch, roll)
    local a, b, c = rad(yaw), rad(pitch), rad(roll)
    local cy, sy, cp, sp, cr, sr = cos(a), sin(a), cos(b), sin(b), cos(c), sin(c)
    return cy * cr - sy * sp * sr, sy * cr + cy * sp * sr, -cp * sr,
           -sy * cp, cy * cp, sp,
           cy * sr + sy * sp * cr, sy * sr - cy * sp * cr, cp * cr
end

--- the turn whose axes are these: yaw, pitch, roll
function RK.angles(rx, ry, rz, fx, fy, fz, ux, uy, uz)
    if abs(fz) > 0.999999 then                              -- straight up or down: the roll is the yaw's
        return atan2d(ry, rx), fz > 0 and 90.0 or -90.0, 0.0
    end
    return atan2d(-fx, fy), deg(math.asin(max(-1.0, min(1.0, fz)))), atan2d(-rz, uz)
end

--- ... as a quaternion x, y, z, w
function RK.quat(rx, ry, rz, fx, fy, fz, ux, uy, uz)
    local m00, m10, m20, m01, m11, m21, m02, m12, m22 = rx, ry, rz, fx, fy, fz, ux, uy, uz
    local tr = m00 + m11 + m22
    if tr > 0 then
        local s = sqrt(tr + 1.0) * 2
        return (m21 - m12) / s, (m02 - m20) / s, (m10 - m01) / s, 0.25 * s
    elseif m00 > m11 and m00 > m22 then
        local s = sqrt(1.0 + m00 - m11 - m22) * 2
        return 0.25 * s, (m01 + m10) / s, (m02 + m20) / s, (m21 - m12) / s
    elseif m11 > m22 then
        local s = sqrt(1.0 + m11 - m00 - m22) * 2
        return (m01 + m10) / s, 0.25 * s, (m12 + m21) / s, (m02 - m20) / s
    end
    local s = sqrt(1.0 + m22 - m00 - m11) * 2
    return (m02 + m20) / s, (m12 + m21) / s, 0.25 * s, (m10 - m01) / s
end

--- a point of the cabin (its own frame) in the world, the ship at pose p
function RK.point(p, x, y, z)
    local rx, ry, rz, fx, fy, fz, ux, uy, uz = RK.axes(p.yaw, p.pitch, p.roll)
    return p.x + rx * x + fx * y + ux * z, p.y + ry * x + fy * y + uy * z, p.z + rz * x + fz * y + uz * z
end

--- a turn in the cabin (a look: yaw to the left, up) as the world's axes, the ship at pose p
function RK.look(p, yaw, up)
    local rx, ry, rz, fx, fy, fz, ux, uy, uz = RK.axes(p.yaw, p.pitch, p.roll)
    local ax, ay, az, bx, by, bz, cx, cy, cz = RK.axes(yaw, up, 0.0)
    local function w(x, y, z) return rx * x + fx * y + ux * z, ry * x + fy * y + uy * z, rz * x + fz * y + uz * z end
    local r1, r2, r3 = w(ax, ay, az)
    local f1, f2, f3 = w(bx, by, bz)
    local u1, u2, u3 = w(cx, cy, cz)
    return r1, r2, r3, f1, f2, f3, u1, u2, u3
end

if not RK.ok then return end
local ALONG, BELOW = L.along, L.below
local DOCK = L.cabin

--- the whole ship (its model: z along it from its foot, x the cabin's up, y the cabin's right) at pose p: its foot, its turn
function RK.ship(p)
    local rx, ry, rz, fx, fy, fz, ux, uy, uz = RK.axes(p.yaw, p.pitch, p.roll)
    local yaw, pitch, roll = RK.angles(ux, uy, uz, rx, ry, rz, fx, fy, fz)
    return p.x - ALONG * fx + BELOW * ux, p.y - ALONG * fy + BELOW * uy, p.z - ALONG * fz + BELOW * uz, yaw, pitch, roll
end

--- between two sums of a way, f (0..1) from one to the next: through both, at the pace each has there (a, b: places; u, w: paces
--- a step). The sums alone would show as small steps in the pace
local function between(a, u, b, w, f)
    local f2, f3 = f * f, f * f * f
    return (2.0 * f3 - 3.0 * f2 + 1.0) * a + (f3 - 2.0 * f2 + f) * u + (3.0 * f2 - 2.0 * f3) * b + (f3 - f2) * w
end

-- ------------------------------------------------------------------ over the city: the climb (and the fall back, backwards)
-- The ship flies along its nose: its pace a power of the time (it hangs over the mount a moment, then goes), straight up at
-- first, then over towards PAD.heading, its right side down to the city. Summed up once, every 0.05 s -- as far as the city
-- sees it (r45).
local CL = { dt = 0.05, x = {}, y = {}, z = {} }
local function climbTurn(t)
    local C = RK.CLIMB
    return 90.0 - (90.0 - C.PITCH) * ease((t - C.PITCH0) / (C.PITCH1 - C.PITCH0)),
           C.ROLL * ease((t - C.ROLL0) / (C.ROLL1 - C.ROLL0))
end
local function climbPace(t) return t <= 0 and 0.0 or RK.CLIMB.V * (t / RK.CLIMB.T) ^ RK.CLIMB.P end
do
    local P = RK.PAD
    local h = rad(P.heading)
    local ch, sh = cos(h), sin(h)
    -- the cabin over the mount: ALONG up the ship, BELOW towards where it tips over
    local x, y, z = P.x + BELOW * ch, P.y + BELOW * sh, P.z + ALONG
    CL.x[0], CL.y[0], CL.z[0] = x, y, z
    CL.n = floor((RK.SEEN_S + 1.0) / CL.dt)
    for i = 1, CL.n do
        local t = (i - 0.5) * CL.dt
        local v, a = climbPace(t) * CL.dt, rad((climbTurn(t)))
        x, y, z = x + v * cos(a) * ch, y + v * cos(a) * sh, z + v * sin(a)
        CL.x[i], CL.y[i], CL.z[i] = x, y, z
    end
end
local function climbStep(i)                                  -- its pace at sum i, a step of the table: x, y, z
    local t, h = i * CL.dt, rad(RK.PAD.heading)
    local v, a = climbPace(t) * CL.dt, rad((climbTurn(t)))
    return v * cos(a) * cos(h), v * cos(a) * sin(h), v * sin(a)
end
local function climbAt(t)
    t = max(0.0, min(CL.n * CL.dt, t))
    local i = min(CL.n - 1, floor(t / CL.dt))
    local f = t / CL.dt - i
    local ux, uy, uz = climbStep(i)
    local wx, wy, wz = climbStep(i + 1)
    local pitch, roll = climbTurn(t)
    return between(CL.x[i], ux, CL.x[i + 1], wx, f), between(CL.y[i], uy, CL.y[i + 1], wy, f), between(CL.z[i], uz, CL.z[i + 1], wz, f),
           RK.PAD.heading - 90.0, pitch, roll, climbPace(t)
end

-- ------------------------------------------------------------------ in orbit: the way in to the dock
-- Backwards from the dock by the metres still to go (along the ground plan): straight in along the dock's own line, before
-- that a wide right-hand turn round the palace (its right windows to it), before that down from HIGH over the dock. The
-- turn comes and goes over RAMP metres: no jerk.
local IN = { ds = 2.0, x = {}, y = {}, h = {} }
do
    local I = RK.IN
    local total = rad(90.0) * I.R + I.RAMP                   -- the turn's length: its ramps count half
    local function bend(s)
        local a = s - I.STRAIGHT
        if a <= 0 or a >= total then return 0.0 end
        return (a < I.RAMP and ss(a / I.RAMP) or (total - a < I.RAMP and ss((total - a) / I.RAMP) or 1.0)) / I.R
    end
    RK.bend = bend
    local x, y, h = DOCK.x, DOCK.y, rad(DOCK.yaw + 90.0)
    IN.x[0], IN.y[0], IN.h[0] = x, y, deg(h)
    IN.n = floor((I.A * (I.TAU + 1.0) ^ I.P) / IN.ds) + 2
    for i = 1, IN.n do
        local s = (i - 0.5) * IN.ds
        local k = bend(s) * IN.ds
        local m = h + k / 2.0                                -- (a right turn flown forwards: the heading grows going back)
        x, y, h = x - cos(m) * IN.ds, y - sin(m) * IN.ds, h + k
        IN.x[i], IN.y[i], IN.h[i] = x, y, deg(h)
    end
end
--- the metres to go tau seconds before the dock, and the pace there
function RK.toGo(tau)
    if tau <= 0 then return 0.0, 0.0 end
    local I = RK.IN
    return I.A * tau ^ I.P, I.A * I.P * tau ^ (I.P - 1.0)
end
local function inAt(tau)
    local I = RK.IN
    local s, v = RK.toGo(tau)
    local f = s / IN.ds
    local i = min(IN.n - 1, floor(f))
    f = min(1.0, f - i)
    local ha, hb = rad(IN.h[i]), rad(IN.h[i + 1])
    local x, y = between(IN.x[i], -cos(ha) * IN.ds, IN.x[i + 1], -cos(hb) * IN.ds, f), between(IN.y[i], -sin(ha) * IN.ds, IN.y[i + 1], -sin(hb) * IN.ds, f)
    local h = IN.h[i] + (IN.h[i + 1] - IN.h[i]) * f
    local q = (s - I.HIGH0) / (I.HIGH1 - I.HIGH0)
    local z = DOCK.z + I.HIGH * ease(q)
    local slope = (q > 0 and q < 1) and I.HIGH * 30.0 * q * q * (q - 1.0) ^ 2 / (I.HIGH1 - I.HIGH0) or 0.0
    local roll = I.ROLL * ease((s - 420.0) / 700.0) + I.TURN * RK.bend(s) * I.R
    return x, y, z, wrap180(h - 90.0), -deg(math.atan(slope)), roll, v * sqrt(1.0 + slope * slope), s
end

-- ------------------------------------------------------------------ in orbit: out from the dock
-- Backwards out along the dock's line, slowly turned about to the left as it drifts on -- the palace passes before the
-- right windows -- then the burn, away and down towards the Earth. Summed up once.
local OUTT = { dt = 0.05, x = {}, y = {}, z = {}, v = {}, vx = {}, vy = {}, vz = {} }
local function outTurn(t)
    local O = RK.OUT
    return DOCK.yaw + 180.0 * ease((t - O.FLIP0) / (O.FLIP1 - O.FLIP0)) + 28.0 * ease((t - 30.0) / 14.0),
           -17.0 * ease((t - 27.0) / 13.0),
           11.0 * ease((t - 13.0) / 6.0) * (1.0 - ease((t - 26.0) / 6.0)) - 14.0 * ease((t - 30.0) / 9.0)
end
do
    local O = RK.OUT
    local a = rad(DOCK.yaw + 90.0)
    local bx, by = -cos(a), -sin(a)                         -- out: along the ship's tail
    local x, y, z, vx, vy, vz = DOCK.x, DOCK.y, DOCK.z, 0.0, 0.0, 0.0
    OUTT.n = floor((RK.JUMP.down + 1.0) / OUTT.dt)
    for i = 0, OUTT.n do
        local t = i * OUTT.dt
        local wx, wy, wz = vx, vy, vz                        -- the pace at this sum
        if t < O.T then
            local v = O.V * ss(t / O.T)
            vx, vy, vz = bx * v, by * v, 0.0
        elseif t > O.BURN then
            local yaw, pitch, roll = outTurn(t - OUTT.dt / 2.0)
            local _, _, _, fx, fy, fz = RK.axes(yaw, pitch, roll)
            local k = O.ACC * ss((t - OUTT.dt / 2.0 - O.BURN) / 3.0) * OUTT.dt
            vx, vy, vz = vx + fx * k, vy + fy * k, vz + fz * k
        end
        if i > 0 then x, y, z = x + (vx + wx) / 2.0 * OUTT.dt, y + (vy + wy) / 2.0 * OUTT.dt, z + (vz + wz) / 2.0 * OUTT.dt end
        OUTT.x[i], OUTT.y[i], OUTT.z[i], OUTT.v[i] = x, y, z, sqrt(vx * vx + vy * vy + vz * vz)
        OUTT.vx[i], OUTT.vy[i], OUTT.vz[i] = vx * OUTT.dt, vy * OUTT.dt, vz * OUTT.dt
    end
end
local function outAt(t)
    t = max(0.0, min(OUTT.n * OUTT.dt, t))
    local i = min(OUTT.n - 1, floor(t / OUTT.dt))
    local f = t / OUTT.dt - i
    local yaw, pitch, roll = outTurn(t)
    return between(OUTT.x[i], OUTT.vx[i], OUTT.x[i + 1], OUTT.vx[i + 1], f), between(OUTT.y[i], OUTT.vy[i], OUTT.y[i + 1], OUTT.vy[i + 1], f),
           between(OUTT.z[i], OUTT.vz[i], OUTT.z[i + 1], OUTT.vz[i + 1], f), wrap180(yaw), pitch, roll, OUTT.v[i] + (OUTT.v[i + 1] - OUTT.v[i]) * f
end

-- ------------------------------------------------------------------ the ride
--- the ship at t seconds from its departure (dir "up": the lift-off; "down": the undocking): x, y, z (the cabin's origin), yaw,
--- pitch, roll; place ("city" | "space"); state ("pad" | "climb" | "in" | "docked" | "out" | "fall"); v (m/s); alt (m over the
--- city) or togo (m to the dock); berthed (in the dock behind its shut shades while v and togo go on: RK.BERTH); shades and hatch
--- (0 shut .. 1 open); fire (0..1: the engines); shake (0..1); lamps (the flying cabin's own are on)
function RK.at(dir, t)
    local p = { t = t, dir = dir, shades = 1.0, hatch = 0.0, fire = 0.0, shake = 0.0, lamps = true }
    if dir == "up" then
        if t < RK.JUMP.up then
            p.place, p.state = "city", t < 0 and "pad" or "climb"
            p.x, p.y, p.z, p.yaw, p.pitch, p.roll, p.v = climbAt(t)
            p.alt = p.z - RK.GROUND - ALONG
            p.fire = ss((t + 3.0) / 2.6)
            p.shake = ss((t + 3.0) / 3.0) * (1.0 - 0.72 * ss((t - 9.0) / 17.0))
        else
            local tau = RK.T1.up - t
            p.place, p.state = "space", tau > 0 and "in" or "docked"
            p.x, p.y, p.z, p.yaw, p.pitch, p.roll, p.v, p.togo = inAt(tau)
            if tau < RK.BERTH.up then
                p.berthed = true
                p.x, p.y, p.z, p.yaw, p.pitch, p.roll = inAt(0.0)
            end
            p.shades = ss((tau - RK.IN.SHADE1) / (RK.IN.SHADE0 - RK.IN.SHADE1))
            p.hatch = ss((-tau - 1.0) / 1.4)
            p.shake = 0.28 * (1.0 - ss((t - RK.JUMP.up) / 3.0)) + (tau <= 0 and 0.5 * math.exp(3.0 * tau) or 0.05 * ss((14.0 - tau) / 3.0))
            p.fire = 0.0
            p.lamps = tau > RK.BERTH.up - RK.LAMPS_S         -- (by then the docked cabin round it is there, with lamps of its own)
        end
    elseif t < RK.JUMP.down then
        p.place, p.state = "space", t < 0 and "docked" or "out"
        p.x, p.y, p.z, p.yaw, p.pitch, p.roll, p.v = outAt(t)
        p.togo = sqrt((p.x - DOCK.x) ^ 2 + (p.y - DOCK.y) ^ 2 + (p.z - DOCK.z) ^ 2)
        if t < RK.BERTH.down then
            p.berthed = true
            p.x, p.y, p.z, p.yaw, p.pitch, p.roll = outAt(0.0)
        end
        p.shades = ss((t - RK.OUT.SHADE0) / (RK.OUT.SHADE1 - RK.OUT.SHADE0))
        p.hatch = 1.0 - ss((t + 8.0) / 1.4)
        p.fire = ss((t - RK.OUT.BURN) / 2.0)
        p.lamps = t >= RK.BERTH.down
        p.shake = (t >= 0 and 0.45 * math.exp(-3.0 * t) or 0.0) + 0.3 * p.fire + 0.7 * ss((t - 35.5) / 3.0)
    else
        local tc = RK.LAND_FROM - (t - RK.JUMP.down)          -- the climb's second whose place this is
        p.place, p.state = "city", tc > 0 and "fall" or "pad"
        p.x, p.y, p.z, p.yaw, p.pitch, p.roll, p.v = climbAt(tc)
        p.alt = p.z - RK.GROUND - ALONG
        p.fire = tc > 0 and ss((19.0 - tc) / 1.5) or 1.0 - ss(-tc / 0.7)
        p.shake = tc > 0 and (0.7 - 0.45 * ss((RK.LAND_FROM - tc) / 4.0) + 0.55 * p.fire) or 0.8 * math.exp(4.0 * tc)
    end
    return p
end

--- r45: the ship as the city sees it, a pose as RK.at's. way: "up", s seconds after the lift-off (before it: negative); "down", s seconds
--- before the touch-down (after it: negative). aside: its lane, 0 the riders' way, 1 RK.ASIDE to the left of it, -1 to the right
function RK.seen(way, s, aside)
    local p = { t = s, dir = way, place = "city", shades = 1.0, hatch = 0.0, shake = 0.0, lamps = true }
    p.x, p.y, p.z, p.yaw, p.pitch, p.roll, p.v = climbAt(s)
    p.alt = p.z - RK.GROUND - ALONG
    if way == "down" then
        p.state = s > 0 and "fall" or "pad"
        p.fire = s > 0 and ss((19.0 - s) / 1.5) or 1.0 - ss(-s / 0.7)
    else
        p.state = s < 0 and "pad" or "climb"
        p.fire = ss((s + 3.0) / 2.6)
    end
    if (aside or 0) ~= 0 then
        local h, d = rad(RK.PAD.heading), RK.ASIDE * aside * ss((s - 5.0) / 18.0)
        p.x, p.y = p.x - sin(h) * d, p.y + cos(h) * d
    end
    return p
end

--- how far from the dock (m) the ship is clear of the one that is docked there: nearer, its windows are shaded and it is
--- not looked at from outside
RK.CLEAR_M = 200.0
function RK.nearDock(p) return p.place == "space" and (p.togo or 0.0) < RK.CLEAR_M + 60.0 end

--- the shaking as a small turn of the view (yaw, pitch, roll in degrees) and a move (x, z in metres), k of it (0..1). r42.1: a slow
--- rumble (1.7 to 3.7 a second; r42's 5 to 13 were a jitter at 40 frames a second and less), under a tenth of a degree
function RK.shaking(t, k)
    if k <= 0.001 then return 0.0, 0.0, 0.0, 0.0, 0.0 end
    local a = t * 6.2831853
    return k * (0.045 * sin(a * 2.3) + 0.025 * sin(a * 3.7 + 1.3)), k * (0.060 * sin(a * 2.7 + 0.7) + 0.030 * sin(a * 3.5 + 2.1)),
           k * (0.090 * sin(a * 1.7 + 2.9) + 0.030 * sin(a * 3.1)), k * 0.0020 * sin(a * 2.1 + 0.4), k * 0.0025 * sin(a * 2.9 + 1.9)
end

--- the picture's veils: { at (t), layer ("white" clouds, "black" space, "glow" the entry's fire), to (opacity), ms }: whole over
--- the JUMP, when the ship goes from over the city to orbit or back. reveal: the last one, held back until the game has drawn
--- the ship's cabin there
RK.VEILS = {
    up = { { at = RK.JUMP.up - 1.3, layer = "white", to = 1.0, ms = 950 }, { at = RK.JUMP.up + 0.15, layer = "black", to = 1.0, ms = 900 },
           { at = RK.JUMP.up + 1.3, layer = "white", to = 0.0, ms = 60 }, { at = RK.JUMP.up + 2.1, layer = "black", to = 0.0, ms = 1300, reveal = true } },
    down = { { at = RK.JUMP.down - 3.2, layer = "glow", to = 0.85, ms = 1700 }, { at = RK.JUMP.down - 1.1, layer = "white", to = 1.0, ms = 800 },
             { at = RK.JUMP.down + 0.2, layer = "glow", to = 0.0, ms = 60 }, { at = RK.JUMP.down + 2.0, layer = "white", to = 0.0, ms = 1300, reveal = true } },
}

--- what the ride says as it goes: { at, text, sub }
RK.MARKS = {
    up = { { at = -60.0, text = "BOARDING COMPLETE", sub = "Crystal Palace shuttle CP-7 on the launch mount, NCX Spaceport" },
           { at = -10.0, text = "GO FOR LAUNCH", sub = "Hatch sealed, arm swung back" },
           { at = -3.0, text = "MAIN ENGINES START", sub = "Thrust building" },
           { at = 0.0, text = "LIFT-OFF", sub = "Night City falls away" },
           { at = 9.0, text = "PITCH PROGRAMME", sub = "Heading north over the bay" },
           { at = 18.0, text = "MAX Q", sub = "The hardest push of the air" },
           { at = 27.0, text = "THROTTLE UP", sub = "Next stop: orbit" },
           { at = RK.JUMP.up + 2.4, text = "ENGINE CUT-OFF", sub = "Welcome to orbit: the Crystal Palace, to your right" },
           { at = RK.T1.up - 32.0, text = "FINAL APPROACH", sub = "Sky Port, dock 1" },
           { at = RK.T1.up - RK.IN.SHADE0, text = "DOCKING", sub = "The window shades close for the docking" },
           { at = RK.T1.up, text = "DOCKED", sub = "Welcome to the Crystal Palace" } },
    down = { { at = -60.0, text = "BOARDING COMPLETE", sub = "Crystal Palace shuttle CP-7 to NCX Spaceport" },
             { at = -8.0, text = "HATCH CLOSING", sub = "Stand clear of the airlock" },
             { at = 0.0, text = "UNDOCKED", sub = "Backing out of dock 1" },
             { at = RK.OUT.SHADE0, text = "SHADES OPEN", sub = "The Crystal Palace, to your right" },
             { at = RK.OUT.BURN, text = "DEORBIT BURN", sub = "Next stop: Night City" },
             { at = RK.JUMP.down - 3.2, text = "ENTRY", sub = "The air takes hold" },
             { at = RK.JUMP.down + 2.6, text = "NIGHT CITY IN SIGHT", sub = "Falling tail first to NCX Spaceport" },
             { at = RK.T1.down - 19.0, text = "LANDING BURN", sub = "Engines back on" },
             { at = RK.T1.down - 6.0, text = "FINAL METRES", sub = "Over the mount" },
             { at = RK.T1.down, text = "TOUCHDOWN", sub = "Welcome home, choom" } },
}
function RK.mark(dir, t)
    local now, i = nil, 0
    for k, m in ipairs(RK.MARKS[dir] or {}) do if t >= m.at then now, i = m, k end end
    return now, i
end

-- ------------------------------------------------------------------ the seats and the views
RK.ROWS, RK.COLS = L.rows, L.cols
RK.EYE = { x = 0.0, y = 0.35, z = 1.25 }                    -- a seated rider's eyes from their seat's pivot
--- a seat's name ("5A") -> its row, its column, its pivot's x and y in the cabin
function RK.seat(name)
    local r, c = tostring(name or ""):match("^(%d+)([A-D])")
    r = tonumber(r)
    if not r or not RK.ROWS[r] or not RK.COLS[c] then return nil end
    return r, c, RK.COLS[c], RK.ROWS[r]
end
--- the seats in the order they are given out: the windows to the palace and the city (A) from the middle of the cabin, then
--- the other windows, then the aisle's
RK.SEAT_ORDER = {}
for _, c in ipairs({ "A", "D", "B", "C" }) do
    for _, r in ipairs({ 5, 4, 6, 3, 7, 2, 8, 9, 1, 10, 11 }) do
        if RK.ROWS[r] and RK.COLS[c] then RK.SEAT_ORDER[#RK.SEAT_ORDER + 1] = r .. c end
    end
end

--- the view from outside: a camera that goes along with the ship, off its side: over the city from the sea's side, the
--- city behind the ship; in orbit from the side away from the palace, the palace behind it. Its place and where it looks
local AXIS = L.axis or { x = -15000.0, y = 10500.0 }
function RK.chase(p)
    local rx, ry, rz, fx, fy, fz = RK.axes(p.yaw, p.pitch, p.roll)
    local footX, footY, footZ = RK.ship(p)
    local mx, my, mz = footX + 88.0 * fx, footY + 88.0 * fy, footZ + 88.0 * fz
    local az, el, d
    if p.place == "city" then
        local k = ease(((p.alt or 0.0)) / 1500.0)
        az, el, d = 196.0 - 20.0 * k, -16.0 + 44.0 * k, 185.0 + 15.0 * k
    else
        az, el, d = atan2d(my - AXIS.y, mx - AXIS.x), 13.0, 200.0
        if p.dir == "down" then az = az - 25.0 * ease(((p.t or 0.0) - 22.0) / 14.0) end
    end
    local ca, sa, ce, se = cos(rad(az)), sin(rad(az)), cos(rad(el)), sin(rad(el))
    local ex, ey, ez = mx + ca * ce * d, my + sa * ce * d, mz + se * d
    local dx, dy, dz = mx - ex, my - ey, mz - ez
    return ex, ey, ez, atan2d(-dx, dy), deg(math.asin(max(-1.0, min(1.0, dz / d))))
end

-- ------------------------------------------------------------------ names
--- a flight's name for the framed placements of its riders (Open77.frames: A-Z a-z 0-9 _ . : -)
function RK.frameName(key) return "cp.rocket:" .. tostring(key):gsub("[^%w_%.:%-]", "-"):sub(1, 40) end
