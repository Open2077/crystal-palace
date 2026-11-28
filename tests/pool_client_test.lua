-- crystal_palace_games client: POOL (r29), the game side of 8-ball against stand-ins for Open77's client APIs.
-- Run by run_tests.py after harness.lua with shared/tables.lua, rules.lua, config.lua, pool.lua and the client scripts.
-- STATES holds real views the server code sent the two players at table P01 (tests/pool_states.json, made by
-- pool_states.py): the prompt, the camera above the felt, the 16 balls on the felt, this player's cue moving with the
-- screen's aim at once, the other's cue sliding to the server's aim, the break replayed from the server's segments
-- (ending exactly where the server left the balls, the pocketed ones gone under the felt) and the game over.
local D, R, cfg = CasinoData, CasinoRules, CasinoConfig
local ME = { x = 0, y = 0, z = 0 }
local sent = {}          -- TriggerServerEvent calls
local page = nil         -- the WebUI stand-in
local cams, camLog = {}, {}
local props, propLog = {}, { created = 0, removed = 0, moved = 0 }
local blocks = {}
local keys = {}
local nextCam, nextProp = 0, 0

function vector3(x, y, z) return { x = x, y = y, z = z } end
CasinoClient = { frameMs = 16 }      -- the harness's Wait(0) does not move the clock: frames here are 16 ms
local function newPage(opts)
    local p = { opts = opts, handlers = {}, sent = {}, focus = { false, false } }
    function p:on(ev, fn) self.handlers[ev] = fn return #self.sent end
    function p:send(ev, payload) table.insert(self.sent, { ev = ev, payload = payload, at = H.now }) return true end
    function p:setFocus(kb, cur) self.focus = { kb, cur } return true end
    function p:emit(ev, payload) local fn = self.handlers[ev] assert(fn, "no page handler " .. ev) fn(payload or {}) end
    return p
end
Open77 = {
    character = { position = function() return ME.x, ME.y, ME.z end },
    webui = { create = function(opts) page = newPage(opts) return page end },
    camera = {
        create = function(o)
            nextCam = nextCam + 1
            cams[nextCam] = { pos = o.position, look = o.lookAt, fov = o.fov, alive = true }
            camLog[#camLog + 1] = "create " .. nextCam
            return nextCam
        end,
        activate = function(id, o) camLog[#camLog + 1] = "activate " .. id .. " " .. tostring(o and o.blendMs) cams.active = id return true, {} end,
        deactivate = function(o) camLog[#camLog + 1] = "deactivate " .. tostring(o and o.blendMs) cams.active = nil return true end,
        destroy = function(id) if cams[id] then cams[id].alive = false end camLog[#camLog + 1] = "destroy " .. id return true end,
        setTransform = function(id, pos) cams[id].pos = pos camLog[#camLog + 1] = "move " .. id return true end,
    },
    props = {
        create = function(o)
            local n = 0
            for _ in pairs(props) do n = n + 1 end
            if n >= 256 then return nil, "quota_exceeded" end
            nextProp = nextProp + 1
            local id = tostring(nextProp)
            props[id] = { model = o.model, pos = o.position, yaw = o.yaw, scale = o.scale, moves = 0, born = H.now }
            propLog.created = propLog.created + 1
            return id
        end,
        remove = function(id) props[id] = nil propLog.removed = propLog.removed + 1 return true end,
        setTransform = function(id, t)
            local p = props[id]
            if not p then return false, "unknown_prop" end
            p.pos, p.yaw, p.moves = t.position, t.yaw, p.moves + 1
            propLog.moved = propLog.moved + 1
            return true
        end,
    },
    input = { setActionBlocked = function(a, on) blocks[a] = on or nil return true end },
    time = { monotonic = function() return H.now / 1000 end },
}
function RegisterKeyMapping(id, name, key, fn) keys[id] = { key = key, fn = fn } return true, key end
function TriggerServerEvent(name, payload) sent[#sent + 1] = { name = name, payload = payload, at = H.now } return true end

local T = {}
function T.run()
local results = {}
local CC, Pl = CasinoClient, Pool
local function check(name, cond, detail) results[#results + 1] = { name = name, ok = cond and true or false, detail = detail } end
local function run(ms) H.run(H.now + ms) end
local function server(ev, payload) H.deliver(ev, 0, payload) run(10) end
local function lastSent(name, from)
    for i = #sent, (from or 0) + 1, -1 do if sent[i].name == name then return sent[i].payload, i end end
end
local function pageSent(ev, from)
    if not page then return nil end
    for i = #page.sent, (from or 0) + 1, -1 do if page.sent[i].ev == ev then return page.sent[i].payload, i end end
end
local function errors() return H.count("ERROR") + H.count("failed") + H.count("could not") + (H.errors or 0) end
local function copy(t)
    if type(t) ~= "table" then return t end
    local o = {}
    for k, v in pairs(t) do o[k] = copy(v) end
    return o
end
local S = {}
for _, s in ipairs(STATES) do S[s.label] = s end
local byId = {}
for _, t in ipairs(D.tables) do byId[t.id] = t end
local P1 = byId.P01
local K = D.kinds.pool
local ZB = P1.z + K.felt + K.ball_r                   -- a ball's centre on the felt
-- the props by model: the ball n, the cue
local function ballProp(n)
    local path = D.models["pool_ball_" .. n]
    for id, p in pairs(props) do if p.model == path then return p, id end end
end
local function cueProp()
    for _, p in pairs(props) do if p.model == D.models.pool_cue then return p end end
end
local function ballsOn()
    local n = 0
    for m = 0, 15 do
        local p = ballProp(m)
        if p and math.abs(p.pos.z - ZB) < 1e-6 then n = n + 1 end
    end
    return n
end
-- the table frame (CC.world's inverse)
local function toLocal(def, x, y)
    local a = math.rad(def.yaw)
    local c, s = math.cos(a), math.sin(a)
    local dx, dy = x - def.x, y - def.y
    return dx * c + dy * s, -dx * s + dy * c
end
local function viewBall(v, n)
    for _, b in ipairs(v.pool.balls) do if b.n == n then return b end end
end
local function cueExpected(def, v, aim)
    local cb = viewBall(v, 0)
    local back = K.ball_r + 0.08 + 0.22 * aim.power
    local lx, ly = cb.x - math.cos(aim.angle) * back, cb.y - math.sin(aim.angle) * back
    local x, y = CC.world(def, lx, ly, 0)
    return x, y, (def.yaw + math.deg(aim.angle)) % 360
end
local function yawDiff(a, b) local d = (a - b) % 360 if d > 180 then d = d - 360 end return math.abs(d) end

-- ============================================================================================ start
run(1700)
server("cp_games:hello", { version = cfg.version, wallet = { chips = 10000, topup = false, daily = 10000 } })
page:emit("ui:ready")
check("r29 pool client: the seven pool tables are in the game's data, P01 with its two standing places",
    P1 and P1.game == "pool" and #P1.seats == 2 and P1.seats[1].type == "stand" and K and K.felt == 0.8 and D.models.pool_cue ~= nil)

-- ============================================================================================ passing an idle table
-- nobody plays at P02: a passer-by sees its rack on the felt (the server's idle view)
local P2 = byId.P02
local vIdle = S["pool idle (a passer-by at P02)"].state
ME = { x = P2.seats[1].x + 1.0, y = P2.seats[1].y, z = P2.z }
run(600)
server("cp_games:state", vIdle)
run(500)
local idleBalls, idleOk = 0, true
for n = 0, 15 do
    local p = ballProp(n)
    if p then
        idleBalls = idleBalls + 1
        local lx, ly = toLocal(P2, p.pos.x, p.pos.y)
        local b = viewBall(vIdle, n)
        if math.abs(lx - b.x) > 1e-6 or math.abs(ly - b.y) > 1e-6 or math.abs(p.pos.z - (P2.z + K.felt + K.ball_r)) > 1e-6 then idleOk = false end
    end
end
check("r29 pool client: passing an idle table: its rack lies on the felt (16 balls where the server racked them, no cue)",
    vIdle.phase == "idle" and idleBalls == 16 and idleOk and cueProp() == nil, { vIdle.phase, idleBalls, idleOk })

-- ============================================================================================ walking up to the table
ME = { x = P1.seats[1].x, y = P1.seats[1].y, z = P1.z }
local mark = #sent
run(1200)
local left2 = 0
for _ in pairs(props) do left2 = left2 + 1 end
check("r29 pool client: walking on to P01 forgets P02's rack", left2 == 0, left2)
local watch = lastSent("cp_games:watch", mark)
check("r29 pool client: near a pool table the game follows it on the server", watch and watch[1] == "P01", watch)
local hint = pageSent("hint")
check("r29 pool client: the prompt: E, pick up a cue at Pool (8-ball, no chips), the room", hint and hint.show and hint.kind == "seat" and
    hint.game == "pool" and hint.title == "Pool" and hint.limits == "8-ball, no chips" and hint.room == "Sky Lounge" and hint.seat == 1, hint)
mark = #sent
keys.cp_games_use.fn()
run(20)
local ask = lastSent("cp_games:sit", mark)
check("r29 pool client: E asks the server for that place (no buy-in: pool is played without chips)", ask and ask.table == "P01" and ask.seat == 1 and
    ask.buyin == nil and pageSent("buyin") == nil, ask)

-- ============================================================================================ picking up a cue
server("cp_games:seated", { table = "P01", seat = 1, game = "pool", chips = 10000, posed = true, pose = "stand" })
run(100)
local seatedMsg = pageSent("seated")
check("r29 pool client: seated: the screen is told the table, Pool and its room", seatedMsg and seatedMsg.game == "pool" and seatedMsg.title == "Pool" and
    seatedMsg.limitsText == "8-ball, no chips", seatedMsg)
local c = cams[cams.active]
local cx, cy = CC.world(P1, K.center[1], K.center[2], 0)
check("r29 pool client: the camera starts straight above the felt (the screen's own view): 3.25 m up, looking at the middle",
    c and math.abs(c.pos.z - (P1.z + K.felt + 3.25)) < 1e-6 and math.abs(c.pos.x - cx) < 0.01 and math.abs(c.pos.y - cy) < 0.01 and
    math.abs(c.look.z - (P1.z + K.felt)) < 1e-6 and c.fov == 64, c and { c.pos.z - P1.z, c.fov })
check("r29 pool client: movement and weapons are held, the screen takes the mouse and the keyboard", blocks.Movement and blocks.Attack and
    page.focus[1] == true and page.focus[2] == true)

-- ============================================================================================ the rack
local vBreak = S["pool my break (ball in hand in the kitchen)"].state
server("cp_games:state", vBreak)
run(600)
local inFelt, onFelt, models = true, true, 0
for n = 0, 15 do
    local p = ballProp(n)
    if p then
        models = models + 1
        local lx, ly = toLocal(P1, p.pos.x, p.pos.y)
        local b = viewBall(vBreak, n)
        if math.abs(lx - b.x) > 1e-6 or math.abs(ly - b.y) > 1e-6 then inFelt = false end
        if math.abs(lx) > 1.27 - K.ball_r + 1e-6 or math.abs(ly) > 0.635 - K.ball_r + 1e-6 then inFelt = false end
        if math.abs(p.pos.z - ZB) > 1e-6 then onFelt = false end
    end
end
check("r29 pool client: the rack: sixteen balls (pool_ball_0 to 15), each where the server put it on the felt, resting on the cloth",
    models == 16 and inFelt and onFelt, { models, inFelt, onFelt })
check("r29 pool client: no cue on the table before anyone aims", cueProp() == nil)
-- the screen's aim: the cue at once, behind the cue ball, pulled back with the power
mark = #sent
page:emit("aim", { table = "P01", angle = 0.5, power = 0.6, spin = 0.2 })
run(20)
local cue = cueProp()
local ex, ey, eyaw = cueExpected(P1, vBreak, { angle = 0.5, power = 0.6 })
check("r29 pool client: this player's aim (from the screen) puts the cue behind the cue ball at once, along the aim",
    cue and math.abs(cue.pos.x - ex) < 1e-6 and math.abs(cue.pos.y - ey) < 1e-6 and yawDiff(cue.yaw, eyaw) < 1e-6 and
    math.abs(cue.pos.z - (ZB + 0.004)) < 1e-6, cue and { cue.pos.x - ex, cue.pos.y - ey, cue.yaw, eyaw })
local moves0 = cue and cue.moves or 0
page:emit("aim", { table = "P01", angle = -0.4, power = 0.1, spin = 0 })
ex, ey, eyaw = cueExpected(P1, vBreak, { angle = -0.4, power = 0.1 })
check("r29 pool client: ...and moves with every aim on the spot (no slide: one move, already there)",
    cue and cue.moves == moves0 + 1 and math.abs(cue.pos.x - ex) < 1e-6 and math.abs(cue.pos.y - ey) < 1e-6 and yawDiff(cue.yaw, eyaw) < 1e-6,
    cue and { cue.moves - moves0 })
-- the server's echo of an older aim does not pull this player's own cue back
server("cp_games:state", S["pool my aim"].state)
run(400)
cue = cueProp()
check("r29 pool client: the server's view of this player's own (older) aim does not pull the cue back",
    cue and math.abs(cue.pos.x - ex) < 1e-6 and math.abs(cue.pos.y - ey) < 1e-6, cue and { cue.pos.x - ex, cue.pos.y - ey })
-- the cue ball moved by ball in hand (the server's place): the cue follows it
check("r29 pool client: the cue ball where the player placed it in the kitchen (-0.95, 0.06)", (function()
    local p = ballProp(0)
    local lx, ly = toLocal(P1, p.pos.x, p.pos.y)
    return math.abs(lx + 0.95) < 1e-6 and math.abs(ly - 0.06) < 1e-6
end)())

-- ============================================================================================ the break, replayed
local vRoll = S["pool the break rolling"].state
local shot = vRoll.pool.shot
local before = {}
for n = 0, 15 do before[n] = ballProp(n) and ballProp(n).moves or 0 end
local t0 = H.now - shot.elapsed           -- the shot's start on this game's clock
server("cp_games:state", vRoll)
run(30)
check("r29 pool client: the shot rolls: the cue is put away", cueProp() == nil)
-- halfway through the cue ball is where the server's segments put it
run(1200)
local dev, devN = 0, 0
for n = 0, 15 do
    local p = ballProp(n)
    local x, y, on = Pl.at(shot, n, (H.now - t0) / 1000)
    if p and x then
        local wx, wy = CC.world(P1, x, y, 0)
        -- the last frame drew the time of that frame (16 ms frames): within a frame's travel at the break's speed
        local d = math.sqrt((p.pos.x - wx) ^ 2 + (p.pos.y - wy) ^ 2)
        if d > dev then dev, devN = d, n end
    end
end
check(("r29 pool client: every ball follows the server's segments on the felt (the farthest %.3f m off, ball %d, at %.2f s)"):format(dev, devN,
    (H.now - t0) / 1000), dev < 0.16, { dev, devN })
local movedAll = true
for n = 0, 15 do
    local p = ballProp(n)
    local segs = shot.segs[tostring(n)] or shot.segs[n]
    if p and segs and #segs > 1 and p.moves - before[n] < 20 then movedAll = false end
end
check("r29 pool client: the balls the break moved were moved frame by frame", movedAll)
-- to the end of the shot: the balls rest where the server left them
run(math.floor(shot.t * 1000) + 600 - (H.now - t0))
local vAfter = S["pool after the break (the other's view)"].state
local worst, worstN, downOk = 0, -1, true
for n = 0, 15 do
    local p = ballProp(n)
    local b = viewBall(vAfter, n)
    if p and b then
        local lx, ly = toLocal(P1, p.pos.x, p.pos.y)
        if b.on then
            local d = math.sqrt((lx - b.x) ^ 2 + (ly - b.y) ^ 2)
            if d > worst then worst, worstN = d, n end
            if math.abs(p.pos.z - ZB) > 1e-6 then downOk = false end
        elseif math.abs(p.pos.z - (ZB - 0.16)) > 1e-6 then
            downOk = false
        end
    end
end
check(("r29 pool client: the replay ends where the server's table lies (the worst ball %d off by %.2f mm); pocketed balls under the felt"):format(
    worstN, worst * 1000), worst < 0.0005 and downOk, { worst, worstN, downOk })
local slidBefore = CC.props.stats().moved
server("cp_games:state", vAfter)
run(600)
local onN, kept = 0, 0
for _, b in ipairs(vAfter.pool.balls) do if b.on then onN = onN + 1 end end
for n = 0, 15 do if ballProp(n) then kept = kept + 1 end end
check(("r29 pool client: the next view takes the balls as they lie (nothing slides), the pocketed ones gone: %d on the table"):format(onN),
    ballsOn() == onN and kept == onN and CC.props.stats().moved == slidBefore, { ballsOn(), kept, onN, CC.props.stats().moved - slidBefore })
-- the other player's aim: the cue slides to it
server("cp_games:state", S["pool aim after the break (the other's view)"].state)
run(500)
local vOther = S["pool aim after the break (the other's view)"].state
cue = cueProp()
ex, ey, eyaw = cueExpected(P1, vOther, vOther.pool.aim)
check("r29 pool client: the other player's aim (the server's view) puts their cue behind the cue ball",
    cue and math.abs(cue.pos.x - ex) < 1e-4 and math.abs(cue.pos.y - ey) < 1e-4 and yawDiff(cue.yaw, eyaw) < 0.01, cue and { cue.pos.x - ex, cue.pos.y - ey })
mark = #sent
page:emit("aim", { table = "P01", angle = 1.0, power = 0.5, spin = 0 })
run(20)
cue = cueProp()
check("r29 pool client: not this player's turn: the screen's aim does not move the other's cue", cue and math.abs(cue.pos.x - ex) < 1e-4)

-- ============================================================================================ the cameras
local active = cams.active
page:emit("camera", { mode = "next" })
run(50)
c = cams[cams.active]
local s1 = P1.seats[1]
check("r29 pool client: V: the next view (from across the table) blends in", cams.active ~= active and pageSent("camera").mode == "dealer" and
    c.fov == 60 and math.abs(c.pos.z - (P1.z + K.felt + 1.55)) < 1e-6 and
    math.sqrt((c.pos.x - s1.x) ^ 2 + (c.pos.y - s1.y) ^ 2) > 2.5, { pageSent("camera"), c.fov })
page:emit("camera", { mode = "seat" })
run(50)
c = cams[cams.active]
check("r29 pool client: the seat view: high over the player's shoulder, looking down at the felt",
    c.fov == 62 and math.abs(c.pos.z - (P1.z + K.felt + 1.85)) < 1e-6 and math.abs(c.look.z - (P1.z + K.felt)) < 1e-6, c.fov)

-- ============================================================================================ the game over, standing up
server("cp_games:state", S["pool game over (conceded)"].state)
run(500)
check("r29 pool client: the game over: no cue, the balls stay", cueProp() == nil and ballsOn() >= 1)
mark = #sent
page:emit("leave", {})
check("r29 pool client: Backspace puts the cue down (asks to leave)", lastSent("cp_games:leave", mark) ~= nil)
server("cp_games:left", { why = "left the table", chips = 10000 })
run(100)
check("r29 pool client: put down: the player's own view comes back, movement is free", camLog[#camLog]:find("deactivate") ~= nil and
    not blocks.Movement and page.focus[1] == false)
-- a late view of a shot well under way: the balls start where the shot is now
local late = copy(vRoll)
late.seq = 999
late.pool.shot.elapsed = 3000
late.pool.shot.id = 77
local tLate = H.now - 3000
server("cp_games:state", late)
run(16)
local p0 = ballProp(0)
local lx0, ly0 = Pl.at(late.pool.shot, 0, (H.now - tLate) / 1000)
local wx0, wy0 = CC.world(P1, lx0, ly0, 0)
local nBall0 = 0
for _, pp in pairs(props) do if pp.model == D.models.pool_ball_0 then nBall0 = nBall0 + 1 end end
check("r29 pool client: a view that arrives 3 s into a shot starts the replay 3 s in", p0 and
    math.sqrt((p0.pos.x - wx0) ^ 2 + (p0.pos.y - wy0) ^ 2) < 0.05,
    p0 and ("%.3f m off; %d cue ball prop(s); moved %d times; %d ms since the shot's start; made %s ms ago; at %.3f %.3f, want %.3f %.3f"):format(
        math.sqrt((p0.pos.x - wx0) ^ 2 + (p0.pos.y - wy0) ^ 2), nBall0, p0.moves, H.now - tLate, tostring(p0.born and (H.now - p0.born)),
        p0.pos.x, p0.pos.y, wx0, wy0))
-- walking away: the table's props go
ME = { x = P1.x + 200, y = P1.y, z = P1.z }
run(800)
local left = 0
for _ in pairs(props) do left = left + 1 end
check("r29 pool client: walking away forgets the table: no props left", left == 0, left)
check("r29 pool client: the replays were logged", H.find("pool: P01 shot #%d+ %(%d+%.%d s%) replayed from %d+ ms in") ~= nil)
check("r29 pool client: the client logged no errors", errors() == 0, H.find("ERROR") and H.logs[H.find("ERROR")])
return results
end
return T
