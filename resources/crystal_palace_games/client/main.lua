-- Crystal Palace table games (client): walk up to a table, press E at a free seat, and play.
--
-- Twice a second this game looks for the seat (or the cashier's window) the player stands at and shows the prompt;
-- E asks the server for the seat (poker: after choosing a buy-in). Seated, the player's body takes the seat's posture
-- (the server plays it), movement is held, a table camera frames the felt (V cycles the views: your seat, above the
-- table, across from the dealer, a wide shot, a free camera you drag with the mouse; roulette's wheel and craps' dice
-- get their own shot while they roll) and the table's screen takes the mouse and keyboard: buttons and keys for every
-- bet and decision, the chips you hold, the clock. Backspace (or Esc) stands up.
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

-- ------------------------------------------------------------------ the table's screen (WebUI)
local page, pageReady, pageWhy = nil, false, nil
local focused = false
local queue = {}

local function send(event, payload)
    if not page then return false end
    if not pageReady then
        queue[#queue + 1] = { event, payload }
        if #queue > 40 then table.remove(queue, 1) end
        return false
    end
    local ok, err = pcall(page.send, page, event, payload)
    if not ok then logOnce("send:" .. event, "screen: send %s failed: %s", event, tostring(err)) end
    return ok
end
CC.ui = send

local function focus(on, why)
    if not page or focused == on then return end
    local ok, res, reason = pcall(page.setFocus, page, on, on)
    focused = on
    log("screen: %s the mouse and keyboard (%s)%s", on and "takes" or "gives back", why,
        (ok and res ~= false) and "" or (" -- refused: " .. tostring(ok and reason or res)))
end
CC.focus = focus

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
local dialog = nil        -- the poker buy-in being chosen: { def, n }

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
    if not h then
        send("hint", { show = false })
    elseif h.kind == "seat" then
        local def = h.def
        send("hint", { show = true, kind = "seat", key = "E", game = def.game, title = titleOf(def), room = def.room,
                       limits = limitsText(def), tier = def.tier, taken = h.taken, by = h.by, seat = h.n, chips = CC.wallet.chips })
    else
        send("hint", { show = true, kind = "cashier", key = "E", chips = CC.wallet.chips, topup = CC.wallet.topup,
                       daily = CC.wallet.daily })
    end
end

local function sitAt(def, n, extra)
    local req = { table = def.id, seat = n }
    for k, v in pairs(extra or {}) do req[k] = v end
    log("asking for %s seat %d (%s, %s)", def.id, n, def.game, def.room)
    TriggerServerEvent("cp_games:sit", req)
end

local function onUse()
    if CC.seated or dialog then return end
    if not hint then return end
    if hint.kind == "cashier" then
        log("cashier: asking for the daily chips")
        TriggerServerEvent("cp_games:cashier", {})
        return
    end
    if hint.taken then
        send("toast", { text = ("That seat is taken%s."):format(hint.by and (" by " .. hint.by) or ""), kind = "info" })
        return
    end
    local def = hint.def
    if def.game == "poker" then
        local bb = def.limits[2]
        local lo, hi = cfg.poker.buyInMin * bb, cfg.poker.buyInMax * bb
        dialog = { def = def, n = hint.n }
        send("buyin", { table = def.id, seat = hint.n, min = lo, max = hi, step = bb, chips = CC.wallet.chips,
                        default = math.min(hi, math.max(lo, math.min(CC.wallet.chips, cfg.poker.buyInDefault * bb))),
                        title = GAME_NAME.poker, room = def.room, limits = limitsText(def) })
        focus(true, "buy-in")
        log("poker buy-in for %s seat %d: choosing (%d-%d, %d in the wallet)", def.id, hint.n, lo, hi, CC.wallet.chips)
        return
    end
    sitAt(def, hint.n)
end

local KEY_ID = "cp_games_use"
local keyState = "no RegisterKeyMapping"
if type(RegisterKeyMapping) == "function" then
    local ok, res, why = pcall(RegisterKeyMapping, KEY_ID, "Casino: sit at a table / the cashier", "E", onUse)
    keyState = (ok and res == true) and ("key " .. tostring(why)) or ("refused: " .. tostring(ok and why or res))
end

-- ------------------------------------------------------------------ the screen's asks
local function onPage(event, fn)
    if not page then return end
    page:on(event, function(payload, requestId)
        local ok, err = pcall(fn, type(payload) == "table" and payload or {}, requestId)
        if not ok then log("screen: %s handler failed: %s", event, tostring(err)) end
    end)
end

local function createPage()
    local make = (type(Open77.webui) == "table" and Open77.webui.create) or (type(WebUI) == "table" and WebUI.create) or nil
    if not make then
        pageWhy = "no WebUI in this client"
        log("NO WebUI in this client: the tables cannot be played from this game")
        return
    end
    local ok, p, why = pcall(make, { entry = "web/index.html", layer = "menu", width = 1920, height = 1080, fps = 60,
                                     transparent = true, visible = true })
    if not ok or not p then
        pageWhy = tostring(ok and why or p)
        log("the table screen could not be made: %s", pageWhy)
        return
    end
    page = p
    onPage("ui:ready", function()
        pageReady = true
        log("screen ready (%d queued message(s))", #queue)
        local ok_, err = pcall(page.send, page, "init", { version = VERSION, build = D.build, chips = CC.wallet.chips,
                                                           keys = { use = "E" } })
        if not ok_ then log("screen: init failed: %s", tostring(err)) end
        for _, m in ipairs(queue) do pcall(page.send, page, m[1], m[2]) end
        queue = {}
        if CC.seated then
            focused = false
            focus(true, "the screen came back while seated")
            send("seated", CC.seatedInfo())
            local st = CC.states[CC.seated.table]
            if st then send("state", st) end
        end
    end)
    onPage("act", function(a)
        if not CC.seated or type(a.act) ~= "string" then return end
        a.table = CC.seated.table
        TriggerServerEvent("cp_games:act", a)
    end)
    onPage("leave", function()
        if CC.seated then
            log("leave: standing up from %s seat %d", CC.seated.table, CC.seated.seat)
            TriggerServerEvent("cp_games:leave", { why = "left the table" })
        end
    end)
    onPage("aim", function(a)               -- r29: pool -- this player's aim moves the cue on the felt at once
        if not CC.seated or a.table ~= CC.seated.table then return end
        CC.poolAim = { table = a.table, angle = tonumber(a.angle) or 0, power = tonumber(a.power) or 0.4,
                       spin = tonumber(a.spin) or 0 }
        if CC.props and CC.props.poolAim then CC.props.poolAim(a.table) end
    end)
    onPage("camera", function(a)
        if CC.cam and CC.seated then CC.cam.choose(a.mode) end
    end)
    onPage("orbit", function(a)
        if CC.cam and CC.seated then CC.cam.orbit(tonumber(a.dx) or 0, tonumber(a.dy) or 0, tonumber(a.zoom) or 0) end
    end)
    onPage("buyin", function(a)
        local d = dialog
        dialog = nil
        if not d then return end
        if a.ok and tonumber(a.amount) then
            sitAt(d.def, d.n, { buyin = math.floor(tonumber(a.amount)) })
        else
            log("poker buy-in for %s seat %d cancelled", d.def.id, d.n)
            if not CC.seated then focus(false, "buy-in cancelled") end
        end
    end)
    onPage("cashier", function() TriggerServerEvent("cp_games:cashier", {}) end)
    onPage("log", function(a) log("screen: %s", tostring(a.text):sub(1, 300)) end)
    log("table screen made (layer menu, 1920x1080); waiting for it to say ready")
end

-- ------------------------------------------------------------------ seated / standing
function CC.seatedInfo()
    local s = CC.seated
    if not s then return nil end
    local def = CC.defs[s.table]
    return { table = def.id, seat = s.seat, game = def.game, title = titleOf(def), room = def.room, tier = def.tier,
             limits = def.limits, limitsText = limitsText(def), seats = #def.seats, chips = CC.wallet.chips,
             camera = CC.cam and CC.cam.mode() or "seat", poker = def.game == "poker" and cfg.poker or nil }
end

RegisterNetEvent("cp_games:seated", function(msg)
    if type(msg) ~= "table" or not CC.defs[msg.table] then return end
    local def = CC.defs[msg.table]
    CC.seated = { table = msg.table, seat = msg.seat, game = def.game, since = nowMs() }
    if type(msg.chips) == "number" then CC.wallet.chips = msg.chips end
    dialog = nil
    showHint(nil)
    hold(true)
    if CC.cam then CC.cam.start(def, msg.seat) end
    focus(true, "seated")
    send("seated", CC.seatedInfo())
    local st = CC.states[msg.table]
    if st then send("state", st) end
    if CC.props then CC.props.wake(msg.table) end
    log("seated at %s seat %d: %s in %s (%s)%s; posture %s", def.id, msg.seat, def.game, def.room, limitsText(def),
        msg.again and " (again)" or "", msg.posed and tostring(msg.pose) or "not played (the player stands)")
end)

local function released(why)
    local was = CC.seated
    CC.seated = nil
    hold(false)
    if CC.cam then CC.cam.stop() end
    focus(false, why)
    send("left", { why = why, chips = CC.wallet.chips })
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
        send("state", v)
        if CC.cam then CC.cam.onState(v) end
    end
    if CC.props then CC.props.onState(v, old) end
end)

RegisterNetEvent("cp_games:wallet", function(w)
    if type(w) ~= "table" then return end
    CC.wallet.chips = tonumber(w.chips) or CC.wallet.chips
    CC.wallet.topup, CC.wallet.daily = w.topup == true, w.daily
    send("wallet", w)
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
    send("wallet", { chips = CC.wallet.chips, topup = CC.wallet.topup, daily = CC.wallet.daily })
end)

RegisterNetEvent("cp_games:toast", function(m)
    if type(m) == "table" and type(m.text) == "string" then send("toast", { text = m.text:sub(1, 300), kind = m.kind }) end
end)

RegisterNetEvent("cp_games:refused", function(m)
    if type(m) ~= "table" then return end
    log("refused: %s -- %s (%s)", tostring(m.act), tostring(m.reason), tostring(m.text))
    send("refused", { act = m.act, reason = m.reason, text = m.text })
    if m.act == "sit" and dialog == nil and not CC.seated then focus(false, "sit refused") end
end)

-- ------------------------------------------------------------------ the loop
local watching, watchSent, watchKey = {}, 0, ""
CreateThread(function()
    Wait(1500)
    createPage()
    TriggerServerEvent("cp_games:hello", { version = VERSION })
    log("crystal_palace_games %s client: %d tables, %d cashier windows; %s; screen %s", VERSION, #D.tables, #D.cashier,
        keyState, page and "made" or ("MISSING (" .. tostring(pageWhy) .. ")"))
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
            if not CC.seated and not dialog then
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
