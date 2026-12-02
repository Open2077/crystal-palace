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
local VERSION = "0.32.0"
local cfg = CrystalPalace.config
local mc = type(cfg.music) == "table" and cfg.music or {}
local log, notify = CrystalPalace.log, CrystalPalace.notify
local ON = mc.enabled ~= false
local PERMS = mc.permissions or { "crystal_palace.staff", "crystal_palace.admin", "command.cp_go" }
local KVP = type(Open77) == "table" and type(Open77.kvp) == "table" and Open77.kvp or nil
local STORE_KEY = "music:settings:v1"
local MAX_LINK = math.floor(tonumber(mc.maxLinkLength) or 300)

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
local stats = { changes = 0, refused = 0, sent = 0, asked = 0, errors = {} }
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

--- A YouTube link (or a bare id) made a source: { video = id } or { list = id, video = id? }, or nil and why. Only
--- YouTube's own hosts; the id's characters checked -- what reaches the games is the id, never the text.
function S.parse(link)
    if type(link) ~= "string" then return nil, "no link" end
    link = link:gsub("^%s+", ""):gsub("%s+$", "")
    if #link == 0 then return nil, "no link" end
    if #link > MAX_LINK then return nil, "the link is too long" end
    local function vid(v) return type(v) == "string" and v:match("^[%w_%-]+$") and #v == 11 and v or nil end
    local function lid(v) return type(v) == "string" and v:match("^[%w_%-]+$") and #v >= 10 and #v <= 64 and v or nil end
    if vid(link) then return { video = link } end
    local host, path = link:match("^https?://([^/%?#]+)([^#]*)")
    if not host then host, path = link:match("^([%w%.%-]+%.[%w]+)(/[^#]*)") end
    if not host then return nil, "not a link" end
    host = host:lower():gsub("^www%.", ""):gsub("^m%.", "")
    local ok = host == "youtube.com" or host == "youtu.be" or host == "music.youtube.com" or host == "youtube-nocookie.com"
    if not ok then return nil, "not a YouTube link (" .. host .. ")" end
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

local function describe(v)
    if v == nil then return "inherits" end
    if v.on == false then return ("silence (by %s)"):format(tostring(v.by)) end
    return ("%s%s at %d%% (by %s)"):format(v.list and ("playlist " .. v.list) or ("video " .. tostring(v.video)),
        v.list and v.video and (" from " .. v.video) or "", v.volume or 0, tostring(v.by))
end

-- ------------------------------------------------------------------ the store
local function encode()
    local parts = {}
    local function put(scope, v)
        if v then
            parts[#parts + 1] = table.concat({ scope, v.on == false and "0" or "1", v.video or "", v.list or "",
                tostring(math.floor(v.volume or 0)), tostring(v.since or 0), (tostring(v.by or "?"):gsub("[|;]", "")) }, ";")
        end
    end
    put("all", S.all)
    for id, v in pairs(S.floors) do put("floor:" .. id, v) end
    for id, v in pairs(S.sectors) do put("sector:" .. id, v) end
    table.sort(parts)
    return "1|" .. table.concat(parts, "|")
end
local function decode(text)
    if type(text) ~= "string" or text:sub(1, 2) ~= "1|" then return 0 end
    local n = 0
    for rec in text:sub(3):gmatch("[^|]+") do
        local f = {}
        for part in (rec .. ";"):gmatch("([^;]*);") do f[#f + 1] = part end
        if #f >= 7 then
            local v = { on = f[2] == "1", video = f[3] ~= "" and f[3] or nil, list = f[4] ~= "" and f[4] or nil,
                        volume = math.max(0, math.min(100, tonumber(f[5]) or 0)), since = tonumber(f[6]) or 0, by = f[7] }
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
    local function w(v)
        if not v then return nil end
        local t = v.video and S.titles[v.video] or (v.list and S.titles["list:" .. v.list]) or nil
        return { on = v.on ~= false, video = v.video, list = v.list, volume = v.volume, since = v.since,
                 by = type(v.by) == "string" and v.by:gsub(" %(%d+%)$", ""):sub(1, 40) or nil,
                 title = t and t.title or nil, author = t and t.author or nil }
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
                    barsHz = dj.barsHz } }
end
local function broadcast(why)
    stats.sent = stats.sent + 1
    pcall(TriggerClientEvent, "crystal_palace:music", -1, wire())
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
    local v
    if action == "play" then
        local src, why = S.parse(arg)
        if not src then return false, why end
        v = { on = true, video = src.video, list = src.list, volume = cur and cur.volume or mc.defaultVolume or 35, since = now,
              by = by }
    elseif action == "stop" then
        v = { on = false, volume = cur and cur.volume or 0, since = now, by = by }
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
    if action == "play" then S.setters[scope] = { id = byId, video = v.video, list = v.list } end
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
    local function d(v) return v and { on = v.on ~= false, video = v.video, list = v.list, volume = v.volume, by = v.by, since = v.since } or nil end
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
             fxPresets = presets, fxDefault = fxDefault }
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
    local arg = msg.action == "volume" and msg.volume or (msg.action == "fx" and (type(msg.fx) == "string" and msg.fx:sub(1, 24) or "")) or msg.link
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

-- a game's player could not play a setting (the video's owner does not allow it elsewhere, it is gone...): said once
RegisterNetEvent("crystal_palace:music:error", function(msg)
    local id = tonumber(source)
    if not id or type(msg) ~= "table" then return end
    local key = tostring(msg.video or msg.list) .. ":" .. tostring(msg.code)
    if stats.errors[key] then return end
    stats.errors[key] = true
    mlog("player %d's game cannot play %s: YouTube error %s (%s)", id, tostring(msg.video or msg.list), tostring(msg.code),
        tostring(msg.why):sub(1, 120))
    -- r36.2: whoever set it (still online) is told, once per video and error
    if not (msg.video or msg.list) then return end
    local told = {}
    for scope, who in pairs(S.setters) do
        local cur = slot(scope)
        if who.id and not told[who.id] and cur and cur.on ~= false and ((msg.video and cur.video == msg.video) or (msg.list and cur.list == msg.list)) then
            local okP, pl = pcall(Open77.players.get, who.id)
            if okP and type(pl) == "table" then
                told[who.id] = true
                notify(who.id, "error", ("Music: YouTube will not play %s in players' games (%s) -- %s. Choose another link."):format(
                    msg.list and ("the playlist " .. tostring(msg.list)) or ("the video " .. tostring(msg.video)), scopeName(scope),
                    tostring(msg.why or ("error " .. tostring(msg.code))):sub(1, 90)), 9000)
                mlog("told %s (%d) that YouTube will not play what they set for %s", tostring(pl.name or "?"), who.id, scopeName(scope))
            end
        end
    end
end)

-- ------------------------------------------------------------------ the console and staff's chat
local function usage(src)
    local text = "cp_music <all|floor:<id>|sector:<id>> <YouTube link|stop|clear|volume 0-100|fx <preset|none>>; cp_music status"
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
        log("music: %d change(s), %d refused, %d update(s) sent, %d game(s) asked", stats.changes, stats.refused, stats.sent, stats.asked)
        return
    end
    local action, arg = args[2], args[3]
    if action == "fx" and arg == "none" then arg = "" end
    if action ~= "stop" and action ~= "clear" and action ~= "volume" and action ~= "fx" then action, arg = "play", args[2] end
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
