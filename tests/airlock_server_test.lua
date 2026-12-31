-- crystal_palace server: the Sky Deck's airlock (server/airlock.lua, r26; r26b; r27: Cynosure's airlock door, the steam out
-- of its crevices) with the doors it rides on
-- (server/doors.lua). Run by run_tests.py after harness.lua, shared/station.lua and shared/config.lua, with
-- server/main.lua, server/hotel.lua, server/doors.lua and server/airlock.lua. Players are fake positions with buckets;
-- the asks, the door reports and the games' timings arrive as network events; the sounds -- r26b: the cues to the games
-- (crystal_palace:airlock:cue), r26: the server's Play3DSound -- the steam (Open77.effects.create), the messages to the
-- games and the notices are recorded with the simulated clock, so the cycle's timing is checked to the millisecond.
-- AIRLOCK_MODE: nil (the cues, the woman's voice), "michael" (the other voice), "serveraudio" (config airlock.audio =
-- "server": r26's Play3DSound), "noapi" (a server without Play3DSound and Open77.effects, config asking for the
-- server's sounds: the cues instead).
local L = CrystalPalace.layout
local cfg = CrystalPalace.config
local MODE = AIRLOCK_MODE
local P = {}
local notes = {}
local allowedPerms = {}
local sounds, destroyed, jets = {}, {}, {}
local nextHandle, nextFx = 100, 5000

if MODE == "michael" then cfg.airlock.voice = "michael" end
if MODE == "serveraudio" or MODE == "noapi" then cfg.airlock.audio = "server" end
local CUES = MODE ~= "serveraudio"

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

-- the sounds as one list, whichever way they went out: r26b's cues (one record per cue, with the games it went to) or the
-- server's Play3DSound handles
local function cueRecords()
    local bySeq, list = {}, {}
    for _, s in ipairs(H.sent) do
        if s.name == "crystal_palace:airlock:cue" then
            local p = s.payload
            local r = bySeq[p.seq]
            if not r then
                r = { h = p.seq, asset = p.file, position = p.at, at = s.at, pa = p.pa, payload = p, to = {}, n = 0,
                      options = { volume = p.volume, minDistance = p.full, maxDistance = p.hear, duration = p.seconds } }
                bySeq[p.seq] = r
                list[#list + 1] = r
            end
            if not r.to[s.to] then r.to[s.to] = true r.n = r.n + 1 end
        end
    end
    return list
end
local function allSounds() return CUES and cueRecords() or sounds end

local T = {}
function T.run()
local results = {}
local function check(name, cond, detail)
    results[#results + 1] = { name = name, ok = cond and true or false, detail = detail }
end
local acfg = cfg.airlock
local VOICE = MODE == "michael" and "michael" or "heart"
local OPEN_MS = math.floor(acfg.sounds.pressure.speechEnds[VOICE] * 1000 + acfg.openBeatMs + 0.5)
local HOLD_MS = acfg.holdOpenMs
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
    local all, out = allSounds(), {}
    for i = from + 1, #all do if not pattern or all[i].asset:find(pattern) then out[#out + 1] = all[i] end end
    return out
end
local function nSounds() return #allSounds() end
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
--- (r26b) the cue went to exactly these games
local function toExactly(r, ids)
    if not CUES then return true end
    local n = 0
    for _, id in ipairs(ids) do if not r.to[id] then return false end n = n + 1 end
    return r.n == n
end

check("r26: the Sky Deck's gate D028 is in the station list (a gate at the deck)", D ~= nil and D.kind == "gate" and D.name == "sky deck gate")
-- (r27) the Sky Port's two doors are Cynosure's airlock door (q305_airlock_doors): D028 turned half round (its chamber face
-- to the gangway, as the hatch's D712 is), the doorway's middle 1.25 m over its floor -- the machine's sounds play there
local HATCH
for _, d in ipairs(L.doors) do if d.id == "D712" then HATCH = d end end
local UP = 1.25
check("r27: D028 is Cynosure's airlock door, turned to face the gangway (yaw 180; the hatch D712 at yaw 0 faces it), 1.49 m "
    .. "wide, 2.57 m high; the doorway's middle 1.25 m up (config steam.centreUp)", D.yaw == 180 and HATCH and HATCH.yaw == 0 and
    near(D.w, 1.49, 1e-6) and near(D.h, 2.57, 1e-6) and acfg.steam.centreUp == UP and D.cx == D.x and D.cy == D.y and
    HATCH.y < D.y, { yaw = D.yaw, hatch = HATCH and HATCH.yaw })

-- boot
TriggerEvent("onResourceStart", "crystal_palace")
H.run(H.now + 10)
-- r28: the three docks' gates are airlocks (config.airlock.doors D028, D713, D715), each with the same 28 jets and 4 vapour
local JETS = "(arrivals from its front, 28 jets: 16 up the sides, 6 over and 6 under the leaf, both faces; 4 vapour)"
local THREE = "D028 sky deck gate " .. JETS .. ", D713 sky deck gate 2 " .. JETS .. ", D715 sky deck gate 3 " .. JETS
local FILES = ("audio/airlock_vent.mp3, audio/airlock_pressure_%s.mp3, audio/airlock_release.mp3, audio/airlock_welcome_%s.mp3, "
    .. "audio/airlock_departure_%s.mp3, audio/airlock_seal.mp3"):format(VOICE, VOICE, VOICE)
if MODE == "noapi" then
    check("r26b (no audio/effects API, config asking for the server's sounds): the start line says the games play them instead",
        H.find(lit("airlock: on -- 3 door(s): " .. THREE .. "; ") .. ".-" ..
            lit("sounds each game's own (cues to the games within 40 m: the machine at the door, the announcer as the station's PA, "
                .. "full within 12 m) -- config asks for the server's Play3DSound, which this server does not have (" .. FILES
                .. "); steam NO Open77.effects")) ~= nil, (select(2, H.find("airlock: on"))))
else
    check("r28: the start line: on, three doors (r28: each dock's gate), arrivals from their front (the gangway), its 28 jets in the crevices and 4 "
        .. "vapour, the timings, the voice, who plays the sounds, the steam, the door's move (3.0 s: the sliding door)",
        H.find(lit(("airlock: on -- 3 door(s): " .. THREE:gsub("%%", "%%%%") .. "; opens %.2f s "
            .. "after the ask, the line 0.8 s after it opens, holds open 14.0 s; voice %s; sounds %s (%s); steam "
            .. "Open77.effects (%s, out of the door's crevices); the door moves in 3.0 s (config, until the games time it)")
            :format(OPEN_MS / 1000, VOICE, CUES and "each game's own (cues to the games within 40 m: the machine at the door, "
                .. "the announcer as the station's PA, full within 12 m)" or "the server's Play3DSound", FILES,
                acfg.steam.effect))) ~= nil, (select(2, H.find("airlock: on"))))
end

-- (r27) the crevices of Cynosure's airlock door, as measured in NCWE Studio (world/crystal_palace.layout.json
-- r27.airlock.door, in the door's frame from its pivot, which stands 0.072 m over the floor): its leaf 0.685 m either side
-- of the middle; a 6 cm groove up each side (0.715 m out, its bottom 0.073 m from the door's plane, 0.25..2.25 m over the
-- pivot); a band over the leaf (2.42 m over the pivot, 0.50 m either side, 0.053 m deep) and one under it (0.09 m); the
-- jambs 0.745 m out. The same on both faces. The jets sit in them and blow out of the face.
local A = CrystalPalace.airlocks.D028
local S = acfg.steam
local LEAF, JAMB, BAND, LIFT = 0.685, 0.745, 0.50, 0.072
check("r27: the config's crevices are the measured ones (metres from the door's floor: the grooves 0.715 m out, 0.073 m "
    .. "deep, 0.322..2.322 m up; the band over the leaf 2.492 m up and under it 0.162 m, 0.053 m deep)",
    S.sides.across == 0.715 and S.sides.depth == 0.073 and near(S.sides.from, 0.25 + LIFT, 1e-9) and
    near(S.sides.to, 2.25 + LIFT, 1e-9) and near(S.top.up, 2.42 + LIFT, 1e-9) and S.top.depth == 0.053 and
    near(S.bottom.up, 0.09 + LIFT, 1e-9) and S.bottom.depth == 0.053 and math.abs(S.top.from) < BAND and
    math.abs(S.top.to) < BAND and math.abs(S.bottom.from) < BAND and math.abs(S.bottom.to) < BAND)
local function qrot(q, v)          -- rotate v by unit quaternion q
    local ux, uy, uz, w = q.x, q.y, q.z, q.w
    local tx = 2 * (uy * v.z - uz * v.y)
    local ty = 2 * (uz * v.x - ux * v.z)
    local tz = 2 * (ux * v.y - uy * v.x)
    return { x = v.x + w * tx + (uy * tz - uz * ty), y = v.y + w * ty + (uz * tx - ux * tz), z = v.z + w * tz + (ux * ty - uy * tx) }
end
local yawR = math.rad(D.yaw)
local RT, FW = { x = math.cos(yawR), y = math.sin(yawR) }, { x = -math.sin(yawR), y = math.cos(yawR) }
--- a point in the door's own frame: across (from its middle), depth (along its forward), up (from its floor)
local function inDoor(p)
    local dx, dy = p.x - D.x, p.y - D.y
    return dx * RT.x + dy * RT.y, dx * FW.x + dy * FW.y, p.z - D.z
end
local per, bad = {}, {}
local function wrong(what, j) bad[#bad + 1] = ("%s (%s %s #%s)"):format(what, j.face, j.seam, tostring(j.n)) end
local minUp, maxUp, hatchSide = math.huge, -math.huge, true
for _, j in ipairs(A.jets) do
    local k = j.face .. " " .. j.seam
    per[k] = (per[k] or 0) + 1
    local a_, f_, u_ = inDoor(j.position)
    local sg = j.face == "front" and 1 or -1
    minUp, maxUp = math.min(minUp, u_), math.max(maxUp, u_)
    if j.seam == "sides" then
        if not (near(math.abs(a_), S.sides.across, 1e-6) and near(f_, sg * S.sides.depth, 1e-6)) then wrong("not in its groove", j) end
        if not (math.abs(a_) > LEAF and math.abs(a_) < JAMB) then wrong("not between the leaf's edge and the jamb", j) end
        if not (u_ > S.sides.from and u_ < S.sides.to) then wrong("off the groove's height", j) end
    else
        local c = S[j.seam]
        if not (near(f_, sg * c.depth, 1e-6) and near(u_, c.up, 1e-6)) then wrong("not in its band", j) end
        if not (math.abs(a_) < BAND) then wrong("past the band's end", j) end
    end
    -- which way: out of its own face (+forward on the front, -forward on the back) -- towards the leaf up the sides (the
    -- jambs stand right beside the grooves), down over it (the header), up under it (the sill)
    local da, df = j.dir.x * RT.x + j.dir.y * RT.y, j.dir.x * FW.x + j.dir.y * FW.y
    if not (df * sg > 0.95) then wrong("not out of its face", j) end
    if j.seam == "sides" and not (da * a_ < 0) then wrong("not towards the leaf", j) end
    if j.seam == "top" and not (j.dir.z < 0) then wrong("not down over the leaf", j) end
    if j.seam == "bottom" and not (j.dir.z > 0) then wrong("not up under the leaf", j) end
    local q = j.orientation
    local len = math.sqrt(q.x ^ 2 + q.y ^ 2 + q.z ^ 2 + q.w ^ 2)
    local z = qrot(q, { x = 0, y = 0, z = 1 })
    if not (near(len, 1, 1e-9) and near(z.x, j.dir.x, 1e-9) and near(z.y, j.dir.y, 1e-9) and near(z.z, j.dir.z, 1e-9)) then
        wrong("its orientation does not turn +Z onto its direction", j)
    end
    -- the front face is the gangway's: towards the hatch (D712)
    if (j.position.y - D.y) * (HATCH.y - D.y) * sg <= 0 then hatchSide = false end
end
check("r27: 28 jets: 4 up each side's groove and 3 in each band, on both faces",
    #A.jets == 28 and per["back sides"] == 8 and per["front sides"] == 8 and per["back top"] == 3 and per["front top"] == 3 and
    per["back bottom"] == 3 and per["front bottom"] == 3, per)
check("r27: every jet sits in its crevice (the grooves between the leaf's edge and the jamb, the bands within their ends), "
    .. "blows out of its own face -- towards the leaf on the sides, down over it, up under it -- and its orientation turns "
    .. "the effect's +Z onto that", #bad == 0, table.concat(bad, "; "))
check("r27: the arrivals' side is the door's front, its chamber face: towards the gangway and the hatch (D712)",
    A.arrive == "front" and hatchSide and (A.fwd.x * (HATCH.x - D.x) + A.fwd.y * (HATCH.y - D.y)) > 0)
check("r26: no jet in the floor, none over the doorway (0.15 .. 2.6 m over the floor)", minUp >= 0.15 and maxUp <= 2.6,
    ("%.3f .. %.3f"):format(minUp, maxUp))
local sizes, faced = {}, true
local inGroups = 0
for i, g in ipairs(A.groups) do
    local f = {}
    for _, j in ipairs(g) do f[j.face] = true end
    sizes[i] = #g
    inGroups = inGroups + #g
    if not (f.back and f.front) then faced = false end
end
check("r27: six groups (5, 5, 5, 5, 4, 4: every jet in one), each on both faces", #A.groups == 6 and
    table.concat(sizes, " ") == "5 5 5 5 4 4" and inGroups == 28 and faced, table.concat(sizes, " "))
local sealPer = {}
for _, j in ipairs(A.sealJets) do sealPer[j.face .. " " .. j.seam] = (sealPer[j.face .. " " .. j.seam] or 0) + 1 end
check("r27: the seal puffs: the bands over and under the leaf on both faces (12 jets)", #A.sealJets == 12 and
    sealPer["back top"] == 3 and sealPer["back bottom"] == 3 and sealPer["front top"] == 3 and sealPer["front bottom"] == 3, sealPer)
-- Cynosure's vapour (two d_freezer_vapour_side over the outer face of its door A): on both faces here, mirrored
local vOk, vBack, vFront = true, {}, {}
for _, v in ipairs(A.vapour) do
    local a_, f_, u_ = inDoor(v.position)
    local sg = v.face == "front" and 1 or -1
    if v.face == "front" then vFront[#vFront + 1] = v else vBack[#vBack + 1] = v end
    if not (v.effect == S.vapour.effect and near(u_, 2.472, 1e-6) and f_ * sg > 0.43 and f_ * sg < 0.49 and math.abs(a_) < LEAF) then vOk = false end
    local h = math.rad(v.yaw) / 2
    if not (near(v.orientation.z, math.sin(h), 1e-9) and near(v.orientation.w, math.cos(h), 1e-9) and v.orientation.x == 0 and
        v.orientation.y == 0) then vOk = false end
end
local mirrored = #vBack == 2 and #vFront == 2
for i = 1, 2 do
    local b, f = vBack[i], vFront[i]
    if mirrored and b and f then
        local ab, fb = inDoor(b.position)
        local af, ff = inDoor(f.position)
        if not (near(ab, -af, 1e-6) and near(fb, -ff, 1e-6) and near((f.yaw - b.yaw) % 360, 180, 1e-6)) then mirrored = false end
    end
end
check("r27: Cynosure's vapour: 2 over the doorway's top on each face (2.472 m up, 0.44..0.49 m out), the front's the back's "
    .. "turned half round the door, each turned by its yaw", #A.vapour == 4 and vOk and mirrored)

-- 1. hello: the snapshot names the airlocks (the games turn the door's own opening off) and, r26b, how their sounds play
at(1, spot(0, -2.0))                         -- on the gangway (r27: the door's front, arrivals' side), 2 m off
at(2, spot(0.5, 5.0))                        -- on the deck, 5 m off
at(3, spot(-3.0, -6.0))                      -- further down the gangway
at(10, spot(0.0, 45.0))                      -- (r26b) on the deck, 45 m off: beyond the sounds
at(11, spot(0.5, -1.0), 0)                   -- (r26b) at the door in another bucket (Night City's)
local s0 = #H.sent
H.deliver("crystal_palace:doors:hello", 1, { version = "0.26.0", doors = #L.doors, backend = "available" })
H.deliver("crystal_palace:doors:hello", 2, { version = "0.26.0", doors = #L.doors, backend = "available" })
H.run(H.now + 300)
local snap
for i = s0 + 1, #H.sent do if H.sent[i].to == 1 and H.sent[i].payload.snapshot then snap = H.sent[i].payload end end
check("r28: the doors' snapshot names the three docks' gates (D028, D713, D715) and nothing else", snap and snap.airlocks and
    snap.airlocks.D028 == true and snap.airlocks.D713 == true and snap.airlocks.D715 == true and
    (function() local n = 0 for _ in pairs(snap.airlocks) do n = n + 1 end return n == 3 end)())
local au = snap and snap.airlockAudio
if CUES then
    check("r26b: ...and how the games play its sounds: their own, the six clips of this voice to decode ahead, (r27) the "
        .. "doorway's middle, 40 m / 4 m / the PA's 12 m", au and au.mode == "client" and #au.files == 6 and au.files[2].file == "audio/airlock_pressure_" ..
        VOICE .. ".mp3" and au.files[2].pa == true and au.files[1].pa == false and au.doors and au.doors.D028 and
        near(au.doors.D028.x, D.x) and near(au.doors.D028.y, D.y) and near(au.doors.D028.z, D.z + UP) and au.hear == 40.0 and
        au.full == 4.0 and au.paRadius == 12.0, au)
else
    check("r26b (the server's sounds): the snapshot says the server plays them", au and au.mode == "server" and au.files == nil, au)
end

if MODE == "noapi" then
    -- a server without the sound and effects APIs: the cycle still opens the door, the games still play the sounds
    local s1 = #H.sent
    H.deliver("crystal_palace:airlock:request", 1, { door = "D028", how = "F" })
    H.run(H.now + OPEN_MS - 50)
    check("r26 (no API): the door stays shut through the cycle", says(1, s1, "D028", true) == nil)
    H.run(H.now + 100)
    check("r26 (no API): ...and opens for everyone at its end", says(1, s1, "D028", true) and says(2, s1, "D028", true))
    local v = soundsSince(0)
    check("r26b (no API): the games still play the vent and the pressure line (cues to players 1, 2 and 3)",
        #v >= 2 and v[1].asset == "audio/airlock_vent.mp3" and v[2].asset == "audio/airlock_pressure_heart.mp3" and toExactly(v[1], { 1, 2, 3 }), #v)
    check("r26 (no API): the missing steam is logged once, no sound failed",
        H.count("airlock: steam failed: this server has no Open77%.effects") == 1 and H.count("airlock: sound .- failed") == 0)
    H.run(H.now + 20000)
    check("r26 (no API): no task errors", (H.errors or 0) == 0, H.errors)
    return results
end

-- 2. an arrival asks (F on the gangway side): the cycle starts at once, the door opens openDelay later
local s1, l1, snd1, jet1 = #H.sent, #H.logs, nSounds(), #jets
local t0 = H.now
H.deliver("crystal_palace:airlock:request", 1, { door = "D028", how = "F" })
H.run(H.now)
check("r26: the ask starts the cycle, logged with who, the side (r27: the gangway is the door's front) and when it opens",
    H.find(lit(("airlock: D028 sky deck gate CYCLING in bucket 77 for player 1 (arriving, from its front; F, 2.0 m away) -- it opens in %.2f s")
        :format(OPEN_MS / 1000)), l1) ~= nil, (select(2, H.find("CYCLING", l1))))
local v = soundsSince(snd1)
check("r26: at once: the vent and the announcer's pressure line, at the doorway's middle, 4 m full / 40 m silent",
    #v == 2 and v[1].asset == "audio/airlock_vent.mp3" and v[2].asset == "audio/airlock_pressure_" .. VOICE .. ".mp3" and
    v[1].at == t0 and v[2].at == t0 and near(v[1].position.x, D.x) and near(v[1].position.y, D.y) and near(v[1].position.z, D.z + UP) and
    v[1].options.minDistance == 4.0 and v[1].options.maxDistance == 40.0 and
    near(v[1].options.duration, acfg.sounds.vent.seconds) and near(v[2].options.duration, acfg.sounds.pressure.seconds[VOICE]) and
    near(v[1].options.volume, 0.75) and near(v[2].options.volume, 1.0) and (CUES or v[1].options.bucket == 77), #v)
if CUES then
    check("r26b: the cues go to every game in bucket 77 within 40 m -- the asker on the gangway, the deck, the gangway further "
        .. "down -- and to nobody 45 m off or in another bucket", toExactly(v[1], { 1, 2, 3 }) and toExactly(v[2], { 1, 2, 3 }),
        v[1] and v[1].n)
    check("r26b: the pressure line is the PA's (2D in the games, full within 12 m), the vent the machine's at the door; each cue "
        .. "says the door, the clip, the door's forward (r27: to the gangway) and its number", v[2].pa == true and v[1].pa == false and
        v[2].payload.paRadius == 12.0 and v[1].payload.door == "D028" and v[1].payload.kind == "vent" and
        v[2].payload.kind == "pressure" and near(v[1].payload.fwd.x, 0, 1e-9) and near(v[1].payload.fwd.y, -1, 1e-9) and v[2].h == v[1].h + 1)
    local function far(id)
        local p = P[id].pos
        return math.sqrt((p.x - D.x) ^ 2 + (p.y - D.y) ^ 2 + (p.z - (D.z + UP)) ^ 2)
    end
    check("r26b: each cue logged with its number, the clip, the games and how far they are from the doorway's middle",
        H.find(lit(("airlock: D028: cue #%d pressure (audio/airlock_pressure_%s.mp3, %.2f s, the PA) to 3 game(s) in bucket 77: "
            .. "player 1 (%.1f m), player 2 (%.1f m), player 3 (%.1f m) -- the announcer"):format(v[2].h, VOICE,
            acfg.sounds.pressure.seconds[VOICE], far(1), far(2), far(3))), l1) ~= nil, (select(2, H.find("cue #%d+ pressure", l1))))
end
check("r26: the asker is told the airlock is cycling", notes[1] and notes[1][#notes[1]] == "Airlock cycling -- stand by.")
H.run(t0 + 700)
local j1 = jetsSince(jet1)
local groupsAt, ttlEnds, okDef, vap = {}, {}, true, {}
for _, j in ipairs(j1) do
    if j.def.effect == acfg.steam.vapour.effect then
        vap[#vap + 1] = j
    else
        groupsAt[j.at] = (groupsAt[j.at] or 0) + 1
        ttlEnds[j.at + j.def.ttlMs] = true
        if j.def.effect ~= acfg.steam.effect or j.def.bucket ~= 77 or j.def.streamingRadius ~= 60.0 then okDef = false end
    end
end
local starts, counts = {}, {}
for at_ in pairs(groupsAt) do starts[#starts + 1] = at_ - t0 end
table.sort(starts)
for i, s in ipairs(starts) do counts[i] = groupsAt[t0 + s] end
check("r27: the steam: 28 jets out of the door's crevices in six groups (5, 5, 5, 5, 4, 4), 125 ms apart (they fight, not "
    .. "pulse together)", #j1 - #vap == 28 and #starts == 6 and starts[1] == 0 and starts[6] == 625 and
    table.concat(counts, " ") == "5 5 5 5 4 4", table.concat(starts, " ") .. " / " .. table.concat(counts, " "))
check("r26: ...every jet the Cynosure steam jet in bucket 77, all ending together 0.9 s after the door opens", okDef and
    (function() local n = 0 for k in pairs(ttlEnds) do n = n + 1 if k ~= t0 + OPEN_MS + 900 then return false end end return n == 1 end)())
local vapOk = #vap == 4
for _, j in ipairs(vap) do
    if not (j.at == t0 and j.def.ttlMs == OPEN_MS + 3200 and j.def.bucket == 77 and j.def.streamingRadius == 60.0) then vapOk = false end
end
local placed = 0
for _, j in ipairs(vap) do
    for _, v in ipairs(A.vapour) do
        if near(j.def.position.x, v.position.x, 1e-9) and near(j.def.position.y, v.position.y, 1e-9) and
            near(j.def.position.z, v.position.z, 1e-9) and near(j.def.orientation.z, v.orientation.z, 1e-12) then placed = placed + 1 break end
    end
end
check("r27: ...and at once Cynosure's vapour over the doorway on both faces (4), in bucket 77, through the release (the open "
    .. "delay + 3.2 s), each where and as the airlock has it",
    vapOk and placed == 4 and H.find(lit("airlock: D028: Cynosure's vapour over the doorway on both faces in bucket 77: 4 of 4 ("
        .. acfg.steam.vapour.effect .. ")"), l1) ~= nil and H.find(lit("airlock: D028: 28 steam jet(s) fighting at the door's "
        .. "crevices in bucket 77 (" .. acfg.steam.effect .. ")"), l1) ~= nil, #vap)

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
local snd2, jet2 = nSounds(), #jets
H.run(t0 + OPEN_MS + 150)
local rel = soundsSince(snd2, "release")
check("r26: the release sound 150 ms after the open went out (the games' doors start to move then)", #rel == 1 and rel[1].at == t0 + OPEN_MS + 150 and
    near(rel[1].options.duration, acfg.sounds.release.seconds) and (not CUES or rel[1].pa == false))
local j2 = jetsSince(jet2)
check("r27: ...with a burst out of all 28 crevice jets for 3.2 s (no more vapour)", #j2 == 28 and j2[1].def.ttlMs == 3200 and
    j2[1].at == t0 + OPEN_MS + 150 and (function()
        for _, j in ipairs(j2) do if j.def.effect ~= acfg.steam.effect then return false end end return true end)())
H.run(t0 + OPEN_MS + 800)
local wel = soundsSince(snd2, "welcome")
check("r26: the arrival hears 'Operation completed. Operation completed. Welcome to the Crystal Palace.' 0.8 s after it opens",
    #wel == 1 and wel[1].asset == "audio/airlock_welcome_" .. VOICE .. ".mp3" and wel[1].at == t0 + OPEN_MS + 800 and #soundsSince(snd2, "departure") == 0
    and (not CUES or (wel[1].pa == true and toExactly(wel[1], { 1, 2, 3 }))))

-- 5. an ask at the open door: nothing to cycle
local l5 = #H.logs
H.deliver("crystal_palace:airlock:request", 2, { door = "D028", how = "F" })
H.run(H.now + 10)
check("r26: an ask at the open airlock: nothing (logged)", H.find("airlock: player 2 %(F%) at D028: open already in bucket 77", l5) ~= nil and H.count("CYCLING") == 1)

-- 6. (r26b) a game's report against the server's change while the door still moves there: dropped -- r26 shut the door
-- again ("player 3 shut it in their game") on such a report, and cycled the airlock on one after it shut
local tOpen = t0 + OPEN_MS
local s6, l6a = #H.sent, #H.logs
local age6 = (H.now - tOpen) / 1000
H.deliver("crystal_palace:doors:report", 3, { door = "D028", open = false })
H.run(H.now + 20)
check("r26b: a 'shut it' report just after the server opened the airlock is dropped (still moving in that game): the door "
    .. "stays open, that game told 'open' again (r27: the settling is the sliding door's 3.0 s and 2.5 s)", age6 < 1.0 and
    CrystalPalace.doorOpenIn(77, "D028") and says(3, s6, "D028", true) ~= nil and
    says(1, s6, "D028", false) == nil and H.find(lit(("doors: player 3's report on D028 sky deck gate (shut it, 1.0 m away) "
        .. "dropped: the server opened it %.1f s ago and that settles for 5.5 s -- the door is still moving in their game; told "
        .. "them again"):format(age6)), l6a) ~= nil, (select(2, H.find("report on D028", l6a))))

-- 7. it holds open 14 s (r27: the sliding door takes ~3 s to open in the games), not the doors' 5 s; then shuts once the
-- doorway is clear; the seal lines up with the config's 3.0 s until a game has timed it
at(1, spot(0, 6))
at(2, spot(0.5, 6))
at(3, spot(0, 6))
H.run(tOpen + HOLD_MS - 100)
check("r26b: still open 13.9 s after it opened (an ordinary door shuts at 5 s)",
    CrystalPalace.doorOpenIn(77, "D028") and says(1, s1, "D028", false) == nil)
local snd7, jet7, l7 = nSounds(), #jets, #H.logs
H.run(tOpen + HOLD_MS + 300)
local shut = says(1, s1, "D028", false)
check("r26b: shuts for everyone 14 s after it opened (the tick after), the doorway clear", shut and shut.at >= tOpen + HOLD_MS and
    shut.at <= tOpen + HOLD_MS + 250, shut and (shut.at - tOpen))
local tShut = shut and shut.at or 0
H.run(tShut + 3500)
local seal = soundsSince(snd7, "seal")
check("r27: the seal starts 2.16 s after the close (its clunk at 0.84 s lands on the lock at 3.0 s: config -- the sliding "
    .. "door -- nothing measured yet)",
    #seal == 1 and seal[1].at == tShut + 2160 and H.find("the seal's clunk lined up with the lock at 3%.00 s %(config closeAnimMs", l7) ~= nil,
    #seal > 0 and (seal[1].at - tShut))
local j7 = jetsSince(jet7)
check("r27: ...and the puff out of the bands over and under the leaf, both faces (12 jets), when the lock bites, for 1.6 s",
    #j7 == 12 and j7[1].at == tShut + 3000 and j7[1].def.ttlMs == 1600 and H.find("airlock: D028 SEALED in bucket 77: a puff "
        .. "from 12 jet%(s%) over and under the leaf", l7) ~= nil, #j7)

-- 8. (r26b) after it shut: a game's 'opened it' while the door still closes there is dropped -- no second cycle (r26 cycled
-- the airlock again on one, 0.2 s after the server shut it)
at(4, spot(0.2, -1.5))
local s8, l8a = #H.sent, #H.logs
H.run(H.now)
-- (the report comes 3.5 s after the close: within r27's 3.0 s + 2.5 s)
H.deliver("crystal_palace:doors:report", 4, { door = "D028", open = true })
H.run(H.now + 20)
check("r26b: an 'opened it' report 3.5 s after the server shut the airlock is dropped: no cycle, that game told 'shut' again",
    countFrom("CYCLING", l8a) == 0 and says(4, s8, "D028", false) ~= nil and
    H.find("doors: player 4's report on D028 sky deck gate %(opened it, 1%.5 m away%) dropped: the server shut it 3%.5 s ago", l8a) ~= nil)
at(4, spot(0, -9))

-- 9. the games time the door: the seal lines up with what they measured (median), nonsense dropped; (r26b) up to 15 s
local l9 = #H.logs
H.deliver("crystal_palace:airlock:timing", 1, { door = "D028", action = "close", ms = 3200, moving = 3000, fields = { openingTime = 3.0, doorType = "SLIDING_HORIZONTALLY" } })
H.run(H.now + 10)
H.deliver("crystal_palace:airlock:timing", 2, { door = "D028", action = "close", ms = 3400, moving = 3200 })
H.run(H.now + 10)
H.deliver("crystal_palace:airlock:timing", 3, { door = "D028", action = "close", ms = 3300 })
H.deliver("crystal_palace:airlock:timing", 2, { door = "D028", action = "close", ms = 99999 })
H.deliver("crystal_palace:airlock:timing", 2, { door = "D999", action = "close", ms = 1200 })
H.deliver("crystal_palace:airlock:timing", 2, { door = "D028", action = "explode", ms = 1200 })
H.deliver("crystal_palace:airlock:timing", 2, { door = "D028", action = "open", ms = 0 / 0 })
H.run(H.now + 10)
check("r26: the games' timings are logged with the door's own fields, the median kept",
    H.find("airlock: player 1's game: D028 shut in 3200 ms %(moving 3000 ms%) %[doorType=SLIDING_HORIZONTALLY, openingTime=3%.0%] %-%- the seal lines up with now 3200 ms %(median of 1%)", l9) ~= nil and
    H.find("the seal lines up with now 3300 ms %(median of 3%)", l9) ~= nil and #A.timing.close == 3)
check("r26: ...too long, another door, another action, not a number: dropped", #A.timing.open == 0 and #A.timing.close == 3)

-- 10. a departure (asked from the deck): "... Have a safe flight."; the seal now on the measured 3.3 s
at(2, spot(0.2, 1.5))
local snd10, l10 = nSounds(), #H.logs
local t10 = H.now
H.deliver("crystal_palace:airlock:request", 2, { door = "D028", how = "interact" })
H.run(t10 + OPEN_MS + 900)
check("r26: asked from the deck (r27: the door's back): leaving, and the departure line", H.find("for player 2 %(leaving, from its back", l10) ~= nil and
    #soundsSince(snd10, "departure") == 1 and #soundsSince(snd10, "welcome") == 0)
at(2, spot(0.2, 6))
local s10 = #H.sent
H.run(H.now + HOLD_MS)
local shut2 = says(1, s10, "D028", false)
local snd10b = nSounds()
H.run((shut2 and shut2.at or H.now) + 6500)
local seal2 = {}
for _, s in ipairs(allSounds()) do if s.asset:find("seal") and shut2 and s.at > shut2.at then seal2[#seal2 + 1] = s end end
check("r27: the next seal lines up with the measured closing (3.3 s - 0.84 s = 2.46 s after the close)",
    #seal2 == 1 and shut2 and seal2[1].at == shut2.at + 2460, #seal2 > 0 and shut2 and (seal2[1].at - shut2.at))

-- 11. (r26b) which side: a player in the bulkhead's depth on the gangway side of the leaf (r27: the door's plane is its
-- pivot's, half way through the 1.1 m bulkhead) is arriving
at(12, { x = D.cx + 0.2, y = D.cy - 0.15, z = D.z + 0.05 })
local l11 = #H.logs
H.run(H.now + 9000)                          -- past the last change's settling
H.deliver("crystal_palace:airlock:request", 12, { door = "D028", how = "F" })
H.run(H.now + 10)
check("r27: a player in the bulkhead 0.15 m on the gangway side of the door's plane is arriving: the side is the door's",
    H.find("CYCLING in bucket 77 for player 12 %(arriving, from its front; F, 0%.%d m away%)", l11) ~= nil, (select(2, H.find("CYCLING", l11))))
at(12, spot(0, -9))
H.run(H.now + OPEN_MS + HOLD_MS + 9000)      -- open, held, shut, settled

-- 12. refusals: too far, another level, too many, another bucket, not an airlock
local l12 = #H.logs
at(4, spot(0, -6.0))
H.deliver("crystal_palace:airlock:request", 4, { door = "D028", how = "F" })
at(5, { x = D.cx, y = D.cy - 1, z = D.z - 9 })
H.deliver("crystal_palace:airlock:request", 5, { door = "D028", how = "F" })
at(6, spot(0, -1), 0)
H.deliver("crystal_palace:airlock:request", 6, { door = "D028", how = "F" })
H.run(H.now + 10)
check("r26: refused: 6 m away, another level, a bucket that is not the palace's -- no cycle",
    H.find("airlock: REFUSED player 4 .-D028 sky deck gate: 6%.0 m away %(reach 4%.0%)", l12) ~= nil and
    H.find("airlock: REFUSED player 5 .-: on another level", l12) ~= nil and
    H.find("airlock: REFUSED player 6 .-: bucket 0 is not the palace's", l12) ~= nil and countFrom("CYCLING", l12) == 0)
at(7, spot(0, -1))
local l12b = #H.logs
for _ = 1, 3 do H.deliver("crystal_palace:airlock:request", 7, { door = "D028", how = "F" }) end
H.run(H.now + 1)
H.deliver("crystal_palace:airlock:request", 7, { door = "D028", how = "F" })
H.run(H.now + 10)
check("r26: a fourth ask within a second is refused (too many asks)", H.find("airlock: REFUSED player 7 .-too many asks", l12b) ~= nil)
at(7, spot(0, 8))                            -- through and away: the doorway clear
H.deliver("crystal_palace:airlock:request", 7, { door = ROOM.id, how = "F" })
H.run(H.now + 10)
check("r26: an ask at an ordinary door is logged and does nothing", H.find("airlock: player 7 asked to cycle " .. ROOM.id .. " %(F%): not an airlock") ~= nil)
H.run(H.now + OPEN_MS + HOLD_MS + 9500)      -- the cycle player 7 started: open, held, shut, settled

-- 13. a game that opened the airlock itself (the policy did not hold), the door long settled: its report is the ask
at(8, spot(0.4, -1.2))
local s13, l13 = #H.sent, #H.logs
H.deliver("crystal_palace:doors:report", 8, { door = "D028", open = true })
H.run(H.now + 20)
check("r26: a door report on the shut airlock starts its cycle and tells that game to keep it shut",
    says(8, s13, "D028", false) and H.find("CYCLING in bucket 77 for player 8 %(arriving, from its front; report: opened it", l13) ~= nil and
    not CrystalPalace.doorOpenIn(77, "D028"))
H.run(H.now + OPEN_MS + 100)
check("r26: ...and the door opens for everyone at the cycle's end", says(8, s13, "D028", true) ~= nil)
at(8, spot(0, 7))
H.run(H.now + HOLD_MS + 9000)

-- 14. other doors are untouched: a hotel room door opens at once and shuts at 5 s; a player opens it again the moment it
-- shut (r26b: ordinary doors have no settling guard)
at(9, { x = ROOM.cx + 0.6, y = ROOM.cy + 0.6, z = ROOM.z + 0.05 })
local s14 = #H.sent
H.deliver("crystal_palace:doors:report", 9, { door = ROOM.id, open = true })
H.run(H.now + 50)
local ro = says(9, s14, ROOM.id, true)
at(9, { x = ROOM.cx + 4, y = ROOM.cy, z = ROOM.z + 0.05 })
H.run(H.now + 5400)
local rs = says(9, s14, ROOM.id, false)
check("r26: an ordinary door still opens on the report and shuts 5 s later (no airlock sounds)", ro and rs and rs.at - ro.at >= 5000 and rs.at - ro.at <= 5300)
local s14b = #H.sent
at(9, { x = ROOM.cx + 0.6, y = ROOM.cy + 0.6, z = ROOM.z + 0.05 })
H.deliver("crystal_palace:doors:report", 9, { door = ROOM.id, open = true })
H.run(H.now + 50)
check("r26b: ...and opens again on a report 0.1 s after it shut (no settling for ordinary doors)", says(9, s14b, ROOM.id, true) ~= nil)
at(9, { x = ROOM.cx + 4, y = ROOM.cy, z = ROOM.z + 0.05 })
H.run(H.now + 5400)

-- 15. operators: status, a cycle from the console, off (ordinary doors, every game told), on again
local l15 = #H.logs
H.command("cp_airlock", 0, { "status" })
H.run(H.now + 10)
check("r26b: /cp_airlock status: the counts and the door's timings (measured shutting, configured opening) and its settling",
    H.find("airlock: on %-%- 3 door%(s%), voice " .. VOICE .. ".-" .. (CUES and "%d+ sound%(s%) %(%d+ cue%(s%) to the games, 0 failed%)" or
        "%d+ sound%(s%) %(Play3DSound, 0 failed%)"), l15) ~= nil and
    H.find("airlock: D028 sky deck gate at .-arrivals from its front; cycling: no; the door shuts in 3%.30 s %(measured, 3%), opens "
        .. "in 3%.00 s %(config%); a game's report against the server's change is dropped for 5%.8 s", l15) ~= nil)
local s15 = #H.sent
H.command("cp_airlock", 0, { "cycle", "D028" })
H.run(H.now + OPEN_MS + 50)
check("r26: /cp_airlock cycle D028 from the console: an arrival's cycle in the station's bucket, then open",
    H.find("CYCLING in bucket 77 for the console %(arriving", l15) ~= nil and says(1, s15, "D028", true) ~= nil)
H.run(H.now + HOLD_MS + 9000)
local s16, l16 = #H.sent, #H.logs
H.command("cp_airlock", 0, { "off" })
H.run(H.now + 10)
local resent = 0
for i = s16 + 1, #H.sent do
    local p = H.sent[i].payload
    if p.snapshot and p.airlocks and next(p.airlocks) == nil and p.airlockAudio and p.airlockAudio.mode == "off" then resent = resent + 1 end
end
check("r26: /cp_airlock off: every game on the station told (no airlocks, no airlock sounds)", resent >= 3 and
    H.find("airlock: /cp_airlock off by the console", l16) ~= nil, resent)
at(1, spot(0, -1.5))
local s17 = #H.sent
H.deliver("crystal_palace:doors:report", 1, { door = "D028", open = true })
H.run(H.now + 20)
check("r26: ...then D028 is an ordinary door: a report opens it at once, no cycle", says(1, s17, "D028", true) ~= nil and countFrom("CYCLING", l16) == 0)
at(1, spot(0, -6))
H.run(H.now + 6000)
H.command("cp_airlock", 0, { "on" })
H.run(H.now + 10)
local s18 = #H.sent
H.deliver("crystal_palace:doors:hello", 1, { version = "0.26.0", doors = #L.doors, backend = "available" })
H.run(H.now + 50)
local snapOn
for i = s18 + 1, #H.sent do if H.sent[i].to == 1 and H.sent[i].payload.snapshot then snapOn = H.sent[i].payload end end
check("r26: /cp_airlock on: the airlock again", snapOn and snapOn.airlocks and snapOn.airlocks.D028 == true)

-- 16. the sounds: r26's handles released after they played (16 handles per resource); r26b: every cue went out
H.run(H.now + 20000)
if CUES then
    local bad = 0
    for _, r in ipairs(allSounds()) do if r.n < 1 then bad = bad + 1 end end
    check("r26b: every cue went to the games around (none lost), the server holds no sound handles", bad == 0 and #allSounds() > 10 and
        #sounds == 0, { bad = bad, n = #allSounds(), handles = #sounds })
else
    local undone = 0
    for _, s in ipairs(sounds) do
        if not destroyed[s.h] or destroyed[s.h] < s.at + math.floor(s.options.duration * 1000) + 1500 then undone = undone + 1 end
    end
    check("r26: every sound handle is released 1.5 s after its clip ends", undone == 0 and #sounds > 0, undone)
end

-- 17. leaving
P[9] = nil
for _, fn in ipairs(H.handlers["playerDropped"] or {}) do source = 9 fn() end
H.run(H.now + 500)
check("r26: no task errors", (H.errors or 0) == 0, H.errors)
return results
end

return T
