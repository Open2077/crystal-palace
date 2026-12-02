-- crystal_palace server: the palace's music (r36, 0.31.1: server/music.lua). Run by run_tests.py after harness.lua,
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
check("r36 music: the start line (floors, the store, who may set it)", H.find("music: 0%.31%.1 on: 9 floor%(s%), sectors by the layout; 0 setting%(s%) kept from before; staff: crystal_palace%.staff") ~= nil)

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

-- 4. a restart keeps every setting (the store)
local kept = KV["music:settings:v1"]
M.all, M.floors, M.sectors = nil, {}, {}
TriggerEvent("onResourceStart", "crystal_palace")
H.run(H.now + 100)
check("r36 music: after a restart the settings come back from the store (2) and go to every game", M.all and M.all.video == "dQw4w9WgXcQ" and
    M.floors.ringL and M.floors.ringL.volume == 60 and H.find("music: 0%.31%.1 on: 9 floor%(s%), sectors by the layout; 2 setting%(s%) kept from before") ~= nil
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
