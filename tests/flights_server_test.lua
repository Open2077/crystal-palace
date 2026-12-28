-- crystal_palace server: r37.3 -- flights to the palace booked at Orbital Air's desk (server/flights.lua); r42: flown as the
-- rocket ride (server/rocket.lua); for a game that cannot fly it the booked arrival seated aboard a docked shuttle
-- (server/shuttle.lua), E standing up (server/seats.lua). Run by run_tests.py after harness.lua, shared/station.lua and
-- shared/config.lua, with server/main.lua, server/money.lua, shared/rocket.lua, server/rocket.lua, server/shuttle.lua,
-- server/seats.lua and server/flights.lua. The RP framework is a stand-in (Open77.exports.call, a promise awaited); teleports settle after
-- settleMs; playAt / stopAt and animations.play are recorded. r39: the stand-in answers as opx_infinity does (one table,
-- EDDIES and BANK, export.callerDenied, a refund by citizen id once the player is gone); paying with Eddies or Bank.
local cfg = CrystalPalace.config
CrystalPalace.config.spawn.onJoin = false
local P, notes, staffOf = {}, {}, {}
local ACC, INV = {}, {}
local WRITERS = { crystal_palace = true }
local calls, plays, stops, gestures = {}, {}, {}, {}
local settleMs = 1500
local nextPlay = 900
local failArrival = false

local function promiseNew()
    local p = { done = false }
    function p:await()
        while not self.done do Wait(50) end
        if self.err then return nil, self.err end
        return self.value
    end
    return p
end
local function resolved(a, b) return { await = function() return a, b end } end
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
    time = { unix = function() return 1795900000 + H.now / 1000 end },
    ready = { isReady = function(id) return P[id] ~= nil end },
    players = {
        position = function(id) local p = P[id] return p and { x = p.pos.x, y = p.pos.y, z = p.pos.z, bucket = p.bucket } or nil end,
        positions = function() local o = {} for id, p in pairs(P) do o[id] = { x = p.pos.x, y = p.pos.y, z = p.pos.z } end return o end,
        get = function(id) return P[id] and { id = id } or nil end,
        teleport = function(id, dest, opts)
            if not P[id] then return nil, "invalid_player" end
            if failArrival and opts and opts.bucket == cfg.bucket then return nil, "transition_refused" end
            local pr = promiseNew()
            if opts and opts.bucket then P[id].bucket = opts.bucket end
            SetTimeout(settleMs, function()
                if not P[id] then pr.err = "player_gone" pr.done = true return end
                P[id].pos = { x = dest.x, y = dest.y, z = dest.z }
                pr.value = { x = dest.x, y = dest.y, z = dest.z, state = "settled" }
                pr.done = true
            end)
            return pr
        end,
        setFallDamage = function() return true end,
        fallDamage = function() return true end,
        setVisible = function(id, v) P[id].visible = v return true end, setFrozen = function(id, v) P[id].frozen = v return true end,
        setGhosted = function(id, v) P[id].ghost = v return true end,
    },
    animations = {
        playAt = function(id, profile, anchor, yaw, opts)
            nextPlay = nextPlay + 1
            plays[#plays + 1] = { id = id, profile = profile, anchor = anchor, yaw = yaw, opts = opts, playback = nextPlay }
            return { playbackId = nextPlay }
        end,
        stopAt = function(h) stops[#stops + 1] = h return true end,
        play = function(id, profile, opts) gestures[#gestures + 1] = { id, profile, opts } return { playbackId = 1 } end,
    },
    routingBuckets = { getPlayer = function(id) return P[id] and P[id].bucket or nil end,
                       setPlayer = function(id, b) if P[id] then P[id].bucket = b end return true end },
    notifications = { send = function(id, n) notes[id] = notes[id] or {} table.insert(notes[id], n.message) return 1 end },
    acl = { isAllowed = function(id, perm) return staffOf[id] ~= nil and staffOf[id][perm] == true end },
    environment = { setTime = function() return nil, "environment_unavailable" end },
    exports = {
        call = function(res, name, ...)
            calls[#calls + 1] = { res, name, ... }
            local fn = res == "opx_infinity" and OPX[name] or nil
            if not fn then return nil, "no_such_export" end
            return resolved(fn(...))
        end,
    },
}
function GetResourceState(name) if name == "opx_infinity" then return "running" end return "missing" end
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
TriggerEvent("onResourceStart", "crystal_palace")
H.run(H.now + 100)
local D = cfg.flights.desk
check("r37.3 flights: the start line (the desk, the classes, the money's source)",
    H.find("flights 0%.42%.0: the Orbital Air desk at %-3564%.8 384%.0 32%.9 %(E within 2%.6 m%): Economy 250, Business 750, First Class 2000; paid from opx_infinity's accounts: Eddies %(EDDIES%) or Bank %(BANK%)") ~= nil)

-- 1. every game asks where the desk is
P[1] = { pos = { x = D.x + 20, y = D.y, z = D.z }, bucket = 0 }
H.deliver("crystal_palace:flights:hello", 1, {})
H.run(H.now + 100)
local dk = last("crystal_palace:flights:desk", 1)
check("r37.3 flights: a game asks where the desk is and is told (its card)", dk and dk.x == D.x and dk.y == D.y and dk.z == D.z and
    dk.name == D.name, dk)

-- 2. the menu only at the desk
H.deliver("crystal_palace:flights:open", 1, {})
H.run(H.now + 100)
check("r37.3 flights: no booking menu 20 m from the desk (logged)", last("crystal_palace:flights:menu", 1) == nil and
    H.find("flights: player 1 asked for the booking menu 20%.0 m from the desk: refused") ~= nil)
P[1].pos = { x = D.x - 0.8, y = D.y, z = D.z }
ACC[1] = { EDDIES = 300, BANK = 0 }
H.deliver("crystal_palace:flights:open", 1, {})
H.run(H.now + 100)
local mn = last("crystal_palace:flights:menu", 1)
check("r39 flights: at the desk the booking menu: the three classes and prices, no wait; both accounts with their balances, "
    .. "paying with Eddies to start",
    mn and #mn.classes == 3 and mn.classes[1].id == "economy" and mn.classes[1].price == 250 and mn.balance == 300 and mn.wait == 0
    and type(mn.accounts) == "table" and #mn.accounts == 2 and mn.accounts[1].id == "EDDIES" and mn.accounts[1].balance == 300 and
    mn.accounts[2].id == "BANK" and mn.accounts[2].balance == 0 and mn.pay == "EDDIES" and mn.payments == "admitted", mn)

-- 3. a class they cannot pay for: refused, nothing taken
H.deliver("crystal_palace:flights:book", 1, { class = "first" })
H.run(H.now + 200)
check("r37.3 flights: First Class with 300 eddies: payment declined (what it costs, what they have), no booking",
    last("crystal_palace:flights:result", 1).ok == false and tostring(last("crystal_palace:flights:result", 1).text):find(
    "not enough eddies (2000 needed, you have 300)", 1, true) ~= nil and ACC[1].EDDIES == 300 and CrystalPalace.flightBooking(1) == nil,
    last("crystal_palace:flights:result", 1))

-- r39: the framework refuses the palace (not in its WRITERS): no booking, nothing taken -- r37.3 read that refusal as paid
WRITERS.crystal_palace = nil
H.run(H.now + 300)
H.deliver("crystal_palace:flights:book", 1, { class = "economy", pay = "EDDIES" })
H.run(H.now + 200)
check("r39 flights: payments not switched on (export.callerDenied): declined, no booking, nothing taken; the log says what to add",
    last("crystal_palace:flights:result", 1).ok == false and tostring(last("crystal_palace:flights:result", 1).text):find(
    "payments are not switched on", 1, true) ~= nil and ACC[1].EDDIES == 300 and CrystalPalace.flightBooking(1) == nil and
    H.find("add `crystal_palace = true` to opx_infinity's EXPORTS%.WRITERS") ~= nil, last("crystal_palace:flights:result", 1))
WRITERS.crystal_palace = true
H.run(H.now + 300)

-- 4. economy: paid, the hand scan, the rocket: flown to the Sky Port
local RK = CrystalPalace.rocket
H.deliver("crystal_palace:flights:book", 1, { class = "economy", pay = "EDDIES" })
H.run(H.now + 200)
local sc = last("crystal_palace:flights:result", 1)
check("r39 flights: Economy: paid (250 from EDDIES), the hand scan begins (the page's scanner, the raised hand)",
    ACC[1].EDDIES == 50 and sc and sc.ok == true and sc.stage == "scan" and sc.ms == 3000 and gestures[#gestures][2] == "raisehand"
    and CrystalPalace.flightBooking(1).stage == "scanning", { ACC[1], sc })
H.run(H.now + 3100)
local la, ri = last("crystal_palace:flights:launch", 1), last("crystal_palace:rocket:ride", 1)
check("r42 flights: after the scan the flight itself: the rocket ride up, the passenger aboard, the booking flying", la and la.n and ri and ri.op == "start" and ri.dir == "up" and ri.seat == "5A"
    and CrystalPalace.flightBooking(1).stage == "flying" and P[1].visible == false and P[1].frozen == true and CrystalPalace.rocketAway(1), ri)
H.deliver("crystal_palace:rocket:view", 1, { id = ri.id, ok = true })
local function fly(id, r, untilT)
    while 1795900000 + H.now / 1000 - r.T0 < untilT do
        H.run(H.now + 200)
        local p = RK.at(r.dir, 1795900000 + H.now / 1000 - r.T0)
        if P[id] then P[id].pos = { x = p.x, y = p.y, z = p.z } end
    end
end
fly(1, ri, RK.T1.up - 1)
check("r42 flights: still a booking while it flies", CrystalPalace.flightBooking(1) ~= nil and P[1].bucket == cfg.bucket)
fly(1, ri, RK.T1.up + 1)
check("r42 flights: docked: the booking is over, the money kept, the passenger still in the rocket until they stand up (E)", CrystalPalace.flightBooking(1) == nil and ACC[1].EDDIES == 50 and CrystalPalace.rocketAway(1)
    and H.find("flights #%d+: player 1 is at the Sky Port, seat 5A") ~= nil and H.find("flights #%d+: player 1: arrived %(dock 1%)") ~= nil)
H.deliver("crystal_palace:rocket:stand", 1, { id = ri.id })
H.run(H.now + settleMs + 2500)
check("r42 flights: E: up in the docked cabin's aisle, seen and free", not CrystalPalace.rocketAway(1) and P[1].visible and not P[1].frozen and math.abs(P[1].pos.z - CrystalPalace.layout.rocket.cabin.z) < 0.1, P[1].pos)
-- 6. the next shuttle not yet: the cooldown
P[1].pos = { x = D.x - 0.8, y = D.y, z = D.z }
P[1].bucket = 0
ACC[1].EDDIES = 5000
H.run(H.now + 1000)
H.deliver("crystal_palace:flights:book", 1, { class = "economy" })
H.run(H.now + 200)
check("r37.3 flights: a second booking within the cooldown is refused (the next shuttle in N s; it counts from the docking)",
    tostring(last("crystal_palace:flights:result", 1).text):find("The next shuttle boards in", 1, true) ~= nil and ACC[1].EDDIES == 5000)

-- 7. a game that cannot fly: aboard a docked shuttle, seated, held; E stands up. An arrival that fails: refunded
P[2] = { pos = { x = D.x + 0.5, y = D.y + 0.5, z = D.z }, bucket = 0 }
ACC[2] = { EDDIES = 0, BANK = 1600 }
H.deliver("crystal_palace:flights:book", 2, { class = "business", pay = "BANK" })
H.run(H.now + 3500)
check("r39 flights: Business paid with the Bank (750 from BANK, no eddies needed)", ACC[2].BANK == 850 and ACC[2].EDDIES == 0 and
    CrystalPalace.flightBooking(2).stage == "flying" and H.find("flights #%d+: player 2 books Business %(750, paid with BANK%) at the desk") ~= nil)
H.deliver("crystal_palace:rocket:view", 2, { id = last("crystal_palace:rocket:ride", 2).id, ok = false, why = "this game has no local props (Open77.props)" })
H.run(H.now + 400)
check("r42 flights: a game that cannot fly the ride: the passenger given back at once and boards a docked shuttle instead (logged, why)", CrystalPalace.flightBooking(2) ~= nil and
    CrystalPalace.flightBooking(2).stage == "boarding" and P[2].visible and not P[2].frozen and H.find("flights #%d+: player 2 boards a shuttle docked at the Sky Port %(the ride is not flown here: this game has no local props") ~= nil)
H.run(H.now + settleMs + 2000)
local ar = last("crystal_palace:flights:arrived", 2)
local pl = plays[#plays]
check("r37.3 flights: aboard: moved into the palace's bucket, into a docked shuttle's cabin, sat down in a seat (the chair "
    .. "posture, held: 600 s), the booking over",
    ar and ar.ok == true and ar.seat ~= nil and P[2].bucket == cfg.bucket and pl and pl.id == 2 and
    pl.profile == (cfg.shuttle.seats.profile or "chair") and pl.opts.durationMs == 600000 and CrystalPalace.flightBooking(2) == nil and ACC[2].BANK == 850,
    { ar, pl and pl.opts, P[2].bucket })
local ss = last("crystal_palace:seats:state", 2)
check("r37.3 flights: the game knows the player is seated (E stands up): seats:state from the shuttle", ss and ss.seated == true and
    ss.kind == "shuttle", ss)
H.run(H.now + 1000)
H.deliver("crystal_palace:seats:sit", 2, { stand = true })
H.run(H.now + 200)
check("r37.3 flights: E stands the passenger up (the seat's posture stopped), told about the airlock",
    stops[#stops] == tostring(pl.playback) and last("crystal_palace:seats:state", 2).seated == false and
    (notes[2] or {})[#notes[2]] == "Welcome to the Crystal Palace. The airlock is at the front of the cabin.", notes[2])
H.run(H.now + 31000)
P[2].pos, P[2].bucket = { x = D.x + 0.5, y = D.y + 0.5, z = D.z }, 0
failArrival = true
H.deliver("crystal_palace:flights:book", 2, { class = "business", pay = "BANK" })
H.run(H.now + 3500)
H.deliver("crystal_palace:rocket:view", 2, { id = last("crystal_palace:rocket:ride", 2).id, ok = false, why = "no" })
H.run(H.now + 4000)
check("r37.3 flights: ... and when that is refused too: the 750 refunded, the player told; logged (the refund back to the Bank)", ACC[2].BANK == 850 and CrystalPalace.flightBooking(2) == nil
    and last("crystal_palace:flights:arrived", 2).ok == false and H.find("money: player 2 refunded 750 BANK") ~= nil, ACC[2])
failArrival = false

-- 8. away from the desk: refused; dropped mid-booking: refunded
P[3] = { pos = { x = D.x + 9, y = D.y, z = D.z }, bucket = 0 }
ACC[3] = { EDDIES = 1000, BANK = 0 }
H.deliver("crystal_palace:flights:book", 3, { class = "economy" })
H.run(H.now + 200)
check("r37.3 flights: a booking from away from the desk is refused", last("crystal_palace:flights:result", 3).text == "Step up to the Orbital Air desk." and ACC[3].EDDIES == 1000)
P[3].pos = { x = D.x, y = D.y, z = D.z }
H.deliver("crystal_palace:flights:book", 3, { class = "economy" })
H.run(H.now + 1000)
source = 3
TriggerEvent("playerDropped")
P[3] = nil
H.run(H.now + 500)
check("r39 flights: a passenger who leaves mid-booking (paid) is refunded -- gone, so to their character by citizen id "
    .. "(opx_infinity's AddMoneyOffline); logged", ACC[3].EDDIES == 1000 and
    H.find("flights #%d+: player 3: the player left %(scanning%)") ~= nil and
    H.find("money: player 3 %(gone: export%.badArgument%) refunded 250 EDDIES to their character CP3") ~= nil, ACC[3])
-- r42: a passenger who leaves in the rocket: refunded as well
P[4] = { pos = { x = D.x, y = D.y, z = D.z }, bucket = 0 }
ACC[4] = { EDDIES = 3000, BANK = 0 }
H.deliver("crystal_palace:flights:book", 4, { class = "first" })
H.run(H.now + 3500)
local r4 = last("crystal_palace:rocket:ride", 4)
H.deliver("crystal_palace:rocket:view", 4, { id = r4.id, ok = true })
fly(4, r4, 5)
source = 4
P[4] = nil
TriggerEvent("playerDropped")
H.run(H.now + 1500)
check("r42 flights: a passenger who leaves the server in flight is refunded (by citizen id)", ACC[4].EDDIES == 3000 and H.find("flights #%d+: player 4: the player left %(flying%)") ~= nil, ACC[4])
H.command("cp_flights", 0, {})
H.run(H.now + 100)
check("r37.3 flights: /cp_flights prints the bookings and the last flights",
    H.find("flights 0%.42%.0: on; the desk at .-; %d+ menus, 7 booked, 2 arrived, %d+ refused, 1 failed, 3 refunded") ~= nil, { select(2, H.find("flights 0%.42%.0: on; the desk")) })
check("r37.3 flights: no Lua errors", (H.errors or 0) == 0, H.errors)
return results
end

return T
