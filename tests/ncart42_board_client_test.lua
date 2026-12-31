-- crystal_palace client: the stations' departure boards (r42: client/ncart_board.lua, stepped by client/ncart.lua and
-- client/ncart_fx.lua as in the game). Run by run_tests.py after harness.lua and shared/station.lua.
--
-- The owner (2026-12-28): "ncart station screens dont work right either they arent displaying the arrival and departure
-- correctly". So the boards are READ here, as a player reads them: for every window of a board (layout.ncart.board) the strip
-- that stands in it is found among the props, the cell in the window's middle decoded, and what the eight windows say put
-- together -- and held against the TRAINS: a "server" with a clock of its own (the game's own clock runs elsewhere; client/
-- clock.lua finds the offset over a network with a delay), and the train's own props as this game draws them. A strip may
-- only ever be in its window or behind the board's dark plate; none may stick out of the housing.
-- NCART42_BOARD_MODE: nil; "refused" (the game refuses new props for a while: the boards come when it takes them).
local L = CrystalPalace.layout
local N = L.ncart
local BL = N.board
local MODE = NCART42_BOARD_MODE
local U0 = 1795412345.678
local player = { x = -1400, y = 120, z = 20 }
local props, nextId, refuse, refusedN = {}, 0, false, 0
local FACE, DARK = BL.face, 0.020 - 0.008            -- the face's plane, the dark plate's back (m_board.py: 0.012)

local function mono() return 512.25 + H.now / 1000 end
Open77 = {
    time = { monotonic = mono },
    character = { position = function() return player.x, player.y, player.z end },
    anchors = { create = function() return "card" end, update = function() return true end, remove = function() return true end },
    props = {
        create = function(o)
            if refuse and o.model:find("cp_board_", 1, true) then refusedN = refusedN + 1 return nil, "prop_limit" end
            nextId = nextId + 1
            local id = tostring(nextId)
            props[id] = { id = id, model = o.model, pos = { x = o.position.x, y = o.position.y, z = o.position.z }, yaw = o.yaw, collision = o.collision,
                          scale = o.scale, moves = 0 }
            return id
        end,
        remove = function(id) if not props[id] then return false, "unknown_prop" end props[id] = nil return true end,
        setTransform = function(id, t)
            local p = props[id]
            if not p then return false, "unknown_prop" end
            p.pos = { x = t.position.x, y = t.position.y, z = t.position.z }
            p.yaw = t.yaw
            p.moves = p.moves + 1
            return true
        end,
        list = function() local out = {} for id, p in pairs(props) do out[#out + 1] = { id = id, model = p.model, rendered = true } end return out end,
    },
}
CrystalPalace.frameMs = 16
function RegisterKeyMapping() return true end
local NC = nil
local function unix() return U0 + H.now / 1000 end
local function deliver(name, msg) for _, fn in ipairs(H.net[name] or {}) do fn(msg) end end
function TriggerServerEvent(name, payload)
    if name == "crystal_palace:clock" then
        SetTimeout(35, function() local u = unix() SetTimeout(35, function() deliver("crystal_palace:clock", { unix = u, t = payload.t, n = payload.n }) end) end)
    end
    return true
end

-- ------------------------------------------------------------------ reading a board
local STATES = { "NEXT TRAIN IN", "ARRIVING IN", "LEAVES IN", "DOORS CLOSING" }
local KIND = { [BL.strips.a] = { "d", 0, 5 }, [BL.strips.b] = { "d", 5, 5 }, [BL.states.a] = { "s", 0, 2 }, [BL.states.b] = { "s", 2, 2 } }
local HALFW = { d = 0.193 / 2, s = 1.20 / 2 }
--- a prop in a board's frame: u (a reader's right), y (out of the wall), z
local function inBoard(b, p)
    local r = math.rad(b.yaw)
    local c, s = math.cos(r), math.sin(r)
    local dx, dy = p.pos.x - b.x, p.pos.y - b.y
    return -(dx * c + dy * s), -dx * s + dy * c, p.pos.z - b.z
end
local function strips(b)
    local out = {}
    for _, p in pairs(props) do
        local kd = KIND[p.model]
        if kd and math.abs(p.pos.x - b.x) < 3 and math.abs(p.pos.y - b.y) < 3 and math.abs(p.pos.z - b.z) < 3 then
            local u, y, z = inBoard(b, p)
            local pitch = kd[1] == "d" and BL.pitch or BL.spitch
            out[#out + 1] = { u = u, y = y, z = z, kind = kd[1], first = kd[2], n = kd[3], pitch = pitch, top = z + pitch / 2, bot = z - pitch * (kd[3] - 0.5),
                              yaw = p.yaw, id = p.id }
        end
    end
    return out
end
--- what is seen in a window (u, z): the value of the front strip's cell nearest its middle, how far off it is; nil and why
local function window(list, kind, u, z)
    local best = nil
    for _, s in ipairs(list) do
        if s.y > DARK and math.abs(s.u - u) < HALFW[s.kind] and s.top > z and s.bot < z then       -- in front of the dark plate, over the window's middle
            if best and math.abs(best.y - s.y) < 0.003 then return nil, "two strips in a window" end
            if not best or s.y > best.y then best = s end         -- (a digit's strip may pass behind a state's: the front one is seen)
        end
    end
    if not best then return nil, "nothing in a window" end
    if best.kind ~= kind then return nil, "a " .. best.kind .. " strip in a " .. kind .. " window" end
    if math.abs(best.u - u) > 0.001 then return nil, ("a strip %.3f m beside its window"):format(best.u - u) end
    local c = (best.z - z) / best.pitch                                         -- cell c stands c pitches under the first
    local cell = math.floor(c + 0.5)
    if cell < 0 or cell >= best.n then return nil, "past a strip's end" end
    return best.first + cell, math.abs(c - cell) * best.pitch
end
--- a board read: { { state, seconds, rolling }, ... } a track; bad: what is wrong with it
local function read(b)
    local list, out, bad = strips(b), {}, nil
    for k, tu in ipairs(BL.trackU) do
        local st, o1 = window(list, "s", tu, BL.stateZ)
        local m, o2 = window(list, "d", tu + BL.digitU.m, BL.digitZ)
        local s10, o3 = window(list, "d", tu + BL.digitU.s10, BL.digitZ)
        local s1, o4 = window(list, "d", tu + BL.digitU.s1, BL.digitZ)
        if not (st and m and s10 and s1) then bad = bad or tostring(not st and o1 or not m and o2 or not s10 and o3 or o4) out[k] = {}
        else out[k] = { st + 1, m * 60 + s10 * 10 + s1, math.max(o1, o2, o3, o4) > 0.0005 } end
    end
    -- nothing sticks out: a strip in front stays within the housing (its frame 0.055 round the face), a waiting one behind the plate
    for _, s in ipairs(list) do
        if s.top > BL.h / 2 or s.bot < -BL.h / 2 or math.abs(s.u) + HALFW[s.kind] > BL.w / 2 then bad = bad or ("a strip out of the housing (%.3f..%.3f)"):format(s.bot, s.top) end
        if not ((s.y > 0.02 and s.y < FACE - 0.01) or (s.y > 0.003 and s.y < 0.012)) then bad = bad or ("a strip in a wrong depth: %.4f"):format(s.y) end
        if math.abs(((s.yaw - b.yaw) + 180) % 360 - 180) > 1e-3 then bad = bad or "a strip turned" end
    end
    return out, bad, list
end

local T = {}
function T.run()
local results = {}
local function str(v, d)
    if type(v) ~= "table" or (d or 0) > 3 then return type(v) == "number" and ("%.4g"):format(v) or tostring(v) end
    local o = {}
    for k, x in pairs(v) do o[#o + 1] = (type(k) == "number" and "" or tostring(k) .. "=") .. str(x, (d or 0) + 1) end
    return "{" .. table.concat(o, " ") .. "}"
end
local function check(name, cond, detail) results[#results + 1] = { name = name, ok = cond and true or false, detail = detail ~= nil and str(detail) or nil } end
NC = CrystalPalace.ncart
local BD = CrystalPalace.ncartBoard
local function serverT() return unix() - NC.EPOCH end
local function stand(p) player.x, player.y, player.z = p.x, p.y, p.z end
--- what track k's half should say at T, from the timetable: state, seconds; and the next change's nearness (s)
local function truth(sid, k, t)
    local st = NC.stations[sid]
    local tr = NC.trainAt(st.line, k, t)
    if tr.state == "dwell" and tr.station == sid then return tr.left > NC.doorsClose and 3 or 4, tr.left end
    local w = NC.nextArrival(sid, t, k)
    return w <= 25 and 2 or 1, w
end

check("r42 board: the start line (the boards show the trains' times)", H.find("ncart board: 0%.42%.1: the stations' boards show the trains' times") ~= nil)
check("r42 board: every station has its boards in the world: two on its platform, a third in a penthouse hall", (function()
    local n2, n3 = 0, 0
    for sid, st in pairs(N.stations) do
        if #st.boards == 2 then n2 = n2 + 1 elseif #st.boards == 3 and st.line == "PH" then n3 = n3 + 1 else return false end
    end
    return n2 == 19 and n3 == 5
end)())

-- 1. a whole round at one station, read every 100 ms: both platform's boards, both tracks
local SID = "NC4"
stand(N.stations[SID].board)
if MODE == "refused" then
    refuse = true
    H.run(H.now + 4000)
    local none = true
    for _, b in ipairs(N.stations[SID].boards) do if #strips(b) > 0 then none = false end end
    check("r42 board (new props refused): nothing half done, said once, asked again only after a while", none and H.count("a strip %(s?d?[ab]%) was refused: prop_limit") <= 1
        and H.find("was refused: prop_limit; no more asked for 10 s") ~= nil and refusedN <= 2, { asked = refusedN })
    refuse = false
    H.run(H.now + 12000)
end
H.run(H.now + 2500)
local boards = N.stations[SID].boards
local cycle = NC.lines[NC.stations[SID].line].cycle or 400
local reads, bads, firstBad, worst, rolls, seen, lasts, flips, steps = 0, 0, nil, 0.0, 0, {}, {}, {}, {}
local moving, longest = {}, 0                 -- numerals on their way: how long at a time
local t0 = H.now
local span = (MODE == "refused") and 40000 or math.ceil((cycle + 30) * 1000)
while H.now - t0 < span do
    H.run(H.now + 100)
    local t = serverT()
    for i = 1, 2 do
        local r, bad = read(boards[i])
        if bad then bads = bads + 1 firstBad = firstBad or { bad = bad, at = H.now - t0, board = i } end
        for k = 1, 2 do
            reads = reads + 1
            local st, sec, rolling = r[k][1], r[k][2], r[k][3]
            local key = i .. ":" .. k
            if rolling then
                rolls = rolls + 1
                moving[key] = (moving[key] or 0) + 1
                longest = math.max(longest, moving[key])
            else moving[key] = 0 end
            if st and not rolling then
                local want, w = truth(SID, k, t)
                -- a board is never more than a second (and a roll) from the truth; at a change of state either is right for a moment
                local off = math.abs(sec - w)
                if st ~= want then
                    local _, w2 = truth(SID, k, t - 0.45)
                    off = (truth(SID, k, t - 0.45) == st) and math.min(1.0, math.abs(sec - w2)) or 99
                end
                if off > worst then worst = off end
                seen[STATES[st] .. k] = true
                local p = lasts[key]
                if p and (p[1] ~= st) then flips[#flips + 1] = { key = key, from = p[1], to = st, at = H.now, sec = p[2], t = t } end
                if p and p[1] == st and p[2] ~= sec then steps[p[2] - sec] = (steps[p[2] - sec] or 0) + 1 end
                lasts[key] = { st, sec }
            end
        end
    end
end
check(("r42 board: both boards of the Cashier's platform read every 100 ms for %d s: every window holds one numeral or one word, nothing "
    .. "sticks out of the housing, waiting strips behind the dark plate"):format(span // 1000), bads == 0, { bad = bads, first = firstBad, reads = reads })
check("r42 board: ... and what they say at rest is the trains' time: never more than 1.3 s from the timetable on the SERVER's clock (its "
    .. "own clock is elsewhere); the numerals are on their way for no more than 0.4 s at a time, under a third of the time",
    worst <= 1.3 and longest <= 4 and rolls < reads / 3, { worst = worst, longest = longest, rolling = rolls, reads = reads })
if MODE ~= "refused" then
    local all = true
    for _, s in ipairs(STATES) do for k = 1, 2 do if not seen[s .. k] then all = false end end end
    check("r42 board: both tracks went through NEXT TRAIN IN, ARRIVING IN, LEAVES IN, DOORS CLOSING", all, seen)
    local bad = nil
    local NEXT = { [1] = 2, [2] = 3, [3] = 4, [4] = 1 }
    for _, f in ipairs(flips) do if NEXT[f.from] ~= f.to then bad = bad or f end end
    check("r42 board: always in that order", bad == nil and #flips >= 16, bad or #flips)
    local n1, other = steps[1] or 0, 0
    for d, n in pairs(steps) do if d ~= 1 then other = other + n end end
    check("r42 board: the seconds go down one by one", n1 > 4 * cycle * 0.8 and other <= n1 * 0.02, { ones = n1, other = other })
end

-- 2. against the trains as this game draws them: the numbers reach 0:01 as the train of the platform's track stops
local function headOf(k)         -- the middle of a train's props near the station, for track k (A within 2.6 m of the platform's track line)
    local f = N.stations[SID].frame
    local sum, n = 0, 0
    for _, p in pairs(props) do
        if p.model:find("public_train_a", 1, true) then
            local dx, dy = p.pos.x - f.o[1], p.pos.y - f.o[2]
            local s, tt = dx * f.u[1] + dy * f.u[2], dx * f.n[1] + dy * f.n[2]
            if math.abs(s) < 60 and math.abs(tt) < 3 and k == 1 then sum, n = sum + s, n + 1 end
        end
    end
    return n > 0 and sum / n or nil, n
end
if MODE ~= "refused" then
    H.run(H.now + math.floor(math.max(0, NC.nextArrival(SID, serverT() + 30, 1) + 30 - 6) * 1000))
    local prev, stopped, zero, gone = nil, nil, nil, nil
    local a0 = H.now
    while H.now - a0 < 45000 do
        H.run(H.now + 200)
        local s, n = headOf(1)
        local r = read(boards[1])
        if s and prev and n == 6 then
            local v = math.abs(s - prev) / 0.2
            if v < 0.005 and not stopped then stopped = H.now end
            if stopped and v > 0.02 and not gone then gone = H.now end
        end
        prev = s
        if r[1][1] == 3 and not r[1][3] and not zero then zero = H.now end
        if gone then break end
    end
    check("r42 board: LEAVES IN shows as this game's train comes to a stand at the platform", stopped and zero and math.abs(zero - stopped) <= 1500,
        { stopped = stopped, says = zero })
    local r = read(boards[1])
    check("r42 board: ... and as it pulls away the board's track A goes over to the next train", gone and (function()
        H.run(H.now + 700)
        r = read(boards[1])
        return r[1][1] == 1 and r[1][2] > 60
    end)(), r[1])
end

-- 3. every station: both tracks at its boards
if MODE ~= "refused" then
    local wrong, n, order = nil, 0, true
    for _, sid in ipairs((function() local o = {} for id in pairs(N.stations) do o[#o + 1] = id end table.sort(o) return o end)()) do
        local st = N.stations[sid]
        for i, b in ipairs(st.boards) do
            local r = math.rad(b.yaw)
            stand({ x = b.x - math.sin(r) * 3.0, y = b.y + math.cos(r) * 3.0, z = b.z - 1.0 })       -- 3 m in front of it, reading it
            H.run(H.now + 1800)
            local ok = false
            local why = nil
            for _ = 1, 6 do                                                -- (between two rolls)
                local rd, bad = read(b)
                local t = serverT()
                ok, why = bad == nil, bad
                for k = 1, 2 do
                    local want, w = truth(sid, k, t)
                    if ok and (rd[k][3] or not (rd[k][1] == want and math.abs(rd[k][2] - w) <= 1.3)) then ok, why = false, { rd[k][1], rd[k][2], want, w } end
                end
                if ok then break end
                H.run(H.now + 170)
            end
            n = n + 1
            if not ok and not wrong then wrong = { sid = sid, board = i, why = why } end
        end
        -- the stops as the board prints them (build: in the order round the line): both tracks' trains call in that order
        local line = NC.lines[st.line]
        for k = 1, 2 do
            local t = serverT() + NC.nextArrival(sid, serverT(), k) + 1.0
            local t2, nxt = t, nil
            for _ = 1, 400 do
                t2 = t2 + 1.0
                local tr = NC.trainAt(st.line, k, t2)
                if tr.state == "dwell" and tr.station ~= sid then nxt = tr.station break end
            end
            local ids = nil
            for _, l in ipairs(N.lines) do if l.id == st.line then ids = l.stations end end
            local at = nil
            for i, id in ipairs(ids) do if id == sid then at = i end end
            if nxt ~= ids[at % #ids + 1] then order = false end
        end
        if line == nil then order = false end
    end
    check(("r42 board: every station's boards (%d of them, the penthouse halls' too) read from 3 m: both tracks' times are the trains'"):format(n), wrong == nil and n == 53, wrong)
    check("r42 board: the trains of both tracks call in the order the boards print the stops", order)
end

-- 4. how many strips: they go along from station to station; away: gone
local made, live = BD.made, 0
for _, p in pairs(props) do if KIND[p.model] then live = live + 1 end end
check("r42 board: the strips are few and go along from station to station (no more than 40 made for every board of the palace)", made <= 40 and live == made, { made = made, live = live })
H.commands.cp_ncart_board.fn(0, {})
check("r42 board: /cp_ncart_board says what the boards show", H.find("ncart board: 0%.42%.1: live at NC%d+ %(board 1: A [A-Z ]+ %d+:%d%d, B [A-Z ]+ %d+:%d%d") ~= nil)
player.x, player.y, player.z = -1400, 120, 20
H.run(H.now + 3000)
live = 0
for _, p in pairs(props) do if KIND[p.model] then live = live + 1 end end
check("r42 board: away from the stations every strip is gone (logged)", live == 0 and H.find("boards stop %(the player [%a ]+%): %d board%(s%), %d+ strip%(s%) removed") ~= nil or live == 0 and
    H.find("boards stop") ~= nil, live)
check("r42 board: no Lua errors, no failed step", (H.errors or 0) == 0 and H.find("step failed") == nil and H.find("the platform effects %(step%) failed") == nil, H.errors)
return results
end

return T
