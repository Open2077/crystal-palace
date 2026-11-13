-- A small Open77 stand-in for testing crystal_palace outside the game: a cooperative scheduler (CreateThread, Wait,
-- SetTimeout, GetGameTimer on simulated milliseconds), events, commands, and recorders. Side-specific mocks
-- (players, environment...) are installed by the test scripts.
H = { now = 0, tasks = {}, logs = {}, handlers = {}, net = {}, commands = {}, sent = {}, exportsT = {}, seq = 0 }

-- The real server's clock is fractional milliseconds (a double pushed every tick): so is this one, or an integer-only
-- format ("%d ms") that breaks on the server passes here. Monotonic: the fraction stays below 1 ms.
function GetGameTimer() return H.now + ((H.now * 7919) % 997) / 1000 end
function GetCurrentResourceName() return "crystal_palace" end
function print(...)
    local parts = {}
    for i = 1, select("#", ...) do parts[#parts + 1] = tostring(select(i, ...)) end
    local line = ("[%8.3f] %s"):format(H.now / 1000, table.concat(parts, "\t"))
    H.logs[#H.logs + 1] = line
    if H.echo then io.write(line, "\n") end
end

local function schedule(fn, at)
    H.seq = H.seq + 1
    local co = coroutine.create(fn)
    H.tasks[#H.tasks + 1] = { co = co, at = at, seq = H.seq }
    return H.seq
end
function CreateThread(fn) return schedule(fn, H.now) end
function SetTimeout(ms, fn) return schedule(fn, H.now + ms) end
function Wait(ms) return coroutine.yield(ms or 0) end

-- run every task due up to `untilMs`, in time order
function H.run(untilMs)
    while true do
        local best, bi = nil, nil
        for i, t in ipairs(H.tasks) do
            if t.at <= untilMs and (best == nil or t.at < best.at or (t.at == best.at and t.seq < best.seq)) then best, bi = t, i end
        end
        if not best then break end
        table.remove(H.tasks, bi)
        if best.at > H.now then H.now = best.at end
        local ok, ms = coroutine.resume(best.co)
        if not ok then
            H.logs[#H.logs + 1] = ("[%8.3f] TASK ERROR: %s"):format(H.now / 1000, tostring(ms))
            if H.echo then io.write("TASK ERROR: ", tostring(ms), "\n") end
            H.errors = (H.errors or 0) + 1
        elseif coroutine.status(best.co) ~= "dead" then
            H.seq = H.seq + 1
            H.tasks[#H.tasks + 1] = { co = best.co, at = H.now + (tonumber(ms) or 0), seq = H.seq }
        end
    end
    if untilMs > H.now then H.now = untilMs end
end

function AddEventHandler(name, fn)
    H.handlers[name] = H.handlers[name] or {}
    table.insert(H.handlers[name], fn)
    return #H.handlers[name]
end
function RegisterNetEvent(name, fn)
    H.net[name] = H.net[name] or {}
    table.insert(H.net[name], fn)
    return #H.net[name]
end
function RegisterCommand(name, fn, restricted) H.commands[name] = { fn = fn, restricted = restricted } end
function exports(name, fn) H.exportsT[name] = fn end
function TriggerEvent(name, ...)
    local args = table.pack(...)
    for _, fn in ipairs(H.handlers[name] or {}) do
        CreateThread(function() fn(table.unpack(args, 1, args.n)) end)
    end
    return true
end
-- deliver a network event as if it came from player `from` (server side: sets `source`)
function H.deliver(name, from, ...)
    local args = table.pack(...)
    for _, fn in ipairs(H.net[name] or {}) do
        CreateThread(function()
            source = from
            fn(table.unpack(args, 1, args.n))
        end)
    end
end
function H.command(name, from, args)
    local c = H.commands[name]
    assert(c, "no command " .. name)
    CreateThread(function()
        source = from
        c.fn(from, args or {}, "/" .. name)
    end)
end
function H.find(pattern, from)
    for i = from or 1, #H.logs do
        if H.logs[i]:find(pattern) then return i, H.logs[i] end
    end
    return nil
end
function H.count(pattern)
    local n = 0
    for _, l in ipairs(H.logs) do if l:find(pattern) then n = n + 1 end end
    return n
end
