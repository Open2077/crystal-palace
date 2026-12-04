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
            if name ~= "place" then error("no export " .. tostring(name)) end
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
    H.find("vantaos 0%.35%.0: on; open77_vantaos running; 4 of 5 consoles placed %(last: bad_position%)") ~= nil)
check("r37.3 vantaos: no Lua errors", (H.errors or 0) == 0, H.errors)
return results
end

return T
