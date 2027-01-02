-- Crystal Palace (client): r37.3 -- flights to the palace in the game (server/flights.lua books, web/flights.html shows).
--
-- At Orbital Air's desk in NCX Spaceport (the server sends where: crystal_palace:flights:desk) a card shows; E asks the
-- server for the booking menu and this game opens it (web/flights.html, the mouse given to it): the classes, their prices,
-- the balance. Book: the server takes the payment and starts the hand scan (the page's scanner, the player's hand held
-- up); then the flight itself: the rocket ride, seen from inside (r42: client/rocket.lua, which the server starts). A game that
-- cannot fly it is taken aboard a shuttle docked at the palace straight away and sat down there (E stands up). Logged as
-- "[crystal_palace] flights: ..." in the game's Open77 log: every step, every refusal; /cp_flights_client prints the state.
local VERSION = "0.45.0"
local SCAN_MS = 300
local REACH = 2.6
-- r45: the page is there only while it is used (every full-screen page keeps pictures as big as the screen in the graphics
-- card's memory): it goes this long after the menu closed, and one that has not said it is ready in time is given up
local LINGER_MS = 20000
local READY_MS = 10000
local AN = type(Open77) == "table" and Open77.anchors or nil
local S = { desk = nil, prompt = nil, page = nil, ready = false, queue = {}, why = nil, open = false, asks = 0, lastAsk = -10000,
            stage = nil, n = nil, launches = 0 }
CrystalPalace.flightsClient = S

local function log(fmt, ...)
    local ok, line = pcall(string.format, fmt, ...)
    print("[crystal_palace] flights: " .. (ok and line or tostring(fmt)))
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
    log("the booking menu %s the keyboard and mouse (%s)%s", on and "takes" or "gives back", why,
        (ok and res ~= false) and "" or (" -- refused: " .. tostring(ok and reason or res)))
end

local function dropPage(why)
    local p = S.page
    if not p then return end
    S.page, S.ready, S.queue = nil, false, {}
    if type(p.destroy) == "function" then pcall(p.destroy, p) end
    log("the %s page is gone (%s)", "booking", why)
end

local function close(why)
    if not S.open then return end
    S.open = false
    send("flights:hide", {})
    focus(false, why)
    log("the booking menu closed (%s)", why)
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
        log("NO WebUI in this game: the booking menu cannot be shown")
        return nil
    end
    local ok, p, why = pcall(make, { entry = "web/flights.html", layer = "menu", width = 1920, height = 1080, fps = 30,
                                     transparent = true, visible = true, zIndex = 6 })
    if not ok or not p then
        why = tostring(ok and why or p)
        if why ~= "resource_preparing" then S.why = why end
        log("the booking page could not be made: %s", why)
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
        log("the booking page is ready (%d message(s) waited)", #S.queue)
        local q = S.queue
        S.queue = {}
        for _, m in ipairs(q) do send(m[1], m[2]) end
    end
    on("ui:ready", ready)
    on("flights:hello", ready)
    on("flights:book", function(m)
        S.asks = S.asks + 1
        log("books %s, paying with %s", tostring(m.class), tostring(m.pay))
        TriggerServerEvent("crystal_palace:flights:book", { class = tostring(m.class or ""):sub(1, 24),
            pay = m.pay ~= nil and tostring(m.pay):sub(1, 16) or nil })
    end)
    on("flights:close", function() close("closed on the page") end)
    on("flights:log", function(m) log("page: %s", tostring(m.text):sub(1, 200)) end)
    log("the booking page made (web/flights.html)")
    return p
end

RegisterNetEvent("crystal_palace:flights:desk", function(msg)
    if type(msg) ~= "table" or type(msg.x) ~= "number" then return end
    S.desk = msg
    log("the desk: %s at %.1f %.1f %.1f", tostring(msg.name), msg.x, msg.y, msg.z)
end)

RegisterNetEvent("crystal_palace:flights:menu", function(menu)
    if type(menu) ~= "table" then return end
    if not makePage() then return end
    S.open = true
    send("flights:menu", menu)
    focus(true, "the booking menu")
    local acc = {}
    for _, a in ipairs(type(menu.accounts) == "table" and menu.accounts or {}) do
        acc[#acc + 1] = ("%s %s"):format(tostring(a.id), tostring(a.balance))
    end
    log("the booking menu: %d classes, %s, paying with %s%s%s", #(menu.classes or {}), #acc > 0 and table.concat(acc, ", ")
        or ("balance " .. tostring(menu.balance)), tostring(menu.pay), menu.payments == "refused" and " -- PAYMENTS REFUSED by the server's framework" or "",
        (tonumber(menu.wait) or 0) > 0 and (", the next shuttle in " .. tostring(menu.wait) .. " s") or "")
end)

RegisterNetEvent("crystal_palace:flights:result", function(msg)
    if type(msg) ~= "table" then return end
    log("the server: %s%s", msg.ok and "ok" or "refused", msg.text and (": " .. tostring(msg.text)) or (msg.stage and (" -- " .. msg.stage) or ""))
    if msg.stage == "scan" then
        S.stage, S.n = "scan", msg.n
        if not S.open and makePage() then S.open = true focus(true, "the hand scan") end
        send("flights:scan", { ms = tonumber(msg.ms) or 3000, class = msg.class, n = msg.n })
    else
        send("flights:result", { ok = msg.ok == true, text = tostring(msg.text or "") })
    end
end)

-- r42: the hand is scanned: the flight begins (client/rocket.lua shows it): the menu goes
RegisterNetEvent("crystal_palace:flights:launch", function(msg)
    if type(msg) ~= "table" then return end
    S.launches = S.launches + 1
    S.stage, S.n = nil, msg.n
    close("the flight")
    log("#%s: %s: to the rocket", tostring(msg.n), tostring(msg.class))
end)

-- the way without the ride: taken aboard a docked shuttle by the server (or not)
RegisterNetEvent("crystal_palace:flights:arrived", function(msg)
    if type(msg) ~= "table" then return end
    S.stage = nil
    log("#%s: %s", tostring(msg.n), msg.ok and ("aboard the shuttle at dock %s, seat %s"):format(tostring(msg.dock), tostring(msg.seat)) or "the arrival failed")
end)

-- ------------------------------------------------------------------ the card and E
local function setPrompt(on)
    if not AN or type(AN.create) ~= "function" or not S.desk then return end
    if not on then
        if S.prompt then
            if type(AN.remove) == "function" then pcall(AN.remove, S.prompt) else pcall(AN.update, S.prompt, { visible = false }) end
            S.prompt = nil
        end
        return
    end
    if S.prompt then return end
    local d = S.desk
    local ok, h, why = pcall(AN.create, { render = "card", position = { x = d.x, y = d.y, z = d.z + 1.5 }, maxDistance = REACH + 5.0,
        tag = "orbital-air", presentation = { label = "Orbital Air", sublabel = "Fly to the Crystal Palace", key = "E",
        color = "#EAF6FF", accent = "#7FD8FF", background = "#06101CF0" } })
    if ok and h then S.prompt = h else failed("the prompt", ok and why or h) end
end

local function onKey()
    local now = nowMs()
    if now - S.lastAsk < 800 or S.open or S.stage or not S.prompt then return end
    S.lastAsk = now
    S.asks = S.asks + 1
    log("E: the booking menu")
    TriggerServerEvent("crystal_palace:flights:open", {})
end
S.onKey = onKey

local keyState = "no RegisterKeyMapping in this game"
if type(RegisterKeyMapping) == "function" then
    local ok, res, why = pcall(RegisterKeyMapping, "cp_flights", "Orbital Air: book a flight to the Crystal Palace", "E", onKey)
    keyState = (ok and res ~= false) and "E" or ("refused: " .. tostring(ok and why or res))
elseif type(RegisterCommand) == "function" then
    RegisterCommand("cp_flights_book", function() onKey() end, false)
    keyState = "/cp_flights_book (no key mapping)"
end

if type(RegisterCommand) == "function" then
    RegisterCommand("cp_flights_client", function()
        log("%s: desk %s; card %s; menu %s; stage %s (#%s); %d asks, %d flight(s) begun; key %s",
            VERSION, S.desk and "known" or "not yet", S.prompt and "shown" or "-", S.open and "open" or "closed",
            tostring(S.stage or "-"), tostring(S.n or "-"), S.asks, S.launches, keyState)
    end, false)
end

CreateThread(function()
    log("%s: the Orbital Air desk's card within %.1f m, E opens the booking menu (key %s)", VERSION, REACH, keyState)
    TriggerServerEvent("crystal_palace:flights:hello", {})
    local asked = nowMs()
    while true do
        if not S.desk and nowMs() - asked >= 15000 then          -- the server not up yet at the first ask: again
            asked = nowMs()
            TriggerServerEvent("crystal_palace:flights:hello", {})
        end
        Wait(SCAN_MS)
        local p = S.desk and here() or nil
        local near = false
        if p then
            local d = math.sqrt((p.x - S.desk.x) ^ 2 + (p.y - S.desk.y) ^ 2)
            near = d <= REACH and math.abs((p.z or S.desk.z) - S.desk.z) <= 3.0
            if S.open and S.stage == nil and d > REACH + 3.0 then close("walked away") end
        end
        setPrompt(near and not S.open and not S.stage)
    end
end)
