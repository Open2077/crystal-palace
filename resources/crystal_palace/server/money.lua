-- Crystal Palace (server): r37.3 -- paying for things (the Food Hall's vendors, the flights to the palace).
--
-- The palace keeps no money of its own: a purchase is taken from the player's account by the server's RP framework
-- through its server exports (config.money: opx_infinity's GetMoney / RemoveMoney / AddMoney / AddItem by default --
-- the export names and the account are config). The framework decides whether this resource may take money: opx_infinity
-- only lets the resources in its config's EXPORTS.WRITERS do it, so "crystal_palace" has to be listed there; until it
-- is, every purchase is refused with that reason and the log says how to fix it. provider = "none" (or a server without
-- the framework and freeWithoutProvider = true) serves everything for free -- said in the log at start and on every sale.
-- Every charge, refund and item given is logged with who, how much, why and the framework's answer.
local cfg = CrystalPalace.config
local mcfg = cfg.money or {}
local log = CrystalPalace.log

local M = {}
CrystalPalace.money = M

local PROVIDER = mcfg.provider or "opx_infinity"
local ACCOUNT = mcfg.account or "cash"
local FREE = PROVIDER == "none"

local function providerState()
    if FREE then return "none" end
    if type(GetResourceState) ~= "function" then return "unknown" end
    local ok, st = pcall(GetResourceState, PROVIDER)
    return ok and tostring(st) or "unknown"
end
M.providerState = providerState

--- Call one of the provider's exports and wait for its answer (a deferred export: Open77.exports.call's promise, awaited
--- in this coroutine; else the synchronous proxy). Returns ok, value-or-reason.
local function call(name, ...)
    local args = table.pack(...)
    local E = type(Open77) == "table" and Open77.exports or nil
    if type(E) == "table" and type(E.call) == "function" then
        local okC, promise, why = pcall(E.call, PROVIDER, name, table.unpack(args, 1, args.n))
        if not okC then return false, "call raised: " .. tostring(promise) end
        if promise == nil then return false, "call refused: " .. tostring(why) end
        if type(promise) == "table" and type(promise.await) == "function" then
            local okA, a, b = pcall(promise.await, promise)
            if not okA then return false, "await raised: " .. tostring(a) end
            if a == nil and b ~= nil then return false, tostring(b) end
            return true, a, b
        end
        return true, promise
    end
    if type(E) == "table" and type(E.callSync) == "function" then
        local okS, a, b = pcall(E.callSync, PROVIDER, name, table.unpack(args, 1, args.n))
        if not okS then return false, "callSync raised: " .. tostring(a) end
        return true, a, b
    end
    return false, "this server has no Open77.exports"
end
M.call = call

local function ready()
    if FREE then return true end
    local st = providerState()
    if st ~= "started" and st ~= "unknown" then
        return false, ("%s is %s"):format(PROVIDER, st)
    end
    return true
end

--- The player's balance on the account, or nil and why.
function M.balance(pid)
    if FREE then return nil, "free" end
    local okR, why = ready()
    if not okR then return nil, why end
    local ok, v, w = call(mcfg.get or "GetMoney", pid, ACCOUNT)
    if not ok then return nil, tostring(v) end
    local n = tonumber(type(v) == "table" and (v[ACCOUNT] or v.amount or v.balance) or v)
    if not n then return nil, "no balance in the answer (" .. tostring(v) .. ", " .. tostring(w) .. ")" end
    return n
end

--- Take amount from the player. true, or false and a reason the player may read (the log has the framework's).
function M.charge(pid, amount, reason)
    amount = math.floor(tonumber(amount) or 0)
    if amount <= 0 then return true end
    if FREE then
        log("money: player %d: %d for %s -- FREE (config.money.provider = none)", pid, amount, tostring(reason))
        return true
    end
    local okR, why = ready()
    if not okR then
        if mcfg.freeWithoutProvider then
            log("money: player %d: %d for %s -- free: %s (config.money.freeWithoutProvider)", pid, amount, tostring(reason), why)
            return true
        end
        log("money: player %d: %d for %s REFUSED: %s", pid, amount, tostring(reason), why)
        return false, "payments are not available right now"
    end
    local have = M.balance(pid)
    if have and have < amount then
        log("money: player %d: %d for %s refused: they have %d %s", pid, amount, tostring(reason), have, ACCOUNT)
        return false, ("not enough money (%d needed, you have %d)"):format(amount, math.floor(have))
    end
    local ok, v, w = call(mcfg.remove or "RemoveMoney", pid, ACCOUNT, amount, tostring(reason))
    if ok and v ~= false and v ~= nil then
        log("money: player %d paid %d %s for %s (%s answered %s)", pid, amount, ACCOUNT, tostring(reason), PROVIDER, tostring(v))
        return true
    end
    local detail = tostring(ok and (w or v) or v)
    log("money: player %d: %d for %s REFUSED by %s: %s%s", pid, amount, tostring(reason), PROVIDER, detail,
        (detail:lower():find("writer", 1, true) or detail:lower():find("permission", 1, true) or detail:lower():find("allowed", 1, true))
        and (" -- add \"" .. GetCurrentResourceName() .. "\" to " .. PROVIDER .. "'s EXPORTS.WRITERS (its config/server.lua)") or "")
    return false, "the payment did not go through"
end

--- Give the amount back (a purchase that could not be completed). true or false, why.
function M.refund(pid, amount, reason)
    amount = math.floor(tonumber(amount) or 0)
    if amount <= 0 or FREE then return true end
    local ok, v, w = call(mcfg.add or "AddMoney", pid, ACCOUNT, amount, tostring(reason))
    if ok and v ~= false and v ~= nil then
        log("money: player %d refunded %d %s (%s)", pid, amount, ACCOUNT, tostring(reason))
        return true
    end
    log("money: player %d: the refund of %d for %s FAILED: %s", pid, amount, tostring(reason), tostring(ok and (w or v) or v))
    return false, tostring(ok and (w or v) or v)
end

--- Give the player an item of the framework's (its inventory's id). true or false, why.
function M.give(pid, item, count, reason)
    if type(item) ~= "string" or item == "" then return true end
    if FREE and PROVIDER == "none" then return true end
    local okR, why = ready()
    if not okR then return false, why end
    local ok, v, w = call(mcfg.giveItem or "AddItem", pid, item, math.max(1, math.floor(tonumber(count) or 1)))
    if ok and v ~= false and v ~= nil then
        log("money: player %d given %s x%d (%s)", pid, item, math.max(1, math.floor(tonumber(count) or 1)), tostring(reason))
        return true
    end
    log("money: player %d: %s x%d NOT given (%s): %s", pid, item, math.max(1, math.floor(tonumber(count) or 1)), tostring(reason),
        tostring(ok and (w or v) or v))
    return false, tostring(ok and (w or v) or v)
end

function M.describe()
    if FREE then return "free (config.money.provider = none)" end
    return ("%s's %s account (%s; %s)"):format(PROVIDER, ACCOUNT, providerState(),
        mcfg.freeWithoutProvider and "free while it is not running" or "nothing sold while it is not running")
end

log("money: purchases are paid from %s", M.describe())
