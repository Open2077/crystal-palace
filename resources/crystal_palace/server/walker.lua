-- Crystal Palace (server): somebody who follows you through the palace (r45) -- the walking map tried out in the running game.
--
-- The world's package carries a walking map since r45 (generator/walkmap, after glitchbunny0's guide: the repository's issue 7): what the
-- game's people find their way by, in a place where the game has none. Whether it carries somebody only a game can show:
--   /cp_walker (an operator, on the station)   somebody appears where you stand and follows you wherever you go, by the game's own
--                                              navigation (Open77.npcs: a server NPC with a follow task). Walk on, through doors, up stairs.
--   /cp_walker again                           they go, and the log says how it was. They also go after walker.minutes, or with you.
-- Every walker.logEveryMs the log says where the two are, and at the end how far you went, how far they went, and the longest they were
-- behind: a line "... the walking map works" or "... THEY DID NOT FOLLOW". A lift, NCART and the shuttle lose them: a map has no way through those.
-- One for each operator. Nothing else of the palace makes an NPC. Logged as "[crystal_palace] walker: ...".
local VERSION = "1.0.0"
local cfg = CrystalPalace.config.walker or {}
local log, notify, fmtPos = CrystalPalace.log, CrystalPalace.notify, CrystalPalace.fmtPos
local function num(v, d) v = tonumber(v) return v == nil and d or v end

local COMMAND = cfg.command or "cp_walker"
local TICK_MS = math.max(250, num(cfg.tickMs, 1000))
local LOG_MS = math.max(2000, num(cfg.logEveryMs, 10000))
local LAST_S = math.max(30, num(cfg.minutes, 10) * 60)
local BEHIND = num(cfg.distance, 2.5)          -- they keep this far behind you (m)
local LOST = num(cfg.lostM, 80.0)              -- further off, or this much higher or lower (LOST_Z): you took a lift or a train
local LOST_Z = 6.0
local STEP = num(cfg.maxStepM, 12.0)           -- a longer step between two looks is a move, not a walk

local list = {}                                -- player id -> who follows them
local npcs = type(Open77) == "table" and Open77.npcs or nil
local usable = type(npcs) == "table" and type(npcs.create) == "function" and type(npcs.tasks) == "table" and type(npcs.tasks.follow) == "function"

local function far(a, b) return math.sqrt((a.x - b.x) ^ 2 + (a.y - b.y) ^ 2) end
local function at(w)
    local ok, n = pcall(npcs.get, w.npc)
    return ok and type(n) == "table" and type(n.x) == "number" and n or nil
end

--- How it went, in words.
local function told(w)
    local went = w.walked >= 4.0 and w.walked >= 0.5 * (w.yours - w.most)
    return ("%.0f s: you walked %.0f m, they walked %.0f m, at most %.0f m behind%s: %s"):format((GetGameTimer() - w.since) / 1000, w.yours, w.walked, w.most,
        w.lost > 0 and (" (lost %d time(s): a lift, a train, a shuttle)"):format(w.lost) or "",
        w.yours < 4.0 and "walk a few metres to see whether they follow" or went and "the walking map works"
        or "THEY DID NOT FOLLOW (is the world's package of r45 in your game? the last task: " .. tostring(w.task) .. ")"), went
end

local function away(id, why, quiet)
    local w = list[id]
    if not w then return end
    list[id] = nil
    pcall(npcs.remove, w.npc)
    local text, went = told(w)
    log("walker: player %d's goes (%s): %s", id, why, text)
    if not quiet then notify(id, went and "success" or "info", "Walking map: " .. text, 9000) end
end

local function look(id, w)
    local me = Open77.players.position(id)
    if not me then return away(id, "the player is gone", true) end
    if not CrystalPalace.onStation(me) then return away(id, "off the station") end
    local n = at(w)
    if not n then return away(id, "the server has lost it") end
    local mine = far(me, w.me)
    if mine < STEP then w.yours = w.yours + mine end
    local theirs = far(n, w.at)
    if theirs < STEP then w.walked = w.walked + theirs end
    w.me, w.at = { x = me.x, y = me.y, z = me.z }, { x = n.x, y = n.y, z = n.z }
    local d = far(me, n)
    if d > LOST or math.abs(me.z - n.z) > LOST_Z then
        w.gap = (w.gap or 0) + 1
        if w.gap >= 5 then                       -- five looks long: put beside you, and on
            w.gap, w.lost = 0, w.lost + 1
            local ok, done = pcall(npcs.setTransform, w.npc, { position = { x = me.x, y = me.y, z = me.z }, yaw = 0.0 })
            log("walker: player %d's was %.0f m off and %.1f m %s: put beside them again (%s)", id, d, math.abs(me.z - n.z), me.z > n.z and "below" or "above", tostring(ok and done))
            w.at = { x = me.x, y = me.y, z = me.z }
        end
    else
        w.gap = 0
        w.most = math.max(w.most, d)
    end
    local t = GetGameTimer()
    if t - w.logged >= LOG_MS then
        w.logged = t
        log("walker: player %d at %s, theirs %.1f m behind at %s: %.0f m and %.0f m walked; simulated by player %s, task %s", id, fmtPos(me), d, fmtPos(n), w.yours, w.walked,
            tostring(n.authorityPlayerId), tostring(w.task))
    end
    if t - w.since > LAST_S * 1000 then away(id, "its time is over") end
end

local running = false
local function run()
    if running then return end
    running = true
    CreateThread(function()
        while next(list) do
            Wait(TICK_MS)
            for id, w in pairs(list) do
                local ok, err = pcall(look, id, w)
                if not ok then log("walker: ERROR for player %d: %s", id, tostring(err)) away(id, "an error", true) end
            end
        end
        running = false
    end)
end

local function bring(id)
    local me, text = CrystalPalace.whereIs(id)
    if not me or not CrystalPalace.onStation(me) then return nil, "you are not on the station" end
    local def = { position = { x = me.x, y = me.y, z = me.z }, yaw = 0.0, bucket = tonumber(me.bucket) or CrystalPalace.config.bucket, aiMode = npcs.ai and npcs.ai.tasks or nil,
                  damagePolicy = npcs.damage and npcs.damage.immortal or nil, streamingRadius = 150, despawnWhenUnobserved = false, persistent = false }
    if cfg.record then def.record = cfg.record else def.template = cfg.template or "civilian_female_relaxed_01" end
    local okB, b = pcall(function() return Open77.routingBuckets.getPlayer(id) end)
    if okB and tonumber(b) then def.bucket = tonumber(b) end
    local ok, npc, why = pcall(npcs.create, def)
    if not ok or not npc then return nil, "the server made nobody: " .. tostring(ok and why or npc) end
    local okT, task, whyT = pcall(npcs.tasks.follow, npc, { type = "player", id = id }, { speed = "walk", distance = BEHIND, onTargetLost = "wait" })
    if not okT or not task then
        pcall(npcs.remove, npc)
        return nil, "no follow task: " .. tostring(okT and whyT or task)
    end
    local p = { x = me.x, y = me.y, z = me.z }
    list[id] = { npc = npc, taskId = task, task = "asked", since = GetGameTimer(), logged = GetGameTimer(), me = p, at = { x = p.x, y = p.y, z = p.z }, yours = 0.0, walked = 0.0, most = 0.0, lost = 0 }
    log("walker: player %d at %s (%s): somebody follows them: npc %s (%s), bucket %s, task %s", id, fmtPos(me), tostring(text), tostring(npc), tostring(def.record or def.template), tostring(def.bucket), tostring(task))
    run()
    return true
end

RegisterCommand(COMMAND, function(src)
    src = tonumber(src) or 0
    if src <= 0 then
        local n = 0
        for id, w in pairs(list) do n = n + 1 log("walker: player %d's, %s", id, (told(w))) end
        log("walker %s: %s; %d under way", VERSION, usable and "ready: an operator on the station types /" .. COMMAND or "off: this server has no Open77.npcs", n)
        return
    end
    if not usable then return notify(src, "error", "This server has no NPCs of its own (Open77.npcs).", 6000) end
    if list[src] then return away(src, "sent away") end
    local ok, why = bring(src)
    if not ok then
        log("walker: player %d: %s", src, tostring(why))
        return notify(src, "error", "Nobody comes: " .. tostring(why) .. ".", 7000)
    end
    notify(src, "info", "Somebody follows you now. Walk through the palace; /" .. COMMAND .. " again sends them away.", 8000)
end, true)

AddEventHandler("onNpcTaskState", function(npc, task, status, reason)
    for id, w in pairs(list) do
        if w.npc == npc and w.taskId == task then
            local now = tostring(status) .. (reason and reason ~= "" and (" (" .. tostring(reason) .. ")") or "")
            if now ~= w.task then log("walker: player %d's: the game says %s", id, now) end
            w.task = now
        end
    end
end)
AddEventHandler("playerDropped", function() away(tonumber(source) or -1, "the player left", true) end)
AddEventHandler("onResourceStop", function(name) if name == nil or name == GetCurrentResourceName() then for id in pairs(list) do away(id, "the resource stops", true) end end end)

log("walker %s: %s", VERSION, usable and ("ready: /" .. COMMAND .. " (operators): somebody follows you over the palace's walking map") or "off (this server has no Open77.npcs)")
