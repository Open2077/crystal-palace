-- crystal_palace_games server: POOL, 8-ball at the palace's pool tables (server/pool.lua with shared/pool.lua, r29).
-- Run by run_tests.py after harness.lua with shared/tables.lua, rules.lua, config.lua and pool.lua, then the server
-- scripts. Players are fake positions at the real tables' sides (the same stand-ins as games_server_test.lua); bots play
-- whole games (aiming at the nearest ball they may hit) to the end, and every rule's outcome is checked on the server's
-- own log and views.
local D, cfg = CasinoData, CasinoConfig
local P = {}
local KV = {}
local staff = {}
local UNIX = 20000 * 86400 + 3600
Open77 = {
    players = {
        position = function(id)
            local p = P[id]
            if not p or not p.pos then return nil end
            return { x = p.pos.x, y = p.pos.y, z = p.pos.z, bucket = 0 }
        end,
        positions = function()
            local out = {}
            for id, p in pairs(P) do if p.pos then out[id] = { x = p.pos.x, y = p.pos.y, z = p.pos.z, bucket = 0 } end end
            return out
        end,
        get = function(id) local p = P[id] return p and { id = id, name = p.name } or nil end,
        identifier = function(id) return P[id] and ("license:test" .. id) or nil end,
    },
    animations = {
        playAt = function(id, profile, pos, yaw) return { playbackId = 1, anchor = { x = pos.x, y = pos.y, z = pos.z, yaw = yaw } } end,
        stopAt = function() return true end,
    },
    kvp = {
        get = function(k, d) local v = KV[k] if v == nil then return d end return v end,
        set = function(k, v) KV[k] = v return true end,
        delete = function(k) KV[k] = nil return true end,
    },
    time = { unix = function() return UNIX end },
    acl = { isAllowed = function(id, perm) return staff[id] ~= nil and staff[id][perm] == true end },
    notifications = { send = function() return 1 end },
}
function TriggerClientEvent(name, target, payload)
    table.insert(H.sent, { name = name, to = target, payload = payload, at = H.now })
    return true
end

local T = {}
function T.run()
local results = {}
local C, Pl = Casino, Pool
local function check(name, cond, detail)
    results[#results + 1] = { name = name, ok = cond and true or false, detail = detail }
end
local function run(ms) H.run(H.now + ms) end
local byId = {}
for _, t in ipairs(D.tables) do byId[t.id] = t end
local tables = {}
for _, t in ipairs(D.tables) do if t.game == "pool" then tables[#tables + 1] = t end end
check("r29 pool server: seven pool tables in the data, each a pool table with two standing places, the Private Salon's VIP",
    #tables == 7 and byId.P07 and byId.P07.vip == true and byId.P01.seats[1].type == "stand" and #byId.P01.seats == 2 and
    D.kinds.pool and D.kinds.pool.felt == 0.8 and D.models.pool_ball_0 and D.models.pool_ball_15 and D.models.pool_cue, #tables)
local function seatPos(t, n) local s = t.seats[n] return { x = s.x, y = s.y, z = t.z } end

local nextPid = 0
local function newPlayer(name)
    nextPid = nextPid + 1
    P[nextPid] = { name = name, pos = { x = 0, y = 0, z = 0 } }
    H.deliver("cp_games:hello", nextPid, { version = "test" })
    run(10)
    return nextPid
end
local function sit(pid, t, n)
    P[pid].pos = seatPos(t, n)
    H.deliver("cp_games:sit", pid, { table = t.id, seat = n })
    run(30)
end
local function act(pid, t, a, args)
    local req = { table = t.id, act = a }
    for k, v in pairs(args or {}) do req[k] = v end
    H.deliver("cp_games:act", pid, req)
    run(80)
end
local function lastState(pid, id)
    for i = #H.sent, 1, -1 do
        local m = H.sent[i]
        if m.to == pid and m.name == "cp_games:state" and m.payload.id == id then return m.payload end
    end
end
local function lastRefusal(pid, from)
    -- the refusals sent after index `from` (the length of H.sent before the act)
    for i = #H.sent, (from or 0) + 1, -1 do
        local m = H.sent[i]
        if m.to == pid and m.name == "cp_games:refused" then return m.payload end
    end
end
local function live(t) return C.live[t.id] end
local function st(t) return live(t) and live(t).st end
local function waitPhase(t, ph, maxMs)
    local untilAt = H.now + (maxMs or 120000)
    while H.now < untilAt do
        if st(t) and st(t).phase == ph then return true end
        run(50)
    end
    return false
end
-- an idle table shows a fresh rack: a passer-by near P02 (nobody plays there) is sent 16 balls on the felt, the 8 in the
-- rack's middle, the cue ball at the head
local passer = newPlayer("Passer")
P[passer].pos = { x = byId.P02.seats[1].x + 1.0, y = byId.P02.seats[1].y, z = byId.P02.z }
H.deliver("cp_games:watch", passer, { "P02" })
run(400)
local idleSt = C.live.P02 and C.live.P02.st
local idleView
for i = #H.sent, 1, -1 do
    local m_ = H.sent[i]
    if m_.to == passer and m_.name == "cp_games:state" and m_.payload.id == "P02" then idleView = m_.payload break end
end
local idleN, idleIn = 0, true
for _, b in ipairs(idleView and idleView.pool and idleView.pool.balls or {}) do
    if b.on then
        idleN = idleN + 1
        if math.abs(b.x) > Pl.XL - Pl.R + 1e-9 or math.abs(b.y) > Pl.YL - Pl.R + 1e-9 then idleIn = false end
    end
end
check("r29 pool server: an idle table shows a fresh rack (16 balls on the felt, the cue ball at the head)",
    idleSt and idleSt.phase == "idle" and idleView and idleView.phase == "idle" and idleN == 16 and idleIn and idleSt.balls[0].x < 0,
    ("phase %s, view %s, %d balls, inside %s"):format(tostring(idleSt and idleSt.phase), tostring(idleView and idleView.phase), idleN,
        tostring(idleIn)))
P[passer].pos = { x = 0, y = 0, z = 0 }
H.deliver("cp_games:watch", passer, {})
run(50)
local function errors()
    return H.count("GAME ERROR") + H.count("ACT ERROR") + H.count("VIEW ERROR") + H.count("TASK ERROR") + H.count("LEAVE ERROR") + (H.errors or 0)
end

-- a bot's shot: ball in hand -> a free spot (the kitchen for the break); then the nearest ball it may hit, straight at it
local botSeed = 77
local function brnd() botSeed = (botSeed * 1103515245 + 12345) % 2147483648 return botSeed / 2147483648 end
local function botShot(pid, t, seat)
    local s = st(t)
    local balls = s.balls
    local args = {}
    local cb = balls[0]
    if s.ballInHand then
        for _ = 1, 400 do
            local x = s.kitchen and (-Pl.XL + Pl.R + 0.02 + brnd() * (Pl.HEAD_X + Pl.XL - 2 * Pl.R - 0.04)) or ((brnd() * 2 - 1) * (Pl.XL - 0.1))
            local y = (brnd() * 2 - 1) * (Pl.YL - 0.1)
            if Pl.placeOk(balls, x, y, s.kitchen) then args.x, args.y = x, y break end
        end
        cb = { x = args.x, y = args.y }
    end
    local mine = s.groups[seat]
    local cleared = mine and (function() for m = 1, 15 do if balls[m].on and Pl.group(m) == mine then return false end end return true end)()
    local best, bd = nil, math.huge
    for m = 1, 15 do
        local b = balls[m]
        if b.on and ((mine and not cleared and Pl.group(m) == mine) or (mine and cleared and m == 8) or (not mine and m ~= 8)) then
            local d = (b.x - cb.x) ^ 2 + (b.y - cb.y) ^ 2
            if d < bd then best, bd = b, d end
        end
    end
    if not best then best = balls[8] end
    args.angle = math.atan(best.y - cb.y, best.x - cb.x) + (brnd() - 0.5) * 0.04
    args.power = s.isBreak and 1.0 or (0.35 + 0.4 * brnd())
    args.spin = (brnd() - 0.5) * 0.6
    act(pid, t, "shoot", args)
end

-- 1. two players at the Sky Lounge's first table
local t = byId.P01
local a, b = newPlayer("Ann"), newPlayer("Bob")
sit(a, t, 1)
run(600)
check("r29 pool server: one player picks up a cue -- a practice rack, she breaks from the kitchen",
    st(t).phase == "aim" and st(t).practice == true and st(t).turn == 1 and st(t).ballInHand and st(t).kitchen and
    H.find("pool: rack #1 %(a player picked up a cue%): practice for Ann; Ann breaks from the kitchen") ~= nil, st(t).phase)
sit(b, t, 2)
run(600)
check("r29 pool server: a second player: a real game from a fresh rack (logged); the break alternates later",
    st(t).practice == false and H.find("pool: rack #2 %(a second player%): Ann vs Bob; Ann breaks from the kitchen") ~= nil)
local v = lastState(b, t.id)
check("r29 pool server: both see the table: 16 balls, the turn, ball in hand in the kitchen, the wins 0 - 0",
    v and v.game == "pool" and #v.pool.balls == 16 and v.pool.turn == 1 and v.pool.ballInHand and v.pool.kitchen and
    v.pool.wins[1] == 0 and v.pool.wins[2] == 0 and v.phase == "aim")
local mark = #H.sent
act(b, t, "shoot", { angle = 0, power = 0.5 })
check("r29 pool server: Bob may not shoot on Ann's turn", (lastRefusal(b, mark) or {}).reason == "not_your_turn")
mark = #H.sent
act(a, t, "place", { x = 0.2, y = 0.0 })
check("r29 pool server: the break's cue ball must stay in the kitchen", (lastRefusal(a, mark) or {}).reason == "not_kitchen")
mark = #H.sent
act(a, t, "place", { x = -1.0, y = 0.1 })
check("r29 pool server: ...in the kitchen it goes", lastRefusal(a, mark) == nil and math.abs(st(t).balls[0].x + 1.0) < 1e-9,
    { lastRefusal(a, mark) and lastRefusal(a, mark).reason, st(t).balls[0].x })
act(a, t, "aim", { angle = 0.01, power = 0.9, spin = 0 })
run(150)
v = lastState(b, t.id)
check("r29 pool server: Ann's aim reaches Bob's game (the cue there)", v.pool.aim and math.abs(v.pool.aim.angle - 0.01) < 1e-9 and v.pool.aim.power == 0.9)
-- 2. the break
act(a, t, "shoot", { angle = 0.0, power = 1.0, spin = 0 })
run(200)
v = lastState(b, t.id)
check("r29 pool server: the shot goes out: phase rolling, every ball's segments, its length, how far in",
    v.phase == "rolling" and v.pool.shot and v.pool.shot.segs and v.pool.shot.segs["0"] and v.pool.shot.t > 1 and v.pool.shot.elapsed >= 0,
    v.phase)
check("r29 pool server: the break is logged (angle, power, speed, what it met, what went down, cushions, the verdict)",
    H.find("pool: shot #1 by seat 1 %(Ann%) %-%- the break: angle 0%.0 deg, power 1%.00 %(8%.60 m/s%), spin %+0%.00; met %d+ first; down: ") ~= nil)
local endT = H.now + math.floor(v.pool.shot.t * 1000) + cfg.pool.afterShotMs + 400
run(endT - H.now)
check("r29 pool server: after the shot rolls out the table plays on (aim), the balls where the simulation left them",
    st(t).phase == "aim" and st(t).isBreak == false and st(t).kitchen == false)
-- 3. whole games, bot against bot
local games, shotsN, maxShots = 0, 0, 400
local okTurns, okGroups = true, true
local lastWinsSum = 0
while games < 3 and shotsN < maxShots do
    if not waitPhase(t, "aim", 120000) then break end
    local s = st(t)
    local seat = s.turn
    local pid = seat == 1 and a or b
    local before = { turn = s.turn, inHand = s.ballInHand }
    botShot(pid, t, seat)
    shotsN = shotsN + 1
    if st(t).phase ~= "rolling" then
        -- refused (a bot's place in a pocket's way etc.): try again next round
    else
        local untilAt = H.now + 60000
        while H.now < untilAt and st(t).phase == "rolling" do run(100) end
        local s2 = st(t)
        if s2.groups[1] and s2.groups[2] and s2.groups[1] == s2.groups[2] then okGroups = false end
        if s2.phase == "over" then
            games = games + 1
            if (s2.wins[1] + s2.wins[2]) ~= lastWinsSum + 1 then okTurns = false end
            lastWinsSum = s2.wins[1] + s2.wins[2]
            waitPhase(t, "aim", cfg.pool.overMs + 3000)
        end
    end
end
check(("r29 pool server: bots play %d whole games to the end (%d shots): a winner each, the wins counted"):format(games, shotsN),
    games == 3 and okTurns, { games, shotsN })
check("r29 pool server: groups are always the two different ones", okGroups)
check("r29 pool server: every game's end logged with its reason and the score",
    H.count("pool: game over: ") >= 3 and H.find("pool: game over: .- wins %d+ %- %d+") ~= nil)
check("r29 pool server: the break alternates between the players game to game",
    H.find("pool: rack #3 %(the next game%): Ann vs Bob; Bob breaks") ~= nil and H.find("pool: rack #4 %(the next game%): Ann vs Bob; Ann breaks") ~= nil)
check("r29 pool server: fouls give the other ball in hand (logged as FOUL), the groups taken when a ball first drops",
    H.find("%-> FOUL: ") ~= nil and H.find("pool: %a+ takes the %a+, %a+ the %a+") ~= nil)
-- 4. concede, then a player leaves mid-game
waitPhase(t, "aim")
local turnPid = st(t).turn == 1 and a or b
local otherSeat = st(t).turn == 1 and 2 or 1
local w0 = st(t).wins[otherSeat]
act(turnPid, t, "concede")
run(300)
local vC = lastState(a, t.id)
check("r29 pool server: a player concedes: the game over shows the other's win (logged)", st(t).wins[otherSeat] == w0 + 1 and
    st(t).phase == "over" and st(t).winner == otherSeat and vC and vC.phase == "over" and vC.pool.winner == otherSeat and
    H.find("pool: seat %d %(%a+%) concedes %-%- game over: %a+ wins; wins %d+ %- %d+") ~= nil, { st(t).phase, st(t).winner, vC and vC.pool.winner })
local m4 = #H.sent
act(otherSeat == 1 and a or b, t, "concede")
check("r29 pool server: ...nothing more to concede while the game over shows", (lastRefusal(otherSeat == 1 and a or b, m4) or {}).reason == "not_now")
local r4 = st(t).racks
waitPhase(t, "aim", cfg.pool.overMs + 3000)
check("r29 pool server: ...then the next game from a fresh rack", st(t).racks == r4 + 1 and st(t).winner == nil and
    H.find("pool: rack #" .. (r4 + 1) .. " %(the next game%)") ~= nil, { st(t).racks, r4 })
local wA = st(t).wins[1]
H.deliver("cp_games:leave", b, {})
run(1500)
check("r29 pool server: Bob walks away mid-game: Ann wins (logged), then practises", st(t).wins[1] == wA + 1 and
    H.find("pool: game over: Ann wins: Bob left the table") ~= nil)
waitPhase(t, "aim", 15000)
check("r29 pool server: ...alone: practice from a fresh rack", st(t).practice == true)
-- 5. practice: rack again; concede not allowed
local racks = st(t).racks
act(a, t, "rerack")
run(400)
check("r29 pool server: practice -- rack again whenever", st(t).racks == racks + 1)
local m5 = #H.sent
act(a, t, "concede")
check("r29 pool server: practice -- nothing to concede", (lastRefusal(a, m5) or {}).reason == "not_now")
-- 6. the shot clock: three run out in a row stand her up
cfg.pool.shotMs = 1500
act(a, t, "rerack")
run(300)
local stoodUp = false
for _ = 1, 8 do
    run(1700)
    if not C.players[a] or not C.players[a].table then stoodUp = true break end
end
check("r29 pool server: three shot clocks run out in a row stand the player up (logged)", stoodUp and
    H.find("pool: seat 1 %(Ann%) let the shot clock run out 3 times in a row %-%- stood up") ~= nil)
cfg.pool.shotMs = 60000
-- 7. the Private Salon is VIP
local c = newPlayer("Cid")
local m7 = #H.sent
sit(c, byId.P07, 1)
check("r29 pool server: the Private Salon's table is for VIP members", (lastRefusal(c, m7) or {}).reason == "vip_only")
staff[c] = { ["crystal_palace.vip"] = true }
sit(c, byId.P07, 1)
run(500)
check("r29 pool server: ...a VIP member plays there", st(byId.P07) and st(byId.P07).phase == "aim")
-- 8. malformed asks
local m8 = #H.sent
act(c, byId.P07, "shoot", { angle = "left", power = 0.5 })
local r1 = lastRefusal(c, m8)
act(c, byId.P07, "shoot", { angle = 0, power = 0 })
local r2 = lastRefusal(c, m8)
act(c, byId.P07, "place", { x = 9, y = 0 })
local r3 = lastRefusal(c, m8)
check("r29 pool server: a malformed shot, a shot with no power, the cue ball off the table: all refused",
    r1 and r1.reason == "bad_request" and r2 and r2.reason == "too_soft" and r3 and r3.reason == "off_table",
    { r1 and r1.reason, r2 and r2.reason, r3 and r3.reason })
check("r29 pool server: no errors anywhere (game, act, view, task)", errors() == 0, errors())
return results
end

return T
