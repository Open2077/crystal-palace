-- crystal_palace client: NCART's ride IN the real train in a player's game (r30: shared/ncart.lua's NC.rideSchedule and
-- NC.rideAt, client/clock.lua, client/ncart.lua). Run by run_tests.py after harness.lua and shared/station.lua. Stand-ins
-- record Open77's local props (the trains, the car's interior, the train elevator's car), the scripted camera (create,
-- setTransform, lookAt, activate, deactivate, destroy, cameras), the avatar's visibility, the screen's fades, the NativeUI
-- document and the keys; the server's clock is a wall clock U0 seconds ahead of the game's monotonic one.
-- NCART_TRAIN_MODE: nil, or "nocamera" (a game without Open77.camera: it says so and the server takes over).
local L = CrystalPalace.layout
local N = L.ncart
local MODE = NCART_TRAIN_MODE
local U0 = 1795300000.5
local player = { x = -1400, y = 120, z = 20 }
local props, nextId = {}, 0
local rec = { created = 0, removed = 0, moved = 0 }
local cams, camSeq = {}, 0
local view = { held = false, active = nil, refuse = nil, activations = 0, deactivations = 0 }
local puppet = { visible = true, calls = 0 }
local fades = {}
local sent = {}
local keys = {}
local docs = {}

local function mono() return H.now / 1000 end
Open77 = {
    time = { monotonic = mono },
    character = { position = function() return player.x, player.y, player.z end },
    anchors = {
        create = function() return "card" end,
        update = function() return true end,
        remove = function() return true end,
    },
    ui = {
        create = function(o)
            local d = { opts = o, model = {}, visible = o.visible, focused = false, handlers = {}, onModels = {} }
            for k, v in pairs(o.models.ncart) do d.model[k] = v end
            function d:merge(name, t) for k, v in pairs(t) do self.model[k] = v end end
            function d:set(name, path, v) self.model[path] = v end
            function d:show() self.visible = true end
            function d:hide() self.visible = false end
            function d:focus() self.focused = true return true end
            function d:blur() self.focused = false end
            function d:on(kind, fn) self.handlers[kind] = fn end
            function d:onModel(name, fn) self.onModels[name] = fn end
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
            props[id] = { model = o.model, kind = o.kind, pos = { x = o.position.x, y = o.position.y, z = o.position.z }, yaw = o.yaw,
                          appearance = o.appearance, collision = o.collision }
            rec.created = rec.created + 1
            return id
        end,
        remove = function(id)
            if not props[id] then return false, "unknown_prop" end
            props[id] = nil
            rec.removed = rec.removed + 1
            return true
        end,
        setTransform = function(id, t)
            local p = props[id]
            if not p then return false, "unknown_prop" end
            p.pos = { x = t.position.x, y = t.position.y, z = t.position.z }
            p.yaw = t.yaw
            rec.moved = rec.moved + 1
            return true
        end,
    },
    players = {
        setLocalPuppetVisible = function(v)
            puppet.visible = v
            puppet.calls = puppet.calls + 1
            return true
        end,
    },
    screen = {
        transition = function(kind, o)
            fades[#fades + 1] = { kind = kind, at = H.now, opts = o }
            return "fade" .. #fades
        end,
    },
}
if MODE ~= "nocamera" then
    Open77.camera = {
        create = function(o)
            camSeq = camSeq + 1
            cams[camSeq] = { pos = o.position, look = o.lookAt, fov = o.fov, moves = 0 }
            return camSeq
        end,
        setTransform = function(id, pos)
            if not cams[id] then return false, "invalid_camera_id" end
            cams[id].pos = { x = pos.x, y = pos.y, z = pos.z }
            cams[id].moves = cams[id].moves + 1
            return true
        end,
        lookAt = function(id, aim)
            if not cams[id] then return false, "invalid_camera_id" end
            cams[id].look = { x = aim.x, y = aim.y, z = aim.z }
            return true
        end,
        activate = function(id)
            if not cams[id] then return false, "invalid_camera_id" end
            if view.refuse then return false, view.refuse end
            view.held, view.active = true, id
            view.activations = view.activations + 1
            return true
        end,
        deactivate = function(o)
            view.held, view.active = false, nil
            view.deactivations = view.deactivations + 1
            view.lastOff = o
            return true
        end,
        view = function()                    -- r30.1: what the game's camera shows (the set place, plus view.off: a bob)
            local c = view.active and cams[view.active]
            if not c then return nil end
            local o = view.off or { x = 0, y = 0, z = 0 }
            return { position = { x = c.pos.x + o.x, y = c.pos.y + o.y, z = c.pos.z + o.z }, forward = { x = 1, y = 0, z = 0 },
                     fov = c.fov or 60 }
        end,
        destroy = function(id)
            cams[id] = nil
            if view.active == id then view.held, view.active = false, nil end
            return true
        end,
        cameras = function()
            return { held = view.held, holder = view.held and "crystal_palace" or nil, activeCamera = view.active }
        end,
    }
end
CrystalPalace.frameMs = 16
function RegisterKeyMapping(cmd, label, key, fn) keys[cmd] = { label = label, key = key, fn = fn } return true end
function TriggerServerEvent(name, payload)
    sent[#sent + 1] = { name = name, payload = payload, at = H.now }
    if name == "crystal_palace:clock" then
        SetTimeout(30, function()
            local unix = U0 + H.now / 1000
            SetTimeout(30, function()
                for _, fn in ipairs(H.net["crystal_palace:clock"] or {}) do fn({ unix = unix, t = payload.t, n = payload.n }) end
            end)
        end)
    end
    return true
end

local function count(t) local n = 0 for _ in pairs(t) do n = n + 1 end return n end
local function lastSent(name) for i = #sent, 1, -1 do if sent[i].name == name then return sent[i] end end end
local function byModel(pat) local out = {} for id, p in pairs(props) do if p.model:find(pat, 1, true) then out[#out + 1] = p end end return out end

local T = {}
function T.run()
local results = {}
local function check(name, cond, detail)
    results[#results + 1] = { name = name, ok = cond and true or false, detail = detail }
end
local NC = CrystalPalace.ncart
local function nowT() return U0 + H.now / 1000 - NC.EPOCH end
local function start(msg) for _, fn in ipairs(H.net["crystal_palace:ncart:ride"] or {}) do fn(msg) end end
local function startFor(id, from, to)
    local T0 = nowT()
    local k = NC.dwellingAt(from, T0)
    if not k then
        local w
        w, k = NC.nextArrival(from, T0)
        H.run(H.now + math.ceil((w + 1) * 1000))
        T0 = nowT()
        k = NC.dwellingAt(from, T0)
    end
    for _ = 1, 4000 do                           -- to another line the near track's train (1), as the server would have it
        if k == 1 or (k and NC.stations[from].line == NC.stations[to].line) then break end
        H.run(H.now + 500)
        T0 = nowT()
        k = NC.dwellingAt(from, T0)
    end
    local sch = NC.rideSchedule(from, to, k, T0)
    local stops = {}
    for _, m in ipairs(sch.marks) do stops[#stops + 1] = { at = m.at, text = m.text, kind = m.kind } end
    start({ op = "start", mode = "train", id = id, from = from, to = to, fromName = NC.stations[from].name,
            toName = NC.stations[to].name, line = NC.stations[from].line, toLine = NC.stations[to].line, k = k, Tb = T0,
            seconds = sch.T1 - T0, stops = stops, same = sch.same })
    return sch
end
-- r42: the car's own benches: the first seat on the right side; the aisle's view at the car's back (both level here: no climb)
local function carEye(p, x, y, z)
    local h = math.rad(p.hdg)
    local fx, fy, rx, ry = math.cos(h), math.sin(h), math.sin(h), -math.cos(h)
    return { x = p.deckX + fx * y + rx * x, y = p.deckY + fy * y + ry * x, z = p.deckZ + 0.58 + 0.10 + z }
end
local function seatEye(p) return carEye(p, NC.seatsOf().x, NC.seatY(4), 1.15) end
local function aisleEye(p) return carEye(p, 0.0, -7.5, 1.62) end
local function d3(a, b) return math.sqrt((a.x - b.x) ^ 2 + (a.y - b.y) ^ 2 + (a.z - b.z) ^ 2) end

H.run(H.now + 1000)
check("r30 ncart client: the start line (the V key too)", H.find(
    "ncart: 0%.42%.0: 4 lines, 24 stations; trains as this game's props; .-key E ok, V ok, G ok") ~= nil)
-- onto Table Games' platform: the clock is asked, the trains come out
local b = N.stations.NC2.board
player.x, player.y, player.z = b.x, b.y, b.z
H.run(H.now + 1500)

if MODE == "nocamera" then
    local sch = startFor(41, "NC2", "NC5")
    H.run(H.now + 200)
    local ans = lastSent("crystal_palace:ncart:view")
    check("r30 ncart client (no scripted camera): it says it cannot, and why; the server takes over (no keys shown)",
        ans and ans.payload.id == 41 and ans.payload.ok == false and ans.payload.why == "this game has no scripted cameras (Open77.camera)"
        and docs[1].model.keys == "" and #byModel("ue_metro") == 0 and puppet.calls == 0, ans and ans.payload)
    check("r30 ncart client (no scripted camera): no Lua errors", (H.errors or 0) == 0, H.errors)
    return results
end

-- 1. the same line: Table Games -> Champagne Bar
local sch = startFor(11, "NC2", "NC5")
H.run(H.now + 200)
local ans = lastSent("crystal_palace:ncart:view")
check("r30 ncart client: the view in the car: the server is told (ok, a seat)", ans and ans.payload.id == 11 and ans.payload.ok == true
    and ans.payload.why == "view: a seat", ans and ans.payload)
check("r30 ncart client: a scripted camera made and taken, the avatar hidden (logged)", count(cams) == 1 and view.held and
    puppet.visible == false and H.find("ncart: ride #11: in train %d of the Palace Line %(the same line, 1 legs, %d+ s%), view a seat") ~= nil)
local int = byModel("ue_metro_train_01.ent")
local p = NC.rideAt(sch, nowT())
local h = math.rad(p.hdg)
check("r30 ncart client: the car's interior (the city's metro car) out as a prop, in the rider's car (its floor the platform's)",
    #int == 1 and int[1].kind == "prop" and int[1].collision == false and
    math.abs(int[1].pos.x - (p.x + math.cos(h) * 0.92)) < 0.6 and math.abs(int[1].pos.y - (p.y + math.sin(h) * 0.92)) < 0.6 and
    math.abs(int[1].pos.z - (p.z + 0.48)) < 1e-6, int[1] and int[1].pos)
local d = docs[1]
check("r30 ncart client: the strip says the keys (V: the view, E twice: skip)", d.model.mode == "ride" and
    d.model.keys == "V  VIEW (A SEAT)     MOUSE  LOOK     E E  SKIP TO CHAMPAGNE BAR", d.model.keys)
H.run(H.now + 30000)
local cam = cams[1]
p = NC.rideAt(sch, nowT())
check("r30 ncart client: the view rides with the car (a seat of its own benches, seated eyes)", d3(cam.pos, seatEye(p)) < 0.8
    and cam.moves > 1000, { d = d3(cam.pos, seatEye(p)), moves = cam.moves })
int = byModel("ue_metro_train_01.ent")
check("r30 ncart client: ...and so does the car's interior", #int == 1 and math.abs(int[1].pos.x - (p.x + math.cos(math.rad(p.hdg)) * 0.92)) < 0.8)
check("r30.1 ncart client: the view measured every frame, said every 10 s (a steady view: on the set place, no jumps)", H.find(
    "ride #11: the view over the last 1%d s: %d+ frame%(s%), off the set place by at most 0%.00 m %(in height 0%.00 m%); 0 jump%(s%) "
    .. "over 0%.5 m %(0 right after the body moved, 0 body move%(s%)%)") ~= nil)
-- a bob of 0.8 m for 3 frames while the body is moved 30 m (as a move with the car would): counted, and at the move
view.off = { x = 0, y = 0, z = 0.8 }
player.x = player.x + 30
H.run(H.now + 3 * 16)
view.off = nil
H.run(H.now + 100)
local kOwn = 0
for _, pr in pairs(props) do if pr.model:find("public_train_a", 1, true) and math.sqrt((pr.pos.x - p.x) ^ 2 + (pr.pos.y - p.y) ^ 2) < 15 then kOwn = kOwn + 1 end end
check("r30 ncart client: the real trains are out round the car (its own train's parts at it), wherever the body is",
    kOwn >= 3, kOwn)
keys.cp_ncart_view.fn()
H.run(H.now + 500)
p = NC.rideAt(sch, nowT())
check("r30 ncart client: V: the aisle (logged, the strip says so)", d3(cams[1].pos, aisleEye(p)) < 0.8 and
    d.model.keys == "V  VIEW (THE AISLE)     MOUSE  LOOK     E E  SKIP TO CHAMPAGNE BAR" and H.find("ride #11: the view: the aisle") ~= nil)
check("r30 ncart client: the strip: calling at the stops on the way", d.model.now:find("Calling at Starlight Lounge") ~= nil or
    d.model.now:find("Next: Starlight Lounge") ~= nil, d.model.now)
keys.cp_ncart_use.fn()
H.run(H.now + 300)
check("r30 ncart client: E once: the strip asks for E again", d.model.now == "E again: skip to Champagne Bar" and
    lastSent("crystal_palace:ncart:skip") == nil, d.model.now)
keys.cp_ncart_use.fn()
H.run(H.now + 100)
local sk = lastSent("crystal_palace:ncart:skip")
check("r30 ncart client: E twice: the server is asked to skip", sk and sk.payload.id == 11 and H.find("ride #11: E twice: skipping to Champagne Bar") ~= nil)
-- r30.1: the server ends the ride first (before it moves the body to the platform), then says it is over
local fades0 = #fades
local function release(msg) for _, fn in ipairs(H.net["crystal_palace:ncart:release"] or {}) do fn(msg) end end
release({ id = 11, why = "skipped to the destination", place = true })
H.run(H.now + 100)
check("r30.1 ncart client: the server ends the ride: black (held while the body is moved), the view still in the car (logged)",
    #fades == fades0 + 1 and fades[#fades].kind == "fade" and fades[#fades].opts.holdMs == 2600 and view.held and H.find(
    "ride #11: the server ends the ride %(skipped to the destination%): black, then the view lets go") ~= nil, #fades - fades0)
H.run(H.now + 400)
check("r30.1 ncart client: ...then the view lets go of the car under the black (a cut), the camera and the interior gone, the "
    .. "avatar seen (logged)", view.deactivations == 1 and view.lastOff and view.lastOff.blendMs == 0 and count(cams) == 0 and
    #byModel("ue_metro") == 0 and puppet.visible == true and H.find("ride #11: the view in the train let go %(skipped to the "
    .. "destination, a cut under the fade%) after %d+ s, 0 time%(s%) taken back, view the aisle") ~= nil, view.lastOff)
check("r30.1 ncart client: the view over the whole ride said (the bob counted, at the body's move)", H.find(
    "ride #11: the view over the whole ride: %d+ frame%(s%), off the set place by at most 0%.80 m %(in height 0%.80 m%); [1-3] "
    .. "jump%(s%) over 0%.5 m %([1-3] right after the body moved, 1 body move%(s%)%); the largest frame step 0%.8%d m") ~= nil)
release({ id = 11, why = "skipped to the destination", place = true })
start({ op = "end", id = 11, why = "skipped to the destination" })
H.run(H.now + 300)
check("r30 ncart client: the end: the ride over (the view let go once), the strip gone (logged)",
    view.deactivations == 1 and count(cams) == 0 and puppet.visible == true and d.model.mode == "" and
    H.find("ride #11 over: skipped to the destination") ~= nil, view.deactivations)

-- 2. another line: Champagne Bar -> Resort Lobby (the train elevator's car runs alone; r36: on by itself onto the Resort Line)
b = N.stations.NC5.board
player.x, player.y, player.z = b.x, b.y, b.z
H.run(H.now + 1500)
local fadesBefore = #fades
sch = startFor(12, "NC5", "NC15")
H.run(H.now + 200)
check("r30 ncart client: to another line: the view in the car again (the view kept: the aisle)", lastSent("crystal_palace:ncart:view").payload.ok
    == true and lastSent("crystal_palace:ncart:view").payload.why == "view: the aisle")
local spurLeg = sch.legs[2]
H.run(H.now + math.floor((spurLeg.t0 - nowT()) * 1000) + 3000)
local shell = byModel("public_train_a")
local pp = NC.rideAt(sch, nowT())
-- r42: seen from inside, the car is its interior: its own outside (three parts) waits 300 m under it, none of it at the car
local function shellAt(q)
    local at, under = 0, 0
    for _, pr in ipairs(byModel("public_train_a")) do
        if math.sqrt((pr.pos.x - q.x) ^ 2 + (pr.pos.y - q.y) ^ 2) < 14 then
            if math.abs(pr.pos.z - q.z) < 8 then at = at + 1 elseif math.abs(pr.pos.z - q.z + 300) < 8 then under = under + 1 end
        end
    end
    return at, under
end
local alone, under = shellAt(pp)
check("r30 ncart client: up the spur the car runs alone (r42: its interior round the rider, its outside put away under it; logged)", pp.kind == "spur" and alone == 0 and under >= 3
    and H.find("ride #12: the car runs alone now %(spur, .-%): 3 props") ~= nil, { kind = pp.kind, alone = alone, under = under })
local liftL = sch.legs[5]
H.run(H.now + math.floor(((liftL.t0 + liftL.t1) / 2 - nowT()) * 1000))
local deck = byModel("int_mlt_jp_arasaka_a_floor_a_l600")
local track = byModel("railtrack_a_trough_single")
pp = NC.rideAt(sch, nowT())
local fz = pp.z - sch.dtrain
check("r31 ncart client: in the train elevator the lift table rides under the car: its track (the trough, its top the car's "
    .. "floor) on its deck (6 x 24 m, 0.62 m under)", pp.kind == "lift" and #deck == 1 and #track == 1 and deck[1].collision == false
    and track[1].collision == false and math.abs(deck[1].pos.z - (fz - 0.62)) < 0.3 and math.abs(track[1].pos.z - (fz - 0.305)) < 0.3,
    { deck = deck[1] and deck[1].pos, track = track[1] and track[1].pos, fz = fz })
-- r36: onto the Resort Line the car goes on by itself (backing past the turnout, changing ends, running on): no change
-- of trains, no fade
local iBack
for i, g in ipairs(sch.legs) do if g.kind == "back" then iBack = i end end
local runL = sch.legs[iBack + 2]
H.run(H.now + math.floor(((runL.t0 + runL.t1) / 2 - nowT()) * 1000))
pp = NC.rideAt(sch, nowT())
alone, under = shellAt(pp)
local tk = byModel("railtrack_a_trough_single")
check("r36 ncart client: on the Resort Line the car runs on by itself (its interior, no outside at it), no fade on the way (no change of "
    .. "trains); the lift table left in the Resort Line's bay (logged)", pp.kind == "run" and pp.link == true and alone == 0 and under >= 3 and
    #fades == fadesBefore and H.find("changing into train") == nil and #tk == 1 and
    math.abs(tk[1].pos.z - (NC.lift.landings.RS - 0.305)) < 0.5 and H.find("ride #12: the lift table left in the bay") ~= nil,
    { kind = pp.kind, alone = alone, under = under, fades = #fades - fadesBefore, join = sch.join })
H.run(H.now + math.floor((runL.t1 - nowT()) * 1000) + 500)
check("r36 ncart client: ...to the end of its run (" .. tostring(sch.join) .. "): still no fade, the car where the schedule says",
    #fades == fadesBefore and (sch.join == "express" and NC.rideAt(sch, nowT()).kind == "run" or NC.rideAt(sch, nowT()).kind == "line"),
    { fades = #fades - fadesBefore, kind = NC.rideAt(sch, nowT()).kind })

-- 3. the view taken away and not given back: lost, told to the server
view.held, view.active, view.refuse = false, nil, "camera_unavailable"
H.run(H.now + 6000)
local lost = lastSent("crystal_palace:ncart:lost")
check("r30 ncart client: the view lost (taken back 3 times in vain): the server is told, the avatar seen again", lost and
    lost.payload.id == 12 and lost.payload.why == "camera_unavailable" and puppet.visible == true and count(cams) == 0, lost and lost.payload)
view.refuse = nil
start({ op = "end", id = 12, why = "the view was lost: camera_unavailable" })
H.run(H.now + 300)

-- 4. a ride in the train when the resource stops: the view given back
sch = startFor(13, "NC15", "NC16")
H.run(H.now + 2000)
check("r30 ncart client: a third ride in the train", view.held and puppet.visible == false)
for _, fn in ipairs(H.net["crystal_palace:ncart:release"] or {}) do fn({ id = 99, why = "arrived", place = true }) end
H.run(H.now + 500)
check("r30.1 ncart client: a ride end for another ride: logged, dropped (the view kept)", view.held and H.find(
    "a stray ride end from the server %(99%): dropped") ~= nil)
for _, fn in ipairs(H.handlers["onResourceStop"] or {}) do fn("crystal_palace") end
H.run(H.now + 300)
check("r30 ncart client: the resource stopping gives the view back (logged)", not view.held and puppet.visible == true and
    #byModel("ue_metro") == 0 and H.find("ride #13: the view in the train let go %(the resource stopped%)") ~= nil)
check("r30 ncart client: no Lua errors", (H.errors or 0) == 0, H.errors)
return results
end

return T
