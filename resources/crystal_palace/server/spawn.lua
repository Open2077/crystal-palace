-- Crystal Palace (server): where everyone starts.
--
-- config.spawn.onJoin: every player who joins the server is placed at config.spawn.point ("Here": r26b, the NCX ship's
-- cabin at the Sky Port) once their game is up -- the platform's readiness gate has opened for them -- in the station's
-- bucket when the point is on the station.
--
-- Other resources place joiners too, and the platform only moves a player who is ALIVE (Open77.players.teleport
-- refuses any other life phase with player_not_alive). A character resource such as opx_infinity puts a returning
-- character back where it left the moment the gate opens, by a scripted kill and a respawn: the player is dead, then
-- respawning, then recovering (the client acknowledges the recovery; on a slow first load that took 17 s), and only
-- then alive. r11 tried to move players during that recovery, ran out of tries and left them where the other
-- resource had put them. So:
--   1. a join waits until the player is alive, the gate is open and they have stood still for settleMs -- whatever
--      another resource does first (a teleport, or a kill and a respawn) lands before the move -- and never earlier
--      than afterGateMs after the gate opened (a placement that starts at the gate starts within moments of it);
--   2. it moves them (with a fade, into the station's bucket). A move that fails goes back to step 1 and is tried
--      again once they are alive and still (retries times);
--   3. for guardMs afterwards a player moved off the station, or further than jumpM, by anything that is not
--      crystal_palace (its own moves are counted) is put back; and until placementWatchMs after the gate a scripted
--      placement by another resource (a kill whose weapon names a placement: config.spawn.placementKills -- a new
--      character's spawn menu places it minutes later) is undone once it has landed. A real death, an admin move or
--      the player's own /shuttle is left alone. Up to maxReplace put-backs, each logged with what moved them.
-- A player whose onPlayerReady never reaches this resource is taken once they have been ready and alive for
-- fallbackMs (players already on the server when this resource starts are left alone).
-- Every join is logged step by step with timings and life phases -- and every line also goes to that player's own
-- game log (config.spawn.mirrorToPlayer), so a join can be read from the player's side too. cp_status lists the last
-- 30 joins; /cp_spawn [id] places a player now.
local cfg = CrystalPalace.config
local spc = cfg.spawn or {}
local log, notify, fmtPos = CrystalPalace.log, CrystalPalace.notify, CrystalPalace.fmtPos

local function num(v, default) return tonumber(v) or default end
local SETTLE_MS = num(spc.settleMs, 1500)
local AFTER_GATE_MS = num(spc.afterGateMs, 2500)
local WAIT_MAX_MS = num(spc.waitMaxMs, 180000)
local RETRY_MS, RETRIES = num(spc.retryMs, 2000), num(spc.retries, 8)
local GUARD_MS = num(spc.guardMs, 10000)
local WATCH_MS = num(spc.placementWatchMs, 600000)
local JUMP_M, MAX_REPLACE = num(spc.jumpM, 60.0), num(spc.maxReplace, 3)
local FALLBACK_MS = num(spc.fallbackMs, 15000)
local PROGRESS_MS = 15000
local MIRROR = spc.mirrorToPlayer ~= false
local PLACEMENT_KILLS = type(spc.placementKills) == "table" and spc.placementKills
    or { "placement", "join_spawn", "playerstate:restore" }

-- the point, its bucket and what the station calls the place
local point, bucket, label, place, problem
do
    local p = type(spc.point) == "table" and spc.point or {}
    point = { x = tonumber(p.x), y = tonumber(p.y), z = tonumber(p.z), heading = tonumber(p.heading) or 0.0 }
    label = tostring(p.label or p.name or "the spawn point")
    if not (point.x and point.y and point.z) then
        problem = "config.spawn.point has no x, y, z"
    else
        local onStation = CrystalPalace.onStation(point)
        bucket = onStation and cfg.bucket or num(spc.bucket, 0)
        place = (CrystalPalace.describe(point))
    end
end
local enabled = spc.onJoin == true and problem == nil

-- r28 (0.20.0): the Sky Port has three docks round the station's axis (layout.skyport). With config.spawn.docks the
-- joiners take turns between the same spot in each dock's cabin: the point turned about the axis with the dock (only
-- for a point at the Sky Port: within 120 m of the axis, 10 m of the deck's floor). Dock 1's spot is the point itself.
local SPOTS = {}
do
    if point.x then
        SPOTS[1] = { point = point, label = label, dock = 1, place = place }
        local sp = CrystalPalace.layout.skyport
        local c = type(sp) == "table" and sp.centre or nil
        local atPort = c and math.sqrt((point.x - c.x) ^ 2 + (point.y - c.y) ^ 2) <= 120
            and math.abs(point.z - (tonumber(sp.floor) or point.z)) <= 10
        if spc.docks ~= false and atPort and bucket == cfg.bucket then
            for _, d in ipairs(sp.docks or {}) do
                local rot = tonumber(d.rot) or 0
                if d.n ~= 1 and rot % 360 ~= 0 then
                    local a = math.rad(rot)
                    local dx, dy = point.x - c.x, point.y - c.y
                    local pt = { x = c.x + dx * math.cos(a) - dy * math.sin(a), y = c.y + dx * math.sin(a) + dy * math.cos(a),
                                 z = point.z, heading = (point.heading + rot) % 360 }
                    -- the same name (the owner's): the log's sector (SHB, SHC) says which dock
                    SPOTS[#SPOTS + 1] = { dock = d.n, label = label, point = pt, place = (CrystalPalace.describe(pt)) }
                end
            end
        end
    end
end
local nextSpot = 0
--- the next dock's spot (they take turns)
local function takeSpot()
    if #SPOTS == 0 then return nil end
    nextSpot = nextSpot % #SPOTS + 1
    return SPOTS[nextSpot]
end
CrystalPalace.spawnSpots = SPOTS            -- for the tests

local joins = {}     -- playerId -> the join in progress
local gen = {}       -- playerId -> generation: a newer join (or a disconnect) ends an older one's thread
local recent = {}    -- the last 30 joins, newest last
local taken = {}     -- playerId -> session (or true) of the connection a join was started for
local known = {}     -- playerId -> session (or true) of a connection this resource will not take (there at start)
local firstSeen = {} -- playerId -> { session, at, readySince } for the fallback
local lastDeath = {} -- playerId -> { revision, cause, weapon, killer } of the last death, as the platform announced it
local lifeEvents = false   -- the platform's own life record events (open77:playerLifeStateChanged) reach this resource

local function now() return GetGameTimer() end
local function secs(ms) return ms / 1000 end

-- A log line for a join: the server log, and the player's own game log.
local function jlog(id, fmt, ...)
    local line = fmt:format(...)
    log("%s", line)
    if MIRROR and id then
        pcall(TriggerClientEvent, "crystal_palace:joinlog", id, line)
    end
end

--- The life snapshot and its phase: "alive", "dead", "respawnpending", "revivepending", "recovering", "none" (no life
--- record yet: the continue screen) or "?" (this server cannot say -- then the platform's own refusal decides).
local function lifeOf(id)
    if type(Open77.players.getLifeState) ~= "function" then return nil, "?" end
    local ok, life = pcall(Open77.players.getLifeState, id)
    if not ok then return nil, "?" end
    if type(life) ~= "table" then return nil, "none" end
    return life, tostring(life.phase or "?")
end

local function sessionOf(id)
    if type(Open77.ready) ~= "table" or type(Open77.ready.status) ~= "function" then return true end
    local ok, st = pcall(Open77.ready.status, id)
    if ok and type(st) == "table" and st.session ~= nil then return st.session end
    return true
end

local function gateOpen(id)
    if type(Open77.ready) ~= "table" or type(Open77.ready.isReady) ~= "function" then return true end
    local ok, yes = pcall(Open77.ready.isReady, id)
    return (not ok) or yes == true
end

--- Whether the life snapshot's last death was another resource placing the player (a scripted kill whose weapon
--- names a placement: opx_infinity:placement, freeroam:join_spawn, playerstate:restore...).
local function placementKill(life)
    if type(life) ~= "table" or tostring(life.cause) ~= "script" then return false end
    local weapon = tostring(life.weapon or ""):lower()
    if weapon:find("crystal_palace", 1, true) then return false end
    for _, pattern in ipairs(PLACEMENT_KILLS) do
        if weapon:find(tostring(pattern):lower(), 1, true) then return true end
    end
    return false
end

local function deathNote(life)
    if type(life) ~= "table" then return "" end
    return (" (last death: cause %s, weapon %s)"):format(tostring(life.cause or "?"), tostring(life.weapon or "?"))
end

local function bucketOf(id)
    if type(Open77.routingBuckets) ~= "table" or type(Open77.routingBuckets.getPlayer) ~= "function" then return nil end
    local ok, b = pcall(Open77.routingBuckets.getPlayer, id)
    return ok and b or nil
end

local function current(j) return joins[j.id] == j and gen[j.id] == j.gen end

local function finish(j, outcome)
    if not current(j) then return end
    joins[j.id] = nil
    local entry = { player = j.id, outcome = outcome, seconds = secs(now() - j.started), replaced = j.replaced,
        detail = j.detail, from = j.from }
    recent[#recent + 1] = entry
    if #recent > 30 then table.remove(recent, 1) end
    jlog(j.id, "join: player %d: %s, %.1f s after the gate opened (put back %d time%s)", j.id, outcome, entry.seconds,
        j.replaced, j.replaced == 1 and "" or "s")
    if outcome:find("^FAILED") then
        notify(j.id, "error", "Could not take you to the Crystal Palace (" .. outcome:gsub("^FAILED: ", "") ..
            "). Staff: /cp_spawn " .. j.id, 12000)
    end
end

--- Wait until the player can be moved: still connected, the gate open, alive, standing still for SETTLE_MS, and not
--- before notBefore. Logs every life phase change (with the death that started it) and a progress line every 15 s.
--- Returns true, or false and why. Runs inside a thread.
local function waitPlaceable(j, notBefore, what)
    local t0 = now()
    local lastPos, stillSince = nil, nil
    local lastPhase, lastRev, lastProgress = nil, nil, t0
    local moved = 0
    while true do
        if not current(j) then return false, "superseded" end
        if not Open77.players.get(j.id) then return false, "left the server" end
        local life, phase = lifeOf(j.id)
        if phase ~= lastPhase or (life and life.revision ~= lastRev) then
            if lastPhase ~= nil and phase ~= lastPhase then
                jlog(j.id, "join: player %d: life %s -> %s (seen while waiting)", j.id, lastPhase, phase)
            end
            lastPhase, lastRev = phase, life and life.revision
        end
        local pos = Open77.players.position(j.id)
        local alive = phase == "alive" or phase == "?"
        local open = gateOpen(j.id)
        local jumped = pos and lastPos and CrystalPalace.distance(pos, lastPos) > 2.0
        if jumped then moved = moved + 1 end
        if pos and alive and open and lastPos and not jumped then
            stillSince = stillSince or now()
            if now() - stillSince >= SETTLE_MS and now() >= notBefore then
                if moved > 0 then
                    jlog(j.id, "join: player %d was moved %d time%s by something else while waiting, now at %s (%s)",
                        j.id, moved, moved == 1 and "" or "s", fmtPos(pos), tostring((CrystalPalace.describe(pos))))
                end
                return true
            end
        else
            stillSince = nil
        end
        if now() - lastProgress >= PROGRESS_MS then
            lastProgress = now()
            jlog(j.id, "join: player %d: still waiting before %s: life %s, gate %s, %s, %.0f s so far", j.id, what,
                phase, open and "open" or "closed", pos and ("at " .. fmtPos(pos)) or "no position yet", secs(now() - t0))
        end
        if now() - t0 > WAIT_MAX_MS then
            return false, ("not alive and still within %.0f s (life %s, gate %s, %s)"):format(secs(WAIT_MAX_MS), phase,
                open and "open" or "closed", pos and fmtPos(pos) or "no position"), phase
        end
        lastPos = pos or lastPos
        Wait(250)
    end
end

local watchAfter   -- forward

--- Place j's player at the point: wait until they can be moved, move them, and on a failure wait and try again.
--- onPlaced(placed, already) runs when they are there.
local function placeAt(j, why, onPlaced)
    local point, label = j.spot and j.spot.point or point, j.spot and j.spot.label or label   -- r28: this join's dock
    j.placing = why        -- 0.23.1: until they are placed, the left-behind sweep (server/main.lua) leaves them to it
    CreateThread(function()
        local tries = 0
        while true do
            local ok, whyNot, phase = waitPlaceable(j, j.notBefore or 0, why == "join spawn" and "the spawn" or "putting them back")
            if not ok then
                if whyNot == "left the server" then
                    finish(j, "left the server before the spawn")
                elseif phase == "dead" or phase == "respawnpending" or phase == "revivepending" then
                    -- down (a downed character restored at the join, a death): the death and revive rules own them
                    finish(j, "not placed: " .. whyNot .. " -- left to whatever revives them")
                elseif whyNot ~= "superseded" then
                    finish(j, "FAILED: " .. whyNot)
                end
                return
            end
            local here = Open77.players.position(j.id)
            -- r28: already standing at any dock's spot in the bucket counts
            local standing = nil
            for _, sp_ in ipairs(SPOTS) do
                if here and CrystalPalace.distance(here, sp_.point) < 3.0 then standing = sp_ break end
            end
            if not standing and here and CrystalPalace.distance(here, point) < 3.0 then standing = j.spot end
            if standing and bucketOf(j.id) == bucket then
                if standing ~= j.spot then j.spot = standing end
                jlog(j.id, "join: player %d already stands at %s in bucket %s", j.id, standing and standing.label or label,
                    tostring(bucket))
                onPlaced(here, true)
                return
            end
            tries = tries + 1
            local life = lifeOf(j.id)
            jlog(j.id, "join: player %d: moving them to %s (%s) from %s, try %d/%d, %.1f s after the gate opened (life %s)",
                j.id, label, fmtPos(point), fmtPos(here), tries, RETRIES, secs(now() - j.started),
                type(life) == "table" and tostring(life.phase) or "?")
            local done, placed, failure = false, nil, nil
            local started, reason = CrystalPalace.travel(j.id, { pos = point, bucket = bucket, label = label }, why,
                function(pl, fa) done, placed, failure = true, pl, fa end)
            if not started then done, failure = true, reason end
            while not done do
                Wait(100)
                if not current(j) then return end
            end
            if placed then onPlaced(placed, false) return end
            if tries >= RETRIES then
                finish(j, ("FAILED: not moved to %s after %d tries (last: %s)"):format(label, tries, tostring(failure)))
                return
            end
            jlog(j.id, "join: player %d: the move to %s did not happen (%s): trying again once they are alive and " ..
                "still (%d/%d)", j.id, label, tostring(failure), tries, RETRIES)
            j.notBefore = now() + RETRY_MS
        end
    end)
end

local function placed(j)
    return function(at, already)
        local label, place = j.spot and j.spot.label or label, j.spot and j.spot.place or place
        j.placedAt = now()
        j.placing = nil
        if not already then
            jlog(j.id, "join: player %d placed at %s (%s, %s) %.1f s after the gate opened", j.id, label, fmtPos(at),
                tostring(place), secs(now() - j.started))
        end
        if not j.welcomed and spc.welcome then
            j.welcomed = true
            notify(j.id, "info", spc.welcome, 9000)
        end
        watchAfter(j)
    end
end

-- After a placement: put the player back when something else moves them away -- a teleport during guardMs, a
-- placement kill until placementWatchMs after the gate.
watchAfter = function(j)
    local label = j.spot and j.spot.label or label
    j.mark = CrystalPalace.movesOf(j.id)
    local life0 = lifeOf(j.id)
    local rev = type(life0) == "table" and tonumber(life0.revision) or nil
    local last = Open77.players.position(j.id)
    local pendingSince = nil
    CreateThread(function()
        while true do
            Wait(1000)
            if not current(j) then return end
            if not Open77.players.get(j.id) then finish(j, "left the server after the spawn") return end
            local t = now()
            local guarding = t - j.placedAt < GUARD_MS
            local watching = t - j.started < WATCH_MS
            if not guarding and not watching then finish(j, "placed at " .. label) return end
            if CrystalPalace.movesOf(j.id) ~= j.mark then
                finish(j, "placed at " .. label .. " (then moved on by crystal_palace itself)")
                return
            end
            local life, phase = lifeOf(j.id)
            local newRev = type(life) == "table" and tonumber(life.revision) or nil
            local pos = Open77.players.position(j.id)
            local cause = nil
            if rev ~= nil and newRev ~= nil and newRev ~= rev then
                -- a life transition since the placement: the death that started it decides. The platform announces
                -- each death with its cause and weapon (the snapshot read now may have moved on -- a respawn clears
                -- them), and the announcement can trail the snapshot by a tick: give it a moment.
                local d = lastDeath[j.id]
                local seen = d and tonumber(d.revision) and tonumber(d.revision) > rev and d or nil
                if seen then
                    rev, pendingSince = newRev, nil
                    if placementKill(seen) then
                        cause = "placed by another resource" .. deathNote(seen)
                    else
                        finish(j, ("placed at %s; then life %s%s -- not a placement, left alone"):format(label, phase,
                            deathNote(seen)))
                        return
                    end
                else
                    pendingSince = pendingSince or now()
                    if now() - pendingSince >= 3000 then
                        rev, pendingSince = newRev, nil
                        if phase ~= "alive" then
                            if placementKill(life) then
                                cause = "placed by another resource" .. deathNote(life)
                            else
                                finish(j, ("placed at %s; then life %s%s -- not a placement, left alone"):format(label,
                                    phase, deathNote(life)))
                                return
                            end
                        end
                    end
                end
            else
                pendingSince = nil
            end
            if not cause and guarding and pos and (phase == "alive" or phase == "?") then
                local off = not CrystalPalace.onStation(pos)
                local jump = last and CrystalPalace.distance(pos, last) or 0
                if off or jump > JUMP_M then
                    cause = off and "moved off the station" or ("moved %.0f m in a second"):format(jump)
                end
            end
            if cause then
                if j.replaced < MAX_REPLACE then
                    j.replaced = j.replaced + 1
                    jlog(j.id, "join: player %d %s, now at %s (%s, bucket %s) %.1f s after the spawn -- not by crystal_palace: " ..
                        "another resource places joiners too. Putting them back once it has landed (%d/%d)", j.id, cause,
                        fmtPos(pos), tostring((CrystalPalace.describe(pos))), tostring(bucketOf(j.id)),
                        secs(t - j.placedAt), j.replaced, MAX_REPLACE)
                    j.notBefore = now()
                    placeAt(j, "join spawn (put back)", placed(j))
                else
                    jlog(j.id, "join: player %d %s AGAIN, now at %s (%s) -- gave up after %d put-backs: switch off the " ..
                        "other resource's join placement (or set config.spawn.onJoin = false)", j.id, cause, fmtPos(pos),
                        tostring((CrystalPalace.describe(pos))), MAX_REPLACE)
                    finish(j, "moved away by another resource")
                end
                return
            end
            if pos then last = pos end
        end
    end)
end

local function startJoin(id, detail, how)
    gen[id] = (gen[id] or 0) + 1
    local session = sessionOf(id)
    taken[id] = session
    local j = { id = id, gen = gen[id], started = now(), detail = detail and tostring(detail) or "", replaced = 0,
                spot = takeSpot() }
    j.notBefore = j.started + AFTER_GATE_MS
    joins[id] = j
    CreateThread(function()
        local life, phase = lifeOf(id)
        local pos = Open77.players.position(id)
        j.from = pos and fmtPos(pos) or "?"
        jlog(id, "join: player %d's gate opened (%s)%s; now at %s (%s, bucket %s), life %s%s", id,
            j.detail ~= "" and j.detail or "no detail", how and (" -- " .. how) or "", pos and fmtPos(pos) or "no position yet",
            pos and tostring((CrystalPalace.describe(pos))) or "-", tostring(bucketOf(id)), phase,
            phase ~= "alive" and deathNote(life) or "")
        placeAt(j, "join spawn", placed(j))
    end)
    return j
end

--- 0.23.1: what the join spawn is doing with this player now ("join spawn", "join spawn (put back)"), or nil: while it
--- is placing them -- waiting until they are alive and still, or moving them -- the left-behind sweep leaves them alone.
function CrystalPalace.joinPlacing(playerId)
    local j = joins[tonumber(playerId) or -1]
    return j ~= nil and current(j) and j.placing or nil
end

--- Called by server/main.lua's onPlayerReady. True when the join spawn takes this player (then nothing else runs).
function CrystalPalace.joinSpawn(playerId, detail)
    if not enabled then return false end
    local id = tonumber(playerId)
    if not id then return false end
    startJoin(id, detail)
    return true
end

-- A joiner whose onPlayerReady never arrived here: taken once ready and alive for FALLBACK_MS.
CreateThread(function()
    Wait(2000)
    while true do
        if enabled and type(Open77.players.all) == "function" then
            local ok, ids = pcall(Open77.players.all)
            for _, raw in ipairs(ok and type(ids) == "table" and ids or {}) do
                local id = tonumber(raw)
                if id and not joins[id] then
                    local session = sessionOf(id)
                    if taken[id] ~= session and known[id] ~= session then
                        local f = firstSeen[id]
                        if not f or f.session ~= session then
                            f = { session = session, at = now() }
                            firstSeen[id] = f
                        end
                        local _, phase = lifeOf(id)
                        if gateOpen(id) and phase == "alive" then
                            f.readySince = f.readySince or now()
                            if now() - f.readySince >= FALLBACK_MS then
                                firstSeen[id] = nil
                                startJoin(id, "", ("no onPlayerReady reached crystal_palace; ready and alive %.0f s")
                                    :format(secs(FALLBACK_MS)))
                            end
                        else
                            f.readySince = nil
                        end
                    end
                end
            end
        end
        Wait(2000)
    end
end)

function CrystalPalace.spawnStatus()
    if not enabled then
        log("status: join spawn off (%s)", problem or "config.spawn.onJoin is not true")
        return
    end
    local n = 0
    for id, j in pairs(joins) do
        n = n + 1
        local _, phase = lifeOf(id)
        log("status: join spawn in progress for player %d, %.1f s, put back %d, life %s", id, secs(now() - j.started),
            j.replaced, phase)
    end
    for _, r in ipairs(recent) do
        log("status: join player %d: %s after %.1f s (from %s, gate %s)", r.player, r.outcome, r.seconds,
            tostring(r.from), r.detail ~= "" and r.detail or "-")
    end
    if n == 0 and #recent == 0 then log("status: no joins yet") end
end

-- /cp_spawn [playerId]: place a player at the spawn point now (operators; no guard).
-- /cp_spawn on | off: switch the join spawn on or off until the next restart (config.spawn.onJoin is the lasting one).
RegisterCommand("cp_spawn", function(source, args)
    local src = tonumber(source) or 0
    local word = args and args[1] and tostring(args[1]):lower() or nil
    if word == "on" or word == "off" then
        if word == "on" and problem then
            log("cp_spawn on: cannot -- %s", problem)
            if src ~= 0 then notify(src, "error", "Join spawn: " .. problem) end
            return
        end
        enabled = word == "on"
        log("join spawn switched %s by %s until the next restart (config.spawn.onJoin is %s)", word,
            src == 0 and "the console" or ("player " .. src), tostring(spc.onJoin))
        if src ~= 0 then notify(src, "info", "Join spawn " .. word .. " (until the next restart).") end
        return
    end
    local target = tonumber(word) or src
    if not point.x then log("cp_spawn: %s", tostring(problem)) return end
    if target == 0 then log("cp_spawn: from the console, name a player: cp_spawn <id>") return end
    if not Open77.players.get(target) then
        log("cp_spawn: no player %d", target)
        if src ~= 0 then notify(src, "error", "No player " .. target .. ".") end
        return
    end
    local _, phase = lifeOf(target)
    -- r28: /cp_spawn <id> <dock> picks the dock; else they take turns like the joiners
    local spot = nil
    for _, sp_ in ipairs(SPOTS) do if sp_.dock == tonumber(args and args[2]) then spot = sp_ end end
    spot = spot or takeSpot() or { point = point, label = label }
    local point, label = spot.point, spot.label
    local ok, reason = CrystalPalace.travel(target, { pos = point, bucket = bucket, label = label }, "cp_spawn by " .. src,
        function(at, why)
            log("cp_spawn: player %d %s", target, at and ("placed at " .. label) or ("NOT placed: " .. tostring(why)))
            if src ~= 0 then notify(src, at and "success" or "error", at and ("At " .. label .. ".") or
                ("Could not place player " .. target .. ": " .. tostring(why))) end
        end)
    if not ok then
        log("cp_spawn: player %d not moved: %s (life %s)", target, tostring(reason), phase)
        if src ~= 0 then notify(src, "error", "Not now: " .. tostring(reason)) end
    end
end, true)

local function decodeContext(context)
    if type(context) == "table" then return context end
    if type(context) ~= "string" or type(json) ~= "table" or type(json.decode) ~= "function" then return nil end
    local ok, t = pcall(json.decode, context)
    return ok and type(t) == "table" and t or nil
end

-- The platform's record of every life change, taken the moment it happened (phase, revision, killer, cause, weapon,
-- position, reason): each death is kept, to tell another resource's placement (a scripted kill) from a real death,
-- and a joiner's changes are logged as they come.
AddEventHandler("open77:playerLifeStateChanged", function(playerId, context)
    local id = tonumber(playerId)
    local c = decodeContext(context)
    if not id or not c then return end
    lifeEvents = true
    if c.phase == "dead" then
        lastDeath[id] = { revision = tonumber(c.revision), cause = c.cause, weapon = c.weapon, killer = c.killer }
    end
    if joins[id] then
        local p = type(c.position) == "table" and c.position or nil
        jlog(id, "join: player %d: life %s (revision %s, %s)%s%s", id, tostring(c.phase), tostring(c.revision),
            tostring(c.reason), p and (" at " .. fmtPos({ x = tonumber(p.x), y = tonumber(p.y), z = tonumber(p.z) })) or "",
            c.phase == "dead" and deathNote(c) or "")
    end
end)

-- Builds without that event: the bare change, and the snapshot read when it arrives.
AddEventHandler("onPlayerLifeStateChanged", function(playerId, revision, phase, reason)
    if lifeEvents then return end
    local id = tonumber(playerId)
    if not id then return end
    local life = lifeOf(id)
    if phase == "dead" and type(life) == "table" then
        lastDeath[id] = { revision = tonumber(revision) or tonumber(life.revision), cause = life.cause, weapon = life.weapon }
    end
    if joins[id] then
        jlog(id, "join: player %d: life %s (revision %s, %s)%s", id, tostring(phase), tostring(revision), tostring(reason),
            (phase == "dead") and deathNote(life) or "")
    end
end)

AddEventHandler("playerDropped", function()
    local id = tonumber(source)
    if not id then return end
    if joins[id] then log("join: player %d left during the join spawn", id) end
    joins[id] = nil
    gen[id] = (gen[id] or 0) + 1
    taken[id], known[id], firstSeen[id], lastDeath[id] = nil, nil, nil, nil
end)

AddEventHandler("onResourceStart", function(name)
    if name ~= GetCurrentResourceName() then return end
    -- whoever is already here joined before this resource ran: never taken by the fallback
    local here = 0
    if type(Open77.players.all) == "function" then
        local ok, ids = pcall(Open77.players.all)
        for _, raw in ipairs(ok and type(ids) == "table" and ids or {}) do
            local id = tonumber(raw)
            if id then known[id] = sessionOf(id) here = here + 1 end
        end
    end
    if enabled then
        log("join spawn: on -- every joiner starts at %s (%s heading %.1f) in bucket %d, %s; once alive and still %.1f s " ..
            "(not before %.1f s after the gate), up to %d tries, guard %.0f s, placements undone for %.0f min, up to %d " ..
            "put-backs; lines mirrored to the player's game log: %s; %d player(s) already on the server left alone",
            label, fmtPos(point), point.heading, bucket, tostring(place), secs(SETTLE_MS), secs(AFTER_GATE_MS), RETRIES,
            secs(GUARD_MS), WATCH_MS / 60000, MAX_REPLACE, MIRROR and "yes" or "no", here)
        if #SPOTS > 1 then
            local parts = {}
            for _, sp_ in ipairs(SPOTS) do parts[#parts + 1] = ("dock %d %s heading %.1f"):format(sp_.dock, fmtPos(sp_.point),
                sp_.point.heading) end
            log("join spawn: joiners take turns between %d docks' cabins: %s", #SPOTS, table.concat(parts, "; "))
        end
    else
        log("join spawn: off (%s)", problem or "config.spawn.onJoin is not true")
    end
end)
