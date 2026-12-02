-- Crystal Palace table games (server): the SLOT MACHINES (r36). The owner (2026-12-01): "make new slot machine games
-- fully working end to end". Every machine of the Galleria Casino's slots halls is a one-seat "table" (shared/tables.lua:
-- game "slots", its look's game -- shared/slots.lua: NEON SEVENS, CRYSTAL FORTUNE, COMBAT ZONE, NIGHT CITY JACKPOT).
-- A player sits on the machine's stool (the bar posture), picks a stake (the machine's limits) and spins: each spin
-- takes the stake from their chips, stops the reels at random (the dealer's math.random), pays the lines, the scatter
-- and the jackpot at once (shared/slots.lua) -- the reels then turn on their screen for config.slots.spinMs while the
-- next spin waits. Free spins (the scatter) play at the stake that won them, every win multiplied; a player who gets up
-- with free spins left has them played out and paid on the spot. NIGHT CITY JACKPOT's progressive pool is one for all
-- its machines: seeded, fed jackpotShare of every stake, kept in the resource's store across restarts. Every spin is
-- logged (stake, the symbols on the middle row, the win and what made it), every feature and jackpot loudly.
local cfg, C, SL = CasinoConfig.slots, Casino, CasinoSlots
local E = {}
C.engines.slots = E

local KVP = type(Open77) == "table" and type(Open77.kvp) == "table" and Open77.kvp or nil
local pools = {}          -- theme id -> the progressive jackpot (chips)
local stats = { spins = 0, free = 0, staked = 0, paid = 0, features = 0, jackpots = 0, jackpotPaid = 0 }
C.slotStats = stats

local function poolOf(theme)
    if pools[theme] == nil then
        local v = nil
        if KVP and type(KVP.get) == "function" then
            local ok, got = pcall(KVP.get, "slots:jackpot:" .. theme)
            v = ok and tonumber(got) or nil
        end
        pools[theme] = math.max(cfg.jackpotSeed, math.floor(v or cfg.jackpotSeed))
    end
    return pools[theme]
end
local function savePool(theme)
    if KVP and type(KVP.set) == "function" then pcall(KVP.set, "slots:jackpot:" .. theme, tostring(pools[theme])) end
end
C.slotJackpot = poolOf

local function themeOf(T) return SL.THEMES[T.def.theme or SL.THEME_OF_LOOK[T.def.look or ""] or "neon"] or SL.THEMES.neon end

--- The stakes this machine takes (config.slots.bets within its limits).
local function betsFor(T)
    local out = {}
    for _, b in ipairs(cfg.bets) do
        if b >= T.def.limits[1] and b <= T.def.limits[2] then out[#out + 1] = b end
    end
    if #out == 0 then out[1] = T.def.limits[1] end
    return out
end

function E.init(T)
    local s = T.st
    s.phase, s.msg = "idle", "Take a seat to play."
    s.bet, s.free, s.last, s.session = {}, {}, {}, {}
    s.spins, s.busyUntil = 0, 0
end

--- Nothing to deal between spins: each spin is answered as it is asked (E.act).
function E.run(T, gen)
    T.st.phase = "idle"
    C.dirty(T)
end

local function middleRow(G, grid)
    local t = {}
    for r = 1, G.reels do t[r] = grid[r][2] or "?" end
    return table.concat(t, " ")
end

--- One spin for seat n (a paid one, or the next free spin). The result is kept for the view.
local function spinOnce(T, n, why)
    local s, G = T.st, themeOf(T)
    local seat = T.seats[n]
    local fs = s.free[n]
    local free = fs ~= nil and fs.left > 0
    local bet = free and fs.bet or (s.bet[n] or betsFor(T)[1])
    if not free then
        local okB, whyB, extra = C.checkBet(T, bet)
        if not okB then return false, whyB, extra end
        local okS, whyS = C.stake(T, n, bet, "slots spin")
        if not okS then return false, whyS end
        if G.jackpot then
            pools[G.id] = poolOf(G.id) + math.floor(bet * cfg.jackpotShare + 0.5)
        end
    else
        fs.left = fs.left - 1
        fs.played = (fs.played or 0) + 1
    end
    local res = SL.spin(G, C.rnd)
    local mult = free and fs.mult or 1
    local win = SL.payOf(G, res, bet, mult)
    local jackpotWon = 0
    if res.jackpot then
        jackpotWon = poolOf(G.id)
        win = win + jackpotWon
        pools[G.id] = cfg.jackpotSeed
        stats.jackpots, stats.jackpotPaid = stats.jackpots + 1, stats.jackpotPaid + jackpotWon
    end
    if G.jackpot then savePool(G.id) end
    local feature = nil
    if res.scatter and res.scatter.free > 0 then
        if not s.free[n] then s.free[n] = { left = 0, bet = bet, mult = G.scatter.mult, won = 0, played = 0 } end
        s.free[n].left = s.free[n].left + res.scatter.free
        feature = res.scatter.free
        stats.features = stats.features + 1
    end
    if free then fs.won = (fs.won or 0) + win end
    C.payout(T, n, free and 0 or bet, win, free and "slots free spin" or "slots spin")
    if seat and seat.key then C.wallet.result(seat.key, win - (free and 0 or bet)) end
    s.spins = s.spins + 1
    stats.spins = stats.spins + 1
    if free then stats.free = stats.free + 1 else stats.staked = stats.staked + bet end
    stats.paid = stats.paid + win
    local sess = s.session[n] or { spins = 0, staked = 0, won = 0, best = 0 }
    s.session[n] = sess
    sess.spins, sess.staked, sess.won = sess.spins + 1, sess.staked + (free and 0 or bet), sess.won + win
    if win > sess.best then sess.best = win end
    local last = { id = s.spins, stops = res.stops, grid = res.grid, wins = res.wins, win = win, bet = bet, free = free,
                   mult = mult, scatter = res.scatter, jackpot = res.jackpot and jackpotWon or nil,
                   jackpotAt = res.jackpot or nil, feature = feature,
                   freeLeft = s.free[n] and s.free[n].left or 0 }
    if s.free[n] and s.free[n].left <= 0 then
        last.freeDone = { won = s.free[n].won, played = s.free[n].played }
        C.tlog(T, "seat %d: free spins over: %d played, %s won", n, s.free[n].played or 0, C.fmt(s.free[n].won or 0))
        s.free[n] = nil
    end
    s.last[n] = last
    local parts = {}
    for _, w in ipairs(res.wins) do
        parts[#parts + 1] = ("line %d %dx%s"):format(w.line, w.n, w.sym)
    end
    if res.scatter and res.scatter.n >= 3 then parts[#parts + 1] = ("%d scatters"):format(res.scatter.n) end
    C.tlog(T, "seat %d (%s) %s %s on %s: [%s] -> %s%s%s%s%s", n, seat and seat.name or "?", free and "free spin" or "spins",
        C.fmt(bet), G.name, middleRow(G, res.grid), C.fmt(win), #parts > 0 and (" (" .. table.concat(parts, ", ") .. ")") or "",
        mult > 1 and (" x" .. mult) or "", feature and (" -- FREE SPINS: +" .. feature) or "",
        jackpotWon > 0 and (" -- JACKPOT " .. C.fmt(jackpotWon) .. "!") or "")
    if jackpotWon > 0 and seat and seat.pid then
        C.notify(seat.pid, "success", ("JACKPOT! %s chips on %s."):format(C.fmt(jackpotWon), G.name))
        C.log("JACKPOT: %s won %s chips on %s (%s)", tostring(seat.name), C.fmt(jackpotWon), G.name, T.id)
    end
    return true
end

function E.act(T, n, act, a)
    local s = T.st
    if act == "bet" then
        local amount = math.floor(tonumber(a.amount) or 0)
        for _, b in ipairs(betsFor(T)) do
            if b == amount then
                s.bet[n] = amount
                return true
            end
        end
        return false, "bad_request"
    elseif act == "spin" then
        if C.now() < s.busyUntil then return false, "busy" end
        local ok, why, extra = spinOnce(T, n)
        if not ok then return false, why, extra end
        s.busyUntil = C.now() + (s.last[n].feature and cfg.featureMs or cfg.spinMs)
        s.phase = "spinning"
        s.msg = nil
        C.dirty(T)
        return true
    end
    return false, "bad_request"
end

--- Getting up with free spins left: they are played out and paid now (none is lost).
function E.onLeave(T, n, why)
    local s = T.st
    local fs = s.free[n]
    if fs and fs.left > 0 and T.seats[n] then
        local left = fs.left
        local guard = 0
        while s.free[n] and s.free[n].left > 0 and guard < 500 do
            spinOnce(T, n)
            guard = guard + 1
        end
        C.tlog(T, "seat %d got up (%s) with %d free spin(s) left: played out", n, tostring(why), left)
    end
    return true
end

function E.onFree(T, n)
    local s = T.st
    s.bet[n], s.free[n], s.last[n], s.session[n] = nil, nil, nil, nil
end

local themeCache = {}
--- What the machine shows (its game, the reels' strips, the lines, the paytable: the same every time -- kept), and the
--- seat's state: the stake, the last spin, the free spins left, the jackpot.
local function themeView(G)
    if themeCache[G.id] then return themeCache[G.id] end
    local symbols = {}
    for sym, d in pairs(G.symbols) do
        symbols[sym] = { name = d.name, wild = d.wild or nil, scatter = d.scatter or nil, jackpot = d.jackpot or nil,
                         blank = d.blank or nil }
    end
    local v = { id = G.id, name = G.name, tagline = G.tagline, reels = G.reels, rows = G.rows, lines = G.lines,
                strips = G.strips, symbols = symbols, paytable = SL.paytable(G), color = G.color, accent = G.accent,
                scatter = G.scatter and { sym = G.scatter.sym, pays = G.scatter.pays, free = G.scatter.free, mult = G.scatter.mult } or nil,
                jackpot = G.jackpot and { sym = G.jackpot.sym } or nil, rtp = G.rtp }
    themeCache[G.id] = v
    return v
end

function E.view(T, pid)
    local s = T.st
    local v = C.baseView(T, pid)
    local G = themeOf(T)
    local mine = v.you.seat
    v.slots = {
        theme = themeView(G),
        bets = betsFor(T),
        bet = mine and (s.bet[mine] or betsFor(T)[1]) or betsFor(T)[1],
        last = mine and s.last[mine] or nil,
        free = mine and s.free[mine] and { left = s.free[mine].left, mult = s.free[mine].mult, won = s.free[mine].won,
                                           bet = s.free[mine].bet } or nil,
        busyMs = math.max(0, s.busyUntil - C.now()),
        spinMs = cfg.spinMs, featureMs = cfg.featureMs,
        jackpot = G.jackpot and poolOf(G.id) or nil,
        session = mine and s.session[mine] or nil,
    }
    return v
end

--- For /cp_tables status: the slots' totals.
function C.slotsSummary()
    local parts = {}
    for _, id in ipairs(SL.ORDER) do
        if SL.THEMES[id].jackpot then parts[#parts + 1] = ("%s jackpot %s"):format(SL.THEMES[id].name, C.fmt(poolOf(id))) end
    end
    return ("slots: %d spins (%d free), %s staked, %s paid (%.1f%%), %d features, %d jackpot(s) paying %s%s"):format(
        stats.spins, stats.free, C.fmt(stats.staked), C.fmt(stats.paid),
        stats.staked > 0 and stats.paid * 100 / stats.staked or 0, stats.features, stats.jackpots, C.fmt(stats.jackpotPaid),
        #parts > 0 and ("; " .. table.concat(parts, ", ")) or "")
end
