-- Crystal Palace (server): r41 -- the clothing stores and the palace's clothing spots.
--
-- The owner (2026-12-14): "also add proper clothing rooms and clothing stores in free space in palace".
--
-- Two clothing stores stand in the world (generator/build41_shops.py): Atelier Crystal in the Galleria and Maison
-- Orbitale in the Grand Hotel's lobby, each with three fitting rooms. The layout's clothing.spots (shared/station.lua)
-- are where a guest changes clothes: the two stores' fitting rooms, the Resort & Spa's changing room, the staff
-- lockers, and the master wardrobe of every penthouse and staff residence.
--
-- Who opens the wardrobe at a spot depends on what the server runs (config.clothing.provider, "auto" by default):
--   "opx"    opx_infinity runs: its clothing module opens its own fitting room, at ITS spots only (its config's SPOTS,
--            or captured in the game with /opx.clothing.add). The palace draws nothing; deploy/opx/clothing_spots.lua
--            (and /cp_clothing opx, in the server console) gives the palace's spots in that config's own form.
--   "open77" open77_wardrobe_ui runs: at a spot the player's game shows a card (client/clothing.lua) and E asks the
--            server, which checks the player stands there and opens Open77's wardrobe for them (its own event).
--   "none"   neither runs: the spots are listed, nothing opens (said once in the log).
-- The provider is looked at again when a resource starts or stops and every checkMs; a change is logged and told to
-- every game. Logged: the start line, the provider and every change of it, every wardrobe opened (who, where, how
-- far), every refusal and why. /cp_clothing [status | spots | opx] (operators).
local cfg = CrystalPalace.config
local ccfg = cfg.clothing or {}
local log, notify, fmtPos = CrystalPalace.log, CrystalPalace.notify, CrystalPalace.fmtPos
local L = CrystalPalace.layout or {}
local VERSION = "0.41.0"

local CL = type(L.clothing) == "table" and L.clothing or nil
local enabled = ccfg.enabled ~= false and CL ~= nil and type(CL.spots) == "table" and #CL.spots > 0
local REACH = tonumber(ccfg.reach) or 2.5
local REACH_DZ = tonumber(ccfg.reachDz) or 2.5
local CHECK_MS = math.max(5000, math.floor(tonumber(ccfg.checkMs) or 30000))
local OPX_RES = ccfg.opxResource or "opx_infinity"
local WARDROBE_RES = ccfg.wardrobeResource or "open77_wardrobe_ui"
local OPEN_EVENT = ccfg.openEvent or "open77:wardrobe_ui:open"
local KINDS = ccfg.kinds or { store = true, changing = true, staff = true, home = true }
local STAFF_PERMS = ccfg.staffPermissions or { "crystal_palace.staff", "crystal_palace.admin", "command.cp_go" }
local RUNNING = { running = true, started = true }

local SPOTS, BY_KEY = {}, {}
for _, s in ipairs(enabled and CL.spots or {}) do
    if type(s) == "table" and type(s.key) == "string" and type(s.x) == "number" and KINDS[s.kind] ~= false then
        SPOTS[#SPOTS + 1] = s
        BY_KEY[s.key] = s
    end
end

local S = { provider = nil, why = nil, opened = 0, refused = 0, lastAsk = {}, told = 0 }
CrystalPalace.clothingServer = S

local function resState(name)
    if type(GetResourceState) ~= "function" then return "unknown" end
    local ok, st = pcall(GetResourceState, name)
    return ok and tostring(st) or "unknown"
end

--- Which one opens the wardrobe here, and why: "opx", "open77" or "none".
local function decide()
    local want = tostring(ccfg.provider or "auto")
    local opx, wui = resState(OPX_RES), resState(WARDROBE_RES)
    if want == "opx" or want == "open77" or want == "none" then
        return want, ("config.clothing.provider = %q (%s %s, %s %s)"):format(want, OPX_RES, opx, WARDROBE_RES, wui)
    end
    if RUNNING[opx] then return "opx", ("%s %s"):format(OPX_RES, opx) end
    if RUNNING[wui] then return "open77", ("%s %s (no %s)"):format(WARDROBE_RES, wui, OPX_RES) end
    return "none", ("neither %s (%s) nor %s (%s) runs"):format(OPX_RES, opx, WARDROBE_RES, wui)
end

local function tell(target)
    TriggerClientEvent("crystal_palace:clothing:mode", target, { provider = S.provider, why = S.why, reach = REACH,
        kinds = KINDS })
end

local function count(kind)
    local n = 0
    for _, s in ipairs(SPOTS) do if s.kind == kind then n = n + 1 end end
    return n
end

local function refresh(reason)
    if not enabled then return end
    local p, why = decide()
    if p == S.provider and why == S.why then return end
    local was = S.provider
    S.provider, S.why = p, why
    if p == "opx" then
        log("clothing: %s -> opx (%s; %s): opx_infinity's clothing module opens its own fitting room at ITS spots -- the "
            .. "palace's %d spots are in deploy/opx/clothing_spots.lua (/cp_clothing opx prints them) for its "
            .. "config/clothing.lua SPOTS, or capture them in the game with /opx.clothing.add <key> <label>; the palace "
            .. "draws no card", tostring(was or "start"), why, reason, #SPOTS)
    elseif p == "open77" then
        log("clothing: %s -> open77 (%s; %s): E at a spot's card opens Open77's wardrobe (%s) for %d spots", tostring(was or "start"),
            why, reason, OPEN_EVENT, #SPOTS)
    else
        log("clothing: %s -> none (%s; %s): the spots are listed, no wardrobe opens", tostring(was or "start"), why, reason)
    end
    tell(-1)
end
S.refresh = refresh

local function posOf(pid)
    local ok, p = pcall(Open77.players.position, pid)
    if ok and type(p) == "table" and type(p.x) == "number" then return p end
    return nil
end

local function refuse(pid, spot, why, quiet)
    S.refused = S.refused + 1
    log("clothing: player %d at %s: refused -- %s", pid, spot and spot.key or "?", why)
    if not quiet then notify(pid, "warning", why, 5000) end
end

local function open(pid, msg)
    local spot = BY_KEY[tostring(msg.key or "")]
    if not spot then return refuse(pid, nil, "no such clothing spot: " .. tostring(msg.key), true) end
    if S.provider ~= "open77" then
        return refuse(pid, spot, S.provider == "opx" and "the wardrobe here is opx_infinity's (its own markers)" or
            "no wardrobe runs on this server")
    end
    local p = posOf(pid)
    if not p then return refuse(pid, spot, "the server cannot see where you are") end
    local d = math.sqrt((p.x - spot.x) ^ 2 + (p.y - spot.y) ^ 2)
    if d > REACH + 1.0 or math.abs((p.z or spot.z) - spot.z) > REACH_DZ then
        return refuse(pid, spot, ("too far from %s (%.1f m)"):format(spot.label, d))
    end
    if spot.kind == "staff" and not CrystalPalace.permitted(pid, STAFF_PERMS) then
        return refuse(pid, spot, "the staff lockers are for the palace's staff")
    end
    if RUNNING[resState(WARDROBE_RES)] ~= true then
        refresh("the wardrobe resource stopped")
        return refuse(pid, spot, "the wardrobe is not running right now")
    end
    S.opened = S.opened + 1
    TriggerClientEvent(OPEN_EVENT, pid)
    log("clothing: player %d opens the wardrobe at %s (%s, %s) %.1f m from it, at %s", pid, spot.key, spot.label,
        tostring(spot.kind), d, fmtPos(p))
end

RegisterNetEvent("crystal_palace:clothing:open", function(msg)
    local pid = tonumber(source)
    if not pid or not enabled then return end
    local now = GetGameTimer()
    if S.lastAsk[pid] and now - S.lastAsk[pid] < 600 then return end
    S.lastAsk[pid] = now
    open(pid, type(msg) == "table" and msg or {})
end)

RegisterNetEvent("crystal_palace:clothing:hello", function()
    local pid = tonumber(source)
    if not pid or not enabled then return end
    S.told = S.told + 1
    tell(pid)
end)

AddEventHandler("playerDropped", function()
    local pid = tonumber(source)
    if pid then S.lastAsk[pid] = nil end
end)

AddEventHandler("onResourceStart", function(name)
    if name == OPX_RES or name == WARDROBE_RES then SetTimeout(1500, function() refresh(name .. " started") end) end
end)
AddEventHandler("onResourceStop", function(name)
    if name == OPX_RES or name == WARDROBE_RES then SetTimeout(500, function() refresh(name .. " stopped") end) end
end)

--- The palace's spots in opx_infinity's config/clothing.lua SPOTS form (the palace's bucket).
local function opxLines()
    local out = {}
    local bucket = math.floor(tonumber(cfg.bucket) or 77)
    for _, s in ipairs(SPOTS) do
        out[#out + 1] = ("%s = { LABEL = %q, X = %.2f, Y = %.2f, Z = %.2f, BUCKET = %d },"):format(s.key, s.label, s.x, s.y, s.z,
            bucket)
    end
    return out
end
S.opxLines = opxLines

local function status()
    local stores = {}
    for _, st in ipairs(type(CL) == "table" and CL.stores or {}) do stores[#stores + 1] = st.name end
    return ("clothing %s: %s; provider %s (%s); stores %s; %d spots (%d store, %d changing, %d staff, %d home); %d opened, "
        .. "%d refused, %d games told"):format(VERSION, enabled and "on" or "off", tostring(S.provider), tostring(S.why),
        #stores > 0 and table.concat(stores, ", ") or "none", #SPOTS, count("store"), count("changing"), count("staff"),
        count("home"), S.opened, S.refused, S.told)
end
CrystalPalace.clothingStatus = status

RegisterCommand(ccfg.command or "cp_clothing", function(src, args)
    args = args or {}
    local sub = tostring(args[1] or "status")
    refresh("/cp_clothing")
    if sub == "spots" then
        for _, s in ipairs(SPOTS) do
            log("clothing: spot %s (%s, %s) at %.2f %.2f %.2f -- %s", s.key, s.label, s.kind, s.x, s.y, s.z, tostring(s.where))
        end
    elseif sub == "opx" then
        log("clothing: for opx_infinity's config/clothing.lua, inside OPX.Config.MODULES.clothing.SPOTS = { ... }:")
        for _, line in ipairs(opxLines()) do log("  %s", line) end
    end
    local line = status()
    log("%s", line)
    if src and src > 0 then
        notify(src, "info", line .. (sub == "opx" and " -- the OPX lines are in the server console" or ""), 10000)
    end
end, true)

if enabled then
    local stores = {}
    for _, st in ipairs(CL.stores or {}) do stores[#stores + 1] = ("%s (%s)"):format(st.name, st.where) end
    log("clothing %s: %d stores (%s); %d clothing spots (%d store, %d changing, %d staff, %d home); reach %.1f m",
        VERSION, #stores, table.concat(stores, ", "), #SPOTS, count("store"), count("changing"), count("staff"),
        count("home"), REACH)
    refresh("start")
    CreateThread(function()
        while true do
            Wait(CHECK_MS)
            refresh("the regular look")
        end
    end)
else
    log("clothing %s: off (%s)", VERSION, ccfg.enabled == false and "config.clothing.enabled = false" or
        "no clothing spots in this layout")
end
