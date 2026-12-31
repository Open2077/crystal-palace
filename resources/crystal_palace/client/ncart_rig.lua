-- NCART (client): the rider's rig (r42) -- where a rider's view stands and how it turns in a car that runs, turns and
-- climbs, how a standing rider walks, how a seated one looks round, the ride's paced time. The same file serves the Crystal Palace's own lines
-- (crystal_palace) and Night City's network (open77_ncart); each hands it its cars' poses.
--
-- The view is a camera riding ON the rider's body (Open77.camera, attachTo = 0), and the body is put every frame. What a
-- view needs is therefore two things (a "stand"): where the body goes -- its feet on the track's deck, turned level with the
-- car -- and the view's place and turn on it:
--   * in the car (the seat, the aisle, standing up): the body under the car's middle, the view at its place in the car's own
--     frame. The car pitches on a climb and the body does not: the eye's offset and its turn carry the pitch, and for a
--     view to the side the roll that goes with it (r41's views stood still in a pitched car: a seat at its end was over a
--     metre off its floor on the palace's climbs, over three on the city's);
--   * on the rails (the front window, the view behind the train): the body itself goes to that point of the way, the view
--     straight over it. A view that stays put on the body never lags the car by the frame a camera's own change needs.
-- No view changes ends by itself when the car runs backwards: a seat is a seat.
--
-- Pure geometry but for the walking rider's input (Open77.input). Angles in degrees; a car's pose: { x, y, z (its middle at
-- its props' pivot height), hdg (its nose, atan2 of +x), pitch (nose up), deckX, deckY, deckZ (its middle on the track) }.
local HOST = CrystalPalace or Ncart
local RIG = { VERSION = "1.2.0", HOP_UP = 0.01, EYE = 1.62, PITCH_MAX = 80.0 }
HOST.rig = RIG

local rad, deg, sin, cos, sqrt, abs, max, min = math.rad, math.deg, math.sin, math.cos, math.sqrt, math.abs, math.max, math.min

function RIG.wrap180(a) return ((a + 180.0) % 360.0) - 180.0 end
function RIG.d3(a, b) return sqrt((a.x - b.x) ^ 2 + (a.y - b.y) ^ 2 + (a.z - b.z) ^ 2) end

-- atan2 in degrees without math.atan's two-argument form
local function atan2d(dy, dx)
    local a
    if dx > 0 then a = math.atan(dy / dx)
    elseif dx < 0 then a = math.atan(dy / dx) + (dy >= 0 and math.pi or -math.pi)
    elseif dy > 0 then a = math.pi / 2
    elseif dy < 0 then a = -math.pi / 2
    else a = 0 end
    return deg(a)
end
RIG.atan2d = atan2d

--- 0..1 eased: still at both ends
function RIG.ease(x)
    x = max(0.0, min(1.0, x))
    return x * x * x * (x * (x * 6.0 - 15.0) + 10.0)
end

--- a look in a car pitched by `pitch` (yaw to the left, up): the same look seen from the level body under it -- yaw, pitch,
--- roll as Open77.camera takes them (Qz(yaw) Qx(pitch) Qy(roll))
function RIG.turn(pitch, yaw, up)
    if abs(pitch or 0.0) < 1e-4 then return RIG.wrap180(yaw), up, 0.0 end
    local a, y, t = rad(pitch), rad(yaw), rad(up)
    local ca, sa = cos(a), sin(a)
    local fx, fy, fz = -sin(y) * cos(t), cos(y) * cos(t), sin(t)            -- the look, and its right, in the car
    local rx, ry = cos(y), sin(y)
    local gx, gy, gz = fx, fy * ca - fz * sa, fy * sa + fz * ca             -- ... in the body's level frame
    local qx, qy, qz = rx, ry * ca, ry * sa
    local yw = atan2d(-gx, gy)
    local pt = deg(math.asin(max(-1.0, min(1.0, gz))))
    local c, s = cos(rad(yw)), sin(rad(yw))
    local ux, uy, uz = s * gz, -c * gz, c * gy - s * gx                      -- up with no roll: right0 x the look
    return yw, pt, atan2d(-(qx * ux + qy * uy + qz * uz), qx * c + qy * s)
end

--- a stand in the car: the eye at o (x to the car's right, y to its nose, z up from the deck, from the car's middle),
--- looking yaw (to the left) and up (degrees) in the car's own frame
function RIG.inCar(p, o, yaw, up)
    local a = rad(p.pitch or 0.0)
    local ca, sa = cos(a), sin(a)
    local yw, pt, rl = RIG.turn(p.pitch, yaw, up)
    return { x = p.deckX, y = p.deckY, z = p.deckZ + RIG.HOP_UP, yaw = (p.hdg - 90.0) % 360.0,
             off = { x = o.x, y = o.y * ca - o.z * sa, z = o.y * sa + o.z * ca - RIG.HOP_UP }, rot = { yaw = yw, pitch = pt, roll = rl } }
end

--- a stand on the way: over the point x, y, z of the deck, the way there heading hdg, the eye h up, looking yaw off that
--- heading (to the left) and up
function RIG.onWay(x, y, z, hdg, h, yaw, up)
    return { x = x, y = y, z = z + RIG.HOP_UP, yaw = (hdg + (yaw or 0.0) - 90.0) % 360.0,
             off = { x = 0.0, y = 0.0, z = h - RIG.HOP_UP }, rot = { yaw = 0.0, pitch = up or 0.0, roll = 0.0 } }
end

--- a point of a body's own frame in the world, the body at bx, by, bz turned yaw (the game's: 0 faces +y)
function RIG.onBody(bx, by, bz, yaw, o)
    local c, s = cos(rad(yaw)), sin(rad(yaw))
    return { x = bx + c * o.x - s * o.y, y = by + s * o.x + c * o.y, z = bz + o.z }
end

--- a point of a car (x right, y to its nose, z up from its props' pivot height at its middle) in the world
function RIG.onCar(p, x, y, z)
    local a, h = rad(p.pitch or 0.0), rad(p.hdg)
    local ca, sa, ch, sh = cos(a), sin(a), cos(h), sin(h)
    return p.x + sh * x + ca * ch * y - sa * ch * z, p.y - ch * x + ca * sh * y - sa * sh * z, p.z + sa * y + ca * z
end

-- ------------------------------------------------------------------ the ride's time, paced
-- (r35, the owner: "still isnt looking right at lower fps it is like stuttering".) A game's frames are not all as long as
-- each other: a car put where the clock says each frame steps 1 m, then 5 m, then 1 m -- a stutter on top of the frame
-- rate. The paced time moves on by the frames' smoothed length (the last ~5 frames') and is pulled toward the clock by a
-- share of the gap -- PACE.GAIN while it is small, up to PACE.GAIN_HI as it nears PACE.KNEE -- so each frame's step is about
-- the same and a change of frame rate is caught up in a few frames, never with a jump. Beyond PACE.MAX off the clock (a
-- long hitch: a load, the game minimised) it goes to the clock at once, counted.
RIG.PACE = { GAIN = 0.12, GAIN_HI = 0.35, KNEE = 0.4, MAX = 0.8, EMA = 0.2, DT_MAX = 0.5 }
function RIG.paceNew() return { T = nil, at = nil, dt = nil, snaps = 0, off = 0.0 } end
--- st: paceNew()'s; Tc: the clock's time (s); now: the game's timer (ms); P: another PACE (RATE: the pull at most this share of
--- a frame, so a gap after a hitch is caught up without a surge). The paced time, never back
function RIG.pace(st, Tc, now, P)
    P = P or RIG.PACE
    if not st.T then st.T, st.at = Tc, now return Tc end
    local dt = (now - st.at) / 1000.0
    st.at = now
    if dt <= 0.0 then return st.T end
    dt = min(dt, P.DT_MAX)
    st.dt = st.dt and (st.dt + P.EMA * (dt - st.dt)) or dt
    local T = st.T + st.dt
    local gap = Tc - T
    local pull = (P.GAIN + (P.GAIN_HI - P.GAIN) * min(1.0, abs(gap) / P.KNEE)) * gap
    if P.RATE then pull = max(-P.RATE * st.dt, min(P.RATE * st.dt, pull)) end
    T = T + pull
    if abs(Tc - T) > P.MAX then
        T = Tc
        st.snaps = st.snaps + 1
    end
    if T < st.T then T = st.T end
    st.T = T
    if abs(Tc - T) > st.off then st.off = abs(Tc - T) end
    return T
end

--- how much of a shaking a game's frame rate carries (0..1): all from 50 frames a second, none under 24, where it is a jitter.
--- c: the last one (nil: the first); dt: the frames' smoothed length (s)
function RIG.calm(c, dt)
    local k = dt and dt > 0.0 and max(0.0, min(1.0, (1.0 / dt - 24.0) / 26.0)) or 1.0
    return c and c + 0.08 * (k - c) or k
end

-- ------------------------------------------------------------------ what a game draws when (r42.1)
-- A ride gives a game three things a frame: its props' places, the body's place, the view's place and turn on the body.
-- Open77 (its own measurements: docs/research/webui-media-and-audio.md, Props::FollowLead) draws a prop and the body where
-- they are put, in the same frame; the view on the body is Open77's own to set, at the start of the next frame: a frame later.
-- So a ride shows in each frame the place it reckoned in the one before -- the car and the body together, the view's turn
-- given with the reckoning -- and nothing moves against anything at any speed. (r42 took the props for a frame late: the
-- rider was a frame's way behind the seat, 4 m in the rocket.) The body's and the view's side is measured on every ride, from
-- the camera the game drew the last frame with (Open77.camera.view), and followed if a game does it otherwise.
local LAG_N, LAG_SHARE, LAG_KEEP = 20, 0.75, 4
function RIG.drawnNew()
    local function one(use) return { use = use, n = 0, [0] = 0, [1] = 0, [2] = 0, all = { [0] = 0, [1] = 0, [2] = 0 } } end
    return { frames = {}, eye = one(0), fwd = one(1) }
end
--- what was given in this frame: eye (the view's place in the world as given), fwd (the way it looks as given); nil: not told
function RIG.drawnAdd(d, eye, fwd)
    local fr = d.frames
    fr[#fr + 1] = { eye = eye, fwd = fwd }
    if #fr > LAG_KEEP then table.remove(fr, 1) end
end
--- the camera of the last frame (vp: its place, vf: the way it looked) against what was given in the last frames: the frame's own
--- (0), the one before (1), two before (2). say(what, lag, votes, of): told when the lag in use changes ("body", "view")
function RIG.drawnLook(d, vp, vf, say)
    local fr = d.frames
    local function vote(c, key, v, near, far, what)
        if not v then return end
        local best, bestL, second = math.huge, nil, math.huge
        for l = 0, 2 do
            local f = fr[#fr - l]
            local g = f and f[key]
            local x = g and RIG.d3(v, g) or nil
            if x then if x < best then second, best, bestL = best, x, l elseif x < second then second = x end end
        end
        if not bestL or best > near or second - best < far or second == math.huge then return end
        c.n, c[bestL], c.all[bestL] = c.n + 1, c[bestL] + 1, c.all[bestL] + 1
        if c.n < LAG_N then return end
        local top = c[1] > c[0] and 1 or 0
        if c[2] > c[top] then top = 2 end
        if c[top] >= LAG_SHARE * c.n and top ~= c.use then
            c.use = top
            if say then say(what, top, c[top], c.n) end
        end
        c.n, c[0], c[1], c[2] = 0, 0, 0, 0
    end
    vote(d.eye, "eye", vp, 0.12, 0.10, "body")
    vote(d.fwd, "fwd", vf, 0.0016, 0.0012, "view")
end
--- ... in words, for the log
function RIG.drawnReport(d)
    local e, f = d.eye.all, d.fwd.all
    return ("drawn in the frame given / 1 / 2 later: the body's moves %d / %d / %d (in use %d), the view's turns %d / %d / %d (in use %d)"):format(
        e[0], e[1], e[2], d.eye.use, f[0], f[1], f[2], d.fwd.use)
end
--- the way a view looks that is turned by yaw, pitch (degrees) or by a quaternion { x, y, z, w }
function RIG.forward(yaw, pitch)
    if type(yaw) == "table" then
        local x, y, z, w = yaw[1], yaw[2], yaw[3], yaw[4]
        return { x = 2.0 * (x * y - z * w), y = 1.0 - 2.0 * (x * x + z * z), z = 2.0 * (y * z + x * w) }
    end
    local a, b = rad(yaw), rad(pitch or 0.0)
    return { x = -sin(a) * cos(b), y = cos(a) * cos(b), z = sin(b) }
end

-- ------------------------------------------------------------------ standing up and walking in the car
-- G stands the rider up in the moving car. The view is the ride's own camera at a standing rider's eyes, turned by the
-- mouse -- its raw counts, as Open77's noclip turns its view: the game's teleport sets the body's heading, so a view that
-- followed the body's could not be turned while the car moves -- and a gamepad's right stick, walked by W A S D (SHIFT
-- faster; the left stick) within the aisle and the door bays. The body stays where the seated ride keeps it, put only as
-- the car moves: every move of the body makes the game hold new bodies back.
local PAD_DEAD, KEY_TURN = 0.25, 90.0
RIG.walkCfg = { speed = 1.4, run = 2.6, mouse = 5.0 / 101.5, pad = 18.0 * 10.2, invertY = false }
--- config's walk { speed, runSpeed, mouse, pad, invertY } (mouse, pad: as the game's own sensitivities)
function RIG.walkConfig(c)
    c = type(c) == "table" and c or {}
    local W = RIG.walkCfg
    W.speed, W.run = tonumber(c.speed) or 1.4, tonumber(c.runSpeed) or 2.6
    W.mouse = max(0.5, min(30.0, tonumber(c.mouse) or 5.0)) / 101.5
    W.pad = max(1.0, min(100.0, tonumber(c.pad) or 18.0)) * 10.2
    W.invertY = c.invertY == true
end

local function input()
    local I = type(Open77) == "table" and Open77.input or nil
    return type(I) == "table" and I or nil
end

local function walkInput()
    local I = input()
    if not I or type(I.isDown) ~= "function" then return 0, 0, false, nil end
    if type(I.isCaptured) == "function" then
        local okC, cap = pcall(I.isCaptured)
        if okC and cap then return 0, 0, false, nil end
    end
    local function down(k) local ok, v = pcall(I.isDown, k) return ok and v == true end
    local fwd = (down("W") and 1 or 0) - (down("S") and 1 or 0)
    local side = (down("D") and 1 or 0) - (down("A") and 1 or 0)
    local src = (fwd ~= 0 or side ~= 0) and "W A S D" or nil
    if fwd == 0 and side == 0 and type(I.axis) == "function" then
        local okX, ax = pcall(I.axis, "leftStickX")
        local okY, ay = pcall(I.axis, "leftStickY")
        ax, ay = okX and tonumber(ax) or 0, okY and tonumber(ay) or 0
        if abs(ax) > PAD_DEAD or abs(ay) > PAD_DEAD then fwd, side, src = ay, ax, "the gamepad's left stick" end
    end
    return fwd, side, down("SHIFT"), src
end

--- the look's turn this frame (yaw to the left, up) and by what: the mouse's raw counts since the last frame
--- (Open77.input.axis "mouseDeltaX" / "mouseDeltaY": counted since the game started), a gamepad's right stick. Nothing
--- while chat, a menu or a page has the keyboard or the cursor (the counts are drained, never saved up)
local function lookInput(w, dt)
    local I = input()
    if not I or type(I.axis) ~= "function" then
        w.lookWhy = w.lookWhy or "no Open77.input.axis"
        return 0.0, 0.0, nil
    end
    local C = RIG.walkCfg
    local okX, rx, wx = pcall(I.axis, "mouseDeltaX")
    local okY, ry, wy = pcall(I.axis, "mouseDeltaY")
    local mx, my = okX and tonumber(rx) or nil, okY and tonumber(ry) or nil
    local dx, dy = 0.0, 0.0
    if mx and my then
        if w.mx then dx, dy = mx - w.mx, my - w.my end
        w.mx, w.my = mx, my
    elseif not w.lookWhy then
        w.lookWhy = "the mouse's counts not read: " .. tostring(not okX and rx or (mx == nil and wx) or (not okY and ry) or wy)
    end
    if type(I.isCaptured) == "function" then
        local okC, kb, cur = pcall(I.isCaptured)
        if okC and (kb == true or cur == true) then
            w.held = (w.held or 0) + 1
            return 0.0, 0.0, nil
        end
    end
    dx, dy = max(-2000.0, min(2000.0, dx)), max(-2000.0, min(2000.0, dy))
    local yaw, up = -dx * C.mouse, -dy * C.mouse * (C.invertY and -1.0 or 1.0)
    local src = (dx ~= 0 or dy ~= 0) and "the mouse" or nil
    local okS, sx = pcall(I.axis, "rightStickX")
    local okT, sy = pcall(I.axis, "rightStickY")
    sx, sy = okS and tonumber(sx) or 0.0, okT and tonumber(sy) or 0.0
    if abs(sx) > 0.05 or abs(sy) > 0.05 then
        yaw = yaw - sx * C.pad * dt
        up = up + sy * C.pad * (2.0 / 3.0) * dt
        src = src or "the gamepad's right stick"
    end
    return yaw, up, src
end

local function measures(up)
    return { dist = 0.0, steps = 0, edges = 0, vmax = 0.0, turned = 0.0, upMin = up, upMax = up }
end

--- a rider up at x, y in the car's frame, looking yaw; now: the game's timer (ms)
function RIG.walkNew(x, y, yaw, now)
    local w = { x = x, y = y, yaw = yaw, up = -4.0, at = now, since = now, stood = now, stopped = now, held = 0, m = measures(-4.0),
                all = measures(-4.0) }
    lookInput(w, 0.0)                               -- the mouse's counts from here on: what it moved before is not a turn
    return w
end

--- one frame of a standing rider: the look turned, the steps taken. clamp(x, y) -> x, y, moved: where one may stand; say:
--- a log line. True while the rider is walking
function RIG.walkStep(w, now, clamp, say)
    local C = RIG.walkCfg
    local dt = min(0.1, max(0.0, (now - (w.at or now)) / 1000))
    w.at = now
    local dYaw, dUp, lsrc = lookInput(w, dt)
    local fwd, side, run, src = walkInput()
    if w.lookWhy and not w.mx and side ~= 0 then    -- no mouse to read here: A and D turn
        dYaw, side, lsrc = dYaw - side * KEY_TURN * dt, 0, lsrc or "A and D"
    end
    if dYaw ~= 0 or dUp ~= 0 then
        w.yaw = RIG.wrap180(w.yaw + dYaw)
        w.up = max(-RIG.PITCH_MAX, min(RIG.PITCH_MAX, w.up + dUp))
        for _, m in ipairs({ w.m, w.all }) do
            m.turned = m.turned + abs(dYaw)
            m.upMin, m.upMax = min(m.upMin, w.up), max(m.upMax, w.up)
        end
        if lsrc and lsrc ~= w.lookSrc then
            w.lookSrc = lsrc
            if say then say(("looking round by %s"):format(lsrc)) end
        end
    end
    if fwd == 0 and side == 0 then return false end
    local n = sqrt(fwd * fwd + side * side)
    local sp = (run and C.run or C.speed) * min(1.0, n)
    local t = rad(w.yaw)
    local fx, fy, rx, ry = -sin(t), cos(t), cos(t), sin(t)       -- the look's forward and right in the car's frame
    local cx, cy, clamped = clamp(w.x + (fwd * fx + side * rx) / n * sp * dt, w.y + (fwd * fy + side * ry) / n * sp * dt)
    local moved = sqrt((cx - w.x) ^ 2 + (cy - w.y) ^ 2)
    w.x, w.y = cx, cy
    if moved > 1e-5 then w.stopped = now end
    for _, m in ipairs({ w.m, w.all }) do
        m.dist, m.steps = m.dist + moved, m.steps + 1
        if dt > 0 then m.vmax = max(m.vmax, moved / dt) end
        if clamped then m.edges = m.edges + 1 end
    end
    if src and src ~= w.src then
        w.src = src
        if say then say(("walking by %s"):format(src)) end
    end
    return true
end

--- a standing rider's stand (floor: the car's floor over the deck)
function RIG.walkStand(w, p, floor)
    return RIG.inCar(p, { x = w.x, y = w.y, z = floor + RIG.EYE }, w.yaw, w.up)
end

-- ------------------------------------------------------------------ looking round (r42)
-- A seated rider's head: the mouse (its raw counts, as when walking) or a gamepad's right stick turns the look off the view's
-- own -- { yaw (to the left), up, turned (degrees in all), src } -- as far as a neck goes. V's next view starts straight again.
function RIG.lookNew(now)
    local w = { yaw = 0.0, up = 0.0, turned = 0.0, at = now, held = 0 }
    lookInput(w, 0.0)                               -- the mouse's counts from here on
    return w
end
--- one frame of it: side: as far to a side; low, high: as far down and up. True when the look turned
function RIG.lookStep(w, now, side, low, high)
    local dt = min(0.1, max(0.0, (now - (w.at or now)) / 1000))
    w.at = now
    local dYaw, dUp, src = lookInput(w, dt)
    if dYaw == 0 and dUp == 0 then return false end
    w.src = src or w.src
    local y, u = w.yaw, w.up
    w.yaw = max(-side, min(side, w.yaw + dYaw))
    w.up = max(low, min(high, w.up + dUp))
    w.turned = w.turned + abs(w.yaw - y) + abs(w.up - u)
    return true
end

--- the walk's measures as a line, over the time since the last (final: the whole time up)
function RIG.walkReport(w, now, final)
    local m = final and w.all or w.m
    local text = ("walking %s: %.1f m in %d step(s) (%s), %d time(s) against an edge, at most %.1f m/s; the view turned %.0f "
        .. "degrees (%s), up %.0f..%.0f%s%s"):format(
        final and ("while up (%.0f s)"):format((now - w.stood) / 1000) or ("over the last %.0f s"):format((now - w.since) / 1000),
        m.dist, m.steps, w.src or "no keys yet", m.edges, m.vmax, m.turned, w.lookSrc or "no mouse move yet", m.upMin, m.upMax,
        (w.held or 0) > 0 and ("; %d frame(s) the keyboard or the cursor taken (chat, a menu)"):format(w.held) or "",
        w.lookWhy and ("; " .. w.lookWhy .. ": A and D turn") or "")
    if not final then w.since, w.m, w.held = now, measures(w.up), 0 end
    return text
end
