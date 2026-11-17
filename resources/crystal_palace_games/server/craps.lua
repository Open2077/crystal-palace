-- Crystal Palace table games (server): CRAPS. The dice go round the table: the shooter needs a line bet on the
-- come-out and rolls; 7 or 11 win the pass line, 2, 3 or 12 lose it (12 pushes don't pass); any other number becomes
-- the point (the puck goes ON). The shooter keeps rolling until the point comes again (pass wins) or a seven (seven
-- out: the dice pass to the next player). Bets: Pass Line and Don't Pass (on the come-out), Odds behind the pass line
-- (3-4-5x, true odds), Place 4 5 6 8 9 10 (9:5, 7:5, 7:6; off on the come-out), the Field (2 pays double, 12 triple),
-- the Hardways (4/10 7:1, 6/8 9:1), Any Seven (4:1), Any Craps (7:1). One-roll bets come down after each roll.
local cfg, R, C = CasinoConfig.craps, CasinoRules, Casino
local E = {}
C.engines.craps = E
local NUMBERS = { 4, 5, 6, 8, 9, 10 }
local HARD = { 4, 6, 8, 10 }

local function st(T) return T.st end

local function emptyBets() return { pass = 0, dontpass = 0, odds = 0, field = 0, any7 = 0, anycraps = 0, place = {}, hard = {} } end

function E.init(T)
    local s = T.st
    s.phase, s.bets, s.point, s.shooter, s.rolls, s.history, s.results = "idle", {}, nil, nil, 0, {}, {}
end

local function total(b)
    if not b then return 0 end
    local t = b.pass + b.dontpass + b.odds + b.field + b.any7 + b.anycraps
    for _, v in pairs(b.place) do t = t + v end
    for _, v in pairs(b.hard) do t = t + v end
    return t
end

local function bets(T, n)
    local s = st(T)
    s.bets[n] = s.bets[n] or emptyBets()
    return s.bets[n]
end

local function nextShooter(T, after)
    local seats = C.seated(T)
    if #seats == 0 then return nil end
    for _, n in ipairs(seats) do if after == nil or n > after then return n end end
    return seats[1]
end

--- Bets that can come down at any time (everything but a pass line bet with a point on).
local function takeDown(T, n, spot, why)
    local s, b = st(T), bets(T, n)
    local function back(label, v) if v > 0 then C.payout(T, n, v, v, why .. " " .. label) end end
    if spot == "all" then
        for _, k in ipairs({ "dontpass", "odds", "field", "any7", "anycraps" }) do back(k, b[k]); b[k] = 0 end
        for k, v in pairs(b.place) do back("place" .. k, v); b.place[k] = nil end
        for k, v in pairs(b.hard) do back("hard" .. k, v); b.hard[k] = nil end
        if s.point == nil then back("pass", b.pass); b.pass = 0 end
        return true
    end
    local num = tonumber(spot:match("^place(%d+)$") or "")
    if num then
        local v = b.place[num] or 0
        if v <= 0 then return false end
        back(spot, v); b.place[num] = nil
        return true
    end
    num = tonumber(spot:match("^hard(%d+)$") or "")
    if num then
        local v = b.hard[num] or 0
        if v <= 0 then return false end
        back(spot, v); b.hard[num] = nil
        return true
    end
    if spot == "pass" then
        if s.point ~= nil or b.pass <= 0 then return false end
        back(spot, b.pass); b.pass = 0
        return true
    end
    if b[spot] and type(b[spot]) == "number" and b[spot] > 0 then
        back(spot, b[spot]); b[spot] = 0
        return true
    end
    return false
end

local function roll(T, gen)
    local s = st(T)
    local d1, d2 = C.rnd(6), C.rnd(6)
    s.rolls = s.rolls + 1
    s.dice = { d1 = d1, d2 = d2, id = s.rolls, ms = cfg.rollMs, by = s.shooter }
    s.phase, s.msg = "rolling", ("%s rolls."):format(T.seats[s.shooter] and T.seats[s.shooter].name or "The dealer")
    C.timer(T, cfg.rollMs)
    C.dirty(T)
    if not C.sleep(T, gen, cfg.rollMs) then return false end
    local sum = d1 + d2
    local point = s.point
    local lines, newPoint = {}, point
    s.results = {}
    for n = 1, #T.def.seats do
        local b = s.bets[n]
        if b and total(b) > 0 then
            local before = total(b)
            local ret, lost, keep, ev, np = R.crapsSettle(b, point, d1, d2)
            newPoint = np
            local after = total(keep)
            local stake = before - after
            C.payout(T, n, stake, ret, ("craps roll %d+%d"):format(d1, d2))
            s.bets[n] = keep
            local net = ret - stake
            s.results[n] = { net = net, ev = ev }
            if T.seats[n] and #ev > 0 then C.wallet.result(T.seats[n].key, net) end
            local parts = {}
            for _, e in ipairs(ev) do parts[#parts + 1] = ("%s %s %d%s"):format(e.bet, e.result, e.stake, e.profit and ("+" .. e.profit) or "") end
            if #parts > 0 then
                lines[#lines + 1] = ("seat %d %s: %s; net %+d"):format(n, T.seats[n] and T.seats[n].name or "?", table.concat(parts, ", "), net)
            end
        end
    end
    -- the point without anyone's bet (rules.lua says it from the line bets): from the dice
    if point == nil then
        if sum == 4 or sum == 5 or sum == 6 or sum == 8 or sum == 9 or sum == 10 then newPoint = sum else newPoint = nil end
    else
        if sum == point or sum == 7 then newPoint = nil else newPoint = point end
    end
    local sevenOut = point ~= nil and sum == 7
    local what
    if point == nil then
        what = (sum == 7 or sum == 11) and "natural, the pass line wins" or ((sum == 2 or sum == 3 or sum == 12) and "craps"
            or ("the point is " .. sum))
    else
        what = sevenOut and "seven out" or (sum == point and "the point is made: the pass line wins" or ("no decision (point " .. point .. ")"))
    end
    s.history[#s.history + 1] = { d1, d2 }
    while #s.history > cfg.history do table.remove(s.history, 1) end
    C.tlog(T, "roll %d by seat %s: %d+%d = %d -- %s", s.rolls, tostring(s.shooter), d1, d2, sum, what)
    for _, l in ipairs(lines) do C.tlog(T, "  %s", l) end
    s.point = newPoint
    s.phase = "result"
    s.msg = ("%d%s -- %s."):format(sum, (d1 == d2 and sum ~= 2 and sum ~= 12) and " the hard way" or "", what)
    C.timer(T, cfg.resultMs)
    T.rounds = T.rounds + 1
    C.ledger.rounds = C.ledger.rounds + 1
    if sevenOut then
        local old = s.shooter
        s.shooter = nextShooter(T, old)
        if s.shooter ~= old then C.tlog(T, "the dice pass to seat %s", tostring(s.shooter)) end
    end
    C.dirty(T)
    return C.sleep(T, gen, cfg.resultMs)
end

function E.run(T, gen)
    local s = st(T)
    while C.alive(T, gen) do
        if #C.seated(T) == 0 then
            s.phase, s.msg, s.shooter = "idle", "Take a seat to play craps.", nil
            C.timer(T, nil)
            C.dirty(T)
            if C.waitFor(T, gen, 1e12, function() return #C.seated(T) > 0 end, 400) == "gone" then return end
        end
        if not s.shooter or not T.seats[s.shooter] or T.seats[s.shooter].ghost then
            s.shooter = nextShooter(T, s.shooter)
            if s.shooter then C.tlog(T, "seat %d (%s) is the shooter", s.shooter, T.seats[s.shooter].name) end
        end
        if s.shooter then
            s.phase = "betting"
            s.rollAsked = nil
            s.msg = s.point and ("Point is %d. %s to roll."):format(s.point, T.seats[s.shooter].name)
                or ("Coming out. %s to roll."):format(T.seats[s.shooter].name)
            C.timer(T, cfg.shooterMs)
            C.dirty(T)
            local started = C.now()
            local shooter = s.shooter
            local r = C.waitFor(T, gen, cfg.shooterMs, function()
                if not T.seats[shooter] or T.seats[shooter].ghost or s.shooter ~= shooter then return true end
                -- the shooter rolls once their own bet allows it, and others had a moment to bet
                return s.rollAsked == shooter and C.now() - started >= 1500
            end)
            if r == "gone" then return end
            if s.rollAsked == shooter and T.seats[shooter] and not T.seats[shooter].ghost then
                if not roll(T, gen) then return end
            elseif r == "timeout" then
                local others = 0
                for _, n in ipairs(C.seated(T)) do if n ~= shooter then others = others + 1 end end
                if others > 0 then
                    s.shooter = nextShooter(T, shooter)
                    C.tlog(T, "seat %d did not roll in time: the dice pass to seat %s", shooter, tostring(s.shooter))
                end
            end
        end
        C.freeGhosts(T)
        if not C.sleep(T, gen, 50) then return end
    end
end

local function canBet(T, n, spot, total_)
    local ok, why, extra = C.checkBet(T, total_)
    return ok, why, extra
end

function E.act(T, n, act, a)
    local s = st(T)
    local seat = T.seats[n]
    local open = s.phase == "betting" or s.phase == "idle" or s.phase == "result"
    if act == "bet" then
        if not open then return false, "no_bets" end
        local spot = type(a.spot) == "string" and a.spot or ""
        local amount = math.floor(tonumber(a.amount) or 0)
        if amount <= 0 or amount > 1e9 then return false, "bad_request" end
        local b = bets(T, n)
        local cur, setter
        local num = tonumber(spot:match("^place(%d+)$") or "")
        local hnum = tonumber(spot:match("^hard(%d+)$") or "")
        if num then
            local okN = false
            for _, x in ipairs(NUMBERS) do if x == num then okN = true end end
            if not okN then return false, "bad_request" end
            cur, setter = b.place[num] or 0, function(v) b.place[num] = v end
        elseif hnum then
            if not (hnum == 4 or hnum == 6 or hnum == 8 or hnum == 10) then return false, "bad_request" end
            cur, setter = b.hard[hnum] or 0, function(v) b.hard[hnum] = v end
        elseif spot == "pass" or spot == "dontpass" then
            if s.point ~= nil then return false, "cannot", "Line bets go down on the come-out." end
            cur, setter = b[spot], function(v) b[spot] = v end
        elseif spot == "odds" then
            if s.point == nil or b.pass <= 0 then return false, "cannot", "Odds go behind a pass line bet once a point is on." end
            local max = b.pass * (cfg.odds[s.point] or 3)
            if b.odds + amount > max then return false, "too_big", ("Odds up to %dx your line bet: %d."):format(cfg.odds[s.point] or 3, max) end
            local okS, whyS = C.stake(T, n, amount, "odds")
            if not okS then return false, whyS end
            b.odds = b.odds + amount
            C.tlog(T, "seat %d (%s) takes %d odds on %d", n, seat.name, amount, s.point)
            return true
        elseif spot == "field" or spot == "any7" or spot == "anycraps" then
            cur, setter = b[spot], function(v) b[spot] = v end
        else
            return false, "bad_request"
        end
        local ok, why, extra = canBet(T, n, spot, cur + amount)
        if not ok then return false, why, extra end
        local okS, whyS = C.stake(T, n, amount, spot)
        if not okS then return false, whyS end
        setter(cur + amount)
        C.tlog(T, "seat %d (%s) bets %d on %s (total %d)", n, seat.name, amount, spot, cur + amount)
        return true
    elseif act == "take" then
        if not open then return false, "no_bets" end
        local spot = type(a.spot) == "string" and a.spot or ""
        if not takeDown(T, n, spot, "taken down") then return false, "cannot", "That bet stays up." end
        C.tlog(T, "seat %d takes down %s", n, spot)
        return true
    elseif act == "roll" then
        if s.phase ~= "betting" or s.shooter ~= n then return false, "not_your_turn" end
        local b = bets(T, n)
        if s.point == nil and b.pass <= 0 and b.dontpass <= 0 then
            return false, "cannot", "Put a bet on the Pass Line or Don't Pass to roll."
        end
        s.rollAsked = n
        return true
    elseif act == "pass_dice" then
        if s.shooter ~= n or s.phase ~= "betting" then return false, "cannot" end
        s.shooter = nextShooter(T, n)
        C.tlog(T, "seat %d passes the dice to seat %s", n, tostring(s.shooter))
        return true
    end
    return false, "bad_request"
end

function E.onLeave(T, n, why)
    local s = st(T)
    local b = s.bets[n]
    if b then
        if s.phase == "rolling" and total(b) > 0 then return false end       -- the dice are in the air: settled, then free
        -- a pass line bet with a point on is a contract bet: it stays with the house; everything else comes back
        if s.point ~= nil and b.pass > 0 then
            C.payout(T, n, b.pass, 0, "left: pass line forfeited")
            C.tlog(T, "seat %d leaves with %d on the pass line and the point on: forfeited", n, b.pass)
            b.pass = 0
        end
        takeDown(T, n, "all", "left: back")
        s.bets[n] = nil
    end
    if s.shooter == n then s.shooter = nextShooter(T, n) ~= n and nextShooter(T, n) or nil end
    return true
end

function E.onFree(T, n)
    local s = st(T)
    s.bets[n], s.results[n] = nil, nil
end

function E.view(T, pid)
    local s = st(T)
    local v = C.baseView(T, pid)
    for n, sv in ipairs(v.seats) do
        local b = s.bets[n]
        if b then
            local place, hard = {}, {}
            for _, x in ipairs(NUMBERS) do place[tostring(x)] = b.place[x] or 0 end
            for _, x in ipairs(HARD) do hard[tostring(x)] = b.hard[x] or 0 end
            sv.bets = { pass = b.pass, dontpass = b.dontpass, odds = b.odds, field = b.field, any7 = b.any7,
                        anycraps = b.anycraps, place = place, hard = hard }
            sv.total = total(b)
        else
            sv.total = 0
        end
        sv.shooter = s.shooter == n
        if s.results[n] then
            sv.net = s.results[n].net
            local ev = {}
            for i, e in ipairs(s.results[n].ev or {}) do ev[i] = { bet = e.bet, result = e.result, stake = e.stake, profit = e.profit } end
            sv.ev = ev
        end
    end
    v.point = s.point
    v.shooter = s.shooter
    v.dice = s.dice
    if s.dice and s.phase ~= "rolling" then v.dice = { d1 = s.dice.d1, d2 = s.dice.d2, id = s.dice.id, ms = s.dice.ms, by = s.dice.by, done = true } end
    v.history = s.history
    local me = v.you.seat
    if me then
        local b = s.bets[me]
        v.you.shooter = s.shooter == me
        v.you.oddsMax = (s.point and b and b.pass > 0) and (b.pass * (cfg.odds[s.point] or 3) - b.odds) or 0
        v.you.canRoll = s.phase == "betting" and s.shooter == me and (s.point ~= nil or (b and (b.pass > 0 or b.dontpass > 0)) or false)
    end
    return v
end
