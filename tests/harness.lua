local io = io   -- r36: the harness's own (the scripts under test run without io, as in Open77)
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
            -- r42: "frame" (H.frameWaits' Wait(0)): until the game's next frame (H.frame)
            H.tasks[#H.tasks + 1] = { co = best.co, at = ms == "frame" and math.huge or H.now + (tonumber(ms) or 0), seq = H.seq }
        end
    end
    if untilMs > H.now then H.now = untilMs end
end

-- r42: a game drawn frame by frame: after H.frameWaits() a Wait(0) waits for the next frame, as in the game, and H.frame(ms)
-- is a frame ms long: every script waiting for it runs once, with whatever else came due in it
function H.frameWaits()
    function Wait(ms) if (tonumber(ms) or 0) <= 0 then return coroutine.yield("frame") end return coroutine.yield(ms) end
end
function H.frame(ms)
    local t = H.now + ms
    for _, k in ipairs(H.tasks) do if k.at == math.huge then k.at = t end end
    H.run(t)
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

-- r26d: what web/audio.js does, for the client tests' WebUI page stand-ins (pg.handlers filled by page:on; the stand-in's
-- send calls pg.onSend(event, payload)): audio:play is decoded in opts.decodeMs (300) the first time, kept after, then
-- answered "paused" (decoded ahead) or "playing" and "ended" after the clip's length (opts.len[file], else 3 s);
-- audio:stop answers "stopped"; a file in opts.bad answers "error" with its reason. A.hello() says the page is ready.
function H.audioPage(pg, opts)
    opts = opts or {}
    local len, bad, kept, state = opts.len or {}, opts.bad or {}, {}, {}
    local A = { plays = {}, updates = {}, stops = {} }
    local function emit(ev, payload)
        local fn = pg.handlers[ev]
        if fn then fn(payload) end
    end
    function A.hello(st) emit("audio:hello", { state = st or "running", rate = 48000 }) end
    function A.context(st) emit("audio:context", { state = st }) end
    pg.onSend = function(ev, m)
        if ev == "audio:play" then
            A.plays[#A.plays + 1] = m
            local file = (tostring(m.url):gsub("^open77://crystal_palace/", ""))
            local cached = kept[file] == true
            local ms = cached and 0 or (opts.decodeMs or 300)
            state[m.id] = "loading"
            SetTimeout(ms, function()
                if state[m.id] ~= "loading" then state[m.id] = nil return end
                if bad[file] then
                    state[m.id] = nil
                    emit("audio:state", { id = m.id, status = "error", error = bad[file] })
                    return
                end
                kept[file] = true
                local d = len[file] or 3.0
                if m.preload then
                    state[m.id] = nil
                    emit("audio:state", { id = m.id, status = "paused", duration = d, cached = cached, ms = ms, via = "open77" })
                    return
                end
                state[m.id] = "playing"
                emit("audio:state", { id = m.id, status = "playing", duration = d, cached = cached, ms = ms, via = "open77" })
                SetTimeout(math.floor(d * 1000), function()
                    if state[m.id] == "playing" then
                        state[m.id] = nil
                        emit("audio:state", { id = m.id, status = "ended", duration = d })
                    end
                end)
            end)
        elseif ev == "audio:update" then
            A.updates[#A.updates + 1] = m
        elseif ev == "audio:stop" then
            A.stops[#A.stops + 1] = m
            if state[m.id] == "playing" then
                state[m.id] = nil
                emit("audio:state", { id = m.id, status = "stopped" })
            elseif state[m.id] == "loading" then
                state[m.id] = "stopped"
            end
        end
    end
    pg.audio = A
    return A
end
