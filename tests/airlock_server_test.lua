-- crystal_palace server: the Sky Deck's airlock (server/airlock.lua, r26) with the doors it rides on (server/doors.lua).
-- Run by run_tests.py after harness.lua, shared/station.lua and shared/config.lua, with server/main.lua, server/hotel.lua,
-- server/doors.lua and server/airlock.lua. Players are fake positions with buckets; the asks, the door reports and the
-- games' timings arrive as network events; the server's sounds (Play3DSound), steam (Open77.effects.create), messages to
-- the games and notices are recorded with the simulated clock, so the cycle's timing is checked to the millisecond.
-- AIRLOCK_MODE: nil (the full server), "noapi" (a server without Play3DSound and Open77.effects), "david" (the other voice).
local L = CrystalPalace.layout
local cfg = CrystalPalace.config
local MODE = AIRLOCK_MODE
local P = {}
local notes = {}
local allowedPerms = {}
local sounds, destroyed, jets = {}, {}, {}
local nextHandle, nextFx = 100, 5000

if MODE == "david" then cfg.airlock.voice = "david" end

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
        teleport = function() return nil, "not in this test" end,
    },
    routingBuckets = {
        getPlayer = function(id) return P[id] and P[id].bucket or nil end,
        setPlayer = function(id, b) if not P[id] then return false, "invalid_player" end P[id].bucket = b return true end,
    },
    notifications = { send = function(id, n) notes[id] = notes[id] or {} table.insert(notes[id], n.message) return 1 end },
    acl = { isAllowed = function(id, perm) return allowedPerms[id] ~= nil and allowedPerms[id][perm] == true end },
    environment = { setTime = function() return nil, "environment_unavailable" end },
}
if MODE ~= "noapi" then
    Open77.effects = {
        create = function(def)
            if type(def) ~= "table" or type(def.effect) ~= "string" or type(def.position) ~= "table" then return nil, "invalid_argument" end
            nextFx = nextFx + 1
            jets[#jets + 1] = { id = tostring(nextFx), def = def, at = H.now }
            return tostring(nextFx)
        end,
    }
    function Play3DSound(asset, position, options)
        if type(asset) ~= "string" or not asset:match("^audio/[%w_]+%.mp3$") then return nil, "audio_asset_not_declared_or_unsafe" end
        nextHandle = nextHandle + 1
        sounds[#sounds + 1] = { h = nextHandle, asset = asset, position = position, options = options, at = H.now }
        return nextHandle
    end
    function DestroySound(h) destroyed[h] = H.now return true end
end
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
local acfg = cfg.airlock
local VOICE = MODE == "david" and "david" or "zira"
local OPEN_MS = math.floor(acfg.sounds.pressure.speechEnds[VOICE] * 1000 + acfg.openBeatMs + 0.5)
local D = nil
for _, d in ipairs(L.doors) do if d.id == "D028" then D = d end end
local ROOM = nil
for _, d in ipairs(L.doors) do if d.kind == "hotel room" then ROOM = d break end end
local function at(id, pt, bucket) P[id] = { pos = { x = pt.x, y = pt.y, z = pt.z }, bucket = bucket or cfg.bucket } end
local function spot(dx, dy) return { x = D.cx + dx, y = D.cy + dy, z = D.z + 0.05 } end
local function says(id, from, doorId, isOpen)
    for i = from + 1, #H.sent do
        local s = H.sent[i]
        if s.name == "crystal_palace:doors:set" and s.to == id and not s.payload.snapshot and s.payload.doors
            and s.payload.doors[doorId] == isOpen then return s end
    end
    return nil
end
local function soundsSince(from, pattern)
    local out = {}
    for i = from + 1, #sounds do if not pattern or sounds[i].asset:find(pattern) then out[#out + 1] = sounds[i] end end
    return out
end
local function jetsSince(from)
    local out = {}
    for i = from + 1, #jets do out[#out + 1] = jets[i] end
    return out
end
local function near(a, b, eps) return math.abs(a - b) <= (eps or 1e-6) end
local function lit(text) return (text:gsub("[%^%$%(%)%%%.%[%]%*%+%-%?]", "%%%0")) end
local function countFrom(pattern, from)
    local n = 0
    for i = (from or 0) + 1, #H.logs do if H.logs[i]:find(pattern) then n = n + 1 end end
    return n
end

check("r26: the Sky Deck's gate D028 is in the station list (a gate at the deck)", D ~= nil and D.kind == "gate" and D.name == "sky deck gate")

-- boot
TriggerEvent("onResourceStart", "crystal_palace")
H.run(H.now + 10)
if MODE == "noapi" then
    check("r26 (no audio/effects API): the start line says so",
        H.find("airlock: on %-%- 1 door%(s%): D028 sky deck gate %(arrivals from its back, 18 jets%); .-sounds NO Play3DSound .-steam NO Open77%.effects") ~= nil)
else
    check("r26: the start line: on, one door with its 18 jets, the timings, the voice, the sounds and the steam",
        H.find(lit(("airlock: on -- 1 door(s): D028 sky deck gate (arrivals from its back, 18 jets); opens %.2f s after the ask, "
            .. "the line 0.8 s after it opens, holds open 8.5 s; voice %s; sounds Play3DSound (audio/airlock_vent.mp3, "
            .. "audio/airlock_pressure_%s.mp3, audio/airlock_release.mp3, audio/airlock_welcome_%s.mp3, "
            .. "audio/airlock_departure_%s.mp3, audio/airlock_seal.mp3); steam Open77.effects (%s)")
            :format(OPEN_MS / 1000, VOICE, VOICE, VOICE, VOICE, acfg.steam.effect))) ~= nil,
        (select(2, H.find("airlock: on"))))
end

-- the holes: 9 round the lock ring (back, gangway side), 9 round the bore's rim (front, deck side), none in the floor
local A = CrystalPalace.airlocks.D028
local backN, frontN, okGeom, okDir, okQuat, minZ = 0, 0, true, true, true, math.huge
local function qrot(q, v)          -- rotate v by unit quaternion q
    local ux, uy, uz, w = q.x, q.y, q.z, q.w
    local tx = 2 * (uy * v.z - uz * v.y)
    local ty = 2 * (uz * v.x - ux * v.z)
    local tz = 2 * (ux * v.y - uy * v.x)
    return { x = v.x + w * tx + (uy * tz - uz * ty), y = v.y + w * ty + (uz * tx - ux * tz), z = v.z + w * tz + (ux * ty - uy * tx) }
end
for _, j in ipairs(A.jets) do
    local p = j.position
    local r = math.sqrt((p.x - D.x) ^ 2 + (p.z - (D.z + 0.95)) ^ 2)
    minZ = math.min(minZ, p.z)
    if j.face == "back" then
        backN = backN + 1
        if not (near(p.y, D.y - 0.45, 1e-6) and near(r, 1.25, 1e-6)) then okGeom = false end
        if not (j.dir.y < -0.5) then okDir = false end
    else
        frontN = frontN + 1
        if not (near(p.y, D.y + 0.93, 1e-6) and near(r, 1.12, 1e-6)) then okGeom = false end
        if not (j.dir.y > 0.5) then okDir = false end
    end
    local q = j.orientation
    local len = math.sqrt(q.x ^ 2 + q.y ^ 2 + q.z ^ 2 + q.w ^ 2)
    local z = qrot(q, { x = 0, y = 0, z = 1 })
    if not (near(len, 1, 1e-9) and near(z.x, j.dir.x, 1e-9) and near(z.y, j.dir.y, 1e-9) and near(z.z, j.dir.z, 1e-9)) then okQuat = false end
end
check("r26: 18 holes: 9 on the lock ring 0.45 m before the door (r 1.25), 9 on the bore's rim 0.93 m behind it (r 1.12)",
    backN == 9 and frontN == 9 and okGeom, ("%d %d"):format(backN, frontN))
check("r26: the back jets blow towards the gangway, the front ones over the deck", okDir)
check("r26: every jet's orientation is a unit quaternion that turns the effect's +Z onto its direction", okQuat)
check("r26: no hole in the floor (all 0.15 m or more above it)", minZ >= D.z + 0.15, minZ - D.z)
check("r26: six groups of three, each group on both faces", #A.groups == 6 and (function()
    for _, g in ipairs(A.groups) do
        local f = {}
        for _, j in ipairs(g) do f[j.face] = true end
        if #g ~= 3 or not (f.back and f.front) then return false end
    end
    return true end)())
check("r26: the seal puffs: the three holes over the bore on each face", #A.sealJets == 6)

-- 1. hello: the snapshot names the airlocks (the games turn the door's own opening off)
at(1, spot(0, -2.0))                         -- on the gangway (the back, arrivals' side), 2 m off
at(2, spot(0.5, 5.0))                        -- on the deck, 5 m off
at(3, spot(-3.0, -6.0))                      -- further down the gangway
local s0 = #H.sent
H.deliver("crystal_palace:doors:hello", 1, { version = "0.18.0", doors = #L.doors, backend = "available" })
H.deliver("crystal_palace:doors:hello", 2, { version = "0.18.0", doors = #L.doors, backend = "available" })
H.run(H.now + 300)
local snap
for i = s0 + 1, #H.sent do if H.sent[i].to == 1 and H.sent[i].payload.snapshot then snap = H.sent[i].payload end end
check("r26: the doors' snapshot names the airlock (D028) and nothing else", snap and snap.airlocks and snap.airlocks.D028 == true and
    (function() local n = 0 for _ in pairs(snap.airlocks) do n = n + 1 end return n == 1 end)())

if MODE == "noapi" then
    -- a server without the sound and effects APIs: the cycle still opens the door, the failures are logged once
    local s1, l1 = #H.sent, #H.logs
    H.deliver("crystal_palace:airlock:request", 1, { door = "D028", how = "F" })
    H.run(H.now + OPEN_MS - 50)
    check("r26 (no API): the door stays shut through the cycle", says(1, s1, "D028", true) == nil)
    H.run(H.now + 100)
    check("r26 (no API): ...and opens for everyone at its end", says(1, s1, "D028", true) and says(2, s1, "D028", true))
    check("r26 (no API): the missing sounds and steam are logged once each",
        H.count("airlock: sound vent failed: this server has no Play3DSound") == 1 and H.count("airlock: steam failed: this server has no Open77%.effects") == 1)
    H.run(H.now + 12000)
    check("r26 (no API): no task errors", (H.errors or 0) == 0, H.errors)
    return results
end

-- 2. an arrival asks (F on the gangway side): the cycle starts at once, the door opens openDelay later
local s1, l1, snd1, jet1 = #H.sent, #H.logs, #sounds, #jets
local t0 = H.now
H.deliver("crystal_palace:airlock:request", 1, { door = "D028", how = "F" })
H.run(H.now)
check("r26: the ask starts the cycle, logged with who, the side and when it opens",
    H.find(lit(("airlock: D028 sky deck gate CYCLING in bucket 77 for player 1 (arriving, from its back; F, 2.0 m away) -- it opens in %.2f s")
        :format(OPEN_MS / 1000)), l1) ~= nil, (select(2, H.find("CYCLING", l1))))
local v = soundsSince(snd1)
check("r26: at once: the vent and the announcer's pressure line, at the bore, for bucket 77, 4 m full / 40 m silent",
    #v == 2 and v[1].asset == "audio/airlock_vent.mp3" and v[2].asset == "audio/airlock_pressure_" .. VOICE .. ".mp3" and
    v[1].at == t0 and v[2].at == t0 and near(v[1].position.x, D.x) and near(v[1].position.y, D.y) and near(v[1].position.z, D.z + 0.95) and
    v[1].options.bucket == 77 and v[1].options.minDistance == 4.0 and v[1].options.maxDistance == 40.0 and
    near(v[1].options.duration, acfg.sounds.vent.seconds) and near(v[2].options.duration, acfg.sounds.pressure.seconds[VOICE]) and
    near(v[1].options.volume, 0.75) and near(v[2].options.volume, 1.0), #v)
check("r26: the asker is told the airlock is cycling", notes[1] and notes[1][#notes[1]] == "Airlock cycling -- stand by.")
H.run(t0 + 700)
local j1 = jetsSince(jet1)
local groupsAt, ttlEnds, okDef = {}, {}, true
for _, j in ipairs(j1) do
    groupsAt[j.at] = (groupsAt[j.at] or 0) + 1
    ttlEnds[j.at + j.def.ttlMs] = true
    if j.def.effect ~= acfg.steam.effect or j.def.bucket ~= 77 or j.def.streamingRadius ~= 60.0 then okDef = false end
end
local starts = {}
for at_ in pairs(groupsAt) do starts[#starts + 1] = at_ - t0 end
table.sort(starts)
check("r26: the steam: 18 jets in six groups of three, 125 ms apart (they fight, not pulse together)",
    #j1 == 18 and #starts == 6 and starts[1] == 0 and starts[6] == 625 and (function()
        for _, n in pairs(groupsAt) do if n ~= 3 then return false end end return true end)(), table.concat(starts, " "))
check("r26: ...every jet the Cynosure steam jet in bucket 77, all ending together 0.9 s after the door opens", okDef and
    (function() local n = 0 for k in pairs(ttlEnds) do n = n + 1 if k ~= t0 + OPEN_MS + 900 then return false end end return n == 1 end)())

-- 3. asks during the cycle: one cycle, the busy note once
local l2 = #H.logs
local n2 = #(notes[3] or {})
at(2, spot(0.5, 2.5))                        -- on the deck, at the door
H.deliver("crystal_palace:airlock:request", 2, { door = "D028", how = "interact" })
at(3, spot(0.3, -1.0))
H.deliver("crystal_palace:airlock:request", 3, { door = "D028", how = "F" })
H.run(H.now + 50)
H.deliver("crystal_palace:airlock:request", 3, { door = "D028", how = "interact" })
H.run(H.now + 50)
check("r26: asks while it cycles start no second cycle", H.count("CYCLING") == 1 and countFrom("cycling already in bucket 77", l2) == 3)
check("r26: ...the busy note told once per player in busyNoteMs", #(notes[3] or {}) == n2 + 1 and notes[3][#notes[3]] == "The airlock is cycling -- stand by.")

-- 4. the door stays shut until the line's end, then opens for everyone; the release 150 ms later; the welcome 800 ms later
H.run(t0 + OPEN_MS - 1)
check("r26: shut through the whole pressure line", says(1, s1, "D028", true) == nil)
H.run(t0 + OPEN_MS)
local o1, o2 = says(1, s1, "D028", true), says(2, s1, "D028", true)
check("r26: opens for everyone in the bucket exactly when the line has ended and a beat", o1 and o2 and o1.at == t0 + OPEN_MS and
    H.find("doors: D028 sky deck gate OPEN in bucket 77 %(the airlock cycled for player 1 %(arriving%)%)", l1) ~= nil)
local snd2, jet2 = #sounds, #jets
H.run(t0 + OPEN_MS + 150)
local rel = soundsSince(snd2, "release")
check("r26: the release sound 150 ms after the open went out (the games' doors start to move then)", #rel == 1 and rel[1].at == t0 + OPEN_MS + 150 and
    near(rel[1].options.duration, acfg.sounds.release.seconds))
local j2 = jetsSince(jet2)
check("r26: ...with a burst out of all 18 holes for 3.2 s", #j2 == 18 and j2[1].def.ttlMs == 3200 and j2[1].at == t0 + OPEN_MS + 150)
H.run(t0 + OPEN_MS + 800)
local wel = soundsSince(snd2, "welcome")
check("r26: the arrival hears 'Operation completed. Operation completed. Welcome to the Crystal Palace.' 0.8 s after it opens",
    #wel == 1 and wel[1].asset == "audio/airlock_welcome_" .. VOICE .. ".mp3" and wel[1].at == t0 + OPEN_MS + 800 and #soundsSince(snd2, "departure") == 0)

-- 5. an ask at the open door: nothing to cycle
local l5 = #H.logs
H.deliver("crystal_palace:airlock:request", 2, { door = "D028", how = "F" })
H.run(H.now + 10)
check("r26: an ask at the open airlock: nothing (logged)", H.find("airlock: player 2 %(F%) at D028: open already in bucket 77", l5) ~= nil and H.count("CYCLING") == 1)

-- 6. it holds open 8.5 s (the line done), not the doors' 5 s; then shuts once the doorway is clear; the seal lines up
local tOpen = t0 + OPEN_MS
at(1, spot(0, 6))
at(2, spot(0.5, 6))
at(3, spot(0, 6))
H.run(tOpen + 8400)
check("r26: still open 8.4 s after it opened (an ordinary door shuts at 5 s; the welcome ends ~6.9 s after the open)",
    CrystalPalace.doorOpenIn(77, "D028") and says(1, s1, "D028", false) == nil)
local snd6, jet6, l6 = #sounds, #jets, #H.logs
H.run(tOpen + 8800)
local shut = says(1, s1, "D028", false)
check("r26: shuts for everyone 8.5 s after it opened (the tick after), the doorway clear", shut and shut.at >= tOpen + 8500 and shut.at <= tOpen + 8750,
    shut and (shut.at - tOpen))
local tShut = shut and shut.at or 0
H.run(tShut + 1300)
local seal = soundsSince(snd6, "seal")
check("r26: the seal starts 0.36 s after the close (its clunk at 0.84 s lands on the lock at 1.2 s: config, nothing measured yet)",
    #seal == 1 and seal[1].at == tShut + 360 and H.find("the seal's clunk lined up with the lock at 1%.20 s %(config closeAnimMs", l6) ~= nil,
    #seal > 0 and (seal[1].at - tShut))
local j6 = jetsSince(jet6)
check("r26: ...and the puff from the six holes over the bore when the lock bites, for 1.6 s", #j6 == 6 and j6[1].at == tShut + 1200 and j6[1].def.ttlMs == 1600)

-- 7. the games time the door: the seal lines up with what they measured (median), nonsense dropped
local l7 = #H.logs
H.deliver("crystal_palace:airlock:timing", 1, { door = "D028", action = "close", ms = 1500, moving = 1450, fields = { openingSpeed = 1, doorType = "HINGED" } })
H.run(H.now + 10)
H.deliver("crystal_palace:airlock:timing", 2, { door = "D028", action = "close", ms = 1700, moving = 1640 })
H.run(H.now + 10)
H.deliver("crystal_palace:airlock:timing", 3, { door = "D028", action = "close", ms = 1600 })
H.deliver("crystal_palace:airlock:timing", 2, { door = "D028", action = "close", ms = 99999 })
H.deliver("crystal_palace:airlock:timing", 2, { door = "D999", action = "close", ms = 1200 })
H.deliver("crystal_palace:airlock:timing", 2, { door = "D028", action = "explode", ms = 1200 })
H.deliver("crystal_palace:airlock:timing", 2, { door = "D028", action = "open", ms = 0 / 0 })
H.run(H.now + 10)
check("r26: the games' timings are logged with the door's own fields, the median kept",
    H.find("airlock: player 1's game: D028 shut in 1500 ms %(moving 1450 ms%) %[doorType=HINGED, openingSpeed=1%] %-%- the seal lines up with now 1500 ms %(median of 1%)", l7) ~= nil and
    H.find("the seal lines up with now 1600 ms %(median of 3%)", l7) ~= nil and #A.timing.close == 3)
check("r26: ...too long, another door, another action, not a number: dropped", #A.timing.open == 0 and #A.timing.close == 3)

-- 8. a departure (asked from the deck): "... Have a safe flight."; the seal now on the measured 1.6 s
at(2, spot(0.2, 1.5))
local snd8, l8 = #sounds, #H.logs
local t8 = H.now
H.deliver("crystal_palace:airlock:request", 2, { door = "D028", how = "interact" })
H.run(t8 + OPEN_MS + 900)
check("r26: asked from the deck: leaving, and the departure line", H.find("for player 2 %(leaving, from its front", l8) ~= nil and
    #soundsSince(snd8, "departure") == 1 and #soundsSince(snd8, "welcome") == 0)
at(2, spot(0.2, 6))
local s9 = #H.sent
H.run(H.now + 9000)
local shut2 = says(1, s9, "D028", false)
local snd9 = #sounds
H.run((shut2 and shut2.at or H.now) + 1000)
local seal2 = {}
for _, s in ipairs(sounds) do if s.asset:find("seal") and shut2 and s.at > shut2.at then seal2[#seal2 + 1] = s end end
check("r26: the next seal lines up with the measured closing (1.6 s - 0.84 s = 0.76 s after the close)",
    #seal2 == 1 and shut2 and seal2[1].at == shut2.at + 760, #seal2 > 0 and shut2 and (seal2[1].at - shut2.at))

-- 9. refusals: too far, another level, too many, another bucket, not an airlock
local l9 = #H.logs
at(4, spot(0, -6.0))
H.deliver("crystal_palace:airlock:request", 4, { door = "D028", how = "F" })
at(5, { x = D.cx, y = D.cy - 1, z = D.z - 9 })
H.deliver("crystal_palace:airlock:request", 5, { door = "D028", how = "F" })
at(6, spot(0, -1), 0)
H.deliver("crystal_palace:airlock:request", 6, { door = "D028", how = "F" })
H.run(H.now + 10)
check("r26: refused: 6 m away, another level, a bucket that is not the palace's -- no cycle",
    H.find("airlock: REFUSED player 4 .-D028 sky deck gate: 6%.0 m away %(reach 4%.0%)", l9) ~= nil and
    H.find("airlock: REFUSED player 5 .-: on another level", l9) ~= nil and
    H.find("airlock: REFUSED player 6 .-: bucket 0 is not the palace's", l9) ~= nil and countFrom("CYCLING", l9) == 0)
at(7, spot(0, -1))
local l10 = #H.logs
for _ = 1, 3 do H.deliver("crystal_palace:airlock:request", 7, { door = "D028", how = "F" }) end
H.run(H.now + 1)
H.deliver("crystal_palace:airlock:request", 7, { door = "D028", how = "F" })
H.run(H.now + 10)
check("r26: a fourth ask within a second is refused (too many asks)", H.find("airlock: REFUSED player 7 .-too many asks", l10) ~= nil)
at(7, spot(0, 8))                            -- through and away: the doorway clear
H.deliver("crystal_palace:airlock:request", 7, { door = ROOM.id, how = "F" })
H.run(H.now + 10)
check("r26: an ask at an ordinary door is logged and does nothing", H.find("airlock: player 7 asked to cycle " .. ROOM.id .. " %(F%): not an airlock") ~= nil)
H.run(H.now + 16000)       -- the cycle player 7 started: open, held, shut

-- 10. a game that opened the airlock itself (the policy did not hold): its report is the ask, its game keeps it shut
at(8, spot(0.4, -1.2))
local s10, l11 = #H.sent, #H.logs
H.deliver("crystal_palace:doors:report", 8, { door = "D028", open = true })
H.run(H.now + 20)
check("r26: a door report on the shut airlock starts its cycle and tells that game to keep it shut",
    says(8, s10, "D028", false) and H.find("CYCLING in bucket 77 for player 8 %(arriving, from its back; report: opened it", l11) ~= nil and
    not CrystalPalace.doorOpenIn(77, "D028"))
H.run(H.now + OPEN_MS + 100)
check("r26: ...and the door opens for everyone at the cycle's end", says(8, s10, "D028", true) ~= nil)
at(8, spot(0, 7))
H.run(H.now + 10000)

-- 11. other doors are untouched: a hotel room door opens at once and shuts at 5 s
at(9, { x = ROOM.cx + 0.6, y = ROOM.cy + 0.6, z = ROOM.z + 0.05 })
local s11 = #H.sent
H.deliver("crystal_palace:doors:report", 9, { door = ROOM.id, open = true })
H.run(H.now + 50)
local ro = says(9, s11, ROOM.id, true)
at(9, { x = ROOM.cx + 4, y = ROOM.cy, z = ROOM.z + 0.05 })
H.run(H.now + 5400)
local rs = says(9, s11, ROOM.id, false)
check("r26: an ordinary door still opens on the report and shuts 5 s later (no airlock sounds)", ro and rs and rs.at - ro.at >= 5000 and rs.at - ro.at <= 5300)

-- 12. operators: status, a cycle from the console, off (ordinary doors, every game told), on again
local l12 = #H.logs
H.command("cp_airlock", 0, { "status" })
H.run(H.now + 10)
check("r26: /cp_airlock status: the counts and the door's timings", H.find("airlock: on %-%- 1 door%(s%), voice " .. VOICE, l12) ~= nil and
    H.find("airlock: D028 sky deck gate at .-arrivals from its back; cycling: no; the door shuts in 1%.60 s %(measured, 3%)", l12) ~= nil)
local s12 = #H.sent
H.command("cp_airlock", 0, { "cycle", "D028" })
H.run(H.now + OPEN_MS + 50)
check("r26: /cp_airlock cycle D028 from the console: an arrival's cycle in the station's bucket, then open",
    H.find("CYCLING in bucket 77 for the console %(arriving", l12) ~= nil and says(1, s12, "D028", true) ~= nil)
H.run(H.now + 10000)
local s13, l13 = #H.sent, #H.logs
H.command("cp_airlock", 0, { "off" })
H.run(H.now + 10)
local resent = 0
for i = s13 + 1, #H.sent do
    local p = H.sent[i].payload
    if p.snapshot and p.airlocks and next(p.airlocks) == nil then resent = resent + 1 end
end
check("r26: /cp_airlock off: every game on the station told (no airlocks)", resent >= 3 and H.find("airlock: /cp_airlock off by the console", l13) ~= nil, resent)
at(1, spot(0, -1.5))
local s14 = #H.sent
H.deliver("crystal_palace:doors:report", 1, { door = "D028", open = true })
H.run(H.now + 20)
check("r26: ...then D028 is an ordinary door: a report opens it at once, no cycle", says(1, s14, "D028", true) ~= nil and countFrom("CYCLING", l13) == 0)
at(1, spot(0, -6))
H.run(H.now + 6000)
H.command("cp_airlock", 0, { "on" })
H.run(H.now + 10)
local s15 = #H.sent
H.deliver("crystal_palace:doors:hello", 1, { version = "0.18.0", doors = #L.doors, backend = "available" })
H.run(H.now + 50)
local snapOn
for i = s15 + 1, #H.sent do if H.sent[i].to == 1 and H.sent[i].payload.snapshot then snapOn = H.sent[i].payload end end
check("r26: /cp_airlock on: the airlock again", snapOn and snapOn.airlocks and snapOn.airlocks.D028 == true)

-- 13. the sounds are released after they played (16 handles per resource)
H.run(H.now + 20000)
local undone = 0
for _, s in ipairs(sounds) do
    if not destroyed[s.h] or destroyed[s.h] < s.at + math.floor(s.options.duration * 1000) + 1500 then undone = undone + 1 end
end
check("r26: every sound handle is released 1.5 s after its clip ends", undone == 0 and #sounds > 0, undone)

-- 14. leaving
P[9] = nil
for _, fn in ipairs(H.handlers["playerDropped"] or {}) do source = 9 fn() end
H.run(H.now + 500)
check("r26: no task errors", (H.errors or 0) == 0, H.errors)
return results
end

return T
