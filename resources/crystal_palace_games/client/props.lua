-- Crystal Palace table games (client): what lies on the felt. For every table this game follows, the server's view of
-- the play becomes props on the table: the cards (dealt from the shoe or the deck, sliding to their place; face-down
-- cards are the card back), the chip stacks of every bet (the biggest chips at the bottom, sliding in from the player),
-- winnings beside the bets at the settle, roulette's wheel (always there) and ball (spinning and dropping into the
-- pocket the server drew), the dolly on the winning number, craps' dice (thrown from the shooter's end, bouncing to a
-- stop on the faces the server rolled) and the puck, poker's stacks, bets, pot, board and dealer button.
-- Local props only (nobody else sees this game's props: every game draws its own from the same play), at most BUDGET
-- of them, the table the player sits at first, then the nearest.
-- r41 (1.4.0): the dice are drawn 2.2 times their 19 mm (a speck on the felt before) and tumble as they fly; roulette's
-- win marker is a dolly stood on the winning chips (it was a flat puck under them); the craps puck and the dealer
-- button read from the seats.
local CC = CasinoClient
local D, R = CasinoData, CasinoRules
local M = {}
CC.props = M
local log, logOnce = CC.log, CC.logOnce
local PR = Open77.props

local BUDGET = 230
local CH = 0.0036             -- a chip's thickness
local have = {}               -- key -> { id, model, x, y, z, yaw, table }
local wanted = {}             -- table id -> { key -> item }
local tweens = {}             -- key -> { f = {x,y,z,yaw}, t = {x,y,z,yaw}, t0, dur, hop }
local spins = {}              -- table id -> the wheel's spin (roulette)
local rolls = {}              -- table id -> the dice's throw (craps)
local count = 0
local stats = { created = 0, removed = 0, failed = 0, skipped = 0, moved = 0 }
local lastFail = 0

local function available() return type(PR) == "table" and type(PR.create) == "function" end

-- ------------------------------------------------------------------ props
local evict

local RESERVE = 60            -- kept free for the table the player sits at (other tables stop short of it)

local function create(key, it, at)
    local mine = CC.seated and it.table == CC.seated.table
    if count >= BUDGET and mine then evict(it.table) end
    if count >= (mine and BUDGET or (BUDGET - RESERVE)) then
        stats.skipped = stats.skipped + 1
        logOnce("budget", "props: the budget of %d is full -- the farther tables show less", BUDGET)
        return false
    end
    local path = D.models[it.model]
    if not path then
        logOnce("model:" .. tostring(it.model), "props: no model %s", tostring(it.model))
        return false
    end
    local p = at or it
    local opts = { model = path, position = { x = p.x, y = p.y, z = p.z }, yaw = p.yaw or it.yaw or 0, collision = false }
    if it.scale then opts.scale = { x = it.scale, y = it.scale, z = it.scale } end
    local ok, id, why = pcall(PR.create, opts)
    if not ok or not id then
        stats.failed = stats.failed + 1
        local now = CC.now()
        if now - lastFail > 10000 then
            lastFail = now
            log("props: %s (%s) not made: %s (%d failures so far)", key, it.model, tostring(ok and why or id), stats.failed)
        end
        return false
    end
    have[key] = { id = id, model = it.model, x = p.x, y = p.y, z = p.z, yaw = p.yaw or it.yaw or 0, table = it.table }
    count = count + 1
    stats.created = stats.created + 1
    return true
end

local function remove(key)
    local h = have[key]
    if not h then return end
    pcall(PR.remove, h.id)
    have[key] = nil
    tweens[key] = nil
    count = count - 1
    stats.removed = stats.removed + 1
end

--- Make room for the table the player sits at: the farthest other table gives its props up (it is drawn again
--- when there is room).
evict = function(keep)
    local pos = CC.myPos and CC.myPos()
    while count >= BUDGET do
        local far, fd = nil, -1
        for id, items in pairs(wanted) do
            if id ~= keep and next(items) ~= nil then
                local def = CC.defs[id]
                local d = (pos and def) and math.sqrt((def.x - pos.x) ^ 2 + (def.y - pos.y) ^ 2) or 0
                local has = false
                for k in pairs(items) do if have[k] then has = true break end end
                if has and d > fd then far, fd = id, d end
            end
        end
        if not far then return end
        local n = 0
        for k in pairs(wanted[far]) do
            if have[k] then
                local h = have[k]
                pcall(PR.remove, h.id)
                have[k], tweens[k] = nil, nil
                count = count - 1
                stats.removed = stats.removed + 1
                n = n + 1
            end
        end
        stats.evicted = (stats.evicted or 0) + n
        log("props: %s gave up %d prop(s) for the table the player sits at (budget %d)", far, n, BUDGET)
    end
end

local function place(h, x, y, z, yaw)
    h.x, h.y, h.z, h.yaw = x, y, z, yaw
    pcall(PR.setTransform, h.id, { position = { x = x, y = y, z = z }, yaw = yaw })
end

-- r41: a prop turned about all three axes (the dice in flight). Open77 turns a prop Qz(yaw) * Qx(pitch) * Qy(roll);
-- a game whose Open77 refuses the tilt gets the turn about Z only, said once.
local tiltOk = true
local function placeTilt(h, x, y, z, yaw, pitch, roll)
    if not tiltOk then return place(h, x, y, z, yaw) end
    h.x, h.y, h.z, h.yaw = x, y, z, yaw
    local ok, done, why = pcall(PR.setTransform, h.id, { position = { x = x, y = y, z = z }, yaw = yaw, pitch = pitch, roll = roll })
    if not ok or done == false then
        tiltOk = false
        log("props: this game's Open77 does not tilt a prop (%s): the dice turn about their upright only", tostring(ok and why or done))
        place(h, x, y, z, yaw)
    end
end

local function tween(key, to, dur, hop)
    local h = have[key]
    if not h then return end
    tweens[key] = { f = { x = h.x, y = h.y, z = h.z, yaw = h.yaw }, t = to, t0 = CC.now(), dur = dur or 220, hop = hop or 0 }
end

-- ------------------------------------------------------------------ a player's own things (r45)
-- The plates to press, the chips before the seat, the chip in the hand, a slot machine's reels, the pool player's line: made once,
-- moved in place as often as needed (client/felt.lua, client/reels.lua). Kept apart from what the play lays on the tables.
local own = {}                -- key -> { id, model, x, y, z, yaw, pitch }
local ownCount = 0

local function disown(key)
    local h = own[key]
    if not h then return end
    pcall(PR.remove, h.id)
    own[key] = nil
    ownCount, count = ownCount - 1, count - 1
    stats.removed = stats.removed + 1
end
M.disown = disown

--- Everything of a player's own whose key starts with `prefix` (nil: all of it) goes.
function M.disownAll(prefix)
    local n = 0
    for key in pairs(own) do
        if not prefix or key:sub(1, #prefix) == prefix then disown(key) n = n + 1 end
    end
    return n
end

--- `key` is a `model` at x, y, z of the table's own frame, turned yaw (and tilted pitch) degrees: made, or moved there.
function M.own(key, model, def, x, y, z, yaw, pitch)
    if not available() then return false end
    local path = D.models[model]
    if not path then
        logOnce("model:" .. tostring(model), "props: no model %s", tostring(model))
        return false
    end
    local wx, wy, wz = CC.world(def, x, y, z)
    yaw, pitch = (def.yaw + (yaw or 0)) % 360, pitch or 0
    local h = own[key]
    if h and h.model ~= model then
        disown(key)
        h = nil
    end
    if h then
        if math.abs(h.x - wx) + math.abs(h.y - wy) + math.abs(h.z - wz) > 0.0002 or math.abs(h.yaw - yaw) + math.abs(h.pitch - pitch) > 0.02 then
            h.x, h.y, h.z, h.yaw, h.pitch = wx, wy, wz, yaw, pitch
            pcall(PR.setTransform, h.id, { position = { x = wx, y = wy, z = wz }, yaw = yaw, pitch = pitch, roll = 0 })
        end
        return true
    end
    if count >= BUDGET then evict(def.id) end
    local ok, id, why = pcall(PR.create, { model = path, position = { x = wx, y = wy, z = wz }, yaw = yaw, pitch = pitch, roll = 0, collision = false })
    if not ok or not id then
        stats.failed = stats.failed + 1
        local now = CC.now()
        if now - lastFail > 10000 then
            lastFail = now
            log("props: %s (%s) not made: %s (%d failures so far)", key, model, tostring(ok and why or id), stats.failed)
        end
        return false
    end
    own[key] = { id = id, model = model, x = wx, y = wy, z = wz, yaw = yaw, pitch = pitch }
    ownCount, count = ownCount + 1, count + 1
    stats.created = stats.created + 1
    return true
end
function M.owns(key) return own[key] ~= nil end
function M.ownCount() return ownCount end

local function yawDiff(a, b)
    local d = (a - b) % 360
    if d > 180 then d = d - 360 end
    return d
end

--- Make the table's props what `items` says: new ones made (sliding in from where they came from), gone ones removed,
--- moved ones slid to their place. Props are keyed "<table id>/<key>".
local function sync(id, local_)
    local items = {}
    for key, it in pairs(local_) do items[id .. "/" .. key] = it end
    local before = wanted[id] or {}
    for key in pairs(before) do
        if not items[key] then remove(key) end
    end
    for key, it in pairs(items) do
        local h = have[key]
        if h and h.model ~= it.model then
            remove(key)
            h = nil
        end
        if not h then
            if it.from and create(key, it, { x = it.from.x, y = it.from.y, z = it.from.z, yaw = it.yaw }) then
                tween(key, { x = it.x, y = it.y, z = it.z, yaw = it.yaw }, it.dur or 350, it.hop or 0.02)
            elseif not it.from then
                create(key, it)
            end
        elseif it.anim then
            -- animated every frame (the wheel, the dice, a shot's balls); a shot's balls also go where the replay has them
            -- right now (snap): a frame's wait would leave them a moment where the last shot left them
            if it.snap and (math.abs(h.x - it.x) + math.abs(h.y - it.y) + math.abs(h.z - it.z) > 0.0006) then
                tweens[key] = nil
                place(h, it.x, it.y, it.z, it.yaw)
            end
        else
            local tw = tweens[key]
            local tgt = tw and tw.t or h
            if math.abs(tgt.x - it.x) + math.abs(tgt.y - it.y) + math.abs(tgt.z - it.z) > 0.0006 or math.abs(yawDiff(tgt.yaw, it.yaw)) > 0.5 then
                tween(key, { x = it.x, y = it.y, z = it.z, yaw = it.yaw }, 260, 0)
                stats.moved = stats.moved + 1
            end
        end
    end
    wanted[id] = items
end

-- ------------------------------------------------------------------ building a table's props
local function rot(x, y, deg)
    local a = math.rad(deg)
    local c, s = math.cos(a), math.sin(a)
    return x * c - y * s, x * s + y * c
end

local function cardModel(c)
    if type(c) ~= "string" or c == "??" or #c ~= 2 then return "card_back" end
    return "card_" .. c:sub(1, 1):lower() .. c:sub(2, 2):lower()
end

local function add(items, def, key, model, lx, ly, lz, lyaw, extra)
    local x, y, z = CC.world(def, lx, ly, lz)
    local it = { model = model, x = x, y = y, z = z, yaw = (def.yaw + (lyaw or 0)) % 360, table = def.id }
    if extra then
        for k, v in pairs(extra) do it[k] = v end
        if extra.fromL then
            local fx, fy, fz = CC.world(def, extra.fromL[1], extra.fromL[2], extra.fromL[3])
            it.from, it.fromL = { x = fx, y = fy, z = fz }, nil
        end
    end
    items[key] = it
    return it
end

--- A column of chips for an amount: the biggest chips at the bottom, at most 8 stack pieces (40 chips).
local function chips(items, def, key, amount, lx, ly, lz, extra)
    amount = math.floor(tonumber(amount) or 0)
    if amount <= 0 then return 0 end
    local z, i = lz, 0
    for _, pv in ipairs(R.chipsOf(amount)) do
        local v, n = pv[1], pv[2]
        while n > 0 and i < 8 do
            local k = math.min(5, n)
            i = i + 1
            add(items, def, key .. ":" .. i, ("chip_%d_%d"):format(v, k), lx, ly, z, (i * 41 + v) % 360, extra)
            z = z + k * CH
            n = n - k
        end
    end
    return i
end

--- The height of the column chips() makes for an amount.
local function stackHeight(amount)
    amount = math.floor(tonumber(amount) or 0)
    if amount <= 0 then return 0 end
    local h, i = 0, 0
    for _, pv in ipairs(R.chipsOf(amount)) do
        local n = pv[2]
        while n > 0 and i < 8 do
            local k = math.min(5, n)
            i = i + 1
            h = h + k * CH
            n = n - k
        end
    end
    return h
end
M.stackHeight = stackHeight

local function toward(ax, ay, bx, by, d)
    local dx, dy = bx - ax, by - ay
    local L = math.sqrt(dx * dx + dy * dy)
    if L < 1e-6 then return ax, ay end
    return ax + dx / L * d, ay + dy / L * d
end

-- blackjack ------------------------------------------------------------------------------------
local function blackjack(def, K, v, items)
    local shoe = { K.shoe[1], K.shoe[2], K.card_z + 0.06 }
    local settle = v.phase == "settle"
    for n, sv in ipairs(v.seats) do
        local bet = K.bets[n]
        local seat = K.seats[n]
        local fromSeat = { seat.x * 0.55 + bet[1] * 0.45, seat.y * 0.55 + bet[2] * 0.45, K.chip_z + 0.05 }
        if bet and sv.hands and #sv.hands > 0 then
            local base = K.hands[n]
            for h, hand in ipairs(sv.hands) do
                local ox, oy = rot((h - 1) * K.split_step, 0, base.yaw)
                for k, c in ipairs(hand.cards or {}) do
                    local dx, dy = rot((k - 1) * K.card_step[1], (k - 1) * K.card_step[2], base.yaw)
                    add(items, def, ("bj%d:%d:%d"):format(n, h, k), cardModel(c), base.x + ox + dx, base.y + oy + dy,
                        K.card_z + (k - 1) * 0.0004, base.yaw, { fromL = shoe, dur = 380 })
                end
                local bx, by = bet[1] + ox, bet[2] + oy
                local res = hand.result
                local lost = hand.bust or (settle and (res == "lose" or res == "bust"))
                if not lost then
                    if hand.doubled then
                        chips(items, def, ("bb%d:%d"):format(n, h), hand.bet // 2, bx, by, K.chip_z, { fromL = fromSeat })
                        local ex, ey = rot(0.05, 0, base.yaw)
                        chips(items, def, ("bd%d:%d"):format(n, h), hand.bet // 2, bx + ex, by + ey, K.chip_z, { fromL = fromSeat })
                    else
                        chips(items, def, ("bb%d:%d"):format(n, h), hand.bet, bx, by, K.chip_z, { fromL = fromSeat })
                    end
                    if settle and (res == "win" or res == "blackjack") and (hand.back or 0) > hand.bet then
                        local wx, wy = rot(-0.055, 0.0, base.yaw)
                        chips(items, def, ("bw%d:%d"):format(n, h), hand.back - hand.bet, bx + wx, by + wy, K.chip_z,
                            { fromL = { K.rack[1], K.rack[2], K.chip_z + 0.04 }, dur = 450 })
                    end
                end
            end
        elseif bet then
            chips(items, def, ("bb%d:1"):format(n), sv.bet or 0, bet[1], bet[2], K.chip_z, { fromL = fromSeat })
        end
        if K.insurance[n] and (sv.ins or 0) > 0 then
            chips(items, def, "bi" .. n, sv.ins, K.insurance[n][1], K.insurance[n][2], K.chip_z, { fromL = fromSeat })
        end
    end
    local dl = K.dealer
    for k, c in ipairs((v.dealer and v.dealer.cards) or {}) do
        add(items, def, "bjd:" .. k, cardModel(c), dl.x + (k - 1) * dl.step, dl.y, K.card_z + k * 0.0004, dl.yaw, { fromL = shoe, dur = 380 })
    end
end

-- baccarat -------------------------------------------------------------------------------------
local BAC_SPOTS = { "player", "banker", "tie", "ppair", "bpair" }
local function baccarat(def, K, v, items)
    local shoe = { K.shoe[1], K.shoe[2], K.card_z + 0.06 }
    for _, side in ipairs({ "player", "banker" }) do
        local box = K.cards[side]
        for k, c in ipairs((v[side] and v[side].cards) or {}) do
            if k <= 2 then
                add(items, def, ("bc%s%d"):format(side, k), cardModel(c), box[1] + (k - 2) * K.card_gap, box[2], K.card_z, 180,
                    { fromL = shoe, dur = 420 })
            else
                add(items, def, ("bc%s%d"):format(side, k), cardModel(c), box[1] + 0.10, box[2], K.card_z + 0.0004, 90,
                    { fromL = shoe, dur = 420 })
            end
        end
    end
    local settle = v.phase == "settle"
    local ppair = v.player and R.isPair(v.player.cards or {})
    local bpair = v.banker and R.isPair(v.banker.cards or {})
    for n, sv in ipairs(v.seats) do
        local boxes = K.boxes[n]
        local seat = K.seats[n]
        if boxes and sv.bets then
            for _, spot in ipairs(BAC_SPOTS) do
                local amt = sv.bets[spot] or 0
                local at = boxes[spot]
                if amt > 0 and at then
                    local won, push = false, false
                    if settle then
                        if spot == "player" then won, push = v.winner == "player", v.winner == "tie"
                        elseif spot == "banker" then won, push = v.winner == "banker", v.winner == "tie"
                        elseif spot == "tie" then won = v.winner == "tie"
                        elseif spot == "ppair" then won = ppair
                        else won = bpair end
                    end
                    if not settle or won or push then
                        chips(items, def, ("ba%d%s"):format(n, spot), amt, at[1], at[2], K.chip_z,
                            { fromL = { seat.x * 0.5 + at[1] * 0.5, seat.y * 0.5 + at[2] * 0.5, K.chip_z + 0.05 } })
                    end
                    if settle and won then
                        local mult = spot == "player" and 1 or (spot == "banker" and 0.95 or (spot == "tie" and 8 or 11))
                        chips(items, def, ("bw%d%s"):format(n, spot), math.floor(amt * mult), at[1] + 0.045, at[2], K.chip_z,
                            { fromL = { K.rack[1], K.rack[2], K.chip_z + 0.04 }, dur = 450 })
                    end
                end
            end
        end
    end
end

-- roulette -------------------------------------------------------------------------------------
local function rouSpot(K, key)
    local c = K.cells
    local n1, n2, n3 = c.n1, c.n2, c.n3
    local colw = math.abs(c.n4[1] - c.n1[1])
    local edge = n1[2] + math.abs(n1[2] - n2[2]) / 2           -- the line between the numbers and the dozens
    local zeroLine = n1[1] + colw / 2                           -- the line between 0 and the first column
    if c[key] then return c[key][1], c[key][2] end
    local b = R.rouBet(key)
    if not b then return nil end
    local function cell(n) return c["n" .. n] end
    if key:sub(1, 2) == "st" then
        local a = tonumber(key:sub(3))
        return cell(a)[1], edge
    elseif key:sub(1, 1) == "l" then
        local a = tonumber(key:sub(2))
        return (cell(a)[1] + cell(a + 3)[1]) / 2, edge
    elseif key == "f4" then
        return zeroLine, edge
    elseif key == "t012" then
        return zeroLine, (n1[2] + n2[2]) / 2
    elseif key == "t023" then
        return zeroLine, (n2[2] + n3[2]) / 2
    end
    if b.nums[1] == 0 then return zeroLine, cell(b.nums[2])[2] end
    local sx, sy = 0, 0
    for _, n in ipairs(b.nums) do
        sx, sy = sx + cell(n)[1], sy + cell(n)[2]
    end
    return sx / #b.nums, sy / #b.nums
end
M.rouSpot = rouSpot

local POCKET = 360 / 37
local function wheelAngle(sp, u)
    local e = 1 - (1 - u) ^ 2
    return sp.wheel0 + sp.dir * sp.wheelTurns * 360 * e
end

--- The ball at progress u: angle in the table's frame (degrees), radius, height above the wheel's pivot.
local function ballAt(K, sp, u)
    local W = K.wheel
    local idx = 0
    for i, n in ipairs(W.order) do if n == sp.n then idx = i - 1 end end
    local uL = 0.82
    local pocketA = function(uu) return wheelAngle(sp, uu) + W.zero_deg + idx * POCKET end
    if u >= uL then return pocketA(u), W.pocket_r, W.pocket_z end
    local landA = pocketA(uL)
    local g = 1 - (1 - u / uL) ^ 2
    local a = landA + (-sp.dir) * sp.ballTurns * 360 * (g - 1)
    local r, z = W.track_r, W.track_z
    if u > 0.55 then
        local t = (u - 0.55) / (uL - 0.55)
        local sm = t * t * (3 - 2 * t)
        r = W.track_r + (W.pocket_r - W.track_r) * sm
        z = W.track_z + (W.pocket_z - W.track_z) * sm
        if u > 0.70 then
            local b = (u - 0.70) / (uL - 0.70)
            z = z + 0.012 * math.abs(math.sin(math.pi * 4 * b)) * (1 - b)
        end
    end
    return a, r, z
end

local function roulette(def, K, v, items)
    local W = K.wheel
    local sp = spins[def.id]
    local angle = sp and sp.final or 0
    -- the wheel: always there (its yaw is driven by the spin)
    add(items, def, "rw", "wheel", W.x, W.y, W.z, angle, { anim = true })
    if v.spin and (v.phase == "spinning" or v.phase == "settle") then
        if not sp or sp.id ~= v.spin.id then
            local ms = v.spin.ms or 9000
            local left = v.phase == "spinning" and (v.endsIn or ms) or 0
            sp = { id = v.spin.id, n = v.spin.n, ms = ms, t0 = CC.now() - (ms - left), wheel0 = v.spin.wheel0 or 0,
                   wheelTurns = v.spin.wheelTurns or 3, ballTurns = v.spin.ballTurns or 8, dir = v.spin.dir or 1 }
            spins[def.id] = sp
        end
        local u = math.min(1, (CC.now() - sp.t0) / sp.ms)
        local a, r, z = ballAt(K, sp, u)
        local bx, by = W.x + r * math.cos(math.rad(a)), W.y + r * math.sin(math.rad(a))
        add(items, def, "rb", "roulette_ball", bx, by, W.z + z, 0, { anim = true })
        if v.phase == "settle" and v.result ~= nil and K.cells["n" .. v.result] then
            -- r41: the dolly on the winning number -- on the tallest straight-up stack there (the winning chips stay
            -- for the settle), or on the felt in the cell's middle
            local c = K.cells["n" .. v.result]
            local dx, dy, dz = c[1], c[2], K.chip_z
            local key = "n" .. v.result
            for n, sv in ipairs(v.seats) do
                for _, b in ipairs(sv.bets or {}) do
                    if b.key == key then
                        local off = K.seat_offset[n] or { 0, 0 }
                        local top = K.chip_z + stackHeight(b.amount)
                        if top > dz then dx, dy, dz = c[1] + off[1], c[2] + off[2], top end
                    end
                end
            end
            add(items, def, "rdolly", D.models.roulette_dolly and "roulette_dolly" or "puck_on", dx, dy, dz + 0.0004, 0,
                (not D.models.roulette_dolly) and { scale = 0.55 } or nil)
        end
    elseif sp then
        sp.final = wheelAngle(sp, 1)
    end
    for n, sv in ipairs(v.seats) do
        local off = K.seat_offset[n] or { 0, 0 }
        local seat = K.seats[n]
        for _, b in ipairs(sv.bets or {}) do
            local x, y = rouSpot(K, b.key)
            if x then
                local won = b.back and b.back > 0
                if v.phase ~= "settle" or b.back == nil or won then
                    chips(items, def, ("rb%d%s"):format(n, b.key), b.amount, x + off[1], y + off[2], K.chip_z,
                        { fromL = { seat.x * 0.4 + x * 0.6, seat.y * 0.4 + y * 0.6, K.chip_z + 0.06 } })
                end
                if v.phase == "settle" and won and b.back > b.amount then
                    chips(items, def, ("rw%d%s"):format(n, b.key), b.back - b.amount, x + off[1] + 0.03, y + off[2] - 0.02, K.chip_z,
                        { fromL = { x, y - 0.4, K.chip_z + 0.05 }, dur = 500 })
                end
            end
        end
    end
end

-- craps ----------------------------------------------------------------------------------------
local CRAPS_SIMPLE = { "pass", "odds", "dontpass", "field", "any7", "anycraps" }
local DIE_SCALE = 2.2                  -- r41: the dice drawn at 42 mm (the model is a real 19 mm die)
local DIE = 0.0192 * DIE_SCALE
M.DIE_SCALE, M.DIE = DIE_SCALE, DIE

--- Where a throw's two dice come to rest (the table's frame; x, y, yaw): the first anywhere in the dice's patch of
--- felt, the second beside it (35 to 85 degrees off the throw's line, 1.3 to 2 dice away: never in it). The same
--- for every game watching (from the throw's id).
local function diceRest(K, id)
    local D_ = K.dice
    local function r(seed) return ((seed * 9301 + 49297) % 233280) / 233280 end
    local x1 = D_.x0 + math.max(0.02, (D_.x1 - D_.x0) - 0.05) * r(id * 3 + 1)
    local y1 = D_.y0 + (D_.y1 - D_.y0) * r(id * 3 + 2)
    local a = ((r(id * 5) < 0.5) and -1 or 1) * math.rad(35 + 50 * r(id * 7))
    local d = DIE * (1.3 + 0.7 * r(id * 17))
    return { x1, y1, r(id * 11) * 360 }, { x1 + math.cos(a) * d, y1 + math.sin(a) * d, r(id * 13) * 360 }
end
M.diceRest = diceRest

local function craps(def, K, v, items)
    local felt = K.felt
    for n, sv in ipairs(v.seats) do
        local sp = K.spots[n]
        local seat = K.seats[n]
        if sp and sv.bets then
            local from = { seat.x * 0.4, seat.y * 0.8, K.chip_z + 0.06 }
            for _, k in ipairs(CRAPS_SIMPLE) do
                if (sv.bets[k] or 0) > 0 and sp[k] then
                    chips(items, def, ("cb%d%s"):format(n, k), sv.bets[k], sp[k][1], sp[k][2], K.chip_z, { fromL = from })
                end
            end
            for num, amt in pairs(sv.bets.place or {}) do
                if amt > 0 and sp.place[num] then
                    chips(items, def, ("cp%d:%s"):format(n, num), amt, sp.place[num][1], sp.place[num][2], K.chip_z, { fromL = from })
                end
            end
            for num, amt in pairs(sv.bets.hard or {}) do
                if amt > 0 and sp.hard[num] then
                    chips(items, def, ("ch%d:%s"):format(n, num), amt, sp.hard[num][1], sp.hard[num][2], K.chip_z, { fromL = from })
                end
            end
        end
    end
    -- the puck (r41: turned a quarter, so ON / OFF reads from the stools on the table's -x side)
    if v.point and K.puck.on[tostring(v.point)] then
        local p = K.puck.on[tostring(v.point)]
        add(items, def, "cpuck", "puck_on", p[1], p[2], K.chip_z, -90)
    else
        add(items, def, "cpuck", "puck_off", K.puck.off[1], K.puck.off[2], K.chip_z, -90)
    end
    -- the dice
    local d = v.dice
    if d and d.d1 then
        local r1, r2 = diceRest(K, d.id or 1)
        local roll = rolls[def.id]
        if not roll or roll.id ~= d.id then
            local fresh = v.phase == "rolling"
            local ms = d.ms or 2800
            local left = fresh and (v.endsIn or ms) or 0
            local shooterY = 0
            if d.by and K.seats[d.by] then shooterY = K.seats[d.by].y * 0.25 end
            roll = { id = d.id, t0 = CC.now() - (ms - left), dur = math.max(600, ms - 900), r1 = r1, r2 = r2,
                     s1 = { K.dice.from_x, shooterY - 0.03 }, s2 = { K.dice.from_x - 0.02, shooterY + 0.04 } }
            rolls[def.id] = roll
        end
        add(items, def, "cd1", "die_" .. d.d1, r1[1], r1[2], felt, r1[3], { anim = true, scale = DIE_SCALE })
        add(items, def, "cd2", "die_" .. d.d2, r2[1], r2[2], felt, r2[3], { anim = true, scale = DIE_SCALE })
    end
end

-- poker ----------------------------------------------------------------------------------------
local function poker(def, K, v, items)
    local deck = { K.deck[1], K.deck[2], K.card_z + 0.05 }
    local inBets = 0
    for n, sv in ipairs(v.seats) do
        local S = K.seats[n]
        if S and not sv.empty then
            if sv.cards then
                -- r45: my own two lie face up -- in my game only (every game lays its own cards; the others' come as "??")
                local mine = CC.seated ~= nil and CC.seated.table == def.id and CC.seated.seat == n
                for k = 1, 2 do
                    local c = sv.cards[k]
                    if c then
                        local dx, dy = rot((k - 1.5) * 0.05, 0, S.card_yaw)
                        local model = (sv.shown or mine) and cardModel(c) or "card_back"
                        add(items, def, ("pc%d:%d"):format(n, k), model, S.cards[1] + dx, S.cards[2] + dy, K.card_z + k * 0.0004,
                            S.card_yaw + (k - 1.5) * 8, { fromL = deck, dur = 360 })
                    end
                end
            end
            chips(items, def, "ps" .. n, sv.stack or 0, S.stack[1], S.stack[2], K.chip_z)
            if (sv.bet or 0) > 0 then
                chips(items, def, "pb" .. n, sv.bet, S.bet[1], S.bet[2], K.chip_z, { fromL = { S.stack[1], S.stack[2], K.chip_z + 0.04 } })
                inBets = inBets + sv.bet
            end
        end
    end
    if v.button and K.seats[v.button] then
        local b = K.seats[v.button].button
        add(items, def, "pbtn", "dealer_button", b[1], b[2], K.chip_z, K.seats[v.button].card_yaw or 0)   -- r41: read from its seat
    end
    for i, c in ipairs(v.board or {}) do
        local b = K.board[i]
        if b then add(items, def, "pbd" .. i, cardModel(c), b[1], b[2], K.card_z, K.board_yaw, { fromL = deck, dur = 360 }) end
    end
    local pot = (v.pot or 0) - inBets
    if v.phase ~= "showdown" and pot > 0 then chips(items, def, "ppot", pot, K.pot[1], K.pot[2], K.chip_z) end
end

-- pool (r29) -----------------------------------------------------------------------------------
local shots = {}              -- table id -> the shot being replayed: { id, t0, shot }

--- The cue's place for an aim: its tip behind the cue ball (pulled back with the power), along the aim (table frame)
--- and how high its tip meets the ball (r45: follow above the middle, draw under it)
local function cueAt(K, cb, aim)
    local back = (K.ball_r or 0.0285) + 0.08 + 0.22 * (tonumber(aim.power) or 0.4)
    local a = tonumber(aim.angle) or 0
    return cb.x - math.cos(a) * back, cb.y - math.sin(a) * back, math.deg(a), 0.004 + 0.011 * (tonumber(aim.spin) or 0)
end

local function pool(def, K, v, items)
    local P_ = v.pool or {}
    local zb = K.felt + (K.ball_r or 0.0285)
    local shot = v.phase == "rolling" and P_.shot or nil
    local sh = shots[def.id]
    if shot and (not sh or sh.id ~= shot.id) then
        sh = { id = shot.id, t0 = CC.now() - (tonumber(shot.elapsed) or 0), shot = shot }
        shots[def.id] = sh
        log("pool: %s shot #%d (%.1f s) replayed from %d ms in", def.id, shot.id, tonumber(shot.t) or 0, tonumber(shot.elapsed) or 0)
    end
    -- r45: the cue ball in this player's hand, or just put down by it, is where the hand has it (client/felt.lua)
    local held = CC.poolHeld and CC.poolHeld.table == def.id and CC.poolHeld or nil
    for _, b in ipairs(P_.balls or {}) do
        if b.n == 0 and held and not shot then
            add(items, def, "pb0", "pool_ball_0", held.x, held.y, zb + (held.up or 0), 0, { anim = true, snap = true })
        elseif b.on then
            local x, y, z = b.x, b.y, zb
            if shot then
                local sx, sy, on = Pool.at(shot, b.n, (CC.now() - sh.t0) / 1000)
                if sx then x, y = sx, sy end
                if on == false then z = zb - 0.16 end            -- already down a pocket: under the felt
            end
            add(items, def, "pb" .. b.n, "pool_ball_" .. b.n, x, y, z, (b.n * 47) % 360, shot and { anim = true, snap = true } or nil)
        end
    end
    if v.phase == "aim" then
        local aim = P_.aim
        local mine = CC.seated and CC.seated.table == def.id and v.you and v.you.seat and v.you.seat == P_.turn
        if mine and CC.poolAim and CC.poolAim.table == def.id then aim = CC.poolAim end
        if mine and CC.poolAim and CC.poolAim.hide then aim = nil end       -- the cue ball is in the hand: no cue yet
        local cb = nil
        for _, b in ipairs(P_.balls or {}) do if b.n == 0 and (b.on or held) then cb = b end end
        if aim and cb then
            if held then cb = held end
            local x, y, yaw, up = cueAt(K, cb, aim)
            add(items, def, "pcue", "pool_cue", x, y, zb + up, yaw, mine and { anim = true } or nil)
        end
    end
end

--- This player's own aim, from the screen: the cue moves at once (no slide)
function M.poolAim(id)
    local def, v = CC.defs[id], CC.states[id]
    local h = have[id .. "/pcue"]
    if not def or not v or not v.pool or v.phase ~= "aim" or not CC.poolAim then return end
    -- only on this player's own turn (the cue on the felt is the shooter's)
    if not (CC.seated and CC.seated.table == id and v.you and v.you.seat and v.you.seat == v.pool.turn) then return end
    local cb = nil
    for _, b in ipairs(v.pool.balls or {}) do if b.n == 0 and b.on then cb = b end end
    if CC.poolHeld and CC.poolHeld.table == id then cb = CC.poolHeld end
    if not h or not cb then return M.wake(id) end
    local K = CC.kind(def)
    local x, y, yaw, up = cueAt(K, cb, CC.poolAim)
    local wx, wy, wz = CC.world(def, x, y, K.felt + (K.ball_r or 0.0285) + up)
    place(h, wx, wy, wz, (def.yaw + yaw) % 360)
end

local BUILD = { blackjack = blackjack, baccarat = baccarat, roulette = roulette, craps = craps, poker = poker, pool = pool,
                slots = function() end }      -- r45: a slot machine's reels are its player's own (client/reels.lua)

local function rebuild(id)
    local v = CC.states[id]
    local def = CC.defs[id]
    if not v or not def or not available() then return end
    local K = CC.kind(def)
    local items = {}
    local ok, err = pcall(BUILD[def.game], def, K, v, items)
    if not ok then
        logOnce("build:" .. def.game .. tostring(err), "props: %s %s could not be laid out: %s", id, def.game, tostring(err))
        return
    end
    sync(id, items)
end

-- ------------------------------------------------------------------ the server's views come in
function M.onState(v, old)
    if not available() then
        logOnce("noprops", "no Open77.props in this client: the cards and chips cannot be shown")
        return
    end
    rebuild(v.id)
end

function M.wake(id) rebuild(id) end

function M.drop(id)
    for key in pairs(wanted[id] or {}) do remove(key) end
    wanted[id], spins[id], rolls[id], shots[id] = nil, nil, nil, nil
end

function M.count() return count end
function M.stats() return stats end

local lastResync = 0
function M.tick(pos, near)
    local now = CC.now()
    -- the budget may have left some out: try again now and then (the seated table first)
    if now - lastResync > 2000 then
        lastResync = now
        if CC.seated then rebuild(CC.seated.table) end
        for id in pairs(wanted) do
            if not CC.seated or id ~= CC.seated.table then rebuild(id) end
        end
    end
end

-- ------------------------------------------------------------------ every frame: slides, the wheel, the dice
local function animate(now)
    local busy = false
    for key, tw in pairs(tweens) do
        local h = have[key]
        if not h then
            tweens[key] = nil
        else
            local u = math.min(1, (now - tw.t0) / tw.dur)
            local e = 1 - (1 - u) ^ 3
            place(h, tw.f.x + (tw.t.x - tw.f.x) * e, tw.f.y + (tw.t.y - tw.f.y) * e,
                tw.f.z + (tw.t.z - tw.f.z) * e + tw.hop * 4 * u * (1 - u), tw.f.yaw + yawDiff(tw.t.yaw, tw.f.yaw) * e)
            if u >= 1 then tweens[key] = nil else busy = true end
        end
    end
    for id, sp in pairs(spins) do
        local def, v = CC.defs[id], CC.states[id]
        if def and v and (v.phase == "spinning" or v.phase == "settle") and v.spin and sp.id == v.spin.id then
            local K = CC.kind(def)
            local W = K.wheel
            local u = math.min(1, (now - sp.t0) / sp.ms)
            local wh = have[id .. "/rw"]
            if wh then
                local wx, wy, wz = CC.world(def, W.x, W.y, W.z)
                place(wh, wx, wy, wz, (def.yaw + wheelAngle(sp, u)) % 360)
            end
            local bh = have[id .. "/rb"]
            if bh then
                local a, r, z = ballAt(K, sp, u)
                local bx, by, bz = CC.world(def, W.x + r * math.cos(math.rad(a)), W.y + r * math.sin(math.rad(a)), W.z + z)
                place(bh, bx, by, bz, 0)
            end
            if u < 1 then busy = true else sp.final = wheelAngle(sp, 1) end
        end
    end
    for id, sh in pairs(shots) do
        local def, v = CC.defs[id], CC.states[id]
        if def and v and v.phase == "rolling" and v.pool and v.pool.shot and v.pool.shot.id == sh.id then
            local K = CC.kind(def)
            local t = (now - sh.t0) / 1000
            local zb = K.felt + (K.ball_r or 0.0285)
            for n = 0, 15 do
                local h = have[id .. "/pb" .. n]
                if h then
                    local x, y, on = Pool.at(sh.shot, n, t)
                    if x then
                        local wx, wy, wz = CC.world(def, x, y, on and zb or (zb - 0.16))     -- down a pocket: under the felt
                        place(h, wx, wy, wz, h.yaw)
                    end
                end
            end
            if t < (tonumber(sh.shot.t) or 0) + 0.5 then busy = true end
        elseif not (v and v.phase == "rolling") then
            shots[id] = nil
        end
    end
    for id, roll in pairs(rolls) do
        local def = CC.defs[id]
        local u = (now - roll.t0) / roll.dur
        if def and u > -0.05 and u < 1.0 then
            u = math.max(0, u)
            local K = CC.kind(def)
            local felt = K.felt
            for i, pair in ipairs({ { "cd1", roll.s1, roll.r1 }, { "cd2", roll.s2, roll.r2 } }) do
                local h = have[id .. "/" .. pair[1]]
                if h then
                    local s, r = pair[2], pair[3]
                    local e = 1 - (1 - u) ^ 2
                    local lx = s[1] + (r[1] - s[1]) * e
                    local ly = s[2] + (r[2] - s[2]) * e
                    -- three bounces, each lower
                    local hop = 0.22 * math.abs(math.sin(math.pi * 3 * u)) * (1 - u) ^ 1.6
                    -- r41: the die tumbles about all three axes and comes down flat on the face the server rolled (the
                    -- turns run out with the throw). Its model's pivot is its underside: the die's MIDDLE follows
                    -- the path, so the pivot is half a die under it along the die's own up.
                    local yaw = (def.yaw + r[3] + (1 - e) * (900 + i * 170)) % 360
                    local pitch = ((1 - e) * (1080 + i * 230)) % 360
                    local rollA = ((1 - e) * (720 - i * 190)) % 360
                    local ya, pa, ra = math.rad(yaw), math.rad(pitch), math.rad(rollA)
                    local ux = math.sin(ra) * math.cos(ya) + math.cos(ra) * math.sin(pa) * math.sin(ya)
                    local uy = math.sin(ra) * math.sin(ya) - math.cos(ra) * math.sin(pa) * math.cos(ya)
                    local uz = math.cos(ra) * math.cos(pa)
                    local half = DIE / 2
                    -- a tilted die's lowest corner is under its middle by up to 0.87 of its size: it never dips into the felt
                    local lift = half * (1 + 0.75 * math.min(1, 3 * (1 - math.abs(uz)))) + hop + (1 - u) * 0.05
                    local x, y, z = CC.world(def, lx, ly, felt + lift)
                    if tiltOk then
                        placeTilt(h, x - ux * half, y - uy * half, z - uz * half, yaw, pitch, rollA)
                    else
                        place(h, x, y, z - half, yaw)
                    end
                end
            end
            busy = true
        elseif def and u >= 1.0 and not roll.rested then
            roll.rested = true
            local K = CC.kind(def)
            for _, pair in ipairs({ { "cd1", roll.r1 }, { "cd2", roll.r2 } }) do
                local h = have[id .. "/" .. pair[1]]
                if h then
                    local x, y, z = CC.world(def, pair[2][1], pair[2][2], K.felt)
                    placeTilt(h, x, y, z, (def.yaw + pair[2][3]) % 360, 0, 0)       -- flat on the felt
                end
            end
        end
    end
    return busy
end

CreateThread(function()
    local lastLog = 0
    while true do
        local now = CC.now()
        local busy = available() and animate(now) or false
        if now - lastLog > 120000 and stats.created > 0 then
            lastLog = now
            log("props: %d on the tables now; %d made, %d removed, %d slid, %d not made (budget %d), %d failures", count,
                stats.created, stats.removed, stats.moved, stats.skipped, BUDGET, stats.failed)
        end
        Wait(busy and (CC.frameMs or 0) or 50)       -- every frame while something moves
    end
end)
