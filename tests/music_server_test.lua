-- crystal_palace server: the palace's music (r36, 0.32.0: server/music.lua; r37: the places' sounds, the titles). Run by run_tests.py after harness.lua,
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
    time = { unix = function() return UNIX end },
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
check("r36 music: the start line (floors, the store, who may set it)", H.find("music: 0%.32%.0 on: 9 floor%(s%), sectors by the layout; 0 setting%(s%) kept from before; staff: crystal_palace%.staff") ~= nil)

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
    .. "palace's default, the sectors' names -- and the DJ booth's settings", npre == 9 and w.fxPresets.club.name == "Club (deep bass)" and
    w.fxPresets.club.eq.low == 6 and w.fxPresets.club.room.mix == 0.10 and w.fxPresets.flat.room == nil and
    w.fxSectors.T2 == "club" and w.fxSectors.OH == "opera" and w.fxDefault == "walkway" and type(w.sectorNames.T2) == "string" and
    w.dj and w.dj.enabled == true and w.dj.near == 32.0 and w.dj.far == 38.0 and w.dj.dz == 8.0 and w.dj.barsHz == 15, w.dj)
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
    M.floors.ringL and M.floors.ringL.volume == 60 and H.find("music: 0%.32%.0 on: 9 floor%(s%), sectors by the layout; 2 setting%(s%) kept from before") ~= nil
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
    told == 1 and H.find("music: told Rhea %(2%) that YouTube will not play what they set for the whole palace") ~= nil, notes[2])
H.command("cp_music", 1, {})
H.run(H.now + 50)
check("r36 music: /cp_music from a guest: staff only", (notes[1] or {})[#(notes[1] or {})] == "Music: staff only.")
check("r36 music: no Lua errors", (H.errors or 0) == 0, H.errors)
return results
end

return T
