-- crystal_palace server: r37.3 -- the Food Hall's vendors (server/money.lua, server/food.lua). Run by run_tests.py after
-- harness.lua, shared/station.lua and shared/config.lua, with server/main.lua, server/money.lua and server/food.lua. The RP
-- framework (opx_infinity) is a stand-in reached through Open77.exports.call (a promise awaited, as on the server): its
-- accounts, inventories and its writers list. FOOD_MODE "noprovider": the framework is not running.
local L = CrystalPalace.layout
local P, notes, staffOf, KV = {}, {}, {}, {}
local ACC, INV = {}, {}
local WRITERS = { crystal_palace = true }
local calls = {}
local providerState = (FOOD_MODE == "noprovider") and "stopped" or "started"

local function promise(a, b)
    return { await = function() return a, b end, status = function() return "resolved" end }
end
local OPX = {
    GetMoney = function(src, account) return ACC[src] and ACC[src][account] or 0 end,
    RemoveMoney = function(src, account, amount, reason)
        if not WRITERS.crystal_palace then return false, "not_a_writer" end
        local a = ACC[src] or {}
        if (a[account] or 0) < amount then return false, "insufficient_funds" end
        a[account] = a[account] - amount
        ACC[src] = a
        return true
    end,
    AddMoney = function(src, account, amount, reason)
        if not WRITERS.crystal_palace then return false, "not_a_writer" end
        local a = ACC[src] or {}
        a[account] = (a[account] or 0) + amount
        ACC[src] = a
        return true
    end,
    AddItem = function(src, item, count)
        if item == "brokenitem" then return false, "unknown_item" end
        INV[src] = INV[src] or {}
        INV[src][item] = (INV[src][item] or 0) + count
        return true
    end,
}

Open77 = {
    ready = { isReady = function(id) return P[id] ~= nil end },
    players = {
        position = function(id) local p = P[id] return p and { x = p.x, y = p.y, z = p.z } or nil end,
        positions = function() local o = {} for id, p in pairs(P) do o[id] = { x = p.x, y = p.y, z = p.z } end return o end,
        get = function(id) return P[id] and { id = id } or nil end,
        teleport = function() return nil, "not in this test" end,
    },
    animations = { play = function(id, profile, opts) calls[#calls + 1] = { "anim", id, profile } return { playbackId = 1 } end },
    routingBuckets = { getPlayer = function() return 7 end, setPlayer = function() return true end },
    notifications = { send = function(id, n) notes[id] = notes[id] or {} table.insert(notes[id], n.message) return 1 end },
    acl = { isAllowed = function(id, perm) return staffOf[id] ~= nil and staffOf[id][perm] == true end },
    environment = { setTime = function() return nil, "environment_unavailable" end },
    kvp = { get = function(k) return KV[k] end, set = function(k, v) KV[k] = v return true end },
    exports = {
        call = function(res, name, ...)
            calls[#calls + 1] = { res, name, ... }
            if res ~= "opx_infinity" or providerState ~= "started" then return nil, "resource_not_started" end
            local fn = OPX[name]
            if not fn then return nil, "no_such_export" end
            return promise(fn(...))
        end,
    },
}
function GetResourceState(name) if name == "opx_infinity" then return providerState end return "missing" end
function TriggerClientEvent(name, target, payload)
    table.insert(H.sent, { name = name, to = target, payload = payload, at = H.now })
    return true
end

local T = {}
function T.run()
local results = {}
local function check(name, cond, detail) results[#results + 1] = { name = name, ok = cond and true or false, detail = detail } end
local function last(name, to)
    for i = #H.sent, 1, -1 do local m = H.sent[i] if m.name == name and (to == nil or m.to == to) then return m.payload end end
end
local VEN = CrystalPalace.foodVenues()
local sushi, cafe = VEN[1], VEN[6]
check("r37.3 food: the six venues of the layout, each with its menu (5 dishes, 20 of each to start)",
    #VEN == 6 and sushi.id == "sushi" and cafe.id == "cafe" and #sushi.menu == 5 and sushi.menu[1].stock == 20,
    #VEN)

if FOOD_MODE == "noprovider" then
    P[1] = { x = sushi.x, y = sushi.y, z = sushi.z }
    ACC[1] = { cash = 500 }
    H.deliver("crystal_palace:food:buy", 1, { venue = "sushi", item = "nigiri" })
    H.run(H.now + 300)
    check("r37.3 food: the framework not running: nothing is sold, the player told, the stock kept; logged with the reason",
        last("crystal_palace:food:result", 1).ok == false and sushi.menu[1].stock == 20 and ACC[1].cash == 500 and
        tostring(last("crystal_palace:food:result", 1).text):find("payments are not available", 1, true) ~= nil and
        H.find("money: player 1: 45 for Salmon Nigiri at Sushi REFUSED: opx_infinity is stopped") ~= nil,
        last("crystal_palace:food:result", 1))
    check("r37.3 food: no Lua errors", (H.errors or 0) == 0, H.errors)
    return results
end

check("r37.3 food: the start lines (the money's source; the venues, the stock, the store)",
    H.find("money: purchases are paid from opx_infinity's cash account %(started; nothing sold while it is not running%)") ~= nil and
    H.find("food 0%.35%.0: 6 venues, 30 dishes %(a new stock: 20 of each%); kept in the store") ~= nil)

-- 1. the menu: only at the venue's order point
P[1] = { x = sushi.x + 10, y = sushi.y, z = sushi.z }
ACC[1] = { cash = 200 }
H.deliver("crystal_palace:food:open", 1, { venue = "sushi" })
H.run(H.now + 300)
check("r37.3 food: no menu from 10 m away (logged)", last("crystal_palace:food:menu", 1) == nil and
    H.find("food: player 1 asked for Sushi's menu from 10%.0 m away: refused") ~= nil)
P[1] = { x = sushi.x + 0.5, y = sushi.y, z = sushi.z }
H.deliver("crystal_palace:food:open", 1, { venue = "sushi" })
H.run(H.now + 300)
local m = last("crystal_palace:food:menu", 1)
check("r37.3 food: at the order point the menu comes: the dishes, prices and stock, open, the balance, no staff side",
    m and m.venue == "sushi" and m.name == "Sushi" and #m.items == 5 and m.items[1].label == "Salmon Nigiri" and m.items[1].price == 45
    and m.items[1].stock == 20 and m.open == true and m.balance == 200 and m.staff == false, m)

-- 2. a sale: paid, the food handed over, the stock down, the gesture, the store written
H.run(H.now + 300)
H.deliver("crystal_palace:food:buy", 1, { venue = "sushi", item = "nigiri" })
H.run(H.now + 300)
local r = last("crystal_palace:food:result", 1)
check("r37.3 food: a sale: the price taken from the player's cash (opx_infinity's RemoveMoney), the food in their inventory "
    .. "(AddItem: the dish's item), one fewer in stock, the order gesture, the store kept; logged",
    r and r.ok == true and ACC[1].cash == 155 and INV[1] and INV[1].burrito == 1 and sushi.menu[1].stock == 19 and
    tostring(KV["crystal_palace:food:v1"]):find("d:sushi.nigiri=19@45", 1, true) ~= nil and
    H.find("food: player 1 bought Salmon Nigiri at Sushi for 45 %(19 left%)") ~= nil and
    H.find("money: player 1 paid 45 cash for Salmon Nigiri at Sushi") ~= nil, { r, ACC[1], INV[1] })
local animed = false
for _, c in ipairs(calls) do if c[1] == "anim" and c[2] == 1 and c[3] == "order" then animed = true end end
check("r37.3 food: the sale plays the order gesture", animed)

-- 3. not enough money; sold out; closed; a food that cannot be handed over (refunded)
H.run(H.now + 300)
ACC[1].cash = 10
H.deliver("crystal_palace:food:buy", 1, { venue = "sushi", item = "dragon" })
H.run(H.now + 300)
check("r37.3 food: not enough money: refused with what it costs and what they have, the stock untouched",
    last("crystal_palace:food:result", 1).ok == false and tostring(last("crystal_palace:food:result", 1).text):find("60 needed, you have 10", 1, true)
    ~= nil and sushi.menu[2].stock == 20, last("crystal_palace:food:result", 1))
ACC[1].cash = 1000
sushi.menu[3].stock = 0
H.run(H.now + 300)
H.deliver("crystal_palace:food:buy", 1, { venue = "sushi", item = "tuna" })
H.run(H.now + 300)
check("r37.3 food: sold out: refused, nothing taken", last("crystal_palace:food:result", 1).text == "Spicy Tuna Roll is sold out." and ACC[1].cash == 1000)
sushi.menu[2].item = "brokenitem"
H.run(H.now + 300)
H.deliver("crystal_palace:food:buy", 1, { venue = "sushi", item = "dragon" })
H.run(H.now + 300)
check("r37.3 food: the food cannot be handed over: refunded, the stock given back; logged",
    ACC[1].cash == 1000 and sushi.menu[2].stock == 20 and last("crystal_palace:food:result", 1).ok == false and
    H.find("money: player 1 refunded 60 cash") ~= nil, ACC[1])
sushi.menu[2].item = "burrito"

-- 4. the writers list: the framework refuses the palace -- the log says how to fix it
WRITERS.crystal_palace = nil
H.run(H.now + 300)
H.deliver("crystal_palace:food:buy", 1, { venue = "sushi", item = "miso" })
H.run(H.now + 300)
check("r37.3 food: the framework refuses (not a writer): no sale; the log names opx_infinity's EXPORTS.WRITERS",
    last("crystal_palace:food:result", 1).ok == false and ACC[1].cash == 1000 and
    H.find("REFUSED by opx_infinity: not_a_writer %-%- add \"crystal_palace\" to opx_infinity's EXPORTS%.WRITERS") ~= nil)
WRITERS.crystal_palace = true

-- 5. staff: the staff side, stock up, set, price, stock all, close and open; a guest cannot
P[2] = { x = cafe.x, y = cafe.y + 0.4, z = cafe.z }
staffOf[2] = { ["crystal_palace.staff"] = true }
H.deliver("crystal_palace:food:open", 2, { venue = "cafe" })
H.run(H.now + 300)
check("r37.3 food: staff get the staff side", last("crystal_palace:food:menu", 2).staff == true)
local function staffDo(msg) H.run(H.now + 300) H.deliver("crystal_palace:food:staff", 2, msg) H.run(H.now + 300) end
staffDo({ venue = "cafe", op = "add", item = "espresso", n = 10 })
staffDo({ venue = "cafe", op = "set", item = "bagel", n = 3 })
staffDo({ venue = "cafe", op = "price", item = "smoothie", price = 22 })
staffDo({ venue = "cafe", op = "stockall", n = 5 })
staffDo({ venue = "cafe", op = "close" })
local esp, bag, smo = cafe.menu[1], cafe.menu[4], cafe.menu[5]
check("r37.3 food: staff stock a dish up (+10), set one's stock (3), set a price (22), stock the whole venue up (+5), close it; "
    .. "each logged and kept in the store",
    esp.stock == 35 and bag.stock == 8 and smo.price == 22 and cafe.open == false and
    tostring(KV["crystal_palace:food:v1"]):find("v:cafe=0", 1, true) ~= nil and
    H.find("food: staff 2 at Cafe: Espresso: %+10, 30 in stock") ~= nil and H.find("food: staff 2 at Cafe: closed") ~= nil,
    { esp.stock, bag.stock, smo.price, cafe.open })
P[3] = { x = cafe.x, y = cafe.y, z = cafe.z }
ACC[3] = { cash = 500 }
H.deliver("crystal_palace:food:buy", 3, { venue = "cafe", item = "espresso" })
H.run(H.now + 300)
check("r37.3 food: a closed venue sells nothing", last("crystal_palace:food:result", 3).text == "Cafe is closed." and ACC[3].cash == 500)
H.run(H.now + 300)
H.deliver("crystal_palace:food:staff", 3, { venue = "cafe", op = "open" })
H.run(H.now + 300)
check("r37.3 food: a guest cannot change a venue (logged)", cafe.open == false and
    H.find("food: player 3 tried to change Cafe without the staff permission: refused") ~= nil)
staffDo({ venue = "cafe", op = "open" })
H.run(H.now + 300)
H.deliver("crystal_palace:food:buy", 3, { venue = "cafe", item = "smoothie" })
H.run(H.now + 300)
check("r37.3 food: open again, the new price is what is paid", cafe.open == true and ACC[3].cash == 478 and INV[3].water == 1, ACC[3])

-- 6. the store across a restart: decoded into the menus
local saved = KV["crystal_palace:food:v1"]
check("r37.3 food: the store holds every venue's state and every dish's stock and price", type(saved) == "string" and
    select(2, saved:gsub("|d:", "")) == 30 and select(2, saved:gsub("|v:", "")) + (saved:sub(3, 4) == "v:" and 1 or 0) >= 6, saved)
H.command("cp_food", 0, { "status" })
H.run(H.now + 100)
check("r37.3 food: /cp_food status: each venue, the sales, the money's source",
    H.find("food 0%.35%.0: on; %d+ menus opened, 2 sold %(67 taken%), %d+ refused, %d+ staff changes; paid from opx_infinity's cash account") ~= nil)
check("r37.3 food: no Lua errors", (H.errors or 0) == 0, H.errors)
return results
end

return T
