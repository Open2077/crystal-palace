-- crystal_palace server: r37.3 -- the Food Hall's vendors (server/money.lua, server/food.lua). Run by run_tests.py after
-- harness.lua, shared/station.lua and shared/config.lua, with server/main.lua, server/money.lua and server/food.lua. The RP
-- framework (opx_infinity) is a stand-in reached through Open77.exports.call (a promise awaited, as on the server): its
-- accounts, inventories and its writers list. FOOD_MODE "noprovider": the framework is not running. r39: the stand-in
-- answers as opx_infinity does (one table, EDDIES and BANK, export.callerDenied); paying with Eddies or Bank.
local L = CrystalPalace.layout
local P, notes, staffOf, KV = {}, {}, {}, {}
local ACC, INV = {}, {}
local WRITERS = { crystal_palace = true }
local calls = {}
local providerState = (FOOD_MODE == "noprovider") and "stopped" or "running"   -- r39: Open77 says "running"

local function promise(a, b)
    return { await = function() return a, b end, status = function() return "resolved" end }
end
-- r39: opx_infinity as it really answers (its core/server/exports.lua and character module): ONE table per call,
-- { ok = true, value = ... } or { ok = false, error = <code> }; its money types EDDIES and BANK; a write from a resource
-- that is not in its WRITERS answers export.callerDenied before anything else is looked at; a player id that is not
-- connected is export.badArgument, a connected player without a character error.notLoggedIn; never below zero
-- (money.insufficient). r37.3's stand-in answered true / false with "cash" -- which is how the real one went unread.
local function refuse(code) return { ok = false, error = code } end
local function okv(v) return { ok = true, value = v } end
local TYPES = { EDDIES = true, BANK = true }
local LEDGER, CITIZEN = {}, {}
local function written() if not WRITERS.crystal_palace then return refuse("export.callerDenied") end end
local function loaded(src)
    if type(src) ~= "number" or src < 1 or P[src] == nil then return nil, refuse("export.badArgument") end
    if ACC[src] == nil then return nil, refuse("error.notLoggedIn") end
    return ACC[src]
end
local function amountOf(n) n = math.tointeger(n) if not n or n < 1 then return nil end return n end
local OPX = {
    GetMoney = function(src, t)
        local a, r = loaded(src) if not a then return r end
        if t == nil then return okv({ EDDIES = a.EDDIES or 0, BANK = a.BANK or 0 }) end
        if not TYPES[t] then return refuse("money.badType") end
        return okv(a[t] or 0)
    end,
    RemoveMoney = function(src, t, amount, reason)
        local w = written() if w then return w end
        local a, r = loaded(src) if not a then return r end
        if not TYPES[t] then return refuse("money.badType") end
        local n = amountOf(amount) if not n then return refuse("money.badAmount") end
        if (a[t] or 0) - n < 0 then return refuse("money.insufficient") end
        a[t] = (a[t] or 0) - n
        LEDGER[#LEDGER + 1] = { src, t, -n, reason }
        return okv(a[t])
    end,
    AddMoney = function(src, t, amount, reason)
        local w = written() if w then return w end
        local a, r = loaded(src) if not a then return r end
        if not TYPES[t] then return refuse("money.badType") end
        local n = amountOf(amount) if not n then return refuse("money.badAmount") end
        a[t] = (a[t] or 0) + n
        LEDGER[#LEDGER + 1] = { src, t, n, reason }
        return okv(a[t])
    end,
    AddMoneyOffline = function(citizen, t, amount, reason)
        local w = written() if w then return w end
        if not TYPES[t] then return refuse("money.badType") end
        local n = amountOf(amount) if not n then return refuse("money.badAmount") end
        for src, c in pairs(CITIZEN) do
            if c == citizen and ACC[src] then
                ACC[src][t] = (ACC[src][t] or 0) + n
                LEDGER[#LEDGER + 1] = { citizen, t, n, reason }
                return okv(true)
            end
        end
        return refuse("character.notFound")
    end,
    GetPlayerData = function(src)
        local a, r = loaded(src) if not a then return r end
        CITIZEN[src] = CITIZEN[src] or ("CP" .. tostring(src))
        return okv({ citizenId = CITIZEN[src], source = src })
    end,
    AddItem = function(src, item, count)
        local w = written() if w then return w end
        local a, r = loaded(src) if not a then return r end
        if item == "brokenitem" then return refuse("unknown_item") end
        INV[src] = INV[src] or {}
        INV[src][item] = (INV[src][item] or 0) + count
        return okv(true)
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
            if res ~= "opx_infinity" or providerState ~= "running" then return nil, "resource_not_started" end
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
    ACC[1] = { EDDIES = 500, BANK = 0 }
    H.deliver("crystal_palace:food:buy", 1, { venue = "sushi", item = "nigiri" })
    H.run(H.now + 300)
    check("r37.3 food: the framework not running: nothing is sold, the player told, the stock kept; logged with the reason",
        last("crystal_palace:food:result", 1).ok == false and sushi.menu[1].stock == 20 and ACC[1].EDDIES == 500 and
        tostring(last("crystal_palace:food:result", 1).text):find("payments are not available", 1, true) ~= nil and
        H.find("money: player 1: 45 EDDIES for Salmon Nigiri at Sushi REFUSED: opx_infinity is stopped") ~= nil,
        last("crystal_palace:food:result", 1))
    check("r37.3 food: no Lua errors", (H.errors or 0) == 0, H.errors)
    return results
end

H.run(H.now + 100)
check("r39 food: the start lines (paid from Eddies or Bank; the payment check: the palace may take payments; the venues, "
    .. "the stock, the store)",
    H.find("money: purchases are paid from opx_infinity's accounts: Eddies %(EDDIES%) or Bank %(BANK%) %(running; payments "
        .. "unknown; nothing sold while it is not running%)") ~= nil and
    H.find("money: opx_infinity: writes ADMITTED %(the payment check answered export%.badArgument%)") ~= nil and
    H.find("food 0%.39%.0: 6 venues, 30 dishes %(a new stock: 20 of each%); kept in the store") ~= nil)

-- 1. the menu: only at the venue's order point
P[1] = { x = sushi.x + 10, y = sushi.y, z = sushi.z }
ACC[1] = { EDDIES = 200, BANK = 1000 }
H.deliver("crystal_palace:food:open", 1, { venue = "sushi" })
H.run(H.now + 300)
check("r37.3 food: no menu from 10 m away (logged)", last("crystal_palace:food:menu", 1) == nil and
    H.find("food: player 1 asked for Sushi's menu from 10%.0 m away: refused") ~= nil)
P[1] = { x = sushi.x + 0.5, y = sushi.y, z = sushi.z }
H.deliver("crystal_palace:food:open", 1, { venue = "sushi" })
H.run(H.now + 300)
local m = last("crystal_palace:food:menu", 1)
check("r39 food: at the order point the menu comes: the dishes, prices and stock, open, no staff side; both accounts with "
    .. "their balances (Eddies 200, Bank 1000), paying with Eddies to start, payments admitted",
    m and m.venue == "sushi" and m.name == "Sushi" and #m.items == 5 and m.items[1].label == "Salmon Nigiri" and m.items[1].price == 45
    and m.items[1].stock == 20 and m.open == true and m.balance == 200 and m.staff == false and type(m.accounts) == "table" and
    #m.accounts == 2 and m.accounts[1].id == "EDDIES" and m.accounts[1].label == "Eddies" and m.accounts[1].balance == 200 and
    m.accounts[2].id == "BANK" and m.accounts[2].balance == 1000 and m.pay == "EDDIES" and m.payments == "admitted", m)

-- 2. a sale: paid, the food handed over, the stock down, the gesture, the store written
H.run(H.now + 300)
H.deliver("crystal_palace:food:buy", 1, { venue = "sushi", item = "nigiri", pay = "EDDIES" })
H.run(H.now + 300)
local r = last("crystal_palace:food:result", 1)
check("r39 food: a sale paid with Eddies: the price taken from the player's EDDIES (opx_infinity's RemoveMoney), the bank "
    .. "untouched, the food in their inventory (AddItem: the dish's item), one fewer in stock, the order gesture, the store "
    .. "kept; logged with the account",
    r and r.ok == true and ACC[1].EDDIES == 155 and ACC[1].BANK == 1000 and INV[1] and INV[1].burrito == 1 and
    sushi.menu[1].stock == 19 and tostring(KV["crystal_palace:food:v1"]):find("d:sushi.nigiri=19@45", 1, true) ~= nil and
    H.find("food: player 1 bought Salmon Nigiri at Sushi for 45 EDDIES %(19 left%)") ~= nil and
    H.find("money: player 1 paid 45 EDDIES for Salmon Nigiri at Sushi %(opx_infinity: 155 left%)") ~= nil, { r, ACC[1], INV[1] })
local animed = false
for _, c in ipairs(calls) do if c[1] == "anim" and c[2] == 1 and c[3] == "order" then animed = true end end
check("r37.3 food: the sale plays the order gesture", animed)

-- r39: paying with the bank; the choice remembered in the next menu; not enough in the bank
H.run(H.now + 300)
H.deliver("crystal_palace:food:buy", 1, { venue = "sushi", item = "dragon", pay = "BANK" })
H.run(H.now + 300)
local mb = last("crystal_palace:food:menu", 1)
check("r39 food: paid with the Bank: 60 taken from BANK, Eddies untouched, the food handed over; the next menu shows the "
    .. "new bank balance and keeps Bank chosen; logged with the account",
    last("crystal_palace:food:result", 1).ok == true and ACC[1].BANK == 940 and ACC[1].EDDIES == 155 and INV[1].burrito == 2 and
    sushi.menu[2].stock == 19 and mb and mb.pay == "BANK" and mb.accounts[2].balance == 940 and mb.balance == 940 and
    H.find("money: player 1 paid 60 BANK for Dragon Roll at Sushi %(opx_infinity: 940 left%)") ~= nil and
    H.find("food: player 1 bought Dragon Roll at Sushi for 60 BANK %(19 left%)") ~= nil, { ACC[1], mb and mb.pay })
H.run(H.now + 300)
ACC[1].BANK = 10
H.deliver("crystal_palace:food:buy", 1, { venue = "sushi", item = "dragon", pay = "bank" })
H.run(H.now + 300)
check("r39 food: not enough in the bank: refused with what it costs and what the bank has, nothing taken, the stock kept",
    last("crystal_palace:food:result", 1).ok == false and tostring(last("crystal_palace:food:result", 1).text):find(
    "not enough in your bank (60 needed, you have 10)", 1, true) ~= nil and ACC[1].BANK == 10 and sushi.menu[2].stock == 19,
    last("crystal_palace:food:result", 1))
ACC[1].BANK = 1000
sushi.menu[2].stock = 20

-- 3. not enough money; sold out; closed; a food that cannot be handed over (refunded)
H.run(H.now + 300)
ACC[1].EDDIES = 10
H.deliver("crystal_palace:food:buy", 1, { venue = "sushi", item = "dragon", pay = "EDDIES" })
H.run(H.now + 300)
check("r37.3 food: not enough money: refused with what it costs and what they have, the stock untouched",
    last("crystal_palace:food:result", 1).ok == false and tostring(last("crystal_palace:food:result", 1).text):find(
    "not enough eddies (60 needed, you have 10)", 1, true) ~= nil and sushi.menu[2].stock == 20, last("crystal_palace:food:result", 1))
ACC[1].EDDIES = 1000
sushi.menu[3].stock = 0
H.run(H.now + 300)
H.deliver("crystal_palace:food:buy", 1, { venue = "sushi", item = "tuna" })
H.run(H.now + 300)
check("r37.3 food: sold out: refused, nothing taken", last("crystal_palace:food:result", 1).text == "Spicy Tuna Roll is sold out." and ACC[1].EDDIES == 1000)
sushi.menu[2].item = "brokenitem"
H.run(H.now + 300)
H.deliver("crystal_palace:food:buy", 1, { venue = "sushi", item = "dragon" })
H.run(H.now + 300)
check("r37.3 food: the food cannot be handed over: refunded (to the account it was paid from), the stock given back; logged",
    ACC[1].EDDIES == 1000 and sushi.menu[2].stock == 20 and last("crystal_palace:food:result", 1).ok == false and
    H.find("money: player 1 refunded 60 EDDIES") ~= nil, ACC[1])
sushi.menu[2].item = "burrito"

-- 4. the writers list: the framework refuses the palace -- the log says how to fix it
WRITERS.crystal_palace = nil
H.run(H.now + 300)
H.deliver("crystal_palace:food:buy", 1, { venue = "sushi", item = "miso" })
H.run(H.now + 300)
check("r39 food: the framework refuses the palace (not in its WRITERS): NO sale -- nothing taken and NOTHING handed over "
    .. "(r37.3 read that refusal as paid), the stock kept; the player told payments are not switched on; the log says "
    .. "what to add to opx_infinity's EXPORTS.WRITERS",
    last("crystal_palace:food:result", 1).ok == false and ACC[1].EDDIES == 1000 and (INV[1].water or 0) == 0 and
    sushi.menu[4].stock == 20 and tostring(last("crystal_palace:food:result", 1).text):find("payments are not switched on", 1, true) ~= nil and
    H.find("REFUSED by opx_infinity: export%.callerDenied %-%- add `crystal_palace = true` to opx_infinity's EXPORTS%.WRITERS") ~= nil,
    last("crystal_palace:food:result", 1))
H.command("cp_money", 0, {})
H.run(H.now + 300)
check("r39 food: /cp_money while not a writer: the payment check says REFUSED and what to add",
    H.find("money: opx_infinity: writes REFUSED %(export%.callerDenied%) %-%- add `crystal_palace = true` to opx_infinity's EXPORTS%.WRITERS") ~= nil
    and H.find("money: opx_infinity's accounts: Eddies %(EDDIES%) or Bank %(BANK%) %(running; payments refused;") ~= nil)
WRITERS.crystal_palace = true
H.command("cp_money", 0, {})
H.run(H.now + 300)
check("r39 food: /cp_money once a writer: ADMITTED again",
    H.find("money: opx_infinity's accounts: Eddies %(EDDIES%) or Bank %(BANK%) %(running; payments admitted;") ~= nil)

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
ACC[3] = { EDDIES = 500, BANK = 0 }
H.deliver("crystal_palace:food:buy", 3, { venue = "cafe", item = "espresso" })
H.run(H.now + 300)
check("r37.3 food: a closed venue sells nothing", last("crystal_palace:food:result", 3).text == "Cafe is closed." and ACC[3].EDDIES == 500)
H.run(H.now + 300)
H.deliver("crystal_palace:food:staff", 3, { venue = "cafe", op = "open" })
H.run(H.now + 300)
check("r37.3 food: a guest cannot change a venue (logged)", cafe.open == false and
    H.find("food: player 3 tried to change Cafe without the staff permission: refused") ~= nil)
staffDo({ venue = "cafe", op = "open" })
H.run(H.now + 300)
H.deliver("crystal_palace:food:buy", 3, { venue = "cafe", item = "smoothie" })
H.run(H.now + 300)
check("r37.3 food: open again, the new price is what is paid", cafe.open == true and ACC[3].EDDIES == 478 and INV[3].water == 1, ACC[3])

-- 6. the store across a restart: decoded into the menus
local saved = KV["crystal_palace:food:v1"]
check("r37.3 food: the store holds every venue's state and every dish's stock and price", type(saved) == "string" and
    select(2, saved:gsub("|d:", "")) == 30 and select(2, saved:gsub("|v:", "")) + (saved:sub(3, 4) == "v:" and 1 or 0) >= 6, saved)
H.command("cp_food", 0, { "status" })
H.run(H.now + 100)
check("r37.3 food: /cp_food status: each venue, the sales, the money's source",
    H.find("food 0%.39%.0: on; %d+ menus opened, 3 sold %(127 taken%), %d+ refused, %d+ staff changes; paid from opx_infinity's accounts: Eddies %(EDDIES%) or Bank %(BANK%)") ~= nil)
check("r37.3 food: no Lua errors", (H.errors or 0) == 0, H.errors)
return results
end

return T
