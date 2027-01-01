-- Crystal Palace (client): r44 -- the moving walkways carry whoever stands on them (shared/walkways.lua: where, how fast).
--
-- A player (2026-12-31): "Add airport-style moving walkways". The belts are models whose pictures run; nothing in the game
-- moves a body that stands on one. So each game carries its own player: every frame on a belt it reads how fast the body
-- goes along it (Open77.character.state) and gives it the push that is missing -- the game's own PSMImpulse, a change of
-- speed in m/s, the event its explosions, bikes and road-block traps push V with -- through Open77.rtti (permission
-- rtti.native, as client/vanilla.lua). Standing still, one glides along at the belt's speed; walking adds one's own steps,
-- walking against it takes them off; the look is free, a jump keeps its speed, and off the belt the legs have the body
-- again. Where the pushes do nothing (an Open77 without rtti, or a game that refuses them) a body that stands still is
-- put along with Open77.travel.teleport instead, as the train rides do.
-- Logged as "[crystal_palace] walkways: ...": the start line (the walkways, what carries), every ride when it ends (which
-- belt, how long, how far, the mean and the worst miss, the legs' pull it learnt, frames a second), every refusal;
-- /cp_walkway_client prints the state and the last ride.
local VERSION = "0.44.0"
local W = CrystalPalace and CrystalPalace.walkways
local S = { rides = 0, last = nil, how = nil }
CrystalPalace.walkwaysClient = S
local abs, max, min = math.abs, math.max, math.min

local function log(fmt, ...)
    local ok, line = pcall(string.format, fmt, ...)
    print("[crystal_palace] walkways: " .. (ok and line or tostring(fmt)))
end
local function nowMs() return tonumber(GetGameTimer()) or 0 end
local noted = {}
local function once(key, fmt, ...)
    if noted[key] then return end
    noted[key] = true
    log(fmt, ...)
end

-- ------------------------------------------------------------------ the body
local function body()
    local C = type(Open77) == "table" and Open77.character or nil
    if type(C) ~= "table" or type(C.state) ~= "function" then return nil end
    local ok, s = pcall(C.state)
    if not ok or type(s) ~= "table" or type(s.position) ~= "table" then return nil end
    return s
end

--- what the player's hands ask for: forward and sideways (-1..1)
local function hands()
    local I = type(Open77) == "table" and Open77.input or nil
    if type(I) ~= "table" or type(I.isDown) ~= "function" then return 0, 0 end
    if type(I.isCaptured) == "function" then
        local okC, cap = pcall(I.isCaptured)
        if okC and cap then return 0, 0 end
    end
    local function down(k) local ok, v = pcall(I.isDown, k) return ok and v == true end
    local fwd = (down("W") and 1 or 0) - (down("S") and 1 or 0)
    local side = (down("D") and 1 or 0) - (down("A") and 1 or 0)
    if fwd == 0 and side == 0 and type(I.axis) == "function" then
        local okX, ax = pcall(I.axis, "leftStickX")
        local okY, ay = pcall(I.axis, "leftStickY")
        ax, ay = okX and tonumber(ax) or 0, okY and tonumber(ay) or 0
        if abs(ax) > 0.2 or abs(ay) > 0.2 then fwd, side = ay, ax end
    end
    return fwd, side
end

-- a player's own pace, seen while they walk, run or creep on plain floor: what their steps add on a belt
local PACE = { walk = 3.6, run = 6.4, creep = 1.8 }
S.pace = PACE
--- how they go: "walk", "run" or "creep" (Open77's own word for a sprint)
local function gait(s)
    if s.crouched == true then return "creep" end
    local P = type(Open77) == "table" and Open77.players or nil
    if type(P) == "table" and type(P.isSprinting) == "function" then
        local ok, v = pcall(P.isSprinting)
        if ok and v == true then return "run" end
    end
    return "walk"
end
--- own steps as a speed over the ground: x, y (m/s); whether there are any; the gait
local function steps(s)
    local how = gait(s)
    local fwd, side = hands()
    local n = math.sqrt(fwd * fwd + side * side)
    if n < 0.05 then return 0.0, 0.0, false, how end
    local f = type(s.forward) == "table" and s.forward or { x = 0, y = 1 }
    local fl = math.sqrt(f.x * f.x + f.y * f.y)
    if fl < 1e-3 then return 0.0, 0.0, true, how end
    local fx, fy = f.x / fl, f.y / fl
    local v = PACE[how] * min(1.0, n) / n
    return (fx * fwd + fy * side) * v, (fy * fwd - fx * side) * v, true, how
end
--- on foot, alive, in no seat and no posture
local function onFoot(s)
    local v = type(s.vehicle) == "table" and s.vehicle.mounted == true
    return s.alive ~= false and not v and s.inWorkspot ~= true and not (CrystalPalace.seatsClient and CrystalPalace.seatsClient.seated)
end

-- ------------------------------------------------------------------ the push
local R = type(Open77) == "table" and Open77.rtti or nil
local game = { player = nil }
local function letGo()
    if R and type(R.release) == "function" and game.player then pcall(R.release, game.player) end
    game.player = nil
end
local function playerRef()
    if game.player then return game.player end
    if type(R) ~= "table" or type(R.gameInstance) ~= "function" then return nil, "no Open77.rtti in this game" end
    local ok, g, why = pcall(R.gameInstance)
    if not ok or not g then return nil, "no game instance: " .. tostring(ok and why or g) end
    local okP, p, whyP = pcall(R.call, nil, "GetPlayer;GameInstance", nil, g)
    pcall(R.release, g)
    if not okP or not p then return nil, "no player: " .. tostring(okP and whyP or p) end
    game.player = p
    return p
end

--- gives V's body dv m/s along (mx, my); true, or nil and why
local function push(mx, my, dv)
    local p, why = playerRef()
    if not p then return nil, why end
    local ok, ev, err = pcall(R.new, "PSMImpulse", { id = "impulse", impulse = { X = mx * dv, Y = my * dv, Z = 0.0, W = 0.0 } })
    if not ok or not ev then return nil, "PSMImpulse: " .. tostring(ok and err or ev) end
    local okQ, _, errQ = pcall(R.call, "entEntity", "QueueEvent", p, ev)
    pcall(R.release, ev)
    if not okQ or errQ then
        letGo()
        return nil, "QueueEvent: " .. tostring(errQ or _)
    end
    return true
end

-- ------------------------------------------------------------------ one ride
local function begin(b, s, t)
    S.ride = { id = b.walkway.id, dir = b.dir, to = b.dir > 0 and b.walkway.far or b.walkway.near, from = b.s, at = t, s0 = b.s, C = {}, n = 0, missed = 0.0, worst = 0.0,
               x = s.position.x, y = s.position.y, pushed = 0.0, gone = 0.0, lastS = b.s, settle = t + 900, stood = 0 }
    S.rides = S.rides + 1
end
local function finish(why)
    local r = S.ride
    if not r then return end
    S.ride = nil
    letGo()
    local sec = (nowMs() - r.at) / 1000.0
    S.last = ("walkway %s to %s: %.1f s, %.0f m (%.1f m/s), %s; miss mean %.2f worst %.2f m/s, the legs pull %.0f m/s2, pushed %.1f m/s in all, %.0f fps%s"):format(
        r.id, tostring(r.to), sec, r.gone, sec > 0 and r.gone / sec or 0, why, r.n > 0 and r.missed / r.n or 0, r.worst, r.C.pull or 0, r.pushed,
        sec > 0 and r.frames and r.frames / sec or 0, r.how and (" -- " .. r.how) or "")
    if sec > 1.5 then log("%s", S.last) end
end

local function nudge(r, b, s, dt, target)
    local T = type(Open77) == "table" and Open77.travel or nil
    if type(T) ~= "table" or type(T.teleport) ~= "function" then
        once("nonudge", "nothing carries a body in this game: no Open77.rtti push and no Open77.travel.teleport; the belts run without carrying")
        return
    end
    local p = s.position
    pcall(T.teleport, p.x + b.mx * target * dt, p.y + b.my * target * dt, p.z, tonumber(s.yaw) or 0.0)
end

--- one frame on a belt
local function carry(b, s, dt, t)
    local r = S.ride
    r.frames = (r.frames or 0) + 1
    r.gone = r.gone + max(0.0, b.s - r.lastS)
    r.lastS = b.s
    local v = type(s.velocity) == "table" and s.velocity or { x = 0, y = 0 }
    local now = (v.x or 0) * b.mx + (v.y or 0) * b.my
    local ox, oy, asks = steps(s)
    local target = W.speedAt(b.s, b.long) + ox * b.mx + oy * b.my
    if r.nudge then
        if not asks then nudge(r, b, s, dt, W.speedAt(b.s, b.long)) end
        return
    end
    local dv = W.push(r.C, target, now, dt, s.grounded ~= false)
    if abs(dv) > 0.005 then
        local ok, why = push(b.mx, b.my, dv)
        if not ok then
            r.nudge, r.how = true, "carried by placing (" .. tostring(why) .. ")"
            once("push", "the push is refused: %s -- a body that stands still is put along instead", tostring(why))
            return
        end
        r.pushed = r.pushed + abs(dv)
    end
    if t > r.settle then
        r.n = r.n + 1
        r.missed = r.missed + abs(target - now)
        r.worst = max(r.worst, abs(target - now))
        -- pushed for a second and still standing: this game's legs do not take the push
        if not asks and now < target * 0.25 and s.grounded ~= false then r.stood = r.stood + dt else r.stood = 0 end
        if r.stood > 1.0 then
            r.nudge, r.how = true, "carried by placing (pushed for a second, the body did not move)"
            once("noeffect", "the pushes do not move the body (%.2f m/s of %.2f): a body that stands still is put along instead", now, target)
        end
    end
end

CreateThread(function()
    if type(W) ~= "table" or #W.list == 0 then
        log("%s: no moving walkways in this layout: off", VERSION)
        return
    end
    local m = 0
    for _, w in ipairs(W.list) do m = m + 2 * w.length end
    local how = type(R) == "table" and type(R.new) == "function" and "the game's own push (PSMImpulse through Open77.rtti)"
        or "placing a body that stands still (no Open77.rtti in this game)"
    S.how = how
    log("%s: %d moving walkways, %.0f m of belt, %.1f to %.1f m/s, keep right; a rider is carried by %s", VERSION, #W.list, m, W.slow, W.fast, how)
    local lastT, dt = nowMs(), 1 / 60
    while true do
        local s = body()
        local p = s and s.position or nil
        local w, far
        if p then w, far = W.nearest(p.x, p.y, p.z) end
        if not w or far > W.NEAR then
            if S.ride then finish("gone from it") end
            Wait(far and far < 200.0 and 200 or 1000)
            lastT = nowMs()
        else
            local t = nowMs()
            dt = dt * 0.8 + max(0.002, min(0.1, (t - lastT) / 1000.0)) * 0.2
            lastT = t
            local able = onFoot(s)
            local b = able and W.belt(w, p.x, p.y, p.z) or nil
            if b and S.ride and (S.ride.id ~= w.id or S.ride.dir ~= b.dir) then finish("onto the other belt") end
            if b then
                if not S.ride then begin(b, s, t) end
                carry(b, s, dt, t)
            else
                if S.ride then finish(able and "off the belt" or "not on foot") end
                -- their own pace on plain floor
                local _, _, asks, how = steps(s)
                local v = type(s.velocity) == "table" and math.sqrt((s.velocity.x or 0) ^ 2 + (s.velocity.y or 0) ^ 2) or 0
                if able and asks and s.grounded ~= false and v > 0.6 and v < 11.0 and how == S.gait then
                    S.held = (S.held or 0) + dt
                    if S.held > 0.7 then PACE[how] = PACE[how] + (v - PACE[how]) * min(1.0, 3.0 * dt) end
                else
                    S.held, S.gait = 0, how
                end
            end
            Wait(0)
        end
    end
end)

if type(AddEventHandler) == "function" then
    AddEventHandler("onClientResourceStop", function(name)
        if type(GetCurrentResourceName) ~= "function" or name == GetCurrentResourceName() then letGo() end
    end)
end
if type(RegisterCommand) == "function" then
    RegisterCommand("cp_walkway_client", function()
        log("%s: %d rides; %s; your pace %.1f walking, %.1f running, %.1f crouched; carried by %s%s", VERSION, S.rides, S.ride and ("on " .. S.ride.id) or "on no belt",
            PACE.walk, PACE.run, PACE.creep, tostring(S.how or "nothing yet"), S.last and ("; last: " .. S.last) or "")
    end, false)
end
S.step = carry
