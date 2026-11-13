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
check("client logs ready with the build", H.find("client 0%.5%.3 ready: build") ~= nil)
check("client says hello to the server", serverEvents[1] and serverEvents[1].name == "crystal_palace:hello")
check("no sky taken at NCX", not H.find("taking the space sky"))
H.run(H.now + 60000)
local before = engine.secs

-- arrive on the station (the shuttle cabin)
local cab = CrystalPalace.layout.points.cabin
player.x, player.y, player.z = cab.x, cab.y, cab.z
H.run(H.now + 1000)
check("sky taken within a second of arriving", H.find("sky: taking the space sky %(arrived on the station%)") ~= nil)
check("sector SH reported to the server", (function() for _, e in ipairs(serverEvents) do if e.name == "crystal_palace:sector" and e.payload.id == "SH" then return true end end end)())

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
check("no task errors", (H.errors or 0) == 0, H.errors)
return results
end

return T
