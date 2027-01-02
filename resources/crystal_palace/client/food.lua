-- Crystal Palace (client): r37.3 -- the Food Hall's vendors in the game (server/food.lua sells, web/food.html shows).
--
-- At each venue's order point (the layout's food.venues) a card shows ("<venue>  -  Menu  -  E"); E asks the server for
-- the venue's menu and this game opens it (web/food.html on a WebUI page, the mouse given to it): the dishes, their
-- prices and how many are left, Buy on each; staff see the venue's staff side too (stock up, set the stock or the price,
-- open or close the venue). Every button only ASKS the server, which answers with the menu again and a line saying what
-- happened. Esc or Close closes it, and so does walking away. Where a stool's card is nearer (client/seats.lua), that one
-- shows and takes E. Logged as "[crystal_palace] food: ..." in the game's Open77 log: the start line, every menu, every
-- ask and every answer; /cp_food_client prints the state.
local VERSION = "0.45.0"
local SCAN_MS = 300
local REACH = 2.6
-- r45: the page is there only while it is used (every full-screen page keeps pictures as big as the screen in the graphics
-- card's memory): it goes this long after the menu closed, and one that has not said it is ready in time is given up
local LINGER_MS = 20000
local READY_MS = 10000
local L = CrystalPalace and CrystalPalace.layout or {}
local AN = type(Open77) == "table" and Open77.anchors or nil
local VENUES = (type(L.food) == "table" and L.food.venues) or {}
local S = { prompt = nil, promptKey = nil, page = nil, ready = false, queue = {}, why = nil, open = nil, asks = 0,
            lastAsk = -10000, menus = 0 }
CrystalPalace.foodClient = S

local function log(fmt, ...)
    local ok, line = pcall(string.format, fmt, ...)
    print("[crystal_palace] food: " .. (ok and line or tostring(fmt)))
end
local function nowMs() return math.floor(tonumber(GetGameTimer()) or 0) end
local failNote = {}
local function failed(what, reason)
    local t = nowMs()
    if failNote[what] == nil or t - failNote[what] >= 60000 then
        failNote[what] = t
        log("%s failed: %s", what, tostring(reason))
    end
end

local function here()
    if type(Open77) ~= "table" or type(Open77.character) ~= "table" or type(Open77.character.position) ~= "function" then
        return nil
    end
    local ok, x, y, z = pcall(Open77.character.position)
    if ok and type(x) == "table" then return { x = x.x, y = x.y, z = x.z } end
    if ok and type(x) == "number" then return { x = x, y = y, z = z } end
    return nil
end

local function venueById(id)
    for _, v in ipairs(VENUES) do if v.id == id then return v end end
    return nil
end

local function nearest(p)
    local best, bd = nil, nil
    for _, v in ipairs(VENUES) do
        if math.abs((p.z or v.z) - v.z) <= 2.0 then
            local d = math.sqrt((v.x - p.x) ^ 2 + (v.y - p.y) ^ 2)
            if d <= REACH and (not bd or d < bd) then best, bd = v, d end
        end
    end
    return best, bd
end
S.nearest = nearest

-- ------------------------------------------------------------------ the page
local function send(ev, payload)
    if not S.page then return false end
    if not S.ready then
        S.queue[#S.queue + 1] = { ev, payload }
        if #S.queue > 10 then table.remove(S.queue, 1) end
        return true
    end
    local ok, err = pcall(S.page.send, S.page, ev, payload)
    if not ok then log("the page refused %s: %s", ev, tostring(err)) end
    return ok
end

local function focus(on, why)
    if not S.page then return end
    local ok, res, reason = pcall(S.page.setFocus, S.page, on, on)
    log("the menu %s the keyboard and mouse (%s)%s", on and "takes" or "gives back", why,
        (ok and res ~= false) and "" or (" -- refused: " .. tostring(ok and reason or res)))
end

local function dropPage(why)
    local p = S.page
    if not p then return end
    S.page, S.ready, S.queue = nil, false, {}
    if type(p.destroy) == "function" then pcall(p.destroy, p) end
    log("the %s page is gone (%s)", "menu", why)
end

local function close(why)
    if not S.open then return end
    log("the %s menu closed (%s)", tostring(S.open), why)
    S.open = nil
    send("food:hide", {})
    focus(false, why)
    S.later()
end
S.close = close
--- Closed: the page waits LINGER_MS for the next menu, then it goes.
function S.later()
    local p, n = S.page, (S.closed or 0) + 1
    S.closed = n
    if p then SetTimeout(LINGER_MS, function() if S.page == p and S.closed == n and not S.open then dropPage(("closed for %d s"):format(LINGER_MS // 1000)) end end) end
end

local function makePage()
    if S.page or S.why then return S.page end
    local make = (type(Open77) == "table" and type(Open77.webui) == "table" and Open77.webui.create) or
        (type(WebUI) == "table" and WebUI.create) or nil
    if not make then
        S.why = "no WebUI in this game"
        log("NO WebUI in this game: the menus cannot be shown (the server's notifications still say what happens)")
        return nil
    end
    local ok, p, why = pcall(make, { entry = "web/food.html", layer = "menu", width = 1920, height = 1080, fps = 30,
                                     transparent = true, visible = true, zIndex = 6 })
    if not ok or not p then
        why = tostring(ok and why or p)
        if why ~= "resource_preparing" then S.why = why end
        log("the menu page could not be made: %s", why)
        return nil
    end
    S.page = p
    SetTimeout(READY_MS, function()
        -- (never the keyboard for a page that does not come)
        if S.page ~= p or S.ready then return end
        log("the page has not said it is ready after %d s", READY_MS // 1000)
        close("the page did not come up")
        dropPage("it never came up")
    end)
    local function on(ev, fn)
        pcall(p.on, p, ev, function(payload)
            local okH, err = pcall(fn, type(payload) == "table" and payload or {})
            if not okH then log("the page's %s failed here: %s", ev, tostring(err)) end
        end)
    end
    local function ready()
        if S.ready then return end
        S.ready = true
        log("the menu page is ready (%d message(s) waited)", #S.queue)
        local q = S.queue
        S.queue = {}
        for _, m in ipairs(q) do send(m[1], m[2]) end
    end
    on("ui:ready", ready)
    on("food:hello", ready)
    on("food:buy", function(m)
        if not S.open then return end
        S.asks = S.asks + 1
        log("asks to buy %s at %s, paying with %s", tostring(m.item), tostring(S.open), tostring(m.pay))
        TriggerServerEvent("crystal_palace:food:buy", { venue = S.open, item = tostring(m.item or ""):sub(1, 40),
            pay = m.pay ~= nil and tostring(m.pay):sub(1, 16) or nil })
    end)
    on("food:staff", function(m)
        if not S.open then return end
        S.asks = S.asks + 1
        log("staff: asks %s %s at %s", tostring(m.op), tostring(m.item or ""), tostring(S.open))
        TriggerServerEvent("crystal_palace:food:staff", { venue = S.open, op = tostring(m.op or ""):sub(1, 16),
            item = m.item and tostring(m.item):sub(1, 40) or nil, n = tonumber(m.n), price = tonumber(m.price) })
    end)
    on("food:close", function() close("closed on the page") end)
    on("food:log", function(m) log("page: %s", tostring(m.text):sub(1, 200)) end)
    log("the menu page made (web/food.html: full screen, empty while closed)")
    return p
end

RegisterNetEvent("crystal_palace:food:menu", function(menu)
    if type(menu) ~= "table" or not venueById(menu.venue) then return end
    S.menus = S.menus + 1
    if not makePage() then return end
    local was = S.open
    S.open = menu.venue
    send("food:menu", menu)
    if was ~= menu.venue then
        focus(true, "the " .. tostring(menu.name) .. " menu")
        local acc = {}
        for _, a in ipairs(type(menu.accounts) == "table" and menu.accounts or {}) do
            acc[#acc + 1] = ("%s %s"):format(tostring(a.id), tostring(a.balance))
        end
        log("the %s menu: %d dishes, %s%s%s, paying with %s%s", tostring(menu.name), #(menu.items or {}), menu.open and "open" or "CLOSED",
            menu.staff and ", the staff side" or "", #acc > 0 and (", " .. table.concat(acc, ", ")) or
            (menu.balance and (", balance " .. tostring(menu.balance)) or ""), tostring(menu.pay),
            menu.payments == "refused" and " -- PAYMENTS REFUSED by the server's framework" or "")
    end
end)

RegisterNetEvent("crystal_palace:food:result", function(msg)
    if type(msg) ~= "table" then return end
    log("the server: %s (%s)", tostring(msg.text), msg.ok and "done" or "refused")
    send("food:result", { ok = msg.ok == true, text = tostring(msg.text or "") })
end)

-- ------------------------------------------------------------------ the card and E
local function setPrompt(v)
    if not AN or type(AN.create) ~= "function" then return end
    if not v then
        if S.prompt then
            if type(AN.remove) == "function" then pcall(AN.remove, S.prompt) else pcall(AN.update, S.prompt, { visible = false }) end
            S.prompt, S.promptKey = nil, nil
        end
        return
    end
    if S.promptKey == v.id then return end
    if S.prompt then setPrompt(nil) end
    local ok, h, why = pcall(AN.create, { render = "card", position = { x = v.x, y = v.y, z = v.z + 1.55 }, maxDistance = REACH + 4.0,
        tag = "food-venue", presentation = { label = v.name, sublabel = "Menu", key = "E", color = "#FFF4E6",
        accent = "#FFB347", background = "#1A0F06F0" } })
    if ok and h then S.prompt, S.promptKey = h, v.id else failed("the prompt", ok and why or h) end
end

local function onKey()
    local now = nowMs()
    if now - S.lastAsk < 700 or S.open or not S.promptKey then return end
    S.lastAsk = now
    S.asks = S.asks + 1
    log("E: the %s menu", S.promptKey)
    TriggerServerEvent("crystal_palace:food:open", { venue = S.promptKey })
end
S.onKey = onKey

local keyState = "no RegisterKeyMapping in this game"
if type(RegisterKeyMapping) == "function" then
    local ok, res, why = pcall(RegisterKeyMapping, "cp_food", "Food Hall: a venue's menu", "E", onKey)
    keyState = (ok and res ~= false) and "E" or ("refused: " .. tostring(ok and why or res))
elseif type(RegisterCommand) == "function" then
    RegisterCommand("cp_food_menu", function() onKey() end, false)
    keyState = "/cp_food_menu (no key mapping)"
end

if type(RegisterCommand) == "function" then
    RegisterCommand("cp_food_client", function()
        log("%s: %d venues; card at %s; menu open: %s; %d menus, %d asks; page %s; key %s", VERSION, #VENUES,
            tostring(S.promptKey or "-"), tostring(S.open or "-"), S.menus, S.asks,
            S.page and (S.ready and "ready" or "made") or tostring(S.why or "not made yet"), keyState)
    end, false)
end

CreateThread(function()
    if #VENUES == 0 then
        log("%s: no Food Hall venues in this layout: off", VERSION)
        return
    end
    log("%s: %d venues; a card at each order point within %.1f m, E opens its menu (key %s)", VERSION, #VENUES, REACH, keyState)
    while true do
        Wait(SCAN_MS)
        local seated = CrystalPalace.seatsClient and CrystalPalace.seatsClient.seated
        local p = not seated and here() or nil
        local v, d = nil, nil
        if p then v, d = nearest(p) end
        if S.open then
            local ov = venueById(S.open)
            if not p or (ov and math.sqrt((ov.x - p.x) ^ 2 + (ov.y - p.y) ^ 2) > REACH + 2.5) then close("walked away") end
        end
        if v and not S.open and (not CrystalPalace.promptWins or CrystalPalace.promptWins("food", d)) then
            setPrompt(v)
        else
            if not v and CrystalPalace.promptWins then CrystalPalace.promptWins("food", nil) end
            if S.prompt then setPrompt(nil) end
        end
    end
end)
