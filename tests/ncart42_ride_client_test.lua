-- crystal_palace client: whole NCART rides as the game draws them (r42: client/ncart.lua with client/ncart_rig.lua and
-- shared/ncart.lua). Run by run_tests.py after harness.lua and shared/station.lua. The stand-in is a small engine that draws
-- a frame in the order Open77 and the game do (r42.1): Open77's tick takes the view's place and turn on the body, and the riders'
-- frames, as set until the frame before, then the scripts run, then the picture: the body and the props where the scripts have just
-- put them. What is measured is what a player sees: the view's eye and its axes in the frame of the car as drawn. In a
-- car that runs, turns and climbs they must not move at all -- in the seat, in the aisle, at the front window and standing --
-- and the other riders' frames must sit in the car as drawn; the view behind the train must move evenly.
-- NCART42_MODE: nil (Open77 with framed placements), "noframes" (the owner's Open77 of December: none) or "noself" (a game
-- whose cameras refuse thirdPersonBody).
local L = CrystalPalace.layout
local N = L.ncart
local MODE = NCART42_MODE
local U0 = 1795900000.25
local body = { x = -1400, y = 120, z = 20, yaw = 0 }
local props, nextId = {}, 0
local frames, framesDrawn, frameCalls = {}, {}, { set = 0, clear = 0 }
local cams, camSeq, camOpts = {}, 0, {}
local view = { held = false, active = nil, activations = 0, deactivations = 0 }
local puppet = { visible = true, log = {} }
local tps, sent, keys, docs = {}, {}, {}, {}
local input = { down = {}, mx = 0, my = 0, captured = false }

local function copy(t) local o = {} for k, v in pairs(t) do o[k] = v end return o end
Open77 = {
    time = { monotonic = function() return H.now / 1000 end },
    character = { position = function() return body.x, body.y, body.z end },
    anchors = { create = function() return "card" end, update = function() return true end, remove = function() return true end },
    input = {
        isDown = function(k) return input.down[k] == true end,
        isCaptured = function() return input.captured, input.captured end,
        axis = function(a) if a == "mouseDeltaX" then return input.mx elseif a == "mouseDeltaY" then return input.my end return 0.0 end,
    },
    ui = {
        create = function(o)
            local d = { opts = o, model = {}, visible = o.visible, handlers = {}, anims = {} }
            for _, m in pairs(o.models or {}) do for k, v in pairs(m) do d.model[k] = v end end
            function d:merge(_, t) for k, v in pairs(t) do self.model[k] = v end end
            function d:set(_, k, v) self.model[k] = v end
            function d:show() self.visible = true end
            function d:hide() self.visible = false end
            function d:focus() return true end
            function d:blur() end
            function d:on(kind, fn) self.handlers[kind] = fn end
            function d:onModel() end
            function d:onEvent() end
            function d:scrollTo() end
            function d:animate(sel, o2) self.anims[#self.anims + 1] = { sel = sel, to = o2.to.opacity, at = H.now } end
            docs[#docs + 1] = d
            return d
        end,
    },
    props = {
        create = function(o)
            nextId = nextId + 1
            local id = tostring(nextId)
            props[id] = { model = o.model, scale = o.scale, collision = o.collision, born = H.now,
                          set = { x = o.position.x, y = o.position.y, z = o.position.z, yaw = o.yaw or 0.0, pitch = o.pitch or 0.0 } }
            return id
        end,
        remove = function(id) if not props[id] then return false, "unknown_prop" end props[id] = nil return true end,
        setTransform = function(id, t)
            local p = props[id]
            if not p then return false, "unknown_prop" end
            p.set = { x = t.position.x, y = t.position.y, z = t.position.z, yaw = t.yaw, pitch = t.pitch or 0.0 }
            return true
        end,
        list = function()
            local out = {}
            for id, p in pairs(props) do out[#out + 1] = { id = id, model = p.model, rendered = true } end
            return out
        end,
    },
    travel = { teleport = function(x, y, z, heading)
        tps[#tps + 1] = H.now
        body.x, body.y, body.z, body.yaw = x, y, z, heading
        return true
    end },
    players = {
        setLocalPuppetVisible = function(v) puppet.visible = v puppet.log[#puppet.log + 1] = { v = v, at = H.now } return true end,
        freezeRotation = function() return true end,
    },
    screen = { transition = function() return nil, "screen_unavailable" end },     -- 2.51: Open77 has no transitions there
    camera = {
        create = function(o)
            if MODE == "noself" and o.thirdPersonBody ~= nil then return nil, "invalid_options" end
            camSeq = camSeq + 1
            cams[camSeq] = { attached = o.attachTo == 0, off = o.offset, rot = o.rotation, pos = o.position, body = o.thirdPersonBody }
            camOpts[#camOpts + 1] = o
            return camSeq
        end,
        setTransform = function(id, a, b)
            local c = cams[id]
            if not c then return false, "invalid_camera_id" end
            if c.attached then c.off, c.rot = a.position, a.rotation else c.pos, c.rot = { x = a.x, y = a.y, z = a.z }, b end
            return true
        end,
        detachFrom = function(id) if cams[id] then cams[id].attached = false end return true end,
        activate = function(id) if not cams[id] then return false, "invalid_camera_id" end
            view.held, view.active = true, id view.activations = view.activations + 1 return true end,
        deactivate = function() view.held, view.active = false, nil view.deactivations = view.deactivations + 1 return true end,
        destroy = function(id) cams[id] = nil if view.active == id then view.held, view.active = false, nil end return true end,
        cameras = function() return { held = view.held, holder = view.held and "crystal_palace" or nil, activeCamera = view.active } end,
        view = function()
            return view.eye and { position = copy(view.eye), forward = { x = view.R[1][2], y = view.R[2][2], z = view.R[3][2] } } or nil
        end,
    },
}
if MODE ~= "noframes" then
    Open77.frames = {
        set = function(name, p)
            assert(name:find("^[%w_%.:%-]+$") and #name <= 64, "invalid_frame " .. tostring(name))
            frames[name] = { x = p.x, y = p.y, z = p.z, yaw = p.yaw, pitch = p.pitch or 0.0 }
            frameCalls.set = frameCalls.set + 1
            return true
        end,
        clear = function(name) frames[name] = nil frameCalls.clear = frameCalls.clear + 1 return true end,
    }
end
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

-- ---- the test's own rotations (not the rig's): the game's yaw 0 faces +y, pitch raises the nose, roll about it
local rad, sin, cos = math.rad, math.sin, math.cos
local function mul(A, B)
    local C = {}
    for i = 1, 3 do C[i] = {} for j = 1, 3 do C[i][j] = A[i][1] * B[1][j] + A[i][2] * B[2][j] + A[i][3] * B[3][j] end end
    return C
end
local function rot(yaw, pitch, roll)
    local a, b, c = rad(yaw or 0), rad(pitch or 0), rad(roll or 0)
    local Z = { { cos(a), -sin(a), 0 }, { sin(a), cos(a), 0 }, { 0, 0, 1 } }
    local X = { { 1, 0, 0 }, { 0, cos(b), -sin(b) }, { 0, sin(b), cos(b) } }
    local Y = { { cos(c), 0, sin(c) }, { 0, 1, 0 }, { -sin(c), 0, cos(c) } }
    return mul(mul(Z, X), Y)
end
local function apply(R, v) return { R[1][1] * v[1] + R[1][2] * v[2] + R[1][3] * v[3], R[2][1] * v[1] + R[2][2] * v[2] + R[2][3] * v[3],
                                    R[3][1] * v[1] + R[3][2] * v[2] + R[3][3] * v[3] } end
local function applyT(R, v) return { R[1][1] * v[1] + R[2][1] * v[2] + R[3][1] * v[3], R[1][2] * v[1] + R[2][2] * v[2] + R[3][2] * v[3],
                                     R[1][3] * v[1] + R[2][3] * v[2] + R[3][3] * v[3] } end
local function len(v) return math.sqrt(v[1] ^ 2 + v[2] ^ 2 + v[3] ^ 2) end
local function sub(a, b) return { a[1] - b[1], a[2] - b[2], a[3] - b[3] } end
--- the angle between two axes (degrees)
local function angle(a, b) return math.deg(math.acos(math.max(-1, math.min(1, a[1] * b[1] + a[2] * b[2] + a[3] * b[3])))) end

--- one frame of the game, ms long: the scripts, then the draw
local function frame(ms)
    for k in pairs(framesDrawn) do if not frames[k] then framesDrawn[k] = nil end end
    for k, f in pairs(frames) do framesDrawn[k] = { drawn = copy(f) } end
    for _, c in pairs(cams) do c.shown = { off = c.off, rot = c.rot, pos = c.pos, attached = c.attached } end
    H.frame(ms)
    for _, p in pairs(props) do p.drawn = copy(p.set) end
    local c = view.active and cams[view.active]
    c = c and c.shown
    if not c then view.eye, view.R = nil, nil return end
    if c.attached then
        local B = rot(body.yaw)
        local o = apply(B, { c.off.x, c.off.y, c.off.z })
        view.eye = { x = body.x + o[1], y = body.y + o[2], z = body.z + o[3] }
        view.R = mul(B, rot(c.rot.yaw, c.rot.pitch, c.rot.roll))
    else
        if c.pos then view.eye, view.R = copy(c.pos), rot(c.rot.yaw, c.rot.pitch, c.rot.roll) end      -- (just let go of the body: as it stood)
    end
end
--- ms of the game at a low frame rate, nobody measuring
local function pass(ms) local t1 = H.now + ms while H.now < t1 do frame(math.min(250, t1 - H.now)) end end
local function byModel(pat) local out = {} for id, p in pairs(props) do if p.model:find(pat, 1, true) then p.id = id out[#out + 1] = p end end return out end
local function lastSent(name) for i = #sent, 1, -1 do if sent[i].name == name then return sent[i] end end end

local T = {}
function T.run()
local results = {}
local function check(name, cond, detail)
    if type(detail) == "table" then
        local ks, parts = {}, {}
        for k in pairs(detail) do ks[#ks + 1] = k end
        table.sort(ks, function(a, b) return tostring(a) < tostring(b) end)
        for _, k in ipairs(ks) do parts[#parts + 1] = tostring(k) .. "=" .. tostring(detail[k]) end
        detail = table.concat(parts, ", ")
    end
    results[#results + 1] = { name = name, ok = cond and true or false, detail = detail }
end
local NC, S = CrystalPalace.ncart, CrystalPalace.ncartClient
local function nowT() return U0 + H.now / 1000 - NC.EPOCH end
local function deliver(name, msg) for _, fn in ipairs(H.net[name] or {}) do fn(msg) end end

--- a ride from `from` to `to` begun as the server begins it: the near track's train standing there
local rideN = 0
local function start(from, to, slot, o)
    o = o or {}
    local b = N.stations[from].board
    body.x, body.y, body.z, body.yaw = b.x, b.y, b.z, 0.0
    pass(1200)
    local k, left
    for _ = 1, 4000 do
        k, left = NC.dwellingAt(from, nowT())
        if k == 1 and left > 8 then break end
        pass(500)
    end
    rideN = rideN + 1
    local same = NC.stations[from].line == NC.stations[to].line
    local unit = same and 0 or (NC.units - 1)
    local Tb = nowT()
    local sch = NC.rideSchedule(from, to, k, Tb, unit)
    local side, j = NC.seatSlot(slot or 1)
    local stops = {}
    for _, m in ipairs(sch.marks) do stops[#stops + 1] = { at = m.at, text = m.text, kind = m.kind } end
    local walk = nil
    if o.walk ~= false then walk = {} end
    deliver("crystal_palace:ncart:ride", { op = "start", mode = "train", id = rideN, from = from, to = to, fromName = NC.stations[from].name,
        toName = NC.stations[to].name, line = NC.stations[from].line, toLine = NC.stations[to].line, k = k, Tb = Tb, seconds = sch.T1 - Tb,
        stops = stops, same = sch.same, body = o.body or "client", unit = unit, seat = { u = unit, slot = slot or 1, side = side, j = j },
        seated = o.seated ~= false or nil, showSelf = true, perBench = 3, sync = 1, walk = walk })
    return sch, { u = unit, side = side, j = j }
end
local function seatOk(ok, why) deliver("crystal_palace:ncart:seat", { id = rideN, ok = ok, anim = ok and ("pb-" .. rideN) or nil, why = why }) end
local function finish(why)
    deliver("crystal_palace:ncart:release", { id = rideN, why = why or "arrived", place = true })
    for _ = 1, 25 do frame(33) end
    deliver("crystal_palace:ncart:ride", { op = "end", id = rideN, why = why or "arrived" })
    for _ = 1, 20 do frame(33) end
end
local function press(key) keys[key].fn() end
--- views: 1 a seat, 2 the aisle, 3 the front window, 4 outside
local function toView(v) while (S.ride.view or 1) ~= v do press("cp_ncart_view") end end

--- the car as the game draws it round the view: the interior (from inside); its middle on its floor, its axes
local INT_AHEAD, INT_UP = 0.92, 0.48
local function carDrawn()
    local i = byModel("ue_metro_train_01.ent")[1]
    if not i or not i.drawn then return nil end
    local R = rot(i.drawn.yaw, i.drawn.pitch)
    local back = apply(R, { 0, -INT_AHEAD, -INT_UP })
    return { x = i.drawn.x + back[1], y = i.drawn.y + back[2], z = i.drawn.z + back[3], R = R, down = i.set.z }
end
--- the view in a car's own frame: the eye, its forward and its up
local function inCar(c)
    local e = applyT(c.R, { view.eye.x - c.x, view.eye.y - c.y, view.eye.z - c.z })
    return e, applyT(c.R, { view.R[1][2], view.R[2][2], view.R[3][2] }), applyT(c.R, { view.R[1][3], view.R[2][3], view.R[3][3] })
end

--- a whole ride in one view: how far the eye and its axes move in the car as drawn, how even the view's steps are
local DTS = { 16, 17, 16, 33, 16, 21, 50, 16, 17, 28 }                -- frames of a game at 30..60 fps, uneven
local function rideThrough(sch, v, opts)
    opts = opts or {}
    local m = { n = 0, eyeMax = 0, turnMax = 0, stepMax = 0, jerkMax = 0, otherMax = 0, kinds = {}, pitchMax = 0, jumps = 0, worst = nil,
                far = 0, near = math.huge, lookOff = 0 }
    local ref, refF, refU, lastEye, lastV, lastDt = nil, nil, nil, nil, nil, nil
    local i = 0
    local legWas, cutAt = nil, -1
    while nowT() < (opts.untilT or sch.T1 - 0.2) do
        i = i + 1
        local ms = opts.dt or DTS[i % #DTS + 1]
        frame(ms)
        if opts.each then opts.each(i) end
        local r = S.ride
        if not r or r.off then m.lost = true break end
        local p = r.pose
        if p and view.eye then
            m.kinds[p.kind] = (m.kinds[p.kind] or 0) + 1
            m.pitchMax = math.max(m.pitchMax, math.abs(p.pitch or 0))
            local c = carDrawn()
            if c and v ~= 4 and (opts.settle or 12) < i then
                m.n = m.n + 1
                local e, f, u = inCar(c)
                if opts.at then
                    local want = opts.at()
                    local d = len(sub(e, want))
                    if d > m.eyeMax then m.eyeMax, m.worst = d, p.kind end
                elseif not ref then ref, refF, refU = e, f, u
                else
                    local d = len(sub(e, ref))
                    if d > m.eyeMax then m.eyeMax, m.worst = d, p.kind end
                    m.turnMax = math.max(m.turnMax, angle(f, refF), angle(u, refU))
                end
                m.eye, m.fwd = e, f
            end
            -- the view's own way through the world: its steps and how they change (per second)
            local ve = { view.eye.x, view.eye.y, view.eye.z }
            if lastEye then
                local vv = sub(ve, lastEye)
                for a = 1, 3 do vv[a] = vv[a] / (ms / 1000) end
                local st = len(sub(ve, lastEye))
                m.stepMax = math.max(m.stepMax, st)
                if st > 3.0 then m.jumps = m.jumps + 1 m.jumpAt = m.jumpAt or (p.kind .. " " .. ("%.1f"):format(st)) lastV = nil
                else
                    if lastV and not opts.uneven then m.jerkMax = math.max(m.jerkMax, len(sub(vv, lastV))) end
                    lastV = vv
                end
            end
            lastEye = ve
        end
    end
    return m
end

pass(1000)
check("r42 ride: the start line: the riders " .. (MODE == "noframes" and "unseen by each other (an Open77 without frames)" or "seen in the cars"),
    H.find("ncart: 0%.42%.1: 4 lines, 24 stations; trains as this game's props; the riders " .. (MODE == "noframes"
    and "unseen by each other %(this Open77 has no frames%)" or "seen in the cars %(Open77%.frames%)")) ~= nil)

if MODE == nil then
-- 1. every way from line to line and along each line, in the seat: the eye does not move in the car as drawn
local pairsOf = { { "NC2", "NC5" }, { "NC8", "NC11" }, { "NC15", "NC18" }, { "NC20", "NC23" }, { "NC5", "NC15" }, { "NC2", "NC9" },
                  { "NC3", "NC21" }, { "NC9", "NC4" }, { "NC10", "NC17" }, { "NC12", "NC22" }, { "NC16", "NC1" }, { "NC18", "NC13" },
                  { "NC14", "NC24" }, { "NC20", "NC6" }, { "NC22", "NC8" }, { "NC23", "NC16" } }
local worst, worstTurn, nAll, okAll, climbs, kinds, badAt, lines = 0, 0, 0, true, 0, {}, nil, {}
for n, q in ipairs(pairsOf) do
    local sch, seat = start(q[1], q[2], (n * 5) % 24 + 1)
    frame(16)
    for _ = 1, 40 do frame(16) end
    seatOk(true)
    toView(1)
    local m = rideThrough(sch, 1, { dt = 40 })
    nAll = nAll + m.n
    if m.eyeMax > worst then worst, badAt = m.eyeMax, q[1] .. ">" .. q[2] .. " " .. tostring(m.worst) end
    worstTurn = math.max(worstTurn, m.turnMax)
    climbs = math.max(climbs, m.pitchMax)
    for k, v in pairs(m.kinds) do kinds[k] = (kinds[k] or 0) + v end
    lines[NC.stations[q[1]].line .. NC.stations[q[2]].line] = true
    -- at its seat: over the cushion's edge, seated eyes over the floor
    local want = { seat.side * NC.seatsOf().x, NC.seatY(seat.j), 1.15 + 0.10 }
    if m.lost or m.jumps > 0 or not m.eye or len(sub(m.eye, want)) > 0.002 then okAll = false badAt = badAt .. " | " .. q[1] .. ">" .. q[2] .. " "
        .. tostring(m.jumpAt) .. (m.eye and (" eye %.3f %.3f %.3f"):format(m.eye[1], m.eye[2], m.eye[3]) or "") end
    finish()
end
local nl = 0
for _ in pairs(lines) do nl = nl + 1 end
check(("r42 ride: 16 whole rides (all 12 ways between the lines, one along each), the view in the seat: the eye and the look do "
    .. "not move in the car as the game draws it (%d frames: at most %.4f m and %.3f degrees), climbs of %.1f degrees, the lifts and the "
    .. "changing of ends in them"):format(nAll, worst, worstTurn, climbs), nl == 16 and okAll and worst < 0.002 and worstTurn < 0.02 and nAll > 40000
    and climbs > 4.0 and (kinds.spur or 0) > 1000 and (kinds.lift or 0) > 1000 and (kinds.back or 0) > 500 and (kinds.run or 0) > 1000, badAt)

-- 2. one long ride by the train elevator in each other view, uneven frames (16..50 ms)
local sch, seat = start("NC5", "NC15", 3)
for _ = 1, 40 do frame(16) end
seatOk(true)
for _ = 1, 40 do frame(16) end
toView(2)
frame(16) frame(16)
check("r42 ride: the rider's own body seen from the aisle, sitting in its seat (not in the seat's own view, whose eyes it has)",
    puppet.visible == true and cams[view.active].body == true)
local m = rideThrough(sch, 2)
check(("r42 ride: the aisle: the eye still in the car all the way (at most %.4f m, %.3f degrees)"):format(m.eyeMax, m.turnMax),
    not m.lost and m.jumps == 0 and m.eyeMax < 0.002 and m.turnMax < 0.02 and m.n > 4000, m)
-- ... and it looks at the rider's own seat, from inside the car
local sx, sy = seat.side * 1.47, NC.seatY(seat.j)
local look = { sx - m.eye[1], sy - m.eye[2], 0 }
local ln = math.sqrt(look[1] ^ 2 + look[2] ^ 2)
check("r42 ride: ...standing in the aisle inside the car, turned to the rider's own seat", math.abs(m.eye[1]) < 0.9 and math.abs(m.eye[2]) < 9.0
    and (m.fwd[1] * look[1] + m.fwd[2] * look[2]) / ln > 0.97, { x = m.eye[1], y = m.eye[2], f1 = m.fwd[1], f2 = m.fwd[2] })
finish()

-- 2b. the mouse looks round in the seat: the look turns with it, the eye stays; V's next view starts straight on
do
    local sch2, seat2 = start("NC2", "NC5", 5)
    for _ = 1, 40 do frame(16) end
    seatOk(true)
    toView(1)
    for _ = 1, 30 do frame(16) end
    local e0, f0 = inCar(carDrawn())
    for _ = 1, 10 do input.mx, input.my = input.mx + 60, input.my - 20 frame(16) end
    frame(16)
    local e1, f1 = inCar(carDrawn())
    local a01 = angle(f0, f1)
    check(("r42 ride: the mouse looks round from the seat (%.0f degrees), the eye stays in its place"):format(a01), a01 > 20 and a01 < 45 and f1[3] > f0[3] + 0.05 and len(sub(e0, e1)) < 0.002
        and H.find("looking round by the mouse") ~= nil, { turned = a01, eye = len(sub(e0, e1)) })
    input.captured = true
    for _ = 1, 5 do input.mx = input.mx + 200 frame(16) end
    input.captured = false
    for _ = 1, 3 do frame(16) end
    local _, f2 = inCar(carDrawn())
    check("r42 ride: ... not while chat or a menu has the mouse, nor saved up for after it", angle(f1, f2) < 0.05, { angle(f1, f2) })
    press("cp_ncart_view")
    for _ = 1, 4 do frame(16) end
    check("r42 ride: ... V: the next view straight on", S.ride.look.yaw == 0.0 and S.ride.look.up == 0.0)
    toView(1)
    finish()
end

-- 3. the front window: at the train's head, its cuts under black, the walk to the other end in the train elevator
sch, seat = start("NC5", "NC15", 4)
for _ = 1, 40 do frame(16) end
seatOk(true)
toView(3)
local offHead, offOwn, nHead, nOwn, cuts, dark, cutsDark = 0, 0, 0, 0, 0, false, 0
local lastEye, maxGlide, ends = nil, 0, {}
local d = docs[1]
local function black()                                         -- is NCART's own veil over the screen now?
    local a = nil
    for i = #d.anims, 1, -1 do if d.anims[i].sel == "#veil" then a = d.anims[i] break end end
    return a ~= nil and a.to == 1 and H.now >= a.at + 120
end
m = rideThrough(sch, 3, { each = function(i)
    local r = S.ride
    if not (r and r.pose and view.eye) or i < 12 then return end
    local e = { view.eye.x, view.eye.y, view.eye.z }
    if lastEye then
        local st = len(sub(e, lastEye))
        if st > 3.0 then
            cuts = cuts + 1
            if black() then cutsDark = cutsDark + 1 end
        end
    end
    lastEye = e
    if r.window == "head" and r.windowWas == "head" then
        -- at the nose of the train's first car as drawn: the shell's parts of unit 0
        local t = S.trains[r.trainKey]
        for _, q in ipairs(t and t.ids or {}) do
            local pr = q.u == 0 and props[q.id]
            if pr and pr.drawn and pr.drawn.z > r.pose.z - 5 then
                local R = rot(pr.drawn.yaw, pr.drawn.pitch)
                local v = applyT(R, sub(e, { pr.drawn.x, pr.drawn.y, pr.drawn.z }))
                nHead = nHead + 1
                r.t42 = r.t42 or v
                offHead = math.max(offHead, len(sub(v, r.t42)))
                break
            end
        end
    elseif r.window == "own" and r.windowWas == "own" then
        local c = carDrawn()
        if c then
            local v, f = inCar(c)
            nOwn = nOwn + 1
            offOwn = math.max(offOwn, math.abs(v[1]))
            local where = v[2] > 9.0 and f[2] > 0.99 and "nose, ahead" or v[2] < -9.0 and f[2] < -0.99 and "tail, back" or nil
            if where and ends[#ends] ~= where then ends[#ends + 1] = where end
            if math.abs(v[2]) > 9.7 or v[3] < 1.5 or v[3] > 2.3 then offOwn = 99 end
        end
    end
    r.windowWas = r.window
end })
check(("r42 ride: the front window: at the nose of the train's first car as drawn, still (%d frames, at most %.4f m off)"):format(nHead, offHead),
    nHead > 300 and offHead < 0.002, { n = nHead, off = offHead })
check("r42 ride: ...in its own car once that runs alone: ahead at its nose up the spur, through the car to its other end in the train "
    .. "elevator (it then runs tail first), back to the nose as the driver changes ends; always inside the car, in its middle",
    not m.lost and table.concat(ends, "; ") == "nose, ahead; tail, back; nose, ahead" and offOwn < 0.002 and nOwn > 2000,
    { ends = table.concat(ends, "; "), off = offOwn, n = nOwn })
check("r42 ride: ...every cut of the view (from the train's head into the car, and onto the train it couples to) under black", cuts >= 1
    and cuts == cutsDark, { cuts = cuts, dark = cutsDark, join = sch.join })
finish()

-- 4. outside: on the rails behind the train, even steps, the car always in the picture
sch = start("NC5", "NC15", 5)
for _ = 1, 40 do frame(16) end
seatOk(true)
toView(4)
frame(16) frame(16)
local minD, maxD, offLook, onRail = math.huge, 0, 0, 0
m = rideThrough(sch, 4, { dt = 33, each = function(i)
    local r = S.ride
    if not (r and r.pose and view.eye) or i < 12 then return end
    local p = r.pose
    if p.link or p.unit == NC.units - 1 then
        local dx, dy, dz = p.x - view.eye.x, p.y - view.eye.y, p.z + 1.6 - view.eye.z
        local dd = math.sqrt(dx * dx + dy * dy + dz * dz)
        minD, maxD = math.min(minD, dd), math.max(maxD, dd)
        offLook = math.max(offLook, angle({ dx / dd, dy / dd, dz / dd }, { view.R[1][2], view.R[2][2], view.R[3][2] }))
    end
end })
check(("r42 ride: outside: no jump all the way through the train elevator, even steps (the view's speed changes by at most %.2f m/s "
    .. "in a frame of 33 ms), the car %.1f to %.1f m ahead, at most %.0f degrees off the middle of the picture"):format(m.jerkMax, minD, maxD, offLook),
    not m.lost and m.jumps == 0 and m.jerkMax < 1.2 and minD > 8.0 and maxD < 26.0 and offLook < 32.0, { jumps = m.jumps, at = m.jumpAt, jerk = m.jerkMax })
finish()

-- 5. the car is never drawn twice: from inside its interior and not its outside, from outside its outside and not its
-- interior; the car that left its train is gone from it
sch = start("NC5", "NC15", 6)
for _ = 1, 40 do frame(16) end
seatOk(true)
local both, none, stay, seenIn, seenOut, sawLeft = 0, 0, 0, 0, 0, false
local vNow, nextV = 1, 0
rideThrough(sch, 4, { dt = 50, each = function(i)
    local r = S.ride
    if not (r and r.pose) or i < 12 then return end
    if i % 160 == 0 then press("cp_ncart_view") nextV = i + 3 end
    if i <= nextV then return end
    local p = r.pose
    local inside = (r.view or 1) ~= 4
    local int = byModel("ue_metro_train_01.ent")[1]
    local intHere = int and math.abs(int.set.z - p.z) < 5.0
    local shells, unit = 0, 0
    for _, q in ipairs(byModel("public_train_a")) do
        if math.abs(q.set.z - p.z) < 5.0 and math.sqrt((q.set.x - p.x) ^ 2 + (q.set.y - p.y) ^ 2) < 8.0 then shells = shells + 1 end
    end
    if intHere and shells > 0 then both = both + 1 end
    if not intHere and shells < 3 then none = none + 1 end
    if inside and intHere then seenIn = seenIn + 1 elseif not inside and shells == 3 then seenOut = seenOut + 1 end
    if p.link then
        sawLeft = true
        local t = S.trains[r.trainKey]
        for _, q in ipairs(t and t.ids or {}) do if q.u == NC.units - 1 and props[q.id].set.z > NC.lines.PL.z - 100 then stay = stay + 1 end end
    end
end })
check("r42 ride: the rider's car drawn once: inside view = its interior, outside view = its outside, never both, never neither; its "
    .. "place in the train it left stays empty", both == 0 and none == 0 and stay == 0 and sawLeft and seenIn > 500 and seenOut > 200,
    { both = both, none = none, stay = stay, seenIn = seenIn, seenOut = seenOut })
finish()

-- 6. standing up (G): the rider walks in the car, the eye where the walk says and nowhere else, all the way
sch, seat = start("NC5", "NC15", 1)
for _ = 1, 40 do frame(16) end
seatOk(true)
for _ = 1, 40 do frame(16) end
press("cp_ncart_stand")
frame(16) frame(16) frame(16)
local up = lastSent("crystal_palace:ncart:stand")
check("r42 ride: G: up in the aisle by the seat, the server told (where, which way), the strip says how to sit down", up and up.payload.up == true
    and up.payload.id == rideN and math.abs(up.payload.y - NC.seatY(seat.j)) < 1.0 and math.abs(up.payload.x) <= NC.WALK.bayX and
    d.model.keys:find("^W A S D  WALK     MOUSE  LOOK     G  SIT DOWN     E E  SKIP TO ") ~= nil and puppet.visible == false, d.model.keys)
local viewWas = S.ride.view
press("cp_ncart_view")
check("r42 ride: ...V keeps the view while up (said in the log)", S.ride.view == viewWas and H.find("ride #%d+: V: sit down first %(G%)") ~= nil)
local seenY, seenX, outAt = { math.huge, -math.huge }, 0, 0
local keysAt = { "W", "D", "S", "A" }
m = rideThrough(sch, 1, { at = function()
    local w = S.ride.walkShown or S.ride.walkPrev or S.ride.walk        -- (the walker's place told a frame ago: what the view shows now)
    return { w.x, w.y, 1.62 + 0.10 }
end, each = function(i)
    local r = S.ride
    if not (r and r.walk) then return end
    -- W, D, S, A by turns, the mouse turning now and then
    input.down = {}
    local phase = math.floor(i / 90) % 6
    if phase < 4 then input.down[keysAt[phase + 1]] = true input.down.SHIFT = (math.floor(i / 540) % 2 == 1) end
    if phase == 4 then input.mx = input.mx + 14 input.my = input.my - 3 end
    if phase == 5 then input.my = input.my + 3 end
    seenY[1], seenY[2] = math.min(seenY[1], r.walk.y), math.max(seenY[2], r.walk.y)
    seenX = math.max(seenX, math.abs(r.walk.x))
    local cx, cy = NC.walkClamp(r.walk.x, r.walk.y)
    if math.abs(cx - r.walk.x) + math.abs(cy - r.walk.y) > 1e-6 then outAt = outAt + 1 end
    r.walkShown, r.walkPrev = r.walkPrev, { x = r.walk.x, y = r.walk.y }
end })
input.down = {}
local toldSpots = 0
for _, e in ipairs(sent) do if e.name == "crystal_palace:ncart:stand" and e.payload.id == rideN then toldSpots = toldSpots + 1 end end
check(("r42 ride: walking about the running car the whole way: the eye at the walker's own place in the car as drawn (at most %.3f m), "
    .. "on its floor, never off it (%.1f m of its length walked)"):format(m.eyeMax, seenY[2] - seenY[1]), not m.lost and m.jumps == 0
    and m.eyeMax < 0.003 and outAt == 0 and seenY[2] - seenY[1] > 6.0, { eye = m.eyeMax, out = outAt, x = seenX, y0 = seenY[1], y1 = seenY[2], jumps = m.jumpAt })
check("r42 ride: ...the server told each time they stop somewhere else (not every step)", toldSpots > 3 and toldSpots < 120, toldSpots)
press("cp_ncart_stand")
frame(16) frame(16) frame(16)
local dn = lastSent("crystal_palace:ncart:stand")
check("r42 ride: G again: seated (the server told), the walk's measures in the log", dn.payload.up == false and S.ride.standing == false and
    H.find("ride #%d+: walking while up %(%d+ s%): %d+%.%d m in %d+ step%(s%) %(W A S D%)") ~= nil)
-- the pose the others see changes at the next stop only: until the server says it is the seat again, this game does not show the
-- rider's own body in the views off the seat (it would stand in the aisle there)
deliver("crystal_palace:ncart:seat", { id = rideN, ok = true, again = true, anim = "stand-1", standing = true })
toView(2)
frame(16)
local upSeen = puppet.visible
deliver("crystal_palace:ncart:seat", { id = rideN, ok = true, again = true, anim = "seat-2" })
frame(16)
check("r42 ride: ...the server's word on the pose the others see: standing -- the own body off the screen; the seat again -- shown in it "
    .. "(logged)", upSeen == false and puppet.visible == true and S.ride.seatAnim == "seat-2" and H.find("seen by the others standing in the car "
    .. "%(stand%-1%)") ~= nil and H.find("seen by the others in the seat %(seat%-2%)") ~= nil, { upSeen, puppet.visible })
finish()

-- 7. the other riders: each game puts its cars' frames in the same moment as their props
sch = start("NC2", "NC5", 1)
for _ = 1, 40 do frame(16) end
seatOk(true)
local mine = "car:PL1:0"
local offF, nF, offO, nO = 0, 0, 0, 0
local refF, refO = nil, nil
deliver("crystal_palace:ncart:cars", { cars = { { key = "PL-NC15-1", line = "PL", k = 1, u = 1, till = nowT() + 30.0 } } })
local tillT = nowT() + 30.0
local rideOn, rideAway = 0, 0
rideThrough(sch, 1, { each = function(i)
    local r = S.ride
    local c = carDrawn()
    if not (r and r.pose and c) or i < 12 then return end
    local f = framesDrawn[mine]
    if f and f.drawn then
        local v = applyT(c.R, { f.drawn.x - c.x, f.drawn.y - c.y, f.drawn.z - c.z })
        refF = refF or v
        nF, offF = nF + 1, math.max(offF, len(sub(v, refF)), math.abs(((f.drawn.yaw - math.deg(math.atan(c.R[2][1], c.R[1][1]))) + 180) % 360 - 180) * 0.1)
    end
    -- the car behind: its frame in its shell as drawn
    local t, fo = S.trains.PL1, framesDrawn["car:PL1:1"]
    for _, q in ipairs(t and t.ids or {}) do
        local pr = q.u == 1 and props[q.id]
        if pr and pr.drawn and fo and fo.drawn then
            local R = rot(pr.drawn.yaw, pr.drawn.pitch)
            local v = applyT(R, sub({ fo.drawn.x, fo.drawn.y, fo.drawn.z }, { pr.drawn.x, pr.drawn.y, pr.drawn.z }))
            refO = refO or v
            nO, offO = nO + 1, math.max(offO, len(sub(v, refO)))
            break
        end
    end
    local g = frames["ride:PL-NC15-1"]
    if nowT() < tillT - 0.1 then
        local o = frames["car:PL1:1"]
        if g and o and math.abs(g.x - o.x) + math.abs(g.y - o.y) + math.abs(g.z - o.z) < 1e-6 then rideOn = rideOn + 1 end
    elseif nowT() > tillT + 0.2 and g and g.z < NC.lines.PL.z - 250 then rideAway = rideAway + 1 end
end })
check(("r42 ride: the riders of this car, and of the next, sit in the cars as drawn: their frames never move in them (%d and %d frames: "
    .. "at most %.4f and %.4f m)"):format(nF, nO, offF, offO), nF > 1000 and nO > 1000 and offF < 0.002 and offO < 0.002 and refF[3] > 0.09 and refF[3] < 0.11,
    { f3 = refF and refF[3], off = offF, offO = offO })
check("r42 ride: a rider bound for another line: in the train's last car until that car leaves the train, then nowhere to be seen here "
    .. "(their frame 300 m down, never cleared: cleared, the game would show the body gliding along the rails)", rideOn > 300 and rideAway > 300,
    { on = rideOn, away = rideAway })
finish()
deliver("crystal_palace:ncart:cars", { cars = {} })
check("r42 ride: ...and their frame cleared when their ride is over", frames["ride:PL-NC15-1"] == nil)
-- the rider's own car leaves the train: those who stay in the train's car of that number go from sight, those who come along stay
sch = start("NC5", "NC15", 2)
for _ = 1, 40 do frame(16) end
local own, okOwn, gone, nLeft = NC.rideName(sch.key), true, 0, 0
rideThrough(sch, 1, { dt = 50, each = function(i)
    local r = S.ride
    if not (r and r.pose) or i < 12 then return end
    local f, c = framesDrawn[own], carDrawn()
    if not (f and f.drawn and c) or len({ f.drawn.x - c.x, f.drawn.y - c.y, f.drawn.z - c.z }) > 0.2 then okOwn = false end
    if r.pose.link then
        nLeft = nLeft + 1
        local q = frames["car:PL1:1"]
        if q == nil or q.z < NC.lines.PL.z - 250 then gone = gone + 1 end        -- (told: drawn a frame later)
    end
end })
check("r42 ride: by the train elevator: the riders of the same car stay in it all the way; those of the train it left are out of sight",
    okOwn and nLeft > 500 and gone >= nLeft - 1, { own = okOwn, left = nLeft, gone = gone })
finish()

-- 8. black over the start and the end (this Open77 has no screen transitions)
local a0 = #d.anims
sch = start("NC2", "NC5", 1)
local startBlack = false
for i = a0 + 1, #d.anims do if d.anims[i].sel == "#veil" and d.anims[i].to == 1 then startBlack = true end end
for _ = 1, 60 do frame(16) end
check("r42 ride: black over the start until the view is in the car, then it goes", startBlack and view.held and not black() and d.visible, #d.anims)
for _ = 1, 100 do frame(33) end
deliver("crystal_palace:ncart:release", { id = rideN, why = "arrived", place = true })
local held, bareCut = 0, view.held
for _ = 1, 130 do                                              -- the server takes 4.3 s to set the body down
    frame(33)
    if black() then held = held + 1 end
    if not view.held and not black() then bareCut = "bare" end
end
deliver("crystal_palace:ncart:ride", { op = "end", id = rideN, why = "arrived" })
frame(33)
local stillUp = d.visible
for _ = 1, 30 do frame(33) end
check("r42 ride: black at the end from before the view lets go until the server has set the rider down (4.3 s here), then it clears",
    held > 115 and bareCut ~= "bare" and stillUp and not black() and not d.visible, { held = held, cut = tostring(bareCut) })
check("r42 ride: after the ride: the avatar seen, no camera, no car of the ride's own left", puppet.visible == true and next(cams) == nil
    and #byModel("ue_metro") == 0)
end

if MODE == "noframes" then
    local sch = start("NC5", "NC15", 3)
    for _ = 1, 40 do frame(16) end
    seatOk(false, "this server's Open77 has no framed placements")
    for _ = 1, 40 do frame(16) end
    toView(2)
    frame(16)
    check("r42 ride (no frames): the rider's own body hidden all ride (no seat to show it in), said in the log", puppet.visible == false and
        cams[view.active].body == nil and H.find("ride #1: not seen by the others for the ride: this server's Open77 has no framed placements") ~= nil)
    local m = rideThrough(sch, 2, { dt = 40 })
    check(("r42 ride (no frames): the view still in the car all the way all the same (at most %.4f m)"):format(m.eyeMax), not m.lost and m.jumps == 0
        and m.eyeMax < 0.002 and m.n > 2000, m)
    press("cp_ncart_stand")
    frame(16)
    check("r42 ride (no frames): G stands up all the same", S.ride.standing == true)
    finish()
    check("r42 ride (no frames): the ride's end while standing: sat down first, all given back", S.ride == nil and next(cams) == nil and puppet.visible == true)
end

if MODE == "noself" then
    local sch = start("NC5", "NC15", 3)
    for _ = 1, 40 do frame(16) end
    seatOk(true)
    for _ = 1, 60 do frame(16) end
    toView(2)
    frame(16)
    check("r42 ride (a game that cannot draw the rider's own body): the view without it, the body hidden here", view.held and
        cams[view.active].body == nil and puppet.visible == false and S.ride.selfFailed == true)
    local m = rideThrough(sch, 2, { dt = 40, untilT = nowT() + 20 })
    check("r42 ride (a game that cannot draw the rider's own body): ...still in the car", m.eyeMax < 0.002 and not m.lost, m)
    -- the server's word mid-walk: it moves the body from now on: sat down, the view into the world
    press("cp_ncart_stand")
    frame(16)
    deliver("crystal_palace:ncart:body", { id = rideN, mode = "server", why = "the body was 60 m from the car 3 times in a row" })
    frame(16) frame(16)
    check("r42 ride: the server takes the body over while the rider is up: sat down, the view goes on in the world", S.ride.standing == false and
        view.held and not cams[view.active].attached and H.find("sat down again %(the server moves the body%)") ~= nil)
    press("cp_ncart_stand")
    check("r42 ride: ...and G says why it cannot stand up now", S.ride.standing ~= true and H.find("standing up needs this game to move the body") ~= nil)
    finish()
end
check("r42 ride: no Lua errors", (H.errors or 0) == 0, H.errors)
return results
end

return T
