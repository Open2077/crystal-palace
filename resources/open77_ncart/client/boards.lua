-- open77_ncart (client): the stations' departure boards show the trains' times (1.2.0).
--
-- The owner (2026-12-28): "ncart station screens dont work right either they arent displaying the arrival and departure
-- correctly". The game's own NCART timetables count down on a clock of their own, never these trains'. The world package
-- open77_ncart_city puts them away and hangs one board in each station's hall instead (two in Rancho Coronado and Little
-- China Megabuilding, which have two ways in): a thing, not a screen, with real windows; behind them this game puts strips
-- of numerals -- props, as the trains are -- so any game that shows the trains shows their times.
--
-- A board has two rows: one a line and direction that calls there, or -- a station with one of them only -- its next two
-- trains (B.rows, the same rows as tools/boards/board_models.py prints on the board; the tests compare them). A row says
-- what the time is, and the time (minutes and seconds):
--   NEXT TRAIN IN   until the row's train stands here
--   ARRIVING IN     the same, its last ARRIVE_S
--   LEAVES IN       it stands here with its doors open: until it leaves
--   DOORS CLOSING   its doors are closing (CC.doorsClose before it leaves)
-- from the timetable on the server's clock (shared/timetable.lua, client/clock.lua): the very numbers the trains are drawn
-- from.
--
-- How: a digit's window shows one of the two cells of one of five strips (0 1, 2 3, 4 5, 6 7, 8 9), a state's window one of
-- two strips' two. The strip a window shows next waits behind the board's dark plate, made before it is needed: a change
-- is two moves in one frame. Only the boards of the nearest station within BOARD_R are live; their strips go along to the
-- next station's, and away while the player rides a train or is far from every station.
--
-- Nothing here without that package on the server (the server says so with its clock: client/clock.lua's C.boards), nor
-- with config boards = false.
-- Logged as "[open77_ncart] boards: ...": the start line, a station's boards coming alive (what they show, on which clock,
-- how many strips), going in, a strip refused (once a minute); /ncart_boards prints what each board shows now.
local VERSION = "1.2.1"
local CC = Ncart and Ncart.city
local BL = Ncart and Ncart.boardData
local CLK = Ncart and Ncart.clock
local CFG = (Ncart and Ncart.config) or {}
local PR = type(Open77) == "table" and Open77.props or nil
local EPOCH = (Ncart and Ncart.data and Ncart.data.epoch) or 1790000000

local BOARD_R = 45.0               -- a station's boards are live while one of them is this close (height counts double)
local OFF_R = 55.0                 -- ... and until it is this far
local ARRIVE_S = 25.0              -- "arriving" from this long before a train stands
local STATES = { "NEXT TRAIN IN", "ARRIVING IN", "LEAVES IN", "DOORS CLOSING" }
local STEP_MS, IDLE_MS, LOOK_MS = 100, 500, 400
local BACK_OFF_MS = 10000          -- a strip refused: no more asked for this long

local B = { station = nil, live = {}, pool = {}, made = 0, moves = 0, refused = 0, lives = 0 }     -- live: { { b, windows }, ... }
Ncart = Ncart or {}
Ncart.boards = B

local function log(fmt, ...)
    local ok, line = pcall(string.format, fmt, ...)
    print("[open77_ncart] boards: " .. (ok and line or tostring(fmt)))
end
local function nowMs() return math.floor(tonumber(GetGameTimer()) or 0) end
local note = {}
local function once(key, fmt, ...)
    local t = nowMs()
    if note[key] == nil or t - note[key] >= 60000 then note[key] = t log(fmt, ...) end
end

-- ------------------------------------------------------------------ what a row says
--- a station's two rows: { line, stop (the route's stop index), k (0 its next train, 1 the one after), to (where it goes) }
function B.rows(sid)
    local out = {}
    for _, lid in ipairs(CC.order) do
        local ln = CC.lines[lid]
        local n, count = #ln.stops, {}
        for _, s in ipairs(ln.stops) do count[s.st] = (count[s.st] or 0) + 1 end
        for j, s in ipairs(ln.stops) do
            if s.st == sid then
                local to
                if ln.kind == "loop" then to = ln.stops[j % n + 1].st                  -- round and round: the next stop
                else                                                                  -- out and back: the end it is on its way to
                    local i = j
                    repeat i = i % n + 1 until count[ln.stops[i].st] == 1
                    to = ln.stops[i].st
                end
                out[#out + 1] = { line = lid, stop = j, k = 0, to = to }
            end
        end
    end
    if #out == 1 then out[2] = { line = out[1].line, stop = out[1].stop, k = 1, to = out[1].to } end
    return out
end

--- row r at T: the state (1..4: STATES) and the seconds to show (whole, rounded up)
function B.says(r, T)
    local ln = CC.lines[r.line]
    local tr = CC.trainAt(r.line, T)
    local up = function(s) return math.max(0, math.ceil(s - 1e-3)) end
    local w
    if tr.state == "dwell" and tr.stop == r.stop then
        if r.k == 0 then return tr.doors and 3 or 4, up(tr.left) end
        w = ln.period - CC.sinceStart(ln, ln.windows[r.stop], T)
    else
        w = CC.nextDwell(r.line, r.stop, T, false) - T + (r.k == 1 and ln.period or 0.0)
    end
    return w <= ARRIVE_S and 2 or 1, up(w)
end

-- ------------------------------------------------------------------ the strips
--- a point of a board's own frame (u to a reader's right, y out of the wall, z up; metres at size 1) in the world
local function at(b, u, y, z)
    local m = b.m
    if not m then                                            -- Qz(yaw) Qx(pitch) Qy(roll), as the props turn
        local cy, sy = math.cos(math.rad(b.yaw)), math.sin(math.rad(b.yaw))
        local cp, sp = math.cos(math.rad(b.pitch)), math.sin(math.rad(b.pitch))
        local cr, sr = math.cos(math.rad(b.roll)), math.sin(math.rad(b.roll))
        m = { cy * cr - sy * sp * sr, -sy * cp, cy * sr + sy * sp * cr,
              sy * cr + cy * sp * sr, cy * cp, sy * sr - cy * sp * cr,
              -cp * sr, sp, cp * cr }
        b.m = m
    end
    local x, k = -u, b.k or 1.0
    return { x = b.x + k * (m[1] * x + m[2] * y + m[3] * z), y = b.y + k * (m[4] * x + m[5] * y + m[6] * z),
             z = b.z + k * (m[7] * x + m[8] * y + m[9] * z) }
end
B.at = at

--- a strip behind the dark plate of board b (nobody sees it)
local function parked(b) return at(b, 0.0, BL.y.park, -BL.pitch * 0.5) end

local function put(id, b, p)
    B.moves = B.moves + 1
    local ok, done, why = pcall(PR.setTransform, id, { position = p, yaw = b.yaw, pitch = b.pitch, roll = b.roll })
    if not ok or done == false then once("move", "a strip could not be moved: %s", tostring(ok and why or done)) end
end

local function modelOf(key) return type(key) == "number" and BL.strips[key] or BL.states[key] end
local function poolOf(b, key)
    local name = tostring(key) .. "@" .. tostring(b.k or 1)
    local q = B.pool[name]
    if not q then q = {} B.pool[name] = q end
    return q
end

--- a strip of a kind behind board b's plate: one that waits, else a new one
local function take(b, key)
    local q = poolOf(b, key)
    if #q > 0 then
        local id = table.remove(q)
        put(id, b, parked(b))
        return id
    end
    if B.backOff and nowMs() < B.backOff then return nil end
    local k = b.k or 1.0
    local ok, id, why = pcall(PR.create, { model = modelOf(key), position = parked(b), yaw = b.yaw, pitch = b.pitch, roll = b.roll,
                                           scale = k ~= 1 and { x = k, y = k, z = k } or nil, collision = false })
    if not ok or not id then
        B.refused = B.refused + 1
        B.backOff = nowMs() + BACK_OFF_MS
        once("refused", "a strip (%s) was refused: %s; no more asked for %d s", tostring(key), tostring(ok and why or id), BACK_OFF_MS // 1000)
        return nil
    end
    B.made = B.made + 1
    return id
end

local function giveBack(b, key, id)
    if not id then return end
    put(id, b, parked(b))
    local q = poolOf(b, key)
    q[#q + 1] = id
end

--- the strip a window's value is on, and its cell there (0 or 1: the second over the first)
local function keyOf(w, v)
    if w.what == "state" then return v < 2 and "a" or "b", v % 2 end
    return v // 2 * 2, v % 2
end
--- the value a window shows after v, or nil
local function after(w, v)
    if w.what == "state" then return (v + 1) % 4 end
    if w.what == "m10" then return v > 0 and v - 1 or nil end
    return (v - 1) % (w.what == "s10" and 6 or 10)
end

--- the window shows value v
local function show(w, v)
    if w.v == v and w.id then return end
    local b = w.b
    local key, cell = keyOf(w, v)
    if w.key ~= key or not w.id then
        local id = nil
        if w.nid and w.nkey == key then id, w.nid, w.nkey = w.nid, nil, nil else id = take(b, key) end
        local old, oldKey = w.id, w.key
        w.id, w.key = id, id and key or nil
        if id then put(id, b, at(b, w.u, w.y, w.z - cell * w.pitch)) end
        giveBack(b, oldKey, old)
        if not id then w.v = nil return end                    -- (asked again at the next step)
    else
        put(w.id, b, at(b, w.u, w.y, w.z - cell * w.pitch))
    end
    w.v = v
    -- the strip it shows next, behind the plate already
    local nv = after(w, v)
    local nkey = nv and keyOf(w, nv) or nil
    if nkey ~= w.nkey then
        giveBack(b, w.nkey, w.nid)
        w.nid, w.nkey = nil, nil
        if nkey and nkey ~= key then
            w.nid = take(b, nkey)
            w.nkey = w.nid and nkey or nil
        end
    end
end

-- ------------------------------------------------------------------ a station's boards
local function away2(b, px, py, pz) return math.sqrt((px - b.x) ^ 2 + (py - b.y) ^ 2 + (2.0 * (pz - b.z)) ^ 2) end

--- the station with a board nearest (px, py, pz), within BOARD_R -- the live one's within OFF_R
local function stationNear(px, py, pz)
    local best, bd = nil, math.huge
    for _, b in ipairs(BL.boards) do
        local d = away2(b, px, py, pz)
        if d <= (b.st == B.station and OFF_R or BOARD_R) and d < bd then best, bd = b.st, d end
    end
    return best, bd
end

local function boardOut(b)
    local ws = {}
    for i = 1, 2 do
        ws[#ws + 1] = { b = b, row = i, what = "state", u = BL.stateU, y = BL.y.state, z = BL.rowZ[i] + BL.stateDz, pitch = BL.spitch }
        for _, dg in ipairs({ "m10", "m1", "s10", "s1" }) do
            ws[#ws + 1] = { b = b, row = i, what = dg, u = BL.digitU[dg], y = BL.y.digit, z = BL.rowZ[i], pitch = BL.pitch }
        end
    end
    B.live[#B.live + 1] = { b = b, windows = ws }
end

local function boardsIn(why, forget)
    local n, boards = 0, #B.live
    for _, l in ipairs(B.live) do
        for _, w in ipairs(l.windows) do
            if w.id then n = n + 1 giveBack(l.b, w.key, w.id) end
            if w.nid then n = n + 1 giveBack(l.b, w.nkey, w.nid) end
        end
    end
    B.live = {}
    if B.station then
        log("%s's board%s stop%s (%s): %d strip(s) %s", CC.stations[B.station].name, boards == 1 and "" or "s", boards == 1 and "s" or "",
            tostring(why), n, forget and "removed" or "kept for the next station")
    end
    B.station, B.rowsNow = nil, nil
    if forget then
        for _, q in pairs(B.pool) do for _, id in ipairs(q) do pcall(PR.remove, id) end end
        B.pool = {}
    end
end

local function mmss(s) return ("%02d:%02d"):format(s // 60, s % 60) end

--- one step near the stations: px, py, pz the player, T the timetable's time, server: on the server's clock. True while live
function B.step(px, py, pz, T, server)
    local t = nowMs()
    if not B.looked or t - B.looked >= LOOK_MS or t < B.looked then
        B.looked = t
        local sid = stationNear(px, py, pz)
        if sid ~= B.station then
            if B.station then boardsIn(sid and "the player moved on" or "the player left", sid == nil) end
            if sid then
                B.station, B.lives, B.told, B.rowsNow = sid, B.lives + 1, nil, B.rows(sid)
                local sizes = {}
                for _, b in ipairs(BL.boards) do if b.st == sid then sizes["@" .. tostring(b.k or 1)] = true boardOut(b) end end
                for name, q in pairs(B.pool) do                  -- (strips of a size this station's boards have not)
                    if not sizes[name:match("@.*$")] then for _, id in ipairs(q) do pcall(PR.remove, id) end B.pool[name] = nil end
                end
            end
        end
    end
    if not B.station then return false end
    local said = {}
    for i, r in ipairs(B.rowsNow) do said[i] = { B.says(r, T) } end
    for _, l in ipairs(B.live) do
        for _, w in ipairs(l.windows) do
            local s = said[w.row]
            local sec = math.min(s[2], 5999)
            show(w, w.what == "state" and s[1] - 1 or w.what == "m10" and sec // 600 or w.what == "m1" and sec // 60 % 10
                or w.what == "s10" and sec % 60 // 10 or sec % 10)
        end
    end
    if not B.told then
        B.told = true
        local parts = {}
        for i, r in ipairs(B.rowsNow) do
            parts[i] = ("%s to %s: %s %s"):format(CC.lines[r.line].name, CC.stations[r.to].name, STATES[said[i][1]], mmss(said[i][2]))
        end
        log("%s: %d board(s) show the trains' times on %s: %s (%d strips made so far)", CC.stations[B.station].name, #B.live,
            server and "the server's clock" or "this game's own clock", table.concat(parts, "; "), B.made)
    end
    return true
end

--- what a live board's windows show, as a reader reads it: { "LEAVES IN 00:14", "NEXT TRAIN IN 15:30" }
function B.shows(i)
    local out = {}
    local ws = B.live[i] and B.live[i].windows or {}
    for row = 1, 2 do
        local v = {}
        for _, w in ipairs(ws) do if w.row == row then v[w.what] = w.id and w.v or nil end end
        out[row] = (v.state and v.m10 and v.m1 and v.s10 and v.s1)
            and ("%s %d%d:%d%d"):format(STATES[v.state + 1], v.m10, v.m1, v.s10, v.s1) or "-"
    end
    return out
end

function B.describe()
    local waiting = 0
    for _, q in pairs(B.pool) do waiting = waiting + #q end
    local t = {}
    for i = 1, #B.live do t[#t + 1] = ("board %d: %s"):format(i, table.concat(B.shows(i), " / ")) end
    return ("%s: %s; live %d time(s), %d strip(s) made, %d waiting, %d moves, %d refused%s"):format(VERSION,
        B.station and ("live at %s (%s)"):format(CC.stations[B.station].name, table.concat(t, "; ")) or "no board near", B.lives, B.made,
        waiting, B.moves, B.refused, B.off and ("; OFF: " .. B.off) or "")
end

--- the player left the stations or rides, or the resource stops
function B.away(why) if B.station or next(B.pool) then boardsIn(why, true) end end

local function here()
    if type(Open77) ~= "table" or type(Open77.character) ~= "table" or type(Open77.character.position) ~= "function" then return nil end
    local ok, x, y, z = pcall(Open77.character.position)
    if ok and type(x) == "table" then return x.x, x.y, x.z end
    if ok and type(x) == "number" then return x, y, z end
    return nil
end

if not CC or not CC.ok then B.off = "no NCART network in this build"
elseif CFG.enabled == false or CFG.boards == false then B.off = "switched off (config)"
elseif type(BL) ~= "table" or type(BL.boards) ~= "table" then B.off = "no boards in this build (shared/boards.lua)"
elseif type(PR) ~= "table" or type(PR.create) ~= "function" or type(PR.setTransform) ~= "function" then
    B.off = "no Open77.props in this game: the boards stay without times"
end
if B.off then log("%s: %s", VERSION, B.off)
else
    log("%s: %d boards at %d stations: they show the trains' times once the server says its world package (open77_ncart_city) runs",
        VERSION, #BL.boards, #CC.stationOrder)
    CreateThread(function()
        Wait(2000)                                               -- (client/trains.lua asks for the server's clock at its start)
        if CLK and CLK.nWanted == 0 then CLK.want("boards", true) end
        while not B.stopped do
            local wait = IDLE_MS
            if CLK and CLK.boards then
                if not B.on then B.on = true log("the server runs the boards' world package: the boards near this player go live") end
                local S = Ncart.client
                if S and S.ride and not S.ride.off then B.away("riding")
                else
                    local px, py, pz = here()
                    if px then
                        local t, server = CLK.nowOrLocal()
                        local ok, live = pcall(B.step, px, py, pz, t - EPOCH, server)
                        if not ok then once("step", "a step failed: %s", tostring(live)) elseif live then wait = STEP_MS end
                    end
                end
            end
            Wait(wait)
        end
    end)
end

AddEventHandler("onResourceStop", function(name)
    if name ~= GetCurrentResourceName() then return end
    B.stopped = true
    if not B.off then B.away("the resource stopped") end
end)

RegisterCommand("ncart_boards", function() log("%s%s", B.off and "" or B.describe(), (not B.off and not (CLK and CLK.boards)) and
    " -- the server has not said that its world package open77_ncart_city runs: no boards here" or "") end, false)
