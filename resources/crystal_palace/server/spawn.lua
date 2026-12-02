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
local menus = {}     -- r36: playerId -> the spawn menu in progress (its join is joins[playerId])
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
    if menus[j.id] and menus[j.id].j == j then menus[j.id] = nil end       -- r36: the spawn menu's join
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
    local bucket = j.spot and j.spot.bucket or bucket       -- r36: a spawn menu's place in Night City is the world's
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
            local watching = (not j.guardOnly) and t - j.started < WATCH_MS     -- r36: a spawn menu's move: the guard only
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

-- ------------------------------------------------------------------ r36 (0.31.0): the spawn menu
-- The owner (2026-12-01): "turn off the spawn location on join i want players to be able to pick a spawn location with a
-- spawn menu build a proper spawn menu that players get after join or after they create there charachter".
-- config.spawn.menu: every join (config.spawn.onJoin off) is offered a list of places once the player can be moved
-- (alive, the gate open, still for settleMs, not before afterGateMs), a character framework's own placement has landed
-- (one that starts within placementWaitMs of the gate: opx_infinity puts a returning character back where it left the
-- moment the gate opens) and -- the game's side, client/spawn.lua -- nothing else has been on the screen for quietMs (a
-- new character's name, outfit and the framework's own spawn choice come first). The player picks (the id only: the
-- place is looked up here) and is moved there with a fade, in the place's bucket (the palace's, or Night City's);
-- "stay", Esc or nothing within timeoutS of the menu showing leaves them where they are. A framework's placement while
-- the menu is offered (a new character placed after its creator) takes it down and offers it again once it has landed;
-- one after the player stayed, within placementWatchMs of the gate, offers it again too (reofferMax times in all), and
-- one within guardMs of a chosen move is undone (the framework racing the choice). Logged step by step ("spawn menu:")
-- and mirrored to the player's own game log.
local mcfg = type(spc.menu) == "table" and spc.menu or {}
local MENU_ON = mcfg.enabled ~= false and spc.onJoin ~= true
local M_TIMEOUT_MS = math.floor(math.max(10, tonumber(mcfg.timeoutS) or 60) * 1000)
local M_HOLD_MS = math.floor(math.max(60, tonumber(mcfg.holdMaxS) or 420) * 1000)
local M_PLACE_WAIT_MS = math.floor(math.max(0, tonumber(mcfg.placementWaitMs) or 12000))
local M_QUIET_MS = math.floor(math.max(0, tonumber(mcfg.quietMs) or 2500))
local M_REOFFER = math.max(0, math.floor(tonumber(mcfg.reofferMax) or 2))
local menuToken = 0
local menuStats = { offered = 0, opened = 0, chosen = 0, stayed = 0, timedOut = 0, failed = 0, withdrawn = 0 }

-- The catalogue: the places, looked up by id (the game sends nothing else). Built once, after every script has loaded
-- (the city's NCART stations come from shared/citycart.lua).
local CATALOGUE, CAT_ORDER, catNotes = nil, {}, {}
local function headingOf(h) return ((tonumber(h) or 0.0) % 360.0 + 360.0) % 360.0 end
local function buildCatalogue()
    if CATALOGUE then return CATALOGUE end
    CATALOGUE = {}
    local function add(sp)
        if CATALOGUE[sp.id] then catNotes[#catNotes + 1] = ("%s listed twice: the first kept"):format(sp.id) return end
        CATALOGUE[sp.id] = sp
        CAT_ORDER[#CAT_ORDER + 1] = sp.id
    end
    for i, c in ipairs(type(mcfg.spots) == "table" and mcfg.spots or {}) do
        local at = type(c) == "table" and tostring(c.at or "") or ""
        local id = type(c) == "table" and c.id and tostring(c.id) or nil
        if type(c) ~= "table" or not id or id == "" or id == "stay" then
            catNotes[#catNotes + 1] = ("spot %d has no usable id: skipped"):format(i)
        elseif at == "spawn" then
            if point.x then
                add({ id = id, group = c.group or "", label = c.label or label, detail = c.detail or "", docks = true,
                      pos = point, bucket = bucket })
            else
                catNotes[#catNotes + 1] = ("%s: %s"):format(id, tostring(problem))
            end
        elseif at:sub(1, 8) == "station:" then
            local name = at:sub(9)
            local p = type(CrystalPalace.layout.points) == "table" and CrystalPalace.layout.points[name] or nil
            if type(p) == "table" and tonumber(p.x) and tonumber(p.y) and tonumber(p.z) then
                local pos = { x = p.x, y = p.y, z = p.z, heading = headingOf(p.heading) }
                if CrystalPalace.onStation(pos) then
                    add({ id = id, group = c.group or "", label = c.label or name, detail = c.detail or "", pos = pos,
                          bucket = cfg.bucket })
                else
                    catNotes[#catNotes + 1] = ("%s: the station's point %s is off the station: skipped"):format(id, name)
                end
            else
                catNotes[#catNotes + 1] = ("%s: the station has no point called %s (an older build): skipped"):format(id, name)
            end
        elseif at == "ncx" then
            local a = cfg.ncx and cfg.ncx.arrival
            if type(a) == "table" and tonumber(a.x) then
                add({ id = id, group = c.group or "", label = c.label or tostring(cfg.ncx.name), detail = c.detail or "",
                      pos = { x = a.x, y = a.y, z = a.z, heading = headingOf(a.heading) }, bucket = 0 })
            else
                catNotes[#catNotes + 1] = ("%s: config.ncx.arrival has no x, y, z: skipped"):format(id)
            end
        elseif at == "city:*" then
            local CC = CrystalPalace.city
            if type(CC) == "table" and CC.ok and type(CC.stationOrder) == "table" then
                for _, sid in ipairs(CC.stationOrder) do
                    local st = CC.stations[sid]
                    local a = st and (st.exit or st.arrival)
                    if type(a) == "table" and tonumber(a[1]) then
                        local names = {}
                        for _, l in ipairs(st.lines or {}) do
                            if CC.lines[l] then names[#names + 1] = CC.lines[l].name end
                        end
                        add({ id = id .. "_" .. sid, group = c.group or "", label = st.name,
                              detail = table.concat(names, ", "), pos = { x = a[1], y = a[2], z = a[3], heading = headingOf(a[4]) },
                              bucket = 0, city = sid })
                    end
                end
            else
                catNotes[#catNotes + 1] = ("%s: NCART in Night City is not in this build: no stations listed"):format(id)
            end
        elseif tonumber(c.x) and tonumber(c.y) and tonumber(c.z) then
            local pos = { x = tonumber(c.x), y = tonumber(c.y), z = tonumber(c.z), heading = headingOf(c.heading) }
            add({ id = id, group = c.group or "", label = c.label or id, detail = c.detail or "", pos = pos,
                  bucket = tonumber(c.bucket) or (CrystalPalace.onStation(pos) and cfg.bucket or 0) })
        else
            catNotes[#catNotes + 1] = ("%s: no place (at = %q)"):format(id, at)
        end
    end
    return CATALOGUE
end

--- Where a position is, in words a player reads: the palace's sector, else the NCART station nearest in Night City.
local function placeName(pos)
    if type(pos) ~= "table" or not tonumber(pos.x) then return "where you are" end
    if CrystalPalace.onStation(pos) then
        local s = CrystalPalace.sectorAt and CrystalPalace.sectorAt(pos) or nil
        return s and ("the Crystal Palace, " .. tostring(s.name)) or "the Crystal Palace"
    end
    local CC, best, bestD = CrystalPalace.city, nil, 900.0
    if type(CC) == "table" and type(CC.stations) == "table" then
        for _, st in pairs(CC.stations) do
            local a = st.exit or st.arrival
            if type(a) == "table" and tonumber(a[1]) then
                local d = math.sqrt((pos.x - a[1]) ^ 2 + (pos.y - a[2]) ^ 2)
                if d < bestD then best, bestD = st, d end
            end
        end
    end
    return best and ("Night City, near " .. best.name .. " NCART") or "Night City"
end

local function mlog(id, fmt, ...)
    jlog(id, "spawn menu: " .. fmt, ...)
end

--- The rows the game draws (no coordinates: the id is all that comes back).
local function rowsFor(id)
    local rows = { { id = "stay", group = "", label = "Stay here", detail = placeName(Open77.players.position(id)) } }
    for _, sid in ipairs(CAT_ORDER) do
        local sp = CATALOGUE[sid]
        rows[#rows + 1] = { id = sp.id, group = sp.group, label = sp.label, detail = sp.detail }
    end
    return rows
end

local function lifeRev(id)
    local life = lifeOf(id)
    return type(life) == "table" and tonumber(life.revision) or nil
end

--- A placement by another resource since life revision rev (the platform announced the death): its death, or nil.
local function placementSince(id, rev)
    local d = lastDeath[id]
    if d and tonumber(d.revision) and (rev == nil or tonumber(d.revision) > rev) and placementKill(d) then return d end
    return nil
end

local function closeMenu(m, reason, place)
    if m.token then
        pcall(TriggerClientEvent, "crystal_palace:spawn:close", m.j.id, { token = m.token, reason = reason, place = place })
    end
end

local offerMenu     -- forward

--- The menu is over for this join (whichever way): logged, and the join recorded (cp_status).
local function menuDone(m, outcome)
    if menus[m.j.id] ~= m then return end
    menus[m.j.id] = nil
    m.phase = "done"
    finish(m.j, "spawn menu: " .. outcome)
end

--- After the player stayed (or chose nothing): a framework's placement within placementWatchMs of the gate (a new
--- character placed after its creator) offers the menu again, reofferMax times in all.
local function watchStayed(m)
    local j = m.j
    local rev = lifeRev(j.id)
    CreateThread(function()
        while true do
            Wait(1000)
            if not current(j) or menus[j.id] ~= m then return end
            if not Open77.players.get(j.id) then menuDone(m, "left the server") return end
            if now() - j.started >= WATCH_MS then menuDone(m, m.outcome or "stayed") return end
            local d = placementSince(j.id, rev)
            if d then
                if m.offers > M_REOFFER then
                    menuDone(m, (m.outcome or "stayed") .. "; placed by another resource afterwards" .. deathNote(d) ..
                        " -- no more offers")
                    return
                end
                mlog(j.id, "player %d placed by another resource%s after the menu: offered again once it has landed",
                    j.id, deathNote(d))
                offerMenu(m, "again: placed by another resource after the menu")
                return
            end
        end
    end)
end

--- The chosen place: moved there (a fade, the place's bucket), then guarded for guardMs against a framework's
--- placement racing the choice.
local function goTo(m, sp)
    local j = m.j
    m.phase = "placing"
    j.placing = "spawn menu"
    local dest = { pos = sp.pos, bucket = sp.bucket, label = sp.label }
    local spot = { point = sp.pos, label = sp.label, bucket = sp.bucket, place = (CrystalPalace.describe(sp.pos)) }
    if sp.docks then
        local dock = takeSpot()
        if dock then
            dest.pos = dock.point
            spot = { point = dock.point, label = sp.label, bucket = sp.bucket, place = dock.place, dock = dock.dock }
        end
    end
    mlog(j.id, "player %d chose %s (%s): moving them from %s to %s, bucket %d", j.id, sp.label, sp.id,
        fmtPos(Open77.players.position(j.id)), fmtPos(dest.pos), sp.bucket)
    local okT, reason = CrystalPalace.travel(j.id, dest, "spawn menu: " .. sp.id, function(at, why)
        if menus[j.id] ~= m then return end
        j.placing = nil
        if at then
            menuStats.chosen = menuStats.chosen + 1
            mlog(j.id, "player %d placed at %s (%s, %s) %.1f s after the gate opened", j.id, sp.label, fmtPos(at),
                tostring(spot.place), secs(now() - j.started))
            notify(j.id, "success", ("Welcome to %s."):format(sp.label), 6000)
            if sp.bucket == cfg.bucket and spc.welcome then notify(j.id, "info", spc.welcome, 9000) end
            -- the guard: a framework's placement within guardMs of the move is put back (as the join spawn's)
            j.spot, j.placedAt, j.replaced = spot, now(), j.replaced or 0
            m.outcome = "placed at " .. sp.label
            m.phase = "guard"
            j.guardOnly, j.welcomed = true, true
            watchAfter(j)
        else
            menuStats.failed = menuStats.failed + 1
            mlog(j.id, "player %d NOT moved to %s: %s", j.id, sp.label, tostring(why))
            notify(j.id, "error", ("Could not take you to %s (%s). You are where you were."):format(sp.label, tostring(why)), 9000)
            menuDone(m, "FAILED: not moved to " .. sp.label .. " (" .. tostring(why) .. ")")
        end
    end)
    if not okT then
        menuStats.failed = menuStats.failed + 1
        j.placing = nil
        mlog(j.id, "player %d NOT moved to %s: %s", j.id, sp.label, tostring(reason))
        notify(j.id, "error", ("Could not take you to %s (%s)."):format(sp.label, tostring(reason)), 9000)
        menuDone(m, "FAILED: not moved to " .. sp.label .. " (" .. tostring(reason) .. ")")
    end
end

--- Offer the menu: wait until the player can be moved and a framework's own placement has landed, then put it on the
--- wire, and watch it -- the deadlines, a death or a placement under it.
offerMenu = function(m, why)
    local j = m.j
    m.phase = "waiting"
    m.token = nil
    m.offers = (m.offers or 0) + 1
    local gen0 = j.gen
    CreateThread(function()
        local rev0 = m.offers == 1 and j.rev0 or lifeRev(j.id)
        while true do
            local ok, whyNot, phase = waitPlaceable(j, j.notBefore or 0, "the spawn menu")
            if not ok then
                if whyNot == "left the server" then menuDone(m, "left the server before the menu")
                elseif whyNot ~= "superseded" then menuDone(m, "not offered: " .. whyNot) end
                return
            end
            if j.gen ~= gen0 or menus[j.id] ~= m then return end
            local landed = placementSince(j.id, rev0)
            local busy = CrystalPalace.travelling and CrystalPalace.travelling(j.id)
            if not busy and (landed or m.offers > 1 or m.now or now() - j.started >= M_PLACE_WAIT_MS) then
                if landed and not m.loggedLanded then
                    m.loggedLanded = true
                    mlog(j.id, "player %d: another resource's placement has landed%s", j.id, deathNote(landed))
                end
                break
            end
            Wait(250)
        end
        menuToken = menuToken + 1
        m.token = menuToken
        m.phase = "offered"
        m.offeredAt = now()
        m.holdUntil = now() + M_HOLD_MS
        m.rev = lifeRev(j.id)
        menuStats.offered = menuStats.offered + 1
        local rows = rowsFor(j.id)
        local okS, err = pcall(TriggerClientEvent, "crystal_palace:spawn:offer", j.id, { token = m.token, rows = rows,
            timeoutMs = M_TIMEOUT_MS, quietMs = M_QUIET_MS, v = "0.31.0" })
        mlog(j.id, "player %d offered the menu (%s; offer %d, token %d): %d places, standing at %s (%s)%s", j.id, why,
            m.offers, m.token, #rows, fmtPos(Open77.players.position(j.id)), rows[1].detail,
            okS and "" or (" -- NOT SENT: " .. tostring(err)))
        -- the watch: the deadlines, a death or a placement under the menu
        local token = m.token
        while true do
            Wait(500)
            if not current(j) or menus[j.id] ~= m or m.token ~= token then return end
            if not Open77.players.get(j.id) then menuDone(m, "left the server with the menu up") return end
            if m.phase ~= "offered" and m.phase ~= "open" then return end      -- chosen: goTo has it
            local life, phase = lifeOf(j.id)
            local r = type(life) == "table" and tonumber(life.revision) or nil
            if phase ~= "alive" and phase ~= "?" or (r and m.rev and r ~= m.rev) then
                menuStats.withdrawn = menuStats.withdrawn + 1
                closeMenu(m, "died")
                local d = placementSince(j.id, m.rev)
                if d and m.offers <= M_REOFFER then
                    mlog(j.id, "player %d placed by another resource%s with the menu %s: taken down, offered again once it "
                        .. "has landed", j.id, deathNote(d), m.phase == "open" and "on screen" or "offered")
                    m.token = nil
                    offerMenu(m, "again: placed by another resource")
                else
                    mlog(j.id, "player %d: life %s with the menu %s%s -- taken down, left to whatever revives them", j.id,
                        phase, m.phase == "open" and "on screen" or "offered", deathNote(life))
                    menuDone(m, "taken down: life " .. phase)
                end
                return
            end
            if m.phase == "open" and now() >= m.expiresAt then
                menuStats.timedOut = menuStats.timedOut + 1
                closeMenu(m, "timeout")
                mlog(j.id, "player %d picked nothing in %.0f s: stays at %s", j.id, secs(M_TIMEOUT_MS),
                    fmtPos(Open77.players.position(j.id)))
                m.outcome = "nothing picked: stayed"
                m.phase = "stayed"
                watchStayed(m)
                return
            end
            if m.phase == "offered" and now() >= m.holdUntil then
                closeMenu(m, "never shown")
                mlog(j.id, "player %d's game never put the menu up in %.0f s: given up, they stay where they are", j.id,
                    secs(M_HOLD_MS))
                m.outcome = "never shown: stayed"
                m.phase = "stayed"
                watchStayed(m)
                return
            end
        end
    end)
end

local function startMenu(id, detail, how)
    gen[id] = (gen[id] or 0) + 1
    taken[id] = sessionOf(id)
    buildCatalogue()
    local j = { id = id, gen = gen[id], started = now(), detail = detail and tostring(detail) or "", replaced = 0,
                mode = "menu" }
    j.notBefore = j.started + AFTER_GATE_MS
    j.rev0 = lifeRev(id)
    joins[id] = j
    local m = { j = j, offers = 0 }
    menus[id] = m
    local pos = Open77.players.position(id)
    local _, phase = lifeOf(id)
    j.from = pos and fmtPos(pos) or "?"
    mlog(id, "player %d's gate opened (%s)%s; now at %s (%s, bucket %s), life %s: the menu once they can be moved", id,
        j.detail ~= "" and j.detail or "no detail", how and (" -- " .. how) or "", pos and fmtPos(pos) or "no position yet",
        pos and placeName(pos) or "-", tostring(bucketOf(id)), phase)
    offerMenu(m, "the join")
    return m
end

-- the game: the menu is on its screen (the choice's clock starts now)
RegisterNetEvent("crystal_palace:spawn:opened", function(msg)
    local id = tonumber(source)
    local m = id and menus[id]
    if not m or type(msg) ~= "table" or tonumber(msg.token) ~= m.token or m.phase ~= "offered" then return end
    m.phase = "open"
    m.openedAt = now()
    m.expiresAt = now() + M_TIMEOUT_MS
    menuStats.opened = menuStats.opened + 1
    mlog(id, "player %d's game shows the menu (%.1f s after the offer%s): %.0f s to choose", id,
        secs(now() - m.offeredAt), type(msg.waited) == "string" and (", " .. msg.waited:sub(1, 80)) or "", secs(M_TIMEOUT_MS))
end)

-- the game: the player's pick (an id: the place is looked up here)
RegisterNetEvent("crystal_palace:spawn:choose", function(msg)
    local id = tonumber(source)
    local m = id and menus[id]
    if not m or type(msg) ~= "table" or tonumber(msg.token) ~= m.token then
        if id then log("spawn menu: player %d sent a stray choice (%s): dropped", id, type(msg) == "table" and tostring(msg.id) or "?") end
        return
    end
    if m.phase ~= "open" and m.phase ~= "offered" then return end   -- one shot: a second pick finds nothing to take
    local pick = type(msg.id) == "string" and msg.id:sub(1, 48) or ""
    local sp = CATALOGUE and CATALOGUE[pick]
    if pick ~= "stay" and not sp then
        log("spawn menu: player %d picked an unknown place %q: dropped", id, pick)
        return
    end
    m.phase = "chosen"
    if pick == "stay" then
        menuStats.stayed = menuStats.stayed + 1
        closeMenu(m, msg.esc and "closed" or "chosen", "here")
        mlog(id, "player %d stays where they are (%s)%s", id, placeName(Open77.players.position(id)), msg.esc and " -- Esc" or "")
        m.outcome = "stayed"
        m.phase = "stayed"
        watchStayed(m)
        return
    end
    closeMenu(m, "chosen", sp.label)
    goTo(m, sp)
end)

--- r36: what the spawn menu is doing for a player ("waiting", "offered", "open", "placing", "guard", "stayed"), or nil.
function CrystalPalace.spawnMenuPhase(playerId)
    local m = menus[tonumber(playerId) or -1]
    return m and m.phase or nil
end
CrystalPalace.spawnMenuCatalogue = function() return buildCatalogue(), CAT_ORDER end   -- for the tests

--- 0.23.1: what the join spawn is doing with this player now ("join spawn", "join spawn (put back)"), or nil: while it
--- is placing them -- waiting until they are alive and still, or moving them -- the left-behind sweep leaves them alone.
function CrystalPalace.joinPlacing(playerId)
    local j = joins[tonumber(playerId) or -1]
    return j ~= nil and current(j) and j.placing or nil
end

--- Called by server/main.lua's onPlayerReady. True when the join spawn takes this player (then nothing else runs).
function CrystalPalace.joinSpawn(playerId, detail)
    local id = tonumber(playerId)
    if not id then return false end
    if not enabled then
        -- r36: the spawn menu; false all the same -- the rejoin rule (server/main.lua) still puts a player who quit on
        -- the station back into its bucket, and the menu waits for that move to end
        if MENU_ON then startMenu(id, detail) end
        return false
    end
    startJoin(id, detail)
    return true
end

-- A joiner whose onPlayerReady never arrived here: taken once ready and alive for FALLBACK_MS.
CreateThread(function()
    Wait(2000)
    while true do
        if (enabled or MENU_ON) and type(Open77.players.all) == "function" then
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
                                local how = ("no onPlayerReady reached crystal_palace; ready and alive %.0f s"):format(
                                    secs(FALLBACK_MS))
                                if enabled then startJoin(id, "", how) else startMenu(id, "", how) end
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
        if MENU_ON then
            log("status: spawn menu on: %d places; offered %d, shown %d, chosen %d, stayed %d, nothing picked %d, failed %d, "
                .. "taken down %d", #CAT_ORDER, menuStats.offered, menuStats.opened, menuStats.chosen, menuStats.stayed,
                menuStats.timedOut, menuStats.failed, menuStats.withdrawn)
            for id, m in pairs(menus) do
                log("status: spawn menu for player %d: %s, offer %d, %.1f s after the gate", id, tostring(m.phase), m.offers or 0,
                    secs(now() - m.j.started))
            end
            for _, r in ipairs(recent) do
                log("status: join player %d: %s after %.1f s (from %s)", r.player, r.outcome, r.seconds, tostring(r.from))
            end
        else
            log("status: spawn menu off")
        end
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
    if joins[id] then log("join: player %d left during the %s", id, joins[id].mode == "menu" and "spawn menu" or "join spawn") end
    joins[id] = nil
    menus[id] = nil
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
    -- r36: the spawn menu
    if MENU_ON then
        buildCatalogue()
        local groups, last = {}, nil
        for _, sid in ipairs(CAT_ORDER) do
            local sp = CATALOGUE[sid]
            if sp.group ~= last then groups[#groups + 1] = { name = sp.group, n = 0 } last = sp.group end
            groups[#groups].n = groups[#groups].n + 1
        end
        local parts = {}
        for _, g in ipairs(groups) do parts[#parts + 1] = ("%s %d"):format(g.name ~= "" and g.name or "-", g.n) end
        log("spawn menu: on -- every join is offered %d places (%s) and staying where they are, once alive and still %.1f s "
            .. "(not before %.1f s after the gate), a framework's placement within %.0f s of the gate landed and the screen "
            .. "free %.1f s; %.0f s to choose (then they stay), an offer never shown given up after %.0f s, offered again "
            .. "after a later placement up to %d time%s; /cp_spawnmenu <id>%s", #CAT_ORDER, table.concat(parts, ", "),
            secs(SETTLE_MS), secs(AFTER_GATE_MS), secs(M_PLACE_WAIT_MS), secs(M_QUIET_MS), secs(M_TIMEOUT_MS),
            secs(M_HOLD_MS), M_REOFFER, M_REOFFER == 1 and "" or "s", mcfg.command == true and ", /spawnmenu for everyone" or "")
        for _, n in ipairs(catNotes) do log("spawn menu: %s", n) end
    elseif mcfg.enabled ~= false and spc.onJoin == true then
        log("spawn menu: off -- config.spawn.onJoin places every joiner (the menu is offered only with onJoin = false)")
    else
        log("spawn menu: off (config.spawn.menu.enabled = false)")
    end
end)

-- r36: /cp_spawnmenu <id> (operators): offer the spawn menu to a player now (to test it, or for a player who asks);
-- /spawnmenu: the player's own, when config.spawn.menu.command is true.
local function offerNow(target, by)
    if not MENU_ON then return false, "the spawn menu is off" end
    if not Open77.players.get(target) then return false, "no player " .. tostring(target) end
    local old = menus[target]
    if old and (old.phase == "waiting" or old.phase == "offered" or old.phase == "open" or old.phase == "placing") then
        return false, "player " .. target .. " has the menu already (" .. old.phase .. ")"
    end
    if old then menus[target] = nil end
    local m = startMenu(target, "", "offered by " .. by)
    m.j.notBefore = now()           -- no wait after a gate that opened long ago, nor for a framework's placement
    m.now = true
    return true
end
RegisterCommand("cp_spawnmenu", function(source, args)
    local src = tonumber(source) or 0
    local target = tonumber(args and args[1]) or src
    if target == 0 then log("cp_spawnmenu: from the console, name a player: cp_spawnmenu <id>") return end
    local ok, why = offerNow(target, src == 0 and "the console" or ("player " .. src))
    log("cp_spawnmenu: player %d: %s", target, ok and "offered" or tostring(why))
    if src ~= 0 then notify(src, ok and "success" or "error", ok and ("Spawn menu offered to " .. target .. ".") or tostring(why)) end
end, true)
if mcfg.command == true then
    RegisterCommand("spawnmenu", function(source)
        local src = tonumber(source) or 0
        if src == 0 then return end
        local ok, why = offerNow(src, "themselves (/spawnmenu)")
        if not ok then notify(src, "error", tostring(why)) end
    end, false)
end
