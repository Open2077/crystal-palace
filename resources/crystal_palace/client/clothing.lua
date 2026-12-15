-- Crystal Palace (client): r41 -- the palace's clothing spots in the game (server/clothing.lua decides who opens them).
--
-- The server says which wardrobe this server has ("crystal_palace:clothing:mode"): with Open77's wardrobe ("open77") a
-- card shows at the nearest spot within reach ("<place>  -  Wardrobe  -  E") and E asks the server to open it there;
-- with opx_infinity ("opx") its own clothing module draws its markers and opens its fitting room, so this draws nothing;
-- with neither ("none") nothing shows. Where another of the palace's cards is nearer (a seat, a venue), that one wins.
-- Logged as "[crystal_palace] clothing: ..." in the game's Open77 log: the start line, the server's word, every E;
-- /cp_clothing_client prints the state.
local VERSION = "0.41.0"
local SCAN_MS = 300
local L = CrystalPalace and CrystalPalace.layout or {}
local AN = type(Open77) == "table" and Open77.anchors or nil
local CL = type(L.clothing) == "table" and L.clothing or {}
local SPOTS = type(CL.spots) == "table" and CL.spots or {}
local S = { provider = nil, why = nil, reach = 2.5, kinds = nil, prompt = nil, promptKey = nil, asks = 0, lastAsk = -10000,
            hello = 0, words = 0 }
CrystalPalace.clothingClient = S

local KIND_LABEL = { store = "Fitting room", changing = "Changing room", staff = "Staff locker", home = "Wardrobe" }

local function log(fmt, ...)
    local ok, line = pcall(string.format, fmt, ...)
    print("[crystal_palace] clothing: " .. (ok and line or tostring(fmt)))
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

local function here()
    if type(Open77) ~= "table" or type(Open77.character) ~= "table" or type(Open77.character.position) ~= "function" then
        return nil
    end
    local ok, x, y, z = pcall(Open77.character.position)
    if ok and type(x) == "table" then return { x = x.x, y = x.y, z = x.z } end
    if ok and type(x) == "number" then return { x = x, y = y, z = z } end
    return nil
end

local function spotByKey(key)
    for _, s in ipairs(SPOTS) do if s.key == key then return s end end
    return nil
end

local function nearest(p)
    local best, bd = nil, nil
    for _, s in ipairs(SPOTS) do
        if (not S.kinds or S.kinds[s.kind] ~= false) and math.abs((p.z or s.z) - s.z) <= 2.0 then
            local d = math.sqrt((s.x - p.x) ^ 2 + (s.y - p.y) ^ 2)
            if d <= S.reach and (not bd or d < bd) then best, bd = s, d end
        end
    end
    return best, bd
end
S.nearest = nearest

-- ------------------------------------------------------------------ the card and E
local function setPrompt(s)
    if not AN or type(AN.create) ~= "function" then return end
    if not s then
        if S.prompt then
            if type(AN.remove) == "function" then pcall(AN.remove, S.prompt) else pcall(AN.update, S.prompt, { visible = false }) end
            S.prompt, S.promptKey = nil, nil
        end
        return
    end
    if S.promptKey == s.key then return end
    if S.prompt then setPrompt(nil) end
    local ok, h, why = pcall(AN.create, { render = "card", position = { x = s.x, y = s.y, z = s.z + 1.45 },
        maxDistance = S.reach + 4.0, tag = "clothing-spot", presentation = { label = s.label,
        sublabel = KIND_LABEL[s.kind] or "Wardrobe", key = "E", color = "#FFF6E8", accent = "#E0B050",
        background = "#14100AF0" } })
    if ok and h then S.prompt, S.promptKey = h, s.key else failed("the card", ok and why or h) end
end

local function onKey()
    local now = nowMs()
    if now - S.lastAsk < 800 or not S.promptKey or S.provider ~= "open77" then return end
    S.lastAsk = now
    S.asks = S.asks + 1
    local s = spotByKey(S.promptKey)
    log("E: the wardrobe at %s (%s)", S.promptKey, s and s.label or "?")
    TriggerServerEvent("crystal_palace:clothing:open", { key = S.promptKey })
end
S.onKey = onKey

RegisterNetEvent("crystal_palace:clothing:mode", function(msg)
    if type(msg) ~= "table" then return end
    S.words = S.words + 1
    local was = S.provider
    S.provider, S.why = tostring(msg.provider or "none"), msg.why
    S.reach = tonumber(msg.reach) or S.reach
    if type(msg.kinds) == "table" then S.kinds = msg.kinds end
    if was ~= S.provider then
        log("the server: %s (%s)%s", S.provider, tostring(S.why), S.provider == "open77" and " -- a card at each spot, E opens Open77's wardrobe"
            or (S.provider == "opx" and " -- opx_infinity's own markers; no card here" or " -- nothing opens"))
    end
    if S.provider ~= "open77" then setPrompt(nil) end
end)

local keyState = "no RegisterKeyMapping in this game"
if type(RegisterKeyMapping) == "function" then
    local ok, res, why = pcall(RegisterKeyMapping, "cp_clothing", "Clothing: change clothes at a wardrobe", "E", onKey)
    keyState = (ok and res ~= false) and "E" or ("refused: " .. tostring(ok and why or res))
elseif type(RegisterCommand) == "function" then
    RegisterCommand("cp_clothing_open", function() onKey() end, false)
    keyState = "/cp_clothing_open (no key mapping)"
end

if type(RegisterCommand) == "function" then
    RegisterCommand("cp_clothing_client", function()
        local p = here()
        local s, d = nil, nil
        if p then s, d = nearest(p) end
        log("%s: %d spots; the server says %s (%s); card at %s; nearest %s%s; %d asks; key %s", VERSION, #SPOTS,
            tostring(S.provider or "nothing yet"), tostring(S.why), tostring(S.promptKey or "-"), s and s.key or "none within reach",
            d and (" (%.1f m)"):format(d) or "", S.asks, keyState)
    end, false)
end

CreateThread(function()
    if #SPOTS == 0 then
        log("%s: no clothing spots in this layout: off", VERSION)
        return
    end
    local stores = {}
    for _, st in ipairs(CL.stores or {}) do stores[#stores + 1] = st.name end
    log("%s: %d spots (%s); asking the server which wardrobe it has (key %s)", VERSION, #SPOTS, table.concat(stores, ", "), keyState)
    local nextHello = 0
    while true do
        Wait(SCAN_MS)
        local t = nowMs()
        if S.provider == nil and t >= nextHello and S.hello < 20 then
            S.hello = S.hello + 1
            nextHello = t + 5000
            TriggerServerEvent("crystal_palace:clothing:hello")
        end
        local seated = CrystalPalace.seatsClient and CrystalPalace.seatsClient.seated
        local p = (S.provider == "open77" and not seated) and here() or nil
        local s, d = nil, nil
        if p then s, d = nearest(p) end
        if s and (not CrystalPalace.promptWins or CrystalPalace.promptWins("clothing", d)) then
            setPrompt(s)
        else
            if not s and CrystalPalace.promptWins then CrystalPalace.promptWins("clothing", nil) end
            if S.prompt then setPrompt(nil) end
        end
    end
end)
