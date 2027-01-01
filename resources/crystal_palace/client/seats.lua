-- Crystal Palace (client): r37.3 -- the palace's benches and the Food Hall's stools (server/seats.lua sits the player).
--
-- Near a bench or a venue's stool (the layout's benches: two places each; food.stools) a card shows on the nearest
-- place within reach ("Sit  -  E"); E asks the server to sit the player down on the nearest free place. Seated, E stands
-- them up again. Where another of the palace's cards is nearer (a Food Hall venue's order point, client/food.lua), that
-- one shows and takes E instead (CrystalPalace.promptWins). Logged as "[crystal_palace] seats: ..." in the game's
-- Open77 log: the start line, every ask and its answer, the prompt's place; /cp_seats_client prints the state.
-- r37.6 (0.36.0): the Sky Studio's six club chairs too, where the studio stands now (client/studio.lua's
-- CrystalPalace.studioChairs: up, or down in its pit; none while it rides).
-- r44: every sofa and armchair of the palace too, and each place at its seat's front edge (as server/seats.lua has them).
local VERSION = "0.44.0"
local SCAN_MS = 300
local REACH = 1.7
local L = CrystalPalace and CrystalPalace.layout or {}
local AN = type(Open77) == "table" and Open77.anchors or nil
local S = { seated = false, label = nil, prompt = nil, promptKey = nil, asks = 0, lastAsk = -10000, places = 0 }
CrystalPalace.seatsClient = S

local function log(fmt, ...)
    local ok, line = pcall(string.format, fmt, ...)
    print("[crystal_palace] seats: " .. (ok and line or tostring(fmt)))
end
local function nowMs() return math.floor(tonumber(GetGameTimer()) or 0) end

local failNote = {}
local function failed(what, reason)
    local t = nowMs()
    if failNote[what] == nil or t - failNote[what] >= 60000 then
        failNote[what] = t
        log("%s failed: %s", what, tostring(reason))
    end
end

--- r37.3: the palace's cards near each other (a venue's order point and its stools): each script claims with its
--- distance every scan; the nearest claim of the last 1.5 s wins the card and E.
function CrystalPalace.promptWins(name, d)
    local C = CrystalPalace.promptClaims or {}
    CrystalPalace.promptClaims = C
    local t = nowMs()
    if not d then C[name] = nil return false end
    C[name] = { d = d, t = t }
    for k, c in pairs(C) do
        if k ~= name and t - c.t < 1500 and c.d < d then return false end
    end
    return true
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

-- ------------------------------------------------------------------ the places (as the server makes them)
local PLACES, GRID = {}, {}
do
    local function add(p)
        PLACES[#PLACES + 1] = p
        local k = math.floor(p.x / 4) .. ":" .. math.floor(p.y / 4)
        GRID[k] = GRID[k] or {}
        table.insert(GRID[k], p)
    end
    local B = type(L.benches) == "table" and L.benches or nil
    for bi, b in ipairs(B and B.list or {}) do
        local a = math.rad(tonumber(b[4]) or 0)
        local c, s = math.cos(a), math.sin(a)
        local depth = tonumber(B.depth) or 0.297
        for si, off in ipairs(B.seats or { -0.5, 0.5 }) do
            add({ key = ("bench:%d:%d"):format(bi, si), kind = "bench", x = b[1] + off * c - depth * s,
                  y = b[2] + off * s + depth * c, z = b[3], label = "Sit", sub = "Bench" })
        end
    end
    local F = type(L.food) == "table" and L.food or nil
    local names = {}
    for _, v in ipairs(F and F.venues or {}) do names[v.id] = v.name end
    for si, st in ipairs(F and F.stools or {}) do
        local sa = math.rad(tonumber(st[4]) or 0)
        add({ key = ("stool:%d"):format(si), kind = "stool", x = st[1] - math.sin(sa) * 0.174, y = st[2] + math.cos(sa) * 0.174, z = st[3], label = "Sit",
              sub = names[st[5]] or "Food Hall" })
    end
    -- r37.6: the Sky Studio's chairs (their place across is fixed; their height is the studio's now)
    local STU = type(L.studio) == "table" and L.studio or nil
    if STU and type(STU.chairs) == "table" then
        local a0 = math.rad(tonumber(STU.yaw) or 0)
        local c0, s0 = math.cos(a0), math.sin(a0)
        for i, ch in ipairs(STU.chairs) do
            local a = math.rad(((tonumber(STU.yaw) or 0) + ch[3]) % 360.0)
            local x, y = STU.x + c0 * ch[1] - s0 * ch[2], STU.y + s0 * ch[1] + c0 * ch[2]
            add({ key = ("studio:%d"):format(i), kind = "chair", x = x - math.sin(a) * 0.317, y = y + math.cos(a) * 0.317,
                  z = STU.floor, label = "Sit", sub = "The Sky Studio", studio = i })
        end
    end
    -- r44: the sofas and armchairs
    local SO = type(L.sofas) == "table" and L.sofas or nil
    for i, v in ipairs(SO and SO.list or {}) do
        local k = SO.kinds[v[5]]
        if k then
            local a = math.rad(v[4])
            local co, si = math.cos(a), math.sin(a)
            for j, q in ipairs(k.at) do
                add({ key = ("sofa:%d:%d"):format(i, j), kind = "sofa", x = v[1] + q[1] * co - q[2] * si, y = v[2] + q[1] * si + q[2] * co,
                      z = v[3], label = "Sit", sub = k.name == "an armchair" and "Armchair" or "Sofa" })
            end
        end
    end
    S.places = #PLACES
end
--- r37.6: a place's height now (a studio chair's: where the studio stands; nil while it rides)
local function placeZ(q)
    if not q.studio then return q.z end
    local f = CrystalPalace.studioChairs
    local list = type(f) == "function" and f() or nil
    local c = list and list[q.studio]
    if not c then return q.z end
    if c.moving then return nil end
    return c.z
end

local function nearest(p)
    local best, bd = nil, nil
    local gx, gy = math.floor(p.x / 4), math.floor(p.y / 4)
    for dx = -1, 1 do
        for dy = -1, 1 do
            for _, q in ipairs(GRID[(gx + dx) .. ":" .. (gy + dy)] or {}) do
                local qz = placeZ(q)
                if qz and math.abs((p.z or qz) - qz) <= 1.6 then
                    local d = math.sqrt((q.x - p.x) ^ 2 + (q.y - p.y) ^ 2)
                    if d <= REACH and (not bd or d < bd) then
                        best, bd = q, d
                        q.zNow = qz
                    end
                end
            end
        end
    end
    return best, bd
end
S.nearest = nearest

local function setPrompt(place)
    if not AN or type(AN.create) ~= "function" then return end
    if not place then
        if S.prompt then
            if type(AN.remove) == "function" then pcall(AN.remove, S.prompt) else pcall(AN.update, S.prompt, { visible = false }) end
            S.prompt, S.promptKey = nil, nil
        end
        return
    end
    local at = ("%.1f"):format(place.zNow or place.z)              -- r37.6: a studio chair's card where it stands now
    if S.promptKey == place.key and S.promptAt == at then return end
    if S.prompt then setPrompt(nil) end
    local ok, h, why = pcall(AN.create, { render = "card", position = { x = place.x, y = place.y, z = (place.zNow or place.z) + 1.15 },
        maxDistance = REACH + 3.0, tag = "palace-seat", presentation = { label = place.label, sublabel = place.sub, key = "E",
        color = "#EAF6FF", accent = "#5FD3FF", background = "#08121CF0" } })
    if ok and h then
        S.prompt, S.promptKey, S.promptAt = h, place.key, at
    else
        failed("the prompt", ok and why or h)
    end
end

local function onKey()
    if S.places == 0 then return end
    local now = nowMs()
    if now - S.lastAsk < 700 then return end
    if S.seated then
        S.lastAsk = now
        S.asks = S.asks + 1
        log("E: stand up (%s)", tostring(S.label))
        TriggerServerEvent("crystal_palace:seats:sit", { stand = true })
        return
    end
    if not S.promptKey then return end
    local p = here()
    S.lastAsk = now
    S.asks = S.asks + 1
    log("E: sit down at %s (the card on %s)", p and ("%.1f %.1f %.1f"):format(p.x, p.y, p.z) or "?", tostring(S.promptKey))
    TriggerServerEvent("crystal_palace:seats:sit", { key = S.promptKey })
end
S.onKey = onKey

RegisterNetEvent("crystal_palace:seats:state", function(msg)
    if type(msg) ~= "table" then return end
    S.seated = msg.seated == true
    S.label = msg.label
    if S.seated then setPrompt(nil) end
    log("%s%s", S.seated and ("seated on " .. tostring(msg.label)) or "stood up", msg.why and (" (" .. tostring(msg.why) .. ")") or "")
end)

local keyState = "no RegisterKeyMapping in this game"
if type(RegisterKeyMapping) == "function" then
    local ok, res, why = pcall(RegisterKeyMapping, "cp_sit", "Sofas, benches and stools: sit down / stand up", "E", onKey)
    keyState = (ok and res ~= false) and "E" or ("refused: " .. tostring(ok and why or res))
elseif type(RegisterCommand) == "function" then
    RegisterCommand("cp_sit", function() onKey() end, false)
    keyState = "/cp_sit (no key mapping)"
end

if type(RegisterCommand) == "function" then
    RegisterCommand("cp_seats_client", function()
        log("%s: %d places; seated %s (%s); card at %s; %d asks; key %s", VERSION, S.places, tostring(S.seated),
            tostring(S.label or "-"), tostring(S.promptKey or "-"), S.asks, keyState)
    end, false)
end

CreateThread(function()
    if S.places == 0 then
        log("%s: no seats in this layout: off", VERSION)
        return
    end
    log("%s: %d places (sofas, armchairs, benches, the Food Hall's stools, the Sky Studio's chairs where it stands); the nearest "
        .. "within %.1f m gets a card, E sits down / stands up (key %s)", VERSION, S.places, REACH, keyState)
    while true do
        Wait(SCAN_MS)
        local p = not S.seated and here() or nil
        local place, d = nil, nil
        if p then place, d = nearest(p) end
        if place and CrystalPalace.promptWins("seats", d) then
            setPrompt(place)
        else
            if not place then CrystalPalace.promptWins("seats", nil) end
            if S.prompt then setPrompt(nil) end
        end
    end
end)
