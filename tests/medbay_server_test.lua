-- crystal_palace server: the Medbay patches up whoever walks in (server/medbay.lua, r20). Run by run_tests.py after
-- harness.lua, shared/station.lua and shared/config.lua, with server/main.lua and server/medbay.lua. Players are fake
-- positions; Open77.players.restoreHealth is recorded (and can refuse, the way the platform does for a dead player).
local cfg = CrystalPalace.config
local L = CrystalPalace.layout
local P = {}             -- playerId -> { pos = {x,y,z}, bucket = n }
local notes = {}
local allowedPerms = {}
local healed = {}        -- the restoreHealth calls, in order: player ids
local refuse = {}        -- playerId -> the reason restoreHealth answers instead

local shipped = {}
for k, v in pairs(cfg.medbay or {}) do shipped[k] = v end

Open77 = {
    ready = { isReady = function(id) return P[id] ~= nil end },
    players = {
        position = function(id)
            local p = P[id]
            if not p then return nil end
            return { x = p.pos.x, y = p.pos.y, z = p.pos.z, bucket = p.bucket }
        end,
        positions = function()
            local out = {}
            for id, p in pairs(P) do out[id] = { x = p.pos.x, y = p.pos.y, z = p.pos.z, bucket = p.bucket } end
            return out
        end,
        get = function(id)
            local p = P[id]
            if not p then return nil end
            return { id = id, position = { x = p.pos.x, y = p.pos.y, z = p.pos.z } }
        end,
        teleport = function() return nil, "not in this test" end,
        restoreHealth = function(id)
            healed[#healed + 1] = id
            if refuse[id] then return false, refuse[id] end
            if not P[id] then return false, "invalid_player" end
            return true
        end,
    },
    routingBuckets = {
        getPlayer = function(id) return P[id] and P[id].bucket or nil end,
        setPlayer = function(id, b) if not P[id] then return false, "invalid_player" end P[id].bucket = b return true end,
    },
    notifications = { send = function(id, n) notes[id] = notes[id] or {} table.insert(notes[id], n.message) return 1 end },
    acl = { isAllowed = function(id, perm) return allowedPerms[id] ~= nil and allowedPerms[id][perm] == true end },
    environment = { setTime = function() return nil, "environment_unavailable" end },
}
function TriggerClientEvent(name, target, payload)
    table.insert(H.sent, { name = name, to = target, payload = payload, at = H.now })
    return true
end

local T = {}
function T.run()
local results = {}
local function check(name, cond, detail)
    results[#results + 1] = { name = name, ok = cond and true or false, detail = detail }
end
local function count(t, id) local n = 0 for _, v in ipairs(t) do if v == id then n = n + 1 end end return n end
local function lastNote(pid) local n = notes[pid] or {} return n[#n] end

-- the Medbay and the Food Hall next to it, from the layout (design frame + the shift)
local S = L.shift
local function ringPt(th, r, z)
    local t = math.rad(th)
    return { x = -15000.0 + r * math.cos(t) + S.x, y = -5000.0 + r * math.sin(t) + S.y, z = z + S.z }
end
local MB = ringPt(135.0, 424.5, 4042.1)
local MB2 = ringPt(138.5, 418.0, 4042.1)
local FOOD = ringPt(110.0, 424.5, 4042.1)
local CQ = ringPt(178.0, 423.0, 4042.1)
local _, sMB = CrystalPalace.describe(MB)
local _, sFood = CrystalPalace.describe(FOOD)
local _, sCQ = CrystalPalace.describe(CQ)
check("r20: the station knows the Medbay (MB) past the Food Hall, the Palace Core (RC) and the crew quarters (CQ, guarded 'crew')",
    sMB and sMB.id == "MB" and sFood and sFood.id == "L8" and sCQ and sCQ.id == "CQ" and sCQ.guard == "crew",
    { sMB and sMB.id, sFood and sFood.id, sCQ and sCQ.id, sCQ and sCQ.guard })
local _, sRC = CrystalPalace.describe(ringPt(156.0, 430.0, 4050.0))
check("r20: the Palace Core's sector reaches the hall's full height", sRC and sRC.id == "RC", sRC and sRC.id)
check("r20: the shipped settings: on, sector MB, after 3 s, once a minute, every second, /cp_medbay",
    shipped.enabled == true and shipped.sector == "MB" and shipped.afterMs == 3000 and shipped.everyMs == 60000
    and shipped.checkMs == 1000 and shipped.command == "cp_medbay" and cfg.guards.crew and cfg.guards.crew.action == "eject")

H.run(H.now + 1500)
check("r20: the start line names the sector and the timings",
    H.find("medbay: on %-%- sector MB, patched up after 3%.0 s inside, at most once every 60 s") ~= nil)

-- 1. a player walks in: nothing for the first seconds, then patched up once and told so
P[1] = { pos = MB, bucket = 0 }
P[3] = { pos = FOOD, bucket = 0 }
local t0 = H.now
H.run(H.now + 1100)
check("r20: coming in is logged", H.find("medbay: player 1 came in at ") ~= nil)
check("r20: not patched up in the first second", count(healed, 1) == 0, healed)
H.run(t0 + 4600)
check("r20: patched up after 3 s inside, once", count(healed, 1) == 1, healed)
check("r20: the player is told", lastNote(1) == "Medbay: you are patched up.", notes[1])
check("r20: and it is logged", H.find("medbay: player 1 at .- patched up %(health filled%)") ~= nil)
-- 2. staying on: not again within the minute; again after it
H.run(t0 + 40000)
check("r20: staying 40 s: still once", count(healed, 1) == 1, count(healed, 1))
H.run(t0 + 66000)
check("r20: after a minute inside: patched up again", count(healed, 1) == 2, count(healed, 1))
-- 3. a player next door (the Food Hall) is never patched up
check("r20: nobody outside the Medbay is patched up", count(healed, 3) == 0)
-- 4. a refusal (the platform will not revive a dead player): logged with its reason, no notice, not retried at once
refuse[2] = "player_dead"
P[2] = { pos = MB2, bucket = 0 }
local t2 = H.now
H.run(t2 + 4500)
check("r20: a refusal is logged with its reason", H.find("medbay: player 2 at .- NOT patched up: player_dead") ~= nil)
check("r20: no notice for a refusal", notes[2] == nil, notes[2])
H.run(t2 + 30000)
check("r20: a refusal is not retried within the minute", count(healed, 2) == 1, count(healed, 2))
-- 5. leaving, coming back later: a new visit, patched up again only once the minute since the last is up
P[1].pos = FOOD
H.run(H.now + 1500)
check("r20: leaving is logged", H.find("medbay: player 1 left") ~= nil)
-- 6. the summary line, the operator's switch
check("r20: a summary line once a minute", H.find("medbay: last minute: %d+ visit%(s%), %d+ patched up, %d+ refused") ~= nil)
H.command("cp_medbay", 0, { "off" })
P[1].pos = MB
local n1 = count(healed, 1)
H.run(H.now + 90000)
check("r20: /cp_medbay off: nobody is patched up", count(healed, 1) == n1, count(healed, 1))
H.command("cp_medbay", 0, { "on" })
H.run(H.now + 5000)
check("r20: /cp_medbay on: patched up again", count(healed, 1) == n1 + 1, count(healed, 1))
check("r20: the switch and the status are logged", H.find("medbay: turned off by the console") ~= nil
    and H.find("medbay: status: Medbay on: %d+ inside now") ~= nil)
-- 7. a player who leaves the server: forgotten
source = 1
for _, fn in ipairs(H.handlers["playerDropped"] or {}) do fn() end
P[1] = nil
H.run(H.now + 2000)
check("r20: no errors in the server's tasks", (H.errors or 0) == 0, H.errors)
return results
end
return T
