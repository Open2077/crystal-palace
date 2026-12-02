-- crystal_palace_games server (r36): the SLOT MACHINES end to end (server/slots.lua, shared/slots.lua). Run by
-- run_tests.py after harness.lua with the games' shared scripts and server scripts. Players are fake positions at the
-- machines' stools; Open77.kvp, animations, acl and notifications are recorded stand-ins (games_server_test.lua's).
-- The reels are rigged where a test needs a known outcome (C.rnd); every game's return is reckoned exactly (the reels'
-- compositions) and checked against a long run of spins; no chip is ever made or lost (every wallet, every machine's
-- chips and the house's take add up).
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
local SL = CasinoSlots
-- an ask, then long enough for the table's next view to go out (config.flushMs)
local actRaw = act
act = function(pid, t, a, args) actRaw(pid, t, a, args) run(cfg.flushMs + 20) end

-- ============================================================================================ the machines
run(50)
START_TOTAL = wallets()
local byTheme, nSlots, framesOk = {}, 0, true
for _, t in ipairs(D.tables) do
    if t.game == "slots" then
        nSlots = nSlots + 1
        byTheme[t.theme] = (byTheme[t.theme] or 0) + 1
        -- the stool straight in front of the machine's face, 0.74 m out, the sitter facing it
        local a = math.rad(t.yaw)
        local fx, fy = -math.sin(a), math.cos(a)
        local dx, dy = t.seats[1].x - t.x, t.seats[1].y - t.y
        local along, across = dx * fx + dy * fy, math.abs(-dx * fy + dy * fx)
        local sa = math.rad(t.seats[1].yaw)
        local back = (-math.sin(sa)) * fx + math.cos(sa) * fy
        if math.abs(along - 0.739) > 0.01 or across > 0.01 or back > -0.999 or #t.seats ~= 1 or t.seats[1].type ~= "stool" then
            framesOk = false
        end
    end
end
check("r36 slots: 1536 machines in the Galleria's slots halls, 384 of each game (one per look)", nSlots == 1536 and
    byTheme.neon == 384 and byTheme.crystal == 384 and byTheme.combat == 384 and byTheme.jackpot == 384,
    { nSlots, byTheme.neon, byTheme.crystal, byTheme.combat, byTheme.jackpot })
check("r36 slots: every machine faces its stool, 0.74 m out, the sitter facing the machine", framesOk)
check("r36 slots: the start line names the games", H.find("games: baccarat, blackjack, craps, poker, pool, roulette, slots") ~= nil)

-- every strip: the scatter and the jackpot never twice in a reel's window; every symbol on the reels is known
local stripsOk = true
for _, id in ipairs(SL.ORDER) do
    local G = SL.THEMES[id]
    for r = 1, G.reels do
        local st, n = G.strips[r], #G.strips[r]
        for i = 1, n do
            if not G.symbols[st[i]] then stripsOk = false end
            for _, sp in ipairs({ G.scatter and G.scatter.sym, G.jackpot and G.jackpot.sym }) do
                if sp and st[i] == sp then
                    for k = 1, G.rows - 1 do if st[((i - 1 + k) % n) + 1] == sp then stripsOk = false end end
                end
            end
        end
    end
end
check("r36 slots: the strips: every symbol known, a scatter or a jackpot symbol never twice in view", stripsOk)

-- the exact return of each game (the reels' compositions: a line by enumeration, the scatter by convolution, the free
-- spins as a geometric series) -- what each game's config says, 93-96 %
local exact = {}
for _, id in ipairs(SL.ORDER) do
    local G = SL.THEMES[id]
    local comp = {}
    for r = 1, G.reels do
        local c, n = {}, #G.strips[r]
        for _, s in ipairs(G.strips[r]) do c[s] = (c[s] or 0) + 1 end
        local list = {}
        for s, k in pairs(c) do list[#list + 1] = { s, k / n, k } end
        table.sort(list, function(x, y) return x[1] < y[1] end)
        comp[r] = { list = list, c = c, n = n }
    end
    local Eline, syms = 0, {}
    local function rec(r, p)
        if r > G.reels then Eline = Eline + p * SL.lineWin(G, syms) return end
        for _, e in ipairs(comp[r].list) do syms[r] = e[1] rec(r + 1, p * e[2]) end
    end
    rec(1, 1.0)
    local Esc, F, Pjp = 0, 0, nil
    if G.scatter then
        local dist = { [0] = 1.0 }
        for r = 1, G.reels do
            local q = G.rows * (comp[r].c[G.scatter.sym] or 0) / comp[r].n
            local nd = {}
            for k, p in pairs(dist) do nd[k] = (nd[k] or 0) + p * (1 - q) nd[k + 1] = (nd[k + 1] or 0) + p * q end
            dist = nd
        end
        for k, p in pairs(dist) do Esc = Esc + p * (G.scatter.pays[k] or 0) F = F + p * (G.scatter.free[k] or 0) end
    end
    if G.jackpot then
        Pjp = 1
        for r = 1, G.reels do Pjp = Pjp * G.rows * (comp[r].c[G.jackpot.sym] or 0) / comp[r].n end
    end
    local mult = G.scatter and G.scatter.mult or 1
    exact[id] = { rtp = (Eline + Esc) * (1 + F * mult / (1 - F)), F = F, Pjp = Pjp }
end
local exactOk = true
for _, id in ipairs(SL.ORDER) do
    local e = exact[id]
    if math.abs(e.rtp - SL.THEMES[id].rtp) > 0.0005 or e.rtp < 0.93 or e.rtp > 0.965 then exactOk = false end
end
check(("r36 slots: each game's exact return as its config says: NEON SEVENS %.2f%%, CRYSTAL FORTUNE %.2f%%, COMBAT ZONE %.2f%%, "
    .. "NIGHT CITY JACKPOT %.2f%% (+ the jackpot's share; it hits 1 in %.0f spins)"):format(exact.neon.rtp * 100,
    exact.crystal.rtp * 100, exact.combat.rtp * 100, exact.jackpot.rtp * 100, 1 / exact.jackpot.Pjp), exactOk)

-- the evaluation against the rules, hand-made grids: lines from the leftmost reel, the wild standing in, the wilds
-- alone (COMBAT ZONE's skull), the scatter anywhere, the jackpot on every reel
local function stopsFor(G, want)          -- the stops that show `want[r]` (a column of rows) on each reel
    local stops = {}
    for r = 1, G.reels do
        local st, n = G.strips[r], #G.strips[r]
        for i = 1, n do
            local okc = true
            for row = 1, G.rows do
                if want[r][row] ~= "*" and st[((i + row - 2) % n) + 1] ~= want[r][row] then okc = false break end
            end
            if okc then stops[r] = i break end
        end
        if not stops[r] then return nil, r end
    end
    return stops
end
local function firstStopWith(G, r, sym, row)
    local st, n = G.strips[r], #G.strips[r]
    for i = 1, n do if st[((i + row - 2) % n) + 1] == sym then return i end end
end
-- r37: a stop that shows no `sym` in any of its three rows (a free spin that must not land the feature again: with random
-- stops it did, now and then -- 8 more free spins, and the count the checks expect was off)
local function firstStopWithout(G, r, sym)
    local st, n = G.strips[r], #G.strips[r]
    for i = 1, n do
        local seen = false
        for row = 1, 3 do if st[((i + row - 2) % n) + 1] == sym then seen = true end end
        if not seen then return i end
    end
end
local N = SL.THEMES.neon
-- three sevens on the middle row (each reel's stop with S7 in row 2)
local st7 = { firstStopWith(N, 1, "S7", 2), firstStopWith(N, 2, "S7", 2), firstStopWith(N, 3, "S7", 2) }
local e7 = SL.evaluate(N, st7)
local mid7 = false
for _, w in ipairs(e7.wins) do if w.line == 1 and w.sym == "S7" and w.n == 3 and w.mult == 100 then mid7 = true end end
check("r36 slots: NEON SEVENS: three sevens on the middle line pay 100 line bets (the stake 50: 1,000 chips with 5 lines)",
    mid7 and SL.payOf(N, { lineMult = 100, scatter = nil }, 50) == 1000, e7.wins)
-- a wild standing in for the third seven
local stW = { st7[1], st7[2], firstStopWith(N, 3, "WD", 2) }
local eW = SL.evaluate(N, stW)
local wildIn = false
for _, w in ipairs(eW.wins) do if w.line == 1 and w.sym == "S7" and w.n == 3 then wildIn = true end end
check("r36 slots: the wild stands in for a seven", wildIn, eW.wins)
-- cherries: two from the left pay 2, not from the middle
local lw1 = SL.lineWin(N, { "CH", "CH", "BR" })
local lw2 = SL.lineWin(N, { "BR", "CH", "CH" })
check("r36 slots: two cherries from the leftmost reel pay 2 line bets; not from the second reel", lw1 == 2 and lw2 == 0, { lw1, lw2 })
local CZ = SL.THEMES.combat
check("r36 slots: COMBAT ZONE: five skulls pay 1000 on their own; skull skull badge... pays the badge (25 for three); "
    .. "three skulls then a knife: the skulls' 30 (more than the knife's 15 for four)",
    SL.lineWin(CZ, { "SK", "SK", "SK", "SK", "SK" }) == 1000 and SL.lineWin(CZ, { "SK", "SK", "BD", "AM", "KN" }) == 25
    and SL.lineWin(CZ, { "SK", "BD", "BD", "AM", "KN" }) == 25 and SL.lineWin(CZ, { "SK", "SK", "SK", "KN", "AM" }) == 30,
    { SL.lineWin(CZ, { "SK", "SK", "BD", "AM", "KN" }), SL.lineWin(CZ, { "SK", "BD", "BD", "AM", "KN" }) })
check("r36 slots: the wild never stands in for the scatter", SL.lineWin(CZ, { "GR", "SK", "SK", "AM", "AM" }) == 0 and
    SL.lineWin(SL.THEMES.crystal, { "SC", "WD", "SC", "TN", "JK" }) == 0)
local JPG = SL.THEMES.jackpot
check("r36 slots: NIGHT CITY JACKPOT: three jackpot symbols on a line pay 20, four 200; the wild does not stand in for it",
    SL.lineWin(JPG, { "JP", "JP", "JP", "CN", "DC" }) == 20 and SL.lineWin(JPG, { "JP", "JP", "JP", "JP", "DC" }) == 200
    and SL.lineWin(JPG, { "JP", "NE", "JP", "CN", "DC" }) == 0)

-- ============================================================================================ a player at a machine
local function machine(theme, k)
    local n = 0
    for _, t in ipairs(D.tables) do
        if t.game == "slots" and t.theme == theme then n = n + 1 if n == (k or 1) then return t end end
    end
end
local MN, MC, MZ, MJ = machine("neon"), machine("crystal"), machine("combat"), machine("jackpot")
local p1 = newPlayer("Vee", MN, 1)
run(20)
sit(p1, MN, 1)
check("r36 slots: a player sits at a NEON SEVENS machine (the bar posture on its stool)", C.players[p1].table == MN.id and
    played[#played].profile == "barsit", C.players[p1].table)
run(150)
local v = lastState(p1, MN.id)
check("r36 slots: the view: the game, its reels' strips, its lines and paytable, the stakes within the limits",
    v and v.slots and v.slots.theme.name == "NEON SEVENS" and #v.slots.theme.strips == 3 and #v.slots.theme.lines == 5 and
    #v.slots.bets == 8 and v.slots.bets[1] == 10 and v.slots.bets[8] == 2000 and v.slots.bet == 10 and #v.slots.theme.paytable == 6,
    v and v.slots and ("%s %d %d %d %s %d"):format(v.slots.theme.name, #v.slots.theme.strips, #v.slots.theme.lines, #v.slots.bets,
    tostring(v.slots.bet), #v.slots.theme.paytable) or tostring(v))
-- a stake that is not offered is refused; one that is is kept
local mark = #H.sent + 1
act(p1, MN, "bet", { amount = 33 })
check("r36 slots: a stake the machine does not offer is refused", (lastRefusal(p1, mark) or {}).reason == "bad_request")
act(p1, MN, "bet", { amount = 50 })
v = lastState(p1, MN.id)
check("r36 slots: the stake is kept (50)", v.slots.bet == 50, v.slots.bet)
-- rig three sevens on the middle line: 50 staked, 1,000 back
local q = { st7[1], st7[2], st7[3] }
C.rnd = function(n) local x = table.remove(q, 1) return x and math.min(n, x) or math.random(n) end
local before = chips(p1)
local want7 = SL.payOf(N, SL.evaluate(N, st7), 50)
act(p1, MN, "spin")
C.rnd = math.random
v = lastState(p1, MN.id)
check("r36 slots: three sevens on the middle line (and what the rows above and below make): 50 staked, " .. want7 ..
    " paid at once (the wallet), the spin's result in the view",
    want7 >= 1000 and chips(p1) == before - 50 + want7 and v.slots.last and v.slots.last.win == want7 and v.slots.last.bet == 50 and
    v.slots.last.stops[1] == st7[1] and v.slots.last.grid[1][2] == "S7", { chips(p1), before, v.slots.last and v.slots.last.win })
check("r36 slots: the spin is logged with the stake, the middle row and the win",
    H.find(MN.id .. " slots: seat 1 %(Vee%) spins 50 on NEON SEVENS: %[S7 S7 S7%] %-> [%d,]+ %(line 1 3xS7") ~= nil)
-- the next spin waits for the reels on the screen (spinMs)
mark = #H.sent + 1
act(p1, MN, "spin")
check("r36 slots: a spin while the reels still turn is refused (busy)", (lastRefusal(p1, mark) or {}).reason == "busy")
run(cfg.slots.spinMs)
mark = #H.sent + 1
act(p1, MN, "spin")
check("r36 slots: ... and taken once they have stopped", lastRefusal(p1, mark) == nil and (lastState(p1, MN.id).slots.last or {}).id == 2,
    tostring(lastRefusal(p1, mark) and lastRefusal(p1, mark).reason) .. " " .. tostring((lastState(p1, MN.id).slots.last or {}).id))
-- not enough chips
run(cfg.slots.spinMs)
setChips(p1, 20)
mark = #H.sent + 1
act(p1, MN, "spin")
check("r36 slots: a stake the wallet will not cover is refused (no chips taken)", (lastRefusal(p1, mark) or {}).reason ~= nil and chips(p1) == 20,
    lastRefusal(p1, mark))
setChips(p1, 10000)
H.deliver("cp_games:leave", p1, {})
run(50)

-- free spins: CRYSTAL FORTUNE, three stars on reels 1-3 (rows 1, 2, 3): 2 x the stake paid and 8 free spins x2
local CG = SL.THEMES.crystal
local p2 = newPlayer("Panam", MC, 1)
run(20)
sit(p2, MC, 1)
act(p2, MC, "bet", { amount = 100 })
local qs = { firstStopWith(CG, 1, "SC", 1), firstStopWith(CG, 2, "SC", 2), firstStopWith(CG, 3, "SC", 3), 1, 1 }
C.rnd = function(n) local x = table.remove(qs, 1) return x and math.min(n, x) or math.random(n) end
before = chips(p2)
act(p2, MC, "spin")
C.rnd = math.random
v = lastState(p2, MC.id)
check("r36 slots: three stars: 2 x the stake paid (with any line win), 8 free spins, every win in them x2",
    v.slots.last.scatter.n == 3 and v.slots.last.feature == 8 and v.slots.free and v.slots.free.left == 8 and v.slots.free.mult == 2
    and chips(p2) == before - 100 + v.slots.last.win and v.slots.last.win >= 200, { v.slots.last.scatter and v.slots.last.scatter.n, v.slots.free })
check("r36 slots: the feature is logged", H.find(MC.id .. " slots: seat 1 %(Panam%) spins 100 on CRYSTAL FORTUNE: .- %-%- FREE SPINS: %+8") ~= nil)
-- a free spin costs nothing (its stops show no star: it cannot land the feature again)
run(cfg.slots.featureMs)
before = chips(p2)
local qf = {}
for r = 1, #CG.strips do qf[r] = firstStopWithout(CG, r, "SC") end
C.rnd = function(n) local x = table.remove(qf, 1) return x and math.min(n, x) or math.random(n) end
act(p2, MC, "spin")
C.rnd = math.random
v = lastState(p2, MC.id)
check("r36 slots: a free spin takes no stake, pays x2, one fewer left", v.slots.last.free == true and v.slots.free.left == 7 and
    chips(p2) == before + v.slots.last.win and v.slots.last.mult == 2, ("free %s, left %s, chips %+d, win %s, mult %s"):format(
    tostring(v.slots.last.free), tostring(v.slots.free and v.slots.free.left), chips(p2) - before, tostring(v.slots.last.win),
    tostring(v.slots.last.mult)))
-- getting up with free spins left: played out and paid on the spot
run(cfg.slots.spinMs)
before = chips(p2)
local paidBefore = C.slotStats.paid
H.deliver("cp_games:leave", p2, {})
run(50)
check("r36 slots: getting up with 7 free spins left: they are played out and paid (none lost)",
    H.find(MC.id .. " slots: seat 1 got up %(left the table%) with 7 free spin%(s%) left: played out") ~= nil and
    chips(p2) - before == C.slotStats.paid - paidBefore, ("%+d chips, %d paid"):format(chips(p2) - before, C.slotStats.paid - paidBefore))

-- the jackpot: NIGHT CITY JACKPOT, a jackpot symbol in view on every reel; the pool fed by every stake, kept in the store
local p3 = newPlayer("Judy", MJ, 1)
run(20)
sit(p3, MJ, 1)
act(p3, MJ, "bet", { amount = 1000 })
local pool0 = C.slotJackpot("jackpot")
act(p3, MJ, "spin")
local pool1 = C.slotJackpot("jackpot")
check("r36 slots: the jackpot starts at its seed and every stake feeds it (1.5%: +15 on 1,000), kept in the resource's store",
    pool0 == cfg.slots.jackpotSeed and (pool1 == pool0 + 15 or lastState(p3, MJ.id).slots.last.jackpot ~= nil) and
    tonumber(KV["slots:jackpot:jackpot"]) == pool1, { pool0, pool1, KV["slots:jackpot:jackpot"] })
run(cfg.slots.featureMs)
local JG = SL.THEMES.jackpot
local qj = {}
for r = 1, JG.reels do qj[r] = firstStopWith(JG, r, "JP", 1 + (r % 3)) end
C.rnd = function(n) local x = table.remove(qj, 1) return x and math.min(n, x) or math.random(n) end
before = chips(p3)
local poolNow = C.slotJackpot("jackpot") + 15
act(p3, MJ, "spin")
C.rnd = math.random
v = lastState(p3, MJ.id)
check("r36 slots: a jackpot symbol on every reel: the whole pool paid (with the lines), the pool back to its seed, the "
    .. "player told", v.slots.last.jackpot == poolNow and chips(p3) == before - 1000 + v.slots.last.win and
    C.slotJackpot("jackpot") == cfg.slots.jackpotSeed and #(v.slots.last.jackpotAt or {}) == 5 and
    (notes[p3] or {})[#(notes[p3] or {})]:find("JACKPOT!") ~= nil and H.find("JACKPOT: Judy won") ~= nil,
    { v.slots.last.jackpot, poolNow, chips(p3) - before })
H.deliver("cp_games:leave", p3, {})
run(50)

-- a player who is not at the machine cannot spin it; a slot machine is not followed by onlookers
local p4 = newPlayer("Kerry", MZ, 1)
run(20)
mark = #H.sent + 1
act(p4, MZ, "spin")
check("r36 slots: a spin from someone not seated at the machine is refused", (lastRefusal(p4, mark) or {}).reason == "not_seated")
H.deliver("cp_games:watch", p4, { MZ.id, MN.id })
run(50)
check("r36 slots: watching a slot machine is refused (only its player follows it)", not (C.live[MZ.id] and C.live[MZ.id].watchers[p4]))

-- ============================================================================================ the long run
-- bots at a machine of each game, 4000 spins each at random stakes: no error, every chip accounted for, each game's
-- return near its exact one (wide: free spins and big wins swing a short run)
local function spins(pid, t, n)
    local G = SL.THEMES[t.theme]
    local staked0, paid0 = C.slotStats.staked, C.slotStats.paid
    for i = 1, n do
        local bets = { 10, 20, 50, 100 }
        if i % 50 == 1 then act(pid, t, "bet", { amount = bets[math.random(#bets)] }) end
        setChips(pid, 1000000)
        H.deliver("cp_games:act", pid, { table = t.id, act = "spin" })
        run(math.max(cfg.slots.spinMs, cfg.slots.featureMs) + 10)
    end
    return C.slotStats.staked - staked0, C.slotStats.paid - paid0
end
local results36 = {}
for _, t in ipairs({ MN, MC, MZ, MJ }) do
    local pid = newPlayer("bot-" .. t.theme, t, 1)
    run(20)
    sit(pid, t, 1)
    local s_, p_ = spins(pid, t, 4000)
    results36[t.theme] = p_ / math.max(1, s_)
    H.deliver("cp_games:leave", pid, {})
    run(50)
end
check(("r36 slots: 4000 spins at each game (a short run: free spins and big wins swing it): NEON %.0f%%, CRYSTAL %.0f%%, "
    .. "COMBAT %.0f%%, JACKPOT %.0f%%; no error"):format(results36.neon * 100, results36.crystal * 100, results36.combat * 100,
    results36.jackpot * 100), errors() == 0 and results36.neon > 0.6 and results36.neon < 1.4 and results36.crystal > 0.5 and
    results36.crystal < 1.6 and results36.combat > 0.5 and results36.combat < 1.6 and results36.jackpot > 0.5 and results36.jackpot < 1.6)
local ok_, why_ = seatEscrowOk()
check("r36 slots: no chip made or lost: the machines hold nothing between spins", ok_ and onTables() == 0, why_)
check("r36 slots: the summary line", C.slotsSummary():find("^slots: %d+ spins %(%d+ free%)") ~= nil, C.slotsSummary())
check("r36 slots: no Lua errors", errors() == 0, errors())
return results
end

return T
