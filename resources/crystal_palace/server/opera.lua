-- Crystal Palace (server): r36 -- the Holo Opera House's seats, to sit in.
--
-- The owner (2026-12-01): "opera house room - collision on chairs and isle down the middle". The seats are solid now
-- (the world: every run of seats a row of boxes over them) -- so a seat is taken with E: the player's game asks
-- (client/opera.lua), the server finds the nearest free seat within reach of where the player stands (the layout's
-- opera: every run of seats as an arc, the boxes' seats one by one), sits them down in it (Open77.animations.playAt, the
-- chair posture on the seat, facing the stage) and keeps it theirs.
-- r37.3 (the owner: "at the opera house when users sit down they are sitting down above the chair like a foot or two in
-- the air ... fix it"): the posture's anchor is the floor under the seat (r44: under its front edge, where the game anchors
-- its own sitters; 0.25 m behind it until then: bodies sat in the backs) -- r36 put it 0.15 m in front of the seat and sent the player's own body to wait on top of the row's collision (1.15 m up): the
-- platform moves the body there, and a body up there sat up there. No standAt now: the body comes to the seat itself
-- (arrivalRadius 1 m: the seat's pan stops it short, as a bar stool's counter does), and the seats' collision is their
-- backs and their pans under the cushion (generator/build30_theater.py), so nothing pushes a seated body up. E again -- or the posture ending: walking off, its time running out -- stands them up where they were
-- (the aisle they came from: teleported back, the rows are solid). A seat taken is nobody else's until it is free.
-- Logged: every sitting and standing (where, which seat, why), every refusal; /cp_opera prints who sits where.
local cfg = CrystalPalace.config
local ocfg = cfg.opera or {}
local log, notify, fmtPos = CrystalPalace.log, CrystalPalace.notify, CrystalPalace.fmtPos
local OP = CrystalPalace.layout and CrystalPalace.layout.opera

local enabled = ocfg.enabled ~= false and type(OP) == "table" and type(OP.runs) == "table" and
    CrystalPalace.operaSeats ~= nil and CrystalPalace.operaSeats.available
local REACH = tonumber(ocfg.reach) or 4.5           -- the seat's middle this close to the player (playAt reaches 5 m)
local PAN = tonumber(ocfg.pan) or 0.0               -- the posture's anchor: on the row's floor, this far behind the seat's front
                                                    -- edge. r44: none -- the game anchors its own sitters at the edge itself
                                                    -- (generator/data/r44_seats.json); r37.3's 0.25 m sat them in the backs
local ARRIVE = math.max(0.5, math.min(1.5, tonumber(ocfg.arrivalRadius) or 1.0))   -- r37.3: how close the body must come
local SIT_MS = math.max(60000, math.min(600000, tonumber(ocfg.sitMs) or 600000))
local TRIES = tonumber(ocfg.sitTries) or 3

local seats = {}            -- key -> player sitting there
local sitting = {}          -- player -> { key, seat, playback, from, since, tries }
local stats = { sat = 0, stood = 0, refused = 0, full = 0 }

local SEATS = CrystalPalace.operaSeats or {}

--- The nearest free seat within reach of pos (shared/opera.lua finds it), or nil.
local function nearestFree(pos)
    if not SEATS.available then return nil end
    return SEATS.nearest(pos, REACH, function(s) return seats[s.key] ~= nil end)
end
CrystalPalace.operaNearestSeat = nearestFree

local function posOf(pid)
    local ok, p = pcall(Open77.players.position, pid)
    if ok and type(p) == "table" and type(p.x) == "number" then return p end
    return nil
end

local SIT_AGAIN = { player_unavailable = true, player_not_ready = true, position_unavailable = true,
    transition_in_progress = true, anchor_move_refused = true, actor_busy = true }

local function sitDown(pid)
    local st = sitting[pid]
    if not st then return end
    local s = st.seat
    local A = Open77.animations
    if type(A) ~= "table" or type(A.playAt) ~= "function" then
        sitting[pid], seats[s.key] = nil, nil
        stats.refused = stats.refused + 1
        log("opera: player %d cannot sit: this server has no Open77.animations.playAt", pid)
        notify(pid, "error", "The opera's seats cannot be sat in on this server.", 4000)
        return
    end
    st.tries = st.tries + 1
    local anchor = { x = s.x - s.fx * PAN, y = s.y - s.fy * PAN, z = s.z }
    local okCall, state, err = pcall(A.playAt, pid, "chair", anchor, s.heading, {
        loop = true, durationMs = SIT_MS, arrivalRadius = ARRIVE })
    if okCall and type(state) == "table" and state.playbackId ~= nil then
        st.playback = tostring(state.playbackId)
        stats.sat = stats.sat + 1
        TriggerClientEvent("crystal_palace:seat", pid, { seated = true, seat = "the opera, " .. s.label })
        TriggerClientEvent("crystal_palace:opera:seated", pid, { seated = true, label = s.label })
        log("opera: player %d sits down in %s (seat %d, the posture on the floor at its front edge, %s, facing %.0f, arrival "
            .. "%.2f m; playback %s), from %s", pid, s.label, s.key, fmtPos(anchor), s.heading, ARRIVE, st.playback,
            fmtPos(st.from))
        notify(pid, "info", "Opera: you take your seat. E to stand up.", 4000)
        return
    end
    local reason = tostring(okCall and (err or state) or state)
    if SIT_AGAIN[reason:match("^[%w_]+") or ""] and st.tries < TRIES then
        log("opera: player %d cannot sit down yet (%s): trying again in 1 s (%d/%d)", pid, reason, st.tries, TRIES)
        SetTimeout(1000, function() if sitting[pid] == st and not st.playback then sitDown(pid) end end)
        return
    end
    sitting[pid], seats[s.key] = nil, nil
    stats.refused = stats.refused + 1
    log("opera: player %d could not sit down in %s: %s", pid, s.label, reason)
    notify(pid, "error", "Opera: you could not sit down there (" .. reason .. ").", 4000)
end

--- Stand a player up: the posture stopped (unless it already ended), back to where they stood, the seat free.
local function standUp(pid, why, ended)
    local st = sitting[pid]
    if not st then return false end
    sitting[pid] = nil
    seats[st.seat.key] = nil
    stats.stood = stats.stood + 1
    if st.playback and not ended and type(Open77.animations) == "table" and type(Open77.animations.stopAt) == "function" then
        local okCall, ok, err = pcall(Open77.animations.stopAt, st.playback)
        if not okCall or not ok then
            log("opera: player %d's chair posture %s did not stop (%s): %s", pid, st.playback, why, tostring(okCall and err or ok))
        end
    end
    if why ~= "dropped" then
        TriggerClientEvent("crystal_palace:seat", pid, { seated = false, why = why })
        TriggerClientEvent("crystal_palace:opera:seated", pid, { seated = false, why = why })
        if st.from and type(Open77.players) == "table" and type(Open77.players.teleport) == "function" then
            local okT, pending, whyT = pcall(Open77.players.teleport, pid, { x = st.from.x, y = st.from.y, z = st.from.z },
                { fade = false, timeoutMs = 6000 })
            if not okT or pending == nil then
                log("opera: player %d could not be put back in the aisle (%s)", pid, tostring(okT and whyT or pending))
            end
        end
    end
    log("opera: player %d stands up from %s (%s) after %.0f s%s", pid, st.seat.label, why, (GetGameTimer() - st.since) / 1000,
        why ~= "dropped" and (", back at " .. fmtPos(st.from)) or "")
    return true
end
CrystalPalace.operaStandUp = standUp

local function request(pid, msg)
    if not enabled then
        notify(pid, "error", "The opera's seats are off on this server.", 3000)
        return
    end
    if sitting[pid] then
        standUp(pid, "E")
        return
    end
    local pos = posOf(pid)
    if not pos then
        log("opera: player %d asked to sit, but the server does not know where they stand", pid)
        return
    end
    local s, d = nearestFree(pos)
    if not s then
        stats.full = stats.full + 1
        log("opera: player %d at %s asked to sit: no free seat within %.1f m", pid, fmtPos(pos), REACH)
        notify(pid, "info", "Opera: no free seat near you -- walk up to a row.", 3500)
        return
    end
    seats[s.key] = pid
    sitting[pid] = { seat = s, from = { x = pos.x, y = pos.y, z = pos.z }, since = GetGameTimer(), tries = 0 }
    log("opera: player %d at %s takes %s (%.1f m off)", pid, fmtPos(pos), s.label, d)
    sitDown(pid)
end

RegisterNetEvent("crystal_palace:opera:sit", function(msg)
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
    standUp(pid, "posture ended: " .. tostring(state.reason or "?"), true)
end)

AddEventHandler("playerDropped", function()
    local pid = tonumber(source)
    if pid and sitting[pid] then standUp(pid, "dropped", true) end
end)

local function status()
    local lines, n = {}, 0
    for pid, st in pairs(sitting) do
        n = n + 1
        lines[#lines + 1] = ("player %d in %s since %.0f s"):format(pid, st.seat.label, (GetGameTimer() - st.since) / 1000)
    end
    table.sort(lines)
    return ("opera: %s; %d sitting%s; %d sat down, %d stood up, %d refused, %d found no seat"):format(
        enabled and "on" or "off", n, n > 0 and (" (" .. table.concat(lines, "; ") .. ")") or "", stats.sat, stats.stood,
        stats.refused, stats.full)
end
CrystalPalace.operaStatus = status

RegisterCommand(ocfg.command or "cp_opera", function(src)
    local line = status()
    log("%s", line)
    if src and src > 0 then notify(src, "info", line, 8000) end
end, true)

if enabled then
    log("opera: %d seats to sit in (%d runs, %d in the boxes): E takes the nearest free one within %.1f m, E again stands up",
        CrystalPalace.operaSeats.count(), #OP.runs, #(OP.boxes or {}), REACH)
else
    log("opera: seats off (%s)", ocfg.enabled == false and "config.opera.enabled = false" or "no opera in this layout")
end
