-- crystal_palace server: r37.3 -- VANTA//OS on the desks (server/vantaos.lua). Run by run_tests.py after harness.lua,
-- shared/station.lua and shared/config.lua, with server/main.lua and server/vantaos.lua. open77_vantaos is a stand-in: its
-- `place` export (through Open77.exports.callSync) records the consoles. VANTAOS_MODE "late": it starts 20 s after us.
local cfg = CrystalPalace.config
local L = CrystalPalace.layout
local placed = {}
local P = {}
local vosState = function() return (VANTAOS_MODE == "late" and H.now < 20000) and "stopped" or "running" end   -- r39: Open77 says "running"

Open77 = {
    ready = { isReady = function() return false end },
    players = { position = function() return nil end, positions = function() return {} end, get = function() return nil end,
                teleport = function() return nil, "no" end },
    routingBuckets = { getPlayer = function() return 0 end, setPlayer = function() return true end },
    notifications = { send = function() return 1 end },
    acl = { isAllowed = function() return false end },
    environment = { setTime = function() return nil, "environment_unavailable" end },
    exports = {
        callSync = function(res, name, def)
            if res ~= "open77_vantaos" or vosState() ~= "running" then error("resource open77_vantaos is not started") end
            if name == "list" then
                if NO_LIST then error("no export list") end
                local out = {}
                for id, d in pairs(placed) do out[#out + 1] = { id = id, position = d.position, yaw = d.yaw, desk = d.desk, operator = OPERATOR or 0, viewers = VIEWERS or 0 } end
                return out
            end
            if name ~= "place" then error("no export " .. tostring(name)) end
            PLACE_CALLS = (PLACE_CALLS or 0) + 1
            if def.id == "palace_monitoring_4" and REFUSE_ONE then return nil, "bad_position" end
            placed[def.id] = def
            return def.id
        end,
    },
}
function GetResourceState(name) if name == "open77_vantaos" then return vosState() end return "missing" end
function TriggerClientEvent() return true end

local T = {}
function T.run()
local results = {}
local function check(name, cond, detail) results[#results + 1] = { name = name, ok = cond and true or false, detail = detail } end
local ST = L.vantaos.stations
check("r37.3 vantaos: five consoles in the layout (the four operator desks, the security desk)", #ST == 5, #ST)
if VANTAOS_MODE == "late" then
    H.run(H.now + 4000)
    check("r37.3 vantaos: open77_vantaos not started yet: the consoles wait (logged), tried again", next(placed) == nil and
        H.find("vantaos: open77_vantaos is stopped %(crystal_palace started%): the 5 consoles wait %-%- trying again in 15 s") ~= nil)
    H.run(H.now + 30000)
    check("r37.3 vantaos: once it runs, every console placed on the next try", placed.palace_security_1 ~= nil and
        placed.palace_monitoring_5 ~= nil and H.find("vantaos: 5 of 5 consoles placed %(retry") ~= nil)
    check("r37.3 vantaos: no Lua errors", (H.errors or 0) == 0, H.errors)
    return results
end
H.run(H.now + 4000)
local s1 = placed.palace_security_1
check("r37.3 vantaos: every console placed through open77_vantaos's place export: its id, the floor under it, its yaw, the "
    .. "palace's bucket", s1 and s1.position.x == ST[1].x and s1.position.z == ST[1].z and s1.yaw == ST[1].yaw and s1.bucket == cfg.bucket
    and placed.palace_monitoring_2 and placed.palace_monitoring_5 and H.find("vantaos: 5 of 5 consoles placed %(crystal_palace started%)") ~= nil,
    s1)
do  -- r45: on the palace's own desks: no television of open77_vantaos's in front of their monitors
    local n = 0
    for _, d in pairs(placed) do if d.desk == true then n = n + 1 end end
    check("r45 vantaos: all five are placed as desks (their monitors are the world's)", n == 5, n)
    check("r45 vantaos: the palace knows that its consoles stand", CrystalPalace.vantaosRunning() == true)
    local old = placed.palace_monitoring_3
    placed.palace_monitoring_3 = { id = old.id, position = old.position, yaw = old.yaw }      -- put up by an older palace
    H.run(H.now + 61000)
    check("r45 vantaos: a console that stands as it used to (with a screen of its own) is put up anew as a desk", placed.palace_monitoring_3.desk == true)
end
-- open77_vantaos restarted: placed again
placed = {}
TriggerEvent("onResourceStart", "open77_vantaos")
H.run(H.now + 2000)
check("r37.3 vantaos: open77_vantaos restarted: the consoles placed again", placed.palace_monitoring_3 ~= nil and
    H.find("vantaos: 5 of 5 consoles placed %(open77_vantaos started%)") ~= nil)
REFUSE_ONE = true
H.command("cp_vantaos", 0, { "place" })
H.run(H.now + 100)
check("r37.3 vantaos: a console refused is logged with the reason; /cp_vantaos says how many stand",
    H.find("vantaos: console palace_monitoring_4 REFUSED by open77_vantaos: bad_position") ~= nil and
    H.find("vantaos 0%.45%.0: on; open77_vantaos running; 4 of 5 consoles placed %(last: bad_position%)") ~= nil)
-- r41: a console that stands is left alone; a missing one is put back by the look; /cp_vantaos says more
REFUSE_ONE = nil
placed.palace_monitoring_4 = nil                  -- the one refused does not stand
local calls0 = PLACE_CALLS or 0
TriggerEvent("onResourceStart", "open77_vantaos")
H.run(H.now + 1500)
check("r41 vantaos: asked again while four stand (open77_vantaos's list says so): only the missing one is placed, the rest left alone (logged)",
    (PLACE_CALLS or 0) == calls0 + 1 and H.find("vantaos: 5 of 5 consoles placed %(open77_vantaos started%); 4 already stood there and were left as they are") ~= nil,
    { PLACE_CALLS, calls0 })
placed.palace_monitoring_2 = nil
VIEWERS = 1
local calls1 = PLACE_CALLS or 0
H.run(H.now + 61000)
check("r41 vantaos: a console gone (taken down behind the palace's back) is put back within a minute, and the look logs who is at them",
    placed.palace_monitoring_2 ~= nil and (PLACE_CALLS or 0) == calls1 + 1 and H.find("vantaos: 1 console%(s%) gone %-%- putting them back") ~= nil and
    H.find("vantaos: consoles: 4 of 5 standing, 0 in use, 4 player%(s%) near enough to see a screen") ~= nil, PLACE_CALLS)
H.command("cp_vantaos", 0, {})
H.run(H.now + 100)
check("r41 vantaos: /cp_vantaos says the consoles' state, how often one was put back and that E at a console is the console's",
    H.find("vantaos 0%.45%.0: on; open77_vantaos running; 5 of 5 consoles placed.*put back 2 time%(s%); at a console E is the console's") ~= nil,
    H.logs[#H.logs])
check("r37.3 vantaos: no Lua errors", (H.errors or 0) == 0, H.errors)
return results
end

return T
