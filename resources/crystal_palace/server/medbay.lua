-- Crystal Palace (server): the Medbay patches up whoever walks in (r20, 0.13.0).
--
-- The Medbay (sector MB, ring L past the Food Hall) is a working one: a player who has stood in it for
-- config.medbay.afterMs gets their health filled to their maximum (Open77.players.restoreHealth -- it never revives a
-- dead player), at most once every config.medbay.everyMs, and is told so. Watched every checkMs from the server's own
-- positions (a game that never reports its sector is patched up all the same). Everything is logged as
-- "[crystal_palace] medbay: ...": each patch-up with its outcome and the reason of any refusal, a summary every
-- logEveryMs when anything happened. Operators: /cp_medbay [status | on | off].
local cfg = CrystalPalace.config
local mcfg = cfg.medbay or {}
local log, notify, fmtPos = CrystalPalace.log, CrystalPalace.notify, CrystalPalace.fmtPos

local enabled = mcfg.enabled ~= false
local SECTOR = mcfg.sector or "MB"
local AFTER_MS = tonumber(mcfg.afterMs) or 3000
local EVERY_MS = tonumber(mcfg.everyMs) or 60000
local CHECK_MS = tonumber(mcfg.checkMs) or 1000
local LOG_EVERY_MS = tonumber(mcfg.logEveryMs) or 60000
local MESSAGE = mcfg.message or "Medbay: you are patched up."

local since = {}        -- playerId -> GetGameTimer() when they were first seen in the Medbay this visit
local healedAt = {}     -- playerId -> GetGameTimer() of their last patch-up
local stats = { visits = 0, healed = 0, refused = 0, waited = 0 }
local lastReasons = {}

local function patch(pid, pos, now)
    local ok, done, reason = pcall(Open77.players.restoreHealth, pid)
    if ok and done then
        healedAt[pid] = now
        stats.healed = stats.healed + 1
        log("medbay: player %d at %s patched up (health filled)", pid, fmtPos(pos))
        notify(pid, "success", MESSAGE, 4500)
        return true
    end
    local why = ok and tostring(reason or "refused") or ("error: " .. tostring(done))
    stats.refused = stats.refused + 1
    lastReasons[why] = (lastReasons[why] or 0) + 1
    healedAt[pid] = now          -- not again before everyMs: a refusal would only repeat
    log("medbay: player %d at %s NOT patched up: %s", pid, fmtPos(pos), why)
    return false
end

-- one pass over the server's positions: who is in the Medbay, for how long, who is due
local function tick(now, positions)
    local inside = {}
    for id, pos in pairs(positions or {}) do
        local pid = tonumber(id)
        if pid and CrystalPalace.onStation(pos) then
            local _, sector = CrystalPalace.describe(pos)
            if sector and sector.id == SECTOR then
                inside[pid] = true
                if not since[pid] then
                    since[pid] = now
                    stats.visits = stats.visits + 1
                    log("medbay: player %d came in at %s", pid, fmtPos(pos))
                elseif now - since[pid] >= AFTER_MS then
                    if not healedAt[pid] or now - healedAt[pid] >= EVERY_MS then
                        patch(pid, pos, now)
                    end
                end
            end
        end
    end
    for pid in pairs(since) do
        if not inside[pid] then
            since[pid] = nil
            log("medbay: player %d left", pid)
        end
    end
    return inside
end
CrystalPalace.medbayTick = tick     -- for the tests

CreateThread(function()
    Wait(1000)
    log("medbay: %s -- sector %s, patched up after %.1f s inside, at most once every %.0f s",
        enabled and "on" or "off", SECTOR, AFTER_MS / 1000, EVERY_MS / 1000)
    local lastLog = GetGameTimer()
    while true do
        Wait(CHECK_MS)
        local now = GetGameTimer()
        if enabled then tick(now, Open77.players.positions()) end
        if now - lastLog >= LOG_EVERY_MS then
            lastLog = now
            if stats.visits + stats.healed + stats.refused > 0 then
                local reasons = {}
                for why, n in pairs(lastReasons) do reasons[#reasons + 1] = ("%s x%d"):format(why, n) end
                table.sort(reasons)
                log("medbay: last minute: %d visit(s), %d patched up, %d refused%s", stats.visits, stats.healed, stats.refused,
                    #reasons > 0 and (" (" .. table.concat(reasons, ", ") .. ")") or "")
                stats.visits, stats.healed, stats.refused = 0, 0, 0
                lastReasons = {}
            end
        end
    end
end)

AddEventHandler("playerDropped", function()
    local pid = tonumber(source)
    if pid then since[pid], healedAt[pid] = nil, nil end
end)

RegisterCommand(mcfg.command or "cp_medbay", function(src, args)
    src = tonumber(src) or 0
    local sub = (args and args[1] or "status"):lower()
    if sub == "on" or sub == "off" then
        enabled = sub == "on"
        log("medbay: turned %s by %s", sub, src == 0 and "the console" or ("player " .. tostring(src)))
    end
    local n = 0
    for _ in pairs(since) do n = n + 1 end
    local text = ("Medbay %s: %d inside now; patched up after %.1f s, once every %.0f s"):format(
        enabled and "on" or "off", n, AFTER_MS / 1000, EVERY_MS / 1000)
    log("medbay: status: %s", text)
    if src ~= 0 then notify(src, "info", text, 6000) end
end, true)
