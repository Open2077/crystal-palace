-- Crystal Palace table games (client, r45): THE SLOT MACHINES' REELS. Sit down at one of the casino's wall machines and its glass becomes a
-- cabinet with real reels behind a window (generator/models/m_reels.py): every symbol is a curved piece of a drum half a metre in radius,
-- turned about the drum's axis; a reel is the pieces that stand in the window (and a few more, waiting inside the machine's plinth). They
-- turn down, slow, stop where the SERVER stopped them (server/slots.lua), bounce a hair; the pieces that won get a gold frame. The ledge under
-- the window has the plates (- + AUTO SPIN, client/felt.lua presses them), the strip over it the stake, the win and your chips, the glass
-- under it what every symbol pays (V looks at it). Nothing here decides an outcome: a press only asks.
local CC, RL = CasinoClient, CasinoRails
local R = CasinoRules
local M = {}
CC.reels = M
local log, logOnce = CC.log, CC.logOnce
local fmt = R.fmt
local G = RL and RL.reels or nil

local Z = nil                 -- the machine played: see M.sit
M.Z = function() return Z end
local PER_SECOND = 15.0       -- pieces past the window at full speed
local BOUNCE = 170            -- ms
local PARK = { -0.65, 0.14 }  -- y, z of the axis of a piece that waits: it lies inside the machine's plinth then

local function symbolModel(sym) return ("reel_%s_%s"):format(Z.T.id, sym:lower()) end

--- How many copies of each symbol a reel's window can hold at once (five pieces stand between the covers).
local function copies(strip)
    local n, most = #strip, {}
    for i = 1, n do
        local here = {}
        for k = 0, 4 do
            local s = strip[(i + k - 1) % n + 1]
            here[s] = (here[s] or 0) + 1
            most[s] = math.max(most[s] or 0, here[s])
        end
    end
    return most
end
M.copies = copies

function M.sit(S)
    Z = { S = S, def = S.def, T = nil, pos = {}, pool = {}, queue = {}, parked = {}, auto = false, autoLeft = 0, due = nil, won = nil, cells = {} }
    if not G then log("NO reels data (shared/rails.lua): the machine shows nothing") end
end

function M.rise()
    if not Z then return end
    if Z.auto then log("slots: auto-spin stopped (stood up)") end
    Z = nil
end

local function build(v)
    local id = v.slots.theme and v.slots.theme.id or Z.def.theme
    local T = CasinoSlots and CasinoSlots.THEMES[id]
    if not T then logOnce("theme:" .. tostring(id), "slots: no game %s", tostring(id)) return false end
    Z.T, Z.x = T, G.x[T.reels]
    CC.props.own("me:reels", "reels_" .. T.id, Z.def, 0, 0, 0, 0)
    local last = v.slots.last
    Z.lastId = last and last.id or nil
    local n = 0
    for r = 1, T.reels do
        Z.pos[r] = last and last.stops and last.stops[r] or (1 + r * 3)
        Z.pool[r] = {}
        for sym, many in pairs(copies(T.strips[r])) do
            for k = 1, many do
                local key = ("me:r%d:%s:%d"):format(r, sym, k)
                Z.pool[r][key] = sym
                Z.queue[#Z.queue + 1] = { key, sym, r }
                n = n + 1
            end
        end
    end
    table.sort(Z.queue, function(a, b) return a[3] < b[3] or (a[3] == b[3] and a[1] < b[1]) end)
    Z.lay = true
    log("slots: %s at %s: %d reels, %d pieces", T.name, Z.def.id, T.reels, n)
    return true
end

local function park(r, key, sym)
    if Z.parked[key] then return end
    Z.parked[key] = true
    CC.props.own(key, symbolModel(sym), Z.def, Z.x[r], PARK[1], PARK[2], 0, 0)
end

--- Reel r with `at(j)` standing j - q rows under the window's top row (q slides): the pieces in the window turned into place, the others away.
local function layReel(r, q, at)
    local used = {}
    for j = math.ceil(q - 1.14), math.floor(q + 3.14) do
        local sym = at(j)
        local k = (used[sym] or 0) + 1
        used[sym] = k
        local key = ("me:r%d:%s:%d"):format(r, sym, k)
        if not Z.pool[r][key] then Z.pool[r][key] = sym end
        Z.parked[key] = nil
        used[key] = true
        CC.props.own(key, symbolModel(sym), Z.def, Z.x[r], G.axis[1], G.axis[2], 0, (1 - (j - q)) * G.step)
    end
    for key, sym in pairs(Z.pool[r]) do if not used[key] then park(r, key, sym) end end
end

local function onStrip(r, top)
    local st = Z.T.strips[r]
    local n = #st
    return function(j) return st[(top + j - 1) % n + 1] end
end

local function rest(r) layReel(r, 0, onStrip(r, Z.pos[r])) end

-- ------------------------------------------------------------------ what won
local function clearWins()
    for i = 1, #Z.cells do CC.props.disown("me:w" .. i) end
    Z.cells, Z.won, Z.winAt = {}, nil, nil
end

local function winCells(last)
    local T, seen, out = Z.T, {}, {}
    local function cell(r, row)
        local k = r .. ":" .. row
        if T.strips[r] and not seen[k] then seen[k] = true out[#out + 1] = { r, row } end
    end
    for _, w in ipairs(last.wins or {}) do
        local l = T.lines[w.line]
        if l then for r = 1, math.min(w.n, T.reels) do cell(r, l[r]) end end
    end
    if last.scatter and (last.scatter.n or 0) >= 3 then for _, p in ipairs(last.scatter.at or {}) do cell(p[1], p[2]) end end
    for _, p in ipairs(type(last.jackpotAt) == "table" and last.jackpotAt or {}) do cell(p[1], p[2]) end
    return out
end
M.winCells = winCells

local function stopAuto(why)
    if not Z.auto then return end
    Z.auto, Z.autoLeft = false, 0
    log("slots: auto-spin stopped (%s)", why)
    Z.S.dirty = true
end

local function settled(now)
    local v, last = Z.S.v, Z.last
    Z.anim = nil
    for r = 1, Z.T.reels do rest(r) end
    Z.cells = winCells(last)
    Z.won, Z.winAt = last.win or 0, now
    local big = (last.win or 0) >= (last.bet or 1) * 20
    local F = CC.felt
    if last.jackpot then F.say(("JACKPOT! %s chips."):format(fmt(last.jackpot)), "win", 9000)
    elseif last.feature then F.say(("%d free spins, every win times %d."):format(last.feature, Z.T.scatter and Z.T.scatter.mult or 1), "win", 5000)
    elseif last.freeDone then F.say(("The free spins are over: %s in %d spins."):format(fmt(last.freeDone.won), last.freeDone.played or 0), "win", 6000)
    elseif big then F.say(("%s!"):format(fmt(last.win)), "win", 4000)
    else F.say("") end
    if (last.win or 0) > 0 or last.feature then F.sfx("win") end
    local free = (v.slots.free and v.slots.free.left or last.freeLeft or 0)
    Z.due = nil
    if free > 0 then Z.due = now + (last.feature and 2200 or 900)
    elseif Z.auto then
        if big or last.jackpot then stopAuto("a big win")
        else
            Z.autoLeft = Z.autoLeft - 1
            if Z.autoLeft <= 0 then stopAuto("50 spins") else Z.due = now + ((last.win or 0) > 0 and 1200 or 450) end
        end
    end
    Z.S.dirty, Z.S.repaint = true, true
end

-- ------------------------------------------------------------------ a spin
local A, B = 0.10, 0.72                                     -- gathers speed for a tenth of its time, slows for the last quarter
local V = 1 / (A / 2 + (B - A) + (1 - B) / 2)
--- How far a reel has come, 0 to 1, a part `u` into its time.
local function way(u)
    if u <= 0 then return 0 elseif u >= 1 then return 1 end
    if u < A then return V * u * u / (2 * A) end
    if u < B then return V * (A / 2 + u - A) end
    local s = (u - B) / (1 - B)
    return V * (A / 2 + B - A + (1 - B) * (s - s * s / 2))
end
M.way = way

local function start(v, now)
    local T, last = Z.T, v.slots.last
    clearWins()
    CC.felt.say("")
    Z.last, Z.waiting, Z.due = last, nil, nil
    local ms = (last.feature or last.jackpot) and (v.slots.featureMs or 4200) or (v.slots.spinMs or 2400)
    local a = { t0 = now, reels = {}, left = T.reels }
    for r = 1, T.reels do
        local time = ms * (0.42 + 0.48 * (r - 1) / math.max(1, T.reels - 1)) - 120
        local from, to, N = onStrip(r, Z.pos[r]), onStrip(r, last.stops[r]), math.floor(time / 1000 * PER_SECOND + 0.5)
        -- the strip as it goes by: what stands in the window now, then what leads to the stop (they meet at full speed)
        a.reels[r] = { time = time, N = N, at = function(j) if j >= N - 1 then return from(j - N) end return to(j) end }
        Z.pos[r] = last.stops[r]
    end
    Z.anim = a
    Z.S.dirty = true
end

local function turn(now)
    local a = Z.anim
    for r, w in ipairs(a.reels) do
        if not w.still then
            local t = now - a.t0
            if t < w.time then layReel(r, w.N * (1 - way(t / w.time)), w.at)
            elseif t < w.time + BOUNCE then
                if not w.hit then w.hit = true CC.felt.sfx("press") end
                layReel(r, -0.10 * math.sin(math.pi * (t - w.time) / BOUNCE), w.at)
            else
                w.still = true
                a.left = a.left - 1
                rest(r)
            end
        end
    end
    if a.left <= 0 then settled(now) end
end

-- ------------------------------------------------------------------ asking
local function spin(why)
    local v = Z and Z.S.v
    if not v or not v.slots or Z.anim or Z.waiting then return end
    -- (the server's machine is free a moment after the reels stand: a press in between is kept until then)
    if CC.now() < (Z.freeAt or 0) then Z.ask = why or "the next" return end
    local free = v.slots.free and v.slots.free.left > 0
    if not free and (v.you.chips or 0) < (v.slots.bet or 0) then
        stopAuto("no chips")
        return CC.felt.say("Not enough chips for this stake: the cashier tops you up once a day.", "no", 4500)
    end
    Z.waiting = CC.now() + 1500              -- (a refused ask frees the machine again)
    Z.due = nil
    CC.felt.act("spin")
    if why then log("slots: %s spins (%s)", Z.def.id, why) end
end

function M.stake(dir)
    local v = Z and Z.S.v
    if not v or not v.slots or Z.anim or Z.waiting then return end
    if CC.now() < (Z.freeAt or 0) then Z.askStake = dir return end
    local bets, i = v.slots.bets or {}, 1
    for k, b in ipairs(bets) do if b == v.slots.bet then i = k end end
    local b = bets[math.max(1, math.min(#bets, i + dir))]
    if b and b ~= v.slots.bet then
        v.slots.bet = b
        CC.felt.act("bet", { amount = b })
        CC.felt.sfx("tick")
        clearWins()
        Z.S.dirty = true
    end
end

local function auto()
    Z.auto = not Z.auto
    Z.autoLeft = Z.auto and 50 or 0
    log("slots: auto-spin %s", Z.auto and "on (50)" or "off")
    if Z.auto and not Z.anim then spin("auto") end
    Z.S.dirty = true
end

function M.press(what)
    if not Z or not Z.T then return end
    if what == "@spin" then spin("the plate") elseif what == "@auto" then auto()
    elseif what == "@plus" then M.stake(1) elseif what == "@minus" then M.stake(-1) end
end

function M.key(k)
    if not Z or not Z.T then return end
    if k == "space" or k == "enter" then spin("a key") elseif k == "a" then auto()
    elseif k == "up" or k == "w" then M.stake(1) elseif k == "down" or k == "s" then M.stake(-1)
    elseif k == "p" then if CC.cam then CC.cam.choose(CC.cam.mode() == "table" and "seat" or "table") end end
end

function M.plates() return Z and Z.T and { { "minus", "@minus" }, { "plus", "@plus" }, { "auto", "@auto" }, { "spin", "@spin" } } or {} end

-- ------------------------------------------------------------------ the play, every frame, the strip's numbers
function M.state(v)
    if not Z or not G or not v.slots then return end
    if not Z.T and not build(v) then return end
    Z.freeAt = CC.now() + (tonumber(v.slots.busyMs) or 0)
    local last = v.slots.last
    if last and last.id ~= Z.lastId then
        Z.lastId = last.id
        start(v, CC.now())
    end
end

function M.frame(now)
    if not Z or not Z.T then return end
    for _ = 1, math.min(8, #Z.queue) do
        local q = table.remove(Z.queue, 1)
        if not CC.props.owns(q[1]) then park(q[3], q[1], q[2]) end
    end
    if Z.lay and #Z.queue == 0 then
        Z.lay = false
        if not Z.anim then for r = 1, Z.T.reels do rest(r) end end
    end
    if Z.waiting and now > Z.waiting then Z.waiting = nil end
    if Z.anim then return turn(now) end
    if (Z.ask or Z.askStake) and now >= (Z.freeAt or 0) then
        local why, dir = Z.ask, Z.askStake
        Z.ask, Z.askStake = nil, nil
        if dir then M.stake(dir) end
        if why then spin(why) end
    end
    -- the gold frames blink; the win counts up
    if #Z.cells > 0 then
        local on = (now - Z.winAt) % 620 < 430
        if on ~= Z.winOn then
            Z.winOn = on
            for i, c in ipairs(Z.cells) do
                if on then CC.props.own("me:w" .. i, "reel_win", Z.def, Z.x[c[1]], G.axis[1], G.axis[2], 0, (2 - c[2]) * G.step)
                else CC.props.own("me:w" .. i, "reel_win", Z.def, Z.x[c[1]], PARK[1], PARK[2], 0, 0) end
            end
        end
    end
    if Z.won and Z.won > 0 and now - Z.winAt < 1100 then Z.S.repaint = true end
    if Z.due and now >= Z.due then
        Z.due = nil
        if (Z.S.v.slots.free and Z.S.v.slots.free.left > 0) or Z.auto then spin() end
    end
end

function M.numbers(v, put)
    if not Z or not Z.T or not v.slots then return end
    local y, z = G.front + 0.004, G.strip[1]
    local px = CC.cam and CC.cam.px and CC.cam.px(Z.def, 0, y, z, G.strip[2] * 0.66) or nil
    local last = Z.last
    local chips = v.you.chips or 0
    if Z.anim and last then chips = chips - (last.win or 0) end
    put(0.42, y, z, "STAKE  " .. fmt(v.slots.free and v.slots.free.bet or v.slots.bet), "led", px)
    put(-0.42, y, z, "CHIPS  " .. fmt(chips), "led", px)
    local free = v.slots.free and v.slots.free.left or 0
    if Z.won and Z.won > 0 then
        local u = math.min(1, (CC.now() - Z.winAt) / 1000)
        put(0, y, z, "WIN  " .. fmt(math.floor(Z.won * (1 - (1 - u) ^ 3) + 0.5)), "led", px)
    elseif free > 0 then put(0, y, z, ("FREE SPINS  %d   x%d"):format(free, v.slots.free.mult or 1), "led", px)
    elseif v.slots.jackpot then put(0, y, z, "JACKPOT  " .. fmt(v.slots.jackpot), "led", px) end
    if Z.auto then
        local p = Z.S.rail.plates[3]
        put(p[1], p[2] + 0.05, p[3] - 0.045, tostring(Z.autoLeft), "gold")
    end
end
