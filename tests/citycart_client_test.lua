-- crystal_palace client: NCART in Night City in a player's game (r33: client/citycart.lua with shared/citycart_data.lua,
-- shared/citycart.lua and client/clock.lua). Run by run_tests.py after harness.lua and shared/station.lua. A small engine
-- stands in for the game (as for the palace's NCART ride, ncart_ride31_client_test.lua): props, cards, the NativeUI
-- screen, the game's sounds, Open77.travel.teleport moving the body at the end of the frame, a scripted camera attached
-- to the body (attachTo 0) until detached, Open77.camera.view() what the game drew. CITY_MODE: "nocamera" (a game
-- without scripted cameras), "noprops" (without props). The server is played by the test: the clock's answer, the
-- journey and the ride's start, the release.
local MODE = CITY_MODE
local U0 = 1795700000.25
local body = { x = 3000, y = 3000, z = 300, yaw = 0 }
local props, nextId = {}, 0
local anchors, anchorSeq = {}, 0
local tps, cams, camSeq = {}, {}, 0
local view = { held = false, active = nil, activations = 0, deactivations = 0, refuse = false }
local freeze, puppet, fades, sounds, sounds2d, sent, keys, docs = {}, {}, {}, {}, {}, {}, {}, {}

local function mono() return H.now / 1000 end
local function onBody(b, o)
    local t = math.rad(b.yaw)
    local c, s = math.cos(t), math.sin(t)
    return { x = b.x + c * o.x - s * o.y, y = b.y + s * o.x + c * o.y, z = b.z + o.z }
end
Open77 = {
    time = { monotonic = mono },
    character = { position = function() return body.x, body.y, body.z end },
    anchors = {
        create = function(o)
            anchorSeq = anchorSeq + 1
            anchors[anchorSeq] = { pos = o.position, pres = o.presentation, max = o.maxDistance, tag = o.tag, render = o.render,
                                   at = H.now, updates = 0 }
            return anchorSeq
        end,
        update = function(h, o)
            local a = anchors[h]
            if not a then return false, "unknown_anchor" end
            if o.presentation then a.pres = o.presentation end
            a.updates = a.updates + 1
            return true
        end,
        remove = function(h) if not anchors[h] then return false, "unknown_anchor" end anchors[h] = nil return true end,
    },
    ui = {
        create = function(o)
            local d = { opts = o, model = {}, visible = o.visible, handlers = {}, modelHandlers = {}, sets = {}, focused = 0 }
            for _, m in pairs(o.models or {}) do for k, v in pairs(m) do d.model[k] = v end end
            function d:merge(_, t) for k, v in pairs(t) do self.model[k] = v end end
            function d:set(_, k, v) self.model[k] = v self.sets[#self.sets + 1] = { k = k, v = v } end
            function d:show() self.visible = true end
            function d:hide() self.visible = false end
            function d:focus() self.focused = self.focused + 1 return true end
            function d:blur() self.blurred = (self.blurred or 0) + 1 end
            function d:on(kind, fn) self.handlers[kind] = fn end
            function d:onModel(ev, fn) self.modelHandlers[ev] = fn end
            function d:onEvent() end
            function d:scrollTo() end
            docs[#docs + 1] = d
            return d
        end,
    },
    props = {
        create = function(o)
            nextId = nextId + 1
            local id = tostring(nextId)
            props[id] = { model = o.model, pos = { x = o.position.x, y = o.position.y, z = o.position.z }, yaw = o.yaw,
                          pitch = o.pitch, collision = o.collision, appearance = o.appearance, moves = 0 }
            return id
        end,
        remove = function(id) if not props[id] then return false, "unknown_prop" end props[id] = nil return true end,
        setTransform = function(id, t)
            local p = props[id]
            if not p then return false, "unknown_prop" end
            p.pos = { x = t.position.x, y = t.position.y, z = t.position.z }
            p.yaw, p.pitch = t.yaw, t.pitch
            p.moves = p.moves + 1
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
            tps[#tps + 1] = { x = x, y = y, z = z, yaw = heading, at = H.now }
            SetTimeout(8, function() body.x, body.y, body.z, body.yaw = x, y, z, heading end)
            return true
        end,
    },
    players = {
        setLocalPuppetVisible = function(v) puppet[#puppet + 1] = v return true end,
        freezeRotation = function(on) freeze[#freeze + 1] = { on = on, at = H.now } return true end,
    },
    screen = { transition = function(kind, o) fades[#fades + 1] = { kind = kind, o = o, at = H.now } return "fade" .. #fades end },
    camera = {
        create = function(o)
            camSeq = camSeq + 1
            cams[camSeq] = { attached = o.attachTo == 0, off = o.offset, rot = o.rotation, pos = o.position, fov = o.fov, at = H.now,
                             sets = 0 }
            return camSeq
        end,
        setTransform = function(id, a, b)
            local c = cams[id]
            if not c then return false, "invalid_camera_id" end
            if c.attached then c.off, c.rot = a.position, a.rotation else c.pos, c.rot = { x = a.x, y = a.y, z = a.z }, b end
            c.sets = c.sets + 1
            return true
        end,
        detachFrom = function(id) if cams[id] then cams[id].attached = false cams[id].detachedAt = H.now end return true end,
        activate = function(id)
            if view.refuse then return false, "camera_unavailable" end
            view.held, view.active = true, id
            view.activations = view.activations + 1
            return true
        end,
        deactivate = function(o) view.held, view.active = false, nil view.deactivations = view.deactivations + 1 view.lastBlend = o and o.blendMs return true end,
        destroy = function(id) if cams[id] then cams[id].destroyed = H.now end if view.active == id then view.held, view.active = false, nil end return true end,
        cameras = function() return { held = view.held, holder = view.held and "crystal_palace" or nil, activeCamera = view.active } end,
        view = function()
            local c = view.active and cams[view.active]
            if not c then return nil end
            if c.attached then return { position = onBody(body, c.off or { x = 0, y = 0, z = 0 }) } end
            return { position = c.pos }
        end,
    },
    sfx = {
        play = function(ev, o) sounds[#sounds + 1] = { ev = ev, at = H.now, tag = o and o.tag } return "snd" .. #sounds end,
        play2d = function(ev) sounds2d[#sounds2d + 1] = ev return true end,
        stop = function() return true end,
    },
    notify = function(msg) sent[#sent + 1] = { name = "notify", payload = msg, at = H.now } return true end,
}
if MODE == "noprops" then Open77.props = nil end
if MODE == "nocamera" then Open77.camera = nil end
CrystalPalace.frameMs = 16
function RegisterKeyMapping(cmd, label, key, fn) keys[cmd] = { fn = fn, key = key, label = label } return true end
function TriggerServerEvent(name, payload)
    sent[#sent + 1] = { name = name, payload = payload, at = H.now }
    if name == "crystal_palace:clock" then
        SetTimeout(30, function()
            local unix = U0 + H.now / 1000
            SetTimeout(30, function() for _, fn in ipairs(H.net["crystal_palace:clock"] or {}) do fn({ unix = unix, t = payload.t, n = payload.n, city = CITY_ON }) end end)
        end)
    end
    return true
end

local function lastSent(name) for i = #sent, 1, -1 do if sent[i].name == name then return sent[i] end end end
local function countSent(name) local n = 0 for _, e in ipairs(sent) do if e.name == name then n = n + 1 end end return n end
local function nAnchors() local n = 0 for _ in pairs(anchors) do n = n + 1 end return n end
local function theAnchor() for _, a in pairs(anchors) do return a end end
local function soundAt(ev, from) for i = (from or 0) + 1, #sounds do if sounds[i].ev == ev then return sounds[i] end end end
local function had2d(ev, from) for i = (from or 0) + 1, #sounds2d do if sounds2d[i] == ev then return true end end return false end
local function dist(a, b) return math.sqrt((a.x - b.x) ^ 2 + (a.y - b.y) ^ 2 + ((a.z or 0) - (b.z or 0)) ^ 2) end

local T = {}
function T.run()
local results = {}
local function check(name, cond, detail) results[#results + 1] = { name = name, ok = cond and true or false, detail = detail } end
local CC = CrystalPalace.city
local S = CrystalPalace.cityClient
local function nowT() return U0 + H.now / 1000 - CC.EPOCH end
local function deliver(name, msg) for _, fn in ipairs(H.net[name] or {}) do fn(msg) end end
local function put(sid, where)
    local st = CC.stations[sid]
    local p = where and st.platforms[where] or st.arrival
    body.x, body.y, body.z = p[1], p[2], p[3]
end

H.run(H.now + 1500)
check("r33 city client: started -- 6 lines, 19 stations; the trains as this game's props, the stop list on NativeUI, the card, "
    .. "the keys (logged)", H.find("city: 0%.42%.0: 6 lines, 19 stations; trains " .. (MODE == "noprops" and "NOT shown %(no "
    .. "Open77%.props%)" or "as this game's props") .. "; the list NativeUI; the prompt card; key E ok, V ok") ~= nil and
    keys.cp_city_use and keys.cp_city_use.key == "E" and keys.cp_city_view and keys.cp_city_view.key == "V")
check("r33 city client: the server's clock asked for, answered; the trains run on it (logged)", countSent("crystal_palace:clock") >= 1
    and H.find("city: the trains run on the server's clock") ~= nil)

-- 1. the trains: out within 700 m of the player, two units of three parts each, where the timetable says, pitched
put("C08", "b")
H.run(H.now + 1200)
local Tn = nowT()
local okOut, outNote, nOut, okPose, poseNote, worstPose = true, nil, 0, true, nil, 0
for _, lid in ipairs(CC.order) do
    local tr = CC.trainAt(lid, Tn)
    local x, y = CC.pathAt(lid, tr.s)
    local d = math.sqrt((x - body.x) ^ 2 + (y - body.y) ^ 2)
    local t = S.trains[lid]
    if MODE ~= "noprops" and math.abs(d - 700) > 40 and ((d < 700) ~= (t ~= nil)) then
        okOut, outNote = false, ("%s %.0f m away: %s"):format(lid, d, t and "out" or "not out")
    end
    if t then
        nOut = nOut + 1
        if #t.ids ~= 6 then okOut, outNote = false, lid .. ": " .. #t.ids .. " props" end
        local us = CC.unitsAt(lid, tr.s, tr.par)
        for _, pid in ipairs(t.ids) do
            local p, q = props[pid.id], us[pid.u + 1]
            local dp = dist(p.pos, q)
            if dp > worstPose then worstPose = dp end
            if dp > 0.5 or math.abs(((p.yaw - q.yaw + 180) % 360) - 180) > 2.0 or math.abs(p.pitch - q.pitch) > 0.5 or
                p.collision ~= false or p.appearance ~= "on" then
                okPose, poseNote = false, ("%s unit %d: %.2f m off, yaw %.1f/%.1f, pitch %.2f/%.2f"):format(lid, pid.u, dp, p.yaw,
                    q.yaw, p.pitch, q.pitch)
            end
        end
    end
end
if MODE == "noprops" then
    check("r33 city client (no props): no trains drawn, nothing made", nOut == 0 and nextId == 0)
else
    check("r33 city client: at Arroyo the trains within 700 m are out (six props each: two units of three parts), the ones "
        .. "further are not (logged)", okOut and nOut >= 1 and H.find("city: the %a[%a ]+'s train comes into view %(") ~= nil,
        outNote or nOut)
    check("r33 city client: ...each unit where the timetable puts it (this frame), turned and pitched with the rails, "
        .. "no collision", okPose, poseNote or ("%.2f m at most"):format(worstPose))
    local moves0 = 0
    for _, p in pairs(props) do moves0 = moves0 + p.moves end
    H.run(H.now + 1000)
    local moves1 = 0
    for _, p in pairs(props) do moves1 = moves1 + p.moves end
    check("r33 city client: ...moved every frame (within 350 m; every 6th frame beyond)", moves1 - moves0 >= 6 * 60 * 0.15,
        moves1 - moves0)
    -- r36.5: made within 700 m, removed only beyond 800 m
    local lidH = nil
    for _, lid in ipairs(CC.order) do if S.trains[lid] then lidH = lid break end end
    local function placeFrom(lid, d)
        local tr = CC.trainAt(lid, nowT())
        local x, y, z = CC.pathAt(lid, tr.s)
        body.x, body.y, body.z = x + d, y, z
    end
    local made0 = nextId
    placeFrom(lidH, 760) H.run(H.now + 100)
    local kept = S.trains[lidH] ~= nil
    placeFrom(lidH, 850) H.run(H.now + 100)
    local removed = S.trains[lidH] == nil
    placeFrom(lidH, 760) H.run(H.now + 100)
    local notMade = S.trains[lidH] == nil
    placeFrom(lidH, 650) H.run(H.now + 100)
    local made = S.trains[lidH] ~= nil
    check("r36.5 city client: a train's props made within 700 m, removed only beyond 800 m -- a train along the edge of the "
        .. "view is not made and removed again and again", lidH ~= nil and kept and removed and notMade and made,
        { line = lidH, kept = kept, removed = removed, notMade = notMade, made = made, propsMade = nextId - made0 })
end

-- 2. the card: in the hall at the arrival marker; on the platform over the train's spot; none away
put("C08")
H.run(H.now + 1200)
local a = theAnchor()
local arr = CC.stations.C08.arrival
check("r33 city client: in Arroyo's hall a card at its arrival marker: the station, the lines and when their trains come, "
    .. "E to choose (logged)", nAnchors() == 1 and a.render == "card" and math.abs(a.pos.x - arr[1]) < 1e-6 and
    math.abs(a.pos.z - (arr[3] + 1.7)) < 1e-6 and a.pres.label == "NCART  Arroyo" and a.pres.key == "E" and
    a.pres.sublabel:find("^Santo Domingo Line [ih][ne][ %d:%(%)res]+  %-  Pacifica Line [ih][ne][ %d:%(%)res]+  %-  E: choose your "
        .. "stop$") ~= nil and H.find("city: the prompt at Arroyo %(C08, its hall%): ") ~= nil, a and a.pres)
local up0 = a and a.updates or 0
H.run(H.now + 3000)
check("r33 city client: ...the times count down on the card", a and a.updates > up0, a and a.updates)
put("C08", "a")
H.run(H.now + 1200)
local pa = CC.stations.C08.platforms.a
a = theAnchor()
check("r33 city client: on its platform the card stands over the train's spot there (the halls are often far under the "
    .. "platforms)", nAnchors() == 1 and a and math.abs(a.pos.x - pa[1]) < 1e-6 and math.abs(a.pos.z - (pa[3] + 2.2)) < 1e-6 and
    H.find("city: the prompt at Arroyo %(C08, its platform a%)") ~= nil, a and a.pos)
body.x, body.y, body.z = 3000, 3000, 300
H.run(H.now + 1200)
check("r33 city client: away from the stations: no card; the trains go in (logged)", nAnchors() == 0 and
    (MODE == "noprops" or (next(S.trains) == nil and H.find("city: the %a[%a ]+'s train goes out of view") ~= nil)))

-- 3. the stop list: E in the hall; every other station, the direct ones first (by line), then those with a change
put("C08")
H.run(H.now + 1200)
local s2 = #sounds2d
keys.cp_city_use.fn()
H.run(H.now + 100)
local d = docs[1]
local rows = d and d.model.rows or {}
local direct = 0
for _, r in ipairs(rows) do if r.legs == 1 then direct = direct + 1 end end
check("r33 city client: E: the stop list -- 18 stations, the four without a change first (the Pacifica Line's, then the Santo "
    .. "Domingo Line's), then the others (\"change at ...\"); the time to each (logged)", d and d.visible and d.model.mode == "pick"
    and d.model.here == "Arroyo" and #rows == 18 and direct == 4 and rows[1].id == "C19" and rows[1].group == "PACIFICA LINE" and
    rows[2].group == "SANTO DOMINGO LINE" and rows[5].group == "WITH A CHANGE" and rows[5].via:find("^change at ") ~= nil and
    rows[1].eta:find("^%d+:%d%d$") ~= nil and H.find("city: the stop list open at Arroyo: 18 stations %(4 without a change%)") ~= nil,
    #rows)
check("r33 city client: ...it takes the keyboard; the game's own NCART screen sound", d and d.focused >= 1 and had2d("ui_metro_open", s2))
d.handlers.keydown({ key = "down" })
d.handlers.keydown({ key = "down" })
d.handlers.keydown({ key = "up" })
check("r33 city client: ...up and down move the choice (the browse sound)", S.pick and S.pick.sel == 2 and d.model.sel == 1 and
    had2d("ui_metro_browse", s2))
d.handlers.keydown({ key = "enter" })
H.run(H.now + 100)
local b = lastSent("crystal_palace:city:board")
check("r33 city client: ...Enter asks the server for the journey (from here to the choice), the list closes (the select sound)",
    b and b.payload.from == "C08" and b.payload.to == rows[2].id and S.pick == nil and had2d("ui_metro_select_destination_and_close", s2)
    and H.find("city: journey asked: Arroyo %(C08%) %-> ") ~= nil, b and b.payload)
keys.cp_city_use.fn()
H.run(H.now + 100)
local s3 = #sounds2d
d.handlers.keydown({ key = "escape" })
check("r33 city client: ...Escape closes it without a journey (the close sound)", S.pick == nil and d.visible == false and
    had2d("ui_metro_close", s3) and countSent("crystal_palace:city:board") == 1)
keys.cp_city_use.fn()
H.run(H.now + 100)
d.modelHandlers.pick(0)
check("r33 city client: ...a click on a row chooses it too", countSent("crystal_palace:city:board") == 2 and
    lastSent("crystal_palace:city:board").payload.to == rows[1].id)
body.x, body.y, body.z = 3000, 3000, 300
H.run(H.now + 1200)

-- 4. the journey and the ride: the Pacifica Line from Arroyo to Pacifica Stadium
put("C08")
H.run(H.now + 600)
local g = CC.leg("PL", "C08", "C19", nowT() + 30)
deliver("crystal_palace:city:journey", { op = "start", id = 7, from = "C08", to = "C19", legs = { { line = "PL", from = "C08", to = "C19",
    Tb = g.Tb, Ta = g.Ta } }, seconds = g.Ta - nowT() })
H.run(H.now + 1200)
a = theAnchor()
check("r33 city client: a journey: the strip says when the train comes (stay at the station); the card says your train",
    d.visible and d.model.mode == "ride" and d.model.what == "PACIFICA LINE" and d.model.now:find("^Your train comes in %d+:%d%d %-%- "
    .. "stay at the station$") ~= nil and a and a.pres.sublabel:find("^Your train: the Pacifica Line to Pacifica Stadium in %d+:%d%d$")
    ~= nil and a.pres.key == nil, { now = d.model.now, card = a and a.pres.sublabel })
H.run(math.floor((g.Tb - nowT()) * 1000) + H.now)
local tps0, cams0, frz0 = #tps, camSeq, #freeze
local snd0 = #sounds
deliver("crystal_palace:city:ride", { op = "start", id = 7, leg = 1, legs = 1, line = "PL", from = "C08", to = "C19", fromName = "Arroyo",
    toName = "Pacifica Stadium", final = "Pacifica Stadium", Tb = g.Tb, Ta = g.Ta, unit = 1, seat = { u = 1, slot = 3, side = 1, j = 2 },
    passed = {}, body = "client" })
H.run(H.now + 2500)
local ack = lastSent("crystal_palace:city:view")
if MODE == "nocamera" then
    check("r33 city client (no scripted cameras): the server told at once that this game cannot ride in the train; the strip "
        .. "without keys (logged)", ack and ack.payload.id == 7 and ack.payload.ok == false and ack.payload.why ==
        "this game has no scripted cameras (Open77.camera)" and d.model.keys == "" and
        H.find("ride #7: cannot ride in the train here %(this game has no scripted cameras") ~= nil, ack and ack.payload)
    deliver("crystal_palace:city:release", { id = 7, why = "arrived", place = true })
    deliver("crystal_palace:city:journey", { op = "end", id = 7, why = "arrived" })
    H.run(H.now + 1000)
    check("r33 city client (no scripted cameras): the release and the end: nothing left (no ride, no journey)", S.ride == nil and
        S.journey == nil)
else
    local cam = cams[cams0 + 1]
    local SE = CC.SEATS
    local up = CC.FLOOR_DROP + 0.10 - 0.01
    check("r33 city client: the ride: the server told this game moves the body (ok, a seat)", ack and ack.payload.id == 7 and
        ack.payload.ok == true and ack.payload.body == "client" and ack.payload.why == "view: a seat", ack and ack.payload)
    check("r33 city client: ...the body onto the car's deck before the view goes in (logged)", #tps > tps0 and cam and
        tps[tps0 + 1].at <= cam.at and H.find("ride #7: the body on the car's deck in %d+ ms %([%d%.]+ m from it") ~= nil)
    check("r33 city client: ...the view attached to the body at the rider's seat (the right side's third: x 1.25, y -6, seated "
        .. "eyes, turned 70 degrees to the aisle), 72 degrees wide", cam and cam.attached and math.abs(cam.off.x - SE.x) < 1e-6 and
        math.abs(cam.off.y - (SE.y0 + 2 * SE.dy)) < 1e-6 and math.abs(cam.off.z - (up + 1.15)) < 1e-6 and
        math.abs(cam.rot.yaw - SE.yaw) < 1e-6 and cam.fov == 72 and view.active == cams0 + 1, cam and cam.off)
    check("r33 city client: ...the mouse kept from turning the body, the avatar hidden, the card gone", freeze[frz0 + 1] and
        freeze[frz0 + 1].on == true and puppet[#puppet] == false and nAnchors() == 0)
    local intId = S.ride and S.ride.interior
    local int = intId and props[intId]
    local p = CC.rideAt(g, 1, nowT())
    if MODE == "noprops" then
        check("r33 city client (no props): no interior, the ride goes on", S.ride and S.ride.interior == nil)
    else
        local h = math.rad(p.hdg)
        check("r33 city client: ...the car's own interior round the view (just ahead of the car's middle, over the rails)", int and
            int.model:find("ue_metro_train_01%.ent$") ~= nil and math.sqrt((int.pos.x - (p.x + math.cos(h) * 0.92)) ^ 2 +
            (int.pos.y - (p.y + math.sin(h) * 0.92)) ^ 2) < 0.5 and math.abs(int.pos.z - (p.z + 0.48)) < 0.1, int and int.pos)
    end
    check("r33 city client: ...the game's own NCART sound as the ride starts; the strip: the line, from > to, the keys",
        soundAt("v_metro_ue_int_enter", snd0) ~= nil and d.model.what == "PACIFICA LINE" and d.model.route ==
        "Arroyo  >  Pacifica Stadium" and d.model.keys == "V  VIEW (A SEAT)     E E  SKIP TO PACIFICA STADIUM", d.model.keys)
    -- the train stands (the line turns round here: its two halves of the dwell) and leaves: the body with the car every
    -- frame, never a jump
    local maxStep, frames, prevB = 0, 0, { x = body.x, y = body.y, z = body.z }
    local function track()
        local st = math.sqrt((body.x - prevB.x) ^ 2 + (body.y - prevB.y) ^ 2 + (body.z - prevB.z) ^ 2)
        if st > maxStep then maxStep = st end
        prevB = { x = body.x, y = body.y, z = body.z }
        frames = frames + 1
    end
    for _ = 1, 4000 do
        local tr = CC.trainAt("PL", nowT())
        if tr.state ~= "dwell" then break end
        H.run(H.now + 16)
        track()
    end
    for _ = 1, 187 do H.run(H.now + 16) track() end
    local leftSound = soundAt("v_metro_ue_int_speed_up", snd0)
    local tpsA, tA = #tps, H.now
    for _ = 1, 63 do H.run(H.now + 16) track() end
    local perFrame = (#tps - tpsA) / ((H.now - tA) / 16)
    p = CC.rideAt(g, 1, nowT())
    local bx, by, bz = p.x, p.y, p.floorZ + 0.01
    check("r33 city client: the train runs: the body moves with the car every frame, onto its deck, turned with it; the game's "
        .. "sound as it leaves", p.state == "run" and perFrame > 0.9 and math.sqrt((body.x - bx) ^ 2 + (body.y - by) ^ 2) < 0.8 and
        math.abs(body.z - bz) < 0.1 and leftSound ~= nil, { perFrame = perFrame, d = math.sqrt((body.x - bx) ^ 2 + (body.y - by) ^ 2) })
    -- the views: V four times round
    local offs = {}
    for k = 1, 4 do
        keys.cp_city_view.fn()
        H.run(H.now + 200)
        offs[k] = { x = cams[cams0 + 1].off.x, y = cams[cams0 + 1].off.y, z = cams[cams0 + 1].off.z, yaw = cams[cams0 + 1].rot.yaw }
    end
    check("r33 city client: V: the aisle, the front window (the leading cab, ahead of the rider's car or behind it), outside "
        .. "behind the car, the seat again (logged; the strip says it)", math.abs(offs[1].y + 7.5) < 1e-6 and
        math.abs(math.abs(offs[2].y) - 0) > 5 and math.abs(offs[3].y) > 20 and math.abs(offs[4].x - SE.x) < 1e-6 and
        H.find("ride #7: the view: the aisle") ~= nil and H.find("ride #7: the view: the front window") ~= nil and
        H.find("ride #7: the view: outside") ~= nil and H.find("ride #7: the view: a seat") ~= nil, offs)
    -- E twice: skip
    keys.cp_city_use.fn()
    H.run(H.now + 500)
    check("r33 city client: E once in the train: the strip asks for E again", d.model.now == "E again: skip to Pacifica Stadium" and
        countSent("crystal_palace:city:skip") == 0, d.model.now)
    keys.cp_city_use.fn()
    H.run(H.now + 100)
    check("r33 city client: ...E again: the server asked to skip to the stop (logged)", countSent("crystal_palace:city:skip") == 1 and
        lastSent("crystal_palace:city:skip").payload.id == 7 and H.find("ride #7: E twice: skipping to Pacifica Stadium") ~= nil)
    -- ride on to the stop (the server here does not skip): the sounds, no jump
    prevB = { x = body.x, y = body.y, z = body.z }
    for _ = 1, 20000 do
        if nowT() >= g.Ta + 2.0 then break end
        H.run(H.now + 16)
        track()
    end
    check("r33 city client: ...from the boarding (the line's turn at Arroyo, its two halves of the dwell) all the way to the "
        .. "stop the body never jumps (at most a frame's run at the line's speed)",
        maxStep < CC.speed * 0.016 * 2 + 0.05 and frames > 100, ("%.3f m in a frame"):format(maxStep))
    check("r33 city client: ...the game's sound as the train slows down for the stop", soundAt("v_metro_ue_int_slow_down", snd0) ~= nil)
    check("r33 city client: ...the measures every 10 s: the body moved with the car, the drawn view on it", H.find("ride #7: the "
        .. "body over the last 1%d s: %d+ frame%(s%), moved with the car in %d+, standing in %d+, 0 move%(s%) refused; the drawn view "
        .. "against the car: at most 0%.%d%d m off") ~= nil)
    if MODE ~= "noprops" then
        local own = S.trains.PL
        local moved = 0
        for _, pid in ipairs(own and own.ids or {}) do moved = moved + props[pid.id].moves end
        check("r33 city client: ...the rider's own train drawn round it, moved with it", own ~= nil and moved > frames * 3, moved)
    end
    -- the server's release at the stop
    local tpsR, fadesR = #tps, #fades
    deliver("crystal_palace:city:release", { id = 7, why = "arrived", place = true })
    H.run(H.now + 600)
    local c = cams[cams0 + 1]
    check("r33 city client: the release: under a fade the view lets go (a cut), the mouse and the avatar given back, the interior "
        .. "gone, the game's sound (logged with the ride's measures)", #fades > fadesR and fades[#fades].o.holdMs == 2600 and
        c.destroyed ~= nil and view.held == false and view.lastBlend == 0 and freeze[#freeze].on == false and puppet[#puppet] == true
        and S.ride == nil and (MODE == "noprops" or (intId ~= nil and props[intId] == nil)) and
        soundAt("v_metro_ue_int_exit", snd0) ~= nil and H.find("ride #7: the view in the train let go %(arrived, a cut under the "
        .. "fade%) after %d+ s, 0 time%(s%) taken back, view a seat, the body moved by this game") ~= nil and
        H.find("ride #7: the body over the whole ride: %d+ frame%(s%)") ~= nil)
    H.run(H.now + 1000)
    check("r33 city client: ...no move of the body after the release (the server sets it down)", #tps == tpsR, #tps - tpsR)
    deliver("crystal_palace:city:journey", { op = "end", id = 7, why = "arrived" })
    H.run(H.now + 300)
    check("r33 city client: the journey's end: the strip gone (logged)", S.journey == nil and S.ride == nil and d.visible == false and
        H.find("journey #7 over: arrived") ~= nil)

    -- 5. the server takes the body over; then the view is lost
    put("C19")
    H.run(H.now + 1500)
    local g2 = CC.leg("PL", "C19", "C08", nowT() + 5)
    H.run(math.floor((g2.Tb - nowT()) * 1000) + H.now + 100)
    local c0 = camSeq
    deliver("crystal_palace:city:ride", { op = "start", id = 8, leg = 1, legs = 1, line = "PL", from = "C19", to = "C08",
        fromName = "Pacifica Stadium", toName = "Arroyo", final = "Arroyo", Tb = g2.Tb, Ta = g2.Ta, unit = 0,
        seat = { u = 0, slot = 20, side = -1, j = 5 }, passed = {}, body = "client" })
    H.run(H.now + 3000)
    local tpsS = #tps
    deliver("crystal_palace:city:body", { id = 8, mode = "server", why = "its game left it 50 m from the car 3 times in a row" })
    H.run(H.now + 100)
    local cs = cams[c0 + 1]
    check("r33 city client: the server's word -- it moves the body from now on: the view detached from the body, the mouse given "
        .. "back, the game's own moves stop (logged)", cs and cs.attached == false and freeze[#freeze].on == false and
        H.find("ride #8: the server moves the body from now on %(the server's word: its game left it 50 m") ~= nil)
    for _ = 1, 4000 do
        if CC.trainAt("PL", nowT()).state ~= "dwell" then break end
        H.run(H.now + 16)
    end
    H.run(H.now + 2000)
    local pS = CC.rideAt(g2, 0, nowT())
    check("r33 city client: ...no more moves of the body by this game; the view placed in the world, in the car (within a frame "
        .. "of it)", #tps == tpsS and cs.pos and math.sqrt((cs.pos.x - pS.x) ^ 2 + (cs.pos.y - pS.y) ^ 2) < 12.0 and cs.sets > 50,
        { tps = #tps - tpsS, sets = cs.sets })
    view.refuse = true
    view.held = false
    H.run(H.now + 6000)
    local lost = lastSent("crystal_palace:city:lost")
    check("r33 city client: the view taken away and not given back three times: the server told the view is lost, the ride let "
        .. "go (logged)", lost and lost.payload.id == 8 and lost.payload.why == "camera_unavailable" and (S.ride == nil or S.ride.off) and
        H.find("ride #8: the view is lost %(camera_unavailable%)") ~= nil, lost and lost.payload)
    view.refuse = false
    deliver("crystal_palace:city:journey", { op = "end", id = 8, why = "the view was lost: camera_unavailable" })
    H.run(H.now + 300)
end

-- 5b. r42: this server runs open77_ncart too: this copy's trains, card and list go while it does
put("C08", "b")
H.run(H.now + 1500)
if MODE ~= "noprops" then check("r42 city client: (before) at Arroyo: trains out, the card there", next(S.trains) ~= nil and nAnchors() == 1) end
deliver("crystal_palace:city:on", { on = false })
H.run(H.now + 1500)
local nP = 0
for _ in pairs(props) do nP = nP + 1 end
keys.cp_city_use.fn()
H.run(H.now + 200)
check("r42 city client: open77_ncart runs the city's NCART: this copy's trains and card go in, E does nothing here (logged)", nP == 0 and
    next(S.trains) == nil and nAnchors() == 0 and S.pick == nil and H.find("city: open77_ncart runs the city's NCART on this server: this copy "
    .. "stands back") ~= nil, { props = nP, cards = nAnchors() })
deliver("crystal_palace:city:on", { on = true })
H.run(H.now + 1500)
check("r42 city client: ...and back once it does not", nAnchors() == 1 and (MODE == "noprops" or next(S.trains) ~= nil) and
    H.find("city: this copy runs the city's NCART again") ~= nil, nAnchors())

-- 6. the resource stops: everything in
put("C08", "b")
H.run(H.now + 1500)
TriggerEvent("onResourceStop", "crystal_palace")
H.run(H.now + 500)
local left = 0
for _ in pairs(props) do left = left + 1 end
check("r33 city client: the resource stops: every train in, no card, no list", left == 0 and nAnchors() == 0 and S.pick == nil and
    S.stopped == true, left)
local bad = {}
for _, l in ipairs(H.logs) do if l:find("failed:") then bad[#bad + 1] = l end end
check("r33 city client: nothing failed along the way (no \"failed\" in the log), no Lua errors", #bad == 0 and (H.errors or 0) == 0,
    bad[1] or H.errors)
return results
end

return T
