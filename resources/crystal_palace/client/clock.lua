-- Crystal Palace (client): the server's clock in a player's game (r29). The Christmas train (client/xmas.lua) and the
-- NCART trains (client/ncart.lua) move on it, so every game shows them in the same place at the same moment.
--
-- A module that needs it says so (CrystalPalace.clock.want(name, true)); while anyone does, this game asks the server
-- (crystal_palace:clock, with its own monotonic time and a sequence number) at once and then every RESYNC_MS, and keeps
-- the answer with the shortest round trip (trusted for KEEP_S). now() is the server's wall clock (seconds) as this game
-- reckons it: its monotonic clock plus the best answer's offset (the server's time when it answered, plus half the round
-- trip). Before any answer: nil -- a module waits a little, then runs on this game's own clock (localNow) and says so.
-- Logged as "[crystal_palace] clock: ..." in the game's Open77 log: the first answer (round trip, offset), every new
-- best that moves the offset by more than 50 ms, questions not answered (once a minute), the wanting modules coming and
-- going; /cp_clock prints the state.
local VERSION = "0.42.1"
local RESYNC_MS = 300000            -- asked again this often while wanted
local RETRY_MS = 5000               -- no answer yet: asked again this soon
local KEEP_S = 1800                 -- an answer is the best for at most this long
local MAX_RTT_S = 10.0              -- a slower answer is dropped
local LOCAL_EPOCH = 1790000000      -- the game's own clock (before any answer) counts from here: small, plausible numbers

local C = { best = nil, asked = 0, answered = 0, dropped = 0, seq = 0, wanted = {}, pending = {}, lastAsk = nil,
            lastUnanswered = nil, nWanted = 0 }
CrystalPalace = CrystalPalace or {}
CrystalPalace.clock = C

local function log(fmt, ...)
    local ok, line = pcall(string.format, fmt, ...)
    print("[crystal_palace] clock: " .. (ok and line or tostring(fmt)))
end

local function monoS()
    if type(Open77) == "table" and type(Open77.time) == "table" and type(Open77.time.monotonic) == "function" then
        local ok, t = pcall(Open77.time.monotonic)
        if ok and type(t) == "number" then return t end
    end
    return (GetGameTimer() or 0) / 1000
end
C.mono = monoS

local function ask(why)
    C.seq = C.seq + 1
    local t = monoS()
    C.pending[C.seq] = t
    C.asked = C.asked + 1
    C.lastAsk = t
    local ok, res, reason = pcall(TriggerServerEvent, "crystal_palace:clock", { n = C.seq, t = t, v = VERSION })
    if not ok or res == false then
        log("asking the server for its clock failed (%s): %s", why, tostring(ok and reason or res))
    end
end

RegisterNetEvent("crystal_palace:clock", function(msg)
    if type(msg) ~= "table" or type(msg.unix) ~= "number" or type(msg.t) ~= "number" then
        C.dropped = C.dropped + 1
        return
    end
    local now = monoS()
    local rtt = now - msg.t
    if msg.n then C.pending[msg.n] = nil end
    if rtt < 0 or rtt > MAX_RTT_S then
        C.dropped = C.dropped + 1
        log("an answer with a round trip of %.3f s dropped", rtt)
        return
    end
    C.answered = C.answered + 1
    if type(msg.city) == "boolean" then C.city = msg.city end       -- r42: false: open77_ncart runs the city's NCART (client/citycart.lua)
    local offset = msg.unix + rtt / 2 - now
    local b = C.best
    if b == nil or rtt <= b.rtt or now - b.at > KEEP_S then
        local moved = b and math.abs(offset - b.offset) or nil
        C.best = { offset = offset, rtt = rtt, at = now }
        if b == nil then
            log("%s: the server's clock: %.3f (round trip %.0f ms); the game's monotonic clock reads %.3f", VERSION,
                msg.unix, rtt * 1000, now)
        elseif moved > 0.05 then
            log("a better answer (round trip %.0f ms) moves the clock by %.0f ms", rtt * 1000, moved * 1000)
        end
    end
end)

RegisterNetEvent("crystal_palace:city:on", function(msg)
    if type(msg) == "table" and type(msg.on) == "boolean" then C.city = msg.on end
end)

--- the server's wall clock (seconds) as this game reckons it, or nil before any answer
function C.now()
    local b = C.best
    if not b then return nil end
    return monoS() + b.offset
end

--- the server's clock when known, else this game's own (and whether it is the server's)
function C.nowOrLocal()
    local t = C.now()
    if t then return t, true end
    return LOCAL_EPOCH + monoS(), false
end

function C.synced() return C.best ~= nil end

--- a module wants the clock (true) or no longer does (false)
function C.want(name, on)
    local was = C.wanted[name] and true or false
    if was == (on and true or false) then return end
    C.wanted[name] = on and true or nil
    local n = 0
    for _ in pairs(C.wanted) do n = n + 1 end
    C.nWanted = n
    if on and (C.best == nil or monoS() - C.best.at > RESYNC_MS / 1000) then ask(name .. " wants it") end
end

CreateThread(function()
    while true do
        Wait(1000)
        if C.nWanted > 0 then
            local now = monoS()
            if C.best == nil then
                if C.lastAsk == nil or now - C.lastAsk >= RETRY_MS / 1000 then
                    if C.lastAsk and (C.lastUnanswered == nil or now - C.lastUnanswered >= 60) then
                        C.lastUnanswered = now
                        log("no answer yet from the server (%d asked): asking again", C.asked)
                    end
                    ask("no answer yet")
                end
            elseif now - (C.lastAsk or 0) >= RESYNC_MS / 1000 then
                ask("resync")
            end
        end
    end
end)

function C.describe()
    local b = C.best
    local who = {}
    for k in pairs(C.wanted) do who[#who + 1] = k end
    table.sort(who)
    return ("%s; asked %d, answered %d, dropped %d; wanted by %s"):format(
        b and ("offset %.3f s, round trip %.0f ms, %.0f s old"):format(b.offset, b.rtt * 1000, monoS() - b.at) or "no answer yet",
        C.asked, C.answered, C.dropped, #who > 0 and table.concat(who, ", ") or "nobody")
end

RegisterCommand("cp_clock", function()
    log("%s", C.describe())
end, false)
