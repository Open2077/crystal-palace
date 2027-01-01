-- Crystal Palace (server): r37.3 -- the palace's benches and the Food Hall's stools, to sit on.
--
-- The owner (2026-12-02): "make sure they actually sit rn at the opera house when users sit down they are sitting down
-- above the chair like a foot or two in the air dont copy that fix it then use it lasty add that to all the bench around
-- the palace placed along the walkways etc" and "stools for people to sit at" (the Food Hall's venues).
--
-- Every bench of the palace's (the layout's benches: the walkways', the decks', the gardens', NCART's halls') gives two
-- places, 0.5 m either side of its middle; every stool at a Food Hall venue (the layout's food.stools) one. E near one
-- (client/seats.lua shows the card) asks the server, which takes the nearest free place within reach of where the
-- player stands and sits them down there with Open77.animations.playAt: the posture's anchor is the FLOOR under the seat
-- (the platform's rule: a chair posture at seat height floats -- r36's opera did that), facing the way the seat faces --
-- a bench's "chair" posture (leaning back), a stool's "barsit" -- and no standAt: the body comes to the seat itself
-- (arrivalRadius 1 m: a seat's own collision stops it short; the benches' collision is their backs and their seats under
-- the seat now, build373.py). The place is theirs until they stand up: E again (back where they stood when they sat), or
-- the posture ending (walking off, its time running out), or leaving the server.
-- Logged: every sit and stand (who, which place, where, the anchor), every refusal and why; /cp_seats prints who sits
-- where and the counts.
-- r37.6 (0.36.0): the Sky Studio's six club chairs (the layout's studio.chairs) are places too, at the height the studio
-- stands at now (up, or down in its pit: server/studio.lua's state) and none while it rides; whoever sits in one is stood
-- up before it moves (CrystalPalace.seatsStudioMoves, from server/studio.lua).
-- r44 (a player: "Fix sofa seating alignment / clipping"): the posture's anchor is the floor under the seat's FRONT EDGE, where
-- the game anchors its own sitting people (generator/data/r44_seats.json: measured over the 20,795 seats they use), not
-- under its middle: bodies sat inside the backs. And every sofa and armchair of the palace is a place to sit (the
-- layout's sofas: two or three places side by side, 4,178 in all).
local cfg = CrystalPalace.config
local scfg = cfg.seats or {}
local log, notify, fmtPos = CrystalPalace.log, CrystalPalace.notify, CrystalPalace.fmtPos
local L = CrystalPalace.layout or {}
local VERSION = "0.44.0"

local enabled = scfg.enabled ~= false
local REACH = tonumber(scfg.reach) or 2.0                -- the place's anchor this close to the player (horizontally) ...
local REACH_DZ = tonumber(scfg.reachDz) or 1.6           -- ... and this close in height
local ARRIVE = math.max(0.5, math.min(1.5, tonumber(scfg.arrivalRadius) or 1.0))
local SIT_MS = math.max(60000, math.min(600000, tonumber(scfg.sitMs) or 600000))
local TRIES = tonumber(scfg.sitTries) or 3
local BENCH_PROFILE = scfg.benchProfile or "chair"
local STOOL_PROFILE = scfg.stoolProfile or "barsit"
local STOOL_FRONT = tonumber(scfg.stoolFront) or 0.174   -- r44: a stool's front edge, from its middle
local ARMCHAIR_FRONT = tonumber(scfg.armchairFront) or 0.317 -- ... an armchair's (the Sky Studio's)

-- ------------------------------------------------------------------ the places
local PLACES = {}            -- i -> { key, kind, x, y, z, heading, label, profile }
local GRID = {}              -- "gx:gy" (4 m cells) -> { i, ... }
local function cellKey(x, y) return math.floor(x / 4) .. ":" .. math.floor(y / 4) end
local function add(p)
    PLACES[#PLACES + 1] = p
    p.i = #PLACES
    local k = cellKey(p.x, p.y)
    GRID[k] = GRID[k] or {}
    table.insert(GRID[k], p.i)
end

local nBench, nStool, nSofa, nSofaPlaces = 0, 0, 0, 0
do
    local B = type(L.benches) == "table" and L.benches or nil
    if B and type(B.list) == "table" then
        local depth = tonumber(B.depth) or 0.297
        for bi, b in ipairs(B.list) do
            local a = math.rad(tonumber(b[4]) or 0)
            local c, s = math.cos(a), math.sin(a)
            for si, off in ipairs(B.seats or { -0.5, 0.5 }) do
                -- the bench's local (off, depth) turned with it: its seat faces its local +y, the game's heading = its yaw
                add({ key = ("bench:%d:%d"):format(bi, si), kind = "bench", x = b[1] + off * c - depth * s,
                      y = b[2] + off * s + depth * c, z = b[3], heading = (tonumber(b[4]) or 0) % 360.0,
                      label = ("a bench (seat %d)"):format(si), profile = BENCH_PROFILE })
            end
            nBench = nBench + 1
        end
    end
    local F = type(L.food) == "table" and L.food or nil
    local names = {}
    for _, v in ipairs(F and F.venues or {}) do names[v.id] = v.name end
    for si, st in ipairs(F and F.stools or {}) do
        local sa = math.rad(tonumber(st[4]) or 0)
        add({ key = ("stool:%d"):format(si), kind = "stool", x = st[1] - math.sin(sa) * STOOL_FRONT, y = st[2] + math.cos(sa) * STOOL_FRONT,
              z = st[3], heading = (tonumber(st[4]) or 0) % 360.0,
              label = ("a stool at %s"):format(names[st[5]] or tostring(st[5])), profile = STOOL_PROFILE, venue = st[5] })
        nStool = nStool + 1
    end
    -- r44: the sofas and armchairs: x, y, z, yaw, kind; a kind's places in its own frame, and the way they face
    local SO = type(L.sofas) == "table" and L.sofas or nil
    for i, v in ipairs(SO and SO.list or {}) do
        local k = SO.kinds[v[5]]
        if k then
            local a = math.rad(v[4])
            local c, s = math.cos(a), math.sin(a)
            local hd = (v[4] - math.deg(math.atan(k.face[1], k.face[2]))) % 360.0
            for j, q in ipairs(k.at) do
                add({ key = ("sofa:%d:%d"):format(i, j), kind = "sofa", x = v[1] + q[1] * c - q[2] * s, y = v[2] + q[1] * s + q[2] * c,
                      z = v[3], heading = hd, label = k.name, profile = BENCH_PROFILE })
                nSofaPlaces = nSofaPlaces + 1
            end
            nSofa = nSofa + 1
        end
    end
end
-- r37.6: the Sky Studio's chairs (its frame: x, y, the way a sitter faces): their places move with it
local nStudio = 0
local STU = type(L.studio) == "table" and L.studio or nil
do
    if STU and type(STU.chairs) == "table" then
        local a0 = math.rad(tonumber(STU.yaw) or 0)
        local c0, s0 = math.cos(a0), math.sin(a0)
        for i, ch in ipairs(STU.chairs) do
            local hd = ((tonumber(STU.yaw) or 0) + ch[3]) % 360.0
            local a = math.rad(hd)
            local x, y = STU.x + c0 * ch[1] - s0 * ch[2], STU.y + s0 * ch[1] + c0 * ch[2]
            -- the front edge of its seat, facing the way the chair faces
            add({ key = ("studio:%d"):format(i), kind = "chair", x = x - math.sin(a) * ARMCHAIR_FRONT, y = y + math.cos(a) * ARMCHAIR_FRONT,
                  z = STU.floor, heading = hd, label = ("a chair in the Sky Studio (%d)"):format(i), profile = BENCH_PROFILE,
                  studio = i })
            nStudio = nStudio + 1
        end
    end
end
--- a place's height now: the studio's chairs where the studio stands (nil while it rides: nobody sits down then)
local function placeZ(p)
    if not p.studio then return p.z end
    local SS = CrystalPalace.studioServer
    local st = SS and SS.state and SS.state() or "up"
    if st == "up" then return p.z end
    if st == "down" then return p.z - (tonumber(STU.drop) or 0) end
    return nil
end
if #PLACES == 0 then enabled = false end

local taken = {}             -- place key -> player
local sitting = {}           -- player -> { place, playback, from, since, tries }
local stats = { sat = 0, stood = 0, refused = 0, none = 0 }
local lastAsk = {}

--- The nearest free place to pos within reach, and how far (horizontally); or nil.
local function nearestFree(pos)
    if type(pos) ~= "table" or type(pos.x) ~= "number" then return nil end
    local best, bd = nil, nil
    local gx, gy = math.floor(pos.x / 4), math.floor(pos.y / 4)
    for dx = -1, 1 do
        for dy = -1, 1 do
            for _, i in ipairs(GRID[(gx + dx) .. ":" .. (gy + dy)] or {}) do
                local p = PLACES[i]
                local pz = placeZ(p)
                if pz and not taken[p.key] and math.abs((pos.z or pz) - pz) <= REACH_DZ then
                    local d = math.sqrt((p.x - pos.x) ^ 2 + (p.y - pos.y) ^ 2)
                    if d <= REACH and (not bd or d < bd) then best, bd = p, d end
                end
            end
        end
    end
    return best, bd
end
CrystalPalace.seatsNearestFree = nearestFree

local function posOf(pid)
    local ok, p = pcall(Open77.players.position, pid)
    if ok and type(p) == "table" and type(p.x) == "number" then return p end
    return nil
end

local SIT_AGAIN = { player_unavailable = true, player_not_ready = true, position_unavailable = true,
    transition_in_progress = true, anchor_move_refused = true, actor_busy = true }

local function tell(pid, seated, p, why)
    TriggerClientEvent("crystal_palace:seat", pid, { seated = seated, seat = p and p.label or nil, why = why })
    TriggerClientEvent("crystal_palace:seats:state", pid, { seated = seated, label = p and p.label or nil, kind = p and p.kind,
                                                            why = why })
end

local function sitDown(pid)
    local st = sitting[pid]
    if not st then return end
    local p = st.place
    local A = Open77.animations
    if type(A) ~= "table" or type(A.playAt) ~= "function" then
        sitting[pid], taken[p.key] = nil, nil
        stats.refused = stats.refused + 1
        log("seats: player %d cannot sit: this server has no Open77.animations.playAt", pid)
        notify(pid, "error", "Seats cannot be sat on on this server.", 4000)
        return
    end
    st.tries = st.tries + 1
    local pz = placeZ(p)
    if not pz then
        sitting[pid], taken[p.key] = nil, nil
        log("seats: player %d cannot sit on %s: the Sky Studio is moving", pid, p.label)
        notify(pid, "info", "The Sky Studio is moving -- sit down when it stops.", 3500)
        return
    end
    local anchor = { x = p.x, y = p.y, z = pz }
    local okCall, state, err = pcall(A.playAt, pid, p.profile, anchor, p.heading, {
        loop = true, durationMs = SIT_MS, arrivalRadius = ARRIVE })
    if okCall and type(state) == "table" and state.playbackId ~= nil then
        st.playback = tostring(state.playbackId)
        stats.sat = stats.sat + 1
        tell(pid, true, p)
        log("seats: player %d sits down on %s (%s, the %s posture on the floor at %s, facing %.0f, arrival %.2f m; playback %s), "
            .. "from %s", pid, p.label, p.key, p.profile, fmtPos(anchor), p.heading, ARRIVE, st.playback, fmtPos(st.from))
        notify(pid, "info", "You sit down. E to stand up.", 3500)
        return
    end
    local reason = tostring(okCall and (err or state) or state)
    if SIT_AGAIN[reason:match("^[%w_]+") or ""] and st.tries < TRIES then
        log("seats: player %d cannot sit down yet (%s): trying again in 1 s (%d/%d)", pid, reason, st.tries, TRIES)
        SetTimeout(1000, function() if sitting[pid] == st and not st.playback then sitDown(pid) end end)
        return
    end
    sitting[pid], taken[p.key] = nil, nil
    stats.refused = stats.refused + 1
    log("seats: player %d could not sit down on %s (%s): %s", pid, p.label, p.key, reason)
    notify(pid, "error", "You could not sit down there (" .. reason .. ").", 4000)
end

--- Stand a player up: the posture stopped (unless it already ended), the place free. back: put them where they stood.
local function standUp(pid, why, ended, back)
    local st = sitting[pid]
    if not st then return false end
    sitting[pid] = nil
    taken[st.place.key] = nil
    stats.stood = stats.stood + 1
    if st.playback and not ended and type(Open77.animations) == "table" and type(Open77.animations.stopAt) == "function" then
        local okCall, ok, err = pcall(Open77.animations.stopAt, st.playback)
        if not okCall or not ok then
            log("seats: player %d's posture %s did not stop (%s): %s", pid, st.playback, why, tostring(okCall and err or ok))
        end
    end
    if why ~= "dropped" then
        tell(pid, false, st.place, why)
        if back and st.from and type(Open77.players) == "table" and type(Open77.players.teleport) == "function" then
            local okT, pending, whyT = pcall(Open77.players.teleport, pid, { x = st.from.x, y = st.from.y, z = st.from.z },
                { fade = false, timeoutMs = 6000 })
            if not okT or pending == nil then
                log("seats: player %d could not be put back where they stood (%s)", pid, tostring(okT and whyT or pending))
            end
        end
    end
    log("seats: player %d stands up from %s (%s) after %.0f s%s", pid, st.place.label, why, (GetGameTimer() - st.since) / 1000,
        back and (", back at " .. fmtPos(st.from)) or "")
    return true
end
CrystalPalace.seatsStandUp = standUp

--- r37.6: the Sky Studio is about to move: everyone in one of its chairs stands up (where they sit: they ride with it, or
--- are walked out by it). Returns how many.
function CrystalPalace.seatsStudioMoves(state)
    local n = 0
    for pid, st in pairs(sitting) do
        if st.place.studio then
            standUp(pid, "the Sky Studio " .. (state == "rising" and "rises" or "sinks"), false, false)
            n = n + 1
        end
    end
    return n
end

local function request(pid, msg)
    if not enabled then
        notify(pid, "error", "Seats are off on this server.", 3000)
        return
    end
    local now = GetGameTimer()
    if lastAsk[pid] and now - lastAsk[pid] < 600 then return end
    lastAsk[pid] = now
    if sitting[pid] then
        standUp(pid, "E", false, true)
        return
    end
    if msg.stand then
        -- r37.3: a booked flight's passenger held in a shuttle seat (server/shuttle.lua) stands up with the same E
        if type(CrystalPalace.shuttleStandUp) == "function" and CrystalPalace.shuttleStandUp(pid, "E") then
            log("seats: player %d stands up from their shuttle seat (E)", pid)
        end
        return
    end
    local pos = posOf(pid)
    if not pos then
        log("seats: player %d asked to sit, but the server does not know where they stand", pid)
        return
    end
    local p, d = nearestFree(pos)
    if not p then
        stats.none = stats.none + 1
        log("seats: player %d at %s asked to sit: no free place within %.1f m", pid, fmtPos(pos), REACH)
        notify(pid, "info", "No free seat right here -- step up to a sofa, a bench or a stool.", 3000)
        return
    end
    taken[p.key] = pid
    sitting[pid] = { place = p, from = { x = pos.x, y = pos.y, z = pos.z }, since = GetGameTimer(), tries = 0 }
    log("seats: player %d at %s takes %s (%s, %.1f m off)", pid, fmtPos(pos), p.label, p.key, d)
    sitDown(pid)
end

RegisterNetEvent("crystal_palace:seats:sit", function(msg)
    local pid = tonumber(source)
    if not pid then return end
    request(pid, type(msg) == "table" and msg or {})
end)

AddEventHandler("onPlayerAnimationChanged", function(playerId, state)
    local pid = tonumber(playerId)
    local st = pid and sitting[pid]
    if not st or not st.playback then return end
    if type(state) == "string" and type(json) == "table" and type(json.decode) == "function" then
        local okD, decoded = pcall(json.decode, state)
        state = okD and decoded or nil
    end
    if type(state) ~= "table" or state.active ~= false then return end
    if state.playbackId ~= nil and tostring(state.playbackId) ~= st.playback then return end
    standUp(pid, "posture ended: " .. tostring(state.reason or "?"), true, false)
end)

AddEventHandler("playerDropped", function()
    local pid = tonumber(source)
    if pid and sitting[pid] then standUp(pid, "dropped", true, false) end
    if pid then lastAsk[pid] = nil end
end)

local function status()
    local lines, n = {}, 0
    for pid, st in pairs(sitting) do
        n = n + 1
        lines[#lines + 1] = ("player %d on %s since %.0f s"):format(pid, st.place.label, (GetGameTimer() - st.since) / 1000)
    end
    table.sort(lines)
    return ("seats %s: %s; %d places (%d on %d sofas and armchairs, %d benches, %d stools, %d chairs in the Sky Studio); %d sitting%s; "
        .. "%d sat down, %d stood up, %d refused, %d found no place"):format(VERSION, enabled and "on" or "off", #PLACES, nSofaPlaces, nSofa,
        nBench, nStool, nStudio, n,
        n > 0 and (" (" .. table.concat(lines, "; ") .. ")") or "", stats.sat, stats.stood, stats.refused, stats.none)
end
CrystalPalace.seatsStatus = status
CrystalPalace.seatsPlaces = function() return PLACES end
CrystalPalace.seatOf = function(pid) local st = sitting[tonumber(pid) or -1] return st and st.place or nil end

RegisterCommand(scfg.command or "cp_seats", function(src)
    local line = status()
    log("%s", line)
    if src and src > 0 then notify(src, "info", line, 8000) end
end, true)

if enabled then
    log("seats %s: %d places to sit (%d sofas and armchairs with %d, %d benches, two each, the %s posture; %d stools, the %s posture; "
        .. "%d chairs in the Sky Studio, where it stands, the %s posture), each at its seat's front edge: E takes the nearest free one "
        .. "within %.1f m, E again stands up", VERSION, #PLACES, nSofa, nSofaPlaces, nBench, BENCH_PROFILE, nStool, STOOL_PROFILE,
        nStudio, BENCH_PROFILE, REACH)
else
    log("seats %s: off (%s)", VERSION, scfg.enabled == false and "config.seats.enabled = false" or "no seats in this layout")
end
