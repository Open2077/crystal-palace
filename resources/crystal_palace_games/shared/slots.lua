-- Crystal Palace table games (r36): the SLOT MACHINES' rules -- four games, one for each look of the casino's machines
-- (the owner, 2026-12-01: "make new slot machine games fully working end to end"). Pure functions (no Open77 call): the
-- server spins and pays with them (server/slots.lua), the machines' reels are turned from them (client/reels.lua), the
-- cabinets' pay plates are drawn from them (generator/models/reels), the tests check every game's return against an exact reckoning
-- (tests/slots_rtp.py) and a long run of spins.
--
-- A game: its reels (each a strip of symbols, the machine stops each reel at a random place and shows `rows` symbols of
-- it), its paylines (the row each reel's symbol is read from), its paytable (what three, four or five of a symbol on a
-- line from the leftmost reel pay, times the line bet = the stake / the lines). The WILD stands for every symbol but the
-- scatter and the jackpot. The SCATTER pays anywhere in view (times the whole stake) and three or more start free
-- spins (the same stake, the wins multiplied; more scatters in them add spins). The JACKPOT symbol pays on a line, and
-- five of them win the progressive jackpot (every spin of that game puts a share of its stake into it).
CasinoSlots = {}
local S = CasinoSlots

-- the games, by the machine's look (build20_casino SLOT_LOOKS)
S.THEME_OF_LOOK = { default = "neon", mid = "crystal", combat_zone = "combat", combat_zone_b = "jackpot" }

-- the paylines of the five-reel games (rows 1 top .. 3 bottom)
local LINES25 = {
    { 2, 2, 2, 2, 2 }, { 1, 1, 1, 1, 1 }, { 3, 3, 3, 3, 3 }, { 1, 2, 3, 2, 1 }, { 3, 2, 1, 2, 3 },
    { 2, 1, 1, 1, 2 }, { 2, 3, 3, 3, 2 }, { 1, 1, 2, 3, 3 }, { 3, 3, 2, 1, 1 }, { 2, 3, 2, 1, 2 },
    { 2, 1, 2, 3, 2 }, { 1, 2, 2, 2, 1 }, { 3, 2, 2, 2, 3 }, { 1, 2, 1, 2, 1 }, { 3, 2, 3, 2, 3 },
    { 2, 2, 1, 2, 2 }, { 2, 2, 3, 2, 2 }, { 1, 1, 3, 1, 1 }, { 3, 3, 1, 3, 3 }, { 1, 3, 1, 3, 1 },
    { 3, 1, 3, 1, 3 }, { 2, 1, 3, 1, 2 }, { 2, 3, 1, 3, 2 }, { 1, 3, 3, 3, 1 }, { 3, 1, 1, 1, 3 },
}
local function firstLines(n) local t = {} for i = 1, n do t[i] = LINES25[i] end return t end

--- A strip from { symbol = count }: the symbols spread evenly (the smooth weighted round-robin: each step every symbol
--- gains its count and the one furthest ahead is placed and set back by the total), the same every build. A symbol with
--- few copies (the scatter, the jackpot) lands about total/copies apart -- never within a reel's window of itself.
local function strip(counts, order)
    local total, cur, out = 0, {}, {}
    for _, sym in ipairs(order) do total = total + (counts[sym] or 0) cur[sym] = 0 end
    for _ = 1, total do
        local pick, best = nil, nil
        for _, sym in ipairs(order) do
            local n = counts[sym] or 0
            if n > 0 then
                cur[sym] = cur[sym] + n
                if best == nil or cur[sym] > best then pick, best = sym, cur[sym] end
            end
        end
        cur[pick] = cur[pick] - total
        out[#out + 1] = pick
    end
    return out
end
S.strip = strip

S.THEMES = {
    -- NEON SEVENS: the classic -- three reels, five lines (the three rows and the two diagonals), sevens, bars, cherries
    neon = {
        id = "neon", name = "NEON SEVENS", tagline = "Three reels, five lines -- the classic",
        reels = 3, rows = 3, color = "#ff3d6e", accent = "#ffd23d",
        lines = { { 2, 2, 2 }, { 1, 1, 1 }, { 3, 3, 3 }, { 1, 2, 3 }, { 3, 2, 1 } },
        symbols = {
            WD = { name = "Crystal Wild", wild = true }, S7 = { name = "Seven" }, B3 = { name = "Triple Bar" },
            B2 = { name = "Double Bar" }, BR = { name = "Bar" }, CH = { name = "Cherry" },
        },
        pays = { WD = { [3] = 250 }, S7 = { [3] = 100 }, B3 = { [3] = 50 }, B2 = { [3] = 25 }, BR = { [3] = 12 },
                 CH = { [2] = 2, [3] = 12 } },
        counts = {
            { WD = 1, S7 = 2, B3 = 3, B2 = 4, BR = 6, CH = 6, XX = 5 },
            { WD = 1, S7 = 2, B3 = 3, B2 = 4, BR = 6, CH = 6, XX = 5 },
            { WD = 1, S7 = 2, B3 = 3, B2 = 4, BR = 6, CH = 5, XX = 6 },
        },
        rtp = 0.9519,
    },
    -- CRYSTAL FORTUNE: the palace's own -- five reels, ten lines, the wild on the middle reels, the star scatter: eight
    -- free spins
    crystal = {
        id = "crystal", name = "CRYSTAL FORTUNE", tagline = "Five reels, ten lines, free spins",
        reels = 5, rows = 3, color = "#6fd6ff", accent = "#d9f4ff",
        lines = firstLines(10),
        symbols = {
            WD = { name = "Crystal Wild", wild = true }, SC = { name = "Star", scatter = true }, PL = { name = "Palace" },
            CR = { name = "Crown" }, DM = { name = "Diamond" }, AC = { name = "Ace" }, KG = { name = "King" },
            QN = { name = "Queen" }, JK = { name = "Jack" }, TN = { name = "Ten" },
        },
        pays = { PL = { [3] = 50, [4] = 200, [5] = 1000 }, CR = { [3] = 30, [4] = 100, [5] = 400 },
                 DM = { [3] = 20, [4] = 60, [5] = 250 }, AC = { [3] = 10, [4] = 30, [5] = 120 },
                 KG = { [3] = 8, [4] = 25, [5] = 100 }, QN = { [3] = 6, [4] = 18, [5] = 80 },
                 JK = { [3] = 5, [4] = 15, [5] = 60 }, TN = { [3] = 5, [4] = 12, [5] = 50 } },
        scatter = { sym = "SC", pays = { [3] = 2, [4] = 10, [5] = 50 }, free = { [3] = 8, [4] = 10, [5] = 15 }, mult = 2 },
        counts = {
            { SC = 2, PL = 2, CR = 3, DM = 3, AC = 4, KG = 4, QN = 5, JK = 5, TN = 5 },
            { SC = 2, WD = 2, PL = 2, CR = 3, DM = 3, AC = 4, KG = 5, QN = 5, JK = 5, TN = 6 },
            { SC = 2, WD = 2, PL = 2, CR = 3, DM = 3, AC = 4, KG = 5, QN = 5, JK = 5, TN = 6 },
            { SC = 2, WD = 2, PL = 2, CR = 3, DM = 3, AC = 4, KG = 5, QN = 5, JK = 6, TN = 6 },
            { SC = 2, PL = 2, CR = 3, DM = 3, AC = 4, KG = 5, QN = 5, JK = 6, TN = 6 },
        },
        rtp = 0.9534,
    },
    -- COMBAT ZONE: Night City's streets -- five reels, twenty lines, the skull wild pays on its own, the grenade scatter:
    -- ten free spins, every win in them times three
    combat = {
        id = "combat", name = "COMBAT ZONE", tagline = "Twenty lines, wild skulls, free spins x3",
        reels = 5, rows = 3, color = "#ff7a1a", accent = "#ffe1a6",
        lines = firstLines(20),
        symbols = {
            SK = { name = "Skull Wild", wild = true }, GR = { name = "Grenade", scatter = true }, BD = { name = "Badge" },
            CM = { name = "Chrome" }, RF = { name = "Rifle" }, PS = { name = "Pistol" }, KN = { name = "Knife" },
            AM = { name = "Ammo" },
        },
        pays = { SK = { [3] = 30, [4] = 150, [5] = 1000 }, BD = { [3] = 25, [4] = 100, [5] = 500 },
                 CM = { [3] = 20, [4] = 75, [5] = 300 }, RF = { [3] = 15, [4] = 50, [5] = 200 },
                 PS = { [3] = 10, [4] = 30, [5] = 100 }, KN = { [3] = 5, [4] = 15, [5] = 60 },
                 AM = { [3] = 3, [4] = 10, [5] = 40 } },
        scatter = { sym = "GR", pays = { [3] = 3, [4] = 20, [5] = 100 }, free = { [3] = 10, [4] = 12, [5] = 15 }, mult = 3 },
        counts = {
            { GR = 1, SK = 1, BD = 2, CM = 3, RF = 4, PS = 5, KN = 8, AM = 10 },
            { GR = 1, SK = 1, BD = 2, CM = 3, RF = 4, PS = 5, KN = 8, AM = 10 },
            { GR = 2, SK = 1, BD = 2, CM = 3, RF = 4, PS = 5, KN = 8, AM = 10 },
            { GR = 1, SK = 1, BD = 2, CM = 3, RF = 4, PS = 5, KN = 8, AM = 10 },
            { GR = 1, SK = 1, BD = 2, CM = 3, RF = 4, PS = 5, KN = 8, AM = 10 },
        },
        rtp = 0.9584,
    },
    -- NIGHT CITY JACKPOT: twenty-five lines, the neon wild on the middle reels, and the jackpot symbol: one in view on
    -- every reel wins the progressive jackpot every one of these machines feeds (three or four on a line pay too)
    jackpot = {
        id = "jackpot", name = "NIGHT CITY JACKPOT", tagline = "Twenty-five lines, a progressive jackpot",
        reels = 5, rows = 3, color = "#b45cff", accent = "#ffe066",
        lines = firstLines(25),
        symbols = {
            NE = { name = "Neon Wild", wild = true }, JP = { name = "Jackpot", jackpot = true }, GD = { name = "Gold" },
            HS = { name = "Horseshoe" }, BL = { name = "Bell" }, DC = { name = "Dice" }, CN = { name = "Chip" },
        },
        pays = { JP = { [3] = 20, [4] = 200 }, GD = { [3] = 30, [4] = 120, [5] = 600 },
                 HS = { [3] = 20, [4] = 75, [5] = 300 }, BL = { [3] = 12, [4] = 40, [5] = 150 },
                 DC = { [3] = 7, [4] = 20, [5] = 80 }, CN = { [3] = 7, [4] = 16, [5] = 50 } },
        jackpot = { sym = "JP" },        -- one in view on every reel
        counts = {
            { JP = 2, GD = 3, HS = 4, BL = 5, DC = 7, CN = 8 },
            { JP = 2, NE = 1, GD = 3, HS = 4, BL = 5, DC = 7, CN = 8 },
            { JP = 2, NE = 1, GD = 3, HS = 4, BL = 5, DC = 7, CN = 8 },
            { JP = 2, NE = 1, GD = 3, HS = 4, BL = 5, DC = 7, CN = 8 },
            { JP = 2, GD = 3, HS = 4, BL = 5, DC = 7, CN = 8 },
        },
        rtp = 0.9347,          -- the lines; and every stake's jackpot share (config.slots.jackpotShare) comes back in it
    },
}
S.ORDER = { "neon", "crystal", "combat", "jackpot" }

-- the strips, built once from the counts (XX: a blank -- the classic's empty stops)
for _, id in ipairs(S.ORDER) do
    local G = S.THEMES[id]
    local order = {}
    for sym in pairs(G.symbols) do order[#order + 1] = sym end
    table.sort(order)
    order[#order + 1] = "XX"
    G.strips = {}
    for r = 1, G.reels do G.strips[r] = strip(G.counts[r], order) end
    if G.counts[1].XX then G.symbols.XX = { name = "Blank", blank = true } end
end

--- The symbols in view: grid[reel][row], the stops (each reel's top row on its strip).
function S.view(G, stops)
    local grid = {}
    for r = 1, G.reels do
        local st, n = G.strips[r], #G.strips[r]
        grid[r] = {}
        for row = 1, G.rows do grid[r][row] = st[((stops[r] + row - 2) % n) + 1] end
    end
    return grid
end

--- One line: the symbol it pays for, how many from the left, the multiplier of the line bet (0: none).
local function lineWin(G, syms)
    local first = nil
    for i = 1, #syms do
        local d = G.symbols[syms[i]]
        if not (d and d.wild) then first = syms[i] break end
    end
    local function run(sym)
        local n = 0
        for i = 1, #syms do
            local s = syms[i]
            local d = G.symbols[s]
            if s == sym or (d and d.wild and not (G.symbols[sym] and (G.symbols[sym].scatter or G.symbols[sym].jackpot))) then
                n = n + 1
            else break end
        end
        return n
    end
    local best, bestSym, bestN = 0, nil, 0
    -- the wilds alone (a wild that pays on its own: COMBAT ZONE's skull)
    local wildSym = nil
    for s, d in pairs(G.symbols) do if d.wild then wildSym = s end end
    if wildSym and G.pays[wildSym] then
        local n = 0
        for i = 1, #syms do if syms[i] == wildSym then n = n + 1 else break end end
        local m = G.pays[wildSym][n] or 0
        if m > best then best, bestSym, bestN = m, wildSym, n end
    end
    if first and G.pays[first] and not (G.symbols[first] and G.symbols[first].scatter) then
        local n = first and run(first) or 0
        local m = G.pays[first][n] or 0
        if m > best then best, bestSym, bestN = m, first, n end
    end
    return best, bestSym, bestN
end
S.lineWin = lineWin

--- Everything a spin pays, from the stops: the line wins (line, symbol, count, multiplier of the line bet), the scatters
--- (count, the multiplier of the stake, free spins won), the jackpot (where its symbols are when every reel shows one).
function S.evaluate(G, stops)
    local grid = S.view(G, stops)
    local wins, lineMult = {}, 0
    local jackpot = false
    for li, line in ipairs(G.lines) do
        local syms = {}
        for r = 1, G.reels do syms[r] = grid[r][line[r]] end
        local m, sym, n = lineWin(G, syms)
        if m > 0 then
            wins[#wins + 1] = { line = li, sym = sym, n = n, mult = m }
            lineMult = lineMult + m
        end
    end
    if G.jackpot then
        -- the jackpot: its symbol in view on every reel
        local all, at = true, {}
        for r = 1, G.reels do
            local row = nil
            for k = 1, G.rows do if grid[r][k] == G.jackpot.sym then row = k break end end
            if not row then all = false break end
            at[#at + 1] = { r, row }
        end
        if all then jackpot = at end
    end
    local sc = nil
    if G.scatter then
        local k = 0
        local at = {}
        for r = 1, G.reels do
            for row = 1, G.rows do
                if grid[r][row] == G.scatter.sym then k = k + 1 at[#at + 1] = { r, row } end
            end
        end
        sc = { n = k, mult = G.scatter.pays[k] or 0, free = G.scatter.free[k] or 0, at = at }
    end
    return { grid = grid, wins = wins, lineMult = lineMult, scatter = sc, jackpot = jackpot }
end

--- The chips a spin pays: the lines (stake / lines each), the scatter (times the stake), the free spins' multiplier.
function S.payOf(G, res, stake, mult)
    local chips = res.lineMult * stake / #G.lines + ((res.scatter and res.scatter.mult) or 0) * stake
    return math.floor(chips * (mult or 1) + 1e-9)
end

--- A spin: random stops (rnd(n): 1..n, the server's math.random), what they show and pay.
function S.spin(G, rnd)
    local stops = {}
    for r = 1, G.reels do stops[r] = rnd(#G.strips[r]) end
    local res = S.evaluate(G, stops)
    res.stops = stops
    return res
end

--- The paytable as the screen shows it: per symbol, what 3/4/5 (2) pay times the line bet.
function S.paytable(G)
    local rows = {}
    for sym, p in pairs(G.pays) do
        local cells = {}
        for n = 1, G.reels do if p[n] then cells[#cells + 1] = { n = n, mult = p[n] } end end
        rows[#rows + 1] = { sym = sym, name = G.symbols[sym].name, pays = cells, top = p[G.reels] or p[G.reels - 1] or 0 }
    end
    table.sort(rows, function(a, b) return a.top > b.top end)
    return rows
end

-- r36: the machines (shared/slots_data.lua, written with the world build: one line each) made one-seat tables of the
-- games -- the seat the stool before the machine, the bar posture -- both sides, as the resource loads
if type(CasinoData) == "table" and type(CasinoData.slotMachines) == "table" and type(CasinoData.tables) == "table"
    and not CasinoData.slotsExpanded then
    CasinoData.slotsExpanded = true
    for _, m in ipairs(CasinoData.slotMachines) do
        local id, x, y, z, yaw, sx, sy, syaw, theme, zone, room, lo, hi = table.unpack(m)
        CasinoData.tables[#CasinoData.tables + 1] = {
            id = id, game = "slots", spots = "slots", mesh = "slot_machine", where = "galleria", zone = zone, room = room,
            tier = "std", limits = { lo, hi }, pose = "barsit", theme = theme, x = x, y = y, z = z, yaw = yaw,
            seats = { { n = 1, x = sx, y = sy, yaw = syaw, type = "stool" } } }
    end
end
