-- crystal_palace server: r37.3 -- the benches and the Food Hall's stools to sit on (server/seats.lua). Run by run_tests.py
-- after harness.lua, shared/station.lua and shared/config.lua, with server/main.lua and server/seats.lua. Players are fake
-- positions; Open77.animations.playAt / stopAt and players.teleport are recorded (playAt can refuse the way the platform
-- does).
local L = CrystalPalace.layout
local P = {}
local notes = {}
local plays, stops, moves = {}, {}, {}
local refuseOnce = {}
local nextPlay = 500
local shuttleStood = {}

Open77 = {
    ready = { isReady = function(id) return P[id] ~= nil end },
    players = {
        position = function(id) local p = P[id] return p and { x = p.x, y = p.y, z = p.z } or nil end,
        positions = function() local o = {} for id, p in pairs(P) do o[id] = { x = p.x, y = p.y, z = p.z } end return o end,
        get = function(id) return P[id] and { id = id } or nil end,
        teleport = function(id, dest, opts)
            if not P[id] then return nil, "invalid_player" end
            moves[#moves + 1] = { id = id, dest = dest, fade = not (opts and opts.fade == false) }
            P[id] = { x = dest.x, y = dest.y, z = dest.z }
            return { await = function() return dest end }
        end,
    },
    animations = {
        playAt = function(id, profile, anchor, yaw, opts)
            if not P[id] then return nil, "invalid_player" end
            if refuseOnce[id] then local why = refuseOnce[id] refuseOnce[id] = nil return nil, why end
            nextPlay = nextPlay + 1
            plays[#plays + 1] = { id = id, profile = profile, anchor = anchor, yaw = yaw, opts = opts, playback = nextPlay }
            return { playbackId = nextPlay, anchor = { x = anchor.x, y = anchor.y, z = anchor.z, yaw = yaw } }
        end,
        stopAt = function(h) stops[#stops + 1] = h return true end,
    },
    routingBuckets = { getPlayer = function() return 7 end, setPlayer = function() return true end },
    notifications = { send = function(id, n) notes[id] = notes[id] or {} table.insert(notes[id], n.message) return 1 end },
    acl = { isAllowed = function() return false end },
    environment = { setTime = function() return nil, "environment_unavailable" end },
}
function TriggerClientEvent(name, target, payload)
    table.insert(H.sent, { name = name, to = target, payload = payload, at = H.now })
    return true
end
CrystalPalace.shuttleStandUp = function(pid, why)
    if P[pid] and P[pid].inShuttle then shuttleStood[#shuttleStood + 1] = { pid, why } P[pid].inShuttle = nil return true end
    return false
end

local T = {}
function T.run()
local results = {}
local function check(name, cond, detail) results[#results + 1] = { name = name, ok = cond and true or false, detail = detail } end
local function last(name, to)
    for i = #H.sent, 1, -1 do local m = H.sent[i] if m.name == name and (to == nil or m.to == to) then return m.payload end end
end
local B, F = L.benches, L.food
local places = CrystalPalace.seatsPlaces()
local SO = L.sofas
local nSofaPlaces = 0
for _, v in ipairs(SO.list) do nSofaPlaces = nSofaPlaces + #SO.kinds[v[5]].at end
check("r37.3 seats: every bench two places and every venue's stool one (the layout's: " .. #B.list .. " benches, " .. #F.stools
    .. " stools; r37.6: and the Sky Studio's six chairs; r44: " .. #SO.list .. " sofas and armchairs with " .. nSofaPlaces .. " places)",
    #B.list >= 300 and #F.stools == 51 and #SO.list >= 1900 and nSofaPlaces > #SO.list and
    #places == 2 * #B.list + #F.stools + nSofaPlaces + #L.studio.chairs and #L.studio.chairs == 6, #places)
check("r37.3 seats: the start line (r37.6: the Sky Studio's six chairs, r44: the sofas and armchairs too)",
    H.find("seats 0%.44%.0: %d+ places to sit %(%d+ sofas and armchairs with %d+, %d+ benches, two each, "
    .. "the chair posture; 51 stools, the barsit posture; 6 chairs in the Sky Studio, where it stands, the chair posture%), each at its "
    .. "seat's front edge") ~= nil)

-- 1. a bench: the player beside it, E: the nearest place; the chair posture on the FLOOR under the seat, its way
local b1 = B.list[1]
local a = math.rad(b1[4])
local fx, fy = -math.sin(a), math.cos(a)                      -- the seat's way (its local +y)
local ex, ey = math.cos(a), math.sin(a)                       -- along it
P[1] = { x = b1[1] + fx * 1.1 + ex * 0.45, y = b1[2] + fy * 1.1 + ey * 0.45, z = b1[3] }
H.deliver("crystal_palace:seats:sit", 1, {})
H.run(H.now + 200)
local p1 = plays[#plays]
local OFF, FRONT = B.seats[2], B.depth                         -- r44: +-0.55 m along it, at the seat's front edge
local wantX, wantY = b1[1] + ex * OFF + fx * FRONT, b1[2] + ey * OFF + fy * FRONT
check("r37.3 seats: E by a bench sits the player down on its nearer place: the chair posture with its anchor on the FLOOR at the "
    .. "seat's front edge (r44: the bench's floor, 0.55 m from its middle, 0.3 m forward), facing the bench's way, looping, arrival within 1 m, "
    .. "no standAt (the opera's float: never again)",
    p1 and p1.id == 1 and p1.profile == "chair" and math.abs(p1.anchor.x - wantX) < 1e-6 and math.abs(p1.anchor.y - wantY) < 1e-6
    and math.abs(p1.anchor.z - b1[3]) < 1e-9 and math.abs(p1.yaw - (b1[4] % 360)) < 1e-6 and p1.opts.loop == true
    and p1.opts.arrivalRadius == 1.0 and p1.opts.standAt == nil, { p1 and p1.anchor, wantX, wantY, p1 and p1.opts })
local st1 = last("crystal_palace:seats:state", 1)
local seat1 = last("crystal_palace:seat", 1)
check("r37.3 seats: the game told (seated, third person held) and the player told E stands up; logged",
    st1 and st1.seated == true and st1.kind == "bench" and seat1 and seat1.seated == true and
    (notes[1] or {})[#(notes[1] or {})] == "You sit down. E to stand up." and
    H.find("seats: player 1 sits down on a bench %(seat 2%) %(bench:1:2, the chair posture on the floor at") ~= nil, st1)

-- 2. a second player at the same spot: the other place of the bench
P[2] = { x = P[1].x - ex * 0.3, y = P[1].y - ey * 0.3, z = P[1].z }
H.deliver("crystal_palace:seats:sit", 2, {})
H.run(H.now + 200)
local p2 = plays[#plays]
check("r37.3 seats: a place taken is nobody else's: the second player gets the bench's other place",
    p2 and p2.id == 2 and math.abs(p2.anchor.x - (b1[1] - ex * OFF + fx * FRONT)) < 1e-6 and math.abs(p2.anchor.y - (b1[2] - ey * OFF + fy * FRONT)) < 1e-6,
    p2 and p2.anchor)
-- a third: no free place within reach
P[3] = { x = P[1].x, y = P[1].y, z = P[1].z }
local np = #plays
H.deliver("crystal_palace:seats:sit", 3, {})
H.run(H.now + 200)
check("r37.3 seats: both places taken -- the third player told, nothing played; logged", #plays == np and
    (notes[3] or {})[1] == "No free seat right here -- step up to a sofa, a bench or a stool." and
    H.find("seats: player 3 at .- asked to sit: no free place within 2%.0 m") ~= nil, notes[3])

-- 3. E again: stood up, the posture stopped, back where they stood
local from1 = { x = P[1].x, y = P[1].y, z = P[1].z }
H.run(H.now + 1000)
H.deliver("crystal_palace:seats:sit", 1, { stand = true })
H.run(H.now + 200)
local mv = moves[#moves]
check("r37.3 seats: E again stands the player up: the posture stopped, put back where they stood (no fade), the place free",
    stops[#stops] == tostring(p1.playback) and mv and mv.id == 1 and mv.fade == false and math.abs(mv.dest.x - from1.x) < 1e-9 and
    last("crystal_palace:seats:state", 1).seated == false and CrystalPalace.seatOf(1) == nil, { stops, mv })
H.deliver("crystal_palace:seats:sit", 3, {})
H.run(H.now + 200)
check("r37.3 seats: the freed place goes to the next who asks", plays[#plays].id == 3, plays[#plays])

-- 4. the posture ends by itself (walked off): the place is free, nobody moved
local nm = #moves
TriggerEvent("onPlayerAnimationChanged", 2, { active = false, playbackId = p2.playback, reason = "moved" })
H.run(H.now + 100)
check("r37.3 seats: the posture ending (walked off) stands them up without a move; logged", CrystalPalace.seatOf(2) == nil and
    #moves == nm and H.find("seats: player 2 stands up from a bench %(seat 1%) %(posture ended: moved%)") ~= nil)

-- 5. a Food Hall stool: the barsit posture on the floor under the stool, facing the counter
local s1 = F.stools[1]
P[4] = { x = s1[1] - math.cos(math.rad(s1[4] + 90)) * 0.9, y = s1[2] - math.sin(math.rad(s1[4] + 90)) * 0.9, z = s1[3] }
H.deliver("crystal_palace:seats:sit", 4, {})
H.run(H.now + 200)
local p4 = plays[#plays]
local sa = math.rad(s1[4])
check("r37.3 seats: a Food Hall stool: the barsit posture on the floor at the stool's front edge (r44), facing its counter (its heading)",
    p4 and p4.id == 4 and p4.profile == "barsit" and math.abs(p4.anchor.x - (s1[1] - math.sin(sa) * 0.174)) < 1e-9 and math.abs(p4.anchor.y - (s1[2] + math.cos(sa) * 0.174)) < 1e-9
    and math.abs(p4.anchor.z - s1[3]) < 1e-9 and math.abs(p4.yaw - s1[4]) < 1e-6, p4)

-- 6. a refusal that passes: tried again; one that does not: told
P[5] = { x = B.list[40][1], y = B.list[40][2] + 0.9, z = B.list[40][3] }
refuseOnce[5] = "transition_in_progress"
local np5 = #plays
H.deliver("crystal_palace:seats:sit", 5, {})
H.run(H.now + 2500)
check("r37.3 seats: a passing refusal (transition_in_progress) is tried again a second later", #plays == np5 + 1 and plays[#plays].id == 5
    and H.find("seats: player 5 cannot sit down yet %(transition_in_progress%)") ~= nil)
P[6] = { x = B.list[80][1], y = B.list[80][2] + 0.9, z = B.list[80][3] }
refuseOnce[6] = "animation_owned"
H.deliver("crystal_palace:seats:sit", 6, {})
H.run(H.now + 300)
check("r37.3 seats: a refusal that stays: the player told why, the place free again", CrystalPalace.seatOf(6) == nil and
    tostring((notes[6] or {})[1]):find("animation_owned", 1, true) ~= nil, notes[6])

-- 7. a booked flight's passenger held in a shuttle seat: E (stand) goes to the shuttle
P[7] = { x = 0, y = 0, z = 0, inShuttle = true }
H.deliver("crystal_palace:seats:sit", 7, { stand = true })
H.run(H.now + 200)
check("r37.3 seats: E from a shuttle seat (a booked flight's arrival) stands them up there", #shuttleStood == 1 and shuttleStood[1][1] == 7
    and H.find("seats: player 7 stands up from their shuttle seat") ~= nil, shuttleStood)

-- r37.6: the Sky Studio's chairs -- where it stands (up; down in its pit), none while it rides; stood up before it moves
local SST = L.studio
local studioState = "up"
CrystalPalace.studioServer = { state = function() return studioState end }
local chair1
for _, q in ipairs(places) do if q.key == "studio:1" then chair1 = q end end
P[21] = { x = chair1.x + 0.6, y = chair1.y, z = SST.floor + 0.02 }
local nPlays = #plays
H.deliver("crystal_palace:seats:sit", 21, {})
H.run(H.now + 300)
local pl = plays[#plays]
check("r37.6 seats: in the Sky Studio (up), E by a chair sits down in it -- the chair posture on its floor under the seat, "
    .. "facing the room", #plays == nPlays + 1 and pl.id == 21 and pl.profile == "chair" and math.abs(pl.anchor.z - SST.floor) < 1e-6 and
    math.abs(pl.yaw - ((SST.yaw + SST.chairs[1][3]) % 360)) < 1e-6 and CrystalPalace.seatOf(21) and CrystalPalace.seatOf(21).studio == 1,
    pl)
local n = CrystalPalace.seatsStudioMoves("lowering")
H.run(H.now + 200)
check("r37.6 seats: the Sky Studio about to move -- whoever sits in its chairs stands up (where they are), logged",
    n == 1 and CrystalPalace.seatOf(21) == nil and H.find("seats: player 21 stands up from a chair in the Sky Studio %(1%) %(the Sky Studio sinks%)") ~= nil, n)
studioState = "lowering"
H.run(H.now + 800)
nPlays = #plays
H.deliver("crystal_palace:seats:sit", 21, {})
H.run(H.now + 300)
check("r37.6 seats: while it rides nobody sits down in its chairs (no place found)", #plays == nPlays and CrystalPalace.seatOf(21) == nil)
studioState = "down"
P[21] = { x = chair1.x + 0.5, y = chair1.y, z = SST.floor - SST.drop + 0.02 }
H.run(H.now + 800)
H.deliver("crystal_palace:seats:sit", 21, {})
H.run(H.now + 300)
pl = plays[#plays]
check("r37.6 seats: down in its pit, E by the chair sits down in it there (its floor in the pit)", #plays == nPlays + 1 and
    pl.id == 21 and math.abs(pl.anchor.z - (SST.floor - SST.drop)) < 1e-6, pl and pl.anchor)
H.run(H.now + 800)
H.deliver("crystal_palace:seats:sit", 21, {})
H.run(H.now + 300)
CrystalPalace.studioServer = nil

-- r44: a sofa (the way it faces, its seat's front edge), two side by side; an armchair
local function sofaOf(name, n)
    for i, v in ipairs(SO.list) do local k = SO.kinds[v[5]] if k.name == name and #k.at >= n then return i, v, k end end
end
for _, want in ipairs({ { "a sofa", 2, 31 }, { "an armchair", 1, 41 } }) do
    local i, v, k = sofaOf(want[1], want[2])
    local va = math.rad(v[4])
    local function W(q) return v[1] + q[1] * math.cos(va) - q[2] * math.sin(va), v[2] + q[1] * math.sin(va) + q[2] * math.cos(va) end
    local fx0, fy0 = W({ k.face[1], k.face[2] })
    local wx, wy = fx0 - v[1], fy0 - v[2]                         -- the way it faces, in the world
    for j = 1, want[2] do
        local ax, ay = W(k.at[j])
        local who = want[3] + j
        P[who] = { x = ax + wx * 0.5, y = ay + wy * 0.5, z = v[3] + 0.02 }
        H.deliver("crystal_palace:seats:sit", who, {})
        H.run(H.now + 300)
        local ps, seat = plays[#plays], CrystalPalace.seatOf(who)
        local yaw = math.rad(ps and ps.yaw or 0)
        check(("r44 seats: %s, place %d: E sits down there -- the anchor on the floor at the seat's front edge, facing out of it"):format(want[1], j),
            ps and ps.id == who and ps.profile == "chair" and seat and seat.key == ("sofa:%d:%d"):format(i, j) and math.abs(ps.anchor.x - ax) < 1e-6 and
            math.abs(ps.anchor.y - ay) < 1e-6 and math.abs(ps.anchor.z - v[3]) < 1e-9 and -math.sin(yaw) * wx + math.cos(yaw) * wy > 0.9999,
            { ps and ps.anchor, ps and ps.yaw, seat and seat.key, ax, ay })
    end
end

-- 8. dropped while seated: the place free; the status
source = 4
TriggerEvent("playerDropped")
H.run(H.now + 100)
check("r37.3 seats: a player who leaves frees the place", CrystalPalace.seatOf(4) == nil)
H.command("cp_seats", 0, {})
H.run(H.now + 100)
check("r37.3 seats: /cp_seats prints who sits where and the counts",
    H.find("seats 0%.44%.0: on; %d+ places %(%d+ on %d+ sofas and armchairs, %d+ benches, 51 stools, 6 chairs in the Sky Studio%); %d+ sitting.-; %d+ sat down, "
        .. "%d+ stood up, 1 refused, %d+ found no place") ~= nil)
check("r37.3 seats: no Lua errors", (H.errors or 0) == 0, H.errors)
return results
end

return T
