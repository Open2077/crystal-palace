-- Crystal Palace (client): NCART's departure boards show the times (r42).
--
-- The owner (2026-12-28): "ncart station screens dont work right either they arent displaying the arrival and departure
-- correctly fix all do all". The boards were the game's own timetable devices under a world screen of this game's; a world
-- screen can only draw on game build 2.5 (on 2.51 it never goes live), so what players saw was the device's own countdown,
-- never our trains'. The boards are things now (the world package: models/m_board.py, one a line, the station's own stop
-- marked): behind their windows this game rolls strips of numerals -- props, as the trains are -- so any game that shows
-- the trains shows their times.
--
-- For each of a station's two tracks (A: along the platform, B: across it) the board says what the time is and the time:
--   NEXT TRAIN IN  m:ss   until the track's next train stands here
--   ARRIVING IN    m:ss   the same, its last ARRIVE_S
--   LEAVES IN      m:ss   a train stands here with its doors open: until it leaves
--   DOORS CLOSING  m:ss   its doors are closing (NC.doorsClose before it leaves)
-- from the timetable on the server's clock (shared/ncart.lua, client/clock.lua): the very numbers the trains are drawn from.
--
-- How: a digit's window (minutes, tens of seconds, seconds) shows one cell of one of two strips (a: 0..4, b: 5..9; a cell
-- PITCH under the one before), a state's window one of two strips of two. A strip not in use waits in the housing behind the
-- board's dark plate. Only the boards of the nearest station within BOARD_R are live; their strips go along to the next
-- station's boards, and away when the player leaves the stations.
--
-- Logged as "[crystal_palace] ncart board: ..." in the game's Open77 log: the start line, a station's boards coming alive
-- (what they show, on which clock, how many strips), going in, a strip refused (once a minute), a summary every 10 minutes;
-- /cp_ncart_board prints what each board shows now.
local VERSION = "0.42.1"
local NC = CrystalPalace and CrystalPalace.ncart
local PR = type(Open77) == "table" and Open77.props or nil
local BL = NC and NC.layout and NC.layout.board                -- the windows (layout.ncart.board)

local BOARD_R = 45.0               -- a station's boards are live while one of them is this close (height counts double)
local ROLL_MS = 260                -- a strip rolls to its next cell in this
local ARRIVE_S = 25.0              -- "arriving" from this long before a train stands
local STATES = { "NEXT TRAIN IN", "ARRIVING IN", "LEAVES IN", "DOORS CLOSING" }
local BACK_OFF_MS = 10000          -- a strip refused: no more asked for this long
local LOOK_MS = 300                -- which boards are near: looked at this often

local BD = { station = nil, live = {}, pool = {}, made = 0, moves = 0, refused = 0, lives = 0 }     -- live: { { b, windows }, ... }
CrystalPalace = CrystalPalace or {}
CrystalPalace.ncartBoard = BD

local function log(fmt, ...)
    local ok, line = pcall(string.format, fmt, ...)
    print("[crystal_palace] ncart board: " .. (ok and line or tostring(fmt)))
end
local function nowMs() return math.floor(tonumber(GetGameTimer()) or 0) end
local note = {}
local function once(key, fmt, ...)
    local t = nowMs()
    if note[key] == nil or t - note[key] >= 60000 then note[key] = t log(fmt, ...) end
end

-- ------------------------------------------------------------------ what a track's half says
--- track k of a station at T: the state (1..4: STATES) and the seconds to show (whole, rounded up)
function BD.says(sid, k, T)
    local st = NC.stations[sid]
    local tr = NC.trainAt(st.line, k, T)
    if tr and tr.state == "dwell" and tr.station == sid then
        return tr.doors and 3 or 4, math.max(0, math.ceil(tr.left - 1e-3))
    end
    local w = NC.nextArrival(sid, T, k)
    if not w or w == math.huge then return nil end
    return w <= ARRIVE_S and 2 or 1, math.max(0, math.ceil(w - 1e-3))
end

-- ------------------------------------------------------------------ the strips
--- a point of a board's own frame (u to a reader's right, y out of the wall, z up) in the world
local function at(b, u, y, z)
    local r = math.rad(b.yaw)
    local c, s = math.cos(r), math.sin(r)
    return { x = b.x - u * c - y * s, y = b.y - u * s + y * c, z = b.z + z }
end

--- a strip in the housing, behind the dark plate (nobody sees it)
local function parked(b, key) return at(b, 0.0, 0.0075, (key == "da" or key == "db") and 0.48 or 0.075) end

local MODEL = BL and { da = BL.strips.a, db = BL.strips.b, sa = BL.states.a, sb = BL.states.b } or {}

local function put(id, p, yaw)
    BD.moves = BD.moves + 1
    return pcall(PR.setTransform, id, { position = p, yaw = yaw })
end

--- a strip of a kind: one that waits, else a new one
local function take(key, b)
    local q = BD.pool[key]
    if q and #q > 0 then return table.remove(q) end
    if BD.backOff and nowMs() < BD.backOff then return nil end
    local ok, id, why = pcall(PR.create, { model = MODEL[key], position = parked(b, key), yaw = b.yaw, collision = false })
    if not ok or not id then
        BD.refused = BD.refused + 1
        BD.backOff = nowMs() + BACK_OFF_MS
        once("refused", "a strip (%s) was refused: %s; no more asked for %d s", key, tostring(ok and why or id), BACK_OFF_MS // 1000)
        return nil
    end
    BD.made = BD.made + 1
    return id
end

local function giveBack(w)
    if not w.id then return end
    local q = BD.pool[w.key]
    if not q then q = {} BD.pool[w.key] = q end
    q[#q + 1] = w.id
    put(w.id, parked(w.b, w.key), w.b.yaw)
    w.id, w.key, w.cell, w.z0, w.z1, w.t0 = nil, nil, nil, nil, nil, nil
end

--- a window's strip at its height now (z over the window's middle)
local function place(w, z)
    w.z = z
    put(w.id, at(w.b, w.u, w.y, w.wz + z), w.b.yaw)
end

--- the window shows value v: its strip rolls to v's cell; the other strip comes in from a quarter of a cell off (an end
--- cell from the strip's blank side: no other numeral is seen on the way; the housing has room for a quarter)
local function show(w, v)
    if w.v == v and w.id then return end
    local per = w.kind == "s" and 2 or 5
    local key = w.kind .. (v < per and "a" or "b")
    local cell = v % per
    if w.key ~= key then
        giveBack(w)
        w.id = take(key, w.b)
        if not w.id then w.v = nil return end                    -- (asked again at the next change of anything)
        w.key = key
        w.z0 = (cell + (cell == 0 and -0.25 or 0.25)) * w.pitch
    else
        w.z0 = w.z
    end
    w.z1, w.t0, w.v, w.cell = cell * w.pitch, nowMs(), v, cell
    place(w, w.z0)
end

local function roll(w, t)
    if not w.t0 then return end
    local f = (t - w.t0) / ROLL_MS
    if f >= 1.0 then w.t0 = nil place(w, w.z1) return end
    if f < 0.0 then f = 0.0 end
    f = f * f * (3.0 - 2.0 * f)
    place(w, w.z0 + (w.z1 - w.z0) * f)
end

-- ------------------------------------------------------------------ a station's boards
local function away2(b, px, py, pz) return math.sqrt((px - b.x) ^ 2 + (py - b.y) ^ 2 + (2.0 * (pz - b.z)) ^ 2) end

--- the station with a board nearest (px, py, pz), within BOARD_R (its platform's two, a penthouse hall's third)
local function stationNear(px, py, pz)
    local best, bd = nil, math.huge
    for sid, st in pairs(NC.stations) do
        for _, b in ipairs(st.def.boards or {}) do
            local d = away2(b, px, py, pz)
            if d <= BOARD_R and d < bd then best, bd = sid, d end
        end
    end
    return best, bd
end

local function boardIn(i)
    local n = 0
    for _, w in ipairs(BD.live[i].windows) do if w.id then n = n + 1 giveBack(w) end end
    table.remove(BD.live, i)
    return n
end

local function boardOut(b)
    local ws = {}
    for k, tu in ipairs(BL.trackU) do
        ws[#ws + 1] = { b = b, track = k, kind = "s", what = "state", u = tu, y = BL.yState, wz = BL.stateZ, pitch = BL.spitch }
        for _, dg in ipairs({ "m", "s10", "s1" }) do
            ws[#ws + 1] = { b = b, track = k, kind = "d", what = dg, u = tu + BL.digitU[dg], y = BL.yDigit, wz = BL.digitZ, pitch = BL.pitch }
        end
    end
    BD.live[#BD.live + 1] = { b = b, windows = ws }
end

local function boardsIn(why, forget)
    local n, boards = 0, #BD.live
    while #BD.live > 0 do n = n + boardIn(#BD.live) end
    if BD.station then log("%s's boards stop (%s): %d board(s), %d strip(s) %s", BD.station, tostring(why), boards, n,
        forget and "removed" or "kept for the next station") end
    BD.station = nil
    if forget then
        for key, q in pairs(BD.pool) do for _, id in ipairs(q) do pcall(PR.remove, id) end BD.pool[key] = nil end
    end
end

--- which boards are live: the nearest station's, each while it is near (a penthouse hall's is 20 m over its platform's)
local function look(px, py, pz)
    local sid = stationNear(px, py, pz)
    if sid ~= BD.station then
        if BD.station then boardsIn("the player moved on") end
        if sid then BD.station, BD.lives, BD.told = sid, BD.lives + 1, nil end
    end
    if not sid then return end
    for i = #BD.live, 1, -1 do if away2(BD.live[i].b, px, py, pz) > BOARD_R + 10.0 then boardIn(i) end end
    for _, b in ipairs(NC.stations[sid].def.boards or {}) do
        local on = false
        for _, l in ipairs(BD.live) do on = on or l.b == b end
        if not on and away2(b, px, py, pz) <= BOARD_R then boardOut(b) end
    end
end

local function mmss(s) return ("%d:%02d"):format(s // 60, s % 60) end

--- every step near the stations: px, py, pz the player (or the rider's car), T the timetable's time, server: on the server's clock
function BD.step(px, py, pz, T, server)
    if BD.off or not px or not T then return end
    local t = nowMs()
    if not BD.looked or t - BD.looked >= LOOK_MS or t < BD.looked then BD.looked = t look(px, py, pz) end
    if not BD.station then return end
    local lines = NC.lines[NC.stations[BD.station].line].trains
    local said = {}
    for k = 1, 2 do if k <= lines then said[k] = { BD.says(BD.station, k, T) } end end
    local n = 0
    for _, l in ipairs(BD.live) do
        for _, w in ipairs(l.windows) do
            local s = said[w.track]
            if s and s[1] then
                local sec = math.min(s[2], 599)
                show(w, w.what == "state" and s[1] - 1 or w.what == "m" and sec // 60 or w.what == "s10" and (sec % 60) // 10 or sec % 10)
            end
            if w.id then n = n + 1 roll(w, t) end
        end
    end
    if not BD.told and #BD.live > 0 then
        BD.told = true
        local function txt(k) return said[k] and said[k][1] and STATES[said[k][1]] .. " " .. mmss(said[k][2]) or "-" end
        log("%s (%s): %d board(s) show the trains' times on %s: track A %s, track B %s (%d strips, %d made so far)", BD.station,
            NC.stations[BD.station].name, #BD.live, server and "the server's clock" or "this game's own clock", txt(1), txt(2), n, BD.made)
    end
    if BD.said == nil or t - BD.said >= 600000 then
        if BD.said then log("%s", BD.describe()) end
        BD.said = t
    end
end

--- the player left the stations, or the resource stops
function BD.away(why) boardsIn(why, true) end

--- what a live board's windows show: "A NEXT TRAIN IN 2:47, B LEAVES IN 0:14"
function BD.shows(i)
    local out = {}
    local ws = BD.live[i] and BD.live[i].windows or {}
    for k = 1, #ws // 4 do
        local a, m, s10, s1 = ws[4 * k - 3], ws[4 * k - 2], ws[4 * k - 1], ws[4 * k]
        if a.v and m.v and s10.v and s1.v then out[#out + 1] = ("%s %s %d:%d%d"):format(k == 1 and "A" or "B", STATES[a.v + 1], m.v, s10.v, s1.v) end
    end
    return table.concat(out, ", ")
end

function BD.describe()
    local waiting = 0
    for _, q in pairs(BD.pool) do waiting = waiting + #q end
    local t = {}
    for i = 1, #BD.live do t[#t + 1] = ("board %d: %s"):format(i, BD.shows(i)) end
    return ("%s: %s; live %d time(s), %d strip(s) made, %d waiting, %d moves, %d refused%s"):format(VERSION,
        BD.station and ("live at %s (%s)"):format(BD.station, table.concat(t, "; ")) or "no board near", BD.lives, BD.made, waiting, BD.moves,
        BD.refused, BD.off and ("; OFF: " .. BD.off) or "")
end

if not NC or not NC.ok then BD.off = "no NCART in this build"
elseif not BL then BD.off = "this build's layout has no departure boards"
elseif not PR or type(PR.create) ~= "function" or type(PR.setTransform) ~= "function" then BD.off = "no Open77.props in this game: the boards stay without times" end
log("%s: %s", VERSION, BD.off or "the stations' boards show the trains' times (strips of numerals, this game's props)")

RegisterCommand("cp_ncart_board", function() log("%s", BD.describe()) end, false)
