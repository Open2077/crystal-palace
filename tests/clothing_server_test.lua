-- crystal_palace server: r41 -- the clothing stores and the clothing spots (server/clothing.lua). Run by run_tests.py
-- after harness.lua, shared/station.lua and shared/config.lua, with server/main.lua and server/clothing.lua. The other
-- resources are stand-ins seen through GetResourceState: CLOTHING_MODE "open77" (open77_wardrobe_ui runs), "opx"
-- (opx_infinity runs, and open77_wardrobe_ui too), "none" (neither), "late" (open77_wardrobe_ui starts 20 s after us).
local cfg = CrystalPalace.config
local L = CrystalPalace.layout
local P, staffOf, notes, toGame = {}, {}, {}, {}

local function wardrobeState()
    if CLOTHING_MODE == "none" then return "missing" end
    if CLOTHING_MODE == "late" and H.now < 20000 then return "stopped" end
    return "running"
end
local function opxState() return CLOTHING_MODE == "opx" and "started" or "missing" end

Open77 = {
    ready = { isReady = function() return false end },
    players = { position = function(id) return P[id] end, positions = function() return {} end, get = function() return nil end,
                teleport = function() return nil, "no" end },
    routingBuckets = { getPlayer = function() return 0 end, setPlayer = function() return true end },
    notifications = { send = function(id, n) notes[#notes + 1] = { id = id, type = n.type, message = n.message } return 1 end },
    acl = { isAllowed = function(id, perm) return staffOf[id] == true and perm == "crystal_palace.staff" end },
    environment = { setTime = function() return nil, "environment_unavailable" end },
    exports = { callSync = function() error("no exports here") end },
}
function GetResourceState(name)
    if name == "open77_wardrobe_ui" then return wardrobeState() end
    if name == "opx_infinity" then return opxState() end
    return "missing"
end
function TriggerClientEvent(name, target, payload) toGame[#toGame + 1] = { name = name, target = target, payload = payload, at = H.now } return true end

local function sentTo(name, target, since)
    for i = #toGame, 1, -1 do
        local e = toGame[i]
        if e.name == name and (target == nil or e.target == target) and e.at >= (since or 0) then return e end
    end
    return nil
end
local function lastNote(id) for i = #notes, 1, -1 do if notes[i].id == id then return notes[i] end end end

local T = {}
function T.run()
local results = {}
local function check(name, cond, detail) results[#results + 1] = { name = name, ok = cond and true or false, detail = detail } end
local CL = L.clothing
local kinds = {}
for _, s in ipairs(CL and CL.spots or {}) do kinds[s.kind] = (kinds[s.kind] or 0) + 1 end
check("r41 clothing: the layout has the two stores (Atelier Crystal, Maison Orbitale) and 47 clothing spots (2 store, 1 changing, "
    .. "1 staff, 43 home)", CL and #CL.stores == 2 and CL.stores[1].name == "Atelier Crystal" and CL.stores[2].name == "Maison Orbitale"
    and #CL.spots == 47 and kinds.store == 2 and kinds.changing == 1 and kinds.staff == 1 and kinds.home == 43, kinds)
-- each store's fitting spot stands inside its store (its frame: x along the front, y from the front to the back)
local inside = true
for _, st in ipairs(CL and CL.stores or {}) do
    local a = math.rad(st.yaw)
    local dx, dy = st.fitting.x - st.x, st.fitting.y - st.y
    local lx, ly = dx * math.cos(a) + dy * math.sin(a), -dx * math.sin(a) + dy * math.cos(a)
    if math.abs(lx) > st.size[1] / 2 - 0.5 or ly < 0.5 or ly > st.size[2] - 0.5 or math.abs(st.fitting.z - st.z - 0.05) > 0.01 then
        inside = false
    end
end
check("r41 clothing: each store's fitting spot is inside its store, on its floor (5 cm over the hall's)", inside)
local onStation = true
for _, s in ipairs(CL and CL.spots or {}) do
    local d = math.sqrt((s.x - L.center.x) ^ 2 + (s.y - L.center.y) ^ 2)
    if d > L.radius or s.z < 14000 or s.z > 16500 then onStation = false end
end
check("r41 clothing: every spot is on the station (world coordinates)", onStation)

H.run(H.now + 2000)
local mode = CLOTHING_MODE == "opx" and "opx" or CLOTHING_MODE == "open77" and "open77" or "none"
check("r41 clothing: the start line (the stores, the spots by kind) and the provider decided (" .. mode .. "), with why",
    H.find("clothing 0%.41%.0: 2 stores %(Atelier Crystal %(the Galleria %(W2%)%), Maison Orbitale %(the Grand Hotel's lobby %(U6%)%)%); "
        .. "47 clothing spots %(2 store, 1 changing, 1 staff, 43 home%)") ~= nil and H.find("clothing: start %-> " .. mode .. " %(") ~= nil,
    H.logs[#H.logs])

local st = CL.spots[1]                -- the Atelier's fitting rooms
P[3] = { x = st.x + 0.8, y = st.y - 0.6, z = st.z }
H.deliver("crystal_palace:clothing:hello", 3)
H.run(H.now + 200)
local told = sentTo("crystal_palace:clothing:mode", 3)
check("r41 clothing: a game's hello is answered with the provider and the reach", told and told.payload.provider == mode and
    told.payload.reach == cfg.clothing.reach, told and told.payload)

if CLOTHING_MODE == "opx" then
    local t0 = H.now
    H.deliver("crystal_palace:clothing:open", 3, { key = st.key })
    H.run(H.now + 200)
    check("r41 clothing (opx_infinity): E at a spot opens nothing of Open77's -- opx_infinity's own markers are the way (said, logged)",
        sentTo("open77:wardrobe_ui:open", nil, t0) == nil and (lastNote(3) or {}).message ~= nil and
        H.find("clothing: player 3 at cp_atelier: refused %-%- the wardrobe here is opx_infinity's") ~= nil, lastNote(3))
    check("r41 clothing (opx_infinity): the start says where the palace's spots are for its config and how to capture them",
        H.find("deploy/opx/clothing_spots%.lua %(/cp_clothing opx prints them%)") ~= nil and H.find("/opx%.clothing%.add <key> <label>") ~= nil)
    H.command("cp_clothing", 0, { "opx" })
    H.run(H.now + 200)
    local _, l1 = H.find("cp_atelier = { LABEL = \"Atelier Crystal\", X = ")
    local _, l2 = H.find("cp_home_ph01 = { LABEL = \"PH01 wardrobe\"")
    check("r41 clothing (opx_infinity): /cp_clothing opx prints every spot in opx_infinity's SPOTS form, the palace's bucket",
        l1 ~= nil and l1:find("BUCKET = " .. cfg.bucket .. " },", 1, true) ~= nil and l2 ~= nil and
        H.count(" = { LABEL = ") == 47, l1)
    -- the file the build writes says the same
    local f = H_IO.open(RESOURCE_DIR .. "/../../deploy/opx/clothing_spots.lua", "r")
    local text = f and f:read("*a") or ""
    if f then f:close() end
    local same = text ~= ""
    for _, s in ipairs(CL.spots) do
        local line = ("%s = { LABEL = %q, X = %.2f, Y = %.2f, Z = %.2f, BUCKET = %d },"):format(s.key, s.label, s.x, s.y, s.z, cfg.bucket)
        if not text:find(line, 1, true) then same = false end
    end
    check("r41 clothing (opx_infinity): deploy/opx/clothing_spots.lua holds every spot exactly as the server prints it", same)
    check("r41 clothing: no Lua errors", (H.errors or 0) == 0, H.errors)
    return results
end

if CLOTHING_MODE == "none" then
    H.deliver("crystal_palace:clothing:open", 3, { key = st.key })
    H.run(H.now + 200)
    check("r41 clothing (no wardrobe on the server): nothing opens, the player told, logged",
        sentTo("open77:wardrobe_ui:open") == nil and H.find("clothing: player 3 at cp_atelier: refused %-%- no wardrobe runs on this server") ~= nil)
    H.command("cp_clothing", 0, {})
    H.run(H.now + 200)
    check("r41 clothing: /cp_clothing says the state", H.find("clothing 0%.41%.0: on; provider none %(neither opx_infinity") ~= nil, H.logs[#H.logs])
    check("r41 clothing: no Lua errors", (H.errors or 0) == 0, H.errors)
    return results
end

if CLOTHING_MODE == "late" then
    local t0 = H.now
    H.run(20500)
    TriggerEvent("onResourceStart", "open77_wardrobe_ui")
    H.run(H.now + 2500)
    local all = sentTo("crystal_palace:clothing:mode", -1, t0)
    check("r41 clothing (open77_wardrobe_ui started late): the change logged and told to every game",
        H.find("clothing: none %-> open77 %(open77_wardrobe_ui running %(no opx_infinity%); open77_wardrobe_ui started%)") ~= nil and
        all and all.payload.provider == "open77", all and all.payload)
    H.deliver("crystal_palace:clothing:open", 3, { key = st.key })
    H.run(H.now + 200)
    check("r41 clothing (late): then E at the spot opens the wardrobe", sentTo("open77:wardrobe_ui:open", 3, t0) ~= nil)
    check("r41 clothing: no Lua errors", (H.errors or 0) == 0, H.errors)
    return results
end

-- open77: E at the Atelier's fitting rooms opens Open77's wardrobe for that player only
local t0 = H.now
H.deliver("crystal_palace:clothing:open", 3, { key = st.key })
H.run(H.now + 200)
local opened = sentTo("open77:wardrobe_ui:open", nil, t0)
check("r41 clothing (Open77's wardrobe): E at a store's fitting rooms opens the wardrobe in that player's game (its own event), logged "
    .. "with the place and the distance", opened and opened.target == 3 and
    H.find("clothing: player 3 opens the wardrobe at cp_atelier %(Atelier Crystal, store%) 1%.0 m from it") ~= nil, opened)
-- asked again at once: one answer only
local n0 = #toGame
H.deliver("crystal_palace:clothing:open", 3, { key = st.key })
H.run(H.now + 100)
check("r41 clothing: a second ask within 0.6 s is not answered again", #toGame == n0, #toGame - n0)
-- too far
H.run(H.now + 1000)
P[3] = { x = st.x + 9.0, y = st.y, z = st.z }
t0 = H.now
H.deliver("crystal_palace:clothing:open", 3, { key = st.key })
H.run(H.now + 200)
check("r41 clothing: too far from the spot: refused, the player told why, logged", sentTo("open77:wardrobe_ui:open", nil, t0) == nil and
    ((lastNote(3) or {}).message or ""):find("too far from Atelier Crystal") ~= nil and
    H.find("clothing: player 3 at cp_atelier: refused %-%- too far from Atelier Crystal %(9%.0 m%)") ~= nil, lastNote(3))
-- a key the layout does not have: refused quietly (logged)
H.run(H.now + 1000)
local nn = #notes
H.deliver("crystal_palace:clothing:open", 3, { key = "cp_nowhere" })
H.run(H.now + 200)
check("r41 clothing: a spot that does not exist: refused, logged, nothing said to the player", #notes == nn and
    H.find("clothing: player 3 at %?: refused %-%- no such clothing spot: cp_nowhere") ~= nil)
-- the staff lockers: staff only
local sl
for _, s in ipairs(CL.spots) do if s.kind == "staff" then sl = s end end
P[4] = { x = sl.x, y = sl.y + 0.5, z = sl.z }
t0 = H.now
H.deliver("crystal_palace:clothing:open", 4, { key = sl.key })
H.run(H.now + 200)
check("r41 clothing: the staff lockers are refused to a guest (told, logged)", sentTo("open77:wardrobe_ui:open", 4, t0) == nil and
    H.find("clothing: player 4 at cp_staff_lockers: refused %-%- the staff lockers are for the palace's staff") ~= nil)
staffOf[4] = true
H.run(H.now + 1000)
t0 = H.now
H.deliver("crystal_palace:clothing:open", 4, { key = sl.key })
H.run(H.now + 200)
check("r41 clothing: ...and opened for the staff", sentTo("open77:wardrobe_ui:open", 4, t0) ~= nil and
    H.find("clothing: player 4 opens the wardrobe at cp_staff_lockers") ~= nil)
-- a penthouse's wardrobe
local ph
for _, s in ipairs(CL.spots) do if s.key == "cp_home_ph01" then ph = s end end
P[5] = { x = ph.x, y = ph.y, z = ph.z }
t0 = H.now
H.deliver("crystal_palace:clothing:open", 5, { key = ph.key })
H.run(H.now + 200)
check("r41 clothing: a penthouse's master wardrobe opens the wardrobe too", sentTo("open77:wardrobe_ui:open", 5, t0) ~= nil)
-- the wardrobe resource stops: the change logged and told; asks refused
t0 = H.now
CLOTHING_MODE = "none"
TriggerEvent("onResourceStop", "open77_wardrobe_ui")
H.run(H.now + 1500)
local all = sentTo("crystal_palace:clothing:mode", -1, t0)
check("r41 clothing: open77_wardrobe_ui stopped: the change logged and told to every game", all and all.payload.provider == "none" and
    H.find("clothing: open77 %-> none %(neither opx_infinity") ~= nil, all and all.payload)
H.command("cp_clothing", 0, { "spots" })
H.run(H.now + 200)
check("r41 clothing: /cp_clothing spots lists every spot; the status line counts what was opened and refused",
    H.count("clothing: spot cp_") == 47 and H.find("clothing 0%.41%.0: on; provider none .* 3 opened, 3 refused") ~= nil, H.logs[#H.logs])
check("r41 clothing: no Lua errors", (H.errors or 0) == 0, H.errors)
return results
end

return T
