-- crystal_palace client: NCART in a player's game (shared/ncart.lua, client/clock.lua, client/ncart.lua; r29). Run by
-- run_tests.py after harness.lua and shared/station.lua. Stand-ins record Open77's local props, the prompt cards
-- (anchors), the NativeUI document (its model merges, focus, events) and the key mapping; the server's clock answers after
-- a round trip and is a wall clock U0 seconds ahead of the game's monotonic one. NCART_MODE: nil (props, cards,
-- NativeUI) or "noprops" (a game without Open77.props: no trains, the prompt and the list all the same).
local L = CrystalPalace.layout
local N = L.ncart
local MODE = NCART_MODE
local U0 = 1795300000.5
local player = { x = -1400, y = 120, z = 20 }
local props, nextId = {}, 0
local rec = { created = 0, removed = 0, moved = 0 }
local cards, nextCard = {}, 0
local sent = {}
local keys = {}
local docs = {}

local function mono() return H.now / 1000 end
Open77 = {
    time = { monotonic = mono },
    character = { position = function() return player.x, player.y, player.z end },
    anchors = {
        create = function(o)
            nextCard = nextCard + 1
            local id = "card" .. nextCard
            cards[id] = { pos = o.position, pres = o.presentation, updates = 0 }
            return id
        end,
        update = function(id, patch)
            if not cards[id] then return false, "unknown_anchor" end
            if patch.presentation then cards[id].pres = patch.presentation end
            cards[id].updates = cards[id].updates + 1
            return true
        end,
        remove = function(id) cards[id] = nil return true end,
    },
    ui = {
        create = function(o)
            local d = { opts = o, model = {}, visible = o.visible, focused = false, merges = 0, handlers = {}, onModels = {} }
            for k, v in pairs(o.models.ncart) do d.model[k] = v end
            function d:merge(name, t) for k, v in pairs(t) do self.model[k] = v end self.merges = self.merges + 1 end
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
}
if MODE ~= "noprops" then
    Open77.props = {
        create = function(o)
            nextId = nextId + 1
            local id = tostring(nextId)
            props[id] = { model = o.model, pos = { x = o.position.x, y = o.position.y, z = o.position.z }, yaw = o.yaw,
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
local function onlyCard() for id, c in pairs(cards) do return c, id end end
local function asks(name) local n = 0 for _, s in ipairs(sent) do if s.name == name then n = n + 1 end end return n end
local function lastSent(name) for i = #sent, 1, -1 do if sent[i].name == name then return sent[i] end end end

local T = {}
function T.run()
local results = {}
local function check(name, cond, detail)
    results[#results + 1] = { name = name, ok = cond and true or false, detail = detail }
end
local NC = CrystalPalace.ncart
local S = CrystalPalace.ncartClient
local function nowT() return U0 + H.now / 1000 - NC.EPOCH end

H.run(H.now + 1000)
if MODE == "noprops" then
    check("r29 ncart client (no props): the start line says the trains are not shown", H.find(
        "ncart: 0%.42%.0: 4 lines, 24 stations; trains NOT shown %(no Open77%.props%); the riders unseen by each other %(this Open77 "
        .. "has no frames%); the list NativeUI; the prompt card; key E ok, V ok, G ok") ~= nil)
else
    check("r29 ncart client: the start line (lines, stations, props, NativeUI, card, key)", H.find(
        "ncart: 0%.42%.0: 4 lines, 24 stations; trains as this game's props; the riders unseen by each other %(this Open77 has no "
        .. "frames%); the list NativeUI; the prompt card; key E ok, V ok, G ok") ~= nil)
end
check("r29 ncart client: far from the stations nothing is made and the clock is not asked", count(props) == 0 and count(cards) == 0
    and asks("crystal_palace:clock") == 0)

-- 1. onto Table Games' platform (NC2). r42: with no train standing on the far track (its prompt says so: "Far track  -  ")
local b = N.stations.NC2.board
for _ = 1, 600 do
    local w, k = NC.nextArrival("NC2", nowT())
    if k == 1 and (w or 0) > 5 and not NC.dwellingAt("NC2", nowT()) then break end
    H.run(H.now + 500)
end
player.x, player.y, player.z = b.x, b.y, b.z
H.run(H.now + 1500)
check("r29 ncart client: near a station the clock is asked and the trains come out on it (logged)",
    asks("crystal_palace:clock") >= 1 and H.find("ncart: near Table Games %(NC2, 0 m%): the trains come out on the server's clock") ~= nil)
local c = onlyCard()
check("r29 ncart client: the prompt on the platform (the line and the station; the next train or E)", c ~= nil and
    c.pres.label == "NCART  Palace Line  -  Table Games" and (c.pres.sublabel:find("^Next train in %d+ s$") ~= nil or
    c.pres.sublabel:find("^Doors open %d+ s  %-  E: choose your stop$") ~= nil), c and c.pres)
if MODE ~= "noprops" then
    -- every train within 260 m: 2 units x 3 parts, the city's NCART train, lights on, no collision, at the line's height
    local nTr = 0
    for k = 1, NC.lines.PL.trains do
        local tr = NC.trainAt("PL", k, nowT())
        local x, y = NC.pointAt("PL", tr.s)
        if (x - player.x) ^ 2 + (y - player.y) ^ 2 <= 255 ^ 2 then nTr = nTr + 1 end
    end
    local okProps = true
    for _, p in pairs(props) do
        if not p.model:find("public_train_a") or p.appearance ~= "on" or p.collision ~= false or math.abs(p.pos.z - NC.lines.PL.z) > 1e-6 then okProps = false end
    end
    check("r29 ncart client: the trains in range are out (6 props each: two units of three parts, lights on, no collision)",
        count(props) == nTr * 6 and okProps, { props = count(props), trains = nTr })
end

-- 2. a train comes in and stands: the prompt says E; its units stand round the platform's middle
for _ = 1, 600 do
    local k, left, doors = NC.dwellingAt("NC2", nowT())
    if k == 1 and doors and left - NC.doorsClose > 8 then break end           -- (the near track's)
    H.run(H.now + 500)
end
H.run(H.now + 600)
c = onlyCard()
check("r29 ncart client: a train standing with its doors open: the prompt says E", c and c.pres.key == "E" and
    c.pres.sublabel:find("^Doors open %d+ s  %-  E: choose your stop$") ~= nil, c and c.pres)
if MODE ~= "noprops" then
    local mid = NC.stations.NC2.s
    local mx, my = NC.pointAt("PL", mid)
    local nearMid = 0
    for _, p in pairs(props) do if (p.pos.x - mx) ^ 2 + (p.pos.y - my) ^ 2 <= 23 ^ 2 then nearMid = nearMid + 1 end end
    check("r29 ncart client: the standing train's six parts round the platform's middle", nearMid == 6, nearMid)
    local moved0 = rec.moved
    H.run(H.now + 400)
    check("r29 ncart client: the trains are moved every 40 ms while near", rec.moved > moved0 + 20, rec.moved - moved0)
end

-- 3. E: the destinations' list; DOWN, ENTER: the ride asked
keys.cp_ncart_use.fn()
H.run(H.now + 700)
local d = docs[1]
check("r29 ncart client: E opens the list (NativeUI, focused): 23 stations, this line's first in the train's order",
    d and d.visible and d.focused and d.model.mode == "pick" and #d.model.rows == 23 and d.model.rows[1].id == "NC3" and
    d.model.rows[1].group == "PALACE LINE  -  THIS LINE" and d.model.rows[5].id == "NC1" and d.model.rows[6].group == "RING LINE"
    and d.model.rows[6].via == "via the train elevator" and d.model.rows[1].eta:find("^%d:%d%d$") ~= nil,
    d and { mode = d.model.mode, n = d.model.rows and #d.model.rows })
check("r29 ncart client: the list says how long the doors stay open", d and d.model.doors:find("^Doors close in %d+ s$") ~= nil, d and d.model.doors)
d.handlers.keydown({ key = "down" })
d.handlers.keydown({ key = "down" })
d.handlers.keydown({ key = "up" })
d.handlers.keydown({ key = "enter" })
H.run(H.now + 50)
local bs = lastSent("crystal_palace:ncart:board")
check("r29 ncart client: DOWN, DOWN, UP, ENTER asks the server to ride to the second (Cashier); the list closes",
    bs and bs.payload.from == "NC2" and bs.payload.to == "NC4" and d.model.mode ~= "pick" and not d.focused, bs and bs.payload)
-- a click works too
keys.cp_ncart_use.fn()
H.run(H.now + 50)
d.onModels.pick(6)
H.run(H.now + 50)
bs = lastSent("crystal_palace:ncart:board")
check("r29 ncart client: a click on a row asks for it (the 7th: Arrivals Hall)", bs and bs.payload.to == "NC8", bs and bs.payload)
keys.cp_ncart_use.fn()
H.run(H.now + 50)
d.handlers.keydown({ key = "escape" })
check("r29 ncart client: ESC closes the list", d.model.mode ~= "pick" and H.find("the destinations' list closed %(closed by the player%)") ~= nil)

-- 4. the ride: the server's start drives the strip; the end hides it
for _, fn in ipairs(H.net["crystal_palace:ncart:ride"] or {}) do
    fn({ op = "start", id = 7, from = "NC2", to = "NC15", fromName = "Table Games", toName = "Resort Lobby", line = "PL",
         toLine = "RS", seconds = 40, same = false, stops = { { at = 10, kind = "spur", text = "Under the Bridge D2 (galleria)" },
         { at = 20, kind = "lift", text = "Train elevator: up to the Resort Line" } } })
end
H.run(H.now + 300)
check("r29 ncart client: the ride strip: the lines, the route, doors closing", d.model.mode == "ride" and d.visible and
    d.model.what == "PALACE LINE  >  RESORT LINE" and d.model.route == "Table Games  >  Resort Lobby", d.model)
local c2 = onlyCard()
check("r29 ncart client: no prompt during a ride", c2 == nil)
H.run(H.now + 21000)
check("r29 ncart client: ...the leg it is on and the next, the time left, the bar", d.model.now:find("^Train elevator: up to the Resort Line") ~= nil
    and d.model.eta:find("^0:1%d$") ~= nil and d.model.pct > 50 and d.model.pct < 60, { now = d.model.now, eta = d.model.eta, pct = d.model.pct })
for _, fn in ipairs(H.net["crystal_palace:ncart:ride"] or {}) do fn({ op = "end", id = 7, why = "arrived" }) end
H.run(H.now + 300)
check("r29 ncart client: the ride over: the strip goes", d.model.mode == "" and not d.visible and H.find("ride #7 over: arrived") ~= nil)

-- 5. away: the trains go in, the prompt goes, the clock no longer wanted
player.x, player.y, player.z = -1400, 120, 20
H.run(H.now + 1500)
check("r29 ncart client: away from the stations: the trains go in, the prompt goes", count(props) == 0 and count(cards) == 0 and
    H.find("ncart: away from the stations: the trains go in") ~= nil)
H.command("cp_ncart_client", 0, {})
H.run(H.now + 50)
check("r29 ncart client: /cp_ncart_client prints the state", H.find("ncart: away from the stations; the server's clock; 0 trains out; props made %d+") ~= nil)
check("r29 ncart client: no Lua errors", (H.errors or 0) == 0, H.errors)
return results
end

return T
