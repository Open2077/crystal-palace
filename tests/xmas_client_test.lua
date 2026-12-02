-- crystal_palace client: the Sky Deck's Christmas tree alive in a player's game (client/clock.lua and client/xmas.lua,
-- r29). Run by run_tests.py after harness.lua and shared/station.lua, with client/clock.lua and client/xmas.lua. A
-- stand-in for Open77's local props records every prop (model, kind, light, place, yaw, every move and patch); the
-- server's clock is a wall clock U0 seconds ahead of the game's monotonic one, answered after a round trip. XMAS_MODE:
--   nil         the player walks up to the tree: the train, the strands, the glows and the lamp; where each car is, how
--               fast, the show, leaving and coming back, /cp_xmas, the resource stopping
--   "noanswer"  the server does not answer at first: the train comes out on the game's own clock after 4 s, then moves
--               onto the server's when it answers
--   "noprops"   a game without Open77.props: nothing happens but one log line
local L = CrystalPalace.layout
local X = L.xmas
local MODE = XMAS_MODE
local U0 = 1795300000.5
local MONO0 = (MODE == "noanswer") and 7000.0 or 0.0
local EPOCH = 1790000000
local player = { x = L.points.skyport.x, y = L.points.skyport.y, z = L.points.skyport.z }
local props, nextId = {}, 0
local rec = { created = 0, removed = 0, moved = 0, updated = 0 }
local failCreates = 0      -- r36: the next n creates are refused as the game does while the world loads at a join
local sent = {}
local answering = MODE ~= "noanswer"

local function mono() return MONO0 + H.now / 1000 end
local function serverUnix() return U0 + H.now / 1000 end
local function trueT() return serverUnix() - EPOCH end

Open77 = {
    time = { monotonic = mono },
    character = { position = function() return player.x, player.y, player.z end },
}
if MODE ~= "noprops" then
    Open77.props = {
        create = function(o)
            if failCreates > 0 then failCreates = failCreates - 1 return nil, "world_unavailable" end
            nextId = nextId + 1
            local id = tostring(nextId)
            props[id] = { model = o.model, kind = o.kind, light = o.light, pos = { x = o.position.x, y = o.position.y, z = o.position.z },
                          yaw = o.yaw, collision = o.collision, moves = 0, patches = {} }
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
            rec.moved = rec.moved + 1
            return true
        end,
        update = function(id, patch)
            local p = props[id]
            if not p then return false, "unknown_prop" end
            local copy = {}
            for k, v in pairs(patch.light or {}) do copy[k] = v end
            p.patches[#p.patches + 1] = copy
            p.light = copy
            rec.updated = rec.updated + 1
            return true
        end,
    }
end
CrystalPalace.frameMs = 16

function TriggerServerEvent(name, payload)
    sent[#sent + 1] = { name = name, payload = payload, at = H.now }
    if name == "crystal_palace:clock" and answering then
        SetTimeout(30, function()
            local unix = serverUnix()
            SetTimeout(30, function()
                for _, fn in ipairs(H.net["crystal_palace:clock"] or {}) do fn({ unix = unix, t = payload.t, n = payload.n }) end
            end)
        end)
    end
    return true
end

local function count(t) local n = 0 for _ in pairs(t) do n = n + 1 end return n end
local function byModel(m) for id, p in pairs(props) do if p.model == m then return p, id end end end
local function lights()
    local out = {}
    for id, p in pairs(props) do if p.kind == "light" then out[#out + 1] = p end end
    return out
end
local function asks(name, from)
    local n = 0
    for i = (from or 0) + 1, #sent do if sent[i].name == name then n = n + 1 end end
    return n
end
local function angOf(x, y) return math.deg(math.atan(y - X.y, x - X.x)) end
local function walkTo(x, y, z) player.x, player.y, player.z = x, y, z end

local T = {}
function T.run()
local results = {}
local function check(name, cond, detail)
    results[#results + 1] = { name = name, ok = cond and true or false, detail = detail }
end
local XMS = CrystalPalace.xmas

if MODE == "noprops" then
    H.run(H.now + 3000)
    walkTo(X.x + 9, X.y, X.floor)
    H.run(H.now + 6000)
    check("r29 xmas (no props): one log line, nothing made, nothing asked", H.find("this game has no Open77 props") ~= nil and
        count(props) == 0 and asks("crystal_palace:clock") == 0)
    check("r29 xmas: no Lua errors", (H.errors or 0) == 0, H.errors)
    return results
end

-- 1. far away (the Sky Port's arrival point is on the deck, but put the player down in Night City first): nothing
walkTo(-1400, 120, 20)
H.run(H.now + 3000)
check("r29 xmas: the start line names the tree, the train and the show", H.find(
    "xmas: 0%.31%.3: the Christmas tree at %-14981%.5 10496%.5: a 5%-car train round r 6%.0 at 1%.15 m/s, 4 coloured strands, 4 glows") ~= nil)
check("r29 xmas: far from the tree nothing is made and the clock is not asked", count(props) == 0 and asks("crystal_palace:clock") == 0)

-- 2. the player walks onto the Sky Deck (the arrival point, ~21 m from the tree)
walkTo(L.points.skyport.x, L.points.skyport.y, L.points.skyport.z)
local s0 = #sent
H.run(H.now + 1500)
if MODE == "noanswer" then
    check("r29 xmas (no answer): the clock is asked, nothing is out yet", asks("crystal_palace:clock", s0) >= 1 and count(props) == 0)
    H.run(H.now + 4000)
    check("r29 xmas (no answer): after 4 s the train comes out on the game's own clock (logged)",
        count(props) == 14 and H.find("the server has not answered for its clock in %d+ ms: the train comes out on this game's own") ~= nil
        and H.find("the train is out %(the player came near%): 14 of 14 props made %(5 cars, 4 strands, 4 glows, the lamp%) in [%d.]+ ms on this game's own clock") ~= nil)
    answering = true
    H.run(H.now + 7000)
    check("r29 xmas (no answer): the answer comes: the train moves onto the server's clock (logged)",
        H.find("the train now runs on the server's clock") ~= nil)
    local loco = byModel(X.train[1].model)
    local ex, ey = XMS.carAt(1, trueT())
    check("r29 xmas (no answer): ...and stands where every other game shows it (within 10 cm)",
        loco and math.sqrt((loco.pos.x - ex) ^ 2 + (loco.pos.y - ey) ^ 2) < 0.10, loco and math.sqrt((loco.pos.x - ex) ^ 2 + (loco.pos.y - ey) ^ 2))
    check("r29 xmas: no Lua errors", (H.errors or 0) == 0, H.errors)
    return results
end
check("r29 xmas: near the tree the clock is asked once", asks("crystal_palace:clock", s0) == 1)
check("r29 xmas: 14 props: the 5 cars, the 4 coloured strands (models from the layout), 4 glows and the lamp (light props)",
    count(props) == 14 and #lights() == 5 and byModel(X.train[1].model) and byModel(X.train[5].model) and
    byModel(X.strands[1].model) and byModel(X.strands[4].model), count(props))
check("r29 xmas: the out line says the server's clock", H.find("the train is out %(the player came near%): 14 of 14 props made") ~= nil and
    H.find("on the server's clock") ~= nil)
check("r29 xmas: the cars have no collision (nobody trips over the train)", (function()
    for _, c in ipairs(X.train) do local p = byModel(c.model) if not p or p.collision ~= false then return false end end
    return true end)())

-- 3. where the train is: on the circle, on the rails, tangent, in order, at the server's clock
H.run(H.now + 2000)
local okCircle, okYaw, okZ, spacing = true, true, true, {}
local prevAng = nil
for k, c in ipairs(X.train) do
    local p = byModel(c.model)
    local r = math.sqrt((p.pos.x - X.x) ^ 2 + (p.pos.y - X.y) ^ 2)
    if math.abs(r - X.trackR) > 1e-6 then okCircle = false end
    if math.abs(p.pos.z - X.railTop) > 1e-6 then okZ = false end
    local a = angOf(p.pos.x, p.pos.y)
    if math.abs(((p.yaw - (a + 90)) + 540) % 360 - 180) > 1e-6 then okYaw = false end
    if prevAng then spacing[#spacing + 1] = ((prevAng - a) % 360) * math.pi / 180 * X.trackR end
    prevAng = a
end
check("r29 xmas: every car on the track's circle (r 6.0), on the rails' tops", okCircle and okZ)
check("r29 xmas: every car square to the track, running counter-clockwise (yaw = its angle + 90)", okYaw)
local wantSp = { (2.3 + 1.2) / 2, (1.2 + 1.5) / 2, (1.5 + 1.5) / 2, (1.5 + 1.4) / 2 }
local spOk = #spacing == 4
for i = 1, 4 do if not spacing[i] or math.abs(spacing[i] - wantSp[i]) > 1e-6 then spOk = false end end
check("r29 xmas: the cars follow the locomotive coupled (their middles 1.75, 1.35, 1.5, 1.45 m apart along the track)", spOk, spacing)
local loco = byModel(X.train[1].model)
local ex, ey = XMS.carAt(1, trueT())
check("r29 xmas: the locomotive is where the server's clock puts it (within 5 cm; every game agrees)",
    math.sqrt((loco.pos.x - ex) ^ 2 + (loco.pos.y - ey) ^ 2) < 0.05, math.sqrt((loco.pos.x - ex) ^ 2 + (loco.pos.y - ey) ^ 2))
local a0, t0 = angOf(loco.pos.x, loco.pos.y), H.now
H.run(H.now + 4000)
local a1 = angOf(loco.pos.x, loco.pos.y)
local run = ((a1 - a0) % 360) * math.pi / 180 * X.trackR
check("r29 xmas: it runs at 1.15 m/s (4.6 m in 4 s, within 5 cm)", math.abs(run - 1.15 * (H.now - t0) / 1000) < 0.05, run)
check("r36.4 xmas: moved ~20 times a second close by (every 33 ms or more: every 3rd frame of this harness's 16 ms; "
    .. "r29 ~30)", loco.moves >= 100 and loco.moves <= 150, loco.moves)
local lamp
for _, p in pairs(props) do if p.kind == "light" and p.light and p.light.radius == 3.5 then lamp = p end end
local lx, ly, lz = XMS.lampAt(trueT())
check("r29 xmas: the lamp rides ahead of the locomotive's middle (1.05 m) at its height (0.94 m)",
    lamp and math.sqrt((lamp.pos.x - lx) ^ 2 + (lamp.pos.y - ly) ^ 2) < 0.06 and math.abs(lamp.pos.z - (X.railTop + 0.94)) < 1e-6)

-- 4. the strands turn about the tree
local red = byModel(X.strands[1].model)
local y0, tt0 = red.yaw, H.now
H.run(H.now + 3000)
local turned = ((red.yaw - y0) % 360)
check("r29 xmas: the red strand turns about the tree's axis at 9 deg/s (stays round the tree)",
    -- (r36.4: within 1.6 degrees -- a strand moved at most every 100 ms + a step, 9 deg/s x 0.15 s, may lag that much)
    math.abs(turned - 9.0 * (H.now - tt0) / 1000) < 1.6 and red.pos.x == X.x and red.pos.y == X.y and red.pos.z == X.floor, turned)
local gold = byModel(X.strands[4].model)
local g0, gt0 = gold.yaw, H.now
local gm0 = gold.moves
H.run(H.now + 2000)
check("r29 xmas: the gold strand the other way (-11 deg/s)", math.abs((((gold.yaw - g0) + 540) % 360 - 180) + 11.0 * (H.now - gt0) / 1000) < 1.0)
check("r36.4 xmas: the strands move 100 ms or more apart close by (~7 times a second at this harness's 16 ms frames, "
    .. "1..1.6 degrees a move): r36 ~16, r29 every 30 ms", gold.moves - gm0 >= 11 and gold.moves - gm0 <= 17, gold.moves - gm0)

-- 5. r36.4: the glows' show is no longer played on the lights: each switch made the light's entity again (Open77
-- respawns a light prop for every change of its light: 160 a minute in the owner's log). Through all three phases the
-- four glows stay lit and no light is ever updated; the phases are still worked out (and counted as spared)
local function litNow()
    local on = {}
    for i, g in ipairs(XMS.glows) do on[i] = props[g.id].light.enabled end
    return on
end
local function waitPhase(name)
    for _ = 1, 400 do
        local _, ph = XMS.showAt(trueT())
        if ph == name and ((trueT() % 24.0) % 8.0) > 1.0 and ((trueT() % 24.0) % 8.0) < 7.0 then return true end
        H.run(H.now + 100)
    end
    return false
end
local upd5 = rec.updated
local allLit = true
for _, ph in ipairs({ "all", "chase", "pairs", "all" }) do
    if not waitPhase(ph) then allLit = false end
    for _ = 1, 6 do
        local o = litNow()
        if not (o[1] and o[2] and o[3] and o[4]) then allLit = false end
        H.run(H.now + 400)
    end
end
check("r36.4 xmas: through the show's phases (all, chase, pairs) the four glows stay lit -- no light switched, so no light "
    .. "entity made again", allLit and rec.updated == upd5 and rec.updated == 0, { allLit, rec.updated - upd5, rec.updated })
check("r36.4 xmas: ... the switches the show would have made are counted as spared", (XMS.stats.spared or 0) >= 8, XMS.stats.spared)

-- 6. /cp_xmas
H.command("cp_xmas", 0, {})
H.run(H.now + 100)
check("r29 xmas: /cp_xmas prints the state (near, the clock, the locomotive, the show, the props)",
    H.find("xmas: near the tree; the server's clock; the locomotive at %-?%d+%.%d %-?%d+%.%d %(lap 32%.8 s%); glows: %a+; props made 14") ~= nil)

-- 7. the player goes (120 m away): r36 -- every prop parked 3 km east (nothing removed; r36.4: the glows and the lamp left
-- lit: switching them made their entities again);
-- back: the same props on the track again (nothing made)
local made7, removed7 = rec.created, rec.removed
walkTo(X.x + 125, X.y, X.floor)
H.run(H.now + 1500)
local allParked, lightsLit = true, true
for _, p in pairs(props) do
    if math.abs(p.pos.x - (X.x + 3000)) > 1e-6 or math.abs(p.pos.y - X.y) > 1e-6 then allParked = false end
    if p.kind == "light" and p.light and p.light.enabled ~= true then lightsLit = false end
end
check("r36 xmas: gone 125 m away: every prop parked 3 km east, nothing removed -- r36.4: the glows and the lamp not switched "
    .. "(still lit, no light update) -- logged with the cost while near, the clock no longer wanted",
    count(props) == 14 and rec.removed == removed7 and allParked and lightsLit and rec.updated == 0 and
    H.find("the train is parked %(the player went 12%d m away%): 14 of 14 props parked 3000 m east in [%d.]+ ms") ~= nil and
    H.find("xmas: leaving: %d+ step%(s%), [%d.]+ ms each on average %(the worst [%d.]+ ms%), %d+ moves a second") ~= nil and
    CrystalPalace.clock.wanted.xmas == nil, { count(props), allParked, lightsLit, rec.updated })
local movesParked = rec.moved
H.run(H.now + 5000)
check("r36 xmas: parked, nothing moves (no step while away)", rec.moved == movesParked, rec.moved - movesParked)
walkTo(X.x - 8, X.y + 3, X.floor)
H.run(H.now + 1500)
local onTrack = true
for k, c in ipairs(X.train) do
    local p = byModel(c.model)
    local ex7, ey7 = XMS.carAt(k, trueT())
    if not p or math.sqrt((p.pos.x - ex7) ^ 2 + (p.pos.y - ey7) ^ 2) > 0.06 then onTrack = false end
end
local lampOn7 = false
for _, p in pairs(props) do if p.kind == "light" and p.light and p.light.radius == 3.5 then lampOn7 = p.light.enabled == true end end
check("r36 xmas: back near the tree: the same 14 props out again (nothing made), the cars on the track, the lamp lit (logged)",
    count(props) == 14 and rec.created == made7 and onTrack and lampOn7 and H.count("the train is out") == 2 and
    H.find("the train is out again %(the player came near%): its 14 parked props back on the track in [%d.]+ ms %(nothing made%)") ~= nil,
    { count(props), rec.created - made7, onTrack, lampOn7 })
-- 7b. r36: from across the deck (60 m: beyond 40 m) the train moves every 60 ms
walkTo(X.x + 60, X.y, X.floor + 6)
H.run(H.now + 1000)
local loco7 = byModel(X.train[1].model)
local lm0 = loco7.moves
H.run(H.now + 3000)
check("r36.4 xmas: 60 m from the tree the train moves every 66 ms or more (~12 times a second at 16 ms frames; r36 ~16)",
    loco7.moves - lm0 >= 34 and loco7.moves - lm0 <= 40, loco7.moves - lm0)
-- 7c. r36: /cp_xmas off parks it in this game (to see what it costs); on lets it out again
walkTo(X.x - 8, X.y + 3, X.floor)
H.run(H.now + 1000)
H.command("cp_xmas", 0, { "off" })
H.run(H.now + 1500)
check("r36 xmas: /cp_xmas off: the train parks, near the tree as the player is (logged)",
    XMS.parked == true and XMS.near == false and H.find("the train is parked %(/cp_xmas off%)") ~= nil and count(props) == 14)
H.command("cp_xmas", 0, { "on" })
H.run(H.now + 1500)
check("r36 xmas: /cp_xmas on: out again (nothing made)", XMS.near == true and rec.created == made7 and H.count("the train is out again") == 2)
-- 8. a summary every two minutes while near (r36: with what the props cost)
H.run(H.now + 125000)
check("r29 xmas: a summary every two minutes while near", H.find("xmas: summary: near the tree; the server's clock") ~= nil)
check("r36 xmas: the summary says what it costs: the props alive, the making, the parking, the steps and the moves a second",
    H.find("xmas: summary: near the tree; .-; r36: 14 of 14 alive, made in [%d.]+ ms, parked 2 time%(s%) %([%d.]+ ms%), back "
        .. "from the park 2, made again 0; %d+ step%(s%), [%d.]+ ms each on average %(the worst [%d.]+ ms%), %d+ moves a second") ~= nil,
    (select(2, H.find("xmas: summary"))))
-- 8b. r36: ten minutes away: the parked props are removed; coming back makes them again -- the game refusing some at
-- first (world_unavailable, as at a join), the missing ones made again 2 s later
walkTo(X.x + 125, X.y, X.floor)
H.run(H.now + 1500)
H.run(H.now + 600000)
check("r36 xmas: parked ten minutes: every prop removed (logged)", count(props) == 0 and
    H.find("the train is in %(parked for 10 min%): 14 props removed") ~= nil)
failCreates = 3
walkTo(X.x - 8, X.y + 3, X.floor)
H.run(H.now + 1500)
local n8 = count(props)
H.run(H.now + 2500)
check("r36 xmas: back after that: made again; 3 the game would not make yet (world_unavailable) made 2 s later (logged)",
    n8 == 11 and count(props) == 14 and H.find("the train is out %(the player came near%): 11 of 14 props made") ~= nil and
    H.find("made 3 prop%(s%) the game had not made yet: 14 of 14 out") ~= nil and H.find("world_unavailable") ~= nil,
    { n8, count(props) })
-- 9. the resource stops: the props go (r36: parked ones too)
walkTo(X.x + 125, X.y, X.floor)
H.run(H.now + 1500)
check("r36 xmas: away again: parked", XMS.parked == true and count(props) == 14)
for _, fn in ipairs(H.handlers["onResourceStop"] or {}) do fn("crystal_palace") end
H.run(H.now + 100)
check("r29 xmas: the resource stopping removes every prop", count(props) == 0 and H.find("the train is in %(the resource stopped%)") ~= nil)
check("r29 xmas: the clock answered and was kept (cp_clock)", CrystalPalace.clock.synced() and
    math.abs(CrystalPalace.clock.now() - serverUnix()) < 0.01, CrystalPalace.clock.describe())
check("r29 xmas: no Lua errors", (H.errors or 0) == 0, H.errors)
return results
end

return T
