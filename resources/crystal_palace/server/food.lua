-- Crystal Palace (server): r37.3 -- the Food Hall's vendors: menus, stock, prices, sales.
--
-- The owner (2026-12-02): "make a real food vendor script and menu ui system for palace staff to stock up each vendor and
-- allow clients to purchase any food there add them at the food venue booths".
--
-- The six venues along the Food Hall's outer wall (the layout's food.venues: the Sushi, Tacos and Noodles kiosks, the
-- Ramen Bar, the Steakhouse and the Cafe counters) each sell their own menu (config.food.menus). At a venue's order point
-- (in front of its stools, facing its counter) E opens its menu (client/food.lua, web/food.html): what it serves, the
-- price, how many are left. Buying one takes the price from the player's account (server/money.lua: the RP framework's)
-- and gives them the food (an item of the framework's inventory, config: each dish's `item`); the stock goes down by one,
-- and a sold-out dish cannot be bought. Staff (config.food.permissions) see the venue's staff side in the same menu: stock
-- up a dish (+1, +5, +10, +25), set its stock or its price, stock up the whole venue, open or close it. The stock, the
-- prices and which venues are open are kept in the resource's store (Open77.kvp) across restarts.
-- Logged: every menu opened, every sale (who, what, the price, the stock left), every refusal and why, every staff change
-- (who, what); /cp_food [status | open <venue> | close <venue> | stock <venue> [n]] (operators).
--
-- r39 (0.39.0, 2026-12-03) -- the owner: "make sure there are options to pay in eddies or bank". The menu shows each
-- account the player may pay from (config.money.accounts: Eddies, Bank) with its balance, and Buy pays from the one
-- picked (remembered for the player until they leave); a refund goes back to that account. A dish without a price in
-- the config costs config.food.defaultPrice. When the framework does not let the palace take payments yet, the menu
-- says so (server/money.lua's payment check) instead of letting the player try.
local cfg = CrystalPalace.config
local fcfg = cfg.food or {}
local log, notify, fmtPos = CrystalPalace.log, CrystalPalace.notify, CrystalPalace.fmtPos
local L = CrystalPalace.layout or {}
local MONEY = CrystalPalace.money
local KVP = type(Open77) == "table" and type(Open77.kvp) == "table" and Open77.kvp or nil
local VERSION = "0.39.0"
local STORE_KEY = "crystal_palace:food:v1"

local enabled = fcfg.enabled ~= false and type(L.food) == "table" and type(L.food.venues) == "table"
local REACH = tonumber(fcfg.reach) or 3.0
local MAX_STOCK = math.floor(tonumber(fcfg.maxStock) or 999)
local START = math.floor(tonumber(fcfg.startStock) or 20)
local PRICE_MAX = math.floor(tonumber(fcfg.priceMax) or 100000)
local DEFAULT_PRICE = math.max(0, math.floor(tonumber(fcfg.defaultPrice) or 25))   -- r39: a dish without a price
local PERMS = fcfg.permissions or { "crystal_palace.staff", "crystal_palace.admin", "command.cp_go" }

local VENUES, BY_ID = {}, {}
for _, v in ipairs(enabled and L.food.venues or {}) do
    local menu = {}
    for _, d in ipairs((fcfg.menus or {})[v.id] or {}) do
        if type(d) == "table" and type(d.id) == "string" then
            menu[#menu + 1] = { id = d.id, label = tostring(d.label or d.id), desc = tostring(d.desc or ""),
                                price = math.max(0, math.floor(tonumber(d.price) or DEFAULT_PRICE)), item = d.item, kind = d.kind or "food",
                                stock = START }
        end
    end
    local venue = { id = v.id, name = v.name, kind = v.kind, x = v.x, y = v.y, z = v.z, heading = v.heading, open = true,
                    menu = menu, sold = 0 }
    VENUES[#VENUES + 1] = venue
    BY_ID[v.id] = venue
end
if #VENUES == 0 then enabled = false end
local stats = { opened = 0, sold = 0, refused = 0, staff = 0, revenue = 0 }
local busy = {}              -- player -> true while a purchase is being paid
local lastAsk = {}
local lastPay = {}           -- r39: player -> the account they last paid from (the menu's choice, until they leave)

local function dishOf(venue, id)
    for _, d in ipairs(venue.menu) do if d.id == id then return d end end
    return nil
end

-- ------------------------------------------------------------------ the store
local function encode()
    local parts = {}
    for _, v in ipairs(VENUES) do
        parts[#parts + 1] = ("v:%s=%d"):format(v.id, v.open and 1 or 0)
        for _, d in ipairs(v.menu) do parts[#parts + 1] = ("d:%s.%s=%d@%d"):format(v.id, d.id, d.stock, d.price) end
    end
    return "1|" .. table.concat(parts, "|")
end
local function decode(text)
    if type(text) ~= "string" or text:sub(1, 2) ~= "1|" then return 0 end
    local n = 0
    for rec in text:sub(3):gmatch("[^|]+") do
        local vid, open = rec:match("^v:([%w_]+)=([01])$")
        if vid and BY_ID[vid] then BY_ID[vid].open = open == "1" n = n + 1 end
        local vid2, did, stock, price = rec:match("^d:([%w_]+)%.([%w_]+)=(%d+)@(%d+)$")
        local venue = vid2 and BY_ID[vid2]
        local d = venue and dishOf(venue, did)
        if d then
            d.stock = math.max(0, math.min(MAX_STOCK, tonumber(stock) or d.stock))
            d.price = math.max(0, math.min(PRICE_MAX, tonumber(price) or d.price))
            n = n + 1
        end
    end
    return n
end
local function save(why)
    if not KVP or type(KVP.set) ~= "function" then return false end
    local ok, done, err = pcall(KVP.set, STORE_KEY, encode())
    if not ok or done == false then
        log("food: the store could not be written (%s): %s", tostring(why), tostring(ok and err or done))
        return false
    end
    return true
end

-- ------------------------------------------------------------------ who, where
local function posOf(pid)
    local ok, p = pcall(Open77.players.position, pid)
    if ok and type(p) == "table" and type(p.x) == "number" then return p end
    return nil
end
local function staff(pid)
    local ok = CrystalPalace.permitted(pid, PERMS)
    return ok == true
end
local function near(pid, venue)
    local p = posOf(pid)
    if not p then return false, nil end
    local d = math.sqrt((p.x - venue.x) ^ 2 + (p.y - venue.y) ^ 2)
    return d <= REACH and math.abs((p.z or venue.z) - venue.z) <= 3.0, d, p
end

--- What a player's menu shows (staff: the staff side too).
local function menuFor(pid, venue, note)
    local isStaff = staff(pid)
    local items = {}
    for _, d in ipairs(venue.menu) do
        items[#items + 1] = { id = d.id, label = d.label, desc = d.desc, price = d.price, stock = d.stock, kind = d.kind }
    end
    local accounts = MONEY and MONEY.balances(pid) or {}
    local pay = MONEY and MONEY.account(lastPay[pid]) or nil
    local bal = nil
    for _, a in ipairs(accounts) do if a.id == pay then bal = a.balance end end
    local payments = MONEY and MONEY.admission and MONEY.admission() or nil
    return { venue = venue.id, name = venue.name, kind = venue.kind, open = venue.open, items = items, staff = isStaff == true,
             balance = bal, accounts = accounts, pay = pay, payments = payments,
             currency = fcfg.currency or "eddies", note = note, maxStock = MAX_STOCK }
end

local function sendMenu(pid, venue, note)
    CreateThread(function()                        -- the balance is the framework's answer: awaited off the caller
        TriggerClientEvent("crystal_palace:food:menu", pid, menuFor(pid, venue, note))
    end)
end

local function result(pid, ok, text)
    TriggerClientEvent("crystal_palace:food:result", pid, { ok = ok, text = text })
    notify(pid, ok and "success" or "error", text, 4000)
end

-- ------------------------------------------------------------------ the menu, a sale
local function open(pid, msg)
    local venue = BY_ID[tostring(msg.venue or "")]
    if not venue then return end
    local ok, d = near(pid, venue)
    if not ok then
        log("food: player %d asked for %s's menu from %s m away: refused", pid, venue.name, d and ("%.1f"):format(d) or "?")
        return
    end
    stats.opened = stats.opened + 1
    log("food: player %d opens %s's menu (%s, %d dishes)%s", pid, venue.name, venue.open and "open" or "CLOSED", #venue.menu,
        staff(pid) and " -- staff" or "")
    sendMenu(pid, venue)
end

local function buy(pid, msg)
    local venue = BY_ID[tostring(msg.venue or "")]
    local d = venue and dishOf(venue, tostring(msg.item or ""))
    if not venue or not d then return end
    local account = MONEY.account(msg.pay ~= nil and tostring(msg.pay) or lastPay[pid])
    lastPay[pid] = account
    local function refuse(text, why)
        stats.refused = stats.refused + 1
        log("food: player %d's %s at %s (%s) refused: %s", pid, d.label, venue.name, account, why or text)
        result(pid, false, text)
        sendMenu(pid, venue)
    end
    local ok = near(pid, venue)
    if not ok then return refuse("Step up to the counter to order.", "not at the order point") end
    if not venue.open then return refuse(venue.name .. " is closed.", "the venue is closed") end
    if d.stock <= 0 then return refuse(d.label .. " is sold out.", "sold out") end
    if busy[pid] then return refuse("One order at a time.", "an order is already being paid") end
    busy[pid] = true
    d.stock = d.stock - 1                                  -- held while it is paid for
    CreateThread(function()
        local paid, why = MONEY.charge(pid, d.price, ("%s at %s"):format(d.label, venue.name), account)
        if not paid then
            d.stock = d.stock + 1
            busy[pid] = nil
            return refuse(("No sale: %s."):format(why or "the payment did not go through"), "payment: " .. tostring(why))
        end
        local given, gwhy = MONEY.give(pid, d.item, 1, ("%s at %s"):format(d.label, venue.name))
        if not given then
            d.stock = d.stock + 1
            MONEY.refund(pid, d.price, ("%s at %s: the food could not be handed over"):format(d.label, venue.name), account)
            busy[pid] = nil
            return refuse("No sale: the food could not be handed over (refunded).", "the item: " .. tostring(gwhy))
        end
        busy[pid] = nil
        venue.sold = venue.sold + 1
        stats.sold = stats.sold + 1
        stats.revenue = stats.revenue + d.price
        save("a sale")
        log("food: player %d bought %s at %s for %d %s (%s left)", pid, d.label, venue.name, d.price, account, d.stock)
        result(pid, true, ("%s -- enjoy!"):format(d.label))
        sendMenu(pid, venue, ("Bought: %s"):format(d.label))
        local G = fcfg.gesture
        if G and type(Open77.animations) == "table" and type(Open77.animations.play) == "function" then
            local okG, st, err = pcall(Open77.animations.play, pid, G, { durationMs = 3000 })
            if not okG or not st then log("food: player %d's %s gesture not played: %s", pid, G, tostring(okG and err or st)) end
        end
    end)
end

-- staff: stock, price, open/close
local function staffChange(pid, msg)
    local venue = BY_ID[tostring(msg.venue or "")]
    if not venue then return end
    if not staff(pid) then
        log("food: player %d tried to change %s without the staff permission: refused", pid, venue.name)
        return result(pid, false, "Staff only.")
    end
    local op = tostring(msg.op or "")
    local d = msg.item and dishOf(venue, tostring(msg.item)) or nil
    local text
    if op == "add" and d then
        local n = math.max(1, math.min(MAX_STOCK, math.floor(tonumber(msg.n) or 1)))
        d.stock = math.min(MAX_STOCK, d.stock + n)
        text = ("%s: +%d, %d in stock"):format(d.label, n, d.stock)
    elseif op == "set" and d then
        d.stock = math.max(0, math.min(MAX_STOCK, math.floor(tonumber(msg.n) or d.stock)))
        text = ("%s: %d in stock"):format(d.label, d.stock)
    elseif op == "price" and d then
        d.price = math.max(0, math.min(PRICE_MAX, math.floor(tonumber(msg.price) or d.price)))
        text = ("%s: price %d"):format(d.label, d.price)
    elseif op == "stockall" then
        local n = math.max(1, math.min(MAX_STOCK, math.floor(tonumber(msg.n) or 10)))
        for _, dd in ipairs(venue.menu) do dd.stock = math.min(MAX_STOCK, dd.stock + n) end
        text = ("every dish +%d"):format(n)
    elseif op == "open" or op == "close" then
        venue.open = op == "open"
        text = venue.open and "open" or "closed"
    else
        return
    end
    stats.staff = stats.staff + 1
    save("staff: " .. op)
    log("food: staff %d at %s: %s", pid, venue.name, text)
    result(pid, true, venue.name .. ": " .. text)
    sendMenu(pid, venue)
end

local function guarded(fn)
    return function(msg)
        local pid = tonumber(source)
        if not pid or not enabled then return end
        local now = GetGameTimer()
        if lastAsk[pid] and now - lastAsk[pid] < 200 then return end
        lastAsk[pid] = now
        fn(pid, type(msg) == "table" and msg or {})
    end
end
RegisterNetEvent("crystal_palace:food:open", guarded(open))
RegisterNetEvent("crystal_palace:food:buy", guarded(buy))
RegisterNetEvent("crystal_palace:food:staff", guarded(staffChange))

AddEventHandler("playerDropped", function()
    local pid = tonumber(source)
    if pid then busy[pid], lastAsk[pid], lastPay[pid] = nil, nil, nil end
end)

local function status()
    local parts = {}
    for _, v in ipairs(VENUES) do
        local left, out = 0, 0
        for _, d in ipairs(v.menu) do left = left + d.stock if d.stock <= 0 then out = out + 1 end end
        parts[#parts + 1] = ("%s %s (%d dishes, %d in stock, %d sold out, %d sold)"):format(v.name, v.open and "open" or "CLOSED",
            #v.menu, left, out, v.sold)
    end
    return ("food %s: %s; %d menus opened, %d sold (%d taken), %d refused, %d staff changes; paid from %s; %s"):format(VERSION,
        enabled and "on" or "off", stats.opened, stats.sold, stats.revenue, stats.refused, stats.staff,
        MONEY and MONEY.describe() or "?", table.concat(parts, "; "))
end
CrystalPalace.foodStatus = status
CrystalPalace.foodVenues = function() return VENUES end

RegisterCommand(fcfg.command or "cp_food", function(src, args)
    args = args or {}
    local sub = tostring(args[1] or "status")
    local venue = args[2] and BY_ID[tostring(args[2])]
    if (sub == "open" or sub == "close") and venue then
        venue.open = sub == "open"
        save("/cp_food " .. sub)
        log("food: %s %s by /cp_food", venue.name, venue.open and "opened" or "closed")
    elseif sub == "stock" and venue then
        local n = math.max(1, math.min(MAX_STOCK, math.floor(tonumber(args[3]) or 10)))
        for _, d in ipairs(venue.menu) do d.stock = math.min(MAX_STOCK, d.stock + n) end
        save("/cp_food stock")
        log("food: %s: every dish +%d by /cp_food", venue.name, n)
    end
    local line = status()
    log("%s", line)
    if src and src > 0 then notify(src, "info", line, 10000) end
end, true)

if enabled then
    local kept = 0
    if KVP and type(KVP.get) == "function" then
        local ok, text = pcall(KVP.get, STORE_KEY)
        if ok then kept = decode(text) end
    end
    local nd = 0
    for _, v in ipairs(VENUES) do nd = nd + #v.menu end
    log("food %s: %d venues, %d dishes (%s); %s; E at a venue's order point opens its menu (within %.1f m)", VERSION, #VENUES, nd,
        kept > 0 and ("the stock and prices kept: " .. kept .. " entries") or ("a new stock: " .. START .. " of each"),
        KVP and "kept in the store" or "NO Open77.kvp: the stock lasts until a restart", REACH)
else
    log("food %s: off (%s)", VERSION, fcfg.enabled == false and "config.food.enabled = false" or "no Food Hall venues in this layout")
end
