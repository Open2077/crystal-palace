-- Crystal Palace (server): r37.3 -- flights to the palace, booked at Orbital Air's desk in NCX Spaceport.
--
-- The owner (2026-12-02): "make an actual book a flight to crystal palace menu at this location on the map so players can
-- go there pay an amount scan there hand and get a cutscene of the shuttle flying in the sky to space then they arrive at
-- crystal palace seated in the shuttle where they can stand up and walk to the doorlock airlocks" -- the desk where the
-- owner stood (config.flights.desk).
--
-- E at the desk (client/flights.lua) opens the booking menu (web/flights.html): the classes and their prices, the
-- player's balance. Booking one:
--   1. pays it (server/money.lua: the RP framework's account; refused with the reason when it cannot),
--   2. the hand scan: the player holds a hand up to the desk's scanner (config.flights.gesture) while the menu scans it
--      (scanMs), IDENTITY CONFIRMED,
--   3. the launch: the player's game shows the launch from the pad (config.flights.pad) -- the camera on the pad, the
--      thrust, the craft climbing into the sky, a fade -- and says when it is over (at the latest launchMaxMs),
--   4. the arrival: the server takes them aboard a shuttle cabin docked at the Sky Port and sits them in a seat
--      (server/shuttle.lua's booked arrival) -- their game shows the ship at its dock from outside, then them in their
--      seat. E stands them up; they walk out through the cabin's airlock onto the Sky Deck.
-- A flight that cannot board after it was paid for is refunded (refundOnFail). One booking at a time per player,
-- cooldownMs between flights. Logged: every menu, booking, payment, scan, launch, arrival, refund and refusal with the
-- booking's number; /cp_flights prints the bookings and the last flights.
--
-- r39 (0.39.0, 2026-12-03) -- the owner: "make sure there are options to pay in eddies or bank". The booking menu shows
-- each account the player may pay from (config.money.accounts: Eddies, Bank) with its balance; the ticket is paid from
-- the one picked (remembered for the player until they leave) and a refund goes back to it. A class without a price in
-- the config costs config.flights.defaultPrice.
local cfg = CrystalPalace.config
local fcfg = cfg.flights or {}
local log, notify, fmtPos = CrystalPalace.log, CrystalPalace.notify, CrystalPalace.fmtPos
local MONEY = CrystalPalace.money
local VERSION = "0.40.0"

local DESK = fcfg.desk
local enabled = fcfg.enabled ~= false and type(DESK) == "table" and type(DESK.x) == "number"
local REACH = tonumber(fcfg.reach) or 2.6
local SCAN_MS = math.max(500, math.floor(tonumber(fcfg.scanMs) or 3000))
local LAUNCH_MAX = math.max(5000, math.floor(tonumber(fcfg.launchMaxMs) or 30000))
local COOLDOWN = math.max(0, math.floor(tonumber(fcfg.cooldownMs) or 30000))
-- r40: the rocket the launch shows and where it is watched from (config.flights.rocket, .launchView), as the games get them
local function xyz(t) return type(t) == "table" and type(t.x) == "number" and type(t.y) == "number" and type(t.z) == "number" end
local ROCKET = (xyz(fcfg.rocket) and type(fcfg.rocket.model) == "string" and fcfg.rocket.model ~= "") and {
    model = fcfg.rocket.model, appearance = type(fcfg.rocket.appearance) == "string" and fcfg.rocket.appearance or nil,
    x = fcfg.rocket.x, y = fcfg.rocket.y, z = fcfg.rocket.z, yaw = tonumber(fcfg.rocket.yaw) or 0.0 } or nil
local VIEW = xyz(fcfg.launchView) and { x = fcfg.launchView.x, y = fcfg.launchView.y, z = fcfg.launchView.z,
    fov = math.max(10, math.min(90, tonumber(fcfg.launchView.fov) or 45)) } or nil
local DEFAULT_PRICE = math.max(0, math.floor(tonumber(fcfg.defaultPrice) or 250))   -- r39: a class without a price
local CLASSES = {}
for _, c in ipairs(fcfg.classes or {}) do
    if type(c) == "table" and type(c.id) == "string" then
        CLASSES[#CLASSES + 1] = { id = c.id, label = tostring(c.label or c.id), price = math.max(0, math.floor(tonumber(c.price) or DEFAULT_PRICE)),
                                  perks = tostring(c.perks or "") }
    end
end
if #CLASSES == 0 then enabled = false end

local bookings = {}          -- player -> booking { n, class, price, stage, paid, started, ... }
local lastFlight = {}        -- player -> GetGameTimer() at their last flight's end
local lastPay = {}           -- r39: player -> the account they last paid from (the menu's choice, until they leave)
local finished = {}          -- the last 20 bookings
local nextN = 1
local stats = { menus = 0, booked = 0, arrived = 0, refused = 0, refunded = 0, failed = 0 }

local function classOf(id)
    for _, c in ipairs(CLASSES) do if c.id == id then return c end end
    return nil
end

local function posOf(pid)
    local ok, p = pcall(Open77.players.position, pid)
    if ok and type(p) == "table" and type(p.x) == "number" then return p end
    return nil
end

local function atDesk(pid)
    local p = posOf(pid)
    if not p then return false, nil end
    local d = math.sqrt((p.x - DESK.x) ^ 2 + (p.y - DESK.y) ^ 2)
    return d <= REACH and math.abs((p.z or DESK.z) - DESK.z) <= 3.0, d
end

local function record(b, outcome)
    finished[#finished + 1] = { n = b.n, player = b.player, class = b.class.id, outcome = outcome,
                                seconds = (GetGameTimer() - b.started) / 1000 }
    if #finished > 20 then table.remove(finished, 1) end
end

local function result(pid, ok, text, extra)
    local msg = { ok = ok, text = text }
    for k, v in pairs(extra or {}) do msg[k] = v end
    TriggerClientEvent("crystal_palace:flights:result", pid, msg)
    if text then notify(pid, ok and "success" or "error", text, 5000) end
end

local function finish(b, outcome, refund)
    if bookings[b.player] ~= b then return end
    bookings[b.player] = nil
    lastFlight[b.player] = GetGameTimer()
    if refund and b.paid and fcfg.refundOnFail ~= false then
        CreateThread(function()
            if MONEY.refund(b.player, b.price, ("flight #%d to the Crystal Palace: %s"):format(b.n, outcome), b.account, b.citizen) then
                stats.refunded = stats.refunded + 1
                notify(b.player, "info", ("Orbital Air: your %d was refunded."):format(b.price), 5000)
            end
        end)
    end
    record(b, outcome)
    log("flights #%d: player %d: %s after %.1f s", b.n, b.player, outcome, (GetGameTimer() - b.started) / 1000)
end

-- ------------------------------------------------------------------ the menu
local function menu(pid)
    stats.menus = stats.menus + 1
    local accounts = MONEY and MONEY.balances(pid) or {}
    local pay = MONEY and MONEY.account(lastPay[pid]) or nil
    local bal, parts = nil, {}
    for _, a in ipairs(accounts) do
        if a.id == pay then bal = a.balance end
        parts[#parts + 1] = ("%s %s"):format(a.id, tostring(a.balance))
    end
    local since = lastFlight[pid] and (GetGameTimer() - lastFlight[pid]) or math.huge
    local wait = since < COOLDOWN and math.ceil((COOLDOWN - since) / 1000) or 0
    log("flights: player %d opens the booking menu at the desk (%s; pays with %s%s)", pid, table.concat(parts, ", "),
        tostring(pay), wait > 0 and (", the next shuttle in " .. wait .. " s") or "")
    TriggerClientEvent("crystal_palace:flights:menu", pid, { desk = DESK.name, classes = CLASSES, balance = bal,
        accounts = accounts, pay = pay, payments = MONEY and MONEY.admission and MONEY.admission() or nil,
        currency = (cfg.food or {}).currency or "eddies", wait = wait, booking = bookings[pid] and bookings[pid].stage or nil })
end

-- ------------------------------------------------------------------ a booking, step by step
local function board(b)
    if bookings[b.player] ~= b or b.stage ~= "launch" then return end
    b.stage = "boarding"
    log("flights #%d: player %d's launch is over (%s): boarding a shuttle at the Sky Port", b.n, b.player, b.launchedBy or "?")
    if type(CrystalPalace.shuttleArrive) ~= "function" then
        stats.failed = stats.failed + 1
        result(b.player, false, "Orbital Air: no shuttle on this server.")
        finish(b, "no shuttle (server/shuttle.lua)", true)
        return
    end
    local ok, why = CrystalPalace.shuttleArrive(b.player, { from = ("flight #%d, %s"):format(b.n, b.class.label) },
        function(placed, reason, aboard)
            if bookings[b.player] ~= b then return end
            if not placed then
                stats.failed = stats.failed + 1
                result(b.player, false, "Orbital Air: the shuttle could not take you aboard (" .. tostring(reason) .. ").")
                TriggerClientEvent("crystal_palace:flights:arrived", b.player, { n = b.n, ok = false })
                finish(b, "the arrival failed: " .. tostring(reason), true)
                return
            end
            stats.arrived = stats.arrived + 1
            b.stage = "aboard"
            local dock = aboard and aboard.dock or 1
            local cabin = aboard and aboard.cabin or nil
            log("flights #%d: player %d is aboard dock %d's shuttle%s", b.n, b.player, dock,
                aboard and aboard.seat and (", seat " .. aboard.seat) or "")
            TriggerClientEvent("crystal_palace:flights:arrived", b.player, { n = b.n, ok = true, dock = dock, seat = aboard and aboard.seat,
                cabin = cabin and { x = cabin.x, y = cabin.y, z = cabin.z, heading = cabin.heading } or nil,
                axis = CrystalPalace.layout and CrystalPalace.layout.axis or nil })
            notify(b.player, "success", b.class.id == "first" and "Welcome aboard, first class. You have arrived at the Crystal Palace."
                or "You have arrived at the Crystal Palace. E to stand up; the airlock is at the front of the cabin.", 8000)
            finish(b, "arrived (dock " .. dock .. ")", false)
        end)
    if not ok then
        stats.failed = stats.failed + 1
        result(b.player, false, "Orbital Air: boarding refused (" .. tostring(why) .. ").")
        TriggerClientEvent("crystal_palace:flights:arrived", b.player, { n = b.n, ok = false })
        finish(b, "boarding refused: " .. tostring(why), true)
    end
end

local function launch(b)
    if bookings[b.player] ~= b then return end
    b.stage = "launch"
    b.launchAt = GetGameTimer()
    log("flights #%d: player %d's hand scanned: the launch (their game's camera on the pad, %d s at most)", b.n, b.player,
        LAUNCH_MAX / 1000)
    TriggerClientEvent("crystal_palace:flights:launch", b.player, { n = b.n, pad = fcfg.pad, class = b.class.label,
        maxMs = LAUNCH_MAX, rocket = ROCKET, view = VIEW })              -- r40: the rocket and where it is watched from
    SetTimeout(LAUNCH_MAX, function()
        if bookings[b.player] == b and b.stage == "launch" then
            b.launchedBy = "the server's time limit"
            board(b)
        end
    end)
end

local function book(pid, msg)
    local c = classOf(tostring(msg.class or ""))
    if not c then return end
    local account = MONEY.account(msg.pay ~= nil and tostring(msg.pay) or lastPay[pid])
    lastPay[pid] = account
    local function refuse(text, why)
        stats.refused = stats.refused + 1
        log("flights: player %d's %s booking (%s) refused: %s", pid, c.label, account, why or text)
        result(pid, false, text)
    end
    if bookings[pid] then return refuse("You already have a booking in progress.", "a booking in progress") end
    local ok, d = atDesk(pid)
    if not ok then return refuse("Step up to the Orbital Air desk.", ("%s m from the desk"):format(d and ("%.1f"):format(d) or "?")) end
    local since = lastFlight[pid] and (GetGameTimer() - lastFlight[pid]) or math.huge
    if since < COOLDOWN then
        return refuse(("The next shuttle boards in %d s."):format(math.ceil((COOLDOWN - since) / 1000)), "cooldown")
    end
    if CrystalPalace.travelling and CrystalPalace.travelling(pid) then return refuse("You are on the move.", "travelling") end
    local b = { n = nextN, player = pid, class = c, price = c.price, account = account, stage = "paying", started = GetGameTimer() }
    nextN = nextN + 1
    bookings[pid] = b
    stats.booked = stats.booked + 1
    log("flights #%d: player %d books %s (%d, paid with %s) at the desk", b.n, pid, c.label, c.price, account)
    CreateThread(function()
        local citizen = MONEY.citizenOf and MONEY.citizenOf(pid) or nil   -- r39: so a refund reaches them even after they leave
        local paid, why = MONEY.charge(pid, c.price, ("flight #%d to the Crystal Palace (%s)"):format(b.n, c.label), account)
        if bookings[pid] ~= b then
            -- r39: the booking ended (they left) while it was being paid: whatever was taken goes back
            if paid and c.price > 0 then
                log("flights #%d: player %d's booking ended while it was paid: refunding %d %s", b.n, pid, c.price, account)
                if MONEY.refund(pid, c.price, ("flight #%d to the Crystal Palace: ended while paying"):format(b.n), account, citizen) then
                    stats.refunded = stats.refunded + 1
                end
            end
            return
        end
        if not paid then
            bookings[pid] = nil
            record(b, "payment refused: " .. tostring(why))
            return refuse(("Payment declined: %s."):format(why or "the payment did not go through"), "payment: " .. tostring(why))
        end
        b.paid = true
        b.citizen = citizen
        b.stage = "scanning"
        log("flights #%d: player %d paid %d %s: the hand scan (%.1f s)", b.n, pid, c.price, account, SCAN_MS / 1000)
        result(pid, true, nil, { stage = "scan", n = b.n, ms = SCAN_MS, class = c.label })
        local G = fcfg.gesture
        if G and type(Open77.animations) == "table" and type(Open77.animations.play) == "function" then
            local okG, st, err = pcall(Open77.animations.play, pid, G, { durationMs = SCAN_MS })
            if not okG or not st then log("flights #%d: the %s gesture not played: %s", b.n, G, tostring(okG and err or st)) end
        end
        SetTimeout(SCAN_MS, function() launch(b) end)
    end)
end

-- each game asks where the desk is when it starts (its card)
RegisterNetEvent("crystal_palace:flights:hello", function()
    local pid = tonumber(source)
    if not pid or not enabled then return end
    TriggerClientEvent("crystal_palace:flights:desk", pid, { name = DESK.name, x = DESK.x, y = DESK.y, z = DESK.z,
                                                            heading = DESK.heading })
end)

RegisterNetEvent("crystal_palace:flights:open", function()
    local pid = tonumber(source)
    if not pid or not enabled then return end
    local ok, d = atDesk(pid)
    if not ok then
        log("flights: player %d asked for the booking menu %s m from the desk: refused", pid, d and ("%.1f"):format(d) or "?")
        return
    end
    CreateThread(function() menu(pid) end)
end)

RegisterNetEvent("crystal_palace:flights:book", function(msg)
    local pid = tonumber(source)
    if not pid or not enabled then return end
    book(pid, type(msg) == "table" and msg or {})
end)

RegisterNetEvent("crystal_palace:flights:launched", function(msg)
    local pid = tonumber(source)
    local b = pid and bookings[pid]
    if not b or b.stage ~= "launch" then return end
    if type(msg) == "table" and tonumber(msg.n) and tonumber(msg.n) ~= b.n then return end
    b.launchedBy = ("the game (%.1f s%s)"):format((GetGameTimer() - (b.launchAt or b.started)) / 1000,
        type(msg) == "table" and msg.why and (", " .. tostring(msg.why):sub(1, 60)) or "")
    board(b)
end)

AddEventHandler("playerDropped", function()
    local pid = tonumber(source)
    if not pid then return end
    local b = bookings[pid]
    if b then finish(b, "the player left (" .. b.stage .. ")", b.stage ~= "aboard") end
    lastFlight[pid], lastPay[pid] = nil, nil
end)

local function status()
    local lines = {}
    for pid, b in pairs(bookings) do
        lines[#lines + 1] = ("#%d player %d %s: %s, %.0f s in"):format(b.n, pid, b.class.label, b.stage, (GetGameTimer() - b.started) / 1000)
    end
    for _, r in ipairs(finished) do
        lines[#lines + 1] = ("#%d player %d %s: %s after %.0f s"):format(r.n, r.player, r.class, r.outcome, r.seconds)
    end
    return ("flights %s: %s; the desk at %s; %d menus, %d booked, %d arrived, %d refused, %d failed, %d refunded%s"):format(VERSION,
        enabled and "on" or "off", DESK and fmtPos(DESK) or "-", stats.menus, stats.booked, stats.arrived, stats.refused,
        stats.failed, stats.refunded, #lines > 0 and ("; " .. table.concat(lines, "; ")) or "")
end
CrystalPalace.flightsStatus = status
CrystalPalace.flightBooking = function(pid) return bookings[tonumber(pid) or -1] end

RegisterCommand(fcfg.command or "cp_flights", function(src)
    local line = status()
    log("%s", line)
    if src and src > 0 then notify(src, "info", line, 10000) end
end, true)

if enabled then
    local cl = {}
    for _, c in ipairs(CLASSES) do cl[#cl + 1] = ("%s %d"):format(c.label, c.price) end
    log("flights %s: the Orbital Air desk at %s (E within %.1f m): %s; paid from %s; the hand scan %.1f s, the launch %d s at most",
        VERSION, fmtPos(DESK), REACH, table.concat(cl, ", "), MONEY and MONEY.describe() or "?", SCAN_MS / 1000, LAUNCH_MAX / 1000)
    log("flights %s: the launch shows %s%s", VERSION, ROCKET and ("Orbital Air's rocket on the mount at " .. fmtPos(ROCKET)) or
        "no rocket (config.flights.rocket): the fire and the smoke only", VIEW and (", watched from " .. fmtPos(VIEW)) or "")
else
    log("flights %s: off (%s)", VERSION, fcfg.enabled == false and "config.flights.enabled = false" or "no desk or classes in the config")
end
