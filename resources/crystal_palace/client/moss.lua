-- Crystal Palace (client): sphagnum moss in the Sky Port (r43).
--
-- The owner (2026-12-30): "also add some spahgum moss to the skyport in crystal palace for both singleplayer and multi". Beds of
-- moss with their kerb along the foot of the Sky Port's windows, in every bay between two columns that has the room
-- (shared/moss.lua: 14 beds, 237 pieces of the game's own moss, ferns and wall). They are this game's own props, drawn near the
-- player only: a bed's pieces are made within NEAR_M of it, PER_STEP every STEP_MS (never a hitch), and taken away beyond FAR_M.
-- They stand still once made: nothing is moved, nothing is sent.
--
-- Logged as "[crystal_palace] moss: ..." in the game's Open77 log: the start line, the beds out and away, a piece the game would not
-- make (once a minute), a summary every ten minutes near them. /cp_moss prints the state; /cp_moss off and on.
local VERSION = "0.43.0"
local NEAR_M, FAR_M = 42.0, 54.0
local LOOK_MS, STEP_MS, PER_STEP = 700, 50, 4
local RETRY_MS, SUMMARY_MS = 5000, 600000

local G = CrystalPalace and CrystalPalace.moss
local PR = type(Open77) == "table" and Open77.props or nil
local MO = { beds = {}, made = 0, refused = 0, out = 0, away = 0 }
CrystalPalace = CrystalPalace or {}
CrystalPalace.mossState = MO

local function log(fmt, ...)
    local ok, line = pcall(string.format, fmt, ...)
    print("[crystal_palace] moss: " .. (ok and line or tostring(fmt)))
end
local function nowMs() return math.floor(tonumber(GetGameTimer()) or 0) end
local note = {}
local function once(key, fmt, ...)
    local t = nowMs()
    if note[key] == nil or t - note[key] >= 60000 then note[key] = t log(fmt, ...) end
end

local function me()
    if type(Open77) ~= "table" or type(Open77.character) ~= "table" or type(Open77.character.position) ~= "function" then return nil end
    local ok, x, y, z = pcall(Open77.character.position)
    if not ok then return nil end
    if type(x) == "table" then x, y, z = x.x or x[1], x.y or x[2], x.z or x[3] end
    return tonumber(x), tonumber(y), tonumber(z)
end

--- the beds, each with its pieces and its middle
local function beds()
    for i = 1, G.beds do MO.beds[i] = { pieces = {}, ids = {}, n = 0, x = 0.0, y = 0.0, z = 0.0 } end
    for _, p in ipairs(G.pieces) do
        local b = MO.beds[p[1]]
        b.pieces[#b.pieces + 1] = p
        b.x, b.y, b.z = b.x + p[3], b.y + p[4], b.z + p[5]
    end
    for _, b in ipairs(MO.beds) do b.x, b.y, b.z = b.x / #b.pieces, b.y / #b.pieces, b.z / #b.pieces end
end

local function away(b, why)
    if b.n == 0 then b.on = false return end
    for k, id in pairs(b.ids) do pcall(PR.remove, id) b.ids[k] = nil end
    MO.out = MO.out - b.n
    b.n, b.on = 0, false
    MO.away = MO.away + 1
    MO.why = why
end

--- one piece more of a bed; false: the game would not (asked again after RETRY_MS)
local function piece(b)
    for k, p in ipairs(b.pieces) do
        if not b.ids[k] then
            local ok, id, why = pcall(PR.create, { model = G.models[p[2]], position = { x = p[3], y = p[4], z = p[5] }, yaw = p[6], pitch = p[7], roll = 0.0,
                scale = { x = p[8], y = p[9], z = p[10] }, collision = false })
            if not ok or not id then
                MO.refused = MO.refused + 1
                MO.waitUntil = nowMs() + RETRY_MS
                once("refused", "a piece (%s) was refused: %s; asked again in %d s", G.models[p[2]]:match("[^\\]+$"), tostring(ok and why or id), RETRY_MS // 1000)
                return false
            end
            b.ids[k], b.n = id, b.n + 1
            MO.made, MO.out = MO.made + 1, MO.out + 1
            return true
        end
    end
    return false
end

function MO.describe()
    local on = 0
    for _, b in ipairs(MO.beds) do if b.n > 0 then on = on + 1 end end
    return ("v%s: %d of %d beds out, %d pieces; %d made so far, %d refused, %d times a bed taken away%s"):format(VERSION, on, #MO.beds, MO.out, MO.made,
        MO.refused, MO.away, MO.off and " (off)" or "")
end

function MO.look(px, py, pz)
    local want = false
    for _, b in ipairs(MO.beds) do
        local d = math.sqrt((px - b.x) ^ 2 + (py - b.y) ^ 2 + (2.0 * (pz - b.z)) ^ 2)
        if MO.off or d > FAR_M then
            if b.on then away(b, MO.off and "/cp_moss off" or "the player went away") end
        elseif d <= NEAR_M then
            b.on = true
        end
        if b.on and b.n < #b.pieces then want = true end
    end
    return want
end

if not G or not G.pieces or #G.pieces == 0 then
    log("no moss in this build")
elseif not PR or type(PR.create) ~= "function" or type(PR.remove) ~= "function" then
    log("no Open77.props in this game: the Sky Port stays without its moss")
else
    beds()
    log("v%s: %d beds, %d pieces along the Sky Port's windows; made within %.0f m, %d every %d ms", VERSION, #MO.beds, #G.pieces, NEAR_M, PER_STEP, STEP_MS)
    CreateThread(function()
        local told, summary = 0, nowMs()
        while not MO.stopped do
            local px, py, pz = me()
            local want = false
            if px and py and pz then want = MO.look(px, py, pz) end
            if want and nowMs() >= (MO.waitUntil or 0) then
                local t0 = nowMs()
                while want and not MO.stopped and nowMs() - t0 < LOOK_MS do
                    want = false
                    local left = PER_STEP
                    for _, b in ipairs(MO.beds) do
                        while b.on and b.n < #b.pieces and left > 0 do
                            if not piece(b) then left = 0 break end
                            left, want = left - 1, true
                        end
                    end
                    if left == PER_STEP then break end
                    Wait(STEP_MS)
                end
            else
                Wait(LOOK_MS)
            end
            if MO.out ~= told and not want then told = MO.out log("%s", MO.describe()) end
            if MO.out > 0 and nowMs() - summary >= SUMMARY_MS then summary = nowMs() log("summary: %s", MO.describe()) end
        end
    end)
end

AddEventHandler("onResourceStop", function(name)
    if name ~= GetCurrentResourceName() then return end
    MO.stopped = true
    for _, b in ipairs(MO.beds) do away(b, "the resource stopped") end
end)

RegisterCommand("cp_moss", function(_, args)
    local a = type(args) == "table" and tostring(args[1] or ""):lower() or ""
    if a == "off" then MO.off = true elseif a == "on" then MO.off = false end
    log("%s", MO.describe())
end, false)
