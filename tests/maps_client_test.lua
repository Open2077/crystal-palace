-- crystal_palace client: the palace's map (client/maps.lua, r29). Run by run_tests.py after harness.lua and
-- shared/station.lua. Stand-ins record the prompt cards (anchors), the NativeUI document (its model, focus, keys, model
-- events) and the key mapping. The player walks up to a map board, opens the map, changes levels, walks away; then
-- /palacemap on another level.
local L = CrystalPalace.layout
local M = L.maps
local player = { x = -1400, y = 120, z = 20 }
local cards, nextCard = {}, 0
local keys, docs = {}, {}

Open77 = {
    character = { position = function() return player.x, player.y, player.z end },
    anchors = {
        create = function(o)
            nextCard = nextCard + 1
            local id = "card" .. nextCard
            cards[id] = { pos = o.position, pres = o.presentation }
            return id
        end,
        update = function(id, patch) if cards[id] and patch.presentation then cards[id].pres = patch.presentation end return true end,
        remove = function(id) cards[id] = nil return true end,
    },
    ui = {
        create = function(o)
            local d = { opts = o, model = {}, visible = o.visible, focused = false, handlers = {}, onModels = {} }
            for k, v in pairs(o.models.map) do d.model[k] = v end
            function d:merge(name, t) for k, v in pairs(t) do self.model[k] = v end end
            function d:show() self.visible = true end
            function d:hide() self.visible = false end
            function d:focus() self.focused = true return true end
            function d:blur() self.focused = false end
            function d:on(kind, fn) self.handlers[kind] = fn end
            function d:onModel(name, fn) self.onModels[name] = fn end
            function d:onEvent() end
            docs[#docs + 1] = d
            return d
        end,
    },
}
function RegisterKeyMapping(cmd, label, key, fn) keys[cmd] = { label = label, key = key, fn = fn } return true end

local function count(t) local n = 0 for _ in pairs(t) do n = n + 1 end return n end
local function onlyCard() for _, c in pairs(cards) do return c end end

local T = {}
function T.run()
local results = {}
local function check(name, cond, detail)
    results[#results + 1] = { name = name, ok = cond and true or false, detail = detail }
end
local S = CrystalPalace.mapClient

H.run(H.now + 500)
check("r29 map: the start line (levels, boards -- r37.3: 28, the one under the Christmas tree gone -- NativeUI, card, key, /palacemap)", H.find(
    "map: 0%.36%.0: 9 levels, 28 map boards; the map NativeUI; the prompt card; key E ok; /palacemap") ~= nil)
check("r29 map: away from the boards no prompt", count(cards) == 0)

-- 1. in front of a board in the casino ring's spoke walkway (C1, by the lifts)
local b
for _, bb in ipairs(M.boards) do if bb.where:find("^Spoke walkway %(casino ring%)") and bb.where:find("lifts'") then b = bb end end
check("r29 map: a board in the casino ring's spoke walkway by the lifts", b ~= nil)
player.x, player.y, player.z = b.x + b.fx * 2.0, b.y + b.fy * 2.0, b.z
H.run(H.now + 700)
local c = onlyCard()
check("r29 map: the prompt in front of the board (Palace map, E)", c and c.pres.label == "Palace map" and c.pres.key == "E", c and c.pres)
-- behind the board (on its back side) no prompt
player.x, player.y = b.x - b.fx * 2.0, b.y - b.fy * 2.0
H.run(H.now + 700)
check("r29 map: behind the board no prompt", count(cards) == 0)
player.x, player.y = b.x + b.fx * 2.0, b.y + b.fy * 2.0
H.run(H.now + 700)

-- 2. E: the map at the player's level (the Casino Ring), the marker where they stand
keys.cp_map_use.fn()
H.run(H.now + 700)
local d = docs[1]
local lv = M.levels[d and (d.model.cur + 1) or 1]
check("r29 map: E opens the map (NativeUI, focused) at the player's level (the Casino Ring)", d and d.visible and d.focused and
    d.model.open == true and lv.id == "ringL" and d.model.img == "ui/maps/ringL.png", d and d.model.img)
local px, py = S.toPicture(d.model.cur + 1, player.x, player.y, player.z)
check("r29 map: the marker is on the picture where the player stands (rounded to 0.1 %)", d.model.youHere == true and
    math.abs(d.model.hx - px) < 0.06 and math.abs(d.model.hy - py) < 0.06 and d.model.you == d.model.cur,
    { hx = d.model.hx, hy = d.model.hy, px = px, py = py })
-- r36: the 3D picture -- the walkway is 13 m over the ring's floor: the marker stands that much higher up the picture
-- (the level's tilt), straight over where the floor's point would be
local lvc = M.levels[d.model.cur + 1]
local fx_, fy_ = S.toPicture(d.model.cur + 1, player.x, player.y, lvc.floor)
check("r36 map: 3D -- the marker on the walkway 13 m up is higher on the picture than its floor's point, by (z - floor) * tilt",
    type(lvc.tilt) == "number" and lvc.tilt > 1 and math.abs(px - fx_) < 1e-9 and py < fy_ - 1.0 and
    math.abs((fy_ - py) - (player.z - lvc.floor) * lvc.tilt / (lvc.bounds.y1 - lvc.bounds.y0) * 100) < 1e-6,
    { tilt = lvc.tilt, py = py, floorPy = fy_ })
check("r29 map: the board's prompt goes while the map is open", count(cards) == 0)
check("r29 map: the place is named (the walkway's sector)", d.model.where:find("^You are in Spoke walkway %(casino ring%) %(C1%)$") ~= nil, d.model.where)
-- 3. DOWN: the next level (no marker there); a click on the first; UP stays at the first
d.handlers.keydown({ key = "down" })
H.run(H.now + 400)
check("r29 map: DOWN shows the next level (the Galleria Casino), the marker not on it", d.model.img == "ui/maps/galleria.png" and
    d.model.youHere == false and d.model.cur == 3)
d.onModels.level(0)
H.run(H.now + 400)
d.handlers.keydown({ key = "up" })
H.run(H.now + 400)
check("r29 map: a click on a level shows it; UP at the first stays", d.model.img == "ui/maps/cinema.png" and d.model.cur == 0)
-- 4. ESC closes; E opens again; walking 10 m away closes it
d.handlers.keydown({ key = "escape" })
H.run(H.now + 400)
check("r29 map: ESC closes the map (the keyboard given back), the prompt comes back", d.model.open == false and not d.visible and
    not d.focused and count(cards) == 1)
keys.cp_map_use.fn()
H.run(H.now + 400)
player.y = player.y + (b.fy == 0 and 14.0 or 0)
player.x = player.x + (b.fx == 0 and 0 or 0)
if b.fy ~= 0 then player.x = player.x + 14.0 end
H.run(H.now + 700)
check("r29 map: walking away from the board closes the map", d.model.open == false and H.find("the map closes %(the player walked away%)") ~= nil)
-- 5. /palacemap on the Sky Deck: opens there at the Sky Deck's level
player.x, player.y, player.z = L.points.skyport.x, L.points.skyport.y, L.points.skyport.z
H.run(H.now + 700)
H.command("palacemap", 0, {})
H.run(H.now + 700)
check("r29 map: /palacemap opens the map anywhere on the station, at the player's level (the Sky Deck)", d.model.open == true and
    d.model.img == "ui/maps/skydeck.png" and d.model.youHere == true)
H.command("palacemap", 0, {})
H.run(H.now + 400)
check("r29 map: /palacemap again closes it", d.model.open == false)
player.x, player.y, player.z = -1400, 120, 20
H.command("palacemap", 0, {})
H.run(H.now + 400)
check("r29 map: /palacemap off the station: not opened (logged)", d.model.open == false and H.find("/palacemap: not on the station") ~= nil)
H.command("cp_map", 0, {})
H.run(H.now + 100)
check("r29 map: /cp_map prints the state", H.find("map: closed; 9 levels, 28 boards; the prompt %-; opened 3, closed 3") ~= nil)
check("r29 map: every level's picture is in the resource's files", (function()
    for _, l in ipairs(M.levels) do
        local f = H_IO.open(RESOURCE_DIR .. "/" .. l.image, "rb")
        if not f then return false end
        f:close()
    end
    return true
end)())
check("r29 map: no Lua errors", (H.errors or 0) == 0, H.errors)
return results
end

return T
