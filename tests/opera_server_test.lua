-- crystal_palace server: r36 -- the Holo Opera House's seats (shared/opera.lua, server/opera.lua). Run by run_tests.py
-- after harness.lua, shared/station.lua and shared/config.lua, with server/main.lua, shared/opera.lua and server/opera.lua.
-- Players are fake positions; Open77.animations.playAt / stopAt and players.teleport are recorded (and playAt can refuse
-- the way the platform does).
local cfg = CrystalPalace.config
local L = CrystalPalace.layout
local OP = L.opera
local P = {}             -- playerId -> { pos = {x,y,z}, bucket = n }
local notes = {}
local plays, stops, moves = {}, {}, {}
local refuseOnce = {}    -- playerId -> a reason playAt answers once
local nextPlay = 100

Open77 = {
    ready = { isReady = function(id) return P[id] ~= nil end },
    players = {
        position = function(id)
            local p = P[id]
            if not p then return nil end
            return { x = p.pos.x, y = p.pos.y, z = p.pos.z, bucket = p.bucket }
        end,
        positions = function()
            local out = {}
            for id, p in pairs(P) do out[id] = { x = p.pos.x, y = p.pos.y, z = p.pos.z, bucket = p.bucket } end
            return out
        end,
        get = function(id)
            local p = P[id]
            if not p then return nil end
            return { id = id, position = { x = p.pos.x, y = p.pos.y, z = p.pos.z } }
        end,
        teleport = function(id, dest, opts)
            if not P[id] then return nil, "invalid_player" end
            moves[#moves + 1] = { id = id, dest = dest, fade = not (opts and opts.fade == false) }
            P[id].pos = { x = dest.x, y = dest.y, z = dest.z }
            return { await = function() return dest end }
        end,
    },
    animations = {
        playAt = function(id, profile, anchor, yaw, opts)
            if not P[id] then return nil, "invalid_player" end
            if refuseOnce[id] then
                local why = refuseOnce[id]
                refuseOnce[id] = nil
                return nil, why
            end
            local dx, dy = anchor.x - P[id].pos.x, anchor.y - P[id].pos.y
            if math.sqrt(dx * dx + dy * dy) > 5.0 then return nil, "anchor_too_far" end
            nextPlay = nextPlay + 1
            plays[#plays + 1] = { id = id, profile = profile, anchor = anchor, yaw = yaw, opts = opts, playback = nextPlay }
            return { playbackId = nextPlay, anchor = { x = anchor.x, y = anchor.y, z = anchor.z, yaw = yaw } }
        end,
        stopAt = function(h)
            stops[#stops + 1] = h
            return true
        end,
    },
    routingBuckets = {
        getPlayer = function(id) return P[id] and P[id].bucket or nil end,
        setPlayer = function(id, b) if not P[id] then return false, "invalid_player" end P[id].bucket = b return true end,
    },
    notifications = { send = function(id, n) notes[id] = notes[id] or {} table.insert(notes[id], n.message) return 1 end },
    acl = { isAllowed = function() return false end },
    environment = { setTime = function() return nil, "environment_unavailable" end },
}
function TriggerClientEvent(name, target, payload)
    table.insert(H.sent, { name = name, to = target, payload = payload, at = H.now })
    return true
end

local T = {}
function T.run()
local results = {}
local function check(name, cond, detail)
    results[#results + 1] = { name = name, ok = cond and true or false, detail = detail }
end
local S = CrystalPalace.operaSeats
check("r36 opera: the layout's seats (8,970: every run of the stalls and the tiers, the boxes' 88)",
    S and S.available and S.count() == 8970 and #OP.boxes == 88 and #OP.runs >= 300, S and S.count())
H.run(H.now + 500)
check("r36 opera: the start line counts the seats and says how to sit",
    H.find("opera: 8970 seats to sit in %(%d+ runs, 88 in the boxes%): E takes the nearest free one within 4%.5 m, E again stands up") ~= nil,
    (select(2, H.find("opera: "))))

-- the geometry: a stalls seat faces the stage's middle, a tier seat the hall turned to the stage, every seat's middle
-- behind its front edge
local s1 = S.seatOf(1, 0)
local r1 = OP.runs[1]
local toC = S.heading(r1.c[1] - s1.x, r1.c[2] - s1.y)
local tierRun
for i, r in ipairs(OP.runs) do if r.f == "t" then tierRun = i break end end
local st = S.seatOf(tierRun, 0)
local radial = S.heading(OP.o.x - st.x, OP.o.y - st.y)
local dT = S.wrap(st.heading - radial)
check("r36 opera: a stalls seat faces its arc's centre (the stage); a tier seat faces the hall's centre turned towards the stage "
    .. "(at most 28 degrees); the middle 0.35 m behind the front edge",
    math.abs(S.wrap(s1.heading - toC)) < 1e-6 and math.abs(dT) <= 28.0 + 1e-6 and
    math.abs(math.sqrt((s1.cx - s1.x) ^ 2 + (s1.cy - s1.y) ^ 2) - 0.35) < 1e-6, { s1.heading, toC, dT })

-- a player in the stalls' middle aisle, beside a row: E takes the nearest seat
local aisle = { x = OP.o.x + 0.0, y = OP.o.y - 20.0 }
local zf
do
    local best
    for _, r in ipairs(OP.runs) do
        if r.f == "c" then
            local d = math.abs(math.sqrt((aisle.x - r.c[1]) ^ 2 + (aisle.y - r.c[2]) ^ 2) - r.r)
            if not best or d < best then best, zf = d, r.z end
        end
    end
end
P[1] = { pos = { x = aisle.x, y = aisle.y, z = zf }, bucket = cfg.bucket }
P[2] = { pos = { x = aisle.x + 0.3, y = aisle.y, z = zf }, bucket = cfg.bucket }
local want1 = CrystalPalace.operaNearestSeat(P[1].pos)
H.deliver("crystal_palace:opera:sit", 1, { x = aisle.x, y = aisle.y, z = zf })
H.run(H.now + 300)
local p1 = plays[#plays]
local ax = want1 and want1.x or 0              -- r44: at the seat's front edge (0.25 m behind it before)
local ay = want1 and want1.y or 0
check("r37.3 opera: E in the aisle sits the player down in the nearest seat: the chair posture on the floor at its "
    .. "front edge (r44: where the game anchors its own sitters), facing the way it faces, looping, arrival within 1 m -- no standAt (r36 sent the "
    .. "body to wait on the row's top, 1.15 m up: the owner saw players sit a foot or two over the chairs)",
    want1 ~= nil and p1 ~= nil and p1.id == 1 and p1.profile == "chair" and math.abs(p1.anchor.x - ax) < 1e-6 and
    math.abs(p1.anchor.y - ay) < 1e-6 and math.abs(p1.anchor.z - want1.z) < 1e-6 and math.abs(p1.yaw - want1.heading) < 1e-6
    and p1.opts.loop == true and p1.opts.standAt == nil and p1.opts.arrivalRadius == 1.0,
    { want1 and want1.label, p1 and p1.anchor, p1 and p1.opts })
local seated1 = false
for _, m in ipairs(H.sent) do
    if m.name == "crystal_palace:seat" and m.to == 1 and m.payload.seated then seated1 = true end
end
check("r36 opera: the game is told (third person while seated; the opera's own state), the player is told how to stand up",
    seated1 and notes[1] and notes[1][#notes[1]]:find("E to stand up") ~= nil, notes[1])
check("r36 opera: logged -- who, which seat, where from",
    H.find("opera: player 1 sits down in the stalls, row seat %d+ %(seat %d+, the posture on the floor at its front edge, ") ~= nil,
    (select(2, H.find("opera: player 1"))))

-- a second player beside: the taken seat is not theirs
H.deliver("crystal_palace:opera:sit", 2, {})
H.run(H.now + 300)
local p2 = plays[#plays]
check("r36 opera: the next player gets the next nearest free seat, not the taken one",
    p2 ~= nil and p2.id == 2 and (math.abs(p2.anchor.x - p1.anchor.x) > 0.1 or math.abs(p2.anchor.y - p1.anchor.y) > 0.1), p2)

-- E again stands player 1 up: the posture stopped, back in the aisle, the seat free again
local nStops, nMoves = #stops, #moves
H.deliver("crystal_palace:opera:sit", 1, { stand = true })
H.run(H.now + 300)
local mv = moves[#moves]
check("r36 opera: E again stands up -- the posture stopped, the player put back where they stood (no fade)",
    #stops == nStops + 1 and tostring(stops[#stops]) == tostring(p1.playback) and #moves == nMoves + 1 and mv.id == 1 and
    math.abs(mv.dest.x - aisle.x) < 1e-6 and math.abs(mv.dest.y - aisle.y) < 1e-6 and mv.fade == false, { stops, mv })
local back = CrystalPalace.operaNearestSeat(P[1].pos)
check("r36 opera: the seat is free again (the nearest free seat to the aisle is it once more)",
    back ~= nil and want1 ~= nil and back.key == want1.key, back and back.key)

-- the posture ending by itself (walking off, the time running out): stood up, put back
local nMoves2 = #moves
TriggerEvent("onPlayerAnimationChanged", 2, { active = false, playbackId = p2.playback, reason = "moved" })
H.run(H.now + 300)
check("r36 opera: the posture ending by itself stands the player up back in the aisle (logged with why)",
    #moves == nMoves2 + 1 and moves[#moves].id == 2 and H.find("opera: player 2 stands up from .- %(posture ended: moved%)") ~= nil,
    (select(2, H.find("opera: player 2 stands up"))))

-- a refusal the platform says passes: tried again
refuseOnce[1] = "player_not_ready"
local nPlays = #plays
H.deliver("crystal_palace:opera:sit", 1, {})
H.run(H.now + 2500)
check("r36 opera: a passing refusal (player_not_ready) is tried again a second later, then the player sits",
    #plays == nPlays + 1 and plays[#plays].id == 1 and H.find("opera: player 1 cannot sit down yet %(player_not_ready%)") ~= nil,
    #plays - nPlays)
-- leaving the game frees the seat
for _, fn in ipairs(H.handlers["playerDropped"] or {}) do source = 1 fn("quit") end
H.run(H.now + 300)
check("r36 opera: a player who leaves frees their seat (logged)", H.find("opera: player 1 stands up from .- %(dropped%)") ~= nil)

-- far from every seat: told so, nothing played
P[3] = { pos = { x = OP.o.x, y = OP.o.y - 54.0, z = OP.o.z }, bucket = cfg.bucket }       -- the foyer
local nPlays3 = #plays
H.deliver("crystal_palace:opera:sit", 3, {})
H.run(H.now + 300)
check("r36 opera: no free seat within reach (the foyer): the player is told, nothing is played",
    #plays == nPlays3 and notes[3] and notes[3][#notes[3]]:find("no free seat near you") ~= nil, notes[3])

-- a tier's seat from its aisle stairs, a box seat from the box
local tr = OP.runs[tierRun]
local tseat = S.seatOf(tierRun, tr.n - 1)
P[4] = { pos = { x = tseat.cx + tseat.fx * 1.6, y = tseat.cy + tseat.fy * 1.6, z = tr.z }, bucket = cfg.bucket }
H.deliver("crystal_palace:opera:sit", 4, {})
H.run(H.now + 300)
check("r36 opera: a tier's seat taken from beside its row", plays[#plays].id == 4 and math.abs(plays[#plays].anchor.z - tr.z) < 1e-6,
    plays[#plays])
local b1 = OP.boxes[1]
P[5] = { pos = { x = b1.x - 1.0, y = b1.y, z = b1.z }, bucket = cfg.bucket }
H.deliver("crystal_palace:opera:sit", 5, {})
H.run(H.now + 300)
check("r36 opera: a box's seat taken in the box", plays[#plays].id == 5 and math.abs(plays[#plays].yaw - (S.nearest(P[5].pos, 4.5).heading)) < 90.0,
    plays[#plays])

H.command("cp_opera", 0, {})
H.run(H.now + 200)
check("r36 opera: /cp_opera lists who sits where", H.find("opera: on; 2 sitting %(player 4 in .-; player 5 in") ~= nil,
    (select(2, H.find("opera: on;"))))
check("r36 opera: no Lua errors", (H.errors or 0) == 0, H.errors)
return results
end
return T
