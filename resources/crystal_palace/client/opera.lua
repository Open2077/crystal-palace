-- Crystal Palace (client): r36 -- the Holo Opera House's seats (server/opera.lua seats the player).
--
-- In the opera's hall a card shows on the nearest seat within reach ("Take a seat  -  E"); E asks the server to sit the
-- player down in the nearest free seat (the rows are solid: the server sits them down and their own body waits out of
-- the seats' way). Seated, E stands them up again (back in the aisle they came from). Logged as "[crystal_palace]
-- opera: ..." in the game's Open77 log: the start line, the prompt, every ask and its answer; /cp_opera_client prints the
-- state.
local VERSION = "0.31.0"
local SCAN_MS = 400
local REACH = 4.0
local SEATS = CrystalPalace and CrystalPalace.operaSeats
local AN = type(Open77) == "table" and Open77.anchors or nil
local S = { seated = false, label = nil, prompt = nil, promptKey = nil, asks = 0, lastAsk = -10000 }
CrystalPalace.operaClient = S

local function log(fmt, ...)
    local ok, line = pcall(string.format, fmt, ...)
    print("[crystal_palace] opera: " .. (ok and line or tostring(fmt)))
end

local failNote = {}
local function failed(what, reason)
    local t = math.floor(tonumber(GetGameTimer()) or 0)
    if failNote[what] == nil or t - failNote[what] >= 60000 then
        failNote[what] = t
        log("%s failed: %s", what, tostring(reason))
    end
end

local function here()
    if type(Open77) ~= "table" or type(Open77.character) ~= "table" or type(Open77.character.position) ~= "function" then
        return nil
    end
    local ok, x, y, z = pcall(Open77.character.position)
    if ok and type(x) == "table" then return { x = x.x, y = x.y, z = x.z } end
    if ok and type(x) == "number" then return { x = x, y = y, z = z } end
    return nil
end

local function setPrompt(seat)
    if not AN or type(AN.create) ~= "function" then return end
    if not seat then
        if S.prompt then
            if type(AN.remove) == "function" then pcall(AN.remove, S.prompt) else pcall(AN.update, S.prompt, { visible = false }) end
            S.prompt, S.promptKey = nil, nil
        end
        return
    end
    if S.promptKey == seat.key then return end
    if S.prompt then setPrompt(nil) end
    local ok, h, why = pcall(AN.create, { render = "card", position = { x = seat.cx, y = seat.cy, z = seat.z + 1.4 },
        maxDistance = REACH + 3.0, tag = "opera-seat", presentation = { label = "Take a seat", sublabel = "The Holo Opera House",
        key = "E", color = "#F8F1E4", accent = "#D4AF37", background = "#1A0A0CF0" } })
    if ok and h then
        S.prompt, S.promptKey = h, seat.key
    else
        failed("the prompt", ok and why or h)
    end
end

local function onKey()
    if not SEATS or not SEATS.available then return end
    local now = math.floor(tonumber(GetGameTimer()) or 0)
    if now - S.lastAsk < 800 then return end            -- one ask at a time
    if S.seated then
        S.lastAsk = now
        S.asks = S.asks + 1
        log("E: stand up (%s)", tostring(S.label))
        TriggerServerEvent("crystal_palace:opera:sit", { stand = true })
        return
    end
    if not S.promptKey then return end
    local p = here()
    S.lastAsk = now
    S.asks = S.asks + 1
    log("E: take a seat near %s", p and ("%.1f %.1f %.1f"):format(p.x, p.y, p.z) or "?")
    TriggerServerEvent("crystal_palace:opera:sit", { x = p and p.x, y = p and p.y, z = p and p.z })
end

RegisterNetEvent("crystal_palace:opera:seated", function(msg)
    if type(msg) ~= "table" then return end
    S.seated = msg.seated == true
    S.label = msg.label
    if S.seated then setPrompt(nil) end
    log("%s%s", S.seated and ("seated in " .. tostring(msg.label)) or "stood up",
        msg.why and (" (" .. tostring(msg.why) .. ")") or "")
end)

local keyState = "no RegisterKeyMapping in this game"
if type(RegisterKeyMapping) == "function" then
    local ok, res, why = pcall(RegisterKeyMapping, "cp_opera_sit", "Holo Opera House: take a seat / stand up", "E", onKey)
    keyState = (ok and res ~= false) and "E" or ("refused: " .. tostring(ok and why or res))
elseif type(RegisterCommand) == "function" then
    RegisterCommand("cp_opera_sit", function() onKey() end, false)
    keyState = "/cp_opera_sit (no key mapping)"
end

if type(RegisterCommand) == "function" then
    RegisterCommand("cp_opera_client", function()
        log("%s: %s; seated %s; prompt at seat %s; %d asks; key %s", VERSION,
            SEATS and SEATS.available and (SEATS.count() .. " seats") or "no seats in this layout",
            tostring(S.seated), tostring(S.promptKey or "-"), S.asks, keyState)
    end, false)
end

CreateThread(function()
    if not SEATS or not SEATS.available then
        log("%s: no opera seats in this layout: off", VERSION)
        return
    end
    log("%s: %d seats; in the hall the nearest within %.1f m gets a card, E sits down / stands up (key %s)", VERSION,
        SEATS.count(), REACH, keyState)
    while true do
        Wait(SCAN_MS)
        local p = not S.seated and here() or nil
        if p and SEATS.inHall(p) then
            setPrompt((SEATS.nearest(p, REACH)))
        elseif S.prompt then
            setPrompt(nil)
        end
    end
end)
