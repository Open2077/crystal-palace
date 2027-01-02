-- The real open77_vantaos scripts -- its server and the client scripts of two players -- in one process, driven by
-- vantaos_e2e.py over lines of JSON: the pages they open are opened in a real browser there. No game: positions, the
-- camera, the prompt (open77_worldui) and the HUD are stand-ins that write down what they were asked.
-- lua5.4 vantaos_world.lua <resource dir>
local RES = arg[1]
local io, os_ = io, os
-- ------------------------------------------------------------------ JSON
local J = {}
local esc = { ['"'] = '\\"', ["\\"] = "\\\\", ["\n"] = "\\n", ["\r"] = "\\r", ["\t"] = "\\t" }
function J.encode(v)
    local t = type(v)
    if t == "nil" then return "null" elseif t == "boolean" then return tostring(v)
    elseif t == "number" then if v ~= v or v == math.huge or v == -math.huge then return "null" end
        if math.type(v) == "integer" or v % 1 == 0 then return ("%d"):format(v) end return ("%.6g"):format(v)
    elseif t == "string" then return '"' .. v:gsub('[%c"\\]', function(c) return esc[c] or ("\\u%04x"):format(c:byte()) end) .. '"'
    elseif t == "table" then
        local out = {}
        if #v > 0 or next(v) == nil then
            if next(v) == nil then return "{}" end
            for i = 1, #v do out[i] = J.encode(v[i]) end return "[" .. table.concat(out, ",") .. "]"
        end
        local ks = {} for k in pairs(v) do ks[#ks + 1] = tostring(k) end table.sort(ks)
        for _, k in ipairs(ks) do local x = v[k] if x == nil then x = v[tonumber(k)] end out[#out + 1] = J.encode(k) .. ":" .. J.encode(x) end
        return "{" .. table.concat(out, ",") .. "}"
    end
    return "null"
end
function J.decode(s)
    local i = 1
    local function ws() i = s:find("[^ \t\r\n]", i) or #s + 1 end
    local val
    local function str()
        local out = {} i = i + 1
        while true do
            local a = s:find('["\\]', i) if not a then error("bad string") end
            out[#out + 1] = s:sub(i, a - 1)
            if s:sub(a, a) == '"' then i = a + 1 return table.concat(out) end
            local c = s:sub(a + 1, a + 1)
            if c == "u" then
                local cp = tonumber(s:sub(a + 2, a + 5), 16) i = a + 6
                if cp >= 0xD800 and cp < 0xDC00 and s:sub(i, i + 1) == "\\u" then cp = 0x10000 + (cp - 0xD800) * 1024 + (tonumber(s:sub(i + 2, i + 5), 16) - 0xDC00) i = i + 6 end
                out[#out + 1] = utf8.char(cp)
            else out[#out + 1] = ({ n = "\n", t = "\t", r = "\r", b = "\b", f = "\f" })[c] or c i = a + 2 end
        end
    end
    function val()
        ws() local c = s:sub(i, i)
        if c == "{" then local o = {} i = i + 1 ws() if s:sub(i, i) == "}" then i = i + 1 return o end
            while true do ws() local k = str() ws() i = i + 1 o[k] = val() ws() local d = s:sub(i, i) i = i + 1 if d == "}" then return o end end
        elseif c == "[" then local o = {} i = i + 1 ws() if s:sub(i, i) == "]" then i = i + 1 return o end
            while true do o[#o + 1] = val() ws() local d = s:sub(i, i) i = i + 1 if d == "]" then return o end end
        elseif c == '"' then return str()
        elseif s:sub(i, i + 3) == "true" then i = i + 4 return true elseif s:sub(i, i + 4) == "false" then i = i + 5 return false
        elseif s:sub(i, i + 3) == "null" then i = i + 4 return nil end
        local a, b = s:find("^-?[%d%.eE+-]+", i) i = b + 1 local n = s:sub(a, b) return math.tointeger(tonumber(n)) or tonumber(n)
    end
    local ok, r = pcall(val) return ok and r or nil
end
local function copy(v) if type(v) ~= "table" then return v end local o = {} for k, x in pairs(v) do o[k] = copy(x) end return o end
-- ------------------------------------------------------------------ one clock, one line out
local now, tasks, seq, errors = 0, {}, 0, 0
local function out(t) io.write(J.encode(t), "\n") end
local function spawn(co, at) seq = seq + 1 tasks[#tasks + 1] = { co = co, at = at, n = seq } end
local function step(co, who)
    local ok, ms = coroutine.resume(co)
    if not ok then errors = errors + 1 out({ t = "error", who = who, text = debug.traceback(co, tostring(ms)) }) return end
    if coroutine.status(co) ~= "dead" then spawn(co, now + math.max(1, tonumber(ms) or 0)) end
end
local function run(ms)
    local till = now + ms
    while true do
        local b for i, k in ipairs(tasks) do if k.at <= till and (not b or k.at < tasks[b].at or (k.at == tasks[b].at and k.n < tasks[b].n)) then b = i end end
        if not b then break end
        local k = table.remove(tasks, b) if k.at > now then now = k.at end
        step(k.co, "task")
    end
    now = till
end
-- ------------------------------------------------------------------ the sides
local P = { [1] = { name = "PANAM", x = 0.0, y = 1.7, z = 0.0 }, [2] = { name = "JUDY", x = 0.4, y = 2.0, z = 0.0 } }
local S, C = {}, {}
local function side(who)
    local E = { handlers = {}, net = {}, commands = {}, exp = {} }
    local env = setmetatable({}, { __index = _G })
    E.env = env
    env._G = env
    env.json = J
    env.print = function(...) local p = {} for i = 1, select("#", ...) do p[i] = tostring(select(i, ...)) end out({ t = "log", who = who, text = table.concat(p, " ") }) end
    env.GetGameTimer = function() return now + 0.25 end
    env.GetCurrentResourceName = function() return "open77_vantaos" end
    env.GetUnixTime = function() return 1798840000 + now / 1000 end
    env.CreateThread = function(f) spawn(coroutine.create(f), now) end
    env.SetTimeout = function(ms, f) spawn(coroutine.create(f), now + ms) end
    env.Wait = function(ms) return coroutine.yield(ms) end
    env.AddEventHandler = function(n, f) E.handlers[n] = E.handlers[n] or {} table.insert(E.handlers[n], f) end
    env.RegisterNetEvent = function(n, f) if f then env.AddEventHandler(n, f) end E.net[n] = true end
    env.RegisterCommand = function(n, f) E.commands[n] = f end
    env.RegisterKeyMapping = function() return true end
    env.exports = function(n, f) E.exp[n] = f end
    env.TriggerEvent = function(n, ...)
        out({ t = "event", who = who, name = n, args = { ... } })
        for _, f in ipairs(E.handlers[n] or {}) do local a = table.pack(...) step(coroutine.create(function() f(table.unpack(a, 1, a.n)) end), who .. ":" .. n) end
    end
    E.fire = function(n, src, ...)
        for _, f in ipairs(E.handlers[n] or {}) do
            local a = table.pack(...)
            step(coroutine.create(function() env.source = src f(table.unpack(a, 1, a.n)) end), who .. ":" .. n)
        end
    end
    return E
end
local function load_(E, file) local f, why = loadfile(RES .. "/" .. file, "t", E.env) if not f then error(why) end f() end
-- the server
S = side("server")
local noProps = 0
S.env.Open77 = {
    players = { name = function(id) return P[id] and P[id].name end, position = function(id) local p = P[id] return p and { x = p.x, y = p.y, z = p.z } end,
        get = function(id) local p = P[id] return p and { position = { x = p.x, y = p.y, z = p.z }, heading = 0 } end,
        nearby = function(pos, r) local l = {} for id, p in pairs(P) do local d = math.sqrt((p.x - pos.x) ^ 2 + (p.y - pos.y) ^ 2 + (p.z - pos.z) ^ 2) if d <= r and C[id] then l[#l + 1] = { playerId = id, distance = d } end end return l end },
    props = { create = function() noProps = noProps + 1 return noProps end, remove = function() end },
    kvp = { get = function() return nil end, set = function() return true end, delete = function() end },
}
S.env.TriggerClientEvent = function(n, pid, ...) local a = table.pack(...) for i = 1, a.n do a[i] = copy(a[i]) end
    spawn(coroutine.create(function() if C[pid] then C[pid].fire(n, nil, table.unpack(a, 1, a.n)) end end), now + 20) return true end
-- a player's game
local pages, pgN = {}, 0
FAIL = {}                                    -- { create = n times "resource_preparing", focus = n refusals, never = true }
local function client(pid)
    local E = side("P" .. pid)
    local env = E.env
    env.TriggerServerEvent = function(n, ...) local a = table.pack(...) for i = 1, a.n do a[i] = copy(a[i]) end spawn(coroutine.create(function() S.fire(n, pid, table.unpack(a, 1, a.n)) end), now + 20) end
    local poi, cams, active = 0, {}, nil
    E.prompts = {}
    env.WebUI = { create = function(o)
        if (FAIL.create or 0) > 0 then FAIL.create = FAIL.create - 1 return nil, "resource_preparing" end
        if FAIL.deny then return nil, FAIL.deny end
        pgN = pgN + 1
        local pg = { id = pgN, pid = pid, h = {} }
        pages[pgN] = pg
        out({ t = "page_create", pid = pid, pg = pg.id, opts = o })
        function pg:on(ev, f) self.h[ev] = f end
        function pg:send(ev, p) if self.gone then error("page destroyed") end out({ t = "page_send", pid = pid, pg = self.id, ev = ev, p = p }) return true end
        function pg:setFocus(k, m) if (FAIL.focus or 0) > 0 and k then FAIL.focus = FAIL.focus - 1 return false, "focus_unavailable" end self.focus = k out({ t = "page_focus", pid = pid, pg = self.id, on = k }) return true end
        function pg:destroy() self.gone = true pages[self.id] = nil out({ t = "page_destroy", pid = pid, pg = self.id }) end
        return pg
    end }
    env.Open77 = {
        players = { localId = function() return pid end },
        character = { position = function() local p = P[pid] return p.x, p.y, p.z end, state = function() return { alive = P[pid].dead ~= true } end },
        hud = { log = function(t) out({ t = "hud", pid = pid, text = t }) end },
        screens = { interacting = function() return false end, leave = function() end, create = function() out({ t = "screen", pid = pid }) return nil, "no" end },
        camera = { create = function(o) cams[#cams + 1] = o return #cams end, activate = function(id) if P[pid].nocam then return false, "camera_unavailable" end active = id out({ t = "cam", pid = pid, on = true, at = cams[id].position, look = cams[id].lookAt }) return true end,
            deactivate = function() if active then out({ t = "cam", pid = pid, on = false }) end active = nil return true end, destroy = function() return true end,
            cameras = function() return { held = active ~= nil or P[pid].held == true, holder = P[pid].held and "another resource" or "open77_vantaos" } end },
        exports = { call = function(res, name, a)
            if res ~= "open77_worldui" then error("no " .. tostring(res)) end
            if name == "create" then poi = poi + 1 E.prompts[poi] = a local h = poi return { await = function() return { ok = true, handle = h } end }
            elseif name == "remove" then E.prompts[a] = nil end
        end },
    }
    load_(E, "shared/config.lua") load_(E, "client/desk.lua") load_(E, "client/main.lua")
    return E
end
load_(S, "shared/config.lua") load_(S, "server/doc.lua") load_(S, "server/splice.lua") load_(S, "server/main.lua")
S.fire("onResourceStart", nil, "open77_vantaos")
-- ------------------------------------------------------------------ orders
for line in io.lines() do
    local q = J.decode(line)
    local d = q["do"]
    if d == "place" then out({ t = "placed", id = S.exp.place(q.def) })
    elseif d == "join" then C[q.pid] = client(q.pid)
    elseif d == "run" then run(q.ms)
    elseif d == "page" then local pg = pages[q.pg] if pg and pg.h[q.ev] then step(coroutine.create(function() pg.h[q.ev](q.p) end), "page") end
    elseif d == "event" then C[q.pid].env.TriggerEvent(q.name, q.arg)
    elseif d == "set" then for k, v in pairs(q.p) do P[q.pid][k] = v end
    elseif d == "fail" then FAIL = q.p
    elseif d == "cmd" then C[q.pid].commands[q.name](0, {})
    elseif d == "stop" then C[q.pid].fire("onClientResourceStop", nil, "open77_vantaos")
    elseif d == "state" then
        local pr = {} for pid, c in pairs(C) do local l = {} for _, a in pairs(c.prompts) do l[#l + 1] = a.label end pr["p" .. pid] = #l > 0 and l or { "-" } end
        local n = 0 for _ in pairs(pages) do n = n + 1 end
        out({ t = "state", now = now, errors = errors, pages = n, props = noProps, prompts = pr, list = S.exp.list() })
    elseif d == "dump" then S.commands.vos_dump(0, {})
    end
    out({ t = "done" })
    io.flush()
end
