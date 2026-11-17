-- Crystal Palace table games (server): ROULETTE (European, a single zero). Every bet of the layout: straight up (35 to
-- 1), split (17), street (11), corner (8), six line (5), the trios and first four, dozens and columns (2), red/black,
-- odd/even, 1-18/19-36 (1). Bets stay open until the croupier spins (the clock starts with the first chip; everyone
-- who bet pressing "Spin" spins sooner); the wheel turns, the ball drops, the dolly marks the number, the layout is paid.
local cfg, R, C = CasinoConfig.roulette, CasinoRules, Casino
local E = {}
C.engines.roulette = E

local function st(T) return T.st end

function E.init(T)
    local s = T.st
    s.phase, s.bets, s.placed, s.ready, s.last, s.results, s.history, s.spins = "idle", {}, {}, {}, {}, {}, {}, 0
    s.shown = {}
end

local function seatTotal(s, n)
    local t = 0
    for _, v in pairs(s.bets[n] or {}) do t = t + v end
    return t
end

local function anyBet(T)
    for n in pairs(st(T).bets) do if T.seats[n] and seatTotal(st(T), n) > 0 then return true end end
    return false
end

local function allReady(T)
    local s, any = st(T), false
    for _, n in ipairs(C.seated(T)) do
        if seatTotal(s, n) <= 0 or not s.ready[n] then return false end
        any = true
    end
    return any
end

local function refundSeat(T, n, why)
    local s = st(T)
    for key, v in pairs(s.bets[n] or {}) do
        if v > 0 then C.payout(T, n, v, v, why .. " " .. key) end
    end
    s.bets[n], s.placed[n], s.ready[n] = nil, nil, nil
end

local function place(T, n, key, amount, label)
    local s = st(T)
    local b = R.rouBet(key)
    if not b then return false, "bad_request" end
    s.bets[n] = s.bets[n] or {}
    local total = (s.bets[n][key] or 0) + amount
    local ok, why, extra = C.checkBet(T, total)
    if not ok then return false, why, extra end
    local okS, whyS = C.stake(T, n, amount, label .. " " .. key)
    if not okS then return false, whyS end
    s.bets[n][key] = total
    s.placed[n] = s.placed[n] or {}
    s.placed[n][#s.placed[n] + 1] = { key = key, amount = amount }
    s.ready[n] = nil
    return true
end

function E.run(T, gen)
    local s = st(T)
    while C.alive(T, gen) do
        s.phase, s.msg, s.results, s.spin = "idle", "Take a seat to play roulette.", {}, nil
        C.timer(T, nil)
        C.dirty(T)
        if C.waitFor(T, gen, 1e12, function() return #C.seated(T) > 0 end, 400) == "gone" then return end
        s.phase, s.msg, s.ready = "betting", "Place your bets.", {}
        C.dirty(T)
        local go = false
        while true do
            if #C.seated(T) == 0 and not anyBet(T) then break end
            if anyBet(T) then
                if not s.deadline then
                    C.timer(T, cfg.betMs)
                    C.dirty(T)
                end
                if C.now() >= s.deadline or allReady(T) then go = true break end
            elseif s.deadline then
                C.timer(T, nil)
                C.dirty(T)
            end
            if not C.sleep(T, gen, 100) then return end
        end
        if go then
            -- no more bets: the spin
            s.spins = s.spins + 1
            local idx = C.rnd(37)                    -- the pocket, 1..37 round the wheel
            local n = R.WHEEL[idx]
            s.spin = { id = s.spins, ms = cfg.spinMs, wheel0 = C.rnd(360) - 1, wheelTurns = 2 + C.rnd(3) * 0.5,
                       ballTurns = 7 + C.rnd(4), dir = (C.rnd(2) == 1) and 1 or -1 }
            s.result, s.shown = nil, {}
            s.phase, s.msg = "spinning", "No more bets."
            C.timer(T, cfg.spinMs)
            local inPlay = {}
            for k = 1, #T.def.seats do
                if T.seats[k] and seatTotal(s, k) > 0 then
                    inPlay[#inPlay + 1] = k
                    s.last[k] = {}
                    for key, v in pairs(s.bets[k]) do s.last[k][key] = v end
                end
            end
            s.spin.n = n                             -- the players' games animate the ball into this pocket
            C.dirty(T)
            C.tlog(T, "spin %d: %d seat(s) in play, the ball will land on %d", s.spins, #inPlay, n)
            if not C.sleep(T, gen, cfg.spinMs) then return end
            s.result = n
            s.history[#s.history + 1] = n
            while #s.history > cfg.history do table.remove(s.history, 1) end
            local lines = {}
            for _, k in ipairs(inPlay) do
                local net, parts = 0, {}
                local keys = {}
                for key in pairs(s.bets[k] or {}) do keys[#keys + 1] = key end
                table.sort(keys)
                local staked, back = 0, 0
                s.shown[k] = {}
                for _, key in ipairs(keys) do
                    local v = s.bets[k][key]
                    local r = R.rouReturn(key, v, n)
                    staked, back = staked + v, back + r
                    if r > 0 then parts[#parts + 1] = ("%s %d -> %d"):format(key, v, r) end
                    s.shown[k][#s.shown[k] + 1] = { key = key, amount = v, back = r }
                end
                C.payout(T, k, staked, back, ("roulette %d"):format(n))
                net = back - staked
                s.results[k] = { net = net, back = back }
                if T.seats[k] then C.wallet.result(T.seats[k].key, net) end
                lines[#lines + 1] = ("seat %d %s: %d on %d spot(s), wins %s; net %+d"):format(k, T.seats[k] and T.seats[k].name or "?",
                    staked, #keys, #parts > 0 and table.concat(parts, ", ") or "none", net)
            end
            C.tlog(T, "spin %d: %d %s", s.spins, n, R.rouColor(n))
            for _, l in ipairs(lines) do C.tlog(T, "  %s", l) end
            s.phase = "settle"
            s.msg = ("%d %s."):format(n, n == 0 and "green" or R.rouColor(n))
            s.bets, s.placed, s.ready = {}, {}, {}
            s.winBets = nil
            C.timer(T, cfg.settleMs)
            T.rounds = T.rounds + 1
            C.ledger.rounds = C.ledger.rounds + 1
            C.dirty(T)
            if not C.sleep(T, gen, cfg.settleMs) then return end
            s.result, s.shown = nil, {}
        end
        C.freeGhosts(T)
    end
end

function E.act(T, n, act, a)
    local s = st(T)
    local open = s.phase == "betting" or s.phase == "idle"
    if act == "bet" then
        if not open then return false, "no_bets" end
        local amount = math.floor(tonumber(a.amount) or 0)
        if amount <= 0 or amount > 1e9 or type(a.key) ~= "string" then return false, "bad_request" end
        local ok, why, extra = place(T, n, a.key, amount, "bet")
        if ok then C.tlog(T, "seat %d (%s) bets %d on %s", n, T.seats[n].name, amount, a.key) end
        return ok, why, extra
    elseif act == "undo" then
        if not open then return false, "no_bets" end
        local list = s.placed[n]
        if not list or #list == 0 then return false, "no_bet" end
        local last = table.remove(list)
        local cur = s.bets[n][last.key] or 0
        local give = math.min(cur, last.amount)
        C.payout(T, n, give, give, "undo " .. last.key)
        s.bets[n][last.key] = cur - give > 0 and (cur - give) or nil
        s.ready[n] = nil
        return true
    elseif act == "clear" then
        if not open then return false, "no_bets" end
        if seatTotal(s, n) <= 0 then return false, "no_bet" end
        refundSeat(T, n, "cleared")
        C.tlog(T, "seat %d clears the bets", n)
        return true
    elseif act == "rebet" or act == "double" then
        if not open then return false, "no_bets" end
        local src
        if act == "rebet" then
            if seatTotal(s, n) > 0 then return false, "cannot", "Clear your bets first." end
            src = s.last[n]
        else
            src = {}
            for k, v in pairs(s.bets[n] or {}) do src[k] = v end
        end
        if not src or next(src) == nil then return false, "no_bet" end
        local need = 0
        for _, v in pairs(src) do need = need + v end
        if C.wallet.peek(T.seats[n].key) < need then return false, "no_chips" end
        local keys = {}
        for k in pairs(src) do keys[#keys + 1] = k end
        table.sort(keys)
        local done = 0
        for _, k in ipairs(keys) do
            if place(T, n, k, src[k], act) then done = done + src[k] end
        end
        C.tlog(T, "seat %d %s: %d", n, act, done)
        return done > 0, done > 0 and nil or "too_big"
    elseif act == "spin" or act == "ready" then
        if s.phase ~= "betting" then return false, "cannot" end
        if seatTotal(s, n) <= 0 then return false, "no_bet" end
        s.ready[n] = true
        return true
    end
    return false, "bad_request"
end

function E.onLeave(T, n, why)
    local s = st(T)
    if s.phase == "betting" or s.phase == "idle" then
        refundSeat(T, n, "left: bets back")
        return true
    end
    if seatTotal(s, n) > 0 then return false end
    return true
end

function E.onFree(T, n)
    local s = st(T)
    s.bets[n], s.placed[n], s.last[n], s.ready[n], s.results[n] = nil, nil, nil, nil, nil
end

function E.view(T, pid)
    local s = st(T)
    local v = C.baseView(T, pid)
    for n, sv in ipairs(v.seats) do
        local bets, total = {}, 0
        if s.phase == "settle" and s.shown and s.shown[n] then
            for _, b in ipairs(s.shown[n]) do
                bets[#bets + 1] = { key = b.key, amount = b.amount, back = b.back }
                total = total + b.amount
            end
        end
        for key, amount in pairs(s.bets[n] or {}) do
            bets[#bets + 1] = { key = key, amount = amount }
            total = total + amount
        end
        table.sort(bets, function(x, y) return x.key < y.key end)
        sv.bets, sv.total = bets, total
        sv.ready = s.ready[n] == true
        if s.results[n] then sv.net, sv.back = s.results[n].net, s.results[n].back end
    end
    if s.spin and (s.phase == "spinning" or s.phase == "settle") then
        v.spin = { id = s.spin.id, n = s.spin.n, ms = s.spin.ms, wheel0 = s.spin.wheel0, wheelTurns = s.spin.wheelTurns,
                   ballTurns = s.spin.ballTurns, dir = s.spin.dir, done = s.phase == "settle" }
    end
    v.result = s.result
    v.history = s.history
    if v.you.seat then
        local last = s.last[v.you.seat]
        v.you.hasLast = last ~= nil and next(last) ~= nil
    end
    return v
end
