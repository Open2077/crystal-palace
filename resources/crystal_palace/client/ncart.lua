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
--     the train passes or the leg it is on (the spur under the walkway, the train elevator), the time left;
--   * r30, the ride in the real train (the server's mode "train"): this game reckons the ride from the same timetable
--     (shared/ncart.lua: NC.rideSchedule, NC.rideAt) and puts its view in the rider's car -- a scripted camera
--     (Open77.camera) in this game's own copy of the car's interior (the city's metro car, ue_metro_train_01.ent, inside
--     the train's last car), the avatar hidden (players.local.visibility); in the train elevator its own car runs the
--     spur, the lift and the other spur; the change into the other line's train is under a fade (screen.effects). V
--     changes the view (a seat, the aisle, the front window, outside behind the car), E twice skips to the destination.
--     The answer goes back to the server (crystal_palace:ncart:view: ok, or why not -- it then rides in the hidden car);
--     a view the game loses for good is told (crystal_palace:ncart:lost).
-- Logged as "[crystal_palace] ncart: ..." in the game's Open77 log: the start line, the trains coming out and going in,
-- the prompt, the list, every ride, every failure (at most once a minute each); /cp_ncart_client prints the state.
local VERSION = "0.25.1"
local NEAR_M = 170.0              -- the trains come out this close to a station's boarding point ...
local FAR_M = 200.0               -- ... and go in beyond this
local TRAIN_R = 260.0             -- a train's props exist while its middle is this close to the player
local PROMPT_R, PROMPT_DZ = 12.0, 3.0
local SCAN_MS, STEP_MS = 500, 40
local CLOCK_WAIT_MS = 4000
local RIDE_SCALE, RIDE_MIN, RIDE_MAX = 0.5, 20.0, 110.0   -- the list's estimate (the server's config decides the ride)
local DOC = "ui/ncart.rml"
-- r30: the ride in the real train
local INTERIOR = "base\\open_world\\metro\\ue_metro\\entities\\appearances\\ue_metro_train_01.ent"
local INT_AHEAD, INT_UP = 0.92, 0.48   -- its pivot this far ahead of its middle, this far over the train's (its floor is the platform's)
local VIEWS = { "a seat", "the aisle", "the front window", "outside" }
-- the train elevator's deck under the car while it is in the bay, on the traverser and in the lift (an Arasaka floor
-- tile, its pivot at its +x +y corner, stretched to 6 x 24 m)
local LIFT_DECK = "base\\environment\\architecture\\common\\int\\int_mlt_jp_arasaka_a\\int_mlt_jp_arasaka_a_floor_a_l600.mesh"
local SKIP_MS = 4000                   -- E again within this skips to the destination
local LOST_AFTER = 3                   -- the view taken back this many times in a row and not regained: lost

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

--- unit u (0 leads) of a train whose middle is s along its line: the props' x, y, yaw (the model's nose along its local +y)
local function unitAt(lineId, s, u)
    local _, _, _, px, py, yaw = NC.unitAt(lineId, s, u)
    return px, py, yaw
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
                             what = "", eta = "", route = "", now = "", pct = 0, keys = "" } },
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
        if el >= m.at then
            if m.kind == "stop" then nowText = (r.mode == "train" and "Calling at " or "Passing ") .. m.text else nowText = m.text end
        else
            nextText = m.text
            break
        end
    end
    return nowText, nextText
end

-- ------------------------------------------------------------------ r30: the ride in the real train
local function camApi()
    local C = type(Open77) == "table" and Open77.camera or nil
    if type(C) ~= "table" or type(C.create) ~= "function" or type(C.activate) ~= "function"
        or type(C.setTransform) ~= "function" then return nil end
    return C
end

local puppetHidden = false
local function hidePuppet(hide)
    local P = type(Open77) == "table" and Open77.players or nil
    if type(P) ~= "table" or type(P.setLocalPuppetVisible) ~= "function" or hide == puppetHidden then return end
    local ok, res, why = pcall(P.setLocalPuppetVisible, not hide)
    if ok and res ~= false then
        puppetHidden = hide
    else
        log("the avatar could not be %s: %s", hide and "hidden" or "shown again", tostring(ok and why or res))
    end
end

local function fade(why, holdMs)
    local SC = type(Open77) == "table" and Open77.screen or nil
    if type(SC) ~= "table" or type(SC.transition) ~= "function" then return false end
    local ok, id, err = pcall(SC.transition, "fade", { durationMs = holdMs and 300 or 400, holdMs = holdMs or 250, fadeInMs = 450 })
    if not ok or not id then failed("the fade (" .. why .. ")", ok and err or id) return false end
    return true
end
local RELEASE_FADE_MS = 300            -- r30.1: the end of the ride: black after this long, then the view lets go (a cut)
local RELEASE_HOLD_MS = 2600           -- ... black this long while the server moves the body to the platform

--- where the view is for view n in the car at pose p: the eye and a point it looks at
local function viewOf(r, p, T)
    local h = math.rad(p.hdg)
    local fx, fy = math.cos(h), math.sin(h)                  -- ahead
    local rx, ry = math.sin(h), -math.cos(h)                 -- to the right
    local floor = p.z + 0.10
    local v = r.view or 1
    if v == 1 then                                           -- a seat on the right, looking across and a little ahead
        local ex, ey = p.x - fx * 3.0 + rx * 1.25, p.y - fy * 3.0 + ry * 1.25
        local c, sn = math.cos(math.rad(20)), math.sin(math.rad(20))
        return { x = ex, y = ey, z = floor + 1.15 }, { x = ex + (-rx * c + fx * sn) * 10, y = ey + (-ry * c + fy * sn) * 10,
                                                        z = floor + 1.0 }
    elseif v == 2 then                                       -- standing in the aisle at the back, looking along the car
        local ex, ey = p.x - fx * 7.5, p.y - fy * 7.5
        return { x = ex, y = ey, z = floor + 1.62 }, { x = ex + fx * 20, y = ey + fy * 20, z = floor + 0.6 }
    elseif v == 3 then                                       -- the front window: the train's (its first car's) nose
        local nx, ny, nh = p.x, p.y, p.hdg
        if not p.link and p.line and p.k then
            local tr = NC.trainAt(p.line, p.k, T)
            nx, ny, nh = NC.unitAt(p.line, tr.s, 0)
        end
        local nr = math.rad(nh)
        local ax, ay = math.cos(nr), math.sin(nr)
        local half = (tonumber(TR.unitLen) or 20.747) / 2.0 - 0.9
        local ex, ey = nx + ax * half, ny + ay * half
        return { x = ex, y = ey, z = floor + 2.1 }, { x = ex + ax * 30, y = ey + ay * 30, z = floor + 1.1 }
    end
    local back = (tonumber(TR.unitLen) or 20.747) / 2.0 + 13.0   -- outside, behind the rider's car
    local ex, ey = p.x - fx * back, p.y - fy * back
    return { x = ex, y = ey, z = floor + 2.5 }, { x = p.x + fx * 2.0, y = p.y + fy * 2.0, z = floor + 1.4 }
end

local function propPut(id, x, y, z, yaw)
    local ok, done, why = pcall(PR.setTransform, id, { position = { x = x, y = y, z = z }, yaw = yaw })
    if not ok or done == false then failed("moving the ride's car", ok and why or done) end
end

--- this game's own car round the rider: the interior (always), the shell of one unit while it runs alone (the train
--- elevator's legs)
local function carsAt(r, p)
    local h = math.rad(p.hdg)
    local fx, fy = math.cos(h), math.sin(h)
    local yaw = (p.hdg - 90.0) % 360
    if propsOk and not r.interior and not r.noInterior then
        local ok, id, why = pcall(PR.create, { model = INTERIOR, kind = "prop", position = { x = p.x, y = p.y, z = p.z + INT_UP },
                                               yaw = yaw, collision = false })
        if ok and id then
            r.interior = id
            log("ride #%s: the car's interior is out (%s)", tostring(r.id), tostring(id))
        else
            r.noInterior = true
            failed("making the car's interior", ok and why or id)
        end
    end
    if r.interior then propPut(r.interior, p.x + fx * INT_AHEAD, p.y + fy * INT_AHEAD, p.z + INT_UP, yaw) end
    local inLift = p.kind == "bay" or p.kind == "traverse" or p.kind == "lift"
    if inLift and propsOk then
        local rx, ry = math.sin(h), -math.cos(h)
        local dx, dy, dz = p.x + rx * 3.0 + fx * 12.0, p.y + ry * 3.0 + fy * 12.0, p.z - (r.sch.dtrain or 0.58)
        if not r.deck and not r.noDeck then
            local ok, id, why = pcall(PR.create, { model = LIFT_DECK, position = { x = dx, y = dy, z = dz }, yaw = yaw,
                                                   scale = { x = 1.0, y = 4.0, z = 1.0 }, appearance = "darkgrey_ep1",
                                                   collision = false })
            if ok and id then r.deck = id else r.noDeck = true failed("making the train elevator's deck", ok and why or id) end
        end
        if r.deck then propPut(r.deck, dx, dy, dz, yaw) end
    elseif r.deck then
        pcall(PR.remove, r.deck)
        r.deck = nil
    end
    if p.link and propsOk then
        if not r.shell then
            r.shell = {}
            for _, part in ipairs(TR.parts or {}) do
                local ok, id, why = pcall(PR.create, { model = part, position = { x = p.x, y = p.y, z = p.z }, yaw = yaw,
                                                       appearance = TR.appearance, collision = false })
                if ok and id then r.shell[#r.shell + 1] = id else failed("making the train elevator's car", ok and why or id) end
            end
            log("ride #%s: the car runs alone now (%s): %d props", tostring(r.id), p.kind, #r.shell)
        end
        for _, id in ipairs(r.shell) do propPut(id, p.x + fx * OFF, p.y + fy * OFF, p.z, yaw) end
    elseif r.shell then
        for _, id in ipairs(r.shell) do pcall(PR.remove, id) end
        r.shell = nil
        log("ride #%s: the car is in a train again", tostring(r.id))
    end
end

local function carsIn(r)
    if r.interior then pcall(PR.remove, r.interior) r.interior = nil end
    if r.deck then pcall(PR.remove, r.deck) r.deck = nil end
    if r.shell then
        for _, id in ipairs(r.shell) do pcall(PR.remove, id) end
        r.shell = nil
    end
end

local function hold(C, r)
    local st = type(C.cameras) == "function" and C.cameras() or nil
    return type(st) == "table" and st.held and st.activeCamera == r.cam
end

local function activate(C, r, blend)
    local last
    for _ = 1, 6 do
        local ok, res, why = pcall(C.activate, r.cam, { blendMs = blend or 0 })
        if ok and res then return true end
        last = tostring(ok and why or res)
        if not last:find("camera_unavailable", 1, true) then break end
        Wait(150)
    end
    return false, last
end

--- the view back to the player, this game's cars gone, the avatar seen
local function viewReport(r, final)
    local m = r.vm
    if not m or m.n == 0 then return end
    log("ride #%s: the view %s: %d frame(s), off the set place by at most %.2f m (in height %.2f m); %d jump(s) over "
        .. "0.5 m (%d right after the body moved, %d body move(s)); the largest frame step %.2f m", tostring(r.id),
        final and "over the whole ride" or ("over the last %.0f s"):format((nowMs() - m.since) / 1000), m.n, m.maxD, m.maxDz,
        m.jumps, m.jumpsAtMove, m.moves, m.maxStep)
    if not final then r.vm = { n = 0, maxD = 0, maxDz = 0, jumps = 0, jumpsAtMove = 0, moves = 0, maxStep = 0, since = nowMs(),
                               all = m.all } end
end

local function trainOff(r, why, cut)
    if not r or r.off then return end
    r.off = true
    local C = camApi()
    if C and r.cam then
        if hold(C, r) and type(C.deactivate) == "function" then
            pcall(C.deactivate, { blendMs = (not cut and (why == "arrived" or why == "skipped to the destination")) and 500 or 0 })
        end
        if type(C.destroy) == "function" then pcall(C.destroy, r.cam) end
    end
    r.cam = nil
    carsIn(r)
    hidePuppet(false)
    log("ride #%s: the view in the train let go (%s%s) after %.0f s, %d time(s) taken back, view %s", tostring(r.id),
        tostring(why), cut and ", a cut under the fade" or "", (nowMs() - r.at) / 1000, r.retaken or 0, VIEWS[r.view or 1])
    if r.vm and r.vm.all then
        local a = r.vm.all
        log("ride #%s: the view over the whole ride: %d frame(s), off the set place by at most %.2f m (in height %.2f m); "
            .. "%d jump(s) over 0.5 m (%d right after the body moved, %d body move(s)); the largest frame step %.2f m",
            tostring(r.id), a.n, a.maxD, a.maxDz, a.jumps, a.jumpsAtMove, a.moves, a.maxStep)
    end
end

--- r30.1: where the view really was (Open77.camera.view, the game's last camera) against where this game put it, and
--- the body's moves: what makes a view bob or jump shows in the log (every 10 s, and for the whole ride)
local function viewMeasure(r, C, eye, prevEye)
    if type(C.view) ~= "function" then return end
    local okV, v = pcall(C.view)
    local vp = okV and type(v) == "table" and type(v.position) == "table" and v.position or nil
    if not vp or type(vp.x) ~= "number" then return end
    if not r.vm then
        local z = { n = 0, maxD = 0, maxDz = 0, jumps = 0, jumpsAtMove = 0, moves = 0, maxStep = 0 }
        r.vm = { n = 0, maxD = 0, maxDz = 0, jumps = 0, jumpsAtMove = 0, moves = 0, maxStep = 0, since = nowMs(), all = z }
    end
    local m, a = r.vm, r.vm.all
    -- the game's camera of the last frame is the place set this frame or the one before
    local function off(e)
        if not e then return math.huge, math.huge end
        local dx, dy, dz = vp.x - e.x, vp.y - e.y, vp.z - e.z
        return math.sqrt(dx * dx + dy * dy + dz * dz), math.abs(dz)
    end
    local d1, z1 = off(eye)
    local d2, z2 = off(prevEye)
    local d, dz = math.min(d1, d2), (d1 <= d2) and z1 or z2
    local step = 0.0
    if r.viewSkip and r.viewSkip > 0 then
        r.viewSkip = r.viewSkip - 1                    -- V changed the view: these frames' step is the change itself
    elseif r.lastView then
        local dx, dy, dz2 = vp.x - r.lastView.x, vp.y - r.lastView.y, vp.z - r.lastView.z
        step = math.sqrt(dx * dx + dy * dy + dz2 * dz2)
    end
    r.lastView = { x = vp.x, y = vp.y, z = vp.z }
    local bx, by, bz = here()
    local moved = false
    if bx and r.lastBody then
        local dx, dy, dz3 = bx - r.lastBody.x, by - r.lastBody.y, bz - r.lastBody.z
        if dx * dx + dy * dy + dz3 * dz3 > 4.0 then moved = true end
    end
    if bx then r.lastBody = { x = bx, y = by, z = bz } end
    r.vframe = (r.vframe or 0) + 1                   -- frames measured in this ride (the windows' counts restart)
    if moved then r.bodyMovedAt = r.vframe end
    local atMove = r.bodyMovedAt ~= nil and r.vframe - r.bodyMovedAt <= 2
    for _, t in ipairs({ m, a }) do
        t.n = t.n + 1
        if d < math.huge then
            if d > t.maxD then t.maxD = d end
            if dz > t.maxDz then t.maxDz = dz end
            if d > 0.5 then
                t.jumps = t.jumps + 1
                if atMove then t.jumpsAtMove = t.jumpsAtMove + 1 end
            end
        end
        if step > t.maxStep then t.maxStep = step end
        if moved then t.moves = t.moves + 1 end
    end
    if nowMs() - m.since >= 10000 then viewReport(r, false) end
end

local function trainLoop(r)
    local C = camApi()
    local lastCheck, misses = 0, 0
    local joinAt = nil
    if not r.sch.same then
        for i = #r.sch.legs, 1, -1 do
            if r.sch.legs[i].kind == "line" then joinAt = r.sch.legs[i].t0 break end
        end
    end
    while S.ride == r and not r.off and not S.stopped do
        local T = clockT()
        local okP, p = pcall(NC.rideAt, r.sch, T)
        if okP and p then
            r.pose = p
            carsAt(r, p)
            local eye, aim = viewOf(r, p, T)
            local ok1, res1, why1 = pcall(C.setTransform, r.cam, eye)
            if not ok1 or res1 == false then failed("moving the view", ok1 and why1 or res1) end
            if type(C.lookAt) == "function" then
                local ok2, res2, why2 = pcall(C.lookAt, r.cam, aim)
                if not ok2 or res2 == false then failed("aiming the view", ok2 and why2 or res2) end
            end
            if joinAt and not r.joined and T >= joinAt then
                r.joined = true
                r.viewSkip = 3                             -- the change of trains: a cut under the fade, not a jump
            end
            viewMeasure(r, C, eye, r.prevEye)
            r.prevEye = eye
            if joinAt and not r.faded and T >= joinAt - 0.45 then
                r.faded = true
                fade("the change of trains")
                log("ride #%s: changing into train %s of the %s", tostring(r.id), tostring(r.sch.k2), NC.lines[NC.stations[r.to].line].name)
            end
        else
            failed("reckoning the ride", p)
        end
        if nowMs() - lastCheck >= 500 then
            lastCheck = nowMs()
            if not hold(C, r) then
                local ok, why = activate(C, r, 0)
                if ok then
                    r.retaken = (r.retaken or 0) + 1
                    misses = 0
                    log("ride #%s: the view was taken back into the car (%d)", tostring(r.id), r.retaken)
                else
                    misses = misses + 1
                    if misses >= LOST_AFTER then
                        log("ride #%s: the view is lost (%s)", tostring(r.id), tostring(why))
                        TriggerServerEvent("crystal_palace:ncart:lost", { id = r.id, why = tostring(why) })
                        trainOff(r, "lost: " .. tostring(why))
                        return
                    end
                end
            end
            if T > r.sch.T1 + 30.0 then                   -- the server's end never came: let go here
                log("ride #%s: no word from the server %.0f s after the arrival: letting go", tostring(r.id), T - r.sch.T1)
                trainOff(r, "no end from the server")
                S.ride = nil
                return
            end
        end
        Wait(CrystalPalace.frameMs or 0)
    end
end

--- the server's start of a ride in the train: true, or false and why
local function trainOn(r, msg)
    local C = camApi()
    if not C then return false, "this game has no scripted cameras (Open77.camera)" end
    if not propsOk then log("ride #%s: no props in this game: the view rides without the car's interior", tostring(r.id)) end
    local sch, why = NC.rideSchedule(msg.from, msg.to, tonumber(msg.k), tonumber(msg.Tb))
    if not sch then return false, "no ride: " .. tostring(why) end
    if math.abs((sch.T1 - sch.Tb) - (tonumber(msg.seconds) or 0)) > 0.5 then
        log("ride #%s: this game reckons %.1f s, the server %.1f s", tostring(r.id), sch.T1 - sch.Tb, tonumber(msg.seconds) or -1)
    end
    r.sch, r.view = sch, S.lastView or 1
    local T = clockT()
    local p = NC.rideAt(sch, T)
    local eye, aim = viewOf(r, p, T)
    local ok, id, err = pcall(C.create, { position = eye, lookAt = aim, fov = 72 })
    if not ok or not id then return false, "create: " .. tostring(ok and err or id) end
    r.cam = id
    carsAt(r, p)
    local okA, whyA = activate(C, r, 0)
    if not okA then
        if type(C.destroy) == "function" then pcall(C.destroy, id) end
        r.cam = nil
        carsIn(r)
        return false, "activate: " .. tostring(whyA)
    end
    hidePuppet(true)
    CreateThread(function() trainLoop(r) end)
    log("ride #%s: in train %s of the %s (%s, %d legs, %.0f s), view %s", tostring(r.id), tostring(msg.k),
        NC.lines[NC.stations[msg.from].line].name, sch.same and "the same line" or ("then train " .. tostring(sch.k2) ..
        " of the " .. NC.lines[NC.stations[msg.to].line].name), #sch.legs, sch.T1 - sch.Tb, VIEWS[r.view])
    return true
end

RegisterNetEvent("crystal_palace:ncart:ride", function(msg)
    if type(msg) ~= "table" then return end
    if msg.op == "start" then
        closePick("the ride starts")
        setPrompt(nil, 0)
        if S.ride and S.ride.mode == "train" then trainOff(S.ride, "a new start (" .. tostring(msg.mode) .. ")") end
        S.ride = { id = msg.id, from = msg.from, to = msg.to, fromName = tostring(msg.fromName), toName = tostring(msg.toName),
                   line = msg.line, toLine = msg.toLine, seconds = tonumber(msg.seconds) or 30, stops = msg.stops or {},
                   at = nowMs(), mode = msg.mode == "train" and "train" or "car" }
        local r = S.ride
        log("ride #%s: %s -> %s, %.0f s (%d marks), %s", tostring(r.id), r.fromName, r.toName, r.seconds, #r.stops,
            r.mode == "train" and "in the train" or "in the hidden car")
        local d = doc()
        if d then
            local what = NC.lines[r.line] and NC.lines[r.line].name:upper() or "NCART"
            if r.toLine and r.toLine ~= r.line and NC.lines[r.toLine] then what = what .. "  >  " .. NC.lines[r.toLine].name:upper() end
            pcall(function()
                d:merge("ncart", { mode = "ride", color = hexColor(r.line), what = what, route = r.fromName .. "  >  " .. r.toName,
                                   now = "Doors closing", eta = "", pct = 0,
                                   keys = r.mode == "train" and ("V  VIEW (%s)     E E  SKIP TO %s"):format(
                                       VIEWS[S.lastView or 1]:upper(), r.toName:upper()) or "" })
                d:show()
            end)
        end
        if r.mode == "train" then
            CreateThread(function()
                local okRun, ok, why = pcall(trainOn, r, msg)
                if not okRun then ok, why = false, "raised: " .. tostring(ok) end
                if S.ride ~= r then
                    if ok then trainOff(r, "ended before it began") end
                    return
                end
                TriggerServerEvent("crystal_palace:ncart:view", { id = r.id, ok = ok, why = ok and ("view: " .. VIEWS[r.view or 1]) or why })
                if not ok then
                    log("ride #%s: cannot ride in the train here (%s): the server takes over", tostring(r.id), tostring(why))
                    r.mode = "car"
                    if ui then pcall(function() ui:merge("ncart", { keys = "" }) end) end
                end
            end)
        end
    elseif msg.op == "end" then
        if S.ride then
            log("ride #%s over: %s", tostring(S.ride.id), tostring(msg.why))
            if S.ride.mode == "train" then trainOff(S.ride, tostring(msg.why)) end
        end
        S.ride = nil
        if ui and not S.pick then pcall(function() ui:merge("ncart", { mode = "", keys = "" }) ui:hide() end) end
    end
end)

-- r30.1: the server ends the ride in the train (arrived, skipped, the view lost): the screen goes black, the view lets go
-- of the car (a cut, under the black), the server moves the body to the platform under its own fade
RegisterNetEvent("crystal_palace:ncart:release", function(msg)
    local r = S.ride
    if type(msg) ~= "table" or not r or r.mode ~= "train" or tostring(msg.id) ~= tostring(r.id) then
        log("a stray ride end from the server (%s): dropped", type(msg) == "table" and tostring(msg.id) or type(msg))
        return
    end
    if r.off or r.releasing then return end
    r.releasing = true
    local faded = msg.place ~= false and fade("the ride's end", RELEASE_HOLD_MS)
    log("ride #%s: the server ends the ride (%s): %s", tostring(r.id), tostring(msg.why),
        faded and "black, then the view lets go" or "the view lets go")
    SetTimeout(faded and RELEASE_FADE_MS or 0, function()
        if S.ride == r or S.ride == nil then trainOff(r, tostring(msg.why), true) end
    end)
end)

RegisterNetEvent("crystal_palace:ncart:refused", function(msg)
    log("the server refused the ride: %s", tostring(type(msg) == "table" and msg.why or msg))
end)

CreateThread(function()
    while true do
        Wait(250)
        local r = S.ride
        if r and ui then
            local el = (r.mode == "train" and r.sch) and (clockT() - r.sch.Tb) or (nowMs() - r.at) / 1000
            local nowText, nextText = rideText(r, el)
            if r.skipArm and nowMs() - r.skipArm < SKIP_MS then nowText, nextText = "E again: skip to " .. r.toName, nil end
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
    local r = S.ride
    if r and r.mode == "train" and not r.off then
        if r.skipArm and nowMs() - r.skipArm < SKIP_MS then
            r.skipArm = nil
            log("ride #%s: E twice: skipping to %s", tostring(r.id), r.toName)
            TriggerServerEvent("crystal_palace:ncart:skip", { id = r.id })
        else
            r.skipArm = nowMs()
        end
        return
    end
    if S.ride or not S.promptFor then return end
    local T = clockT()
    local k, left, doors = NC.dwellingAt(S.promptFor, T)
    if not k then
        log("E at %s with no train there (the next in %d s)", S.promptFor, math.ceil(NC.nextArrival(S.promptFor, T) or 0))
        return
    end
    openPick(S.promptFor, T)
end

local function onView()
    local r = S.ride
    if not (r and r.mode == "train" and not r.off) then return end
    r.view = (r.view or 1) % #VIEWS + 1
    S.lastView = r.view
    r.viewSkip = 3                       -- the view's measure: the step to the new view (a frame or two late) is no jump
    log("ride #%s: the view: %s", tostring(r.id), VIEWS[r.view])
    if ui then pcall(function() ui:merge("ncart", { keys = ("V  VIEW (%s)     E E  SKIP TO %s"):format(VIEWS[r.view]:upper(),
        r.toName:upper()) }) end) end
end

local keyState = "no RegisterKeyMapping in this game"
if type(RegisterKeyMapping) == "function" then
    local ok, res, why = pcall(RegisterKeyMapping, "cp_ncart_use", "NCART: board / choose your stop", "E", onUse)
    keyState = (ok and res) and "E ok" or ("E refused (" .. tostring(ok and why or res) .. ")")
    local okV, resV, whyV = pcall(RegisterKeyMapping, "cp_ncart_view", "NCART: change the view in the train", "V", onView)
    keyState = keyState .. ((okV and resV) and ", V ok" or (", V refused (" .. tostring(okV and whyV or resV) .. ")"))
end

-- ------------------------------------------------------------------ the loop
function S.describe()
    local T, server = clockT()
    local n = 0
    for _ in pairs(S.trains) do n = n + 1 end
    return ("%s; %s; %d trains out; props made %d, removed %d, failed %d, moves %d; prompt %s; list %s; ride %s"):format(
        S.near and ("near " .. NC.stations[S.near].name) or "away from the stations", server and "the server's clock" or
        "this game's own clock", n, S.stats.made, S.stats.removed, S.stats.failed, S.stats.moves,
        S.promptFor or "-", S.pick and S.pick.from or "-", S.ride and (S.ride.from .. ">" .. S.ride.to .. " " .. (S.ride.mode == "train"
            and ("in the train, view " .. VIEWS[S.ride.view or 1] .. (S.ride.pose and (", " .. S.ride.pose.kind) or "")) or "in the car")) or "-")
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
            local rr = S.ride
            while rr and rr.mode == "train" and rr.sch and not rr.off and propsOk and not S.stopped do
                if nowMs() - lastStep >= STEP_MS then
                    lastStep = nowMs()
                    local T2 = clockT()
                    local okP, p = pcall(NC.rideAt, rr.sch, T2)
                    if okP and p then stepTrains(p.x, p.y, p.z, T2) end
                end
                Wait(CrystalPalace.frameMs or 0)
                rr = S.ride
            end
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
    if S.ride and S.ride.mode == "train" then trainOff(S.ride, "the resource stopped") end
    allIn("the resource stopped")
    setPrompt(nil, 0)
    closePick("the resource stopped")
    if CLK then CLK.want("ncart", false) end
end)

RegisterCommand("cp_ncart_client", function()
    if not NC or not NC.ok then log("no NCART in this build") return end
    log("%s", S.describe())
end, false)
