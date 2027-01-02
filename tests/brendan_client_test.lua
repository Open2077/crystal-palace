-- crystal_palace client: Brendan's prompt, menu and speech bubbles (client/brendan.lua, r25), and his voice (r26c). Run by
-- run_tests.py after harness.lua and shared/station.lua, with client/brendan.lua. The player's position, the anchors (the
-- prompt and the bubbles), the WebUI page, the E key and the game's sound (Play3DSound, GetSoundState, DestroySound) are
-- stand-ins; what the game asks the server and every sound it plays are recorded.
-- BRENDAN_MODE = "nopage": a game without WebUI; "noaudio": a game without the audio API; "pageaudio" (r26d, with
-- client/audio.lua): his voice with Web Audio on the palace's sound page (H.audioPage answers as web/audio.js does).
local L = CrystalPalace.layout
local me = { x = 0, y = 0, z = 0 }
local anchors = {}       -- handle -> { opts, live, updates }
local nAnchors = 0
local asks = {}          -- the server events: { name, payload }
local page = nil          -- his menu's page (r45: there only near a machine); gone: destroyed = true
local soundPage = nil     -- r45: the palace's sounds have a page of their own
local made = {}
local keyFn = nil

local function makePage()
    local pg = { handlers = {}, sent = {}, focus = {} }
    function pg.on(self, ev, fn) self.handlers[ev] = fn end
    function pg.send(self, ev, payload)
        self.sent[#self.sent + 1] = { ev = ev, payload = payload }
        if self.onSend then self.onSend(ev, payload) end
        return true
    end
    function pg.setFocus(self, a, b) self.focus[#self.focus + 1] = a return true end
    function pg.destroy(self) self.destroyed = true return true end
    return pg
end

Open77 = {
    character = { position = function() return me.x, me.y, me.z end },
    anchors = {
        create = function(opts)
            nAnchors = nAnchors + 1
            local h = "a" .. nAnchors
            anchors[h] = { opts = opts, live = true, updates = 0 }
            return h
        end,
        update = function(h, patch)
            local a = anchors[h]
            if not a or not a.live then return false, "unknown" end
            a.updates = a.updates + 1
            if patch.presentation then a.opts.presentation = patch.presentation end
            return true
        end,
        remove = function(h) if anchors[h] then anchors[h].live = false end return true end,
    },
    webui = (BRENDAN_MODE ~= "nopage") and { create = function(opts)
        local pg = makePage()
        pg.opts = opts
        made[#made + 1] = pg
        if opts.entry == "web/audio.html" then soundPage = pg else page = pg end
        return pg
    end } or nil,
    time = { monotonic = function() return H.now / 1000 end },
}
function RegisterKeyMapping(id, desc, key, fn) keyFn = fn return true, key end
-- the game's sound (r26c): each clip "plays" for its length (fakeLen[file], else 3 s) from when it started
local sounds, nSounds, refuseNext, fakeLen = {}, 0, nil, {}
if BRENDAN_MODE ~= "noaudio" then
    function Play3DSound(file, at, opts)
        if refuseNext then local r = refuseNext refuseNext = nil return nil, r end
        nSounds = nSounds + 1
        sounds[nSounds] = { file = file, at = at, opts = opts, started = H.now, len = fakeLen[file] or 3.0 }
        return nSounds
    end
    function GetSoundState(h)
        local s = sounds[h]
        if not s or s.destroyed then return nil, "unknown_handle" end
        if s.force then return { status = s.force, error = s.forceError or "", cached = false } end
        local el = (H.now - s.started) / 1000
        return { status = el >= s.len and "ended" or "playing", cached = true, duration = s.len, position = math.min(el, s.len),
                 volume = s.opts and s.opts.volume, spatial = true, error = "" }
    end
    function DestroySound(h) if sounds[h] then sounds[h].destroyed = true end return true end
end
function TriggerServerEvent(name, payload) asks[#asks + 1] = { name = name, payload = payload } return true end

local T = {}
function T.run()
local results = {}
local function check(name, cond, detail)
    results[#results + 1] = { name = name, ok = cond and true or false, detail = detail }
end
local function live(filter)
    local out = {}
    for h, a in pairs(anchors) do if a.live and (not filter or filter(a)) then out[#out + 1] = a end end
    return out
end
local function prompts() return live(function(a) return a.opts.tag == "brendan-prompt" end) end
local function lastAsk() return asks[#asks] and asks[#asks].payload end
local function pageSent(ev)
    local out = {}
    for _, s in ipairs(page and page.sent or {}) do if s.ev == ev then out[#out + 1] = s.payload end end
    return out
end

local M = L.brendans or {}
local SKY
for _, m in ipairs(M) do if m.name == "sky deck vending" then SKY = m end end
local function stand(m, dx, dy) me.x, me.y, me.z = m.x + (dx or 0), m.y + (dy or 0), m.z end

stand(SKY, 30, 0)
H.run(H.now + 500)
if BRENDAN_MODE == "nopage" then
    check("r25 (no WebUI): the start line says the menu could not be made",
        H.find("brendan: 0%.45%.0 %-%- 16 machines, anchors available, key E, menu NOT shown: no WebUI in this client") ~= nil)
    stand(SKY, 1.0, 0.5)
    H.run(H.now + 400)
    keyFn()
    H.run(H.now + 100)
    check("r25 (no WebUI): E still says hello (the line comes into the chat and the bubble)", lastAsk() and lastAsk().act == "hello")
    check("r25 (no WebUI): and the log says how to talk instead", H.find("brendan: no menu %(no WebUI in this client%): say it in the chat") ~= nil)
    check("r25 (no WebUI): no errors", (H.errors or 0) == 0, H.errors)
    return results
end
if BRENDAN_MODE == "noaudio" then
    check("r26c (no audio API): the start line says his lines cannot be played",
        H.find("brendan: 0%.45%.0 %-%- 16 machines, anchors available, key E, menu made within 6%.5 m of a machine, voice NOT played: no Play3DSound in this "
            .. "game %(audio%.play%)$") ~= nil)
    stand(SKY, 1.5, 0.0)
    H.run(H.now + 400)
    H.deliver("crystal_palace:brendan:say", nil, { machine = SKY.id, text = "Hello there!", ms = 7000,
        voice = { id = "greet_01", file = "audio/brendan/greet_01.mp3", seconds = 4.2, at = { x = SKY.x, y = SKY.y, z = SKY.z + 1.45 },
                  hear = 16.0, full = 2.5, volume = 1.0 } })
    H.run(H.now + 200)
    local bub = live(function(a) return a.opts.tag == "brendan-" .. SKY.id end)
    check("r26c (no audio API): the bubble still shows his line, and the log says why he is not heard (once)",
        #bub == 1 and bub[1].opts.presentation.sublabel == "Hello there!"
        and H.find("brendan: his voice cannot play here: this game has no Play3DSound %(audio%.play%)") ~= nil)
    check("r26c (no audio API): no errors", (H.errors or 0) == 0, H.errors)
    return results
end
if BRENDAN_MODE == "pageaudio" then
    check("r26d: the start line: his voice on the palace's page once it is ready (Open77's package audio until then)",
        H.find("brendan: 0%.45%.0 %-%- 16 machines, anchors available, key E, menu made within 6%.5 m of a machine, voice plays his lines at the machine "
            .. "through the palace's page %(web/audio%.html%) once it is ready %(Open77's package audio until then%)$") ~= nil)
    local evs = {}
    for ev in pairs(soundPage.handlers) do evs[#evs + 1] = ev end
    table.sort(evs)
    check("r45: the palace's sounds have a page of their own: 16 x 16 pixels, painted once a second, never drawn over the game",
        #made == 1 and soundPage.opts.width == 16 and soundPage.opts.height == 16 and soundPage.opts.fps == 1 and soundPage.opts.worldScreen == true
        and soundPage.opts.hudSuppressed == true and table.concat(evs, ",") == "audio:context,audio:hello,audio:log,audio:state", evs)
else
    check("r25: the start line: 16 machines, the anchors, the E key, the menu (r26c: and his voice played at the machine)",
        H.find("brendan: 0%.45%.0 %-%- 16 machines, anchors available, key E, menu made within 6%.5 m of a machine, voice plays his lines at the machine "
            .. "%(Play3DSound%)$") ~= nil)
end
local A = (BRENDAN_MODE == "pageaudio") and H.audioPage(soundPage, { len = fakeLen, bad = { ["audio/brendan/help_03.mp3"] = "decode_failed: bad audio" } }) or nil
check("r45: 30 m from every machine: no page of his at all", page == nil)
stand(SKY, 6.0, 0.0)
H.run(H.now + 400)
check("r25: the page is a transparent full-screen layer (the menu draws itself); r45: made 6.5 m before the machine", page and page.opts.entry == "web/brendan.html"
    and page.opts.transparent == true and page.opts.layer == "menu")
-- 0. E before the page says it is ready: a menu that may not draw never takes the keyboard; it opens as soon as the page is ready
stand(SKY, 1.0, 0.5)
H.run(H.now + 400)
keyFn()
H.run(H.now + 100)
check("r25: E before the page is ready: no menu, no keyboard taken", #pageSent("open") == 0 and #page.focus == 0 and #asks == 0, page.focus)
page.handlers["ui:ready"]({})
if A then A.hello() end
check("r45: ... and the page ready a moment later: the menu opens by itself", #pageSent("open") == 1 and page.focus[#page.focus] == true
    and lastAsk() and lastAsk().act == "hello" and H.find("brendan: his menu's page is ready after %d+ ms %(made 1 time%(s%), %d+ ms at most%)") ~= nil)
page.handlers["close"]({})
H.run(H.now + 100)
-- away from him: the page goes after 15 s; back at him: a new one
stand(SKY, 30, 0)
H.run(H.now + 14000)
check("r45: walked away: his page stays a while", page.destroyed == nil)
H.run(H.now + 1500)
check("r45: ... and after 15 s it is gone (nothing of it in the graphics card's memory)", page.destroyed == true
    and H.find("brendan: his menu's page is gone %(nobody at a machine for 15 s%)") ~= nil)
local first = page
H.run(H.now + 30000)
check("r45: no other is made while nobody is near him", page == first)
stand(SKY, 1.0, 0.5)
H.run(H.now + 400)
check("r45: back at the machine: a new page", page ~= first and page.destroyed == nil)
keyFn()
H.run(H.now + 5000)
page.handlers["ui:ready"]({})
check("r45: E, and the page ready only 5 s later: the menu does not jump up any more", #pageSent("open") == 0 and #page.focus == 0)
asks = {}
stand(SKY, 30, 0)
H.run(H.now + 400)
check("r25: no prompt far from every machine", #prompts() == 0)

-- 1. walking up: the prompt over the machine; walking away: gone
stand(SKY, 2.0, 1.0)
H.run(H.now + 400)
local pr = prompts()
check("r25: within 3.2 m: the prompt (a native card: 'Talk to Brendan', E) 1.75 m over the machine",
    #pr == 1 and pr[1].opts.render == "card" and pr[1].opts.presentation.label == "Talk to Brendan" and pr[1].opts.presentation.key == "E"
    and math.abs(pr[1].opts.position.z - (SKY.z + 1.75)) < 1e-6, pr[1] and pr[1].opts)
stand(SKY, 6.0, 0.0)
H.run(H.now + 400)
check("r25: walking off: the prompt goes", #prompts() == 0)
keyFn()
H.run(H.now + 100)
check("r25: E away from every machine does nothing", #asks == 0, #asks)

-- 2. E at the machine: the menu
stand(SKY, 1.5, 0.0)
H.run(H.now + 400)
keyFn()
H.run(H.now + 100)
local op = pageSent("open")
check("r25: E: the menu opens with the place and the four drinks", #op == 1 and op[1].machine == SKY.id and op[1].place == "sky deck vending"
    and #op[1].drinks == 4 and op[1].drinks[4].id == "broseph", op[1])
check("r25: the menu takes the mouse and keyboard", page.focus[#page.focus] == true)
check("r25: the game tells the server (open) and says hello", #asks == 2 and asks[1].payload.act == "open" and asks[2].payload.act == "hello"
    and asks[2].payload.machine == SKY.id and asks[2].name == "crystal_palace:brendan:ask")
check("r25: with the menu open the prompt is down", #prompts() == 0)
keyFn()
H.run(H.now + 100)
check("r25: E again while it is open: nothing more", #asks == 2)

-- 3. the menu's buttons only ask the server
page.handlers["act"]({ act = "joke" })
page.handlers["act"]({ act = "drink" })
page.handlers["act"]({ act = "drink", drink = "nicola" })
page.handlers["act"]({ act = "say", text = "where is the casino?" })
page.handlers["act"]({ act = "chat" })
page.handlers["act"]({ act = "self-destruct" })
check("r25: joke, drink, drink nicola, say, chat each ask the server once; nonsense is dropped",
    #asks == 7 and asks[3].payload.act == "joke" and asks[4].payload.act == "drink" and asks[4].payload.drink == nil
    and asks[5].payload.drink == "nicola" and asks[6].payload.text == "where is the casino?" and asks[7].payload.act == "chat", #asks)

-- 4. his answers: the menu shows his line for its machine; the bubble over the machine for any
H.deliver("crystal_palace:brendan:reply", nil, { machine = SKY.id, text = "Here you go: Nicola!", act = "drink", given = "nicola" })
H.deliver("crystal_palace:brendan:reply", nil, { machine = "B01", text = "not this one", act = "joke" })
H.run(H.now + 100)
local ln = pageSent("line")
check("r25: his reply shows in the menu (only the open machine's)", #ln == 1 and ln[1].text == "Here you go: Nicola!", ln)
H.deliver("crystal_palace:brendan:say", nil, { machine = SKY.id, text = "One Nicola, ice cold.", ms = 5000 })
H.run(H.now + 100)
local bub = live(function(a) return a.opts.tag == "brendan-" .. SKY.id end)
check("r25: his line in a speech bubble (a native card) 2.85 m over the machine, seen within 30 m",
    #bub == 1 and bub[1].opts.presentation.label == "Brendan" and bub[1].opts.presentation.sublabel == "One Nicola, ice cold."
    and math.abs(bub[1].opts.position.z - (SKY.z + 2.85)) < 1e-6 and bub[1].opts.maxDistance == 30.0, bub[1] and bub[1].opts)
H.deliver("crystal_palace:brendan:say", nil, { machine = SKY.id, text = "And another thing!", ms = 5000 })
H.run(H.now + 100)
bub = live(function(a) return a.opts.tag == "brendan-" .. SKY.id end)
check("r25: his next line updates the same bubble (its whole presentation)", #bub == 1 and bub[1].updates == 1
    and bub[1].opts.presentation.sublabel == "And another thing!" and bub[1].opts.presentation.accent == "#FFC440")
H.run(H.now + 5300)
check("r25: the bubble goes after its time", #live(function(a) return a.opts.tag == "brendan-" .. SKY.id end) == 0)

-- 5. closing: Bye, Esc, walking away
page.handlers["act"]({ act = "bye" })
H.run(H.now + 100)
check("r25: Bye: says bye, the menu closes, the mouse and keyboard go back, the server is told",
    asks[#asks].payload.act == "close" and asks[#asks - 1].payload.act == "bye" and #pageSent("close") == 1
    and page.focus[#page.focus] == false and H.find("brendan: menu at " .. SKY.id .. " %(sky deck vending%) closed: said bye") ~= nil)
keyFn()
H.run(H.now + 100)
page.handlers["close"]({})
H.run(H.now + 100)
check("r25: Esc closes it", #pageSent("close") == 2 and H.find("closed: Esc") ~= nil)
keyFn()
H.run(H.now + 100)
stand(SKY, 8.0, 0.0)
H.run(H.now + 400)
check("r25: walking away closes it", #pageSent("close") == 3 and H.find("closed: walked away") ~= nil)

-- 6. never stuck: a menu left open with no choice gives the keyboard back
stand(SKY, 1.5, 0.0)
H.run(H.now + 400)
keyFn()
H.run(H.now + 100)
page.handlers["act"]({ act = "joke" })
H.run(H.now + 50000)
check("r25: a choice keeps the menu open", #pageSent("close") == 3)
H.run(H.now + 11000)
check("r25: 60 s with no choice: the menu closes and gives the mouse and keyboard back",
    #pageSent("close") == 4 and page.focus[#page.focus] == false and H.find("closed: nothing chosen for 60 s") ~= nil)

-- 7. r26c: his voice. A bubble from the server carries the line's clip; this game plays it at the machine.
local function voiced(id, seconds, extra)
    local v = { id = id, file = "audio/brendan/" .. id .. ".mp3", seconds = seconds, at = { x = SKY.x, y = SKY.y, z = SKY.z + 1.45 },
                hear = 16.0, full = 2.5, volume = 1.0 }
    for k, x in pairs(extra or {}) do v[k] = x end
    return { machine = SKY.id, text = "line " .. id, ms = math.max(7000, math.floor(seconds * 1000) + 1500), voice = v }
end
if BRENDAN_MODE == "pageaudio" then
    -- r26d: the same lines with Web Audio on his page (decoded in 0.3 s the first time, then played for the clip's length)
    local function plays() return A.plays end
    stand(SKY, 1.5, 0.0)
    H.run(H.now + 400)
    fakeLen["audio/brendan/greet_03.mp3"] = 4.2
    H.deliver("crystal_palace:brendan:say", nil, voiced("greet_03", 4.2))
    H.run(H.now + 50)
    local p1 = plays()[1]
    check("r26d: his line goes to his page: the clip as open77://crystal_palace/..., full gain (2.1 m: within 2.5 m), not a "
        .. "package sound", p1 and p1.url == "open77://crystal_palace/audio/brendan/greet_03.mp3" and p1.gain == 1
        and p1.preload == false and nSounds == 0, p1)
    check("r26d: ... and logged with the page's handle and where it plays",
        H.find("brendan: " .. SKY.id .. " says greet_03 %(audio/brendan/greet_03%.mp3, 4%.20 s%) at the machine %(3D: full within "
            .. "2%.5 m, silent at 16 m%) at volume 1%.00, 2%.1 m away %-%- handle w1, the palace's page") ~= nil)
    H.run(H.now + 400)
    check("r26d: 0.4 s in, the page's state is logged: playing, output=page (decoded in 0.3 s)",
        H.find("brendan: " .. SKY.id .. " says greet_03 0%.4 s in: playing, cached=false, duration=4%.20, error=, output=page, "
            .. "pan=0%.00, position=0%.%d+, spatial=true, startMs=300%.00, via=open77, volume=1%.00") ~= nil,
        (select(2, H.find("says greet_03 0%.4 s in"))))
    H.run(H.now + 4700)
    check("r26d: when it has ended (the page said so) it is released, nothing sent, nothing reported",
        #A.stops == 0 and H.find("says greet_03: .- after it should have ended") == nil)
    fakeLen["audio/brendan/joke_05.mp3"] = 6.0
    H.deliver("crystal_palace:brendan:say", nil, voiced("joke_05", 6.0))
    H.run(H.now + 1000)
    H.deliver("crystal_palace:brendan:say", nil, voiced("joke_06", 3.0))
    H.run(H.now + 50)
    check("r26d: a new line cuts the one he is still saying: the page is told to stop it, the new one goes to the page",
        #A.stops == 1 and A.stops[1].id == "w2" and plays()[3] and plays()[3].url:match("joke_06%.mp3$") ~= nil
        and H.find("brendan: " .. SKY.id .. ": joke_05 cut short by the next line %(playing, .-output=page") ~= nil, A.stops)
    H.run(H.now + 4000)
    check("r26d: the cut line's own check does not touch the new one", #A.stops == 1
        and H.find("says joke_0[56]: .- after it should have ended") == nil)
    stand(SKY, 25.0, 0.0)
    H.run(H.now + 400)
    local nP = #plays()
    H.deliver("crystal_palace:brendan:say", nil, voiced("chat_02", 5.0))
    H.run(H.now + 100)
    check("r26d: 25 m off: not played (his own check), nothing sent to the page", #plays() == nP
        and H.find("brendan: " .. SKY.id .. " says chat_02: 25%.%d m from the machine, beyond 16 m %-%- not played") ~= nil)
    stand(SKY, 2.0, 0.0)
    H.run(H.now + 400)
    H.deliver("crystal_palace:brendan:say", nil, voiced("help_03", 3.0))
    H.run(H.now + 500)
    local s5 = sounds[nSounds]
    check("r26d: a clip the page cannot decode: started again at once with Open77's package audio (Play3DSound at the machine)",
        nSounds == 1 and s5.file == "audio/brendan/help_03.mp3" and s5.opts.maxDistance == 16.0
        and H.find("audio: audio/brendan/help_03%.mp3: started again with Open77's package audio %(handle 1%): the page could not "
            .. "play it %(decode_failed: bad audio%)") ~= nil)
    check("r26d: ...and his 0.4 s look sees it playing there",
        H.find("brendan: " .. SKY.id .. " says help_03 0%.4 s in: playing, .-output=native %(after the page failed%)") ~= nil,
        (select(2, H.find("says help_03 0%.4 s in"))))
    H.run(H.now + 4000)
    check("r26d: ...released when it has ended", s5.destroyed == true)
    H.run(H.now + 61000)
    check("r26d: his summary: 5 lines, 4 played, 1 too far off, 1 cut short",
        H.find("brendan: 5 line%(s%) from the server with his voice: 4 played, 0 could not be played, 1 too far off, 0 decoder "
            .. "error%(s%), 0 not ended in time, 1 cut short by the next") ~= nil, (select(2, H.find("line%(s%) from the server"))))
    check("r26d: the audio module's summary: 4 sent to the page, 1 failed there, 1 with the package audio after it",
        H.find("audio: 4 sound%(s%) sent to the palace's page, 1 failed there; 1 played with Open77's package audio %(1 of them "
            .. "after the page failed%)") ~= nil, (select(2, H.find("audio: %d+ sound"))))
    check("r26d: no errors", (H.errors or 0) == 0, H.errors)
    return results
end
stand(SKY, 1.5, 0.0)
H.run(H.now + 400)
fakeLen["audio/brendan/greet_03.mp3"] = 4.2
H.deliver("crystal_palace:brendan:say", nil, voiced("greet_03", 4.2))
H.run(H.now + 50)
local s1 = sounds[nSounds]
check("r26c: his line is played at the machine's screen: the clip, 1.45 m over the machine, full within 2.5 m, silent at 16 m, "
    .. "volume 1", s1 and s1.file == "audio/brendan/greet_03.mp3" and s1.at.x == SKY.x and math.abs(s1.at.z - (SKY.z + 1.45)) < 1e-6
    and s1.opts.minDistance == 2.5 and s1.opts.maxDistance == 16.0 and s1.opts.volume == 1.0, s1)
check("r26c: ... and logged: which line, the file, its length, how far, the handle",
    H.find("brendan: " .. SKY.id .. " says greet_03 %(audio/brendan/greet_03%.mp3, 4%.20 s%) at the machine %(3D: full within 2%.5 m, "
        .. "silent at 16 m%) at volume 1%.00, 2%.1 m away %-%- handle " .. nSounds) ~= nil)   -- 1.5 m off, his screen 1.45 m up
local bub7 = live(function(a) return a.opts.tag == "brendan-" .. SKY.id end)
check("r26c: the bubble shows the same words", #bub7 == 1 and bub7[1].opts.presentation.sublabel == "line greet_03")
H.run(H.now + 400)
check("r26c: 0.4 s in, the decoder's state is logged (playing, cached, the position)",
    H.find("brendan: " .. SKY.id .. " says greet_03 0%.4 s in: playing, cached=true, duration=4%.20, error=, position=0%.4") ~= nil)
H.run(H.now + 4700)
check("r26c: when it has ended it is released, and nothing is reported", s1.destroyed == true
    and H.find("says greet_03: .- after it should have ended") == nil)
-- a new line while he still speaks: the old one is cut, the new one plays
fakeLen["audio/brendan/joke_05.mp3"] = 6.0
H.deliver("crystal_palace:brendan:say", nil, voiced("joke_05", 6.0))
H.run(H.now + 1000)
local s2 = sounds[nSounds]
H.deliver("crystal_palace:brendan:say", nil, voiced("joke_06", 3.0))
H.run(H.now + 50)
local s3 = sounds[nSounds]
check("r26c: a new line at the same machine cuts the one he is still saying (released, logged)", s2.destroyed == true and s3 ~= s2
    and s3.file == "audio/brendan/joke_06.mp3" and H.find("brendan: " .. SKY.id .. ": joke_05 cut short by the next line %(playing") ~= nil)
H.run(H.now + 4000)
check("r26c: the cut line's own check does not release the new one", s3.destroyed == true and H.find("says joke_05: .- after it should have ended") == nil)
-- too far off: not played (the bubble still shows within 30 m)
stand(SKY, 25.0, 0.0)
H.run(H.now + 400)
local nBefore = nSounds
H.deliver("crystal_palace:brendan:say", nil, voiced("chat_02", 5.0))
H.run(H.now + 100)
check("r26c: 25 m off: not played (beyond 16 m), logged; the bubble still shows", nSounds == nBefore
    and H.find("brendan: " .. SKY.id .. " says chat_02: 25%.%d m from the machine, beyond 16 m %-%- not played") ~= nil
    and #live(function(a) return a.opts.tag == "brendan-" .. SKY.id end) == 1)
stand(SKY, 2.0, 0.0)
H.run(H.now + 400)
-- a clip that is not one of his: refused
nBefore = nSounds
H.deliver("crystal_palace:brendan:say", nil, voiced("x", 2.0, { file = "../../secret.mp3" }))
H.run(H.now + 100)
check("r26c: a clip outside audio/brendan/ is not played (logged)", nSounds == nBefore
    and H.find("brendan: a line's clip is not one of his %(%.%./%.%./secret%.mp3%): not played") ~= nil)
-- the game refuses the clip; a clip the decoder fails on; a clip that runs on past its length
refuseNext = "file_not_found"
H.deliver("crystal_palace:brendan:say", nil, voiced("help_02", 3.0))
H.run(H.now + 100)
check("r26c: the game refuses to play it: logged with the game's reason",
    H.find("brendan: " .. SKY.id .. " says help_02 %(audio/brendan/help_02%.mp3%): could not play it: file_not_found") ~= nil)
H.deliver("crystal_palace:brendan:say", nil, voiced("help_03", 3.0))
H.run(H.now + 50)
sounds[nSounds].force, sounds[nSounds].forceError = "error", "decoder_failed"
H.run(H.now + 500)
check("r26c: a clip the decoder fails on: its state is logged with the error, and it is released at once",
    H.find("brendan: " .. SKY.id .. " says help_03 0%.4 s in: error, cached=false, error=decoder_failed") ~= nil
    and sounds[nSounds].destroyed == true)
H.run(H.now + 3500)
fakeLen["audio/brendan/time_01.mp3"] = 9.0
H.deliver("crystal_palace:brendan:say", nil, voiced("time_01", 3.0))
H.run(H.now + 4000)
check("r26c: a clip still playing after its length (+0.8 s): logged and released",
    H.find("brendan: " .. SKY.id .. " says time_01: playing, .- 0%.8 s after it should have ended %-%- released") ~= nil
    and sounds[nSounds].destroyed == true)
H.run(H.now + 61000)
check("r26c: a summary once a minute: the lines, played, refused, too far, decoder errors, not ended, cut",
    H.find("brendan: 7 line%(s%) from the server with his voice: 5 played, 1 could not be played, 1 too far off, 1 decoder "
        .. "error%(s%), 1 not ended in time, 1 cut short by the next") ~= nil)
check("r25: no errors", (H.errors or 0) == 0, H.errors)
return results
end
return T
