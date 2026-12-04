-- Crystal Palace (server): r37.3 -- VANTA//OS on the operators' desks and the maintenance security desk.
--
-- The owner (2026-12-02): "add vanta os to the monitor screens on the desk and also in security desk
-- https://github.com/Open2077/open77_vantaos". The monitoring office's four operator desks and the maintenance level's
-- security desk each get a VANTA//OS console (the open77_vantaos resource: a shared cyberpunk desktop on a console's
-- screen -- one operator at a time, E to use it, the others watch). Their monitors went (generator/build373.py); the
-- layout's vantaos.stations say where each console stands (the floor under its middle, facing the desk's chair), and
-- this script places them through open77_vantaos's `place` export, in the palace's routing bucket, every time either
-- resource starts. open77_vantaos (which needs open77_worldui) must be started: until it is, this tries again every
-- retryMs (8 times) and says so. Its screen draws on a game whose world screens run (2.5); its console's body shows on
-- every game. Logged: every console placed or refused; /cp_vantaos [place] (operators).
local cfg = CrystalPalace.config
local vcfg = cfg.vantaos or {}
local log, notify = CrystalPalace.log, CrystalPalace.notify
local L = CrystalPalace.layout or {}
local VERSION = "0.35.0"
local RES = vcfg.resource or "open77_vantaos"
local STATIONS = (type(L.vantaos) == "table" and L.vantaos.stations) or {}
local enabled = vcfg.enabled ~= false and #STATIONS > 0
local RETRY_MS = math.max(2000, math.floor(tonumber(vcfg.retryMs) or 15000))
local placed, tries, lastWhy = {}, 0, nil

local function state()
    if type(GetResourceState) ~= "function" then return "unknown" end
    local ok, st = pcall(GetResourceState, RES)
    return ok and tostring(st) or "unknown"
end

local function call(name, ...)
    local args = table.pack(...)
    local ok, a, b = pcall(function()
        if type(Open77) == "table" and type(Open77.exports) == "table" and type(Open77.exports.callSync) == "function" then
            return Open77.exports.callSync(RES, name, table.unpack(args, 1, args.n))
        end
        local e = exports[RES]
        return e[name](e, table.unpack(args, 1, args.n))
    end)
    if not ok then return nil, "call failed: " .. tostring(a) end
    return a, b
end

local function placeAll(why)
    if not enabled then return 0 end
    local st = state()
    if st ~= "running" and st ~= "started" and st ~= "unknown" then    -- r39: Open77 says "running" (FiveM "started")
        tries = tries + 1
        lastWhy = RES .. " is " .. st
        log("vantaos: %s (%s): the %d consoles wait%s", lastWhy, tostring(why), #STATIONS,
            tries < 8 and (" -- trying again in " .. math.floor(RETRY_MS / 1000) .. " s") or " -- given up: ensure " .. RES .. " (and open77_worldui), then /cp_vantaos place")
        if tries < 8 then SetTimeout(RETRY_MS, function() placeAll("retry " .. tries) end) end
        return 0
    end
    local n = 0
    for _, s in ipairs(STATIONS) do
        local id, err = call("place", { id = s.id, position = { x = s.x, y = s.y, z = s.z }, yaw = s.yaw, bucket = cfg.bucket })
        if id then
            placed[s.id] = true
            n = n + 1
            log("vantaos: console %s placed at %.2f %.2f %.2f, yaw %.0f (%s)", s.id, s.x, s.y, s.z, s.yaw, tostring(s.where))
        else
            placed[s.id] = nil
            lastWhy = tostring(err)
            log("vantaos: console %s REFUSED by %s: %s", s.id, RES, tostring(err))
        end
    end
    log("vantaos: %d of %d consoles placed (%s)", n, #STATIONS, tostring(why))
    return n
end
CrystalPalace.vantaosPlace = placeAll

AddEventHandler("onResourceStart", function(name)
    if name == RES then
        tries = 0
        SetTimeout(1000, function() placeAll(RES .. " started") end)
    end
end)

RegisterCommand("cp_vantaos", function(src, args)
    if args and args[1] == "place" then tries = 0 placeAll("/cp_vantaos place") end
    local n = 0
    for _ in pairs(placed) do n = n + 1 end
    local line = ("vantaos %s: %s; %s %s; %d of %d consoles placed%s"):format(VERSION, enabled and "on" or "off", RES, state(), n,
        #STATIONS, lastWhy and (" (last: " .. lastWhy .. ")") or "")
    log("%s", line)
    if src and src > 0 then notify(src, "info", line, 8000) end
end, true)

if enabled then
    log("vantaos %s: %d consoles from the layout (%s); %s is %s", VERSION, #STATIONS,
        (function() local t = {} for _, s in ipairs(STATIONS) do t[#t + 1] = s.id end return table.concat(t, ", ") end)(), RES, state())
    SetTimeout(3000, function() placeAll("crystal_palace started") end)
else
    log("vantaos %s: off (%s)", VERSION, vcfg.enabled == false and "config.vantaos.enabled = false" or "no consoles in this layout")
end
