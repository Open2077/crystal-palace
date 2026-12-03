-- Crystal Palace (server): the palace's music (r36, 0.31.0).
--
-- The owner (2026-12-01): "add mall style hallway audio all throughout the palace with speakers placed in the corners and
-- close to roof wire it up to the admin dome so staff can play audio through a youtube web link make sure staff can
-- properly manage it and adjust audio and change it for each sector and floor".
-- What plays is a YouTube video or playlist, set for the whole palace, a floor (config.music.floors: world z bands) or a
-- sector, each with its volume; the most precise setting wins where a player stands (a sector's over its floor's over the
-- palace's), and "stop" there is silence that wins the same way ("clear" hands the place back to the wider setting).
-- Every game on the station plays it itself (client/music.lua: its own hidden YouTube player), a video looping from the
-- moment it was set on this server's clock, so players standing together hear the same bar. Staff set it at the dome's
-- audio console or anywhere with /cp_music (the panel), or from the console: cp_music <all|floor:<id>|sector:<id>>
-- <link|stop|clear|volume <0-100>>. The settings are kept in the resource's store (Open77.kvp) across restarts. Every
-- change is logged with who made it and sent to every game; /cp_music status lists them.
-- r36.2 (0.31.1): the games' page can reach YouTube now (client/music.lua: the "media" policy); when YouTube refuses a
-- video or playlist in a game (its owner does not allow it on other sites, it is gone...), the staff member who set it
-- is told once, in game, to choose another link.
-- r37 (0.32.0): the owner (2026-12-02): "audio equalizer to give each place an audio effect when playing in that location".
-- Each place has a sound -- an equalizer preset and its room (config.music.effects): staff choose one for the palace, a
-- floor or a sector at the booth's panel ("fx"), kept in the store like the settings; a place without one takes its
-- sector's default. The games apply it where their player stands when their WebUI can (Open77's page sound effects).
-- The titles the games' players read off YouTube come back from staff members' games (one per video, checked against
-- what is set) and go out with the settings, with who set each: the DJ booth's screens show them (client/djbooth.lua).
-- r37.1 (0.33.0): the owner (2026-12-02): "give audio player ability to skip songs in playlist and que up songs". Each
-- place's setting is now a deck: what plays (a video, or a playlist at a track), when it started on this server's clock,
-- and a queue of links that play after it. Staff skip to the next song (the playlist's next track, or the queue's next
-- link), go back (the playlist's track before, or this song from its start), queue a link, take one out of the queue or
-- empty it -- at the booth's panel or with /cp_music. The server says when a song ends: each game tells it how long the
-- song it plays is (and how many tracks a playlist has, and when one ended), and at the song's end every game is sent the
-- next one with the moment it starts, so players standing together still hear the same bar. A lone video with nothing
-- queued loops as before; a playlist with nothing queued starts again from its first track. The queue is kept in the
-- store with the settings. Every skip, queue and song change is logged with who or why.
-- r37.2 (0.34.0): the owner (2026-12-02): "also add mp3 and mp4 to the palace audio". A link to a sound or film file (an
-- https link whose path ends in .mp3, .mp4 -- or .m4a, .aac, .ogg, .oga, .opus, .wav, .flac, .webm, .m4v, .mov) plays
-- like a YouTube video: set for a place, queued, skipped to, looping when it is the place's lone song, in step on this
-- server's clock in every game (client/music.lua: the page plays the file itself, through the game's own decoder when
-- its browser has none for it -- an mp4's AAC). What reaches the games is the link as it was checked (https, no spaces,
-- no quotes, at most config.music.maxFileLinkLength characters); its name is its file's name until a game says more.
local VERSION = "0.34.0"
local cfg = CrystalPalace.config
local mc = type(cfg.music) == "table" and cfg.music or {}
local log, notify = CrystalPalace.log, CrystalPalace.notify
local ON = mc.enabled ~= false
local PERMS = mc.permissions or { "crystal_palace.staff", "crystal_palace.admin", "command.cp_go" }
local KVP = type(Open77) == "table" and type(Open77.kvp) == "table" and Open77.kvp or nil
local STORE_KEY = "music:settings:v1"
local MAX_LINK = math.floor(tonumber(mc.maxLinkLength) or 300)
local MAX_FILE_LINK = math.floor(tonumber(mc.maxFileLinkLength) or 600)   -- r37.2: a file's link (a CDN's can be long)
-- r37.2: the files a link may name (its path's ending), and whether each is a sound or a film
local MEDIA_EXT = { mp3 = "audio", m4a = "audio", aac = "audio", ogg = "audio", oga = "audio", opus = "audio", wav = "audio",
                    flac = "audio", mp4 = "video", m4v = "video", webm = "video", mov = "video" }
local MAX_QUEUE = math.floor(tonumber(mc.maxQueue) or 50)           -- r37.1: links waiting in a place's queue
local END_GRACE_MS = math.floor(tonumber(mc.endGraceMs) or 1500)    -- r37.1: a song's end called this long after its length
local WIRE_QUEUE = 10                                               -- r37.1: the games are sent the queue's first 10

local S = { all = nil, floors = {}, sectors = {}, rev = 0, setters = {}, fx = { all = nil, floors = {}, sectors = {} },
            titles = {} }
local FXC = type(mc.effects) == "table" and mc.effects or {}
local FX_PRESETS, FX_ORDER = {}, {}
for _, p in ipairs(type(FXC.presets) == "table" and FXC.presets or {}) do
    if type(p) == "table" and type(p.id) == "string" and p.id:match("^[%w_]+$") and #p.id <= 24 then
        FX_PRESETS[p.id] = p
        FX_ORDER[#FX_ORDER + 1] = p.id
    end
end
local FX_KEY = "music:fx:v1"
local stats = { changes = 0, refused = 0, sent = 0, asked = 0, errors = {}, advances = 0, tracks = 0, stale = 0 }
CrystalPalace.music = S

local FLOORS = {}
for _, f in ipairs(type(mc.floors) == "table" and mc.floors or {}) do FLOORS[f.id] = f end
local SECTORS = {}
for _, s in ipairs(CrystalPalace.layout.sectors or {}) do SECTORS[s.id] = SECTORS[s.id] or s.name end

local function wallMs()
    if type(Open77) == "table" and type(Open77.time) == "table" and type(Open77.time.unix) == "function" then
        local ok, v = pcall(Open77.time.unix)
        if ok and type(v) == "number" then return math.floor(v * 1000) end
    end
    return nil
end

local function mlog(fmt, ...) log("music: " .. fmt, ...) end

--- r37.2: a file's name for people (its link's last part, %-escapes read, the query left out), 60 characters at most
local function fileName(url)
    local p = tostring(url or ""):match("^https?://[^/]+([^%?#]*)") or ""
    local name = p:match("([^/]+)$") or p
    name = name:gsub("%%(%x%x)", function(h) return string.char(tonumber(h, 16)) end):gsub("[%c]", " ")
    if #name == 0 then name = tostring(url) end
    return #name > 60 and (name:sub(1, 57) .. "...") or name
end
S.fileName = fileName
local function hostOf(url) return (tostring(url or ""):match("^https?://([^/%?#:]+)") or ""):lower():gsub("^www%.", "") end

--- r37.2: a direct link to a sound or film file: { url, media = "audio"|"video", ext }, or nil (not one) / nil and why
local function fileLink(link)
    local host, path = link:match("^https://([^/%?#]+)([^#]*)$")
    if not host then
        if link:match("^http://") and (link:match("^http://[^%?#]+%.(%w+)$") or link:match("^http://[^%?#]+%.(%w+)[%?#]")) then
            local ext = (link:match("^http://[^%?#]+%.(%w+)$") or link:match("^http://[^%?#]+%.(%w+)[%?#]")):lower()
            if MEDIA_EXT[ext] then return nil, "a file's link must be https (the games' page loads https only)" end
        end
        return nil
    end
    local p = path:match("^([^%?]*)") or ""
    local ext = p:match("%.(%w+)$")
    ext = ext and ext:lower()
    if not ext or not MEDIA_EXT[ext] then return nil end
    if link:find("[%s%c\"'<>`\\{}|%^]") then return nil, "the file's link has spaces or quotes in it" end
    if #link > MAX_FILE_LINK then return nil, ("the file's link is too long (at most %d characters)"):format(MAX_FILE_LINK) end
    return { url = link, media = MEDIA_EXT[ext], ext = ext }
end

--- A YouTube link (or a bare id) made a source: { video = id } or { list = id, video = id? }, or nil and why. Only
--- YouTube's own hosts; the id's characters checked -- what reaches the games is the id, never the text. r37.2: or a
--- link to a sound or film file (fileLink): { url = <the link>, media }.
function S.parse(link)
    if type(link) ~= "string" then return nil, "no link" end
    link = link:gsub("^%s+", ""):gsub("%s+$", "")
    if #link == 0 then return nil, "no link" end
    local file, whyFile = fileLink(link)
    if file then return file end
    if whyFile then return nil, whyFile end
    if #link > MAX_LINK then return nil, "the link is too long" end
    local function vid(v) return type(v) == "string" and v:match("^[%w_%-]+$") and #v == 11 and v or nil end
    local function lid(v) return type(v) == "string" and v:match("^[%w_%-]+$") and #v >= 10 and #v <= 64 and v or nil end
    if vid(link) then return { video = link } end
    local host, path = link:match("^https?://([^/%?#]+)([^#]*)")
    if not host then host, path = link:match("^([%w%.%-]+%.[%w]+)(/[^#]*)") end
    if not host then return nil, "not a link" end
    host = host:lower():gsub("^www%.", ""):gsub("^m%.", "")
    local ok = host == "youtube.com" or host == "youtu.be" or host == "music.youtube.com" or host == "youtube-nocookie.com"
    if not ok then return nil, "not a YouTube link or a link to an mp3 or mp4 file (" .. host .. ")" end
    local query = path:match("%?(.*)$") or ""
    local q = {}
    for k, v in query:gmatch("([^&=]+)=([^&]*)") do q[k] = v end
    local p = path:match("^([^%?]*)") or ""
    local video = nil
    if host == "youtu.be" then video = vid(p:match("^/([%w_%-]+)"))
    else
        video = vid(q.v) or vid(p:match("^/embed/([%w_%-]+)")) or vid(p:match("^/shorts/([%w_%-]+)")) or
            vid(p:match("^/live/([%w_%-]+)")) or vid(p:match("^/v/([%w_%-]+)"))
    end
    local list = lid(q.list)
    if list and not list:match("^RD") then return { list = list, video = video } end   -- a mix (RD...) is not a playlist
    if video then return { video = video } end
    return nil, "no video or playlist in that link"
end

--- The setting for a scope ("all", "floor:<id>", "sector:<id>"), or nil (inherits).
local function slot(scope)
    if scope == "all" then return S.all end
    local kind, id = tostring(scope):match("^(%a+):(.+)$")
    if kind == "floor" then return S.floors[id] end
    if kind == "sector" then return S.sectors[id] end
    return nil
end
local function setSlot(scope, v)
    if scope == "all" then S.all = v return true end
    local kind, id = tostring(scope):match("^(%a+):(.+)$")
    if kind == "floor" and FLOORS[id] then S.floors[id] = v return true end
    if kind == "sector" and SECTORS[id] then S.sectors[id] = v return true end
    return false
end
local function scopeName(scope)
    if scope == "all" then return "the whole palace" end
    local kind, id = tostring(scope):match("^(%a+):(.+)$")
    if kind == "floor" and FLOORS[id] then return FLOORS[id].name end
    if kind == "sector" and SECTORS[id] then return id .. " " .. SECTORS[id] end
    return tostring(scope)
end
S.scopeName = scopeName

--- r37.1: one song or playlist ("playlist X track 3", "video Y")
local function itemText(v)
    if not v then return "nothing" end
    if v.list then return ("playlist %s track %d%s"):format(v.list, (v.index or 0) + 1, v.count and (" of " .. v.count) or "") end
    if v.url then return "file " .. fileName(v.url) end                -- r37.2
    return "video " .. tostring(v.video)
end
local function describe(v)
    if v == nil then return "inherits" end
    local q = (v.queue and #v.queue > 0) and ("; %d queued"):format(#v.queue) or ""
    if v.on == false then return ("silence (by %s)%s"):format(tostring(v.by), q) end
    return ("%s%s at %d%% (by %s)%s"):format(v.list and ("playlist " .. v.list) or
        (v.url and ("file " .. fileName(v.url)) or ("video " .. tostring(v.video))),
        v.list and (" track " .. ((v.index or 0) + 1)) or "", v.volume or 0, tostring(v.by), q)
end
--- r37.1: a lone video with nothing queued loops (every game by itself); anything else plays once and the server moves on
local function loops(v)
    return v ~= nil and v.on ~= false and v.list == nil and not (v.queue and #v.queue > 0)
end

-- ------------------------------------------------------------------ the store
-- r37.2 ("3|"): a file's link escaped (%XX) so none of the store's separators (| ; , :) is in it
local function esc(t)
    return (tostring(t):gsub("[^%w%-%._~/%?=&#%+!%$'%(%)%*@]", function(c) return ("%%%02X"):format(c:byte()) end))
end
local function unesc(t) return (tostring(t):gsub("%%(%x%x)", function(h) return string.char(tonumber(h, 16)) end)) end
local function encode()
    local parts = {}
    local function put(scope, v)
        if v then
            -- r37.1 ("2|"): the playlist's track and the queue after the r36 fields (a queued link: v:<id> or l:<id>, and who)
            local q = {}
            for _, it in ipairs(v.queue or {}) do
                q[#q + 1] = (it.list and ("l:" .. it.list) or (it.url and ("u:" .. esc(it.url))) or ("v:" .. tostring(it.video))) ..
                    ":" .. (tostring(it.by or "?"):gsub("[|;,:]", ""))
            end
            parts[#parts + 1] = table.concat({ scope, v.on == false and "0" or "1", v.video or "", v.list or "",
                tostring(math.floor(v.volume or 0)), tostring(v.since or 0), (tostring(v.by or "?"):gsub("[|;]", "")),
                tostring(math.floor(v.index or 0)), table.concat(q, ","), v.url and esc(v.url) or "" }, ";")
        end
    end
    put("all", S.all)
    for id, v in pairs(S.floors) do put("floor:" .. id, v) end
    for id, v in pairs(S.sectors) do put("sector:" .. id, v) end
    table.sort(parts)
    return "3|" .. table.concat(parts, "|")
end
local function decode(text)
    if type(text) ~= "string" or (text:sub(1, 2) ~= "1|" and text:sub(1, 2) ~= "2|" and text:sub(1, 2) ~= "3|") then return 0 end
    local n = 0
    for rec in text:sub(3):gmatch("[^|]+") do
        local f = {}
        for part in (rec .. ";"):gmatch("([^;]*);") do f[#f + 1] = part end
        if #f >= 7 then
            local v = { on = f[2] == "1", video = f[3] ~= "" and f[3] or nil, list = f[4] ~= "" and f[4] or nil,
                        volume = math.max(0, math.min(100, tonumber(f[5]) or 0)), since = tonumber(f[6]) or 0, by = f[7],
                        queue = {} }
            if v.list then v.index = math.max(0, math.floor(tonumber(f[8]) or 0)) end
            if f[10] and f[10] ~= "" then                              -- r37.2: a file (checked again as a link)
                local src = fileLink(unesc(f[10]))
                if src then v.url, v.media, v.video, v.list = src.url, src.media, nil, nil end
            end
            for it in tostring(f[9] or ""):gmatch("[^,]+") do
                local kind, id, by = it:match("^([vlu]):([^:]+):?(.*)$")
                if kind and #v.queue < MAX_QUEUE then
                    if kind == "u" then
                        local src = fileLink(unesc(id))
                        if src then v.queue[#v.queue + 1] = { url = src.url, media = src.media, by = by ~= "" and by or nil } end
                    elseif id:match("^[%w_%-]+$") then
                        v.queue[#v.queue + 1] = { video = kind == "v" and id or nil, list = kind == "l" and id or nil,
                                                  by = by ~= "" and by or nil }
                    end
                end
            end
            if setSlot(f[1], v) then n = n + 1 end
        end
    end
    return n
end
--- r37: the places' sounds in the store: "1|<scope>=<preset>|..."
local function encodeFx()
    local parts = {}
    if S.fx.all then parts[#parts + 1] = "all=" .. S.fx.all end
    for id, p in pairs(S.fx.floors) do parts[#parts + 1] = "floor:" .. id .. "=" .. p end
    for id, p in pairs(S.fx.sectors) do parts[#parts + 1] = "sector:" .. id .. "=" .. p end
    table.sort(parts)
    return "1|" .. table.concat(parts, "|")
end
local function setFx(scope, p)
    if p ~= nil and not FX_PRESETS[p] then return false end
    if scope == "all" then S.fx.all = p return true end
    local kind, id = tostring(scope):match("^(%a+):(.+)$")
    if kind == "floor" and FLOORS[id] then S.fx.floors[id] = p return true end
    if kind == "sector" and SECTORS[id] then S.fx.sectors[id] = p return true end
    return false
end
local function decodeFx(text)
    if type(text) ~= "string" or text:sub(1, 2) ~= "1|" then return 0 end
    local n = 0
    for rec in text:sub(3):gmatch("[^|]+") do
        local scope, p = rec:match("^(.-)=([%w_]+)$")
        if scope and setFx(scope, p) then n = n + 1 end
    end
    return n
end
local function saveFx()
    if not KVP or type(KVP.set) ~= "function" then return false end
    local ok, done, why = pcall(KVP.set, FX_KEY, encodeFx())
    if not (ok and done) then mlog("the places' sounds could not be kept: %s", tostring(ok and why or done)) end
    return ok and done
end

local function save()
    if not KVP or type(KVP.set) ~= "function" then return false end
    local ok, done, why = pcall(KVP.set, STORE_KEY, encode())
    if not (ok and done) then mlog("the settings could not be kept: %s", tostring(ok and why or done)) end
    return ok and done
end

-- ------------------------------------------------------------------ to the games
local function wire()
    local function who(by) return type(by) == "string" and by:gsub(" %(%d+%)$", ""):sub(1, 40) or nil end
    local function titleOf(v)                                       -- r37.2: a file's: its name, its site
        if v.url then return S.titles["url:" .. v.url] or { title = fileName(v.url), author = hostOf(v.url) } end
        return (v.list and S.titles["list:" .. v.list]) or (v.video and S.titles[v.video]) or nil
    end
    local function w(v)
        if not v then return nil end
        local t = titleOf(v)
        -- r37.1: the playlist's track, how long the song is (when a game said), the playlist's tracks, whether it loops,
        -- and the queue's first links (their titles once a game has played them)
        local q = {}
        for i, it in ipairs(v.queue or {}) do
            if i > WIRE_QUEUE then break end
            local qt = titleOf(it)
            q[i] = { video = it.video, list = it.list, url = it.url, media = it.media, by = who(it.by),
                     title = qt and qt.title or nil, author = qt and qt.author or nil }
        end
        return { on = v.on ~= false, video = v.video, list = v.list, url = v.url, media = v.media,
                 index = v.list and (v.index or 0) or nil, volume = v.volume,
                 since = v.since, by = who(v.by), title = t and t.title or nil, author = t and t.author or nil,
                 dur = v.dur, count = v.count, loop = loops(v), queue = q, qn = #(v.queue or {}) }
    end
    local floors, sectors = {}, {}
    for id, v in pairs(S.floors) do floors[id] = w(v) end
    for id, v in pairs(S.sectors) do sectors[id] = w(v) end
    local bands = {}
    for _, f in ipairs(type(mc.floors) == "table" and mc.floors or {}) do
        bands[#bands + 1] = { id = f.id, name = f.name, z0 = f.z0, z1 = f.z1 }
    end
    -- r37: the places' sounds (the staff's choices by scope, the presets, the sectors' defaults)
    local presets = {}
    for _, id in ipairs(FX_ORDER) do
        local p = FX_PRESETS[id]
        presets[id] = { name = p.name, eq = p.eq, room = p.room }
    end
    local sectorNames = {}
    for id in pairs(SECTORS) do sectorNames[id] = SECTORS[id] end
    local dj = type(cfg.djBooth) == "table" and cfg.djBooth or {}
    return { rev = S.rev, all = w(S.all), floors = floors, sectors = sectors, bands = bands, fadeMs = mc.fadeMs,
             speakerFull = mc.speakerFull, speakerFar = mc.speakerFar, speakerFloor = mc.speakerFloor,
             fx = { all = S.fx.all, floors = S.fx.floors, sectors = S.fx.sectors }, fxPresets = presets,
             fxSectors = type(FXC.sectors) == "table" and FXC.sectors or {}, fxDefault = FXC.default,
             sectorNames = sectorNames,
             dj = { enabled = dj.enabled ~= false, near = dj.near, far = dj.far, dz = dj.dz, brightness = dj.brightness,
                    barsHz = dj.barsHz, media = dj.media ~= false, world = dj.world ~= false,
                    source = dj.source == "ui" and "ui" or "page",      -- r37.4: the world screens' source (the page first)
                    -- r37.1: the screens' anchors the server made (server/djbooth.lua): the games bind the pages to them
                    anchors = CrystalPalace.djboothServer and CrystalPalace.djboothServer.wire() or nil } }
end
local function broadcast(why)
    stats.sent = stats.sent + 1
    pcall(TriggerClientEvent, "crystal_palace:music", -1, wire())
end
S.broadcast = broadcast

-- ------------------------------------------------------------------ r37.1: the deck (what plays, what is queued, skips)
local function takeNext(v, startAt)
    local it = table.remove(v.queue, 1)
    v.url, v.media = nil, nil
    if it.list then v.video, v.list, v.index = nil, it.list, 0
    elseif it.url then v.video, v.list, v.index, v.url, v.media = nil, nil, nil, it.url, it.media     -- r37.2: a file
    else v.video, v.list, v.index = it.video, nil, nil end
    v.dur, v.count = nil, nil
    v.since = startAt
    v.on = true
    if it.by then v.by = it.by end
    return it
end

--- The place's next song: the playlist's next track (past its last: the queue's next link, else its first track again),
--- else the queue's next link. `why`: "end" (the song ended: the next starts where it ended, when that was just now) or
--- "skip" (staff: at once). Returns true and what plays now, or false and why not.
local function advance(scope, v, why, now)
    if not v or v.on == false then return false, "nothing plays there" end
    v.queue = v.queue or {}
    local from = itemText(v)
    local startAt = now
    if why == "end" and v.dur and v.since then
        local tEnd = v.since + math.floor(v.dur * 1000 + 0.5)
        if tEnd <= now and now - tEnd < 5000 then startAt = tEnd end     -- in step: the next starts where this one ended
    end
    if v.list then
        local nxt = (v.index or 0) + 1
        if v.count and nxt >= v.count then
            if #v.queue > 0 then takeNext(v, startAt)
            else v.index, v.dur, v.since = 0, nil, startAt end          -- the playlist again from its first track
        else
            v.index, v.dur, v.since = nxt, nil, startAt
        end
    elseif #v.queue > 0 then
        takeNext(v, startAt)
    else
        if why == "end" then return false, "a lone video loops" end
        return false, "nothing queued after this video (add a link to the queue first)"
    end
    S.rev = S.rev + 1
    stats.advances = stats.advances + 1
    return true, ("%s -> %s"):format(from, itemText(v))
end

--- queue <link> | next | prev | unqueue <n> | clearqueue, from staff or the console (S.apply passes them here)
function S.deck(scope, action, arg, by, byId, now)
    local cur = slot(scope)
    local text
    if action == "queue" then
        local src, why = S.parse(arg)
        if not src then return false, why end
        local it = { video = (not src.list) and src.video or nil, list = src.list, url = src.url, media = src.media, by = by }
        if not cur or cur.on == false then
            -- nothing of this place's own plays: the link plays now (the place's queue, if any, after it)
            local v = { on = true, video = it.video, list = it.list, url = it.url, media = it.media, index = it.list and 0 or nil,
                        volume = cur and cur.on ~= false and cur.volume or (cur and cur.volume and cur.volume > 0 and cur.volume)
                                 or mc.defaultVolume or 35,
                        since = now, by = by, queue = cur and cur.queue or {} }
            if not setSlot(scope, v) then return false, "no such place: " .. tostring(scope) end
            S.setters[scope] = { id = byId, video = v.video, list = v.list, url = v.url }
            text = ("nothing played here: %s plays now"):format(itemText(v))
        else
            cur.queue = cur.queue or {}
            if #cur.queue >= MAX_QUEUE then return false, ("the queue is full (%d)"):format(MAX_QUEUE) end
            if loops(cur) and cur.dur and cur.since then
                -- a looping video plays to the end of this time round, then the queue: its start moved to this round's
                local d = math.floor(cur.dur * 1000 + 0.5)
                if d > 0 then cur.since = cur.since + math.floor(math.max(0, now - cur.since) / d) * d end
            end
            cur.queue[#cur.queue + 1] = it
            text = ("queued %s (%d in the queue)"):format(it.list and ("playlist " .. it.list) or itemText(it), #cur.queue)
        end
    elseif action == "next" then
        local ok, res = advance(scope, cur, "skip", now)
        if not ok then return false, res end
        if cur.list or cur.video or cur.url then S.setters[scope] = { id = byId, video = cur.video, list = cur.list, url = cur.url } end
        text = "skipped: " .. res
    elseif action == "prev" then
        if not cur or cur.on == false then return false, "nothing plays there" end
        local from = itemText(cur)
        if cur.list and (cur.index or 0) > 0 then cur.index, cur.dur = cur.index - 1, nil end
        cur.since = now
        text = ("back: %s -> %s from its start"):format(from, itemText(cur))
    elseif action == "unqueue" then
        local n = math.floor(tonumber(arg) or 0)
        if not cur or not cur.queue or n < 1 or n > #cur.queue then
            return false, ("no link %s in the queue (%d queued)"):format(tostring(arg), cur and cur.queue and #cur.queue or 0)
        end
        local it = table.remove(cur.queue, n)
        text = ("took %s out of the queue (%d left)"):format(it.list and ("playlist " .. it.list) or itemText(it), #cur.queue)
    elseif action == "clearqueue" then
        if not cur or not cur.queue or #cur.queue == 0 then return false, "the queue is empty" end
        local n = #cur.queue
        cur.queue = {}
        text = ("emptied the queue (%d link(s))"):format(n)
    end
    S.rev = S.rev + 1
    stats.changes = stats.changes + 1
    local kept = save()
    mlog("%s: %s -> %s (%s)%s", tostring(by), scopeName(scope), text, action, kept and "" or " -- not kept across a restart (no store)")
    broadcast(action)
    return true, text
end


--- A change from staff (or the console): apply, keep, tell every game. Returns true or false and why. byId: the staff
--- member's player id (nil from the console), told if YouTube refuses what they set (r36.2).
function S.apply(scope, action, arg, by, byId)
    if not ON then return false, "the palace's music is switched off (config.music.enabled)" end
    if scope ~= "all" and not scope:match("^floor:") and not scope:match("^sector:") then return false, "no such place: " .. tostring(scope) end
    if action == "fx" then           -- r37: the place's sound (an equalizer preset); "" hands it back to the wider one
        local p = (type(arg) == "string" and arg ~= "") and arg or nil
        if p and not FX_PRESETS[p] then return false, "no such sound: " .. tostring(arg) end
        if not setFx(scope, p) then return false, "no such place: " .. tostring(scope) end
        S.rev = S.rev + 1
        stats.changes = stats.changes + 1
        local kept = saveFx()
        local text = p and ("sound " .. tostring(FX_PRESETS[p].name or p)) or "sound: as the wider setting"
        mlog("%s: %s -> %s (fx)%s", tostring(by), scopeName(scope), text, kept and "" or " -- not kept across a restart (no store)")
        broadcast("fx")
        return true, text
    end
    local cur = slot(scope)
    local now = wallMs() or 0
    if action == "queue" or action == "next" or action == "prev" or action == "unqueue" or action == "clearqueue" then
        return S.deck(scope, action, arg, by, byId, now)
    end
    local v
    if action == "play" then
        local src, why = S.parse(arg)
        if not src then return false, why end
        -- r37.1: a playlist from its first track; the place's queue stays (it plays after)
        v = { on = true, video = (not src.list) and src.video or nil, list = src.list, url = src.url, media = src.media,
              index = src.list and 0 or nil,
              volume = cur and cur.volume or mc.defaultVolume or 35, since = now, by = by, queue = cur and cur.queue or {} }
    elseif action == "stop" then
        v = { on = false, volume = cur and cur.volume or 0, since = now, by = by, queue = cur and cur.queue or {} }
    elseif action == "clear" then
        v = nil
    elseif action == "volume" then
        local vol = tonumber(arg)
        if not vol or vol < 0 or vol > 100 then return false, "the volume is 0 to 100" end
        if not cur then return false, "nothing set there to turn up or down (" .. scopeName(scope) .. " inherits)" end
        v = {}
        for k, x in pairs(cur) do v[k] = x end
        v.volume, v.by = math.floor(vol + 0.5), by
    else
        return false, "no such action: " .. tostring(action)
    end
    if not setSlot(scope, v) then return false, "no such place: " .. tostring(scope) end
    if action == "play" then S.setters[scope] = { id = byId, video = v.video, list = v.list, url = v.url } end
    S.rev = S.rev + 1
    stats.changes = stats.changes + 1
    local kept = save()
    mlog("%s: %s -> %s (%s)%s", tostring(by), scopeName(scope), describe(v), action, kept and "" or " -- not kept across a restart (no store)")
    broadcast(action)
    return true, describe(v)
end

local function staff(id) return id ~= nil and id > 0 and CrystalPalace.permitted(id, PERMS) end

local function panelFor(id)
    local floors, sectors, seen = {}, {}, {}
    for _, f in ipairs(type(mc.floors) == "table" and mc.floors or {}) do floors[#floors + 1] = { id = f.id, name = f.name } end
    for _, s in ipairs(CrystalPalace.layout.sectors or {}) do
        if not seen[s.id] then seen[s.id] = true sectors[#sectors + 1] = { id = s.id, name = s.name } end
    end
    table.sort(sectors, function(a, b) return a.id < b.id end)
    local function d(v)
        if not v then return nil end
        -- r37.1: the deck -- the playlist's track, the song's title (when a game told it), the queue with its titles
        local function tf(x)                                            -- r37.2: a file's: its name
            if x.url then return S.titles["url:" .. x.url] or { title = fileName(x.url) } end
            return (x.list and S.titles["list:" .. x.list]) or (x.video and S.titles[x.video]) or nil
        end
        local t = tf(v)
        local q = {}
        for i, it in ipairs(v.queue or {}) do
            local qt = tf(it)
            q[i] = { video = it.video, list = it.list, url = it.url, by = it.by, title = qt and qt.title or nil }
        end
        return { on = v.on ~= false, video = v.video, list = v.list, url = v.url, media = v.media,
                 index = v.list and (v.index or 0) or nil, count = v.count,
                 dur = v.dur, volume = v.volume, by = v.by, since = v.since, title = t and t.title or nil, queue = q,
                 loop = loops(v) }
    end
    local fs, ss = {}, {}
    for k, v in pairs(S.floors) do fs[k] = d(v) end
    for k, v in pairs(S.sectors) do ss[k] = d(v) end
    -- r37: the sounds -- each scope's own, the presets to choose from, and what a scope without one takes
    local presets, fxDefault = {}, {}
    for _, id in ipairs(FX_ORDER) do presets[#presets + 1] = { id = id, name = FX_PRESETS[id].name or id } end
    local secDef = type(FXC.sectors) == "table" and FXC.sectors or {}
    for _, s in ipairs(sectors) do
        local p = secDef[s.id] or FXC.default
        if p and FX_PRESETS[p] then fxDefault["sector:" .. s.id] = FX_PRESETS[p].name or p end
    end
    if FXC.default and FX_PRESETS[FXC.default] then fxDefault.all = FX_PRESETS[FXC.default].name or FXC.default end
    return { floors = floors, sectors = sectors, all = d(S.all), floorSet = fs, sectorSet = ss, rev = S.rev,
             defaultVolume = mc.defaultVolume or 35, fx = { all = S.fx.all, floors = S.fx.floors, sectors = S.fx.sectors },
             fxPresets = presets, fxDefault = fxDefault, maxQueue = MAX_QUEUE }
end

-- ------------------------------------------------------------------ the games
RegisterNetEvent("crystal_palace:music?", function()
    local id = tonumber(source)
    if not id then return end
    stats.asked = stats.asked + 1
    pcall(TriggerClientEvent, "crystal_palace:music", id, wire())
end)

RegisterNetEvent("crystal_palace:music:panel", function()
    local id = tonumber(source)
    if not id then return end
    local yes = staff(id)
    if not yes then
        stats.refused = stats.refused + 1
        mlog("player %d asked for the music panel: not staff", id)
        pcall(TriggerClientEvent, "crystal_palace:music:panel", id, { allowed = false })
        return
    end
    pcall(TriggerClientEvent, "crystal_palace:music:panel", id, { allowed = true, panel = panelFor(id) })
end)

RegisterNetEvent("crystal_palace:music:set", function(msg)
    local id = tonumber(source)
    if not id then return end
    if type(msg) ~= "table" or type(msg.scope) ~= "string" or type(msg.action) ~= "string" or #msg.scope > 40 then return end
    if not staff(id) then
        stats.refused = stats.refused + 1
        mlog("player %d tried to change the music (%s %s): not staff -- refused", id, msg.scope, msg.action)
        pcall(TriggerClientEvent, "crystal_palace:music:result", id, { ok = false, why = "staff only" })
        return
    end
    local who = "player " .. id
    local okN, p = pcall(Open77.players.get, id)
    if okN and type(p) == "table" and p.name then who = tostring(p.name) .. " (" .. id .. ")" end
    local arg = msg.action == "volume" and msg.volume or (msg.action == "fx" and (type(msg.fx) == "string" and msg.fx:sub(1, 24) or ""))
        or (msg.action == "unqueue" and tonumber(msg.n)) or msg.link
    local ok, res = S.apply(msg.scope, msg.action, arg, who, id)
    pcall(TriggerClientEvent, "crystal_palace:music:result", id, { ok = ok, why = not ok and res or nil, text = ok and res or nil,
        scope = msg.scope, panel = panelFor(id) })
    if ok then notify(id, "success", ("Music: %s -- %s"):format(scopeName(msg.scope), res), 5000)
    else notify(id, "error", "Music: " .. tostring(res), 6000) end
end)

-- r37: a staff member's game says the title YouTube gave a video (or a playlist's) it plays: kept for the booth's screens
-- when the video is set somewhere now and nothing is known of it yet (a title is text: its control characters out, 120
-- characters at most); a guest's is not taken
local titleSaid = {}
RegisterNetEvent("crystal_palace:music:title", function(msg)
    local id = tonumber(source)
    if not id or type(msg) ~= "table" then return end
    local video = type(msg.video) == "string" and msg.video:match("^[%w_%-]+$") and #msg.video == 11 and msg.video or nil
    local list = type(msg.list) == "string" and msg.list:match("^[%w_%-]+$") and #msg.list <= 64 and msg.list or nil
    local key = video or (list and ("list:" .. list))
    if not key or S.titles[key] then return end
    if not staff(id) then
        if not titleSaid[id] then titleSaid[id] = true mlog("player %d's game told a title: not staff -- not taken", id) end
        return
    end
    local set = false
    for _, v in ipairs({ S.all }) do if v and (v.video == video or (list and v.list == list)) then set = true end end
    for _, v in pairs(S.floors) do if v and (v.video == video or (list and v.list == list)) then set = true end end
    for _, v in pairs(S.sectors) do if v and (v.video == video or (list and v.list == list)) then set = true end end
    if not set then return end
    local function clean(t, n)
        if type(t) ~= "string" then return nil end
        t = t:gsub("[%c]", " "):gsub("%s+", " "):gsub("^%s+", ""):gsub("%s+$", "")
        return #t > 0 and t:sub(1, n) or nil
    end
    local title = clean(msg.title, 120)
    if not title then return end
    S.titles[key] = { title = title, author = clean(msg.author, 60) }
    mlog("the title of %s (from %s's game): %s", key, tostring(id), title)
    S.rev = S.rev + 1
    broadcast("title")
end)

-- r37.1: a game says how long the song it plays is (and a playlist's tracks), and when one ended: the server moves the
-- place on at the song's end. Only a report about what plays there now counts (the same video, or the same playlist at
-- the same track and start); an "ended" counts once the song has had its length (5 s grace).
local trackSaid = {}
RegisterNetEvent("crystal_palace:music:track", function(m)
    local id = tonumber(source)
    if not id or type(m) ~= "table" or type(m.scope) ~= "string" or #m.scope > 40 then return end
    local v = slot(m.scope)
    stats.tracks = stats.tracks + 1
    if not v or v.on == false then return end
    local video = type(m.video) == "string" and m.video:match("^[%w_%-]+$") and #m.video == 11 and m.video or nil
    local list = type(m.list) == "string" and m.list:match("^[%w_%-]+$") and #m.list <= 64 and m.list or nil
    local url = type(m.url) == "string" and #m.url <= MAX_FILE_LINK and m.url or nil            -- r37.2: a file
    local index = math.floor(tonumber(m.index) or -1)
    local same = (v.list and list == v.list and index == (v.index or 0)) or (not v.list and v.video and video == v.video and not list)
        or (v.url ~= nil and url == v.url and not list)
    if not same or (tonumber(m.since) and math.abs(tonumber(m.since) - (v.since or 0)) > 1) then
        stats.stale = stats.stale + 1
        return
    end
    local dur = tonumber(m.dur)
    if dur and (dur ~= dur or dur < 1 or dur > 43200) then dur = nil end
    local count = math.floor(tonumber(m.count) or 0)
    if count < 1 or count > 5000 then count = nil end
    local key = m.scope .. "|" .. itemText(v) .. "|" .. tostring(v.since)
    if dur and not v.dur then
        v.dur = dur
        if not trackSaid[key] then
            trackSaid[key] = true
            mlog("%s: %s is %s long (player %d's game)%s", scopeName(m.scope), itemText(v),
                ("%d:%02d"):format(math.floor(dur / 60), math.floor(dur % 60)), id, loops(v) and " -- it loops (nothing queued)" or "")
        end
    end
    if v.list and count and not v.count then
        v.count = count
        mlog("%s: playlist %s has %d track(s) (player %d's game)", scopeName(m.scope), v.list, count, id)
        if (v.index or 0) >= count then m.ended = true end     -- a track past the playlist's last: on to what follows
    end
    if m.ended == true and not loops(v) then
        local now = wallMs() or 0
        local length = (v.dur or dur or 0) * 1000
        local played = now - (v.since or now)
        -- once the song has had its length (5 s early at most); its length not known, after 10 s at least (no report
        -- moves the deck on from a song's first seconds)
        if (v.index or 0) >= (v.count or math.huge) or (length > 0 and played >= length - 5000) or
           (length <= 0 and played >= 10000) then
            local ok, res = advance(m.scope, v, "end", now)
            if ok then
                save()
                mlog("%s: the song ended (player %d's game): %s", scopeName(m.scope), id, res)
                broadcast("ended")
            end
        end
    end
end)

-- r37.1: every second, a song that has had its length (and END_GRACE_MS) moves its place on -- the games' reports said it
CreateThread(function()
    while true do
        Wait(1000)
        local now = wallMs()
        if now and ON then
            local moved = {}
            local function look(scope, v)
                if v and v.on ~= false and v.dur and v.since and not loops(v) and
                   now >= v.since + math.floor(v.dur * 1000 + 0.5) + END_GRACE_MS then
                    local ok, res = advance(scope, v, "end", now)
                    if ok then moved[#moved + 1] = scopeName(scope) .. ": " .. res end
                end
            end
            look("all", S.all)
            for id, v in pairs(S.floors) do look("floor:" .. id, v) end
            for id, v in pairs(S.sectors) do look("sector:" .. id, v) end
            if #moved > 0 then
                save()
                for _, line in ipairs(moved) do mlog("the song ended: %s", line) end
                broadcast("ended")
            end
        end
    end
end)

-- a game's player could not play a setting (the video's owner does not allow it elsewhere, it is gone...): said once
RegisterNetEvent("crystal_palace:music:error", function(msg)
    local id = tonumber(source)
    if not id or type(msg) ~= "table" then return end
    local url = type(msg.url) == "string" and #msg.url <= MAX_FILE_LINK and msg.url or nil      -- r37.2: a file
    local what = url and ("the file " .. fileName(url)) or tostring(msg.video or msg.list)
    local key = tostring(msg.video or msg.list or url) .. ":" .. tostring(msg.code)
    if stats.errors[key] then return end
    stats.errors[key] = true
    mlog("player %d's game cannot play %s: %s error %s (%s)", id, what, url and "the page's" or "YouTube", tostring(msg.code),
        tostring(msg.why):sub(1, 120))
    -- r36.2: whoever set it (still online) is told, once per video and error
    if not (msg.video or msg.list or url) then return end
    local told = {}
    for scope, who in pairs(S.setters) do
        local cur = slot(scope)
        if who.id and not told[who.id] and cur and cur.on ~= false and ((msg.video and cur.video == msg.video) or
           (msg.list and cur.list == msg.list) or (url and cur.url == url)) then
            local okP, pl = pcall(Open77.players.get, who.id)
            if okP and type(pl) == "table" then
                told[who.id] = true
                notify(who.id, "error", ("Music: %s will not play %s in players' games (%s) -- %s. Choose another link."):format(
                    url and "the page" or "YouTube", msg.list and ("the playlist " .. tostring(msg.list)) or
                    (url and ("the file " .. fileName(url)) or ("the video " .. tostring(msg.video))), scopeName(scope),
                    tostring(msg.why or ("error " .. tostring(msg.code))):sub(1, 90)), 9000)
                mlog("told %s (%d) that players' games will not play what they set for %s", tostring(pl.name or "?"), who.id, scopeName(scope))
            end
        end
    end
end)

-- ------------------------------------------------------------------ the console and staff's chat
local function usage(src)
    local text = "cp_music <all|floor:<id>|sector:<id>> <YouTube link or an mp3/mp4 link|queue <link>|next|prev|unqueue <n>|clearqueue|stop|clear|"
        .. "volume 0-100|fx <preset|none>>; cp_music status"
    if src == 0 then log("%s", text) else notify(src, "info", text, 8000) end
end
RegisterCommand(mc.command or "cp_music", function(source, args)
    local src = tonumber(source) or 0
    if src ~= 0 and not staff(src) then
        notify(src, "error", "Music: staff only.")
        return
    end
    local a1 = args and args[1]
    if not a1 then
        if src == 0 then usage(0) return end
        pcall(TriggerClientEvent, "crystal_palace:music:panel", src, { allowed = true, panel = panelFor(src) })
        return
    end
    if a1 == "status" then
        log("music: %s; palace: %s", ON and "on" or "OFF", describe(S.all))
        for _, f in ipairs(mc.floors or {}) do if S.floors[f.id] then log("music: floor %s: %s", f.id, describe(S.floors[f.id])) end end
        for k, v in pairs(S.sectors) do log("music: sector %s: %s", k, describe(v)) end
        log("music: %d change(s), %d refused, %d update(s) sent, %d game(s) asked; %d song change(s), %d track report(s) "
            .. "(%d about something else)", stats.changes, stats.refused, stats.sent, stats.asked, stats.advances, stats.tracks,
            stats.stale)
        if CrystalPalace.djboothServer then CrystalPalace.djboothServer.status(function(line) log("%s", line) end) end
        return
    end
    local action, arg = args[2], args[3]
    if action == "fx" and arg == "none" then arg = "" end
    if action == "skip" then action = "next" end
    if action == "back" then action = "prev" end
    if action ~= "stop" and action ~= "clear" and action ~= "volume" and action ~= "fx" and action ~= "queue" and
       action ~= "next" and action ~= "prev" and action ~= "unqueue" and action ~= "clearqueue" then
        action, arg = "play", args[2]
    end
    if (action == "queue" or action == "unqueue") and not arg then usage(src) return end
    if not action or (action == "play" and not arg) then usage(src) return end
    local ok, res = S.apply(a1, action, arg, src == 0 and "the console" or ("player " .. src))
    if src == 0 then log("cp_music: %s", ok and res or ("refused: " .. tostring(res)))
    else notify(src, ok and "success" or "error", "Music: " .. tostring(res), 6000) end
end, true)

AddEventHandler("onResourceStart", function(name)
    if name ~= GetCurrentResourceName() then return end
    local n = 0
    local nfx = 0
    if KVP and type(KVP.get) == "function" then
        local ok, text = pcall(KVP.get, STORE_KEY)
        if ok then n = decode(text) end
        local okF, textF = pcall(KVP.get, FX_KEY)
        if okF then nfx = decodeFx(textF) end
    end
    -- r37.1: after a restart a song that plays once (a playlist's track, a song with a queue after it) starts again from its
    -- start (its length is learned again from the games); a lone looping video keeps its moment
    local now0 = wallMs()
    if now0 then
        local function fresh(v) if v and v.on ~= false and not loops(v) then v.since, v.dur = now0, nil end end
        fresh(S.all)
        for _, v in pairs(S.floors) do fresh(v) end
        for _, v in pairs(S.sectors) do fresh(v) end
    end
    mlog("the places' sounds: %d preset(s) (%s), default %s, %d place(s) with a sound of their own", #FX_ORDER,
        table.concat(FX_ORDER, ", "), tostring(FXC.default), nfx)
    S.rev = S.rev + 1
    local nf = 0
    for _ in pairs(FLOORS) do nf = nf + 1 end
    mlog("%s %s: %d floor(s), sectors by the layout; %d setting(s) kept from before%s; staff: %s or /%s; everyone: /%s",
        VERSION, ON and "on" or "OFF (config.music.enabled)", nf, n, KVP and "" or " (no Open77.kvp: settings last until a restart)",
        table.concat(PERMS, ", "), mc.command or "cp_music", mc.playerCommand or "palacemusic")
    if n > 0 then broadcast("start") end
end)
