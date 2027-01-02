-- crystal_palace server: the rocket ride (r42: server/rocket.lua with server/main.lua, server/shuttle.lua and shared/rocket.lua).
-- Run by run_tests.py after harness.lua, shared/station.lua and shared/config.lua. The stand-in keeps each player's body, bucket
-- and life flags as Open77's server does -- a change of routing bucket drops frozen, invisible and ghosted, and a placement
-- in the next moments is refused "player_unavailable" (seen on the real server: its word of the player starts anew) -- and
-- plays the riders' games: they answer, move the body with the ship, press E.
local cfg = CrystalPalace.config
cfg.spawn.onJoin = false
local U0 = 1795900000.5
local P, notes, plays, stops, buckets = {}, {}, {}, {}, {}
local settleMs, failTravel, nextPlay = 900, 0, 500
local function promiseNew()
    local p = { done = false }
    function p:await() while not self.done do Wait(50) end if self.err then return nil, self.err end return self.value end
    return p
end
local function flag(name)
    return function(id, v) if not P[id] then return nil, "invalid_player" end P[id][name] = v P[id].log[#P[id].log + 1] = name .. "=" .. tostring(v) return true end
end
local function newBucket(p, b) if b ~= p.bucket then p.bucket = b p.bucketAt = H.now p.frozen, p.ghost, p.visible = false, false, true end end
Open77 = {
    time = { unix = function() return U0 + H.now / 1000 end },
    ready = { isReady = function(id) return P[id] ~= nil end },
    players = {
        position = function(id) local p = P[id] if p and p.breaks then p.breaks = nil error("a stand-in error") end return p and { x = p.pos.x, y = p.pos.y, z = p.pos.z, bucket = p.bucket } or nil end,
        positions = function() local o = {} for id, p in pairs(P) do o[id] = { x = p.pos.x, y = p.pos.y, z = p.pos.z } end return o end,
        get = function(id) return P[id] and { id = id } or nil end,
        teleport = function(id, dest, opts)
            if not P[id] then return nil, "invalid_player" end
            if failTravel > 0 then failTravel = failTravel - 1 return nil, "transition_refused" end
            local pr = promiseNew()
            SetTimeout(settleMs, function()
                if not P[id] then pr.err = "player_gone" pr.done = true return end
                if opts and opts.bucket then newBucket(P[id], opts.bucket) end
                P[id].pos = { x = dest.x, y = dest.y, z = dest.z }
                P[id].tp[#P[id].tp + 1] = { x = dest.x, y = dest.y, z = dest.z, heading = opts and opts.heading, fade = opts and opts.fade }
                pr.value = { x = dest.x, y = dest.y, z = dest.z, state = "settled" }
                pr.done = true
            end)
            return pr
        end,
        setVisible = flag("visible"), setFrozen = flag("frozen"), setFallDamage = flag("hurt"),
        setGhosted = function(id, v) P[id].ghost = v return true end,
        isFallDamageEnabled = function(id) return P[id].hurt ~= false end,
    },
    animations = {
        playAt = function(id, profile, anchor, yaw, opts)
            if opts and opts.frame ~= nil and ROCKET42_SERVER_MODE ~= "frames" then return nil, "invalid_options" end
            if P[id].bucketAt and H.now - P[id].bucketAt < 700 then return nil, "player_unavailable" end
            nextPlay = nextPlay + 1
            plays[#plays + 1] = { id = id, profile = profile, anchor = anchor, yaw = yaw, opts = opts, playback = nextPlay }
            return { playbackId = nextPlay }
        end,
        stopAt = function(h) stops[#stops + 1] = tostring(h) return true end,
    },
    routingBuckets = { getPlayer = function(id) return P[id] and P[id].bucket or nil end,
                       setPlayer = function(id, b) if not P[id] then return nil, "invalid_player" end buckets[#buckets + 1] = { id = id, b = b, at = H.now } newBucket(P[id], b) return true end },
    notifications = { send = function(id, n) notes[id] = notes[id] or {} table.insert(notes[id], n.message) return 1 end },
    acl = { isAllowed = function() return false end },
    environment = { setTime = function() return nil, "environment_unavailable" end },
}
function GetResourceState() return "missing" end
function TriggerClientEvent(name, target, payload) table.insert(H.sent, { name = name, to = target, payload = payload, at = H.now }) return true end

local T = {}
function T.run()
local RK, RR, L = CrystalPalace.rocket, CrystalPalace.rocketRide, CrystalPalace.layout.rocket
local results = {}
local function check(name, cond, detail)
    if type(detail) == "table" then
        local parts = {}
        for k, v in pairs(detail) do parts[#parts + 1] = tostring(k) .. "=" .. tostring(v) end
        table.sort(parts)
        detail = table.concat(parts, ", ")
    end
    results[#results + 1] = { name = name, ok = cond and true or false, detail = detail }
end
local function last(name, to) for i = #H.sent, 1, -1 do local m = H.sent[i] if m.name == name and (to == nil or m.to == to) then return m.payload, m end end end
local function unix() return U0 + H.now / 1000 end
local function saidTo(id, text) for _, n in ipairs(notes[id] or {}) do if n:find(text, 1, true) then return true end end return false end
local FRAMES = ROCKET42_SERVER_MODE == "frames"
local NCX = cfg.ncx.arrival
local function player(id, pos, bucket) P[id] = { pos = pos or { x = NCX.x + 3, y = NCX.y, z = NCX.z }, bucket = bucket or 0, visible = true, frozen = false, ghost = false, hurt = true, log = {}, tp = {} } end
--- the riders' games: each moves its body with its ship (its feet 1.6 m under the eye) while it flies
local flying = {}
local function games(ms)
    local t1 = H.now + ms
    while H.now < t1 do
        H.run(math.min(t1, H.now + 100))
        for id, f in pairs(flying) do
            if P[id] and not f.stop then
                local p = RK.at(f.dir, unix() - f.T0)
                local x, y, z = RK.point(p, 2.6, 0.5, 1.25)
                P[id].pos = { x = x, y = y, z = z - 1.62 }
            end
        end
    end
end
local function takeOff(id, ok, why)
    local s = last("crystal_palace:rocket:ride", id)
    H.deliver("crystal_palace:rocket:view", id, { id = s.id, ok = ok ~= false, why = why })
    if ok ~= false then flying[id] = { dir = s.dir, T0 = s.T0, id = s.id } end
    return s
end
local function release(id) flying[id] = nil end

TriggerEvent("onResourceStart", "crystal_palace")
H.run(H.now + 100)
check("r42 rocket server: the start line (the way, the times, who flies it)", H.find("rocket: 0%.45%.0: the ship's way 1%.2%.0: up 83 s, down 70 s; lift%-off 20 s after boarding, undocking 16 s; riders join until 8 s before; 44 seats; "
    .. "/shuttle flies it, so do booked flights") ~= nil)

-- 1. /shuttle at NCX: up
player(1)
H.command("shuttle", 1)
games(300)
local s1 = last("crystal_palace:rocket:ride", 1)
check("r42 rocket server: /shuttle at the terminal boards the rocket: the player's game told the way, the departure, the seat", s1 and s1.op == "start" and s1.dir == "up" and s1.seat == "5A"
    and math.abs(s1.T0 - s1.now - 20) < 0.5, s1)
check("r42 rocket server: the body unseen, non-solid, held still, falls not hurting; the palace's rules leave it alone", P[1].visible == false and P[1].ghost == true and P[1].frozen == true and P[1].hurt == false
    and CrystalPalace.bodyAway(1) == "flying in the rocket" and RR.riding(1) ~= nil)
local fl = last("crystal_palace:rocket:flights", -1)
check("r42 rocket server: everyone hears of the flight (its launch is seen from the ground)", fl and #fl.list == 1 and fl.list[1].dir == "up" and fl.list[1].T0 == s1.T0 and fl.now ~= nil)
H.command("shuttle", 1)
games(200)
check("r42 rocket server: a second /shuttle in the rocket is refused", (notes[1] or {})[#(notes[1] or {})] == "Shuttle: already in the rocket", notes[1] and notes[1][#notes[1]])
takeOff(1)
games(500)
-- another boards while it waits: the same flight; a third too late: the next
player(2, { x = NCX.x - 2, y = NCX.y + 1, z = NCX.z })
H.command("shuttle", 2)
games(300)
local s2 = takeOff(2)
check("r42 rocket server: a friend boarding while it waits flies along (the same departure), in the next window seat", s2.key == s1.key and s2.T0 == s1.T0 and s2.seat == "4A" and H.find("%(joins it%)") ~= nil, s2)
games((s1.T0 - unix() - 7.0) * 1000)
player(3, { x = NCX.x - 2, y = NCX.y + 1, z = NCX.z })
H.command("shuttle", 3)
games(300)
local s3 = takeOff(3)
check("r42 rocket server: who comes 7 s before the lift-off flies with the next one", s3.key ~= s1.key and s3.T0 > s1.T0 + 10 and s3.seat == "5A", s3)
-- the jump: the palace's bucket, the body held again
games((s1.T0 + RK.JUMP.up + 0.2 - unix()) * 1000)
check("r42 rocket server: Night City's bucket until the jump", P[1].bucket == 0)
games(900)
check("r42 rocket server: over the jump into the palace's bucket -- and the body, let go by that, held again: unseen, non-solid, still", P[1].bucket == cfg.bucket and P[2].bucket == cfg.bucket and P[3].bucket == 0
    and P[1].visible == false and P[1].ghost == true and P[1].frozen == true and P[1].hurt == false and #buckets == 2, P[1])
games(800)
if FRAMES then
    check("r42 rocket server: ... and seen by the other riders in their seats again as soon as Open77 has them there (refused at first)", P[1].visible == true and P[2].visible == true
        and H.find("ride #1: player 1 in bucket 77 over the jump$") ~= nil and H.find("ride #1: player 1 is seen by the other riders again") ~= nil, P[1])
end
games((s1.T0 + RK.T1.up - 2 - unix()) * 1000)
H.deliver("crystal_palace:rocket:stand", 1, { id = s1.id })
games(500)
check("r42 rocket server: E before the dock does nothing", last("crystal_palace:rocket:release", 1) == nil and RR.riding(1) ~= nil)
games(3000)
check("r42 rocket server: docked (logged), the riders still aboard until they stand up", H.find("ride #1: player 1 is docked at the Sky Port, 83%.%d s after the lift%-off") ~= nil and RR.riding(1).arrived == true and #P[1].tp == 0)
H.deliver("crystal_palace:rocket:stand", 1, { id = s1.id })
games(250)
local rel = last("crystal_palace:rocket:release", 1)
check("r42 rocket server: E: their game told to let go under black; the body solid while still unseen", rel and rel.id == s1.id and P[1].ghost == false and P[1].visible == false)
release(1)
games(settleMs + 1500)
local at = P[1].tp[1]
local _, _, sx, sy = RK.seat("5A")
check("r42 rocket server: ... stood up in the docked cabin's aisle by their own row, facing its nose, without the platform's fade: seen, solid, free", at and math.abs(at.x - (L.cabin.x - (sy + 0.35))) < 0.01
    and math.abs(at.y - (L.cabin.y + 0.28)) < 0.01 and math.abs(at.z - (L.cabin.z + 0.06)) < 0.001 and at.heading == 90 and at.fade == false and P[1].visible and not P[1].ghost and not P[1].frozen
    and P[1].bucket == cfg.bucket and RR.riding(1) == nil and CrystalPalace.bodyAway(1) == nil, at)
local en = last("crystal_palace:rocket:ride", 1)
check("r42 rocket server: their game told it is over; told about the airlock", en.op == "end" and en.id == s1.id and notes[1][#notes[1]]:find("The airlock is at the front of the cabin", 1, true) ~= nil)
games(21000)
check("r42 rocket server: falls hurt again once the landing is over", P[1].hurt == true)
H.command("shuttle", 1)
games(300)
local d1 = last("crystal_palace:rocket:ride", 1)
check("r42 rocket server: the way down once the cooldown is over", d1.dir == "down" and d1.op == "start")
-- the second rider never presses E: stood up after standS
games((s1.T0 + RK.T1.up + cfg.rocket.standS + 4 - unix()) * 1000)
check("r42 rocket server: a rider who never presses E is stood up after 90 s", RR.riding(2) == nil and #P[2].tp == 1 and P[2].visible and H.find("ride #2: player 2's flight is over %(the time aboard was up%)") ~= nil)
release(2)

-- 2. down (player 1 is on the way): the city's bucket at the jump, the terminal at the end
check("r42 rocket server: down: undocking 16 s after boarding", math.abs(d1.T0 - d1.now - 16) < 0.5)
check("r42 rocket server: a game that never answers: after 15 s the way flights went before (the docked cabin, its seat, its messages), the body given back first", RR.riding(1) == nil
    and H.find("ride #%d+: player 1's game does not fly the ride %(no answer in 15000 ms%): the flight goes the old way") ~= nil and H.find("shuttle #1: player 1 boards at") ~= nil, { RR.riding(1) and "still riding" })
games(60000)
check("r42 rocket server: ... and that one lands at NCX as before", P[1].bucket == 0 and math.abs(P[1].pos.x - NCX.x) < 5 and P[1].visible and not P[1].frozen)
-- player 2 flies down properly
H.command("shuttle", 2)
games(300)
local d2 = takeOff(2)
check("r42 rocket server: /shuttle on the palace boards the way down", d2.dir == "down" and d2.op == "start")
games((d2.T0 + RK.JUMP.down + 2.5 - unix()) * 1000)
check("r42 rocket server: down: Night City's bucket over the jump, the body held again" .. (FRAMES and " (and seen in its seat again)" or ""), P[2].bucket == 0 and P[2].visible == FRAMES and P[2].frozen == true)
games((d2.T0 + RK.T1.down + 1 - unix()) * 1000)
H.deliver("crystal_palace:rocket:stand", 2, { id = d2.id })
games(300)
release(2)
games(settleMs + 1500)
check("r42 rocket server: down on the mount, E: set down in NCX's terminal, seen, solid and free", math.abs(P[2].pos.x - NCX.x) < 0.01 and math.abs(P[2].pos.z - NCX.z) < 0.01 and P[2].visible and not P[2].ghost and not P[2].frozen
    and P[2].bucket == 0 and saidTo(2, "Welcome home"), P[2].pos)

-- 3. a game that says it cannot: the old way at once, up
games(25000)
H.command("shuttle", 2)
games(300)
takeOff(2, false, "this game has no scripted cameras (Open77.camera)")
games(settleMs + 2500)
check("r42 rocket server: a game that says it cannot fly: aboard the docked shuttle the old way at once (up: no walk back to the terminal needed)", RR.riding(2) == nil and P[2].bucket == cfg.bucket
    and H.find("player 2's game does not fly the ride %(this game has no scripted cameras") ~= nil and P[2].frozen == false and P[2].visible == true, P[2].pos)
games(45000)

-- 4. E twice: skipped; a placement refused twice, then the Sky Deck
player(4)
H.command("shuttle", 4)
games(300)
local s4 = takeOff(4)
games((s4.T0 + 12 - unix()) * 1000)
failTravel = 2
H.deliver("crystal_palace:rocket:skip", 4, { id = s4.id })
games(200)
release(4)
games(8000 + settleMs)
local st = cfg.station.arrival
check("r42 rocket server: E twice over the city: skipped to the palace (its bucket); the aisle refused twice: the Sky Deck instead", P[4].bucket == cfg.bucket and math.abs(P[4].pos.x - st.x) < 0.01 and P[4].visible and not P[4].frozen
    and H.find("ride #%d+: player 4 skips the flight at 12%.%d s") ~= nil and H.find("again in 2 s %(2%)") ~= nil, P[4].pos)

-- 5. a body that stays behind: the server ends the ride where it was going
player(5)
H.command("shuttle", 5)
games(300)
local s5 = takeOff(5)
games((s5.T0 + 54 - unix()) * 1000)                     -- (r45: from 20 s after the jump on it is looked for)
flying[5].stop = true
P[5].pos = { x = NCX.x, y = NCX.y, z = NCX.z }
games(9000)
release(5)
games(settleMs + 2000)
check("r42 rocket server: a body not with the ship 5 s in a row: the ride ends, the rider set down at the palace", RR.riding(5) == nil and P[5].bucket == cfg.bucket and P[5].visible and H.find("the body was not with the ship") ~= nil, P[5].pos)

-- 6. leaving in flight; words from nowhere; the resource stopping
player(6)
H.command("shuttle", 6)
games(300)
local s6 = takeOff(6)
games(3000)
source = 6
P[6] = nil
flying[6] = nil
TriggerEvent("playerDropped")
games(1500)
check("r42 rocket server: a rider who leaves the server: their seat free again, nothing left", RR.riding(6) == nil and H.find("ride #%d+: player 6 dropped in flight") ~= nil)
H.deliver("crystal_palace:rocket:skip", 1, { id = 999 })
H.deliver("crystal_palace:rocket:view", 1, "nonsense")
games(200)
check("r42 rocket server: stray and broken messages dropped (logged)", H.find("player 1 sent a stray skip %(999%): dropped") ~= nil and H.find("player 1 sent a stray view answer %(string%): dropped") ~= nil)
player(7)
H.command("shuttle", 7)
games(300)
takeOff(7)
games(2000)
if ROCKET42_SERVER_MODE == "frames" then
    local q = plays[#plays]
    check("r42 rocket server: with framed placements the rider is seen in their seat of the flying cabin by everyone", q.id == 7 and q.profile == "chair" and q.opts.frame == RK.frameName(last("crystal_palace:rocket:ride", 7).key)
        and q.anchor.x == 2.6 and P[7].visible == true, q.opts)
else
    check("r42 rocket server: without framed placements riders are unseen (said once)", P[7].visible == false and H.count("riders are not seen by the others in the cabin") == 1)
end
-- 7. an error in a ride's own loop: logged, and its rider set down where the flight goes (nobody is left in the ship)
player(8)
H.command("shuttle", 8)
games(300)
local s8 = takeOff(8)
games((s8.T0 + 10 - unix()) * 1000)
P[8].breaks = true
games(2500)
release(8)
games(settleMs + 2500)
check("r42 rocket server: an error in a ride's loop: logged, the rider set down at the palace, seen, solid and free", RR.riding(8) == nil and P[8].bucket == cfg.bucket and P[8].visible
    and not P[8].ghost and not P[8].frozen and #P[8].tp >= 1 and H.find("ERROR in player 8's flight: .*a stand%-in error") ~= nil and H.find("player 8's flight is over %(an error here%): set down at the Sky Port") ~= nil, P[8])
H.command("cp_rocket", 0)
games(100)
check("r42 rocket server: /cp_rocket prints the flights and the counts", H.find("rocket 0%.45%.0: on; %d+ flight%(s%), %d+ rider%(s%) %(2 joined one%), %d+ flown, 3 docked, 1 landed, 1 skipped, 1 lost, 2 the old way, 1 left, 0 not set down, 0 refused, 1 error%(s%)") ~= nil, { select(2, H.find("rocket 0%.42%.1: on")) })
TriggerEvent("onResourceStop", "crystal_palace")
games(settleMs + 500)
check("r42 rocket server: the resource stops in a flight: the rider seen, solid and free, moved to where they were going", P[7].visible and not P[7].frozen and not P[7].ghost and P[7].bucket == cfg.bucket, P[7].pos)
check("r42 rocket server: no Lua errors", (H.errors or 0) == 0, H.errors)
return results
end
return T
