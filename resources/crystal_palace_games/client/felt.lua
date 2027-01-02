-- Crystal Palace table games (client, r45): THE HAND ON THE FELT. The owner (issue 5): "make the pool and casino game scripts better remove
-- the hud/ui and use actual tables". There is no page any more, no panel, no button bar. Seated, the mouse is your hand on the table:
--
--   * your chips lie on the felt before you, one little stack of each kind you can bet; the next one hangs from your hand over the box you
--     point at and goes down with a click (right click takes back; the wheel, 1 to 7 or a click on a stack changes the chip);
--   * the moves are brass plates on the table's rim -- DEAL, HIT, STAND, SPIN, FOLD ... -- only those you can play right now lie there; they
--     rise under the pointer and are pressed down by a click (generator/models/m_plates.py, generator/rails45.py);
--   * at the pool table the cue follows the pointer; hold the button, draw the cue back with the mouse and let go: that is the stroke. The
--     wheel raises or lowers the tip (follow, draw);
--   * a slot machine turns real reels (client/reels.lua).
--
-- What is drawn over the picture (ui/table.rml, NativeUI: no browser, no graphics memory of its own) is small: the numbers by the chips and
-- the cards, the dealer's words, the prompt at a free seat. Nothing here decides anything: every click only ASKS the server.
-- Keys go on working for whoever likes them better: see KEYS.
local CC, D, R, RL, cfg = CasinoClient, CasinoData, CasinoRules, CasinoRails, CasinoConfig
local M = {}
CC.felt = M
local log, logOnce = CC.log, CC.logOnce
local fmt = R.fmt

local CHIPS = { 1, 5, 25, 100, 500, 1000, 5000 }
M.CHIPS = CHIPS
local PLATE_W, PLATE_D, PLATE_UP = 0.124, 0.052, 0.0045
local HANG = 0.028               -- the next chip over its box
local LABELS = 40                -- ui/table.rml's #n1 .. #n40

local S = nil                    -- the sitting: { def, K, rail, seat, game, v, ... }
M.S = function() return S end

-- ------------------------------------------------------------------ the document
local ui, uiWhy = nil, nil
local view = { w = 1920, h = 1080, at = -1e9 }
local said = { text = nil, class = nil, till = 0, on = false }
local keysTill, helped = 0, nil

local function call(what, fn, ...)
    local ok, err = pcall(fn, ...)
    if not ok then logOnce("ui:" .. what .. tostring(err), "ui: %s failed: %s", what, tostring(err)) end
    return ok
end

local function screen()
    local now = CC.now()
    if ui and now - view.at > 1000 then
        view.at = now
        local ok, st = pcall(function() return ui:state() end)
        if ok and type(st) == "table" and (tonumber(st.width) or 0) > 0 and (tonumber(st.height) or 0) > 0 then
            view.w, view.h = tonumber(st.width), tonumber(st.height)
        end
    end
    return view.w, view.h
end
function M.aspect() local w, h = screen() return w / math.max(1, h) end
M.size = screen

-- at these the plates lie in the middle of the picture: the words stand below them, not at the picture's top (ui/table.rml: .low)
local LOW = { roulette = true, pool = true, slots = true }
local function low() return S ~= nil and LOW[S.game] == true end

--- The dealer's words: one line, for `ms` (nil: until something else is said).
function M.say(text, class, ms)
    if not ui then return end
    text = tostring(text or "")
    if text == "" then
        if said.on then
            said.on = false
            call("say", function() ui:animate("#say", { to = { opacity = 0 }, duration = 0.3 }) end)
        end
        return
    end
    said.till = CC.now() + (ms or 600000)
    if said.on and said.text == text and said.class == class then return end
    said.text, said.class, said.on = text, class, true
    if S then S.repaint = true end
    call("say", function()
        ui:text("#say", text)
        ui:setClasses("#say", (class or "") .. (low() and " low" or ""))
        ui:animate("#say", { from = { opacity = 0, y = 8 }, to = { opacity = 1, y = 0 }, duration = 0.18 })
    end)
end
function M.said() return said.on and said.text or nil end

--- What the mouse does at this table: a line for the first seconds.
function M.keys(text, ms)
    if not ui then return end
    keysTill = text and CC.now() + (ms or 11000) or 0
    helped = text
    call("keys", function()
        if text then ui:text("#keys", text) ui:setClasses("#keys", low() and "low" or "") end
        ui:animate("#keys", { to = { opacity = text and 0.92 or 0 }, duration = 0.4 })
    end)
end

local hintOn = false
--- The prompt at a free seat or the cashier's window (nil: none): { key, what, where, taken }.
function M.hint(h)
    if not ui then return end
    call("hint", function()
        if h then
            ui:text("#key", h.key or "E")
            ui:text("#what", h.what or "")
            ui:text("#where", h.where or "")
            ui:setClasses("#hint", h.taken and "taken" or "")
        end
        if h or hintOn then ui:animate("#hint", { to = { opacity = h and 1 or 0 }, duration = h and 0.18 or 0.12 }) end
    end)
    hintOn = h ~= nil
end

-- ------------------------------------------------------------------ the numbers by the chips and the cards
local labels, shown = {}, {}
--- A word that lies at x, y, z of the table's frame this time round; first: the others make room for it.
local function put(x, y, z, text, class, px, first)
    if not S or #labels >= LABELS or text == nil or text == "" then return end
    local wx, wy, wz = CC.world(S.def, x, y, z)
    labels[#labels + 1] = { x = wx, y = wy, z = wz, text = tostring(text), class = class or "", px = px, first = first }
end
M.put = put
--- A box whose name stands over it just now (the pointer is on it): its number is in that name.
local function named(key) local h = S and S.hover return h ~= nil and h.box ~= nil and h.box.key == key and h.box.name ~= nil end
-- how high the letters of each class are (ui/table.rml), at 1080 lines; in a picture less wide than 16:9 the table is smaller, and so are they
local HIGH = { { "huge", 54 }, { "big", 34 }, { "dim", 18 } }
local function high(class) for _, c in ipairs(HIGH) do if class:find(c[1], 1, true) then return c[2] end end return 21 end

--- where a word stands in the picture: its middle and half its width and height in pixels; nil: it is not in the picture
local function stands(w, CAM, wide, tall)
    if type(CAM) ~= "table" or type(CAM.project) ~= "function" then return nil end
    local ok, p = pcall(CAM.project, { x = w.x, y = w.y, z = w.z })
    if not ok or type(p) ~= "table" or p.onScreen == false then return nil end
    local x, y = tonumber(p.x), tonumber(p.y)
    if not x or not y or x <= 0 or x >= 1 or y <= 0 or y >= 1 then return nil end
    -- (half a letter's height wide on average; a word stays whole in the picture, with a little air)
    local size = w.px or high(w.class) * math.min(tall / 1080, wide / 1920)
    local hx, hy = math.min(wide * 0.45, #w.text * size * 0.25), size * 0.5
    return { math.max(hx + 6, math.min(wide - hx - 6, x * wide)), math.max(hy + 6, math.min(tall - hy - 6, y * tall)), hx * 0.9, hy * 0.9, size }
end
local function meet(a, b) return math.abs(a[1] - b[1]) < a[3] + b[3] and math.abs(a[2] - b[2]) < a[4] + b[4] end

local function paint()
    if not ui then return end
    local CAM = Open77.camera
    local wide, tall = screen()
    local dp, at, rooms = tall / 1080, {}, {}
    local narrow = wide / tall < 1.76
    -- the dealer's words, the help and the name under the pointer have the room they need; a number that would lie under them waits
    for _, l in ipairs({ { said.on and said.text, 28, 44 + 17, 92 + 17 }, { keysTill > 0 and helped, 19, 84 + 12, 44 + 12 } }) do
        if l[1] then rooms[#rooms + 1] = { wide / 2, low() and tall - l[4] * dp or l[3] * dp, #l[1] * l[2] * dp * 0.22, l[2] * dp * 0.6 } end
    end
    local function room(i) for _, r in ipairs(at[i] and rooms or {}) do if meet(at[i], r) then at[i] = nil return end end end
    for i, w in ipairs(labels) do at[i] = stands(w, CAM, wide, tall) end
    for i, w in ipairs(labels) do if w.first then room(i) rooms[#rooms + 1] = at[i] end end
    for i, w in ipairs(labels) do if not w.first then room(i) end end
    call("labels", function()
        ui:batch(function()
            for i = 1, LABELS do
                local w, h, p = labels[i], shown[i], at[i]
                if p then
                    local l, t = ("%.2f%%"):format(p[1] / wide * 100), ("%.2f%%"):format(p[2] / tall * 100)
                    if not h then h = {} shown[i] = h end
                    local sel = "#n" .. i
                    if h.text ~= w.text then h.text = w.text ui:text(sel, w.text) end
                    if h.class ~= w.class then h.class = w.class ui:setClasses(sel, w.class ~= "" and ("n " .. w.class) or "n") end
                    local px = (w.px or narrow) and math.floor(p[5] + 0.5) or false
                    if h.px ~= px then
                        h.px = px
                        ui:style(sel, { ["font-size"] = px and (px .. "px") or false, ["line-height"] = px and (px .. "px") or false,
                                        ["margin-top"] = px and (-math.floor(px / 2) .. "px") or false })
                    end
                    if h.l ~= l or h.t ~= t or not h.on then
                        h.l, h.t, h.on = l, t, true
                        ui:style(sel, { left = l, top = t, display = "block" })
                    end
                elseif h and h.on then
                    h.on = false
                    ui:style("#n" .. i, "display", "none")
                end
            end
        end)
    end)
end

-- ------------------------------------------------------------------ the game's own sounds
local SOUND = { press = "ui_menu_onpress", win = "ui_menu_item_bought", tick = "ui_menu_hover" }
local function sfx(kind)
    local F = type(Open77.sfx) == "table" and Open77.sfx.play2d
    if type(F) ~= "function" then return end
    local ok, done, why = pcall(F, SOUND[kind] or kind)
    if not ok or done ~= true then logOnce("sfx:" .. kind, "sound %s not played: %s", kind, tostring(ok and why or done)) end
end
M.sfx = sfx

-- ------------------------------------------------------------------ asking the server
local function act(name, args)
    if not S then return end
    local a = args or {}
    a.act, a.table = name, S.def.id
    TriggerServerEvent("cp_games:act", a)
end
M.act = act

--- A first chip on an empty box goes down as at least the table's minimum (the server refuses less).
local function stakeOf(lies, noMin)
    local lo = S.def.limits and S.def.limits[1] or 1
    if not noMin and not (lies and lies > 0) and S.chip < lo then return lo end
    return S.chip
end

local function me() return S and S.v and S.v.seats and S.v.seats[S.seat] or nil end
M.me = me

-- ------------------------------------------------------------------ where the pointer is on the table
local function ray()
    local CAM = Open77.camera
    if type(CAM) ~= "table" or type(CAM.unproject) ~= "function" then
        logOnce("noray", "no Open77.camera.unproject in this game: the table cannot be pointed at (the keys still play)")
        return nil
    end
    local ok, r, why = pcall(CAM.unproject, S.px, S.py)
    if not ok or type(r) ~= "table" or type(r.origin) ~= "table" or type(r.direction) ~= "table" then
        logOnce("ray:" .. tostring(ok and why or r), "the pointer's way into the world is not known: %s", tostring(ok and why or r))
        return nil
    end
    return r.origin, r.direction
end

--- World to the table's own frame.
local function toLocal(def, x, y)
    local a = math.rad(def.yaw)
    local c, s = math.cos(a), math.sin(a)
    local dx, dy = x - def.x, y - def.y
    return dx * c + dy * s, -dx * s + dy * c
end
M.toLocal = toLocal

--- Where the pointer's way goes through the level `z` over the table's floor (its own frame); nil: it does not.
local function at(o, d, z)
    if math.abs(d.z) < 1e-4 then return nil end
    local t = (S.def.z + z - o.z) / d.z
    if t <= 0 or t > 15 then return nil end
    return toLocal(S.def, o.x + d.x * t, o.y + d.y * t)
end

--- Is the pointer on a plate lying at p = { x, y, z, yaw, pitch } (however it is turned)?
local function onPlate(o, d, p)
    local cx, cy, cz = CC.world(S.def, p[1], p[2], p[3])
    local a, b = math.rad(S.def.yaw + p[4]), math.rad(p[5] or 0)
    local ca, sa, cb, sb = math.cos(a), math.sin(a), math.cos(b), math.sin(b)
    local nx, ny, nz = sa * sb, -ca * sb, cb
    local dn = d.x * nx + d.y * ny + d.z * nz
    if math.abs(dn) < 1e-5 then return false end
    local t = ((cx - o.x) * nx + (cy - o.y) * ny + (cz - o.z) * nz) / dn
    if t <= 0 or t > 15 then return false end
    local qx, qy, qz = o.x + d.x * t - cx, o.y + d.y * t - cy, o.z + d.z * t - cz
    local u = qx * ca + qy * sa
    local v = -qx * sa * cb + qy * ca * cb + qz * sb
    return math.abs(u) <= PLATE_W / 2 + 0.006 and math.abs(v) <= PLATE_D / 2 + 0.006
end

-- ------------------------------------------------------------------ the boxes of each felt
local function rot(x, y, deg)
    local a = math.rad(deg)
    local c, s = math.cos(a), math.sin(a)
    return x * c - y * s, x * s + y * c
end

--- What a point of roulette's layout bets on: a number, the line between two, a corner, the outer line, an outside box.
function M.rouKey(K, x, y)
    local c = K.cells
    local cw, ch = math.abs(c.n4[1] - c.n1[1]), math.abs(c.n2[2] - c.n1[2])
    local right = c.n1[1] + cw / 2                    -- the line between 0 and the numbers (x falls as the numbers rise)
    local left = c.n34[1] - cw / 2
    local near, far = c.n1[2] + ch / 2, c.n3[2] - ch / 2       -- the numbers' edge by the players (y rises towards them), and the far one
    local E = 0.24
    if y > near + ch * E * 0.5 then
        -- the dozens, then the even chances
        local best, bd = nil, 9
        for _, k in ipairs({ "doz1", "doz2", "doz3", "low", "even", "red", "black", "odd", "high" }) do
            local wide = k:sub(1, 3) == "doz" and 2 * cw or cw
            if math.abs(y - c[k][2]) <= ch / 2 and math.abs(x - c[k][1]) <= wide then
                local d = math.abs(x - c[k][1])
                if d < bd then best, bd = k, d end
            end
        end
        return best
    end
    if y < far - 0.02 then return nil end
    if x < left then
        for k = 1, 3 do
            local q = c["col" .. k]
            if math.abs(y - q[2]) <= ch / 2 and x > q[1] - 0.06 then return "col" .. k end
        end
        return nil
    end
    if x > right + cw * 0.10 then return (x < c.n0[1] + 0.075) and "n0" or nil end
    local gx = math.max(0, math.min(12 * cw - 1e-6, right - x))
    local col, fx = math.floor(gx / cw), (gx / cw) % 1           -- fx: 0 by the zero's side, 1 by the next column's
    local gy = math.max(0, math.min(3 * ch - 1e-6, y - far))
    local row, fy = math.floor(gy / ch), (gy / ch) % 1           -- row 0: 3, 6 ..; fy: 1 towards the players
    local n = 3 * col + (3 - row)
    local L, Rt, T, B = fx < E, fx > 1 - E, fy < E, fy > 1 - E
    if row == 2 and (B or y >= near) then                        -- the outer line: streets and six lines
        if L and col == 0 then return "f4" end
        if L then return "l" .. (3 * (col - 1) + 1) end
        if Rt and col < 11 then return "l" .. (3 * col + 1) end
        return "st" .. (3 * col + 1)
    end
    local other = nil                                            -- the number across the line along the table
    if T and row > 0 then other = n + 1 end
    if B and row < 2 then other = n - 1 end
    if L and col == 0 then
        if other then return math.min(n, other) == 1 and "t012" or "t023" end
        return "s0_" .. n
    end
    local next_ = nil
    if L and col > 0 then next_ = n - 3 end
    if Rt and col < 11 then next_ = n + 3 end
    if next_ and other then return "c" .. math.min(n, next_, other, other + next_ - n) end
    if next_ then return ("s%d_%d"):format(math.min(n, next_), math.max(n, next_)) end
    if other then return ("s%d_%d"):format(math.min(n, other), math.max(n, other)) end
    return "n" .. n
end

--- What a point of the craps layout bets on (both halves are printed the same; the middle block once). With a point on, the pass line
--- takes the odds behind it, as at a real table.
function M.crapsKey(x, y, point)
    local function box(x0, x1, y0, y1, yy) yy = yy or y return x >= x0 and x <= x1 and yy >= y0 and yy <= y1 end
    local a = math.abs(y)
    if box(-0.645, -0.49, 0.41, 1.29, a) or box(-0.645, 0.56, 1.285, 1.44, a) then return point and "odds" or "pass" end
    if box(-0.72, -0.645, 0.41, 1.29, a) then return point and "odds" or nil end
    if box(-0.49, -0.31, 0.41, 1.0, a) or box(-0.18, 0.60, 1.115, 1.28, a) then return "dontpass" end
    if box(-0.31, 0.10, 0.41, 1.112, a) then return "field" end
    if x >= 0.31 and x <= 0.655 and a >= 0.255 and a <= 0.955 then
        local lines = { { 0.84, "place4" }, { 0.725, "place5" }, { 0.61, "place6" }, { 0.49, "place8" }, { 0.37, "place9" }, { 0.0, "place10" } }
        for _, l in ipairs(lines) do if a >= l[1] then return l[2] end end
    end
    if a <= 0.272 then
        if box(-0.61, -0.515, -0.272, 0.272) then return "anycraps" end
        if x >= -0.205 and x < -0.05 then return y > 0 and "hard6" or "hard10" end
        if x >= -0.05 and x <= 0.10 then return y > 0 and "hard8" or "hard4" end
        if x > 0.10 and x <= 0.255 and a <= 0.2 then return "any7" end
    end
    return nil
end

local CRAPS_NAME = { pass = "Pass line, 1 to 1", dontpass = "Don't pass, 1 to 1", odds = "Odds behind the line", field = "Field, one roll",
                     any7 = "Any seven, 4 to 1", anycraps = "Any craps, 7 to 1" }
local function crapsName(k)
    if CRAPS_NAME[k] then return CRAPS_NAME[k] end
    local n = tonumber(k:match("^place(%d+)$"))
    if n then return ("Place %d, %d to %d"):format(n, R.CRAPS_PLACE[n][1], R.CRAPS_PLACE[n][2]) end
    n = tonumber(k:match("^hard(%d+)$"))
    return n and ("Hard %d, %d to 1"):format(n, R.CRAPS_HARD[n]) or k
end
local function crapsSpot(sp, k)
    local n = k:match("^place(%d+)$")
    if n then return sp.place[n] end
    n = k:match("^hard(%d+)$")
    if n then return sp.hard[n] end
    return sp[k]
end
local function crapsLies(b, k)
    if not b then return 0 end
    local n = k:match("^place(%d+)$")
    if n then return (b.place or {})[n] or 0 end
    n = k:match("^hard(%d+)$")
    if n then return (b.hard or {})[n] or 0 end
    return b[k] or 0
end

local BAC_NAME = { player = "Player, 1 to 1", banker = "Banker, 19 to 20", tie = "Tie, 8 to 1", ppair = "Player pair, 11 to 1", bpair = "Banker pair, 11 to 1" }
local BAC_ORDER = { "player", "banker", "tie", "ppair", "bpair" }

-- ------------------------------------------------------------------ each game at the table
-- plates(v, m): what lies on the rim, place by place: { plate, act, args } or false
-- box(x, y): the box there: { key, x, y, name, lies, bet = { act args without the amount }, noMin }
-- back(box): right click
-- numbers(v, m): the words by the chips and cards
local function open(v) return v.phase == "betting" or v.phase == "idle" end
local function any(t) for _, a in pairs(t or {}) do if type(a) == "number" and a > 0 then return true end end return false end
local GAME = {}

local function clock(v, mine)
    -- the last seconds to act, by the first plate
    if not mine or not S.ends or not S.rail then return end
    local left = math.ceil((S.ends - CC.now()) / 1000)
    if left < 0 or left > 10 then return end
    local p = S.rail.plates[1]
    local dx, dy = rot(-PLATE_W / 2 - 0.035, 0, p[4])
    put(p[1] + dx, p[2] + dy, p[3] + 0.01, tostring(left), left <= 5 and "red" or "gold")
end

GAME.blackjack = {
    help = "Click your circle to bet, right click to take it back     Wheel: the chip     V: the view",
    plates = function(v, m)
        if v.phase == "insurance" then return v.you.insurance and { { "insure", "insure" }, { "no", "noinsure" } } or {} end
        local can = v.you.can
        if can then return { { "hit", "hit" }, { "stand", "stand" }, can.double and { "double", "double" } or false, can.split and { "split", "split" } or false } end
        if not open(v) then return {} end
        local bet = m and m.bet or 0
        return { bet > 0 and v.phase == "betting" and not m.ready and { "deal", "deal" } or false, m and m.last and bet == 0 and { "again", "rebet" } or false,
                 bet > 0 and not m.ready and { "clear", "clear" } or false }
    end,
    box = function(x, y)
        local v, K, b = S.v, S.K, S.K.bets[S.seat]
        if v.phase == "insurance" and v.you.insurance then
            local i = K.insurance[S.seat]
            if (x - i[1]) ^ 2 + (y - i[2]) ^ 2 < 0.13 ^ 2 then return { key = "ins", x = i[1], y = i[2], name = "Insurance " .. fmt(v.you.insurance) .. ", 2 to 1", lies = 0, ask = "insure" } end
            return nil
        end
        if not open(v) or (x - b[1]) ^ 2 + (y - b[2]) ^ 2 > 0.115 ^ 2 then return nil end
        local m = me()
        return { key = "bet", x = b[1], y = b[2], lies = m and m.bet or 0, bet = {} }
    end,
    back = function() act("clear") end,
    numbers = function(v, m)
        local K, settle = S.K, v.phase == "settle"
        for n, sv in ipairs(v.seats) do
            local b, h0 = K.bets[n], K.hands[n]
            local mine = n == S.seat
            if sv.hands and #sv.hands > 0 then
                for h, hand in ipairs(sv.hands) do
                    local ox, oy = rot((h - 1) * K.split_step + ((#(hand.cards or {})) - 1) * K.card_step[1] / 2, 0.070 + (h + 1) % 2 * 0.032, h0.yaw)           -- (every other hand of a split one a little higher)
                    local turn = v.turn and v.turn.seat == n and v.turn.hand == h
                    local t = hand.bj and "BLACKJACK" or (hand.bust and "BUST" or ((hand.soft and hand.total <= 21 and not hand.done) and ("soft " .. hand.total) or tostring(hand.total or "")))
                    put(h0.x + ox, h0.y + oy, K.card_z + 0.004, t, hand.bust and "red" or ((turn or hand.bj) and "gold" or (mine and "" or "dim")))
                    local bx, by = rot((h - 1) * K.split_step + 0.050, 0, h0.yaw)
                    if mine and not settle then put(b[1] + bx, b[2] + by, K.chip_z + 0.01, fmt(hand.bet), "") end
                end
                if settle and mine and type(sv.net) == "number" and sv.net ~= 0 then
                    local bx, by = rot(0, -0.052, h0.yaw)
                    put(b[1] + bx, b[2] + by, K.chip_z + 0.02, (sv.net > 0 and "+" or "") .. fmt(sv.net), sv.net > 0 and "gold big" or "red")
                end
            elseif (sv.bet or 0) > 0 then
                local bx, by = rot(0.050, 0, h0.yaw)
                put(b[1] + bx, b[2] + by, K.chip_z + 0.01, fmt(sv.bet), mine and "" or "dim")
            end
            if not sv.empty and not mine then
                local bx, by = rot(0, -0.112, h0.yaw)
                put(b[1] + bx, b[2] + by, K.chip_z, sv.name, (v.turn and v.turn.seat == n) and "gold" or "dim")
            end
        end
        local d = v.dealer
        if d and d.total and #(d.cards or {}) > 0 then
            put(K.dealer.x + (#d.cards - 1) * K.dealer.step / 2, K.dealer.y - 0.068, K.card_z + 0.004, d.bj and "BLACKJACK" or (d.total > 21 and "BUST" or tostring(d.total)), d.bj and "gold" or "")
        end
        clock(v, v.you.can ~= nil or v.you.insurance ~= nil or (v.phase == "betting" and m and (m.bet or 0) > 0 and not m.ready))
    end,
    keys = { b = "@bet", r = "rebet", x = "clear", space = "deal", enter = "deal", h = "hit", s = "stand", d = "double", p = "split", i = "insure", n = "noinsure" },
}

GAME.baccarat = {
    help = "Click a box to bet, right click to take your bets back     Wheel: the chip     V: the view",
    plates = function(v, m)
        if not open(v) then return {} end
        local b = any(m and m.bets)
        return { b and v.phase == "betting" and not m.ready and { "deal", "deal" } or false, v.you.hasLast and not b and { "again", "rebet" } or false, b and not m.ready and { "clear", "clear" } or false }
    end,
    box = function(x, y)
        if not open(S.v) then return nil end
        local best, bd = nil, 0.078
        for _, k in ipairs(BAC_ORDER) do
            local p = S.K.boxes[S.seat][k]
            local d = math.sqrt((x - p[1]) ^ 2 + (y - p[2]) ^ 2)
            if (k == "ppair" or k == "bpair") and d > 0.045 then d = 9 end
            if d < bd then best, bd = k, d end
        end
        if not best then return nil end
        local p, m = S.K.boxes[S.seat][best], me()
        return { key = best, x = p[1], y = p[2], name = BAC_NAME[best], lies = m and m.bets and m.bets[best] or 0, bet = { spot = best } }
    end,
    back = function() act("clear") end,
    numbers = function(v, m)
        local K = S.K
        for _, side in ipairs({ "player", "banker" }) do
            local h, p = v[side], K.cards[side]
            if h and h.total ~= nil and #(h.cards or {}) > 0 then put(p[1] - 0.01, p[2] - 0.085, K.card_z + 0.004, tostring(h.total), v.winner == side and "gold big" or "big") end
        end
        for n, sv in ipairs(v.seats) do
            local mine = n == S.seat
            if sv.bets and mine then
                for _, k in ipairs(BAC_ORDER) do
                    local p = K.boxes[n][k]
                    if (sv.bets[k] or 0) > 0 and v.phase ~= "settle" and not named(k) then put(p[1] + 0.050, p[2], K.chip_z + 0.01, fmt(sv.bets[k]), "") end
                end
            end
            if not sv.empty then
                local p, q = K.boxes[n].player, K.boxes[n].tie
                local dx, dy = p[1] - q[1], p[2] - q[2]
                local L = math.max(0.01, math.sqrt(dx * dx + dy * dy))
                if mine and v.phase == "settle" and type(sv.net) == "number" and sv.net ~= 0 then
                    put(p[1] + dx / L * 0.115, p[2] + dy / L * 0.115, K.chip_z + 0.02, (sv.net > 0 and "+" or "") .. fmt(sv.net), sv.net > 0 and "gold big" or "red")
                elseif not mine then put(p[1] + dx / L * 0.115, p[2] + dy / L * 0.115, K.chip_z, sv.name, "dim") end
            end
        end
        clock(v, v.phase == "betting" and m and any(m.bets) and not m.ready)
    end,
    keys = { p = "@player", b = "@banker", t = "@tie", r = "rebet", x = "clear", space = "deal", enter = "deal" },
}

GAME.roulette = {
    help = "Click the layout to bet: a number, a line, a corner     Right click: the last chip back     Wheel: the chip     V: the view",
    plates = function(v, m)
        if not open(v) then return {} end
        local on = m and (m.total or 0) > 0
        return { on and v.phase == "betting" and not m.ready and { "spin", "spin" } or false, on and { "double", "double" } or (v.you.hasLast and { "again", "rebet" } or false),
                 on and { "undo", "undo" } or false, on and { "clear", "clear" } or false }
    end,
    box = function(x, y)
        local K = S.K
        if not open(S.v) then return nil end
        local k = M.rouKey(K, x, y)
        local b = k and R.rouBet(k)
        if not b then return nil end
        local px, py = CC.props.rouSpot(K, k)
        if not px then return nil end
        local off, lies = K.seat_offset[S.seat] or { 0, 0 }, 0
        for _, q in ipairs((me() or {}).bets or {}) do if q.key == k and q.back == nil then lies = q.amount end end
        return { key = k, x = px + off[1], y = py + off[2], name = ("%s, %d to 1"):format(b.label, b.pays), lies = lies, bet = { key = k } }
    end,
    back = function() act("undo") end,
    numbers = function(v, m)
        local K, W = S.K, S.K.wheel
        if v.result ~= nil then
            local c = R.rouColor(v.result)
            put(W.x - 0.30, W.y - 0.02, W.z + 0.20, tostring(v.result), c == "red" and "red huge" or (c == "green" and "green huge" or "huge"))
        elseif open(v) and #(v.history or {}) > 0 then
            local t = {}
            for i = #v.history, math.max(1, #v.history - 6), -1 do t[#t + 1] = tostring(v.history[i]) end
            put(W.x - 0.30, W.y - 0.02, W.z + 0.20, table.concat(t, "   "), "dim")
        end
        local c = S.rail.chips[1]
        if m and v.phase == "settle" and type(m.net) == "number" and m.net ~= 0 then
            put(c[1] + 0.13, c[2], c[3] + 0.01, (m.net > 0 and "+" or "") .. fmt(m.net), m.net > 0 and "gold big" or "red")
        elseif m and (m.total or 0) > 0 then put(c[1] + 0.13, c[2], c[3] + 0.01, fmt(m.total) .. " down", "") end
        clock(v, v.phase == "betting" and m and (m.total or 0) > 0 and not m.ready)
    end,
    keys = { u = "undo", x = "clear", r = "rebet", d = "double", space = "spin", enter = "spin" },
}

GAME.craps = {
    help = "Click a box to bet, right click to take it down     Wheel: the chip     ROLL throws the dice when they are yours     V: the view",
    plates = function(v)
        if not v.you.shooter then return {} end
        return { v.you.canRoll and { "roll", "roll" } or false, v.phase == "betting" and { "pass_dice", "pass_dice" } or false }
    end,
    box = function(x, y)
        if not open(S.v) then return nil end
        local k = M.crapsKey(x, y, S.v.point)
        local p = k and crapsSpot(S.K.spots[S.seat], k)
        if not p then return nil end
        return { key = k, x = p[1], y = p[2], name = crapsName(k), lies = crapsLies((me() or {}).bets, k), bet = { spot = k }, noMin = k == "odds" }
    end,
    back = function(b) if b then act("take", { spot = b.key }) end end,
    numbers = function(v, m)
        local K = S.K
        if m and m.bets then
            for _, k in ipairs({ "pass", "odds", "dontpass", "field", "any7", "anycraps", "place4", "place5", "place6", "place8", "place9", "place10", "hard4", "hard6", "hard8", "hard10" }) do
                local a = crapsLies(m.bets, k)
                if a > 0 and not named(k) then
                    local p = crapsSpot(K.spots[S.seat], k)
                    put(p[1] - 0.034, p[2], K.chip_z + 0.01, fmt(a), "")
                end
            end
        end
        if v.dice and v.phase ~= "rolling" and v.dice.d1 and CC.props.diceRest then
            local a, b = CC.props.diceRest(K, v.dice.id or 1)
            put((a[1] + b[1]) / 2 + 0.055, (a[2] + b[2]) / 2, K.felt + 0.05, tostring(v.dice.d1 + v.dice.d2), "gold big")
        end
        for n, sv in ipairs(v.seats) do
            if not sv.empty and n ~= S.seat then
                local p = K.spots[n].pass
                put(p[1] - 0.10, p[2], K.chip_z, sv.name .. (sv.shooter and ", the shooter" or ""), sv.shooter and "gold" or "dim")
            end
        end
        if m and v.phase == "result" and type(m.net) == "number" and m.net ~= 0 then
            local c = S.rail.chips[1]
            put(c[1], c[2] + 0.13, c[3] + 0.01, (m.net > 0 and "+" or "") .. fmt(m.net), m.net > 0 and "gold big" or "red")
        end
        clock(v, v.you.shooter and v.phase == "betting")
    end,
    keys = { g = "pass_dice", space = "roll", enter = "roll" },
}

local function raiseStep(v) return math.max(1, (v.blinds and v.blinds[2] or S.def.limits[2] or 2) // 1) end
GAME.poker = {
    help = "Press a plate to play     Wheel: how much you raise     V: the view",
    plates = function(v)
        local t = v.you.turn
        if t then
            return { { "fold", "fold" }, t.canCheck and { "check", "check" } or { "call", "call" }, t.canRaise and { t.current > 0 and "raise" or "bet", "@raise" } or false, { "allin", "allin" } }
        end
        local between = v.phase == "between" or v.phase == "idle" or v.phase == "showdown" or not v.you.inHand
        return { v.you.out and { "back", "sitout", { on = false } } or (not v.you.wantOut and { "sitout", "sitout", { on = true } } or false),
                 v.you.canTopUp and between and { "topup", "@topup" } or false }
    end,
    numbers = function(v, m)
        local K = S.K
        local inBets = 0
        for n, sv in ipairs(v.seats) do
            local q = K.seats[n]
            if q and not sv.empty then
                local mine = n == S.seat
                inBets = inBets + (sv.bet or 0)
                put(q.stack[1], q.stack[2], K.chip_z + 0.035, fmt(sv.stack), mine and "gold" or "dim")
                if (sv.bet or 0) > 0 then put(q.bet[1], q.bet[2], K.chip_z + 0.045, fmt(sv.bet), "") end
                if not mine then
                    local dx, dy = q.cards[1] * 0.16, q.cards[2] * 0.16
                    local state = sv.folded and ", folded" or (sv.allin and ", all in" or (sv.out and ", sitting out" or ""))
                    put(q.cards[1] + dx, q.cards[2] + dy, K.chip_z + 0.01, sv.name .. state, v.toAct == n and "gold" or "dim")
                end
                if sv.won then
                    local out = mine and 1 or 1.16
                    put(q.cards[1] * out, q.cards[2] * out, K.chip_z + (mine and 0.08 or 0.115), "+" .. fmt(sv.won), "gold big", nil, true)
                elseif sv.hand and not mine then put(q.cards[1] * 1.16, q.cards[2] * 1.16, K.chip_z + 0.085, sv.hand, "") end       -- (over the name)
            end
        end
        local pot = (v.pot or 0) - (v.phase == "showdown" and 0 or inBets)
        if v.phase == "showdown" then pot = 0 end
        if pot > 0 then put(K.pot[1], K.pot[2], K.chip_z + 0.045, "Pot " .. fmt(pot), "gold") end
        -- what I hold, as the board stands
        local my = m and m.cards
        local mine = v.seats[S.seat]
        if my and #my == 2 and my[1] ~= "??" and not m.folded and not (mine and mine.won) then       -- (what I have won stands there then; the dealer says with what)
            local seven = { my[1], my[2] }
            for _, c in ipairs(v.board or {}) do seven[#seven + 1] = c end
            local text = nil
            if #seven >= 5 then
                local ok, best = pcall(R.best, seven)
                if ok and best then text = R.describe(best) end
            elseif R.rank(my[1]) == R.rank(my[2]) then text = "A pair" end
            local q = K.seats[S.seat]
            local dx, dy = rot(0, 0.075, q.card_yaw)
            if text then put(q.cards[1] + dx, q.cards[2] + dy, K.card_z + 0.01, text, "") end
        end
        local t = v.you.turn
        if t then
            local P = S.rail.plates
            local function over(i, text, class)
                local dx, dy = rot(0, 0.053, P[i][4])
                put(P[i][1] + dx, P[i][2] + dy, P[i][3] + 0.01, text, class)
            end
            if not t.canCheck then over(2, fmt(t.toCall), "") end
            if t.canRaise then over(3, fmt(S.raise or t.minTo), "gold") end
            over(4, fmt(t.maxTo), "")
        end
        clock(v, t ~= nil)
    end,
    keys = { f = "fold", c = "@call", r = "@raise", a = "allin", o = "sitout", i = "@back", t = "@topup" },
}

GAME.pool = {
    help = "Point to aim. Hold the button, draw the cue back, let go: the stroke     Wheel: the tip up (follow) or down (draw)     A / D: a hair's breadth     V: the view",
    plates = function(v)
        local p = v.pool or {}
        if p.practice then return { v.phase == "aim" and { "rerack", "rerack" } or false } end
        return { v.phase == "aim" and p.turn == S.seat and { "concede", "@concede" } or false }
    end,
    numbers = function(v)
        local p = v.pool or {}
        for n = 1, 2 do
            local sv = v.seats[n]
            if sv and not sv.empty then
                local g = p.groups and p.groups[n]
                local t = sv.name
                if g then t = t .. (g == "solids" and ", solids" or ", stripes") .. (p.left and p.left[g] and (", " .. p.left[g] .. " left") or "") end
                if p.wins and (p.wins[1] > 0 or p.wins[2] > 0) then t = t .. ("   %d"):format(p.wins[n]) end
                put(n == 1 and -0.95 or 0.95, (n == 1 and -1 or 1) * 0.80, S.K.felt + 0.05, t, (p.turn == n and v.phase == "aim") and "gold" or "dim")
            end
        end
        local q = S.pool
        if q and q.pull and q.cb then put(q.cb.x, q.cb.y, S.K.felt + 0.10, ("%d%%"):format(math.floor(q.power * 100 + 0.5)), "gold", nil, true) end
    end,
    keys = {},
}

GAME.slots = {
    help = "Press SPIN     + and -: the stake     V: what every symbol pays",
    plates = function(v) return CC.reels and CC.reels.plates(v) or {} end,
    numbers = function(v) if CC.reels then CC.reels.numbers(v, put) end end,
    keys = {},
}
M.GAME = GAME

-- ------------------------------------------------------------------ the plates and the chips before the seat
local function layPlates(now)
    local P, v = CC.props, S.v
    local want = {}
    if v then
        local ok, got = pcall(GAME[S.game].plates, v, me())
        if ok then want = got else logOnce("plates:" .. S.game .. tostring(got), "plates of %s: %s", S.game, tostring(got)) end
    end
    local last = #S.rail.plates
    S.plates = {}
    for i = 1, last do
        local w = (i == last) and { "leave", "@leave" } or want[i]
        local p = S.rail.plates[i]
        if w then
            S.plates[i] = w
            local up = (S.hover and S.hover.plate == i) and PLATE_UP or 0
            if S.press and S.press.plate == i then
                if now - S.press.at < 150 then up = -0.0035 else S.press = nil end
            end
            -- along the plate's own upright (a tilted one rises out of its slope)
            local a, b = math.rad(p[4]), math.rad(p[5] or 0)
            P.own("me:p" .. i, "plate_" .. w[1], S.def, p[1] + math.sin(a) * math.sin(b) * up, p[2] - math.cos(a) * math.sin(b) * up, p[3] + math.cos(b) * up, p[4], p[5])
        else
            P.disown("me:p" .. i)
        end
    end
end

local function layChips()
    local P = CC.props
    local top = S.def.limits and S.def.limits[2] or 0
    for i, c in ipairs(S.rail.chips) do
        local value = CHIPS[i]
        local n = value <= top and math.min(5, CC.wallet.chips // value) or 0
        if n > 0 then P.own("me:c" .. i, ("chip_%d_%d"):format(value, n), S.def, c[1], c[2], c[3], (i * 53) % 360)
        else P.disown("me:c" .. i) end
        if value == S.chip then
            if n > 0 then P.own("me:sel", "hand_ring", S.def, c[1], c[2], c[3] + 0.0008, 0) else P.disown("me:sel") end
        end
    end
end

local function choose(value, quiet)
    if not S or #S.rail.chips == 0 then return end
    local top = S.def.limits[2]
    if value > top or not (value <= math.max(CC.wallet.chips, 1)) then return end
    if S.chip ~= value then
        S.chip = value
        S.dirty = true
        if not quiet then sfx("tick") end
    end
end

--- The chip a sitting starts with: the smallest that is at least the table's minimum.
local function firstChip(def)
    for _, v in ipairs(CHIPS) do if v >= (def.limits and def.limits[1] or 1) then return v end end
    return CHIPS[#CHIPS]
end

local function step(by)
    local i = 1
    for k, v in ipairs(CHIPS) do if v == S.chip then i = k end end
    for k = i + by, by > 0 and #CHIPS or 1, by do
        if CHIPS[k] <= S.def.limits[2] and CHIPS[k] <= CC.wallet.chips then return choose(CHIPS[k]) end
    end
end

-- ------------------------------------------------------------------ pool: the cue
local POOL_R = 0.0285
local AIM = { { 0.80, "aim_80" }, { 0.40, "aim_40" }, { 0.20, "aim_20" }, { 0.10, "aim_10" }, { 0.05, "aim_05" } }

local function balls(v) return v and v.pool and v.pool.balls or {} end
local function myShot(v) return v and v.phase == "aim" and v.pool and v.pool.turn == S.seat end
local function cueBall(v)
    if CC.poolHeld and CC.poolHeld.table == S.def.id then return CC.poolHeld end
    for _, b in ipairs(balls(v)) do if b.n == 0 and b.on then return b end end
end

--- Where the cue ball going `angle` meets something first: how far, the ball there (nil: a cushion).
function M.firstHit(list, cb, angle)
    local dx, dy = math.cos(angle), math.sin(angle)
    local best, far = nil, 99
    for _, b in ipairs(list) do
        if b.on and b.n ~= 0 then
            local ox, oy = b.x - cb.x, b.y - cb.y
            local along = ox * dx + oy * dy
            if along > 0 then
                local off2 = ox * ox + oy * oy - along * along
                if off2 <= 4 * POOL_R * POOL_R then
                    local t = along - math.sqrt(4 * POOL_R * POOL_R - off2)
                    if t < far then best, far = b, t end
                end
            end
        end
    end
    local X, Y, c = Pool.XL - POOL_R, Pool.YL - POOL_R, 99
    if dx > 1e-6 then c = math.min(c, (X - cb.x) / dx) elseif dx < -1e-6 then c = math.min(c, (-X - cb.x) / dx) end
    if dy > 1e-6 then c = math.min(c, (Y - cb.y) / dy) elseif dy < -1e-6 then c = math.min(c, (-Y - cb.y) / dy) end
    if best and far < c then return math.max(0, far), best end
    return math.max(0, c), nil
end

--- A lit line on the cloth from x, y the way of `angle`, `long` metres: pieces end to end.
local function line(key, x, y, angle, long)
    local P, left, at_, n = CC.props, long, 0, 0
    for _, p in ipairs(AIM) do
        local most = p[1] == 0.80 and 3 or 1
        for _ = 1, most do
            n = n + 1
            local k = key .. n
            if left >= p[1] - 1e-6 then
                P.own(k, p[2], S.def, x + math.cos(angle) * at_, y + math.sin(angle) * at_, S.K.felt + 0.0016, math.deg(angle))
                left, at_ = left - p[1], at_ + p[1]
            else P.disown(k) end
        end
    end
end

local function noLine() CC.props.disownAll("me:aim") end

local function poolDraw()
    local v, q = S.v, S.pool
    if not myShot(v) or q.holding then
        if q.drawn then q.drawn = nil noLine() end
        return
    end
    local cb = cueBall(v)
    q.cb = cb
    if not cb then return end
    CC.poolAim = { table = S.def.id, angle = q.angle, power = q.power, spin = q.spin }
    if CC.props.poolAim then CC.props.poolAim(S.def.id) end
    local long, b = M.firstHit(balls(v), cb, q.angle)
    local key = ("%.4f:%.4f:%.4f"):format(q.angle, cb.x, cb.y)
    if q.drawn == key then return end
    q.drawn = key
    local dx, dy = math.cos(q.angle), math.sin(q.angle)
    line("me:aim:a", cb.x + dx * POOL_R, cb.y + dy * POOL_R, q.angle, math.max(0, long - POOL_R))
    CC.props.own("me:aim:ring", "aim_ring", S.def, cb.x + dx * long, cb.y + dy * long, S.K.felt + 0.0016, 0)
    if b then
        local ox, oy = b.x - (cb.x + dx * long), b.y - (cb.y + dy * long)
        local a = math.atan(oy, ox)
        CC.props.own("me:aim:b", "aim_40", S.def, b.x + math.cos(a) * POOL_R, b.y + math.sin(a) * POOL_R, S.K.felt + 0.0016, math.deg(a))
    else CC.props.disown("me:aim:b") end
end

--- The others see the cue move too: at most four times a second, and always the last of it.
local function poolTell(now)
    local q = S.pool
    if not q.told or not myShot(S.v) or now - (q.toldAt or 0) < 250 or now - (q.shotAt or -1e9) < 1200 then return end
    q.told, q.toldAt = nil, now
    act("aim", { angle = q.angle, power = q.power, spin = q.spin })
end

local function poolHold(x, y)
    -- the cue ball in the hand: inside the cushions, in the kitchen for the break
    local q, v = S.pool, S.v
    local X, Y = Pool.XL - POOL_R - 0.003, Pool.YL - POOL_R - 0.003
    x = math.max(-X, math.min(v.pool.kitchen and Pool.HEAD_X or X, x))
    y = math.max(-Y, math.min(Y, y))
    local list = {}
    for _, b in ipairs(balls(v)) do list[b.n] = b end
    q.ok = Pool.placeOk(list, x, y, v.pool.kitchen) == true
    CC.poolHeld = { table = S.def.id, x = x, y = y, up = q.ok and 0.03 or 0.075 }
    CC.props.wake(S.def.id)
end

local function poolShoot()
    local v, q = S.v, S.pool
    if not myShot(v) then return end
    if q.holding then return M.say("Put the cue ball down first.", "no", 2500) end
    local a = { angle = q.angle, power = q.power, spin = q.spin }
    if v.pool.ballInHand and CC.poolHeld then a.x, a.y = CC.poolHeld.x, CC.poolHeld.y end
    q.told, q.shotAt = nil, CC.now()                     -- (the server judges it now: no more of my aim)
    log("pool: %s shoots: angle %.1f, power %.2f, spin %.1f", S.def.id, math.deg(q.angle), q.power, q.spin)
    act("shoot", a)
    sfx("press")
end

local function poolState(v, old)
    local q, p = S.pool, v.pool or {}
    if v.phase ~= "aim" then CC.poolHeld = nil end
    -- my turn begins: it was not my shot before, or the cue ball has come into my hand (a view that only repeats my own aim
    -- must not take the cue out of my hand)
    if myShot(v) and (not myShot(old) or (p.ballInHand and not old.pool.ballInHand)) then
        q.pull, q.holding = nil, nil
        q.words = nil
        if p.ballInHand then
            local b = nil
            for _, x in ipairs(balls(v)) do if x.n == 0 and x.on then b = x end end
            q.holding = true
            if CC.poolAim then CC.poolAim.hide = true end
            CC.poolAim = { table = S.def.id, angle = q.angle, power = q.power, spin = q.spin, hide = true }
            poolHold(b and b.x or (p.kitchen and Pool.HEAD_X - 0.25 or 0), b and b.y or 0)
            q.words = p.kitchen and "Yours: put the cue ball down behind the line and break." or "Ball in hand: put the cue ball down."
        elseif old then sfx("tick") end
    end
    if not myShot(v) then q.holding, q.pull, q.words = nil, nil, nil end
end

-- ------------------------------------------------------------------ what the pointer is on
local function look()
    local o, d = ray()
    if not o then return nil end
    for i, p in pairs(S.plates or {}) do if onPlate(o, d, S.rail.plates[i]) then return { plate = i } end end
    if S.game == "slots" then return nil end
    for i, c in ipairs(S.rail.chips) do
        local x, y = at(o, d, c[3] + 0.010)
        if x and (x - c[1]) ^ 2 + (y - c[2]) ^ 2 < 0.0235 ^ 2 and CC.props.owns("me:c" .. i) then return { chip = i } end
    end
    local x, y = at(o, d, S.game == "pool" and S.K.felt + POOL_R or S.K.felt)
    if not x then return nil end
    local G = GAME[S.game]
    local b = G.box and S.v and G.box(x, y) or nil
    return { x = x, y = y, box = b }
end

local function hoverKey(h) return h and ((h.plate and "p" .. h.plate) or (h.chip and "c" .. h.chip) or (h.box and "b" .. h.box.key) or "f") or "" end

--- The next chip: over the box pointed at, or under the pointer while it is on the felt.
local function handChip()
    local P, h = CC.props, S.hover
    local bets = #S.rail.chips > 0 and S.v and open(S.v)
    if not bets or not h or h.plate or h.chip or S.chip > CC.wallet.chips then
        P.disown("me:hand")
        P.disown("me:ring")
        return
    end
    local K = S.K
    local model = ("chip_%d_1"):format(S.chip)
    if h.box and h.box.bet then
        local z = K.chip_z + (CC.props.stackHeight and CC.props.stackHeight(h.box.lies) or 0) + HANG
        P.own("me:hand", model, S.def, h.box.x, h.box.y, z, 0)
        P.own("me:ring", "hand_ring", S.def, h.box.x, h.box.y, K.chip_z + 0.0010, 0)
    else
        P.disown("me:ring")
        -- (only over the table itself)
        local r = S.reach
        if h.x > r[1] and h.x < r[2] and h.y > r[3] and h.y < r[4] then P.own("me:hand", model, S.def, h.x, h.y, K.chip_z + HANG + 0.012, 0)
        else P.disown("me:hand") end
    end
end

-- ------------------------------------------------------------------ doing
local armed = { what = nil, at = -1e9 }
--- A move that gives something up wants a second press within three seconds.
local function sure(what, words)
    local now = CC.now()
    if armed.what == what and now - armed.at < 3000 then armed.what = nil return true end
    armed.what, armed.at = what, now
    M.say(words, "no", 3000)
    return false
end

local function leave(why)
    local v, m = S.v, me()
    if v and m then
        if S.game == "poker" and m.inHand and not m.folded and v.phase ~= "between" and v.phase ~= "idle" and v.phase ~= "showdown"
            and not sure("leave", "Once more to stand up: your hand is folded.") then return end
        if S.game == "craps" and v.point and m.bets and (m.bets.pass or 0) > 0 and not sure("leave", "Once more to stand up: your pass line bet stays with the house.") then return end
    end
    log("leave: standing up from %s seat %d (%s)", S.def.id, S.seat, why)
    TriggerServerEvent("cp_games:leave", { why = "left the table" })
end

local SPECIAL = {
    ["@leave"] = function() leave("the plate") end,
    ["@raise"] = function() local t = S.v and S.v.you.turn if t and t.canRaise then act("raise", { to = S.raise or t.minTo }) end end,
    ["@call"] = function() local t = S.v and S.v.you.turn if t then act(t.canCheck and "check" or "call") end end,
    ["@back"] = function() act("sitout", { on = false }) end,
    ["@topup"] = function() act("topup", { amount = (S.v.you.buyMax or 0) - (S.v.you.stack or 0) }) end,
    ["@concede"] = function() if sure("concede", "Once more to give this game up.") then act("concede") end end,
    ["@bet"] = function() local m = me() act("bet", { amount = stakeOf(m and m.bet or 0) }) end,
}
for _, k in ipairs({ "player", "banker", "tie" }) do
    SPECIAL["@" .. k] = function() act("bet", { spot = k, amount = stakeOf(((me() or {}).bets or {})[k]) }) end
end

local function doPlate(i)
    local w = S.plates and S.plates[i]
    if not w then return false end
    S.press = { plate = i, at = CC.now() }
    sfx("press")
    log("plate %s at %s seat %d", w[1], S.def.id, S.seat)
    if S.game == "slots" and w[2] ~= "@leave" then CC.reels.press(w[2])
    elseif SPECIAL[w[2]] then SPECIAL[w[2]]()
    else
        local a = {}
        for k, x in pairs(w[3] or {}) do a[k] = x end
        act(w[2], a)
    end
    return true
end

function M.down(button)
    if not S then return end
    S.hover = look()
    local h = S.hover
    if button == 0 then
        if h and h.plate then return doPlate(h.plate) end
        if h and h.chip then return choose(CHIPS[h.chip]) end
        if S.game == "pool" then
            local q = S.pool
            if not myShot(S.v) then return end
            if q.holding then
                if not q.ok then return M.say("The cue ball cannot lie there.", "no", 2000) end
                q.holding, q.drawn = nil, nil
                CC.poolHeld.up = 0
                act("place", { x = CC.poolHeld.x, y = CC.poolHeld.y })
                sfx("press")
                CC.poolAim.hide = nil
                CC.props.wake(S.def.id)
                return
            end
            if h and h.x then q.pull = { x = h.x, y = h.y, power = q.power } q.power = 0.02 q.drawn = nil end
            return
        end
        if h and h.box then
            if h.box.ask then act(h.box.ask) sfx("press") return end
            if S.chip > CC.wallet.chips then return M.say("You have no such chip left.", "no", 2500) end
            local a = {}
            for k, x in pairs(h.box.bet) do a[k] = x end
            a.amount = stakeOf(h.box.lies, h.box.noMin)
            act("bet", a)
            sfx("press")
        elseif S.v and not open(S.v) and GAME[S.game].box and h and h.x and S.game ~= "poker" and S.v.phase ~= "players" and S.v.phase ~= "insurance" then
            M.say("No more bets.", "no", 1500)
        end
    elseif button == 1 then
        local G = GAME[S.game]
        if G.back and S.v and open(S.v) then G.back(h and h.box) sfx("tick") end
        if S.game == "pool" and S.pool.pull then S.pool.power, S.pool.pull = S.pool.pull.power, nil S.pool.drawn = nil end
    elseif button == 2 then
        if CC.cam then CC.cam.choose("next") end
    end
end

function M.up(button)
    if not S or button ~= 0 or S.game ~= "pool" then return end
    local q = S.pool
    if not q.pull then return end
    q.pull = nil
    if q.power > 0.045 then poolShoot() else q.power = 0.45 q.drawn = nil end
end

function M.wheel(up)
    if not S then return end
    if S.game == "slots" then return CC.reels.stake(up) end
    if S.game == "pool" then
        S.pool.spin = math.max(-1, math.min(1, math.floor((S.pool.spin + up * 0.2) * 10 + 0.5) / 10))
        S.pool.told, S.pool.drawn = true, nil
        M.say(S.pool.spin > 0.05 and ("Follow, %d%%"):format(math.floor(S.pool.spin * 100 + 0.5)) or (S.pool.spin < -0.05 and ("Draw, %d%%"):format(math.floor(-S.pool.spin * 100 + 0.5)) or "The middle of the ball"), nil, 1500)
        return
    end
    if S.game == "poker" then
        local t = S.v and S.v.you.turn
        if t and t.canRaise then
            S.raise = math.max(t.minTo, math.min(t.maxTo, (S.raise or t.minTo) + up * raiseStep(S.v)))
            S.dirty = true
            sfx("tick")
        end
        return
    end
    step(up)
end

function M.key(k)
    if not S then return end
    if k == "backspace" or k == "escape" then return leave("a key") end
    if k == "v" then if CC.cam then CC.cam.choose("next") end return end
    if S.game == "slots" then return CC.reels.key(k) end
    if S.game == "pool" then
        local q = S.pool
        if k == "space" or k == "enter" then return poolShoot() end
        if k == "a" or k == "left" or k == "d" or k == "right" then
            q.angle = q.angle + ((k == "a" or k == "left") and 1 or -1) * math.rad(0.15)
            q.fixed, q.told, q.drawn = true, true, nil
        elseif k == "w" or k == "up" or k == "s" or k == "down" then
            q.power = math.max(0.05, math.min(1, q.power + ((k == "w" or k == "up") and 0.05 or -0.05)))
            q.told, q.drawn = true, nil
            M.say(("The stroke: %d%%"):format(math.floor(q.power * 100 + 0.5)), nil, 1500)
        elseif k == "x" then M.wheel(1)
        elseif k == "z" then M.wheel(-1) end
        return
    end
    local n = tonumber(k)
    if n and CHIPS[n] and #S.rail.chips > 0 then return choose(CHIPS[n]) end
    if k == "up" then return M.wheel(1) elseif k == "down" then return M.wheel(-1) end
    local a = GAME[S.game].keys[k]
    if not a then return end
    -- a key plays what its plate would: only when that plate lies there (bets by key need none)
    for i, w in pairs(S.plates or {}) do if w[2] == a then return doPlate(i) end end
    if SPECIAL[a] and (a == "@bet" or a == "@player" or a == "@banker" or a == "@tie" or a == "@call" or a == "@back") then
        if a:sub(1, 1) == "@" and (a == "@call" or a == "@back" or (S.v and open(S.v))) then SPECIAL[a]() sfx("press") end
    end
end

-- ------------------------------------------------------------------ the play comes in
local function result(v, old)
    -- what a round brought this player, in the dealer's words
    local m = me()
    if not m then return nil end
    local done = (S.game == "blackjack" or S.game == "baccarat" or S.game == "roulette") and v.phase == "settle" or (S.game == "craps" and v.phase == "result")
    if not done or type(m.net) ~= "number" then return nil end
    if S.game == "craps" and #(m.ev or {}) == 0 then return nil end
    if m.net > 0 then return ("You win %s."):format(fmt(m.net)), "win" end
    if m.net < 0 then return nil, "no" end
    return S.game ~= "craps" and "Your stake comes back." or nil, nil
end

function M.state(v, old)
    if not S or v.id ~= S.def.id then return end
    S.v = v
    S.dirty = true
    S.ends = type(v.endsIn) == "number" and CC.now() + v.endsIn or nil
    v.you = v.you or {}
    if S.game == "pool" then poolState(v, old) end
    if S.game == "slots" and CC.reels then CC.reels.state(v, old) end
    if S.game == "poker" then
        local t = v.you.turn
        if not t then S.raise = nil
        elseif not S.raise or S.raise < t.minTo or S.raise > t.maxTo then S.raise = t.minTo end
        if t and not (old and old.you and old.you.turn) then sfx("tick") end
        if v.phase == "showdown" and not (old and old.phase == "showdown") and me() and me().won then sfx("win") end
    end
    if (S.game == "blackjack" and v.you.can and not (old and old.you and old.you.can)) then sfx("tick") end
    -- the dealer speaks: his own words, and what it brought this player
    local words, class = S.pool and S.pool.words or v.msg, nil
    local res, cls = result(v, old)
    if res then words = (words and words ~= "") and (words .. " " .. res) or res end
    if cls then class = cls end
    if v.phase == "betting" and (words == nil or words == "") and S.game ~= "craps" then words = "Place your bets." end
    if words and words ~= "" and (words ~= S.words or v.phase ~= S.phase) then
        M.say(words, class, (v.phase == "settle" or v.phase == "result" or v.phase == "showdown") and 6500 or (v.phase == "betting" and 5000 or 8000))
        if cls == "win" and v.phase ~= S.phase then sfx("win") end
    end
    S.words, S.phase = words, v.phase
end

function M.wallet(chips)
    if S then S.dirty = true end
end

--- The server would not have it.
function M.refused(m)
    if m.act == "aim" then return end
    local text = type(m.text) == "string" and m.text or "Not now."
    M.say(text, "no", 3200)
end

-- ------------------------------------------------------------------ every frame of a sitting
local function wanting(h)
    -- the name of the box under the pointer, over the chip that hangs there
    if h and h.box and h.box.name then
        put(h.box.x, h.box.y, S.K.felt + 0.085, h.box.name .. (h.box.lies > 0 and ("   " .. fmt(h.box.lies)) or ""), "gold", nil, true)
    elseif h and h.box and S.v and open(S.v) then put(h.box.x, h.box.y, S.K.felt + 0.085, fmt(stakeOf(h.box.lies, h.box.noMin)), "gold", nil, true) end
end

local function frame(now)
    local moving = CC.cam and CC.cam.moving and CC.cam.moving()
    if S.moved or S.dirty or moving then
        local was = hoverKey(S.hover)
        S.hover = look()
        if hoverKey(S.hover) ~= was then
            S.dirty = true
            if S.hover and S.hover.plate then sfx("tick") end
        end
        if S.game == "pool" then
            local q, h = S.pool, S.hover
            if myShot(S.v) and h and h.x and S.pointed then
                if q.holding then poolHold(h.x, h.y)
                elseif q.pull then
                    -- drawn back along the cue: half a metre of it is the whole stroke
                    local back = -((h.x - q.pull.x) * math.cos(q.angle) + (h.y - q.pull.y) * math.sin(q.angle))
                    q.power = math.max(0.02, math.min(1, back / 0.45))
                    q.told, S.dirty = true, true
                elseif S.moved and not q.fixed then
                    local cb = cueBall(S.v)
                    if cb and (h.x - cb.x) ^ 2 + (h.y - cb.y) ^ 2 > 0.03 ^ 2 then
                        q.angle = math.atan(h.y - cb.y, h.x - cb.x)
                        q.told = true
                    end
                elseif S.moved and q.fixed then
                    -- (a hair's breadth set with the keys holds until the mouse really goes somewhere)
                    q.fixedAt = q.fixedAt or { h.x, h.y }
                    if (h.x - q.fixedAt[1]) ^ 2 + (h.y - q.fixedAt[2]) ^ 2 > 0.05 ^ 2 then q.fixed, q.fixedAt = nil, nil end
                end
            end
        end
        S.moved = false
        handChip()
        S.repaint = true
    end
    if S.game == "pool" then poolDraw() poolTell(now) end
    if S.game == "slots" and CC.reels then CC.reels.frame(now) end
    if S.dirty or S.press then
        S.dirty = false
        layPlates(now)
        if #S.rail.chips > 0 then layChips() end
        S.repaint = true
    end
    if S.ends and now - (S.clockAt or 0) > 250 then S.clockAt = now S.repaint = true end
    if (S.repaint or moving) and (moving or now - (S.paintAt or 0) > 45) then
        S.repaint, S.paintAt = false, now
        labels = {}
        if S.v then
            local ok, err = pcall(GAME[S.game].numbers, S.v, me())
            if not ok then logOnce("numbers:" .. S.game .. tostring(err), "numbers of %s: %s", S.game, tostring(err)) end
            if #S.rail.chips > 0 then
                local a, b = S.rail.chips[7], S.rail.chips[6]
                local dx, dy = a[1] - b[1], a[2] - b[2]
                put(a[1] + dx * 1.75, a[2] + dy * 1.75, a[3] + 0.01, fmt(CC.wallet.chips), "gold")
            end
            wanting(S.hover)
        end
        paint()
    end
end

-- ------------------------------------------------------------------ sitting down and standing up
local function focus(on, why)
    if not ui then return end
    local ok, done, reason
    if on then ok, done, reason = pcall(function() return ui:focus({ keyboard = true, cursor = true }) end)
    else ok, done, reason = pcall(function() return ui:blur() end) end
    call("hit", function() ui:style("#hit", "display", on and "block" or "none") end)
    logOnce("focus:" .. tostring(on) .. tostring(why) .. tostring(reason), "the table %s the mouse and the keys (%s)%s", on and "takes" or "gives back", why,
        (ok and done ~= false) and "" or (" -- refused: " .. tostring(ok and reason or done)))
    return ok and done ~= false
end

function M.sit(def, seat)
    M.rise("another seat")
    local rail = RL and RL.kinds[def.spots] and (RL.kinds[def.spots][seat] or RL.kinds[def.spots][1])
    if not rail then
        log("NO rails for %s seat %d (%s): nothing to press there", def.id, seat, tostring(def.spots))
        rail = { plates = {}, chips = {} }
    end
    local K = CC.kind(def)
    S = { def = def, K = K, rail = rail, seat = seat, game = def.game, px = 0.5, py = 0.62, moved = true, dirty = true, plates = {}, chip = firstChip(def), since = CC.now() }
    -- how far the felt goes: the hand's chip stays over it
    local r = ({ bj_a = { -0.90, 0.90, 0.02, 1.75 }, bj_b = { -1.33, 1.33, 0.02, 1.08 }, baccarat = { -1.33, 1.33, 0.02, 1.08 }, roulette = { -1.33, 0.45, -0.34, 0.60 }, craps = { -0.77, 0.77, -1.58, 1.58 } })[def.spots]
    S.reach = r or { -2, 2, -2, 2 }
    if def.game == "pool" then S.pool = { angle = def.seats and seat == 2 and math.pi or 0, power = 0.45, spin = 0 } CC.poolAim, CC.poolHeld = nil, nil end
    if def.game == "slots" and CC.reels then CC.reels.sit(S) end
    if S.chip > CC.wallet.chips then for i = #CHIPS, 1, -1 do if CHIPS[i] <= CC.wallet.chips then S.chip = CHIPS[i] break end end end
    M.hint(nil)
    focus(true, "seated")
    M.keys(GAME[def.game].help)
    log("the hand is on %s: %d plates, %d chips, the chip %d; document %s", def.id, #rail.plates, #rail.chips, S.chip, ui and "up" or ("MISSING (" .. tostring(uiWhy) .. ")"))
end

function M.rise(why)
    if not S then return end
    local was = S
    S = nil
    if CC.reels then CC.reels.rise() end
    local n = CC.props and CC.props.disownAll("me:") or 0
    CC.poolAim, CC.poolHeld = nil, nil
    if was.game == "pool" and CC.props then CC.props.wake(was.def.id) end
    labels = {}
    paint()
    M.keys(nil)
    M.say("")
    focus(false, "stood up")
    log("the hand leaves %s (%s): %d things taken away", was.def.id, tostring(why), n)
end

-- ------------------------------------------------------------------ the document, the mouse, the keys
local function make()
    local mk = type(Open77.ui) == "table" and Open77.ui.create
    if type(mk) ~= "function" then
        uiWhy = "no NativeUI (Open77.ui) in this game"
        log("NO NativeUI in this game: the tables show no words and take no mouse")
        return
    end
    local ok, d, why = pcall(mk, { document = "ui/table.rml", layer = "menu", zIndex = 30, visible = true, cursor = "point",
        cursors = { point = { path = "M8 1 L15 8 L8 15 L1 8 Z", viewBox = "0 0 16 16", width = 15, fill = "#ffe2a6", stroke = "#1a130a", strokeWidth = 1.5, hotspot = { 7.5, 7.5 } } } })
    if not ok or not d then
        uiWhy = tostring(ok and why or d)
        log("the table's words could not be made: %s", uiWhy)
        return
    end
    ui = d
    local function on(what, fn)
        call("on " .. what, function()
            ui:on(what, function(e)
                local okE, err = pcall(fn, type(e) == "table" and e or {})
                if not okE then logOnce("ev:" .. what .. tostring(err), "%s: %s", what, tostring(err)) end
            end)
        end)
    end
    call("errors", function()
        ui:onEvent("error", function(name, detail) logOnce("doc:" .. tostring(name) .. tostring(type(detail) == "table" and detail.message or detail),
            "document: %s: %s", tostring(name), tostring(type(detail) == "table" and detail.message or detail)) end)
    end)
    on("mousemove", function(e)
        local x, y = tonumber(e.mouse_x), tonumber(e.mouse_y)
        if not S or not x or not y then return end
        local w, h = screen()
        S.px, S.py, S.moved, S.pointed = x / w, y / h, true, true
    end)
    on("mousedown", function(e)
        local x, y = tonumber(e.mouse_x), tonumber(e.mouse_y)
        if S and x and y then local w, h = screen() S.px, S.py = x / w, y / h end
        M.down(tonumber(e.button) or 0)
        if S then S.dirty = true end
    end)
    on("mouseup", function(e) M.up(tonumber(e.button) or 0) if S then S.dirty = true end end)
    on("mousescroll", function(e)
        local d_ = tonumber(e.wheel_delta_y or e.wheel_delta) or 0
        if d_ ~= 0 then M.wheel(d_ < 0 and 1 or -1) if S then S.dirty = true end end
    end)
    on("keydown", function(e) M.key(tostring(e.key or "")) if S then S.dirty = true end end)
    log("the table's words are up (ui/table.rml, NativeUI)")
end

CreateThread(function()
    Wait(1200)
    make()
    local tried = 0
    while true do
        local now = CC.now()
        if said.on and now > said.till then M.say("") end
        if keysTill > 0 and now > keysTill then M.keys(nil) end
        if S then
            local ok, err = pcall(frame, now)
            if not ok then logOnce("frame:" .. tostring(err), "frame: %s", tostring(err)) end
            -- something else took the mouse (the pause menu, the chat): back again when it lets go
            if ui and now - tried > 700 then
                tried = now
                local okF, has = pcall(function() return ui:hasFocus() end)
                if okF and has == false then focus(true, "given back") end
            end
            Wait(0)
            if CC.frameMs then Wait(CC.frameMs) end          -- (the tests' clock)
        else
            Wait(150)
        end
    end
end)
