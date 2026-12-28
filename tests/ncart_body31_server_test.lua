-- crystal_palace server: NCART's ride in the train with the body moved by the rider's own game (r31: config.ncart.body =
-- "client"; server/ncart.lua's watch, its taking over, the game's word, the fall shield, CrystalPalace.ncartAway /
-- bodyAway). Run by run_tests.py after harness.lua, shared/station.lua and shared/config.lua, with server/main.lua,
-- shared/ncart.lua and server/ncart.lua. The players are r30's fakes (ncart_train_server_test.lua) and fall damage; a fake
-- game moves the body with the car every 100 ms while it is told to (gameMoves).
local L = CrystalPalace.layout
local N = L.ncart
local P = {}
local notes = {}
local settleMs = 600
local UNIX0 = 1795300000.25
local MOVES = {}            -- every teleport: { id, dest, fade, at }
local LEVERS = {}           -- { id, what, value }
CrystalPalace.config.ncart.ride = "train"
CrystalPalace.config.ncart.ackMs = 6000

local function promiseNew()
    local p = { done = false }
    function p:await()
        while not self.done do Wait(50) end
        if self.err then return nil, self.err end
        return self.value
    end
    return p
end

Open77 = {
    ready = { isReady = function(id) return P[id] ~= nil end },
    time = { unix = function() return UNIX0 + H.now / 1000 end },
    players = {
        position = function(id)
            local p = P[id]
            if not p then return nil end
            return { x = p.pos.x, y = p.pos.y, z = p.pos.z, bucket = p.bucket }
        end,
        positions = function()
            local out = {}
            for id, p in pairs(P) do out[id] = { x = p.pos.x, y = p.pos.y, z = p.pos.z, bucket = p.bucket } end
            return out
        end,
        get = function(id)
            local p = P[id]
            if not p then return nil end
            return { id = id, position = { x = p.pos.x, y = p.pos.y, z = p.pos.z } }
        end,
        teleport = function(id, dest, opts)
            if not P[id] then return nil, "invalid_player" end
            local pr = promiseNew()
            if opts and opts.bucket then P[id].bucket = opts.bucket end
            MOVES[#MOVES + 1] = { id = id, dest = { x = dest.x, y = dest.y, z = dest.z }, fade = not (opts and opts.fade == false),
                                  at = H.now, solid = P[id].visible ~= false and P[id].ghost ~= true,
                                  frozen = P[id].frozen == true }
            SetTimeout(settleMs, function()
                if not P[id] then pr.err = "player_gone" pr.done = true return end
                P[id].pos = { x = dest.x, y = dest.y, z = dest.z }
                pr.value = { x = dest.x, y = dest.y, z = dest.z, state = "settled" }
                pr.done = true
            end)
            return pr
        end,
        setVisible = function(id, v)
            if not P[id] then return false, "invalid_player" end
            P[id].visible = v
            LEVERS[#LEVERS + 1] = { id = id, what = "visible", value = v }
            return true
        end,
        setGhosted = function(id, v, opts)
            if not P[id] then return false, "invalid_player" end
            P[id].ghost = v
            LEVERS[#LEVERS + 1] = { id = id, what = "ghost", value = v, autoClear = opts and opts.autoClear }
            return true
        end,
        setFallDamage = function(id, on)
            if not P[id] then return false, "invalid_player" end
            P[id].fall = on
            LEVERS[#LEVERS + 1] = { id = id, what = "fall", value = on }
            return true
        end,
        isFallDamageEnabled = function(id) return P[id] and P[id].fall ~= false end,
        setFrozen = function(id, v)
            if not P[id] then return false, "invalid_player" end
            P[id].frozen = v
            LEVERS[#LEVERS + 1] = { id = id, what = "frozen", value = v }
            return true
        end,
    },
    routingBuckets = {
        getPlayer = function(id) return P[id] and P[id].bucket or nil end,
        setPlayer = function(id, b) if not P[id] then return false, "invalid_player" end P[id].bucket = b return true end,
    },
    notifications = {
        send = function(id, n)
            notes[id] = notes[id] or {}
            table.insert(notes[id], n.message)
            return 1
        end,
    },
    acl = { isAllowed = function() return false end },
    animations = {
        playAt = function(id, profile, pos, yaw, opts)
            if not P[id] then return nil, "invalid_player" end
            return { playbackId = "pb-" .. id, active = true }
        end,
        stopAt = function() return true end,
    },
    effects = { screen = function(id, name, opts) table.insert(H.sent, { fx = name, to = id }) return true end },
    environment = { setTime = function() return nil, "environment_unavailable" end },
}
function TriggerClientEvent(name, target, payload)
    table.insert(H.sent, { name = name, to = target, payload = payload, at = H.now })
    return true
end

local gameMoves = {}

local T = {}
function T.run()
local results = {}
local function check(name, cond, detail) results[#results + 1] = { name = name, ok = cond and true or false, detail = detail } end
local NC = CrystalPalace.ncart
local function nowT() return UNIX0 + H.now / 1000 - NC.EPOCH end
local function onPlatform(id, sid)
    local b = N.stations[sid].board
    P[id] = P[id] or { bucket = 77, visible = true }
    P[id].pos = { x = b.x, y = b.y, z = b.z }
end
local function events(name, to, from)
    local out = {}
    for i = (from or 0) + 1, #H.sent do
        local e = H.sent[i]
        if e.name == name and (to == nil or e.to == to) then out[#out + 1] = e end
    end
    return out
end
-- r32: the near track's train (A: the platform screen doors open for it; the train elevator's spur meets its track) unless
-- kWant says another (0: any)
local function waitTrain(sid, atLeast, kWant)
    kWant = kWant or 1
    for _ = 1, 4000 do
        local k, left, doors = NC.dwellingAt(sid, nowT())
        if k and (kWant == 0 or k == kWant) and doors and left - NC.doorsClose >= (atLeast or 6) then return k end
        local w = NC.nextArrival(sid, nowT(), kWant ~= 0 and kWant or nil)
        H.run(H.now + math.max(200, math.floor(((w and w > 0) and w or 1) * 1000)))
    end
end
local rideOf = {}
-- the fake game: once its ride starts it answers (its view, the body moved by it) and moves the body with the car
local function game(id)
    CreateThread(function()
        while true do
            local g = gameMoves[id]
            local r = rideOf[id]
            if g and r and r.sch then
                local p = NC.rideAt(r.sch, nowT())
                if g == "first" and p.kind == "line" then  -- r34: the front window -- the body rides in the first car
                    local tr = NC.trainAt(p.line, p.k, nowT())
                    local fx, fy = NC.unitAt(p.line, tr.s, 0, p.k)
                    P[id].pos = { x = fx, y = fy, z = p.z - r.sch.dtrain + 0.01 }
                else
                    P[id].pos = { x = p.x, y = p.y, z = p.z - r.sch.dtrain + 0.01 }
                end
            end
            Wait(100)
        end
    end)
end
local from0 = #H.sent
local function startedRide(id, from)
    for _, e in ipairs(events("crystal_palace:ncart:ride", id, from)) do
        if e.payload.op == "start" then return e.payload end
    end
end

TriggerEvent("onResourceStart", "crystal_palace")
H.run(H.now + 1000)
check("r31 body31: the start line: the body moved by the rider's game every frame (this server every 2000 ms if not)",
    H.find("rides in the train %(the body moved by the rider's game every frame; by this server every 2000 ms if not%)") ~= nil)
-- 1. the game moves the body: no moves by this server, the body watched
onPlatform(1, "NC2")
game(1)
local k = waitTrain("NC2", 10)
H.deliver("crystal_palace:ncart:board", 1, { to = "NC5", from = "NC2" })
H.run(H.now + 200)
local m1 = startedRide(1, from0)
rideOf[1] = { sch = m1 and NC.rideSchedule("NC2", "NC5", m1.k, m1.Tb, m1.unit) }
check("r31 body31: the ride starts: the game told this server moves the body only if it cannot (body client), fall damage off",
    m1 and m1.body == "client" and P[1].fall == false, m1 and m1.body)
check("r31 body31: riding NCART: the guards, the hotel and the left-behind watch leave the body alone (ncartAway, bodyAway)",
    CrystalPalace.ncartAway(1) == true and CrystalPalace.bodyAway(1) == "riding NCART")
H.deliver("crystal_palace:ncart:view", 1, { id = m1.id, ok = true, why = "view: a seat", body = "client" })
gameMoves[1] = true
local moves0 = #MOVES
H.run(H.now + 40000)
check("r31 body31: the game rides with its body: the server leaves it to the game (logged), no moves of its own",
    H.find("ride #1: player 1's game rides in the train %(view: a seat%); the body moved by its game, every frame %(watched every "
    .. "1000 ms: 45 m from the car 3 times in a row and this server moves it%)") ~= nil and #MOVES == moves0, #MOVES - moves0)
-- r34: the front window: the game rides the body in the train's first car (21 m ahead of the rider's car): with its train,
-- the watch leaves it alone
local fromF, logF = #H.sent, #H.logs
gameMoves[1] = "first"
H.run(H.now + 12000)
local farF = false
for i = logF + 1, #H.logs do if H.logs[i]:find("m from the car %(line") then farF = true end end
check("r34 body31: a body in the train's first car (the front window) is with its train: never counted away, never taken over",
    #events("crystal_palace:ncart:body", 1, fromF) == 0 and not farF and #MOVES == moves0, { far = farF, moves = #MOVES - moves0 })
gameMoves[1] = true
H.run(H.now + 2000)
-- 2. the game stops moving it (a frozen game): the watch finds it away three times, this server takes over (and says so)
gameMoves[1] = false
local from2 = #H.sent
-- r32: the watch counts the body away once the car is 40 m on (a standing car first leaves the stop): up to 30 s
local bw = {}
for _ = 1, 30 do
    H.run(H.now + 1000)
    bw = events("crystal_palace:ncart:body", 1, from2)
    if #bw > 0 then break end
end
H.run(H.now + 1000)
bw = events("crystal_palace:ncart:body", 1, from2)
check("r31 body31: the body left behind: watched away from the car 3 times (logged each), then moved by this server from then on "
    .. "(the game told)", #bw == 1 and bw[1].payload.mode == "server" and #MOVES > moves0 and H.find(
    "ride #1: player 1's body is moved by this server from now on %(every 2000 ms%): its game left it %d+ m from the car 3 times "
    .. "in a row") ~= nil and H.find("ride #1: player 1's body is %d+%.%d m from the car %(line ") ~= nil, { told = #bw, moves = #MOVES - moves0 })
H.deliver("crystal_palace:ncart:skip", 1, { id = m1.id })
H.run(H.now + 15000)
check("r31 body31: the ride over: fall damage back after the landing, no longer riding", P[1].fall == true and
    CrystalPalace.ncartAway(1) == false and CrystalPalace.bodyAway(1) == nil, P[1].fall)
-- 3. the game's own word: it cannot move the body any more -- this server takes over, nothing sent back
H.run(H.now + 6000)
onPlatform(2, "NC5")
game(2)
waitTrain("NC5", 10)
local from3 = #H.sent
H.deliver("crystal_palace:ncart:board", 2, { to = "NC3", from = "NC5" })
H.run(H.now + 200)
local m3 = startedRide(2, from3)
rideOf[2] = { sch = m3 and NC.rideSchedule("NC5", "NC3", m3.k, m3.Tb, m3.unit) }
H.deliver("crystal_palace:ncart:view", 2, { id = m3.id, ok = true, why = "view: a seat", body = "client" })
gameMoves[2] = true
H.run(H.now + 10000)
local mv3 = #MOVES
H.deliver("crystal_palace:ncart:body", 2, { id = m3.id, mode = "server", why = "this game's moves of the body refused: travel_unavailable_on_this_host" })
gameMoves[2] = false
H.run(H.now + 8000)
check("r31 body31: the game's word: this server moves the body from then on (logged), not told back", #events("crystal_palace:ncart:body", 2, from3) == 0
    and #MOVES > mv3 and H.find("ride #%d+: player 2's body is moved by this server from now on %(every 2000 ms%): its game says: "
    .. "this game's moves of the body refused: travel_unavailable_on_this_host") ~= nil, #MOVES - mv3)
H.command("cp_ncart", 0, {})
H.run(H.now + 100)
check("r31 body31: /cp_ncart: the body moved by the game in 2 rides (taken over 1, given back 1)", H.find(
    "the body moved by the game in 2 ride%(s%) %(taken over 1, given back 1%)") ~= nil)
for _, fn in ipairs(H.handlers["playerDropped"] or {}) do source = 2 fn() end
H.run(H.now + 1000)
check("r31 body31: no Lua errors", (H.errors or 0) == 0, H.errors)
return results
end

return T
