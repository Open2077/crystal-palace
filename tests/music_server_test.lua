-- crystal_palace server: the palace's music (r36, 0.34.0: server/music.lua; r37: the places' sounds, the titles; r37.1:
-- the deck -- the queue, skip and back, the songs' ends from the games' reports). Run by run_tests.py after harness.lua,
-- shared/station.lua and shared/config.lua, with server/main.lua and server/music.lua. Staff and guests are acl stand-ins;
-- the resource's store is a table (Open77.kvp); what goes to the games is recorded.
local cfg = CrystalPalace.config
local P, notes, staffOf, KV = {}, {}, {}, {}
local UNIX = 1796000000.25

Open77 = {
    ready = { isReady = function(id) return P[id] ~= nil end },
    players = {
        position = function(id) local p = P[id] return p and { x = p.x, y = p.y, z = p.z } or nil end,
        positions = function() local o = {} for id, p in pairs(P) do o[id] = { x = p.x, y = p.y, z = p.z } end return o end,
        get = function(id) return P[id] and { id = id, name = P[id].name } or nil end,
        teleport = function() return nil, "not in this test" end,
    },
    routingBuckets = { getPlayer = function() return 0 end, setPlayer = function() return true end },
    notifications = { send = function(id, n) notes[id] = notes[id] or {} table.insert(notes[id], n.message) return 1 end },
    acl = { isAllowed = function(id, perm) return staffOf[id] ~= nil and staffOf[id][perm] == true end },
    environment = { setTime = function() return nil, "environment_unavailable" end },
    -- the server's clock stands still until the deck's part sets CLOCK (then it runs with the simulated time)
    time = { unix = function() return UNIX + (CLOCK and (H.now - CLOCK) / 1000 or 0) end },
    kvp = { get = function(k) return KV[k] end, set = function(k, v) KV[k] = v return true end },
}
function TriggerClientEvent(name, target, payload)
    table.insert(H.sent, { name = name, to = target, payload = payload, at = H.now })
    return true
end

local T = {}
function T.run()
local results = {}
local function check(name, cond, detail) results[#results + 1] = { name = name, ok = cond and true or false, detail = detail } end
local function last(name, to)
    for i = #H.sent, 1, -1 do local m = H.sent[i] if m.name == name and (to == nil or m.to == to) then return m.payload end end
end
local M = CrystalPalace.music
TriggerEvent("onResourceStart", "crystal_palace")
H.run(H.now + 100)
check("r36 music: the start line (floors, the store, who may set it)", H.find("music: 0%.34%.0 on: 9 floor%(s%), sectors by the layout; 0 setting%(s%) kept from before; staff: crystal_palace%.staff") ~= nil)

-- 1. the links: YouTube's own forms (a video, a playlist, short links, embeds, shorts, music), nothing else
local cases = {
    { "https://www.youtube.com/watch?v=dQw4w9WgXcQ", "dQw4w9WgXcQ", nil },
    { "https://youtu.be/dQw4w9WgXcQ?si=abc", "dQw4w9WgXcQ", nil },
    { "youtube.com/watch?v=dQw4w9WgXcQ&t=42", "dQw4w9WgXcQ", nil },
    { "https://m.youtube.com/watch?v=dQw4w9WgXcQ", "dQw4w9WgXcQ", nil },
    { "https://music.youtube.com/watch?v=dQw4w9WgXcQ&list=RDAMVMdQw4w9WgXcQ", "dQw4w9WgXcQ", nil },
    { "https://www.youtube.com/embed/dQw4w9WgXcQ", "dQw4w9WgXcQ", nil },
    { "https://www.youtube.com/shorts/dQw4w9WgXcQ", "dQw4w9WgXcQ", nil },
    { "https://www.youtube.com/playlist?list=PLx0sYbCqOb8TBPRdmBHs5Iftvv9TPboYG", nil, "PLx0sYbCqOb8TBPRdmBHs5Iftvv9TPboYG" },
    { "https://www.youtube.com/watch?v=dQw4w9WgXcQ&list=PLx0sYbCqOb8TBPRdmBHs5Iftvv9TPboYG", "dQw4w9WgXcQ", "PLx0sYbCqOb8TBPRdmBHs5Iftvv9TPboYG" },
    { "dQw4w9WgXcQ", "dQw4w9WgXcQ", nil },
}
local parsedOk, bad = true, {}
for _, c in ipairs(cases) do
    local src = M.parse(c[1])
    if not src or src.video ~= c[2] or src.list ~= c[3] then parsedOk = false bad[#bad + 1] = c[1] end
end
check("r36 music: YouTube links read: watch, youtu.be, m., music., embed, shorts, a playlist, a video in a playlist, a bare id (a mix is the video)",
    parsedOk, bad)
local refused = true
for _, l in ipairs({ "https://evil.example.com/watch?v=dQw4w9WgXcQ", "javascript:alert(1)", "https://www.youtube.com/watch?v=short",
                     "https://www.youtube.com/watch?v=dQw4w9WgXcQ\"><script>", "", ("x"):rep(400) }) do
    if M.parse(l) then refused = false bad[#bad + 1] = l end
end
check("r36 music: anything else refused (another site, a script, a broken id, nothing, a link too long)", refused, bad)

-- 2. staff only: a guest asks for the panel and to set it
P[1] = { name = "Guest", x = -15000, y = 10500, z = 15451 }
P[2] = { name = "Rhea", x = -15000, y = 10500, z = 15451 }
staffOf[2] = { ["crystal_palace.staff"] = true }
H.deliver("crystal_palace:music:panel", 1, {})
H.deliver("crystal_palace:music:set", 1, { scope = "all", action = "play", link = "https://youtu.be/dQw4w9WgXcQ" })
H.run(H.now + 100)
check("r36 music: a guest gets no panel and cannot set the music (logged)", last("crystal_palace:music:panel", 1).allowed == false and
    last("crystal_palace:music:result", 1).ok == false and M.all == nil and H.find("music: player 1 tried to change the music %(all play%): not staff") ~= nil)
H.deliver("crystal_palace:music:panel", 2, {})
H.run(H.now + 100)
local pn = last("crystal_palace:music:panel", 2)
check("r36 music: staff get the panel: the floors, every sector (once, by id), what is set", pn and pn.allowed and #pn.panel.floors == 9 and
    #pn.panel.sectors >= 150 and pn.panel.sectors[1].id < pn.panel.sectors[2].id and pn.panel.defaultVolume == 50,
    pn and pn.panel and #pn.panel.sectors)

-- 3. the whole palace, a floor, a sector; the most precise wins (the games resolve it; the wire carries all three)
H.deliver("crystal_palace:music:set", 2, { scope = "all", action = "play", link = "https://www.youtube.com/watch?v=dQw4w9WgXcQ" })
H.run(H.now + 100)
local w = last("crystal_palace:music", -1)
check("r36 music: the palace plays a video: every game told (the id, the volume 50, the server's moment)", w and w.all and
    w.all.video == "dQw4w9WgXcQ" and w.all.volume == 50 and w.all.since == math.floor(UNIX * 1000) and w.all.on == true and
    #w.bands == 9 and w.bands[1].z0 and w.fadeMs == 1200, w and w.all)
check("r36 music: the change is logged with who made it, kept in the store, and the staff told",
    H.find("music: Rhea %(2%): the whole palace %-> video dQw4w9WgXcQ at 50%% %(by Rhea %(2%)%) %(play%)") ~= nil and KV["music:settings:v1"] ~= nil and
    (notes[2] or {})[#(notes[2] or {})]:find("^Music: the whole palace") ~= nil)
H.deliver("crystal_palace:music:set", 2, { scope = "floor:ringL", action = "play", link = "https://www.youtube.com/playlist?list=PLx0sYbCqOb8TBPRdmBHs5Iftvv9TPboYG" })
H.deliver("crystal_palace:music:set", 2, { scope = "sector:L8", action = "stop" })
H.deliver("crystal_palace:music:set", 2, { scope = "floor:ringL", action = "volume", volume = 60 })
H.run(H.now + 100)
w = last("crystal_palace:music", -1)
check("r36 music: a floor's playlist (its volume 60), a sector's silence -- all on the wire", w.floors.ringL and w.floors.ringL.list ==
    "PLx0sYbCqOb8TBPRdmBHs5Iftvv9TPboYG" and w.floors.ringL.volume == 60 and w.sectors.L8 and w.sectors.L8.on == false, w.floors.ringL)
H.deliver("crystal_palace:music:set", 2, { scope = "sector:NOPE", action = "stop" })
H.deliver("crystal_palace:music:set", 2, { scope = "floor:ringU", action = "volume", volume = 50 })
H.deliver("crystal_palace:music:set", 2, { scope = "all", action = "volume", volume = 150 })
H.deliver("crystal_palace:music:set", 2, { scope = "all", action = "play", link = "https://vimeo.com/123" })
H.run(H.now + 100)
check("r36 music: refused with a reason: no such sector, nothing set to turn up, a volume over 100, not YouTube",
    (function()
        local whys = {}
        for _, m in ipairs(H.sent) do if m.name == "crystal_palace:music:result" and m.to == 2 and not m.payload.ok then whys[#whys + 1] = m.payload.why end end
        return #whys == 4 and whys[1]:find("no such place") and whys[2]:find("inherits") and whys[3]:find("0 to 100") and whys[4]:find("not a YouTube link")
    end)())
H.deliver("crystal_palace:music:set", 2, { scope = "sector:L8", action = "clear" })
H.run(H.now + 100)
w = last("crystal_palace:music", -1)
check("r36 music: clear hands a sector back to its floor", w.sectors.L8 == nil and w.floors.ringL ~= nil)

-- r37: the places' sounds (an equalizer preset and its room): the wire carries them; staff choose one per palace, floor,
-- sector (kept in the store, logged with who); a preset that does not exist or a guest is refused; "" hands it back
w = last("crystal_palace:music", -1)
local npre = 0
for _ in pairs(w.fxPresets or {}) do npre = npre + 1 end
check("r37 music: the wire carries the sounds -- 9 presets (each its name, equalizer and room), the sectors' defaults, the "
    .. "palace's default, the sectors' names -- and the DJ booth's settings (r37.5: the TV rooms' way on again, the world screens after it, the page first)", npre == 9 and w.fxPresets.club.name == "Club (deep bass)" and
    w.fxPresets.club.eq.low == 6 and w.fxPresets.club.room.mix == 0.10 and w.fxPresets.flat.room == nil and
    w.fxSectors.T2 == "club" and w.fxSectors.OH == "opera" and w.fxDefault == "walkway" and type(w.sectorNames.T2) == "string" and
    w.dj and w.dj.enabled == true and w.dj.near == 45.0 and w.dj.far == 55.0 and w.dj.dz == 14.0 and w.dj.barsHz == 15 and
    w.dj.media == true and w.dj.world == true and w.dj.source == "page", w.dj)
H.deliver("crystal_palace:music:set", 2, { scope = "sector:L8", action = "fx", fx = "club" })
H.deliver("crystal_palace:music:set", 2, { scope = "floor:ringL", action = "fx", fx = "hall" })
H.deliver("crystal_palace:music:set", 2, { scope = "all", action = "fx", fx = "lounge" })
H.run(H.now + 100)
w = last("crystal_palace:music", -1)
local res37 = last("crystal_palace:music:result", 2)
check("r37 music: staff set a sector's, a floor's and the palace's sound: on the wire to every game, kept in the store, logged "
    .. "with who, the staff member told", w.fx.sectors.L8 == "club" and w.fx.floors.ringL == "hall" and w.fx.all == "lounge" and
    KV["music:fx:v1"] == "1|all=lounge|floor:ringL=hall|sector:L8=club" and
    H.find("music: Rhea %(2%): L8 Food Hall %-> sound Club %(deep bass%) %(fx%)") ~= nil and
    H.find("music: Rhea %(2%): the whole palace %-> sound Lounge %(soft%) %(fx%)") ~= nil and res37.ok == true and
    res37.text == "sound Lounge (soft)" and res37.panel.fx.all == "lounge", KV["music:fx:v1"])
H.deliver("crystal_palace:music:set", 2, { scope = "sector:L8", action = "fx", fx = "nope" })
H.deliver("crystal_palace:music:set", 1, { scope = "sector:L8", action = "fx", fx = "radio" })
H.deliver("crystal_palace:music:set", 2, { scope = "sector:NOPE", action = "fx", fx = "radio" })
H.run(H.now + 100)
local whys37 = {}
for _, m in ipairs(H.sent) do
    if m.name == "crystal_palace:music:result" and not m.payload.ok and m.at >= H.now - 100 then whys37[#whys37 + 1] = m.to .. ":" .. tostring(m.payload.why) end
end
check("r37 music: a sound that is no preset, a guest's sound and a place that does not exist are refused (the setting stays)",
    M.fx.sectors.L8 == "club" and table.concat(whys37, "|") == "2:no such sound: nope|1:staff only|2:no such place: sector:NOPE", whys37)
H.deliver("crystal_palace:music:panel", 2, {})
H.run(H.now + 100)
pn = last("crystal_palace:music:panel", 2)
check("r37 music: the panel lists the sounds in their order, each place's own, and what a place without one takes",
    pn.panel.fxPresets[1].id == "flat" and pn.panel.fxPresets[2].name == "Club (deep bass)" and #pn.panel.fxPresets == 9 and
    pn.panel.fx.sectors.L8 == "club" and pn.panel.fxDefault["sector:T2"] == "Club (deep bass)" and
    pn.panel.fxDefault["sector:L8"] == "Walkway (light echo)" and pn.panel.fxDefault.all == "Walkway (light echo)", pn.panel.fxDefault)
H.deliver("crystal_palace:music:set", 2, { scope = "all", action = "fx", fx = "" })
H.run(H.now + 100)
check("r37 music: an empty sound hands the place back (the palace: its default again), the store follows",
    last("crystal_palace:music", -1).fx.all == nil and KV["music:fx:v1"] == "1|floor:ringL=hall|sector:L8=club" and
    H.find("music: Rhea %(2%): the whole palace %-> sound: as the wider setting %(fx%)") ~= nil, KV["music:fx:v1"])

-- r37: the titles: a staff member's game tells the title of what is set (YouTube's, read by its page); a guest's is not
-- taken; a video set nowhere is not taken; kept cleaned and sent with the settings, with who set each (the booth's screens)
H.deliver("crystal_palace:music:title", 1, { video = "dQw4w9WgXcQ", title = "A guest's title", author = "x" })
H.deliver("crystal_palace:music:title", 1, { video = "dQw4w9WgXcQ", title = "A guest's title", author = "x" })
H.run(H.now + 50)
check("r37 music: a guest's game telling a title: not taken (logged once)", M.titles.dQw4w9WgXcQ == nil and
    H.count("music: player 1's game told a title: not staff %-%- not taken") == 1)
H.deliver("crystal_palace:music:title", 2, { video = "zzzzzzzzzzz", title = "Set nowhere" })
H.deliver("crystal_palace:music:title", 2, { video = "dQw4w9WgXcQ", title = "  Never Gonna\nGive You Up\t" .. ("!"):rep(200), author = "Rick Astley\0" })
H.run(H.now + 50)
w = last("crystal_palace:music", -1)
check("r37 music: a staff member's game tells the palace's video's title: kept cleaned (no control characters, spaces "
    .. "folded, 120 characters at most), logged, and on the wire with its channel and who set it; a video set nowhere is not taken",
    M.titles.zzzzzzzzzzz == nil and w.all.title and w.all.title:sub(1, 24) == "Never Gonna Give You Up " and #w.all.title == 120 and
    w.all.author == "Rick Astley" and w.all.by == "Rhea" and H.find("music: the title of dQw4w9WgXcQ %(from 2's game%): Never Gonna Give You Up") ~= nil,
    w.all)
H.deliver("crystal_palace:music:title", 2, { video = "dQw4w9WgXcQ", title = "Another title" })
H.deliver("crystal_palace:music:title", 2, { list = "PLx0sYbCqOb8TBPRdmBHs5Iftvv9TPboYG", title = "Ring L's mix", author = "Rhea" })
H.run(H.now + 50)
w = last("crystal_palace:music", -1)
check("r37 music: a title once known stays (the next is not taken); a playlist's title is kept for the floor that plays it",
    w.all.title:sub(1, 11) == "Never Gonna" and w.floors.ringL.title == "Ring L's mix", w.floors.ringL)

-- 4. a restart keeps every setting (the store)
local kept = KV["music:settings:v1"]
M.all, M.floors, M.sectors = nil, {}, {}
M.fx = { all = nil, floors = {}, sectors = {} }
TriggerEvent("onResourceStart", "crystal_palace")
H.run(H.now + 100)
check("r37 music: after a restart the places' sounds come back from their store (2) and go out with the settings",
    M.fx.sectors.L8 == "club" and M.fx.floors.ringL == "hall" and M.fx.all == nil and last("crystal_palace:music", -1).fx.sectors.L8 == "club" and
    H.find("music: the places' sounds: 9 preset%(s%) %(flat, club, hall, walkway, lounge, casino, opera, spa, radio%), default walkway, 2 place%(s%) with a sound of their own") ~= nil,
    M.fx)
check("r36 music: after a restart the settings come back from the store (2) and go to every game", M.all and M.all.video == "dQw4w9WgXcQ" and
    M.floors.ringL and M.floors.ringL.volume == 60 and H.find("music: 0%.34%.0 on: 9 floor%(s%), sectors by the layout; 2 setting%(s%) kept from before") ~= nil
    and last("crystal_palace:music", -1).all.video == "dQw4w9WgXcQ", kept)

-- 5. a game asks (it started late); the console; a game that cannot play a video says so once
H.deliver("crystal_palace:music?", 1, {})
H.run(H.now + 50)
check("r36 music: a game that asks gets the settings", last("crystal_palace:music", 1) and last("crystal_palace:music", 1).all.video == "dQw4w9WgXcQ")
H.command("cp_music", 0, { "sector:CN", "https://youtu.be/aaaaaaaaaaa" })
H.command("cp_music", 0, { "status" })
H.run(H.now + 100)
check("r36 music: the console sets it (cp_music sector:CN <link>) and lists it (cp_music status)", M.sectors.CN and M.sectors.CN.video == "aaaaaaaaaaa" and
    H.find("music: sector CN: video aaaaaaaaaaa at 50%% %(by the console%)") ~= nil)
H.command("cp_music", 0, { "sector:CN", "fx", "opera" })
H.run(H.now + 100)
local cnfx = M.fx.sectors.CN
H.command("cp_music", 0, { "sector:CN", "fx", "none" })
H.run(H.now + 100)
check("r37 music: the console sets a sector's sound (cp_music sector:CN fx opera) and hands it back (fx none)", cnfx == "opera" and
    M.fx.sectors.CN == nil and H.find("music: the console: CN .- %-> sound Opera house %(fx%)") ~= nil and
    H.find("cp_music: sound: as the wider setting") ~= nil, cnfx)
H.deliver("crystal_palace:music:error", 1, { video = "aaaaaaaaaaa", code = 150, why = "its owner does not allow it" })
H.deliver("crystal_palace:music:error", 1, { video = "aaaaaaaaaaa", code = 150, why = "its owner does not allow it" })
H.run(H.now + 50)
check("r36 music: a video a game cannot play is logged once", H.count("cannot play aaaaaaaaaaa: YouTube error 150") == 1)
check("r36.2 music: set from the console, nobody to tell", H.find("told .* that YouTube will not play") == nil)
-- r36.2: Rhea (staff, online) sets the palace's video; a game cannot play it: she is told once, in game
local n2 = #(notes[2] or {})
H.deliver("crystal_palace:music:set", 2, { scope = "all", action = "play", link = "https://youtu.be/bbbbbbbbbbb" })
H.run(H.now + 50)
H.deliver("crystal_palace:music:error", 1, { video = "bbbbbbbbbbb", code = 150, why = "its owner does not allow it to be played on other sites" })
H.deliver("crystal_palace:music:error", 3, { video = "bbbbbbbbbbb", code = 150, why = "its owner does not allow it to be played on other sites" })
H.run(H.now + 50)
local told = 0
for i = n2 + 1, #(notes[2] or {}) do if notes[2][i]:find("YouTube will not play the video bbbbbbbbbbb", 1, true) then told = told + 1 end end
check("r36.2 music: the staff member who set a video YouTube refuses is told once, in game (where, why, choose another)",
    told == 1 and H.find("music: told Rhea %(2%) that players' games will not play what they set for the whole palace") ~= nil, notes[2])
H.command("cp_music", 1, {})
H.run(H.now + 50)
check("r36 music: /cp_music from a guest: staff only", (notes[1] or {})[#(notes[1] or {})] == "Music: staff only.")
-- 6. r37.1: the deck -- the queue, skip, back, the songs' ends (the server's clock runs from here on)
CLOCK = H.now
local function nowW() return math.floor((UNIX + (H.now - CLOCK) / 1000) * 1000) end
local function resultsTo(to) local o = {} for _, m in ipairs(H.sent) do if m.name == "crystal_palace:music:result" and m.to == to then o[#o + 1] = m.payload end end return o end
local function lastRes(to) local r = resultsTo(to) return r[#r] end
H.deliver("crystal_palace:music:set", 2, { scope = "all", action = "play", link = "https://youtu.be/dQw4w9WgXcQ" })
H.run(H.now + 100)
local s0 = M.all.since
w = last("crystal_palace:music", -1)
check("r37.1 music: a lone video with nothing queued loops (the wire says so), the queue empty", w.all.loop == true and
    #w.all.queue == 0 and w.all.qn == 0 and w.all.index == nil, w.all)
-- a game says how long it is: kept (logged once), still looping
H.deliver("crystal_palace:music:track", 1, { scope = "all", video = "dQw4w9WgXcQ", dur = 213.2, since = s0 })
H.deliver("crystal_palace:music:track", 3, { scope = "all", video = "dQw4w9WgXcQ", dur = 213.2, since = s0 })
H.run(H.now + 100)
check("r37.1 music: a game says the song's length: kept, logged once (it loops: nothing queued)", M.all.dur == 213.2 and
    H.count("music: the whole palace: video dQw4w9WgXcQ is 3:33 long %(player 1's game%) %-%- it loops %(nothing queued%)") == 1)
-- staff queue a video 500 s in (the loop's third time round): it plays at this time round's end; the start moved to it
H.run(H.now + 500000)
H.deliver("crystal_palace:music:set", 2, { scope = "all", action = "queue", link = "https://youtu.be/bbbbbbbbbbb" })
H.run(H.now + 100)
local round = s0 + 2 * 213200
w = last("crystal_palace:music", -1)
check("r37.1 music: a link queued after a looping video: on the wire (queue 1, the video no longer loops), its start moved "
    .. "to this time round's (in step), the staff member told, logged", M.all.video == "dQw4w9WgXcQ" and M.all.since == round and
    w.all.loop == false and w.all.qn == 1 and w.all.queue[1].video == "bbbbbbbbbbb" and w.all.queue[1].by == "Rhea" and
    lastRes(2).ok and lastRes(2).text == "queued video bbbbbbbbbbb (1 in the queue)" and
    H.find("music: Rhea %(2%): the whole palace %-> queued video bbbbbbbbbbb %(1 in the queue%) %(queue%)") ~= nil, { M.all.since, round })
-- the song's end (its length and 1.5 s): the next starts where it ended, in step; every game told; logged
local tEnd = round + 213200
H.run(H.now + (tEnd - nowW()) + 1000)
check("r37.1 music: a second before the end and the grace: still the video", M.all.video == "dQw4w9WgXcQ")
H.run(H.now + 1600)
w = last("crystal_palace:music", -1)
check("r37.1 music: at its end the queue's video plays, from the moment the last one ended (in step); who queued it is "
    .. "who set it; the queue empty; logged", M.all.video == "bbbbbbbbbbb" and M.all.since == tEnd and M.all.dur == nil and
    M.all.by == "Rhea (2)" and #M.all.queue == 0 and w.all.video == "bbbbbbbbbbb" and w.all.since == tEnd and w.all.loop == true and
    H.find("music: the song ended: the whole palace: video dQw4w9WgXcQ %-> video bbbbbbbbbbb") ~= nil, M.all)
-- skip with nothing queued after a lone video: refused, said why
H.deliver("crystal_palace:music:set", 2, { scope = "all", action = "next" })
H.run(H.now + 100)
check("r37.1 music: skip with nothing queued after a lone video: refused, the staff member told why",
    lastRes(2).ok == false and lastRes(2).why == "nothing queued after this video (add a link to the queue first)" and M.all.video == "bbbbbbbbbbb")
-- a playlist: skip to its next track (at once), a game says it has 3 tracks; skip past the last: its first again
H.deliver("crystal_palace:music:set", 2, { scope = "floor:ringL", action = "play", link = "https://www.youtube.com/playlist?list=PLx0sYbCqOb8TBPRdmBHs5Iftvv9TPboYG" })
H.run(H.now + 100)
local fl = M.floors.ringL
check("r37.1 music: a playlist plays from its first track (index 0) and does not loop on the wire (the server moves it on)",
    fl.list == "PLx0sYbCqOb8TBPRdmBHs5Iftvv9TPboYG" and fl.index == 0 and fl.video == nil and
    last("crystal_palace:music", -1).floors.ringL.loop == false and last("crystal_palace:music", -1).floors.ringL.index == 0)
H.deliver("crystal_palace:music:set", 2, { scope = "floor:ringL", action = "next" })
H.run(H.now + 100)
check("r37.1 music: skip on a playlist: its next track at once (index 1, started now), logged with who",
    fl.index == 1 and fl.since == nowW() - 100 + 0 or (fl.index == 1 and math.abs(fl.since - nowW()) <= 200) and
    H.find("music: Rhea %(2%): Ring L %(casino ring%) %-> skipped: playlist PLx0sYbCqOb8TBPRdmBHs5Iftvv9TPboYG track 1 %-> playlist PLx0sYbCqOb8TBPRdmBHs5Iftvv9TPboYG track 2 %(next%)") ~= nil,
    fl)
H.deliver("crystal_palace:music:track", 1, { scope = "floor:ringL", list = "PLx0sYbCqOb8TBPRdmBHs5Iftvv9TPboYG", index = 1, dur = 180, count = 3, since = fl.since })
H.run(H.now + 100)
check("r37.1 music: a game says the playlist has 3 tracks and this one's length: kept, logged", fl.count == 3 and fl.dur == 180 and
    H.find("music: Ring L %(casino ring%): playlist PLx0sYbCqOb8TBPRdmBHs5Iftvv9TPboYG has 3 track%(s%) %(player 1's game%)") ~= nil)
-- a report about another track, another start, or too early an end: nothing moves
local st0 = M.floors.ringL.since
H.deliver("crystal_palace:music:track", 1, { scope = "floor:ringL", list = "PLx0sYbCqOb8TBPRdmBHs5Iftvv9TPboYG", index = 0, dur = 99, ended = true, since = st0 })
H.deliver("crystal_palace:music:track", 1, { scope = "floor:ringL", list = "PLx0sYbCqOb8TBPRdmBHs5Iftvv9TPboYG", index = 1, dur = 99, ended = true, since = st0 - 5000 })
H.deliver("crystal_palace:music:track", 1, { scope = "floor:ringL", list = "PLx0sYbCqOb8TBPRdmBHs5Iftvv9TPboYG", index = 1, ended = true, since = st0 })
H.run(H.now + 100)
check("r37.1 music: reports about another track or another start are not taken; an end before the song's length is not "
    .. "an end", fl.index == 1 and fl.dur == 180 and fl.since == st0 and fl.count == 3)
H.deliver("crystal_palace:music:set", 2, { scope = "floor:ringL", action = "next" })
H.deliver("crystal_palace:music:set", 2, { scope = "floor:ringL", action = "next" })
H.run(H.now + 100)
check("r37.1 music: skip twice from track 2 of 3: track 3, then the first again (nothing queued)", fl.index == 0 and
    H.find("track 3 of 3 %-> playlist PLx0sYbCqOb8TBPRdmBHs5Iftvv9TPboYG track 1 of 3") ~= nil, fl)
-- back: the track before; on the first track: this one from its start
H.deliver("crystal_palace:music:set", 2, { scope = "floor:ringL", action = "next" })
H.run(H.now + 100)
H.deliver("crystal_palace:music:set", 2, { scope = "floor:ringL", action = "prev" })
H.run(H.now + 1100)
local backTo = fl.index
H.deliver("crystal_palace:music:set", 2, { scope = "floor:ringL", action = "prev" })
H.run(H.now + 100)
check("r37.1 music: back -- the track before (2 -> 1); on the first track the same from its start (a new start)",
    backTo == 0 and fl.index == 0 and math.abs(fl.since - nowW()) <= 200 and lastRes(2).text:find("^back: ") ~= nil, fl)
-- the queue after a playlist: at the playlist's last track's end, the queue's link (not the first track)
H.deliver("crystal_palace:music:set", 2, { scope = "floor:ringL", action = "queue", link = "https://youtu.be/ccccccccccc" })
H.deliver("crystal_palace:music:set", 2, { scope = "floor:ringL", action = "queue", link = "https://www.youtube.com/playlist?list=PLzzzzzzzzzzzzzz" })
H.deliver("crystal_palace:music:set", 2, { scope = "floor:ringL", action = "next" })
H.deliver("crystal_palace:music:set", 2, { scope = "floor:ringL", action = "next" })
H.run(H.now + 100)
check("r37.1 music: two links queued after the playlist (a video, a playlist); skipped to its last track", fl.index == 2 and #fl.queue == 2 and
    last("crystal_palace:music", -1).floors.ringL.qn == 2)
local s3 = fl.since
H.deliver("crystal_palace:music:track", 3, { scope = "floor:ringL", list = "PLx0sYbCqOb8TBPRdmBHs5Iftvv9TPboYG", index = 2, dur = 60, since = s3 })
H.run(H.now + 61000)
H.deliver("crystal_palace:music:track", 3, { scope = "floor:ringL", list = "PLx0sYbCqOb8TBPRdmBHs5Iftvv9TPboYG", index = 2, dur = 60, ended = true, since = s3 })
H.run(H.now + 100)
check("r37.1 music: the playlist's last track ended (a game said so, before the server's own grace): the queue's video "
    .. "plays, started where the track ended; logged", fl.video == "ccccccccccc" and fl.list == nil and fl.index == nil and
    fl.since == s3 + 60000 and #fl.queue == 1 and H.find("music: Ring L %(casino ring%): the song ended %(player 3's game%): playlist PLx0sYbCqOb8TBPRdmBHs5Iftvv9TPboYG track 3 of 3 %-> video ccccccccccc") ~= nil,
    fl)
-- a song whose length no game has told: a report of its end counts only once it has played 10 s (none from its first
-- seconds), then the queue's next link
H.deliver("crystal_palace:music:set", 2, { scope = "sector:L8", action = "play", link = "https://youtu.be/ddddddddddd" })
H.deliver("crystal_palace:music:set", 2, { scope = "sector:L8", action = "queue", link = "https://youtu.be/eeeeeeeeeee" })
H.run(H.now + 100)
local l8 = M.sectors.L8
local l8s = l8 and l8.since
H.run(H.now + 3000)
H.deliver("crystal_palace:music:track", 4, { scope = "sector:L8", video = "ddddddddddd", ended = true, since = l8s })
H.run(H.now + 100)
local early = M.sectors.L8 and M.sectors.L8.video
H.run(H.now + 8000)
H.deliver("crystal_palace:music:track", 4, { scope = "sector:L8", video = "ddddddddddd", ended = true, since = l8s })
H.run(H.now + 100)
check("r37.1 music: its length not told, an end reported 3 s in is not taken; 11 s in it is (the queue's next link plays)",
    l8 and early == "ddddddddddd" and M.sectors.L8.video == "eeeeeeeeeee" and #M.sectors.L8.queue == 0, M.sectors.L8)
H.deliver("crystal_palace:music:set", 2, { scope = "sector:L8", action = "clear" })
H.run(H.now + 100)
-- the queue: take a link out, empty it; refusals
H.deliver("crystal_palace:music:set", 2, { scope = "floor:ringL", action = "unqueue", n = 5 })
H.run(H.now + 100)
local badN = lastRes(2)
H.deliver("crystal_palace:music:set", 2, { scope = "floor:ringL", action = "unqueue", n = 1 })
H.run(H.now + 100)
local okN = lastRes(2)
H.deliver("crystal_palace:music:set", 2, { scope = "floor:ringL", action = "clearqueue" })
H.run(H.now + 100)
check("r37.1 music: take out a link that is not there: refused; take out the first: done; empty an empty queue: refused",
    badN.ok == false and badN.why == "no link 5 in the queue (1 queued)" and okN.ok == true and
    okN.text == "took playlist PLzzzzzzzzzzzzzz out of the queue (0 left)" and lastRes(2).ok == false and lastRes(2).why == "the queue is empty")
H.deliver("crystal_palace:music:set", 1, { scope = "floor:ringL", action = "next" })
H.deliver("crystal_palace:music:set", 1, { scope = "floor:ringL", action = "queue", link = "https://youtu.be/ddddddddddd" })
H.run(H.now + 100)
check("r37.1 music: a guest can neither skip nor queue", lastRes(1).ok == false and lastRes(1).why == "staff only" and #fl.queue == 0 and
    fl.video == "ccccccccccc")
-- a place with nothing of its own: a queued link plays at once
H.deliver("crystal_palace:music:set", 2, { scope = "sector:CN", action = "clear" })
H.deliver("crystal_palace:music:set", 2, { scope = "sector:CN", action = "queue", link = "https://youtu.be/eeeeeeeeeee" })
H.run(H.now + 100)
check("r37.1 music: a link queued where nothing of its own plays starts at once (the default volume)", M.sectors.CN and
    M.sectors.CN.video == "eeeeeeeeeee" and M.sectors.CN.volume == 50 and lastRes(2).text == "nothing played here: video eeeeeeeeeee plays now")
-- the queue is kept across a restart (store "2|", r37.2: "3|"); an r37 store ("1|") still reads; a song that plays once starts again
H.deliver("crystal_palace:music:set", 2, { scope = "floor:ringL", action = "queue", link = "https://youtu.be/fffffffffff" })
H.run(H.now + 100)
local kept2 = KV["music:settings:v1"]
M.all, M.floors, M.sectors = nil, {}, {}
TriggerEvent("onResourceStart", "crystal_palace")
H.run(H.now + 100)
check("r37.1 music: the store keeps each place's track and queue (with who queued); after a restart they come back, a song "
    .. "that plays once from its start", kept2:sub(1, 2) == "3|" and kept2:find("v:fffffffffff:Rhea (2)", 1, true) ~= nil and
    M.floors.ringL and M.floors.ringL.video == "ccccccccccc" and #M.floors.ringL.queue == 1 and M.floors.ringL.queue[1].video == "fffffffffff" and
    M.floors.ringL.queue[1].by == "Rhea (2)" and math.abs(M.floors.ringL.since - nowW()) <= 200 and M.all.video == "bbbbbbbbbbb" and M.all.since == tEnd,
    kept2)
M.all, M.floors, M.sectors = nil, {}, {}
KV["music:settings:v1"] = "1|all;1;dQw4w9WgXcQ;;40;1796000000250;Rhea (2)|floor:ringL;1;;PLx0sYbCqOb8TBPRdmBHs5Iftvv9TPboYG;60;1796000000250;Rhea (2)"
TriggerEvent("onResourceStart", "crystal_palace")
H.run(H.now + 100)
check("r37.1 music: an r37 store (\"1|\") still reads (the playlist at its first track, no queue)", M.all and M.all.video == "dQw4w9WgXcQ" and
    M.all.volume == 40 and M.floors.ringL.index == 0 and #M.floors.ringL.queue == 0)
-- the console: queue, skip (next), back, unqueue, clearqueue, and the status says the deck's numbers
H.command("cp_music", 0, { "all", "queue", "https://youtu.be/ggggggggggg" })
H.command("cp_music", 0, { "all", "skip" })
H.run(H.now + 100)
check("r37.1 music: the console queues (cp_music all queue <link>) and skips (cp_music all skip)", M.all.video == "ggggggggggg" and
    H.find("cp_music: skipped: video dQw4w9WgXcQ %-> video ggggggggggg") ~= nil)
H.command("cp_music", 0, { "status" })
H.run(H.now + 100)
check("r37.1 music: cp_music status says the songs' changes and the games' reports", H.find("music: %d+ change%(s%), %d+ refused, %d+ update%(s%) sent, %d+ game%(s%) asked; %d+ song change%(s%), %d+ track report%(s%) %(%d+ about something else%)") ~= nil)
-- the panel: each place's deck (its track, the queue with who queued)
H.deliver("crystal_palace:music:panel", 2, {})
H.run(H.now + 100)
pn = last("crystal_palace:music:panel", 2)
check("r37.1 music: the panel carries each place's deck (the playlist's track, the queue, the queue's limit)", pn.panel.maxQueue == 50 and
    pn.panel.floorSet.ringL.index == 0 and type(pn.panel.floorSet.ringL.queue) == "table" and pn.panel.all.loop == true, pn.panel.floorSet.ringL)

-- 7. r37.2 (the owner, 2026-12-02: "also add mp3 and mp4 to the palace audio"): a link to a sound or film file
local SONG = "https://cdn.example.com/music/Night%20Drive.mp3"
local FILM = "https://media.example.net/clips/show.mp4?sig=a%3Ab,c;d&x=1"
local fileCases = {
    { SONG, "audio" }, { "https://files.example.org/a/b/TRACK-01.MP3?token=abc", "audio" }, { "https://x.example.com/v/clip.mp4", "video" },
    { "https://x.example.com/v/clip.webm", "video" }, { "https://x.example.com/a/song.ogg", "audio" }, { "https://x.example.com/a/s.m4a", "audio" },
    { "https://x.example.com/a/s.flac", "audio" }, { "https://x.example.com/v/s.mov", "video" }, { FILM, "video" },
}
local filesOk, fbad = true, {}
for _, c in ipairs(fileCases) do
    local src = M.parse(c[1])
    if not src or src.url ~= c[1] or src.media ~= c[2] or src.video or src.list then filesOk = false fbad[#fbad + 1] = c[1] end
end
check("r37.2 music: a link to a sound file (mp3, m4a, ogg, flac...) or a film (mp4, webm, mov) is read as a file -- the link "
    .. "itself, sound or film, by its path's ending (any case, a query after it)", filesOk, fbad)
local whys = {}
for _, l in ipairs({ "http://cdn.example.com/song.mp3", "https://cdn.example.com/my song.mp3", "https://cdn.example.com/s.mp3\"><x",
                     "https://cdn.example.com/page.html", "https://cdn.example.com/" .. ("a"):rep(600) .. ".mp3",
                     "https://cdn.example.com/s.mp3'onerror='x" }) do
    local src, why = M.parse(l)
    whys[#whys + 1] = src and "TAKEN" or why
end
check("r37.2 music: a file's link refused when it is not https, has spaces or quotes, names no sound or film, or is too long",
    whys[1] == "a file's link must be https (the games' page loads https only)" and whys[2] == "the file's link has spaces or quotes in it" and
    whys[3] ~= "TAKEN" and whys[4] == "not a YouTube link or a link to an mp3 or mp4 file (cdn.example.com)" and
    whys[5] == "the file's link is too long (at most 600 characters)" and whys[6] ~= "TAKEN", whys)
-- staff play a sound file in the arrivals hall, then queue a film after it
H.deliver("crystal_palace:music:set", 2, { scope = "sector:L1", action = "play", link = SONG })
H.run(H.now + 100)
local L1v = M.sectors.L1
w = last("crystal_palace:music", -1)
check("r37.2 music: staff play a sound file -- the place plays the link (no video, no playlist), said as the file's name, logged",
    L1v and L1v.url == SONG and L1v.media == "audio" and not L1v.video and not L1v.list and lastRes(2).ok == true and
    lastRes(2).text:find("^file Night Drive%.mp3 at %d+%% %(by Rhea %(2%)%)$") ~= nil and
    H.find("music: Rhea %(2%): L1 .- %-> file Night Drive%.mp3 at %d+%% %(by Rhea %(2%)%) %(play%)") ~= nil, lastRes(2))
check("r37.2 music: the games are sent the file -- its link, sound or film, its name and site as its title, it loops (nothing "
    .. "queued)", w.sectors.L1 and w.sectors.L1.url == SONG and w.sectors.L1.media == "audio" and w.sectors.L1.title == "Night Drive.mp3" and
    w.sectors.L1.author == "cdn.example.com" and w.sectors.L1.loop == true and w.sectors.L1.video == nil, w.sectors.L1)
H.deliver("crystal_palace:music:set", 2, { scope = "sector:L1", action = "queue", link = FILM })
H.run(H.now + 100)
w = last("crystal_palace:music", -1)
check("r37.2 music: a film queued after it (its name in the reply; the games see the queue's file, sound or film; no loop now)",
    lastRes(2).text == "queued file show.mp4 (1 in the queue)" and #M.sectors.L1.queue == 1 and M.sectors.L1.queue[1].url == FILM and
    w.sectors.L1.queue[1].url == FILM and w.sectors.L1.queue[1].media == "video" and w.sectors.L1.queue[1].title == "show.mp4" and
    w.sectors.L1.loop == false, w.sectors.L1)
-- the store ("3|"): both links escaped -- none of its separators in them -- and back exactly after a restart
local kept3 = KV["music:settings:v1"]
local rec = kept3:match("|(sector:L1;[^|]*)")
M.all, M.floors, M.sectors = nil, {}, {}
TriggerEvent("onResourceStart", "crystal_palace")
H.run(H.now + 100)
check("r37.2 music: the store keeps a file and a queued file (\"3|\", the links escaped: no | ; , : in them); after a restart "
    .. "both come back exactly", kept3:sub(1, 2) == "3|" and rec and not rec:find(SONG, 1, true) and rec:find("u:https", 1, true) ~= nil and
    M.sectors.L1 and M.sectors.L1.url == SONG and M.sectors.L1.media == "audio" and #M.sectors.L1.queue == 1 and
    M.sectors.L1.queue[1].url == FILM and M.sectors.L1.queue[1].media == "video" and M.sectors.L1.queue[1].by == "Rhea (2)", rec)
-- an r37.1 store ("2|") still reads
local keep3 = KV["music:settings:v1"]
M.all, M.floors, M.sectors = nil, {}, {}
KV["music:settings:v1"] = "2|floor:ringL;1;ccccccccccc;;60;1796000704350;Rhea (2);0;v:fffffffffff:Rhea (2);"
TriggerEvent("onResourceStart", "crystal_palace")
H.run(H.now + 100)
check("r37.2 music: an r37.1 store (\"2|\") still reads", M.floors.ringL and M.floors.ringL.video == "ccccccccccc" and
    #M.floors.ringL.queue == 1 and M.floors.ringL.url == nil)
M.all, M.floors, M.sectors = nil, {}, {}
KV["music:settings:v1"] = keep3
TriggerEvent("onResourceStart", "crystal_palace")
H.run(H.now + 100)
-- a game says how long the file is, then that it ended: the film plays next
L1v = M.sectors.L1
H.deliver("crystal_palace:music:track", 1, { scope = "sector:L1", url = SONG, since = L1v.since, dur = 12.4 })
H.deliver("crystal_palace:music:track", 1, { scope = "sector:L1", url = "https://cdn.example.com/other.mp3", since = L1v.since, dur = 99 })
H.run(H.now + 100)
check("r37.2 music: a game's report on the file playing there counts (its length, logged); one about another file does not",
    L1v.dur == 12.4 and H.find("music: L1 .-: file Night Drive%.mp3 is 0:12 long %(player 1's game%)") ~= nil, L1v.dur)
H.run(H.now + 12000)
H.deliver("crystal_palace:music:track", 3, { scope = "sector:L1", url = SONG, since = L1v.since, dur = 12.4, ended = true })
H.run(H.now + 100)
w = last("crystal_palace:music", -1)
check("r37.2 music: the file ended (a game said, after its length): the queued film plays next -- sent as a film",
    M.sectors.L1.url == FILM and M.sectors.L1.media == "video" and #M.sectors.L1.queue == 0 and w.sectors.L1.url == FILM and
    w.sectors.L1.media == "video" and H.find("the song ended %(player 3's game%): file Night Drive%.mp3 %-> file show%.mp4") ~= nil,
    M.sectors.L1)
-- a game cannot play the film: said once; Rhea (who set the place's music) told in game, the file named
local n2f = #(notes[2] or {})
H.deliver("crystal_palace:music:error", 1, { url = FILM, code = 4, why = "this game's page cannot decode it" })
H.deliver("crystal_palace:music:error", 3, { url = FILM, code = 4, why = "this game's page cannot decode it" })
H.run(H.now + 100)
local toldF = 0
for i = n2f + 1, #(notes[2] or {}) do if notes[2][i]:find("the page will not play the file show.mp4 in players' games", 1, true) then toldF = toldF + 1 end end
check("r37.2 music: a game that cannot play a file says so once (logged: the page's error); whoever set the place's music is "
    .. "told once, the file named", H.count("cannot play the file show%.mp4: the page's error 4") == 1 and toldF == 1, notes[2])
-- the panel: the file's name for what plays and for what is queued; the console takes a file too
H.deliver("crystal_palace:music:set", 2, { scope = "sector:L1", action = "queue", link = SONG })
H.deliver("crystal_palace:music:panel", 2, {})
H.run(H.now + 100)
pn = last("crystal_palace:music:panel", 2)
check("r37.2 music: the panel names a file by its name (what plays and what is queued)", pn.panel.sectorSet.L1 and
    pn.panel.sectorSet.L1.url == FILM and pn.panel.sectorSet.L1.title == "show.mp4" and pn.panel.sectorSet.L1.queue[1].url == SONG and
    pn.panel.sectorSet.L1.queue[1].title == "Night Drive.mp3", pn.panel.sectorSet.L1)
H.command("cp_music", 0, { "sector:CN", "https://x.example.com/a/song.ogg" })
H.run(H.now + 100)
check("r37.2 music: the console plays a file (cp_music sector:CN <link to an ogg>)", M.sectors.CN and M.sectors.CN.url == "https://x.example.com/a/song.ogg" and
    H.find("music: the console: CN .- %-> file song%.ogg at %d+%%") ~= nil)
check("r36 music: no Lua errors", (H.errors or 0) == 0, H.errors)
return results
end

return T
