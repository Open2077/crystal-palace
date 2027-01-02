-- crystal_palace client: the palace's music in a player's game (r36, 0.34.0: client/music.lua; r37: what plays for the
-- DJ booth's screens, the titles, the places' sounds). Run by run_tests.py after
-- harness.lua and shared/station.lua, with client/clock.lua and client/music.lua. The page (web/music.html) is a recorder
-- that can say it is ready; the server's settings and clock arrive as network events; the player walks between places.
local UNIX = 1796000000.0
local ME = { x = 0, y = 0, z = 0 }
local out, pages, anchors = {}, {}, {}
local pts = CrystalPalace.layout.points
-- three speakers on ring L by the Food Hall (the build's layout.speakers): louder near them
CrystalPalace.layout.speakers = {
    { x = pts.foodHall.x + 2, y = pts.foodHall.y, z = pts.foodHall.z + 3.6 },
    { x = pts.foodHall.x + 40, y = pts.foodHall.y + 5, z = pts.foodHall.z + 3.6 },
    { x = pts.casino.x, y = pts.casino.y + 1, z = pts.casino.z + 3.6 },
}
Open77 = {
    character = { position = function() return ME.x, ME.y, ME.z end },
    time = { monotonic = function() return H.now / 1000 end },
    webui = { create = function(o)
        local p = { opts = o, sent = {}, handlers = {}, focus = nil }
        function p:send(ev, payload) self.sent[#self.sent + 1] = { ev = ev, payload = payload, at = H.now } return true end
        function p:on(ev, fn) self.handlers[ev] = fn return true end
        function p:setFocus(a, b) self.focus = a return true end
        function p:destroy() self.destroyed = true return true end
        function p:emit(ev, payload) local f = self.handlers[ev] if f then f(payload or {}) end end
        pages[#pages + 1] = p
        return p
    end },
    anchors = {
        create = function(o) anchors[#anchors + 1] = o return #anchors end,
        remove = function(h) anchors[h] = false return true end,
    },
    notify = function() return true end,
}
function RegisterKeyMapping(id, name, key, fn) _G.KEYS = _G.KEYS or {} _G.KEYS[id] = fn return true, key end
FAIL_ASKS = 0      -- r36.2: this many of the music asks are refused the way a resource still being prepared is
function TriggerServerEvent(name, payload)
    out[#out + 1] = { name = name, payload = payload, at = H.now }
    if name == "crystal_palace:music?" and FAIL_ASKS > 0 then
        FAIL_ASKS = FAIL_ASKS - 1
        return false, "resource_preparing"
    end
    if name == "crystal_palace:clock" then
        SetTimeout(40, function() H.deliver("crystal_palace:clock", nil, { unix = UNIX + H.now / 1000, t = payload.t, n = payload.n }) end)
    end
    return true
end

local T = {}
function T.run()
local results = {}
local function check(name, cond, detail) results[#results + 1] = { name = name, ok = cond and true or false, detail = detail } end
local function run(ms) H.run(H.now + ms) end
local function at(p, dz) ME = { x = p.x, y = p.y, z = p.z + (dz or 0) } end
-- r36.3: two pages -- the player (a world-screen page, never drawn over the game) and the staff's panel (made on demand)
local function playerPage() for _, pg in ipairs(pages) do if pg.opts.worldScreen then return pg end end end
local function panelPage() for _, pg in ipairs(pages) do if pg.opts.layer == "menu" then return pg end end end
local function page() return playerPage() end
local function lastPage(ev)
    local best = nil
    for _, pg in ipairs(pages) do
        for i = #pg.sent, 1, -1 do
            if pg.sent[i].ev == ev then
                if not best or pg.sent[i].at >= best.at then best = pg.sent[i] end
                break
            end
        end
    end
    return best and best.payload
end
local function countPage(ev)
    local n = 0
    for _, pg in ipairs(pages) do for _, m in ipairs(pg.sent) do if m.ev == ev then n = n + 1 end end end
    return n
end
local function sent(name) local n = 0 for _, m in ipairs(out) do if m.name == name then n = n + 1 end end return n end
local function wire(t)
    t.bands = t.bands or { { id = "penthouses", z0 = 14880, z1 = 14940 }, { id = "ringL", z0 = 15020, z1 = 15090 },
                           { id = "galleria", z0 = 15090, z1 = 15160 }, { id = "skydeck", z0 = 15412, z1 = 15448 } }
    t.fadeMs, t.speakerFull, t.speakerFar, t.speakerFloor = 1200, 9.0, 28.0, 0.35
    H.deliver("crystal_palace:music", nil, t)
    run(50)
end

at(pts.foodHall)
FAIL_ASKS = 1
run(3000)
check("r36 music client: the start line (the speakers, the DJ booth)", H.find("music: 0%.45%.0: a hidden YouTube player %(an mp3 / mp4 link: the page's own player%) plays what the server sets where the player stands; 3 speaker%(s%) in the layout %(louder near them%); the Sky Studio's DJ booth %(staff: E at the DJ's spot, where the studio stands%); /palacemusic") ~= nil)
check("r36 music client: the game asks the server for the settings", sent("crystal_palace:music?") == 1)
check("r36.2 music client: the first ask refused (the resource still being prepared) is logged",
    H.find("music: asking the server for the palace's music failed %(try 1%): resource_preparing") ~= nil)
run(5000)
check("r36.2 music client: ... and the game asks again 5 s later (the settings never came)", sent("crystal_palace:music?") == 2 and
    H.find("music: asked the server for the palace's music again %(try 2%)") ~= nil)
check("r36 music client: no page while nothing plays", #pages == 0)

-- 1. the palace plays a video: the page is made and told (the id, the moment it was set, the server's time)
local since = math.floor((UNIX + 1) * 1000)
wire({ rev = 1, all = { on = true, video = "dQw4w9WgXcQ", volume = 40, since = since }, floors = {}, sectors = {} })
run(1100)
local p = page()
check("r36 music client: a setting where the player stands makes the page (web/music.html, transparent, visible)", p and
    p.opts.entry == "web/music.html" and p.opts.transparent == true and p.opts.visible == true)
check("r36.2 music client: ... with Open77's media policy (the default strict one refuses YouTube's player script and frame)",
    p and p.opts.policy == "media" and H.find("music: the music player page made %(web/music.html: the hidden YouTube player") ~= nil, p and p.opts.policy)
check("r36.3 music client: the player is a world-screen page -- 356 x 200, never drawn over the game -- and no full-screen "
    .. "page is made for it (the FPS: r36.2's was the window's size); r36.5: painted 30 times a second (at 5 YouTube stalled)",
    p and p.opts.worldScreen == true and p.opts.hudSuppressed == true and p.opts.width == 356 and p.opts.height == 200 and
    p.opts.fps == 30 and p.opts.layer == nil and #pages == 1 and
    H.find("the hidden YouTube player: 356 x 200, never drawn over the game, 30 frames a second, policy media") ~= nil, p and p.opts)
p:emit("music:hello")
run(1100)
local pl = lastPage("music:play")
check("r36 music client: the page is told to play the palace's video from its moment on the server's clock", pl and pl.video == "dQw4w9WgXcQ" and
    pl.since == since and type(pl.now) == "number" and math.abs(pl.now - (UNIX * 1000 + H.now)) < 5000, pl)
check("r36 music client: by a speaker (2 m): the setting's volume (40%)", pl and pl.volume == 40, pl and pl.volume)
run(6000)
local asks = sent("crystal_palace:music?")
run(11000)
check("r36.2 music client: once the settings came, no more asks", sent("crystal_palace:music?") == asks and asks <= 3, asks)

-- 2. walking away from the speakers turns it down, not off (35% far from them)
at({ x = pts.foodHall.x + 20, y = pts.foodHall.y - 15, z = pts.foodHall.z })
run(1100)
local vol = lastPage("music:volume")
check("r36 music client: 20-odd m from the nearest speaker: quieter, not silent", vol and vol.volume < 40 and vol.volume >= 14, vol and vol.volume)

-- 3. a floor of its own, a sector of its own: the most precise wins
wire({ rev = 2, all = { on = true, video = "dQw4w9WgXcQ", volume = 40, since = since },
       floors = { ringL = { on = true, list = "PLx0sYbCqOb8TBPRdmBHs5Iftvv9TPboYG", volume = 60, since = since + 5 } },
       sectors = { L8 = { on = false, volume = 0, since = since + 9 } } })
at(pts.foodHall)
run(1100)
check("r36.5 music client: in the Food Hall (L8: silence of its own) -- not at once: held 3 s first (logged)",
    countPage("music:stop") == 0 and H.find("here the music would change %(silence: sector L8%): changing in 3 s unless the player goes back") ~= nil)
run(3000)
check("r36 music client: in the Food Hall (L8: silence of its own) the music stops", countPage("music:stop") >= 1)
at(pts.armsMarket)
run(1100)
pl = lastPage("music:play")
check("r36 music client: in the Arms Market (ring L, no sector setting): the floor's playlist", pl and pl.list == "PLx0sYbCqOb8TBPRdmBHs5Iftvv9TPboYG", pl)
at(pts.skyport)
run(4100)
pl = lastPage("music:play")
check("r36 music client: on the Sky Deck (no floor setting): the palace's video", pl and pl.video == "dQw4w9WgXcQ" and pl.list == nil, pl)

-- r36.5: a step over the floor's edge and back (1.5 s in the Arms Market) changes nothing: called off, logged
local plays35 = countPage("music:play")
at(pts.armsMarket)
run(1500)
at(pts.skyport)
run(1100)
check("r36.5 music client: a step into ring L and back within 3 s: the music does not change (no new play), the change "
    .. "called off (logged)", countPage("music:play") == plays35 and countPage("music:stop") == 1 and
    H.find("back where it plays %(the palace%): the change to floor ringL called off after %d%.%d s") ~= nil, countPage("music:play") - plays35)
-- r36.5: the same video set on a floor too: crossing onto that floor, it plays on (no restart), at the floor's volume
wire({ rev = 3, all = { on = true, video = "dQw4w9WgXcQ", volume = 40, since = since },
       floors = { ringL = { on = true, video = "dQw4w9WgXcQ", volume = 70, since = since + 600000 } },
       sectors = { L8 = { on = false, volume = 0, since = since + 9 } } })
run(1100)
local plays36 = countPage("music:play")
at(pts.armsMarket)
run(4200)
check("r36.5 music client: the same video set on ring L too (another moment, another volume): onto ring L it plays on -- "
    .. "no new play, the volume follows (70% x 0.35 far from the speakers: 25%) (logged)", countPage("music:play") == plays36 and
    lastPage("music:volume") and lastPage("music:volume").volume == 25 and
    H.find("the same video set here %(floor ringL%): it plays on, at 25%%") ~= nil,
    { countPage("music:play") - plays36, lastPage("music:volume") })
at(pts.skyport)
run(4200)
check("r36.5 music client: ... and back on the Sky Deck, still no restart", countPage("music:play") == plays36)
wire({ rev = 4, all = { on = true, video = "dQw4w9WgXcQ", volume = 40, since = since },
       floors = { ringL = { on = true, list = "PLx0sYbCqOb8TBPRdmBHs5Iftvv9TPboYG", volume = 60, since = since + 5 } },
       sectors = { L8 = { on = false, volume = 0, since = since + 9 } } })
run(1100)

-- 4. off the station: nothing
local stops0 = countPage("music:stop")
at({ x = -3576.3, y = 383.4, z = 32.1 })
run(4100)
check("r36 music client: off the station the music stops (r36.5: after the 3 s hold)", countPage("music:stop") == stops0 + 1)

-- 5. the player's own volume and off
at(pts.skyport)
run(1100)
H.command("palacemusic", 0, { "50" })
run(1100)
vol = lastPage("music:volume")
check("r36 music client: /palacemusic 50 halves it for this player (40% x 0.35 far from the speakers -> 14%, halved 7%)",
    vol and vol.volume == 7, vol and vol.volume)
H.command("palacemusic", 0, { "off" })
run(1100)
check("r36 music client: /palacemusic off stops it for this player", countPage("music:stop") == stops0 + 2)
H.command("palacemusic", 0, { "on" })
run(1100)

-- 6. the staff's panel: its own page (made now, full screen), the keyboard taken; a change goes to the server; Esc gives it back
H.deliver("crystal_palace:music:panel", nil, { allowed = true, panel = { floors = { { id = "ringL", name = "Ring L" } }, sectors = { { id = "L8", name = "Food Hall" } } } })
run(100)
local pp = panelPage()
check("r36.3 music client: the panel is its own page, made when staff first open it (full screen, the menu layer; no "
    .. "media policy, nothing to play)", pp and #pages == 2 and pp.opts.width == 1920 and pp.opts.height == 1080 and
    pp.opts.policy == nil and pp.opts.worldScreen == nil, pp and pp.opts)
pp:emit("music:hello")
run(100)
local po = lastPage("panel:open")
check("r36 music client: the panel opens on the page with where the player stands, and takes the keyboard", po and po.place and
    po.place.sector == "T1" and pp.focus == true, po and po.place)
check("r36.3 music client: ... the panel's messages go to the panel's page, the music's to the player's", (function()
    for _, m in ipairs(p.sent) do if m.ev:find("^panel:") then return false end end
    for _, m in ipairs(pp.sent) do if m.ev:find("^music:") then return false end end
    return true end)())
pp:emit("music:set", { scope = "sector:L8", action = "play", link = "https://youtu.be/dQw4w9WgXcQ" })
run(50)
local ask = out[#out]
check("r36 music client: the panel's ask goes to the server as it is (the server checks it)", ask.name == "crystal_palace:music:set" and
    ask.payload.scope == "sector:L8" and ask.payload.action == "play")
H.deliver("crystal_palace:music:result", nil, { ok = true, text = "video dQw4w9WgXcQ at 35%" })
run(50)
check("r36 music client: the server's answer reaches the panel", lastPage("panel:result") and lastPage("panel:result").ok == true)
TriggerEvent("open77:pauseKey")
run(50)
check("r36 music client: Esc closes the panel and gives the keyboard back", lastPage("panel:close") ~= nil and pp.focus == false)
check("r45 music client: the closed panel's page waits a moment for the next opening", pp.destroyed == nil)
H.deliver("crystal_palace:music:panel", nil, { allowed = false })
run(50)
check("r36 music client: a guest's ask for the panel opens nothing", countPage("panel:open") == 1)

-- 7. a video YouTube will not play here: said to the server once
p:emit("music:state", { state = "error", code = 150, why = "its owner does not allow it", video = "dQw4w9WgXcQ" })
p:emit("music:state", { state = "error", code = 150, why = "its owner does not allow it", video = "dQw4w9WgXcQ" })
run(50)
check("r36 music client: an error from YouTube goes to the server once (and is logged)", sent("crystal_palace:music:error") == 1 and
    H.find("music: YouTube cannot play dQw4w9WgXcQ here: error 150") ~= nil)
-- 8. nothing set anywhere (staff cleared it all): quiet, and the log says how to set it
wire({ rev = 9, floors = {}, sectors = {} })
run(1100)
check("r36.2 music client: nothing set anywhere: the log says the palace is quiet until staff set a link",
    H.find("music: nothing is set anywhere: the palace is quiet until staff set a YouTube link") ~= nil)
-- 9. r37: what plays for the booth's screens (the page's music:now), the title to the server once, the places' sounds
local FXP = { club = { name = "Club (deep bass)", eq = { low = 6, mid = -1, high = 2 }, room = { mix = 0.1, size = 0.35, damping = 0.45 } },
              walkway = { name = "Walkway (light echo)", eq = { low = 0, mid = 0, high = 1 }, room = { mix = 0.14, size = 0.55, damping = 0.4 } },
              hall = { name = "Grand hall", eq = { low = 1, mid = 0, high = 1 }, room = { mix = 0.24, size = 0.8, damping = 0.3 } } }
local function wire37(rev)
    wire({ rev = rev, all = { on = true, video = "dQw4w9WgXcQ", volume = 40, since = since, by = "Rhea" }, floors = {}, sectors = {},
           fx = { floors = {}, sectors = { L8 = "club" } }, fxPresets = FXP, fxSectors = { T1 = "hall" }, fxDefault = "walkway",
           sectorNames = { L8 = "Food Hall", T1 = "Sky Port" }, dj = { enabled = true, near = 32, far = 38, dz = 8, brightness = 1.25, barsHz = 15 } })
end
wire37(10)
at(pts.skyport)
run(4200)
check("r37 music client: the place's sound where the player stands (the Sky Port: its sector's default, hall) is not applied on "
    .. "a game whose WebUI has no page sound effects -- said once", H.count("music: the place's sound %(sector T1's default: hall%) is not applied: this game's WebUI has no page sound effects") == 1)
local titles0 = sent("crystal_palace:music:title")
p:emit("music:now", { state = "playing", title = "Never Gonna Give You Up", author = "Rick Astley", video = "dQw4w9WgXcQ", at = 12, dur = 213 })
p:emit("music:now", { state = "playing", title = "Never Gonna Give You Up", author = "Rick Astley", video = "dQw4w9WgXcQ", at = 14, dur = 213 })
run(100)
local st37 = CrystalPalace.musicState()
local tl = out[#out]
check("r37 music client: the page's music:now is kept for the booth's screens (state, title, channel, where, how long) with the "
    .. "place, the settings and whether the sounds are live", st37.now and st37.now.title == "Never Gonna Give You Up" and st37.now.author == "Rick Astley" and
    st37.now.at == 14 and st37.now.dur == 213 and st37.place.sector == "T1" and st37.wire.dj.near == 32 and st37.fxLive == false and
    st37.playing.video == "dQw4w9WgXcQ", st37.now)
check("r37 music client: the title the server has not got goes to it -- once", sent("crystal_palace:music:title") == titles0 + 1 and
    tl.name == "crystal_palace:music:title" and tl.payload.video == "dQw4w9WgXcQ" and tl.payload.title == "Never Gonna Give You Up" and
    tl.payload.author == "Rick Astley", tl)
local lv0, lvWhy = CrystalPalace.musicLevels()
check("r37 music client: no music levels from a WebUI without page:audioLevels (the booth's bars follow the state then)",
    lv0 == nil and lvWhy == "no page:audioLevels in this game", lvWhy)
-- a WebUI with Open77's page sound effects and levels (the PR): the place's sound applied, again on a new place
local fxCalls = {}
p.setAudioEffects = function(self, spec) fxCalls[#fxCalls + 1] = spec return true end
p.audioLevels = function(self) return { peak = 0.5, rms = 0.3, bands = { 0.1, 0.4, 0.8 } } end
wire37(11)
run(1100)
check("r37 music client: with page sound effects the place's sound is applied: the Sky Port takes its sector's default (hall: "
    .. "its equalizer and its room) -- logged", fxCalls[#fxCalls] and fxCalls[#fxCalls].eq.low == 1 and fxCalls[#fxCalls].room.size == 0.8 and
    H.find("music: the place's sound: hall %(sector T1's default%)") ~= nil, fxCalls[#fxCalls])
local n37 = #fxCalls
run(3000)
check("r37 music client: ... once (the same place's sound is not applied again every second)", #fxCalls == n37, #fxCalls - n37)
at(pts.foodHall)
run(1100)
check("r37 music client: into the Food Hall: its own sound (club, set by staff for sector L8)", #fxCalls == n37 + 1 and
    fxCalls[#fxCalls].eq.low == 6 and fxCalls[#fxCalls].room.mix == 0.1 and H.find("music: the place's sound: club %(sector L8%)") ~= nil,
    fxCalls[#fxCalls])
local lv1 = CrystalPalace.musicLevels()
check("r37 music client: the music's own levels from the WebUI for the booth's visualizer", lv1 and lv1.peak == 0.5 and #lv1.bands == 3, lv1)
H.deliver("crystal_palace:music:panel", nil, { allowed = true, panel = { floors = {}, sectors = {} } })
run(100)
check("r37 music client: the staff's panel is told this game hears the places' sounds", lastPage("panel:open") and
    lastPage("panel:open").panel.fxLive == true, lastPage("panel:open"))
TriggerEvent("open77:pauseKey")
run(50)
-- 10. r37.1: the deck -- the playlist's track, a song that plays once, the next song in the same place at once, the page's
-- track reports to the server (the place it plays in), each once
at(pts.skyport)
local s10 = since + 900000
wire({ rev = 20, all = { on = true, list = "PLx0sYbCqOb8TBPRdmBHs5Iftvv9TPboYG", index = 2, volume = 40, since = s10, loop = false,
                         queue = { { video = "bbbbbbbbbbb", title = "Next Song" } }, qn = 1 }, floors = {}, sectors = {} })
run(4200)
local pl10 = lastPage("music:play")
check("r37.1 music client: the page is told the playlist's track (index 2), that it plays once, and the place (all)",
    pl10 and pl10.list == "PLx0sYbCqOb8TBPRdmBHs5Iftvv9TPboYG" and pl10.index == 2 and pl10.loop == false and pl10.scope == "all" and
    pl10.since == s10 and H.find("music: playing playlist PLx0sYbCqOb8TBPRdmBHs5Iftvv9TPboYG track 3 %(the palace%) at %d+%% .-, then the next %(1 queued%)") ~= nil, pl10)
local plays10 = countPage("music:play")
local logs10 = #H.logs
-- the server moves the place on (a skip, a song's end): the same place -- the page is told at once (no 3 s hold)
wire({ rev = 21, all = { on = true, list = "PLx0sYbCqOb8TBPRdmBHs5Iftvv9TPboYG", index = 3, volume = 40, since = s10 + 200000, loop = false,
                         queue = {}, qn = 0 }, floors = {}, sectors = {} })
run(1100)
local pl11 = lastPage("music:play")
check("r37.1 music client: the next track in the place the player stands in plays at once (no hold), the page told its index",
    countPage("music:play") == plays10 + 1 and pl11.index == 3 and pl11.since == s10 + 200000 and
    H.find("here the music would change %(the palace%)", logs10 + 1) == nil, pl11)
-- the page's reports go to the server for the place the song plays in -- each once
local tr0 = sent("crystal_palace:music:track")
p:emit("music:track", { list = "PLx0sYbCqOb8TBPRdmBHs5Iftvv9TPboYG", index = 3, dur = 201.5, count = 12, since = s10 + 200000 })
p:emit("music:track", { list = "PLx0sYbCqOb8TBPRdmBHs5Iftvv9TPboYG", index = 3, dur = 201.5, count = 12, since = s10 + 200000 })
p:emit("music:track", { list = "PLx0sYbCqOb8TBPRdmBHs5Iftvv9TPboYG", index = 3, dur = 201.5, count = 12, ended = true, since = s10 + 200000 })
run(50)
local tr = {}
for _, m in ipairs(out) do if m.name == "crystal_palace:music:track" then tr[#tr + 1] = m.payload end end
check("r37.1 music client: the song's length and the playlist's tracks go to the server once, its end once -- for the place "
    .. "it plays in (all), logged", sent("crystal_palace:music:track") == tr0 + 2 and tr[#tr - 1].scope == "all" and
    tr[#tr - 1].dur == 201.5 and tr[#tr - 1].count == 12 and tr[#tr - 1].ended == false and tr[#tr].ended == true and
    tr[#tr].index == 3 and H.find("music: the song playlist PLx0sYbCqOb8TBPRdmBHs5Iftvv9TPboYG track 4 of 12: ended, 202 s long %(told the server, all%)") ~= nil and
    H.find("music: the song playlist PLx0sYbCqOb8TBPRdmBHs5Iftvv9TPboYG track 4 of 12: 202 s long %(told the server, all%)") ~= nil, tr)
check("r37.1 music client: the booth's screens are told the place's key (all)", CrystalPalace.musicState().scope == "all")
-- a step onto a floor with its own song: held as before (r36.5), then played with the floor's key
wire({ rev = 22, all = { on = true, list = "PLx0sYbCqOb8TBPRdmBHs5Iftvv9TPboYG", index = 3, volume = 40, since = s10 + 200000, loop = false,
                         queue = {}, qn = 0 },
       floors = { ringL = { on = true, video = "ccccccccccc", volume = 60, since = s10, loop = true, queue = {}, qn = 0 } }, sectors = {} })
at(pts.armsMarket)
run(1100)
check("r37.1 music client: a step into another place is still held 3 s (r36.5)", H.find("here the music would change %(floor ringL%)") ~= nil and
    lastPage("music:play").video ~= "ccccccccccc")
run(3000)
check("r37.1 music client: ... then its song plays, looping, with the floor's key", lastPage("music:play").video == "ccccccccccc" and
    lastPage("music:play").loop == true and lastPage("music:play").scope == "floor:ringL")
-- the panel's deck asks pass through (queue's link, unqueue's number)
local ppd = panelPage()
ppd:emit("music:set", { scope = "floor:ringL", action = "unqueue", n = 2 })
ppd:emit("music:set", { scope = "floor:ringL", action = "queue", link = "https://youtu.be/ddddddddddd" })
run(50)
check("r37.1 music client: the panel's queue and unqueue go to the server as they are (the link, the number)",
    out[#out - 1].payload.action == "unqueue" and out[#out - 1].payload.n == 2 and out[#out].payload.action == "queue" and
    out[#out].payload.link == "https://youtu.be/ddddddddddd")
-- 11. r37.2: an mp3 / mp4 link -- the page plays the file itself (its link, sound or film, its name), reports for the file
local SONG = "https://cdn.example.com/music/Night%20Drive.mp3"
local s11 = since + 1800000
at(pts.skyport)
wire({ rev = 30, all = { on = true, url = SONG, media = "audio", title = "Night Drive.mp3", author = "cdn.example.com", volume = 40,
                         since = s11, loop = true, queue = {}, qn = 0 }, floors = {}, sectors = {} })
run(4200)
local pf = lastPage("music:play")
check("r37.2 music client: a file set where the player stands: the page is told its link, sound or film, its name, that it loops",
    pf and pf.url == SONG and pf.media == "audio" and pf.name == "Night Drive.mp3" and pf.video == nil and pf.list == nil and
    pf.loop == true and pf.since == s11 and pf.scope == "all" and
    H.find("music: playing file Night Drive%.mp3 %(the palace%) at %d+%%") ~= nil, pf)
local tl0 = sent("crystal_palace:music:title")
p:emit("music:now", { state = "playing", title = "Night Drive.mp3", author = "cdn.example.com", url = SONG, at = 3, dur = 185.2 })
run(50)
check("r37.2 music client: what plays (a file) is kept for the booth's screens; its name is not sent as a title (the server "
    .. "names files itself)", CrystalPalace.musicState().now.url == SONG and sent("crystal_palace:music:title") == tl0)
local tr11 = sent("crystal_palace:music:track")
p:emit("music:track", { url = SONG, dur = 185.2, since = s11 })
p:emit("music:track", { url = SONG, dur = 185.2, since = s11 })
run(50)
local trf = out[#out]
check("r37.2 music client: the file's length goes to the server once, for the place it plays in (logged with its name)",
    sent("crystal_palace:music:track") == tr11 + 1 and trf.name == "crystal_palace:music:track" and trf.payload.url == SONG and
    trf.payload.scope == "all" and trf.payload.dur == 185.2 and trf.payload.video == nil and
    H.find("music: the song file Night Drive%.mp3: 185 s long %(told the server, all%)") ~= nil, trf.payload)
local er11 = sent("crystal_palace:music:error")
p:emit("music:state", { state = "error", code = 4, why = "this game's page cannot decode it", url = SONG, name = "Night Drive.mp3" })
p:emit("music:state", { state = "error", code = 4, why = "this game's page cannot decode it", url = SONG, name = "Night Drive.mp3" })
run(50)
check("r37.2 music client: a file the page cannot play: said to the server once (its link), logged with its name",
    sent("crystal_palace:music:error") == er11 + 1 and out[#out].payload.url == SONG and out[#out].payload.code == 4 and
    H.find("music: the page cannot play the file Night Drive%.mp3 here: error 4") ~= nil)
-- a film queued after it: the server moves the place on -- the page told at once, a film
wire({ rev = 31, all = { on = true, url = "https://media.example.net/clips/show.mp4", media = "video", title = "show.mp4",
                         author = "media.example.net", volume = 40, since = s11 + 185200, loop = true, queue = {}, qn = 0 }, floors = {}, sectors = {} })
run(1100)
pf = lastPage("music:play")
check("r37.2 music client: the next song a film -- the page told at once (the same place), sound or film said",
    pf.url == "https://media.example.net/clips/show.mp4" and pf.media == "video" and pf.name == "show.mp4" and pf.since == s11 + 185200)
local ppf = panelPage()
ppf:emit("music:set", { scope = "all", action = "play", link = "https://cdn.example.com/" .. ("a"):rep(500) .. ".mp3" })
run(50)
check("r37.2 music client: the panel's link goes to the server whole (a file's link can be long: 700 characters at most)",
    out[#out].name == "crystal_palace:music:set" and #out[#out].payload.link == 528, #out[#out].payload.link)
-- 12. r37.6: "when im underneath the studio i cant use the studio menu to play music fix also make the studio its own location
-- to play music" -- the DJ booth's card and E where the studio stands (up; down in its pit; none while it rides), its sector
-- following it (client/studio.lua sets CrystalPalace.sectorZ: stood in for here), full volume in it, the panel on it
local SS = { state = "up", off = 0.0 }
CrystalPalace.studioState = function() return SS.state end
CrystalPalace.studioOffset = function() return SS.off end
local STL = CrystalPalace.layout.studio
local DROP = STL.drop
local CON = pts.audioConsole
local function cards()
    local o = {}
    for _, a in ipairs(anchors) do if type(a) == "table" and a.tag == "music-console" then o[#o + 1] = a end end
    return o
end
local function liveCards()
    local o = {}
    for i, a in ipairs(anchors) do if type(a) == "table" and a.tag == "music-console" then o[#o + 1] = { i = i, a = a } end end
    return o
end
local function panelAsks() return sent("crystal_palace:music:panel") end
wire({ rev = 40, all = { on = true, video = "dQw4w9WgXcQ", volume = 40, since = since, loop = true, queue = {}, qn = 0 }, floors = {},
       sectors = { STU = { on = true, video = "studioMix01", volume = 60, since = since + 5000, loop = true, queue = {}, qn = 0 } } })
at(CON, -0.05)
run(1100)
local c0 = liveCards()
local k0 = panelAsks()
_G.KEYS.cp_music_console()
run(50)
check("r37.6 music client (the studio up): at the DJ's spot the card at its place, E asks for the panel",
    #c0 == 1 and math.abs(c0[1].a.position.z - (CON.z + 1.1)) < 1e-6 and panelAsks() == k0 + 1, { #c0, c0[1] and c0[1].a.position.z })
SS.state, SS.off = "lowering", -1.5
CrystalPalace.sectorZ = { STU = { STL.floor - DROP - 0.6, STL.deck + STL.top } }
run(1100)
_G.KEYS.cp_music_console()
run(50)
local gone = anchors[c0[1].i] == false
check("r37.6 music client (it sinks): the card goes, E asks nothing while it rides", gone and #cards() == 0 and panelAsks() == k0 + 1,
    { gone, #cards() })
SS.state, SS.off = "down", -DROP
CrystalPalace.sectorZ = { STU = { STL.floor - DROP - 0.6, STL.deck - 0.6 } }
at(CON, -DROP - 0.05)
run(1100)
local c1 = cards()
_G.KEYS.cp_music_console()
run(50)
check("r37.6 music client (down, under the deck in its pit): the card at the DJ's spot down there, E asks for the panel -- logged",
    #c1 == 1 and math.abs(c1[1].position.z - (CON.z - DROP + 1.1)) < 1e-6 and panelAsks() == k0 + 2 and
    H.find("music: the DJ booth's card at %d+%.%d+ %(the studio down in its pit%)") ~= nil, { #c1, c1[1] and c1[1].position.z })
run(4200)
local ms = CrystalPalace.musicState()
local pv = lastPage("music:play")
check("r37.6 music client (in its pit): the studio's own music plays down there (its sector follows it), at full volume -- its "
    .. "own PA stacks, not the palace's far speakers", ms.place.sector == "STU" and ms.place.studio == true and pv and
    pv.video == "studioMix01" and pv.scope == "sector:STU" and pv.volume == math.floor(60 * ms.mine / 100 + 0.5),
    { ms.place, pv and pv.video, pv and pv.volume, ms.mine })
H.deliver("crystal_palace:music:panel", nil, { allowed = true, panel = { floors = { { id = "skydeck", name = "Sky Deck" } },
                                                                    sectors = { { id = "STU", name = "The Sky Studio" } } } })
run(100)
local pp6 = pages[#pages]
check("r45 music client: the panel's old page is long gone (20 s after it was closed), this is a new one; the player's page stays",
    pp.destroyed == true and pp6 ~= pp and pp6.opts.layer == "menu" and not p.destroyed
    and H.find("music: the music panel's page is gone %(closed for 20 s%)") ~= nil)
pp6:emit("music:hello")
local po6 = lastPage("panel:open")
check("r37.6 music client: the panel opened down there says the player is in the Sky Studio (the page opens on it)",
    po6 and po6.place and po6.place.sector == "STU" and po6.place.studio == true, po6 and po6.place)
TriggerEvent("open77:pauseKey")
run(50)
-- up on the deck over its roof (the studio still down): no card, the deck's music again
at(CON, 0.3)
run(1100)
check("r37.6 music client (down, the player up on the deck over it): no card", #cards() == 0, #cards())
SS.state, SS.off = "up", 0.0
CrystalPalace.sectorZ = nil
check("r36 music client: no Lua errors", (H.errors or 0) == 0 and H.find("tick failed") == nil and H.find("failed here") == nil and
    H.find("never answered") == nil, H.find("tick failed") and H.logs[H.find("tick failed")])
return results
end

return T
