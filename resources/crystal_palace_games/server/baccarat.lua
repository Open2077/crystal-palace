-- Crystal Palace table games (server): BACCARAT (punto banco). Eight decks; bets on Player (1 to 1), Banker (19 to 20:
-- a 5% commission), Tie (8 to 1; Player and Banker bets push on a tie), Player Pair and Banker Pair (11 to 1). The
-- croupier deals by the tableau: naturals (8, 9) stand, the player draws on 0-5, the banker's draw follows the
-- player's third card. The bead road keeps the last results.
local cfg, R, C = CasinoConfig.baccarat, CasinoRules, Casino
local E = {}
C.engines.baccarat = E
local SPOTS = { player = true, banker = true, tie = true, ppair = true, bpair = true }
local ORDER = { "player", "banker", "tie", "ppair", "bpair" }
local KEEP = math.floor(100 - cfg.bankerCommission * 100 + 0.5)      -- a banker win pays 95 of every 100 (whole chips)

local function st(T) return T.st end

function E.init(T)
    local s = T.st
    s.phase, s.bets, s.ready, s.last, s.results = "idle", {}, {}, {}, {}
    s.P, s.B, s.roads = {}, {}, {}
end

local function newShoe(T)
    local s = st(T)
    s.shoe, s.pos = R.shoe(cfg.decks, C.rnd), 1
    s.cut = math.floor(#s.shoe * cfg.penetration)
    C.tlog(T, "a fresh %d-deck shoe", cfg.decks)
end

local function draw(T)
    local s = st(T)
    if not s.shoe or s.pos > #s.shoe then newShoe(T) end
    local c = s.shoe[s.pos]
    s.pos = s.pos + 1
    return c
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
    for spot, v in pairs(s.bets[n] or {}) do
        if v > 0 then C.payout(T, n, v, v, why .. " " .. spot) end
    end
    s.bets[n], s.ready[n] = nil, nil
end

function E.run(T, gen)
    local s = st(T)
    while C.alive(T, gen) do
        s.phase, s.msg, s.P, s.B, s.winner, s.results = "idle", "Take a seat to play baccarat.", {}, {}, nil, {}
        C.timer(T, nil)
        C.dirty(T)
        if C.waitFor(T, gen, 1e12, function() return #C.seated(T) > 0 end, 400) == "gone" then return end
        s.phase, s.msg, s.ready = "betting", "Place your bets: Player, Banker or Tie.", {}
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
            C.timer(T, nil)
            if not s.shoe or s.pos > (s.cut or 0) then
                s.phase, s.msg = "shuffle", "Shuffling a fresh shoe."
                C.dirty(T)
                newShoe(T)
                if not C.sleep(T, gen, 1800) then return end
            end
            s.phase, s.msg = "dealing", "No more bets."
            local inPlay = {}
            for n = 1, #T.def.seats do
                if T.seats[n] and seatTotal(s, n) > 0 then
                    inPlay[#inPlay + 1] = n
                    s.last[n] = {}
                    for k, v in pairs(s.bets[n]) do s.last[n][k] = v end
                end
            end
            local function card(side)
                local c = draw(T)
                local hand = side == "P" and s.P or s.B
                hand[#hand + 1] = c
                C.dirty(T)
                return C.sleep(T, gen, cfg.dealStepMs)
            end
            if not card("P") or not card("B") or not card("P") or not card("B") then return end
            local p, b = R.bacTotal(s.P), R.bacTotal(s.B)
            local natural = p >= 8 or b >= 8
            if not natural then
                local p3
                if R.bacPlayerDraws(p) then
                    s.msg = "Player draws."
                    if not card("P") then return end
                    p3 = R.bacPoint(s.P[3])
                else
                    s.msg = "Player stands."
                    C.dirty(T)
                end
                if R.bacBankerDraws(b, p3) then
                    s.msg = "Banker draws."
                    if not card("B") then return end
                else
                    s.msg = "Banker stands."
                    C.dirty(T)
                end
            end
            p, b = R.bacTotal(s.P), R.bacTotal(s.B)
            local winner = p > b and "player" or (b > p and "banker" or "tie")
            local ppair, bpair = R.isPair(s.P), R.isPair(s.B)
            s.winner = winner
            -- payouts
            local lines = {}
            for _, n in ipairs(inPlay) do
                local net, parts = 0, {}
                for _, spot in ipairs(ORDER) do
                    local v = (s.bets[n] or {})[spot] or 0
                    if v > 0 then
                        local back = 0
                        if spot == "player" then
                            back = winner == "player" and v * 2 or (winner == "tie" and v or 0)
                        elseif spot == "banker" then
                            back = winner == "banker" and (v + (v * KEEP) // 100) or (winner == "tie" and v or 0)
                        elseif spot == "tie" then
                            back = winner == "tie" and v * (cfg.tiePays + 1) or 0
                        elseif spot == "ppair" then
                            back = ppair and v * (cfg.pairPays + 1) or 0
                        elseif spot == "bpair" then
                            back = bpair and v * (cfg.pairPays + 1) or 0
                        end
                        C.payout(T, n, v, back, "baccarat " .. spot)
                        net = net + back - v
                        parts[#parts + 1] = ("%s %d -> %d"):format(spot, v, back)
                    end
                end
                s.results[n] = { net = net }
                if T.seats[n] then C.wallet.result(T.seats[n].key, net) end
                lines[#lines + 1] = ("seat %d %s: %s; net %+d"):format(n, T.seats[n] and T.seats[n].name or "?", table.concat(parts, ", "), net)
            end
            s.shown = s.bets
            s.bets, s.ready = {}, {}
            s.roads[#s.roads + 1] = { w = winner:sub(1, 1):upper(), p = p, b = b, pp = ppair or nil, bp = bpair or nil, nat = natural or nil }
            while #s.roads > cfg.roads do table.remove(s.roads, 1) end
            C.tlog(T, "coup %d: player %s (%d), banker %s (%d) -- %s%s%s", T.rounds + 1, table.concat(s.P, " "), p,
                table.concat(s.B, " "), b, winner:upper(), natural and ", natural" or "",
                (ppair or bpair) and (", pair " .. (ppair and "P" or "") .. (bpair and "B" or "")) or "")
            for _, l in ipairs(lines) do C.tlog(T, "  %s", l) end
            s.phase = "settle"
            s.msg = winner == "tie" and ("Tie, %d all."):format(p) or (("%s wins, %d to %d."):format(winner == "player" and "Player" or "Banker",
                math.max(p, b), math.min(p, b)))
            C.timer(T, cfg.settleMs)
            T.rounds = T.rounds + 1
            C.ledger.rounds = C.ledger.rounds + 1
            C.dirty(T)
            if not C.sleep(T, gen, cfg.settleMs) then return end
            s.shown = nil
        end
        C.freeGhosts(T)
    end
end

function E.act(T, n, act, a)
    local s = st(T)
    if act == "bet" then
        if s.phase ~= "betting" and s.phase ~= "idle" then return false, "no_bets" end
        local spot = a.spot
        if type(spot) ~= "string" or not SPOTS[spot] then return false, "bad_request" end
        local amount = math.floor(tonumber(a.amount) or 0)
        if amount <= 0 or amount > 1e9 then return false, "bad_request" end
        s.bets[n] = s.bets[n] or {}
        local total = (s.bets[n][spot] or 0) + amount
        local ok, why, extra = C.checkBet(T, total)
        if not ok then return false, why, extra end
        local okS, whyS = C.stake(T, n, amount, "bet " .. spot)
        if not okS then return false, whyS end
        s.bets[n][spot], s.ready[n] = total, nil
        C.tlog(T, "seat %d (%s) bets %d on %s (total %d)", n, T.seats[n].name, amount, spot, total)
        return true
    elseif act == "clear" then
        if s.phase ~= "betting" and s.phase ~= "idle" then return false, "no_bets" end
        if seatTotal(s, n) <= 0 then return false, "no_bet" end
        refundSeat(T, n, "cleared")
        C.tlog(T, "seat %d clears the bets", n)
        return true
    elseif act == "rebet" then
        if s.phase ~= "betting" and s.phase ~= "idle" then return false, "no_bets" end
        local last = s.last[n]
        if not last or next(last) == nil then return false, "no_bet" end
        if seatTotal(s, n) > 0 then return false, "cannot", "Clear your bets first." end
        local need = 0
        for _, v in pairs(last) do need = need + v end
        if C.wallet.peek(T.seats[n].key) < need then return false, "no_chips" end
        s.bets[n] = {}
        for _, spot in ipairs(ORDER) do
            local v = last[spot]
            if v and v > 0 then
                local okS = C.stake(T, n, v, "rebet " .. spot)
                if okS then s.bets[n][spot] = v end
            end
        end
        C.tlog(T, "seat %d rebets %d", n, need)
        return true
    elseif act == "deal" or act == "ready" then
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
        refundSeat(T, n, "left: bet back")
        return true
    end
    if seatTotal(s, n) > 0 then return false end      -- the coup is being dealt: settled, then the seat is free
    return true
end

function E.onFree(T, n)
    local s = st(T)
    s.bets[n], s.last[n], s.ready[n], s.results[n] = nil, nil, nil, nil
end

function E.view(T, pid)
    local s = st(T)
    local v = C.baseView(T, pid)
    for n, sv in ipairs(v.seats) do
        local b = s.bets[n] or {}
        if s.phase == "settle" and s.shown then b = s.shown[n] or {} end
        sv.bets = { player = b.player or 0, banker = b.banker or 0, tie = b.tie or 0, ppair = b.ppair or 0, bpair = b.bpair or 0 }
        sv.ready = s.ready[n] == true
        if s.results[n] then sv.net = s.results[n].net end
    end
    v.player = { cards = { table.unpack(s.P) }, total = #s.P > 0 and R.bacTotal(s.P) or nil }
    v.banker = { cards = { table.unpack(s.B) }, total = #s.B > 0 and R.bacTotal(s.B) or nil }
    v.winner = s.winner
    v.roads = s.roads
    v.shoe = { left = s.shoe and (#s.shoe - s.pos + 1) or cfg.decks * 52, total = cfg.decks * 52 }
    if v.you.seat then
        local last = s.last[v.you.seat]
        v.you.hasLast = last ~= nil and next(last) ~= nil
    end
    return v
end
