-- Crystal Palace (client): the space sky on the station, and the sector this game stands in.
--
-- This game watches its own position twice a second. Within the station's radius it holds the space sky: the clock
-- at 01:00 and stopped, a clear sky (no sun, no cloud: the game draws a black sky and the starfield and the Earth
-- show), re-asserted whenever anything moves them. Leaving the station gives the clock and the weather back.
--
-- Servers that run a weather authority of their own (opx_infinity's weather module) keep correcting every game's
-- clock to the shared hour. That module stands back for twenty minutes when the game's clock moves by itself (a
-- mission's "later that night"), so this file nudges the held hour by five minutes every nine minutes to keep it
-- standing back, re-applies the clear sky right after each of its weather updates, and checks once a second.
--
-- Sectors: on the station this game reports each new sector (in the hotel: each room) to the server (the server logs
-- it, checks the staff guards and puts the player into the right hotel copy), logs it here too and puts the area's
-- name on screen (client/zones.lua). Every step is logged as [crystal_palace] in the game's Open77 log.
--
-- Seated in the shuttle this game holds third person until the player stands up, and after every move across the map
-- it logs where it stands for a few seconds (the server watches the landing and puts a body back that sank).
local RESOURCE = GetCurrentResourceName()
local VERSION = "0.42.0"
local layout = CrystalPalace.layout

local SKY = { hour = 1, minute = 0, second = 0, preset = "24h_weather_sunny", priority = 5 }
local NUDGE_MS = 9 * 60 * 1000          -- keep an opx-style authority's "mission hold" armed (it lasts 20 min)
local CHECK_MS = 1000                   -- clock and lock check while held
local POLL_MS = 500                     -- position poll
local STATUS_MS = 60000                 -- one status line a minute while on the station
local ENGINE_RATE = 8                   -- game seconds per real second (a day in three real hours)
local WEATHER_REFRESH_MS = 60000        -- the clear sky re-applied at least this often while held

local function log(fmt, ...)
    print(("[crystal_palace] " .. fmt):format(...))
end

-- whole milliseconds of a monotonic clock (GetGameTimer where the platform has it, Open77.time.monotonic otherwise)
local function nowMs()
    local t = (type(GetGameTimer) == "function" and GetGameTimer()) or (Open77.time.monotonic() * 1000)
    return math.floor(tonumber(t) or 0)
end

local env = Open77.environment
local hold = nil          -- the sky being held: { since, minute, saved, savedAt, nudgedAt, stats }
local debug = false
local stats = { timeFixes = 0, weatherFixes = 0, opxUpdates = 0, failures = 0 }
local lastFailure = {}

local function failed(what, reason)
    stats.failures = stats.failures + 1
    local key = what .. tostring(reason)
    local now = nowMs()
    if not lastFailure[key] or now - lastFailure[key] > 30000 then
        lastFailure[key] = now
        log("sky: %s failed: %s", what, tostring(reason))
    end
end

local function hhmm(t)
    if type(t) ~= "table" then return "?" end
    return ("%02d:%02d"):format(t.hour or -1, t.minute or -1)
end

local function setWeather(why)
    local ok, appliedOrReason = env.setWeather(SKY.preset, 0, SKY.priority)
    if not ok then failed("setWeather(" .. SKY.preset .. ")", appliedOrReason) return false end
    local frozenOk, frozenReason = env.setWeatherFrozen(true)
    if not frozenOk then failed("setWeatherFrozen", frozenReason) end
    if why then
        log("sky: weather %s set (%s, applied=%s)", SKY.preset, why, tostring(appliedOrReason))
    end
    return true
end

local function setClock(minute, why)
    local ok, reason = env.setTime(SKY.hour, minute, SKY.second)
    if not ok then failed(("setTime(%02d:%02d)"):format(SKY.hour, minute), reason) return false end
    local frozenOk, frozenReason = env.setTimeFrozen(true)
    if not frozenOk then failed("setTimeFrozen", frozenReason) end
    if why then log("sky: clock set to %02d:%02d and stopped (%s)", SKY.hour, minute, why) end
    return true
end

local function take(why)
    if hold then return end
    local now = env.getTime()
    hold = { since = nowMs(), minute = SKY.minute, nudgedAt = nowMs(), weatherAt = nowMs(),
             saved = type(now) == "table" and { hour = now.hour, minute = now.minute, second = now.second } or nil,
             savedFrozen = type(now) == "table" and now.frozen or false, savedAt = nowMs() }
    log("sky: taking the space sky (%s); the game's clock was %s%s", why, hhmm(hold.saved),
        hold.savedFrozen and " (stopped)" or "")
    setClock(hold.minute, nil)
    setWeather(nil)
    local after = env.getTime()
    log("sky: held -- clock now %s frozen=%s, weather %s frozen=%s", hhmm(after), tostring(type(after) == "table" and after.frozen),
        SKY.preset, tostring(env.isWeatherFrozen()))
end

local function give(why)
    if not hold then return end
    local h = hold
    hold = nil
    env.setTimeFrozen(h.savedFrozen == true)
    env.setWeatherFrozen(false)
    if h.saved then
        -- the hour the shared clock has reached meanwhile, so whoever runs the clock finds it where it expects it
        local elapsed = (nowMs() - h.savedAt) / 1000
        local secs = (h.saved.hour * 3600 + h.saved.minute * 60 + (h.saved.second or 0))
        if not h.savedFrozen then secs = secs + elapsed * ENGINE_RATE end
        secs = math.floor(secs) % 86400
        local ok, reason = env.setTime(secs // 3600, (secs % 3600) // 60, secs % 60)
        log("sky: gave the sky back (%s) after %.0f s; clock back to %02d:%02d %s", why, (nowMs() - h.since) / 1000,
            secs // 3600, (secs % 3600) // 60, ok and "" or ("FAILED: " .. tostring(reason)))
    else
        log("sky: gave the sky back (%s)", why)
    end
end

-- once a second while held: the clock where we left it, the weather lock on; every nine minutes a five-minute nudge
local function check()
    if not hold then return end
    local now = env.getTime()
    if type(now) ~= "table" then failed("getTime", "no reading") return end
    local t = nowMs()
    if t - hold.nudgedAt >= NUDGE_MS then
        hold.nudgedAt = t
        hold.minute = (hold.minute == SKY.minute) and (SKY.minute + 55) % 60 or SKY.minute
        local hour = hold.minute == SKY.minute and SKY.hour or (SKY.hour + 23) % 24
        local ok = env.setTime(hour, hold.minute, SKY.second)
        env.setTimeFrozen(true)
        log("sky: nudge to %02d:%02d (keeps a server weather authority standing back) %s", hour, hold.minute,
            ok and "ok" or "FAILED")
        return
    end
    local wantHour = hold.minute == SKY.minute and SKY.hour or (SKY.hour + 23) % 24
    local drift = math.abs((now.hour * 60 + now.minute) - (wantHour * 60 + hold.minute))
    if drift > 720 then drift = 1440 - drift end
    if drift > 1 or now.frozen == false then
        stats.timeFixes = stats.timeFixes + 1
        local ok = env.setTime(wantHour, hold.minute, SKY.second)
        env.setTimeFrozen(true)
        log("sky: clock found at %s (frozen=%s), put back to %02d:%02d %s [fix %d]", hhmm(now), tostring(now.frozen), wantHour,
            hold.minute, ok and "" or "FAILED", stats.timeFixes)
    end
    if env.isWeatherFrozen() ~= true then
        stats.weatherFixes = stats.weatherFixes + 1
        log("sky: weather lock found off [fix %d]", stats.weatherFixes)
        setWeather("lock was off")
        hold.weatherAt = t
    elseif t - (hold.weatherAt or 0) >= WEATHER_REFRESH_MS then
        -- the engine cannot be asked which preset is showing: a server weather authority that rolls its weather
        -- without raising opx:on:weather:updated would otherwise keep its rain; the clear sky is re-applied once a
        -- minute (re-applying the preset that is already showing changes nothing on screen)
        hold.weatherAt = t
        setWeather(nil)
    end
end

-- opx_infinity's weather module raises this after it applied its own time and weather: put ours back after it
local lastAuthorityPreset = nil
AddEventHandler("opx:on:weather:updated", function(state)
    stats.opxUpdates = stats.opxUpdates + 1
    if not hold then return end
    local preset = type(state) == "table" and tostring(state.weatherPreset) or "?"
    if preset ~= lastAuthorityPreset then   -- one line per change of the server's weather, not one per sync
        log("sky: the server's weather authority now says %s; the station keeps %s (re-applied after each of its updates)",
            preset, SKY.preset)
        lastAuthorityPreset = preset
    end
    CreateThread(function()
        Wait(150)
        if hold then setWeather(nil) check() end
    end)
end)

-- ------------------------------------------------------------------ the server's messages
RegisterNetEvent("crystal_palace:sky", function(msg)
    if type(msg) ~= "table" then return end
    log("server: sky message: %s (%s)", msg.on and "on the station" or "off the station", tostring(msg.why))
    if msg.on then take("server: " .. tostring(msg.why)) end
end)

RegisterNetEvent("crystal_palace:debug", function(on)
    debug = on == true
    log("debug: sector toasts %s", debug and "on" or "off")
end)

-- The server's join spawn, step by step, for this player (config.spawn.mirrorToPlayer): the same lines the server
-- logs, so a join can be read from the game's own log.
RegisterNetEvent("crystal_palace:joinlog", function(line)
    if type(line) ~= "string" then return end
    log("server: %s", line)
end)

-- Seated in the shuttle: third person while the chair posture plays (the player's own view comes back after).
local seatedView = false
RegisterNetEvent("crystal_palace:seat", function(msg)
    if type(msg) ~= "table" then return end
    local P = Open77.perspective
    local can = type(P) == "table" and type(P.setThirdPerson) == "function"
    if msg.seated then
        if not can then log("seat: seated in %s (no third-person control in this game)", tostring(msg.seat)) return end
        local okC, ok, reason = pcall(P.setThirdPerson, true, true)
        seatedView = okC and ok == true
        log("seat: seated in %s -- third person %s", tostring(msg.seat),
            seatedView and "while seated" or ("refused: " .. tostring(okC and reason or ok)))
    elseif seatedView then
        seatedView = false
        local okC, ok, reason = false, nil, nil
        if can and type(P.clearThirdPersonOverride) == "function" then okC, ok, reason = pcall(P.clearThirdPersonOverride) end
        log("seat: stood up (%s) -- your own view again%s", tostring(msg.why),
            (okC and ok ~= false) and "" or (" (not restored: " .. tostring(reason or ok) .. ")"))
    else
        log("seat: stood up (%s)", tostring(msg.why))
    end
end)

-- After a move across the map the server watches the landing; this game logs where it stands meanwhile, so a landing
-- can be read from the game's own log (how high above or below the mark, when).
RegisterNetEvent("crystal_palace:landing", function(msg)
    if type(msg) ~= "table" or type(msg.z) ~= "number" then return end
    local mark = { x = msg.x, y = msg.y, z = msg.z }
    log("landing: at %s (%.1f %.1f %.1f) -- watching %.0f s", tostring(msg.label), mark.x, mark.y, mark.z,
        (tonumber(msg.guardMs) or 0) / 1000)
    CreateThread(function()
        local t0 = nowMs()
        for _, at in ipairs({ 250, 1000, 2000, 4000, 8000 }) do
            local waitMs = at - (nowMs() - t0)
            if waitMs > 0 then Wait(waitMs) end
            local x, y, z = Open77.character.position()
            if type(x) == "number" then
                local dx, dy = x - mark.x, y - mark.y
                log("landing: +%.2f s at %.1f %.1f %.1f -- %.1f m %s the mark, %.1f m beside it", (nowMs() - t0) / 1000, x, y,
                    z, math.abs(z - mark.z), z >= mark.z and "above" or "BELOW", math.sqrt(dx * dx + dy * dy))
            end
        end
    end)
end)

-- r42: the rocket ride (client/rocket.lua) says when its rider is in space or over the city: on (true: the space sky, wherever
-- the body is -- the ship comes out of the clouds further off than the station's radius), off (false), or nil: by the body's
-- own place again
local forced = nil
function CrystalPalace.skyHold(on, why)
    if forced == on then return end
    forced = on
    log("sky: %s (%s)", on == nil and "by where this player stands again" or on and "held for the rocket ride" or "Night City's for the rocket ride",
        tostring(why))
    if on == true then take(tostring(why)) elseif on == false then give(tostring(why)) end
end

-- ------------------------------------------------------------------ position, station, sector
local current = nil       -- current sector id or "-" (on the station, no sector) or nil (off the station)
local onStation = false
local lastStatus = 0
local posFailNoted = false

local function position()
    local x, y, z = Open77.character.position()
    if type(x) ~= "number" then
        if not posFailNoted then
            posFailNoted = true
            log("position: not available yet (%s)", tostring(y))
        end
        return nil
    end
    if posFailNoted then
        posFailNoted = false
        log("position: available again")
    end
    return { x = x, y = y, z = z }
end

local function tick()
    local pos = position()
    if not pos then return end
    local here = CrystalPalace.onStation(pos)
    if here and not onStation then
        onStation = true
        log("station: arrived (%.1f %.1f %.1f) -- build %s", pos.x, pos.y, pos.z, layout.build)
        if forced ~= false then take("arrived on the station") end
    elseif not here and onStation then
        onStation = false
        log("station: left (%.1f %.1f %.1f)", pos.x, pos.y, pos.z)
        if forced ~= true then give("left the station") end
        current = nil
    end
    if not onStation then
        if forced == nil and hold then give("off the station") end        -- r42: the ride over away from the station
        return
    end
    if forced ~= false and not hold then take("on the station") end
    local text, sector = CrystalPalace.describe(pos)
    local id = sector and sector.id or "-"
    if sector and sector.hotel and CrystalPalace.hotelRoomAt then   -- in the hotel each room counts as a place of its own
        id = id .. "#" .. tostring(CrystalPalace.hotelRoomAt(pos) or "-")
    end
    if id ~= current then
        log("sector: %s -> %s at %.1f %.1f %.1f", tostring(current or "arrival"), text, pos.x, pos.y, pos.z)
        current = id
        TriggerServerEvent("crystal_palace:sector", { id = id, x = pos.x, y = pos.y, z = pos.z })
        -- the area's name on screen (client/zones.lua)
        TriggerEvent("crystal_palace:zone", { id = id, sector = sector and sector.id or nil, name = sector and sector.name or nil,
                                              guard = sector and sector.guard or nil })
    end
    local now = nowMs()
    if now - lastStatus >= STATUS_MS then
        lastStatus = now
        local t = env.getTime()
        log("status: %s | sky %s frozen=%s weather locked=%s | fixes clock %d weather %d | server weather updates %d | failures %d",
            text, hhmm(t), tostring(type(t) == "table" and t.frozen), tostring(env.isWeatherFrozen()), stats.timeFixes,
            stats.weatherFixes, stats.opxUpdates, stats.failures)
    end
end

CreateThread(function()
    local ready = type(env) == "table" and type(env.setTime) == "function" and type(env.getTime) == "function"
    local hasPos = type(Open77.character) == "table" and type(Open77.character.position) == "function"
    log("client %s ready: build %s, station at %.0f %.0f %.0f (radius %.0f), %d sectors, environment %s, position %s",
        VERSION, layout.build, layout.center.x, layout.center.y, layout.center.z, layout.radius, #layout.sectors,
        ready and "ok" or "MISSING (no space sky possible)", hasPos and "ok" or "MISSING (no sector tracking)")
    TriggerServerEvent("crystal_palace:hello", { version = VERSION, build = layout.build })
    if not ready or not hasPos then return end
    local lastCheck = 0
    while true do
        Wait(POLL_MS)
        local ok, err = pcall(tick)
        if not ok then failed("tick", err) end
        local now = nowMs()
        if hold and now - lastCheck >= CHECK_MS then
            lastCheck = now
            local okC, errC = pcall(check)
            if not okC then failed("check", errC) end
        end
    end
end)

AddEventHandler("onClientResourceStop", function(name)
    if name == RESOURCE then give("resource stopped") end
end)
