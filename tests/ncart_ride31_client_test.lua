-- crystal_palace client: NCART's ride in the train with the body moved by the rider's own game every frame (r31 ride31:
-- client/ncart.lua's bodyStep / camStep / measureClient / bodyToServer, the seat the server gave, the lift table; shared/ncart.lua).
-- Run by run_tests.py after harness.lua and shared/station.lua. A small engine stands in for the game: Open77.travel.teleport
-- moves the body at the end of the frame (or a frame later: DELAY), the scripted camera is attached to the body (attachTo 0:
-- the eye is the body's pose and the camera's offset turned with it) until detached, Open77.camera.view() is what the game drew
-- (the body as it stands this frame), Open77.players.freezeRotation is recorded; the props are drawn at once.
local L = CrystalPalace.layout
local N = L.ncart
local U0 = 1795500000.75
local body = { x = -1400, y = 120, z = 20, yaw = 0 }
local props, nextId = {}, 0
local tps, cams, camSeq = {}, {}, 0
local view = { held = false, active = nil, activations = 0, deactivations = 0 }
local freeze = {}
local sent, keys, docs = {}, {}, {}
local ENG = { delay = 0, refuse = false, camLag = 0, kick = nil }   -- r34: camLag (a view's move on the body a frame late), kick
MADE31 = {}

local function mono() return H.now / 1000 end
local function onBody(b, o)
    local t = math.rad(b.yaw)
    local c, s = math.cos(t), math.sin(t)
    return { x = b.x + c * o.x - s * o.y, y = b.y + s * o.x + c * o.y, z = b.z + o.z }
end
Open77 = {
    time = { monotonic = mono },
    character = { position = function() return body.x, body.y, body.z end },
    anchors = { create = function() return "card" end, update = function() return true end, remove = function() return true end },
    ui = {
        create = function(o)
            local d = { opts = o, model = {}, visible = o.visible, handlers = {} }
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
            function d:animate(sel, o) self.anims = self.anims or {} self.anims[#self.anims + 1] = { sel = sel, to = o.to.opacity, at = H.now } end
            docs[#docs + 1] = d
            return d
        end,
    },
    props = {
        create = function(o)
            nextId = nextId + 1
            local id = tostring(nextId)
            props[id] = { model = o.model, pos = { x = o.position.x, y = o.position.y, z = o.position.z }, yaw = o.yaw, collision = o.collision }
            MADE31[o.model] = (MADE31[o.model] or 0) + 1         -- r35: every prop made, by model (each one a spawn in the game)
            return id
        end,
        remove = function(id) if not props[id] then return false, "unknown_prop" end props[id] = nil return true end,
        setTransform = function(id, t)
            local p = props[id]
            if not p then return false, "unknown_prop" end
            p.pos = { x = t.position.x, y = t.position.y, z = t.position.z }
            p.yaw = t.yaw
            return true
        end,
        list = function()
            local out = {}
            for id, p in pairs(props) do out[#out + 1] = { id = id, model = p.model, rendered = true } end
            return out
        end,
    },
    travel = {
        teleport = function(x, y, z, heading)
            if ENG.refuse then return false, "travel_unavailable_on_this_host" end
            tps[#tps + 1] = { x = x, y = y, z = z, yaw = heading, at = H.now }
            local kick = ENG.kick                -- r34: the game puts the body this far off once (a glitch to be told)
            ENG.kick = nil
            SetTimeout(8 + 16 * ENG.delay, function() body.x, body.y, body.z, body.yaw = x + (kick or 0), y, z, heading end)
            return true
        end,
    },
    players = {
        setLocalPuppetVisible = function() return true end,
        freezeRotation = function(on) freeze[#freeze + 1] = { on = on, at = H.now } return true end,
    },
    screen = { transition = function() return "fade" end },
    camera = {
        create = function(o)
            camSeq = camSeq + 1
            cams[camSeq] = { attached = o.attachTo == 0, off = o.offset, rot = o.rotation, pos = o.position, fov = o.fov, at = H.now }
            return camSeq
        end,
        setTransform = function(id, a, b)
            local c = cams[id]
            if not c then return false, "invalid_camera_id" end
            if c.attached then
                c.sets = (c.sets or 0) + 1
                if ENG.camLag > 0 then             -- r34: the game takes the view's new place on the body a frame late
                    SetTimeout(16 * ENG.camLag, function() c.off, c.rot = a.position, a.rotation end)
                else
                    c.off, c.rot = a.position, a.rotation
                end
            else c.pos = { x = a.x, y = a.y, z = a.z } end
            return true
        end,
        detachFrom = function(id) if cams[id] then cams[id].attached = false cams[id].detachedAt = H.now end return true end,
        lookAt = function() return true end,
        activate = function(id) view.held, view.active = true, id view.activations = view.activations + 1 return true end,
        deactivate = function() view.held, view.active = false, nil view.deactivations = view.deactivations + 1 return true end,
        destroy = function(id) cams[id] = nil if view.active == id then view.held, view.active = false, nil end return true end,
        cameras = function() return { held = view.held, holder = view.held and "crystal_palace" or nil, activeCamera = view.active } end,
        view = function()
            local c = view.active and cams[view.active]
            if not c then return nil end
            if c.attached then return { position = onBody(body, c.off or { x = 0, y = 0, z = 0 }) } end
            return { position = c.pos }
        end,
    },
}
CrystalPalace.frameMs = 16
function RegisterKeyMapping(cmd, label, key, fn) keys[cmd] = { fn = fn } return true end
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

local function lastSent(name) for i = #sent, 1, -1 do if sent[i].name == name then return sent[i] end end end
local function byModel(pat) local out = {} for _, p in pairs(props) do if p.model:find(pat, 1, true) then out[#out + 1] = p end end return out end

local T = {}
function T.run()
local results = {}
local function check(name, cond, detail) results[#results + 1] = { name = name, ok = cond and true or false, detail = detail } end
local NC = CrystalPalace.ncart
local function nowT() return U0 + H.now / 1000 - NC.EPOCH end
local function deliver(name, msg) for _, fn in ipairs(H.net[name] or {}) do fn(msg) end end
local function start(id, from, to, seat, unit, kWant, sync)
    local T0 = nowT()
    -- r32: to another line only the near track's train (A: the spur meets its track); kWant: that train
    if not kWant and NC.stations[from].line ~= NC.stations[to].line then kWant = 1 end
    local k = NC.dwellingAt(from, T0)
    for _ = 1, 20 do
        if k and (not kWant or k == kWant) then break end
        H.run(H.now + math.ceil((NC.nextArrival(from, T0, kWant) + 1.5) * 1000))
        T0 = nowT()
        k = NC.dwellingAt(from, T0)
    end
    local sch = NC.rideSchedule(from, to, k, T0, unit)
    local stops = {}
    for _, m in ipairs(sch.marks) do stops[#stops + 1] = { at = m.at, text = m.text, kind = m.kind } end
    deliver("crystal_palace:ncart:ride", { op = "start", mode = "train", id = id, from = from, to = to, fromName = NC.stations[from].name,
        toName = NC.stations[to].name, line = NC.stations[from].line, toLine = NC.stations[to].line, k = k, Tb = T0,
        seconds = sch.T1 - T0, stops = stops, same = sch.same, body = "client", unit = unit, seat = seat, sync = sync })
    return sch, k
end

H.run(H.now + 1000)
local b = N.stations.NC2.board
body.x, body.y, body.z = b.x, b.y, b.z
H.run(H.now + 1500)

-- 1. the same line, the body moved by this game: Table Games -> Champagne Bar, the rider in seat 2 on the left of car 2
local tps0 = #tps
local sch = start(51, "NC2", "NC5", { u = 1, slot = 4, side = -1, j = 1 }, 1, nil, 2)      -- (viewSync 2: r31's way, the props after the body)
H.run(H.now + 2500)
local ack = lastSent("crystal_palace:ncart:view")
local cam = cams[1]
local SE = NC.seatsOf()
local up = sch.dtrain + 0.10 - 0.01                         -- (the body's feet on the track's deck, the car's floor over it)
check("r31 ride31: the game says it moves the body (the ack: ok, a seat, body client)", ack and ack.payload.id == 51 and
    ack.payload.ok == true and ack.payload.body == "client", ack and ack.payload)
check("r31 ride31: the body onto the car's floor before the view goes in (a move first, logged)", #tps > tps0 and cam and
    tps[tps0 + 1].at <= cam.at and H.find("ride #51: the body on the car's floor in %d+ ms") ~= nil)
check("r31 ride31: the view attached to the body, at the rider's own seat (the left, the second; r42: of the car's own benches; seated eyes, "
    .. "turned to the aisle)", cam and cam.attached and math.abs(cam.off.x + SE.x) < 1e-6 and math.abs(cam.off.y - NC.seatY(1)) < 1e-6
    and math.abs(cam.off.z - (up + 1.15)) < 1e-6 and math.abs(cam.rot.yaw + SE.yaw) < 1e-6, cam and ("x %.4f y %.4f z %.4f yaw %.3f, wanted %.4f %.4f %.4f %.3f"):format(cam.off.x, cam.off.y, cam.off.z,
    cam.rot.yaw, -SE.x, NC.seatY(1), up + 1.15, -SE.yaw))
check("r31 ride31: the mouse kept from turning the body", freeze[1] and freeze[1].on == true)
-- every frame the car moves, one move of the body; none while it stands
for _ = 1, 400 do
    if NC.trainAt(sch.legs[1].line, sch.legs[1].k, nowT()).state ~= "dwell" then break end
    H.run(H.now + 100)
end
H.run(H.now + 200)
local frames0, t0 = #tps, H.now
H.run(H.now + 3000)
local p = NC.rideAt(sch, nowT())
local movesPerFrame = (#tps - frames0) / ((H.now - t0) / 16)
-- the body where the car is (feet on its floor, turned with it)
local bx, by, bz = p.x, p.y, p.z - sch.dtrain + 0.01
check("r31 ride31: while the car moves the body moves with it every frame, onto its floor, turned with it", p.state ~= "dwell" and
    movesPerFrame > 0.9 and math.sqrt((body.x - bx) ^ 2 + (body.y - by) ^ 2) < 0.8 and math.abs(body.z - bz) < 0.05,
    { perFrame = movesPerFrame, d = math.sqrt((body.x - bx) ^ 2 + (body.y - by) ^ 2), state = p.state })
-- wait for the train to stand at its next stop: no moves then
local s1 = nil
for _ = 1, 400 do
    local tr = NC.trainAt(sch.legs[1].line, sch.legs[1].k, nowT())
    if tr.state == "dwell" and tr.station ~= "NC2" then s1 = tr.station break end
    H.run(H.now + 250)
end
H.run(H.now + 500)
local still0 = #tps
H.run(H.now + 3000)
check("r31 ride31: while the train stands at a stop the body is left still (no moves: the game brings new entities in)",
    s1 ~= nil and #tps == still0, { stop = s1, moves = #tps - still0 })
check("r31 ride31: the measures every 10 s: the body moved with the car, the drawn eye in its place in it (0.00 m off), the body's moves "
    .. "drawn in their own frame", H.find("ride #51: the body over the last 1%d s: %d+ frame%(s%), moved with the car in %d+, standing in %d+, 0 "
    .. "move%(s%) refused; the drawn eye against its place in the car: at most 0%.00%d m off %(on average 0%.00%d m, 0 frame%(s%) over 0%.25 m%); "
    .. "drawn in the frame given / 1 / 2 later: the body's moves [1-9]%d* / 0 / 0 %(in use 0%)") ~= nil)
-- r34: a frame the game drew a metre and a half off the car: told (what the ride was doing then)
for _ = 1, 400 do
    if NC.trainAt(sch.legs[1].line, sch.legs[1].k, nowT()).state ~= "dwell" then break end
    H.run(H.now + 100)
end
H.run(H.now + 300)
ENG.kick = 1.5
H.run(H.now + 600)
check("r34 ride31: a frame drawn a metre or more off the car is told (the leg, the view, the frame's time)",
    H.find("ride #51: a frame 1%.50 m off the car %(1 of at most 6 said%): [%d.]+ s into the ride, leg 1 %(line%), view a seat, this "
    .. "frame %d+ ms") ~= nil)
-- the game draws the body's move a frame later: it is given its move a frame earlier (r42.1)
ENG.delay = 1
for _ = 1, 200 do
    if H.find("ride #51: this game draws the body's move 1 frame%(s%) later") then break end
    H.run(H.now + 250)
end
check("r31 ride31: a game that draws the move a frame later: found and followed (logged)",
    H.find("ride #51: this game draws the body's move 1 frame%(s%) later %(%d+ of %d+ frames that tell%): followed") ~= nil)
-- the game refuses the moves: three in a row, the server moves the body from then on (told), the view into the world
ENG.refuse = true
H.run(H.now + 3000)
local bmsg = lastSent("crystal_palace:ncart:body")
check("r31 ride31: the moves refused three times: the server is told to move the body, the view detached into the world, the "
    .. "mouse let go (logged)", bmsg and bmsg.payload.id == 51 and bmsg.payload.mode == "server" and cams[1] and not cams[1].attached
    and freeze[#freeze].on == false and H.find("ride #51: the server moves the body from now on %(this game's moves of the body "
    .. "refused: travel_unavailable_on_this_host%); the server is told") ~= nil, bmsg and bmsg.payload)
ENG.refuse = false
local tpsR = #tps
H.run(H.now + 2000)
check("r31 ride31: ...and this game moves it no more", #tps == tpsR, #tps - tpsR)
deliver("crystal_palace:ncart:release", { id = 51, why = "arrived", place = true })
H.run(H.now + 800)
deliver("crystal_palace:ncart:ride", { op = "end", id = 51, why = "arrived" })
H.run(H.now + 500)
check("r31 ride31: the end: the view let go, the ride's whole measures said", not view.held and H.find(
    "ride #51: the body over the whole ride: %d+ frame%(s%)") ~= nil)

-- 2. by the train elevator, the body moved by this game: no turning in the lift; the lift table; the server's word
ENG.delay = 0
b = N.stations.NC5.board
body.x, body.y, body.z = b.x, b.y, b.z
H.run(H.now + 6000)
local tpsE = #tps
sch = start(52, "NC5", "NC15", { u = 1, slot = 1, side = 1, j = 0 }, 1)
H.run(H.now + 2500)
local liftLeg = nil
for _, g in ipairs(sch.legs) do if g.kind == "lift" then liftLeg = g end end
local firstBay = nil
for _, g in ipairs(sch.legs) do if g.kind == "bay" then firstBay = firstBay or g end end
local track = byModel("railtrack_a_trough_single")
local tA = NC.rideAt(sch, firstBay.t0 + 0.001)
check("r31 ride31: the lift table waits in the Palace Line's bay before the car comes (its track's top the bay's floor, logged)",
    #track == 1 and math.abs(track[1].pos.z - (tA.z - sch.dtrain - 0.305)) < 0.05 and H.find("ride #52: the lift table waiting in the bay") ~= nil,
    track[1] and track[1].pos)
-- r34: up the spur the body (and the view on it) turns smoothly: no step of the polyline's turns (5.8 deg in a frame)
local spurLeg = nil
for _, g in ipairs(sch.legs) do if g.kind == "spur" then spurLeg = spurLeg or g end end
H.run(H.now + math.floor((spurLeg.t0 - nowT() - 1.0) * 1000))
local sp0 = #tps
H.run(H.now + math.floor((spurLeg.t1 - nowT() + 0.5) * 1000))
local worstTurn, nTurn = 0, 0
for i = sp0 + 2, #tps do
    local d = math.abs(((tps[i].yaw - tps[i - 1].yaw) + 180) % 360 - 180)
    if d > worstTurn then worstTurn = d end
    nTurn = nTurn + 1
end
check("r34 ride31: off the line and up the spur the body turns smoothly: at most a degree a frame (worst "
    .. ("%.2f"):format(worstTurn) .. " deg)", nTurn > 500 and worstTurn < 1.0, { frames = nTurn, worst = worstTurn })
H.run(H.now + math.floor((liftLeg.t0 - nowT() + 0.5) * 1000))
local yaws, okYaw = {}, true
local tl = H.now
while nowT() < liftLeg.t1 - 0.5 and H.now - tl < 60000 do
    yaws[#yaws + 1] = tps[#tps] and tps[#tps].yaw
    H.run(H.now + 500)
end
for _, y in ipairs(yaws) do if y == nil or math.abs(((y - yaws[1]) + 180) % 360 - 180) > 0.01 then okYaw = false end end
local pl = NC.rideAt(sch, nowT())
track = byModel("railtrack_a_trough_single")
check("r31 ride31: in the lift the body rises with the car, never turning (the same heading all the way up)", okYaw and #yaws >= 4
    and pl.kind == "lift", { n = #yaws, first = yaws[1], last = yaws[#yaws] })
check("r31 ride31: ...on the lift table: its track under the car (its top the car's floor)", #track == 1 and
    math.abs(track[1].pos.z - (pl.z - sch.dtrain - 0.305)) < 0.3, track[1] and track[1].pos.z)
check("r31 ride31: the body moved by this game through the train elevator (a move a frame while it moves)", #tps - tpsE > 500, #tps - tpsE)
-- the server's word: it moves the body from now on (its watch found the body away)
deliver("crystal_palace:ncart:body", { id = 52, mode = "server", why = "the body was 41 m from the car 3 times in a row" })
H.run(H.now + 300)
check("r31 ride31: the server's word: this game stops moving the body (not told back), the view into the world (logged)",
    lastSent("crystal_palace:ncart:body").payload.id == 51 and H.find("ride #52: the server moves the body from now on %(the server's word: "
    .. "the body was 41 m from the car 3 times in a row%)") ~= nil and not cams[2].attached)
deliver("crystal_palace:ncart:release", { id = 52, why = "arrived", place = true })
H.run(H.now + 800)
deliver("crystal_palace:ncart:ride", { op = "end", id = 52, why = "arrived" })
H.run(H.now + 500)
-- r32: a ride in the far track's train (B): the body and the car's interior move along track B, 6 m across from A
local function distTo(V, x, y)
    local best = math.huge
    for i = 1, #V do
        local a, c = V[i], V[(i % #V) + 1]
        local dx, dy = c[1] - a[1], c[2] - a[2]
        local l2 = dx * dx + dy * dy
        local t = l2 > 0 and math.max(0, math.min(1, ((x - a[1]) * dx + (y - a[2]) * dy) / l2)) or 0
        local d = math.sqrt((x - a[1] - dx * t) ^ 2 + (y - a[2] - dy * t) ^ 2)
        if d < best then best = d end
    end
    return best
end
body.x, body.y, body.z = b.x, b.y, b.z
H.run(H.now + 1500)
local schB, kB = start(53, "NC2", "NC5", { u = 1, slot = 2, side = 1, j = 1 }, 1, 2)
H.run(H.now + 2500)
for _ = 1, 400 do
    if NC.trainAt("PL", 2, nowT()).state ~= "dwell" then break end
    H.run(H.now + 100)
end
local worstB, nearA, nB = 0, math.huge, 0
for _ = 1, 20 do
    H.run(H.now + 500)
    worstB = math.max(worstB, distTo(NC.lines.PL.tracks[2].verts, body.x, body.y))
    nearA = math.min(nearA, distTo(NC.lines.PL.verts, body.x, body.y))
    nB = nB + 1
end
local intB = byModel("ue_metro_train_01.ent")
check("r32 ride31: in the far track's train (2) the body rides on track B (within 0.8 m of it, 5 m or more from A; worst "
    .. ("%.2f"):format(worstB) .. " m) with the car's interior", kB == 2 and schB.legs[1].k == 2 and worstB < 0.8 and nearA >= 5.0
    and #intB == 1 and distTo(NC.lines.PL.tracks[2].verts, intB[1].pos.x, intB[1].pos.y) < 6.0, { k = kB, worst = worstB, nearA = nearA })
deliver("crystal_palace:ncart:release", { id = 53, why = "arrived", place = true })
H.run(H.now + 800)
deliver("crystal_palace:ncart:ride", { op = "end", id = 53, why = "arrived" })
H.run(H.now + 500)
-- r34: the front window, the game taking the view's place on the body a frame late: the body rides in the train's first car
-- (its nose ahead of the view), the view's place on it never moves while the train runs -- no shake on the curves
ENG.camLag = 1
b = N.stations.NC2.board
body.x, body.y, body.z = b.x, b.y, b.z
H.run(H.now + 1500)
S_VIEW = nil
local schF, kF = start(54, "NC2", "NC5", { u = 1, slot = 3, side = 1, j = 1 }, 1, 1)
H.run(H.now + 2500)
local camF = nil
for id, c in pairs(cams) do if c.attached and view.active == id then camF = c end end
for _ = 1, 2 do keys.cp_ncart_view.fn() H.run(H.now + 50) end       -- a seat -> the aisle -> the front window
H.run(H.now + 500)
for _ = 1, 400 do
    if NC.trainAt("PL", kF, nowT()).state ~= "dwell" then break end
    H.run(H.now + 100)
end
H.run(H.now + 1500)
local sets0 = camF and camF.sets or 0
local worstFirst, nF = 0, 0
for _ = 1, 40 do
    H.run(H.now + 250)
    local q = tps[#tps]
    local tr = NC.trainAt("PL", kF, nowT())
    local fx, fy = NC.unitAt("PL", tr.s, 0, kF)
    if q then worstFirst = math.max(worstFirst, math.sqrt((q.x - fx) ^ 2 + (q.y - fy) ^ 2)) nF = nF + 1 end
end
local half = (tonumber(N.train and N.train.unitLen) or 20.747) / 2.0 - 0.9
check("r34 ride31: the front window: the body in the train's first car (within 0.6 m of its middle; worst " ..
    ("%.2f"):format(worstFirst) .. " m), the view at its nose", camF and nF >= 30 and worstFirst < 0.6 and
    math.abs(camF.off.y - half) < 0.01 and math.abs(camF.off.x) < 1e-6 and H.find("ride #54: the view: the front window") ~= nil,
    { worst = worstFirst, off = camF and camF.off })
check("r34 ride31: ...the view's place on the body never moves while the train runs (no new place in 10 s)", camF and
    camF.sets == sets0, camF and (camF.sets - sets0))
H.run(H.now + 8000)
check("r34 ride31: ...and the drawn view stays on the car though the game takes the view's moves a frame late (the measures: "
    .. "0.00 m off)", H.find("ride #54: the body over the last 1%d s: %d+ frame%(s%), moved with the car in %d+, standing in %d+, 0 "
    .. "move%(s%) refused; the drawn eye against its place in the car: at most 0%.0%d%d m off") ~= nil)
deliver("crystal_palace:ncart:release", { id = 54, why = "arrived", place = true })
H.run(H.now + 800)
deliver("crystal_palace:ncart:ride", { op = "end", id = 54, why = "arrived" })
H.run(H.now + 500)
ENG.camLag = 0
-- r35: low fps with uneven frames (the owner's laptop: 4 to 12 frames a second, 80 to 400 ms by turns): the car's steps
-- even (the ride's paced time), never far off the clock; the trains that come into view take parked props (no new spawns)
local function trainMade()
    local n = 0
    for _, part in ipairs(N.train and N.train.parts or {}) do n = n + (MADE31[part] or 0) end
    return n
end
b = N.stations.NC2.board
body.x, body.y, body.z = b.x, b.y, b.z
H.run(H.now + 1500)
local schP, kP = start(55, "NC2", "NC5", { u = 1, slot = 4, side = 1, j = 1 }, 1, 1)
H.run(H.now + 2500)
for _ = 1, 400 do
    if NC.trainAt("PL", kP, nowT()).state ~= "dwell" then break end
    H.run(H.now + 100)
end
H.run(H.now + 4000)                                          -- up to speed
local ALT = true
CreateThread(function()
    while ALT do
        CrystalPalace.frameMs = 80 Wait(80)
        CrystalPalace.frameMs = 300 Wait(300)
    end
    CrystalPalace.frameMs = 16
end)
local tp0 = #tps
local made0 = trainMade()
H.run(H.now + 12000)
ALT = false
H.run(H.now + 400)
local function legOf(T) local okL, p = pcall(NC.rideAt, schP, T) return okL and p or nil end
local sumP, sumC, dP, dC, nS, n2, worstOff, gaps = 0, 0, 0, 0, 0, 0, 0, {}
local lastP, lastC, lastSP, lastSC = nil, nil, nil, nil
for i = tp0 + 1, #tps do
    local q = tps[i]
    local c = legOf(U0 + q.at / 1000 - NC.EPOCH)
    if c and c.kind == "line" then
        local tr = NC.trainAt("PL", kP, U0 + q.at / 1000 - NC.EPOCH)      -- the car the body rides in, where the clock puts it
        local near = math.huge
        for u = 0, (NC.units or 2) - 1 do
            local ux, uy = NC.unitAt("PL", tr.s, u, kP)
            near = math.min(near, math.sqrt((q.x - ux) ^ 2 + (q.y - uy) ^ 2))
        end
        worstOff = math.max(worstOff, near)
        if lastP then
            local sp = math.sqrt((q.x - lastP.x) ^ 2 + (q.y - lastP.y) ^ 2)
            local sc = math.sqrt((c.x - lastC.x) ^ 2 + (c.y - lastC.y) ^ 2)
            if sp < 15 and sc < 15 then
                sumP, sumC, nS = sumP + sp, sumC + sc, nS + 1
                gaps[#gaps + 1] = q.at - tps[i - 1].at
                if lastSP then dP, dC, n2 = dP + math.abs(sp - lastSP), dC + math.abs(sc - lastSC), n2 + 1 end
                lastSP, lastSC = sp, sc
            else
                lastSP, lastSC = nil, nil
            end
        end
        lastP, lastC = q, c
    else
        lastP, lastC, lastSP, lastSC = nil, nil, nil, nil
    end
end
local unevenP = (n2 > 0 and sumP > 0) and (dP / n2) / (sumP / nS) or 99
local unevenC = (n2 > 0 and sumC > 0) and (dC / n2) / (sumC / nS) or 0
local short, long = 0, 0
for _, g in ipairs(gaps) do if g <= 100 then short = short + 1 elseif g >= 280 then long = long + 1 end end
local gapSum = 0
for _, g in ipairs(gaps) do gapSum = gapSum + g end
local speed = gapSum > 0 and sumC / (gapSum / 1000) or 0         -- m/s
check("r35 ride31: frames of 80 and 300 ms by turns: the car's steps even (from one frame's to the next " ..
    ("%.0f%%"):format(unevenP * 100) .. " of a step; put where the clock says " .. ("%.0f%%"):format(unevenC * 100) ..
    "), the same way along", nS >= 25 and short >= 8 and long >= 8 and unevenC > 0.6 and unevenP < 0.3 * unevenC and
    math.abs(sumP - sumC) < 0.05 * sumC, { n = nS, short = short, long = long, unevenP = unevenP, unevenC = unevenC, sumP = sumP, sumC = sumC })
check("r35 ride31: ...and the car never far from where the clock says (at most " .. ("%.2f"):format(worstOff) .. " m off: the "
    .. "paced time within 0.35 s of the clock), logged", speed > 5 and worstOff < 0.35 * speed + 0.8 and H.find("ride #55: the car's steps over the "
    .. "last %d+ s: [%d.]+ m a frame on average, [%d.]+ m from one frame's to the next %(the clock's would be [%d.]+ m apart%); it "
    .. "turned at most [%d.]+ degrees a second, climbed at most [%d.]+ degrees; the paced time at most %d+ ms off the clock, 0 jump%(s%) back to it") ~= nil,
    { worst = worstOff, speed = speed })
local reusedN = 0
for _, l in ipairs(H.logs) do
    if l:find("ride #5%d: train %d+ of the .- comes into view .-%(a parked train's, none made%)") then reusedN = reusedN + 1 end
end
-- r41: which trains come round during a ride moved with the S-shaped ramps (r40's run had train 2 come into view twice
-- within 16 ms in ride #53, the second time from the parked set -- that is what counted here); the parked sets' reuse is
-- checked at the platforms (the trains coming into view there say "a parked train's, none made"), here: no new spawns
local parkedSeen = 0
for _, l in ipairs(H.logs) do
    if l:find("comes into view .-%(a parked train's, none made%)") then parkedSeen = parkedSeen + 1 end
end
check("r35 ride31: no new train is made in the 12 s of uneven frames (" .. reusedN .. " came into view from a parked set while "
    .. "riding, " .. parkedSeen .. " in this run in all)", trainMade() == made0 and parkedSeen >= 1,
    ("reused %d, made %d, parked sets reused in the run %d"):format(reusedN, trainMade() - made0, parkedSeen))
deliver("crystal_palace:ncart:release", { id = 55, why = "arrived", place = true })
H.run(H.now + 800)
deliver("crystal_palace:ncart:ride", { op = "end", id = 55, why = "arrived" })
H.run(H.now + 500)
check("r35 ride31: the ride's end: the whole ride's measures with the paced steps, never a jump back to the clock -- not "
    .. "even as the frames went from 16 ms to 300 ms (logged)", H.find("ride #55: the car's steps over the whole ride: [%d.]+ m a "
    .. "frame on average, [%d.]+ m from one frame's to the next %(the clock's would be [%d.]+ m apart%); it turned at most [%d.]+ degrees a second, "
    .. "climbed at most [%d.]+ degrees; the paced time at most %d+ ms off the clock, 0 jump%(s%) back to it") ~= nil)
check("r31 ride31: no Lua errors", (H.errors or 0) == 0, H.errors)
return results
end

return T
