-- crystal_palace client: r37.4 -- the Sky Studio drawn in a player's game, raised and lowered on the server's clock
-- (client/clock.lua and client/studio.lua). Run by run_tests.py after harness.lua and shared/station.lua. Open77's local
-- props are recorded (made, moved, dropped: every move with the frame it came in); the server's clock is a wall clock U0
-- seconds ahead of the game's monotonic one, answered after a round trip; anchors (the call point's card) are recorded.
local L = CrystalPalace.layout
local ST = L.studio
local U0 = 1795300000.5
local player = { x = ST.x + 300, y = ST.y, z = ST.deck + 0.3 }
local props, nextId, frame = {}, 0, 0
local rec = { created = 0, removed = 0, moved = 0 }
local cards = {}
local sent = {}
local keys = {}
function RegisterKeyMapping(id, label, key, fn) keys[id] = { label = label, key = key, fn = fn } return true, key end

local function mono() return H.now / 1000 end
local function serverUnix() return U0 + H.now / 1000 end

local tps = {}
Open77 = {
    time = { monotonic = mono },
    character = { position = function() return player.x, player.y, player.z end,
                  state = function() return { forward = { x = 0, y = 1, z = 0 }, yaw = 0 } end },
    travel = { teleport = function(x, y, z, h)
        tps[#tps + 1] = { x = x, y = y, z = z, h = h, at = H.now }
        player = { x = x, y = y, z = z }
        return true
    end },
    anchors = { create = function(o) cards[#cards + 1] = { o = o, on = true } return #cards end,
                remove = function(h) if cards[h] then cards[h].on = false end return true end },
    props = {
        create = function(o)
            nextId = nextId + 1
            local id = tostring(nextId)
            props[id] = { model = o.model, kind = o.kind, light = o.light, scale = o.scale, pos = { x = o.position.x, y = o.position.y,
                          z = o.position.z }, yaw = o.yaw, collision = o.collision, moves = 0, frames = {} }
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
            p.yaw, p.moves = t.yaw, p.moves + 1
            p.frames[H.now] = p.pos.z
            rec.moved = rec.moved + 1
            return true
        end,
    },
}
CrystalPalace.frameMs = 33          -- a slow game: 30 frames a second
CrystalPalace.djBarsAt = function(n, t)   -- the DJ booth's levels (client/djbooth.lua), moving
    local o = {}
    for i = 1, n do o[i] = 50 + 45 * math.sin(t * 6.0 + i) end
    return o
end

function TriggerServerEvent(name, payload)
    sent[#sent + 1] = { name = name, payload = payload, at = H.now }
    if name == "crystal_palace:clock" then
        local unix = serverUnix()
        SetTimeout(40, function()
            for _, fn in ipairs(H.net["crystal_palace:clock"] or {}) do fn({ unix = unix + 0.02, t = payload.t, n = payload.n }) end
        end)
    end
    return true
end

local T = {}
function T.run()
local results = {}
local function check(name, cond, detail) results[#results + 1] = { name = name, ok = cond and true or false, detail = detail } end
local function run(ms) H.run(H.now + ms) end
local function count(t) local n = 0 for _ in pairs(t) do n = n + 1 end return n end
local function body() for id, p in pairs(props) do if p.model == ST.body then return p, id end end end
local BARSET = {}
for _, m in ipairs(ST.bars.meshes) do BARSET[m] = true end
local function nKind(k) local n = 0 for _, p in pairs(props) do if (k == "light" and p.kind == "light") or (k == "cloud" and
    type(p.model) == "string" and p.model:find("clouds_roof_ballons", 1, true)) or (k == "pane" and p.model == ST.glass) or
    (k == "bar" and BARSET[p.model]) then n = n + 1 end end return n end
local function state(st, dur, t0, seq)
    for _, fn in ipairs(H.net["crystal_palace:studio:state"] or {}) do
        fn({ v = "0.36.0", state = st, dur = dur or 0, t0 = t0, age = 0, seq = seq, by = "Rhea (1)" })
    end
end
local function asked(name) local n = 0 for _, m in ipairs(sent) do if m.name == name then n = n + 1 end end return n end

run(3000)
check("r37.4 studio client: the start line -- the studio, its lights and clouds, where it is drawn, the call point's key",
    H.find("studio: 0%.37%.0: the Sky Studio at %-15001%.0 10519%.4 %(floor 15416%.02; 12%.0 x 7%.6 m; 3%.964 m down in its pit%), "
        .. "6 lights, 44 clouds; drawn within 160 m") ~= nil)
check("r37.4 studio client: 300 m away nothing is drawn; it asks the server for the state (hello)", count(props) == 0 and
    asked("crystal_palace:studio:hello") >= 1)
check("r37.4 studio client: down until the server says otherwise -- its sector off here", CrystalPalace.sectorOff.STU == true)

-- the server says down; the player walks up onto the deck by it
state("down", 0, nil, 0)
player = { x = ST.pillar.x + 0.8, y = ST.pillar.y, z = ST.deck + 0.05 }
run(800)
local b = body()
check("r37.4 studio client: near, drawn -- its model 3.964 m down (its roof 6 mm proud of the deck's floor), no collision; "
    .. "its 6 lights and 44 clouds with it (r37.5: more clouds); its glass not up (down, and the player on the deck)",
    b and math.abs(b.pos.z - (ST.floor - ST.drop)) < 1e-6 and b.yaw == ST.yaw and
    b.collision == false and nKind("light") == 6 and nKind("cloud") == 44 and nKind("pane") == 0, b and b.pos)
check("r37.5 studio client: near it, its 40 bars up (props in the ledge's slot)", nKind("bar") == #ST.bars.x and #ST.bars.x == 40,
    nKind("bar"))
local okC = true
for _, p in pairs(props) do
    if p.kind ~= "light" and p.model ~= ST.body and type(p.model) == "string" and p.model:find("clouds_roof", 1, true) then
        local c
        for _, cc in ipairs(ST.clouds) do if math.abs(cc.x - p.pos.x) < 1e-6 and math.abs(cc.y - p.pos.y) < 1e-6 then c = cc end end
        if not (c and math.abs(p.pos.z - (c.z - ST.drop)) < 1e-6 and p.scale and p.scale.x == c.scale and p.collision == false) then okC = false end
    end
end
check("r37.4 studio client: Cloud Nine's clouds under its ceiling, each at its scale, down with it", okC)
check("r37.4 studio client: at the call point, its card (Call the Sky Studio up, staff only, E)", #cards >= 1 and cards[#cards].on and
    cards[#cards].o.presentation.label == "Call the Sky Studio up" and cards[#cards].o.presentation.key == "E")

-- a rider (a DJ screen's panel) joins while it is down
local rid = Open77.props.create({ model = "panel", position = { x = ST.x, y = ST.y - 3.0, z = ST.floor + 2.0 - ST.drop }, yaw = 0.0 })
CrystalPalace.studioRide(rid, { x = ST.x, y = ST.y - 3.0, z = ST.floor + 2.0 }, 0.0, "a test panel")

-- E: asks the server
keys.cp_studio_call.fn()
run(100)
local call
for _, m in ipairs(sent) do if m.name == "crystal_palace:studio:call" then call = m.payload end end
check("r37.4 studio client: E at the call point asks the server to call it up", call and call.want == "up", call)

-- the server: rising, 9 s, from now on its clock
local t0 = serverUnix()
state("rising", 9000, t0, 1)
run(100)
check("r37.4 studio client: rising -- its sector on here", CrystalPalace.sectorOff.STU == nil)
run(4400)
b = body()
local e = 4.5 / 9.0
local want = -ST.drop * (1 - e * e * (3 - 2 * e))
check("r37.4 studio client: half way through the ride (4.5 s of 9) it is half way up (eased) on the server's clock",
    b and math.abs((b.pos.z - ST.floor) - want) < 0.12, b and { b.pos.z - ST.floor, want })
-- every frame of the ride: the body, every light, every cloud and the rider at the same height offset, in the same frame
local okF, whyF, nF = true, nil, 0
for t, z in pairs(b.frames) do
    nF = nF + 1
    local off = z - ST.floor
    for _, p in pairs(props) do
        if p ~= b then
            local pz = p.frames[t]
            local base
            if BARSET[p.model] then base = nil pz = nil
            elseif p.kind == "light" then
                for _, l in ipairs(ST.lights) do if math.abs(l.x - p.pos.x) < 1e-6 and math.abs(l.y - p.pos.y) < 1e-6 then base = l.z end end
            elseif p.model == ST.glass then
                for _, q in ipairs(ST.panes) do if math.abs(q.x - p.pos.x) < 1e-6 and math.abs(q.y - p.pos.y) < 1e-6 then base = q.z end end
            elseif p.model == "panel" then base = ST.floor + 2.0
            else for _, c in ipairs(ST.clouds) do if math.abs(c.x - p.pos.x) < 1e-6 and math.abs(c.y - p.pos.y) < 1e-6 then base = c.z end end end
            if BARSET[p.model] then -- (the bars: below)
            elseif p.model == ST.glass and not pz then -- (a pane made during the ride: from its first frame)
            elseif not pz or not base or math.abs((pz - base) - off) > 1e-6 then okF, whyF = false, { t, p.model or p.kind, pz, base, off } end
        end
    end
end
check("r37.4 studio client: in every frame of the ride every part (model, lights, clouds, the rider) moved together -- the "
    .. "same height, the same frame (nothing slides against the frame, whatever the frame rate)", okF and nF >= 100, { whyF, nF })
run(5000)
b = body()
state("up", 0, nil, 2)
run(300)
check("r37.4 studio client: the ride over: up exactly -- its floor at the deck's (2 cm over), logged", math.abs(body().pos.z - ST.floor) < 1e-9 and
    H.find("the ride %(rising%) is over here: %d+ frames") ~= nil)
check("r37.4 studio client: up, the call point's card says send it down", cards[#cards].on and
    cards[#cards].o.presentation.label == "Send the Sky Studio down")
check("r37.4 studio client: the music console and the DJ screens may come (CrystalPalace.studioState: up, offset 0)",
    CrystalPalace.studioState() == "up" and CrystalPalace.studioOffset() == 0)
check("r37.5 studio client: up, its glass is up -- the game's window glass, every pane, at its place",
    nKind("pane") == #ST.panes and #ST.panes == 15, nKind("pane"))
-- the bars dance: heights over the ledge between hmin and hmax, changing
local hs0, okB = {}, true
for _, p in pairs(props) do if BARSET[p.model] then hs0[#hs0 + 1] = p.pos.z end end
run(400)
local changed, nb = 0, 0
for _, p in pairs(props) do
    if BARSET[p.model] then
        nb = nb + 1
        local top = p.pos.z + ST.bars.len - (ST.floor + ST.bars.z0)
        if top < ST.bars.hmin - 1e-6 or top > ST.bars.hmax + 1e-6 then okB = false end
        if math.abs(p.pos.z - (hs0[nb] or p.pos.z)) > 1e-4 then changed = changed + 1 end
    end
end
check("r37.5 studio client: the bars dance -- each one's top between 3.5 cm and 48 cm over the ledge, moving with the levels",
    okB and nb == 40 and changed >= 30, { nb, changed })
-- the fence: in by the doorway, out of the glass
local function at(lx, ly, z)
    local a = math.rad(ST.yaw)
    return { x = ST.x + math.cos(a) * lx - math.sin(a) * ly, y = ST.y + math.sin(a) * lx + math.cos(a) * ly, z = z }
end
local dmid = (ST.fence.door[1] + ST.fence.door[2]) / 2
for _, q in ipairs({ { dmid, ST.d / 2 + 1.2 }, { dmid, ST.d / 2 - 0.3 }, { 0.5, 1.5 } }) do   -- in by the doorway
    player = at(q[1], q[2], ST.floor + 0.02)
    run(250)
end
local tp0 = #tps
player = at(0.5, ST.d / 2 + 0.5, ST.floor + 0.02)      -- through the front glass (not the doorway)
run(200)
local back = tps[#tps]
check("r37.5 studio client: the fence -- walked through its glass, the body is put back inside (logged)",
    #tps > tp0 and back and math.abs(back.x - at(0.5, 1.5, 0).x) < 1e-6 and math.abs(back.y - at(0.5, 1.5, 0).y) < 1e-6 and
    H.find("fence: kept out of") ~= nil, { #tps - tp0 })
player = at(dmid, ST.d / 2 - 0.3, ST.floor + 0.02)     -- in the doorway
run(200)
local tp1 = #tps
player = at(dmid, ST.d / 2 + 1.2, ST.floor + 0.02)     -- out by the doorway
run(300)
check("r37.5 studio client: ... in and out by the doorway freely", #tps == tp1, #tps - tp1)
-- the control post inside: its card, E asks the server
for _, q in ipairs({ { dmid, ST.d / 2 - 0.3 }, { 0.5, 1.5 } }) do                             -- back in by the doorway
    player = at(q[1], q[2], ST.floor + 0.02)
    run(250)
end
player = { x = ST.button.x + 0.6 * math.cos(math.rad(ST.yaw)), y = ST.button.y + 0.6 * math.sin(math.rad(ST.yaw)), z = ST.floor + 0.02 }
run(600)
local card
for _, c in ipairs(cards) do if c.on and c.o.tag == "sky-studio-inside" then card = c end end
check("r37.5 studio client: at the control post inside, its card (Take the Sky Studio down (with you), E)",
    card and card.o.presentation.label == "Take the Sky Studio down (with you)" and card.o.presentation.key == "E")
keys.cp_studio_call.fn()
run(100)
local inside = 0
for _, m in ipairs(sent) do if m.name == "crystal_palace:studio:inside" then inside = inside + 1 end end
check("r37.5 studio client: E there asks the server (the control post inside)", inside == 1, inside)
-- the server: lowering, with riders -- this game rides with it
local tpR = #tps
local tR = serverUnix()
for _, fn in ipairs(H.net["crystal_palace:studio:state"] or {}) do
    fn({ v = "0.37.0", state = "lowering", dur = 9000, t0 = tR, age = 0, seq = 7, by = "Rhea (1)", riders = true })
end
run(4500)
local mid = tps[#tps]
check("r37.5 studio client: riding down with it -- its body moved with the floor every frame (half way: half way down)",
    #tps - tpR >= 100 and mid and mid.z < ST.floor - 0.5 and mid.z > ST.floor - ST.drop + 0.5 and H.find("riding the studio down") ~= nil,
    { #tps - tpR, mid and mid.z })
run(5000)
for _, fn in ipairs(H.net["crystal_palace:studio:state"] or {}) do
    fn({ v = "0.37.0", state = "down", dur = 0, seq = 8, by = "Rhea (1)", riders = true })
end
run(400)
local last = tps[#tps]
check("r37.5 studio client: ... down in its pit: the body on its floor, the ride over (logged); its glass still up (in its pit)",
    last and math.abs(last.z - (ST.pitFloor + 0.02)) < 0.01 and H.find("the ride with the studio is over") ~= nil and
    nKind("pane") == #ST.panes, { last and last.z, ST.pitFloor, nKind("pane") })
-- back up (the player in its pit) for the rest of the run
for _, fn in ipairs(H.net["crystal_palace:studio:state"] or {}) do
    fn({ v = "0.37.0", state = "rising", dur = 9000, t0 = serverUnix(), age = 0, seq = 9, by = "Rhea (1)", riders = true })
end
run(9400)
for _, fn in ipairs(H.net["crystal_palace:studio:state"] or {}) do fn({ v = "0.37.0", state = "up", dur = 0, seq = 10 }) end
run(400)
check("r37.5 studio client: ... and up again with it, standing on its floor at the deck", math.abs(tps[#tps].z - (ST.floor + 0.02)) < 0.01,
    tps[#tps].z)

-- lowering: halfway, then down; then far: everything dropped
local t1 = serverUnix()
state("lowering", 9000, t1, 11)
run(9300)
state("down", 0, nil, 12)
run(300)
check("r37.4 studio client: lowered back into its pit (roof 6 mm proud), the rider with it; its sector off again",
    math.abs(body().pos.z - (ST.floor - ST.drop)) < 1e-9 and math.abs(props[rid].pos.z - (ST.floor + 2.0 - ST.drop)) < 1e-9 and
    CrystalPalace.sectorOff.STU == true)
player = { x = ST.x + 400, y = ST.y, z = ST.deck }
run(800)
check("r37.4 studio client: 400 m away everything of it is dropped (the rider is its owner's)", body() == nil and nKind("light") == 0 and
    nKind("cloud") == 0 and H.find("dropped %(400 m away%)") ~= nil)
H.command("cp_studio_client", 0, {})
run(100)
check("r37.4 studio client: /cp_studio_client says the state, the rides, the frames", H.find("studio: 0%.37%.0: down %(#12%)") ~= nil)
check("r37.4 studio client: no Lua errors, no failures", (H.errors or 0) == 0 and H.find("failed %(") == nil, H.errors)
return results
end
return T
