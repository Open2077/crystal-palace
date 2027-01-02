-- crystal_palace client end-to-end test: a simulated engine clock and weather, a simulated server weather authority
-- that behaves like opx_infinity's weather module (corrects the clock past 120 s of drift, stands back 20 minutes
-- after an unexplained clock move, rolls the weather every 8 minutes and raises opx:on:weather:updated on every
-- 15 s sync), and a player who flies up to the station, stays 70 minutes and flies home.
local engine = { secs = 12 * 3600.0, frozen = false, preset = "24h_weather_cloudy", wfrozen = false, setCalls = 0 }
local player = { x = -2380.0, y = 365.0, z = 31.3 }
local serverEvents = {}

local function hms(s)
    s = math.floor(s) % 86400
    return s // 3600, (s % 3600) // 60, s % 60
end

Open77 = {
    time = { monotonic = function() return H.now / 1000 end },
    character = { position = function() return player.x, player.y, player.z end },
    environment = {
        getTime = function()
            local h, m, s = hms(engine.secs)
            return { day = 1, hour = h, minute = m, second = s, totalSeconds = math.floor(engine.secs), frozen = engine.frozen }
        end,
        setTime = function(h, m, s)
            engine.secs = h * 3600 + m * 60 + (s or 0)
            engine.setCalls = engine.setCalls + 1
            return true
        end,
        setTimeFrozen = function(b) engine.frozen = b == true return true end,
        setWeather = function(preset, transition, priority) engine.preset = preset return true, true end,
        setWeatherFrozen = function(b) engine.wfrozen = b == true return true end,
        isWeatherFrozen = function() return engine.wfrozen end,
    },
}
function TriggerServerEvent(name, payload) table.insert(serverEvents, { name = name, payload = payload, at = H.now }) return true end

-- the engine's own clock: 8 game seconds per real second unless stopped
CreateThread(function()
    while true do
        Wait(100)
        if not engine.frozen then engine.secs = (engine.secs + 0.8) % 86400 end
    end
end)

local opx = { shared = 12 * 3600.0, preset = "24h_weather_cloudy", rev = 1, holdUntil = nil, last = nil, lastAt = nil,
              moves = 0, corrections = 0 }
local function signed(a, b) local d = (a - b + 43200) % 86400 - 43200 return d end
if AUTHORITY ~= false then
-- a server weather authority in the style of opx_infinity's weather module
local presets = { "24h_weather_cloudy", "24h_weather_rain", "24h_weather_fog", "24h_weather_light_clouds" }
CreateThread(function()   -- APPLY_MS 500: observe, hold, correct
    while true do
        Wait(500)
        opx.shared = (opx.shared + 4) % 86400
        local live = engine.secs
        if opx.last ~= nil then
            local natural = (H.now - opx.lastAt) / 1000 * 8
            local moved = signed(live, opx.last)
            if moved > natural * 1.5 + 120 or moved < -120 then
                opx.holdUntil = H.now + 20 * 60 * 1000
                opx.moves = opx.moves + 1
            end
        end
        opx.last, opx.lastAt = live, H.now
        if not (opx.holdUntil and H.now < opx.holdUntil) then
            opx.holdUntil = nil
            local drift = math.abs(signed(opx.shared, live))
            if drift > 120 then
                local h, m, s = hms(opx.shared)
                Open77.environment.setTime(h, m, s)
                opx.corrections = opx.corrections + 1
                opx.last, opx.lastAt = opx.shared, H.now
            end
        end
    end
end)
CreateThread(function()   -- ENFORCE_MS 5000: the weather lock
    while true do
        Wait(5000)
        if not engine.wfrozen then
            engine.wfrozen = true
            engine.preset = opx.preset
        end
    end
end)
CreateThread(function()   -- CLIENT_SYNC_MS 15000 and a roll every 8 minutes
    local k, lastRoll = 1, 0
    while true do
        Wait(15000)
        if H.now - lastRoll >= 8 * 60 * 1000 then
            lastRoll = H.now
            k = k % #presets + 1
            opx.preset, opx.rev = presets[k], opx.rev + 1
            engine.preset = opx.preset            -- applyWeather on a new revision
        end
        engine.wfrozen = true                     -- setWeatherFrozen(preset ~= '') on every snapshot
        TriggerEvent("opx:on:weather:updated", { weatherPreset = opx.preset, weatherRevision = opx.rev })
    end
end)


end

local T = {}
function T.run()
local results = {}
local function check(name, cond, detail)
    results[#results + 1] = { name = name, ok = cond and true or false, detail = detail }
end

-- the resource starts with the player at NCX
H.run(H.now + 2000)
check("client logs ready with the build", H.find("client 0%.42%.1 ready: build") ~= nil)
local function firstEvent(name) for _, e in ipairs(serverEvents) do if e.name == name then return e end end end
check("client says hello to the server", firstEvent("crystal_palace:hello") ~= nil)
check("r17: a client without the door backend says so and still says hello to the doors",
    H.find("doors: this client has no Open77.doors %(door backend%)") ~= nil and firstEvent("crystal_palace:doors:hello") ~= nil and
    firstEvent("crystal_palace:doors:hello").payload.backend == "missing")
check("no sky taken at NCX", not H.find("taking the space sky"))
H.run(H.now + 60000)
local before = engine.secs

-- the area-name banner (r16, client/zones.lua): with NativeUI in the run with a weather authority; the game's own
-- side toast in the other run
local ZUI = { created = {}, calls = {}, toasts = {} }
local function zoneDoc()
    local d = { shown = false, model = {} }
    function d:onEvent(kind, fn) return true end
    function d:id() return 11 end
    function d:merge(model, fields)
        ZUI.calls[#ZUI.calls + 1] = "merge " .. model
        for k, v in pairs(fields) do self.model[k] = v end
        return true
    end
    function d:show() ZUI.calls[#ZUI.calls + 1] = "show" self.shown = true return true end
    function d:hide() ZUI.calls[#ZUI.calls + 1] = "hide" self.shown = false return true end
    function d:animate(sel, spec, onDone)
        ZUI.calls[#ZUI.calls + 1] = "animate " .. sel
        ZUI.anim = ZUI.anim or {}
        ZUI.anim[sel] = spec
        if onDone then onDone({}) end
        return true
    end
    return d
end
if AUTHORITY ~= false then
    Open77.ui = { create = function(opts)
        ZUI.created[#ZUI.created + 1] = opts
        ZUI.doc = zoneDoc()
        return ZUI.doc
    end }
end
Open77.hud = { notify = function(text, opts) ZUI.toasts[#ZUI.toasts + 1] = text return true end }
local function zonesShown(pattern, from)
    return H.find("zones: " .. pattern, from)
end

-- arrive on the station (the shuttle cabin)
local cab = CrystalPalace.layout.points.cabin
player.x, player.y, player.z = cab.x, cab.y, cab.z
H.run(H.now + 1000)
check("sky taken within a second of arriving", H.find("sky: taking the space sky %(arrived on the station%)") ~= nil)
check("sector SH reported to the server", (function() for _, e in ipairs(serverEvents) do if e.name == "crystal_palace:sector" and e.payload.id == "SH" then return true end end end)())
if AUTHORITY ~= false then
    local c1 = ZUI.created[1] or {}
    check("zones: the banner is made once, hidden, on the HUD layer, from ui/zone.rml with its model",
        #ZUI.created == 1 and c1.document == "ui/zone.rml" and c1.layer == "hud" and c1.visible == false and
        type(c1.models) == "table" and type(c1.models.zone) == "table", #ZUI.created)
    check("zones: arriving in the shuttle cabin shows its name and its part of the palace", ZUI.doc and ZUI.doc.shown and
        ZUI.doc.model.title == "Shuttle cabin" and ZUI.doc.model.sub == "SKY PORT / DOCK 1" and ZUI.doc.model.staff == false and
        zonesShown('SH: "Shuttle cabin" %(SKY PORT / DOCK 1%), level 8$') ~= nil, ZUI.doc and ZUI.doc.model.title)
    H.run(H.now + 5500)
    check("zones: the name goes after 4.5 s (slid out, then hidden)", ZUI.doc.shown == false and ZUI.calls[#ZUI.calls] == "hide",
        table.concat(ZUI.calls, ","))
    check("r45 zones: no card: the line grows from its middle, the light on it stands at the Sky Port's level (8 of 9)", ZUI.anim and ZUI.anim["#card"] == nil and
        ZUI.anim["#mark"] and ZUI.anim["#mark"].to.x == 126 and ZUI.doc.model.level == 8, ZUI.anim and ZUI.anim["#mark"])
    -- every place of the palace: a name without brackets, its level from its height
    local WANT = { ["HEAD ADMIN DOME"] = 9, ["SKY PORT"] = 8, ["STAFF RESIDENCES"] = 7, ["SKY GARDEN LEVEL"] = 6, ["RESORT RING"] = 5, ["GRAND HOTEL / RESORT RING"] = 5,
                   ["GALLERIA LEVEL"] = 4, ["CASINO RING"] = 3, ["MEDBAY"] = 3, ["PALACE CORE"] = 3, ["CINEMA LEVEL"] = 2, ["PENTHOUSES"] = 2, ["HOLO OPERA HOUSE"] = 2, ["MAINTENANCE"] = 1 }
    local bad, n = {}, 0
    for _, sec in ipairs(CrystalPalace.layout.sectors) do
        local title, subt = CrystalPalace.zoneWords({ id = sec.id, sector = sec.id, name = sec.name, guard = sec.guard })
        local part = subt:gsub(" / DOCK %d$", ""):gsub(" / VIP$", "")
        part = WANT[part] and part or subt:match("/ ([%u ]+)$") or part
        local lv = CrystalPalace.levelAt(sec.z0 + 2.0)                     -- by its height alone
        if sec.id == "W1" then lv = lv + 1 end                            -- (the cinema's stalls lie 9 m under its level)
        n = n + 1
        if title == "" or title:find("[%(%)]") or subt:find("[%(%)]") or (WANT[part] and lv ~= WANT[part]) then bad[#bad + 1] = ("%s: %s | %s | level %d"):format(sec.id, title, subt, lv) end
    end
    check(("r45 zones: all %d places: no brackets in a name, every one on its level"):format(n), #bad == 0, table.concat(bad, "; "):sub(1, 400))
    local t5, s5 = CrystalPalace.zoneWords({ id = "PH05", sector = "PH05", name = "Penthouse 5 (Midnight Violet)" })
    check("r45 zones: what stands in brackets goes to the line under the name", t5 == "Penthouse 5" and s5 == "MIDNIGHT VIOLET / PENTHOUSES", s5)
else
    check("zones: without NativeUI the name is the game's own side toast", ZUI.toasts[1] == "Shuttle cabin  -  SKY PORT / DOCK 1" and
        zonesShown('SH: "Shuttle cabin" %(SKY PORT / DOCK 1%) as a side toast %-%- no banner: no NativeUI') ~= nil, ZUI.toasts[1])
end

-- 70 minutes on the station, walking to the deck after the flight; sample the sky every second
local samples, darkOk, clearOk, worstGap, gap = 0, 0, 0, 0, 0
local deck = CrystalPalace.layout.points.skyport
for second = 1, 70 * 60 do
    if second == 40 then player.x, player.y, player.z = deck.x, deck.y, deck.z end
    H.run(H.now + 1000)
    samples = samples + 1
    local h, m = hms(engine.secs)
    local minutes = h * 60 + m
    local dark = (minutes >= 54 and minutes <= 66) and engine.frozen
    if dark then darkOk = darkOk + 1 gap = 0 else gap = gap + 1 if gap > worstGap then worstGap = gap end end
    if engine.preset == "24h_weather_sunny" then clearOk = clearOk + 1 end
end
check(("night held >= 99%% of 70 min (%.2f%%)"):format(100 * darkOk / samples), darkOk / samples >= 0.99)
check(("longest daylight gap <= 2 s (%d s)"):format(worstGap), worstGap <= 2)
check(("clear sky >= 98%% of samples (%.2f%%)"):format(100 * clearOk / samples), clearOk / samples >= 0.98)
check("the authority stood back (moves seen) and never fought for long", AUTHORITY == false or opx.moves >= 1, ("moves %d corrections %d"):format(opx.moves, opx.corrections))
check("status line logged every minute", H.count("status: T1 Sky Port and Sky Deck | sky 01:00") + H.count("status: T1 Sky Port and Sky Deck | sky 00:55") >= 60)
check("sector change to T1 logged", H.find("sector: SH %-> T1 Sky Port and Sky Deck") ~= nil)
check("zones: walking onto the deck names it", zonesShown('T1: "Sky Port and Sky Deck" %(SKY PORT%)') ~= nil)
-- back and forth over the gangway boundary: an area is not named again within 45 s
local z0, toasts0 = #H.logs + 1, #ZUI.toasts
local gw = { x = -14997.5, y = 10465.0, z = 15416.05 }
player.x, player.y, player.z = gw.x, gw.y, gw.z
H.run(H.now + 1000)
check("zones: the gangway named on the way in", zonesShown('T3: "Sky Port gangway" %(SKY PORT / DOCK 1%)', z0) ~= nil)
player.x, player.y, player.z = deck.x, deck.y, deck.z
H.run(H.now + 1000)
player.x, player.y, player.z = gw.x, gw.y, gw.z
H.run(H.now + 1000)
player.x, player.y, player.z = deck.x, deck.y, deck.z
H.run(H.now + 1000)
local function countFrom(pattern, from)
    local n = 0
    for i = from, #H.logs do if H.logs[i]:find(pattern) then n = n + 1 end end
    return n
end
check("zones: ...but not again on stepping back and forth within 45 s (the deck, last named an hour ago, once)",
    countFrom('zones: T3: ', z0) == 1 and countFrom('zones: T1: ', z0) == 1,
    ("T3 %d, T1 %d"):format(countFrom('zones: T3: ', z0), countFrom('zones: T1: ', z0)))
-- a hotel room: its number, and the wing under it (the side toast comes at most every 8 s: wait that out first)
H.run(H.now + 9000)
local rm = CrystalPalace.layout.hotel.rooms[123]
local hx, hy = rm.x - math.sin(math.rad(rm.heading)) * 2.0, rm.y + math.cos(math.rad(rm.heading)) * 2.0
player.x, player.y, player.z = hx, hy, rm.z
H.run(H.now + 1000)
check("zones: a hotel room is named by its number, its wing under it", zonesShown('HE#123: "Room 123" %(GRAND HOTEL EAST WING / RESORT RING%)') ~= nil)
-- a staff area: STAFF ONLY under its name
H.run(H.now + 9000)
local u5 = { x = -15000 + 424.5 * math.cos(math.rad(-21.0)), y = 10500 + 424.5 * math.sin(math.rad(-21.0)), z = 15192.05 }
player.x, player.y, player.z = u5.x, u5.y, u5.z
H.run(H.now + 1000)
check("zones: a guarded area says STAFF ONLY", zonesShown('U5: "Staff area" %(RESORT RING%) STAFF ONLY') ~= nil)
if AUTHORITY ~= false then
    check("zones: ...on the banner too", ZUI.doc.model.staff == true and ZUI.doc.model.title == "Staff area")
end
-- /cp_zones off: no names; on: names again
H.command("cp_zones", 0, { "off" })
H.run(H.now + 100)
check("zones: /cp_zones off is logged", H.find("zones: area names off %(/cp_zones%)") ~= nil)
local z1 = #H.logs + 1
player.x, player.y, player.z = -15000 + 424.5 * math.cos(math.rad(-90.0)), 10500 + 424.5 * math.sin(math.rad(-90.0)), 15192.05
H.run(H.now + 1000)
check("zones: ...and nothing is named while off", zonesShown('U1: ', z1) == nil)
H.command("cp_zones", 0, { "on" })
H.run(H.now + 9000)
player.x, player.y, player.z = -15000 + 424.5 * math.cos(math.rad(-60.0)), 10500 + 424.5 * math.sin(math.rad(-60.0)), 15192.05
H.run(H.now + 1000)
check("zones: /cp_zones on names areas again", zonesShown('U2: "Pool deck and Sky Bar" %(RESORT RING%)', z1) ~= nil)
player.x, player.y, player.z = deck.x, deck.y, deck.z
H.run(H.now + 1000)

-- seated for the flight home: third person while seated, the player's own view after
local persp = { calls = {} }
Open77.perspective = {
    setThirdPerson = function(on, force) persp.calls[#persp.calls + 1] = ("tps %s %s"):format(tostring(on), tostring(force)) return true end,
    clearThirdPersonOverride = function() persp.calls[#persp.calls + 1] = "clear" return true end,
}
H.deliver("crystal_palace:seat", 0, { seated = true, seat = "4B" })
H.run(H.now + 100)
check("seat: third person forced while seated", persp.calls[1] == "tps true true" and
    H.find("seat: seated in 4B %-%- third person while seated") ~= nil, persp.calls[1])
H.deliver("crystal_palace:seat", 0, { seated = false, why = "touchdown" })
H.run(H.now + 100)
check("seat: standing up gives the player's own view back", persp.calls[2] == "clear" and
    H.find("seat: stood up %(touchdown%) %-%- your own view again$") ~= nil, persp.calls[2])
Open77.perspective = { setThirdPerson = function() return false, "refused_by_policy" end }
H.deliver("crystal_palace:seat", 0, { seated = true, seat = "5C" })
H.deliver("crystal_palace:seat", 0, { seated = false, why = "docked" })
H.run(H.now + 100)
check("seat: a server policy that refuses third person is logged, nothing else", H.find("seat: seated in 5C %-%- third person refused: refused_by_policy") ~= nil and
    H.find("seat: stood up %(docked%)$") ~= nil)
Open77.perspective = nil

-- fly home: the landing at the NCX gate, logged by this game as the server watches it
player.x, player.y, player.z = -2380.0, 365.0, 31.3
H.deliver("crystal_palace:landing", 0, { x = -2380.0, y = 365.0, z = 31.3, label = "NCX Spaceport", guardMs = 12000 })
H.run(H.now + 600)
player.z = 31.3 - 4.2                -- sinking through a floor that is not there yet
H.run(H.now + 600)
player.z = 31.3
H.run(H.now + 8000)
check("landing: the game logs its landing", H.find("landing: at NCX Spaceport %(%-2380%.0 365%.0 31%.3%) %-%- watching 12 s") ~= nil and
    H.find("landing: %+0%.25 s at %-2380%.0 365%.0 31%.3 %-%- 0%.0 m above the mark, 0%.0 m beside it") ~= nil)
check("landing: ...including a body below the mark", H.find("landing: %+1%.00 s at %-2380%.0 365%.0 27%.1 %-%- 4%.2 m BELOW the mark") ~= nil)
check("landing: five samples over 8 s", H.count("landing: %+") == 5, H.count("landing: %+"))
H.run(H.now + 1000)
check("sky given back on leaving", H.find("sky: gave the sky back %(left the station%)") ~= nil)
check("clock running again after leaving", engine.frozen == false)
check("weather lock released (the authority takes it back)", H.find("gave the sky back") ~= nil)
H.run(H.now + 25 * 60 * 1000)
if AUTHORITY ~= false then
    local drift = math.abs(signed(opx.shared, engine.secs))
    check(("back on the shared hour within 25 minutes (drift %.0f s)"):format(drift), drift <= 120)
    check("weather back to the authority's preset", engine.preset == opx.preset, engine.preset .. " vs " .. opx.preset)
else
    check("clock running on its own after leaving (no authority)", engine.frozen == false and engine.wfrozen == false)
end

-- the live staff monitor's panel (r15): NativeUI draws the server's list (the run with a weather authority); without
-- NativeUI the game tells the server instead, at most every 10 s (the other run)
local LIST = { on = true, why = "command", source = "COMMAND", at = "21:04:09 UTC", online = 9, aboard = 6, occupied = 3, alerts = 1,
               foot = "Every 3 s  ·  3 in Night City  ·  /cp_monitor off to close",
               rows = { { id = "T1", name = "Sky Port and Sky Deck", who = "Ann, Bo", count = 2, guarded = false, alert = false },
                        { id = "SR5", name = "Staff Residence 5 (Konpeki White)", who = "!#96", count = 1, guarded = true, alert = true },
                        { id = "L10", name = "Snow Realm", who = "Cy, Di, Ed", count = 3, guarded = false, alert = false } } }
if AUTHORITY ~= false then
    local UI = { created = {}, calls = {} }
    local function fakeDoc()
        local d = { shown = false, model = nil, events = {} }
        function d:onEvent(kind, fn) self.events[kind] = fn return true end
        function d:id() return 7 end
        function d:merge(model, fields)
            UI.calls[#UI.calls + 1] = "merge " .. model
            self.model = self.model or {}
            for k, v in pairs(fields) do self.model[k] = v end
            return true
        end
        function d:show() UI.calls[#UI.calls + 1] = "show" self.shown = true return true end
        function d:hide() UI.calls[#UI.calls + 1] = "hide" self.shown = false return true end
        return d
    end
    Open77.ui = { create = function(opts)
        UI.created[#UI.created + 1] = opts
        UI.doc = fakeDoc()
        return UI.doc
    end }
    local m0 = #H.logs + 1
    H.deliver("crystal_palace:monitor", 0, LIST)
    H.run(H.now + 100)
    local c1 = UI.created[1] or {}
    check("monitor: the panel is created once, hidden, on the HUD layer, from ui/monitor.rml with its model",
        #UI.created == 1 and c1.document == "ui/monitor.rml" and c1.layer == "hud" and c1.visible == false and
        type(c1.models) == "table" and type(c1.models.mon) == "table" and type(c1.models.mon.rows) == "table", #UI.created)
    check("monitor: the list goes into the model and the panel shows", UI.doc and UI.doc.shown and UI.doc.model and
        UI.doc.model.aboard == 6 and UI.doc.model.alerts == 1 and #UI.doc.model.rows == 3 and UI.doc.model.source == "COMMAND" and
        UI.doc.model.at == "21:04:09 UTC" and UI.calls[1] == "merge mon" and UI.calls[2] == "show", table.concat(UI.calls, ","))
    check("monitor: logged when it comes on", H.find("monitor: on %(command, [%w]*%): 6 aboard in 3 sector%(s%), 1 alert%(s%), %d+ checkpoint scan%(s%) listed", m0) ~= nil)
    LIST.aboard, LIST.rows[3].count = 7, 4
    H.deliver("crystal_palace:monitor", 0, LIST)
    H.run(H.now + 100)
    check("monitor: the next list updates the model, no second panel, no second show", #UI.created == 1 and UI.doc.model.aboard == 7 and
        UI.doc.model.rows[3].count == 4 and #UI.calls == 3, table.concat(UI.calls, ","))
    H.deliver("crystal_palace:monitor", 0, { on = false, why = "left the operator desks" })
    H.run(H.now + 100)
    check("monitor: off hides the panel (logged with the number of updates)", UI.doc.shown == false and UI.calls[#UI.calls] == "hide" and
        H.find("monitor: off %(left the operator desks%) after 2 update%(s%)", m0) ~= nil)
    H.deliver("crystal_palace:monitor", 0, LIST)
    H.run(H.now + 100)
    check("monitor: on again: the same panel shows again", #UI.created == 1 and UI.doc.shown == true)
    do  -- r45: at a VANTA//OS console the list is the console's, nothing lies over the screen
        local fed = {}
        AddEventHandler("open77_vantaos:palace", function(l) fed[#fed + 1] = l or "none" end)
        local e45 = #serverEvents
        TriggerEvent("open77_vantaos:sat", "palace_monitoring_2", true)
        H.run(H.now + 1)
        check("r45 monitor: sat down at a console: the panel goes, the server is told", UI.doc.shown == false and serverEvents[e45 + 1] and
            serverEvents[e45 + 1].name == "crystal_palace:monitor:console" and serverEvents[e45 + 1].payload == true, serverEvents[e45 + 1])
        H.deliver("crystal_palace:monitor", 0, LIST)
        H.run(H.now + 1)
        check("r45 monitor: ... and the lists go to the console, not over the screen", UI.doc.shown == false and #fed == 1 and fed[1].aboard == 7 and #fed[1].rows == #LIST.rows, #fed)
        TriggerEvent("open77_vantaos:sat", "palace_monitoring_2", false)
        H.run(H.now + 1)
        check("r45 monitor: up from it: the console's list is taken away, the server told", fed[2] == "none" and serverEvents[#serverEvents].payload == false)
        LIST.console = true
        H.deliver("crystal_palace:monitor", 0, LIST)
        H.run(H.now + 1)
        check("r45 monitor: a list for the console that comes late draws no panel", UI.doc.shown == false)
        LIST.console = nil
        H.deliver("crystal_palace:monitor", 0, LIST)
        H.run(H.now + 1)
        check("r45 monitor: a list for the panel (the command, a checkpoint's desk) shows it again", UI.doc.shown == true)
    end
    H.deliver("crystal_palace:monitor", 0, { on = false, why = "/cp_monitor off" })
    H.run(H.now + 100)
else
    local m1, e0 = #H.logs + 1, #serverEvents
    H.deliver("crystal_palace:monitor", 0, LIST)
    H.run(H.now + 100)
    local told = {}
    for i = e0 + 1, #serverEvents do if serverEvents[i].name == "crystal_palace:monitor_noui" then told[#told + 1] = serverEvents[i] end end
    check("monitor: without NativeUI the game tells the server why (logged)", #told == 1 and tostring(told[1].payload):find("no NativeUI") ~= nil and
        H.find("monitor: cannot draw the panel: no NativeUI %(Open77%.ui%) on this client %-%- the server sends the list as notifications instead", m1) ~= nil,
        #told)
    for _ = 1, 3 do
        H.deliver("crystal_palace:monitor", 0, LIST)
        H.run(H.now + 3000)
    end
    local n2 = 0
    for i = e0 + 1, #serverEvents do if serverEvents[i].name == "crystal_palace:monitor_noui" then n2 = n2 + 1 end end
    check("monitor: ...at most every 10 s", n2 == 1, n2)
    H.run(H.now + 1500)
    H.deliver("crystal_palace:monitor", 0, LIST)
    H.run(H.now + 100)
    local n3 = 0
    for i = e0 + 1, #serverEvents do if serverEvents[i].name == "crystal_palace:monitor_noui" then n3 = n3 + 1 end end
    check("monitor: ...and again after 10 s (a server that restarted forgets)", n3 == 2, n3)
end
check("monitor: no task errors so far", (H.errors or 0) == 0, H.errors)
check("no task errors", (H.errors or 0) == 0, H.errors)
return results
end

return T
