-- crystal_palace client: the airlock's sounds in a player's game (client/airlock.lua, r26b). Run by run_tests.py after
-- harness.lua and shared/station.lua, with client/airlock.lua. A stand-in for the game's package audio (Play2DSound,
-- Play3DSound, GetSoundState, DestroySound) decodes a clip in 300 ms the first time and keeps its PCM (cached), plays it
-- for its length and counts the handles (16 per resource); the server's cues arrive as network events, and the doors'
-- snapshot's audio info (client/doors.lua puts it in CrystalPalace.airlockAudio) is set as the server would send it.
-- AIRLOCK_CLIENT_MODE: nil, "noapi" (a game without the audio natives), or "pageaudio" (r26d, with client/audio.lua and
-- no Brendan: the palace's own page plays them with Web Audio; H.audioPage answers as web/audio.js does).
local L = CrystalPalace.layout
local MODE = AIRLOCK_CLIENT_MODE
local player = { x = -2380.0, y = 365.0, z = 31.3 }
local DUR = { ["audio/airlock_vent.mp3"] = 6.87, ["audio/airlock_release.mp3"] = 3.47, ["audio/airlock_seal.mp3"] = 2.93,
              ["audio/airlock_pressure_heart.mp3"] = 6.50, ["audio/airlock_welcome_heart.mp3"] = 6.82,
              ["audio/airlock_departure_heart.mp3"] = 6.16, ["audio/airlock_broken.mp3"] = 1.0 }
local BROKEN = "audio/airlock_broken.mp3"
local handles, nextH, live, maxLive = {}, 0, 0, 0
local decodedPcm = {}       -- file -> true once decoded (the game's cache)
local allocs = {}           -- every allocation: { h, kind, file, pos, opts, at }
local destroyed = {}

Open77 = {
    time = { monotonic = function() return H.now / 1000 end },
    character = { position = function() return player.x, player.y, player.z end },
}
local pages = {}
if MODE == "pageaudio" then
    Open77.webui = { create = function(opts)
        local pg = { opts = opts, handlers = {}, sent = {} }
        function pg.on(self, ev, fn) self.handlers[ev] = fn return 1 end
        function pg.send(self, ev, payload)
            self.sent[#self.sent + 1] = { ev = ev, payload = payload }
            if self.onSend then self.onSend(ev, payload) end
            return true
        end
        pages[#pages + 1] = pg
        return pg
    end }
end
if MODE ~= "noapi" then
    local function alloc(kind, file, pos, opts)
        if type(file) ~= "string" or not file:match("^audio/[%w_]+%.mp3$") then return nil, "audio_asset_not_declared_or_unsafe" end
        if live >= 16 then return nil, "too_many_sounds" end
        nextH = nextH + 1
        live = live + 1
        maxLive = math.max(maxLive, live)
        local cached = decodedPcm[file] == true
        handles[nextH] = { kind = kind, file = file, pos = pos, opts = opts or {}, at = H.now, cached = cached,
                           readyAt = H.now + (cached and 0 or 300) }
        allocs[#allocs + 1] = { h = nextH, kind = kind, file = file, pos = pos, opts = opts or {}, at = H.now }
        return nextH
    end
    function Play2DSound(file, opts) return alloc("2D", file, nil, opts) end
    function Play3DSound(file, pos, opts)
        if type(pos) ~= "table" or type(pos.x) ~= "number" then return nil, "invalid_position" end
        return alloc("3D", file, pos, opts)
    end
    function GetSoundState(h)
        local s = handles[h]
        if not s then return nil, "sound_not_found" end
        if H.now < s.readyAt then return { status = "loading" } end
        if s.file == BROKEN then return { status = "error", error = "decode_failed" } end
        decodedPcm[s.file] = true
        local dur = DUR[s.file] or 1.0
        if s.opts.paused then return { status = "paused", position = 0, duration = dur, cached = s.cached } end
        local pos = (H.now - s.readyAt) / 1000
        if pos >= dur then return { status = "ended", position = dur, duration = dur, cached = s.cached } end
        return { status = "playing", position = pos, duration = dur, cached = s.cached }
    end
    function DestroySound(h)
        if not handles[h] then return false, "sound_not_found" end
        handles[h] = nil
        live = live - 1
        destroyed[h] = H.now
        return true
    end
end

local T = {}
function T.run()
local results = {}
local function check(name, cond, detail)
    results[#results + 1] = { name = name, ok = cond and true or false, detail = detail }
end
local D
for _, d in ipairs(L.doors) do if d.id == "D028" then D = d end end
-- (r27) the server cues the doorway's middle (1.25 m over the floor of Cynosure's airlock door) and the door's forward:
-- D028 is turned half round, its front (the chamber face) to the gangway
local BORE = { x = D.x, y = D.y, z = D.z + 1.25 }
local seq = 0
local function cue(kind, file, seconds, volume, pa)
    seq = seq + 1
    H.deliver("crystal_palace:airlock:cue", nil, { seq = seq, door = "D028", kind = kind, file = file, seconds = seconds,
        volume = volume, pa = pa, at = { x = BORE.x, y = BORE.y, z = BORE.z }, fwd = { x = 0, y = -1 }, full = 4.0, hear = 40.0,
        paRadius = 12.0 })
    return seq
end
local function allocsSince(from)
    local out = {}
    for i = from + 1, #allocs do out[#out + 1] = allocs[i] end
    return out
end
local function lit(text) return (text:gsub("[%^%$%(%)%%%.%[%]%*%+%-%?]", "%%%0")) end

-- 1. the start line; nothing done off the station or before the server said how the sounds play
H.run(H.now + 3100)
check("r26b client: the start line says the sounds play in this game on the server's cue, decoded ahead within 60 m",
    H.find("airlock: 0%.26%.0: the airlock's sounds play in this game on the server's cue %(the announcer as the PA, the machine "
        .. "at the door%) through " .. lit(MODE == "pageaudio" and "the palace's page (web/audio.html) once it is ready (Open77's package audio until then)"
            or "Open77's package audio") .. "; its clips are decoded ahead within 60 m of an airlock") ~= nil)
CrystalPalace.airlockAudio = { mode = "client", hear = 40.0, full = 4.0, paRadius = 12.0, doors = { D028 = { x = BORE.x, y = BORE.y, z = BORE.z } },
    files = { { kind = "vent", file = "audio/airlock_vent.mp3", seconds = 6.87, pa = false },
              { kind = "pressure", file = "audio/airlock_pressure_heart.mp3", seconds = 6.50, pa = true },
              { kind = "release", file = "audio/airlock_release.mp3", seconds = 3.47, pa = false },
              { kind = "welcome", file = "audio/airlock_welcome_heart.mp3", seconds = 6.82, pa = true },
              { kind = "departure", file = "audio/airlock_departure_heart.mp3", seconds = 6.16, pa = true },
              { kind = "seal", file = "audio/airlock_seal.mp3", seconds = 2.93, pa = false } } }
H.run(H.now + 5000)
check("r26b client: far from the airlock (NCX): nothing decoded", #allocs == 0)

if MODE == "pageaudio" then
    -- r26d: the palace's sound page (web/audio.html; r45: the only one they ever play on); it says it is ready
    local pg = pages[1]
    check("r26d client: the palace's sound page made at the start (r45: 16 x 16, never drawn)", #pages == 1 and pg.opts.entry == "web/audio.html"
        and pg.opts.worldScreen == true and pg.opts.width == 16)
    local A = H.audioPage(pg, { len = DUR, bad = { [BROKEN] = "decode_failed: bad audio" } })
    A.hello()
    player.x, player.y, player.z = D.cx, D.cy - 50.0, D.z + 0.05
    local l2 = #H.logs
    H.run(H.now + 6000)
    local pre = 0
    for _, m in ipairs(A.plays) do if m.preload == true and m.gain == 0 then pre = pre + 1 end end
    check("r26d client: 50 m from the airlock: its six clips decoded ahead ON THE PAGE (none with the package audio), none "
        .. "stopped", pre == 6 and #A.plays == 6 and #allocs == 0 and #A.stops == 0, { plays = #A.plays, allocs = #allocs })
    check("r26d client: ...logged as decoded by the palace's page, each clip's length",
        H.find(lit("airlock: 6 clip(s) decoded ahead in ") .. "%d+" .. lit(" ms (D028 is 50 m away) by the palace's page "
            .. "(web/audio.html: Web Audio, where the game's sound plays): vent 6.87 s; pressure 6.50 s; release 3.47 s; welcome "
            .. "6.82 s; departure 6.16 s; seal 2.93 s -- all ready"), l2) ~= nil, (select(2, H.find("decoded ahead", l2))))
    player.x, player.y, player.z = D.cx + 0.3, D.cy - 2.0, D.z + 0.05
    local l3 = #H.logs
    local c1 = cue("vent", "audio/airlock_vent.mp3", 6.87, 0.75, false)
    local c2 = cue("pressure", "audio/airlock_pressure_heart.mp3", 6.50, 1.0, true)
    H.run(H.now + 10)
    local v, pa = A.plays[7], A.plays[8]
    check("r26d client: the vent goes to the page at its volume (within 4 m of the door), the announcer as the PA at full volume",
        v and v.url == "open77://crystal_palace/audio/airlock_vent.mp3" and v.gain == 0.75 and v.preload == false
        and pa and pa.url == "open77://crystal_palace/audio/airlock_pressure_heart.mp3" and pa.gain == 1.0 and pa.pan == 0
        and #allocs == 0, { v, pa })
    check("r26d client: ...logged with the page's handle",
        H.find(lit(("airlock: cue #%d: D028 pressure (audio/airlock_pressure_heart.mp3, 6.50 s) as the PA (2D) at volume 1.00, "):format(c2))
            .. "%d%.%d m from the door on its front %-%- handle w8, the palace's page", l3) ~= nil)
    H.run(H.now + 450)
    check("r26d client: 0.4 s in: playing on the page, from the clips decoded ahead (cached)",
        H.find(("airlock: cue #%d: D028 pressure 0%%.4 s in: playing, cached=true, duration=6%%.50, error=, output=page"):format(c2), l3) ~= nil
        and H.find(("airlock: cue #%d: D028 vent 0%%.4 s in: playing, cached=true"):format(c1), l3) ~= nil)
    H.run(H.now + 8000)
    check("r26d client: ...released once they have played, nothing stopped, nothing late", #A.stops == 0 and H.count("should have ended") == 0)
    local l5 = #H.logs
    cue("release", BROKEN, 1.0, 0.9, false)
    H.run(H.now + 3000)
    check("r26d client: a clip the page cannot decode: started again with Open77's package audio at once",
        #allocs == 1 and allocs[1].kind == "3D" and allocs[1].file == BROKEN
        and H.find(lit("audio: audio/airlock_broken.mp3: started again with Open77's package audio (handle 1): the page could not "
            .. "play it (decode_failed: bad audio)"), l5) ~= nil)
    check("r26d client (page): no task errors", (H.errors or 0) == 0, H.errors)
    return results
end
if MODE == "noapi" then
    player.x, player.y, player.z = D.cx, D.cy - 2.0, D.z + 0.05
    H.run(H.now + 3000)
    cue("pressure", "audio/airlock_pressure_heart.mp3", 6.50, 1.0, true)
    cue("vent", "audio/airlock_vent.mp3", 6.87, 0.75, false)
    H.run(H.now + 8000)
    check("r26b client (no audio API): the game says it cannot play them or decode them ahead -- once each",
        H.count("airlock: decoding the airlock's clips ahead failed: this game has no Play2DSound or GetSoundState %(audio%.play%)") == 1 and
        H.count("airlock: playing the airlock's announcer failed: this game has no Play2DSound %(audio%.play%)") == 1 and
        H.count("airlock: playing the airlock's sounds failed: this game has no Play3DSound %(audio%.play%)") == 1)
    check("r26b client (no audio API): no task errors", (H.errors or 0) == 0, H.errors)
    return results
end

-- 2. coming up the gangway: within 60 m the six clips are decoded ahead, one at a time, each released
player.x, player.y, player.z = D.cx, D.cy - 50.0, D.z + 0.05
local l2 = #H.logs
H.run(H.now + 6000)
local a2 = allocsSince(0)
local okPre = #a2 == 6
for _, a in ipairs(a2) do
    if a.kind ~= "2D" or a.opts.paused ~= true or a.opts.volume ~= 0 or not destroyed[a.h] then okPre = false end
end
check("r26b client: 50 m from the airlock: its six clips decoded ahead, each allocated paused and silent and released",
    okPre and maxLive == 1 and live == 0, { n = #a2, maxLive = maxLive, live = live })
check("r26b client: ...logged with how long it took and each clip's length",
    H.find(lit("airlock: 6 clip(s) decoded ahead in ") .. "%d+" .. lit(" ms (D028 is 50 m away) by Open77's package audio: vent 6.87 s; "
        .. "pressure 6.50 s; release 3.47 s; welcome 6.82 s; departure 6.16 s; seal 2.93 s -- all ready"), l2) ~= nil,
    (select(2, H.find("decoded ahead", l2))))
H.run(H.now + 6000)
check("r26b client: ...once (not again while the player stays near)", #allocs == 6)

-- 3. at the door on the gangway: the pressure line as the PA (2D, full volume), the vent at the door (3D)
player.x, player.y, player.z = D.cx + 0.3, D.cy - 2.0, D.z + 0.05
local n3, l3 = #allocs, #H.logs
local c1 = cue("vent", "audio/airlock_vent.mp3", 6.87, 0.75, false)
local c2 = cue("pressure", "audio/airlock_pressure_heart.mp3", 6.50, 1.0, true)
H.run(H.now + 10)
local a3 = allocsSince(n3)
check("r26b client: the vent plays at the doorway's middle (3D: full within 4 m, silent at 40 m) at its volume",
    a3[1] and a3[1].kind == "3D" and a3[1].file == "audio/airlock_vent.mp3" and a3[1].pos.x == BORE.x and a3[1].pos.y == BORE.y and
    a3[1].pos.z == BORE.z and a3[1].opts.minDistance == 4.0 and a3[1].opts.maxDistance == 40.0 and a3[1].opts.volume == 0.75)
check("r26b client: the announcer plays as the PA (2D) at full volume 2 m from the door, on the gangway side",
    a3[2] and a3[2].kind == "2D" and a3[2].file == "audio/airlock_pressure_heart.mp3" and a3[2].opts.volume == 1.0 and
    H.find(lit(("airlock: cue #%d: D028 pressure (audio/airlock_pressure_heart.mp3, 6.50 s) as the PA (2D) at volume 1.00, "):format(c2))
        .. "%d%.%d m from the door on its front %-%- handle %d+", l3) ~= nil)
H.run(H.now + 450)
check("r26b client: 0.4 s in, each clip's state is logged: playing, from the decoded cache",
    H.find(("airlock: cue #%d: D028 pressure 0%%.4 s in: playing, cached=true, duration=6%%.50, position=0%%.%%d+"):format(c2), l3) ~= nil and
    H.find(("airlock: cue #%d: D028 vent 0%%.4 s in: playing, cached=true"):format(c1), l3) ~= nil)
H.run(H.now + 8000)
check("r26b client: ...and released once they have played (no handle left), nothing said about them ending late",
    destroyed[a3[1].h] ~= nil and destroyed[a3[2].h] ~= nil and live == 0 and H.count("should have ended") == 0)

-- 4. on the deck, 30 m off: the PA quieter; 45 m off: neither the PA nor the machine
player.x, player.y, player.z = D.cx, D.cy + 30.0, D.z + 0.05
local n4, l4 = #allocs, #H.logs
local c4 = cue("welcome", "audio/airlock_welcome_heart.mp3", 6.82, 1.0, true)
H.run(H.now + 10)
local a4 = allocsSince(n4)
local d4 = math.sqrt((player.x - BORE.x) ^ 2 + (player.y - BORE.y) ^ 2 + (player.z - BORE.z) ^ 2)
local want4 = 1 - (d4 - 12) / (40 - 12)
check("r26b client: 30 m off on the deck the PA fades (full within 12 m, silent at 40 m), still 2D",
    a4[1] and a4[1].kind == "2D" and math.abs(a4[1].opts.volume - want4) < 1e-9 and
    H.find(("cue #%d: D028 welcome .- as the PA %%(2D%%) at volume 0%%.3%%d, 30%%.%%d m from the door on its back"):format(c4), l4) ~= nil,
    a4[1] and a4[1].opts.volume)
player.y = D.cy + 45.0
local n4b = #allocs
cue("departure", "audio/airlock_departure_heart.mp3", 6.16, 1.0, true)
cue("seal", "audio/airlock_seal.mp3", 2.93, 0.85, false)
H.run(H.now + 10)
check("r26b client: 45 m off: neither played, each logged", #allocs == n4b and
    H.find("cue #%d+: D028 departure: 45%.%d m from the door, too far to hear the PA %-%- not played", l4) ~= nil and
    H.find("cue #%d+: D028 seal: 45%.%d m from the door, beyond 40 m %-%- not played", l4) ~= nil)
H.run(H.now + 9000)

-- 5. a clip the decoder cannot read: its error in the log; a clip the game refuses: why
player.x, player.y, player.z = D.cx, D.cy - 3.0, D.z + 0.05
local l5 = #H.logs
local c5 = cue("release", BROKEN, 1.0, 0.9, false)
local c6 = cue("release", "audio/../../secret.mp3", 1.0, 0.9, false)
H.run(H.now + 3000)
check("r26b client: a clip the decoder cannot read: its state with the error code, 0.4 s in",
    H.find(("airlock: cue #%d: D028 release 0%%.4 s in: error, error=decode_failed"):format(c5), l5) ~= nil)
check("r26b client: ...and it is said that it did not end, and released",
    H.find(("airlock: cue #%d: D028 release: error, error=decode_failed 0%%.8 s after it should have ended %%-%%- released"):format(c5), l5) ~= nil
    and live == 0)
check("r26b client: a clip the game refuses: why it could not be played",
    H.find(lit(("airlock: cue #%d: D028 release (audio/../../secret.mp3): could not play it: audio_asset_not_declared_or_unsafe"):format(c6)), l5) ~= nil)

-- 6. a bad cue is ignored; the summary
H.deliver("crystal_palace:airlock:cue", nil, { seq = 99, door = "D028", kind = "vent" })
H.deliver("crystal_palace:airlock:cue", nil, "not a table")
H.run(H.now + 61000)
check("r26b client: the minute's summary counts the cues: played, refused, too far, decoder errors, decoded ahead",
    H.find("airlock: 7 cue%(s%) from the server: 4 played, 1 could not be played, 2 too far off, 1 decoder error%(s%), 1 not ended in "
        .. "time; 6 clip%(s%) decoded ahead") ~= nil, (select(2, H.find("cue%(s%) from the server"))))
check("r26b client: never more than 16 handles, none left over", maxLive <= 16 and live == 0, { maxLive = maxLive, live = live })
check("r26b client: no task errors", (H.errors or 0) == 0, H.errors)
return results
end

return T
