-- crystal_palace client: r41 -- the clothing spots in the game (client/clothing.lua). Run by run_tests.py after harness.lua
-- and shared/station.lua, with client/seats.lua (the palace's cards share E: the nearest claim wins) and client/clothing.lua.
-- Stand-ins record the cards (anchors), the key mappings and what is asked of the server; the server's word is delivered.
local L = CrystalPalace.layout
local player = { x = 0, y = 0, z = 0 }
local cards, nextCard = {}, 0
local keys, out = {}, {}

Open77 = {
    character = { position = function() return player.x, player.y, player.z end },
    anchors = {
        create = function(o)
            nextCard = nextCard + 1
            local id = "card" .. nextCard
            cards[id] = { pos = o.position, pres = o.presentation, tag = o.tag }
            return id
        end,
        update = function(id) return true end,
        remove = function(id) cards[id] = nil return true end,
    },
}
function RegisterKeyMapping(cmd, label, key, fn) keys[cmd] = { label = label, key = key, fn = fn } return true end
function TriggerServerEvent(name, payload) out[#out + 1] = { name = name, payload = payload, at = H.now } return true end

local function cardTagged(tag) for _, c in pairs(cards) do if c.tag == tag then return c end end end
local function count(name, since)
    local n = 0
    for _, o in ipairs(out) do if o.name == name and o.at >= (since or 0) then n = n + 1 end end
    return n
end
local function lastOut(name) for i = #out, 1, -1 do if out[i].name == name then return out[i].payload end end end

local T = {}
function T.run()
local results = {}
local function check(name, cond, detail) results[#results + 1] = { name = name, ok = cond and true or false, detail = detail } end
local SP = L.clothing.spots
local st, home = SP[1], nil
for _, s in ipairs(SP) do if s.kind == "home" and not home then home = s end end

H.run(H.now + 400)
check("r41 clothing client: the start line (the spots, the stores, the key) and the server asked which wardrobe it has",
    H.find("clothing: 0%.41%.0: 47 spots %(Atelier Crystal, Maison Orbitale%); asking the server which wardrobe it has %(key E%)") ~= nil and
    count("crystal_palace:clothing:hello") == 1 and keys.cp_clothing ~= nil and keys.cp_clothing.key == "E")
-- before the server's word: no card even at a spot; asked again every 5 s
player.x, player.y, player.z = st.x + 0.5, st.y, st.z
H.run(H.now + 1000)
check("r41 clothing client: no card before the server has said which wardrobe it has", cardTagged("clothing-spot") == nil)
local t0 = H.now
H.run(H.now + 5200)
check("r41 clothing client: the hello asked again while the server has not answered", count("crystal_palace:clothing:hello", t0) == 1)

-- opx_infinity: its own markers -- no card here, E sends nothing
H.deliver("crystal_palace:clothing:mode", nil, { provider = "opx", why = "opx_infinity started", reach = 2.5 })
H.run(H.now + 700)
t0 = H.now
keys.cp_clothing.fn()
H.run(H.now + 100)
check("r41 clothing client (opx_infinity): no card at a spot and E asks nothing (opx_infinity draws its own); the server's word logged",
    cardTagged("clothing-spot") == nil and count("crystal_palace:clothing:open", t0) == 0 and
    H.find("clothing: the server: opx %(opx_infinity started%) %-%- opx_infinity's own markers; no card here") ~= nil)

-- Open77's wardrobe: a card at the spot, E asks the server for that spot
H.deliver("crystal_palace:clothing:mode", nil, { provider = "open77", why = "open77_wardrobe_ui running", reach = 2.5 })
H.run(H.now + 700)
local c = cardTagged("clothing-spot")
check("r41 clothing client (Open77's wardrobe): at a store's fitting rooms a card shows (the store, Fitting room, E) over the spot",
    c and c.pres.label == "Atelier Crystal" and c.pres.sublabel == "Fitting room" and c.pres.key == "E" and
    math.abs(c.pos.z - (st.z + 1.45)) < 0.001, c and c.pres)
t0 = H.now
keys.cp_clothing.fn()
H.run(H.now + 100)
local ask = lastOut("crystal_palace:clothing:open")
check("r41 clothing client: E asks the server to open the wardrobe at that spot (logged)", ask and ask.key == st.key and
    count("crystal_palace:clothing:open", t0) == 1 and H.find("clothing: E: the wardrobe at cp_atelier %(Atelier Crystal%)") ~= nil, ask)
keys.cp_clothing.fn()
H.run(H.now + 100)
check("r41 clothing client: E again at once is not sent twice", count("crystal_palace:clothing:open", t0) == 1)
-- walked away: the card goes
player.x = st.x + 6.0
H.run(H.now + 700)
check("r41 clothing client: walked away (beyond the reach): the card is gone", cardTagged("clothing-spot") == nil)
-- a penthouse's wardrobe: the card says Wardrobe
player.x, player.y, player.z = home.x, home.y + 0.6, home.z
H.run(H.now + 700)
c = cardTagged("clothing-spot")
check("r41 clothing client: at a penthouse's master wardrobe the card says its name and Wardrobe", c and c.pres.label == home.label and
    c.pres.sublabel == "Wardrobe", c and c.pres)
-- another of the palace's cards nearer (a seat's claim): that one wins
CrystalPalace.promptWins("seat", 0.2)
H.run(H.now + 400)
check("r41 clothing client: a nearer card of the palace's (a seat) wins the card and E", cardTagged("clothing-spot") == nil)
CrystalPalace.promptWins("seat", nil)
H.run(H.now + 1700)
check("r41 clothing client: ...and the wardrobe's card is back when it is not", cardTagged("clothing-spot") ~= nil)
-- the server says none: the card goes
H.deliver("crystal_palace:clothing:mode", nil, { provider = "none", why = "neither runs", reach = 2.5 })
H.run(H.now + 700)
check("r41 clothing client: the server says no wardrobe runs: the card is gone", cardTagged("clothing-spot") == nil and
    H.find("clothing: the server: none %(neither runs%) %-%- nothing opens") ~= nil)
check("r41 clothing client: no Lua errors", (H.errors or 0) == 0, H.errors)
return results
end

return T
