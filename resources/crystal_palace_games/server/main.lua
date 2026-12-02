-- Crystal Palace table games (server core): the tables, who sits where, who watches, the chips in play, the
-- messages to and from the players' games. The games themselves are server/blackjack.lua, baccarat.lua, roulette.lua,
-- craps.lua and poker.lua; the chips are server/wallet.lua.
--
-- The server is the dealer: it shuffles, deals, times every turn and pays. A player's game only asks ("sit at
-- G014 seat 2", "hit", "bet 25 on red"): each ask is checked (the table exists, the player sits there, stands where
-- the server sees them, it is their turn, the chips are there) and refused with a reason otherwise.
--
-- Every table plays in its own thread (a round loop). Whatever goes wrong in a game, the table gives every chip still on
-- it back to its owner and starts again. Every sit, stand, bet, action, card and payout is logged as
-- [crystal_palace_games], every refusal with its reason, and every five minutes a summary of the house.
local cfg, R, D = CasinoConfig, CasinoRules, CasinoData
local RESOURCE = GetCurrentResourceName()
local VERSION = cfg.version

Casino = Casino or {}
local C = Casino
C.engines = C.engines or {}
C.defs = {}          -- table id -> its definition (shared/tables.lua)
C.live = {}          -- table id -> the playing table
C.players = {}       -- player id -> { key, name, table, seat, handle, tokens, tokAt, watch }
-- staked: chips bet; settled: the stakes settled (won, lost or pushed); returned: what those settlements paid back
C.ledger = { staked = 0, settled = 0, returned = 0, buyIns = 0, cashOuts = 0, rounds = 0, refunds = 0, errors = 0 }

local function log(fmt, ...)
    local ok, line = pcall(string.format, fmt, ...)
    if not ok then line = tostring(fmt) .. " [log format: " .. tostring(line) .. "]" end
    print("[crystal_palace_games] " .. line)
end
C.log = log

local function nowMs() return math.floor(GetGameTimer()) end
C.now = nowMs
-- The dealer's randomness (the shuffles, the roulette number, the dice): Lua 5.4 seeds math.random when the server's
-- VM starts; the wall clock and the server's own clock are mixed in on top of a draw from that seed, so no two starts
-- of the resource deal the same shoes.
do
    local wall = 0
    if type(Open77) == "table" and type(Open77.time) == "table" and type(Open77.time.unix) == "function" then
        local ok, v = pcall(Open77.time.unix)
        if ok and type(v) == "number" then wall = math.floor(v * 1000) end
    end
    local ok, mono = pcall(GetGameTimer)
    mono = ok and type(mono) == "number" and math.floor(mono * 1000) or 0
    if type(math.randomseed) == "function" then
        pcall(math.randomseed, math.random(0, 0x7fffffff) ~ wall, mono ~ math.random(0, 0x7fffffff))
    end
end
C.rnd = math.random

for _, t in ipairs(D.tables) do C.defs[t.id] = t end

local function fmt(n) return R.fmt(n) end
C.fmt = fmt

local REASONS = {
    no_table = "There is no such table.", no_seat = "There is no such seat.", seat_taken = "That seat is taken.",
    already_seated = "You are already sitting at a table.", not_seated = "You are not sitting at this table.",
    too_far = "Walk up to the seat first.", no_position = "The server does not know where you stand yet.",
    no_identity = "Your account could not be read; chips need it.", busy = "Not now.",
    not_your_turn = "It is not your turn.", no_bets = "No more bets.", too_small = "That is under the table minimum.",
    too_big = "That is over the table maximum.", no_chips = "You do not have enough chips.", bad_request = "That made no sense.",
    rate = "Slow down.", closed = "This table is closed for a moment.", cannot = "You cannot do that now.",
    no_bet = "Place a bet first.", buyin = "Choose a buy-in between the table's minimum and maximum.",
    vip_only = "This table is for VIP members.",
}
C.REASONS = REASONS

-- ------------------------------------------------------------------ players
local function nameOf(pid)
    local ok, read = pcall(Open77.players.get, pid)
    local n = ok and type(read) == "table" and type(read.name) == "string" and read.name or nil
    if not n or n == "" then return "Player " .. tostring(pid) end
    n = n:gsub("[%c<>&\"]", "")
    if #n > 24 then n = n:sub(1, 23) .. "~" end
    return n
end

--- A player's durable key: the license identifier where the server has it, Open77's durable identifier otherwise.
local function identity(pid)
    if type(pid) ~= "number" or pid < 1 or pid ~= math.floor(pid) then return nil end
    if type(GetPlayerIdentifierByType) == "function" then
        local ok, v = pcall(GetPlayerIdentifierByType, pid, "license")
        if ok and type(v) == "string" and v ~= "" then return v end
    end
    if type(Open77.players) == "table" and type(Open77.players.identifier) == "function" then
        local ok, v = pcall(Open77.players.identifier, pid)
        if ok and type(v) == "string" and v ~= "" then return v end
    end
    return nil
end
C.identity = identity

function C.player(pid)
    local P = C.players[pid]
    if not P then
        P = { watch = {}, tokens = cfg.rate.burst, tokAt = nowMs() }
        C.players[pid] = P
    end
    if not P.key then P.key = identity(pid) end
    if not P.name or P.name:sub(1, 7) == "Player " then P.name = nameOf(pid) end
    return P
end

local function validPid(v)
    local pid = tonumber(v)
    if not pid or pid < 1 or pid ~= math.floor(pid) then return nil end
    return pid
end
C.validPid = validPid

local function position(pid)
    local ok, p = pcall(Open77.players.position, pid)
    if ok and type(p) == "table" and type(p.x) == "number" then return p end
    return nil
end
C.position = position

local function dist2(a, b) return math.sqrt((a.x - b.x) ^ 2 + (a.y - b.y) ^ 2) end

function C.send(pid, name, payload)
    if not pid or pid < 1 then return false end
    local ok, sent, why = pcall(TriggerClientEvent, name, pid, payload)
    if not ok or sent == false then
        log("send %s -> player %d failed: %s", name, pid, tostring(ok and why or sent))
        return false
    end
    return true
end

function C.toast(pid, text, kind)
    if pid then C.send(pid, "cp_games:toast", { text = text, kind = kind or "info" }) end
end

function C.refuse(pid, act, reason, extra)
    local text = REASONS[reason] or tostring(reason)
    if extra then text = text .. " " .. extra end
    C.send(pid, "cp_games:refused", { act = act, reason = reason, text = text })
    return false, reason
end

function C.notify(pid, kind, message)
    if not pid or pid < 1 then return end
    if type(Open77.notifications) == "table" and type(Open77.notifications.send) == "function" then
        pcall(Open77.notifications.send, pid, { type = kind, title = "Crystal Palace Casino", message = message,
            durationMs = 7000, position = "top_center" })
    end
end

local function permitted(pid, perms)
    if pid == 0 then return true, "console" end
    if type(Open77.acl) ~= "table" or type(Open77.acl.isAllowed) ~= "function" then return false, "no acl api" end
    for _, p in ipairs(perms) do
        local ok, yes = pcall(Open77.acl.isAllowed, pid, p)
        if ok and yes == true then return true, p end
    end
    return false, "none of " .. table.concat(perms, ", ")
end
C.permitted = permitted

local function allow(P)
    local t = nowMs()
    P.tokens = math.min(cfg.rate.burst, (P.tokens or cfg.rate.burst) + (t - (P.tokAt or t)) * cfg.rate.perSecond / 1000)
    P.tokAt = t
    if P.tokens < 1 then
        P.limited = (P.limited or 0) + 1
        if not P.limitLogAt or t - P.limitLogAt > 5000 then
            P.limitLogAt = t
            log("rate: %s's game sends too many asks -- %d refused so far", tostring(P.name), P.limited)
        end
        return false
    end
    P.tokens = P.tokens - 1
    return true
end

-- ------------------------------------------------------------------ tables
local function describeTable(def)
    return ("%s %s (%s, %s-%s)"):format(def.id, def.game, def.room, fmt(def.limits[1]), fmt(def.limits[2]))
end
C.describeTable = describeTable

--- The playing table for an id (made the first time someone sits at it or walks up to it).
function C.table(id)
    local T = C.live[id]
    if T then return T end
    local def = C.defs[id]
    if not def then return nil end
    local E = C.engines[def.game]
    if not E then return nil end
    T = { id = id, def = def, game = def.game, kind = D.kinds[def.spots], seats = {}, watchers = {}, st = {},
          seq = 0, dirty = true, gen = 0, created = nowMs(), lastUse = nowMs(), escrow = 0, rounds = 0, log = {} }
    C.live[id] = T
    C.start(T, "opened")
    return T
end

function C.dirty(T) T.dirty = true; T.lastUse = nowMs() end

function C.alive(T, gen) return C.live[T.id] == T and T.gen == gen end

--- Wait in a table's round thread; false when the table was reset or closed meanwhile (the thread then ends).
function C.sleep(T, gen, ms)
    Wait(ms)
    return C.live[T.id] == T and T.gen == gen
end

--- Wait until `cond()` holds or `ms` pass (checked every `step` ms, 100 by default). Returns "ok", "timeout" or "gone".
function C.waitFor(T, gen, ms, cond, step)
    local untilAt = nowMs() + ms
    while true do
        if cond() then return "ok" end
        if nowMs() >= untilAt then return "timeout" end
        Wait(step or 100)
        if not (C.live[T.id] == T and T.gen == gen) then return "gone" end
    end
end

--- The table's line for every log entry.
function C.tlog(T, fmt_, ...)
    local ok, line = pcall(string.format, fmt_, ...)
    if not ok then line = tostring(fmt_) end
    log("%s %s: %s", T.id, T.game, line)
end

-- seats ---------------------------------------------------------------
function C.seated(T)
    local out = {}
    for n = 1, #T.def.seats do
        local s = T.seats[n]
        if s and not s.ghost then out[#out + 1] = n end
    end
    return out
end

function C.occupied(T)
    local out = {}
    for n = 1, #T.def.seats do if T.seats[n] then out[#out + 1] = n end end
    return out
end

--- Empty a seat (the game forgets what it kept for it).
function C.freeSeat(T, n)
    local E = C.engines[T.game]
    if E.onFree then
        local ok, err = pcall(E.onFree, T, n)
        if not ok then C.tlog(T, "FREE ERROR seat %d: %s", n, tostring(err)) end
    end
    T.seats[n] = nil
end

--- Free the seats of players who left during a round (the game kept their place until it settled them).
function C.freeGhosts(T)
    for n = 1, #T.def.seats do
        local s = T.seats[n]
        if s and s.ghost then
            if (s.escrow or 0) > 0 then
                C.tlog(T, "seat %d: %d chips still on the table for %s, who left -- given back", n, s.escrow, s.name)
                C.payout(T, n, s.escrow, s.escrow, "left: refund")
            end
            C.tlog(T, "seat %d freed (%s left during the round)", n, s.name)
            C.freeSeat(T, n)
            C.dirty(T)
        end
    end
end

-- chips on the table ----------------------------------------------------
--- Take chips from a seat's owner onto the table (a bet). False, reason when the wallet will not cover it.
function C.stake(T, n, amount, label)
    local s = T.seats[n]
    if not s or s.ghost then return false, "not_seated" end
    amount = math.floor(amount)
    if amount <= 0 then return false, "bad_request" end
    local ok, why, bal = C.wallet.take(s.key, amount, ("%s seat %d %s"):format(T.id, n, label))
    if not ok then return false, why end
    T.escrow = T.escrow + amount
    C.ledger.staked = C.ledger.staked + amount
    s.escrow = (s.escrow or 0) + amount
    return true, nil, bal
end

--- Settle a stake: `stake` chips leave the table's pot of bets, `back` chips (the stake if kept, plus winnings) go to
--- the seat's owner -- also after they left the table or the server.
function C.payout(T, n, stake, back, label)
    local s = T.seats[n]
    stake, back = math.floor(stake or 0), math.floor(back or 0)
    if not s then
        C.tlog(T, "PAYOUT LOST: seat %d is empty (%s: stake %d, back %d)", n, tostring(label), stake, back)
        return false
    end
    T.escrow = T.escrow - stake
    s.escrow = (s.escrow or 0) - stake
    C.ledger.settled = C.ledger.settled + stake
    C.ledger.returned = C.ledger.returned + back
    if back > 0 then C.wallet.give(s.key, back, ("%s seat %d %s"):format(T.id, n, label), s.pid) end
    return true
end

--- Poker: chips from a wallet to a seat's stack, and back.
function C.buyIn(T, n, amount)
    local s = T.seats[n]
    if not s then return false, "not_seated" end
    local ok, why = C.wallet.take(s.key, amount, ("%s seat %d buy-in"):format(T.id, n))
    if not ok then return false, why end
    T.escrow = T.escrow + amount
    s.escrow = (s.escrow or 0) + amount
    C.ledger.buyIns = C.ledger.buyIns + amount
    return true
end
function C.cashOut(T, n, amount, why)
    local s = T.seats[n]
    if not s or amount <= 0 then return false end
    T.escrow = T.escrow - amount
    s.escrow = (s.escrow or 0) - amount
    C.ledger.cashOuts = C.ledger.cashOuts + amount
    C.wallet.give(s.key, amount, ("%s seat %d cash-out (%s)"):format(T.id, n, why or "left"), s.pid)
    return true
end
--- Poker: chips change hands between seats inside the table (a pot).
function C.move(T, from, to, amount)
    local a, b = T.seats[from], T.seats[to]
    if a then a.escrow = (a.escrow or 0) - amount end
    if b then b.escrow = (b.escrow or 0) + amount end
end

--- Bets: the amount allowed on one spot (the table's limits).
function C.checkBet(T, total)
    local lo, hi = T.def.limits[1], T.def.limits[2]
    if total < lo then return false, "too_small", ("The minimum is %s."):format(fmt(lo)) end
    if total > hi then return false, "too_big", ("The maximum is %s."):format(fmt(hi)) end
    return true
end

-- the round thread ------------------------------------------------------
function C.start(T, why)
    T.gen = T.gen + 1
    local gen = T.gen
    local E = C.engines[T.game]
    T.st = {}
    if E.init then E.init(T) end
    C.dirty(T)
    CreateThread(function()
        local ok, err = pcall(E.run, T, gen)
        if not ok then
            C.ledger.errors = C.ledger.errors + 1
            C.tlog(T, "GAME ERROR: %s -- every chip on the table goes back, the table starts again", tostring(err))
            if C.live[T.id] == T and T.gen == gen then
                C.reset(T, "game error")
            end
        end
    end)
    C.tlog(T, "round thread %d started (%s)", gen, why)
end

--- Give every chip on the table back and start the game again (an error, a staff reset, a stop).
function C.reset(T, why)
    local E = C.engines[T.game]
    local before = T.escrow
    if E.refund then
        local okR, err = pcall(E.refund, T, why)
        if not okR then C.tlog(T, "REFUND ERROR: %s", tostring(err)) end
    end
    -- whatever a seat still has on the table (the engine missed it) goes back too
    for n = 1, #T.def.seats do
        local s = T.seats[n]
        if s and (s.escrow or 0) > 0 then
            C.tlog(T, "reset: seat %d still had %d on the table -- back to %s", n, s.escrow, s.name)
            C.payout(T, n, s.escrow, s.escrow, "reset refund")
        end
    end
    C.ledger.refunds = C.ledger.refunds + 1
    C.tlog(T, "RESET (%s): %d chips were on the table, %d now", why, before, T.escrow)
    C.freeGhosts(T)
    if C.live[T.id] == T then C.start(T, "reset: " .. why) end
end

-- the view each game gets ---------------------------------------------
function C.baseView(T, pid)
    local P = C.players[pid]
    local seats = {}
    for n = 1, #T.def.seats do
        local s = T.seats[n]
        if s then
            seats[n] = { n = n, name = s.name, me = (s.pid == pid and pid ~= nil), ghost = s.ghost == true }
        else
            seats[n] = { n = n, empty = true }
        end
    end
    local you = { chips = C.wallet.peek(P and P.key) }
    if P and P.table == T.id then you.seat = P.seat end
    return { id = T.id, game = T.game, room = T.def.room, tier = T.def.tier, limits = T.def.limits, seq = T.seq,
             phase = T.st.phase or "idle", seats = seats, you = you, msg = T.st.msg,
             endsIn = T.st.deadline and math.max(0, T.st.deadline - nowMs()) or nil, total = T.st.timerTotal }
end

function C.timer(T, ms)
    if ms then T.st.deadline, T.st.timerTotal = nowMs() + ms, ms
    else T.st.deadline, T.st.timerTotal = nil, nil end
end

local function audience(T)
    local out, now = {}, nowMs()
    for n = 1, #T.def.seats do
        local s = T.seats[n]
        if s and s.pid then out[s.pid] = true end
    end
    for pid, untilAt in pairs(T.watchers) do
        if untilAt < now then T.watchers[pid] = nil else out[pid] = true end
    end
    return out
end
C.audience = audience

local function viewFor(T, pid)
    local E = C.engines[T.game]
    local ok, v = pcall(E.view, T, pid)
    if not ok then
        C.tlog(T, "VIEW ERROR for player %s: %s", tostring(pid), tostring(v))
        return nil
    end
    return v
end

function C.sendTable(T, pid)
    local v = viewFor(T, pid)
    if v then C.send(pid, "cp_games:state", v) end
end

local function broadcast(T)
    local n = 0
    for pid in pairs(audience(T)) do
        C.sendTable(T, pid)
        n = n + 1
    end
    return n
end
C.broadcast = broadcast

-- ------------------------------------------------------------------ sitting and standing
local function seatAnchor(T, n)
    local seat = T.def.seats[n]
    local pose = cfg.poses[seat.type] or cfg.poses.chair
    local yaw = math.rad(seat.yaw)
    local fx, fy = -math.sin(yaw), math.cos(yaw)
    return { x = seat.x + fx * (pose.forward or 0), y = seat.y + fy * (pose.forward or 0), z = T.def.z + (pose.up or 0) },
           seat.yaw, pose
end
C.seatAnchor = seatAnchor

local function pose(pid, T, n)
    local P = C.players[pid]
    if not cfg.seatAnimation then return nil, "seat animations off (config)" end
    local A = Open77.animations
    if type(A) ~= "table" or type(A.playAt) ~= "function" then return nil, "no Open77.animations.playAt" end
    local anchor, yaw, p = seatAnchor(T, n)
    local okCall, state, err = pcall(A.playAt, pid, p.profile, { x = anchor.x, y = anchor.y, z = anchor.z }, yaw, { loop = true })
    if not okCall then return nil, "error: " .. tostring(state) end
    if type(state) ~= "table" or state.playbackId == nil then return nil, tostring(err or state) end
    P.handle = tostring(state.playbackId)
    return P.handle, ("%s at %.2f %.2f %.2f yaw %.1f"):format(p.profile, anchor.x, anchor.y, anchor.z, yaw)
end

local function unpose(pid, P, why)
    local h = P and P.handle
    if not h then return end
    P.handle = nil
    local A = Open77.animations
    if type(A) ~= "table" or type(A.stopAt) ~= "function" then return end
    local okCall, done, err = pcall(A.stopAt, h)
    if not okCall or not done then
        log("player %d: the seat posture %s did not stop (%s): %s", pid, h, tostring(why), tostring(okCall and err or done))
    end
end

function C.sit(pid, id, n, args)
    local def = C.defs[id]
    if not def then return false, "no_table" end
    if type(n) ~= "number" or not def.seats[n] then return false, "no_seat" end
    local P = C.player(pid)
    if not P.key then return false, "no_identity" end
    if P.table then return false, "already_seated" end
    local pos = position(pid)
    if not pos then return false, "no_position" end
    local seat = def.seats[n]
    local d = dist2(pos, seat)
    if d > cfg.reach.sitServer or math.abs(pos.z - def.z) > 3.0 then
        return false, "too_far", ("(%.1f m away)"):format(d)
    end
    -- r22: the VIP rooms' tables (the Platinum Room, High Limit, the Private Salon) seat VIP members only
    if def.vip then
        local yes, perm = C.permitted(pid, cfg.vip)
        if not yes then return false, "vip_only", "(" .. def.room .. ")" end
        P.vipBy = perm
    end
    local T = C.table(id)
    if not T then return false, "no_table" end
    if T.seats[n] then return false, "seat_taken" end
    local E = C.engines[def.game]
    T.seats[n] = { pid = pid, key = P.key, name = P.name, since = nowMs(), escrow = 0 }
    P.table, P.seat = id, n
    if E.onSit then
        local ok, why, extra = E.onSit(T, n, type(args) == "table" and args or {})
        if ok == false then
            T.seats[n], P.table, P.seat = nil, nil, nil
            return false, why, extra
        end
    end
    local h, how = pose(pid, T, n)
    C.tlog(T, "seat %d: %s (player %d) sits down%s; chips %s", n, P.name, pid,
        h and (" -- " .. how) or (" (no seat posture: " .. tostring(how) .. ")"), fmt(C.wallet.peek(P.key)))
    T.watchers[pid] = nowMs() + 30000
    C.dirty(T)
    C.send(pid, "cp_games:seated", { table = id, seat = n, game = def.game, pose = (cfg.poses[def.seats[n].type] or {}).profile,
        posed = h ~= nil, chips = C.wallet.peek(P.key) })
    return true
end

function C.stand(pid, why, quiet)
    local P = C.players[pid]
    if not P or not P.table then return false, "not_seated" end
    local id, n = P.table, P.seat
    P.table, P.seat = nil, nil
    unpose(pid, P, why)
    local T = C.live[id]
    if T and T.seats[n] and T.seats[n].pid == pid then
        local E = C.engines[T.game]
        local free = true
        if E.onLeave then
            local ok, res = pcall(E.onLeave, T, n, why)
            if not ok then C.tlog(T, "LEAVE ERROR seat %d: %s", n, tostring(res)) end
            free = ok and res ~= false
        end
        if free and T.seats[n] and (T.seats[n].escrow or 0) > 0 then
            local s = T.seats[n]
            C.tlog(T, "seat %d: %d chips still on the table for %s -- given back", n, s.escrow, s.name)
            C.payout(T, n, s.escrow, s.escrow, "left: refund")
        end
        if free then
            C.freeSeat(T, n)
        elseif T.seats[n] then
            T.seats[n].pid, T.seats[n].ghost = nil, true
        end
        C.tlog(T, "seat %d: %s (player %d) gets up (%s)%s", n, P.name, pid, tostring(why),
            free and "" or " -- the seat stays theirs until the round is settled")
        C.dirty(T)
    end
    if not quiet then C.send(pid, "cp_games:left", { table = id, seat = n, why = why, chips = C.wallet.peek(P.key) }) end
    return true
end

-- ------------------------------------------------------------------ messages from the players' games
local function seatOf(pid, id)
    local P = C.players[pid]
    if not P or P.table ~= id then return nil end
    local T = C.live[id]
    if not T or not T.seats[P.seat] or T.seats[P.seat].pid ~= pid then return nil end
    return T, P.seat, P
end
C.seatOf = seatOf

RegisterNetEvent("cp_games:hello", function(info)
    local pid = validPid(source)
    if not pid then return end
    local P = C.player(pid)
    C.wallet.load(P.key, pid)
    log("hello: player %d (%s) runs crystal_palace_games %s; chips %s", pid, P.name,
        type(info) == "table" and tostring(info.version) or "?", fmt(C.wallet.peek(P.key)))
    C.send(pid, "cp_games:hello", { version = VERSION, wallet = C.wallet.info(P.key) })
    if P.table then
        local T = C.live[P.table]
        if T then
            C.send(pid, "cp_games:seated", { table = P.table, seat = P.seat, game = T.game, chips = C.wallet.peek(P.key), again = true })
            C.sendTable(T, pid)
        end
    end
end)

RegisterNetEvent("cp_games:watch", function(list)
    local pid = validPid(source)
    if not pid or type(list) ~= "table" then return end
    local P = C.player(pid)
    if not allow(P) then return end
    local pos = position(pid)
    local want, now, fresh = {}, nowMs(), {}
    for i = 1, math.min(#list, 8) do
        local id = list[i]
        local def = type(id) == "string" and C.defs[id] or nil
        -- r36: a slot machine is followed only by its player (the client sends none; a list that does is trimmed)
        if def and pos and dist2(pos, def) <= cfg.reach.watchServer and math.abs(pos.z - def.z) < 12
            and (def.game ~= "slots" or P.table == id) then
            want[id] = true
        end
    end
    for id in pairs(want) do
        local T = C.table(id)
        if T then
            if not T.watchers[pid] or not P.watch[id] then fresh[#fresh + 1] = T end
            T.watchers[pid] = now + 20000
            P.watch[id] = true
        end
    end
    for id in pairs(P.watch) do
        if not want[id] then
            P.watch[id] = nil
            local T = C.live[id]
            if T and not (P.table == id) then T.watchers[pid] = nil end
        end
    end
    for _, T in ipairs(fresh) do C.sendTable(T, pid) end
end)

RegisterNetEvent("cp_games:sit", function(req)
    local pid = validPid(source)
    if not pid then return end
    local P = C.player(pid)
    if not allow(P) then return C.refuse(pid, "sit", "rate") end
    if type(req) ~= "table" or type(req.table) ~= "string" or type(req.seat) ~= "number" then
        return C.refuse(pid, "sit", "bad_request")
    end
    local ok, why, extra = C.sit(pid, req.table, math.floor(req.seat), req)
    if not ok then
        log("sit: player %d (%s) at %s seat %s refused: %s %s", pid, P.name, req.table, tostring(req.seat), tostring(why), tostring(extra or ""))
        C.refuse(pid, "sit", why, extra)
    end
end)

RegisterNetEvent("cp_games:leave", function(req)
    local pid = validPid(source)
    if not pid then return end
    local ok = C.stand(pid, type(req) == "table" and type(req.why) == "string" and req.why:sub(1, 40) or "left the table")
    if not ok then C.send(pid, "cp_games:left", { why = "not seated" }) end
end)

RegisterNetEvent("cp_games:act", function(req)
    local pid = validPid(source)
    if not pid then return end
    local P = C.player(pid)
    if type(req) ~= "table" or type(req.table) ~= "string" or type(req.act) ~= "string" or #req.act > 24 then
        return C.refuse(pid, "?", "bad_request")
    end
    if not allow(P) then return C.refuse(pid, req.act, "rate") end
    local T, n = seatOf(pid, req.table)
    if not T then return C.refuse(pid, req.act, "not_seated") end
    local E = C.engines[T.game]
    local ok, res, why, extra = pcall(E.act, T, n, req.act, req)
    if not ok then
        C.tlog(T, "ACT ERROR seat %d %s: %s", n, req.act, tostring(res))
        return C.refuse(pid, req.act, "cannot")
    end
    if res == false then
        C.tlog(T, "seat %d (%s) %s refused: %s", n, P.name, req.act, tostring(why))
        return C.refuse(pid, req.act, why, extra)
    end
    C.dirty(T)
end)

RegisterNetEvent("cp_games:cashier", function()
    local pid = validPid(source)
    if not pid then return end
    local P = C.player(pid)
    if not allow(P) then return end
    local pos = position(pid)
    local near = false
    if pos then
        for _, c in ipairs(D.cashier) do
            if dist2(pos, c) <= cfg.reach.cashier + 1.0 and math.abs(pos.z - c.z) < 3 then near = true break end
        end
    end
    if not near then
        log("cashier: player %d (%s) is not at the cashier's window", pid, P.name)
        C.send(pid, "cp_games:refused", { act = "cashier", reason = "too_far", text = "Walk up to the cashier's window first." })
        return false, "too_far"
    end
    local got, bal, why = C.wallet.daily(P.key, pid)
    if got > 0 then
        C.toast(pid, ("The cashier tops you up: +%s chips. You have %s."):format(fmt(got), fmt(bal)), "win")
    else
        C.toast(pid, why or ("You have %s chips."):format(fmt(bal)), "info")
    end
    C.send(pid, "cp_games:wallet", C.wallet.info(P.key))
end)

RegisterNetEvent("cp_games:wallet", function()
    local pid = validPid(source)
    if not pid then return end
    local P = C.player(pid)
    if not allow(P) then return end
    C.send(pid, "cp_games:wallet", C.wallet.info(P.key))
end)

AddEventHandler("playerDropped", function()
    local pid = validPid(source)
    if not pid then return end
    local P = C.players[pid]
    if not P then return end
    if P.table then C.stand(pid, "left the server", true) end
    for id in pairs(P.watch) do
        local T = C.live[id]
        if T then T.watchers[pid] = nil end
    end
    if P.key then C.wallet.unload(P.key) end
    C.players[pid] = nil
end)

AddEventHandler("onPlayerAnimationChanged", function(playerId, state)
    local pid = validPid(playerId)
    local P = pid and C.players[pid]
    if not P or not P.table or type(state) ~= "table" then return end
    local id = state.playbackId ~= nil and tostring(state.playbackId) or nil
    if P.handle and id == P.handle then
        local phase = tostring(state.phase or state.state or state.status or "?")
        local reason = state.reason or state.endReason
        log("seat posture of player %d at %s seat %d: %s%s", pid, P.table, P.seat, phase, reason and (" (" .. tostring(reason) .. ")") or "")
    end
end)

-- ------------------------------------------------------------------ the loops
CreateThread(function()
    while true do
        Wait(cfg.flushMs)
        local now = nowMs()
        for id, T in pairs(C.live) do
            if T.dirty then
                T.dirty = false
                T.seq = T.seq + 1
                broadcast(T)
            end
            -- a table nobody uses any more is forgotten (nothing may be on it)
            if now - T.lastUse > cfg.idleDropMs and next(T.seats) == nil and T.escrow == 0 then
                local watched = false
                for _, untilAt in pairs(T.watchers) do if untilAt >= now then watched = true break end end
                if not watched then
                    C.live[id] = nil
                    T.gen = T.gen + 1
                    C.tlog(T, "closed (idle)")
                end
            end
        end
    end
end)

-- seated players who are no longer at their seat (teleported, dead and respawned, gone) get up
CreateThread(function()
    while true do
        Wait(2000)
        for pid, P in pairs(C.players) do
            if P.table then
                local T = C.live[P.table]
                local seat = T and T.def.seats[P.seat]
                local pos = position(pid)
                if not T or not seat then
                    C.stand(pid, "table closed")
                elseif not pos then
                    P.lost = (P.lost or 0) + 1
                    if P.lost >= 15 then C.stand(pid, "no position for 30 s") end
                else
                    P.lost = 0
                    local d = dist2(pos, seat)
                    if d > cfg.reach.keepSeat or math.abs(pos.z - T.def.z) > 4.0 then
                        C.stand(pid, ("moved away (%.1f m from the seat)"):format(d))
                    end
                end
            end
        end
    end
end)

-- a summary of the house every five minutes
CreateThread(function()
    while true do
        Wait(cfg.log.summaryMs)
        local live, seated, onTables, watchers = 0, 0, 0, 0
        local lines = {}
        for id, T in pairs(C.live) do
            live = live + 1
            onTables = onTables + T.escrow
            local s = #C.seated(T)
            seated = seated + s
            for _ in pairs(T.watchers) do watchers = watchers + 1 end
            if s > 0 then lines[#lines + 1] = ("%s %s %d seated, %d on the table, %d rounds"):format(id, T.game, s, T.escrow, T.rounds) end
        end
        local L = C.ledger
        log("summary: %d table(s) open, %d player(s) seated, %d watch(es), %s chips on the tables; staked %s, paid back %s "
            .. "(house %+d), poker buy-ins %s / cash-outs %s, %d rounds, %d refunds, %d errors; wallets: %s",
            live, seated, watchers, fmt(onTables), fmt(L.staked), fmt(L.returned), L.settled - L.returned,
            fmt(L.buyIns), fmt(L.cashOuts), L.rounds, L.refunds, L.errors, C.wallet.summary())
        for _, l in ipairs(lines) do log("summary:   %s", l) end
    end
end)

-- ------------------------------------------------------------------ commands
local function reply(src, kind, msg)
    log("command: %s", msg)
    if src and src > 0 then C.notify(src, kind, msg) end
end
C.reply = reply

RegisterCommand("chips", function(src)
    local pid = validPid(src)
    if not pid then log("chips: run it in game") return end
    local P = C.player(pid)
    C.wallet.load(P.key, pid)
    local w = C.wallet.info(P.key)
    reply(pid, "info", ("You have %s casino chips.%s"):format(fmt(w.chips),
        w.topup and (" The cashier will top you up to %s today."):format(fmt(cfg.wallet.daily)) or ""))
end, false)

RegisterCommand("cp_tables", function(src, args)
    src = tonumber(src) or 0
    local okP, why = permitted(src, cfg.staff)
    if not okP then reply(src, "error", "cp_tables: staff only (" .. tostring(why) .. ")") return end
    args = args or {}
    local sub = tostring(args[1] or "status"):lower()
    if sub == "status" then
        local n, lines = 0, {}
        for id, T in pairs(C.live) do
            n = n + 1
            local names = {}
            for _, k in ipairs(C.occupied(T)) do names[#names + 1] = ("%d:%s%s"):format(k, T.seats[k].name, T.seats[k].ghost and "(left)" or "") end
            lines[#lines + 1] = ("%s %s %s phase %s, %d on the table, seats [%s]"):format(id, T.game, T.def.room,
                tostring(T.st.phase), T.escrow, table.concat(names, ", "))
        end
        table.sort(lines)
        for _, l in ipairs(lines) do log("cp_tables: %s", l) end
        reply(src, "info", ("%d of %d tables open (server log has each). Staked %s, paid %s, %d rounds, %d errors."):format(n,
            #D.tables, fmt(C.ledger.staked), fmt(C.ledger.returned), C.ledger.rounds, C.ledger.errors))
    elseif sub == "reset" then
        local T = C.live[tostring(args[2] or ""):upper()]
        if not T then reply(src, "error", "usage: /cp_tables reset <table id> (an open table)") return end
        C.reset(T, "staff reset by " .. (src == 0 and "the console" or ("player " .. src)))
        reply(src, "success", T.id .. " reset: every chip on it went back to its owner.")
    elseif sub == "pose" then
        local p = cfg.poses[tostring(args[2] or "")]
        local f, u = tonumber(args[3]), tonumber(args[4])
        if not p or not f or not u or math.abs(f) > 1.5 or math.abs(u) > 1.0 then
            reply(src, "error", "usage: /cp_tables pose <chair|stool|stand> <forward m> <up m>  (now: chair "
                .. ("%.2f %.2f, stool %.2f %.2f, stand %.2f %.2f)"):format(cfg.poses.chair.forward, cfg.poses.chair.up,
                cfg.poses.stool.forward, cfg.poses.stool.up, cfg.poses.stand.forward, cfg.poses.stand.up))
            return
        end
        p.forward, p.up = f, u
        reply(src, "success", ("%s seats now anchor %.2f m forward, %.2f m up (sit down again to see it; until a restart -- "
            .. "write it into shared/config.lua to keep it)."):format(args[2], f, u))
    elseif sub == "find" then
        local pid = validPid(src)
        local pos = pid and position(pid)
        if not pos then reply(src, "error", "cp_tables find: in game only") return end
        local best, bd = nil, 1e9
        for _, def in ipairs(D.tables) do
            local d = dist2(pos, def)
            if d < bd and math.abs(pos.z - def.z) < 6 then best, bd = def, d end
        end
        reply(src, "info", best and ("Nearest: %s, %.1f m."):format(describeTable(best), bd) or "No table near you.")
    else
        reply(src, "error", "usage: /cp_tables [status | reset <id> | pose <type> <fwd> <up> | find]")
    end
end, true)

RegisterCommand("cp_chips", function(src, args)
    src = tonumber(src) or 0
    local okP, why = permitted(src, cfg.admin)
    if not okP then reply(src, "error", "cp_chips: admins only (" .. tostring(why) .. ")") return end
    args = args or {}
    local target = validPid(args[1])
    if not target then reply(src, "error", "usage: /cp_chips <player id> [set|add|take <amount>]") return end
    local P = C.player(target)
    if not P.key then reply(src, "error", ("player %d: no identity (not connected?)"):format(target)) return end
    C.wallet.load(P.key, target)
    local op, amount = tostring(args[2] or ""):lower(), tonumber(args[3])
    if op == "" then
        local w = C.wallet.info(P.key)
        reply(src, "info", ("%s (player %d) has %s chips (biggest win %s, %d rounds)."):format(P.name, target, fmt(w.chips),
            fmt(w.best or 0), w.rounds or 0))
        return
    end
    if not amount or amount < 0 or amount ~= math.floor(amount) or amount > cfg.wallet.maxBalance then
        reply(src, "error", "cp_chips: the amount must be a whole number of chips") return
    end
    local by = src == 0 and "console" or ("admin " .. src)
    local bal = C.wallet.adjust(P.key, op, amount, by, target)
    if not bal then reply(src, "error", "cp_chips: set, add or take") return end
    reply(src, "success", ("%s (player %d) now has %s chips."):format(P.name, target, fmt(bal)))
    C.send(target, "cp_games:wallet", C.wallet.info(P.key))
end, true)

AddEventHandler("onResourceStop", function(name)
    if name ~= RESOURCE then return end
    local n, chips = 0, 0
    for _, T in pairs(C.live) do
        if T.escrow > 0 then
            n = n + 1
            chips = chips + T.escrow
            local E = C.engines[T.game]
            if E.refund then pcall(E.refund, T, "resource stop") end
            for k = 1, #T.def.seats do
                local s = T.seats[k]
                if s and (s.escrow or 0) > 0 then C.payout(T, k, s.escrow, s.escrow, "stop refund") end
            end
        end
    end
    for pid, P in pairs(C.players) do
        if P.handle then unpose(pid, P, "resource stop") end
    end
    C.wallet.flushAll("resource stop")
    log("stopped: %d table(s) gave %s chips back to their players; wallets saved", n, fmt(chips))
end)

-- The start line, once every server script has loaded (each game's engine registers itself as its script loads, after
-- this one): the tables, the seats, the cashier's windows and the games that can be played. The deploy kit reads it; a
-- game whose script failed to load is named as MISSING (its tables stay closed: nobody can sit down at them).
CreateThread(function()
    local seats, games, missing, seen, vip = 0, {}, {}, {}, 0
    for _, t in ipairs(D.tables) do
        seats = seats + #t.seats
        if t.vip then vip = vip + 1 end
        if not seen[t.game] then
            seen[t.game] = true
            if C.engines[t.game] then games[#games + 1] = t.game else missing[#missing + 1] = t.game end
        end
    end
    table.sort(games)
    table.sort(missing)
    log("crystal_palace_games %s (tables %s): %d tables (%d for VIP members), %d seats, %d cashier windows; games: %s%s",
        VERSION, tostring(D.build), #D.tables, vip, seats, #D.cashier, #games > 0 and table.concat(games, ", ") or "none",
        #missing > 0 and ("; MISSING (their tables stay closed): " .. table.concat(missing, ", ")) or "")
end)
