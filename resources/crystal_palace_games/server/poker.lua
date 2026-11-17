-- Crystal Palace table games (server): TEXAS HOLD'EM, no limit, up to seven players. Sit down with a buy-in of 20 to
-- 100 big blinds (casino chips from the wallet onto the table; standing up takes the stack back). The button moves
-- every hand, the blinds are posted (heads up: the button posts the small blind and acts first before the flop), two
-- hole cards each, betting before the flop, on the flop, the turn and the river, then the showdown: the best five of
-- seven cards, side pots for every all-in, split pots with the odd chip to the first seat left of the button.
-- Raises: at least the last raise (the big blind to open); an all-in for less does not reopen the betting to players
-- who already acted. A player whose turn clock runs out checks or folds; twice in a row sits them out.
local cfg, R, C = CasinoConfig.poker, CasinoRules, Casino
local E = {}
C.engines.poker = E

local function st(T) return T.st end
local function blinds(T) return T.def.limits[1], T.def.limits[2] end

local function newPs(stack)
    return { stack = stack or 0, bet = 0, committed = 0, folded = false, allin = false, out = false, cards = {},
             acted = false, capped = false, shown = false, inHand = false, missed = 0, timeouts = 0 }
end

function E.init(T)
    local s = T.st
    s.phase, s.ps, s.board, s.handNo, s.history = "idle", {}, {}, 0, {}
    -- after a reset the seats are still taken, their stacks went back to their wallets: a new buy-in each
    for n = 1, #T.def.seats do
        if T.seats[n] then
            s.ps[n] = newPs(0)
            s.ps[n].out = true
        end
    end
end

local function buyLimits(T)
    local _, bb = blinds(T)
    return cfg.buyInMin * bb, cfg.buyInMax * bb
end

-- seat order helpers: `list` is the hand's seats in table order (clockwise)
local function nextIn(list, after)
    if #list == 0 then return nil end
    if after == nil then return list[1] end
    for _, n in ipairs(list) do if n > after then return n end end
    return list[1]
end

local function orderFrom(list, first)
    local out, i0 = {}, 1
    for i, n in ipairs(list) do if n == first then i0 = i end end
    for k = 0, #list - 1 do out[#out + 1] = list[(i0 - 1 + k) % #list + 1] end
    return out
end

local function draw(T)
    local s = st(T)
    local c = s.deck[s.dpos]
    s.dpos = s.dpos + 1
    return c
end

local function live(T)
    local out = {}
    for n = 1, #T.def.seats do
        local p = st(T).ps[n]
        if p and p.inHand and not p.folded then out[#out + 1] = n end
    end
    return out
end

local function canActList(T)
    local out = {}
    for _, n in ipairs(live(T)) do
        if not st(T).ps[n].allin then out[#out + 1] = n end
    end
    return out
end

local function commit(T, n, amount)
    local p = st(T).ps[n]
    amount = math.min(amount, p.stack)
    p.stack = p.stack - amount
    p.bet = p.bet + amount
    p.committed = p.committed + amount
    if p.stack == 0 then p.allin = true end
    return amount
end

local function potTotal(T)
    local t = 0
    for _, p in pairs(st(T).ps) do t = t + (p.committed or 0) end
    return t
end

local function actionText(kind, amount)
    if kind == "fold" then return "Fold" end
    if kind == "check" then return "Check" end
    if kind == "call" then return "Call " .. C.fmt(amount) end
    if kind == "bet" then return "Bet " .. C.fmt(amount) end
    if kind == "raise" then return "Raise to " .. C.fmt(amount) end
    if kind == "allin" then return "All-in " .. C.fmt(amount) end
    return kind
end

--- Apply one action of seat n (validated). Returns true, or false and a reason.
local function apply(T, n, kind, to)
    local s = st(T)
    local p = s.ps[n]
    local toCall = s.current - p.bet
    if kind == "fold" then
        p.folded = true
        p.last = "Fold"
    elseif kind == "check" then
        if toCall > 0 then return false, "cannot", "You cannot check: call or fold." end
        p.last = "Check"
    elseif kind == "call" then
        if toCall <= 0 then return apply(T, n, "check") end
        local put = commit(T, n, toCall)
        p.last = p.allin and actionText("allin", p.bet) or actionText("call", put)
    elseif kind == "raise" or kind == "bet" or kind == "allin" then
        local maxTo = p.bet + p.stack
        if kind == "allin" then to = maxTo end
        to = math.floor(tonumber(to) or 0)
        if to > maxTo then return false, "no_chips" end
        if to <= s.current then
            if kind == "allin" then return apply(T, n, "call") end
            return false, "too_small", ("Raise to more than %s."):format(C.fmt(s.current))
        end
        if p.capped then return false, "cannot", "The betting was not reopened: call or fold." end
        local size = to - s.current
        local allIn = to == maxTo
        if size < s.minRaise and not allIn then
            return false, "too_small", ("The minimum is %s."):format(C.fmt(s.current + s.minRaise))
        end
        local was = s.current
        commit(T, n, to - p.bet)
        s.current = to
        local full = size >= s.minRaise
        if full then s.minRaise = size end
        for _, k in ipairs(live(T)) do
            local q = s.ps[k]
            if k ~= n and not q.allin then
                -- a full raise reopens the betting; a short all-in only asks the others to call it
                q.capped = (not full) and q.acted
                q.acted = false
            end
        end
        p.last = allIn and actionText("allin", to) or actionText(was == 0 and "bet" or "raise", to)
    else
        return false, "bad_request"
    end
    p.acted = true
    return true
end

local function bettingRound(T, gen, seats, first)
    local s = st(T)
    for _, n in ipairs(seats) do
        local p = s.ps[n]
        p.acted, p.capped = false, false
    end
    local actor = first
    while true do
        if #live(T) <= 1 then return "won" end
        local need = {}
        for _, n in ipairs(canActList(T)) do
            local p = s.ps[n]
            if not p.acted or p.bet < s.current then need[n] = true end
        end
        if next(need) == nil then return "done" end
        -- one player left to act who already matches the bet and nobody else can act: nothing to decide
        local n = actor
        for _ = 1, #seats + 1 do
            if need[n] then break end
            n = nextIn(seats, n)
        end
        if not need[n] then return "done" end
        local p = s.ps[n]
        s.toAct, s.pending = n, nil
        local seat = T.seats[n]
        s.msg = ("%s to act."):format(seat and seat.name or ("Seat " .. n))
        C.timer(T, cfg.turnMs)
        C.dirty(T)
        local r = C.waitFor(T, gen, cfg.turnMs, function()
            return s.pending ~= nil or not T.seats[n] or T.seats[n].ghost == true
        end)
        if r == "gone" then return "gone" end
        local kind, to = "fold", nil
        if s.pending then
            kind, to = s.pending.kind, s.pending.to
            p.timeouts = 0
        elseif T.seats[n] and not T.seats[n].ghost then
            kind = (s.current - p.bet <= 0) and "check" or "fold"
            p.timeouts = p.timeouts + 1
            C.tlog(T, "hand %d: seat %d's clock ran out -- %s", s.handNo, n, kind)
            if p.timeouts >= 2 then
                p.wantOut = true
                C.toast(seat.pid, "You were sitting out: your clock ran out twice. Press I'm back to play again.", "info")
            end
        end
        s.pending = nil
        local ok, why = apply(T, n, kind, to)
        if not ok then
            -- (E.act checked it; the state moved on meanwhile) -- a fold is always possible
            C.tlog(T, "hand %d: seat %d's %s no longer fits (%s): fold", s.handNo, n, kind, tostring(why))
            apply(T, n, "fold")
        end
        C.tlog(T, "hand %d: seat %d %s -- pot %d, stack %d", s.handNo, n, p.last, potTotal(T), p.stack)
        C.dirty(T)
        actor = nextIn(seats, n)
        if not C.sleep(T, gen, 250) then return "gone" end
    end
end

local function collect(T)
    for _, p in pairs(st(T).ps) do
        p.bet = 0
        if p.inHand and not p.folded and not p.allin then p.last = nil end
    end
    st(T).current = 0
end

local function award(T)
    local s = st(T)
    local L = live(T)
    local contrib, liveSet = {}, {}
    for n, p in pairs(s.ps) do
        if p.inHand and p.committed > 0 then contrib[n] = p.committed end
    end
    for _, n in ipairs(L) do liveSet[n] = true end
    local showdown = #L > 1
    if showdown then
        for _, n in ipairs(L) do
            local p = s.ps[n]
            local all = { p.cards[1], p.cards[2] }
            for _, c in ipairs(s.board) do all[#all + 1] = c end
            p.score, p.best = R.best(all)
            p.hand = R.describe(p.score)
            p.shown = true
        end
    end
    s.pots = {}
    s.winners = {}
    if #L == 0 then
        -- everyone left the table in the middle of the hand: nobody wins, each gets back what they put in
        for n, p in pairs(s.ps) do
            if p.inHand then
                p.stack = p.stack + p.committed
                p.committed = 0
                if T.seats[n] then T.seats[n].escrow = p.stack end
            end
        end
        return { "everyone left: every bet went back" }, false
    end
    local pots = R.sidePots(contrib, liveSet)
    local order = {}
    -- the odd chip: the first winner left of the button
    for k = 1, #T.def.seats do order[#order + 1] = (s.button + k - 1) % #T.def.seats + 1 end
    local texts = {}
    for i, pot in ipairs(pots) do
        local winners = {}
        if showdown then
            local best
            for _, n in ipairs(pot.eligible) do
                local sc = s.ps[n].score
                local c = best and R.compare(sc, best) or 1
                if c > 0 then best, winners = sc, { n } elseif c == 0 then winners[#winners + 1] = n end
            end
        else
            winners = { pot.eligible[1] or L[1] }
        end
        if #winners == 0 then winners = { L[1] } end
        local share = pot.amount // #winners
        local rest = pot.amount - share * #winners
        local byOrder = {}
        for _, n in ipairs(order) do for _, w in ipairs(winners) do if w == n then byOrder[#byOrder + 1] = n end end end
        for j, n in ipairs(byOrder) do
            local amount = share + ((j <= rest) and 1 or 0)
            s.ps[n].stack = s.ps[n].stack + amount
            s.ps[n].won = (s.ps[n].won or 0) + amount
            s.winners[n] = (s.winners[n] or 0) + amount
        end
        s.pots[i] = { amount = pot.amount, winners = byOrder }
        local names = {}
        for _, n in ipairs(byOrder) do names[#names + 1] = ("seat %d (%s)"):format(n, s.ps[n].hand or "uncontested") end
        texts[#texts + 1] = ("%s pot %d -> %s"):format(i == 1 and "main" or ("side " .. (i - 1)), pot.amount, table.concat(names, ", "))
    end
    -- every chip of the hand changed hands: each seat's chips on the table are its stack now
    local net = {}
    for n, p in pairs(s.ps) do
        if p.inHand then
            net[n] = (p.won or 0) - p.committed
            p.committed = 0
            if T.seats[n] then T.seats[n].escrow = p.stack end
        end
    end
    for n, d in pairs(net) do if T.seats[n] then C.wallet.result(T.seats[n].key, d) end end
    return texts, showdown
end

local function playHand(T, gen, seats)
    local s = st(T)
    local sb, bb = blinds(T)
    for _, p in pairs(s.ps) do
        p.bet, p.committed, p.folded, p.allin, p.cards, p.acted, p.capped, p.shown = 0, 0, false, false, {}, false, false, false
        p.last, p.won, p.hand, p.inHand, p.score, p.best = nil, nil, nil, false, nil, nil
    end
    for _, n in ipairs(seats) do s.ps[n].inHand = true end
    s.board, s.pots, s.winners, s.current, s.minRaise, s.toAct = {}, nil, nil, 0, bb, nil
    s.handNo = s.handNo + 1
    s.button = nextIn(seats, s.button)
    if #seats == 2 then
        s.sbSeat, s.bbSeat = s.button, nextIn(seats, s.button)
    else
        s.sbSeat = nextIn(seats, s.button)
        s.bbSeat = nextIn(seats, s.sbSeat)
    end
    s.deck, s.dpos = R.shoe(1, C.rnd), 1
    local names = {}
    for _, n in ipairs(seats) do names[#names + 1] = ("%d:%s %d"):format(n, T.seats[n].name, s.ps[n].stack) end
    C.tlog(T, "hand %d: button seat %d, blinds %d/%d (seats %d/%d); %s", s.handNo, s.button, sb, bb, s.sbSeat, s.bbSeat,
        table.concat(names, ", "))
    local put = commit(T, s.sbSeat, sb)
    s.ps[s.sbSeat].last = "Small blind " .. C.fmt(put)
    put = commit(T, s.bbSeat, bb)
    s.ps[s.bbSeat].last = "Big blind " .. C.fmt(put)
    s.current = math.max(s.ps[s.sbSeat].bet, s.ps[s.bbSeat].bet, bb)
    s.phase, s.msg = "preflop", "Dealing."
    C.timer(T, nil)
    C.dirty(T)
    local order = orderFrom(seats, nextIn(seats, s.button))
    for round = 1, 2 do
        for _, n in ipairs(order) do
            s.ps[n].cards[round] = draw(T)
            C.dirty(T)
            if not C.sleep(T, gen, cfg.dealStepMs) then return "gone" end
        end
    end
    local r = bettingRound(T, gen, seats, nextIn(seats, s.bbSeat))
    if r == "gone" then return "gone" end
    local streets = { { "flop", 3 }, { "turn", 1 }, { "river", 1 } }
    for _, street in ipairs(streets) do
        if #live(T) <= 1 then break end
        collect(T)
        s.toAct = nil
        C.timer(T, nil)
        s.phase = street[1]
        s.dpos = s.dpos + 1      -- burn
        for _ = 1, street[2] do
            s.board[#s.board + 1] = draw(T)
            C.dirty(T)
            if not C.sleep(T, gen, cfg.dealStepMs) then return "gone" end
        end
        C.tlog(T, "hand %d: %s %s", s.handNo, street[1], table.concat(s.board, " "))
        if #canActList(T) >= 2 then
            s.minRaise = bb
            local first = nextIn(canActList(T), s.button)
            r = bettingRound(T, gen, seats, first)
            if r == "gone" then return "gone" end
        else
            -- everyone else is all in: the cards are turned up and the board runs out
            for _, n in ipairs(live(T)) do s.ps[n].shown = true end
            s.msg = "All in."
            C.timer(T, nil)
            C.dirty(T)
            if not C.sleep(T, gen, cfg.streetMs) then return "gone" end
        end
    end
    collect(T)
    s.toAct = nil
    C.timer(T, nil)
    local texts, showdown = award(T)
    s.phase = "showdown"
    local winners = {}
    for n, amount in pairs(s.winners) do
        winners[#winners + 1] = ("%s wins %s%s"):format(T.seats[n] and T.seats[n].name or ("Seat " .. n), C.fmt(amount),
            (showdown and s.ps[n].hand) and (" with " .. s.ps[n].hand:lower()) or "")
    end
    table.sort(winners)
    s.msg = table.concat(winners, "; ") .. "."
    s.history[#s.history + 1] = { hand = s.handNo, text = s.msg, board = { table.unpack(s.board) } }
    while #s.history > cfg.history do table.remove(s.history, 1) end
    C.tlog(T, "hand %d: board %s; %s", s.handNo, #s.board > 0 and table.concat(s.board, " ") or "-", table.concat(texts, "; "))
    for _, n in ipairs(seats) do
        local p = s.ps[n]
        if p.shown or p.won then
            C.tlog(T, "  seat %d %s: %s %s%s, stack %d", n, T.seats[n] and T.seats[n].name or "?", p.cards[1] or "?", p.cards[2] or "?",
                p.hand and (" (" .. p.hand .. ")") or "", p.stack)
        end
    end
    T.rounds = T.rounds + 1
    C.ledger.rounds = C.ledger.rounds + 1
    C.timer(T, cfg.showdownMs)
    C.dirty(T)
    if not C.sleep(T, gen, cfg.showdownMs) then return "gone" end
    return "done"
end

local function afterHand(T)
    local s = st(T)
    for n = 1, #T.def.seats do
        local p, seat = s.ps[n], T.seats[n]
        if p and seat then
            p.inHand = false
            if seat.ghost then
                if p.stack > 0 then C.cashOut(T, n, p.stack, "left during a hand") end
                p.stack = 0
            else
                if p.wantOut ~= nil then
                    p.out = p.wantOut
                    p.wantOut = nil
                end
                if p.stack <= 0 and not p.out then
                    p.out = true
                    C.toast(seat.pid, "You are out of chips at this table: buy in again or stand up.", "info")
                end
                if p.out then
                    p.missed = p.missed + 1
                    if p.missed > cfg.sitOutHands then
                        C.tlog(T, "seat %d (%s) sat out %d hands: stood up", n, seat.name, p.missed - 1)
                        C.stand(seat.pid, "sat out too long")
                    end
                else
                    p.missed = 0
                end
            end
        end
    end
    C.freeGhosts(T)
end

function E.run(T, gen)
    local s = st(T)
    local function ready()
        local list = {}
        for n = 1, #T.def.seats do
            local p, seat = s.ps[n], T.seats[n]
            if seat and not seat.ghost and p and p.stack > 0 and not p.out then list[#list + 1] = n end
        end
        return list
    end
    while C.alive(T, gen) do
        if #ready() < 2 then
            s.phase, s.toAct = "idle", nil
            s.msg = #C.seated(T) == 0 and "Take a seat to play Texas hold'em." or "Waiting for another player."
            C.timer(T, nil)
            C.dirty(T)
            if C.waitFor(T, gen, 1e12, function() return #ready() >= 2 end, 400) == "gone" then return end
        end
        s.phase, s.msg = "between", "The next hand starts soon."
        C.timer(T, cfg.betweenMs)
        C.dirty(T)
        if not C.sleep(T, gen, cfg.betweenMs) then return end
        local seats = ready()
        if #seats >= 2 then
            if playHand(T, gen, seats) == "gone" then return end
            afterHand(T)
        end
    end
end

-- ------------------------------------------------------------------ sitting down and the players' asks
function E.onSit(T, n, args)
    local s = st(T)
    local lo, hi = buyLimits(T)
    local _, bb = blinds(T)
    local want = math.floor(tonumber(args.buyin) or cfg.buyInDefault * bb)
    want = math.max(lo, math.min(hi, want))
    local have = C.wallet.peek(T.seats[n].key)
    if have < lo then return false, "no_chips", ("This table needs at least %s chips to sit down."):format(C.fmt(lo)) end
    if want > have then want = have end
    local ok, why = C.buyIn(T, n, want)
    if not ok then return false, why end
    s.ps[n] = newPs(want)
    C.tlog(T, "seat %d buys in for %d", n, want)
    return true
end

function E.act(T, n, act, a)
    local s = st(T)
    local p = s.ps[n]
    if not p then return false, "not_seated" end
    if act == "fold" or act == "check" or act == "call" or act == "raise" or act == "bet" or act == "allin" then
        if s.toAct ~= n or s.pending or not p.inHand or p.folded then return false, "not_your_turn" end
        -- check it now (a refusal reaches the player at once); the round applies it
        local toCall = s.current - p.bet
        if act == "check" and toCall > 0 then return false, "cannot", "You cannot check: call or fold." end
        if act == "raise" or act == "bet" then
            local to = math.floor(tonumber(a.to) or 0)
            local maxTo = p.bet + p.stack
            if to > maxTo then return false, "no_chips" end
            if p.capped then return false, "cannot", "The betting was not reopened: call or fold." end
            if to <= s.current then return false, "too_small", ("Raise to more than %s."):format(C.fmt(s.current)) end
            if to - s.current < s.minRaise and to ~= maxTo then
                return false, "too_small", ("The minimum is %s."):format(C.fmt(s.current + s.minRaise))
            end
            s.pending = { kind = "raise", to = to }
            return true
        end
        s.pending = { kind = act }
        return true
    elseif act == "sitout" then
        local on = a.on ~= false
        if not on and p.stack <= 0 then return false, "no_chips", "Buy in first." end
        if p.inHand then p.wantOut = on else p.out = on; p.missed = 0; p.timeouts = 0 end
        C.tlog(T, "seat %d %s", n, on and "sits out" or "is back")
        return true
    elseif act == "topup" or act == "buyin" then
        if p.inHand and s.phase ~= "showdown" and s.phase ~= "between" and s.phase ~= "idle" then
            return false, "cannot", "Between hands."
        end
        local _, hi = buyLimits(T)
        local lo = buyLimits(T)
        local amount = math.floor(tonumber(a.amount) or 0)
        if amount <= 0 then amount = hi - p.stack end
        if p.stack + amount > hi then amount = hi - p.stack end
        if amount <= 0 then return false, "too_big", ("Your stack is at the table maximum (%s)."):format(C.fmt(hi)) end
        if p.stack + amount < lo and p.stack == 0 then return false, "too_small", ("The minimum buy-in is %s."):format(C.fmt(lo)) end
        local ok, why = C.buyIn(T, n, amount)
        if not ok then return false, why end
        p.stack = p.stack + amount
        p.out, p.missed = false, 0
        C.tlog(T, "seat %d tops up %d (stack %d)", n, amount, p.stack)
        return true
    end
    return false, "bad_request"
end

function E.onLeave(T, n, why)
    local s = st(T)
    local p = s.ps[n]
    if not p then return true end
    if p.inHand and s.phase ~= "between" and s.phase ~= "idle" then
        if not p.folded then
            if s.toAct == n and not s.pending then s.pending = { kind = "fold" } else p.folded = true; p.last = "Fold" end
        end
        return false          -- the chips in the pot stay; the stack goes back after the hand
    end
    if p.stack > 0 then C.cashOut(T, n, p.stack, why) end
    p.stack = 0
    s.ps[n] = nil
    return true
end

function E.onFree(T, n)
    st(T).ps[n] = nil
end

function E.view(T, pid)
    local s = st(T)
    local v = C.baseView(T, pid)
    local sb, bb = blinds(T)
    local me = v.you.seat
    for n, sv in ipairs(v.seats) do
        local p = s.ps[n]
        if p and not sv.empty then
            sv.stack, sv.bet, sv.folded, sv.allin, sv.out, sv.inHand = p.stack, p.bet, p.folded, p.allin, p.out, p.inHand
            sv.last, sv.won, sv.toAct = p.last, s.phase == "showdown" and p.won or nil, s.toAct == n
            if p.inHand and #p.cards > 0 and not p.folded then
                if n == me or p.shown then
                    sv.cards = { p.cards[1], p.cards[2] }
                else
                    sv.cards = { "??", "??" }
                end
            elseif n == me and #p.cards > 0 then
                sv.cards = { p.cards[1], p.cards[2] }
                sv.mucked = true
            end
            sv.shown = p.shown == true
            if p.shown then sv.hand = p.hand end
            if s.winners and s.winners[n] then sv.winner = true end
        end
    end
    v.button, v.sbSeat, v.bbSeat = s.button, s.sbSeat, s.bbSeat
    v.blinds = { sb, bb }
    v.board = { table.unpack(s.board or {}) }
    v.pot = potTotal(T)
    v.current, v.minRaise, v.toAct, v.handNo = s.current, s.minRaise, s.toAct, s.handNo
    v.pots = s.pots
    v.history = s.history
    local lo, hi = buyLimits(T)
    v.you.buyMin, v.you.buyMax = lo, hi
    if me and s.ps[me] then
        local p = s.ps[me]
        v.you.stack, v.you.out, v.you.inHand = p.stack, p.out, p.inHand
        v.you.wantOut = p.wantOut
        if s.toAct == me and p.inHand and not p.folded then
            local toCall = math.max(0, s.current - p.bet)
            local maxTo = p.bet + p.stack
            v.you.turn = { toCall = math.min(toCall, p.stack), canCheck = toCall <= 0, minTo = math.min(maxTo, s.current + s.minRaise),
                           maxTo = maxTo, canRaise = (not p.capped) and maxTo > s.current, pot = potTotal(T), bet = p.bet,
                           current = s.current }
        end
        v.you.canTopUp = (not p.inHand or s.phase == "showdown" or s.phase == "between" or s.phase == "idle") and p.stack < hi
    end
    return v
end
