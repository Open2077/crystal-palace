-- Crystal Palace (shared): r36 -- the Holo Opera House's seats as places to sit (server/opera.lua seats players, the game
-- shows its prompt at the nearest: client/opera.lua). The layout (shared/station.lua's opera) holds every run of seats
-- as an arc -- its centre, the seats' front edges' radius, the first seat's angle and the step, how many, the floor, how
-- they face -- and the boxes' seats one by one. A seat: its front edge's middle (x, y), the floor (z), the heading it
-- faces (the game's: 0 = +y, anticlockwise), its middle (cx, cy), a key and a label.
CrystalPalace = CrystalPalace or {}
local OP = CrystalPalace.layout and CrystalPalace.layout.opera
local S = {}
CrystalPalace.operaSeats = S
S.available = type(OP) == "table" and type(OP.runs) == "table"

local function heading(dx, dy) return math.deg(math.atan(-dx, dy)) % 360.0 end
local function wrap(a) return (a + 180.0) % 360.0 - 180.0 end
S.heading, S.wrap = heading, wrap

local function finish(s)
    s.fx, s.fy = -math.sin(math.rad(s.heading)), math.cos(math.rad(s.heading))
    local back = (OP.seatDepth or 0.7) / 2.0
    s.cx, s.cy = s.x - s.fx * back, s.y - s.fy * back
    return s
end

--- Seat j (0-based) of run i.
function S.seatOf(i, j)
    local r = OP.runs[i]
    local a = math.rad(r.a0 + r.da * j)
    local x, y = r.c[1] + r.r * math.cos(a), r.c[2] + r.r * math.sin(a)
    local h
    if r.f == "c" then
        h = heading(r.c[1] - x, r.c[2] - y)
    else
        local radial = heading(OP.o.x - x, OP.o.y - y)
        local d = wrap(heading(OP.holo.x - x, OP.holo.y - y) - radial) * (OP.turnPart or 0.75)
        local m = OP.maxTurn or 28.0
        h = radial + math.max(-m, math.min(m, d))
    end
    return finish({ x = x, y = y, z = r.z, heading = h % 360.0, key = i * 1000 + j,
                    label = ("%s, row seat %d"):format(r.f == "c" and "the stalls" or "a tier", j + 1) })
end

--- The boxes' seat k (1-based).
function S.boxSeat(k)
    local b = OP.boxes[k]
    return finish({ x = b.x, y = b.y, z = b.z, heading = b.heading % 360.0, key = -k, label = ("a box, seat %d"):format(k) })
end

--- The nearest seat to pos within reach (its middle, horizontally; within 2.2 m in height) that `skip` does not
--- refuse (skip(seat) -> true: taken), or nil; and how far.
function S.nearest(pos, reach, skip)
    if not S.available then return nil end
    local best, bd = nil, nil
    local function consider(s)
        if skip and skip(s) then return end
        local dx, dy = s.cx - pos.x, s.cy - pos.y
        local d = math.sqrt(dx * dx + dy * dy)
        if d <= reach and (not bd or d < bd) then best, bd = s, d end
    end
    for i, r in ipairs(OP.runs) do
        if math.abs((pos.z or 0) - r.z) <= 2.2 then
            local dx, dy = pos.x - r.c[1], pos.y - r.c[2]
            local rho = math.sqrt(dx * dx + dy * dy)
            if math.abs(rho - r.r) <= reach + 1.0 then
                local j = 0
                if r.da ~= 0 then j = math.floor(wrap(math.deg(math.atan(dy, dx)) - r.a0) / r.da + 0.5) end
                for jj = j - 4, j + 4 do
                    if jj >= 0 and jj < r.n then consider(S.seatOf(i, jj)) end
                end
            end
        end
    end
    for k, b in ipairs(OP.boxes or {}) do
        if math.abs((pos.z or 0) - b.z) <= 2.2 then consider(S.boxSeat(k)) end
    end
    return best, bd
end

--- Is pos in the opera's hall (inside its round wall, from under the stalls to over the top tier)?
function S.inHall(pos)
    if not S.available then return false end
    local dx, dy = pos.x - OP.o.x, pos.y - OP.o.y
    return dx * dx + dy * dy <= 43.5 * 43.5 and pos.z >= OP.o.z - 6.0 and pos.z <= OP.o.z + 36.0
end

--- How many seats.
function S.count()
    if not S.available then return 0 end
    local n = #(OP.boxes or {})
    for _, r in ipairs(OP.runs) do n = n + r.n end
    return n
end
