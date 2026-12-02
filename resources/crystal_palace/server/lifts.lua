-- Crystal Palace (server): the station's lifts -- one lift for everyone instead of one per game.
--
-- In Cyberpunk a lift runs in each player's own game: one player calls the Grand Lift and only their game sees it come;
-- the others see it stand where it was, and a rider seems to float up the shaft alone. Open77's network elevators fix
-- that once the server ADOPTS a lift: the server then owns its state in the station's bucket, and every game near it
-- shows the same cabin, the same trip and the same doors (a button press becomes a request to the server). A lift is
-- adopted by its engine hash, which only a game can read: every game on the station reports the lifts it sees
-- (client/lifts.lua); the server checks each report (the player stands in the station's bucket within 300 m of the
-- lift; the lift's place and floor count are one of config.lifts.list), adopts the lift and keeps its hash
-- (Open77.kvp) to adopt it the moment the resource starts next time. A hash written in the config is used as it is.
--
-- Open77 sends a lift's state to the games within 225 m of one point and keeps sending it up to 275 m. Each lift is
-- adopted at a point on its shaft from which its landings are in reach (the start lines list every landing). The Grand
-- Lift's 518 m shaft (r18: down to the maintenance level) is too tall for one point: it sits at its first point (the
-- Sky Deck end) and moves to the next one (the Palace Cinema end, from which the maintenance level is in reach too)
-- while players come back towards the cinema's or the maintenance level's landing and nobody is near its top -- only
-- while it stands still.
--
-- Logged: every adoption and where the hash came from, each game that shows a lift synced (once per player and lift), a
-- game that still shows its own copy within reach, every trip (from, to, how long, who stood in the cabin), every move
-- of a lift's point, lifts no one configured, refused reports. /cp_lifts (operators) prints the lot; /cp_lifts call
-- <lift> <floor> sends a lift (a test with two games: both must see it go); /cp_lifts forget <lift|all> drops a learned
-- hash.
local cfg = CrystalPalace.config
local lc = cfg.lifts or {}
local RESOURCE = GetCurrentResourceName()
local function log(fmt, ...)
    if CrystalPalace.log then return CrystalPalace.log(fmt, ...) end
    print(("[crystal_palace] " .. fmt):format(...))
end

local REACH_IN, REACH_OUT = 225.0, 275.0   -- Open77's elevator interest: streamed in within 225 m, kept up to 275 m
local REPORT_RADIUS = 330.0                -- a game reports the lifts within 300 m of itself; positions lag a little
local MATCH_M = tonumber(lc.matchM) or 3.5
local EVERY_MS = tonumber(lc.everyMs) or 1000
local HOLD_MS = tonumber(lc.holdMs) or 8000
local REST_MS = tonumber(lc.restMs) or 30000
local WAIT_WARN_MS = tonumber(lc.waitWarnMs) or 10000
local HEX16 = "^0[xX]" .. ("%x"):rep(16) .. "$"

local E = type(Open77) == "table" and type(Open77.elevators) == "table" and Open77.elevators or nil
local KVP = type(Open77) == "table" and type(Open77.kvp) == "table" and Open77.kvp or nil
local api = E ~= nil and type(E.adopt) == "function" and type(E.remove) == "function" and type(E.get) == "function"
    and type(E.all) == "function" and type(E.goTo) == "function"
local available = lc.enabled ~= false and api

-- ------------------------------------------------------------------ the lifts
local LIFTS, BYKEY = {}, {}
-- r36: NCART's entrance lifts (one at every station: layout.ncart.lifts, the world's) join the configured ones, unless
-- config.lifts.ncart = false; a configured lift of the same key wins
local SPECS, NCART_N, OPERA_N, CORE_N = {}, 0, 0, 0
for _, spec in ipairs(lc.list or {}) do SPECS[#SPECS + 1] = spec end
do
    local seen = {}
    for _, spec in ipairs(SPECS) do seen[spec.key] = true end
    local LY = CrystalPalace.layout or {}
    local ly = LY.ncart
    if lc.ncart ~= false and type(ly) == "table" and type(ly.lifts) == "table" then
        for _, l in ipairs(ly.lifts) do
            if not seen[l.key] then
                SPECS[#SPECS + 1] = { key = l.key, name = l.name, x = l.x, y = l.y, yaw = l.yaw, speed = l.speed,
                                      start = l.start, floors = l.floors, names = l.names, ncart = l.station }
                seen[l.key] = true
                NCART_N = NCART_N + 1
            end
        end
    end
    -- r36: the Holo Opera House's two lifts (the towers' stairs became lifts), unless config.lifts.opera = false
    if lc.opera ~= false and type(LY.theaterLifts) == "table" then
        for _, l in ipairs(LY.theaterLifts) do
            if not seen[l.key] then
                SPECS[#SPECS + 1] = { key = l.key, name = l.name, x = l.x, y = l.y, yaw = l.yaw, speed = l.speed,
                                      start = l.start, floors = l.floors, names = l.names }
                seen[l.key] = true
                OPERA_N = OPERA_N + 1
            end
        end
    end
    -- r36: the Palace Core's lift (its floor and its two catwalk levels), unless config.lifts.core = false
    if lc.core ~= false and type(LY.coreLifts) == "table" then
        for _, l in ipairs(LY.coreLifts) do
            if not seen[l.key] then
                SPECS[#SPECS + 1] = { key = l.key, name = l.name, x = l.x, y = l.y, yaw = l.yaw, speed = l.speed,
                                      start = l.start, floors = l.floors, names = l.names }
                seen[l.key] = true
                CORE_N = CORE_N + 1
            end
        end
    end
end
for _, spec in ipairs(SPECS) do
    local L = { key = spec.key, name = spec.name or spec.key, x = spec.x, y = spec.y, speed = tonumber(spec.speed) or 10,
                start = math.tointeger(spec.start) or 0, floors = spec.floors, names = spec.names or {},
                pinned = type(spec.engine) == "string" and spec.engine:match(HEX16) and ("0x" .. spec.engine:sub(3):upper()) or nil,
                anchors = {} }
    L.count = #L.floors
    L.bottom, L.top = math.huge, -math.huge
    for _, z in ipairs(L.floors) do L.bottom, L.top = math.min(L.bottom, z), math.max(L.top, z) end
    for j, a in ipairs(spec.anchors or { { z = (L.bottom + L.top) / 2 } }) do
        L.anchors[j] = { z = a.z, name = a.name or "mid-shaft", want = a.want }
    end
    L.ncart = spec.ncart              -- r36: an NCART station's entrance lift (its station's id)
    LIFTS[#LIFTS + 1] = L
    BYKEY[L.key] = L
end
if NCART_N + OPERA_N + CORE_N > 0 then
    log("lifts: %d lifts: %d configured, %d NCART entrance lifts (one at every station), %d of the opera's and %d of the "
        .. "Palace Core's from the layout", #LIFTS, #LIFTS - NCART_N - OPERA_N - CORE_N, NCART_N, OPERA_N, CORE_N)
end

local S = {}            -- key -> what the server knows about that lift
for _, L in ipairs(LIFTS) do
    -- synced: player -> elevator id their game shows; waiting: player -> { kind, since, reach } of a game within reach
    -- that does not show it; told: players already told it is synced; notes: when a line was last logged (by topic)
    S[L.key] = { synced = {}, waiting = {}, told = {}, trips = 0, anchor = 1, confirmed = false, notes = {} }
end
local byId = {}         -- Open77 elevator id -> lift key (ours only)
local releasing = {}    -- elevator ids this resource is releasing itself (a point move, a forget)

local function now() return GetGameTimer() end
local function floorName(L, f)
    f = math.tointeger(tonumber(f)) or -1
    return ("%s (%d)"):format(L.names[f + 1] or "floor", f)
end
local function finite(v)
    v = tonumber(v)
    if v == nil or v ~= v or v == math.huge or v == -math.huge or math.abs(v) > 1000000 then return nil end
    return v
end
local function int(v)
    v = tonumber(v)
    return v and math.tointeger(v) or nil
end
local function across(L, p)
    local dx, dy = p.x - L.x, p.y - L.y
    return math.sqrt(dx * dx + dy * dy)
end
local function toPoint(L, p, a)
    local h, dz = across(L, p), p.z - a.z
    return math.sqrt(h * h + dz * dz)
end
local function noteOnce(store, key, everyMs, fmt, ...)
    local t = now()
    if store[key] and t - store[key] < everyMs then return false end
    store[key] = t
    log(fmt, ...)
    return true
end
local function tell(player, line)
    if lc.toPlayer == false or not player or player <= 0 then return end
    pcall(TriggerClientEvent, "crystal_palace:liftlog", player, line)
end
local function positions()
    local ok, p = pcall(Open77.players.positions)
    return ok and type(p) == "table" and p or {}
end
local function inBucket(p) return type(p) == "table" and tonumber(p.bucket) == cfg.bucket end

local function kget(key)
    if not KVP or type(KVP.get) ~= "function" then return nil end
    local ok, v = pcall(KVP.get, key)
    return ok and v or nil
end
local function kset(key, value)
    if not KVP or type(KVP.set) ~= "function" then return false, "no Open77.kvp on this server" end
    local ok, done, why = pcall(KVP.set, key, value)
    if not ok then return false, tostring(done) end
    if done ~= true then return false, tostring(why) end
    return true
end
local function kdel(key)
    if KVP and type(KVP.delete) == "function" then pcall(KVP.delete, key) end
end

-- Which landings a point reaches: "in" = a game this close across the shaft gets the lift's state; "riders" = only a
-- game that already had it keeps it (the ride itself); "OUT" = never.
local function reachText(L, a)
    local parts = {}
    for f, z in ipairs(L.floors) do
        local dz = math.abs(z - a.z)
        local name = L.names[f] or ("floor " .. (f - 1))
        if dz <= REACH_IN - 0.5 then
            parts[#parts + 1] = ("%s in within %.0f m"):format(name, math.sqrt(REACH_IN * REACH_IN - dz * dz))
        elseif dz <= REACH_OUT - 0.5 then
            parts[#parts + 1] = ("%s riders only (kept within %.0f m)"):format(name, math.sqrt(REACH_OUT * REACH_OUT - dz * dz))
        else
            parts[#parts + 1] = ("%s OUT of reach (%.0f m)"):format(name, dz)
        end
    end
    return table.concat(parts, ", ")
end

-- who stands in the cabin / at the landing of each of the floors given (players in the station's bucket):
-- " [Resort Ring: in the cabin player 3; Sky Port - Sky Deck: at the landing player 5]"
local function who(L, ...)
    local all = positions()
    local out = {}
    for _, f in ipairs({ ... }) do
        local z = L.floors[(math.tointeger(tonumber(f)) or -1) + 1]
        if z then
            local cabin, landing = {}, {}
            for id, p in pairs(all) do
                if inBucket(p) and math.abs(p.z - z) <= 4.0 then
                    local h = across(L, p)
                    if h <= 4.5 then cabin[#cabin + 1] = tostring(id) elseif h <= 15.0 then landing[#landing + 1] = tostring(id) end
                end
            end
            table.sort(cabin)
            table.sort(landing)
            local here = {}
            if #cabin > 0 then here[#here + 1] = "in the cabin player " .. table.concat(cabin, ", ") end
            if #landing > 0 then here[#here + 1] = "at the landing player " .. table.concat(landing, ", ") end
            if #here > 0 then out[#out + 1] = (L.names[f + 1] or ("floor " .. f)) .. ": " .. table.concat(here, ", ") end
        end
    end
    return #out > 0 and (" [" .. table.concat(out, "; ") .. "]") or ""
end

local function reasonOf(err)
    local s = tostring(err or "?")
    for _, token in ipairs({ "elevator_already_adopted", "elevator_limit", "permission_denied:world.elevators",
                             "elevators_unavailable" }) do
        if s:find(token, 1, true) then return token end
    end
    return (s:gsub("^[^\n]-:%d+: ", ""))
end

-- the elevator another adoption holds for this engine hash in the station's bucket
local function holderOf(engine)
    local ok, all = pcall(E.all, cfg.bucket)
    if not ok or type(all) ~= "table" then return nil end
    for _, e in ipairs(all) do
        if type(e.engineEntity) == "string" and e.engineEntity:upper() == engine:upper() then return e end
    end
    return nil
end

-- ------------------------------------------------------------------ adopting
local function bind(L, st, id, engine, j, floor, source)
    if st.id then byId[st.id] = nil end
    st.id, st.engine, st.anchor, st.source = id, engine, j, source
    st.phase, st.floor, st.target, st.trip = "idle", floor, floor, nil
    st.anchoredAt = now()
    st.blocked = nil
    byId[id] = L.key
end

-- adopt L's lift (engine hash) at point j standing at floor; quiet: no line (a point move logs its own)
local function adopt(L, engine, floor, j, source, quiet)
    local st = S[L.key]
    local a = L.anchors[j] or L.anchors[1]
    j = L.anchors[j] and j or 1
    floor = math.max(0, math.min(L.count - 1, math.tointeger(tonumber(floor)) or L.start))
    local okCall, id, why = pcall(E.adopt, { engineEntity = engine, position = { x = L.x, y = L.y, z = a.z },
        bucket = cfg.bucket, floorCount = L.count, initialFloor = floor })
    if okCall and id then
        id = math.tointeger(tonumber(id)) or id
        bind(L, st, id, engine, j, floor, source)
        if not quiet then
            log("lifts: %s adopted as elevator %s: %s from %s, standing at %s, its point at %s (z %.1f) -- every game "
                .. "near it now shows the same lift", L.name, tostring(id), engine, source, floorName(L, floor), a.name, a.z)
        end
        return id
    end
    local reason = reasonOf(okCall and why or id)
    if reason == "elevator_already_adopted" then
        local held = holderOf(engine)
        if held and held.resource == RESOURCE then
            -- ours already (kept over a reload): take it as it is when it sits at one of our points, else move it
            for k, b in ipairs(L.anchors) do
                if math.abs((tonumber(held.z) or 0) - b.z) < 0.01 and math.abs((tonumber(held.x) or 0) - L.x) < 0.01 then
                    bind(L, st, math.tointeger(tonumber(held.id)) or held.id, engine, k, int(held.activeFloor) or floor, source)
                    if not quiet then
                        log("lifts: %s is already this resource's elevator %s (%s, at %s): kept", L.name, tostring(held.id),
                            engine, floorName(L, held.activeFloor))
                    end
                    return st.id
                end
            end
            releasing[held.id] = true
            local okR, removed = pcall(E.remove, held.id)
            if okR and removed then
                log("lifts: %s: this resource's earlier elevator %s sat at another point: released, adopting it again",
                    L.name, tostring(held.id))
                return adopt(L, engine, int(held.activeFloor) or floor, j, source, quiet)
            end
            releasing[held.id] = nil
        elseif held then
            st.blocked = { at = now(), by = tostring(held.resource), id = held.id, z = held.z }
            log("lifts: %s (%s) is already adopted by the resource %s (elevator %s, its point at z %.1f): it is synced, "
                .. "but this resource cannot move its point -- %s", L.name, engine, tostring(held.resource), tostring(held.id),
                tonumber(held.z) or 0, reachText(L, { z = tonumber(held.z) or a.z }))
            return nil, reason
        end
    end
    st.blocked = { at = now(), reason = reason }
    log("lifts: %s (%s, from %s): adoption refused: %s", L.name, engine, source, reason)
    return nil, reason
end

local function remember(L, engine, by)
    if L.pinned then return end
    local ok, why = kset("lift." .. L.key .. ".engine", engine)
    if ok then kset("lift." .. L.key .. ".by", by) end
    log("lifts: %s: hash %s %s", L.name, engine, ok and "kept for the next start (data/ of this resource)"
        or ("NOT kept: " .. tostring(why) .. " -- it is learned again from the next game that sees it"))
end

-- release our elevator for L (a point move or a forget): no "released by the server" line
local function release(L, st)
    if not st.id then return true end
    local id = st.id
    releasing[id] = true
    local ok, removed = pcall(E.remove, id)
    if not (ok and removed) then
        releasing[id] = nil
        return false, ok and "the server did not release it" or tostring(removed)
    end
    byId[id] = nil
    st.id = nil
    return true
end

-- ------------------------------------------------------------------ the point a tall lift sits at
local function wanting(L)
    local counts, names = {}, {}
    for j = 1, #L.anchors do counts[j], names[j] = 0, {} end
    for id, p in pairs(positions()) do
        if inBucket(p) then
            local h = across(L, p)
            for j, a in ipairs(L.anchors) do
                local w = a.want
                if w and p.z >= (w.zMin or -math.huge) and p.z <= (w.zMax or math.huge) and h <= (w.nearM or 20) then
                    counts[j] = counts[j] + 1
                    names[j][#names[j] + 1] = tostring(id)
                end
            end
        end
    end
    return counts, names
end

-- the point L should sit at now: whoever is near the current one keeps it; else the one players are near; with nobody
-- near any for REST_MS, the first
local function choosePoint(L, st)
    if #L.anchors < 2 then return 1 end
    local counts, names = wanting(L)
    local cur = st.anchor or 1
    local t = now()
    if counts[cur] > 0 then
        st.lastWant = t
        for j, n in ipairs(counts) do
            if j ~= cur and n > 0 then
                noteOnce(st.notes, "both", 60000, "lifts: %s: players near %s (player %s) and near %s (player %s): it "
                    .. "stays at %s; the others' games run their own copy until it is free to move", L.name,
                    L.anchors[cur].name, table.concat(names[cur], ", "), L.anchors[j].name, table.concat(names[j], ", "),
                    L.anchors[cur].name)
            end
        end
        return cur
    end
    local best, bestN = nil, 0
    for j, n in ipairs(counts) do if n > bestN then best, bestN = j, n end end
    if best then
        st.lastWant = t
        return best, ("player %s near %s"):format(table.concat(names[best], ", "), L.anchors[best].name)
    end
    if cur ~= 1 and t - (st.lastWant or 0) >= REST_MS then
        return 1, ("nobody near either end for %.0f s"):format(REST_MS / 1000)
    end
    return cur
end

local function movePoint(L, st, j, why)
    local fromJ, floor, engine, source = st.anchor, st.floor or L.start, st.engine, st.source
    local old = st.id
    local ok, err = release(L, st)
    if not ok then
        noteOnce(st.notes, "move", 30000, "lifts: %s: could not release elevator %s to move its point: %s", L.name,
            tostring(old), tostring(err))
        return false
    end
    local id = adopt(L, engine, floor, j, source, true)
    if not id then
        log("lifts: %s: adopting it at %s failed: back at %s", L.name, L.anchors[j].name, L.anchors[fromJ].name)
        adopt(L, engine, floor, fromJ, source, true)
        return false
    end
    st.moves = (st.moves or 0) + 1
    log("lifts: %s: point moved from %s to %s (z %.1f) -- %s: elevator %s released, now elevator %s at %s [move %d]",
        L.name, L.anchors[fromJ].name, L.anchors[j].name, L.anchors[j].z, why or "?", tostring(old), tostring(id),
        floorName(L, floor), st.moves)
    return true
end

-- ------------------------------------------------------------------ what the games report
local refusedNote, unmatchedNote, lastReport = {}, {}, {}

local function matchLift(at)
    local best, bestH = nil, math.huge
    for _, L in ipairs(LIFTS) do
        local h = across(L, at)
        if h <= MATCH_M and h < bestH and at.z >= L.bottom - 12 and at.z <= L.top + 12 then best, bestH = L, h end
    end
    return best, bestH
end

local function contender(L, st, player, pos, engine, floor)
    local t = now()
    if L.pinned then
        noteOnce(st.notes, "pin" .. engine, 600000, "lifts: %s: player %d's game sees the lift at its place as %s, not "
            .. "the pinned %s (config.lifts): left as configured", L.name, player, engine, L.pinned)
        return
    end
    local c = st.contender
    if not c or c.engine ~= engine then
        c = { engine = engine, first = t, n = 0, players = {} }
        st.contender = c
        log("lifts: %s: player %d's game sees the lift at its place as %s, while the server adopted %s -- watching",
            L.name, player, engine, st.engine)
    end
    c.n, c.last, c.floor = c.n + 1, t, floor
    c.players[player] = true
    local reach = toPoint(L, pos, L.anchors[st.anchor])
    if st.confirmed then
        noteOnce(st.notes, "two" .. engine, 600000, "lifts: %s: %s is synced in games, yet player %d's game also sees %s "
            .. "at the same place: two lifts there? The adopted one is kept", L.name, st.engine, player, engine)
        return
    end
    if c.n >= 3 and t - c.first >= 10000 and reach <= REACH_IN then
        log("lifts: %s: no game has shown %s synced since it was adopted, and games within reach keep seeing %s there "
            .. "(%d reports in %.0f s): the world changed -- adopting %s instead", L.name, st.engine, engine, c.n,
            (t - c.first) / 1000, engine)
        local okR = release(L, st)
        if okR and adopt(L, engine, floor, choosePoint(L, st), ("player %d's game (replacing %s)"):format(player, st.engine)) then
            remember(L, engine, "player " .. player)
            st.contender, st.synced, st.waiting, st.told, st.confirmed = nil, {}, {}, {}, false
        end
    end
end

-- one lift from the list of lifts around a game: adopt a station lift nobody adopted yet; notice another hash at the
-- place of one that is adopted
local function handleOne(player, pos, e)
    if type(e) ~= "table" then return end
    local engine = e.e
    if type(engine) ~= "string" or not engine:match(HEX16) then return end
    engine = "0x" .. engine:sub(3):upper()
    local x, y, z = finite(e.x), finite(e.y), finite(e.z)
    local fc, af = int(e.f), int(e.a)
    if not (x and y and z and fc and af) or fc < 1 or fc > 1025 or af < 0 or af >= fc then return end
    local at = { x = x, y = y, z = z }
    local far = CrystalPalace.distance(pos, at)
    if far > REPORT_RADIUS then
        noteOnce(refusedNote, player .. "far", 300000, "lifts: player %d's game reports a lift %.0f m from where the server "
            .. "has the player (at most %.0f): ignored", player, far, REPORT_RADIUS)
        return
    end
    local L, h = matchLift(at)
    if not L then
        noteOnce(unmatchedNote, engine, 600000, "lifts: player %d's game sees a lift %s at %.2f %.2f %.2f (%d floors) that "
            .. "is none of the station's %d: left alone", player, engine, x, y, z, fc, #LIFTS)
        return
    end
    local st = S[L.key]
    if fc ~= L.count then
        noteOnce(st.notes, "floors" .. engine, 600000, "lifts: player %d's game sees %s at the %s's place with %d floors, "
            .. "not %d: not adopted", player, engine, L.name, fc, L.count)
        return
    end
    if st.id and st.engine == engine then return end      -- how it shows in this game comes from the game's states
    if st.id then
        contender(L, st, player, pos, engine, af)
        return
    end
    if st.blocked and now() - st.blocked.at < 60000 then return end
    local id = adopt(L, engine, af, choosePoint(L, st),
        ("player %d's game (%.1f m across from the configured place)"):format(player, h))
    if id then remember(L, engine, "player " .. player) end
end

-- how an adopted lift stands in one game: h is the game's entry for the server's elevator (nil: the game has none)
local function judge(L, st, player, pos, h)
    local t = now()
    local reach = toPoint(L, pos, L.anchors[st.anchor])
    local kind
    if h then
        kind = h.s and (h.ap and "synced" or "pending") or "noobject"
    elseif reach <= REACH_IN - 5 then
        kind = "missing"
    else
        kind = "away"
    end
    if kind == "synced" then
        st.waiting[player] = nil
        if st.synced[player] ~= st.id then
            st.synced[player] = st.id
            st.confirmed = true
            if not st.told[player] then
                st.told[player] = true
                log("lifts: %s is synced in player %d's game (elevator %s, %.0f m from its point; the server has it at %s)",
                    L.name, player, tostring(st.id), reach, floorName(L, st.floor))
                tell(player, ("%s is synced in this game: the server's elevator %s, at %s"):format(L.name, tostring(st.id),
                    floorName(L, st.floor)))
            end
        end
    elseif kind == "away" then
        st.waiting[player], st.synced[player] = nil, nil
    else
        st.synced[player] = nil
        local w = st.waiting[player]
        if not w or w.kind ~= kind then st.waiting[player] = { kind = kind, since = t, reach = reach } end
    end
end

RegisterNetEvent("crystal_palace:lifts:seen", function(report)
    local player = tonumber(source)
    if not player or player <= 0 or type(report) ~= "table" then return end
    local t = now()
    -- a game reports every 2 s at most; more than 6 in 3 s is a misbehaving game: the rest of that window is dropped
    local w = lastReport[player]
    if not w or t - w.start >= 3000 then
        w = { start = t, n = 0 }
        lastReport[player] = w
    end
    w.n = w.n + 1
    if w.n > 6 then
        noteOnce(refusedNote, player .. "flood", 300000, "lifts: player %d's game sends lift reports too fast: dropped for "
            .. "the rest of 3 s", player)
        return
    end
    if not available then return end
    local pos = Open77.players.position(player)
    if type(pos) ~= "table" or type(pos.x) ~= "number" then return end
    if pos.bucket ~= nil and tonumber(pos.bucket) ~= cfg.bucket then
        noteOnce(refusedNote, player .. "bucket", 300000, "lifts: player %d's game reports lifts from bucket %s, not the "
            .. "station's %d (the hotel's rooms are their own): ignored there", player, tostring(pos.bucket), cfg.bucket)
        return
    end
    if not CrystalPalace.onStation(pos) then
        noteOnce(refusedNote, player .. "off", 300000, "lifts: player %d's game reports lifts but the server has the player "
            .. "off the station: ignored", player)
        return
    end
    -- the server's lifts this game has
    local has = {}
    if type(report.states) == "table" then
        for i, s in ipairs(report.states) do
            if i > 24 then break end
            local id = type(s) == "table" and int(s.id) or nil
            if id then has[id] = { s = s.s == true, ap = s.ap == true } end
        end
    end
    -- the lifts around it
    if type(report.lifts) == "table" then
        for i, e in ipairs(report.lifts) do
            if i > 24 then break end
            local ok, err = pcall(handleOne, player, pos, e)
            if not ok then noteOnce(refusedNote, "err", 60000, "lifts: a report from player %d failed: %s", player, tostring(err)) end
        end
    end
    -- and how each adopted lift stands in it (a report without the game's states says nothing about that)
    if type(report.states) ~= "table" then return end
    for _, L in ipairs(LIFTS) do
        local st = S[L.key]
        if st.id then
            local ok, err = pcall(judge, L, st, player, pos, has[st.id])
            if not ok then noteOnce(refusedNote, "judge", 60000, "lifts: judging player %d's view failed: %s", player, tostring(err)) end
        end
    end
end)

-- ------------------------------------------------------------------ the server's own view of every trip
AddEventHandler("onElevatorStateChanged", function(id, revision, bucket, phase, activeFloor, targetFloor)
    id = math.tointeger(tonumber(id))
    local key = id and byId[id]
    if not key then return end
    local L, st = BYKEY[key], S[key]
    activeFloor, targetFloor = math.tointeger(tonumber(activeFloor)), math.tointeger(tonumber(targetFloor))
    phase = tostring(phase)
    local was, wasFloor = st.phase, st.floor
    st.phase, st.floor, st.target, st.revision = phase, activeFloor, targetFloor, tonumber(revision)
    local t = now()
    if phase == "moving" and was ~= "moving" then
        if was == "paused" and st.trip then
            log("lifts: %s trip #%d goes on towards %s", L.name, st.trip.n, floorName(L, targetFloor))
            return
        end
        st.trips = st.trips + 1
        st.trip = { n = st.trips, from = activeFloor, to = targetFloor, started = t, by = st.callBy }
        st.callBy = nil
        log("lifts: %s trip #%d: %s -> %s%s%s", L.name, st.trips, floorName(L, activeFloor), floorName(L, targetFloor),
            st.trip.by and (" (sent by " .. st.trip.by .. ")") or "", who(L, activeFloor, targetFloor))
    elseif phase == "idle" and (was == "moving" or was == "paused") then
        local trip = st.trip
        local secs = trip and (t - trip.started) / 1000 or 0
        local note = ""
        if trip and trip.by then
            note = " (sent from the server: it ends on the server's clock)"
        elseif secs >= 59 then
            note = " -- the server's 60 s limit ended it: the game of the player who sent it did not say it arrived"
        end
        log("lifts: %s trip #%d: at %s after %.1f s%s%s", L.name, trip and trip.n or st.trips, floorName(L, activeFloor),
            secs, note, who(L, activeFloor))
        st.trip = nil
        st.lastTrip = ("%s -> %s, %.1f s"):format(floorName(L, trip and trip.from or wasFloor), floorName(L, activeFloor), secs)
        kset("lift." .. key .. ".floor", activeFloor)
    elseif phase == "paused" and was ~= "paused" then
        log("lifts: %s paused between %s and %s", L.name, floorName(L, activeFloor), floorName(L, targetFloor))
    elseif phase == "idle" and was == "idle" and wasFloor ~= activeFloor then
        log("lifts: %s set to %s (no trip)", L.name, floorName(L, activeFloor))
        kset("lift." .. key .. ".floor", activeFloor)
    end
end)

AddEventHandler("onElevatorRemoved", function(id, revision, reason)
    id = math.tointeger(tonumber(id))
    if not id then return end
    if releasing[id] then releasing[id] = nil return end
    local key = byId[id]
    if not key then return end
    byId[id] = nil
    local L, st = BYKEY[key], S[key]
    if st.id ~= id then return end
    st.id = nil
    if tostring(reason) == "2" then   -- the platform releases a resource's lifts when the resource stops
        log("lifts: %s (elevator %d) released: this resource stopped", L.name, id)
        return
    end
    log("lifts: %s (elevator %d) was released by the server (reason %s): every game runs its own copy until it is "
        .. "adopted again", L.name, id, tostring(reason))
    local engine = st.engine
    CreateThread(function()
        Wait(3000)
        if available and not st.id and engine then adopt(L, engine, st.floor or L.start, choosePoint(L, st), "again after a release") end
    end)
end)

-- ------------------------------------------------------------------ once a second: points, games still waiting
local function tickLift(L)
    local st = S[L.key]
    local t = now()
    if not st.id then return end
    if #L.anchors > 1 and st.phase == "idle" and t - (st.anchoredAt or 0) >= HOLD_MS then
        local j, why = choosePoint(L, st)
        if j ~= st.anchor then
            -- the live state, not the last event: a trip that just started must never lose its lift
            local ok, snap = pcall(E.get, st.id)
            if ok and type(snap) == "table" and snap.phase == "idle" then
                st.floor = math.tointeger(tonumber(snap.activeFloor)) or st.floor
                movePoint(L, st, j, why)
            end
        end
    end
    if not next(st.waiting) then return end
    local all = positions()
    for player, w in pairs(st.waiting) do
        local p = all[player] or all[tostring(player)]
        if not p or not inBucket(p) or (w.kind == "missing" and toPoint(L, p, L.anchors[st.anchor]) > REACH_IN - 5) then
            st.waiting[player] = nil
        elseif not w.noted and t - w.since >= WAIT_WARN_MS then
            w.noted = true
            st.stuck = (st.stuck or 0) + 1
            local secs = (t - w.since) / 1000
            if w.kind == "missing" then
                log("lifts: %s: player %d's game has not received the lift's state %.0f s after it came within %.0f m of "
                    .. "its point (elevator %s, %s): that game runs its own copy", L.name, player, secs, w.reach,
                    tostring(st.id), st.engine)
                tell(player, ("%s: this game has not received the server's lift (elevator %s) -- it runs its own copy"):format(
                    L.name, tostring(st.id)))
            elseif w.kind == "noobject" then
                log("lifts: %s: player %d's game got the server's elevator %s (%s) %.0f s ago but has no lift with that hash "
                    .. "loaded: a wrong hash (the world changed?) or that game has not loaded the lift -- /cp_lifts forget %s "
                    .. "makes the games report it again", L.name, player, tostring(st.id), st.engine, secs, L.key)
                tell(player, ("%s: this game has the server's elevator %s but no lift with its hash %s loaded"):format(L.name,
                    tostring(st.id), st.engine))
            else
                log("lifts: %s: player %d's game has the lift loaded and the server's state (elevator %s) but has not shown "
                    .. "it for %.0f s (its cabin not loaded in that game yet?)", L.name, player, tostring(st.id), secs)
                tell(player, ("%s: this game has the server's elevator %s but has not shown it on the lift yet"):format(
                    L.name, tostring(st.id)))
            end
        end
    end
end

CreateThread(function()
    local errNote = {}
    while true do
        Wait(EVERY_MS)
        if available then
            for _, L in ipairs(LIFTS) do
                local ok, err = pcall(tickLift, L)
                if not ok then noteOnce(errNote, L.key, 60000, "lifts: %s: check failed: %s", L.name, tostring(err)) end
            end
        end
    end
end)

AddEventHandler("playerDropped", function()
    local id = tonumber(source)
    if not id then return end
    lastReport[id] = nil
    for _, L in ipairs(LIFTS) do
        local st = S[L.key]
        st.synced[id], st.waiting[id] = nil, nil
        if st.told then st.told[id] = nil end
    end
end)

-- ------------------------------------------------------------------ start
local function onStationNow()
    for _, p in pairs(positions()) do
        if inBucket(p) and CrystalPalace.onStation(p) then return true end
    end
    return false
end

AddEventHandler("onResourceStart", function(name)
    if name ~= RESOURCE or not available then return end
    local someone = onStationNow()
    local known = 0
    for _, L in ipairs(LIFTS) do
        local st = S[L.key]
        local engine, source = L.pinned, "the config (pinned)"
        if not engine then
            local kept = kget("lift." .. L.key .. ".engine")
            if type(kept) == "string" and kept:match(HEX16) then
                engine = "0x" .. kept:sub(3):upper()
                source = ("the last run (learned from %s)"):format(tostring(kget("lift." .. L.key .. ".by") or "a game"))
            end
        end
        if engine then
            known = known + 1
            local floor = L.start
            local keptFloor = int(kget("lift." .. L.key .. ".floor"))
            if someone and keptFloor and keptFloor >= 0 and keptFloor < L.count then floor = keptFloor end
            adopt(L, engine, floor, choosePoint(L, st), source)
        end
    end
    log("lifts: %d of %d lifts adopted at start (%s); the rest wait for a game on the station to see them", known,
        #LIFTS, someone and "players on the station: kept floors" or "nobody on the station: each at its start floor")
end)

-- ------------------------------------------------------------------ status and the operators' command
function CrystalPalace.liftsStatus(to)
    local lines = {}
    local function say(fmt, ...) local s = fmt:format(...) lines[#lines + 1] = s log("lifts: %s", s) end
    if not available then
        say("off: %s", lc.enabled == false and "config.lifts.enabled = false"
            or "this server has no network elevators (Open77.elevators): every game runs its own copy of each lift")
        return lines
    end
    local adopted, synced = 0, 0
    for _, L in ipairs(LIFTS) do
        local st = S[L.key]
        if st.id then
            adopted = adopted + 1
            local snap = select(2, pcall(E.get, st.id))
            local games = {}
            for player, id in pairs(st.synced) do if id == st.id then games[#games + 1] = tostring(player) end end
            table.sort(games)
            synced = synced + #games
            local a = L.anchors[st.anchor]
            say("%s: elevator %s, %s from %s; %s at %s%s; point %s (z %.1f)%s; %d trip(s)%s; synced now in %s",
                L.name, tostring(st.id), st.engine, tostring(st.source), type(snap) == "table" and tostring(snap.phase) or st.phase,
                floorName(L, type(snap) == "table" and snap.activeFloor or st.floor),
                type(snap) == "table" and snap.phase ~= "idle" and (" -> " .. floorName(L, snap.targetFloor)) or "",
                a.name, a.z, (st.moves or 0) > 0 and (", moved " .. st.moves .. " time(s)") or "", st.trips,
                st.lastTrip and (", last " .. st.lastTrip) or "",
                #games > 0 and ("player " .. table.concat(games, ", ")) or "no game (nobody near it, or not reported yet)")
        else
            say("%s: not adopted -- %s", L.name, st.blocked and (st.blocked.by and ("held by the resource " .. st.blocked.by
                .. " (elevator " .. tostring(st.blocked.id) .. ")") or ("refused: " .. tostring(st.blocked.reason)))
                or "waiting for a game on the station to see it")
        end
    end
    say("%d of %d adopted; %d game view(s) synced", adopted, #LIFTS, synced)
    return lines, adopted, synced
end

local function findLift(name)
    name = tostring(name or ""):lower()
    if BYKEY[name] then return BYKEY[name] end
    for _, L in ipairs(LIFTS) do
        if L.name:lower() == name or L.name:lower():gsub("%s+", "_") == name then return L end
    end
    for _, L in ipairs(LIFTS) do
        if L.name:lower():find(name, 1, true) or L.key:find(name, 1, true) then return L end
    end
    return nil
end

local function reply(src, kind, msg)
    log("cp_lifts: %s", msg)
    if src and src ~= 0 and CrystalPalace.notify then CrystalPalace.notify(src, kind, msg, 8000) end
end

RegisterCommand("cp_lifts", function(src, args)
    src = tonumber(src) or 0
    args = args or {}
    local sub = tostring(args[1] or ""):lower()
    if sub == "" or sub == "status" then
        local _, adopted, synced = CrystalPalace.liftsStatus()
        reply(src, "info", available and ("%d of %d lifts adopted, %d game view(s) synced (server log)."):format(adopted or 0,
            #LIFTS, synced or 0) or "Lifts are not synced on this server (server log).")
    elseif sub == "call" then
        local L, floor = findLift(args[2]), int(args[3])
        if not L or not floor then reply(src, "error", "usage: /cp_lifts call <lift> <floor 0..>  (lifts: grand, north, spoke, ring, north_spoke_1, north_spoke_2, north_ring)") return end
        local st = S[L.key]
        if not available or not st.id then reply(src, "error", L.name .. " is not adopted yet.") return end
        if floor < 0 or floor >= L.count then reply(src, "error", ("%s has floors 0..%d."):format(L.name, L.count - 1)) return end
        local from = L.floors[(st.floor or 0) + 1] or L.floors[1]
        local ms = math.max(3000, math.min(600000, math.floor(math.abs(L.floors[floor + 1] - from) / L.speed * 1500 + 5000)))
        st.callBy = ("/cp_lifts by %s"):format(src == 0 and "the console" or ("player " .. src))
        local ok, done = pcall(E.goTo, st.id, floor, { travelMs = ms })
        if ok and done then
            reply(src, "success", ("%s sent to %s (%.0f s on the server's clock): every game near it should see it go."):format(
                L.name, floorName(L, floor), ms / 1000))
        else
            st.callBy = nil
            reply(src, "error", ("%s did not go: %s"):format(L.name, ok and ("it is " .. tostring(st.phase) .. " -- try when it stands still") or tostring(done)))
        end
    elseif sub == "forget" then
        local which = tostring(args[2] or ""):lower()
        local list = which == "all" and LIFTS or { findLift(which) }
        if #list == 0 or not list[1] then reply(src, "error", "usage: /cp_lifts forget <lift|all>") return end
        for _, L in ipairs(list) do
            local st = S[L.key]
            if L.pinned then
                reply(src, "warning", L.name .. ": its hash is pinned in config.lifts; edit the config to change it.")
            else
                local was = st.id
                release(L, st)
                kdel("lift." .. L.key .. ".engine")
                kdel("lift." .. L.key .. ".by")
                st.engine, st.synced, st.waiting, st.told, st.contender, st.confirmed, st.blocked =
                    nil, {}, {}, {}, nil, false, nil
                reply(src, "info", ("%s: forgot its hash%s; the next game that sees it reports it again."):format(L.name,
                    was and (" and released elevator " .. tostring(was)) or ""))
            end
        end
    else
        reply(src, "error", "usage: /cp_lifts [status] | call <lift> <floor> | forget <lift|all>")
    end
end, true)

-- ------------------------------------------------------------------ the start lines
if not available then
    log("lifts: %d station lifts; %s -- every game runs its own copy of each lift", #LIFTS, lc.enabled == false and
        "off (config.lifts.enabled = false)" or "this server has no network elevators (Open77.elevators)")
else
    log("lifts: %d station lifts, network elevators on: each is adopted in bucket %d once a game on the station sees it "
        .. "(match within %.1f m), its hash kept in %s", #LIFTS, cfg.bucket, MATCH_M,
        KVP and "Open77.kvp" or "memory only (no Open77.kvp: learned again after a restart)")
    for _, L in ipairs(LIFTS) do
        for j, a in ipairs(L.anchors) do
            log("lifts: %s (%d floors%s) point %d/%d %s z %.1f: %s", L.name, L.count, L.pinned and (", pinned " .. L.pinned) or "",
                j, #L.anchors, a.name, a.z, reachText(L, a))
        end
    end
end
