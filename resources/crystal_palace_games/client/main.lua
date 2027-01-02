-- Crystal Palace table games (client): walk up to a table, press E at a free seat, and play.
--
-- Twice a second this game looks for the seat (or the cashier's window) the player stands at and shows the prompt;
-- E asks the server for the seat (poker: with the usual buy-in; TOP UP between hands adds to it). Seated, the player's body
-- takes the seat's posture (the server plays it), movement is held, a table camera looks down on the felt over your hands
-- (client/camera.lua) and the mouse is your hand on the table (client/felt.lua): r45, the owner: "remove the hud/ui and use
-- actual tables" -- no page and no panel any more, the chips, the plates, the reels are things on the table.
--
-- The tables near the player are followed (the server sends their play), and their cards, chips, dice, the puck, the
-- dealer button and roulette's wheel and ball are drawn on the felt (client/props.lua). Everything is logged as
-- [crystal_palace_games] in the game's Open77 log.
local cfg, R, D = CasinoConfig, CasinoRules, CasinoData
local VERSION = cfg.version

CasinoClient = CasinoClient or {}
local CC = CasinoClient
CC.states = {}            -- table id -> the last view the server sent
CC.defs = {}
CC.seated = nil           -- { table, seat, game, since }
CC.wallet = { chips = 0, topup = false }

local function log(fmt, ...)
    local ok, line = pcall(string.format, fmt, ...)
    if not ok then line = tostring(fmt) end
    print("[crystal_palace_games] " .. line)
end
CC.log = log

local function nowMs()
    local t = (type(GetGameTimer) == "function" and GetGameTimer()) or (Open77.time.monotonic() * 1000)
    return math.floor(tonumber(t) or 0)
end
CC.now = nowMs

local once = {}
local function logOnce(key, fmt, ...)
    if once[key] then return end
    once[key] = true
    log(fmt, ...)
end
CC.logOnce = logOnce

-- ------------------------------------------------------------------ the tables
local GRID = 30.0
local grid = {}
for _, t in ipairs(D.tables) do
    CC.defs[t.id] = t
    local k = math.floor(t.x / GRID) .. ":" .. math.floor(t.y / GRID)
    grid[k] = grid[k] or {}
    table.insert(grid[k], t)
end

--- A point given in a table's own frame (x right, y towards the players, z up from the floor) in the world.
function CC.world(def, lx, ly, lz)
    local a = math.rad(def.yaw)
    local c, s = math.cos(a), math.sin(a)
    return def.x + lx * c - ly * s, def.y + lx * s + ly * c, def.z + (lz or 0)
end
function CC.kind(def) return D.kinds[def.spots] end

--- The tables within `r` metres (r up to the grid size), nearest first.
function CC.near(pos, r)
    local out = {}
    local gx, gy = math.floor(pos.x / GRID), math.floor(pos.y / GRID)
    for dx = -1, 1 do
        for dy = -1, 1 do
            for _, t in ipairs(grid[(gx + dx) .. ":" .. (gy + dy)] or {}) do
                local d = math.sqrt((t.x - pos.x) ^ 2 + (t.y - pos.y) ^ 2)
                if d <= r and math.abs(t.z - pos.z) < 6.0 then out[#out + 1] = { def = t, d = d } end
            end
        end
    end
    table.sort(out, function(a, b) return a.d < b.d end)
    return out
end

local function myPos()
    if type(Open77.character) ~= "table" or type(Open77.character.position) ~= "function" then return nil end
    local ok, x, y, z = pcall(Open77.character.position)
    if not ok then return nil end
    if type(x) == "number" and type(y) == "number" then return { x = x, y = y, z = z or 0 } end
    if type(x) == "table" and type(x.x) == "number" then return { x = x.x, y = x.y, z = x.z or 0 } end
    return nil
end
CC.myPos = myPos

local GAME_NAME = { blackjack = "Blackjack", baccarat = "Baccarat", roulette = "Roulette", craps = "Craps", poker = "Texas Hold'em",
                    pool = "Pool", slots = "Slots" }
CC.GAME_NAME = GAME_NAME

--- r36: a table's name for the player -- a slot machine's is its game's (NEON SEVENS, CRYSTAL FORTUNE...)
local function titleOf(def)
    if def.game == "slots" and type(CasinoSlots) == "table" then
        local G = CasinoSlots.THEMES[def.theme or CasinoSlots.THEME_OF_LOOK[def.look or ""] or "neon"]
        if G then return G.name end
    end
    return GAME_NAME[def.game]
end
CC.titleOf = titleOf

local function limitsText(def)
    if def.game == "pool" then return "8-ball, no chips" end              -- r29: a friendly game
    if def.game == "slots" then return ("stakes %s - %s"):format(R.fmt(def.limits[1]), R.fmt(def.limits[2])) end   -- r36
    if def.game == "poker" then return ("blinds %s/%s"):format(R.fmt(def.limits[1]), R.fmt(def.limits[2])) end
    return ("%s - %s"):format(R.fmt(def.limits[1]), R.fmt(def.limits[2]))
end
CC.limitsText = limitsText

-- ------------------------------------------------------------------ holding the player at the table
local blocked = {}
local BLOCK = { "Movement", "Attack", "Melee", "Grenade", "WeaponWheel", "Consumable" }
local function hold(on)
    local I = Open77.input
    if type(I) ~= "table" or type(I.setActionBlocked) ~= "function" then
        logOnce("noinput", "no Open77.input.setActionBlocked in this client: the player is not held at the table")
        return
    end
    local refused = {}
    for _, a in ipairs(BLOCK) do
        if on and not blocked[a] then
            local ok, done, why = pcall(I.setActionBlocked, a, true)
            if ok and done then blocked[a] = true else refused[#refused + 1] = a .. ":" .. tostring(ok and why or done) end
        elseif not on and blocked[a] then
            pcall(I.setActionBlocked, a, false)
            blocked[a] = nil
        end
    end
    if #refused > 0 then logOnce("block:" .. table.concat(refused, ","), "input: not blocked: %s", table.concat(refused, ", ")) end
end

-- ------------------------------------------------------------------ prompts: a seat, the cashier
local hint = nil          -- what E does now: { kind = "seat", def, n, taken } | { kind = "cashier" }
local hintKey = nil

local function seatHint(pos)
    local best, bd
    for _, e in ipairs(CC.near(pos, 6.0)) do
        local def = e.def
        if math.abs(pos.z - def.z) < 2.2 then
            for n, s in ipairs(def.seats) do
                local d = math.sqrt((s.x - pos.x) ^ 2 + (s.y - pos.y) ^ 2)
                if d <= cfg.reach.hint and (not bd or d < bd) then
                    local st = CC.states[def.id]
                    local sv = st and st.seats and st.seats[n]
                    local taken = sv ~= nil and not sv.empty
                    best, bd = { kind = "seat", def = def, n = n, taken = taken, by = taken and sv.name or nil }, d
                end
            end
        end
    end
    return best
end

local function cashierHint(pos)
    for _, c in ipairs(D.cashier) do
        if math.sqrt((c.x - pos.x) ^ 2 + (c.y - pos.y) ^ 2) <= cfg.reach.cashier and math.abs(c.z - pos.z) < 2.5 then
            return { kind = "cashier" }
        end
    end
    return nil
end

local function showHint(h)
    local key
    if h and h.kind == "seat" then key = h.def.id .. ":" .. h.n .. ":" .. tostring(h.taken)
    elseif h then key = h.kind end
    if key == hintKey then return end
    hintKey = key
    hint = h
    local F = CC.felt
    if not F then return end
    if not h then return F.hint(nil) end
    if h.kind == "seat" then
        local def = h.def
        local what = def.game == "pool" and "Pick up a cue" or (def.game == "slots" and "Play " .. titleOf(def) or "Sit down")
        if h.taken then what = h.by and ("Taken by " .. h.by) or "Taken" end
        local where = (def.game == "slots" and "" or titleOf(def) .. "     ") .. limitsText(def) .. "     " .. tostring(def.room)
        F.hint({ key = "E", what = what, where = where, taken = h.taken })
    else
        F.hint({ key = "E", what = CC.wallet.topup and "Today's chips" or "The cashier", where = ("You have %s chips"):format(R.fmt(CC.wallet.chips)) })
    end
end

local function sitAt(def, n, extra)
    local req = { table = def.id, seat = n }
    for k, v in pairs(extra or {}) do req[k] = v end
    log("asking for %s seat %d (%s, %s)", def.id, n, def.game, def.room)
    TriggerServerEvent("cp_games:sit", req)
end

local function onUse()
    if CC.seated or not hint then return end
    if hint.kind == "cashier" then
        log("cashier: asking for the daily chips")
        TriggerServerEvent("cp_games:cashier", {})
        return
    end
    if hint.taken then
        if CC.felt then CC.felt.say(("That seat is taken%s."):format(hint.by and (" by " .. hint.by) or ""), "no", 2500) end
        return
    end
    local def = hint.def
    if def.game == "poker" then
        local bb = def.limits[2]
        local lo, hi = cfg.poker.buyInMin * bb, cfg.poker.buyInMax * bb
        if CC.wallet.chips < lo then
            log("poker at %s: %d chips are not enough for the smallest buy-in, %d", def.id, CC.wallet.chips, lo)
            if CC.felt then CC.felt.say(("You need %s chips to sit down here: see the cashier."):format(R.fmt(lo)), "no", 4000) end
            return
        end
        local buy = math.floor(math.min(hi, math.max(lo, math.min(CC.wallet.chips, cfg.poker.buyInDefault * bb))) / bb) * bb
        log("poker buy-in for %s seat %d: %d (of %d; %d to %d)", def.id, hint.n, buy, CC.wallet.chips, lo, hi)
        return sitAt(def, hint.n, { buyin = buy })
    end
    sitAt(def, hint.n)
end

local KEY_ID = "cp_games_use"
local keyState = "no RegisterKeyMapping"
if type(RegisterKeyMapping) == "function" then
    local ok, res, why = pcall(RegisterKeyMapping, KEY_ID, "Casino: sit at a table / the cashier", "E", onUse)
    keyState = (ok and res == true) and ("key " .. tostring(why)) or ("refused: " .. tostring(ok and why or res))
end

-- ------------------------------------------------------------------ seated / standing
RegisterNetEvent("cp_games:seated", function(msg)
    if type(msg) ~= "table" or not CC.defs[msg.table] then return end
    local def = CC.defs[msg.table]
    CC.seated = { table = msg.table, seat = msg.seat, game = def.game, since = nowMs() }
    if type(msg.chips) == "number" then CC.wallet.chips = msg.chips end
    showHint(nil)
    hold(true)
    if CC.cam then CC.cam.start(def, msg.seat) end
    if CC.felt then
        CC.felt.sit(def, msg.seat)
        local st = CC.states[msg.table]
        if st then CC.felt.state(st) end
    end
    if CC.props then CC.props.wake(msg.table) end
    log("seated at %s seat %d: %s in %s (%s)%s; posture %s", def.id, msg.seat, def.game, def.room, limitsText(def),
        msg.again and " (again)" or "", msg.posed and tostring(msg.pose) or "not played (the player stands)")
end)

local function released(why)
    local was = CC.seated
    CC.seated = nil
    hold(false)
    if CC.cam then CC.cam.stop() end
    if CC.felt then CC.felt.rise(why) end
    if was then log("stood up from %s seat %d (%s) after %.0f s", was.table, was.seat, tostring(why), (nowMs() - was.since) / 1000) end
end

RegisterNetEvent("cp_games:left", function(msg)
    msg = type(msg) == "table" and msg or {}
    if type(msg.chips) == "number" then CC.wallet.chips = msg.chips end
    released(tostring(msg.why or "left"))
end)

RegisterNetEvent("cp_games:state", function(v)
    if type(v) ~= "table" or type(v.id) ~= "string" or not CC.defs[v.id] then return end
    local old = CC.states[v.id]
    if old and type(old.seq) == "number" and type(v.seq) == "number" and v.seq < old.seq then return end
    v.at = nowMs()
    CC.states[v.id] = v
    if v.you and type(v.you.chips) == "number" then CC.wallet.chips = v.you.chips end
    if CC.seated and CC.seated.table == v.id then
        if CC.felt then CC.felt.state(v, old) end
        if CC.cam then CC.cam.onState(v) end
    end
    if CC.props then CC.props.onState(v, old) end
end)

RegisterNetEvent("cp_games:wallet", function(w)
    if type(w) ~= "table" then return end
    CC.wallet.chips = tonumber(w.chips) or CC.wallet.chips
    CC.wallet.topup, CC.wallet.daily = w.topup == true, w.daily
    if CC.felt then CC.felt.wallet(CC.wallet.chips) end
    hintKey = nil         -- the prompt shows the new balance
end)

RegisterNetEvent("cp_games:hello", function(m)
    if type(m) ~= "table" then return end
    if type(m.wallet) == "table" then
        CC.wallet.chips = tonumber(m.wallet.chips) or 0
        CC.wallet.topup, CC.wallet.daily = m.wallet.topup == true, m.wallet.daily
    end
    log("hello answered: server %s, %s chips%s", tostring(m.version), R.fmt(CC.wallet.chips),
        CC.wallet.topup and " (the cashier can top you up today)" or "")
end)

RegisterNetEvent("cp_games:toast", function(m)
    if type(m) == "table" and type(m.text) == "string" and CC.felt then
        CC.felt.say(m.text:sub(1, 300), m.kind == "error" and "no" or (m.kind == "win" and "win" or nil), 4000)
    end
end)

RegisterNetEvent("cp_games:refused", function(m)
    if type(m) ~= "table" then return end
    log("refused: %s -- %s (%s)", tostring(m.act), tostring(m.reason), tostring(m.text))
    if CC.felt then CC.felt.refused(m) end
end)

-- ------------------------------------------------------------------ the loop
local watching, watchSent, watchKey = {}, 0, ""
CreateThread(function()
    Wait(1500)
    TriggerServerEvent("cp_games:hello", { version = VERSION })
    log("crystal_palace_games %s client: %d tables, %d cashier windows; %s; played with the hand on the felt (no page)", VERSION, #D.tables, #D.cashier, keyState)
    local lastLine = 0
    while true do
        local pos = myPos()
        local now = nowMs()
        if pos then
            -- the tables to follow (the seated one first)
            local near = CC.near(pos, cfg.reach.watch)
            local ids, keyParts = {}, {}
            if CC.seated then ids[1] = CC.seated.table end
            for _, e in ipairs(near) do
                if #ids >= 8 then break end
                -- r36: a slot machine is followed only by the one playing it (its screen is theirs: nothing on it to watch)
                if e.def.id ~= (CC.seated and CC.seated.table) and e.def.game ~= "slots" then ids[#ids + 1] = e.def.id end
            end
            for i, id in ipairs(ids) do keyParts[i] = id end
            local key = table.concat(keyParts, ",")
            if key ~= watchKey or (now - watchSent > 8000 and #ids > 0) then
                if key ~= watchKey then log("following %d table(s): %s", #ids, key ~= "" and key or "none") end
                watchKey, watchSent = key, now
                TriggerServerEvent("cp_games:watch", ids)
            end
            watching = {}
            for _, id in ipairs(ids) do watching[id] = true end
            CC.watching = watching
            -- forget the play of tables left behind
            for id in pairs(CC.states) do
                if not watching[id] then
                    CC.states[id] = nil
                    if CC.props then CC.props.drop(id) end
                end
            end
            if CC.props then CC.props.tick(pos, near) end
            -- the prompt
            if not CC.seated then
                showHint(seatHint(pos) or cashierHint(pos))
            end
        end
        if now - lastLine > 60000 and (CC.seated or next(watching or {}) ~= nil) then
            lastLine = now
            log("status: %s; following %d table(s); %d prop(s); camera %s; chips %s", CC.seated and (CC.seated.table .. " seat " ..
                CC.seated.seat) or "standing", (function() local n = 0 for _ in pairs(watching) do n = n + 1 end return n end)(),
                CC.props and CC.props.count() or 0, CC.cam and CC.cam.mode() or "-", R.fmt(CC.wallet.chips))
        end
        Wait(CC.seated and 250 or 200)
    end
end)
