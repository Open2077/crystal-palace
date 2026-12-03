-- Crystal Palace (server): the Head Admin Dome's DJ booth -- the screens' anchors and what each game says of its screens
-- (r37.1, 0.33.0).
--
-- The owner (2026-12-02, after r37): "native ui tv at dj booth is showing blackscreen fix". r37 drew the booth's three
-- screens only as Open77 world screens (the picture written into the material of a panel each game makes): on a game where
-- those draw nothing, every panel went and the booth's own black panels stayed. r37.1 draws each screen first the way the
-- server's TV rooms draw their televisions on every player's game -- Open77.media: a page composited onto a prop the
-- server owns, at a rectangle given in the prop's own frame -- and keeps the world screens for a game without it
-- (client/djbooth.lua). This side makes the three props (a small sign, one hidden in each screen's back box, in the
-- station's bucket, no collision), sends their ids and places with the music's settings (server/music.lua: wire().dj),
-- and logs every report a game sends about its screens (which way each one draws, live or why not), so the server's log
-- says what each player's booth showed. `cp_music status` lists the anchors and the last report of each game.
-- Logged as "[crystal_palace] dj booth: ...".
local VERSION = "0.33.0"
local cfg = CrystalPalace.config
local log = CrystalPalace.log
local L = CrystalPalace.layout or {}
local DJ = type(L.djBooth) == "table" and L.djBooth or nil
local dc = type(cfg.djBooth) == "table" and cfg.djBooth or {}
local MODEL = type(dc.anchorModel) == "string" and dc.anchorModel or "sign.arrow.left"
local BACK = tonumber(dc.anchorBack) or 0.059      -- behind the picture's plane: inside the screen's back box
local DROP = tonumber(dc.anchorDrop) or 0.05       -- (the sign is 10 cm tall: its middle on the picture's)
local RADIUS = tonumber(dc.anchorStreaming) or 90.0
local TRIES, TRY_MS = 6, 5000

local B = { anchors = {}, made = 0, failed = 0, tries = 0, reports = {}, count = {}, said = {}, stats = { reports = 0, dropped = 0 } }
local L_ST = CrystalPalace.layout and CrystalPalace.layout.studio or nil
CrystalPalace.djboothServer = B

local function props()
    return type(Open77) == "table" and type(Open77.props) == "table" and type(Open77.props.create) == "function" and Open77.props or nil
end
local function anchorAt(s)
    local fx, fy = tonumber(s.fx) or 0.0, tonumber(s.fy) or 1.0
    return { x = s.x - fx * BACK, y = s.y - fy * BACK, z = s.z - DROP }
end
local function anchorCount()
    local n = 0
    for _ in pairs(B.anchors) do n = n + 1 end
    return n
end

--- The three anchors, made once each (a failure is tried again a few times: the props layer may not be up yet).
--- Returns how many are still missing.
local function makeAnchors()
    local P = props()
    if not P then return -1 end
    local missing = 0
    for _, s in ipairs(DJ.screens or {}) do
        if not B.anchors[s.name] then
            local p = anchorAt(s)
            -- r37.5: made where the Sky Studio is now (its pit while it is down): moved with it after (B.studioMoved)
            local sd = CrystalPalace.studioServer and CrystalPalace.studioServer.state and CrystalPalace.studioServer.state()
            local zo = (sd and sd ~= "up" and L_ST and tonumber(L_ST.drop)) and -tonumber(L_ST.drop) or 0.0
            local ok, id, why = pcall(P.create, { model = MODEL, position = { x = p.x, y = p.y, z = p.z + zo }, yaw = 0.0,
                                                  bucket = cfg.bucket or 77, collision = false, streamingRadius = RADIUS })
            if ok and id then
                B.anchors[s.name] = { id = tostring(id), x = p.x, y = p.y, z = p.z, yaw = 0.0 }
                B.made = B.made + 1
                B.madeOff = zo
            else
                missing = missing + 1
                B.failed = B.failed + 1
                log("dj booth: the %s screen's anchor could not be made (try %d): %s", tostring(s.name), B.tries,
                    tostring(ok and why or id))
            end
        end
    end
    return missing
end

AddEventHandler("onResourceStart", function(name)
    if name ~= GetCurrentResourceName() then return end
    if not DJ or type(DJ.screens) ~= "table" then
        log("dj booth: %s: no DJ booth in this build's layout", VERSION)
        return
    end
    if dc.enabled ~= false and dc.media == false and dc.world == false then
        -- the booth's screens show the Sky Studio model's own pictures, stuck to its frame (r37.4's default: world screens)
        log("dj booth: %s: no anchors and no world screens (config.djBooth.media and .world = false): the booth's screens show "
            .. "the pictures in the Sky Studio's model", VERSION)
        return
    end
    if dc.enabled == false or dc.media == false then
        log("dj booth: %s: no anchors (config.djBooth.%s = false): the games draw the screens as world screens only", VERSION,
            dc.enabled == false and "enabled" or "media")
        return
    end
    CreateThread(function()
        Wait(1500)                                      -- the props layer is not up the instant the resource's Lua runs
        while B.tries < TRIES do
            B.tries = B.tries + 1
            local missing = makeAnchors()
            if missing < 0 then
                log("dj booth: %s: no Open77.props on this server: the games draw the screens as world screens only", VERSION)
                return
            end
            if missing == 0 then break end
            Wait(TRY_MS)
        end
        local parts = {}
        for _, s in ipairs(DJ.screens) do
            local a = B.anchors[s.name]
            parts[#parts + 1] = ("%s %s"):format(s.name, a and ("#" .. a.id .. (" at %.2f %.2f %.2f"):format(a.x, a.y, a.z)) or "MISSING")
        end
        log("dj booth: %s: %d of %d anchor(s) for the screens' pages (%s, bucket %d, hidden in the screens' back boxes, "
            .. "streamed %.0f m): %s%s", VERSION, anchorCount(), #DJ.screens, MODEL, cfg.bucket or 77, RADIUS, table.concat(parts, "; "),
            (B.madeOff or 0) ~= 0 and ("; made %.2f m under those places, in the Sky Studio's pit with it (they move with it)"):format(
                -B.madeOff) or "")
        local M = CrystalPalace.music
        if anchorCount() > 0 and M and type(M.broadcast) == "function" then M.broadcast("dj anchors") end
    end)
end)

--- r37.5: the Sky Studio moved (server/studio.lua): its screens' anchors follow it -- down into its pit with it, up again
--- (offset: its height against its up place) -- so none hangs over the deck while it is down
function B.studioMoved(offset)
    local P = props()
    if not P or type(P.setTransform) ~= "function" then return end
    local n = 0
    for name, a in pairs(B.anchors) do
        local ok, done, why = pcall(P.setTransform, tonumber(a.id) or a.id, { position = { x = a.x, y = a.y, z = a.z + offset }, yaw = a.yaw })
        if ok and done ~= false then n = n + 1
        else log("dj booth: moving the %s screen's anchor with the studio failed: %s", name, tostring(ok and why or done)) end
    end
    if n > 0 then log("dj booth: %d screen anchor(s) moved with the Sky Studio (%.2f m from its up place)", n, offset) end
end

--- What music.lua's settings carry for the games: each screen's anchor { id, x, y, z, yaw }, or nil
function B.wire()
    if anchorCount() == 0 then return nil end
    local o = {}
    for name, a in pairs(B.anchors) do o[name] = { id = a.id, x = a.x, y = a.y, z = a.z, yaw = a.yaw } end
    return o
end

-- ------------------------------------------------------------------ the games' reports
local function clean(t, n)
    if t == nil then return "" end
    t = tostring(t):gsub("[%c]", " "):gsub("%s+", " ")
    return t:sub(1, n)
end
local function word(t)
    t = type(t) == "string" and t or ""
    return t:match("^[%w_%-%.]+$") and t:sub(1, 24) or "?"
end

RegisterNetEvent("crystal_palace:djbooth:report", function(r)
    local id = tonumber(source)
    if not id or type(r) ~= "table" then return end
    -- at most 30 a player a minute (a game reports each screen's every change: a handful a visit)
    local minute = math.floor((GetGameTimer() or 0) / 60000)
    local c = B.count[id]
    if not c or c.m ~= minute then c = { m = minute, n = 0 } B.count[id] = c end
    c.n = c.n + 1
    if c.n > 30 then
        B.stats.dropped = B.stats.dropped + 1
        if c.n == 31 then log("dj booth: player %d's game sends more than 30 reports a minute: the rest of this minute dropped", id) end
        return
    end
    B.stats.reports = B.stats.reports + 1
    local who = "player " .. id
    local okP, p = pcall(Open77.players.get, id)
    if okP and type(p) == "table" and p.name then who = ("%s (%d)"):format(tostring(p.name), id) end
    local text = ("%s screen: %s by %s%s -- %s (client %s; its game has %s)"):format(word(r.screen), word(r.verdict), word(r.path),
        r.src and ("/" .. word(r.src)) or "", clean(r.why, 240), word(r.v),
        clean(r.apis, 80))
    log("dj booth: %s: %s", who, text)
    B.reports[id] = { who = who, text = text, at = GetGameTimer() or 0 }
end)

AddEventHandler("playerDropped", function()
    local id = tonumber(source)
    if id then B.count[id] = nil end
end)

--- For `cp_music status`: the anchors and each game's last report
function B.status(out)
    local parts = {}
    for name, a in pairs(B.anchors) do parts[#parts + 1] = ("%s #%s"):format(name, a.id) end
    table.sort(parts)
    out(("dj booth: %s: %d anchor(s)%s; %d report(s) from the games (%d dropped)"):format(VERSION, anchorCount(),
        #parts > 0 and (" (" .. table.concat(parts, ", ") .. ")") or "", B.stats.reports, B.stats.dropped))
    for _, r in pairs(B.reports) do out(("dj booth: %s -- last: %s"):format(r.who, r.text)) end
end
