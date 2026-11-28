-- Crystal Palace (client): NCART in a player's game (r29; r29b: rides to the other lines by the train elevator).
--
-- The stations are the world's (crystal_palace_world: the platforms, the tunnels, the stairs and the booths with their
-- doors). What this game adds:
--   * the trains: each line's trains run on the timetable of shared/ncart.lua from the server's clock
--     (client/clock.lua), so every player sees the same train stand at the same platform; near a station (NEAR_M from
--     its boarding point) every train whose middle is within TRAIN_R of the player is this game's own props (two units
--     of the city's NCART train), moved every STEP_MS, gone when it runs out of range or the player leaves;
--   * the prompt: on a platform (PROMPT_R from its boarding point) a card says when the next train comes, or -- a train
--     standing there with its doors open -- "E: choose your stop";
--   * the destinations' list (ui/ncart.rml, NativeUI): every other station, this line's first in the order the train
--     reaches them, then the other lines (by the train elevator), each with its ride time; UP/DOWN and ENTER, a click,
--     or ESC to close. The choice goes to the server (crystal_palace:ncart:board), which takes the player into the car;
--     a game without NativeUI is told to use /ncart <station>;
--   * the ride: the server's crystal_palace:ncart:ride drives a strip at the top of the screen -- the route, the stop
--     the train passes or the leg it is on (the spur under the walkway, the train elevator), the time left.
-- Logged as "[crystal_palace] ncart: ..." in the game's Open77 log: the start line, the trains coming out and going in,
-- the prompt, the list, every ride, every failure (at most once a minute each); /cp_ncart_client prints the state.
local VERSION = "0.24.0"
local NEAR_M = 170.0              -- the trains come out this close to a station's boarding point ...
local FAR_M = 200.0               -- ... and go in beyond this
local TRAIN_R = 260.0             -- a train's props exist while its middle is this close to the player
local PROMPT_R, PROMPT_DZ = 12.0, 3.0
local SCAN_MS, STEP_MS = 500, 40
local CLOCK_WAIT_MS = 4000
local RIDE_SCALE, RIDE_MIN, RIDE_MAX = 0.5, 20.0, 110.0   -- the list's estimate (the server's config decides the ride)
local DOC = "ui/ncart.rml"

local NC = CrystalPalace and CrystalPalace.ncart
local LY = CrystalPalace and CrystalPalace.layout and CrystalPalace.layout.ncart
local CLK = CrystalPalace and CrystalPalace.clock
local PR = type(Open77) == "table" and Open77.props or nil
local AN = type(Open77) == "table" and Open77.anchors or nil

local function log(fmt, ...)
    local ok, line = pcall(string.format, fmt, ...)
    print("[crystal_palace] ncart: " .. (ok and line or tostring(fmt)))
end

local function nowMs()
    return math.floor(tonumber(GetGameTimer()) or 0)
end

local failNote = {}
local function failed(what, reason)
    local t = nowMs()
    if failNote[what] == nil or t - failNote[what] >= 60000 then
        failNote[what] = t
        log("%s failed: %s", what, tostring(reason))
    end
end

local propsOk = type(PR) == "table" and type(PR.create) == "function" and type(PR.setTransform) == "function"
    and type(PR.remove) == "function"
local S = { near = nil, trains = {}, stats = { made = 0, removed = 0, failed = 0, moves = 0, out = 0, gone = 0 },
            prompt = nil, promptText = nil, pick = nil, ride = nil, source = nil }
CrystalPalace.ncartClient = S

local function clockT()
    if CLK then
        local t, server = CLK.nowOrLocal()
        return t - NC.EPOCH, server
    end
    return nowMs() / 1000, false
end

local function here()
    if type(Open77) ~= "table" or type(Open77.character) ~= "table" or type(Open77.character.position) ~= "function" then
        return nil
    end
    local ok, x, y, z = pcall(Open77.character.position)
    if ok and type(x) == "table" then return x.x, x.y, x.z end
    if ok and type(x) == "number" then return x, y, z end
    return nil
end

local function hexColor(lineId)
    local ln = NC.lines[lineId]
    return ln and ln.color or "#FFFFFF"
end

-- ------------------------------------------------------------------ the trains
local TR = LY and LY.train or {}
local PITCH = (tonumber(TR.unitLen) or 20.747) + (tonumber(TR.gap) or 0.5)
local OFF = ((tonumber(TR.back) or 9.706) - (tonumber(TR.front) or 11.041)) / 2.0

--- unit u (0 leads) of a train whose middle is s along its line: x, y, yaw (the model's nose along its local +y)
local function unitAt(lineId, s, u)
    local units = tonumber(TR.units) or 2
    local sm = s + ((units - 1) / 2.0 - u) * PITCH
    local ax, ay = NC.pointAt(lineId, sm - 6.5)
    local bx, by = NC.pointAt(lineId, sm + 6.5)
    local dx, dy = bx - ax, by - ay
    local l = math.sqrt(dx * dx + dy * dy)
    if l < 1e-6 then dx, dy, l = 1, 0, 1 end
    dx, dy = dx / l, dy / l
    return (ax + bx) / 2 + dx * OFF, (ay + by) / 2 + dy * OFF, (NC.atan2d(dy, dx) - 90.0) % 360
end

local function trainOut(key, lineId, s)
    local ln = NC.lines[lineId]
    local ids = {}
    for u = 0, (tonumber(TR.units) or 2) - 1 do
        local x, y, yaw = unitAt(lineId, s, u)
        for _, part in ipairs(TR.parts or {}) do
            local ok, id, why = pcall(PR.create, { model = part, position = { x = x, y = y, z = ln.z }, yaw = yaw,
                                                   appearance = TR.appearance, collision = false })
            if ok and id then
                ids[#ids + 1] = { id = id, u = u }
                S.stats.made = S.stats.made + 1
            else
                S.stats.failed = S.stats.failed + 1
                failed("making a train of the " .. ln.name, ok and why or id)
            end
        end
    end
    S.trains[key] = { line = lineId, ids = ids }
    S.stats.out = S.stats.out + 1
    return #ids
end

local function trainIn(key)
    local t = S.trains[key]
    if not t then return end
    for _, p in ipairs(t.ids) do
        local ok, done, why = pcall(PR.remove, p.id)
        if ok and done ~= false then S.stats.removed = S.stats.removed + 1 else failed("removing a train", ok and why or done) end
    end
    S.trains[key] = nil
    S.stats.gone = S.stats.gone + 1
end

local function moveTrain(key, lineId, s)
    local t = S.trains[key]
    local z = NC.lines[lineId].z
    local cache = {}
    for _, p in ipairs(t.ids) do
        local c = cache[p.u]
        if not c then
            local x, y, yaw = unitAt(lineId, s, p.u)
            c = { x = x, y = y, yaw = yaw }
            cache[p.u] = c
        end
        local ok, done, why = pcall(PR.setTransform, p.id, { position = { x = c.x, y = c.y, z = z }, yaw = c.yaw })
        if ok and done ~= false then S.stats.moves = S.stats.moves + 1 else failed("moving a train", ok and why or done) end
    end
end

--- every train within TRAIN_R of (px, py): out, moved; the others in
local function stepTrains(px, py, pz, T)
    local want = {}
    for _, lid in ipairs(NC.order) do
        local ln = NC.lines[lid]
        if math.abs(pz - ln.plat) < 40.0 then
            for k = 1, ln.trains do
                local tr = NC.trainAt(lid, k, T)
                local x, y = NC.pointAt(lid, tr.s)
                if (x - px) ^ 2 + (y - py) ^ 2 <= TRAIN_R * TRAIN_R then
                    local key = lid .. k
                    want[key] = true
                    if S.trains[key] then
                        moveTrain(key, lid, tr.s)
                    else
                        local n = trainOut(key, lid, tr.s)
                        log("train %d of the %s comes into view (%s %s, %.0f m from the player): %d props", k, ln.name,
                            tr.state == "dwell" and "standing at" or "running to", NC.stations[tr.station].name,
                            math.sqrt((x - px) ^ 2 + (y - py) ^ 2), n)
                    end
                end
            end
        end
    end
    for key in pairs(S.trains) do
        if not want[key] then trainIn(key) end
    end
end

local function allIn(why)
    local n = 0
    for key in pairs(S.trains) do trainIn(key) n = n + 1 end
    if n > 0 then log("the trains go in (%s): %d removed", why, n) end
end

-- ------------------------------------------------------------------ the prompt
local function nearestStation(px, py, pz, within)
    local best, bd = nil, math.huge
    for id, st in pairs(NC.stations) do
        local b = st.def.board
        local d = math.sqrt((px - b.x) ^ 2 + (py - b.y) ^ 2)
        if d <= within and math.abs(pz - b.z) <= 25.0 and d < bd then best, bd = id, d end
    end
    return best, bd
end

local function promptPresentation(sid, T)
    local st = NC.stations[sid]
    local ln = NC.lines[st.line]
    local k, left, doors = NC.dwellingAt(sid, T)
    local sub, key
    if k and doors then
        sub, key = ("Doors open %d s  -  E: choose your stop"):format(math.max(0, math.floor(left - NC.doorsClose))), "E"
    elseif k then
        sub, key = "Doors closing", nil
    else
        local w = NC.nextArrival(sid, T)
        sub = ("Next train in %d s"):format(math.ceil(w or 0))
    end
    return { label = ("NCART  %s  -  %s"):format(ln.name, st.name), sublabel = sub, key = key,
             color = "#F2F6F8", accent = hexColor(st.line), background = "#07101CF0" }, k and doors
end

local function setPrompt(sid, T)
    if not AN or type(AN.create) ~= "function" then return end
    if not sid then
        if S.prompt then
            if type(AN.remove) == "function" then pcall(AN.remove, S.prompt) else pcall(AN.update, S.prompt, { visible = false }) end
            S.prompt, S.promptFor, S.promptText = nil, nil, nil
        end
        return
    end
    local pres = promptPresentation(sid, T)
    local text = pres.label .. "|" .. pres.sublabel .. "|" .. tostring(pres.key)
    if S.prompt and S.promptFor ~= sid then setPrompt(nil, T) end
    if not S.prompt then
        local b = NC.stations[sid].def.board
        local ok, h, why = pcall(AN.create, { render = "card", position = { x = b.x, y = b.y, z = b.z + 1.6 },
                                              maxDistance = PROMPT_R + 4.0, tag = "ncart-prompt", presentation = pres })
        if ok and h then
            S.prompt, S.promptFor, S.promptText = h, sid, text
            log("the prompt at %s (%s): %s", NC.stations[sid].name, sid, pres.sublabel)
        else
            failed("the prompt", ok and why or h)
        end
    elseif text ~= S.promptText then
        local ok, done, why = pcall(AN.update, S.prompt, { presentation = pres })
        if ok and done ~= false then S.promptText = text else failed("updating the prompt", ok and why or done) end
    end
end

-- ------------------------------------------------------------------ the list and the ride strip (NativeUI)
local ui, uiWhy = nil, nil
local function nativeUi()
    return type(Open77) == "table" and type(Open77.ui) == "table" and type(Open77.ui.create) == "function"
end

local function doc()
    if ui then return ui end
    if not nativeUi() then uiWhy = "no NativeUI (Open77.ui) in this game" return nil end
    local ok, d, why = pcall(Open77.ui.create, {
        document = DOC, layer = "menu", zIndex = 30, visible = false,
        models = { ncart = { mode = "", color = "#E8B04A", here = "", doors = "", late = false, rows = {}, sel = 0,
                             what = "", eta = "", route = "", now = "", pct = 0 } },
        events = { ncart = { "pick" } },
    })
    if not ok or not d then uiWhy = tostring(ok and why or d) log("the NCART screen could not be made: %s", uiWhy) return nil end
    ui = d
    pcall(function()
        ui:onEvent("error", function(name, detail)
            log("screen: %s failed: %s", tostring(name), tostring(type(detail) == "table" and detail.message or detail))
        end)
    end)
    return ui
end

local function closePick(why)
    if not S.pick then return end
    S.pick = nil
    if ui then
        pcall(function()
            ui:blur()
            if S.ride then ui:merge("ncart", { mode = "ride" }) else ui:merge("ncart", { mode = "" }) ui:hide() end
        end)
    end
    log("the destinations' list closed (%s)", why)
end

local function estimate(from, to)
    local p = NC.plan(from, to)
    if not p then return nil end
    return math.max(RIDE_MIN, math.min(RIDE_MAX, p.seconds * RIDE_SCALE)), p
end

local function rowsFor(from)
    local st = NC.stations[from]
    local rows = {}
    local function add(sid, group)
        local e, p = estimate(from, sid)
        if not e then return end
        local s2 = NC.stations[sid]
        rows[#rows + 1] = { id = sid, name = s2.name, color = hexColor(s2.line), group = group or "",
                            eta = ("%d:%02d"):format(math.floor(e / 60), math.floor(e % 60)),
                            via = p.same and "" or "via the train elevator" }
    end
    local ln = NC.lines[st.line]
    local n = #ln.stops
    for d = 1, n - 1 do
        add(ln.stops[((st.index - 1 + d) % n) + 1].id, d == 1 and (ln.name:upper() .. "  -  THIS LINE") or nil)
    end
    for _, lid in ipairs(NC.order) do
        if lid ~= st.line then
            for i, stp in ipairs(NC.lines[lid].stops) do add(stp.id, i == 1 and NC.lines[lid].name:upper() or nil) end
        end
    end
    return rows
end

local function choose(i)
    local p = S.pick
    if not p or not p.rows[i] then return end
    local row = p.rows[i]
    log("ride asked: %s (%s) -> %s (%s)", NC.stations[p.from].name, p.from, row.name, row.id)
    TriggerServerEvent("crystal_palace:ncart:board", { from = p.from, to = row.id })
    closePick("chose " .. row.id)
end

local function openPick(from, T)
    local d = doc()
    if not d then
        log("no destinations' list in this game (%s): /ncart <station> boards from %s", tostring(uiWhy), from)
        if type(Open77.notify) == "function" then pcall(Open77.notify, "NCART: type /ncart <station> to ride from here") end
        return
    end
    local rows = rowsFor(from)
    S.pick = { from = from, rows = rows, sel = 1, opened = nowMs() }
    local st = NC.stations[from]
    local ok, err = pcall(function()
        d:merge("ncart", { mode = "pick", color = hexColor(st.line), here = st.name .. "  -  " .. NC.lines[st.line].name,
                           doors = "", late = false, rows = rows, sel = 0 })
        d:show()
    end)
    if not ok then failed("showing the list", err) S.pick = nil return end
    local fok, freason = pcall(function() return d:focus() end)
    if not fok or freason == false then log("the list could not take the keyboard: %s", tostring(freason)) end
    if not S.keysHooked then
        S.keysHooked = true
        pcall(function()
            d:on("keydown", function(e)
                if not S.pick then return end
                local k = e.key
                if k == "up" then
                    S.pick.sel = math.max(1, S.pick.sel - 1)
                    d:set("ncart", "sel", S.pick.sel - 1)
                    d:scrollTo(".row.sel", "nearest", true)
                elseif k == "down" then
                    S.pick.sel = math.min(#S.pick.rows, S.pick.sel + 1)
                    d:set("ncart", "sel", S.pick.sel - 1)
                    d:scrollTo(".row.sel", "nearest", true)
                elseif k == "enter" or k == "space" then
                    choose(S.pick.sel)
                elseif k == "escape" or k == "backspace" then
                    closePick("closed by the player")
                end
            end)
            d:onModel("pick", function(i) choose((tonumber(i) or 0) + 1) end)
        end)
    end
    log("the destinations' list open at %s: %d stations", st.name, #rows)
end

-- ------------------------------------------------------------------ the ride (the server says)
local function rideText(r, el)
    local nowText, nextText = ("Leaving %s"):format(r.fromName), nil
    for _, m in ipairs(r.stops or {}) do
        if el >= m.at then nowText = m.kind == "stop" and ("Passing " .. m.text) or m.text else nextText = m.text break end
    end
    return nowText, nextText
end

RegisterNetEvent("crystal_palace:ncart:ride", function(msg)
    if type(msg) ~= "table" then return end
    if msg.op == "start" then
        closePick("the ride starts")
        setPrompt(nil, 0)
        S.ride = { id = msg.id, from = msg.from, to = msg.to, fromName = tostring(msg.fromName), toName = tostring(msg.toName),
                   line = msg.line, toLine = msg.toLine, seconds = tonumber(msg.seconds) or 30, stops = msg.stops or {},
                   at = nowMs() }
        local r = S.ride
        log("ride #%s: %s -> %s, %.0f s (%d marks)", tostring(r.id), r.fromName, r.toName, r.seconds, #r.stops)
        local d = doc()
        if d then
            local what = NC.lines[r.line] and NC.lines[r.line].name:upper() or "NCART"
            if r.toLine and r.toLine ~= r.line and NC.lines[r.toLine] then what = what .. "  >  " .. NC.lines[r.toLine].name:upper() end
            pcall(function()
                d:merge("ncart", { mode = "ride", color = hexColor(r.line), what = what, route = r.fromName .. "  >  " .. r.toName,
                                   now = "Doors closing", eta = "", pct = 0 })
                d:show()
            end)
        end
    elseif msg.op == "end" then
        if S.ride then log("ride #%s over: %s", tostring(S.ride.id), tostring(msg.why)) end
        S.ride = nil
        if ui and not S.pick then pcall(function() ui:merge("ncart", { mode = "" }) ui:hide() end) end
    end
end)

RegisterNetEvent("crystal_palace:ncart:refused", function(msg)
    log("the server refused the ride: %s", tostring(type(msg) == "table" and msg.why or msg))
end)

CreateThread(function()
    while true do
        Wait(250)
        local r = S.ride
        if r and ui then
            local el = (nowMs() - r.at) / 1000
            local nowText, nextText = rideText(r, el)
            local left = math.max(0, r.seconds - el)
            pcall(function()
                ui:merge("ncart", { now = nowText .. (nextText and ("     Next: " .. nextText) or ""), pct = math.min(100, el / r.seconds * 100),
                                    eta = ("%d:%02d"):format(math.floor(left / 60), math.floor(left % 60)) })
            end)
        end
    end
end)

-- ------------------------------------------------------------------ the key
local function onUse()
    if S.pick then choose(S.pick.sel) return end
    if S.ride or not S.promptFor then return end
    local T = clockT()
    local k, left, doors = NC.dwellingAt(S.promptFor, T)
    if not k then
        log("E at %s with no train there (the next in %d s)", S.promptFor, math.ceil(NC.nextArrival(S.promptFor, T) or 0))
        return
    end
    openPick(S.promptFor, T)
end

local keyState = "no RegisterKeyMapping in this game"
if type(RegisterKeyMapping) == "function" then
    local ok, res, why = pcall(RegisterKeyMapping, "cp_ncart_use", "NCART: board / choose your stop", "E", onUse)
    keyState = (ok and res) and "E ok" or ("E refused (" .. tostring(ok and why or res) .. ")")
end

-- ------------------------------------------------------------------ the loop
function S.describe()
    local T, server = clockT()
    local n = 0
    for _ in pairs(S.trains) do n = n + 1 end
    return ("%s; %s; %d trains out; props made %d, removed %d, failed %d, moves %d; prompt %s; list %s; ride %s"):format(
        S.near and ("near " .. NC.stations[S.near].name) or "away from the stations", server and "the server's clock" or
        "this game's own clock", n, S.stats.made, S.stats.removed, S.stats.failed, S.stats.moves,
        S.promptFor or "-", S.pick and S.pick.from or "-", S.ride and (S.ride.from .. ">" .. S.ride.to) or "-")
end

if not NC or not NC.ok then
    log("%s: this build's layout has no NCART", VERSION)
else
    local n = 0
    for _ in pairs(NC.stations) do n = n + 1 end
    log("%s: %d lines, %d stations; trains %s; the list %s; the prompt %s; key %s", VERSION, #NC.order, n,
        propsOk and "as this game's props" or "NOT shown (no Open77.props)", nativeUi() and "NativeUI" or "not available",
        (AN and type(AN.create) == "function") and "card" or "not available", keyState)
    CreateThread(function()
        local waitedFrom, lastStep = nil, 0
        while not S.stopped do
            local px, py, pz = here()
            local sid, d = nil, math.huge
            if px then sid, d = nearestStation(px, py, pz, FAR_M) end
            local T, server = clockT()
            if sid and d <= NEAR_M and not S.near then
                if CLK then CLK.want("ncart", true) end
                if CLK and not CLK.synced() then
                    waitedFrom = waitedFrom or nowMs()
                    if nowMs() - waitedFrom >= CLOCK_WAIT_MS then
                        log("the server has not answered for its clock in %d ms: the trains run on this game's own",
                            nowMs() - waitedFrom)
                        S.near = sid
                        waitedFrom = nil
                    end
                else
                    S.near = sid
                    waitedFrom = nil
                end
                if S.near then
                    S.source = server and "the server's clock" or "this game's own clock"
                    log("near %s (%s, %.0f m): the trains come out on %s", NC.stations[sid].name, sid, d, S.source)
                end
            elseif S.near and (not sid or d > FAR_M) then
                log("away from the stations: the trains go in")
                allIn("the player left the stations")
                S.near = nil
                setPrompt(nil, T)
                closePick("the player walked away")
                if CLK then CLK.want("ncart", false) end
            elseif S.near and sid then
                S.near = sid
            end
            -- the prompt: on the platform, this close to its boarding point
            local onPlat = nil
            if S.near and px then
                local b = NC.stations[S.near].def.board
                if math.sqrt((px - b.x) ^ 2 + (py - b.y) ^ 2) <= PROMPT_R and math.abs(pz - b.z) <= PROMPT_DZ then onPlat = S.near end
            end
            if not S.ride then setPrompt(onPlat, T) else setPrompt(nil, T) end
            if S.pick and S.pick.from ~= onPlat then closePick("the player left the platform") end
            if S.pick and ui then
                local k, left, doors = NC.dwellingAt(S.pick.from, T)
                local txt = k and (doors and ("Doors close in %d s"):format(math.floor(left - NC.doorsClose)) or "Doors closing")
                    or ("No train: the next in %d s"):format(math.ceil(NC.nextArrival(S.pick.from, T) or 0))
                pcall(function() ui:merge("ncart", { doors = txt, late = not (k and doors) }) end)
            end
            if S.near and propsOk then
                local t0 = nowMs()
                while S.near and nowMs() - t0 < SCAN_MS do
                    if nowMs() - lastStep >= STEP_MS then
                        lastStep = nowMs()
                        local T2, srv = clockT()
                        local src = srv and "the server's clock" or "this game's own clock"
                        if src ~= S.source then log("the trains now run on %s", src) S.source = src end
                        local qx, qy, qz = here()
                        if qx then stepTrains(qx, qy, qz, T2) end
                    end
                    Wait(CrystalPalace.frameMs or 0)
                end
            else
                Wait(SCAN_MS)
            end
        end
    end)
end

AddEventHandler("onResourceStop", function(name)
    if name ~= GetCurrentResourceName() then return end
    S.stopped = true
    allIn("the resource stopped")
    setPrompt(nil, 0)
    closePick("the resource stopped")
    if CLK then CLK.want("ncart", false) end
end)

RegisterCommand("cp_ncart_client", function()
    if not NC or not NC.ok then log("no NCART in this build") return end
    log("%s", S.describe())
end, false)
