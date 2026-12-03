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
-- r37.6: the game's collision for the run: a scaled prop of a model that has some is solid (Open77 gives it a box collider
-- of its scaled bounds) -- here the aquarium's glass and the curated crate; the window glass has none (so the run proves
-- the studio tries the next glass and keeps the first solid one)
local AQ = "base\\environment\\decoration\\containers\\tanks\\aquarium\\aquarium_a_glass_middle_a.mesh"
local BOUNDS = {
    [ST.glass] = { mn = { -0.5, -0.5, 0 }, mx = { 0.5, 0.5, 1 } },
    [AQ] = { mn = { -1, -0.01, 0 }, mx = { 0, 0, 1 } },
    ["crate.cargo"] = { mn = { -0.58, -0.73, -0.003 }, mx = { 0.58, 0.73, 1.238 } },
}
local SOLIDM = { [AQ] = true, ["crate.cargo"] = true }
local rays = 0
local function raycast(a, b)
    rays = rays + 1
    local best
    for _, p in pairs(props) do
        local bd = BOUNDS[p.model]
        if SOLIDM[p.model] and p.collision ~= false and bd then
            local yw = math.rad(p.yaw or 0)
            local c, s = math.cos(yw), math.sin(yw)
            local function loc(q) local dx, dy = q.x - p.pos.x, q.y - p.pos.y return { c * dx + s * dy, -s * dx + c * dy, q.z - p.pos.z } end
            local A, B = loc(a), loc(b)
            local sc = p.scale or { x = 1, y = 1, z = 1 }
            local lo = { bd.mn[1] * sc.x, bd.mn[2] * sc.y, bd.mn[3] * sc.z }
            local hi = { bd.mx[1] * sc.x, bd.mx[2] * sc.y, bd.mx[3] * sc.z }
            local t0, t1, ok = 0, 1, true
            for k = 1, 3 do
                local d = B[k] - A[k]
                if math.abs(d) < 1e-12 then
                    if A[k] < lo[k] or A[k] > hi[k] then ok = false end
                else
                    local u0, u1 = (lo[k] - A[k]) / d, (hi[k] - A[k]) / d
                    if u0 > u1 then u0, u1 = u1, u0 end
                    t0, t1 = math.max(t0, u0), math.min(t1, u1)
                    if t0 > t1 then ok = false end
                end
            end
            if ok then
                local dist = t0 * math.sqrt((b.x - a.x) ^ 2 + (b.y - a.y) ^ 2 + (b.z - a.z) ^ 2)
                if not best or dist < best then best = dist end
            end
        end
    end
    if best then return { hit = true, distance = best, material = "glass.physmat" } end
    return { hit = false }
end
Open77 = {
    world = { raycast = raycast },
    players = { nearby = function(r, o)
        local org = o and o.origin
        if not org then return {} end
        local d = math.sqrt((player.x - org.x) ^ 2 + (player.y - org.y) ^ 2 + (player.z - org.z) ^ 2)
        if d <= r then return { { playerId = 1, distance = d, position = { x = player.x, y = player.y, z = player.z }, name = "Rhea", isLocal = true } } end
        return {}
    end },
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
-- a pane of its glass (the window glass or the aquarium's): its height one of the panes' (the test panes are 1 m tall, the
-- door's glass 2.33 m)
local PANE_H = {}
for _, q in ipairs(ST.panes) do PANE_H[("%.4f"):format(q.sz)] = true end
local function isPane(p) return (p.model == ST.glass or p.model == AQ) and p.scale and PANE_H[("%.4f"):format(p.scale.z)] == true end
local function nKind(k) local n = 0 for _, p in pairs(props) do if (k == "light" and p.kind == "light") or (k == "cloud" and
    type(p.model) == "string" and p.model:find("clouds_roof_ballons", 1, true)) or (k == "pane" and isPane(p)) or
    (k == "bar" and BARSET[p.model]) or (k == "chair" and p.model == ST.chairMesh) or (k == "solid" and p.model == "crate.cargo")
    then n = n + 1 end end return n end
local function state(st, dur, t0, seq)
    for _, fn in ipairs(H.net["crystal_palace:studio:state"] or {}) do
        fn({ v = "0.36.0", state = st, dur = dur or 0, t0 = t0, age = 0, seq = seq, by = "Rhea (1)" })
    end
end
local function asked(name) local n = 0 for _, m in ipairs(sent) do if m.name == name then n = n + 1 end end return n end

run(3000)
check("r37.4 studio client: the start line -- the studio, its lights and clouds, where it is drawn, the call point's key",
    H.find("studio: 0%.38%.0: the Sky Studio at %-15001%.0 10519%.4 %(floor 15416%.02; 12%.0 x 7%.6 m; 3%.964 m down in its pit%), "
        .. "6 lights, 44 clouds; drawn within 160 m") ~= nil)
check("r37.4 studio client: 300 m away nothing is drawn; it asks the server for the state (hello)", count(props) == 0 and
    asked("crystal_palace:studio:hello") >= 1)
local function secAt(x, y, z) local sc = CrystalPalace.sectorAt({ x = x, y = y, z = z }) return sc and sc.id end
check("r37.6 studio client: down until the server says otherwise -- its sector in its pit (the deck over its roof the Sky "
    .. "Deck's): its music and DJ's panel work down there", CrystalPalace.sectorOff.STU == nil and CrystalPalace.sectorZ.STU ~= nil and
    secAt(ST.x + 1, ST.y, ST.pitFloor + 0.05) == "STU" and secAt(ST.x + 1, ST.y, ST.deck + 0.05) == "T1",
    { secAt(ST.x + 1, ST.y, ST.pitFloor + 0.05), secAt(ST.x + 1, ST.y, ST.deck + 0.05) })

-- the server says down; the player walks up onto the deck by it
state("down", 0, nil, 0)
player = { x = ST.pillar.x + 0.8, y = ST.pillar.y, z = ST.deck + 0.05 }
run(800)
local b = body()
check("r37.4 studio client: near, drawn -- its model 3.964 m down (its roof 6 mm proud of the deck's floor), no collision; "
    .. "its 6 lights and 44 clouds with it (r37.5: more clouds); its glass not up (down, and the player on the deck)",
    b and math.abs(b.pos.z - (ST.floor - ST.drop)) < 1e-6 and b.yaw == ST.yaw and
    b.collision == false and nKind("light") == 6 and nKind("cloud") == 44 and nKind("pane") == 0, b and b.pos)
check("r37.6 studio client: down with the player on the deck, its bars, glass, chairs and door are not made (nobody sees "
    .. "them under the deck: they come with it, or for whoever is in its pit)", nKind("bar") == 0 and nKind("chair") == 0 and
    nKind("pane") == 0, { nKind("bar"), nKind("chair") })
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
check("r37.6 studio client: rising -- its sector both its pit and its up place (it rides)", CrystalPalace.sectorOff.STU == nil and
    secAt(ST.x + 1, ST.y, ST.pitFloor + 0.05) == "STU" and secAt(ST.x + 1, ST.y, ST.floor + 0.05) == "STU")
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
            elseif p.model == ST.glass and isPane(p) then
                for _, q in ipairs(ST.panes) do if math.abs(q.x - p.pos.x) < 1e-6 and math.abs(q.y - p.pos.y) < 1e-6 then base = q.z end end
            elseif p.model == "panel" then base = ST.floor + 2.0
            elseif p.model == ST.chairMesh or p.model == ST.leaf.frame then base = ST.floor        -- r37.6: they ride too
            elseif p.model == ST.glass and p.scale and math.abs(p.scale.z - ST.leaf.glass.h) < 1e-6 then base = ST.floor + ST.leaf.glass.z
            else for _, c in ipairs(ST.clouds) do if math.abs(c.x - p.pos.x) < 1e-6 and math.abs(c.y - p.pos.y) < 1e-6 then base = c.z end end end
            if BARSET[p.model] then -- (the bars: below)
            elseif (p.model == ST.glass or p.model == ST.chairMesh or p.model == ST.leaf.frame) and not pz then -- (made during the ride)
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

-- r37.6: real collision -- the game's glass tried once (the window glass has none here, the aquarium's has), its panes made
-- of the solid one; solid boxes in its furniture; the door; the chairs (at rest a while: the try takes up to 7 s)
run(8000)
check("r37.6 studio client: its glass tried for collision once, behind the media wall (a thin pane of each, a ray across): "
    .. "the window glass not solid, the aquarium's glass SOLID -- its panes are made of it now (logged)",
    H.find("its glass tried for collision in") ~= nil and H.find("the window glass: not solid") ~= nil and
    H.find("the aquarium's glass: SOLID %(the ray stopped at 0%.2%d m") ~= nil and
    H.find("Its panes are the aquarium's glass from now on: real collision") ~= nil)
local nAq, nSolidPane = 0, 0
for _, p in pairs(props) do if isPane(p) then
    if p.model == AQ then nAq = nAq + 1 end
    if p.collision ~= false then nSolidPane = nSolidPane + 1 end
end end
check("r37.6 studio client: at rest, its 15 panes are the aquarium's glass, solid (no collision = false), the window glass "
    .. "panes gone", nKind("pane") == 15 and nAq == 15 and nSolidPane == 15, { nKind("pane"), nAq, nSolidPane })
-- a ray across each pane's middle stops on it (its fitted box is the pane: 2.4 cm thick at its place)
local okR, whyR = true, nil
for i, q in ipairs(ST.panes) do
    local a = math.rad(q.yaw)
    local nx, ny = -math.sin(a), math.cos(a)                       -- the pane's own +y: across it
    if (q.x + nx - ST.x) ^ 2 + (q.y + ny - ST.y) ^ 2 < (q.x - nx - ST.x) ^ 2 + (q.y - ny - ST.y) ^ 2 then nx, ny = -nx, -ny end  -- from outside
    local cz = q.z + q.sz / 2
    local h = raycast({ x = q.x + nx, y = q.y + ny, z = cz }, { x = q.x - nx, y = q.y - ny, z = cz })
    if not (h.hit and math.abs(h.distance - (1.0 - q.sy / 2)) < 0.01) then okR, whyR = false, { i, h.hit, h.distance } end
end
check("r37.6 studio client: every pane is solid where it stands -- a ray across its middle from outside stops on its face "
    .. "(1 m out: at 0.988 m)", okR, whyR)
-- the fence lets the game do it now: no push through the glass
for _, q in ipairs({ { dmid, ST.d / 2 + 1.2 }, { dmid, ST.d / 2 - 0.3 }, { 0.5, 1.5 } }) do player = at(q[1], q[2], ST.floor + 0.02) run(250) end
local tpG, fenceLogs = #tps, H.count and H.count("fence: kept out of") or nil
player = at(0.5, ST.d / 2 + 0.5, ST.floor + 0.02)
run(300)
check("r37.6 studio client: with its glass proven solid the fence pushes nobody through the glass (the game's collision "
    .. "stops them; r37.5's push is the fallback only)", #tps == tpG, #tps - tpG)
-- the solid boxes: 13 (the counter, the PA stacks' subs and tops, the control post, the media wall, six chairs' bases)
local okS, whyS, nS = true, nil, 0
for _, p in pairs(props) do if p.model == "crate.cargo" then
    nS = nS + 1
    if p.collision == false or not p.scale then okS, whyS = false, p end
end end
check("r37.6 studio client: at rest, 13 solid boxes of the curated crate hidden in its counter, PA stacks, control post, media "
    .. "wall and chairs' bases, each scaled to its box", nS == #ST.solids and nS == 13 and okS, { nS, whyS })
check("r37.6 studio client: ... proven by rays (the counter, the media wall from the room, a chair's base: each stopped 0.40 m "
    .. "out), logged", H.find("its solid boxes tried %(crate%.cargo%): 3 of 3 proven") ~= nil)
local ctr
for _, b in ipairs(ST.solids) do if b.what == "the DJ's counter" then ctr = b end end
local ca, sa = math.cos(math.rad(ST.yaw)), math.sin(math.rad(ST.yaw))
local cxw, cyw = ST.x + ca * ctr.x - sa * ctr.y, ST.y + sa * ctr.x + ca * ctr.y
local hC = raycast({ x = cxw - sa * -2.0, y = cyw + ca * -2.0, z = ST.floor + 0.6 }, { x = cxw, y = cyw, z = ST.floor + 0.6 })
check("r37.6 studio client: the DJ's counter is solid from the DJ's side (a ray from 2 m behind it stops 0.37 m short of its "
    .. "middle: its box 0.74 m deep)", hC.hit and math.abs(hC.distance - (2.0 - ctr.sy / 2)) < 0.01, hC)
-- the chairs: six of the game's club chair, riding with it, facing the room; their places for client/seats.lua
local okCh, nCh = true, 0
for _, p in pairs(props) do if p.model == ST.chairMesh then
    nCh = nCh + 1
    if p.collision ~= false or math.abs(p.pos.z - ST.floor) > 1e-6 then okCh = false end
end end
local places = CrystalPalace.studioChairs()
check("r37.6 studio client: six club chairs (the game's tub chair) at their places, drawn only (each one's solid box is in "
    .. "its base), their places to sit on given to client/seats.lua (the floor under the seat, facing the room)",
    nCh == 6 and okCh and #places == 6 and math.abs(places[1].z - ST.floor) < 1e-6 and places[1].moving == false and
    math.abs(places[1].heading - ((ST.yaw + ST.chairs[1][3]) % 360)) < 1e-6, { nCh, okCh, places[1] })
-- the door: shut while nobody is near; open as someone comes to the doorway; shut after them
local function doorFrame() for _, p in pairs(props) do if p.model == ST.leaf.frame then return p end end end
local function doorGlass() for _, p in pairs(props) do if p.model == AQ and p.scale and math.abs(p.scale.z - ST.leaf.glass.h) < 1e-6 then return p end end end
local df = doorFrame()
local shutX = at(ST.leaf.x, ST.leaf.y, 0)
check("r37.6 studio client: its door -- the frame (the package's model) and its glass (the solid glass's mesh, drawn only) "
    .. "shut over the doorway while nobody is near", df and doorGlass() and doorGlass().collision == false and
    math.abs(df.pos.x - shutX.x) < 1e-6 and math.abs(df.pos.y - shutX.y) < 1e-6 and math.abs(df.pos.z - ST.floor) < 1e-6,
    df and df.pos)
player = at(ST.leaf.x, ST.d / 2 + 1.5, ST.floor + 0.02)          -- outside, coming to the door
run(1200)
df = doorFrame()
local openX = at(ST.leaf.x - ST.leaf.slide, ST.leaf.y, 0)
check("r37.6 studio client: ... someone at the doorway: it slides open on its track (the leaf behind the fixed glass) in "
    .. "0.6 s, its glass with it, logged", df and math.abs(df.pos.x - openX.x) < 1e-6 and math.abs(df.pos.y - openX.y) < 1e-6 and
    H.find("its door opens %(for Rhea%)") ~= nil, df and { df.pos, openX })
player = at(-3.0, 0.5, ST.floor + 0.02)                           -- in, away from the door
run(1200)
df = doorFrame()
check("r37.6 studio client: ... and shut again once nobody is near it", df and math.abs(df.pos.x - shutX.x) < 1e-6 and
    H.find("its door shuts %(nobody near it%)") ~= nil, df and df.pos)
-- riding: its glass drawn only, its solid boxes gone, its door shut -- then solid again at rest
local tL = serverUnix()
state("lowering", 9000, tL, 101)
run(4500)
local nSolidRide = 0
for _, p in pairs(props) do if isPane(p) and p.collision ~= false then nSolidRide = nSolidRide + 1 end end
check("r37.6 studio client: riding, its glass is drawn only (collision off: the riders move with it), its solid boxes gone",
    nKind("pane") == 15 and nSolidRide == 0 and nKind("solid") == 0, { nKind("pane"), nSolidRide, nKind("solid") })
run(5000)
state("rising", 9000, serverUnix(), 102)
run(9400)
state("up", 0, nil, 103)
run(1200)
nSolidPane = 0
for _, p in pairs(props) do if isPane(p) and p.collision ~= false then nSolidPane = nSolidPane + 1 end end
check("r37.6 studio client: ... at rest again: its glass solid again, its solid boxes back (the glass not tried again)",
    nKind("pane") == 15 and nSolidPane == 15 and nKind("solid") == 13 and H.count("its glass tried for collision in") == 1,
    { nKind("pane"), nSolidPane, nKind("solid") })

-- lowering: halfway, then down; then far: everything dropped
local t1 = serverUnix()
state("lowering", 9000, t1, 11)
run(9300)
state("down", 0, nil, 12)
run(300)
check("r37.4 studio client: lowered back into its pit (roof 6 mm proud), the rider with it; its sector in its pit again",
    math.abs(body().pos.z - (ST.floor - ST.drop)) < 1e-9 and math.abs(props[rid].pos.z - (ST.floor + 2.0 - ST.drop)) < 1e-9 and
    secAt(ST.x + 1, ST.y, ST.pitFloor + 0.05) == "STU" and secAt(ST.x + 1, ST.y, ST.deck + 0.05) == "T1")
player = { x = ST.x + 400, y = ST.y, z = ST.deck }
run(800)
check("r37.4 studio client: 400 m away everything of it is dropped (the rider is its owner's)", body() == nil and nKind("light") == 0 and
    nKind("cloud") == 0 and H.find("dropped %(400 m away%)") ~= nil)
H.command("cp_studio_client", 0, {})
run(100)
check("r37.4 studio client: /cp_studio_client says the state, the rides, the frames (r37.6: its glass, solid boxes, door, chairs)",
    H.find("studio: 0%.38%.0: down %(#12%)") ~= nil and H.find("studio: 0%.38%.0: its glass solid: the aquarium's glass") ~= nil)
check("r37.4 studio client: no Lua errors, no failures", (H.errors or 0) == 0 and H.find("failed %(") == nil, H.errors)
return results
end
return T
