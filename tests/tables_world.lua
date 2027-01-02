-- tables_world.lua (r45): one player's game for tables_e2e.py -- the real client scripts, stand-ins for Open77's client APIs, and a person: who
-- walks up to a seat, presses E, and plays with nothing but the mouse (tests/hand_stub.lua's hand: a place in the world is pointed at through
-- the game's own camera, so a place that is not in the picture cannot be clicked).
W = { out = {}, fails = {}, notes = {}, done = {}, refused = {} }
local cams, props, keys = {}, {}, {}
local nextCam, nextProp = 0, 0
W.props = props
ME = { x = 0, y = 0, z = 0 }

function W.ser(v)
    local t = type(v)
    if t == "table" then
        local o = {}
        for k, x in pairs(v) do
            if type(x) ~= "function" then o[#o + 1] = (type(k) == "number" and ("[%s]"):format(("%.17g"):format(k)) or ("[%q]"):format(tostring(k))) .. "=" .. W.ser(x) end
        end
        return "{" .. table.concat(o, ",") .. "}"
    elseif t == "number" then return ("%.17g"):format(v)
    elseif t == "string" then return (("%q"):format(v):gsub("\n", "n")) end
    return tostring(v)
end
function W.take(name, text) H.deliver(name, 0, load("return " .. text)()) end

function vector3(x, y, z) return { x = x, y = y, z = z } end
CasinoClient = { frameMs = 16 }
Open77 = {
    character = { position = function() return ME.x, ME.y, ME.z end },
    webui = { create = function() error("r45: no page is made any more") end },
    camera = {
        create = function(o) nextCam = nextCam + 1 cams[nextCam] = { pos = o.position, look = o.lookAt, fov = o.fov } return nextCam end,
        activate = function(id) cams.active = id return true, {} end,
        deactivate = function() cams.active = nil return true end,
        destroy = function(id) cams[id] = nil return true end,
        setTransform = function(id, pos) cams[id].pos = pos return true end,
    },
    props = {
        create = function(o)
            local n = 0
            for _ in pairs(props) do n = n + 1 end
            if n >= 256 then return nil, "quota_exceeded" end
            nextProp = nextProp + 1
            props[tostring(nextProp)] = { model = o.model, pos = o.position, yaw = o.yaw or 0, pitch = o.pitch or 0, roll = o.roll or 0 }
            return tostring(nextProp)
        end,
        remove = function(id) props[id] = nil return true end,
        setTransform = function(id, t)
            local p = props[id]
            if not p then return false, "unknown_prop" end
            p.pos, p.yaw = t.position, t.yaw or p.yaw
            if t.pitch ~= nil then p.pitch = t.pitch end
            if t.roll ~= nil then p.roll = t.roll end
            return true
        end,
    },
    input = { setActionBlocked = function() return true end },
    time = { monotonic = function() return H.now / 1000 end },
}
function RegisterKeyMapping(id, name, key, fn) keys[id] = { key = key, fn = fn } return true, key end
function TriggerServerEvent(name, payload) W.out[#W.out + 1] = { name, W.ser(payload) } return true end
HS.install(cams)

-- ------------------------------------------------------------------ the person
function W.start()
    local CC, D, R = CasinoClient, CasinoData, CasinoRules
    local byId, lock = {}, {}
    for _, t in ipairs(D.tables) do byId[t.id] = t end
    local rnd = function(a, b) return a + math.floor(W.rand() * (b - a + 1)) end
    local function fail(s, ...) W.fails[#W.fails + 1] = (W.who or "?") .. ": " .. s:format(...) end
    local function note(k, n) W.notes[k] = (W.notes[k] or 0) + (n or 1) end
    W.note, W.fail = note, fail
    RegisterNetEvent("cp_games:refused", function(m) W.refused[#W.refused + 1] = ("%s: %s (%s)"):format(tostring(m.act), tostring(m.reason), tostring(m.text)) end)
    local function S() return CC.felt.S() end
    local function v() return S() and S().v end
    local function me() return CC.felt.me() end
    local function wait(what, cond, ms)
        local till = H.now + (ms or 30000)
        while H.now < till do
            local r = cond()
            if r then return r end
            Wait(40)
        end
        fail("waited %d s for %s (phase %s)", (ms or 30000) // 1000, what, tostring(v() and v().phase))
        return nil
    end
    local function hand(def, x, y, z, button)
        local wx, wy, wz = CC.world(def, x, y, z)
        -- there in three steps, as a hand goes
        local ok, why = HS.point({ x = wx, y = wy, z = wz })
        -- (the picture is at the wheel or at the dice: it comes back)
        local till = H.now + 7000
        while not ok and H.now < till do Wait(100) ok, why = HS.point({ x = wx, y = wy, z = wz }) end
        for _ = 1, 2 do Wait(20) ok, why = HS.point({ x = wx, y = wy, z = wz }) end
        Wait(20)
        if not ok then return false, why end
        if button then HS.down(button) Wait(rnd(40, 90)) HS.up(button) Wait(rnd(60, 160)) end
        return true
    end
    local function lies(word) for i, w in pairs(S() and S().plates or {}) do if w[1] == word then return i end end end
    local function press(word, ms)
        local i = lies(word) or wait("the plate " .. word, function() return lies(word) end, ms or 8000)
        if not i then return false end
        local p = S().rail.plates[i]
        local ok, why = hand(S().def, p[1], p[2], p[3], 0)
        if not ok then fail("the plate %s at %s seat %d is %s", word, S().def.id, S().seat, tostring(why)) end
        note("plates")
        return ok
    end
    --- a click on a box of the felt; true when the server took it (`got` becomes true)
    local function chip(x, y, button, got, what)
        local ok, why = hand(S().def, x, y, S().K.felt, button)
        if not ok then fail("%s at %s seat %d is %s", what, S().def.id, S().seat, tostring(why)) return false end
        note(button == 0 and "chips" or "chips back")
        return wait(what, got, 3000)
    end
    local function sit(id, n)
        local def = byId[id]
        ME = { x = def.seats[n].x, y = def.seats[n].y, z = def.z }
        Wait(900)
        wait("the prompt at " .. id, function() local h = HS.hint() return h and not h.taken end, 8000)
        keys.cp_games_use.fn()
        wait("the seat at " .. id, function() return S() and S().def.id == id and v() end, 8000)
        Wait(900)                                                              -- (the camera has come to the table)
        -- the picture shows to both sides what a 16:9 screen shows, and no less above and below
        local c = cams[cams.active or -1]
        if S() and c then
            local _, _, angle = CC.cam.shot(def, n, CC.cam.mode())
            local aspect, want = HS.w / HS.h, math.tan(math.rad(angle) / 2)
            local half = math.tan(math.rad(c.fov) / 2)
            local tall = HS.lensWide and half / aspect or half
            if math.abs(tall - want * math.max(1, 16 / 9 / aspect)) > 1e-3 and note("angles measured") == nil then
                -- (the first sitting finds out what an angle means: its view comes again a moment later)
                wait(("the view at %s on a picture of %d x %d"):format(id, HS.w, HS.h), function()
                    local d = cams[cams.active or -1]
                    local h = d and math.tan(math.rad(d.fov) / 2) or 0
                    return math.abs((HS.lensWide and h / aspect or h) - want * math.max(1, 16 / 9 / aspect)) < 1e-3
                end, 4000)
            end
        end
        return S() ~= nil
    end
    local function leave()
        for _ = 1, 3 do
            if not S() then break end
            press("leave")
            Wait(500)
        end
        wait("standing up", function() return not S() end, 4000)
        ME = { x = ME.x + 300, y = ME.y, z = ME.z }
        Wait(900)
        local left = 0
        for _ in pairs(props) do left = left + 1 end
        if left > 0 then fail("%d things left behind at the table", left) end
    end
    local function phase(...) local p = v() and v().phase for _, x in ipairs({ ... }) do if p == x then return true end end return false end
    --- the chips shown are the server's
    local function purse(where)
        local a = tonumber(W.serverChips())
        if a ~= CC.wallet.chips then fail("%s: %s chips shown, the server has %s", where, tostring(CC.wallet.chips), tostring(a)) end
    end

    local G = {}
    function G.blackjack(seat, rounds)
        local K = S().K
        local b = K.bets[seat]
        for r = 1, rounds do
            if not wait("the betting", function() return phase("betting", "idle") end, 60000) then return end
            Wait(rnd(200, 600))
            local function bet() return me() and me().bet or 0 end
            if r == 1 or not lies("again") then
                local one = math.max(S().chip, S().def.limits[1])
                for k = 1, 2 do chip(b[1], b[2], 0, function() return bet() == one * k end, "chip " .. k .. " in my circle") end
                if r == 1 then
                    -- taken back, then a bigger chip chosen with the wheel
                    chip(b[1], b[2], 1, function() return bet() == 0 end, "the bet taken back")
                    HS.wheel(1) Wait(100)
                    local two = S().chip
                    if two <= one then fail("the wheel chose no bigger chip (%d)", two) end
                    chip(b[1], b[2], 0, function() return bet() == two end, "the bigger chip")
                end
            else
                press("again")
                wait("the same bet again", function() return bet() > 0 end, 3000)
            end
            if lies("deal") or wait("DEAL", function() return lies("deal") or not phase("betting") end, 4000) then if lies("deal") then press("deal") end end
            local till = H.now + 120000
            local acted = {}
            while H.now < till and not phase("settle") do
                local vv = v()
                if vv and vv.you.insurance then
                    local i = K.insurance[seat]
                    if r % 2 == 0 and CC.wallet.chips > vv.you.insurance then chip(i[1], i[2], 0, function() return not (v().you.insurance) end, "the insurance box") note("insured")
                    else press("no") Wait(300) end
                elseif vv and vv.you.can and vv.turn then
                    local h = me().hands[vv.turn.hand]
                    local can = vv.you.can
                    local key = vv.turn.hand .. ":" .. #h.cards
                    if acted[key] ~= nil and H.now - acted[key] < 1500 then Wait(60)
                    else
                        acted[key] = H.now
                        if can.split then press("split") note("split") elseif can.double and (h.total == 10 or h.total == 11) then press("double") note("double")
                        elseif h.total < 17 then press("hit") note("hit") else press("stand") note("stand") end
                        Wait(rnd(100, 400))
                    end
                else Wait(60) end
            end
            if not phase("settle") then fail("blackjack: no settle") return end
            note("rounds")
            Wait(700)
            -- the cards on the cloth are the cards of the view
            local n, c = 0, #(v() and v().dealer and v().dealer.cards or {})
            for _, sv in ipairs(v() and v().seats or {}) do for _, h in ipairs(sv.hands or {}) do c = c + #h.cards end end
            for _, p in pairs(props) do if p.model:find("cp_card_") and (p.pos.x - S().def.x) ^ 2 + (p.pos.y - S().def.y) ^ 2 < 1.9 ^ 2 then n = n + 1 end end
            if phase("settle") and n ~= c then fail("blackjack: %d cards on the cloth, %d in the view", n, c) end
            purse("blackjack")
            wait("the next round", function() return not phase("settle") end, 20000)
        end
    end

    function G.baccarat(seat, rounds)
        local B = S().K.boxes[seat]
        for r = 1, rounds do
            if not wait("the betting", function() return phase("betting", "idle") end, 60000) then return end
            Wait(rnd(200, 500))
            local function on(k) return me() and me().bets and me().bets[k] or 0 end
            if r > 1 and lies("again") and r % 2 == 0 then press("again") wait("the same bets again", function() return on("player") + on("banker") > 0 end, 3000)
            else
                for _, k in ipairs({ r % 3 == 0 and "banker" or "player", "tie", r % 2 == 1 and "ppair" or "bpair" }) do
                    local was = on(k)
                    chip(B[k][1], B[k][2], 0, function() return on(k) > was end, "a chip on " .. k)
                end
            end
            if lies("deal") or wait("DEAL", function() return lies("deal") or not phase("betting") end, 4000) then if lies("deal") then press("deal") end end
            if not wait("the coup", function() return phase("settle") end, 60000) then return end
            note("coups")
            Wait(900)
            purse("baccarat")
            wait("the next coup", function() return not phase("settle") end, 20000)
        end
    end

    function G.roulette(seat, rounds)
        local K = S().K
        local off = K.seat_offset[seat] or { 0, 0 }
        local picks = { { "n17", "s17_20", "c13", "red", "doz2" }, { "st31", "l25", "col3", "black", "n0" }, { "f4", "t012", "s0_3", "even", "high" }, { "n36", "odd", "low", "doz1", "col1" } }
        for r = 1, rounds do
            if not wait("the betting", function() return phase("betting", "idle") end, 90000) then return end
            Wait(rnd(200, 500))
            local function on(k) for _, q in ipairs(me() and me().bets or {}) do if q.key == k then return q.amount end end return 0 end
            for _, k in ipairs(picks[(r - 1) % #picks + 1]) do
                local x, y = CC.props.rouSpot(K, k)
                if not x then fail("roulette: no place for %s", k) else chip(x, y, 0, function() return on(k) > 0 end, "a chip on " .. k) note("roulette " .. k) end
            end
            if r == 1 then
                local t = me().total
                press("undo")
                wait("the last chip back", function() return me().total < t end, 3000)
                t = me().total
                press("double")
                wait("the bets doubled", function() return me().total == 2 * t end, 3000)
            end
            if lies("spin") or wait("SPIN", function() return lies("spin") or not phase("betting") end, 4000) then if lies("spin") then press("spin") end end
            if not wait("the ball", function() return phase("settle") end, 90000) then return end
            note("spins of the wheel")
            Wait(900)
            purse("roulette")
            wait("the next spin", function() return not phase("settle") end, 30000)
        end
    end

    function G.craps(seat, throws)
        local side = S().K.spots[seat].pass[2] >= 0 and 1 or -1
        local AT = { pass = { -0.56, 0.85 }, odds = { -0.68, 0.85 }, field = { -0.10, 0.75 }, place6 = { 0.48, 0.665 }, place8 = { 0.48, 0.55 }, dontpass = { -0.40, 0.70 }, hard8 = { 0.02, 0.10 }, anycraps = { -0.56, 0.10 } }
        local done, calls = 0, 0
        local till = H.now + 900000
        local lastId = v() and v().dice and v().dice.id
        while done < throws and H.now < till do
            if not wait("the betting", function() return phase("betting", "idle") end, 60000) then return end
            local function on(k)
                local b = me() and me().bets
                if not b then return 0 end
                local n = k:match("^place(%d+)$")
                if n then return (b.place or {})[tonumber(n)] or (b.place or {})[n] or 0 end
                n = k:match("^hard(%d+)$")
                if n then return (b.hard or {})[tonumber(n)] or (b.hard or {})[n] or 0 end
                return b[k] or 0
            end
            local function lay(k)
                local p = AT[k]
                local was = on(k)
                if chip(p[1], k:find("hard") and p[2] or p[2] * side, 0, function() return on(k) > was or not phase("betting", "idle") end, "a chip on " .. k) then note("craps " .. k) end
            end
            local point = v().point
            if not point then
                if on("pass") == 0 then lay("pass") end
                if done % 3 == 0 and on("field") == 0 then lay("field") end
            else
                if on("pass") > 0 and on("odds") == 0 then lay("odds") end
                if on("place6") == 0 and point ~= 6 then lay("place6") end
                if done % 4 == 1 then lay("anycraps") end
                if done % 4 == 2 and on("hard8") == 0 then lay("hard8") end
            end
            Wait(300)
            local id0 = v().dice and v().dice.id
            if phase("betting") and lies("roll") then press("roll") note("dice thrown") end
            if not wait("the dice", function() return v().dice and v().dice.id ~= id0 and phase("result", "betting", "idle") end, 60000) then return end
            done = done + 1
            Wait(600)
            purse("craps")
        end
        if done < throws then fail("craps: only %d throws", done) end
    end

    function G.poker(seat, hands)
        local done, last = 0, nil
        local till = H.now + 1500000
        while done < hands and H.now < till do
            local vv = v()
            if not vv then return end
            local t = vv.you.turn
            if t then
                Wait(rnd(300, 900))
                t = v() and v().you.turn
                if t then
                    local x = W.rand()
                    local stake0 = me().bet or 0
                    if t.canRaise and x < 0.22 then
                        HS.wheel(1) Wait(60) HS.wheel(1) Wait(60)
                        press(t.current > 0 and "raise" or "bet") note("raises")
                    elseif t.canCheck then press("check") note("checks")
                    elseif x < 0.80 then press("call") note("calls")
                    else press("fold") note("folds") end
                    Wait(400)
                end
            else
                if vv.phase == "showdown" and last ~= "showdown" then done = done + 1 note("hands") end
                if (vv.phase == "between" or vv.phase == "showdown") and lies("topup") and (vv.you.stack or 0) < (vv.blinds and vv.blinds[2] * 10 or 100) then press("topup") note("top-ups") Wait(500) end
                last = vv.phase
                Wait(60)
            end
        end
        if done < hands then fail("poker: only %d hands", done) end
    end

    local function reelsRight()
        -- what stands in the window is what the server's reels stopped at
        local Z = CC.reels.Z()
        local last = S().v.slots.last
        if not last then return end
        for r = 1, Z.T.reels do
            for row = 1, 3 do
                local sym = Z.T.strips[r][(last.stops[r] + row - 2) % #Z.T.strips[r] + 1]
                local wx, wy, wz = CC.world(S().def, Z.x[r], CasinoRails.reels.axis[1], CasinoRails.reels.axis[2])
                local found = false
                for _, p in pairs(props) do
                    if p.model:find(("cp_reel_%s_%s"):format(Z.T.id, sym:lower()), 1, true) and math.abs(p.pos.x - wx) + math.abs(p.pos.y - wy) + math.abs(p.pos.z - wz) < 0.004
                        and math.abs(p.pitch - (2 - row) * CasinoRails.reels.step) < 0.01 then found = true end
                end
                if not found then fail("slots %s: reel %d row %d shows no %s", S().def.id, r, row, sym) return end
            end
        end
        note("windows right")
    end
    function G.slots(seat, spins)
        local Z = wait("the reels", function() return CC.reels.Z() and CC.reels.Z().T and CC.reels.Z() end, 5000)
        if not Z then return end
        Wait(1500)
        local function still() return not Z.anim and not Z.waiting and not Z.due end
        local lo = S().v.slots.bet
        press("plus") wait("a higher stake", function() return S().v.slots.bet > lo end, 2000)
        press("minus") wait("the stake down again", function() return S().v.slots.bet == lo end, 2000)
        for k = 1, spins do
            if not wait("the reels at rest", still, 900000) then return end
            local id0 = Z.lastId
            press("spin")
            if not wait("the spin", function() return Z.lastId ~= id0 end, 4000) then return end
            if not wait("the reels' stop", function() return not Z.anim end, 9000) then return end
            note("slot spins")
            reelsRight()
            if (Z.won or 0) > 0 then
                note("slot wins")
                Wait(250)
                if #Z.cells == 0 then fail("slots: a win of %d without a frame", Z.won) end
            end
            purse("slots")
        end
        wait("the reels at rest", still, 900000)
        local id0 = Z.lastId
        press("auto")
        local seen, t0 = {}, H.now
        while H.now - t0 < 30000 and Z.auto do if Z.lastId ~= id0 and not seen[Z.lastId] then seen[Z.lastId] = true note("auto spins") end Wait(30) end
        if Z.auto then press("auto") end
        wait("the reels at rest", still, 300000)
        reelsRight()
        purse("slots")
    end

    local function ballsRight(where)
        -- the balls on this game's cloth against the server's own
        local K = S().K
        for _, q in ipairs(W.serverBalls(S().def.id)) do
            local path, ok, far = D.models["pool_ball_" .. q[1]], false, 99
            local wx, wy = CC.world(S().def, q[2], q[3], 0)
            for _, p in pairs(props) do
                if p.model == path then
                    local d = math.sqrt((p.pos.x - wx) ^ 2 + (p.pos.y - wy) ^ 2)
                    if d < far then far = d end
                end
            end
            if q[4] and far > 0.002 and not (q[1] == 0 and CC.poolHeld) then fail("pool %s: ball %d lies %.0f mm from the server's", where, q[1], far * 1000) return end
        end
        note("pool tables compared")
    end
    function G.pool(seat, shots)
        local mine = 0
        local till = H.now + 1500000
        while mine < shots and H.now < till do
            local vv = v()
            if not vv then return end
            local p = vv.pool
            if vv.phase == "over" or (p and p.winner) then note("pool games won or lost") Wait(1500) break end
            if vv.phase == "aim" and p.turn == seat then
                Wait(rnd(300, 700))
                local q = S().pool
                ballsRight("before my shot")
                if q.holding then
                    local x, y = p.kitchen and -0.9 or -0.2, 0.05
                    for _ = 1, 12 do
                        hand(S().def, x, y, S().K.felt + 0.0285)
                        if q.ok then break end
                        x, y = x + 0.07, y + 0.05
                    end
                    HS.down(0) Wait(60) HS.up(0) Wait(200)
                    if q.holding then fail("pool: the cue ball does not lie down") return end
                    note("cue balls put down")
                end
                -- at a ball of mine (any but the 8), nearest first
                local cb = CC.poolHeld or nil
                for _, b in ipairs(p.balls) do if b.n == 0 and not cb then cb = b end end
                local g = p.groups and p.groups[seat]
                local best, far = nil, 99
                for _, b in ipairs(p.balls) do
                    local ok = b.on and b.n ~= 0 and (g == nil and b.n ~= 8 or (g == "solids" and b.n < 8) or (g == "stripes" and b.n > 8))
                    if ok then local d = (b.x - cb.x) ^ 2 + (b.y - cb.y) ^ 2 if d < far then best, far = b, d end end
                end
                if not best then for _, b in ipairs(p.balls) do if b.n == 8 then best = b end end end
                -- a little to one side of its middle, as a person hits
                local a = math.atan(best.y - cb.y, best.x - cb.x)
                local side = (W.rand() - 0.5) * 0.02
                local tx, ty = best.x - math.sin(a) * side, best.y + math.cos(a) * side
                local zb = S().K.felt + 0.0285
                hand(S().def, tx, ty, zb)
                local id0 = p.shot and p.shot.id
                a = q.angle
                HS.down(0) Wait(50)
                local back = 0.14 + W.rand() * 0.28
                local stepN = 6
                for k = 1, stepN do local wx, wy, wz = CC.world(S().def, tx - math.cos(a) * back * k / stepN, ty - math.sin(a) * back * k / stepN, zb) HS.point({ x = wx, y = wy, z = wz }) Wait(20) end
                -- (the other may stand up in the middle of a stroke: the game is over then, and the cue is laid down)
                if phase("over") then HS.up(0) Wait(300) return end
                local want = back / 0.45
                if math.abs(q.power - want) > 0.03 then fail("pool: drawn back %.2f m, the stroke is %.2f", back, q.power) end
                HS.up(0)
                if wait("my shot", function() local sh = v() and v().pool.shot return (sh and sh.id ~= id0) or phase("over") end, 4000) and not phase("over") then
                    mine = mine + 1
                    note("pool shots")
                    wait("the balls' rest", function() return v() and v().phase ~= "rolling" end, 30000)
                    Wait(500)
                else return end
            else Wait(60) end
        end
    end

    --- script: { { table, seat, "game", how many }, ... }
    function W.play(script)
        W.done.all = false
        CreateThread(function()
            wait("the chips", function() return CC.wallet and CC.wallet.chips and CC.wallet.chips > 0 end, 10000)
            Wait(1500)
            for _, job in ipairs(script) do
                local id, seat, n = job[1], job[2], job[3]
                local f0 = #W.fails
                if sit(id, seat) then
                    local ok, err = pcall(function() G[byId[id].game](seat, n) end)
                    if not ok then fail("%s: %s", id, tostring(err)) end
                    if S() then leave() end
                end
                W.done[id] = #W.fails == f0
            end
            W.done.all = true
        end)
    end
end
