-- crystal_palace server: r45 -- /cp_walker, somebody who follows an operator over the walking map (server/walker.lua). Run by run_tests.py after
-- harness.lua, shared/station.lua and shared/config.lua, with server/main.lua. Open77.npcs is played by a stand-in that keeps its manners: an NPC
-- is the server's, a follow task walks it 1.5 m a second towards its player -- when its game has a walking map (MAPPED).
local NONPCS = NO_NPCS == true
local P, B = {}, {}
local notes, made, gone = {}, {}, {}
local N, nextId = {}, 9007199254740000
local MAPPED, refuse = true, nil
Open77 = {
    ready = { isReady = function(id) return P[id] ~= nil end },
    players = {
        position = function(id) local p = P[id] return p and { x = p.x, y = p.y, z = p.z } or nil end,
        positions = function() local o = {} for id, p in pairs(P) do o[id] = { x = p.x, y = p.y, z = p.z } end return o end,
        get = function(id) return P[id] and { id = id } or nil end,
        teleport = function() return nil, "not here" end,
    },
    routingBuckets = { getPlayer = function(id) return B[id] or 7 end, setPlayer = function() return true end },
    notifications = { send = function(id, n) notes[id] = notes[id] or {} table.insert(notes[id], n.message) return 1 end },
    acl = { isAllowed = function() return false end },
    environment = { setTime = function() return nil, "environment_unavailable" end },
}
function TriggerClientEvent() return true end
if not NONPCS then
    Open77.npcs = {
        ai = { tasks = 1 }, damage = { immortal = 2, mortal = 0 },
        create = function(d)
            assert(type(d.position) == "table" and type(d.position.x) == "number" and type(d.bucket) == "number" and (d.template or d.record))
            if refuse then local why = refuse refuse = nil return nil, why end
            nextId = nextId + 1
            N[nextId] = { id = nextId, x = d.position.x, y = d.position.y, z = d.position.z, yaw = d.yaw, bucket = d.bucket, authorityPlayerId = 1 }
            made[#made + 1] = { id = nextId, def = d }
            return nextId
        end,
        get = function(id) local n = N[id] if not n then return nil end local o = {} for k, v in pairs(n) do o[k] = v end return o end,
        setTransform = function(id, t) local n = N[id] if not n then return false end n.x, n.y, n.z = t.position.x, t.position.y, t.position.z return true end,
        remove = function(id) gone[#gone + 1] = id local had = N[id] ~= nil N[id] = nil return had end,
        tasks = {
            follow = function(id, target, o)
                local n = N[id]
                assert(n and target.type == "player" and P[target.id] and o.speed == "walk" and o.distance > 0 and o.onTargetLost == "wait")
                n.follows, n.keep, n.task = target.id, o.distance, 77
                return 77
            end,
        },
    }
end
-- the games' side: who follows walks
local function world()
    CreateThread(function()
        while true do
            Wait(100)
            for _, n in pairs(N) do
                local p = P[n.follows]
                if p and MAPPED and math.abs(p.z - n.z) < 3 then
                    local d = math.sqrt((p.x - n.x) ^ 2 + (p.y - n.y) ^ 2)
                    local go = math.min(0.15, math.max(0, d - n.keep))
                    if d > 0 then n.x, n.y, n.z = n.x + (p.x - n.x) / d * go, n.y + (p.y - n.y) / d * go, p.z end
                end
            end
        end
    end)
end
local function raise(name, ...) for _, fn in ipairs(H.handlers[name] or {}) do fn(...) end end

local T = {}
function T.run()
local results = {}
local function check(name, cond, detail) results[#results + 1] = { name = name, ok = cond and true or false, detail = detail } end
local hall = nil
for _, s in ipairs(CrystalPalace.layout.sectors) do if s.id == "L1" then hall = s end end
local function stand(id, x, y, z) P[id] = { x = x, y = y, z = z } end
local X, Y, Z = -15018.5, 10076.4, 15042.05                       -- the arrivals hall
if NONPCS then
    check("r45 walker: a server without NPCs of its own says so at the start", H.find("walker 1%.0%.0: off %(this server has no Open77%.npcs%)") ~= nil)
    stand(1, X, Y, Z)
    H.command("cp_walker", 1, {})
    H.run(H.now + 500)
    check("r45 walker: ... and to an operator who asks", notes[1] and notes[1][1]:find("no NPCs of its own") ~= nil, notes[1] and notes[1][1])
    check("r45 walker: no Lua errors", (H.errors or 0) == 0, H.errors)
    return results
end
world()
check("r45 walker: the start line", H.find("walker 1%.0%.0: ready: /cp_walker %(operators%)") ~= nil)
check("r45 walker: an operators' command", H.commands["cp_walker"] and H.commands["cp_walker"].restricted == true, H.commands["cp_walker"] and tostring(H.commands["cp_walker"].restricted))

-- in Night City: nobody comes
stand(1, -3564.8, 384.0, 32.9)
H.command("cp_walker", 1, {})
H.run(H.now + 500)
check("r45 walker: in Night City nobody comes, and the operator is told why", #made == 0 and notes[1][1]:find("not on the station") ~= nil, notes[1] and notes[1][1])

-- 60 m through the arrivals hall, as one walks
stand(1, X, Y, Z)
B[1] = 7
H.command("cp_walker", 1, {})
H.run(H.now + 1500)
check("r45 walker: on the station somebody harmless appears where the operator stands, in their bucket, and follows them",
    #made == 1 and made[1].def.template == "civilian_female_relaxed_01" and made[1].def.bucket == 7 and made[1].def.damagePolicy == 2 and made[1].def.aiMode == 1
    and made[1].def.persistent == false and N[made[1].id] and N[made[1].id].follows == 1, made[1] and made[1].def.template)
for _ = 1, 400 do P[1].x = P[1].x + 0.15 H.run(H.now + 100) end
check("r45 walker: where the two are is in the log", H.find("walker: player 1 at .-, theirs %d+%.%d m behind at .-: %d+ m and %d+ m walked; simulated by player 1") ~= nil)
raise("onNpcTaskState", made[1].id, 77, "executing", "")
raise("onNpcTaskState", made[1].id, 78, "failure", "another task")
check("r45 walker: what the game says of the task is in the log, another's is not", H.find("walker: player 1's: the game says executing$") ~= nil and not H.find("another task"))
H.command("cp_walker", 1, {})
H.run(H.now + 500)
local line = select(2, H.find("walker: player 1's goes %(sent away%)")) or ""
check("r45 walker: asked again they go, and the log says how it was: " .. line:gsub("^.-%): ", ""),
    line:find("you walked [56]%d m, they walked 5%d m, at most %d+ m behind: the walking map works") ~= nil and #gone == 1 and next(N) == nil, line)
check("r45 walker: the operator reads it too", notes[1][#notes[1]]:find("the walking map works") ~= nil)

-- no map in the game: they stand
MAPPED = false
H.command("cp_walker", 1, {})
H.run(H.now + 1500)
for _ = 1, 300 do P[1].x = P[1].x - 0.15 H.run(H.now + 100) end
H.command("cp_walker", 1, {})
H.run(H.now + 500)
check("r45 walker: one who does not follow is called that", H.find("THEY DID NOT FOLLOW") ~= nil and notes[1][#notes[1]]:find("THEY DID NOT FOLLOW") ~= nil, notes[1][#notes[1]])
MAPPED = true

-- up in a lift: lost, put beside the operator again
H.command("cp_walker", 1, {})
H.run(H.now + 1500)
for _ = 1, 100 do P[1].x = P[1].x + 0.15 H.run(H.now + 100) end
P[1] = { x = -15004.44, y = 10923.9, z = 15192.05 }
H.run(H.now + 7000)
local n = N[made[#made].id]
check("r45 walker: lost at a lift, they are put beside the operator again, and the count does not take it for a walk",
    H.find("walker: player 1's was .- off and 150%.0 m below: put beside them again %(true%)") ~= nil and n and math.abs(n.z - 15192.05) < 0.1, n and n.z)
for _ = 1, 100 do P[1].x = P[1].x + 0.15 H.run(H.now + 100) end
-- down to the city: they go
P[1] = { x = -3564.8, y = 384.0, z = 32.9 }
H.run(H.now + 1500)
line = select(2, H.find("walker: player 1's goes %(off the station%)")) or ""
check("r45 walker: off the station they go: " .. line:gsub("^.-%): ", ""), line:find("you walked [23]%d m, they walked 2%d m, .-lost 1 time") ~= nil and next(N) == nil, line)

-- two operators at once; one leaves; a refusal; the time
stand(1, X, Y, Z) stand(2, X + 5, Y, Z)
B[2] = 7731
H.command("cp_walker", 1, {}) H.command("cp_walker", 2, {})
H.run(H.now + 1500)
check("r45 walker: one for each operator, in the bucket the operator is in", made[#made].def.bucket == 7731 and made[#made - 1].def.bucket == 7)
CreateThread(function() source = 2 for _, fn in ipairs(H.handlers["playerDropped"] or {}) do fn("bye") end end)
H.run(H.now + 1500)
P[2] = nil
H.run(H.now + 1500)
local left = 0
for _ in pairs(N) do left = left + 1 end
check("r45 walker: a player who leaves takes theirs along, the other's stays", left == 1 and H.find("walker: player 2's goes %(the player left%)") ~= nil, left)
H.run(H.now + 11 * 60000)
check("r45 walker: after ten minutes they go by themselves", next(N) == nil and H.find("walker: player 1's goes %(its time is over%)") ~= nil)
refuse = "npc_limit"
H.command("cp_walker", 1, {})
H.run(H.now + 1500)
check("r45 walker: a server that makes nobody: the reason, in the log and to the operator",
    H.find("the server made nobody: npc_limit") ~= nil and notes[1][#notes[1]]:find("npc_limit") ~= nil and next(N) == nil)
H.command("cp_walker", 0, {})
H.run(H.now + 500)
check("r45 walker: from the console: the state", H.find("walker 1%.0%.0: ready: an operator on the station types /cp_walker; 0 under way") ~= nil)
H.command("cp_walker", 1, {})
H.run(H.now + 1500)
raise("onResourceStop", "crystal_palace")
check("r45 walker: the resource stopping takes everybody away", next(N) == nil)
H.run(H.now + 3000)
check("r45 walker: no Lua errors", (H.errors or 0) == 0 and not H.find("walker: ERROR"), H.errors)
return results
end

return T
