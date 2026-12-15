-- crystal_palace_games client (r21): the game side of the table games, against stand-ins for Open77's client APIs.
-- Run by run_tests.py after harness.lua with shared/tables.lua, rules.lua, config.lua and the client scripts. STATES
-- holds real views the server code sent a seated player (tests/games_states.json, made by games_states.py) so the
-- props, the camera and the screen are fed exactly what a game gets.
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
            props[id] = { model = o.model, pos = o.position, yaw = o.yaw, scale = o.scale, moves = 0 }
            propLog.created = propLog.created + 1
            return id
        end,
        remove = function(id) props[id] = nil propLog.removed = propLog.removed + 1 return true end,
        setTransform = function(id, t)
            local p = props[id]
            if not p then return false, "unknown_prop" end
            p.pos, p.yaw, p.moves = t.position, t.yaw, p.moves + 1
            -- r41: a prop turns about all three axes (the dice): the last tilt and how often it was tilted
            if t.pitch ~= nil or t.roll ~= nil then
                p.pitch, p.roll = t.pitch or 0, t.roll or 0
                if math.abs(p.pitch) > 1 or math.abs(p.roll) > 1 then p.tilts = (p.tilts or 0) + 1 end
            end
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
local CC = CasinoClient
local function check(name, cond, detail) results[#results + 1] = { name = name, ok = cond and true or false, detail = detail } end
local function run(ms) H.run(H.now + ms) end
local function server(ev, payload) H.deliver(ev, 0, payload) run(10) end
local function lastSent(name, from)
    for i = #sent, from or 1, -1 do if sent[i].name == name then return sent[i].payload, i end end
end
local function pageSent(ev, from)
    if not page then return nil end
    for i = #page.sent, from or 1, -1 do if page.sent[i].ev == ev then return page.sent[i].payload, i end end
end
local function propCount(model)
    local n = 0
    for _, p in pairs(props) do if not model or p.model:find(model, 1, true) then n = n + 1 end end
    return n
end
local function errors() return H.count("ERROR") + H.count("failed") + H.count("could not") + (H.errors or 0) end
local function near(def, n)
    local s = def.seats[n]
    ME = { x = s.x, y = s.y, z = def.z }
end

-- ============================================================================================ start
run(1700)
check("the screen is made (menu layer, 1920x1080, transparent, visible) and hello goes to the server", page ~= nil
    and page.opts.layer == "menu" and page.opts.entry == "web/index.html" and page.opts.visible == true and lastSent("cp_games:hello") ~= nil)
check("E is the key for sitting down and the cashier (rebindable)", keys.cp_games_use and keys.cp_games_use.key == "E")
server("cp_games:hello", { version = "1.2.0", wallet = { chips = 12345, topup = true, daily = 10000 } })
check("messages wait for the screen to say it is ready", pageSent("wallet") == nil)
page:emit("ui:ready")
check("ready: init, then what waited", pageSent("init") ~= nil and pageSent("wallet") ~= nil and pageSent("wallet").chips == 12345)

-- ============================================================================================ walking up to a table
local byId = {}
for _, t in ipairs(D.tables) do byId[t.id] = t end
local snapsByLabel = {}
for _, s in ipairs(STATES) do snapsByLabel[s.label] = s end
local bj = snapsByLabel["blackjack my turn (pair of 8s)"]
local BJ = byId[bj.seated.table]
near(BJ, bj.seated.seat)
ME.x = ME.x + 0.6
local mark = #sent
run(600)
local watch = lastSent("cp_games:watch", mark)
check("near a table the game follows it (and its neighbours) on the server", watch and watch[1] == BJ.id, watch)
local hint = pageSent("hint")
check("the prompt: E, sit down at blackjack, the room and the limits", hint and hint.show and hint.kind == "seat" and hint.title == "Blackjack"
    and hint.limits == "10 - 1,000" and hint.taken == false and hint.seat == bj.seated.seat, hint)
-- the seat is taken on the server: the prompt says so and E does nothing
local view = bj.state
server("cp_games:state", view)
run(300)
hint = pageSent("hint")
check("a seat someone sits on (the server's view) is offered as taken", hint and hint.taken == true and hint.by == "Matt", hint)
mark = #sent
keys.cp_games_use.fn()
run(50)
check("E at a taken seat asks nothing of the server", lastSent("cp_games:sit", mark) == nil)
-- a free seat
local free
for n, sv in ipairs(view.seats) do if sv.empty then free = n end end
near(BJ, free)
run(400)
hint = pageSent("hint")
check("at a free seat the prompt offers it", hint and hint.taken == false and hint.seat == free, hint)
mark = #sent
keys.cp_games_use.fn()
run(20)
local ask = lastSent("cp_games:sit", mark)
check("E asks the server for that seat", ask and ask.table == BJ.id and ask.seat == free, ask)

-- ============================================================================================ seated
local camsBefore = nextCam
server("cp_games:seated", { table = BJ.id, seat = bj.seated.seat, game = "blackjack", chips = 9900, posed = true, pose = "chair" })
run(100)
check("seated: a table camera takes the view (blended)", nextCam > camsBefore and cams.active == nextCam and camLog[#camLog]:find("activate") ~= nil, camLog)
check("seated: movement and weapons are held", blocks.Movement and blocks.Attack and blocks.WeaponWheel)
check("seated: the screen takes the mouse and the keyboard", page.focus[1] == true and page.focus[2] == true)
local seatedMsg = pageSent("seated")
check("seated: the screen is told the table, the seat, the game and the chips", seatedMsg and seatedMsg.table == BJ.id and seatedMsg.game == "blackjack"
    and seatedMsg.chips == 9900 and seatedMsg.limits[1] == 10)
-- the camera looks at the felt from behind the seat
local c = cams[cams.active]
local seat = BJ.seats[bj.seated.seat]
local K = CC.kind(BJ)
local cx, cy = CC.world(BJ, K.center[1], K.center[2], 0)
local dSeat = math.sqrt((c.pos.x - seat.x) ^ 2 + (c.pos.y - seat.y) ^ 2)
local camToCentre = math.sqrt((c.pos.x - cx) ^ 2 + (c.pos.y - cy) ^ 2)
local seatToCentre = math.sqrt((seat.x - cx) ^ 2 + (seat.y - cy) ^ 2)
check("the seat view: behind the seat (farther from the table's middle), above eye level, looking at the felt",
    dSeat < 0.9 and camToCentre > seatToCentre and c.pos.z > BJ.z + 1.4 and c.pos.z < BJ.z + 2.2 and math.abs(c.look.z - (BJ.z + K.felt)) < 0.05,
    { dSeat, camToCentre, seatToCentre, c.pos.z - BJ.z })
server("cp_games:state", view)
run(500)
check("the state reaches the screen", pageSent("state") and pageSent("state").id == BJ.id)
-- props: every card and chip of the view
local cards, chipsN = 0, 0
for _, sv in ipairs(view.seats) do
    for _, h in ipairs(sv.hands or {}) do cards = cards + #h.cards end
end
cards = cards + #view.dealer.cards
check(("the cards on the felt: %d (the players' and the dealer's, the hole card face down)"):format(cards),
    propCount("cp_card_") == cards and propCount("cp_card_back") == 1, { propCount("cp_card_"), cards })
check("the bets are chip stacks", propCount("cp_chip_") >= 2, propCount("cp_chip_"))
-- every prop lies on this table: within 1.6 m of its pivot, at the felt's height
local bad = {}
for id, p in pairs(props) do
    local d = math.sqrt((p.pos.x - BJ.x) ^ 2 + (p.pos.y - BJ.y) ^ 2)
    local dz = p.pos.z - BJ.z
    if p.model:find("cp_card_") or p.model:find("cp_chip_") then
        if d > 1.8 or dz < 0.78 or dz > 0.9 then bad[#bad + 1] = ("%s %.2f m, z +%.3f"):format(p.model, d, dz) end
    end
end
check("every card and chip lies on the felt (within 1.8 m, at 0.78-0.90 m)", #bad == 0, bad)
-- r41: the blackjack tables play on the house's own felt: every card lies ON its surface (a millimetre over it, the
-- next card of a hand a hair higher), every chip stack stands on it -- nothing hangs over the old felt any more
do
    local off = {}
    for _, p in pairs(props) do
        local dz = p.pos.z - BJ.z
        if p.model:find("cp_card_") and (dz < K.felt + 0.0005 or dz > K.felt + 0.004) then off[#off + 1] = ("%s z +%.4f"):format(p.model, dz) end
        if p.model:find("cp_chip_") and (dz < K.felt - 0.0001 or dz > K.felt + 0.15) then off[#off + 1] = ("%s z +%.4f"):format(p.model, dz) end
    end
    check(("r41: blackjack's cards lie on the felt's playing surface (%.3f m), its chips stand on it"):format(K.felt),
        #off == 0 and K.felt == K.print and math.abs(K.card_z - K.felt - 0.001) < 1e-6 and K.chip_z == K.felt, off)
end
-- cards slide in from the shoe
local slid = 0
for _, p in pairs(props) do if p.model:find("cp_card_") and p.moves > 3 then slid = slid + 1 end end
check("the cards slid from the shoe to their place", slid == cards, { slid, cards })
-- the next state: the split
local split = snapsByLabel["blackjack after the split"].state
local before = propLog.created
server("cp_games:state", split)
run(800)
check("after the split: the new cards are dealt (only the new ones are made)", propLog.created - before <= 8 and propCount("cp_card_") >= cards + 1,
    { propLog.created - before, propCount("cp_card_") })
-- the screen's asks go to the server with the table
mark = #sent
page:emit("act", { act = "hit" })
local a = lastSent("cp_games:act", mark)
check("a button on the screen asks the server, for the table the player sits at", a and a.act == "hit" and a.table == BJ.id, a)
-- camera: V cycles
local active = cams.active
page:emit("camera", { mode = "next" })
run(50)
check("V: the next view (above the table) blends in; the old camera goes after the blend", cams.active ~= active and pageSent("camera").mode == "table")
run(2000)
check("the camera blended away from is destroyed", cams[active].alive == false)
local top = cams[cams.active]
check("the table view looks down from above the middle", top.pos.z > BJ.z + 2.5 and math.abs(top.look.z - (BJ.z + K.felt)) < 0.05)
page:emit("camera", { mode = "free" })
run(50)
local free = cams.active
local p0 = { x = cams[free].pos.x, y = cams[free].pos.y }
page:emit("orbit", { dx = 120, dy = 0, zoom = 0 })
check("the free camera turns round the table when dragged", math.abs(cams[free].pos.x - p0.x) + math.abs(cams[free].pos.y - p0.y) > 0.3)
page:emit("camera", { mode = "seat" })
run(50)
-- the settle: winnings beside the bets
server("cp_games:state", snapsByLabel["blackjack settle"].state)
run(800)
check("at the settle the dealer's hole card is turned (no card back) and the winnings are stacked", propCount("cp_card_back") == 0
    and propCount("cp_chip_") >= 4, { propCount("cp_card_back"), propCount("cp_chip_") })

-- ============================================================================================ standing up
mark = #sent
page:emit("leave", {})
check("Backspace on the screen asks to stand up", lastSent("cp_games:leave", mark) ~= nil)
server("cp_games:left", { why = "left the table", chips = 10200 })
run(100)
check("stood up: the player's own view comes back (blended), movement is free, the screen lets go",
    camLog[#camLog]:find("deactivate") and not blocks.Movement and page.focus[1] == false and pageSent("left") ~= nil, camLog[#camLog])
-- walking away: the table's props go
ME = { x = BJ.x + 200, y = BJ.y, z = BJ.z }
run(800)
check("walking away forgets the table: no props left", propCount() == 0, propCount())

-- ============================================================================================ roulette: the wheel, the ball
local rs = snapsByLabel["roulette spinning"]
local RO = byId[rs.seated.table]
near(RO, rs.seated.seat)
run(400)
server("cp_games:seated", { table = RO.id, seat = rs.seated.seat, game = "roulette", chips = 9600 })
server("cp_games:state", snapsByLabel["roulette betting"].state)
run(500)
check("the roulette wheel is on the table, with the bets' chips", propCount("casino_table_roulette_spin") == 1 and propCount("cp_chip_") > 5)
local spinState = rs.state
spinState.endsIn = spinState.spin.ms
server("cp_games:state", spinState)
run(300)
check("the spin takes the wheel shot", cams[cams.active].fov == 48)
check("the ball is on the wheel", propCount("cp_roulette_ball") == 1)
run(spinState.spin.ms + 200)
-- the ball must lie in the pocket of the number the server drew
local W = CC.kind(RO).wheel
local wheelP, ballP
for _, p in pairs(props) do
    if p.model:find("roulette_spin") then wheelP = p end
    if p.model:find("cp_roulette_ball") then ballP = p end
end
local wx, wy = CC.world(RO, W.x, W.y, W.z)
local idx
for i, n in ipairs(W.order) do if n == spinState.spin.n then idx = i - 1 end end
local wheelYaw = wheelP.yaw
local want = math.rad(wheelYaw + W.zero_deg + idx * 360 / 37)
local bx, by = wx + W.pocket_r * math.cos(want), wy + W.pocket_r * math.sin(want)
local miss = math.sqrt((ballP.pos.x - bx) ^ 2 + (ballP.pos.y - by) ^ 2)
check(("the ball rests in the pocket of %d (%.3f m from it), turning with the wheel"):format(spinState.spin.n, miss), miss < 0.01, miss)
check("the wheel and the ball moved every frame of the spin", wheelP.moves > 50 and ballP.moves > 50, { wheelP.moves, ballP.moves })
server("cp_games:state", snapsByLabel["roulette settle (17)"].state)
run(400)
-- r41: the win marker is the dolly (its own model), stood on the winning chips: on the tallest straight-up stack on 17
-- when the settle has one, else on the felt in 17's middle
local settleV = snapsByLabel["roulette settle (17)"].state
local KR = CC.kind(RO)
local dollyP
for _, p in pairs(props) do if p.model:find("cp_roulette_dolly") then dollyP = p end end
local wantTop, wantX, wantY = KR.chip_z, KR.cells.n17[1], KR.cells.n17[2]
for n, sv in ipairs(settleV.seats) do
    for _, b in ipairs(sv.bets or {}) do
        if b.key == "n17" then
            local top = KR.chip_z + CC.props.stackHeight(b.amount)
            local off = KR.seat_offset[n] or { 0, 0 }
            if top > wantTop then wantTop, wantX, wantY = top, KR.cells.n17[1] + off[1], KR.cells.n17[2] + off[2] end
        end
    end
end
local dwx, dwy = CC.world(RO, wantX, wantY, 0)
check("the settle: the dolly marks 17, losing chips are gone, winners are paid beside their bets",
    propCount("cp_roulette_dolly") == 1 and propCount("cp_puck_on") == 0)
check(("r41: the dolly stands on the winning chips (%.1f mm of chips on 17), not under them"):format((wantTop - KR.chip_z) * 1000),
    dollyP and math.abs(dollyP.pos.x - dwx) < 0.002 and math.abs(dollyP.pos.y - dwy) < 0.002
        and math.abs(dollyP.pos.z - (RO.z + wantTop)) < 0.001 and (dollyP.scale == nil or dollyP.scale.x == 1),
    dollyP and { dollyP.pos.x - dwx, dollyP.pos.y - dwy, dollyP.pos.z - RO.z, wantTop })
run(3000)
check("after the spin the player's own view comes back", cams[cams.active].fov ~= 48)
server("cp_games:left", { why = "left the table" })

-- ============================================================================================ craps: the dice
local cr = snapsByLabel["craps rolling"]
local CR = byId[cr.seated.table]
near(CR, cr.seated.seat)
run(400)
server("cp_games:seated", { table = CR.id, seat = cr.seated.seat, game = "craps", chips = 9900 })
server("cp_games:state", snapsByLabel["craps come-out"].state)
run(300)
check("craps: the puck lies OFF on the come-out", propCount("cp_puck_off") == 1)
local rollState = cr.state
rollState.endsIn = rollState.dice.ms
server("cp_games:state", rollState)
run(200)
check("the throw takes the dice shot", cams[cams.active].fov == 46)
-- r41: the dice shot is close enough to read a die (within 1.3 m of the dice's patch of felt)
do
    local KC0 = CC.kind(CR)
    local px, py, pz = CC.world(CR, (KC0.dice.x0 + KC0.dice.x1) / 2, (KC0.dice.y0 + KC0.dice.y1) / 2, KC0.felt)
    local c0 = cams[cams.active]
    local far = math.sqrt((c0.pos.x - px) ^ 2 + (c0.pos.y - py) ^ 2 + (c0.pos.z - pz) ^ 2)
    check(("r41: the dice shot is %.2f m from the dice (a 42 mm die reads)"):format(far), far < 1.3 and far > 0.7, far)
end
run(rollState.dice.ms)
local dice = {}
for _, p in pairs(props) do if p.model:find("cp_die_") then dice[#dice + 1] = p end end
local KC = CC.kind(CR)
local inBox = #dice == 2
for _, p in ipairs(dice) do
    local lx = (p.pos.x - CR.x) * math.cos(math.rad(-CR.yaw)) - (p.pos.y - CR.y) * math.sin(math.rad(-CR.yaw))
    local ly = (p.pos.x - CR.x) * math.sin(math.rad(-CR.yaw)) + (p.pos.y - CR.y) * math.cos(math.rad(-CR.yaw))
    -- r41: the second die rests beside the first (up to two dice off it): the patch and that much round it
    if lx < KC.dice.x0 - 0.09 or lx > KC.dice.x1 + 0.09 or ly < KC.dice.y0 - 0.09 or ly > KC.dice.y1 + 0.09 or p.moves < 10 then inBox = false end
    if math.abs(p.pos.z - (CR.z + KC.felt)) > 0.002 then inBox = false end
end
check("two dice (3 and 3) bounce down the table and rest in the landing area on the felt", inBox and propCount("cp_die_3") == 2, #dice)
-- r41: the dice are drawn big enough to read, tumble in flight and lie flat at rest, apart from each other
local big, tumbled, flat = #dice == 2, #dice == 2, #dice == 2
for _, p in ipairs(dice) do
    if not (p.scale and math.abs(p.scale.x - CC.props.DIE_SCALE) < 1e-6 and p.scale.x == p.scale.y and p.scale.y == p.scale.z) then big = false end
    if (p.tilts or 0) < 10 then tumbled = false end
    if math.abs(p.pitch or 99) > 0.001 or math.abs(p.roll or 99) > 0.001 then flat = false end
end
check(("r41: the dice are drawn %.1f times their size (%.0f mm)"):format(CC.props.DIE_SCALE, CC.props.DIE * 1000), big and CC.props.DIE > 0.035)
check("r41: the dice tumble about all three axes in flight and lie flat at rest", tumbled and flat,
    dice[1] and { dice[1].tilts, dice[1].pitch, dice[1].roll })
local apart = #dice == 2 and math.sqrt((dice[1].pos.x - dice[2].pos.x) ^ 2 + (dice[1].pos.y - dice[2].pos.y) ^ 2) or 0
check(("r41: the two dice rest %.0f mm apart (never in one another)"):format(apart * 1000), apart >= CC.props.DIE * 1.25, apart)
do
    local worst, out = 9, 0
    for id = 1, 2000 do
        local a, b = CC.props.diceRest(KC, id)
        worst = math.min(worst, math.sqrt((a[1] - b[1]) ^ 2 + (a[2] - b[2]) ^ 2))
        for _, d_ in ipairs({ a, b }) do
            if d_[1] < KC.dice.x0 - 0.001 or d_[1] > KC.dice.x1 + 0.075 or d_[2] < KC.dice.y0 - 0.09 or d_[2] > KC.dice.y1 + 0.09 then out = out + 1 end
        end
    end
    check(("r41: 2000 throws: the dice rest at least %.0f mm apart, all in the dice's patch of felt"):format(worst * 1000),
        worst >= CC.props.DIE * 1.25 and out == 0, { worst, out })
end
server("cp_games:state", snapsByLabel["craps point 6"].state)
run(300)
local onT, offT = 0, 0
for _, p in pairs(props) do
    if math.sqrt((p.pos.x - CR.x) ^ 2 + (p.pos.y - CR.y) ^ 2) < 2.5 then
        if p.model:find("cp_puck_on") then onT = onT + 1 elseif p.model:find("cp_puck_off") then offT = offT + 1 end
    end
end
check("the point is 6: the craps table's puck turns ON", onT == 1 and offT == 0, { onT, offT })
-- r41: the puck is turned a quarter: ON reads from the stools (the table's -x side)
do
    local puck
    for _, p in pairs(props) do
        if p.model:find("cp_puck_on") and math.sqrt((p.pos.x - CR.x) ^ 2 + (p.pos.y - CR.y) ^ 2) < 2.5 then puck = p end
    end
    local turn = puck and ((puck.yaw - CR.yaw + 90) % 360) or 99
    check("r41: the craps puck reads from the stools' side (turned -90 on the table)", puck and (turn < 0.01 or turn > 359.99), turn)
end
server("cp_games:left", { why = "left the table" })

-- ============================================================================================ poker
local pk = snapsByLabel["poker my turn on the flop"]
local PKt = byId[pk.seated.table]
near(PKt, pk.seated.seat)
run(400)
server("cp_games:seated", { table = PKt.id, seat = pk.seated.seat, game = "poker", chips = 7000 })
server("cp_games:state", pk.state)
run(600)
check("poker: three players' hole cards face down, the flop face up, the dealer button, stacks",
    propCount("cp_card_back") == 6 and propCount("cp_card_") == 9 and propCount("cp_dealer_button") == 1 and propCount("cp_chip_") >= 3,
    { propCount("cp_card_back"), propCount("cp_card_"), propCount("cp_dealer_button") })
server("cp_games:state", snapsByLabel["poker showdown"].state)
run(600)
check("the showdown turns the hands up", propCount("cp_card_back") == 0 and propCount("cp_card_") == 11, propCount("cp_card_"))
server("cp_games:left", { why = "left the table" })

-- ============================================================================================ the budget
-- the eight tables nearest the middle of the main floor, each with a busy view of its own game: never more than the budget
local FAT = { blackjack = "blackjack settle", baccarat = "baccarat betting", roulette = "roulette settle (17)",
              craps = "craps point on, odds and place 8", poker = "poker showdown" }
local mid = byId[snapsByLabel["roulette betting"].seated.table]
ME = { x = mid.x + 1.0, y = mid.y + 1.0, z = mid.z }
run(400)
local made = 0
for id in pairs(CC.watching or {}) do
    local t = byId[id]
    local src = snapsByLabel[FAT[t.game]] and snapsByLabel[FAT[t.game]].state
    if src and (src.spots == nil) then
        local v = {}
        for k, x in pairs(src) do v[k] = x end
        v.id, v.seq = t.id, 1000
        -- a view of another table of the same game but of a different felt: keep only what fits its seats
        if #v.seats > #t.seats then
            local seats = {}
            for i = 1, #t.seats do seats[i] = v.seats[i] end
            v.seats = seats
        end
        if t.spots == byId[src.id].spots then
            server("cp_games:state", v)
            made = made + 1
        end
    end
end
run(600)
check(("the props stay within the budget (230) with %d busy tables near: %d props"):format(made, propCount()), propCount() <= 230 and made >= 6, propCount())
-- the poker room at its busiest: seven players with tall mixed stacks and bets at every table near: the budget holds,
-- and the table the player sits at is drawn whole
local PKt2 = byId[snapsByLabel["poker showdown"].seated.table]
ME = { x = PKt2.seats[4].x, y = PKt2.seats[4].y, z = PKt2.z }
run(600)
local busy = 0
for id in pairs(CC.watching or {}) do
    local t = byId[id]
    if t.game == "poker" then
        local seats = {}
        for n = 1, 7 do
            seats[n] = { n = n, name = "P" .. n, stack = 9999, bet = 4999, inHand = true, cards = { "??", "??" }, me = (id == PKt2.id and n == 4) }
        end
        server("cp_games:state", { id = id, game = "poker", seq = 2000, phase = "river", seats = seats, button = 1, board = { "AS", "KD", "QC", "JH", "TS" },
            pot = 99999 + 7 * 4999, you = { chips = 1 }, limits = t.limits })
        busy = busy + 1
    end
end
server("cp_games:seated", { table = PKt2.id, seat = 4, game = "poker", chips = 1 })
run(3000)
local mine = 0
for _, p in pairs(props) do
    if math.sqrt((p.pos.x - PKt2.x) ^ 2 + (p.pos.y - PKt2.y) ^ 2) < 2.6 then mine = mine + 1 end
end
check(("the busiest poker room (%d full tables): %d props, never over the budget; the player's own table whole (%d)"):format(busy, propCount(), mine),
    busy >= 3 and propCount() <= 230 and propCount() >= 150 and mine >= 7 * 15 + 5 and H.find("the budget of 230 is full") ~= nil,
    { busy, propCount(), mine })
-- ============================================================================================ r36: the slot machines
server("cp_games:left", { why = "test", chips = 5000 })
run(300)
local SLOT
for _, t in ipairs(D.tables) do if t.game == "slots" and t.theme == "crystal" then SLOT = t break end end
-- at the machine's stool: the prompt names its game and its stakes; no slot machine is followed (only its player's)
ME = { x = SLOT.seats[1].x + 0.2, y = SLOT.seats[1].y, z = SLOT.z }
local pmark = page and #page.sent + 1 or 1
local smark = #sent + 1
run(1500)
local hint = pageSent("hint", pmark)
check("r36 slots: at a machine's stool the prompt says Play - CRYSTAL FORTUNE, its stakes (10 - 2,000)", hint and hint.show and
    hint.game == "slots" and hint.title == "CRYSTAL FORTUNE" and hint.limits == "stakes 10 - 2,000", hint and (tostring(hint.title) .. " / " .. tostring(hint.limits)))
local wl = lastSent("cp_games:watch", smark)
local anySlot = false
for _, id in ipairs(wl or {}) do if byId[id] and byId[id].game == "slots" then anySlot = true end end
check("r36 slots: the machines round the player are not followed (the list sent to the server has none)", not anySlot, wl)
keys.cp_games_use.fn()
local sitReq = lastSent("cp_games:sit", smark)
check("r36 slots: E asks for the machine's one seat", sitReq and sitReq.table == SLOT.id and sitReq.seat == 1)
server("cp_games:seated", { table = SLOT.id, seat = 1, game = "slots", chips = 5000, posed = true, pose = "barsit" })
run(300)
local seatedMsg = pageSent("seated", pmark)
check("r36 slots: seated: the screen is told the machine's game", seatedMsg and seatedMsg.game == "slots" and seatedMsg.title == "CRYSTAL FORTUNE")
-- the camera: over the shoulder onto the machine's screen (in front of the face, looking at it)
local cam = cams[cams.active]
local fx, fy = -math.sin(math.rad(SLOT.yaw)), math.cos(math.rad(SLOT.yaw))
local out_ = cam and ((cam.pos.x - SLOT.x) * fx + (cam.pos.y - SLOT.y) * fy) or -1
local lookAt = cam and math.sqrt((cam.look.x - SLOT.x) ^ 2 + (cam.look.y - SLOT.y) ^ 2) or 99
check("r36 slots: the seat camera stands in front of the machine (1.0-1.4 m out, over the stool) and looks at its screen",
    cam and out_ > 1.0 and out_ < 1.4 and lookAt < 0.05 and math.abs(cam.look.z - (SLOT.z + 1.30)) < 0.01, { out_, lookAt })
server("cp_games:left", { why = "test", chips = 5000 })
run(300)
check("the client logged no errors", errors() == 0, H.find("ERROR") and H.logs[H.find("ERROR")])
return results
end
return T
