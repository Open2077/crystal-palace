-- Crystal Palace (server): the CCTV view (r28b.2, 0.22.0) -- any of the palace's cameras, live and full screen, in any
-- game.
--
-- r28b put the cameras on the Head Admin Dome's video wall through Open77's open77_remote_camera service: each feed is a
-- second render of the scene, made by the watcher's own Open77 client. A client whose secondary-view renderer is off
-- cannot make it -- an Open77 client whose renderer hooks know Cyberpunk 2.31 only, on the game's 2.50, says "Remote
-- Camera secondary-view renderer disabled: Cyberpunk 2.31 signature mismatch" when it starts -- and r28b.1 only kept such
-- a game from being dropped. The CCTV view needs no second render: the player's own view goes to the camera's lens
-- (Open77's scripted camera, client/cctv.lua), so every game that runs the palace sees the cameras, live.
--
-- How: staff in the dome (config.cctv.permissions in config.cctv.sectors) -- or an operator (command.cp_cctv) anywhere
-- -- press E at the CCTV screens (client/cctv.lua's prompt) or type /cp_cctv watch [camera]; the arrow keys go to the next
-- and the previous camera, E or Backspace leaves (/cp_cctv watch next | prev | <camera>, /cp_cctv leave).
-- The world streams around the player's BODY, not round the lens, and Open77 refuses a scripted camera more than 250 m
-- from the body: a camera within view.localM of where the player stood is watched from there (the body stays, held
-- still); for one further away the body goes to that camera's body spot (station.lua: on the floor by the camera, out of
-- its picture, clear of doors, lifts, Brendan and the checkpoints) -- hidden from every other game
-- (players.life.visibility), non-solid (players.life.ghost), out of proximity voice (voice.manage; radios keep working)
-- and held still (players.life.freeze) -- and it comes back where it stood when the player leaves. Open77 gives a body
-- back its visibility, solidity and movement by itself on every release (a death, a drop, this resource stopping); the
-- session ends with it.
--
-- Logged as "[crystal_palace] cctv view: ...": every start and refusal with its reason, every camera shown (where the
-- body is, how long its move took), every move of the body, every end with its reason and how long it lasted, and a line
-- with /cp_cctv status.
local cfg = CrystalPalace.config
local cc = cfg.cctv or {}
local vc = type(cc.view) == "table" and cc.view or {}
local layout = CrystalPalace.layout
local log, notify = CrystalPalace.log, CrystalPalace.notify

local function num(v, d) v = tonumber(v) return v == nil and d or v end

local COMMAND = cc.command or "cp_cctv"
local ENABLED = vc.enabled ~= false
local LOCAL_M = math.max(10.0, num(vc.localM, 150.0))
local MOVE_TIMEOUT_MS = math.max(5000, math.floor(num(vc.moveTimeoutMs, 30000)))
local SHOW_TIMEOUT_MS = math.max(2000, math.floor(num(vc.showTimeoutMs, 10000)))
local MAX_MS = math.max(60000, math.floor(num(vc.maxMs, 3600000)))
local HIDE_VOICE = vc.hideVoice ~= false
local ASK_PER_S = math.max(2, math.floor(num(vc.asksPerSecond, 8)))
local PERMS = cc.permissions or { "crystal_palace.staff", "crystal_palace.admin", "command.cp_go" }
local SECTORS = {}
for _, id in ipairs(cc.sectors or { "T2", "T2M", "T2S", "MT" }) do SECTORS[id] = true end

-- the cameras in station.lua's order (the same n as server/cctv.lua's), each with its body spot
local CAMS = {}
for i, c in ipairs((type(layout.cctv) == "table" and layout.cctv.cameras) or {}) do
    if type(c.x) == "number" and type(c.y) == "number" and type(c.z) == "number" then
        local b = type(c.body) == "table" and type(c.body.x) == "number" and c.body or nil
        CAMS[#CAMS + 1] = { n = #CAMS + 1, id = tostring(c.id or ("CAM" .. i)), name = tostring(c.name or c.id or i),
                            sector = c.sector, x = c.x, y = c.y, z = c.z,
                            body = b and { x = b.x, y = b.y, z = b.z, heading = num(b.heading, 0) } or nil }
    end
end

local function now() return GetGameTimer() end
local function dist(a, b)
    local dx, dy, dz = a.x - b.x, a.y - b.y, (a.z or 0) - (b.z or 0)
    return math.sqrt(dx * dx + dy * dy + dz * dz)
end
local function label(n) local c = CAMS[n] return c and ("%s %s"):format(c.id, c.name) or "?" end

local function nameOf(playerId)
    local ok, read = pcall(Open77.players.get, playerId)
    local n = ok and type(read) == "table" and type(read.name) == "string" and read.name or nil
    if not n or n == "" then return "#" .. tostring(playerId) end
    return (n:gsub("[%c]", ""))
end

-- ------------------------------------------------------------------ state
-- session: { n = the camera shown or asked for, home = where the body stood { x, y, z, heading }, at = "home" or the
--   camera n whose body spot it is at, phase = moving | showing | live | leaving, phaseAt, since, seq, want (a camera
--   asked for while moving), hidden, ghost, frozen, voice (what to put back), shown (cameras shown), how }
local sessions = {}
local lastCam = {}            -- playerId -> the camera they watched last (they start there next time)
local asks = {}               -- playerId -> { t0, n }: the game's requests this second (a flood is dropped)
local stats = { starts = 0, refused = 0, shown = 0, moves = 0, ends = 0, failures = 0 }
local endings = {}            -- the last 20 sessions' ends
local voiceNoted = false

local function send(id, msg)
    TriggerClientEvent("crystal_palace:cctv:view", id, msg)
end

-- the game is told once that the view is over (the way back and the end both close it)
local function closeView(id, s, why)
    if s.closed then return end
    s.closed = true
    send(id, { op = "close", why = why })
end

-- one of Open77's player levers: true, or false and why
local function lever(what, fn, ...)
    if type(fn) ~= "function" then return false, "this server has no " .. what end
    local ok, a, b = pcall(fn, ...)
    if not ok then return false, tostring(a) end
    if a == false or a == nil then return false, tostring(b or "refused") end
    return true
end

-- proximity voice: what the player had (the participant record's spelling is read once into the log)
local function voiceOf(id)
    local v = Open77.voice
    if type(v) ~= "table" or type(v.getParticipant) ~= "function" then return nil end
    local ok, p = pcall(v.getParticipant, id)
    if not ok or type(p) ~= "table" then return nil end
    if not voiceNoted then
        voiceNoted = true
        local keys = {}
        for k, val in pairs(p) do
            if type(val) == "table" and k == "proximity" then
                local sub = {}
                for k2, v2 in pairs(val) do sub[#sub + 1] = ("%s=%s"):format(tostring(k2), type(v2) == "table" and "{...}" or tostring(v2)) end
                table.sort(sub)
                keys[#keys + 1] = ("%s={%s}"):format(tostring(k), table.concat(sub, " "))
            else
                keys[#keys + 1] = ("%s=%s"):format(tostring(k), type(val) == "table" and "{...}" or tostring(val))
            end
        end
        table.sort(keys)
        log("cctv view: a voice participant reads %s", table.concat(keys, " "))
    end
    local px = type(p.proximity) == "table" and p.proximity or p
    local enabled = px.enabled
    if enabled == nil then enabled = px.proximityEnabled end
    if enabled == nil and type(p.proximity) == "boolean" then enabled = p.proximity end
    local distance = tonumber(px.distance or px.proximityDistance or px.reach)
    return { enabled = enabled ~= false, distance = distance }
end

local function hideBody(id, s)
    local notes = {}
    if not s.hidden then
        local ok, why = lever("players.setVisible", Open77.players.setVisible, id, false)
        s.hidden = ok
        if not ok then notes[#notes + 1] = "not hidden (" .. why .. ")" end
    end
    if not s.ghost then
        local ok, why = lever("players.setGhosted", Open77.players.setGhosted, id, true, { autoClear = false })
        s.ghost = ok
        if not ok then notes[#notes + 1] = "not ghosted (" .. why .. ")" end
    end
    if HIDE_VOICE and not s.voice then
        local before = voiceOf(id)
        local v = Open77.voice
        local ok, why = lever("voice.setProximity", type(v) == "table" and v.setProximity or nil, id, { enabled = false })
        if ok then s.voice = before or { enabled = true } else notes[#notes + 1] = "still in proximity voice (" .. why .. ")" end
    end
    return notes
end

local function showBody(id, s)
    local notes = {}
    if s.hidden then
        local ok, why = lever("players.setVisible", Open77.players.setVisible, id, true)
        if ok then s.hidden = false else notes[#notes + 1] = "visible again: " .. why end
    end
    if s.ghost then
        local ok, why = lever("players.setGhosted", Open77.players.setGhosted, id, false)
        if ok then s.ghost = false else notes[#notes + 1] = "solid again: " .. why end
    end
    if s.voice then
        local v = Open77.voice
        local opts = { enabled = s.voice.enabled ~= false }
        if s.voice.distance then opts.distance = s.voice.distance end
        local ok, why = lever("voice.setProximity", type(v) == "table" and v.setProximity or nil, id, opts)
        if ok then s.voice = nil else notes[#notes + 1] = "proximity voice back: " .. why end
    end
    return notes
end

local function freeze(id, s, on)
    if (s.frozen == true) == on then return true end
    local ok, why = lever("players.setFrozen", Open77.players.setFrozen, id, on)
    if ok then s.frozen = on end
    return ok, why
end

-- ------------------------------------------------------------------ ending
local function finish(id, s, why)
    if sessions[id] ~= s then return end
    sessions[id] = nil
    stats.ends = stats.ends + 1
    freeze(id, s, false)
    local notes = showBody(id, s)
    local secs = (now() - s.since) / 1000
    endings[#endings + 1] = ("player %d %s after %.0f s (%d camera(s)): %s"):format(id, nameOf(id), secs, s.shown, why)
    if #endings > 20 then table.remove(endings, 1) end
    log("cctv view: player %d (%s) left the CCTV view after %.0f s, %d camera(s) shown: %s%s", id, nameOf(id), secs, s.shown,
        why, #notes > 0 and (" -- " .. table.concat(notes, "; ")) or "")
    closeView(id, s, why)
end

-- the body is not moving: back where it stood (when it is away), then seen, solid, heard and free again
local function leaveNow(id, s, why)
    s.phase, s.phaseAt = "leaving", now()
    freeze(id, s, false)
    if s.at == "home" then
        finish(id, s, why)
        return
    end
    local ok, refused = CrystalPalace.travel(id, { pos = s.home, bucket = s.home.bucket or cfg.bucket, label = "back from the CCTV" },
        "cctv view: " .. why, function(placed, reason)
            if sessions[id] ~= s then return end
            if not placed then
                stats.failures = stats.failures + 1
                log("cctv view: player %d: the way back from %s FAILED (%s) -- seen, solid and free where they are",
                    id, type(s.at) == "number" and ("the spot of " .. label(s.at)) or "the camera", tostring(reason))
                notify(id, "error", "The CCTV could not bring you back to the dome; you are by the camera. Take a lift up.", 9000)
            else
                s.at = "home"
            end
            finish(id, s, why .. (placed and "" or " (the way back failed)"))
        end, { settleMs = 15000 })
    if not ok then
        stats.failures = stats.failures + 1
        log("cctv view: player %d: the way back was refused at once (%s)", id, tostring(refused))
        notify(id, "error", "The CCTV could not bring you back to the dome; you are by the camera. Take a lift up.", 9000)
        finish(id, s, why .. " (the way back refused: " .. tostring(refused) .. ")")
    end
end

local function stop(id, why)
    local s = sessions[id]
    if not s then return false end
    if s.phase == "leaving" or s.stopWhy then return true end
    s.seq = s.seq + 1
    closeView(id, s, why)
    if s.phase == "moving" then
        s.stopWhy = why          -- the move in flight lands first; the way back starts from there
        return true
    end
    leaveNow(id, s, why)
    return true
end

-- ------------------------------------------------------------------ showing a camera
local goTo

local function shown(id, s, n)
    s.n = n
    lastCam[id] = n
    freeze(id, s, true)
    s.phase, s.phaseAt = "showing", now()
    s.seq = s.seq + 1
    send(id, { op = "show", n = n, of = #CAMS, seq = s.seq, away = s.at ~= "home" })
end

goTo = function(id, s, n)
    local c = CAMS[n]
    if not c then return false, "no such camera" end
    local fromHome = dist(s.home, c)
    local target = fromHome <= LOCAL_M and "home" or n
    if target ~= "home" and not c.body then
        return false, ("%s is %.0f m away and has no body spot"):format(c.id, fromHome)
    end
    if s.at == target then
        shown(id, s, n)
        return true
    end
    s.n = n
    s.phase, s.phaseAt = "moving", now()
    s.seq = s.seq + 1
    send(id, { op = "moving", n = n, of = #CAMS, seq = s.seq })
    freeze(id, s, false)
    local notes = {}
    if target ~= "home" then notes = hideBody(id, s) end
    local spot = target == "home" and s.home or c.body
    local fromWhere = s.at == "home" and "where they stood" or ("the spot of " .. label(s.at))
    local t0 = now()
    stats.moves = stats.moves + 1
    local mySeq = s.seq
    local ok, refused = CrystalPalace.travel(id, {
        pos = { x = spot.x, y = spot.y, z = spot.z, heading = spot.heading or 0 },
        bucket = (target == "home" and s.home.bucket) or cfg.bucket,
        label = target == "home" and "back for the CCTV" or ("the CCTV's " .. c.id),
    }, "cctv view", function(placed, reason)
        if sessions[id] ~= s or s.phase ~= "moving" then return end
        if placed then s.at = target end
        if s.stopWhy then        -- they left while the body moved: now that it has landed, the way back
            log("cctv view: player %d's body %s %s after %.1f s; they had left: on the way back", id,
                placed and "reached" or ("did not reach (" .. tostring(reason) .. ")"),
                target == "home" and "where they stood" or ("the spot of " .. label(n)), (now() - t0) / 1000)
            leaveNow(id, s, s.stopWhy)
            return
        end
        if s.seq ~= mySeq then return end
        if not placed then
            stats.failures = stats.failures + 1
            log("cctv view: player %d: the body's move from %s to %s FAILED after %.1f s (%s)", id, fromWhere,
                target == "home" and "where they stood" or ("the spot of " .. label(n)), (now() - t0) / 1000, tostring(reason))
            notify(id, "error", "The CCTV could not reach " .. c.name .. ".", 6000)
            s.stopWhy = "the move to " .. c.id .. " failed (" .. tostring(reason) .. ")"
            closeView(id, s, s.stopWhy)
            leaveNow(id, s, s.stopWhy)
            return
        end
        if target == "home" then
            local back = showBody(id, s)
            if #back > 0 then log("cctv view: player %d back home: %s", id, table.concat(back, "; ")) end
        end
        log("cctv view: player %d's body moved from %s to %s in %.1f s (%s)%s", id, fromWhere,
            target == "home" and "where they stood" or ("the spot of " .. label(n)), (now() - t0) / 1000,
            tostring(type(placed) == "table" and placed.state or "?"),
            #notes > 0 and (" -- " .. table.concat(notes, "; ")) or "")
        if s.want and s.want ~= n then
            local w = s.want
            s.want = nil
            goTo(id, s, w)
            return
        end
        s.want = nil
        shown(id, s, n)
    end, { settleMs = 12000 })
    if not ok then
        stats.failures = stats.failures + 1
        log("cctv view: player %d: the move to %s was refused at once (%s)", id, label(n), tostring(refused))
        local why = "the move to " .. c.id .. " was refused (" .. tostring(refused) .. ")"
        closeView(id, s, why)
        leaveNow(id, s, why)
        return false, tostring(refused)
    end
    return true
end

-- ------------------------------------------------------------------ starting
local function findCam(arg)
    if arg == nil then return nil end
    local k = tonumber(arg)
    if k and CAMS[k] then return k end
    local a = tostring(arg):lower()
    for n, c in ipairs(CAMS) do if c.id:lower() == a then return n end end
    for n, c in ipairs(CAMS) do if c.name:lower():find(a, 1, true) then return n end end
    return nil
end

local function inDome(id)
    local pos = Open77.players.position(id)
    if not pos then return nil end
    local _, sector = CrystalPalace.describe(pos)
    return sector and SECTORS[sector.id] and sector.id or nil
end

local function refuse(id, how, why, text)
    stats.refused = stats.refused + 1
    log("cctv view: player %d (%s) asked for the CCTV view (%s): refused -- %s", id, nameOf(id), how, why)
    notify(id, "error", text, 6000)
    return false, why
end

local function start(id, camArg, how)
    if not ENABLED then return refuse(id, how, "config.cctv.view.enabled is off", "The CCTV view is switched off.") end
    if #CAMS == 0 then return refuse(id, how, "no cameras in the station list", "There are no cameras.") end
    if sessions[id] then return false, "already watching" end
    local operator = CrystalPalace.permitted(id, { "command." .. COMMAND })
    local sector = inDome(id)
    local staff, why = false, nil
    if not operator then
        if not sector then
            return refuse(id, how, "not in the dome", "The CCTV is watched from the Head Admin Dome's monitoring office "
                .. "or the maintenance level's security office.")
        end
        staff, why = CrystalPalace.permitted(id, PERMS)
        if not staff then return refuse(id, how, "not staff", "The CCTV is for palace staff.") end
    end
    local read = Open77.players.get(id)
    if type(read) ~= "table" or type(read.position) ~= "table" then
        return refuse(id, how, "no position for this player yet", "The CCTV is not ready for you yet; try again in a moment.")
    end
    local n = findCam(camArg) or lastCam[id] or 1
    local p = read.position
    local s = { n = n, home = { x = p.x, y = p.y, z = p.z, heading = num(read.heading or read.yaw, 0), bucket = read.bucket },
                at = "home", phase = "starting", phaseAt = now(), since = now(), seq = 0, shown = 0, how = how }
    sessions[id] = s
    stats.starts = stats.starts + 1
    log("cctv view: player %d (%s) starts the CCTV view (%s) at %s, %s, %s: %s first (%.0f m away: %s)", id, nameOf(id), how,
        CrystalPalace.fmtPos(p), sector and ("in " .. sector) or "outside the dome",
        operator and "operator" or ("staff: " .. tostring(why)), label(n), dist(s.home, CAMS[n]),
        dist(s.home, CAMS[n]) <= LOCAL_M and "watched from where they stand" or "the body goes to its spot")
    send(id, { op = "open", n = n, of = #CAMS })
    local ok, err = goTo(id, s, n)
    if not ok and sessions[id] == s then
        sessions[id] = nil
        closeView(id, s, tostring(err))
        return refuse(id, how, tostring(err), "The CCTV could not show " .. CAMS[n].name .. ".")
    end
    return true
end

-- the next or the previous camera, or one by name, while watching (one asked for while the body moves: after it)
local function switch(id, where)
    local s = sessions[id]
    if not s or s.phase == "leaving" then return false, "not watching" end
    local n
    if where == "next" or where == "prev" then
        local base = s.want or s.n
        n = (base + (where == "next" and 0 or -2)) % #CAMS + 1
    else
        n = findCam(where)
        if not n then return false, "no such camera" end
    end
    if s.phase == "moving" or s.phase == "starting" then
        s.want = n
        return true
    end
    return goTo(id, s, n)
end

-- ------------------------------------------------------------------ the game's side
RegisterNetEvent("crystal_palace:cctv:ask", function(op, arg)
    local id = tonumber(source)
    if not id or id <= 0 then return end
    local t = now()
    local a = asks[id]
    if not a or t - a.t0 > 1000 then a = { t0 = t, n = 0 } asks[id] = a end
    a.n = a.n + 1
    if a.n > ASK_PER_S then return end
    op = tostring(op or "")
    if op == "start" then
        start(id, arg, "the CCTV screens' key")
    elseif op == "next" or op == "prev" then
        switch(id, op)
    elseif op == "goto" then
        switch(id, arg)
    elseif op == "leave" then
        stop(id, "they left (" .. (type(arg) == "string" and arg:sub(1, 40) or "key") .. ")")
    end
end)

-- the game answers each "show": its camera up (ok), or why not (the camera refused, released, taken by another resource)
RegisterNetEvent("crystal_palace:cctv:shown", function(seq, ok, reason, info)
    local id = tonumber(source)
    local s = id and sessions[id]
    if not s then return end
    reason = tostring(reason or ""):gsub("[%c]", ""):sub(1, 120)
    if ok == "lost" then
        -- the scripted camera was taken away (a death, another resource, the world unloading)
        stop(id, "their game lost the camera (" .. reason .. ")")
        return
    end
    if tonumber(seq) ~= s.seq or s.phase ~= "showing" then return end
    if ok == true then
        s.phase, s.phaseAt = "live", now()
        s.shown = s.shown + 1
        stats.shown = stats.shown + 1
        log("cctv view: player %d watches %s (%s)%s", id, label(s.n),
            s.at == "home" and "from where they stand" or "their body at its spot", type(info) == "string" and
            (" -- " .. info:gsub("[%c]", ""):sub(1, 120)) or "")
        if s.want and s.want ~= s.n then
            local w = s.want
            s.want = nil
            goTo(id, s, w)
        end
    else
        stats.failures = stats.failures + 1
        notify(id, "error", "Your game could not show the camera (" .. reason .. ").", 8000)
        stop(id, "their game could not show " .. label(s.n) .. " (" .. reason .. ")")
    end
end)

-- ------------------------------------------------------------------ for the other parts of the palace
--- r28b.2: the player is in the CCTV view
function CrystalPalace.cctvViewing(playerId) return sessions[tonumber(playerId) or -1] ~= nil end
--- r28b.2: the player's body is away from where they stood (at a camera's spot, or moving): the guards, the hotel and
--- the sector reports leave it alone
function CrystalPalace.cctvAway(playerId)
    local s = sessions[tonumber(playerId) or -1]
    return s ~= nil and (s.at ~= "home" or s.phase == "moving")
end

function CrystalPalace.cctvViewStatus()
    local parts = {}
    for id, s in pairs(sessions) do
        parts[#parts + 1] = ("player %d %s %s (%s, %s for %.0f s, %.0f s in all)"):format(id, nameOf(id), label(s.n),
            s.at == "home" and "body where it stood" or "body at the camera's spot", s.phase, (now() - s.phaseAt) / 1000,
            (now() - s.since) / 1000)
    end
    table.sort(parts)
    log("cctv view: %s, %d camera(s) (%d with a body spot), local within %.0f m; %d watching%s; %d start(s), %d refused, "
        .. "%d camera(s) shown, %d body move(s), %d failure(s), %d end(s)", ENABLED and "on" or "OFF", #CAMS,
        (function() local k = 0 for _, c in ipairs(CAMS) do if c.body then k = k + 1 end end return k end)(), LOCAL_M,
        #parts, #parts > 0 and (": " .. table.concat(parts, "; ")) or "", stats.starts, stats.refused, stats.shown,
        stats.moves, stats.failures, stats.ends)
    for _, e in ipairs(endings) do log("cctv view:   ended: %s", e) end
end

--- /cp_cctv watch [camera | next | prev | off], /cp_cctv leave (server/cctv.lua hands these here)
function CrystalPalace.cctvViewCommand(src, args)
    src = tonumber(src) or 0
    local sub = tostring(args and args[1] or ""):lower()
    local arg = args and args[2] and tostring(args[2]) or nil
    if src == 0 then
        CrystalPalace.cctvViewStatus()
        return
    end
    if sub == "leave" or (sub == "watch" and arg and arg:lower() == "off") then
        if not stop(src, "they typed /" .. COMMAND .. " " .. sub) then notify(src, "info", "You are not watching the CCTV.", 4000) end
        return
    end
    if sessions[src] then
        if not arg then notify(src, "info", "Watching " .. CAMS[sessions[src].n].name .. ". Arrows: camera, E or Backspace: leave.", 5000) return end
        local ok, why = switch(src, arg:lower() == "prev" and "prev" or (arg:lower() == "next" and "next" or arg))
        if not ok then notify(src, "error", "No camera " .. arg .. " (/" .. COMMAND .. " list).", 5000) end
        log("cctv view: player %d typed /%s watch %s: %s", src, COMMAND, arg, ok and "ok" or tostring(why))
        return
    end
    start(src, arg, "/" .. COMMAND .. " watch")
end

-- ------------------------------------------------------------------ the safety net
CreateThread(function()
    Wait(2000)
    local spots = 0
    for _, c in ipairs(CAMS) do if c.body then spots = spots + 1 end end
    log("cctv view: %s -- %d camera(s), %d with a body spot; a camera within %.0f m is watched from where the player stands; "
        .. "staff in %s or operators anywhere; E at the CCTV screens or /%s watch [camera]", ENABLED and "on" or
        "OFF (config.cctv.view.enabled)", #CAMS, spots, LOCAL_M, table.concat(cc.sectors or { "T2", "T2M", "T2S", "MT" }, "/"), COMMAND)
    while true do
        Wait(1000)
        local t = now()
        for id, s in pairs(sessions) do
            local read = Open77.players.get(id)
            if type(read) ~= "table" then
                sessions[id] = nil
                log("cctv view: player %d is gone: their CCTV view ends with them", id)
            elseif s.phase == "moving" and t - s.phaseAt > MOVE_TIMEOUT_MS then
                -- the platform's move never answered: let the body go where it is (seen, solid, free)
                log("cctv view: player %d: the body's move has not landed in %.0f s -- letting it go where it is", id,
                    (t - s.phaseAt) / 1000)
                notify(id, "error", "The CCTV lost track of you; you are free where you stand.", 8000)
                finish(id, s, s.stopWhy or "the move did not land")
            elseif s.phase == "showing" and t - s.phaseAt > SHOW_TIMEOUT_MS then
                stop(id, ("their game did not show %s within %.0f s"):format(label(s.n), SHOW_TIMEOUT_MS / 1000))
            elseif s.phase == "leaving" and t - s.phaseAt > MOVE_TIMEOUT_MS + 10000 then
                finish(id, s, "the way back did not end")
            elseif t - s.since > MAX_MS and s.phase == "live" then
                notify(id, "info", "The CCTV view ends after an hour.", 6000)
                stop(id, ("the hour is up (%.0f min)"):format(MAX_MS / 60000))
            end
        end
    end
end)

AddEventHandler("playerDropped", function()
    local id = tonumber(source)
    if not id then return end
    asks[id], lastCam[id] = nil, nil
    local s = sessions[id]
    if s then
        sessions[id] = nil
        log("cctv view: player %d dropped while watching %s (%s) after %.0f s", id, label(s.n), s.phase, (now() - s.since) / 1000)
    end
end)

AddEventHandler("onResourceStop", function(name)
    if name ~= GetCurrentResourceName() then return end
    for id, s in pairs(sessions) do
        -- Open77 gives back visibility, solidity and movement as this resource stops; the body is put back where it stood
        local notes = {}
        if s.voice then
            local v = Open77.voice
            local opts = { enabled = s.voice.enabled ~= false }
            if s.voice.distance then opts.distance = s.voice.distance end
            local ok, why = lever("voice.setProximity", type(v) == "table" and v.setProximity or nil, id, opts)
            if not ok then notes[#notes + 1] = "proximity voice: " .. why end
        end
        if s.at ~= "home" then
            local ok, why = pcall(Open77.players.teleport, id, { x = s.home.x, y = s.home.y, z = s.home.z },
                { heading = s.home.heading, fade = false })
            if not ok then notes[#notes + 1] = "the way back: " .. tostring(why) end
        end
        closeView(id, s, "the palace stopped")
        log("cctv view: the palace stops while player %d watches %s: the body %s%s", id, label(s.n),
            s.at == "home" and "stays where it stood" or "is sent back where it stood",
            #notes > 0 and (" -- " .. table.concat(notes, "; ")) or "")
    end
    sessions = {}
end)
