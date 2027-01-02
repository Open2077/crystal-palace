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
-- r41 (the owner: "vanta os isnt working on the security monitors"): E at a console also started the CCTV view of the
-- wall behind the desk, which took the camera (client/cctv.lua stands back at a console now). Here: a console that
-- already stands is left alone on the second ask at start; every checkMs (60 s) the consoles are counted and a missing
-- one is put back; who is at them is logged when it changes.
-- r45 ("security monitor vanta//os still not working"): its screen was a page drawn onto a television's panel, and
-- Open77 can only do that on game 2.50: on 2.51 the panel stayed black. Now each desk's three monitors are part of the
-- world, always lit (generator/models/m_vanta.py), the console is placed as a `desk`, and E opens the desktop over the
-- whole screen -- on every game version.
local cfg = CrystalPalace.config
local vcfg = cfg.vantaos or {}
local log, notify = CrystalPalace.log, CrystalPalace.notify
local L = CrystalPalace.layout or {}
local VERSION = "0.45.0"
local RES = vcfg.resource or "open77_vantaos"
local STATIONS = (type(L.vantaos) == "table" and L.vantaos.stations) or {}
local enabled = vcfg.enabled ~= false and #STATIONS > 0
local RETRY_MS = math.max(2000, math.floor(tonumber(vcfg.retryMs) or 15000))
local CHECK_MS = math.max(10000, math.floor(tonumber(vcfg.checkMs) or 60000))   -- r41: the consoles are looked after
local placed, tries, lastWhy = {}, 0, nil
local kept, replaced, lastSeen = 0, 0, nil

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

-- which of the layout's consoles stand right now, by open77_vantaos's own list: { id = entry } or nil (no answer)
local function standing()
    local list = call("list")
    if type(list) ~= "table" then return nil end
    local have = {}
    for _, e in ipairs(list) do
        if type(e) == "table" and e.id ~= nil then have[tostring(e.id)] = e end
    end
    local out = {}
    for _, s in ipairs(STATIONS) do
        local e = have[s.id]
        local p = e and type(e.position) == "table" and e.position or nil
        if p and math.abs((p.x or 0) - s.x) < 0.05 and math.abs((p.y or 0) - s.y) < 0.05 and math.abs((p.z or 0) - s.z) < 0.05
            and math.abs((((tonumber(e.yaw) or 0) - s.yaw + 180) % 360) - 180) < 0.5 and e.desk == true then
            out[s.id] = e
        end
    end
    return out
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
    -- r41: a console that already stands where the layout says is left alone (the palace and open77_vantaos both
    -- starting asked twice, and the second ask took the first's consoles down and put new ones up under whoever was
    -- already at one); open77_vantaos's `list` export says which stand (an older one without it: every console asked)
    local have = standing()
    local n, same = 0, 0
    for _, s in ipairs(STATIONS) do
        local h = have and have[s.id]
        if h and why ~= "/cp_vantaos place" then
            placed[s.id] = true
            n, same = n + 1, same + 1
        else
            local id, err = call("place", { id = s.id, position = { x = s.x, y = s.y, z = s.z }, yaw = s.yaw, bucket = cfg.bucket, desk = true })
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
    end
    kept = kept + same
    log("vantaos: %d of %d consoles placed (%s)%s", n, #STATIONS, tostring(why),
        same > 0 and ("; " .. same .. " already stood there and were left as they are") or "")
    return n
end
CrystalPalace.vantaosPlace = placeAll

--- r45: do consoles stand here? (server/monitor.lua: their desks show the staff's list on the console, not over the screen)
function CrystalPalace.vantaosRunning()
    if not enabled or not next(placed) then return false end
    local st = state()
    return st == "running" or st == "started"
end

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
    local line = ("vantaos %s: %s; %s %s; %d of %d consoles placed%s; %s; put back %d time(s); at a console E is the console's "
        .. "(the CCTV's prompt stands 2.7 m back from it)"):format(VERSION, enabled and "on" or "off", RES, state(), n,
        #STATIONS, lastWhy and (" (last: " .. lastWhy .. ")") or "", lastSeen or "not looked at yet", replaced)
    log("%s", line)
    if src and src > 0 then notify(src, "info", line, 8000) end
end, true)

-- r41: every CHECK_MS the consoles are counted (open77_vantaos's list): one that is gone (the resource restarted without
-- telling, /vos_remove, a prop that failed) is put back; who uses them is logged when it changes.
local function look()
    if not enabled then return end
    local st = state()
    if st == "running" or st == "started" then
        local have = standing()
        if have then
            local n, ops, viewers = 0, 0, 0
            for _, s in ipairs(STATIONS) do
                local e = have[s.id]
                if e then
                    n = n + 1
                    if (tonumber(e.operator) or 0) ~= 0 then ops = ops + 1 end
                    viewers = viewers + (tonumber(e.viewers) or 0)
                end
            end
            local line = ("%d of %d standing, %d in use, %d player(s) near enough to see a screen"):format(n, #STATIONS, ops, viewers)
            if line ~= lastSeen then
                lastSeen = line
                log("vantaos: consoles: %s", line)
            end
            if n < #STATIONS then
                replaced = replaced + (#STATIONS - n)
                log("vantaos: %d console(s) gone -- putting them back", #STATIONS - n)
                tries = 0
                placeAll("a console was gone")
            end
        end
    end
    SetTimeout(CHECK_MS, look)
end
CrystalPalace.vantaosLook = look

if enabled then
    log("vantaos %s: %d consoles from the layout (%s); %s is %s", VERSION, #STATIONS,
        (function() local t = {} for _, s in ipairs(STATIONS) do t[#t + 1] = s.id end return table.concat(t, ", ") end)(), RES, state())
    SetTimeout(3000, function() placeAll("crystal_palace started") end)
    SetTimeout(CHECK_MS, look)
else
    log("vantaos %s: off (%s)", VERSION, vcfg.enabled == false and "config.vantaos.enabled = false" or "no consoles in this layout")
end
