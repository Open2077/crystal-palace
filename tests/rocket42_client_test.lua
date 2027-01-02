-- crystal_palace client: whole rocket rides as the game draws them (r42: client/rocket.lua with client/ncart_rig.lua,
-- client/clock.lua, client/main.lua and shared/rocket.lua). Run by run_tests.py after harness.lua and shared/station.lua. The
-- stand-in draws a frame in the order Open77 and the game do (r42.1): Open77's tick takes the view's turn on the body as set until
-- the frame before, then the scripts run, then the picture: the body and the props where the scripts have just put them. New props
-- are drawn only after a while and never while the body is moved every frame; an activate is refused while a change of perspective
-- is under way.
-- What is measured is what a player sees: the eye and the look in the cabin as drawn, what the windows show, the veils.
-- ROCKET42_MODE: nil, "nocamera" (a game without scripted cameras), "noprops" (its props refused: no world package),
-- "refused" (the game stops moving the body in flight) or "frames" (an Open77 with framed placements).
local MODE = ROCKET42_MODE
local U0 = 1795900000.25
local body = { x = -3564.8, y = 384.0, z = 32.9 }
local props, nextId = {}, 0
local cams, camSeq = {}, 0
local view = { held = false, active = nil, refusals = 3 }
local puppet, sent, keys, docs, tps, sky, sounds, clips, vfx = { visible = true }, {}, {}, {}, {}, {}, {}, {}, {}
local input = { mx = 0, my = 0, captured = false }
local clockNow = { hour = 15, minute = 20, second = 0, frozen = false }
local frames, refuseTp, lastTp = {}, false, -1e9
local function copy(t) local o = {} for k, v in pairs(t) do o[k] = v end return o end
local drawAfter = 260                                         -- ms until a new prop is drawn (the body standing)
Open77 = {
    time = { monotonic = function() return H.now / 1000 end },
    character = { position = function() return body.x, body.y, body.z end },
    environment = {
        getTime = function() return copy(clockNow) end,
        setTime = function(h, m, s) clockNow.hour, clockNow.minute, clockNow.second = h, m, s sky[#sky + 1] = { h = h, m = m, at = H.now } return true end,
        setTimeFrozen = function(v) clockNow.frozen = v return true end,
        setWeather = function() return true, true end, setWeatherFrozen = function(v) clockNow.wf = v return true end, isWeatherFrozen = function() return clockNow.wf end,
    },
    perspective = {}, input = {
        isDown = function() return false end, isCaptured = function() return input.captured, input.captured end,
        axis = function(a) if a == "mouseDeltaX" then return input.mx elseif a == "mouseDeltaY" then return input.my end return 0.0 end },
    ui = { create = function(o)
        local d = { opts = o, model = {}, visible = o.visible, anims = {} }
        for _, m in pairs(o.models or {}) do for k, v in pairs(m) do d.model[k] = v end end
        function d:merge(name, t) assert(name == "rocket", name) for k, v in pairs(t) do assert(self.model[k] ~= nil, "unknown " .. k) self.model[k] = v end end
        function d:show() self.visible = true end
        function d:hide() self.visible = false end
        function d:onEvent() end
        function d:animate(sel, q) self.anims[#self.anims + 1] = { sel = sel, from = q.from.opacity, to = q.to.opacity, ms = q.duration * 1000, at = H.now } end
        docs[#docs + 1] = d
        return d
    end },
    props = {
        create = function(o)
            if MODE == "noprops" and tostring(o.model):find("custom", 1, true) then return nil, "unknown_model" end
            assert(o.model and o.position and o.position.x == o.position.x)
            nextId = nextId + 1
            local id = tostring(nextId)
            props[id] = { model = o.model, kind = o.kind, light = o.light, born = H.now, stood = 0,
                          set = { x = o.position.x, y = o.position.y, z = o.position.z, yaw = o.yaw or 0.0, pitch = o.pitch or 0.0, roll = o.roll or 0.0 } }
            return id
        end,
        remove = function(id) if not props[id] then return false, "unknown_prop" end props[id] = nil return true end,
        setTransform = function(id, t)
            local p = props[id]
            if not p then return false, "unknown_prop" end
            for _, k in ipairs({ "yaw", "pitch", "roll" }) do assert(type(t[k]) == "number" and t[k] == t[k], k .. " of a transform") end
            p.set = { x = t.position.x, y = t.position.y, z = t.position.z, yaw = t.yaw, pitch = t.pitch, roll = t.roll }
            return true
        end,
        list = function()
            local out = {}
            for id, p in pairs(props) do out[#out + 1] = { id = id, model = p.model, rendered = p.stood >= drawAfter } end
            return out
        end,
    },
    travel = { teleport = function(x, y, z, heading)
        if refuseTp then return false, "body_unavailable" end
        assert(x == x and y == y and z == z and heading == heading and math.abs(x) < 16384 and math.abs(y) < 16384, "a place out of the world")
        tps[#tps + 1] = H.now
        lastTp = H.now
        body.x, body.y, body.z = x, y, z
        return true
    end },
    players = { setLocalPuppetVisible = function(v) puppet.visible = v return true end, freezeRotation = function(v) puppet.turnHeld = v return true end },
    screen = { transition = function() return nil, "screen_unavailable" end },
    sfx = { play = function(ev) sounds[#sounds + 1] = { ev = ev, at = H.now } return #sounds end, stop = function(h) if sounds[h] then sounds[h].stopped = H.now end end },
    vfx = { play = function(name, o) assert(o.position.x == o.position.x) vfx[#vfx + 1] = { name = name, at = H.now, p = o.position, till = H.now + (o.duration or 1) * 1000 } return #vfx end },
}
if MODE == "frames" then Open77.frames = { set = function(name, p) assert(name:find("^[%w_%.:%-]+$") and #name <= 64) frames[name] = copy(p) return true end, clear = function(name) frames[name] = nil return true end } end
if MODE ~= "nocamera" then Open77.camera = {
    create = function(o)
        assert(o.attachTo == 0 and o.rotation.w and o.offset.z, "a camera on the body, turned by a quaternion")
        camSeq = camSeq + 1
        cams[camSeq] = { off = o.offset, rot = o.rotation, fov = o.fov }
        return camSeq
    end,
    setTransform = function(id, a) local c = cams[id] if not c then return false, "invalid_camera_id" end c.off, c.rot = a.position, a.rotation return true end,
    activate = function(id)
        if not cams[id] then return false, "invalid_camera_id" end
        if view.refusals > 0 then view.refusals = view.refusals - 1 return false, "camera_unavailable" end
        view.held, view.active = true, id
        return true
    end,
    deactivate = function() view.held, view.active = false, nil return true end,
    destroy = function(id) cams[id] = nil if view.active == id then view.held, view.active = false, nil end return true end,
    cameras = function() return { held = view.held, activeCamera = view.active } end,
    view = function() return view.eye and { position = copy(view.eye), forward = { x = view.R[1][2], y = view.R[2][2], z = view.R[3][2] } } or nil end,
} end
CrystalPalace.frameMs = 0
H.frameWaits()
function RegisterKeyMapping(cmd, _, key, fn) keys[cmd] = { key = key, fn = fn } return true end
function TriggerServerEvent(name, payload)
    sent[#sent + 1] = { name = name, payload = payload, at = H.now }
    if name == "crystal_palace:clock" then
        SetTimeout(30, function()
            local unix = U0 + H.now / 1000
            SetTimeout(30, function() for _, fn in ipairs(H.net["crystal_palace:clock"] or {}) do fn({ unix = unix, t = payload.t, n = payload.n }) end end)
        end)
    end
    return true
end
CrystalPalace.sound = { play2D = function(f, o) clips[#clips + 1] = { file = f, vol = o.volume, offset = o.offset, at = H.now } return "w" .. #clips end,
    play3D = function(f, at, o) clips[#clips + 1] = { file = f, vol = o.volume, offset = o.offset, at = H.now, pos = at, far = o.maxDistance } return "w" .. #clips end,
    destroy = function(h) local c = clips[tonumber(tostring(h):sub(2))] if c then c.stopped = H.now end end }

-- ---- the test's own turns
local rad, sin, cos, abs, sqrt = math.rad, math.sin, math.cos, math.abs, math.sqrt
local function mul(A, B) local C = {} for i = 1, 3 do C[i] = {} for j = 1, 3 do C[i][j] = A[i][1] * B[1][j] + A[i][2] * B[2][j] + A[i][3] * B[3][j] end end return C end
local function rot(yaw, pitch, roll)
    local a, b, c = rad(yaw or 0), rad(pitch or 0), rad(roll or 0)
    return mul(mul({ { cos(a), -sin(a), 0 }, { sin(a), cos(a), 0 }, { 0, 0, 1 } }, { { 1, 0, 0 }, { 0, cos(b), -sin(b) }, { 0, sin(b), cos(b) } }),
        { { cos(c), 0, sin(c) }, { 0, 1, 0 }, { -sin(c), 0, cos(c) } })
end
local function quat(q)
    local x, y, z, w = q.x, q.y, q.z, q.w
    return { { 1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w) }, { 2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w) },
             { 2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y) } }
end
local function applyT(R, v) return { R[1][1] * v[1] + R[2][1] * v[2] + R[3][1] * v[3], R[1][2] * v[1] + R[2][2] * v[2] + R[3][2] * v[3],
                                     R[1][3] * v[1] + R[2][3] * v[2] + R[3][3] * v[3] } end
local function len(v) return sqrt(v[1] ^ 2 + v[2] ^ 2 + v[3] ^ 2) end

local moved = 0
--- one frame of the game, ms long: Open77's tick (the views as set until now), the scripts, the picture
local function frame(ms)
    local before = #tps
    for _, c in pairs(cams) do c.shown = { off = c.off, rot = c.rot } end
    H.frame(ms)
    moved = #tps > before and moved + 1 or 0
    for _, p in pairs(props) do
        if moved < 3 then p.stood = p.stood + ms end                 -- (a body moved every frame holds new props back)
        p.drawn = p.stood >= drawAfter and copy(p.set) or nil
    end
    local c = view.active and cams[view.active]
    c = c and (c.shown or c)
    if not c then view.eye, view.R = nil, nil return end
    view.eye = { x = body.x + c.off.x, y = body.y + c.off.y, z = body.z + c.off.z }
    view.R = quat(c.rot)
end
local DTS = { 16, 17, 16, 33, 16, 21, 50, 16, 17, 28 }
local fi = 0
local function pass(ms, each) local t1 = H.now + ms while H.now < t1 do fi = fi + 1 frame(DTS[fi % #DTS + 1]) if each then each() end end end
local function byModel(pat) local out = {} for id, p in pairs(props) do if p.model:find(pat, 1, true) then p.id = id out[#out + 1] = p end end return out end
local function lastSent(name) for i = #sent, 1, -1 do if sent[i].name == name then return sent[i] end end end
local function count(t) local n = 0 for _ in pairs(t) do n = n + 1 end return n end
local brakeAt

local SHIP = "ship\\orbital_air.ent"
local T = {}
function T.run()
local RK, L, S = CrystalPalace.rocket, CrystalPalace.layout.rocket, CrystalPalace.rocketClient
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
local function unix() return U0 + H.now / 1000 end
local function deliver(name, msg) for _, fn in ipairs(H.net[name] or {}) do CreateThread(function() fn(msg) end) end end
local rideN = 0
local function start(dir, seat, o)
    o = o or {}
    rideN = rideN + 1
    if dir == "up" then body.x, body.y, body.z = -3564.8, 384.0, 32.9 else body.x, body.y, body.z = -15001.0, 10474.0, 15416.0 end
    pass(1200)
    local T0 = unix() + (o.lead or 20)
    deliver("crystal_palace:rocket:ride", { op = "start", id = rideN, key = dir .. "-" .. rideN, dir = dir, T0 = T0, now = unix(), seat = seat })
    return T0
end
--- how dark, white or glowing the picture is now
local function veilNow()
    local d = docs[1]
    if not d or not d.visible then return 0, 0, 0 end
    local o = { ["#black"] = 0, ["#white"] = 0, ["#glow"] = 0 }
    for _, a in ipairs(d.anims) do o[a.sel] = a.from + (a.to - a.from) * math.min(1, (H.now - a.at) / a.ms) end
    return o["#black"], o["#white"], o["#glow"]
end
--- the cabin as drawn, and the view in it
local function inCabin()
    local c = byModel("shuttle_cabin")[1]
    if not c or not c.drawn or not view.eye then return nil end
    local R = rot(c.drawn.yaw, c.drawn.pitch, c.drawn.roll)
    local e = applyT(R, { view.eye.x - c.drawn.x, view.eye.y - c.drawn.y, view.eye.z - c.drawn.z })
    local f = applyT(R, { view.R[1][2], view.R[2][2], view.R[3][2] })
    local u = applyT(R, { view.R[1][3], view.R[2][3], view.R[3][3] })
    return e, f, u, c.drawn, R
end
local OUT = 0
--- a whole ride from now to t1 (its own time), measured
local function through(T0, t1, seatName, each)
    local _, _, sx, sy = RK.seat(seatName)
    local want = { sx + RK.EYE.x, sy + RK.EYE.y, RK.EYE.z }
    local m = { n = 0, off = 0, turn = 0, partsOff = 0, unveiled = 0, cut = 0, stepMax = 0, dark = 0 }
    local last
    while unix() - T0 < t1 do
        fi = fi + 1
        frame(DTS[fi % #DTS + 1])
        local t = unix() - T0
        local b, w = veilNow()
        local clear = b < 0.98 and w < 0.98
        local e, f, u, c, R = inCabin()
        if e and S.ride and S.ride.view ~= 3 then
            if clear then
                m.n = m.n + 1
                local d = len({ e[1] - want[1], e[2] - want[2], e[3] - want[3] })
                if S.ride.view == 1 then if d > m.off then m.off, m.offAt = d, t end
                m.turn = math.max(m.turn, abs(u[3] - 1) > 0 and math.deg(math.acos(math.max(-1, math.min(1, u[3])))) or 0) end
                -- every part of the cabin where the cabin is: the seats' pivots
                if m.n % 40 == 0 then
                    for _, p in ipairs(byModel("interior_seat_a")) do
                        if p.drawn then
                            local q = applyT(R, { p.drawn.x - c.x, p.drawn.y - c.y, p.drawn.z - c.z })
                            local best = 1e9
                            for _, y in ipairs(L.rows) do for _, x in pairs(L.cols) do best = math.min(best, len({ q[1] - x, q[2] - y, q[3] })) end end
                            m.partsOff = math.max(m.partsOff, best)
                        else m.partsOff = 99 end
                    end
                end
            end
        elseif clear and S.ride and S.ride.view ~= 3 and S.ride.cam then m.unveiled = m.unveiled + 1 m.unveiledAt = m.unveiledAt or t end
        if view.eye and last then
            local st = len({ view.eye.x - last.x, view.eye.y - last.y, view.eye.z - last.z })
            if st > 100 then
                m.cut = m.cut + 1
                -- r45: into the dock, or out of it, with the shades shut: nothing of it can be seen
                local sh = c and byModel("shuttle_shades")[1]
                local shut = sh and sh.drawn and math.abs(applyT(R, { sh.drawn.x - c.x, sh.drawn.y - c.y, sh.drawn.z - c.z })[3]) < 0.005
                if clear and shut then m.berths = (m.berths or 0) + 1
                elseif clear then m.cutSeen = (m.cutSeen or 0) + 1 end
            else m.stepMax = math.max(m.stepMax, st) end
        end
        last = view.eye and copy(view.eye) or nil
        -- r45 (issue #4): the docked cabin's seats and walls never slide through the flying one
        if c and clear then
            local d = sqrt((c.x - L.cabin.x) ^ 2 + (c.y - L.cabin.y) ^ 2 + (c.z - L.cabin.z) ^ 2)
            if d > 0.002 and d < 150 then m.through = (m.through or 0) + 1 end
        end
        if each then each(t, m) end
    end
    return m
end

pass(600)
check("r42 rocket: the start line", H.find("rocket: 0%.45%.0: the ship's way 1%.2%.0: 83 s up, 70 s down; " .. (MODE == "frames" and "riders see each other" or "riders unseen by each other")) ~= nil)

if MODE == "nocamera" or MODE == "noprops" then
    start("up", "5A")
    pass(3000)
    local v = lastSent("crystal_palace:rocket:view")
    check("r42 rocket (" .. MODE .. "): the server told at once that this game cannot fly, and why", v and v.payload.ok == false and v.payload.id == rideN
        and tostring(v.payload.why):find(MODE == "nocamera" and "no scripted cameras" or "the cabin could not be made", 1, true) ~= nil, v and v.payload)
    pass(3000)
    local b, w = veilNow()
    check("r42 rocket (" .. MODE .. "): the picture back, nothing left behind, the body not moved", b == 0 and w == 0 and count(props) == 0 and S.ride == nil and puppet.visible
        and abs(body.x + 3564.8) < 0.01 and docs[1].model.mode == "", { b, w, count(props) })
    check("r42 rocket: no Lua errors", (H.errors or 0) == 0, H.errors)
    return results
end

-- 1. the whole way up from a window seat
local T0 = start("up", "5A")
pass(400)
local b0 = veilNow()
check("r42 rocket up: black while the cabin is made", b0 > 0.98 and S.ride ~= nil and docs[1].model.text == "BOARDING")
pass(3200)
local v = lastSent("crystal_palace:rocket:view")
check("r42 rocket up: aboard (camera_unavailable asked again): the server told; the cabin whole (its shell, shades, two hatch leaves, 44 seats, 5 lights), the ship ready under the ground (r45: its hull, lamps, legs, flames, engines, trail, vapour)",
    v and v.payload.ok == true and #byModel("shuttle_cabin") == 1 and #byModel("shuttle_shades") == 1 and #byModel("shuttle_leaf") == 2 and #byModel("interior_seat_a") == 44
    and #byModel("light") == 5 and #byModel(SHIP) == 1 and #byModel("crystal_palace\\ship") == 7
    and byModel(SHIP)[1].set.z == -3000 and byModel(SHIP)[1].drawn ~= nil and count(props) == 60, { props = count(props), ok = v and v.payload.ok, why = v and v.payload.why })
check("r42 rocket up: the avatar hidden, the mouse not turning the body, the picture clear on the pad", puppet.visible == false and puppet.turnHeld == true and veilNow() == 0)
local e, f, u, cab = inCabin()
check("r42 rocket up: on the mount: 116 m up the ship, lying on the back (the cabin's nose straight up), by the window, looking out of it to the city, a little ahead",
    e and abs(cab.z - (RK.PAD.z + 116.0)) < 0.01 and abs(cab.pitch - 90) < 0.01 and abs(e[1] - 2.6) < 0.01 and f[1] > 0.8 and f[2] > 0.3 and view.R[1][2] > 0.6,
    e and { ez = e[3], fx = f[1], fy = f[2], wx = view.R[1][2], wz = view.R[3][2] })
check("r42 rocket up: the screen: the countdown, the height, the keys", docs[1].model.mode == "ride" and tostring(docs[1].model.left):find("^T%-%d+$") ~= nil and docs[1].model.keys:find("V  VIEW", 1, true) ~= nil
    and docs[1].model.right:find(" m ", 1, true) ~= nil, docs[1].model)
local seen, shadesBad, bigs, winBad, pit0, alts, veiledJump, tpsHeld = {}, 0, {}, 0, nil, {}, 0, 0
local m = through(T0, RK.T1.up + 3, "5A", function(t, m)
    seen[docs[1].model.text] = seen[docs[1].model.text] or t
    if docs[1].model.big ~= "" then bigs[docs[1].model.big] = true end
    local sh, c = byModel("shuttle_shades")[1], byModel("shuttle_cabin")[1]
    if sh and sh.drawn and c.drawn then
        local R = rot(c.drawn.yaw, c.drawn.pitch, c.drawn.roll)
        local q = applyT(R, { sh.drawn.x - c.drawn.x, sh.drawn.y - c.drawn.y, sh.drawn.z - c.drawn.z })
        local d = sqrt((c.drawn.x - L.cabin.x) ^ 2 + (c.drawn.y - L.cabin.y) ^ 2 + (c.drawn.z - L.cabin.z) ^ 2)
        local b, w = veilNow()
        if d < 200 and q[3] > 0.01 then shadesBad = shadesBad + 1 end                     -- by the docked ship: shut
        if d > 420 and q[3] < 1.19 then shadesBad = shadesBad + 1 end                      -- far from it: open
        -- the ship itself never in a window while the view is inside: under the ground, far off
        for _, o in ipairs(byModel("crystal_palace\\ship")) do
            if o.drawn and b < 0.98 and w < 0.98 and not o.model:find("mount_smoke", 1, true) and o.drawn.z > -2900 then winBad = winBad + 1 end
        end
    end
    local J = RK.JUMP.up
    if t > J + 0.3 and t < J + 1.7 then tpsHeld = tpsHeld + (moved > 0 and 1 or 0) end
end)
check(("r42 rocket up: the whole way in the window seat (%d frames): the eye does not leave its place in the cabin as drawn by more than the shaking's (%.4f m), no part of "
    .. "the cabin out of place, the cabin always there"):format(m.n, m.off), m.n > 3500 and m.off < 0.014 and m.partsOff < 0.003 and m.unveiled == 0, m)
check("r42 rocket up: one cut (over the jump), under the veil", m.cut >= 1 and (m.cutSeen or 0) == 0 and m.stepMax < 14, { cut = m.cut, seen = m.cutSeen, step = m.stepMax })
check("r45 rocket up: no seat, wall or lamp of the docked cabin ever comes through the flying one (they are one, or 150 m apart)", (m.through or 0) == 0 and m.berths == 1,
    { through = m.through, berths = m.berths })
check("r42 rocket up: the window shades open in flight, shut near the docked ship; the ship itself never in a window", shadesBad == 0 and winBad == 0, { shadesBad, winBad })
check("r42 rocket up: after the jump the body stands a moment behind the veil (the game brings the palace in)", tpsHeld <= 14, { tpsHeld })
local texts, ok = { "GO FOR LAUNCH", "MAIN ENGINES START", "LIFT-OFF", "MAX Q", "ENGINE CUT-OFF", "FINAL APPROACH", "DOCKING", "DOCKED" }, true
for _, x in ipairs(texts) do if not seen[x] then ok = false end end
check("r42 rocket up: the words in time (lift-off at 0, docked at the end), the last ten seconds large", ok and abs(seen["LIFT-OFF"]) < 0.4 and abs(seen["DOCKED"] - RK.T1.up) < 0.4 and bigs["10"] and bigs["1"],
    { lift = seen["LIFT-OFF"], docked = seen["DOCKED"] })
check("r42 rocket up: the space sky from the jump on (1 o'clock, stopped), the city's until then", clockNow.hour == 1 and clockNow.frozen == true and sky[1] and abs(sky[1].at / 1000 + U0 - T0 - RK.JUMP.up) < 0.3
    and H.find("sky: held for the rocket ride") ~= nil, { sky[1] and (sky[1].at / 1000 + U0 - T0) })
local played = {}
for _, c in ipairs(clips) do played[c.file] = c.at / 1000 + U0 - T0 end
check("r42 rocket up: the sounds: the countdown, the launch, space, the docking, each in its time; the game's own cabin and hatch",
    abs((played["audio/rocket_count.mp3"] or 99) + 10) < 0.3 and abs((played["audio/rocket_launch.mp3"] or 99) + 3.4) < 0.3 and abs((played["audio/rocket_dock.mp3"] or 0) - RK.T1.up + 0.15) < 0.3
    and sounds[1] and sounds[1].ev == "amb_q203_space_shuttle_cockpit" and #sounds >= 3, played)
-- docked: the flown cabin is the docked one
local c = byModel("shuttle_cabin")[1]
local leaves = {}
for _, q in ipairs(byModel("shuttle_leaf")) do leaves[#leaves + 1] = q.set end
check("r42 rocket up: docked: the cabin that flew stands exactly in the docked one, its hatch open (its leaves 4 m apart), its own lights put out for the docked cabin's",
    c and abs(c.set.x - L.cabin.x) < 0.001 and abs(c.set.y - L.cabin.y) < 0.001 and abs(c.set.z - L.cabin.z) < 0.001 and abs(c.set.yaw - 90) < 0.001 and #leaves == 2
    and abs(abs(leaves[1].x - leaves[2].x) - 3.98) < 0.05 and byModel("light")[1].set.z < L.cabin.z - 300, c and { c.set.x, c.set.y, c.set.z, leaves[1].x, leaves[2].x })
check("r42 rocket up: the screen says so: E stands up", docs[1].model.keys:find("E  STAND UP", 1, true) ~= nil and docs[1].model.text == "DOCKED")
keys.cp_rocket.fn()
pass(100)
local st = lastSent("crystal_palace:rocket:stand")
check("r42 rocket up: E asks the server to stand up", st and st.payload.id == rideN)
deliver("crystal_palace:rocket:release", { id = rideN, why = "stood up", text = "THE SKY PORT" })
pass(320)
local bRel = veilNow()
pass(300)
local n1 = #tps
check("r42 rocket up: let go under black: the view back, every prop gone, the avatar and the mouse back", bRel > 0.9 and view.active == nil and count(props) == 0 and puppet.visible == true
    and puppet.turnHeld == false, { bRel, count(props) })
body.x, body.y, body.z = -14990.0, 10440.0, 15416.0
pass(900)
check("r42 rocket up: the body left to the server from then on", #tps == n1)
deliver("crystal_palace:rocket:ride", { op = "end", id = rideN, why = "stood up" })
pass(1500)
check("r42 rocket up: the picture back, the screen away; the space sky stays (on the station)", veilNow() == 0 and docs[1].visible == false and clockNow.hour == 1 and S.ride == nil)
local loops = 0
for _, s in ipairs(sounds) do if s.ev == "amb_q203_space_shuttle_cockpit" and not s.stopped then loops = loops + 1 end end
check("r42 rocket up: the cabin's sound stopped", loops == 0)
if MODE == "frames" then check("r42 rocket: the cabin's frame for its riders let go", next(frames) == nil) end

-- 2. the whole way down, the views and the mouse
T0 = start("down", "4D")
pass(3400)
local e2, f2 = inCabin()
check("r42 rocket down: in the docked cabin, the left window seat, looking to its window; the space sky", e2 and abs(e2[1] + 2.6) < 0.01 and f2[1] < -0.8 and clockNow.hour == 1 and byModel("shuttle_cabin")[1].set.x == L.cabin.x)
if MODE == "frames" then
    local n, p = next(frames)
    check("r42 rocket: the cabin's frame published for its riders, where the cabin is, turned as it", n == RK.frameName("down-" .. rideN) and abs(p.x - L.cabin.x) < 1e-6 and p.yaw == 90 and p.roll ~= nil, { n })
end
local m2 = through(T0, 16, "4D")
check(("r42 rocket down: backing out in the seat: still in the cabin (%.4f m)"):format(m2.off), m2.off < 0.014 and m2.unveiled == 0 and m2.partsOff < 0.003, m2)
-- the mouse: the look turns, the eye stays
local ea, fa = inCabin()
input.mx, input.my = input.mx + 600, input.my - 150
pass(60)
local eb, fb = inCabin()
local ang = math.deg(math.acos(fa[1] * fb[1] + fa[2] * fb[2] + fa[3] * fb[3]))
check("r42 rocket down: the mouse looks round (some 30 degrees to the right, a little up), the eye stays", ang > 20 and ang < 45 and fb[3] > fa[3] and len({ ea[1] - eb[1], ea[2] - eb[2], ea[3] - eb[3] }) < 0.012, { ang = ang })
for _ = 1, 4 do input.mx = input.mx - 1500 pass(60) end
local _, fc = inCabin()
check("r42 rocket down: ... as far as a neck goes", fc ~= nil and S.ride.look.yaw == 165.0, { S.ride.look.yaw })
-- V: the aisle, outside
keys.cp_rocket_view.fn()
pass(60)
local e3, f3 = inCabin()
check("r42 rocket down: V: the aisle: standing at the cabin's back, looking along it, the look straight again", S.ride.view == 2 and abs(e3[1]) < 0.02 and abs(e3[2] + 12.4) < 0.02 and abs(e3[3] - 1.62) < 0.02 and f3[2] > 0.99,
    { e3[1], e3[2], e3[3], f3[2] })
keys.cp_rocket_view.fn()
pass(120)
local o = byModel(SHIP)[1]
local Ro = rot(o.drawn.yaw, o.drawn.pitch, o.drawn.roll)
local mid = { o.drawn.x + 88 * Ro[1][3], o.drawn.y + 88 * Ro[2][3], o.drawn.z + 88 * Ro[3][3] }
local to = { mid[1] - view.eye.x, mid[2] - view.eye.y, mid[3] - view.eye.z }
local dd = len(to)
local dot = (to[1] * view.R[1][2] + to[2] * view.R[2][2] + to[3] * view.R[3][2]) / dd
check("r42 rocket down: V: outside: the whole ship 200 m off, in the middle of the picture as drawn; the palace behind it; the bare cabin out of sight (r45)", S.ride.view == 3 and dd > 180 and dd < 210 and dot > 0.9999
    and byModel("shuttle_cabin")[1].drawn.z == -3000 and byModel("interior_seat_a")[7].drawn.z == -3000
    and ((L.axis.x - view.eye.x) * view.R[1][2] + (L.axis.y - view.eye.y) * view.R[2][2]) > 0, { dd = dd, dot = dot })
local lo = { max = 0, dot = 1, n = 0 }
local vfx0, flamed, brake, legsIn, legsOut = #vfx, false, 0, 0, 0
local orb = { game = 0, ours = 0, none = 0, early = 0 }
local m3 = through(T0, RK.T1.down - 3.0, "4D", function(t)
    local s = byModel(SHIP)[1]
    if t < RK.JUMP.down - 0.2 and s and s.drawn then
        for _, k in ipairs({ "orbital_air_fire", "orbital_air_brake" }) do for _, q in ipairs(byModel(k)) do if q.drawn and q.drawn.z > -2900 then orb.game = orb.game + 1 end end end
        local fl = (byModel("orbital_air_flame")[1] or {}).drawn
        local near = fl and len({ fl.x - s.drawn.x, fl.y - s.drawn.y, fl.z - s.drawn.z }) or 1e9
        if t > RK.OUT.BURN + 2.1 then if near < 2.0 then orb.ours = orb.ours + 1 else orb.none = orb.none + 1 end
        elseif t < RK.OUT.BURN - 0.1 and near < 200 then orb.early = orb.early + 1 end
    end
    local br = byModel("orbital_air_brake")[1]
    if br and br.drawn and s and br.drawn.z == s.drawn.z then brake = brake + 1 brakeAt = brakeAt or t end
    local lg = (byModel("orbital_air_legs")[1] or {}).drawn
    if t < RK.JUMP.down - 0.1 and lg and lg.z > -2900 then legsIn = legsIn + 1 end
    if t > RK.JUMP.down + 0.5 and not (lg and lg.z > 0) then legsOut = legsOut + 1 end
    if S.ride.view == 3 and s and s.drawn and view.eye then
        local R = rot(s.drawn.yaw, s.drawn.pitch, s.drawn.roll)
        local q = { s.drawn.x + 88 * R[1][3] - view.eye.x, s.drawn.y + 88 * R[2][3] - view.eye.y, s.drawn.z + 88 * R[3][3] - view.eye.z }
        local d = len(q)
        local b, w = veilNow()
        if b < 0.98 and w < 0.98 then
            lo.n = lo.n + 1
            lo.max = math.max(lo.max, d)
            lo.dot = math.min(lo.dot, (q[1] * view.R[1][2] + q[2] * view.R[2][2] + q[3] * view.R[3][2]) / d)
            local fl = byModel("orbital_air_flame")[1]
            if fl and fl.drawn and t > RK.T1.down - 15 then
                local g = { fl.drawn.x - s.drawn.x, fl.drawn.y - s.drawn.y, fl.drawn.z - s.drawn.z }
                flamed = flamed or len(g) < 2.0
            end
        end
    end
end)
check(("r42 rocket down: outside all the way down to the mount: the ship held in the picture (%d frames, never more than %.2f degrees off), its engines burning for the landing, smoke"):format(lo.n,
    math.deg(math.acos(math.min(1, lo.dot)))), lo.n > 1500 and lo.dot > 0.9998 and flamed and #vfx > vfx0 + 20 and (m3.cutSeen or 0) == 0, { n = lo.n, dot = lo.dot, flamed = flamed, vfx = #vfx - vfx0, cut = m3.cutSeen })
check("r45 rocket down: the game's landing flames on its engines from the burn on (19 s before the mount), its legs in in space and out over the city, clouds round the mount at the end",
    brake > 200 and brakeAt and abs(brakeAt - (RK.T1.down - 18.5)) < 1.2 and legsIn == 0 and legsOut == 0 and #byModel("mount_smoke") == 1, { brake = brake, at = brakeAt, legsIn = legsIn, legsOut = legsOut,
    clouds = #byModel("mount_smoke") })
check("r45 rocket down: in space the palace's own flames alone stand in the engines, from the burn on (the game's hang straight down there, whichever way the ship lies)",
    orb.game == 0 and orb.ours > 200 and orb.none == 0 and orb.early == 0, orb)
local most, liveNow = 0, 0
for i = 1, #vfx do liveNow = 0 for j = 1, i do if vfx[j].till > vfx[i].at then liveNow = liveNow + 1 end end most = math.max(most, liveNow) end
check("r42 rocket: never more than a fraction of a resource's 192 effects at once", most < 120, { most = most })
check("r42 rocket down: Night City's own sky back at the jump (the hour the shared clock has reached)", clockNow.hour ~= 1 and clockNow.frozen == false, { clockNow.hour })
-- E twice: skip
keys.cp_rocket.fn()
pass(500)
check("r42 rocket down: E once: asks for a second", docs[1].model.keys == "E AGAIN TO SKIP THE FLIGHT")
keys.cp_rocket.fn()
pass(60)
local sk = lastSent("crystal_palace:rocket:skip")
check("r42 rocket down: E twice skips the flight", sk and sk.payload.id == rideN)
pass(5000)
check("r42 rocket down: down on the mount: E steps out", S.ride.arrived ~= nil and docs[1].model.keys:find("E  STEP OUT", 1, true) ~= nil and docs[1].model.text == "TOUCHDOWN")
deliver("crystal_palace:rocket:release", { id = rideN, why = "stepped out" })
pass(400)
deliver("crystal_palace:rocket:ride", { op = "end", id = rideN, why = "stepped out" })
body.x, body.y, body.z = -3576.3, 383.35, 32.1
pass(1600)
check("r42 rocket down: all given back (but the clouds round the mount, which thin out by themselves)", count(props) == 1 and #byModel("mount_smoke") == 1 and view.active == nil and puppet.visible and veilNow() == 0 and docs[1].visible == false and S.ride == nil)

-- 3. r45 (the owner, 2027-01-01: "the shuttle ride is just a box frame and not the actual rocket"): the whole way up looked at from
-- outside: the rocket, its engines, its trail; never the bare cabin (the launches others see: launchpad45_test.lua)
S.view = 3
T0 = start("up", "3D")
pass(3400)
local w3 = { n = 0, bare = 0, legs = 0, noLegs = 0, fire = 0, fireAt = nil, cold = 0, trail = 0, trailAt = nil, spaceTrail = 0, low = 1e9, spaceLegs = 0, apart = 0 }
m = through(T0, RK.JUMP.up + 6, "3D", function(t)
    local b, w = veilNow()
    local s = byModel(SHIP)[1]
    if b < 0.98 and w < 0.98 and s and s.drawn and view.eye then
        w3.n = w3.n + 1
        if (byModel("shuttle_cabin")[1].drawn or {}).z ~= -3000 then w3.bare = w3.bare + 1 end
        local lg, fi, tr = byModel("orbital_air_legs")[1], byModel("orbital_air_fire")[1], nil
        for _, q in ipairs(byModel("orbital_air_trail")) do if q.drawn and (not tr or q.drawn.z > tr.drawn.z) then tr = q end end
        local legs = lg and lg.drawn and lg.drawn.z > -2900
        if t < RK.JUMP.up then if legs then w3.legs = w3.legs + 1 else w3.noLegs = w3.noLegs + 1 end elseif legs and t > RK.JUMP.up + 0.1 then w3.spaceLegs = w3.spaceLegs + 1 end
        if fi and fi.drawn and fi.drawn.z == s.drawn.z then w3.fire = w3.fire + 1 w3.fireAt = w3.fireAt or t elseif t > -1.5 and t < RK.JUMP.up then w3.cold = w3.cold + 1 end
        if tr and tr.drawn and tr.drawn.z > -2900 then if t < RK.JUMP.up + 0.1 then w3.trail = w3.trail + 1 w3.trailAt = w3.trailAt or t else w3.spaceTrail = w3.spaceTrail + 1 end end
        for _, q in ipairs(byModel("crystal_palace\\ship")) do
            if q.drawn and not q.model:find("flame", 1, true) and not q.model:find("mount_smoke", 1, true) and q.drawn.z > -2900
                and len({ q.drawn.x - s.drawn.x, q.drawn.y - s.drawn.y, q.drawn.z - s.drawn.z }) > 0.001 then w3.apart = w3.apart + 1 end
        end
    end
end)
check(("r45 rocket up, from outside: the real rocket all the way (%d frames), never the bare cabin; on its legs, without them in space; every part of it in one place"):format(w3.n),
    w3.n > 1500 and w3.bare == 0 and w3.legs > 1000 and w3.noLegs == 0 and w3.spaceLegs == 0 and w3.apart == 0, w3)
check("r45 rocket up, from outside: the engines burn from two seconds before the lift-off to the clouds, the trail from the ground to the clouds, none in space, clouds round the mount",
    w3.fireAt and w3.fireAt > -3.0 and w3.fireAt < -1.5 and w3.cold == 0 and w3.trail > 800 and w3.trailAt > 3 and w3.trailAt < 9 and w3.spaceTrail == 0 and H.find("ship: clouds round the mount %(the engines start%): on") ~= nil, w3)
check("r45 rocket: what the game drew of the ship is in the log", H.find("ship: flight up%-" .. rideN .. " %(ship %d+%): body drawn after %d+ ms, lamps drawn after %d+ ms, legs drawn") ~= nil
    or H.find("ship: flight up%-" .. rideN .. " %(ship %d+%): body drawn after %d+ ms.*legs drawn") ~= nil)
deliver("crystal_palace:rocket:release", { id = rideN, why = "skipped" })
pass(400)
deliver("crystal_palace:rocket:ride", { op = "end", id = rideN, why = "over" })
body.x, body.y, body.z = -3576.3, 383.35, 32.1
pass(1600)
check("r45 rocket: nothing of the ship left behind but the clouds, which thin out by themselves", count(props) - #byModel("mount_smoke") == 0)
-- a game without the Sky Port's package of this release: the hull of the game's own meshes, said in the log
do
    local real = Open77.props.create
    Open77.props.create = function(o) if tostring(o.model):find("crystal_palace\\ship", 1, true) then return nil, "unknown_model" end return real(o) end
    S.view = 3
    T0 = start("up", "3D")
    pass(5000)
    local hull = byModel("orbital_air_rocket_ext01")
    check("r45 rocket: without the palace's files the hull is made of the game's three meshes, moved with the ship; the log says what is missing", #hull == 3 and hull[1].set.z > 30 and hull[1].set.z == hull[3].set.z
        and S.ride ~= nil and S.ride.cam ~= nil and H.find("ship: .-its own file was not taken %(unknown_model%)") ~= nil, { #hull, hull[1] and hull[1].set.z })
    deliver("crystal_palace:rocket:release", { id = rideN, why = "skipped" })
    pass(400)
    deliver("crystal_palace:rocket:ride", { op = "end", id = rideN, why = "over" })
    body.x, body.y, body.z = -3576.3, 383.35, 32.1
    pass(1600)
    Open77.props.create = real
end
S.view = 1
pass(40000)
CrystalPalace.ship.cloudsStep()
check("r45 rocket: ... and the clouds are away after a while", #byModel("mount_smoke") == 0 and count(props) == 0, { count(props) })

-- 4. the game stops moving the body: the server told
T0 = start("up", "3A")
pass(4000)
refuseTp = true
pass(2000)
local lost = lastSent("crystal_palace:rocket:lost")
check("r42 rocket: this game's moves of the body refused: the server told once, and why", lost and lost.payload.id == rideN and tostring(lost.payload.why):find("body_unavailable", 1, true) ~= nil
    and (function() local n = 0 for _, q in ipairs(sent) do if q.name == "crystal_palace:rocket:lost" then n = n + 1 end end return n end)() == 1, lost and lost.payload)
refuseTp = false
deliver("crystal_palace:rocket:release", { id = rideN, why = "lost" })
pass(500)
-- ... and an end that never comes: never left in the dark
pass(13000)
check("r42 rocket: an end that never comes: the picture back by itself", veilNow() == 0 and S.ride == nil and count(props) == 0)

-- 4b. r42.1 (the owner, 2026-12-30: "im falling down to other seats when i take off in rocket make sure it anchors me to seat",
-- "also make sure the rocket ride is smooth all through"): their own flights' frames -- 40 to 50 a second at the launch, 20 by the
-- palace, a second's hitch over the city and 10 a second after it. The eye stays in its seat whatever the frames do, and the ship
-- comes back to the clock without a surge: no frame's way longer than the ship's speed there asks for
for _, q in ipairs({ { "up", "5A", { 20, 25, 22, 28, 20, 34, 21, 52, 23, 26 } }, { "down", "4D", { 40, 55, 48, 100, 45, 62, 90, 50, 110, 70 } } }) do
    local dir, seat, dts = q[1], q[2], q[3]
    local T4 = start(dir, seat)
    pass(3400)
    local _, _, sx, sy = RK.seat(seat)
    local want = { sx + RK.EYE.x, sy + RK.EYE.y, RK.EYE.z }
    local worst, worstAt, turn, n, surge, surgeAt, i, u0, hitched, way = 0, 0, 0, 0, 0, 0, 0, nil, false, {}
    while unix() - T4 < RK.T1[dir] + 1 do
        i = i + 1
        local t = unix() - T4
        local ms = dts[i % 10 + 1]
        if dir == "down" and t > 52 and not hitched then hitched, ms = true, 1254 end          -- (the owner's: alt-tab, the picture made anew)
        frame(ms)
        local b, w = veilNow()
        local e, f, u, c = inCabin()
        if e and b < 0.98 and w < 0.98 and S.ride and S.ride.view == 1 then
            n = n + 1
            local d = len({ e[1] - want[1], e[2] - want[2], e[3] - want[3] })
            if d > worst then worst, worstAt = d, t end
            u0 = u0 or u
            turn = math.max(turn, math.deg(math.acos(math.max(-1, math.min(1, u[1] * u0[1] + u[2] * u0[2] + u[3] * u0[3])))))
            -- the cabin's speed as drawn, over half a second, against the fastest its way has been in the last seconds
            way[#way + 1] = { x = c.x, y = c.y, z = c.z, at = H.now }
            while way[1] and H.now - way[1].at > 500 do table.remove(way, 1) end
            local a = way[1]
            -- (r45: not across its step into the dock or out of it, behind the shades)
            local u9 = RK.BERTH[dir] and (dir == "up" and RK.T1.up - RK.BERTH.up or RK.BERTH.down) or -99
            if H.now - a.at > 350 and #way > 4 and math.abs(t - u9) > 1.2 then
                local v, vm = len({ c.x - a.x, c.y - a.y, c.z - a.z }) / ((H.now - a.at) / 1000), 0
                for k = 0, 40 do
                    local g, z = RK.at(dir, t - k * 0.125), RK.at(dir, t - k * 0.125 + 0.05)
                    local vv = len({ g.x - z.x, g.y - z.y, g.z - z.z }) / 0.05
                    if vv < 2000 then vm = math.max(vm, vv) end
                end
                if v / (vm + 4.0) > surge then surge, surgeAt = v / (vm + 4.0), t end
            end
        else way = {} end
    end
    check(("r42.1 rocket %s at the owner's own frame rates%s: the eye in its seat in the cabin as drawn, all the way (%d frames: at most %.4f m, the "
        .. "look %.2f degrees)"):format(dir, dir == "down" and " (10 to 25 a second, a hitch of 1.25 s over the city)" or " (20 to 50 a second)", n, worst, turn),
        n > (dir == "up" and 2000 or 600) and worst < 0.014 and turn < 0.5, { at = worstAt })
    check(("r42.1 rocket %s: ...no surge as it catches the clock up: the ship as drawn at most %.2f times as fast as its way is (at %.0f s)")
        :format(dir, surge, surgeAt), surge < 1.2, { surge = surge, at = surgeAt })
    deliver("crystal_palace:rocket:release", { id = rideN, why = dir == "up" and "stood up" or "stepped out" })
    pass(400)
    deliver("crystal_palace:rocket:ride", { op = "end", id = rideN, why = "over" })
    body.x, body.y, body.z = -3576.3, 383.35, 32.1
    pass(1600)
end
do
    -- what the flights say of themselves in the game's log
    local worst, k = 0, 0
    for _, l in ipairs(H.logs) do
        local v = l:match("the drawn eye at most ([%d%.]+) m off its place in the cabin")
        if v then k, worst = k + 1, math.max(worst, tonumber(v)) end
    end
    check(("r42.1 rocket: the flights' own measure in the log (%d lines): the drawn eye at most %.3f m off its place in the cabin"):format(k, worst), k > 20 and worst < 0.02, { k, worst })
end

-- 4c. r45 (issue #4): a slow PC (the owner's laptop on January 1st: 6 frames a second, the game's own loading screen up from half a
-- second after the jump, for 8 s): the ride waits behind its veil, nothing of the approach is missed; a screen that never goes does
-- not hold it for ever; a game that cannot say flies on as before
for _, q in ipairs({ { "a loading screen of 8 s", 8.0, 160 }, { "a loading screen that never goes", 1e9, 90 }, { "a game that cannot say", nil, 90 } }) do
    local jumpAt, T4 = nil, nil
    Open77.screen = { loadingState = function()
        if not q[2] then return nil, "loading_screen_unavailable" end
        local s = jumpAt and (H.now - jumpAt) / 1000 or -1
        return { active = s >= 0.5 and s < q[2] + 0.5, id = "1", revision = 1, kind = "unknown" }
    end }
    T4 = start("up", "5A")
    local _, _, sx, sy = RK.seat("5A")
    local want = { sx + RK.EYE.x, sy + RK.EYE.y, RK.EYE.z }
    local open, back, worst, orbit, docked, gapMax = 0, nil, 0, nil, nil, 0
    while unix() - T4 < RK.T1.up + 16 and not docked do
        frame(q[3])
        local t = unix() - T4
        if S.ride and S.ride.jumped and not jumpAt then jumpAt = H.now end
        local b, w = veilNow()
        local clear = b < 0.98 and w < 0.98
        if jumpAt and not back and H.now - jumpAt > 400 and clear then back = (H.now - jumpAt) / 1000 end
        if jumpAt and clear and q[2] and (H.now - jumpAt) / 1000 > 0.5 and (H.now - jumpAt) / 1000 < math.min(q[2], 13.0) + 0.5 then open = open + 1 end
        local e = inCabin()
        if e and clear and S.ride.view == 1 then worst = math.max(worst, len({ e[1] - want[1], e[2] - want[2], e[3] - want[3] })) end
        if docs[1].model.text == "ENGINE CUT-OFF" and not orbit then orbit = t end
        if docs[1].model.text == "DOCKED" then docked = t end
        if S.ride and S.ride.lag then gapMax = math.max(gapMax, S.ride.lag) end
    end
    local wait = q[2] and math.min(q[2] + 0.5, 14.0) or 2.0
    check(("r45 rocket, %s: %s; the eye in its seat whenever there is a picture"):format(q[1], q[2] and "veiled until the place is there, then the whole approach is seen" or "no wait"),
        open == 0 and back and back > wait - 0.1 and back < wait + 3.2 and worst < 0.014 and orbit and orbit > 32 + wait - 0.5 and (q[2] ~= nil or gapMax < 0.01),
        { open = open, back = back, worst = worst, orbit = orbit, gap = gapMax })
    check(("r45 rocket, %s: docked %.1f s late at most: the wait made up on the way"):format(q[1], docked and docked - RK.T1.up or -1), docked and docked < RK.T1.up + math.max(0.9, gapMax - 2.0) + 0.6, { docked = docked, gap = gapMax })
    deliver("crystal_palace:rocket:release", { id = rideN, why = "stood up" })
    pass(400)
    deliver("crystal_palace:rocket:ride", { op = "end", id = rideN, why = "over" })
    body.x, body.y, body.z = -3576.3, 383.35, 32.1
    pass(1600)
end
-- ... and on the way down (the owner, January 2nd: "some times the shuttle's sfx from the rocket stops"): what sounds after the jump waits with
-- the ride, and is in step with the picture when the engines start and when its legs are on the mount
for _, q in ipairs({ { "a loading screen of 8 s", 8.0 }, { "no loading screen", 0.0 } }) do
    local jumpAt, T4, k0, shown = nil, nil, #clips, nil
    Open77.screen = { loadingState = function()
        local s = jumpAt and (H.now - jumpAt) / 1000 or -1
        return { active = s >= 0.5 and s < q[2] + 0.5, id = "1", revision = 1, kind = "unknown" }
    end }
    T4 = start("down", "5A")
    local off, silent, n = { -1, -1 }, 0, 0
    local function at(t)                     -- the landing's clip that plays now, and its place in the recording
        for k = #clips, k0 + 1, -1 do local c = clips[k] if c.file == "audio/rocket_landing.mp3" and not c.stopped then return c, (c.offset or 0) + (H.now - c.at) / 1000 end end
    end
    while unix() - T4 < RK.T1.down + 24 and off[2] < 0 do
        frame(120)
        if S.ride and S.ride.jumped and not jumpAt then jumpAt = H.now end
        local pt = S.ride and S.ride.pace and S.ride.pace.T
        local b, w = veilNow()
        if jumpAt and not shown and H.now - jumpAt > 900 and b < 0.98 and w < 0.98 then shown = H.now end
        if jumpAt and pt then
            local c, x = at()
            local cue = RK.JUMP.down + 0.5
            if shown and H.now > shown + 300 then n = n + 1 if not c then silent = silent + 1 end end
            for k, m in ipairs({ 11.3, 30.3 }) do if c and pt >= cue + m + 0.3 and off[k] < 0 then off[k] = abs(x - (pt - cue)) end end
        end
    end
    local first
    for k = k0 + 1, #clips do if clips[k].file == "audio/rocket_landing.mp3" then first = first or (clips[k].at - jumpAt) / 1000 end end
    check(("r45 rocket down, %s: the landing is heard from when it is seen (%.1f s after the jump) and in step with it: %.2f s off as the engines start, %.2f s at the mount"):format(q[1], first or -1, off[1], off[2]),
        first and first >= q[2] and first < q[2] + 2.0 and n > 100 and silent == 0 and off[1] >= 0 and off[1] < 0.5 and off[2] >= 0 and off[2] < 0.5, { first = first, silent = silent, n = n })
    deliver("crystal_palace:rocket:release", { id = rideN, why = "stepped out" })
    pass(400)
    deliver("crystal_palace:rocket:ride", { op = "end", id = rideN, why = "over" })
    body.x, body.y, body.z = -3576.3, 383.35, 32.1
    pass(1600)
end
check("r45 rocket: how long the ride waited is in the log", H.find("flight #%d+: the place in orbit is loaded: the ride waited [678]%.%d s") ~= nil
    and H.find("flight #%d+: the place in orbit still loading after 14 s, it goes on: the ride waited 1[0-3]%.%d s") ~= nil)
Open77.screen = nil

-- 5. the view taken by something else: taken back
T0 = start("up", "3A")
pass(4000)
view.held, view.active = false, nil
pass(900)
check("r42 rocket: a view lost to something else is taken back into the ship", view.active ~= nil and H.find("the view was taken back into the ship") ~= nil)
TriggerEvent("onClientResourceStop", "crystal_palace")
pass(200)
check("r42 rocket: the resource stopping gives everything back", count(props) == 0 and view.active == nil and puppet.visible)
H.command("cp_rocket_client", nil, {})
pass(50)
check("r42 rocket: /cp_rocket_client prints the state", H.find("rocket: 0%.45%.0: .-flight%(s%) flown here; props %d+ made, 0 refused") ~= nil)
check("r42 rocket: the flights' lines in the log (every 10 s and as a whole)", H.count("flight #1: the last %d+ s") >= 6 and H.count("flight #1: the whole flight") == 1)
check("r42 rocket: no Lua errors, nothing refused", (H.errors or 0) == 0 and H.find("a frame of the flight failed") == nil and H.find("moving the ship failed") == nil, { H.errors, H.find("failed") and select(2, H.find("failed")) })
return results
end
return T
