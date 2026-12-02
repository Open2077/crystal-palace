-- crystal_palace server: the spawn menu (r36, 0.31.0: server/spawn.lua). Run by run_tests.py after harness.lua,
-- shared/station.lua and shared/config.lua, with server/main.lua, shared/citycart_data.lua, shared/citycart.lua and
-- server/spawn.lua -- the shipped config: no join spawn, the menu on.
-- Players are fake positions with the platform's life model (phase, revision, the last death: a character framework's
-- placement is a scripted kill and a respawn); the games' answers (the menu up, a pick) are delivered as theirs.
local cfg = CrystalPalace.config
local P = {}             -- playerId -> { pos = {x,y,z}, bucket = n }
local notes = {}
local allowedPerms = {}
local settleMs = 1500

local function promiseNew()
    local p = { done = false }
    function p:await()
        while not self.done do Wait(50) end
        if self.err then return nil, self.err end
        return self.value
    end
    return p
end

local LIFE, tpWhileNotAlive, teleports = {}, 0, {}
Open77 = {
    ready = { isReady = function(id) return P[id] ~= nil end,
              status = function(id) return { known = P[id] ~= nil, ready = true, session = 1 } end },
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
        all = function() local t = {} for id in pairs(P) do t[#t + 1] = id end return t end,
        getLifeState = function(id)
            if not P[id] then return nil end
            local l = LIFE[id] or { phase = "alive", revision = 1, cause = "unknown", weapon = "" }
            local dead = l.phase == "dead"
            return { playerId = id, phase = l.phase, revision = l.revision, cause = dead and l.cause or "unknown",
                weapon = dead and l.weapon or "" }
        end,
        teleport = function(id, dest, opts)
            if not P[id] then return nil, "invalid_player" end
            local l = LIFE[id]
            if l and l.phase ~= "alive" then
                tpWhileNotAlive = tpWhileNotAlive + 1
                local pr = promiseNew() SetTimeout(30, function() pr.err = "player_not_alive" pr.done = true end) return pr
            end
            teleports[#teleports + 1] = { id = id, dest = dest, opts = opts, at = H.now }
            local pr = promiseNew()
            if opts and opts.bucket then P[id].bucket = opts.bucket end
            SetTimeout(settleMs, function()
                if not P[id] then pr.err = "player_gone" pr.done = true return end
                P[id].pos = { x = dest.x, y = dest.y, z = dest.z }
                pr.value = { x = dest.x, y = dest.y, z = dest.z, state = "settled" }
                pr.done = true
            end)
            return pr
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

-- the platform's life record, announced like the server does (the bare change, then its JSON record)
local function lifeTo(id, phase, extra)
    local l = LIFE[id] or { phase = "alive", revision = 1, cause = "unknown", weapon = "" }
    l = { phase = phase, revision = l.revision + 1, cause = extra and extra.cause or l.cause, weapon = extra and extra.weapon or l.weapon }
    LIFE[id] = l
    local p = P[id] and P[id].pos or { x = 0, y = 0, z = 0 }
    local dead = phase == "dead"
    local reason = dead and "killed" or (phase == "respawnpending" and "respawn" or (phase == "recovering" and "placed" or "recovered"))
    TriggerEvent("onPlayerLifeStateChanged", tostring(id), tostring(l.revision), phase, reason)
    TriggerEvent("open77:playerLifeStateChanged", tostring(id), ('{"phase":"%s","revision":%d,"killer":0,"cause":"%s","weapon":"%s","health":100,"position":{"x":%.2f,"y":%.2f,"z":%.2f},"reason":"%s"}')
        :format(phase, l.revision, dead and l.cause or "unknown", dead and l.weapon or "", p.x, p.y, p.z, reason))
end
-- a framework's placement: a kill and a respawn somewhere else
local function killAndRespawn(id, pos, recoverMs, cause, weapon)
    lifeTo(id, "dead", { cause = cause, weapon = weapon })
    SetTimeout(200, function()
        if not P[id] then return end
        P[id].pos = { x = pos.x, y = pos.y, z = pos.z }
        P[id].bucket = 0
        lifeTo(id, "respawnpending")
        SetTimeout(2500, function()
            if not P[id] then return end
            lifeTo(id, "recovering")
            SetTimeout(recoverMs, function() if P[id] then lifeTo(id, "alive") end end)
        end)
    end)
end

local T = {}
function T.run()
local results = {}
local function check(name, cond, detail)
    results[#results + 1] = { name = name, ok = cond and true or false, detail = detail }
end
local function lastNote(pid) local n = notes[pid] or {} return n[#n] or "" end
local function at(id, pos, bucket) P[id] = { pos = { x = pos.x, y = pos.y, z = pos.z }, bucket = bucket or 0 } end
local function sentTo(id, name, from)
    local out = {}
    for _, m in ipairs(H.sent) do
        if m.to == id and m.name == name and (not from or m.at >= from) then out[#out + 1] = m end
    end
    return out
end
local function lastSent(id, name) local s = sentTo(id, name) return s[#s] end
local function mirrored(id, pattern)
    for _, m in ipairs(H.sent) do
        if m.name == "crystal_palace:joinlog" and m.to == id and tostring(m.payload):find(pattern) then return true end
    end
    return false
end
local function near(id, pos, d) return P[id] and CrystalPalace.distance(P[id].pos, pos) < (d or 0.5) end
local function posOf(id) return P[id] and ("%.1f %.1f %.1f b%s"):format(P[id].pos.x, P[id].pos.y, P[id].pos.z, tostring(P[id].bucket)) or "gone" end
local function rowIds(rows) local t = {} for _, r in ipairs(rows or {}) do t[#t + 1] = r.id end return t end
local function find(rows, id) for _, r in ipairs(rows or {}) do if r.id == id then return r end end return nil end

local PREGAME = { x = 2566.90, y = 112.60, z = 78.61 }
local WATSON = { x = -1430.26, y = 1257.66, z = 23.09 }
local CITYCENTER = { x = -1700.0, y = -400.0, z = 10.0 }
local points = CrystalPalace.layout.points

-- 0. the start: the menu on, the join spawn off; the places
TriggerEvent("onResourceStart", "crystal_palace")
H.run(H.now + 200)
check("r36 spawn menu: the shipped config has no join spawn and the menu on", cfg.spawn.onJoin == false and
    cfg.spawn.menu.enabled == true, { cfg.spawn.onJoin, cfg.spawn.menu.enabled })
check("r36 spawn menu: the start line says the join spawn is off",
    H.find("join spawn: off %(config%.spawn%.onJoin is not true%)") ~= nil)
local cat, order = CrystalPalace.spawnMenuCatalogue()
local wantPalace = { "skyport" }
local palaceOk = true
for _, id in ipairs(wantPalace) do
    local sp = cat[id]
    if not sp or sp.bucket ~= cfg.bucket or not CrystalPalace.onStation(sp.pos) then palaceOk = false end
end
check("r36 spawn menu: the palace's place (the Sky Port) on the station in its bucket", palaceOk, rowIds((function()
    local t = {} for _, id in ipairs(order) do t[#t + 1] = { id = id } end return t end)()))
-- r36.2: the owner: "only the sky port needs to show as option for crystal palace in spawn menu"
local palaceIds = {}
for _, id in ipairs(order) do if cat[id] and cat[id].group == "THE CRYSTAL PALACE" then palaceIds[#palaceIds + 1] = id end end
local droppedOk = true
for _, id in ipairs({ "skydeck", "hotel", "foodhall", "arms", "cloudnine", "snow", "casino", "opera", "arrivals" }) do
    if cat[id] then droppedOk = false end
end
check("r36.2 spawn menu: the palace offers only the Sky Port (the Sky Deck, hotel, Food Hall, Arms Market, Cloud Nine, "
    .. "Snow Realm, casino, opera and old arrivals hall gone)", #palaceIds == 1 and palaceIds[1] == "skyport" and droppedOk, palaceIds)
local cityN, cityOk = 0, true
for _, id in ipairs(order) do
    local sp = cat[id]
    if sp.city then
        cityN = cityN + 1
        local st = CrystalPalace.city.stations[sp.city]
        if sp.bucket ~= 0 or sp.pos.x ~= st.exit[1] or sp.pos.y ~= st.exit[2] or sp.pos.z ~= st.exit[3] or sp.label ~= st.name then
            cityOk = false
        end
    end
end
check("r36 spawn menu: NCX and every NCART station in Night City (outside its gates: the exit spot), in Night City's bucket",
    cat.ncx and cat.ncx.bucket == 0 and cat.ncx.pos.x == cfg.ncx.arrival.x and cityN == 19 and cityOk, { cityN, cityOk })
check("r36 spawn menu: the start line counts the places by group",
    H.find("spawn menu: on %-%- every join is offered 21 places %(THE CRYSTAL PALACE 1, NIGHT CITY 1, NCART STATIONS 19%) and "
        .. "staying where they are, once alive and still 1%.5 s %(not before 2%.5 s after the gate%), a framework's placement "
        .. "within 12 s of the gate landed and the screen free 2%.5 s; 60 s to choose") ~= nil,
    (function() for i = #H.logs, 1, -1 do if H.logs[i]:find("spawn menu: on") then return H.logs[i] end end end)())

-- 1. a joiner with no framework: offered once still and after placementWaitMs; picks the Sky Port
at(40, cfg.ncx.arrival, 0)
TriggerEvent("onPlayerReady", "40", "")
H.run(H.now + 6000)
check("r36 spawn menu: no offer before a framework's placement could have started (placementWaitMs)",
    #sentTo(40, "crystal_palace:spawn:offer") == 0)
H.run(H.now + 7000)
local o40 = lastSent(40, "crystal_palace:spawn:offer")
check("r36 spawn menu: offered after placementWaitMs to a player alive and still", o40 ~= nil and o40.at - 0 > 0)
local rows = o40 and o40.payload.rows or {}
check("r36 spawn menu: the rows: stay first (where they stand, in words), then the places -- ids, labels and details, no "
    .. "coordinates", #rows == 22 and rows[1].id == "stay" and rows[1].detail == "Night City" and
    find(rows, "skyport") and find(rows, "skyport").label == "Sky Port" and not find(rows, "casino") and find(rows, "city_C09") ~= nil and
    (function() for _, r in ipairs(rows) do if r.x or r.pos or r.y then return false end end return true end)(),
    { #rows, rows[1] and rows[1].detail })
check("r36 spawn menu: the offer carries the choice's time and the quiet time", o40 and o40.payload.timeoutMs == 60000 and
    o40.payload.quietMs == 2500)
check("r36 spawn menu: the offer is logged and mirrored", H.find("spawn menu: player 40 offered the menu %(the join; offer 1, token %d+%): 22 places") ~= nil and
    mirrored(40, "offered the menu"))
-- a pick before the menu is reported up is taken (the game may answer both at once); a wrong token is not
H.deliver("crystal_palace:spawn:opened", 40, { token = o40.payload.token })
H.run(H.now + 300)
check("r36 spawn menu: the menu up starts the choice's clock (logged)", CrystalPalace.spawnMenuPhase(40) == "open" and
    H.find("spawn menu: player 40's game shows the menu %(") ~= nil, CrystalPalace.spawnMenuPhase(40))
H.deliver("crystal_palace:spawn:choose", 40, { token = o40.payload.token + 99, id = "skyport" })
H.run(H.now + 300)
check("r36 spawn menu: a pick with another token is dropped", CrystalPalace.spawnMenuPhase(40) == "open" and
    H.find("spawn menu: player 40 sent a stray choice") ~= nil)
H.deliver("crystal_palace:spawn:choose", 40, { token = o40.payload.token, id = "nowhere" })
H.run(H.now + 300)
check("r36 spawn menu: an unknown place is dropped", CrystalPalace.spawnMenuPhase(40) == "open" and
    H.find("spawn menu: player 40 picked an unknown place \"nowhere\": dropped") ~= nil)
H.deliver("crystal_palace:spawn:choose", 40, { token = o40.payload.token, id = "skyport" })
H.deliver("crystal_palace:spawn:choose", 40, { token = o40.payload.token, id = "ncx" })
H.run(H.now + 400)
local c40 = lastSent(40, "crystal_palace:spawn:close")
check("r36 spawn menu: the pick takes the menu down at once (the place named)", c40 and c40.payload.reason == "chosen" and
    c40.payload.place == "Sky Port")
H.run(H.now + 3000)
local atDock40 = false
for _, sp in ipairs(CrystalPalace.spawnSpots) do if near(40, sp.point) then atDock40 = true end end
check("r36 spawn menu: the player is moved to a Sky Port dock's cabin, in the palace's bucket (one pick only)",
    atDock40 and P[40].bucket == cfg.bucket and #teleports == 1, posOf(40))
check("r36 spawn menu: the move is logged with the place and mirrored",
    H.find("spawn menu: player 40 chose Sky Port %(skyport%): moving them from %-3576%.3 383%.4 32%.1") ~= nil and
    H.find("spawn menu: player 40 placed at Sky Port") ~= nil and mirrored(40, "placed at Sky Port"))
check("r36 spawn menu: the player is told, with the palace's welcome", (notes[40] or {})[#(notes[40] or {}) - 1] == "Welcome to Sky Port." and
    lastNote(40):find("Welcome aboard the Crystal Palace") ~= nil, table.concat(notes[40] or {}, " | "))
H.run(H.now + 12000)
check("r36 spawn menu: the join recorded once the guard is over", CrystalPalace.spawnMenuPhase(40) == nil and
    H.find("join: player 40: placed at Sky Port") ~= nil)

-- 2. the live server: a returning character put back by the framework the moment the gate opens (a 9 s respawn)
at(41, PREGAME, 0)
TriggerEvent("onPlayerReady", "41", "opx:character-loaded")
SetTimeout(300, function() killAndRespawn(41, WATSON, 6000, "script", "opx_infinity:placement") end)
H.run(H.now + 7000)
check("r36 spawn menu: no offer while the framework's placement is landing", #sentTo(41, "crystal_palace:spawn:offer") == 0)
H.run(H.now + 6000)
local o41 = lastSent(41, "crystal_palace:spawn:offer")
check("r36 spawn menu: offered once the framework's placement has landed (before placementWaitMs), where it put them",
    o41 ~= nil and o41.payload.rows[1].detail == "Night City, near Little China Megabuilding NCART" and near(41, WATSON) and
    H.find("spawn menu: player 41: another resource's placement has landed %(last death: cause script, weapon opx_infinity:placement%)") ~= nil,
    o41 and o41.payload.rows[1].detail)
-- stays (Esc)
H.deliver("crystal_palace:spawn:opened", 41, { token = o41.payload.token })
H.deliver("crystal_palace:spawn:choose", 41, { token = o41.payload.token, id = "stay", esc = true })
H.run(H.now + 500)
check("r36 spawn menu: Esc: they stay where the framework put them (no move), the menu down",
    near(41, WATSON) and lastSent(41, "crystal_palace:spawn:close").payload.reason == "closed" and
    H.find("spawn menu: player 41 stays where they are %(Night City, near Little China Megabuilding NCART%) %-%- Esc") ~= nil, posOf(41))

-- 3. a new character: the gate opens in the pregame spot, the framework asks its name and outfit (minutes), then places
-- it: the menu offered meanwhile is taken down by the placement and offered again once it has landed
at(42, PREGAME, 0)
TriggerEvent("onPlayerReady", "42", "")
H.run(H.now + 14000)
local o42 = lastSent(42, "crystal_palace:spawn:offer")
check("r36 spawn menu: a new character is offered the menu after placementWaitMs (its game waits for a free screen)",
    o42 ~= nil)
H.run(H.now + 60000)
killAndRespawn(42, CITYCENTER, 3000, "script", "opx_infinity:placement")
H.run(H.now + 1000)
local cl42 = lastSent(42, "crystal_palace:spawn:close")
check("r36 spawn menu: the framework's placement takes the offered menu down", cl42 and cl42.payload.token == o42.payload.token and
    cl42.payload.reason == "died" and H.find("spawn menu: player 42 placed by another resource %(last death: cause script, weapon opx_infinity:placement%) with the menu offered: taken down, offered again once it has landed") ~= nil)
H.run(H.now + 9000)
local o42b = lastSent(42, "crystal_palace:spawn:offer")
check("r36 spawn menu: ... and offers it again once the new character stands where it was placed (offer 2)",
    o42b ~= nil and o42b.payload.token ~= o42.payload.token and near(42, CITYCENTER) and
    H.find("spawn menu: player 42 offered the menu %(again: placed by another resource; offer 2") ~= nil)
-- nothing picked: they stay after timeoutS
H.deliver("crystal_palace:spawn:opened", 42, { token = o42b.payload.token, waited = "after another menu" })
H.run(H.now + 61000)
local cl42b = lastSent(42, "crystal_palace:spawn:close")
check("r36 spawn menu: nothing picked within timeoutS of the menu showing: down, they stay",
    cl42b.payload.token == o42b.payload.token and cl42b.payload.reason == "timeout" and near(42, CITYCENTER) and
    H.find("spawn menu: player 42 picked nothing in 60 s: stays at") ~= nil)

-- 4. a pick into Night City: an NCART station, the world's bucket, outside the gates
at(43, points.skyport, cfg.bucket)
TriggerEvent("onPlayerReady", "43", "")
H.run(H.now + 14000)
local o43 = lastSent(43, "crystal_palace:spawn:offer")
check("r36 spawn menu: on the station, stay names the palace's sector", o43 and o43.payload.rows[1].detail:find("^the Crystal Palace, ") ~= nil,
    o43 and o43.payload.rows[1].detail)
H.deliver("crystal_palace:spawn:choose", 43, { token = o43.payload.token, id = "city_C05" })
H.run(H.now + 4000)
local ex = CrystalPalace.city.stations.C05.exit
check("r36 spawn menu: an NCART station: outside its gates, in Night City's bucket",
    near(43, { x = ex[1], y = ex[2], z = ex[3] }) and P[43].bucket == 0 and lastNote(43) == "Welcome to Japantown North.", posOf(43))

-- 5. the Sky Port: the docks take turns (the join point turned with each dock)
at(44, cfg.ncx.arrival, 0)
TriggerEvent("onPlayerReady", "44", "")
H.run(H.now + 14000)
local o44 = lastSent(44, "crystal_palace:spawn:offer")
H.deliver("crystal_palace:spawn:choose", 44, { token = o44.payload.token, id = "skyport" })
H.run(H.now + 4000)
local atDock = false
for _, sp in ipairs(CrystalPalace.spawnSpots) do if near(44, sp.point) then atDock = true end end
check("r36 spawn menu: the Sky Port: a dock's cabin spot, the palace's bucket", atDock and P[44].bucket == cfg.bucket, posOf(44))

-- 6. a framework placement racing the pick (within guardMs of the move): put back once it has landed
H.run(H.now + 1000)
killAndRespawn(44, WATSON, 1500, "script", "opx_infinity:placement")
H.run(H.now + 12000)
atDock = false
for _, sp in ipairs(CrystalPalace.spawnSpots) do if near(44, sp.point) then atDock = true end end
check("r36 spawn menu: a placement by another resource right after the pick is put back to the chosen place",
    atDock and P[44].bucket == cfg.bucket and H.find("join: player 44 placed by another resource %(last death: cause script, weapon opx_infinity:placement%)") ~= nil,
    posOf(44))

-- 7. the game never puts it up: given up after holdMaxS, they stay
at(45, WATSON, 0)
TriggerEvent("onPlayerReady", "45", "")
H.run(H.now + 14000)
local o45 = lastSent(45, "crystal_palace:spawn:offer")
H.run(H.now + 421000)
local cl45 = lastSent(45, "crystal_palace:spawn:close")
check("r36 spawn menu: an offer never shown is given up after holdMaxS (420 s): they stay",
    o45 and cl45 and cl45.payload.token == o45.payload.token and cl45.payload.reason == "never shown" and near(45, WATSON) and
    H.find("spawn menu: player 45's game never put the menu up in 420 s: given up, they stay where they are") ~= nil)

-- 8. a real death with the menu up: down, left to the death's own rules (not offered again)
at(46, WATSON, 0)
TriggerEvent("onPlayerReady", "46", "")
H.run(H.now + 14000)
local o46 = lastSent(46, "crystal_palace:spawn:offer")
H.deliver("crystal_palace:spawn:opened", 46, { token = o46.payload.token })
H.run(H.now + 2000)
lifeTo(46, "dead", { cause = "firearm", weapon = "tweak:0x1234" })
H.run(H.now + 1500)
check("r36 spawn menu: a real death with the menu up takes it down; not offered again",
    lastSent(46, "crystal_palace:spawn:close").payload.reason == "died" and #sentTo(46, "crystal_palace:spawn:offer") == 1 and
    H.find("spawn menu: player 46: life dead with the menu on screen %(last death: cause firearm, weapon tweak:0x1234%) %-%- taken down") ~= nil)

-- 9. a player who leaves with the menu up: nothing left behind
at(47, WATSON, 0)
TriggerEvent("onPlayerReady", "47", "")
H.run(H.now + 14000)
P[47] = nil
source = 47
TriggerEvent("playerDropped")
H.run(H.now + 2000)
check("r36 spawn menu: a player who leaves: the menu forgotten", CrystalPalace.spawnMenuPhase(47) == nil)

-- 10. /cp_spawnmenu <id>: an operator offers it now
at(48, WATSON, 0)
H.command("cp_spawnmenu", 0, { "48" })
H.run(H.now + 3000)
check("r36 spawn menu: /cp_spawnmenu offers the menu now (no gate to wait for)", #sentTo(48, "crystal_palace:spawn:offer") == 1 and
    H.find("cp_spawnmenu: player 48: offered") ~= nil)
H.command("cp_spawnmenu", 0, { "48" })
H.run(H.now + 500)
check("r36 spawn menu: ... not twice while it is up", H.find("cp_spawnmenu: player 48: player 48 has the menu already %(offered%)") ~= nil and
    #sentTo(48, "crystal_palace:spawn:offer") == 1)
check("r36 spawn menu: /spawnmenu is not a player command by default", H.commands.spawnmenu == nil)
H.command("cp_status", 0, {})
H.run(H.now + 500)
check("r36 spawn menu: cp_status lists the menu's counts", H.find("status: spawn menu on: 21 places; offered %d+, shown %d+, chosen 3") ~= nil,
    (function() for i = #H.logs, 1, -1 do if H.logs[i]:find("status: spawn menu") then return H.logs[i] end end end)())
check("r36 spawn menu: no move was tried while a player was not alive", tpWhileNotAlive == 0, tpWhileNotAlive)
check("r36 spawn menu: no Lua errors", (H.errors or 0) == 0, H.errors)
return results
end

return T
