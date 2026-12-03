-- crystal_palace server: the DJ booth's screens' anchors and the games' reports (r37.1, 0.33.0: server/djbooth.lua with
-- server/main.lua and server/music.lua). Run by run_tests.py after harness.lua, shared/station.lua and shared/config.lua.
-- Open77.props is a recorder (DJ_SERVER_MODE "late": its first two calls refused, as before the props layer is up;
-- "noprops": a server without Open77.props); what goes to the games is recorded.
local cfg = CrystalPalace.config
local MODE = DJ_SERVER_MODE
local P, notes, staffOf, KV, made, calls = {}, {}, {}, {}, {}, 0
local UNIX = 1796000000.25

Open77 = {
    ready = { isReady = function(id) return P[id] ~= nil end },
    players = {
        position = function(id) local p = P[id] return p and { x = p.x, y = p.y, z = p.z } or nil end,
        positions = function() return {} end,
        get = function(id) return P[id] and { id = id, name = P[id].name } or nil end,
        teleport = function() return nil, "not in this test" end,
    },
    routingBuckets = { getPlayer = function() return 0 end, setPlayer = function() return true end },
    notifications = { send = function(id, n) notes[id] = notes[id] or {} table.insert(notes[id], n.message) return 1 end },
    acl = { isAllowed = function(id, perm) return staffOf[id] ~= nil and staffOf[id][perm] == true end },
    environment = { setTime = function() return nil, "environment_unavailable" end },
    time = { unix = function() return UNIX + H.now / 1000 end },
    kvp = { get = function(k) return KV[k] end, set = function(k, v) KV[k] = v return true end },
}
if MODE ~= "noprops" then
    Open77.props = { create = function(o)
        calls = calls + 1
        if MODE == "late" and calls <= 2 then return nil, "props_unavailable" end
        made[#made + 1] = o
        return 400 + #made
    end }
end
function TriggerClientEvent(name, target, payload)
    table.insert(H.sent, { name = name, to = target, payload = payload, at = H.now })
    return true
end

local T = {}
function T.run()
local results = {}
local function check(name, cond, detail) results[#results + 1] = { name = name, ok = cond and true or false, detail = detail } end
local function last(name, to)
    for i = #H.sent, 1, -1 do local m = H.sent[i] if m.name == name and (to == nil or m.to == to) then return m.payload end end
end
local DJ = CrystalPalace.layout.djBooth
TriggerEvent("onResourceStart", "crystal_palace")
H.run(H.now + 1000)
check("r37.1 dj booth server: nothing is made before the props layer is up (1.5 s after the start)", #made == 0 and calls == 0)

if MODE == "off" then
    -- r37.3: the shipped settings (config.djBooth.media and .world = false): no anchors, said once, the wire says so
    H.run(H.now + 4000)
    H.deliver("crystal_palace:music?", 1, {})
    H.run(H.now + 100)
    local w0 = last("crystal_palace:music", 1)
    check("r37.4 dj booth server (the shipped settings: media off, world screens on): no anchors made, said once -- the games "
        .. "draw the screens as world screens (the page first), riding the Sky Studio; the games are told so",
        #made == 0 and calls == 0 and H.count("dj booth: 0%.33%.0: no anchors %(config%.djBooth%.media = false%): the games draw "
        .. "the screens as world screens only") == 1 and
        w0 and w0.dj and w0.dj.media == false and w0.dj.world == true and w0.dj.source == "page" and w0.dj.anchors == nil, w0 and w0.dj)
    check("r37.1 dj booth server: no Lua errors", (H.errors or 0) == 0, H.errors)
    return results
end

if MODE == "noprops" then
    H.run(H.now + 2000)
    check("r37.1 dj booth server (no Open77.props): said once -- the games draw the screens as world screens only",
        H.count("dj booth: 0%.33%.0: no Open77%.props on this server: the games draw the screens as world screens only") == 1)
    H.deliver("crystal_palace:music?", 1, {})
    H.run(H.now + 100)
    check("r37.1 dj booth server (no Open77.props): the music's settings carry no anchors", last("crystal_palace:music", 1).dj.anchors == nil)
    check("r37.1 dj booth server: no Lua errors", (H.errors or 0) == 0, H.errors)
    return results
end

if MODE == "late" then
    H.run(H.now + 1000)
    check("r37.1 dj booth server (the props layer late): the first try refused, logged for each screen that failed", #made == 1 and
        H.find("dj booth: the left screen's anchor could not be made %(try 1%): props_unavailable") ~= nil and
        H.find("dj booth: the middle screen's anchor could not be made %(try 1%): props_unavailable") ~= nil)
    H.run(H.now + 5100)
    check("r37.1 dj booth server (the props layer late): 5 s later the missing two are made -- three in all, said once",
        #made == 3 and H.count("dj booth: 0%.33%.0: 3 of 3 anchor%(s%) for the screens' pages") == 1)
    check("r37.1 dj booth server: no Lua errors", (H.errors or 0) == 0, H.errors)
    return results
end

H.run(H.now + 1000)
local okAll, why = #made == 3, nil
for i, s in ipairs(DJ.screens) do
    local o = made[i]
    local ex, ey, ez = s.x - s.fx * 0.059, s.y - s.fy * 0.059, s.z - 0.05
    if not (o and o.model == "sign.arrow.left" and math.abs(o.position.x - ex) < 1e-6 and math.abs(o.position.y - ey) < 1e-6 and
            math.abs(o.position.z - ez) < 1e-6 and o.yaw == 0.0 and o.bucket == cfg.bucket and o.collision == false and
            o.streamingRadius == 90.0) then okAll, why = false, s.name end
end
check("r37.1 dj booth server: three anchors -- an 8 x 10 cm sign hidden in each screen's back box (5.9 cm behind the "
    .. "picture's plane, 5 cm down), yaw 0, the station's bucket, no collision, streamed 90 m", okAll, why or made)
check("r37.1 dj booth server: the anchors said with their ids and places", H.find("dj booth: 0%.33%.0: 3 of 3 anchor%(s%) for the " ..
    "screens' pages %(sign%.arrow%.left, bucket 77, hidden in the screens' back boxes, streamed 90 m%): left #401 at ") ~= nil)
local w = last("crystal_palace:music", -1)
check("r37.1 dj booth server: every game is sent the music's settings with the anchors (id, place, yaw) once they are made",
    w and w.dj and w.dj.anchors and w.dj.anchors.middle and w.dj.anchors.middle.id == "402" and
    math.abs(w.dj.anchors.middle.x - made[2].position.x) < 1e-9 and w.dj.anchors.right.yaw == 0.0 and w.dj.media == true, w and w.dj)
H.deliver("crystal_palace:music?", 7, {})
H.run(H.now + 100)
check("r37.1 dj booth server: a game that asks later gets them too", last("crystal_palace:music", 7).dj.anchors.left.id == "401")

-- what the games say of their screens: logged with who; at most 30 a player a minute
P[3] = { name = "Kai", x = DJ.stage.x, y = DJ.stage.y, z = DJ.stage.z }
H.deliver("crystal_palace:djbooth:report", 3, { v = "0.33.0", screen = "middle", path = "media", verdict = "live",
    why = "drawn the TV rooms' way on anchor #402, 9 m away", apis = "media yes, world screens yes, NativeUI yes, WebUI yes" })
H.deliver("crystal_palace:djbooth:report", 3, { v = "0.33.0", screen = "left", path = "world", src = "ui", verdict = "failed",
    why = "its world screen was never live in 10 s (state waiting_texture)\nsecond line", apis = "media no" })
H.run(H.now + 100)
check("r37.1 dj booth server: each report logged with the player's name, the screen, its way, its verdict and why (one line)",
    H.find("dj booth: Kai %(3%): middle screen: live by media %-%- drawn the TV rooms' way on anchor #402, 9 m away %(client 0%.33%.0; its game has media yes, world screens yes, NativeUI yes, WebUI yes%)") ~= nil and
    H.find("dj booth: Kai %(3%): left screen: failed by world/ui %-%- its world screen was never live in 10 s %(state waiting_texture%) second line") ~= nil)
for _ = 1, 40 do H.deliver("crystal_palace:djbooth:report", 4, { screen = "right", path = "media", verdict = "live" }) end
H.run(H.now + 100)
check("r37.1 dj booth server: a game sending more than 30 a minute: the rest of the minute dropped (said once)",
    H.count("dj booth: player 4: right screen") == 30 and H.count("player 4's game sends more than 30 reports a minute") == 1)
H.command("cp_music", 0, { "status" })
H.run(H.now + 100)
check("r37.1 dj booth server: cp_music status lists the anchors and each game's last report",
    H.find("dj booth: 0%.33%.0: 3 anchor%(s%) %(left #401, middle #402, right #403%); 32 report%(s%) from the games %(10 dropped%)") ~= nil and
    H.find("dj booth: Kai %(3%) %-%- last: left screen: failed") ~= nil)
check("r37.1 dj booth server: no Lua errors", (H.errors or 0) == 0, H.errors)
return results
end

return T
