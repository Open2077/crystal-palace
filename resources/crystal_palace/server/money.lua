-- Crystal Palace (server): r37.3 -- paying for things (the Food Hall's vendors, the flights to the palace).
-- r39 (0.39.0, 2026-12-03): pay with Eddies or Bank, and opx_infinity's answers read the way it gives them.
--
-- The palace keeps no money of its own: a purchase is taken from the player's account by the server's RP framework
-- through its server exports (config.money: opx_infinity's GetMoney / RemoveMoney / AddMoney / AddItem by default --
-- the export names and the accounts are config). The framework decides whether this resource may take money: opx_infinity
-- only lets the resources in its config's EXPORTS.WRITERS do it, so "crystal_palace" has to be listed there; until it
-- is, every purchase is refused with that reason and the log says how to fix it. provider = "none" (or a server without
-- the framework and freeWithoutProvider = true) serves everything for free -- said in the log at start and on every sale.
-- Every charge, refund and item given is logged with who, how much, from which account, why and the framework's answer.
--
-- r39 -- the owner (2026-12-03): "rn i cant buy food or a ticket to the crystal palace ... make sure there are options to
-- pay in eddies or bank". What stood in the way on the servers:
--   1. r37.3 waited for opx_infinity's state "started"; Open77 says "running" -- so every purchase was refused
--      "payments are not available right now" before opx_infinity was even asked (see RUNNING below);
--   2. behind that: opx_infinity's exports answer ONE table, { ok = true, value = <answer> } or { ok = false,
--      error = <code> } (its core/server/exports.lua), and r37.3 took any answer that was not false or nil for "done":
--      a refused payment would have counted as paid and a refused AddItem as handed over, and a balance was never
--      found in the table;
--   3. its money types are EDDIES (cash) and BANK (config/shared.lua MONEY.TYPES); r37.3 asked for "cash", which it
--      refuses as money.badType;
--   4. its write exports (RemoveMoney, AddMoney, AddItem) answer export.callerDenied until "crystal_palace" is in its
--      EXPORTS.WRITERS (config/server.lua).
-- Now: the player picks the account in the menu (config.money.accounts: Eddies or Bank, each with its balance shown);
-- every answer is read as the framework gives it -- opx_infinity's table, or a plain value from another framework; a
-- refusal tells the player why in words they can act on ("not enough in your bank (250 needed, you have 40)"), and the
-- log has the framework's code. At start (and every probeEveryMs until it has an answer) one harmless write probe -- a
-- RemoveMoney for a player id nobody has, refused before any money is looked at -- says whether the framework lets this
-- resource take payments: "money: opx_infinity: writes ADMITTED" or "writes REFUSED (export.callerDenied) -- add ...";
-- /cp_money (operators) asks again and prints it.
local cfg = CrystalPalace.config
local mcfg = cfg.money or {}
local log = CrystalPalace.log

local M = {}
CrystalPalace.money = M

local PROVIDER = mcfg.provider or "opx_infinity"
local FREE = PROVIDER == "none"

-- the accounts a player may pay from, in the menu's order (the first is the default). An old config's single `account`
-- is the one account.
local ACCOUNTS = {}
for _, a in ipairs(type(mcfg.accounts) == "table" and mcfg.accounts or {}) do
    if type(a) == "table" and type(a.id) == "string" and a.id ~= "" then
        ACCOUNTS[#ACCOUNTS + 1] = { id = a.id, label = tostring(a.label or a.id), short = tostring(a.short or a.label or a.id) }
    end
end
if #ACCOUNTS == 0 then
    local one = type(mcfg.account) == "string" and mcfg.account or "EDDIES"
    ACCOUNTS[1] = { id = one, label = one == "BANK" and "Bank" or "Eddies", short = one == "BANK" and "bank" or "eddies" }
end
local BY_ACCOUNT = {}
for _, a in ipairs(ACCOUNTS) do BY_ACCOUNT[a.id] = a; BY_ACCOUNT[a.id:lower()] = a end

local admission = { state = FREE and "free" or "unknown", code = nil, at = nil }   -- the write probe's last answer

-- r39: a running resource is "running" on Open77 ("started" is FiveM's word). r37.3 waited for "started": on the servers
-- every purchase was refused "payments are not available right now" while opx_infinity ran.
local RUNNING = { running = true, started = true }
M.RUNNING = RUNNING

local function providerState()
    if FREE then return "none" end
    if type(GetResourceState) ~= "function" then return "unknown" end
    local ok, st = pcall(GetResourceState, PROVIDER)
    return ok and tostring(st) or "unknown"
end
M.providerState = providerState

--- Call one of the provider's exports and wait for its answer (a deferred export: Open77.exports.call's promise, awaited
--- in this coroutine; else the synchronous proxy). Returns true and the export's own return values, or false and why the
--- call itself did not happen.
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

--- One export's answer in one shape: done (boolean), value, code. opx_infinity answers { ok = true, value = ... } or
--- { ok = false, error = <code> }; another framework's plain answer counts when it is not false or nil (its second value
--- the reason when it is). `called` false: the call itself failed and `a` says why.
local function answer(called, a, b)
    if not called then return false, nil, tostring(a) end
    if type(a) == "table" and type(a.ok) == "boolean" then
        if a.ok then return true, a.value, nil end
        return false, nil, tostring(a.error or "refused")
    end
    if a == nil or a == false then return false, nil, tostring(b or "refused") end
    return true, a, nil
end
M.answer = answer

local function ready()
    if FREE then return true end
    local st = providerState()
    if not RUNNING[st] and st ~= "unknown" then
        return false, ("%s is %s"):format(PROVIDER, st)
    end
    return true
end

--- The accounts a player may pay from: { { id, label, short }, ... } (a copy).
function M.accounts()
    local out = {}
    for i, a in ipairs(ACCOUNTS) do out[i] = { id = a.id, label = a.label, short = a.short } end
    return out
end

--- The account a purchase is paid from: the one asked for when it is one of ours (any case), else the first.
function M.account(id)
    local a = type(id) == "string" and (BY_ACCOUNT[id] or BY_ACCOUNT[id:lower()]) or nil
    return (a or ACCOUNTS[1]).id
end
local function labelOf(id) return (BY_ACCOUNT[id] or ACCOUNTS[1]).label end
local function shortOf(id) return (BY_ACCOUNT[id] or ACCOUNTS[1]).short end

--- The player's balance on an account (default: the first), or nil and why.
function M.balance(pid, account)
    if FREE then return nil, "free" end
    account = M.account(account)
    local okR, why = ready()
    if not okR then return nil, why end
    local done, v, code = answer(call(mcfg.get or "GetMoney", pid, account))
    if not done then return nil, code end
    local n = tonumber(type(v) == "table" and (v[account] or v[account:lower()] or v.amount or v.balance) or v)
    if not n then return nil, "no balance in the answer (" .. tostring(v) .. ")" end
    return n
end

--- Every account with its balance, for a menu: { { id, label, short, balance = n | nil }, ... }.
function M.balances(pid)
    local out = {}
    for i, a in ipairs(ACCOUNTS) do
        local n = M.balance(pid, a.id)
        out[i] = { id = a.id, label = a.label, short = a.short, balance = n and math.floor(n) or nil }
    end
    return out
end

-- what a player reads when the framework says no (its code in the log)
local SAY = {
    ["export.callerDenied"] = "payments are not switched on for the palace on this server yet (staff: the server log says how)",
    ["export.booting"] = "the server is still starting -- try again in a moment",
    ["error.notLoggedIn"] = "your character is not loaded yet",
    ["money.offline"] = "your character is not loaded yet",
    ["money.badType"] = "that way of paying is not available on this server",
    ["money.vetoed"] = "the payment was declined",
    ["money.badAmount"] = "that amount cannot be paid",
}
local function hint(code)
    if code == "export.callerDenied" then
        return (" -- add `%s = true` to %s's EXPORTS.WRITERS (its config/server.lua) and restart"):format(
            GetCurrentResourceName and GetCurrentResourceName() or "crystal_palace", PROVIDER)
    end
    return ""
end

--- Take amount from the player's account (default: the first). true, or false, a reason the player may read and the
--- framework's code (the log has the rest).
function M.charge(pid, amount, reason, account)
    amount = math.floor(tonumber(amount) or 0)
    account = M.account(account)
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
        log("money: player %d: %d %s for %s REFUSED: %s", pid, amount, account, tostring(reason), why)
        return false, "payments are not available right now", "provider." .. tostring(providerState())
    end
    local have = M.balance(pid, account)
    if have and have < amount then
        log("money: player %d: %d %s for %s refused: they have %d %s", pid, amount, account, tostring(reason), have, account)
        return false, ("not enough %s (%d needed, you have %d)"):format(
            account == "BANK" and "in your bank" or shortOf(account), amount, math.floor(have)), "money.insufficient"
    end
    local done, v, code = answer(call(mcfg.remove or "RemoveMoney", pid, account, amount, tostring(reason)))
    if done then
        log("money: player %d paid %d %s for %s (%s: %s left)", pid, amount, account, tostring(reason), PROVIDER, tostring(v))
        if admission.state ~= "admitted" then admission = { state = "admitted", at = GetGameTimer and GetGameTimer() or 0 } end
        return true
    end
    if code == "export.callerDenied" then
        admission = { state = "refused", code = code, at = GetGameTimer and GetGameTimer() or 0 }
    end
    log("money: player %d: %d %s for %s REFUSED by %s: %s%s", pid, amount, account, tostring(reason), PROVIDER, tostring(code),
        hint(code))
    if code == "money.insufficient" then
        local now = M.balance(pid, account)
        return false, ("not enough %s (%d needed%s)"):format(account == "BANK" and "in your bank" or shortOf(account), amount,
            now and (", you have " .. math.floor(now)) or ""), code
    end
    return false, SAY[code] or "the payment did not go through", code
end

--- The player's citizen id (the framework's GetPlayerData), so a refund still reaches them after they leave; or nil.
function M.citizenOf(pid)
    if FREE or not ready() then return nil end
    local done, v = answer(call(mcfg.playerData or "GetPlayerData", pid))
    if done and type(v) == "table" and type(v.citizenId) == "string" then return v.citizenId end
    return nil
end

--- Give the amount back to the account it was taken from (a purchase that could not be completed). true or false, why.
--- citizen (optional, M.citizenOf before): when the player is no longer there, the refund goes to their character by
--- its citizen id (opx_infinity's AddMoneyOffline).
function M.refund(pid, amount, reason, account, citizen)
    amount = math.floor(tonumber(amount) or 0)
    account = M.account(account)
    if amount <= 0 or FREE then return true end
    local done, v, code = answer(call(mcfg.add or "AddMoney", pid, account, amount, tostring(reason)))
    if done then
        log("money: player %d refunded %d %s (%s)", pid, amount, account, tostring(reason))
        return true
    end
    if citizen and (code == "error.notLoggedIn" or code == "export.badArgument" or code == "money.offline") then
        local done2, _, code2 = answer(call(mcfg.addOffline or "AddMoneyOffline", citizen, account, amount, tostring(reason)))
        if done2 then
            log("money: player %d (gone: %s) refunded %d %s to their character %s (%s)", pid, tostring(code), amount, account,
                citizen, tostring(reason))
            return true
        end
        code = tostring(code) .. ", then by citizen id: " .. tostring(code2)
    end
    log("money: player %d: the refund of %d %s for %s FAILED: %s%s", pid, amount, account, tostring(reason), tostring(code),
        hint(code))
    return false, tostring(code)
end

--- Give the player an item of the framework's (its inventory's id). true or false, why.
function M.give(pid, item, count, reason)
    if type(item) ~= "string" or item == "" then return true end
    if FREE and PROVIDER == "none" then return true end
    count = math.max(1, math.floor(tonumber(count) or 1))
    local okR, why = ready()
    if not okR then return false, why end
    local done, _, code = answer(call(mcfg.giveItem or "AddItem", pid, item, count))
    if done then
        log("money: player %d given %s x%d (%s)", pid, item, count, tostring(reason))
        return true
    end
    log("money: player %d: %s x%d NOT given (%s): %s%s", pid, item, count, tostring(reason), tostring(code), hint(code))
    return false, tostring(code)
end

--- Whether the framework lets this resource take payments, asked without touching anybody's money: a RemoveMoney for a
--- player id nobody has. opx_infinity checks its WRITERS before it looks at a single argument, so the answer is
--- export.callerDenied (not admitted) or a refusal of that id (admitted). Logged once per answer.
local PROBE_ID = -77
function M.probe(why)
    if FREE then return "free" end
    if not ready() then return admission.state end
    local done, _, code = answer(call(mcfg.remove or "RemoveMoney", PROBE_ID, ACCOUNTS[1].id, 1, "crystal_palace payment check"))
    local state
    if code == "export.callerDenied" then state = "refused"
    elseif code == "export.booting" then state = "unknown"
    elseif done then state = "admitted"                -- a framework that took it for a real player (never opx_infinity)
    elseif code and (code:find("^call ") or code:find("^await ") or code:find("no Open77.exports")) then state = "unknown"
    else state = "admitted" end
    local changed = state ~= admission.state
    admission = { state = state, code = code, at = GetGameTimer and GetGameTimer() or 0 }
    if changed or why == "command" then
        if state == "admitted" then
            log("money: %s: writes ADMITTED (the payment check answered %s): purchases are paid from %s", PROVIDER,
                tostring(code or "ok"), M.accountsLine())
        elseif state == "refused" then
            log("money: %s: writes REFUSED (%s)%s -- until then every purchase is refused, nothing is taken or handed out",
                PROVIDER, tostring(code), hint(code))
        else
            log("money: %s: the payment check had no answer yet (%s) -- asked again", PROVIDER, tostring(code))
        end
    end
    return state
end
function M.admission() return admission.state, admission.code end

function M.accountsLine()
    local parts = {}
    for _, a in ipairs(ACCOUNTS) do parts[#parts + 1] = ("%s (%s)"):format(a.label, a.id) end
    return table.concat(parts, " or ")
end

function M.describe()
    if FREE then return "free (config.money.provider = none)" end
    return ("%s's accounts: %s (%s; payments %s; %s)"):format(PROVIDER, M.accountsLine(), providerState(), admission.state,
        mcfg.freeWithoutProvider and "free while it is not running" or "nothing sold while it is not running")
end

log("money: purchases are paid from %s", M.describe())

-- /cp_money (operators): where purchases are paid from, and the payment check asked again now
if type(RegisterCommand) == "function" then
    RegisterCommand(mcfg.command or "cp_money", function(src)
        CreateThread(function()
            local st = M.probe("command")
            local line = ("money: %s; payments %s"):format(M.describe(), st)
            log("%s", line)
            if src and src > 0 and CrystalPalace.notify then CrystalPalace.notify(src, "info", line, 10000) end
        end)
    end, true)
end

-- the payment check: once the framework has started, then every probeEveryMs until it has a yes or a no
if not FREE and type(CreateThread) == "function" then
    local every = math.max(5000, math.floor(tonumber(mcfg.probeEveryMs) or 15000))
    CreateThread(function()
        for _ = 1, 40 do
            if RUNNING[providerState()] then
                local st = M.probe("start")
                if st == "admitted" or st == "refused" then return end
            end
            Wait(every)
        end
        log("money: the payment check never had an answer from %s (%s): every purchase still asks it", PROVIDER, providerState())
    end)
end
