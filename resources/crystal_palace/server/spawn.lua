-- Crystal Palace (server): where everyone starts.
--
-- config.spawn.onJoin: every player who joins the server is placed at config.spawn.point (the Sky Deck, "Here") once
-- their game is up -- the platform's readiness gate has opened for them (onPlayerReady, emitted once per join, never
-- replayed when this resource restarts) -- in the station's bucket when the point is on the station.
--
-- Other resources may place joiners too (a gamemode's own join spawn, a saved-position restore). Server resources
-- cannot ask each other, so this one makes sure it is the last:
--   1. it waits until the player has stood still for settleMs (and is alive, where the server reads life states):
--      another resource's spawn lands first;
--   2. it moves them (with a fade, into the station's bucket), trying again when a move is refused;
--   3. for guardMs afterwards it looks every second: a player moved off the station, or further than jumpM between two
--      looks, by anything that is not crystal_palace (its own moves are counted) is put back, up to maxReplace times.
--      Each put-back is logged with where they had been put, so the other resource's join spawn can be found and
--      switched off.
-- Every join is logged step by step with timings; cp_status lists the last 30; /cp_spawn [id] places a player now.
local cfg = CrystalPalace.config
local spc = cfg.spawn or {}
local log, notify, fmtPos = CrystalPalace.log, CrystalPalace.notify, CrystalPalace.fmtPos

local function num(v, default) return tonumber(v) or default end
local SETTLE_MS, SETTLE_MAX_MS = num(spc.settleMs, 1500), num(spc.settleMaxMs, 20000)
local PRESENCE_MAX_MS = num(spc.presenceMaxMs, 60000)
local RETRY_MS, RETRIES = num(spc.retryMs, 1000), num(spc.retries, 10)
local GUARD_MS = num(spc.guardMs, 20000)
local JUMP_M, MAX_REPLACE = num(spc.jumpM, 60.0), num(spc.maxReplace, 2)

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

local joins = {}     -- playerId -> the join in progress
local gen = {}       -- playerId -> generation: a newer join (or a disconnect) ends an older one's thread
local recent = {}    -- the last 30 joins, newest last

local function now() return GetGameTimer() end
local function secs(ms) return ms / 1000 end

local function lifePhase(id)
    if type(Open77.players.getLifeState) ~= "function" then return "?" end
    local ok, life = pcall(Open77.players.getLifeState, id)
    if not ok then return "?" end
    if type(life) ~= "table" then return "?" end
    return tostring(life.phase or "?")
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
    log("join: player %d: %s, %.1f s after the gate opened (put back %d time%s)", j.id, outcome, entry.seconds,
        j.replaced, j.replaced == 1 and "" or "s")
end

local guard   -- forward

--- Move j's player to the point; onPlaced(placed) when they are there. Refusals are tried again.
local function moveTo(j, why, onPlaced)
    local tries = 0
    local function attempt()
        if not current(j) then return end
        if not Open77.players.get(j.id) then finish(j, "left the server before the spawn") return end
        tries = tries + 1
        local started = false
        local ok, reason = CrystalPalace.travel(j.id, { pos = point, bucket = bucket, label = label }, why,
            function(placed, failure)
                if not started or not current(j) then return end
                if placed then onPlaced(placed) return end
                if tries <= RETRIES then
                    log("join: player %d: the move to %s failed (%s), trying again in %.0f ms (%d/%d)", j.id, label,
                        tostring(failure), RETRY_MS, tries, RETRIES)
                    SetTimeout(RETRY_MS, attempt)
                else
                    finish(j, "FAILED: could not be placed at " .. label .. " (" .. tostring(failure) .. ")")
                end
            end)
        started = ok == true
        if ok then return end
        if tries <= RETRIES then
            log("join: player %d: the move to %s was refused (%s), trying again in %.0f ms (%d/%d)", j.id, label,
                tostring(reason), RETRY_MS, tries, RETRIES)
            SetTimeout(RETRY_MS, attempt)
        else
            finish(j, "FAILED: the move to " .. label .. " was refused " .. tries .. " times (" .. tostring(reason) .. ")")
        end
    end
    attempt()
end

-- After a placement: put the player back when something else moves them away, for GUARD_MS.
guard = function(j)
    j.mark = CrystalPalace.movesOf(j.id)
    local untilMs = now() + GUARD_MS
    local last = Open77.players.position(j.id)
    CreateThread(function()
        while now() < untilMs do
            Wait(1000)
            if not current(j) then return end
            if not Open77.players.get(j.id) then finish(j, "left the server during the guard") return end
            if CrystalPalace.movesOf(j.id) ~= j.mark then
                finish(j, "placed at " .. label .. " (then moved on by crystal_palace itself)")
                return
            end
            local pos = Open77.players.position(j.id)
            if pos then
                local off = not CrystalPalace.onStation(pos)
                local jump = last and CrystalPalace.distance(pos, last) or 0
                if off or jump > JUMP_M then
                    local text = CrystalPalace.describe(pos)
                    local how = off and "off the station" or ("%.0f m in a second"):format(jump)
                    if j.replaced < MAX_REPLACE then
                        j.replaced = j.replaced + 1
                        log("join: player %d was moved %s to %s (%s, bucket %s) %.1f s after the join spawn -- not by "
                            .. "crystal_palace: another resource places joiners too. Putting them back (%d/%d)", j.id,
                            how, fmtPos(pos), tostring(text), tostring(bucketOf(j.id)), secs(now() - j.placedAt),
                            j.replaced, MAX_REPLACE)
                        moveTo(j, "join spawn (put back)", function(placed)
                            j.placedAt = now()
                            log("join: player %d is back at %s (%s)", j.id, label, fmtPos(placed))
                            guard(j)
                        end)
                    else
                        log("join: player %d was moved %s AGAIN to %s (%s) -- gave up after %d put-backs: switch off the "
                            .. "other resource's join spawn (or set config.spawn.onJoin = false)", j.id, how,
                            fmtPos(pos), tostring(text), MAX_REPLACE)
                        finish(j, "moved away by another resource")
                    end
                    return
                end
                last = pos
            end
        end
        finish(j, "placed at " .. label)
    end)
end

local function run(j)
    -- 1. a first position (the gate opened: the game is up, its position follows within moments)
    local t0 = now()
    while not Open77.players.position(j.id) do
        if not current(j) then return end
        if not Open77.players.get(j.id) then finish(j, "left the server before the spawn") return end
        if now() - t0 > PRESENCE_MAX_MS then
            finish(j, ("FAILED: no position %.0f s after the gate opened"):format(secs(PRESENCE_MAX_MS)))
            return
        end
        Wait(250)
    end
    local first = Open77.players.position(j.id)
    j.from = fmtPos(first)
    log("join: player %d's gate opened (%s); first seen at %s (%s, bucket %s, life %s)", j.id,
        (j.detail and j.detail ~= "") and j.detail or "no detail", fmtPos(first), tostring((CrystalPalace.describe(first))),
        tostring(bucketOf(j.id)), lifePhase(j.id))
    -- 2. no jump for settleMs, and alive (another resource's join spawn -- a teleport, or a kill and respawn -- lands
    --    first; walking does not count as a jump)
    local last, stillSince, moved = first, nil, 0
    local s0 = now()
    while true do
        if not current(j) then return end
        if not Open77.players.get(j.id) then finish(j, "left the server before the spawn") return end
        local pos = Open77.players.position(j.id)
        local phase = lifePhase(j.id)
        local okPhase = phase == "alive" or phase == "recovering" or phase == "?"   -- not dead / *pending
        if pos and last and CrystalPalace.distance(pos, last) > 2.0 then moved = moved + 1 end
        if pos and okPhase and last and CrystalPalace.distance(pos, last) <= 2.0 then
            stillSince = stillSince or now()
            if now() - stillSince >= SETTLE_MS then break end
        else
            stillSince = nil
        end
        if now() - s0 > SETTLE_MAX_MS then
            log("join: player %d did not settle in %.0f s (life %s, moved %d times): placing them anyway", j.id,
                secs(SETTLE_MAX_MS), phase, moved)
            break
        end
        last = pos or last
        Wait(250)
    end
    local here = Open77.players.position(j.id)
    if moved > 0 then
        log("join: player %d was moved %d time%s by something else before the spawn, now at %s (%s)", j.id, moved,
            moved == 1 and "" or "s", fmtPos(here), tostring((CrystalPalace.describe(here))))
    end
    -- 3. already there, in the right bucket: nothing to do
    if here and CrystalPalace.distance(here, point) < 3.0 and bucketOf(j.id) == bucket then
        log("join: player %d already stands at %s in bucket %s", j.id, label, tostring(bucket))
        j.placedAt = now()
        if spc.welcome then notify(j.id, "info", spc.welcome, 9000) end
        guard(j)
        return
    end
    -- 4. the move, then the guard
    log("join: player %d: placing them at %s (%s), %.1f s after the gate opened", j.id, label, fmtPos(point), secs(now() - j.started))
    moveTo(j, "join spawn", function(placed)
        j.placedAt = now()
        log("join: player %d placed at %s (%s, %s) %.1f s after the gate opened", j.id, label, fmtPos(placed),
            tostring(place), secs(now() - j.started))
        if spc.welcome then notify(j.id, "info", spc.welcome, 9000) end
        guard(j)
    end)
end

--- Called by server/main.lua's onPlayerReady. True when the join spawn takes this player (then nothing else runs).
function CrystalPalace.joinSpawn(playerId, detail)
    if not enabled then return false end
    local id = tonumber(playerId)
    if not id then return false end
    gen[id] = (gen[id] or 0) + 1
    local j = { id = id, gen = gen[id], started = now(), detail = detail and tostring(detail) or "", replaced = 0 }
    joins[id] = j
    CreateThread(function() run(j) end)
    return true
end

function CrystalPalace.spawnStatus()
    if not enabled then
        log("status: join spawn off (%s)", problem or "config.spawn.onJoin is not true")
        return
    end
    local n = 0
    for id, j in pairs(joins) do
        n = n + 1
        log("status: join spawn in progress for player %d, %.1f s, put back %d", id, secs(now() - j.started), j.replaced)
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
    local ok, reason = CrystalPalace.travel(target, { pos = point, bucket = bucket, label = label }, "cp_spawn by " .. src,
        function(placed, why)
            log("cp_spawn: player %d %s", target, placed and ("placed at " .. label) or ("NOT placed: " .. tostring(why)))
            if src ~= 0 then notify(src, placed and "success" or "error", placed and ("At " .. label .. ".") or
                ("Could not place player " .. target .. ": " .. tostring(why))) end
        end)
    if not ok then
        log("cp_spawn: player %d not moved: %s", target, tostring(reason))
        if src ~= 0 then notify(src, "error", "Not now: " .. tostring(reason)) end
    end
end, true)

AddEventHandler("playerDropped", function()
    local id = tonumber(source)
    if not id then return end
    if joins[id] then log("join: player %d left during the join spawn", id) end
    joins[id] = nil
    gen[id] = (gen[id] or 0) + 1
end)

AddEventHandler("onResourceStart", function(name)
    if name ~= GetCurrentResourceName() then return end
    if enabled then
        log("join spawn: on -- every joiner starts at %s (%s heading %.1f) in bucket %d, %s; still %.1f s before, guard %.0f s, "
            .. "up to %d put-backs", label, fmtPos(point), point.heading, bucket, tostring(place), secs(SETTLE_MS),
            secs(GUARD_MS), MAX_REPLACE)
    else
        log("join spawn: off (%s)", problem or "config.spawn.onJoin is not true")
    end
end)
