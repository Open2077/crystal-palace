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

Open77 = {
    time = { monotonic = mono },
    character = { position = function() return player.x, player.y, player.z end },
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
local function nKind(k) local n = 0 for _, p in pairs(props) do if (k == "light" and p.kind == "light") or (k == "cloud" and
    type(p.model) == "string" and p.model:find("clouds_roof_ballons", 1, true)) then n = n + 1 end end return n end
local function state(st, dur, t0, seq)
    for _, fn in ipairs(H.net["crystal_palace:studio:state"] or {}) do
        fn({ v = "0.36.0", state = st, dur = dur or 0, t0 = t0, age = 0, seq = seq, by = "Rhea (1)" })
    end
end
local function asked(name) local n = 0 for _, m in ipairs(sent) do if m.name == name then n = n + 1 end end return n end

run(3000)
check("r37.4 studio client: the start line -- the studio, its lights and clouds, where it is drawn, the call point's key",
    H.find("studio: 0%.36%.0: the Sky Studio at %-15001%.0 10519%.4 %(floor 15416%.02; 12%.0 x 7%.6 m; 3%.964 m down in its pit%), "
        .. "4 lights, 16 clouds; drawn within 160 m") ~= nil)
check("r37.4 studio client: 300 m away nothing is drawn; it asks the server for the state (hello)", count(props) == 0 and
    asked("crystal_palace:studio:hello") >= 1)
check("r37.4 studio client: down until the server says otherwise -- its sector off here", CrystalPalace.sectorOff.STU == true)

-- the server says down; the player walks up onto the deck by it
state("down", 0, nil, 0)
player = { x = ST.pillar.x + 0.8, y = ST.pillar.y, z = ST.deck + 0.05 }
run(800)
local b = body()
check("r37.4 studio client: near, drawn -- its model 3.964 m down (its roof 6 mm proud of the deck's floor), no collision; "
    .. "its 4 lights and 16 clouds with it", b and math.abs(b.pos.z - (ST.floor - ST.drop)) < 1e-6 and b.yaw == ST.yaw and
    b.collision == false and nKind("light") == 4 and nKind("cloud") == 16, b and b.pos)
local okC = true
for _, p in pairs(props) do
    if p.kind ~= "light" and p.model ~= ST.body then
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
            if p.kind == "light" then
                for _, l in ipairs(ST.lights) do if math.abs(l.x - p.pos.x) < 1e-6 and math.abs(l.y - p.pos.y) < 1e-6 then base = l.z end end
            elseif p.model == "panel" then base = ST.floor + 2.0
            else for _, c in ipairs(ST.clouds) do if math.abs(c.x - p.pos.x) < 1e-6 and math.abs(c.y - p.pos.y) < 1e-6 then base = c.z end end end
            if not pz or not base or math.abs((pz - base) - off) > 1e-6 then okF, whyF = false, { t, p.model or p.kind, pz, base, off } end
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

-- lowering: halfway, then down; then far: everything dropped
local t1 = serverUnix()
state("lowering", 9000, t1, 3)
run(9300)
state("down", 0, nil, 4)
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
check("r37.4 studio client: /cp_studio_client says the state, the rides, the frames", H.find("studio: 0%.36%.0: down %(#4%)") ~= nil)
check("r37.4 studio client: no Lua errors, no failures", (H.errors or 0) == 0 and H.find("failed %(") == nil, H.errors)
return results
end
return T
