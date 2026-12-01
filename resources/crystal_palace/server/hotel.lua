-- Crystal Palace (server): the Grand Hotel -- 500 numbered rooms in the resort ring's north half, plus the older suites.
--
-- Every room is a private copy. Whoever stands in a room is moved into a routing bucket of their own, so a thousand
-- players never run into each other inside one; the owner of a room and the players they invited share the owner's
-- copy instead (bucket roomBucketBase + room number). Back in the corridor, or anywhere else on the station, a player
-- returns to the station's bucket. The world itself is the same for everybody: only who sees whom changes.
--
-- Commands (everyone, on the station): /room            check in (the lowest free number) or go back to your room
--                                       /room leave      check out
--                                       /room invite <id>, /room uninvite <id>, /room visit <id>, /room info
-- Operators: /cp_rooms -- the hotel's state in the server log.
-- Every check-in, check-out, invitation and bucket move is logged as "[crystal_palace] hotel: ...", failures with
-- their reason; cp_status adds a hotel summary.
local cfg = CrystalPalace.config
local hcfg = cfg.hotel
local layout = CrystalPalace.layout
local H = layout.hotel
local log, notify, fmtPos = CrystalPalace.log, CrystalPalace.notify, CrystalPalace.fmtPos

local owner = {}        -- room number -> playerId
local roomOf = {}       -- playerId -> room number
local invited = {}      -- room number -> { [playerId] = true }
local standing = {}     -- playerId -> what the player stands in: room number, "suite" or nil
local skyBuckets = {}   -- bucket -> true once the server set its sky
local noted = {}        -- one-off notes (missing APIs, foreign buckets)
local stats = { checkins = 0, checkouts = 0, moves = 0, failures = 0, invites = 0, visits = 0 }

local function noteOnce(key, fmt, ...)
    if noted[key] then return end
    noted[key] = true
    log(fmt, ...)
end

-- the routing-bucket API (nil on a server without one: then nobody is moved and the hotel says so once)
local function buckets()
    local rb = Open77.routingBuckets
    return type(rb) == "table" and type(rb.getPlayer) == "function" and rb or nil
end

local function roomBucket(n) return hcfg.roomBucketBase + n end
local function privateBucket(pid) return hcfg.privateBucketBase + pid end
local function isOurs(b)
    if type(b) ~= "number" then return false end
    return b == cfg.bucket or (b > hcfg.roomBucketBase and b <= hcfg.roomBucketBase + #H.rooms)
        or (b > hcfg.privateBucketBase and b <= hcfg.privateBucketBase + hcfg.maxPlayerId)
end

-- The space sky for a bucket on servers with an environment authority (the players' games hold it either way).
local function bucketSky(b)
    if skyBuckets[b] or b == cfg.bucket then return end
    local env = Open77.environment
    if type(env) ~= "table" or type(env.setTime) ~= "function" then return end
    local e = cfg.environment
    local ok, state = pcall(env.setTime, e.hour, e.minute, e.second, b)
    if ok and state then
        pcall(env.setTimeFrozen, true, b)
        pcall(env.setWeather, e.weather, 0, b)
        pcall(env.setWeatherFrozen, true, b)
        skyBuckets[b] = true
    end
end

--- The bucket a player at pos belongs in, and what they stand in (room number, "suite", or nil).
local function desired(pid, pos)
    local room = CrystalPalace.hotelRoomAt(pos)
    if room == "suite" then return privateBucket(pid), "suite" end
    if type(room) == "number" then
        local o = owner[room]
        if o == pid or (o ~= nil and invited[room] ~= nil and invited[room][pid]) then return roomBucket(room), room end
        return privateBucket(pid), room
    end
    return cfg.bucket, nil
end

local function label(key)
    if key == nil then return "the station" end
    if key == "suite" then return "a suite" end
    return "room " .. tostring(key)
end

--- Put a player into the bucket their position calls for. fromAny: also when they are in a bucket that is not ours
--- (a rejoin lands in bucket 0). Returns the bucket they are in afterwards (or nil).
local function update(pid, pos, why, fromAny)
    pid = tonumber(pid)
    if not pid or not H or type(pos) ~= "table" or not CrystalPalace.onStation(pos) then return nil end
    local rb = buckets()
    if not rb then
        noteOnce("norb", "hotel: this server has no Open77.routingBuckets.getPlayer: rooms are not private copies")
        return nil
    end
    local want, key = desired(pid, pos)
    local okB, cur = pcall(rb.getPlayer, pid)
    cur = okB and cur or nil
    local was = standing[pid]
    standing[pid] = key
    if cur == want then
        if was ~= key then log("hotel: player %d now in %s (bucket %s already right, %s)", pid, label(key), tostring(cur), why) end
        return cur
    end
    if not fromAny and not isOurs(cur) then
        noteOnce("foreign" .. pid .. ":" .. tostring(cur), "hotel: player %d stands in %s but is in bucket %s (not the "
            .. "station's): leaving them there", pid, label(key), tostring(cur))
        return cur
    end
    local set = rb.setPlayer
    local ok, res, reason
    if type(set) == "function" then
        ok, res, reason = pcall(set, pid, want)
    else
        -- an older server without the seamless bucket change: a teleport on the spot carries the bucket
        noteOnce("noset", "hotel: this server has no routingBuckets.setPlayer; moving buckets with a teleport on the spot")
        ok, res, reason = pcall(Open77.players.teleport, pid, { x = pos.x, y = pos.y, z = pos.z },
            { bucket = want, fade = false })
    end
    if not ok or res == false or (res == nil and reason ~= nil) then
        stats.failures = stats.failures + 1
        log("hotel: player %d in %s: bucket %s -> %d FAILED: %s (%s)", pid, label(key), tostring(cur), want,
            tostring(ok and reason or res), why)
        return cur
    end
    stats.moves = stats.moves + 1
    bucketSky(want)
    local okA, after = pcall(rb.getPlayer, pid)
    log("hotel: player %d entered %s: bucket %s -> %d%s (%s) at %s", pid, label(key), tostring(cur), want,
        (okA and after == want) and "" or (" -- reads back " .. tostring(okA and after or "?")), why, fmtPos(pos))
    return want
end
CrystalPalace.hotelUpdate = update

-- everyone standing in room n (by the last position the hotel saw), re-checked after its owner or guests changed
local function recheckRoom(n, why)
    for id, pos in pairs(Open77.players.positions() or {}) do
        local pid = tonumber(id)
        if pid and standing[pid] == n then update(pid, pos, why) end
    end
end

local function spawnOf(n)
    local r = H.rooms[n]
    return r and { x = r.x, y = r.y, z = r.z, heading = r.heading } or nil
end

local function goToRoom(pid, n, why, onDone)
    local dest = spawnOf(n)
    if not dest then return false, "no such room" end
    local o = owner[n]
    local b = (o == pid or (o and invited[n] and invited[n][pid])) and roomBucket(n) or privateBucket(pid)
    bucketSky(b)
    return CrystalPalace.travel(pid, { pos = dest, bucket = b, label = "room " .. n }, why, onDone)
end

local function release(n, why)
    local o = owner[n]
    if not o then return end
    owner[n], invited[n] = nil, nil
    if roomOf[o] == n then roomOf[o] = nil end
    stats.checkouts = stats.checkouts + 1
    log("hotel: room %d released (%s); %d rooms taken", n, why, (function() local c = 0 for _ in pairs(owner) do c = c + 1 end return c end)())
    recheckRoom(n, "room " .. n .. " released")
end

local function freeRoom()
    for n = 1, #H.rooms do
        if owner[n] == nil then return n end
    end
    return nil
end

local function taken()
    local c = 0
    for _ in pairs(owner) do c = c + 1 end
    return c
end

-- ------------------------------------------------------------------ /room
local function help(pid)
    notify(pid, "info", "/" .. hcfg.command .. " checks you in or takes you to your room.  /" .. hcfg.command ..
        " leave  /" .. hcfg.command .. " invite <id>  /" .. hcfg.command .. " visit <id>  /" .. hcfg.command .. " info", 9000)
end

RegisterCommand(hcfg.command, function(source, args)
    local pid = tonumber(source)
    if not pid or pid == 0 then log("hotel: /%s is for players", hcfg.command) return end
    local sub = type(args) == "table" and tostring(args[1] or ""):lower() or ""
    local pos = Open77.players.position(pid)
    if sub == "help" then help(pid) return end
    if sub == "info" then
        local n = roomOf[pid]
        local guests = {}
        for g in pairs(n and invited[n] or {}) do guests[#guests + 1] = tostring(g) end
        log("hotel: player %d asked: room %s, guests [%s], stands in %s", pid, tostring(n), table.concat(guests, ","),
            label(standing[pid]))
        notify(pid, "info", n and ("Your room: %d. Guests: %s."):format(n, #guests > 0 and table.concat(guests, ", ") or "none")
            or "You have no room. Type /" .. hcfg.command .. " to check in.", 8000)
        return
    end
    if sub == "leave" or sub == "checkout" then
        local n = roomOf[pid]
        if not n then notify(pid, "info", "You have no room.") return end
        release(n, "player " .. pid .. " checked out")
        notify(pid, "success", ("You checked out of room %d."):format(n))
        return
    end
    if sub == "invite" or sub == "uninvite" then
        local n = roomOf[pid]
        local guest = tonumber(args[2])
        if not n then notify(pid, "error", "Check in first: /" .. hcfg.command) return end
        if not guest or guest == pid or not Open77.players.position(guest) then
            notify(pid, "error", "Who? /" .. hcfg.command .. " " .. sub .. " <player id>") return
        end
        invited[n] = invited[n] or {}
        if sub == "invite" then
            local count = 0
            for _ in pairs(invited[n]) do count = count + 1 end
            if count >= hcfg.maxInvites and not invited[n][guest] then
                notify(pid, "error", ("Room %d already has %d guests."):format(n, count)) return
            end
            invited[n][guest] = true
            stats.invites = stats.invites + 1
            log("hotel: player %d invited player %d to room %d", pid, guest, n)
            notify(pid, "success", ("Player %d can now join you in room %d."):format(guest, n))
            notify(guest, "info", ("Player %d invited you to room %d of the Grand Hotel. Walk in, or type /%s visit %d.")
                :format(pid, n, hcfg.command, pid), 9000)
        else
            invited[n][guest] = nil
            log("hotel: player %d uninvited player %d from room %d", pid, guest, n)
            notify(pid, "info", ("Player %d is no longer your guest."):format(guest))
        end
        recheckRoom(n, "guests of room " .. n .. " changed")
        return
    end
    if not pos or not CrystalPalace.onStation(pos) then
        notify(pid, "info", "The Grand Hotel is on the Crystal Palace. Take the shuttle at NCX Spaceport (/" ..
            cfg.shuttle.command .. ").", 8000)
        log("hotel: player %d asked for a room away from the station (%s)", pid, fmtPos(pos))
        return
    end
    if sub == "visit" then
        local host = tonumber(args[2])
        local n = host and roomOf[host]
        if not n then notify(pid, "error", "That player has no room.") return end
        if not (invited[n] and invited[n][pid]) then
            log("hotel: player %d tried to visit room %d of player %d without an invitation", pid, n, host)
            notify(pid, "error", ("Player %d has not invited you."):format(host)) return
        end
        stats.visits = stats.visits + 1
        local ok, why = goToRoom(pid, n, "visit room " .. n)
        if not ok then notify(pid, "error", "Not now: " .. tostring(why)) end
        return
    end
    if sub ~= "" then help(pid) return end
    local n = roomOf[pid]
    local fresh = false
    if not n then
        n = freeRoom()
        if not n then
            log("hotel: player %d asked for a room: the hotel is full (%d rooms)", pid, #H.rooms)
            notify(pid, "error", "The Grand Hotel is full. Try again later.") return
        end
        owner[n], roomOf[pid], invited[n], fresh = pid, n, {}, true
        stats.checkins = stats.checkins + 1
        log("hotel: player %d checked in to room %d; %d rooms taken", pid, n, taken())
    end
    local ok, why = goToRoom(pid, n, fresh and "check-in" or "back to the room", function(placed, reason)
        if placed then
            notify(pid, "success", fresh and ("Room %d is yours: a private copy, nobody walks in unless you invite them. /%s leave checks out.")
                :format(n, hcfg.command) or ("Welcome back to room %d."):format(n), 9000)
        else
            notify(pid, "error", "Could not reach your room: " .. tostring(reason))
        end
    end)
    if not ok then notify(pid, "error", "Not now: " .. tostring(why)) end
end, false)

RegisterCommand("cp_rooms", function(source)
    log("hotel: %d of %d rooms taken; check-ins %d, check-outs %d, bucket moves %d, failures %d, invitations %d, visits %d",
        taken(), #H.rooms, stats.checkins, stats.checkouts, stats.moves, stats.failures, stats.invites, stats.visits)
    for n = 1, #H.rooms do
        if owner[n] then
            local guests = {}
            for g in pairs(invited[n] or {}) do guests[#guests + 1] = tostring(g) end
            log("hotel: room %d owner %d guests [%s]", n, owner[n], table.concat(guests, ","))
        end
    end
    for id, p in pairs(standing) do
        log("hotel: player %d stands in %s", id, label(p))
    end
    if source and source ~= 0 then notify(source, "info", ("%d rooms taken (server log)."):format(taken())) end
end, true)

-- ------------------------------------------------------------------ the sweep, rejoins, disconnects
CreateThread(function()
    while true do
        Wait(hcfg.sweepMs)
        for id, pos in pairs(Open77.players.positions() or {}) do
            local pid = tonumber(id)
            -- r28b.2: a body the CCTV view put by a camera keeps its bucket until it is back (r31: and one riding NCART)
            if pid and CrystalPalace.bodyAway and CrystalPalace.bodyAway(pid) then -- luacheck: ignore 542
            elseif pid and CrystalPalace.onStation(pos) then update(pid, pos, "sweep")
            elseif pid and standing[pid] ~= nil then standing[pid] = nil end
        end
    end
end)

--- A player who rejoined standing in a room: back into the right copy where they stand. True when it was a room.
function CrystalPalace.hotelRejoin(pid, pos)
    local key = CrystalPalace.hotelRoomAt(pos)
    if key == nil then return false end
    local b = update(pid, pos, "rejoined in " .. label(key), true)
    log("hotel: player %d rejoined in %s: bucket %s", pid, label(key), tostring(b))
    return true
end

AddEventHandler("playerDropped", function()
    local pid = tonumber(source)
    if not pid then return end
    if roomOf[pid] then release(roomOf[pid], "player " .. pid .. " disconnected") end
    for n, guests in pairs(invited) do
        if guests[pid] then guests[pid] = nil end
    end
    standing[pid] = nil
end)

function CrystalPalace.hotelStatus()
    log("status: hotel %d/%d rooms taken, %d bucket moves, %d failures", taken(), #H.rooms, stats.moves, stats.failures)
end

exports("hotelRoomOf", function(playerId) return roomOf[tonumber(playerId) or -1] end)
exports("hotelRoomAt", function(x, y, z) return (CrystalPalace.hotelRoomAt({ x = x, y = y, z = z })) end)

AddEventHandler("onResourceStop", function(name)
    if name ~= GetCurrentResourceName() then return end
    local env = Open77.environment
    for b in pairs(skyBuckets) do
        if type(env) == "table" and type(env.clearBucket) == "function" then pcall(env.clearBucket, b) end
    end
    -- give everybody in a hotel copy back to the station's bucket
    local rb = buckets()
    if not rb or type(rb.setPlayer) ~= "function" then return end
    for id, pos in pairs(Open77.players.positions() or {}) do
        local pid = tonumber(id)
        local okB, cur = pcall(rb.getPlayer, pid)
        if pid and okB and isOurs(cur) and cur ~= cfg.bucket then
            pcall(rb.setPlayer, pid, cfg.bucket)
            log("hotel: stopping -- player %d back to the station's bucket", pid)
        end
    end
end)

local rb0, env0 = buckets(), Open77.environment
log("hotel: %d rooms in %d wings, room copies in buckets %d-%d, private copies from %d (server APIs: bucket read %s, "
    .. "bucket move %s, sky per bucket %s)", #H.rooms, #H.wings,
    hcfg.roomBucketBase + 1, hcfg.roomBucketBase + #H.rooms, hcfg.privateBucketBase + 1,
    rb0 and "yes" or "NO (rooms are not private)",
    (rb0 and type(rb0.setPlayer) == "function") and "yes" or "no (teleport on the spot)",
    (type(env0) == "table" and type(env0.setTime) == "function") and "yes" or "no (the games hold it)")
