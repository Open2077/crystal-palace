-- Crystal Palace table games (server): the chips wallet. Casino play chips, kept per player (their durable account
-- identifier) in this resource's own store (Open77.kvp: data/ next to the resource -- a deploy keeps it). A new player
-- starts with config.wallet.start; once a day (UTC) the cashier's window tops a wallet under config.wallet.daily back up.
-- Nothing here touches the server's money. Every change is logged with its reason and the balance after it.
local cfg, C = CasinoConfig, Casino
local log, fmt = C.log, C.fmt
local W = {}
C.wallet = W

local KVP = type(Open77) == "table" and type(Open77.kvp) == "table" and Open77.kvp or nil
local cache = {}          -- key -> { chips, day, best, rounds, won, lost, pid }
local memory = {}         -- the store when the server has no Open77.kvp (lost on a restart; logged)
local stats = { loads = 0, created = 0, saves = 0, saveFails = 0, topups = 0, toppedUp = 0, given = 0, taken = 0 }
W.stats = stats

local function today()
    local t
    if type(Open77.time) == "table" and type(Open77.time.unix) == "function" then
        local ok, v = pcall(Open77.time.unix)
        if ok then t = tonumber(v) end
    end
    if not t and type(GetUnixTime) == "function" then
        local ok, v = pcall(GetUnixTime)
        if ok then t = tonumber(v) end
    end
    return math.floor((t or 0) / 86400)
end
W.today = today

local function storeKey(key) return cfg.wallet.prefix .. key end

local function encode(w)
    return ("1;%d;%d;%d;%d;%d;%d"):format(w.chips, w.day, w.best, w.rounds, w.won, w.lost)
end

local function decode(s)
    if type(s) ~= "string" then return nil end
    local f = {}
    for part in (s .. ";"):gmatch("([^;]*);") do f[#f + 1] = part end
    if f[1] ~= "1" or #f < 7 then return nil end
    local n = {}
    for i = 2, 7 do
        n[i] = tonumber(f[i])
        if not n[i] then return nil end
    end
    return { chips = math.floor(n[2]), day = math.floor(n[3]), best = math.floor(n[4]), rounds = math.floor(n[5]),
             won = math.floor(n[6]), lost = math.floor(n[7]) }
end
W.encode, W.decode = encode, decode

local function who(key, w)
    if w and w.pid then
        local P = C.players[w.pid]
        return ("player %d (%s)"):format(w.pid, P and P.name or "?")
    end
    return "wallet ..." .. tostring(key):sub(-6)
end

local function save(key, w)
    local text = encode(w)
    if KVP and type(KVP.set) == "function" then
        local ok, done, why = pcall(KVP.set, storeKey(key), text)
        if ok and done == true then
            stats.saves = stats.saves + 1
            return true
        end
        stats.saveFails = stats.saveFails + 1
        log("WALLET SAVE FAILED for %s: %s (kept in memory)", who(key, w), tostring(ok and why or done))
    end
    memory[key] = text
    return false
end

local warnedNoKvp = false
function W.load(key, pid)
    if not key then return nil end
    local w = cache[key]
    if w then
        if pid then w.pid = pid end
        return w
    end
    local raw
    if KVP and type(KVP.get) == "function" then
        local ok, v = pcall(KVP.get, storeKey(key))
        if ok then raw = v else log("wallet read failed: %s", tostring(v)) end
    elseif not warnedNoKvp then
        warnedNoKvp = true
        log("NO Open77.kvp on this server: wallets live in memory only and start again after a restart")
    end
    if raw == nil then raw = memory[key] end
    w = decode(raw)
    stats.loads = stats.loads + 1
    if not w then
        if raw ~= nil then log("wallet %s: unreadable record %q -- a new wallet", "..." .. tostring(key):sub(-6), tostring(raw):sub(1, 40)) end
        w = { chips = cfg.wallet.start, day = -1, best = 0, rounds = 0, won = 0, lost = 0 }
        stats.created = stats.created + 1
        w.pid = pid
        cache[key] = w
        save(key, w)
        log("chips: new wallet for %s with %s chips", who(key, w), fmt(w.chips))
        return w
    end
    w.pid = pid
    cache[key] = w
    return w
end

function W.peek(key)
    if not key then return 0 end
    local w = W.load(key)
    return w and w.chips or 0
end

function W.info(key)
    local w = key and W.load(key)
    if not w then return { chips = 0, topup = false, daily = cfg.wallet.daily } end
    return { chips = w.chips, topup = w.day ~= today() and w.chips < cfg.wallet.daily, daily = cfg.wallet.daily,
             best = w.best, rounds = w.rounds }
end

--- Take chips (a bet, a buy-in). False, "no_chips" when the wallet is short.
function W.take(key, amount, why)
    local w = key and W.load(key)
    if not w then return false, "no_identity" end
    amount = math.floor(amount)
    if amount <= 0 then return false, "bad_request" end
    if w.chips < amount then return false, "no_chips", w.chips end
    w.chips = w.chips - amount
    stats.taken = stats.taken + amount
    save(key, w)
    log("chips: %s -%s (%s) = %s", who(key, w), fmt(amount), tostring(why), fmt(w.chips))
    return true, nil, w.chips
end

--- Give chips (winnings, a stake back, a cash-out): also to a player who left (the wallet is read from the store).
function W.give(key, amount, why, pid)
    local w = key and W.load(key)
    if not w then
        log("CHIPS LOST: no wallet to give %s to (%s)", fmt(amount), tostring(why))
        return false
    end
    amount = math.floor(amount)
    if amount <= 0 then return true end
    w.chips = math.min(cfg.wallet.maxBalance, w.chips + amount)
    stats.given = stats.given + amount
    save(key, w)
    log("chips: %s +%s (%s) = %s", who(key, w), fmt(amount), tostring(why), fmt(w.chips))
    if w.pid and C.players[w.pid] then C.send(w.pid, "cp_games:wallet", W.info(key)) end
    return true
end

--- A round's outcome for a player's record: net chips won (negative: lost).
function W.result(key, net)
    local w = key and W.load(key)
    if not w then return end
    w.rounds = w.rounds + 1
    if net > 0 then
        w.won = w.won + net
        if net > w.best then w.best = net end
    elseif net < 0 then
        w.lost = w.lost - net
    end
    save(key, w)
end

--- The cashier's window: once a day, a wallet under the daily amount is topped up to it.
--- Returns chips given, the balance, and why nothing was given.
function W.daily(key, pid)
    local w = key and W.load(key, pid)
    if not w then return 0, 0, "Your account could not be read." end
    local d = today()
    if w.day == d then
        return 0, w.chips, ("You already collected today's chips. Come back tomorrow (UTC). You have %s."):format(fmt(w.chips))
    end
    if w.chips >= cfg.wallet.daily then
        return 0, w.chips, ("You have %s chips -- the cashier tops up wallets under %s, once a day."):format(fmt(w.chips),
            fmt(cfg.wallet.daily))
    end
    local got = cfg.wallet.daily - w.chips
    w.chips, w.day = cfg.wallet.daily, d
    stats.topups, stats.toppedUp = stats.topups + 1, stats.toppedUp + got
    save(key, w)
    log("chips: %s +%s (the cashier's daily top-up) = %s", who(key, w), fmt(got), fmt(w.chips))
    return got, w.chips
end

--- Staff: set, add or take. Returns the new balance (nil: unknown operation).
function W.adjust(key, op, amount, by, pid)
    local w = W.load(key, pid)
    if not w then return nil end
    local before = w.chips
    if op == "set" then w.chips = amount
    elseif op == "add" then w.chips = math.min(cfg.wallet.maxBalance, w.chips + amount)
    elseif op == "take" then w.chips = math.max(0, w.chips - amount)
    else return nil end
    save(key, w)
    log("chips: %s %s %s by %s: %s -> %s", who(key, w), op, fmt(amount), tostring(by), fmt(before), fmt(w.chips))
    return w.chips
end

function W.unload(key)
    local w = cache[key]
    if not w then return end
    save(key, w)
    -- chips still on a table (a ghost seat) reach the wallet through the store: drop only the cache
    cache[key] = nil
end

function W.flushAll(why)
    local n = 0
    for key, w in pairs(cache) do
        save(key, w)
        n = n + 1
    end
    log("wallets: %d saved (%s)", n, tostring(why))
end

function W.summary()
    local n, chips = 0, 0
    for _, w in pairs(cache) do
        n = n + 1
        chips = chips + w.chips
    end
    return ("%d loaded holding %s, %d new, %d top-ups (%s), %d saves, %d save failures%s"):format(n, fmt(chips), stats.created,
        stats.topups, fmt(stats.toppedUp), stats.saves, stats.saveFails, KVP and "" or ", NO KVP (memory only)")
end

--- Every loaded wallet's chips (tests: the chips conservation check).
function W.total()
    local chips = 0
    for _, w in pairs(cache) do chips = chips + w.chips end
    return chips
end
