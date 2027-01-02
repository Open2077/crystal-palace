-- Crystal Palace table games (server): POOL, 8-ball (r29). The palace's pool tables -- the Sky Lounge, the nightclub,
-- Cloud Nine, the Private Salon -- are friendly tables: no chips, a game's wins counted at the table.
--
-- Two players stand at a table's two long sides; one alone practises. The server racks (the 8 in the middle, a solid and
-- a stripe in the back corners, the rest drawn), times every shot, simulates it (shared/pool.lua: the same path every
-- game then replays, ball by ball) and judges it by 8-ball's rules: the break from the kitchen; an open table until the
-- first ball down after the break gives the shooter a group (solids 1-7, stripes 9-15); the shooter keeps the table
-- while a ball of their group goes down; a scratch, no ball met, the wrong ball first or no cushion after the contact is
-- a foul -- ball in hand anywhere for the other; the 8 down on the break is spotted again; the 8 down after clearing the
-- group wins, before it (or with a foul) loses. A player's game only asks ("aim", "place", "shoot", "rerack",
-- "concede"); every ask is checked (the table, the turn, where the cue ball may go) and refused with a reason otherwise.
-- Logged as [crystal_palace_games] <table> pool: every rack, every shot (angle, power, spin, what it met, what went
-- down where, the cushions, the verdict), the groups, every game's end and why, players leaving, the shot clock.
local cfg, C = CasinoConfig.pool, Casino
local Pl = Pool
local E = {}
C.engines.pool = E

local function st(T) return T.st end
local function names(T, n) local s = T.seats[n] return s and s.name or ("seat " .. n) end
local function other(n) return n == 1 and 2 or 1 end

--- An idle table shows a fresh rack on its felt (the cue ball at the head spot): a table to walk up to, not an empty one
local function showRack()
    return Pl.rack(function(a, b) return C.rnd(a, b) end)
end

function E.init(T)
    local s = T.st
    s.phase, s.balls, s.groups, s.wins, s.racks, s.shotSeq = "idle", showRack(), {}, { 0, 0 }, 0, 0
    s.breaker = nil
end

local function seatedSet(T)
    local list = C.seated(T)
    local set = {}
    for _, n in ipairs(list) do set[n] = true end
    return list, set
end

local function remaining(balls, group)
    local k = 0
    for m = 1, 15 do
        local b = balls[m]
        if b and b.on and Pl.group(m) == group then k = k + 1 end
    end
    return k
end

local function newRack(T, why)
    local s = st(T)
    local list = C.seated(T)
    s.racks = s.racks + 1
    s.balls = Pl.rack(function(a, b) return C.rnd(a, b) end)
    s.groups, s.isBreak, s.ballInHand, s.kitchen, s.shots = {}, true, true, true, 0
    s.practice = #list < 2
    s.last, s.foul, s.shot, s.aim, s.pending, s.winner = nil, nil, nil, nil, nil, nil
    -- the break: alternates between the two (a practice rack does not count); alone, you break
    if s.lastWasPractice then s.breaker = nil end
    s.lastWasPractice = s.practice
    if #list == 1 then s.turn = list[1]
    elseif s.breaker and T.seats[other(s.breaker)] then s.turn = other(s.breaker)
    else s.turn = list[1] end
    s.breaker = s.turn
    s.players = {}
    for _, n in ipairs(list) do s.players[n] = names(T, n) end
    C.tlog(T, "rack #%d (%s): %s; %s breaks from the kitchen", s.racks, why,
        s.practice and ("practice for " .. names(T, s.turn)) or (names(T, 1) .. " vs " .. names(T, 2)), names(T, s.turn))
end

local function verdictText(T, n, v)
    if v.win then return ("%s sinks the 8 and wins"):format(names(T, v.win)) end
    if v.lose then return ("%s loses: %s"):format(names(T, v.lose), v.msg or "the 8") end
    return nil
end

--- play out one shot: simulate, show it, judge it
local function playShot(T, gen, n, shot)
    local s = st(T)
    local speed = Pl.speed(shot.power)
    local before = {}
    for m = 0, 15 do
        local b = s.balls[m]
        if b then before[m] = { n = m, x = b.x, y = b.y, on = b.on } end
    end
    -- r36: no os on the server (r29 read os.clock here: the table's loop died at the first shot -- "when i shoot the
    -- ball nothing happens"); the simulation yields every Pool.YIELD_STEPS steps (each entry stays well inside the
    -- server's 10 million instructions; a break took 24 million in r29's steps of 5 ms)
    local t0 = GetGameTimer()
    local res = Pl.simulate(before, shot.angle, speed, shot.spin, function() Wait(0) end)
    local simMs = GetGameTimer() - t0
    s.shotSeq = s.shotSeq + 1
    s.shots = s.shots + 1
    local pocketed = {}
    for _, pk in ipairs(res.pocketed) do
        pocketed[#pocketed + 1] = ("%s in %s"):format(pk.n == 0 and "the cue ball" or tostring(pk.n), Pl.POCKETS[pk.pocket].name)
    end
    -- the segments go out rounded (mm, mm/s): every game replays them; the final places are the server's own
    local segs = {}
    for m, list in pairs(res.segs) do
        local out = {}
        for i, sg in ipairs(list) do
            local r = { t = math.floor(sg.t * 1000 + 0.5) / 1000, x = math.floor(sg.x * 1e5 + 0.5) / 1e5,
                        y = math.floor(sg.y * 1e5 + 0.5) / 1e5 }
            if sg.pocket then r.pocket = sg.pocket end
            if sg.vx then r.vx, r.vy = math.floor(sg.vx * 1e5 + 0.5) / 1e5, math.floor(sg.vy * 1e5 + 0.5) / 1e5 end
            out[i] = r
        end
        segs[tostring(m)] = out
    end
    s.shot = { id = s.shotSeq, seat = n, segs = segs, t = res.t, at = C.now(), angle = shot.angle, power = shot.power,
               spin = shot.spin, final = res.balls }
    s.phase, s.aim, s.pending = "rolling", nil, nil
    C.timer(T, nil)
    s.msg = ("%s shoots."):format(names(T, n))
    C.dirty(T)
    local g = { groups = s.groups, shooter = n, opponent = (not s.practice) and other(n) or nil, isBreak = s.isBreak,
                before = before }
    local v = Pl.judge(g, res)
    C.tlog(T, "shot #%d by seat %d (%s)%s: angle %.1f deg, power %.2f (%.2f m/s), spin %+.2f; met %s first; down: %s; "
        .. "cushions %d (%d after the contact); %.1f s, %d events, %d steps, simulated in %d ms -> %s", s.shotSeq, n, names(T, n),
        s.isBreak and " -- the break" or "", math.deg(shot.angle), shot.power, speed, shot.spin or 0,
        res.first and tostring(res.first) or "nothing", #pocketed > 0 and table.concat(pocketed, ", ") or "nothing",
        res.cushions, res.rails, res.t, res.events, res.steps or 0, simMs,
        v.win and "a WIN" or v.lose and "a LOSS" or v.foul and ("FOUL: " .. v.foul) or v.keep and "keeps the table" or "the turn passes")
    -- the shot plays in every game: wait it out (and a beat)
    if not C.sleep(T, gen, math.floor(res.t * 1000) + cfg.afterShotMs) then return end
    -- the table after the shot
    s.balls = {}
    for m = 0, 15 do
        local b = res.balls[m]
        if b then s.balls[m] = { n = m, x = b.x, y = b.y, on = b.on } end
    end
    if v.respot8 then
        local x, y = Pl.spotFree(s.balls, 8)
        s.balls[8].x, s.balls[8].y, s.balls[8].on = x, y, true
        C.tlog(T, "the 8 went down on the break -- spotted again")
    end
    if v.assign then
        s.groups[n] = v.assign
        if not s.practice then s.groups[other(n)] = v.assign == "solids" and "stripes" or "solids" end
        C.tlog(T, "%s takes the %s%s", names(T, n), v.assign,
            s.practice and "" or (", " .. names(T, other(n)) .. " the " .. s.groups[other(n)]))
    end
    s.isBreak, s.kitchen = false, false
    local endText = verdictText(T, n, v)
    if endText then
        local winner = v.win or (not s.practice and other(v.lose)) or nil
        s.phase, s.winner = "over", winner
        if winner then s.wins[winner] = (s.wins[winner] or 0) + 1 end
        s.last = endText
        s.msg = endText .. "."
        C.tlog(T, "game over: %s%s; wins %d - %d", endText, s.practice and " (practice)" or "", s.wins[1], s.wins[2])
        C.timer(T, cfg.overMs)
        C.dirty(T)
        C.sleep(T, gen, cfg.overMs)
        return "over"
    end
    if v.foul then
        s.foul = v.foul
        s.ballInHand = true
        if not s.balls[0].on then s.balls[0].on = false end
        local next_ = s.practice and n or other(n)
        if not T.seats[next_] then next_ = n end
        s.last = ("Foul by %s: %s. Ball in hand for %s."):format(names(T, n), v.foul, names(T, next_))
        s.turn = next_
    else
        s.foul, s.ballInHand = nil, false
        if v.keep then
            s.last = ("%s keeps the table."):format(names(T, n))
        else
            local next_ = s.practice and n or other(n)
            if not T.seats[next_] then next_ = n end
            s.last = s.practice and "Your turn again." or ("%s's turn."):format(names(T, next_))
            s.turn = next_
        end
    end
    return "next"
end

function E.run(T, gen)
    local s = st(T)
    while C.alive(T, gen) do
        s.phase, s.msg, s.balls, s.shot = "idle", "Pick up a cue: two players, or one to practise.", showRack(), nil
        C.timer(T, nil)
        C.dirty(T)
        if C.waitFor(T, gen, 1e12, function() return #C.seated(T) > 0 end, 400) == "gone" then return end
        newRack(T, "a player picked up a cue")
        local playing = true
        while playing and C.alive(T, gen) do
            if #C.seated(T) == 0 then
                C.tlog(T, "the table is empty -- the rack is put away")
                break
            end
            -- a second player arrived during practice: a real game from a fresh rack
            if s.practice and #C.seated(T) == 2 and s.phase ~= "rolling" then
                newRack(T, "a second player")
            end
            -- a player who left: in a game, the one still there wins; the shooter's turn passes to who is there
            local list0 = C.seated(T)
            if (not s.practice and #list0 == 1) or not T.seats[s.turn] or T.seats[s.turn].ghost then
                local list = list0
                if #list == 0 then break end
                if not s.practice and #list == 1 then
                    local winner = list[1]
                    s.winner = winner
                    s.wins[winner] = (s.wins[winner] or 0) + 1
                    s.last = ("%s wins: %s left the table."):format(names(T, winner), s.players and s.players[other(winner)] or "the other player")
                    C.tlog(T, "game over: %s; wins %d - %d", s.last, s.wins[1], s.wins[2])
                    s.phase, s.msg = "over", s.last
                    C.timer(T, cfg.overMs)
                    C.dirty(T)
                    if not C.sleep(T, gen, cfg.overMs) then return end
                    if #C.seated(T) == 0 then break end                 -- (the winner has gone too)
                    newRack(T, "the other player left")
                else
                    s.turn = list[1]
                end
            end
            s.phase = "aim"
            s.pending = nil
            local who = names(T, s.turn)
            s.msg = s.ballInHand and (s.kitchen and ("%s: place the cue ball in the kitchen and break."):format(who)
                    or ("%s: ball in hand -- place the cue ball anywhere."):format(who)) or ("%s to shoot."):format(who)
            C.timer(T, cfg.shotMs)
            C.dirty(T)
            local turnSeat = s.turn
            local r = C.waitFor(T, gen, cfg.shotMs, function()
                return s.pending ~= nil or not T.seats[turnSeat] or T.seats[turnSeat].ghost or
                    (s.practice and #C.seated(T) == 2) or (not s.practice and #C.seated(T) < 2) or s.rerack or s.concede ~= nil
            end, 100)
            if r == "ok" and not s.pending and not s.rerack and not s.concede then r = "changed" end
            if r == "gone" then return end
            if s.concede then
                -- a concession: the game over (the winner on the screen), then the next game
                local c = s.concede
                s.concede = nil
                s.phase, s.winner, s.msg = "over", c.winner, s.last
                C.timer(T, cfg.overMs)
                C.dirty(T)
                if not C.sleep(T, gen, cfg.overMs) then return end
                if #C.seated(T) == 0 then playing = false
                elseif s.practice or #C.seated(T) < 2 then newRack(T, "the other player left")
                else newRack(T, "the next game") end
            elseif s.rerack then
                s.rerack = nil
                newRack(T, "racked again")
            elseif s.pending then
                local out = playShot(T, gen, turnSeat, s.pending)
                if not C.alive(T, gen) then return end
                if out == "over" then
                    if #C.seated(T) == 0 then playing = false else newRack(T, "the next game") end
                end
            elseif r == "changed" then
                -- someone came or went: round again (the checks at the top)
            elseif r == "timeout" then
                local next_ = (not s.practice and T.seats[other(turnSeat)]) and other(turnSeat) or turnSeat
                s.foul = "the shot clock ran out"
                s.last = ("%s's shot clock ran out. Ball in hand for %s."):format(names(T, turnSeat), names(T, next_))
                s.ballInHand, s.kitchen = true, s.isBreak
                C.tlog(T, "seat %d (%s) let the shot clock run out (%d s) -- %s has ball in hand", turnSeat,
                    names(T, turnSeat), cfg.shotMs // 1000, names(T, next_))
                s.timeouts = (s.timeouts or 0) + 1
                s.turn = next_
                local seat = T.seats[turnSeat]
                if seat then
                    seat.timeouts = (seat.timeouts or 0) + 1
                    if seat.timeouts >= cfg.timeoutsToStand and seat.pid then
                        C.tlog(T, "seat %d (%s) let the shot clock run out %d times in a row -- stood up", turnSeat,
                            names(T, turnSeat), seat.timeouts)
                        C.stand(seat.pid, "the shot clock ran out " .. seat.timeouts .. " times")
                    end
                end
            end
        end
    end
end

function E.act(T, n, act, a)
    local s = st(T)
    if act == "aim" then
        if s.phase ~= "aim" or s.turn ~= n then return false, "not_your_turn" end
        local ang, pw, sp = tonumber(a.angle), tonumber(a.power), tonumber(a.spin)
        if not ang or ang ~= ang then return false, "bad_request" end
        s.aim = { angle = ang, power = math.max(0, math.min(1, pw or 0)), spin = math.max(-1, math.min(1, sp or 0)) }
        return true
    elseif act == "place" or act == "shoot" then
        if s.phase ~= "aim" then return false, "not_now" end
        if s.turn ~= n then return false, "not_your_turn" end
        if a.x ~= nil or a.y ~= nil then
            if not s.ballInHand then return false, "no_ball_in_hand" end
            local ok, why = Pl.placeOk(s.balls, a.x, a.y, s.kitchen)
            if not ok then return false, why end
            s.balls[0].x, s.balls[0].y, s.balls[0].on = tonumber(a.x), tonumber(a.y), true
        end
        if act == "place" then return true end
        if not s.balls[0].on then return false, "place_first" end
        if s.ballInHand then
            local ok, why = Pl.placeOk(s.balls, s.balls[0].x, s.balls[0].y, s.kitchen)
            if not ok then return false, why end
        end
        local ang, pw, sp = tonumber(a.angle), tonumber(a.power), tonumber(a.spin)
        if not ang or ang ~= ang or not pw or pw ~= pw then return false, "bad_request" end
        pw = math.max(0.0, math.min(1.0, pw))
        if pw < 0.01 then return false, "too_soft" end
        local seat = T.seats[n]
        if seat then seat.timeouts = 0 end
        s.pending = { angle = ang, power = pw, spin = math.max(-1.0, math.min(1.0, sp or 0.0)) }
        return true
    elseif act == "rerack" then
        if not s.practice then return false, "not_practice", "Only when you play alone." end
        if s.phase ~= "aim" then return false, "not_now" end
        s.rerack = true
        C.tlog(T, "seat %d (%s) racks again", n, names(T, n))
        return true
    elseif act == "concede" then
        if s.practice or s.phase ~= "aim" then return false, "not_now" end
        if s.concede then return false, "not_now" end
        local w = other(n)
        s.wins[w] = (s.wins[w] or 0) + 1
        C.tlog(T, "seat %d (%s) concedes -- game over: %s wins; wins %d - %d", n, names(T, n), names(T, w), s.wins[1], s.wins[2])
        s.last = ("%s concedes: %s wins."):format(names(T, n), names(T, w))
        s.concede = { by = n, winner = w }
        return true
    end
    return false, "bad_request"
end

function E.onLeave(T, n, why)
    local s = st(T)
    C.tlog(T, "seat %d (%s) puts the cue down (%s)", n, names(T, n), tostring(why))
    return true
end

function E.onFree(T, n)
    local s = st(T)
    if s.groups then s.groups[n] = nil end
end

function E.view(T, pid)
    local s = st(T)
    local v = C.baseView(T, pid)
    local balls = {}
    if s.balls then
        for m = 0, 15 do
            local b = s.balls[m]
            if b then balls[#balls + 1] = { n = m, x = math.floor(b.x * 1e5 + 0.5) / 1e5, y = math.floor(b.y * 1e5 + 0.5) / 1e5, on = b.on } end
        end
    end
    local pool = { balls = balls, turn = s.turn, groups = { s.groups[1] or false, s.groups[2] or false }, ballInHand = s.ballInHand == true,
                   kitchen = s.kitchen == true, isBreak = s.isBreak == true, practice = s.practice == true,
                   wins = { s.wins[1] or 0, s.wins[2] or 0 }, last = s.last, foul = s.foul, winner = s.winner,
                   left = s.balls and { solids = remaining(s.balls, "solids"), stripes = remaining(s.balls, "stripes") } or nil }
    if s.phase == "aim" and s.aim then pool.aim = s.aim end
    if s.shot and s.phase == "rolling" then
        pool.shot = { id = s.shot.id, seat = s.shot.seat, segs = s.shot.segs, t = s.shot.t, elapsed = C.now() - s.shot.at,
                      angle = s.shot.angle, power = s.shot.power, spin = s.shot.spin }
    end
    v.pool = pool
    return v
end
