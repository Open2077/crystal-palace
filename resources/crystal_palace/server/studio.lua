-- Crystal Palace (server): r37.4 -- the Sky Studio rises out of the Sky Deck's floor and sinks back into its pit.
--
-- The owner (2026-12-02): "build a super high tech futristic elevator that is under neath the skydeck that brings the
-- entire studio up to inside the skydeck wrapped in glass make it build seamlessley into the floor so it can retract
-- underneath the skydeck as a white floor only a person can get in the dj booth studio when the floor elevator has been
-- called"; "so it cant rise up ? i refuse to belevie that we are on game version 2.5 not 2.31" (r37.3 stood the studio on
-- the deck, wrongly saying it could not move: the owner's game is 2.50).
--
-- The server owns the studio's state -- down (in its pit, its white roof the deck's floor), rising, up, lowering -- and
-- when the ride began on its wall clock (Open77.time.unix); every game draws the studio as its own props and moves every
-- part on that clock (client/studio.lua), so all games show it at the same height at the same moment. Staff call it: E at
-- the call point beside its door (crystal_palace:studio:call, checked here: who, and how close), or /cp_studio
-- [up | down | state]. Before it rises, anyone standing on its place is walked to the deck in front of its door; before it
-- sinks, anyone inside is walked out and it waits clearMs. While it is down its sector (STU) is off on the server
-- (CrystalPalace.sectorOff: no guard, no music place over its roof) and in every game (the state they are sent).
-- r37.5 (0.37.0): the owner: "make button on inside to retract under floor while dj is inside booth". The control post
-- inside (by the DJ's counter): E there (staff, inside it) takes the studio down WITH whoever is in it -- they ride down
-- (each rider's game moves its own body with the floor every frame: client/studio.lua) into its pit, a room under the
-- deck (its floor and walls: the world's collision) -- and up again. The call point outside still empties it first.
-- Every ride's state says whether it carries riders (rising always does: whoever is in the pit comes up with it).
-- Nobody is left under the deck: a player who is not staff, down in its pit, is walked out to the deck by E at the
-- control post (they cannot take it up), and anyone found in its empty pit after it rose (a ride their game missed) is
-- walked out to the deck too.
-- r37.6 (0.38.0): "everything should still work as normal when studio is retracted": its sector (STU) follows it instead
-- of going off -- up, its own place; down, its pit (the deck over its roof the Sky Deck's again); riding, both
-- (CrystalPalace.sectorZ, as in every game) -- so its guard, its music place and its DJ's panel work down there as up here;
-- whoever sits in one of its chairs (server/seats.lua) is stood up before it moves.
-- Logged as "[crystal_palace] studio: ..." -- every call (who, from where, allowed or why not), every ride (from, to, how
-- long, who was walked off, riders or not), every state sent, refusals; /cp_studio state says it all.
local cfg = CrystalPalace.config
local scfg = cfg.studio or {}
local log, notify = CrystalPalace.log, CrystalPalace.notify
local L = CrystalPalace.layout or {}
local ST = type(L.studio) == "table" and L.studio or nil
local VERSION = "0.38.0"
local RISE_MS = math.max(2000, math.floor(tonumber(scfg.riseMs) or 9000))
local LOWER_MS = math.max(2000, math.floor(tonumber(scfg.lowerMs) or 9000))
local CLEAR_MS = math.max(0, math.floor(tonumber(scfg.clearMs) or 2500))
local CALL_R = tonumber(scfg.callRadius) or 2.2
local PERMS = scfg.permissions or { "crystal_palace.staff", "crystal_palace.admin", "command.cp_go" }
local CMD = scfg.command or "cp_studio"
local enabled = scfg.enabled ~= false and ST ~= nil and type(ST.body) == "string"

local S = { state = "down", t0 = nil, mono0 = 0, dur = 0, by = nil, why = "the resource started", seq = 0,
            calls = 0, refused = 0, rides = 0, walked = 0, sent = 0, pending = nil, riders = false, inside = 0,
            leftPit = 0, pitSeen = {} }
local PIT = tonumber(ST and ST.pitFloor)
local BTN = ST and ST.button
local M = {}
CrystalPalace.studioServer = M
CrystalPalace.sectorOff = CrystalPalace.sectorOff or {}
CrystalPalace.sectorZ = CrystalPalace.sectorZ or {}

local function nowMs() return math.floor(tonumber(GetGameTimer()) or 0) end
local function wall()
    if type(Open77) == "table" and type(Open77.time) == "table" and type(Open77.time.unix) == "function" then
        local ok, v = pcall(Open77.time.unix)
        if ok and type(v) == "number" then return v end
    end
    return nil
end
local function fmt(p)
    if type(p) ~= "table" then return "?" end
    return ("%.1f %.1f %.1f"):format(tonumber(p.x) or 0, tonumber(p.y) or 0, tonumber(p.z) or 0)
end
local function posOf(id)
    if type(Open77) ~= "table" or type(Open77.players) ~= "table" or type(Open77.players.position) ~= "function" then return nil end
    local ok, p = pcall(Open77.players.position, id)
    if ok and type(p) == "table" and type(p.x) == "number" then return p end
    return nil
end
local function players()
    if type(Open77) == "table" and type(Open77.players) == "table" and type(Open77.players.all) == "function" then
        local ok, ids = pcall(Open77.players.all)
        if ok and type(ids) == "table" then return ids end
    end
    if type(GetPlayers) == "function" then
        local ok, ids = pcall(GetPlayers)
        if ok and type(ids) == "table" then return ids end
    end
    return {}
end
local function nameOf(id)
    if type(GetPlayerName) == "function" then
        local ok, n = pcall(GetPlayerName, id)
        if ok and n then return tostring(n) end
    end
    return "player " .. tostring(id)
end

--- a point in the studio's frame: lx right, ly toward its front (its door), from its middle
local function toLocal(p)
    local dx, dy = p.x - ST.x, p.y - ST.y
    local a = math.rad(ST.yaw or 0)
    local c, s = math.cos(a), math.sin(a)
    return c * dx + s * dy, -s * dx + c * dy
end
--- on its place (the footprint and 0.4 m round it), from 1 m under the deck to its roof
local function onPlace(p, pad)
    if not p then return false end
    local lx, ly = toLocal(p)
    pad = pad or 0.4
    return math.abs(lx) <= ST.w / 2 + pad and math.abs(ly) <= ST.d / 2 + pad and p.z >= ST.deck - 1.0 and p.z <= ST.deck + ST.top + 0.5
end

--- r37.6: its sector follows it: up, its own place; down, its pit; riding, both (the heights it covers)
local function sectorWhere()
    if S.state == "up" then return "at its up place" end
    if S.state == "down" then return "in its pit" end
    return "in its pit and its up place (it rides)"
end
local function setSector()
    local id = ST.sector or "STU"
    CrystalPalace.sectorOff[id] = nil
    local lo = (PIT or (ST.floor - (tonumber(ST.drop) or 0))) - 0.6
    if S.state == "up" then CrystalPalace.sectorZ[id] = nil
    elseif S.state == "down" then CrystalPalace.sectorZ[id] = { lo, ST.deck - 0.6 }
    else CrystalPalace.sectorZ[id] = { lo, ST.deck + (tonumber(ST.top) or 3.95) } end
end

local function message()
    local w = wall()
    local age = (nowMs() - S.mono0) / 1000.0
    return { v = VERSION, state = S.state, t0 = S.t0, dur = S.dur, age = S.dur > 0 and age or 0, seq = S.seq,
             now = w, by = S.by, riders = S.riders }
end
local function send(target, why)
    local ok, err = pcall(TriggerClientEvent, "crystal_palace:studio:state", target, message())
    S.sent = S.sent + 1
    if not ok then log("studio: sending the state (%s) to %s failed: %s", tostring(why), tostring(target), tostring(err)) end
end

--- the state changes: every game is told; the sector follows
local function setState(state, dur, by, why, riders)
    local was = S.state
    S.state, S.dur, S.by, S.why = state, dur or 0, by, why
    S.riders = riders == true
    S.t0, S.mono0 = wall(), nowMs()
    S.seq = S.seq + 1
    setSector()
    -- r37.5: the DJ booth's screen anchors (the TV rooms' way) follow it: into its pit when it is down, up when it is up
    if (state == "down" or state == "up") and CrystalPalace.djboothServer and CrystalPalace.djboothServer.studioMoved then
        pcall(CrystalPalace.djboothServer.studioMoved, state == "down" and -(tonumber(ST.drop) or 0) or 0.0)
    end
    -- r37.6: whoever sits in one of its chairs stands up before it moves (server/seats.lua)
    if (state == "rising" or state == "lowering") and CrystalPalace.seatsStudioMoves then
        local okS, n = pcall(CrystalPalace.seatsStudioMoves, state)
        if okS and (n or 0) > 0 then log("studio: %d stood up from its chairs before it %s", n, state == "rising" and "rises" or "sinks") end
    end
    log("studio: %s -> %s%s (%s, by %s; its sector %s %s%s)", was, state, (dur and dur > 0) and (" over %.1f s"):format(dur / 1000) or "",
        tostring(why), tostring(by or "the server"), ST.sector or "STU", sectorWhere(),
        S.riders and "; whoever is in it rides with it" or "")
    send(-1, state)
end

--- one player walked to the deck in front of the door (told why)
local function walkOut(id, p, why, said)
    local o = ST.out
    log("studio: walking %s (%d) at %s to the deck in front of its door (%s)", nameOf(id), id, fmt(p), why)
    if CrystalPalace.travel then
        CrystalPalace.travel(id, { pos = { x = o.x, y = o.y, z = o.z, heading = o.heading }, bucket = cfg.bucket,
                                   label = "in front of the Sky Studio" }, "studio " .. why, function(placed, reason)
            if not placed then log("studio: walking %d off failed: %s", id, tostring(reason)) end
        end, { fade = true, settleMs = 6000 })
    end
    notify(id, "info", "The Sky Studio: " .. said, 5000)
end

--- everyone matching test is walked to the deck in front of the door; returns how many
local function walkOff(test, why)
    local n = 0
    for _, id in ipairs(players()) do
        id = tonumber(id)
        local p = id and posOf(id)
        if p and test(id, p) then
            n = n + 1
            walkOut(id, p, why, why == "rising" and "it is rising here -- stand clear." or "it is going down -- out you go.")
        end
    end
    S.walked = S.walked + n
    return n
end

--- r37.5: in its pit, the room under the deck (its footprint, from under its pit's floor to under the deck)
local function inPitRoom(p)
    if not p then return false end
    local lx, ly = toLocal(p)
    local floor = PIT or (ST.floor - (tonumber(ST.drop) or 0))
    return math.abs(lx) <= ST.w / 2 + 0.3 and math.abs(ly) <= ST.d / 2 + 0.3 and p.z < ST.deck - 0.8 and p.z > floor - 1.5
end

--- the rides: up from down; down from up (everyone out first)
local function rise(by, why)
    if S.state == "up" or S.state == "rising" then return false, "it is already " .. S.state end
    if S.state == "lowering" then return false, "it is going down: call it again when it is down" end
    local n = walkOff(function(_, p) return onPlace(p, 0.6) and p.z < ST.deck + 2.5 end, "rising")
    S.rides = S.rides + 1
    -- r37.5: whoever is down in it (in the pit) rides up with it
    setState("rising", RISE_MS, by, why .. (n > 0 and (", %d walked off its place"):format(n) or ""), true)
    S.pending = { at = nowMs() + RISE_MS, to = "up", seq = S.seq }
    return true
end
local function lower(by, why, riders)
    if S.state == "down" or S.state == "lowering" then return false, "it is already " .. S.state end
    if S.pending and S.pending.to == "lowering" then return false, "it is about to go down" end
    if S.state == "rising" then return false, "it is still rising: send it down when it is up" end
    if riders then
        -- r37.5: from the control post inside: down at once, with whoever is in it
        S.rides = S.rides + 1
        setState("lowering", LOWER_MS, by, why, true)
        S.pending = { at = nowMs() + LOWER_MS, to = "down", seq = S.seq }
        return true
    end
    local n = walkOff(function(_, p) return onPlace(p, 0.0) and p.z > ST.deck - 0.5 end, "lowering")
    S.rides = S.rides + 1
    local wait = n > 0 and CLEAR_MS or 0
    S.pending = { at = nowMs() + wait, to = "lowering", seq = S.seq, by = by, why = why, walked = n }
    if wait == 0 then
        S.pending = nil
        setState("lowering", LOWER_MS, by, why)
        S.pending = { at = nowMs() + LOWER_MS, to = "down", seq = S.seq }
    else
        log("studio: %d walked out; it goes down in %.1f s", n, wait / 1000)
    end
    return true
end

--- r37.5: nobody left in its empty pit once it is up (a rider whose game missed the ride up): seen there twice, 2 s
--- apart, with it up for 3 s at least -- walked out to the deck
local pitAt = 0
local function pitCheck()
    local t = nowMs()
    if t - pitAt < 2000 then return end
    pitAt = t
    if S.state ~= "up" or t - S.mono0 < 3000 then S.pitSeen = {} return end
    local seen = {}
    for _, id in ipairs(players()) do
        id = tonumber(id)
        local p = id and posOf(id)
        if p and inPitRoom(p) then
            seen[id] = (S.pitSeen[id] or 0) + 1
            if seen[id] >= 2 then
                seen[id] = nil
                S.leftPit = S.leftPit + 1
                walkOut(id, p, "found in its empty pit after it rose", "you were left under the deck -- back up you go.")
            end
        end
    end
    S.pitSeen = seen
end

CreateThread(function()
    while true do
        Wait(200)
        if enabled then pitCheck() end
        local p = S.pending
        if p and nowMs() >= p.at then
            S.pending = nil
            if p.to == "up" and S.state == "rising" and S.seq == p.seq then
                setState("up", 0, S.by, "the ride up ended")
            elseif p.to == "down" and S.state == "lowering" and S.seq == p.seq then
                setState("down", 0, S.by, "the ride down ended")
            elseif p.to == "lowering" and S.state == "up" then
                setState("lowering", LOWER_MS, p.by, (p.why or "") .. (", %d walked out first"):format(p.walked or 0))
                S.pending = { at = nowMs() + LOWER_MS, to = "down", seq = S.seq }
            end
        end
    end
end)

--- a call: up when down, down when up (want = "up" / "down" / nil: the other way)
function M.call(id, want, why)
    S.calls = S.calls + 1
    if not enabled then return false, "the Sky Studio is off on this server" end
    want = want or ((S.state == "down" or S.state == "lowering") and "up" or "down")
    if want == "up" then return rise(id and (nameOf(id) .. " (" .. id .. ")") or "the server", why) end
    return lower(id and (nameOf(id) .. " (" .. id .. ")") or "the server", why)
end
--- r37.5: the control post inside: down with whoever is in it when it is up, up when it is down
function M.inside(id, why)
    S.calls = S.calls + 1
    if not enabled then return false, "the Sky Studio is off on this server" end
    local who = id and (nameOf(id) .. " (" .. id .. ")") or "the server"
    if S.state == "up" then return lower(who, why, true) end
    if S.state == "down" then return rise(who, why) end
    return false, "it is " .. S.state .. ": wait for it to stop"
end
function M.state() return S.state, S end
function M.message() return message() end

RegisterNetEvent("crystal_palace:studio:hello", function()
    local id = tonumber(source)
    if not id or not enabled then return end
    send(id, "hello")
end)

RegisterNetEvent("crystal_palace:studio:call", function(msg)
    local id = tonumber(source)
    if not id or not enabled then return end
    local p = posOf(id)
    local pl = ST.pillar
    local d = p and math.sqrt((p.x - pl.x) ^ 2 + (p.y - pl.y) ^ 2) or math.huge
    if not p or d > CALL_R + 0.8 or math.abs(p.z - pl.z) > 2.5 then
        S.refused = S.refused + 1
        log("studio: %s (%d) asked at %s, %.1f m from the call point: refused (too far)", nameOf(id), id, fmt(p), d)
        return
    end
    local yes, perm = CrystalPalace.permitted(id, PERMS)
    if not yes then
        S.refused = S.refused + 1
        log("studio: %s (%d) asked at the call point: refused (%s)", nameOf(id), id, tostring(perm))
        notify(id, "warning", "The Sky Studio: staff only.", 5000)
        return
    end
    local want = type(msg) == "table" and (msg.want == "up" or msg.want == "down") and msg.want or nil
    local ok, why = M.call(id, want, "the call point (" .. tostring(perm) .. ")")
    if not ok then
        log("studio: %s (%d) asked at the call point: not now (%s)", nameOf(id), id, tostring(why))
        notify(id, "info", "The Sky Studio: " .. tostring(why) .. ".", 5000)
    else
        notify(id, "success", S.state == "rising" and "The Sky Studio is rising." or "The Sky Studio is going down.", 4000)
    end
end)

--- r37.5: inside the studio where it is now (up: on the deck; down: in its pit), at the control post
local function insideNow(p)
    if not p or S.state == "rising" or S.state == "lowering" then return false, 0 end
    local floor = S.state == "down" and (PIT or (ST.floor - ST.drop)) or ST.floor
    local lx, ly = toLocal(p)
    if math.abs(lx) > ST.w / 2 - 0.05 or math.abs(ly) > ST.d / 2 - 0.05 or p.z < floor - 0.6 or p.z > floor + 3.0 then return false, 0 end
    local d = BTN and math.sqrt((p.x - BTN.x) ^ 2 + (p.y - BTN.y) ^ 2) or 0
    return true, d
end

RegisterNetEvent("crystal_palace:studio:inside", function()
    local id = tonumber(source)
    if not id or not enabled then return end
    local p = posOf(id)
    local yes, d = insideNow(p)
    if not yes or d > ((BTN and BTN.r) or 1.6) + 0.8 then
        S.refused = S.refused + 1
        log("studio: %s (%d) pressed the control post from %s (%s): refused", nameOf(id), id, fmt(p),
            yes and ("%.1f m from it"):format(d) or ("not inside it, it is " .. S.state))
        return
    end
    local ok, perm = CrystalPalace.permitted(id, PERMS)
    if not ok then
        S.refused = S.refused + 1
        if S.state == "down" then
            -- r37.5: down in its pit and not staff: they cannot take it up -- walked out to the deck instead
            S.leftPit = S.leftPit + 1
            log("studio: %s (%d) pressed the control post down in its pit: not staff (%s) -- walked out to the deck", nameOf(id),
                id, tostring(perm))
            walkOut(id, p, "out of its pit (not staff)", "staff only -- you are walked out of its pit to the deck.")
            return
        end
        log("studio: %s (%d) pressed the control post: refused (%s)", nameOf(id), id, tostring(perm))
        notify(id, "warning", "The Sky Studio: staff only.", 5000)
        return
    end
    S.inside = S.inside + 1
    local went, why = M.inside(id, "the control post inside (" .. tostring(perm) .. ")")
    if not went then
        log("studio: %s (%d) pressed the control post: not now (%s)", nameOf(id), id, tostring(why))
        notify(id, "info", "The Sky Studio: " .. tostring(why) .. ".", 5000)
    else
        notify(id, "success", S.state == "lowering" and "The Sky Studio is going down -- with you in it." or
            "The Sky Studio is rising.", 4000)
    end
end)

RegisterCommand(CMD, function(src, args)
    src = tonumber(src) or 0
    local a = args and args[1] or "state"
    if a ~= "state" and src > 0 then
        local yes, perm = CrystalPalace.permitted(src, PERMS)
        if not yes then
            log("studio: /%s %s by %s (%d): refused (%s)", CMD, a, nameOf(src), src, tostring(perm))
            notify(src, "error", "The Sky Studio: staff only.", 5000)
            return
        end
    end
    if a == "up" or a == "down" or a == "toggle" then
        local ok, why = M.call(src > 0 and src or nil, a ~= "toggle" and a or nil, "/" .. CMD .. " " .. a)
        if not ok and src > 0 then notify(src, "info", "The Sky Studio: " .. tostring(why) .. ".", 5000) end
        if not ok then log("studio: /%s %s: not now (%s)", CMD, a, tostring(why)) end
        return
    end
    local line = ("studio %s: %s; %s%s; rides %d, calls %d (refused %d, from inside %d), walked off %d, out of its pit %d, states sent %d; "
        .. "sector %s %s"):format(
        VERSION, enabled and "on" or "off", S.state, S.dur > 0 and (" (%.1f of %.1f s)"):format((nowMs() - S.mono0) / 1000, S.dur / 1000) or "",
        S.rides, S.calls, S.refused, S.inside, S.walked, S.leftPit, S.sent, ST and ST.sector or "-", sectorWhere())
    log("%s", line)
    if src > 0 then notify(src, "info", line, 9000) end
end, false)

if enabled then
    if scfg.startUp then S.state = "up" end
    setSector()
    log("studio %s: the Sky Studio at %.1f %.1f (deck %.2f, %.1f x %.1f m, %.3f m down in its pit); %s; up %.1f s, down "
        .. "%.1f s; the call point at %s (E within %.1f m; staff: %s); the control post inside at %s (down with whoever is "
        .. "in it, the pit's floor %.2f); its sector %s follows it (its music, guard, DJ's panel and screens down in its pit "
        .. "too); %d chairs, a glass door, its glass and furniture solid (each game tries it); /%s [up | down | state]",
        VERSION, ST.x, ST.y, ST.deck, ST.w, ST.d, ST.drop, S.state, RISE_MS / 1000, LOWER_MS / 1000, fmt(ST.pillar), CALL_R,
        table.concat(PERMS, ", "), BTN and fmt(BTN) or "-", PIT or 0, ST.sector or "STU",
        type(ST.chairs) == "table" and #ST.chairs or 0, CMD)
    AddEventHandler("onResourceStart", function(name)
        if name == GetCurrentResourceName() then send(-1, "the resource started") end
    end)
else
    log("studio %s: off (%s)", VERSION, scfg.enabled == false and "config.studio.enabled = false" or "no rising studio in this build's layout")
end
