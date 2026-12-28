-- open77_ncart (client): a rider set down in a station's hall -- where this game stands meanwhile, in its own log.
--
-- The server watches the landing (server/core.lua: a floor still streaming in can let the body drop; it is put back on
-- the mark); this game logs its height against the mark a few times, so a landing can be read from the game's own log
-- too: "[open77_ncart] landing: +1.00 s at ... -- 0.0 m above the mark, 0.4 m beside it".
local function log(fmt, ...)
    local ok, line = pcall(string.format, fmt, ...)
    print("[open77_ncart] " .. (ok and line or tostring(fmt)))
end

local function nowMs() return math.floor(tonumber(GetGameTimer()) or 0) end

local function position()
    if type(Open77) ~= "table" or type(Open77.character) ~= "table" or type(Open77.character.position) ~= "function" then
        return nil
    end
    local ok, x, y, z = pcall(Open77.character.position)
    if ok and type(x) == "table" then return x.x, x.y, x.z end
    if ok and type(x) == "number" then return x, y, z end
    return nil
end

RegisterNetEvent("open77_ncart:landing", function(msg)
    if type(msg) ~= "table" or type(msg.z) ~= "number" or type(msg.x) ~= "number" or type(msg.y) ~= "number" then return end
    local mark = { x = msg.x, y = msg.y, z = msg.z }
    log("landing: at %s (%.1f %.1f %.1f) -- watched for %.0f s", tostring(msg.label), mark.x, mark.y, mark.z,
        (tonumber(msg.guardMs) or 0) / 1000)
    CreateThread(function()
        local t0 = nowMs()
        for _, at in ipairs({ 250, 1000, 2000, 4000, 8000 }) do
            local waitMs = at - (nowMs() - t0)
            if waitMs > 0 then Wait(waitMs) end
            local x, y, z = position()
            if type(x) == "number" then
                local dx, dy = x - mark.x, y - mark.y
                log("landing: +%.2f s at %.1f %.1f %.1f -- %.1f m %s the mark, %.1f m beside it", (nowMs() - t0) / 1000, x, y,
                    z, math.abs(z - mark.z), z >= mark.z and "above" or "BELOW", math.sqrt(dx * dx + dy * dy))
            end
        end
    end)
end)
