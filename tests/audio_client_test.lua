-- crystal_palace client: the palace's sounds on its WebUI page (client/audio.lua, r26d). Run by run_tests.py after
-- harness.lua and shared/station.lua, with client/audio.lua. The pages are stand-ins that record what the game sends them;
-- the test answers as web/audio.js does (the page itself runs for real in Chromium in tests/audio_e2e.py). The player,
-- the camera and Open77's package audio (Play2DSound, Play3DSound, GetSoundState, DestroySound) are stand-ins too.
-- AUDIO_MODE: nil (Brendan's page is handed over), "ownpage" (no Brendan: the palace makes its own page), "neverready"
-- (the page never says it is ready), "blocked" (the page's Web Audio does not run until a click), "sendfail" (the page
-- refuses what the game sends it), "refused" (the game refuses the palace a page), "nowebui" (no WebUI: package audio
-- only), "nothing" (neither).
local MODE = AUDIO_MODE
local me = { x = 100.0, y = 200.0, z = 31.45 }      -- at the machine's height: the distances stay round
local cam = { pos = { x = 100.0, y = 200.0, z = 31.6 }, fwd = { x = 0.0, y = 1.0, z = 0.0 } }
local created = {}           -- the pages the game made (Open77.webui.create)
local natives = {}           -- every native allocation: { h, kind, file, at, opts }
local nState = {}            -- h -> { status, ... }

local function makePage(opts)
    local pg = { opts = opts, handlers = {}, sent = {} }
    function pg.on(self, ev, fn) self.handlers[ev] = fn return #self.sent + 1 end
    function pg.send(self, ev, payload)
        if MODE == "sendfail" then return false, "surface_gone" end
        self.sent[#self.sent + 1] = { ev = ev, payload = payload }
        if self.onSend then self.onSend(ev, payload) end
        return true
    end
    return pg
end

Open77 = {
    time = { monotonic = function() return H.now / 1000 end },
    character = { position = function() return me.x, me.y, me.z end },
    camera = { view = function() return { position = cam.pos, forward = cam.fwd, fov = 70 } end },
}
if MODE ~= "nowebui" and MODE ~= "nothing" then
    Open77.webui = { create = function(opts)
        if MODE == "refused" then return nil, "webui_surface_quota" end
        local pg = makePage(opts)
        created[#created + 1] = pg
        return pg
    end }
end
if MODE ~= "nothing" then
    local n = 0
    local function alloc(kind, file, at, opts)
        n = n + 1
        natives[#natives + 1] = { h = n, kind = kind, file = file, at = at, opts = opts or {} }
        nState[n] = { status = "playing", cached = false, duration = 3.0, position = 0.1, error = "" }
        return n
    end
    function Play2DSound(file, opts) return alloc("2D", file, nil, opts) end
    function Play3DSound(file, at, opts) return alloc("3D", file, at, opts) end
    function GetSoundState(h) local s = nState[h] if not s then return nil, "sound_not_found" end return s end
    function DestroySound(h) if nState[h] then nState[h].destroyed = true end return true end
end

local T = {}
function T.run()
local results = {}
local function check(name, cond, detail)
    results[#results + 1] = { name = name, ok = cond and true or false, detail = detail }
end
local function lit(text) return (text:gsub("[%^%$%(%)%%%.%[%]%*%+%-%?]", "%%%0")) end
local S = CrystalPalace.sound
local AT = { x = 102.0, y = 200.0, z = 31.45 }          -- 2 m east of the player
local OPTS = { volume = 1.0, minDistance = 2.5, maxDistance = 16.0 }
local START = "audio: 0.26.0: the palace's sounds (Brendan, the airlock) play "
local pg = nil
local function sent(ev, from)
    local out = {}
    for i = (from or 0) + 1, #(pg and pg.sent or {}) do
        if pg.sent[i].ev == ev then out[#out + 1] = pg.sent[i].payload end
    end
    return out
end
local function nSent() return pg and #pg.sent or 0 end
local function walk(x) me.x, cam.pos.x = x, x end

check("r26d audio: CrystalPalace.sound offers the natives' calls (play2D, play3D, state, destroy, output) and adopt, describe, "
    .. "available", type(S) == "table" and type(S.play2D) == "function" and type(S.play3D) == "function"
    and type(S.state) == "function" and type(S.destroy) == "function" and type(S.output) == "function"
    and type(S.adopt) == "function" and type(S.describe) == "function" and type(S.available) == "function")
check("r26d audio: until the start has waited for Brendan's page, describe() says so",
    S.describe() == ((MODE == "nothing") and "the palace's page once it is made (this game has no package audio meanwhile)"
        or "the palace's page once it is made (Open77's package audio until then)") and S.available() == true, S.describe())

-- ------------------------------------------------------------------ no page
if MODE == "nothing" or MODE == "nowebui" or MODE == "refused" then
    H.run(H.now + 5300)
    local why = (MODE == "refused") and "its own page was refused: webui_surface_quota" or "no WebUI in this client"
    if MODE == "nothing" then
        check("r26d audio (no WebUI, no package audio): the start line says nothing plays them",
            H.find(lit(START .. "nowhere: no page (no WebUI in this client) and no package audio in this game")) ~= nil)
        local h, why2 = S.play3D("audio/brendan/greet_01.mp3", AT, OPTS)
        check("r26d audio (nothing): nothing can play: available() is false, describe() says why, a sound is refused with the reason",
            S.available() == false and S.describe() == "nothing: no page (no WebUI in this client) and no package audio in this game"
            and h == nil and why2 == "this game has no Play3DSound (audio.play)", { S.describe(), h, why2 })
    else
        check(("r26d audio (%s): after 5 s with no page handed over, the start line says the package audio plays them, and why"):format(
            MODE == "refused" and "the game refuses it a page" or "no WebUI"),
            H.find(lit(START .. "with Open77's package audio (no page: " .. why .. ")")) ~= nil)
        local h = S.play3D("audio/brendan/greet_01.mp3", AT, OPTS)
        check("r26d audio (" .. MODE .. "): a 3D sound is Play3DSound with the caller's options; its handle is the native's number",
            h == 1 and natives[1].kind == "3D" and natives[1].file == "audio/brendan/greet_01.mp3" and natives[1].at.x == AT.x
            and natives[1].opts.minDistance == 2.5 and natives[1].opts.maxDistance == 16.0 and natives[1].opts.volume == 1.0
            and S.output(h) == "Open77's package audio", natives[1])
        check("r26d audio (" .. MODE .. "): state() is the native's; destroy() releases it",
            S.state(h).status == "playing" and S.destroy(h) and nState[1].destroyed == true)
        check("r26d audio (" .. MODE .. "): describe() names the package audio and why",
            S.describe() == "Open77's package audio (no page: " .. why .. ")", S.describe())
    end
    check("r26d audio (" .. MODE .. "): no task errors", (H.errors or 0) == 0, H.errors)
    return results
end

-- ------------------------------------------------------------------ the page: Brendan's, or the palace's own
if MODE == "ownpage" then
    H.run(H.now + 4900)
    check("r26d audio (no Brendan page): nothing made for 5 s while it waits for his", #created == 0)
    H.run(H.now + 400)
    pg = created[1]
    local o = pg and pg.opts or {}
    check("r26d audio (no Brendan page): then its own page: web/audio.html, a 16x16 transparent HUD layer at 1 fps that draws "
        .. "nothing and takes no input", #created == 1 and o.entry == "web/audio.html" and o.layer == "hud" and o.width == 16
        and o.height == 16 and o.fps == 1 and o.transparent == true and o.visible == true, o)
    check("r26d audio (own page): the start line names it",
        H.find(lit(START .. "on its own audio page (web/audio.html: Web Audio, where the game's sound plays), Open77's package "
            .. "audio as the fallback")) ~= nil)
    local A = H.audioPage(pg, { len = { ["audio/airlock_pressure_heart.mp3"] = 6.50 } })
    H.run(H.now + 600)
    A.hello()
    check("r26d audio (own page): ready", H.find(lit("audio: the palace's page (web/audio.html) is ready in ") .. "%d+"
        .. lit(" ms: Web Audio running at 48000 Hz -- the palace's sounds play on it, where the game's sound plays")) ~= nil)
    local h = S.play2D("audio/airlock_pressure_heart.mp3", { volume = 1.0 })
    H.run(H.now + 400)
    local st = S.state(h)
    check("r26d audio (own page): a 2D sound plays on it (the page's answer: playing, its length)", type(h) == "string"
        and #A.plays == 1 and st.status == "playing" and st.duration == 6.50 and st.output == "page" and #natives == 0, st)
    H.run(H.now + 7000)
    check("r26d audio (own page): ...and ends", S.state(h).status == "ended")
    check("r26d audio (own page): no task errors", (H.errors or 0) == 0, H.errors)
    return results
end

pg = makePage({ entry = "web/brendan.html" })      -- client/brendan.lua's page, made by it and handed over
local okA = S.adopt(pg, "web/brendan.html")
local okB, whyB = S.adopt(makePage({}), "another")
check("r26d audio: Brendan's page is handed over (once: a second page is refused)", okA == true and okB == false
    and whyB == "the palace already has its page")
H.run(H.now + 300)
check("r26d audio: the start line: Brendan's page, Open77's package audio as the fallback",
    H.find(lit(START .. "on Brendan's page (web/brendan.html: Web Audio, where the game's sound plays), Open77's package "
        .. "audio as the fallback")) ~= nil)
local evs = {}
for ev in pairs(pg.handlers) do evs[#evs + 1] = ev end
table.sort(evs)
check("r26d audio: on his page it listens to its own events only (his ui:ready stays his); no page of its own",
    table.concat(evs, ",") == "audio:context,audio:hello,audio:log,audio:state" and #created == 0, evs)

-- before the page is ready: Open77's package audio
local h0 = S.play3D("audio/brendan/greet_01.mp3", AT, OPTS)
check("r26d audio: before the page is ready a sound is Open77's package audio (Play3DSound, a number)",
    type(h0) == "number" and #natives == 1 and nSent() == 0 and S.output(h0) == "Open77's package audio")
check("r26d audio: describe() says the page plays them once it is ready",
    S.describe() == "the palace's page (web/brendan.html) once it is ready (Open77's package audio until then)", S.describe())
S.destroy(h0)

if MODE == "neverready" then
    H.run(H.now + 21000)
    check("r26d audio (never ready): after 20 s the log says the page has not said it is ready -- once",
        H.count(lit("audio: the palace's page (web/brendan.html) has not said it is ready after 20 s: Open77's package audio "
            .. "until it does")) == 1)
    local h = S.play2D("audio/airlock_pressure_heart.mp3", { volume = 0.9 })
    check("r26d audio (never ready): sounds keep playing with the package audio", type(h) == "number"
        and natives[#natives].kind == "2D" and natives[#natives].opts.volume == 0.9 and nSent() == 0)
    check("r26d audio (never ready): no task errors", (H.errors or 0) == 0, H.errors)
    return results
end

-- the page says it is ready
H.run(H.now + 700)
if MODE == "blocked" then
    pg.handlers["audio:hello"]({ state = "suspended", rate = 48000, waiting = "audio_blocked: suspended" })
    check("r26d audio (Web Audio not running): the ready line says so, and that a click or a key starts it",
        H.find(lit("audio: the palace's page (web/brendan.html) is ready in ") .. "%d+" .. lit(" ms: Web Audio suspended at "
            .. "48000 Hz -- not running yet (audio_blocked: suspended): Open77's package audio until it runs (a click or a key "
            .. "on the page starts it)")) ~= nil)
    check("r26d audio (not running): describe() says so",
        S.describe() == "the palace's page (web/brendan.html) once its Web Audio runs (Open77's package audio until then)", S.describe())
    local h1 = S.play3D("audio/brendan/joke_01.mp3", AT, OPTS)
    check("r26d audio (not running): sounds play with the package audio at once (nothing sent to the page, no failure)",
        type(h1) == "number" and nSent() == 0 and natives[#natives].file == "audio/brendan/joke_01.mp3")
    pg.handlers["audio:context"]({ state = "running" })
    check("r26d audio (not running): the page's Web Audio starts (a click on the menu): logged",
        H.find(lit("audio: the page's Web Audio is running now: the palace's sounds play on it")) ~= nil)
    local h2 = S.play3D("audio/brendan/joke_02.mp3", AT, OPTS)
    check("r26d audio (not running): ...and from then on the sounds go to the page", h2 == "w1" and #sent("audio:play") == 1)
    pg.handlers["audio:context"]({ state = "suspended" })
    local h3 = S.play2D("audio/airlock_seal.mp3", { volume = 0.85 })
    check("r26d audio (not running): it stops again: logged, and the package audio plays them meanwhile",
        type(h3) == "number" and H.find(lit("audio: the page's Web Audio is suspended now: Open77's package audio until it runs "
            .. "again")) ~= nil)
    check("r26d audio (blocked): no task errors", (H.errors or 0) == 0, H.errors)
    return results
end
pg.handlers["audio:hello"]({ state = "running", rate = 48000 })
check("r26d audio: the page ready is logged: how long it took, its Web Audio state and rate",
    H.find(lit("audio: the palace's page (web/brendan.html) is ready in ") .. "%d+" .. lit(" ms: Web Audio running at 48000 Hz -- "
        .. "the palace's sounds play on it, where the game's sound plays")) ~= nil)
check("r26d audio: describe() now names the page",
    S.describe() == "the palace's page (web/brendan.html: Web Audio, where the game's sound plays)", S.describe())

if MODE == "sendfail" then
    local h = S.play3D("audio/brendan/greet_02.mp3", AT, OPTS)
    check("r26d audio (the page refuses what it is sent): the sound plays with the package audio, the page is no longer used",
        type(h) == "number" and natives[#natives].file == "audio/brendan/greet_02.mp3"
        and H.find(lit("audio: the palace's page is no longer used for its sounds (sending it a sound failed: surface_gone): "
            .. "Open77's package audio from now on")) ~= nil, h)
    check("r26d audio (sendfail): no task errors", (H.errors or 0) == 0, H.errors)
    return results
end

-- 1. a 3D sound on the page: what is sent, its states, kept in place while the player walks and turns
local n0 = nSent()
local h1 = S.play3D("audio/brendan/greet_01.mp3", AT, OPTS)
local p1 = sent("audio:play", n0)[1]
check("r26d audio: a 3D sound goes to the page: its id, open77://crystal_palace/<file> (and ../<file>), full gain within "
    .. "2.5 m, panned right (the machine is 2 m to the camera's right)", h1 == "w1" and p1 and p1.id == "w1"
    and p1.url == "open77://crystal_palace/audio/brendan/greet_01.mp3" and p1.rel == "../audio/brendan/greet_01.mp3"
    and p1.gain == 1 and math.abs(p1.pan - 0.8) < 1e-9 and p1.preload == false and p1.offset == 0 and #natives == 1, p1)
check("r26d audio: until the page answers, the sound is loading", S.state(h1).status == "loading"
    and S.output(h1) == "the palace's page")
pg.handlers["audio:state"]({ id = "w1", status = "playing", duration = 4.2, cached = false, ms = 38, via = "open77" })
H.run(H.now + 1000)
local st1 = S.state(h1)
check("r26d audio: playing: the position runs from when the page started it, with its length, the gain, the pan, the way "
    .. "the clip came", st1.status == "playing" and math.abs(st1.position - 1.0) < 0.15 and st1.duration == 4.2
    and st1.volume == 1 and math.abs(st1.pan - 0.8) < 1e-9 and st1.output == "page" and st1.spatial == true
    and st1.cached == false and st1.startMs == 38 and st1.via == "open77", st1)
local nW = nSent()
walk(AT.x - 9.25)
H.run(H.now + 250)
local u1 = sent("audio:update", nW)
check("r26d audio: the player walks off to 9.25 m: the page is told the gain (0.5: halfway from 2.5 to 16 m), once",
    #u1 == 1 and u1[1].id == "w1" and math.abs(u1[1].gain - 0.5) < 0.002, u1)
H.run(H.now + 1000)
check("r26d audio: standing still: nothing more is sent", #sent("audio:update", nW) == 1)
cam.fwd = { x = 1.0, y = 0.0, z = 0.0 }
H.run(H.now + 200)
local u2 = sent("audio:update", nW)
check("r26d audio: the camera turns to face it: the pan goes to the middle", #u2 == 2 and math.abs(u2[2].pan) < 1e-9, u2)
cam.fwd = { x = 0.0, y = -1.0, z = 0.0 }   -- facing south: the machine (east) is on the left
H.run(H.now + 200)
local u3 = sent("audio:update", nW)
check("r26d audio: facing away (south): it is on the left", #u3 == 3 and math.abs(u3[3].pan + 0.8) < 1e-9, u3)
walk(AT.x - 20)
H.run(H.now + 200)
local u4 = sent("audio:update", nW)
check("r26d audio: beyond 16 m: silent (gain 0)", #u4 == 4 and u4[4].gain == 0, u4)
pg.handlers["audio:state"]({ id = "w1", status = "ended", duration = 4.2 })
local st1e = S.state(h1)
check("r26d audio: ended: the state says so, the position is its length", st1e.status == "ended" and st1e.position == 4.2, st1e)
local nE = nSent()
S.destroy(h1)
check("r26d audio: releasing an ended sound sends nothing; its handle is gone", nSent() == nE and S.state(h1) == nil)
walk(AT.x - 2.0)
cam.fwd = { x = 0.0, y = 1.0, z = 0.0 }

-- 2. a 2D sound: no distance or direction; stopped while playing
local h2 = S.play2D("audio/airlock_pressure_heart.mp3", { volume = 0.8 })
local p2 = sent("audio:play", nE)[1]
check("r26d audio: a 2D sound goes to the page at its volume, in the middle", h2 == "w2" and p2.gain == 0.8 and p2.pan == 0
    and p2.url == "open77://crystal_palace/audio/airlock_pressure_heart.mp3", p2)
pg.handlers["audio:state"]({ id = "w2", status = "playing", duration = 6.50, cached = true, ms = 2 })
local nW2 = nSent()
walk(AT.x - 12)
H.run(H.now + 300)
check("r26d audio: a 2D sound is not moved with the player", #sent("audio:update", nW2) == 0)
S.destroy(h2)
local sp2 = sent("audio:stop", nW2)
check("r26d audio: releasing a sound still playing stops it on the page", #sp2 == 1 and sp2[1].id == "w2" and S.state(h2) == nil, sp2)
walk(AT.x - 2.0)

-- 3. decoded ahead (paused): decoded on the page, never played
local nP = nSent()
local h3 = S.play2D("audio/airlock_vent.mp3", { volume = 0, paused = true })
local p3 = sent("audio:play", nP)[1]
check("r26d audio: paused = decode ahead: the page is asked to decode it only", p3 and p3.preload == true and p3.gain == 0, p3)
check("r26d audio: ...loading until the page has it", S.state(h3).status == "loading")
pg.handlers["audio:state"]({ id = h3, status = "paused", duration = 6.87, cached = false, ms = 120 })
local st3 = S.state(h3)
check("r26d audio: ...then paused, with its length (decoded)", st3.status == "paused" and st3.duration == 6.87 and st3.position == 0, st3)
local nP2 = nSent()
S.destroy(h3)
check("r26d audio: releasing a decoded-ahead sound sends nothing (it never played)", nSent() == nP2)

-- 4. the page starts again (its browser restored): what it played is gone
local h4 = S.play3D("audio/brendan/chat_02.mp3", AT, OPTS)
pg.handlers["audio:state"]({ id = h4, status = "playing", duration = 5.0 })
pg.handlers["audio:hello"]({ state = "running", rate = 48000 })
check("r26d audio: the page says hello again (restored): its sounds are stopped, logged",
    S.state(h4).status == "stopped" and H.find(lit("audio: the palace's page started again (Web Audio running): 1 sound(s) it "
        .. "had are gone")) ~= nil)
local nR = nSent()
S.destroy(h4)
check("r26d audio: ...releasing one sends nothing", nSent() == nR)

-- 5. a sound the page cannot play: started again with the package audio at once; three in a row: the page is left alone
local nX = #natives
local h5 = S.play3D("audio/brendan/nope_01.mp3", AT, OPTS)
pg.handlers["audio:state"]({ id = h5, status = "error", error = "fetch_failed: HTTP 404" })
check("r26d audio: the page could not fetch it: logged, and the same sound starts with Play3DSound at once (its options)",
    #natives == nX + 1 and natives[#natives].file == "audio/brendan/nope_01.mp3" and natives[#natives].opts.maxDistance == 16.0
    and H.find(lit("audio: the page could not play audio/brendan/nope_01.mp3: fetch_failed: HTTP 404")) ~= nil
    and H.find(lit("audio: audio/brendan/nope_01.mp3: started again with Open77's package audio (handle ") .. "%d+"
        .. lit("): the page could not play it (fetch_failed: HTTP 404)")) ~= nil)
local st5 = S.state(h5)
check("r26d audio: ...its handle now follows the package audio's sound", st5 and st5.status == "playing"
    and st5.output == "native (after the page failed)" and S.output(h5) == "Open77's package audio, after the page failed", st5)
local nat5 = natives[#natives].h
S.destroy(h5)
check("r26d audio: ...and releasing it releases that one", nState[nat5].destroyed == true)
local h6 = S.play3D("audio/brendan/chat_01.mp3", AT, OPTS)
pg.handlers["audio:state"]({ id = h6, status = "playing", duration = 5.0 })
local h7 = S.play3D("audio/brendan/bad_01.mp3", AT, OPTS)
pg.handlers["audio:state"]({ id = h7, status = "error", error = "decode_failed: bad audio" })
local h8 = S.play3D("audio/brendan/bad_02.mp3", AT, OPTS)
pg.handlers["audio:state"]({ id = h8, status = "error", error = "decode_failed: bad audio" })
check("r26d audio: a good sound resets the count: two failures after it, the page is still used",
    S.describe() == "the palace's page (web/brendan.html: Web Audio, where the game's sound plays)")
local h9 = S.play3D("audio/brendan/bad_03.mp3", AT, OPTS)
pg.handlers["audio:state"]({ id = h9, status = "error", error = "decode_failed: bad audio" })
check("r26d audio: the third failure in a row: the page is no longer used (logged with the last reason)",
    H.find(lit("audio: the palace's page is no longer used for its sounds (3 failures in a row, the last: decode_failed: bad "
        .. "audio): Open77's package audio from now on")) ~= nil
    and S.describe() == "Open77's package audio (the page is not used: 3 failures in a row, the last: decode_failed: bad audio)")
local h10 = S.play3D("audio/brendan/greet_01.mp3", AT, OPTS)
check("r26d audio: ...and from then on sounds play with the package audio", type(h10) == "number")
H.run(H.now + 61000)
check("r26d audio: a summary once a minute: sent to the page, failed there, the package audio's (after the page failed), why",
    H.find(lit("audio: 9 sound(s) sent to the palace's page, 4 failed there; 6 played with Open77's package audio (4 of them "
        .. "after the page failed) -- the page is not used: 3 failures in a row, the last: decode_failed: bad audio")) ~= nil,
    (select(2, H.find("audio: %d+ sound"))))
check("r26d audio: no task errors", (H.errors or 0) == 0, H.errors)
return results
end
return T
