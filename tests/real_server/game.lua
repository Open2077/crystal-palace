-- One player's game for the end-to-end rides on the real server: harness.lua's scheduler and an engine that draws a frame in the
-- order Open77 and the game do (r42.1): Open77's tick takes the view's place and turn as set until the frame before, the scripts
-- run, then the picture -- the body and the props where the scripts have just put them; new props drawn after a while, never
-- while the body is moved every frame. What the scripts send goes to E.out (the driver takes it to the server); what the server
-- sends comes in through E.net. Everything is recorded; nothing here answers for the server.
E = { out = {}, keys = {}, docs = {}, cards = {}, notes = {}, tps = 0, sounds = {}, errors = 0 }
local body = { x = 0.0, y = 0.0, z = 0.0, yaw = 0.0 }
local props, nextId = {}, 0
local cams, camSeq = {}, 0
local view = { held = false, active = nil, refusals = 2 }
local puppet = { visible = true }
local input = { mx = 0, my = 0, captured = false, down = {} }
local clockNow = { hour = 15, minute = 20, second = 0, frozen = false }
E.body, E.props, E.view, E.puppet, E.input, E.clock = body, props, view, puppet, input, clockNow
local function copy(t) local o = {} for k, v in pairs(t) do o[k] = v end return o end
local drawAfter = 260
local lastTpFrame, frameNo, moved = -10, 0, 0

function H.fail(where, err) E.errors = E.errors + 1 E.lastError = tostring(where) .. ": " .. tostring(err) end
Open77 = {
    time = { monotonic = function() return H.now / 1000 end },
    character = { position = function() return body.x, body.y, body.z end, yaw = function() return body.yaw end },
    environment = {
        getTime = function() return copy(clockNow) end,
        setTime = function(h, m, s) clockNow.hour, clockNow.minute, clockNow.second = h, m, s return true end,
        setTimeFrozen = function(v) clockNow.frozen = v return true end,
        setWeather = function() return true, true end, setWeatherFrozen = function(v) clockNow.wf = v return true end,
        isWeatherFrozen = function() return clockNow.wf end,
    },
    anchors = {
        create = function(o) local id = "card" .. (#E.cards + 1) E.cards[#E.cards + 1] = { id = id, o = o } return id end,
        update = function() return true end, remove = function(id) for _, c in ipairs(E.cards) do if c.id == id then c.gone = true end end return true end },
    input = {
        isDown = function(k) return input.down[k] == true end, isCaptured = function() return input.captured, input.captured end,
        setActionBlocked = function() return true end,
        axis = function(a) if a == "mouseDeltaX" then return input.mx elseif a == "mouseDeltaY" then return input.my end return 0.0 end },
    ui = { create = function(o)
        local d = { opts = o, model = {}, visible = o.visible, handlers = {}, anims = {} }
        for _, m in pairs(o.models or {}) do for k, v in pairs(m) do d.model[k] = v end end
        function d:merge(_, t) for k, v in pairs(t) do self.model[k] = v end end
        function d:set(_, k, v) self.model[k] = v end
        function d:show() self.visible = true end
        function d:hide() self.visible = false end
        function d:focus() self.focused = true return true end
        function d:blur() self.focused = false end
        function d:on(kind, fn) self.handlers[kind] = fn end
        function d:onModel() end
        function d:onEvent() end
        function d:scrollTo() end
        function d:destroy() self.visible = false self.gone = true end
        function d:animate(sel, q) self.anims[#self.anims + 1] = { sel = sel, from = q.from and q.from.opacity or 0, to = q.to and q.to.opacity or 0, ms = (q.duration or 0) * 1000, at = H.now } end
        E.docs[#E.docs + 1] = d
        return d
    end },
    props = {
        create = function(o)
            assert(o.model and o.position and o.position.x == o.position.x, "props.create")
            local n = 0 for _ in pairs(props) do n = n + 1 end
            if n >= 256 then return nil, "prop_limit" end
            nextId = nextId + 1
            local id = tostring(nextId)
            props[id] = { model = o.model, scale = o.scale, born = H.now, stood = 0,
                          set = { x = o.position.x, y = o.position.y, z = o.position.z, yaw = o.yaw or 0.0, pitch = o.pitch or 0.0, roll = o.roll or 0.0 } }
            return id
        end,
        remove = function(id) if not props[id] then return false, "unknown_prop" end props[id] = nil return true end,
        setTransform = function(id, t)
            local p = props[id]
            if not p then return false, "unknown_prop" end
            p.set = { x = t.position.x, y = t.position.y, z = t.position.z, yaw = t.yaw, pitch = t.pitch or 0.0, roll = t.roll or 0.0 }
            return true
        end,
        list = function()
            local out = {}
            for id, p in pairs(props) do out[#out + 1] = { id = id, model = p.model, rendered = p.stood >= drawAfter } end
            return out
        end,
    },
    travel = { teleport = function(x, y, z, heading)
        assert(x == x and y == y and z == z and heading == heading and math.abs(x) < 16384 and math.abs(y) < 16384, "a place out of the world")
        E.tps = E.tps + 1 lastTpFrame = frameNo
        body.x, body.y, body.z, body.yaw = x, y, z, heading or body.yaw
        return true
    end },
    players = { setLocalPuppetVisible = function(v) puppet.visible = v return true end, freezeRotation = function(v) puppet.turnHeld = v return true end },
    screen = { transition = function() return nil, "screen_unavailable" end },
    sfx = { play = function(ev) E.sounds[#E.sounds + 1] = { ev = ev, at = H.now } return #E.sounds end, stop = function() end },
    vfx = { play = function(name, o) assert(o.position.x == o.position.x) return 1 end },
    notify = function(o) E.notes[#E.notes + 1] = type(o) == "table" and tostring(o.message) or tostring(o) end,
    doors = nil, frames = nil,
    camera = {
        create = function(o)
            camSeq = camSeq + 1
            cams[camSeq] = { attached = o.attachTo == 0, off = o.offset, rot = o.rotation, pos = o.position }
            return camSeq
        end,
        setTransform = function(id, a, b)
            local c = cams[id]
            if not c then return false, "invalid_camera_id" end
            if c.attached then c.off, c.rot = a.position, a.rotation else
                if a.position then c.pos, c.rot = copy(a.position), a.rotation else c.pos, c.rot = { x = a.x, y = a.y, z = a.z }, b end
            end
            return true
        end,
        detachFrom = function(id) if cams[id] then cams[id].attached = false end return true end,
        activate = function(id)
            if not cams[id] then return false, "invalid_camera_id" end
            if view.refusals > 0 then view.refusals = view.refusals - 1 return false, "camera_unavailable" end
            local c = cams[id]
            if not c.attached and c.pos and ((c.pos.x - body.x) ^ 2 + (c.pos.y - body.y) ^ 2 + (c.pos.z - body.z) ^ 2) > 250 ^ 2 then return false, "invalid_argument" end
            view.held, view.active = true, id
            return true
        end,
        deactivate = function() view.held, view.active = false, nil return true end,
        destroy = function(id) cams[id] = nil if view.active == id then view.held, view.active = false, nil end return true end,
        cameras = function() return { held = view.held, holder = view.held and GetCurrentResourceName() or nil, activeCamera = view.active } end,
        view = function() return view.eye and { position = copy(view.eye), forward = { x = view.R[1][2], y = view.R[2][2], z = view.R[3][2] } }
            or { position = { x = body.x, y = body.y, z = body.z + 1.7 }, forward = { x = 0, y = 1, z = 0 } } end,
    },
}
if E2E_FRAMES then
    local frames, drawn = {}, {}
    E.frames, E.framesDrawn = frames, drawn
    Open77.frames = {
        set = function(name, p)
            assert(name:find("^[%w_%.:%-]+$") and #name <= 64, "invalid_frame " .. tostring(name))
            assert(p.x == p.x and p.y == p.y and p.z == p.z, "a frame without a place")
            frames[name] = { x = p.x, y = p.y, z = p.z, yaw = p.yaw or 0.0, pitch = p.pitch or 0.0, roll = p.roll or 0.0, at = H.now }
            return true
        end,
        clear = function(name) frames[name] = nil return true end,
    }
end
H.frameWaits()
function RegisterKeyMapping(cmd, label, key, fn) E.keys[cmd] = { key = key, fn = fn, label = label } return true end
function TriggerServerEvent(name, ...)
    E.out[#E.out + 1] = { name = name, args = table.pack(...) }
    return true
end
function GetResourceState() return "missing" end                          -- a client never sees a resource without a client script
--- an event of the server's
function E.net(name, ...)
    local n = 0
    for _, fn in ipairs(H.net[name] or {}) do
        n = n + 1
        local args = table.pack(...)
        CreateThread(function() source = 0 fn(table.unpack(args, 1, args.n)) end)
    end
    return n
end
--- a key pressed (every mapping on it)
function E.press(key)
    local n = 0
    for cmd, k in pairs(E.keys) do if k.key == key then n = n + 1 CreateThread(function() k.fn() end) end end
    return n
end
function E.pressCmd(cmd) local k = E.keys[cmd] if k then CreateThread(function() k.fn() end) end return k ~= nil end
function E.command(name, ...) local c = H.commands[name] if not c then return false end local a = { ... } CreateThread(function() c.fn(0, a, name) end) return true end

local rad, sin, cos = math.rad, math.sin, math.cos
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
local function apply(R, v) return { R[1][1] * v[1] + R[1][2] * v[2] + R[1][3] * v[3], R[2][1] * v[1] + R[2][2] * v[2] + R[2][3] * v[3],
                                    R[3][1] * v[1] + R[3][2] * v[2] + R[3][3] * v[3] } end

--- one frame of the game, ms long: Open77's tick (the views as set until now), the scripts, the picture
function E.frame(ms)
    frameNo = frameNo + 1
    local before = E.tps
    for _, c in pairs(cams) do c.shown = { off = c.off, rot = c.rot, pos = c.pos, attached = c.attached } end
    H.frame(ms)
    moved = E.tps > before and moved + 1 or 0
    for _, p in pairs(props) do
        if moved < 3 then p.stood = p.stood + ms end
        p.drawn = p.stood >= drawAfter and copy(p.set) or nil
    end
    local c = view.active and cams[view.active]
    c = c and (c.shown or c)
    if not c then view.eye, view.R = nil, nil return end
    if c.attached then
        if c.rot.w then
            view.eye = { x = body.x + c.off.x, y = body.y + c.off.y, z = body.z + c.off.z }
            view.R = quat(c.rot)
        else
            local B = rot(body.yaw)
            local o = apply(B, { c.off.x, c.off.y, c.off.z })
            view.eye = { x = body.x + o[1], y = body.y + o[2], z = body.z + o[3] }
            view.R = mul(B, rot(c.rot.yaw, c.rot.pitch, c.rot.roll))
        end
    elseif c.pos then view.eye, view.R = copy(c.pos), c.rot.w and quat(c.rot) or rot(c.rot.yaw, c.rot.pitch, c.rot.roll) end
end
--- the eye in the frame of the nearest drawn prop of a model (the car, the cabin): x, y, z, and the frame's place; nil without
function E.eyeIn(pat, far)
    if not view.eye then return nil end
    local best, bd
    for _, p in pairs(props) do
        if p.model:find(pat, 1, true) and p.drawn then
            local d = (p.drawn.x - view.eye.x) ^ 2 + (p.drawn.y - view.eye.y) ^ 2 + (p.drawn.z - view.eye.z) ^ 2
            if not bd or d < bd then best, bd = p, d end
        end
    end
    if not best or bd > (far or 60) ^ 2 then return nil end
    local e = applyT(rot(best.drawn.yaw, best.drawn.pitch, best.drawn.roll), { view.eye.x - best.drawn.x, view.eye.y - best.drawn.y, view.eye.z - best.drawn.z })
    return e[1], e[2], e[3]
end
function E.propCount() local n = 0 for _ in pairs(props) do n = n + 1 end return n end
function E.models() local m, out = {}, {} for _, p in pairs(props) do m[p.model] = (m[p.model] or 0) + 1 end for k, v in pairs(m) do out[#out + 1] = k .. "=" .. v end table.sort(out) return table.concat(out, " ") end
--- how dark, white the picture is (every document's veils)
function E.veil(sel)
    local v = 0
    for _, d in ipairs(E.docs) do
        if d.visible then
            local o
            for _, a in ipairs(d.anims) do if a.sel == sel then o = a.from + (a.to - a.from) * math.min(1, a.ms > 0 and (H.now - a.at) / a.ms or 1) end end
            if o and o > v then v = o end
        end
    end
    return v
end
