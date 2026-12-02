-- crystal_palace_games server (r21): the table games end to end. Run by run_tests.py after harness.lua with
-- shared/tables.lua, shared/rules.lua, shared/config.lua and the server scripts. Players are fake positions at the real
-- tables' seats; Open77.kvp, animations, acl and notifications are recorded stand-ins. Decks and dice are rigged where
-- a test needs a known outcome; the long run plays every game with bots at random (valid and invalid asks) and checks
-- that no chip is ever made or lost.
local D, R, cfg = CasinoData, CasinoRules, CasinoConfig
local P = {}              -- playerId -> { pos, name }
local KV = {}             -- the resource's store
local notes = {}
local staff = {}
local played, stopped = {}, {}
local UNIX = 20000 * 86400 + 3600

Open77 = {
    players = {
        position = function(id)
            local p = P[id]
            if not p or not p.pos then return nil end
            return { x = p.pos.x, y = p.pos.y, z = p.pos.z, bucket = 0 }
        end,
        positions = function()
            local out = {}
            for id, p in pairs(P) do if p.pos then out[id] = { x = p.pos.x, y = p.pos.y, z = p.pos.z, bucket = 0 } end end
            return out
        end,
        get = function(id) local p = P[id] return p and { id = id, name = p.name } or nil end,
        identifier = function(id)
            assert(type(id) == "number" and id >= 1, "id must be positive")       -- the platform stops the resource
            return P[id] and ("license:test" .. id) or nil
        end,
    },
    animations = {
        playAt = function(id, profile, pos, yaw, opts)
            if P[id] and P[id].noAnim then return nil, "anchor_move_refused" end
            played[#played + 1] = { id = id, profile = profile, pos = pos, yaw = yaw, opts = opts }
            return { playbackId = 1000 + #played, anchor = { x = pos.x, y = pos.y, z = pos.z, yaw = yaw } }
        end,
        stopAt = function(h) stopped[#stopped + 1] = h return true end,
    },
    kvp = {
        get = function(k, d) local v = KV[k] if v == nil then return d end return v end,
        set = function(k, v)
            if type(k) ~= "string" or #k > 256 then return false, "invalid_operation" end
            KV[k] = v
            return true
        end,
        delete = function(k) KV[k] = nil return true end,
    },
    time = { unix = function() return UNIX end },
    acl = { isAllowed = function(id, perm) return staff[id] ~= nil and staff[id][perm] == true end },
    notifications = { send = function(id, n) notes[id] = notes[id] or {} table.insert(notes[id], n.message) return 1 end },
}
function TriggerClientEvent(name, target, payload)
    table.insert(H.sent, { name = name, to = target, payload = payload, at = H.now })
    return true
end

local T = {}
function T.run()
local results = {}
local C = Casino
local function check(name, cond, detail)
    results[#results + 1] = { name = name, ok = cond and true or false, detail = detail }
end
local function run(ms) H.run(H.now + ms) end
local function deepcopy(v)
    if type(v) ~= "table" then return v end
    local o = {}
    for k, x in pairs(v) do o[k] = deepcopy(x) end
    return o
end

local byGame, byId = {}, {}
for _, t in ipairs(D.tables) do
    byGame[t.game] = byGame[t.game] or {}
    table.insert(byGame[t.game], t)
    byId[t.id] = t
end
local function seatPos(t, n) local s = t.seats[n] return { x = s.x, y = s.y, z = t.z } end
local nextPid = 0
local function newPlayer(name, t, n)
    nextPid = nextPid + 1
    P[nextPid] = { name = name or ("Bot" .. nextPid), pos = t and seatPos(t, n or 1) or { x = 0, y = 0, z = 0 } }
    H.deliver("cp_games:hello", nextPid, { version = "test" })
    return nextPid
end
local function sit(pid, t, n, extra)
    local req = { table = t.id, seat = n }
    for k, v in pairs(extra or {}) do req[k] = v end
    P[pid].pos = seatPos(t, n)
    H.deliver("cp_games:sit", pid, req)
    run(20)
end
local function act(pid, t, a, args)
    local req = { table = t.id, act = a }
    for k, v in pairs(args or {}) do req[k] = v end
    H.deliver("cp_games:act", pid, req)
    run(70)          -- a person's clicks (the rate limit is 15 a second)
end
local function sentTo(pid, name, from)
    local out = {}
    for i = from or 1, #H.sent do
        local m = H.sent[i]
        if m.to == pid and m.name == name then out[#out + 1] = m end
    end
    return out
end
local function lastState(pid, id)
    for i = #H.sent, 1, -1 do
        local m = H.sent[i]
        if m.to == pid and m.name == "cp_games:state" and m.payload.id == id then return m.payload end
    end
    return nil
end
local function lastRefusal(pid, from)
    local r = sentTo(pid, "cp_games:refused", from)
    return r[#r] and r[#r].payload or nil
end
local function chips(pid) return C.wallet.peek(C.players[pid] and C.players[pid].key or ("license:test" .. pid)) end
local function setChips(pid, n) C.wallet.adjust("license:test" .. pid, "set", n, "test", pid) end
local function live(t) return C.live[t.id] end
local function phaseOf(t) return live(t) and live(t).st.phase end
local function waitPhase(t, ph, maxMs)
    local untilAt = H.now + (maxMs or 60000)
    while H.now < untilAt do
        if phaseOf(t) == ph then return true end
        run(50)
    end
    return false
end
local function errors()
    return H.count("GAME ERROR") + H.count("ACT ERROR") + H.count("VIEW ERROR") + H.count("TASK ERROR") + H.count("LEAVE ERROR")
        + H.count("REFUND ERROR") + H.count("FREE ERROR") + H.count("PAYOUT LOST") + H.count("CHIPS LOST") + (H.errors or 0)
end
-- the chips that exist: every wallet + every table's chips - what the house won
local START_TOTAL = 0
local function wallets()
    local s = 0
    for k, v in pairs(KV) do
        local w = C.wallet.decode(v)
        if w and k:sub(1, #cfg.wallet.prefix) == cfg.wallet.prefix then s = s + w.chips end
    end
    return s
end
local function onTables()
    local s = 0
    for _, Tt in pairs(C.live) do s = s + Tt.escrow end
    return s
end
local function seatEscrowOk()
    for _, Tt in pairs(C.live) do
        local sum = 0
        for n = 1, #Tt.def.seats do
            local s = Tt.seats[n]
            if s then
                if (s.escrow or 0) < 0 then return false, Tt.id .. " seat " .. n .. " escrow " .. s.escrow end
                sum = sum + (s.escrow or 0)
            end
        end
        if sum ~= Tt.escrow then return false, ("%s seats hold %d, the table %d"):format(Tt.id, sum, Tt.escrow) end
    end
    return true
end
local houseBase = 0
local function house() return C.ledger.settled - C.ledger.returned end

-- ============================================================================================ start
H.run(H.now + 50)
-- the counts from the generated data (r29 added the seven pool tables, one of them in the Private Salon); the card,
-- wheel and dice tables are still r22's 253 (17 in the VIP rooms) with 1113 seats
local nT, nVipT, nSeats, nCard, nCardVip, nCardSeats, gset = #D.tables, 0, 0, 0, 0, 0, {}
for _, t in ipairs(D.tables) do
    nSeats = nSeats + #t.seats
    if t.vip then nVipT = nVipT + 1 end
    gset[t.game] = true
    if t.game ~= "pool" and t.game ~= "slots" then          -- r36: the slot machines' own counts: slots_server_test.lua
        nCard, nCardSeats = nCard + 1, nCardSeats + #t.seats
        if t.vip then nCardVip = nCardVip + 1 end
    end
end
local glist = {}
for g in pairs(gset) do glist[#glist + 1] = g end
table.sort(glist)
local startLine = ("crystal_palace_games %s (tables %s): %d tables (%d for VIP members), %d seats, %d cashier windows; games: %s")
    :format(cfg.version, tostring(D.build), nT, nVipT, nSeats, #D.cashier, table.concat(glist, ", "))
local startFound = false
for _, l in ipairs(H.logs) do if l:sub(-#startLine) == startLine then startFound = true end end
check("the start line counts every table (and the VIP rooms') and seat and the cashier's windows",
    startFound and #D.cashier == 20 and nCard == 253 and nCardVip == 17 and nCardSeats == 1113, { startLine, H.logs[#H.logs], nCard, nCardVip, nCardSeats })
check("every game has its engine", C.engines.blackjack and C.engines.baccarat and C.engines.roulette and C.engines.craps
    and C.engines.poker and C.engines.slots and true)
local kindsOk = true
for _, t in ipairs(D.tables) do
    if not D.kinds[t.spots] or not C.engines[t.game] or #t.seats < 1 or #t.limits ~= 2 then kindsOk = false end
end
check("every table names known spots, a game with an engine, seats and limits", kindsOk)

-- ============================================================================================ sitting
local BJ = byGame.blackjack[1]
local a = newPlayer("Alice", BJ, 1)
run(50)
check("hello: a new player gets a wallet of 10,000 chips (stored)", chips(a) == 10000 and KV["chips:license:test" .. a] == "1;10000;-1;0;0;0;0",
    KV["chips:license:test" .. a])
check("hello is answered with the wallet", (sentTo(a, "cp_games:hello")[1] or {}).payload and sentTo(a, "cp_games:hello")[1].payload.wallet.chips == 10000)
local mark = #H.sent
P[a].pos = { x = BJ.seats[1].x + 6, y = BJ.seats[1].y, z = BJ.z }
H.deliver("cp_games:sit", a, { table = BJ.id, seat = 1 })
run(20)
check("sitting from 6 m away is refused (too_far)", (lastRefusal(a, mark) or {}).reason == "too_far", lastRefusal(a, mark))
sit(a, BJ, 1)
check("sitting at the seat: seated, told so, the chair posture played at the chair facing the table",
    C.players[a].table == BJ.id and #sentTo(a, "cp_games:seated", mark) == 1 and played[#played].profile == "chair"
    and math.abs(played[#played].yaw - BJ.seats[1].yaw) < 0.01 and math.abs(played[#played].pos.z - BJ.z) < 0.001)
local b = newPlayer("Bob", BJ, 1)
run(20)
mark = #H.sent
sit(b, BJ, 1)
check("a taken seat is refused", (lastRefusal(b, mark) or {}).reason == "seat_taken")
-- r22: the VIP rooms' tables (the Platinum Room, High Limit, the Private Salon) seat VIP members, staff and admins only
local VIPT, nvip = nil, 0
for _, t in ipairs(D.tables) do
    if t.vip then
        nvip = nvip + 1
        if not VIPT and t.game == "roulette" then VIPT = t end
    end
end
local vipZones = true
for _, t in ipairs(D.tables) do
    if (t.vip == true) ~= (t.zone == "vip" or t.zone == "highlimit" or t.zone == "salon") then vipZones = false end
end
local nvipPool = 0
for _, t in ipairs(D.tables) do if t.vip and t.game == "pool" then nvipPool = nvipPool + 1 end end
check("r22: 17 VIP card and wheel tables (and r29's pool table in the Private Salon), exactly the VIP rooms' (Platinum Room, High Limit, Private Salon)",
    nvip - nvipPool == 17 and nvipPool <= 1 and vipZones and VIPT ~= nil, { nvip, nvipPool })
local g1 = newPlayer("Guest", VIPT, 1)
run(20)
mark = #H.sent
sit(g1, VIPT, 1)
local rf = lastRefusal(g1, mark) or {}
check("r22: a guest at a VIP table is refused: for VIP members", rf.reason == "vip_only" and C.players[g1].table == nil and
    tostring(rf.text):find("This table is for VIP members%. %(") ~= nil and H.find("sit: player " .. g1 .. " %(Guest%) at " .. VIPT.id ..
    " seat 1 refused: vip_only") ~= nil, rf)
local v1 = newPlayer("Vera", VIPT, 2)
staff[v1] = { ["crystal_palace.vip"] = true }
run(20)
mark = #H.sent
sit(v1, VIPT, 2)
check("r22: a VIP member sits down at it", C.players[v1].table == VIPT.id and #sentTo(v1, "cp_games:seated", mark) == 1)
local s1 = newPlayer("Sam", VIPT, 3)
staff[s1] = { ["crystal_palace.staff"] = true }
run(20)
sit(s1, VIPT, 3)
check("r22: so does staff", C.players[s1].table == VIPT.id)
H.deliver("cp_games:leave", v1, { why = "test" })
H.deliver("cp_games:leave", s1, { why = "test" })
run(50)
check("r22: they stand up again", C.players[v1].table == nil and C.players[s1].table == nil)
sit(b, BJ, 2)
check("the next seat is free", C.players[b].table == BJ.id and C.players[b].seat == 2)
mark = #H.sent
sit(b, BJ, 3)
check("sitting twice is refused (already_seated)", (lastRefusal(b, mark) or {}).reason == "already_seated")
run(300)
local v = lastState(a, BJ.id)
check("the table's state reaches the seated players: game, limits, both seats named, Alice's own seat marked",
    v and v.game == "blackjack" and v.seats[1].name == "Alice" and v.seats[1].me == true and v.seats[2].name == "Bob"
    and v.seats[2].me == false and v.you.seat == 1 and v.limits[1] == BJ.limits[1], v and v.seats)

-- ============================================================================================ blackjack: a rigged round
local function rig(t, cards)
    local s = live(t).st
    s.shoe, s.pos, s.cut = cards, 1, 1e9
end
-- deal order: a1, b1, dealer up, a2, b2, dealer hole; then hits
local L = BJ.limits
check("blackjack waits for bets", waitPhase(BJ, "betting", 2000))
mark = #H.sent
act(a, BJ, "bet", { amount = L[1] - 1 })
check("a bet under the minimum is refused with the minimum named", (lastRefusal(a, mark) or {}).reason == "too_small"
    and (lastRefusal(a, mark).text or ""):find(C.fmt(L[1]), 1, true) ~= nil, lastRefusal(a, mark))
act(a, BJ, "bet", { amount = 100 })
act(b, BJ, "bet", { amount = 50 })
check("bets come off the wallets at once", chips(a) == 9900 and chips(b) == 9950, { chips(a), chips(b) })
check("the first bet starts the betting clock", live(BJ).st.deadline ~= nil)
rig(BJ, { "AS", "8H", "9C", "KD", "8D", "7S", "5C", "4H", "2D" })
act(a, BJ, "deal")
act(b, BJ, "deal")
run(300)
check("everyone ready: the cards are dealt at once", phaseOf(BJ) == "dealing" or phaseOf(BJ) == "players", phaseOf(BJ))
check("Alice's blackjack needs no turn: Bob is asked (pair of 8s)", waitPhase(BJ, "players", 6000) and live(BJ).st.turn.seat == 2)
v = lastState(b, BJ.id)
run(200)
v = lastState(b, BJ.id)
check("Bob's view offers hit, stand, double and split; the dealer's hole card is hidden",
    v.you.can and v.you.can.split == true and v.you.can.double == true and v.dealer.cards[2] == "??" and v.dealer.cards[1] == "9C",
    v.you and v.you.can)
check("Alice's view of the dealer hides the hole card too", lastState(a, BJ.id).dealer.cards[2] == "??")
mark = #H.sent
act(a, BJ, "hit")
check("acting out of turn is refused", (lastRefusal(a, mark) or {}).reason == "not_your_turn")
act(b, BJ, "split")
run(2500)
-- Bob: 8D 5C (13) and 8H 4H (12)... -> hand 1: 8H + 5C? (the first hand keeps its first card: 8H, gets 5C)
local hb = live(BJ).st.hands[b == 2 and 2 or 2]
check("the split makes two hands of 50 (one more stake taken)", #live(BJ).st.hands[2] == 2 and chips(b) == 9900, { #live(BJ).st.hands[2], chips(b) })
check("the first split hand got its second card", #live(BJ).st.hands[2][1].cards == 2, live(BJ).st.hands[2][1].cards)
act(b, BJ, "double")
run(2500)
check("doubling the first split hand (8+5 + a card) takes 50 more", chips(b) == 9850, chips(b))
-- second hand: 8D + 2D (10) -> stand
waitPhase(BJ, "players", 3000)
act(b, BJ, "stand")
check("the round settles", waitPhase(BJ, "settle", 15000))
run(200)
local st = live(BJ).st
local d = st.dealer.cards
local dt = R.bjTotal(d)
v = lastState(a, BJ.id)
check("Alice's blackjack paid 3 to 2 (100 -> 250)", st.hands[1][1].result == "blackjack" and chips(a) == 10150, { st.hands[1][1].result, chips(a) })
local bobExpect = 10000
for _, h in ipairs(st.hands[2]) do
    local t_ = R.bjTotal(h.cards)
    local back = (t_ > 21) and 0 or ((dt > 21 or t_ > dt) and h.bet * 2 or (t_ == dt and h.bet or 0))
    bobExpect = bobExpect - h.bet + back
end
check("Bob's two hands are paid against the dealer's " .. table.concat(d, " "), chips(b) == bobExpect, { chips(b), bobExpect, st.hands[2] })
check("at the settle the dealer's cards are all shown", v.dealer.shown == true and v.dealer.cards[2] ~= "??")
check("the round is logged hand by hand", H.find(BJ.id .. " blackjack: round 1 settled") ~= nil and H.find("hand 1 .* blackjack %-> 250") ~= nil)

-- insurance: the dealer shows an ace and has blackjack
waitPhase(BJ, "betting", 10000)
act(a, BJ, "bet", { amount = 100 })
-- deal order with Alice alone: a1, dealer up, a2, dealer hole
rig(BJ, { "9S", "AH", "KC", "KD" })
act(a, BJ, "deal")
run(100)
check("Bob, seated without a bet, holds the deal until the betting clock runs out", phaseOf(BJ) == "betting")
check("the dealer's ace asks for insurance", waitPhase(BJ, "insurance", 30000))
check("Bob sat out the round without a bet: only Alice plays", live(BJ).st.hands[2] == nil or #live(BJ).st.hands[2] == 0)
run(200)
check("Alice's view offers insurance for half her bet (50)", (lastState(a, BJ.id).you or {}).insurance == 50, lastState(a, BJ.id).you)
local before = chips(a)
act(a, BJ, "insure")
check("the dealer peeks: blackjack; insurance (50) pays 2 to 1, the hand loses: even money", waitPhase(BJ, "settle", 8000) and chips(a) == before - 50 + 150,
    { before, chips(a) })
check("the dealer's blackjack is logged", H.find("dealer peeks: BLACKJACK") ~= nil)

-- a turn clock that runs out stands the hand
waitPhase(BJ, "betting", 10000)
act(a, BJ, "bet", { amount = 20 })
act(b, BJ, "bet", { amount = 20 })
rig(BJ, { "TS", "TH", "7C", "6D", "6S", "8H", "9C", "2C", "3C" })
act(a, BJ, "deal")
act(b, BJ, "deal")
waitPhase(BJ, "players", 6000)
local t0 = H.now
-- Alice (16) does nothing
run(cfg.blackjack.turnMs + 500)
check("Alice's clock runs out: her hand stands and Bob is asked", live(BJ).st.turn and live(BJ).st.turn.seat == 2
    and H.find("seat 1 hand 1: the turn clock ran out") ~= nil)
-- Bob leaves in his turn: his hand stands, the seat waits for the settle
H.deliver("cp_games:leave", b, {})
run(100)
check("Bob gets up in his turn: released at once, the seat kept (ghost) until the settle", C.players[b].table == nil
    and live(BJ).seats[2] and live(BJ).seats[2].ghost == true and #sentTo(b, "cp_games:left") >= 1)
waitPhase(BJ, "settle", 10000)
waitPhase(BJ, "betting", 12000)
check("after the settle Bob's seat is free again", live(BJ).seats[2] == nil)
check("no chip made or lost so far (wallets + tables + the house's take = what was handed out)",
    wallets() + onTables() + house() == 20000 + 3 * cfg.wallet.start, { wallets(), onTables(), house() })   -- r22: + the VIP test's three

-- ============================================================================================ baccarat
local BA = byGame.baccarat[1]
local c1 = newPlayer("Carol", BA, 1)
local c2 = newPlayer("Dan", BA, 2)
sit(c1, BA, 1)
sit(c2, BA, 2)
check("baccarat seats: the chair posture", played[#played].profile == "chair")
waitPhase(BA, "betting", 2000)
act(c1, BA, "bet", { spot = "banker", amount = 100 })
act(c1, BA, "bet", { spot = "bpair", amount = 10 })
act(c2, BA, "bet", { spot = "player", amount = 100 })
act(c2, BA, "bet", { spot = "tie", amount = 20 })
mark = #H.sent
act(c2, BA, "bet", { spot = "dragon", amount = 20 })
check("an unknown baccarat spot is refused", (lastRefusal(c2, mark) or {}).reason == "bad_request")
-- P: 2S 3H (5) draws 9C -> 4 ; B: 4D 4C (8) natural! -> banker 8 wins at once
local s = live(BA).st
s.shoe, s.pos, s.cut = { "2S", "4D", "3H", "4C", "9C" }, 1, 1e9
act(c1, BA, "deal")
act(c2, BA, "deal")
check("the coup settles", waitPhase(BA, "settle", 10000))
run(200)
check("banker's natural 8 beats 5: banker pays 19:20 (100 -> 195), the banker pair pays 11:1 (10 -> 120)",
    chips(c1) == 10000 - 110 + 195 + 120 and s.winner == "banker", { chips(c1), s.winner, s.P, s.B })
check("player and tie lose", chips(c2) == 10000 - 120)
check("the bead road records the coup", #s.roads == 1 and s.roads[1].w == "B" and s.roads[1].nat == true and s.roads[1].bp == true)
-- the full tableau, every case, against the printed rules
local tableau = {
    -- banker total -> player's third card points on which the banker draws
    [0] = "0123456789", [1] = "0123456789", [2] = "0123456789", [3] = "012345679", [4] = "234567", [5] = "4567", [6] = "67", [7] = "",
}
local bad = {}
for bt = 0, 7 do
    for p3 = 0, 9 do
        local want = tableau[bt]:find(tostring(p3), 1, true) ~= nil
        if R.bacBankerDraws(bt, p3) ~= want then bad[#bad + 1] = bt .. "/" .. p3 end
    end
end
check("the banker's draw follows the tableau for every total and third card", #bad == 0 and R.bacBankerDraws(5, nil) and not R.bacBankerDraws(6, nil), bad)

-- ============================================================================================ roulette
local RO = byGame.roulette[1]
local r1 = newPlayer("Erin", RO, 1)
sit(r1, RO, 1)
check("roulette stools: the bar-stool posture", played[#played].profile == "barsit")
-- every bet key the layout offers
local keys = {}
for n = 0, 36 do keys[#keys + 1] = "n" .. n end
for x = 1, 36 do
    if x + 3 <= 36 then keys[#keys + 1] = ("s%d_%d"):format(x, x + 3) end
    if x % 3 ~= 0 then keys[#keys + 1] = ("s%d_%d"):format(x, x + 1) end
end
for x = 1, 3 do keys[#keys + 1] = ("s0_%d"):format(x) end
for x = 1, 34, 3 do keys[#keys + 1] = "st" .. x end
for x = 1, 32 do if x % 3 ~= 0 then keys[#keys + 1] = "c" .. x end end
for x = 1, 31, 3 do keys[#keys + 1] = "l" .. x end
for _, k in ipairs({ "t012", "t023", "f4", "doz1", "doz2", "doz3", "col1", "col2", "col3", "red", "black", "odd", "even", "low", "high" }) do keys[#keys + 1] = k end
local valid, edge = 0, {}
for _, k in ipairs(keys) do
    local bt = R.rouBet(k)
    if bt then
        valid = valid + 1
        -- every bet's payout gives the house exactly 1/37 (36 back for every 37 staked over the 37 numbers)
        local back = 0
        for n = 0, 36 do back = back + R.rouReturn(k, 37, n) end
        if back ~= 36 * 37 then edge[#edge + 1] = k .. ":" .. back end
    end
end
check("157 roulette bets (37 straight, 60 splits, 12 streets, 22 corners, 11 lines, 2 trios, first four, 12 outside)",
    valid == 157 and #keys == 157, { valid, #keys })
check("every roulette bet returns 36 of 37 chips over the wheel (the single zero's edge)", #edge == 0, edge)
local junk = { "s1_3", "s3_4", "s0_4", "st2", "c3", "c33", "l34", "n37", "n-1", "s07_10", "st013", "red ", "", "x" }
local jok = true
for _, k in ipairs(junk) do if R.rouBet(k) then jok = false end end
check("keys that are no bet are refused (s1_3, s3_4, c3, st2, n37, s07_10, ...)", jok)
waitPhase(RO, "betting", 2000)
local rbets = { n17 = 10, s17_20 = 10, c17 = 10, st16 = 10, l13 = 10, red = 20, odd = 20, doz2 = 20, col2 = 20, high = 20, n0 = 5 }
local staked = 0
for k_, amt in pairs(rbets) do
    act(r1, RO, "bet", { key = k_, amount = amt })
    staked = staked + amt
end
check("roulette bets are taken (" .. staked .. ")", chips(r1) == 10000 - staked, chips(r1))
act(r1, RO, "undo")
check("undo gives the last chip back", chips(r1) > 10000 - staked)
act(r1, RO, "clear")
check("clear gives every bet back", chips(r1) == 10000)
for k_, amt in pairs(rbets) do act(r1, RO, "bet", { key = k_, amount = amt }) end
-- rig the pocket: 17 (red, odd, 2nd dozen, column 2, low)
local idx17
for i, n in ipairs(R.WHEEL) do if n == 17 then idx17 = i end end
local q = { idx17, 100, 2, 3, 1 }
C.rnd = function(n) local x = table.remove(q, 1) return x and math.min(n, x) or math.random(n) end
act(r1, RO, "spin")
check("everyone ready: the wheel spins", waitPhase(RO, "spinning", 2000))
run(200)
v = lastState(r1, RO.id)
check("the spin reaches the players with its pocket and timing", v.spin and v.spin.n == 17 and v.spin.ms == cfg.roulette.spinMs, v.spin)
waitPhase(RO, "settle", cfg.roulette.spinMs + 2000)
C.rnd = math.random
local want = 10000 - staked
for k_, amt in pairs(rbets) do want = want + R.rouReturn(k_, amt, 17) end
check("17 (black) pays: straight 35, split 17, corner 8, street 11, line 5, odd 1, dozen/column 2; red, high and 0 lose",
    chips(r1) == want and want == 10000 - staked + 360 + 180 + 90 + 120 + 60 + 40 + 60 + 60, { chips(r1), want })
check("the history keeps 17", live(RO).st.history[#live(RO).st.history] == 17)
mark = #H.sent
act(r1, RO, "bet", { key = "n5", amount = 5 })
check("no bets during the settle", (lastRefusal(r1, mark) or {}).reason == "no_bets")
waitPhase(RO, "betting", 10000)
act(r1, RO, "rebet")
check("rebet places last round's bets again", chips(r1) == want - staked, chips(r1))
act(r1, RO, "double")
check("double doubles them", chips(r1) == want - 2 * staked, chips(r1))
act(r1, RO, "clear")

-- ============================================================================================ craps
local CR = byGame.craps[1]
local d1p = newPlayer("Frank", CR, 1)
local d2p = newPlayer("Gina", CR, 2)
sit(d1p, CR, 1)
sit(d2p, CR, 2)
waitPhase(CR, "betting", 2000)
check("the first seated player is the shooter", live(CR).st.shooter == 1)
mark = #H.sent
act(d1p, CR, "roll")
check("the shooter needs a line bet on the come-out", (lastRefusal(d1p, mark) or {}).reason == "cannot")
act(d1p, CR, "bet", { spot = "pass", amount = 100 })
act(d2p, CR, "bet", { spot = "dontpass", amount = 100 })
act(d2p, CR, "bet", { spot = "field", amount = 10 })
mark = #H.sent
act(d1p, CR, "bet", { spot = "odds", amount = 100 })
check("no odds before a point", (lastRefusal(d1p, mark) or {}).reason == "cannot")
local dice = {}
C.rnd = function(n) local x = table.remove(dice, 1) return x or math.random(n) end
dice = { 1, 3 }                                   -- 4: the point
act(d1p, CR, "roll")
run(1600)
check("the dice roll", phaseOf(CR) == "rolling")
waitPhase(CR, "result", 5000)
check("4 on the come-out sets the point; the field (4) pays even money", live(CR).st.point == 4 and chips(d2p) == 10000 - 100 + 10,
    { live(CR).st.point, chips(d2p) })
waitPhase(CR, "betting", 5000)
act(d1p, CR, "bet", { spot = "odds", amount = 300 })
mark = #H.sent
act(d1p, CR, "bet", { spot = "odds", amount = 10 })
check("odds up to 3x on a 4 (300), one chip more is refused", (lastRefusal(d1p, mark) or {}).reason == "too_big")
act(d1p, CR, "bet", { spot = "place6", amount = 60 })
act(d1p, CR, "bet", { spot = "hard8", amount = 10 })
mark = #H.sent
act(d2p, CR, "bet", { spot = "pass", amount = 50 })
check("no pass line bet once the point is on", (lastRefusal(d2p, mark) or {}).reason == "cannot")
local f0 = chips(d1p)
dice = { 3, 3 }                                   -- 6 the hard way: place 6 wins 7:6, stays up
act(d1p, CR, "roll")
waitPhase(CR, "result", 5000)
check("6 pays the place 6 (60 -> +70, the bet stays up)", chips(d1p) == f0 + 70 and live(CR).st.bets[1].place[6] == 60, chips(d1p) - f0)
waitPhase(CR, "betting", 5000)
f0 = chips(d1p)
dice = { 2, 2 }                                   -- 4 the hard way: the point is made
act(d1p, CR, "roll")
waitPhase(CR, "result", 5000)
check("the point (4) is made: pass 100 -> 200, odds 300 at 2:1 -> 900; don't pass loses",
    chips(d1p) == f0 + 200 + 900 and live(CR).st.point == nil and chips(d2p) == 9910 - 0, { chips(d1p) - f0, chips(d2p) })
check("the place 6 and hard 8 stay up for the next come-out (off)", live(CR).st.bets[1].place[6] == 60 and live(CR).st.bets[1].hard[8] == 10)
waitPhase(CR, "betting", 5000)
act(d1p, CR, "bet", { spot = "pass", amount = 50 })
dice = { 3, 4 }                                   -- 7 on the come-out: pass wins, place/hard are off
f0 = chips(d1p)
act(d1p, CR, "roll")
waitPhase(CR, "result", 5000)
check("7 on the come-out: pass wins; the place 6 and hard 8 are off (still up)", chips(d1p) == f0 + 100
    and live(CR).st.bets[1].place[6] == 60 and live(CR).st.bets[1].hard[8] == 10, chips(d1p) - f0)
waitPhase(CR, "betting", 5000)
act(d1p, CR, "bet", { spot = "pass", amount = 50 })
dice = { 5, 5, 2, 5 }                             -- 10 the point, then 7: seven out
act(d1p, CR, "roll")
waitPhase(CR, "result", 5000)
waitPhase(CR, "betting", 5000)
f0 = chips(d1p)
act(d1p, CR, "roll")
waitPhase(CR, "result", 5000)
check("seven out: the pass line, place 6 and hard 8 lose; the dice pass to seat 2", chips(d1p) == f0
    and next(live(CR).st.bets[1].place) == nil and live(CR).st.shooter == 2, { chips(d1p) - f0, live(CR).st.shooter })
C.rnd = math.random
act(d2p, CR, "take", { spot = "dontpass" })
-- a pass line bet with the point on is forfeited when the player walks away
waitPhase(CR, "betting", 5000)
act(d2p, CR, "bet", { spot = "pass", amount = 40 })
dice = { 4, 4 }
C.rnd = function(n) local x = table.remove(dice, 1) return x or math.random(n) end
act(d2p, CR, "roll")
waitPhase(CR, "result", 5000)
C.rnd = math.random
f0 = chips(d2p)
H.deliver("cp_games:leave", d2p, {})
run(100)
check("leaving with the point on forfeits the pass line (40 stays with the house), the rest comes back", chips(d2p) == f0
    and live(CR).seats[2] == nil and H.find("leaves with 40 on the pass line and the point on: forfeited") ~= nil)

-- ============================================================================================ poker
local PK
for _, t in ipairs(byGame.poker) do if t.tier == "std" and not PK then PK = t end end
local pa, pb, pc = newPlayer("Hank", PK, 1), newPlayer("Ivy", PK, 3), newPlayer("Jon", PK, 5)
local _, bbAmt = PK.limits[1], PK.limits[2]
sit(pa, PK, 1, { buyin = 100 * bbAmt })
sit(pb, PK, 3, { buyin = 40 * bbAmt })
check("a poker buy-in moves chips from the wallet to the table", chips(pa) == 10000 - 100 * bbAmt and live(PK).st.ps[1].stack == 100 * bbAmt,
    { chips(pa), live(PK).st.ps[1] and live(PK).st.ps[1].stack })
setChips(pc, 20 * bbAmt - 1)
mark = #H.sent
sit(pc, PK, 5, { buyin = 20 * bbAmt })
check("a buy-in under 20 big blinds is refused", (lastRefusal(pc, mark) or {}).reason == "no_chips" and C.players[pc].table == nil)
setChips(pc, 10000)
sit(pc, PK, 5, { buyin = 20 * bbAmt })
check("poker chairs: the chair posture", played[#played].profile == "chair")
-- the rigged hand: button seat 1, small blind seat 3, big blind seat 5; Jon (20 BB) goes all in, Ivy calls, Hank folds
local deck = {
    "AS", "KD", "QC",          -- first card to seat 3 (SB), 5 (BB), 1 (button)
    "AH", "KH", "2C",          -- second card
    "3D",                      -- burn
    "AD", "7S", "8C",          -- flop
    "4D", "KS",                -- burn, turn
    "5D", "2S",                -- burn, river
}
local realShoe = R.shoe
R.shoe = function(decks, rnd) if decks == 1 and deck then local d_ = deck deck = nil return d_ end return realShoe(decks, rnd) end
check("the first hand starts", waitPhase(PK, "preflop", 12000))
local ps = live(PK).st.ps
check("button seat 1, blinds from seats 3 and 5", live(PK).st.button == 1 and live(PK).st.sbSeat == 3 and live(PK).st.bbSeat == 5
    and ps[3].bet == PK.limits[1] and ps[5].bet == bbAmt)
run(3000)
v = lastState(pb, PK.id)
check("Ivy sees her own cards, the others' face down", v.seats[3].cards[1] == "AS" and v.seats[1].cards[1] == "??" and v.seats[5].cards[2] == "??",
    { v.seats[3].cards, v.seats[1].cards })
check("Hank (the button) acts first before the flop with three players", live(PK).st.toAct == 1)
mark = #H.sent
act(pb, PK, "call")
check("Ivy cannot act out of turn", (lastRefusal(pb, mark) or {}).reason == "not_your_turn")
act(pa, PK, "raise", { to = bbAmt * 3 })
run(400)
check("Hank raises to 3 BB", ps[1].bet == bbAmt * 3 and live(PK).st.toAct == 3)
mark = #H.sent
act(pb, PK, "raise", { to = bbAmt * 4 })
check("a raise under the minimum (the last raise: 2 BB) is refused", (lastRefusal(pb, mark) or {}).reason == "too_small")
act(pb, PK, "call")
run(400)
check("Ivy calls; Jon (big blind) to act", live(PK).st.toAct == 5)
act(pc, PK, "allin")
run(400)
check("Jon's all-in (20 BB) is a full raise: Hank and Ivy act again", ps[5].allin == true and live(PK).st.current == 20 * bbAmt
    and live(PK).st.toAct == 1, { ps[5].allin, live(PK).st.current, live(PK).st.toAct })
act(pa, PK, "fold")
run(400)
act(pb, PK, "call")
run(400)
check("Ivy and Jon are all in for 20 BB... Ivy has more: the flop comes", live(PK).st.phase ~= "preflop")
-- Ivy (40 BB) and Jon (all in) -- with one player able to act the board runs out
check("the hand reaches the showdown", waitPhase(PK, "showdown", 30000))
run(200)
v = lastState(pa, PK.id)
-- Ivy: AS AH + AD -> three aces; Jon: KD KH + KS -> three kings; Ivy wins the main pot
local pot = 3 * bbAmt + 20 * bbAmt * 2
check("three aces beat three kings: Ivy wins " .. pot, ps[3].won == pot and v.seats[3].hand == "Three of a kind, Aces"
    and v.seats[5].hand == "Three of a kind, Kings", { ps[3].won, v.seats[3].hand, v.seats[5].hand })
check("at the showdown everyone sees both hands", v.seats[3].cards[1] == "AS" and v.seats[5].cards[1] == "KD")
check("stacks: Hank 97 BB, Ivy 40 + 20 + 3 BB, Jon 0", ps[1].stack == 97 * bbAmt and ps[3].stack == 63 * bbAmt and ps[5].stack == 0,
    { ps[1].stack, ps[3].stack, ps[5].stack })
waitPhase(PK, "between", 10000)
check("Jon, out of chips, sits out until he buys in again", ps[5].out == true)
act(pc, PK, "topup", { amount = 50 * bbAmt })
check("a top-up between hands brings him back", ps[5].stack == 50 * bbAmt and ps[5].out == false and chips(pc) == 10000 - 70 * bbAmt)
check("the table's chips are the players' stacks", live(PK).escrow == ps[1].stack + ps[3].stack + ps[5].stack)
R.shoe = realShoe
-- side pots against brute force
local sp = R.sidePots({ [1] = 100, [2] = 300, [3] = 300, [4] = 50 }, { [1] = true, [2] = true, [3] = false, [4] = true })
check("side pots: 50 x4, 50 x3, 200 x2 (the folded seat's chips stay in)", #sp == 3 and sp[1].amount == 200 and sp[2].amount == 150
    and sp[3].amount == 400 and #sp[1].eligible == 3 and #sp[3].eligible == 1, sp)
-- (sim run B, r21: a folded big blind made "main pot 150, side pot 900" for the same two players) -- one pot
local sp1 = R.sidePots({ [3] = 500, [5] = 500, [7] = 50 }, { [3] = true, [5] = true, [7] = false })
check("side pots: a folded player's smaller bet makes no side pot (one pot of 1050 for seats 3 and 5)",
    #sp1 == 1 and sp1[1].amount == 1050 and #sp1[1].eligible == 2, sp1)
-- the evaluator against known hands
local function name(cards) local sc = R.best(cards) return R.describe(sc) end
check("the evaluator: royal flush, wheel, full house, two pair, kicker order",
    name({ "AS", "KS", "QS", "JS", "TS", "2D", "3C" }) == "Royal flush"
    and name({ "AD", "2C", "3H", "4S", "5D", "KC", "KD" }) == "Straight, Five high"
    and name({ "7D", "7C", "7H", "2S", "2D", "KC", "KD" }) == "Full house, Sevens full of Kings"
    and name({ "9D", "9C", "4H", "4S", "AD", "2C", "3D" }) == "Two pair, Nines and Fours"
    and R.compare(R.best({ "AD", "AC", "KH", "QS", "JD" }), R.best({ "AH", "AS", "KD", "QC", "TD" })) == 1)

-- ============================================================================================ the cashier
local CS = D.cashier[1]
local k = newPlayer("Kim")
run(50)
P[k].pos = { x = CS.x + 10, y = CS.y, z = CS.z }
mark = #H.sent
H.deliver("cp_games:cashier", k, {})
run(20)
check("the cashier's window answers only close by (and says so)", (lastRefusal(k, mark) or {}).reason == "too_far"
    and (lastRefusal(k, mark) or {}).text == "Walk up to the cashier's window first.", lastRefusal(k, mark))
P[k].pos = { x = CS.x, y = CS.y, z = CS.z }
H.deliver("cp_games:cashier", k, {})
run(20)
check("a full wallet gets nothing from the cashier", chips(k) == 10000)
setChips(k, 1234)
H.deliver("cp_games:cashier", k, {})
run(20)
check("the cashier tops a short wallet up to 10,000", chips(k) == 10000 and H.find("the cashier's daily top%-up") ~= nil)
setChips(k, 0)
H.deliver("cp_games:cashier", k, {})
run(20)
check("once a day", chips(k) == 0)
UNIX = UNIX + 86400
H.deliver("cp_games:cashier", k, {})
run(20)
check("the next day again", chips(k) == 10000)

-- ============================================================================================ staff
local admin = newPlayer("Admin")
run(20)
H.command("cp_chips", k, { tostring(k), "set", "999" })
run(20)
check("a player cannot change wallets", chips(k) == 10000 and H.find("cp_chips: admins only") ~= nil)
staff[admin] = { ["crystal_palace.admin"] = true }
H.command("cp_chips", admin, { tostring(k), "set", "999" })
run(20)
check("an admin sets a wallet", chips(k) == 999)
H.command("cp_chips", 0, { tostring(k), "add", "1" })
run(20)
check("the console adds to a wallet", chips(k) == 1000)
H.command("cp_tables", admin, { "status" })
run(20)
check("/cp_tables status lists the open tables", H.find("cp_tables: " .. BJ.id .. " blackjack") ~= nil)
-- a staff reset in the middle of a hand gives every chip back
waitPhase(BJ, "betting", 15000)
local ra = chips(a)
act(a, BJ, "bet", { amount = 200 })
H.command("cp_tables", admin, { "reset", BJ.id })
run(100)
check("a staff reset gives the bets back and the table starts again", chips(a) == ra and live(BJ).escrow == 0 and H.find("RESET %(staff reset") ~= nil)
check("Alice keeps her seat through a reset", C.players[a].table == BJ.id and live(BJ).seats[1] ~= nil)

-- ============================================================================================ robustness
local bads = { nil, 5, "x", {}, { table = 5 }, { table = BJ.id }, { table = BJ.id, seat = "1" }, { table = BJ.id, seat = 99 },
               { table = BJ.id, act = string.rep("x", 100) }, { table = BJ.id, act = "bet", amount = -5 },
               { table = BJ.id, act = "bet", amount = 0 / 0 }, { table = BJ.id, act = "bet", amount = 1e300 },
               { table = RO.id, act = "bet", key = { "n1" }, amount = 5 }, { table = "G999", act = "hit" } }
local e0 = errors()
for _, ev in ipairs({ "cp_games:sit", "cp_games:act", "cp_games:watch", "cp_games:leave", "cp_games:cashier", "cp_games:wallet" }) do
    for _, payload in ipairs(bads) do H.deliver(ev, a, payload) end
    H.deliver(ev, 0, {})
    H.deliver(ev, -3, {})
    H.deliver(ev, "abc", {})
end
run(500)
check("malformed asks from a game (and from no player) never break the server", errors() == e0, H.logs[#H.logs])
local flood = #H.sent
for _ = 1, 90 do H.deliver("cp_games:act", a, { table = BJ.id, act = "rebet" }) end
run(20)
local rate = 0
for _, m in ipairs(sentTo(a, "cp_games:refused", flood)) do if m.payload.reason == "rate" then rate = rate + 1 end end
check("a flood of asks is cut at the rate limit", rate >= 30, rate)

-- watching: a game near a table gets its play; one far away does not
local w = newPlayer("Watcher")
P[w].pos = { x = RO.x + 5, y = RO.y, z = RO.z }
mark = #H.sent
H.deliver("cp_games:watch", w, { RO.id, BJ.id })
run(300)
local got = {}
for _, m in ipairs(sentTo(w, "cp_games:state", mark)) do got[m.payload.id] = true end
check("a watcher 5 m from a table gets its play, not a table across the casino", got[RO.id] == true and (got[BJ.id] == nil
    or math.sqrt((BJ.x - RO.x) ^ 2 + (BJ.y - RO.y) ^ 2) < 40), got)

-- ============================================================================================ the long run: bots at every game
houseBase = house()
local bots = {}
local function pickTables(game, n)
    local out = {}
    for i = 2, #byGame[game] do
        if #out >= n then break end
        if not byGame[game][i].vip then out[#out + 1] = byGame[game][i] end      -- r22: the VIP rooms' tables have their own test
    end
    return out
end
local seatedBots = 0
for _, game in ipairs({ "blackjack", "baccarat", "roulette", "craps", "poker" }) do
    for _, t in ipairs(pickTables(game, 2)) do
        for n = 1, #t.seats do
            local pid = newPlayer(game .. "-" .. t.id .. "-" .. n, t, n)
            run(5)
            sit(pid, t, n, { buyin = t.limits[2] * (20 + math.random(80)) })
            bots[#bots + 1] = { pid = pid, t = t, n = n, game = game }
            seatedBots = seatedBots + 1
        end
    end
end
check("bots sit at two tables of each game (" .. seatedBots .. " seats)", seatedBots > 30)
local actsSent = 0
local ROU_KEYS = keys
local function botTurn(bot)
    local t, pid = bot.t, bot.pid
    local Tt = live(t)
    if not Tt or not C.players[pid] or C.players[pid].table ~= t.id then return end
    local s_ = Tt.st
    local L_ = t.limits
    local r_ = math.random(100)
    local function A(x, args)
        local req = { table = t.id, act = x }
        for k_, v_ in pairs(args or {}) do req[k_] = v_ end
        H.deliver("cp_games:act", pid, req)
        actsSent = actsSent + 1
    end
    if r_ <= 3 then A(({ "hit", "stand", "bet", "roll", "fold", "spin", "nonsense", "take" })[math.random(8)], { amount = math.random(-5, 50000), key = "n" .. math.random(0, 40), spot = "pass" }) return end
    if bot.game == "blackjack" then
        if s_.phase == "betting" or s_.phase == "idle" then
            if (s_.bets[bot.n] or 0) == 0 and math.random(3) == 1 then A("bet", { amount = L_[1] * math.random(1, 5) })
            elseif (s_.bets[bot.n] or 0) > 0 and math.random(4) == 1 then A("deal") end
        elseif s_.phase == "insurance" then A(math.random(2) == 1 and "insure" or "noinsure")
        elseif s_.phase == "players" and s_.turn and s_.turn.seat == bot.n then
            local hand = s_.hands[bot.n][s_.turn.hand]
            local tt = R.bjTotal(hand.cards)
            local choice = tt < 12 and "hit" or (tt < 17 and (({ "hit", "stand", "double", "split" })[math.random(4)]) or "stand")
            if math.random(10) == 1 then choice = "split" end
            A(choice)
        end
    elseif bot.game == "baccarat" then
        if s_.phase == "betting" or s_.phase == "idle" then
            if math.random(3) == 1 then A("bet", { spot = ({ "player", "banker", "tie", "ppair", "bpair" })[math.random(5)], amount = L_[1] * math.random(1, 3) })
            elseif math.random(5) == 1 then A("deal") elseif math.random(30) == 1 then A("clear") elseif math.random(20) == 1 then A("rebet") end
        end
    elseif bot.game == "roulette" then
        if s_.phase == "betting" or s_.phase == "idle" then
            local rr = math.random(10)
            if rr <= 4 then A("bet", { key = ROU_KEYS[math.random(#ROU_KEYS)], amount = L_[1] * math.random(1, 4) })
            elseif rr == 5 then A("spin") elseif rr == 6 and math.random(5) == 1 then A("undo") elseif rr == 7 and math.random(8) == 1 then A("clear")
            elseif rr == 8 and math.random(6) == 1 then A("rebet") elseif rr == 9 and math.random(10) == 1 then A("double") end
        end
    elseif bot.game == "craps" then
        if s_.phase == "betting" or s_.phase == "result" or s_.phase == "idle" then
            local rr = math.random(14)
            local spots = { "pass", "dontpass", "odds", "field", "any7", "anycraps", "place4", "place5", "place6", "place8", "place9", "place10", "hard4", "hard6", "hard8", "hard10" }
            if rr <= 4 then A("bet", { spot = spots[math.random(#spots)], amount = L_[1] * math.random(1, 3) })
            elseif rr <= 7 and s_.shooter == bot.n then A("roll")
            elseif rr == 8 and math.random(4) == 1 then A("take", { spot = spots[math.random(#spots)] })
            elseif rr == 9 and s_.point == nil and s_.shooter == bot.n then A("bet", { spot = "pass", amount = L_[1] }) end
        end
    elseif bot.game == "poker" then
        if s_.toAct == bot.n then
            local p = s_.ps[bot.n]
            local rr = math.random(10)
            if rr <= 2 then A("fold") elseif rr <= 5 then A("call") elseif rr <= 6 then A("check")
            elseif rr <= 8 then A("raise", { to = s_.current + s_.minRaise * math.random(1, 3) })
            elseif rr == 9 then A("allin") else A("raise", { to = math.random(1, 10) }) end
        elseif s_.phase == "between" and s_.ps[bot.n] and s_.ps[bot.n].stack < t.limits[2] * 30 and math.random(3) == 1 then
            A("topup", { amount = t.limits[2] * 40 })
        elseif s_.ps[bot.n] and s_.ps[bot.n].out and math.random(10) == 1 then
            A("sitout", { on = false })
        end
    end
end
local okConserve, firstBad = true, nil
local base = wallets() + onTables() + house()
local ticks = 0
local simMs = 3 * 3600 * 1000
local untilAt = H.now + simMs
while H.now < untilAt do
    for _, bot in ipairs(bots) do
        if math.random(3) == 1 then botTurn(bot) end
        -- some get up and sit down again, some drop off the server and come back
        if math.random(4000) == 1 and C.players[bot.pid] and C.players[bot.pid].table then
            H.deliver("cp_games:leave", bot.pid, {})
        elseif math.random(9000) == 1 and C.players[bot.pid] then
            AddEventHandler = AddEventHandler
            for _, fn in ipairs(H.handlers["playerDropped"] or {}) do
                CreateThread(function() source = bot.pid fn() end)
            end
        elseif C.players[bot.pid] == nil or (C.players[bot.pid].table == nil and math.random(50) == 1) then
            H.deliver("cp_games:hello", bot.pid, {})
            run(5)
            if live(bot.t) == nil or live(bot.t).seats[bot.n] == nil then sit(bot.pid, bot.t, bot.n, { buyin = bot.t.limits[2] * 50 }) end
        end
        -- a bot that runs dry gets more chips from the cashier's staff (counted as chips handed out)
        if chips(bot.pid) < 200 and math.random(20) == 1 then
            local addv = 5000
            C.wallet.adjust("license:test" .. bot.pid, "add", addv, "test", bot.pid)
            base = base + addv
        end
    end
    run(400)
    ticks = ticks + 1
    if ticks % 50 == 0 then
        local now_ = wallets() + onTables() + house()
        local okE, whyE = seatEscrowOk()
        if now_ ~= base or not okE then
            okConserve = false
            firstBad = firstBad or { at = H.now, total = now_, base = base, escrow = whyE }
        end
    end
end
local rounds = C.ledger.rounds
check(("3 simulated hours of bots at 10 tables: %d rounds, %d asks, no errors"):format(rounds, actsSent), errors() == 0 and rounds > 500,
    { errors(), rounds, H.find("ERROR") and H.logs[H.find("ERROR")] })
check("every 20 s of it: wallets + tables + the house's take never changed, each table's chips are its seats' chips", okConserve, firstBad)
local perGame = {}
for _, Tt in pairs(C.live) do perGame[Tt.game] = (perGame[Tt.game] or 0) + Tt.rounds end
check("every game played rounds", (perGame.blackjack or 0) > 20 and (perGame.baccarat or 0) > 20 and (perGame.roulette or 0) > 20
    and (perGame.craps or 0) > 50 and (perGame.poker or 0) > 20, perGame)
-- everyone gets up: nothing may be left on any table
for _, bot in ipairs(bots) do
    if C.players[bot.pid] and C.players[bot.pid].table then H.deliver("cp_games:leave", bot.pid, {}) end
end
for _, pid in ipairs({ a, r1, d1p, pa, pb, pc, c1, c2 }) do
    if C.players[pid] and C.players[pid].table then H.deliver("cp_games:leave", pid, {}) end
end
run(60000)
check("once everyone has left and the rounds are settled, no chip is left on any table", onTables() == 0, onTables())
check("and the chips add up: wallets + the house's take = everything ever handed out", wallets() + house() == base, { wallets(), house(), base })
check("every seat posture played was stopped", #stopped >= 1 and #stopped <= #played)
local hb_ = house() - houseBase
check(("the house's take over the long run is plausible (%+d)"):format(hb_), math.abs(hb_) < 5000000)

-- a restart keeps the wallets (the store), and a wallet record survives the round trip
local w1 = C.wallet.decode(C.wallet.encode({ chips = 123456, day = 20001, best = 999, rounds = 42, won = 5000, lost = 4000 }))
check("the wallet record survives encode/decode", w1 and w1.chips == 123456 and w1.day == 20001 and w1.rounds == 42)
check("unreadable records are refused", C.wallet.decode("2;5") == nil and C.wallet.decode("1;x;1;1;1;1;1") == nil and C.wallet.decode(nil) == nil)
-- the resource stops with chips on a table: they go back
waitPhase(BJ, "betting", 20000)
if not (C.players[a] and C.players[a].table) then sit(a, BJ, 1) end
waitPhase(BJ, "betting", 20000)
local sa = chips(a)
act(a, BJ, "bet", { amount = 300 })
for _, fn in ipairs(H.handlers["onResourceStop"] or {}) do fn(GetCurrentResourceName()) end
run(10)
check("stopping the resource gives the chips on the tables back and saves the wallets", chips(a) == sa and H.find("stopped: ") ~= nil
    and H.find("wallets: %d+ saved %(resource stop%)") ~= nil)
check("the whole run logged no errors", errors() == 0, errors())
return results
end
return T
