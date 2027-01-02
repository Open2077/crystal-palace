-- Crystal Palace table games (server): BLACKJACK. Six decks from a shoe (a fresh shoe once three quarters are dealt),
-- the dealer stands on all 17s, blackjack pays 3 to 2, double down on any first two cards (and after a split), split
-- pairs up to four hands (split aces take one card each), insurance against a dealer's ace pays 2 to 1. The dealer
-- peeks under an ace or a ten: a dealer blackjack ends the round before anyone acts.
--
-- A round: bets (the clock starts with the first chip; "Deal" when everyone who bet is ready), two cards each and the
-- dealer's up card and hole card, insurance when the dealer shows an ace, each hand in turn (a turn clock: standing
-- when it runs out), the dealer's hand, the payouts.
local cfg, R, C = CasinoConfig.blackjack, CasinoRules, Casino
local fmt = C.fmt
local E = {}
C.engines.blackjack = E

local function st(T) return T.st end

function E.init(T)
    local s = T.st
    s.phase, s.bets, s.ready, s.hands, s.ins, s.results, s.lastBet = "idle", {}, {}, {}, {}, {}, s.lastBet or {}
    s.dealer = { cards = {}, shown = false }
    s.shoe, s.pos = T.shoe or nil, T.shoePos or 1
end

local function newShoe(T)
    local s = st(T)
    s.shoe = R.shoe(cfg.decks, C.rnd)
    s.pos = 1
    s.cut = math.floor(#s.shoe * cfg.penetration)
    C.tlog(T, "a fresh %d-deck shoe (cut card at %d of %d)", cfg.decks, s.cut, #s.shoe)
end

local function draw(T)
    local s = st(T)
    if not s.shoe or s.pos > #s.shoe then newShoe(T) end
    local c = s.shoe[s.pos]
    s.pos = s.pos + 1
    return c
end

local function handText(cards)
    local t, soft = R.bjTotal(cards)
    return ("%s (%s%d)"):format(table.concat(cards, " "), soft and "soft " or "", t)
end

local function anyBet(T)
    for n, b in pairs(st(T).bets) do if b > 0 and T.seats[n] then return true end end
    return false
end

--- Everyone who sits and has bet is ready, and nobody seated is still without a bet.
local function allReady(T)
    local s, any = st(T), false
    for _, n in ipairs(C.seated(T)) do
        if (s.bets[n] or 0) <= 0 or not s.ready[n] then return false end
        any = true
    end
    return any
end

local function players(T)
    local out = {}
    for n = 1, #T.def.seats do
        if st(T).hands[n] and #st(T).hands[n] > 0 then out[#out + 1] = n end
    end
    return out
end

-- ------------------------------------------------------------------ the round
local function betting(T, gen)
    local s = st(T)
    s.phase, s.msg, s.ready, s.results = "betting", "Place your bets.", {}, {}
    C.timer(T, nil)
    C.dirty(T)
    while true do
        if #C.seated(T) == 0 and not anyBet(T) then return "empty" end
        if anyBet(T) then
            if not s.deadline then
                C.timer(T, cfg.betMs)
                s.msg = "Bets close soon."
                C.dirty(T)
            end
            if C.now() >= s.deadline or allReady(T) then return "deal" end
        elseif s.deadline then
            C.timer(T, nil)
            s.msg = "Place your bets."
            C.dirty(T)
        end
        if not C.sleep(T, gen, 100) then return "gone" end
    end
end

local function dealTo(T, gen, n, h)
    local c = draw(T)
    local hand = st(T).hands[n][h]
    hand.cards[#hand.cards + 1] = c
    C.dirty(T)
    return C.sleep(T, gen, cfg.dealStepMs), c
end

local function dealerCard(T, gen)
    local c = draw(T)
    local d = st(T).dealer
    d.cards[#d.cards + 1] = c
    C.dirty(T)
    return C.sleep(T, gen, cfg.dealStepMs), c
end

local function settle(T, gen)
    local s = st(T)
    local d = s.dealer
    local dt = R.bjTotal(d.cards)
    local dbj = R.bjIsBlackjack(d.cards)
    local dbust = dt > 21
    local lines = {}
    for _, n in ipairs(players(T)) do
        local seat = T.seats[n]
        local net, parts = 0, {}
        for h, hand in ipairs(s.hands[n]) do
            local t = R.bjTotal(hand.cards)
            local natural = R.bjIsBlackjack(hand.cards) and not hand.split
            local back, res
            if hand.surrendered then
                back, res = 0, "lose"
            elseif t > 21 then
                back, res = 0, "bust"
            elseif dbj then
                if natural then back, res = hand.bet, "push" else back, res = 0, "lose" end
            elseif natural then
                back, res = hand.bet + (hand.bet * cfg.blackjackPays[1]) // cfg.blackjackPays[2], "blackjack"
            elseif dbust or t > dt then
                back, res = hand.bet * 2, "win"
            elseif t == dt then
                back, res = hand.bet, "push"
            else
                back, res = 0, "lose"
            end
            hand.result, hand.back = res, back
            C.payout(T, n, hand.bet, back, ("blackjack hand %d %s"):format(h, res))
            net = net + back - hand.bet
            parts[#parts + 1] = ("hand %d %s bet %d %s -> %d"):format(h, handText(hand.cards), hand.bet, res, back)
        end
        local ins = s.ins[n]
        if type(ins) == "number" and ins > 0 and not s.insSettled then
            local back = dbj and ins * 3 or 0
            C.payout(T, n, ins, back, "insurance " .. (dbj and "wins" or "loses"))
            net = net + back - ins
            parts[#parts + 1] = ("insurance %d -> %d"):format(ins, back)
        end
        s.results[n] = { net = net }
        if seat then C.wallet.result(seat.key, net) end
        lines[#lines + 1] = ("seat %d %s: %s; net %+d"):format(n, seat and seat.name or "?", table.concat(parts, ", "), net)
    end
    C.tlog(T, "round %d settled: dealer %s%s", T.rounds + 1, handText(d.cards), dbj and " BLACKJACK" or (dbust and " BUST" or ""))
    for _, l in ipairs(lines) do C.tlog(T, "  %s", l) end
    s.phase = "settle"
    s.msg = dbj and "Dealer has blackjack." or (dbust and ("Dealer busts with %d."):format(dt) or ("Dealer has %d."):format(dt))
    s.turn = nil
    C.timer(T, cfg.settleMs)
    C.dirty(T)
    T.rounds = T.rounds + 1
    C.ledger.rounds = C.ledger.rounds + 1
    return C.sleep(T, gen, cfg.settleMs)
end

local function canDouble(T, n, hand)
    if #hand.cards ~= 2 or hand.done or hand.doubled then return false end
    if hand.split and not cfg.doubleAfterSplit then return false end
    if hand.aces then return false end
    return C.wallet.peek(T.seats[n] and T.seats[n].key) >= hand.bet
end

local function canSplit(T, n, hand)
    if #hand.cards ~= 2 or hand.done then return false end
    if #st(T).hands[n] >= cfg.maxHands then return false end
    if R.bjCardValue(hand.cards[1]) ~= R.bjCardValue(hand.cards[2]) then return false end
    if hand.aces and not cfg.resplitAces then return false end
    return C.wallet.peek(T.seats[n] and T.seats[n].key) >= hand.bet
end

-- one player's hands, in turn
local function playSeat(T, gen, n)
    local s = st(T)
    local h = 1
    while s.hands[n] and h <= #s.hands[n] do
        local hand = s.hands[n][h]
        if hand.split and #hand.cards == 1 then
            local alive = dealTo(T, gen, n, h)
            if not alive then return false end
            if hand.aces then hand.done = true end
        end
        while not hand.done do
            local t = R.bjTotal(hand.cards)
            if t >= 21 or (R.bjIsBlackjack(hand.cards) and not hand.split) then
                hand.done = true
                break
            end
            local seat = T.seats[n]
            if not seat or seat.ghost then
                hand.done = true
                C.tlog(T, "seat %d hand %d stands (the player left)", n, h)
                break
            end
            s.phase, s.turn = "players", { seat = n, hand = h }
            -- (a move pressed while the last card still slid in counts: it was made for this hand as it lies now)
            local q = s.pending
            if q and not (q.seat == n and q.hand == h and q.cards == #hand.cards) then s.pending = nil end
            local tt, soft = R.bjTotal(hand.cards)
            s.msg = ("%s to play%s: %s%d."):format(seat.name, #s.hands[n] > 1 and (" hand " .. h) or "", soft and "soft " or "", tt)
            C.timer(T, cfg.turnMs)
            C.dirty(T)
            local r = C.waitFor(T, gen, cfg.turnMs, function() return s.pending ~= nil or not T.seats[n] or T.seats[n].ghost end)
            if r == "gone" then return false end
            local act = s.pending and s.pending.act or "stand"
            if r == "timeout" then C.tlog(T, "seat %d hand %d: the turn clock ran out -- stands", n, h) end
            s.pending = nil
            if act == "hit" then
                C.tlog(T, "seat %d hand %d hits on %s", n, h, handText(hand.cards))
                local alive, c = dealTo(T, gen, n, h)
                if not alive then return false end
                if R.bjTotal(hand.cards) > 21 then
                    hand.done = true
                    C.tlog(T, "seat %d hand %d busts with %s", n, h, handText(hand.cards))
                end
            elseif act == "double" then
                -- the extra stake was taken by E.act
                hand.doubled = true
                C.tlog(T, "seat %d hand %d doubles to %d on %s", n, h, hand.bet, handText(hand.cards))
                local alive = dealTo(T, gen, n, h)
                if not alive then return false end
                hand.done = true
            elseif act == "split" then
                -- the extra stake was taken by E.act; the new hand gets the second card
                local second = table.remove(hand.cards, 2)
                local aces = second:sub(1, 1) == "A"
                local new = { cards = { second }, bet = hand.bet, split = true, aces = aces }
                table.insert(s.hands[n], h + 1, new)
                hand.split, hand.aces = true, aces
                C.tlog(T, "seat %d splits hand %d (%s) -- %d hands", n, h, second, #s.hands[n])
                C.dirty(T)
                if not C.sleep(T, gen, cfg.dealStepMs) then return false end
                local alive = dealTo(T, gen, n, h)
                if not alive then return false end
                if aces then hand.done = true end
            else
                hand.done = true
                C.tlog(T, "seat %d hand %d stands on %s", n, h, handText(hand.cards))
            end
        end
        h = h + 1
    end
    return true
end

function E.run(T, gen)
    local s = st(T)
    while C.alive(T, gen) do
        s.phase, s.msg, s.turn, s.hands, s.ins, s.dealer, s.insSettled = "idle", "Take a seat to play blackjack.", nil, {}, {}, { cards = {} }, nil
        C.timer(T, nil)
        C.dirty(T)
        if C.waitFor(T, gen, 1e12, function() return #C.seated(T) > 0 end, 400) == "gone" then return end
        local b = betting(T, gen)
        if b == "gone" then return end
        if b == "deal" then
            -- the bets become hands; a seat whose player left meanwhile got its bet back (E.onLeave)
            local any = false
            for n = 1, #T.def.seats do
                local bet = s.bets[n] or 0
                if bet > 0 and T.seats[n] then
                    s.hands[n] = { { cards = {}, bet = bet } }
                    s.lastBet[n] = bet
                    any = true
                end
            end
            s.bets, s.ready = {}, {}
            if any then
                C.timer(T, nil)
                if not s.shoe or s.pos > (s.cut or 0) then
                    s.phase, s.msg = "shuffle", "Shuffling a fresh shoe."
                    C.dirty(T)
                    newShoe(T)
                    if not C.sleep(T, gen, 1800) then return end
                end
                s.phase, s.msg = "dealing", "Dealing."
                local seatsIn = players(T)
                local names = {}
                for _, n in ipairs(seatsIn) do names[#names + 1] = ("%d:%s bet %d"):format(n, T.seats[n].name, s.hands[n][1].bet) end
                C.tlog(T, "round %d: %s", T.rounds + 1, table.concat(names, ", "))
                local alive = true
                for pass = 1, 2 do
                    for _, n in ipairs(seatsIn) do
                        alive = dealTo(T, gen, n, 1)
                        if not alive then return end
                    end
                    alive = dealerCard(T, gen)
                    if not alive then return end
                end
                local d = s.dealer
                local up = d.cards[1]
                C.tlog(T, "dealt: dealer shows %s (hole %s)", up, d.cards[2])
                -- insurance against an ace
                if up:sub(1, 1) == "A" then
                    s.phase, s.msg = "insurance", "Dealer shows an ace. Insurance?"
                    for _, n in ipairs(seatsIn) do
                        if R.bjIsBlackjack(s.hands[n][1].cards) then s.ins[n] = s.ins[n] or false end
                    end
                    C.timer(T, cfg.insuranceMs)
                    C.dirty(T)
                    local r = C.waitFor(T, gen, cfg.insuranceMs, function()
                        for _, n in ipairs(seatsIn) do
                            if s.ins[n] == nil and T.seats[n] and not T.seats[n].ghost then return false end
                        end
                        return true
                    end)
                    if r == "gone" then return end
                    for _, n in ipairs(seatsIn) do if s.ins[n] == nil then s.ins[n] = false end end
                end
                local peek = up:sub(1, 1) == "A" or R.bjCardValue(up) == 10
                local dbj = peek and R.bjIsBlackjack(d.cards)
                if peek then
                    s.msg = "The dealer checks for blackjack."
                    C.timer(T, nil)
                    C.dirty(T)
                    if not C.sleep(T, gen, cfg.revealMs) then return end
                    C.tlog(T, "dealer peeks: %s", dbj and "BLACKJACK" or "no blackjack")
                    if not dbj and up:sub(1, 1) == "A" then
                        -- insurance loses now
                        for _, n in ipairs(seatsIn) do
                            local ins = s.ins[n]
                            if type(ins) == "number" and ins > 0 then
                                C.payout(T, n, ins, 0, "insurance loses")
                                s.ins[n] = -ins
                            end
                        end
                        s.insSettled = true
                        s.msg = "No dealer blackjack."
                        C.dirty(T)
                    end
                end
                if dbj then
                    d.shown = true
                    C.dirty(T)
                    if not C.sleep(T, gen, cfg.revealMs) then return end
                else
                    for _, n in ipairs(seatsIn) do
                        if not playSeat(T, gen, n) then return end
                    end
                    s.turn = nil
                    -- the dealer
                    s.phase, s.msg = "dealer", "Dealer's hand."
                    C.timer(T, nil)
                    d.shown = true
                    C.dirty(T)
                    if not C.sleep(T, gen, cfg.revealMs) then return end
                    local live = false
                    for _, n in ipairs(seatsIn) do
                        for _, hand in ipairs(s.hands[n] or {}) do
                            if R.bjTotal(hand.cards) <= 21 and not (R.bjIsBlackjack(hand.cards) and not hand.split) then live = true end
                        end
                    end
                    while live and R.bjDealerHits(d.cards) do
                        if not dealerCard(T, gen) then return end
                        if not C.sleep(T, gen, cfg.dealerStepMs - cfg.dealStepMs) then return end
                    end
                end
                if not settle(T, gen) then return end
            end
        end
        C.freeGhosts(T)
    end
end

-- ------------------------------------------------------------------ the players' asks
function E.act(T, n, act, a)
    local s = st(T)
    local seat = T.seats[n]
    if act == "bet" then
        if s.phase ~= "betting" and s.phase ~= "idle" then return false, "no_bets" end
        local amount = math.floor(tonumber(a.amount) or 0)
        if amount <= 0 or amount > 1e9 then return false, "bad_request" end
        local total = (s.bets[n] or 0) + amount
        local ok, why, extra = C.checkBet(T, total)
        if not ok then return false, why, extra end
        local okS, whyS = C.stake(T, n, amount, "bet")
        if not okS then return false, whyS end
        s.bets[n], s.ready[n] = total, nil
        C.tlog(T, "seat %d (%s) bets %d (total %d)", n, seat.name, amount, total)
        return true
    elseif act == "clear" then
        if s.phase ~= "betting" and s.phase ~= "idle" then return false, "no_bets" end
        local b = s.bets[n] or 0
        if b <= 0 then return false, "no_bet" end
        C.payout(T, n, b, b, "bet cleared")
        s.bets[n], s.ready[n] = nil, nil
        C.tlog(T, "seat %d clears the bet of %d", n, b)
        return true
    elseif act == "rebet" then
        if s.phase ~= "betting" and s.phase ~= "idle" then return false, "no_bets" end
        local last = s.lastBet[n]
        if not last or last <= 0 then return false, "no_bet" end
        local cur = s.bets[n] or 0
        local want = (a.double == true) and last * 2 or last
        local add = want - cur
        if add <= 0 then return true end
        local ok, why, extra = C.checkBet(T, want)
        if not ok then return false, why, extra end
        local okS, whyS = C.stake(T, n, add, "rebet")
        if not okS then return false, whyS end
        s.bets[n] = want
        C.tlog(T, "seat %d rebets %d", n, want)
        return true
    elseif act == "deal" or act == "ready" then
        if s.phase ~= "betting" then return false, "cannot" end
        if (s.bets[n] or 0) <= 0 then return false, "no_bet" end
        s.ready[n] = true
        return true
    elseif act == "insure" or act == "noinsure" then
        if s.phase ~= "insurance" then return false, "cannot" end
        local hands = s.hands[n]
        if not hands or s.ins[n] ~= nil then return false, "cannot" end
        if act == "noinsure" then
            s.ins[n] = false
            return true
        end
        local amount = hands[1].bet // 2
        if amount <= 0 then s.ins[n] = false return false, "too_small" end
        local okS, whyS = C.stake(T, n, amount, "insurance")
        if not okS then return false, whyS end
        s.ins[n] = amount
        C.tlog(T, "seat %d takes insurance for %d", n, amount)
        return true
    elseif act == "hit" or act == "stand" or act == "double" or act == "split" then
        if s.phase ~= "players" or not s.turn or s.turn.seat ~= n or s.pending then return false, "not_your_turn" end
        local hand = s.hands[n][s.turn.hand]
        if not hand or hand.done or hand.doubled or #hand.cards < 2 or R.bjTotal(hand.cards) >= 21 then return false, "not_your_turn" end
        if act == "double" then
            if not canDouble(T, n, hand) then return false, "cannot" end
            local okS, whyS = C.stake(T, n, hand.bet, "double")
            if not okS then return false, whyS end
            hand.bet = hand.bet * 2
        elseif act == "split" then
            if not canSplit(T, n, hand) then return false, "cannot" end
            local okS, whyS = C.stake(T, n, hand.bet, "split")
            if not okS then return false, whyS end
        end
        s.pending = { act = act, seat = n, hand = s.turn.hand, cards = #hand.cards }
        return true
    end
    return false, "bad_request"
end

function E.onLeave(T, n, why)
    local s = st(T)
    local b = s.bets[n] or 0
    if b > 0 then
        C.payout(T, n, b, b, "left: bet back")
        s.bets[n], s.ready[n] = nil, nil
    end
    -- hands in play keep the seat until the round is settled (they stand)
    if s.hands[n] and #s.hands[n] > 0 and s.phase ~= "settle" then return false end
    if s.hands[n] and s.phase == "settle" then return true end
    return true
end

-- ------------------------------------------------------------------ what the players see
local function cardsView(cards)
    local out = {}
    for i, c in ipairs(cards) do out[i] = c end
    return out
end

function E.onFree(T, n)
    local s = st(T)
    s.lastBet[n], s.bets[n], s.ready[n] = nil, nil, nil
end

function E.view(T, pid)
    local s = st(T)
    local v = C.baseView(T, pid)
    for n, sv in ipairs(v.seats) do
        sv.bet = s.bets[n] or 0
        sv.ready = s.ready[n] == true
        local ins = s.ins[n]
        sv.ins = type(ins) == "number" and ins or (ins == false and 0 or nil)
        if s.hands[n] then
            sv.hands = {}
            for h, hand in ipairs(s.hands[n]) do
                local t, soft = R.bjTotal(hand.cards)
                sv.hands[h] = { cards = cardsView(hand.cards), bet = hand.bet, total = t, soft = soft, done = hand.done == true,
                                bust = t > 21, bj = R.bjIsBlackjack(hand.cards) and not hand.split, doubled = hand.doubled == true,
                                split = hand.split == true, result = hand.result, back = hand.back }
            end
        end
        if s.results[n] then sv.net = s.results[n].net end
        sv.last = s.lastBet[n]
    end
    local d = s.dealer
    local dc = {}
    for i, c in ipairs(d.cards) do dc[i] = (i == 2 and not d.shown) and "??" or c end
    local visible = {}
    for i, c in ipairs(d.cards) do if i ~= 2 or d.shown then visible[#visible + 1] = c end end
    local dt, dsoft = R.bjTotal(visible)
    v.dealer = { cards = dc, total = #visible > 0 and dt or nil, soft = dsoft, shown = d.shown == true,
                 bj = d.shown and R.bjIsBlackjack(d.cards) or false }
    v.turn = s.turn
    v.shoe = { left = s.shoe and (#s.shoe - s.pos + 1) or cfg.decks * 52, total = cfg.decks * 52 }
    local me = v.you.seat
    if me then
        v.you.lastBet = s.lastBet[me]
        if s.phase == "players" and s.turn and s.turn.seat == me and s.hands[me] then
            local hand = s.hands[me][s.turn.hand]
            -- (at 21 and after a double the hand ends by itself, and a split hand's second card is on its way: nothing to press then)
            if hand and not hand.done and not hand.doubled and #hand.cards >= 2 and R.bjTotal(hand.cards) < 21 then
                v.you.can = { hit = true, stand = true, double = canDouble(T, me, hand), split = canSplit(T, me, hand) }
            end
        end
        if s.phase == "insurance" and s.hands[me] and s.ins[me] == nil then
            v.you.insurance = s.hands[me][1].bet // 2
        end
    end
    return v
end
