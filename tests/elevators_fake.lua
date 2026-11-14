-- A stand-in for Open77's network elevators on the server (Open77.Server.Core/Elevators/ElevatorAuthorityService.cs and
-- the Open77.elevators Lua table of op77.223), for tests/lifts_e2e.py:
--   * adopt: one elevator per (engine hash, bucket); adopting the same definition again from the same resource returns
--     the same id; another owner, position or floor count raises "elevator_already_adopted" (an error, as on the server);
--   * goTo/teleport/remove/get/all for the owning resource; Lua events with STRING arguments, as the server raises them;
--   * player requests (a game's button press): same bucket, within 18 m ACROSS of the adopted point, idle, powered --
--     then a trip with the server's 60 s limit that ends early when the game of the player who sent it reports the
--     arrival (only while that game still has the lift's state);
--   * interest: a player's game gets an elevator's state within 225 m (3-D) of its adopted point, in its bucket, and
--     keeps it up to 275 m; a bucket change drops them all.
-- Run after harness.lua, before the resource's scripts.
FAKE = { lifts = {}, byNative = {}, nextId = 1, nextRev = 0, visible = {}, events = {}, speed = {}, owner = nil,
         playerBucket = {}, deaf = {} }   -- deaf: players whose games never receive a state (a test of the warning)
local RES = "crystal_palace"
local IN, OUT, ACROSS, LIMIT_MS = 225.0, 275.0, 18.0, 60000

local function rev() FAKE.nextRev = FAKE.nextRev + 1 return FAKE.nextRev end
local function note(kind, ...) FAKE.events[#FAKE.events + 1] = { kind = kind, at = H.now, ... } end
local function changed(e)
    note("state", e.id, e.phase, e.activeFloor, e.targetFloor)
    TriggerEvent("onElevatorStateChanged", tostring(e.id), tostring(e.revision), tostring(e.bucket), e.phase,
        tostring(e.activeFloor), tostring(e.targetFloor))
end
local function norm(engine)
    if type(engine) ~= "string" then error("entity id must be an integer or hexadecimal string") end
    local h = engine:match("^%s*0[xX](%x+)%s*$")
    if not h or #h > 16 or not h:find("[1-9a-fA-F]") then error("invalid entity id") end
    return "0x" .. ("0"):rep(16 - #h) .. h:upper()
end
local function snapshot(e)
    return { id = e.id, resource = e.resource, engineEntity = e.engineEntity, bucket = e.bucket, floorCount = e.floorCount,
             x = e.x, y = e.y, z = e.z, phase = e.phase, activeFloor = e.activeFloor, originFloor = e.originFloor,
             targetFloor = e.targetFloor, travelMs = e.travelMs, flags = e.flags, revision = e.revision }
end

function FAKE.adopt(def, resource)
    assert(type(def) == "table", "elevator definition expected")
    resource = resource or FAKE.owner or RES
    local position = def.position or def
    local engine = norm(def.engineEntity)
    local x, y, z = position.x, position.y, position.z
    assert(type(x) == "number" and type(y) == "number" and type(z) == "number", "number expected")
    local bucket = def.bucket or 0
    local floorCount = assert(def.floorCount, "elevator floorCount expected")
    local initial = def.initialFloor or 0
    if initial < 0 or initial >= floorCount then error("Specified argument was out of the range of valid values. (Parameter 'initialFloor')") end
    local key = engine .. "/" .. bucket
    local existing = FAKE.byNative[key]
    if existing then
        local e = FAKE.lifts[existing]
        if e.resource == resource and e.floorCount == floorCount and e.x == x and e.y == y and e.z == z then return e.id end
        error("System.InvalidOperationException: elevator_already_adopted")
    end
    local id = FAKE.nextId
    FAKE.nextId = id + 1
    local e = { id = id, resource = resource, engineEntity = engine, bucket = bucket, x = x, y = y, z = z,
                floorCount = floorCount, phase = "idle", activeFloor = initial, originFloor = initial, targetFloor = initial,
                travelMs = 0, flags = def.flags or 5, revision = rev() }
    FAKE.lifts[id], FAKE.byNative[key] = e, id
    note("adopt", id, engine, z, initial)
    changed(e)
    return id
end

local function startTrip(e, floor, travelMs, owner)
    e.phase, e.originFloor, e.targetFloor, e.travelMs = "moving", e.activeFloor, floor, travelMs
    e.arrivesAt, e.owner, e.revision = H.now + travelMs, owner, rev()
    e.flags = e.flags | 8
    changed(e)
    if owner then
        -- the native trip in the owner's game: distance / speed + a second; it says "arrived" if it still has the state
        local from = FAKE.floorZ and FAKE.floorZ[e.engineEntity] and FAKE.floorZ[e.engineEntity][e.originFloor + 1] or 0
        local to = FAKE.floorZ and FAKE.floorZ[e.engineEntity] and FAKE.floorZ[e.engineEntity][floor + 1] or 0
        local native = math.abs(to - from) / (FAKE.speed[e.engineEntity] or 10) * 1000 + 1000
        local revAt = e.revision
        SetTimeout(native, function()
            if FAKE.lifts[e.id] == e and e.revision == revAt and e.phase == "moving" and FAKE.visible[owner]
                and FAKE.visible[owner][e.id] then
                note("arrived", e.id, owner)
                e.phase, e.activeFloor, e.originFloor, e.travelMs, e.arrivesAt, e.owner = "idle", e.targetFloor,
                    e.targetFloor, 0, nil, nil
                e.flags = e.flags & ~8
                e.revision = rev()
                changed(e)
            end
        end)
    end
end

function FAKE.goTo(id, floor, options, resource)
    local e = FAKE.lifts[id]
    if not e or e.resource ~= (resource or RES) then return false end
    options = options or {}
    if floor < 0 or floor >= e.floorCount then error("floor out of range") end
    local travelMs = options.travelMs or 8000
    if travelMs < 100 or travelMs > 3600000 then error("travel out of range") end
    if e.phase ~= "idle" and options.force ~= true then return false end
    if floor == e.activeFloor and e.phase == "idle" then return true end
    startTrip(e, floor, travelMs, nil)
    return true
end

function FAKE.teleport(id, floor)
    local e = FAKE.lifts[id]
    if not e or e.resource ~= RES then return false end
    e.phase, e.activeFloor, e.originFloor, e.targetFloor, e.travelMs, e.arrivesAt, e.owner = "idle", floor, floor, floor, 0, nil, nil
    e.revision = rev()
    changed(e)
    return true
end

function FAKE.remove(id, resource, reason)
    local e = FAKE.lifts[id]
    if not e or e.resource ~= (resource or RES) then return false end
    FAKE.lifts[id] = nil
    FAKE.byNative[e.engineEntity .. "/" .. e.bucket] = nil
    e.revision = rev()
    note("remove", id, e.engineEntity)
    TriggerEvent("onElevatorRemoved", tostring(id), tostring(e.revision), tostring(reason or 0))
    for _, set in pairs(FAKE.visible) do set[id] = nil end
    return true
end

-- a game's button press on a lift it shows synced (the platform turns it into this request)
function FAKE.request(player, id, floor)
    local e = FAKE.lifts[id]
    if not e then return "NotFound" end
    local p = Open77.players.position(player)
    if not p then return "PlayerUnavailable" end
    if p.bucket ~= e.bucket then return "WrongBucket" end
    local dx, dy = p.x - e.x, p.y - e.y
    if dx * dx + dy * dy > ACROSS * ACROSS then return "TooFar" end
    if e.flags & 1 == 0 then return "Disabled" end
    if floor < 0 or floor >= e.floorCount then return "InvalidFloor" end
    if e.phase ~= "idle" then return "AlreadyMoving" end
    if floor == e.activeFloor then return "Accepted" end
    startTrip(e, floor, LIMIT_MS, player)
    return "Accepted"
end

-- every 50 ms: trips that reached the server's clock; every 100 ms: who gets which elevator's state
CreateThread(function()
    local n = 0
    while true do
        Wait(50)
        for _, e in pairs(FAKE.lifts) do
            if e.phase == "moving" and e.arrivesAt and e.arrivesAt <= H.now then
                note("deadline", e.id)
                e.phase, e.activeFloor, e.originFloor, e.travelMs, e.arrivesAt, e.owner = "idle", e.targetFloor,
                    e.targetFloor, 0, nil, nil
                e.flags = e.flags & ~8
                e.revision = rev()
                changed(e)
            end
        end
        n = n + 1
        if n % 2 == 0 then
            for pid, p in pairs(Open77.players.positions()) do
                local set = FAKE.visible[pid] or {}
                FAKE.visible[pid] = set
                if FAKE.playerBucket[pid] ~= p.bucket then
                    for id in pairs(set) do set[id] = nil note("out", pid, id, "bucket") end
                    FAKE.playerBucket[pid] = p.bucket
                end
                for id, e in pairs(FAKE.deaf[pid] and {} or FAKE.lifts) do
                    local dx, dy, dz = p.x - e.x, p.y - e.y, p.z - e.z
                    local d = math.sqrt(dx * dx + dy * dy + dz * dz)
                    local r = set[id] and OUT or IN
                    local yes = e.bucket == p.bucket and d <= r
                    if yes and not set[id] then set[id] = true note("in", pid, id, d)
                    elseif not yes and set[id] then set[id] = nil note("out", pid, id, d) end
                end
            end
        end
    end
end)

Open77 = Open77 or {}
Open77.elevators = {
    flags = { powered = 1, locked = 2, interactionAllowed = 4, doorsClosed = 8 },
    adopt = function(def) return FAKE.adopt(def) end,
    goTo = function(id, floor, options) return FAKE.goTo(id, floor, options) end,
    call = function(id, floor, options) return FAKE.goTo(id, floor, options) end,
    teleport = function(id, floor) return FAKE.teleport(id, floor) end,
    remove = function(id) return FAKE.remove(id) end,
    get = function(id) local e = FAKE.lifts[id] return e and snapshot(e) or nil end,
    all = function(bucket)
        local out = {}
        for _, e in pairs(FAKE.lifts) do if bucket == nil or e.bucket == bucket then out[#out + 1] = snapshot(e) end end
        table.sort(out, function(a, b) return a.id < b.id end)
        return out
    end,
}
