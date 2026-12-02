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
--   * r31, the ride made smooth: this game moves the rider's body itself, every frame the car moves (Open77.travel.
--     teleport), the view is a camera ON the body (attached: it never parts from it), and the car's props are put where the
--     game draws the body (the drawn move measured from the view); the moves, the view against the car and the frames are
--     measured in the game's log every 10 s and over the ride. A game that cannot move its body leaves it to the server
--     (crystal_palace:ncart:body), as in r30.1. The train elevator no longer turns the car (it ran through the shaft's walls):
--     the car comes out facing the way it went in and runs back down the other spur tail first (the view turns with it).
-- Logged as "[crystal_palace] ncart: ..." in the game's Open77 log: the start line, the trains coming out and going in,
-- the prompt, the list, every ride, every failure (at most once a minute each); /cp_ncart_client prints the state.
local VERSION = "0.31.0"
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
local function FX() return CrystalPalace and CrystalPalace.ncartFx end   -- r31: client/ncart_fx.lua (doors, boards, sounds)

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

local function fxCall(name, ...)
    local fx = FX()
    if fx and type(fx[name]) == "function" then
        local ok, a, b, c, d = pcall(fx[name], ...)
        if ok then return a, b, c, d end
        failed("the platform effects (" .. name .. ")", a)
    end
    return nil
end

local propsOk = type(PR) == "table" and type(PR.create) == "function" and type(PR.setTransform) == "function"
    and type(PR.remove) == "function"
local S = { near = nil, trains = {}, stats = { made = 0, removed = 0, failed = 0, moves = 0, out = 0, gone = 0, reused = 0,
            parked = 0 }, prompt = nil, promptText = nil, pick = nil, ride = nil, source = nil, pool = {} }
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

--- unit u (0 leads) of train k (r32: its track) whose middle is s along its line: the props' x, y, yaw (the model's nose
--- along its local +y)
local function unitAt(lineId, s, u, k)
    local _, _, _, px, py, yaw = NC.unitAt(lineId, s, u, k)
    return px, py, yaw
end

local moveTrain
-- r35: a train's props are made once and kept: a train that goes out of view is parked far out in space (POOL_PARK m
-- east of where it was) and the next train to come into view takes them back -- no new entities while riding (each new
-- one is a load and a spawn for the game: a hitch at 5 frames a second). Kept for at most POOL_MAX trains; all removed
-- when the player leaves the stations.
local POOL_MAX, POOL_PARK = 4, 3000.0

local function trainOut(key, lineId, s, k)
    local ln = NC.lines[lineId]
    local set = table.remove(S.pool)
    if set then                                          -- r35: a parked train's props, back in view
        S.trains[key] = { line = lineId, ids = set.ids, k = k }
        moveTrain(key, lineId, s)
        S.stats.reused = S.stats.reused + 1
        S.stats.out = S.stats.out + 1
        return #set.ids, true
    end
    local ids = {}
    for u = 0, (tonumber(TR.units) or 2) - 1 do
        local x, y, yaw = unitAt(lineId, s, u, k)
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
    local x0, y0 = unitAt(lineId, s, 0, k)
    S.trains[key] = { line = lineId, ids = ids, k = k, x = x0, y = y0, z = ln.z }
    S.stats.out = S.stats.out + 1
    return #ids, false
end

local function removeIds(ids)
    for _, p in ipairs(ids) do
        local ok, done, why = pcall(PR.remove, p.id)
        if ok and done ~= false then S.stats.removed = S.stats.removed + 1 else failed("removing a train", ok and why or done) end
    end
end

--- a train out of view: parked for the next one (r35), or removed (forget: the pool is full, or everything goes)
local function trainIn(key, forget)
    local t = S.trains[key]
    if not t then return end
    if not forget and #S.pool < POOL_MAX and #t.ids > 0 then
        for _, p in ipairs(t.ids) do
            pcall(PR.setTransform, p.id, { position = { x = (t.x or 0.0) + POOL_PARK, y = t.y or 0.0, z = t.z or 0.0 }, yaw = 0.0 })
        end
        S.pool[#S.pool + 1] = { ids = t.ids }
        S.stats.parked = S.stats.parked + 1
    else
        removeIds(t.ids)
    end
    S.trains[key] = nil
    S.stats.gone = S.stats.gone + 1
end

--- every parked train's props removed (the player left the stations, the resource stops)
local function poolIn()
    local n = #S.pool
    for _, set in ipairs(S.pool) do removeIds(set.ids) end
    S.pool = {}
    return n
end

moveTrain = function(key, lineId, s)
    local t = S.trains[key]
    local z = NC.lines[lineId].z
    local cache = {}
    for _, p in ipairs(t.ids) do
        local c = cache[p.u]
        if not c then
            local x, y, yaw = unitAt(lineId, s, p.u, t.k)
            c = { x = x, y = y, yaw = yaw }
            cache[p.u] = c
        end
        local ok, done, why = pcall(PR.setTransform, p.id, { position = { x = c.x, y = c.y, z = z }, yaw = c.yaw })
        if ok and done ~= false then S.stats.moves = S.stats.moves + 1 else failed("moving a train", ok and why or done) end
    end
    local c0 = cache[0]
    if not c0 then for _, c in pairs(cache) do c0 = c break end end
    if c0 then t.x, t.y, t.z = c0.x, c0.y, z end
end

--- every train within TRAIN_R of (px, py): out, moved; the others in
local function stepTrains(px, py, pz, T)
    local want = {}
    for _, lid in ipairs(NC.order) do
        local ln = NC.lines[lid]
        if math.abs(pz - ln.plat) < 40.0 then
            for k = 1, ln.trains do
                local tr = NC.trainAt(lid, k, T)
                local x, y = NC.pointAt(lid, tr.s, k)
                if (x - px) ^ 2 + (y - py) ^ 2 <= TRAIN_R * TRAIN_R then
                    local key = lid .. k
                    want[key] = true
                    if S.trains[key] then
                        moveTrain(key, lid, tr.s)
                    else
                        local n, reused = trainOut(key, lid, tr.s, k)
                        log("train %d (track %s) of the %s comes into view (%s %s, %.0f m from the player): %d props%s", k,
                            tr.track or "A", ln.name, tr.state == "dwell" and "standing at" or "running to",
                            NC.stations[tr.station].name, math.sqrt((x - px) ^ 2 + (y - py) ^ 2), n,
                            reused and " (a parked train's, none made)" or "")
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
    for key in pairs(S.trains) do trainIn(key, true) n = n + 1 end
    local parked = poolIn()
    if n + parked > 0 then log("the trains go in (%s): %d removed, %d parked removed", why, n, parked) end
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

--- r31: the train standing at a station and its doors -- on the server's word (client/ncart_fx.lua) when it has spoken,
--- else from the timetable on the clock: k, the seconds before it leaves, whether its doors are open
local function doorsAt(sid, T)
    local fx = FX()
    if fx and type(fx.doorsAt) == "function" then
        local ok, k, state, L = pcall(fx.doorsAt, sid, T)
        if ok then
            if not k or not state then return nil, nil, nil end
            return k, (L or T) - T, state == "open"
        end
    end
    return NC.dwellingAt(sid, T)
end

local function promptPresentation(sid, T)
    local st = NC.stations[sid]
    local ln = NC.lines[st.line]
    local k, left, doors = doorsAt(sid, T)
    local far = k and ln.double and k ~= 1                  -- r32: the far track's train (B), across from the platform's
    local sub, key
    if k and doors then
        sub, key = ("%sDoors open %d s  -  E: %s"):format(far and "Far track  -  " or "",
            math.max(0, math.floor(left - NC.doorsClose)), far and "this line's stops" or "choose your stop"), "E"
    elseif k then
        sub, key = far and "Far track  -  doors closing" or "Doors closing", nil
    else
        local w, bk = NC.nextArrival(sid, T)
        sub = ("Next train in %d s%s"):format(math.ceil(w or 0), (ln.double and bk and bk ~= 1) and "  (far track)" or "")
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
    if not S.pick.chosen then fxCall("ui", "close") end          -- r31: the game's own NCART menu sound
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

local function rowsFor(from, k)
    local st = NC.stations[from]
    local rows = {}
    -- r32: the far track's train (B) stays on its line: another line's stops are the near track's train's (A)
    local far = NC.lines[st.line].double and k ~= nil and k ~= 1
    local function add(sid, group)
        local e, p = estimate(from, sid)
        if not e then return end
        local s2 = NC.stations[sid]
        rows[#rows + 1] = { id = sid, name = s2.name, color = hexColor(s2.line), group = group or "",
                            eta = ("%d:%02d"):format(math.floor(e / 60), math.floor(e % 60)),
                            via = p.same and "" or (far and "near track's train only" or "via the train elevator") }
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
    fxCall("ui", "select")                                      -- r31: the game's own NCART menu sounds
    p.chosen = true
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
    local k = doorsAt(from, T)
    local rows = rowsFor(from, k)
    S.pick = { from = from, rows = rows, sel = 1, opened = nowMs(), k = k }
    local st = NC.stations[from]
    local ok, err = pcall(function()
        d:merge("ncart", { mode = "pick", color = hexColor(st.line), here = st.name .. "  -  " .. NC.lines[st.line].name,
                           doors = "", late = false, rows = rows, sel = 0 })
        d:show()
    end)
    if not ok then failed("showing the list", err) S.pick = nil return end
    local fok, freason = pcall(function() return d:focus() end)
    if not fok or freason == false then log("the list could not take the keyboard: %s", tostring(freason)) end
    fxCall("ui", "open")
    if not S.keysHooked then
        S.keysHooked = true
        pcall(function()
            d:on("keydown", function(e)
                if not S.pick then return end
                local k = e.key
                if k == "up" then
                    fxCall("ui", "browse")
                    S.pick.sel = math.max(1, S.pick.sel - 1)
                    d:set("ncart", "sel", S.pick.sel - 1)
                    d:scrollTo(".row.sel", "nearest", true)
                elseif k == "down" then
                    fxCall("ui", "browse")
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
    log("the destinations' list open at %s: %d stations (train %s, track %s)", st.name, #rows, tostring(k),
        k and NC.trackName(st.line, k) or "-")
end

-- ------------------------------------------------------------------ the ride (the server says)
local function rideText(r, el)
    local nowText, nextText = ("Leaving %s"):format(r.fromName), nil
    local cur = nil
    for _, m in ipairs(r.stops or {}) do
        if el >= m.at then
            cur = m
            if m.kind == "stop" then nowText = (r.mode == "train" and "Calling at " or "Passing ") .. m.text
            elseif m.kind == "pass" then nowText = "Passing " .. m.text           -- r36: the car alone, no stop there
            else nowText = m.text end
        else
            nextText = (m.kind == "pass" and "passing " or "") .. m.text
            -- r36: at the signal onto the other line: how long it stands there
            if cur and cur.kind == "hold" then nowText = ("%s (%d s)"):format(nowText, math.max(0, math.ceil(m.at - el))) end
            break
        end
    end
    return nowText, nextText
end

-- ------------------------------------------------------------------ r30: the ride in the real train
-- r31 (the owner: "make the train ride silky smooth and stop the train floor from vibrating", "when i go up the elevator
-- it seems to be very glitched"). r30.1's log told why: the view stayed where the body was (the server moved the body
-- every 2 s; between two moves the game's camera, a child of that frozen body, did not follow the car: off its set place
-- by up to 40 m, in the lift 60 m) and the car's props were put one frame ahead of the view (the game takes a scripted
-- camera's place a frame after it is set, a prop's at once): at 20 fps and 20 m/s the floor jumped a metre against the
-- view and back. Now this game moves the rider's body itself, every frame the car moves (Open77.travel.teleport: the
-- feet on the floor under the car's middle, turned with the car), and the view rides ON the body (a scripted camera
-- attached to it: the game places it from the body's own pose every frame, so body and view never part); the car's
-- interior, the link car, the train elevator's deck and the trains are put where the game DRAWS the body this frame --
-- the move it drew is measured (Open77.camera.view against the moves) and the props follow that. The new entities a
-- moving body holds back (the link car, the deck, the train to change into) are made at the start. A game that cannot
-- move its body (no Open77.travel, refused) says so and the server moves it as in r30.1 (crystal_palace:ncart:body), the
-- view placed in the world and the props put a frame behind it (as the game shows them).
local HOP_UP = 0.01                    -- the body's feet this far over the floor under the car (as the server's moves)
local REQ_KEEP, FRAMES_KEEP = 24, 10   -- the body's moves and the frames remembered
local NEAR_TRAIN_M = 450.0             -- a train this close to the car moves every frame, a farther one every ...
local FAR_TRAIN_FRAMES = 10            -- ... this many frames
local START_WAIT_MS = 1500             -- the start: the body on the car's floor (this long at most) before the view goes in
local PROPS_WAIT_MS = 1500             -- ... and the car's interior drawn (this long at most) before the body moves
local LAG_SAMPLES = 24                 -- the drawn move: decided again every this many measured frames ...
local LAG_SHARE = 0.75                 -- ... by the share of them that agree
local TM_EVERY_MS = 10000              -- the ride's measures said every 10 s
local GLITCH_M, GLITCH_MAX = 1.0, 6    -- r34: a frame whose view is this far off the car is told (this many a ride)
local FX_EVERY_MS = 100                -- the platforms the car passes: their doors and boards this often

local function camApi()
    local C = type(Open77) == "table" and Open77.camera or nil
    if type(C) ~= "table" or type(C.create) ~= "function" or type(C.activate) ~= "function"
        or type(C.setTransform) ~= "function" then return nil end
    return C
end

local function travelApi()
    local TV = type(Open77) == "table" and Open77.travel or nil
    if type(TV) ~= "table" or type(TV.teleport) ~= "function" then return nil end
    return TV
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

--- r31: the mouse does not turn the body (the view turns with the body)
local function holdTurn(r, on)
    local P = type(Open77) == "table" and Open77.players or nil
    if type(P) ~= "table" or type(P.freezeRotation) ~= "function" then
        if on then log("ride #%s: no Open77.players.freezeRotation in this game: the mouse may turn the view", tostring(r.id)) end
        return
    end
    if not on and not r.turnHeld then return end
    local ok, res, why = pcall(P.freezeRotation, on)
    if ok and res ~= false then
        r.turnHeld = on
    elseif on then
        log("ride #%s: the mouse could not be kept from turning the body: %s", tostring(r.id), tostring(ok and why or res))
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

local function wrap180(a) return ((a + 180.0) % 360.0) - 180.0 end
local function d3(a, b) return math.sqrt((a.x - b.x) ^ 2 + (a.y - b.y) ^ 2 + (a.z - b.z) ^ 2) end

--- r31: the body's place for the car at pose p: its feet on the floor under the car's middle, turned with the car (the
--- game's yaw: 0 faces +y, counter-clockwise)
local function bodyOf(r, p)
    return p.x, p.y, p.z - (r.sch.dtrain or 0.58) + HOP_UP, (p.hdg - 90.0) % 360.0
end

--- a point of the body's own frame (x right, y ahead, z up from its feet) in the world, the body at bx, by, bz turned yaw
local function onBody(bx, by, bz, yaw, o)
    local t = math.rad(yaw)
    local c, s = math.cos(t), math.sin(t)
    return { x = bx + c * o.x - s * o.y, y = by + s * o.x + c * o.y, z = bz + o.z }
end

--- view n in the car's own frame (the body's): its eye (x right, y ahead, z up from the body's feet) and its turn
--- (yaw: counter-clockwise, pitch: up) -- a seat, the aisle, the front window, outside behind the car
local function viewLocal(r, p, T)
    local up = (r.sch.dtrain or 0.58) + 0.10 - HOP_UP          -- the car's floor over the body's feet
    local v = r.view or 1
    local off, rot
    if v == 1 and r.seat then                                -- r31: the rider's own seat (the server's), looking across
        local SE = NC.seatsOf()
        local side = r.seat.side >= 0 and 1 or -1
        off = { x = side * SE.x, y = SE.y0 + r.seat.j * SE.dy, z = up + 1.15 }
        rot = { yaw = side * SE.yaw, pitch = -0.86, roll = 0.0 }
    elseif v == 1 then                                       -- a seat on the right, looking across and a little ahead
        off, rot = { x = 1.25, y = -3.0, z = up + 1.15 }, { yaw = 70.0, pitch = -0.86, roll = 0.0 }
    elseif v == 2 then                                       -- standing in the aisle at the back, looking along the car
        off, rot = { x = 0.0, y = -7.5, z = up + 1.62 }, { yaw = 0.0, pitch = -2.92, roll = 0.0 }
    elseif v == 3 then                                       -- the front window: the nose of the car p (r34: viewCar puts
        local half = (tonumber(TR.unitLen) or 20.747) / 2.0 - 0.9   -- the body in the train's first car for this view)
        off, rot = { x = 0.0, y = half, z = up + 2.1 }, { yaw = 0.0, pitch = -1.91, roll = 0.0 }
    else                                                     -- outside, behind the rider's car
        local back = (tonumber(TR.unitLen) or 20.747) / 2.0 + 13.0
        off, rot = { x = 0.0, y = -back, z = up + 2.5 }, { yaw = 0.0, pitch = -2.48, roll = 0.0 }
    end
    if p.back then                                           -- the car runs tail first: the view turns with its way
        off.x, off.y, rot.yaw = -off.x, -off.y, wrap180(rot.yaw + 180.0)
    end
    return off, rot
end

--- r34: the car the view is in: the front window (view 3) in a train is its first car's -- the body goes there, so that
--- the view's place on the body never changes while the train runs (r31 put the body in the rider's car and moved the view
--- on it every frame, towards the first car's nose: on the curves the game took that move a frame late -- up to a metre
--- off the car, 9 frames in 10 s on the Penthouse Line, the owner's "still shaking around ... on low fps"). Every other
--- view: the rider's car p.
local function viewCar(r, p, T)
    if (r.view or 1) ~= 3 or p.link or not p.line or not p.k or (r.sch and r.sch.unit or 0) == 0 then return p end
    local tr = NC.trainAt(p.line, p.k, T)
    if not tr then return p end
    local nx, ny, nh = NC.unitAt(p.line, tr.s, 0, p.k)
    local q = {}
    for k, v in pairs(p) do q[k] = v end
    q.x, q.y, q.hdg, q.unit = nx, ny, nh, 0
    return q
end

local tablePut                                                 -- r31: the lift table (below)
local function propPut(id, x, y, z, yaw)
    local ok, done, why = pcall(PR.setTransform, id, { position = { x = x, y = y, z = z }, yaw = yaw })
    if not ok or done == false then failed("moving the ride's car", ok and why or done) end
end

local function propMake(o, what)
    local ok, id, why = pcall(PR.create, o)
    if ok and id then return id end
    failed("making " .. what, ok and why or id)
    return nil
end

--- r31: the lift table at pose tp (a car's: its middle, its floor under it, its heading): the deck (6 x 24 m, 0.62 m
--- under the floor) and the track on it (the city's trough, 24 m, flattened to 0.61 m, its top the floor)
local TABLE_TRACK = "base\\environment\\architecture\\common\\railtrack\\railtrack_a_trough_single_w600_l1500_h300_straight_a.mesh"
tablePut = function(r, tp, where)
    local h = math.rad(tp.hdg)
    local fx, fy = math.cos(h), math.sin(h)
    local rx, ry = math.sin(h), -math.cos(h)
    local yaw = (tp.hdg - 90.0) % 360
    local fz = tp.z - (r.sch.dtrain or 0.58)                         -- the floor (the track's top)
    local dx, dy, dz = tp.x + rx * 3.0 + fx * 12.0, tp.y + ry * 3.0 + fy * 12.0, fz - 0.62
    local tx, ty, tz = tp.x + fx * 12.0, tp.y + fy * 12.0, fz - 0.305
    if not r.deck and not r.noDeck then
        r.deck = propMake({ model = LIFT_DECK, position = { x = dx, y = dy, z = dz }, yaw = yaw, scale = { x = 1.0, y = 4.0, z = 1.0 },
                            appearance = "darkgrey_ep1", collision = false }, "the lift table's deck")
        if not r.deck then r.noDeck = true end
    end
    if not r.track and not r.noTrack then
        r.track = propMake({ model = TABLE_TRACK, position = { x = tx, y = ty, z = tz }, yaw = yaw, scale = { x = 1.0, y = 1.6, z = 0.2 },
                             collision = false }, "the lift table's track")
        if not r.track then r.noTrack = true end
    end
    if r.deck then propPut(r.deck, dx, dy, dz, yaw) end
    if r.track then propPut(r.track, tx, ty, tz, yaw) end
    if where ~= r.tableWhere then
        r.tableWhere = where
        log("ride #%s: the lift table %s (x %.2f, y %.2f, its track's top at z %.2f)", tostring(r.id), where, tp.x, tp.y, fz)
    end
end

--- r31: the train elevator's deck and the link car's shell where they are when unused: 8 m under the floor below the car
local function parkAt(p)
    return p.x, p.y, p.z - 8.0
end

--- this game's own car round the rider: the interior (always), the train elevator's deck (the bay, the traverser, the
--- lift), the shell of one unit while it runs alone (the train elevator's legs). r31: made at the start (carsMake) and
--- parked out of sight when unused (a body moved every frame holds new entities back); made here only if missing
local function carsAt(r, p)
    local h = math.rad(p.hdg)
    local fx, fy = math.cos(h), math.sin(h)
    local yaw = (p.hdg - 90.0) % 360
    if propsOk and not r.interior and not r.noInterior then
        r.interior = propMake({ model = INTERIOR, kind = "prop", position = { x = p.x, y = p.y, z = p.z + INT_UP }, yaw = yaw,
                                collision = false }, "the car's interior")
        if r.interior then log("ride #%s: the car's interior is out (%s)", tostring(r.id), tostring(r.interior))
        else r.noInterior = true end
    end
    if r.interior then propPut(r.interior, p.x + fx * INT_AHEAD, p.y + fy * INT_AHEAD, p.z + INT_UP, yaw) end
    if not propsOk then return end
    -- r31: the lift table -- its deck and its own track (the bays have none fixed: "the ncart track gets moved with the
    -- train"): waiting in the bay the car comes into, under the car in the bay, on the traverser and in the lift, and
    -- left in the bay it arrives at
    if not r.sch.same and r.tableLegs then
        local tp = p
        if p.leg < r.tableLegs[1] then tp = r.tableA elseif p.leg > r.tableLegs[2] then tp = r.tableB end
        if tp then tablePut(r, tp, tp == p and "under the car" or (tp == r.tableA and "waiting in the bay" or "left in the bay")) end
    end
    if p.link then
        if not r.shell then
            r.shell = {}
            for _, part in ipairs(TR.parts or {}) do
                local id = propMake({ model = part, position = { x = p.x, y = p.y, z = p.z }, yaw = yaw, appearance = TR.appearance,
                                      collision = false }, "the train elevator's car")
                if id then r.shell[#r.shell + 1] = id end
            end
        end
        if not r.shellOut then
            r.shellOut = true
            log("ride #%s: the car runs alone now (%s): %d props", tostring(r.id), p.kind, #r.shell)
        end
        for _, id in ipairs(r.shell) do propPut(id, p.x + fx * OFF, p.y + fy * OFF, p.z, yaw) end
    elseif r.shellOut then
        r.shellOut = false
        local x, y, z = parkAt(p)
        for _, id in ipairs(r.shell) do propPut(id, x, y, z, yaw) end
        log("ride #%s: the car is in a train again", tostring(r.id))
    end
end

--- r31: the ride's own props made at the start, before the body moves: the interior where the car is, the lift table
--- (its deck and track, waiting in the bay) and the link car's shell parked out of sight (train elevator rides)
local function carsMake(r, p)
    if not propsOk then return end
    if not r.sch.same and not r.tableLegs then
        local iA, iB
        for i, g in ipairs(r.sch.legs) do
            if g.kind == "bay" or g.kind == "traverse" or g.kind == "lift" then iA = iA or i iB = i end
        end
        if iA then
            r.tableLegs = { iA, iB }
            r.tableA = NC.rideAt(r.sch, r.sch.legs[iA].t0 + 0.001)
            r.tableB = NC.rideAt(r.sch, r.sch.legs[iB].t1 - 0.001)
            log("ride #%s: the lift table waits in the %s bay (z %.2f) and stays in the %s bay (z %.2f): legs %d..%d",
                tostring(r.id), NC.lines[NC.stations[r.sch.from].line].name, r.tableA.floorZ or -1,
                NC.lines[NC.stations[r.sch.to].line].name, r.tableB.floorZ or -1, iA, iB)
        end
    end
    carsAt(r, p)
    if r.sch.same then return end
    local x, y, z = parkAt(p)
    local yaw = (p.hdg - 90.0) % 360
    if not r.shell then
        r.shell = {}
        for _, part in ipairs(TR.parts or {}) do
            local id = propMake({ model = part, position = { x = x, y = y, z = z }, yaw = yaw, appearance = TR.appearance,
                                  collision = false }, "the train elevator's car")
            if id then r.shell[#r.shell + 1] = id end
        end
    end
end

local function carsIn(r)
    if r.interior then pcall(PR.remove, r.interior) r.interior = nil end
    if r.deck then pcall(PR.remove, r.deck) r.deck = nil end
    if r.track then pcall(PR.remove, r.track) r.track = nil end
    if r.shell then
        for _, id in ipairs(r.shell) do pcall(PR.remove, id) end
        r.shell = nil
    end
    r.shellOut, r.deckOut = false, false
end

--- r31: has the game drawn these props yet (Open77.props.list: rendered or failed)? true, false, or nil (no way to tell)
local function propsDrawn(ids)
    if type(PR.list) ~= "function" then return nil end
    local ok, list = pcall(PR.list)
    if not ok or type(list) ~= "table" then return nil end
    local want, n = {}, 0
    for _, id in ipairs(ids) do want[tostring(id)] = true n = n + 1 end
    if n == 0 then return true end
    for _, e in ipairs(list) do
        if type(e) == "table" and want[tostring(e.id)] and (e.rendered or e.failed) then want[tostring(e.id)] = nil n = n - 1 end
    end
    return n == 0
end

--- r31: the trains while riding: every train of a line near the car's level within TRAIN_R of it (the ride's own two
--- always: the boarded one and the one changed into), moved to the drawn time Tr -- every frame within NEAR_TRAIN_M,
--- every FAR_TRAIN_FRAMES frames beyond
local function rideTrains(r, Tr, cx, cy, cz)
    r.trainFrame = (r.trainFrame or 0) + 1
    local want = {}
    for _, lid in ipairs(NC.order) do
        local ln = NC.lines[lid]
        if math.abs(cz - ln.plat) < 60.0 or r.lines[lid] then
            for k = 1, ln.trains do
                local key = lid .. k
                local tr = NC.trainAt(lid, k, Tr)
                local x, y = NC.pointAt(lid, tr.s, k)
                local d2 = (x - cx) ^ 2 + (y - cy) ^ 2
                if r.own[key] or d2 <= TRAIN_R * TRAIN_R then
                    want[key] = true
                    if S.trains[key] then
                        if r.own[key] or d2 <= NEAR_TRAIN_M * NEAR_TRAIN_M or r.trainFrame % FAR_TRAIN_FRAMES == 0 then
                            moveTrain(key, lid, tr.s)
                        end
                    else
                        local n, reused = trainOut(key, lid, tr.s, k)
                        log("ride #%s: train %d of the %s comes into view (%.0f m from the car): %d props%s", tostring(r.id), k,
                            ln.name, math.sqrt(d2), n, reused and " (a parked train's, none made)" or "")
                    end
                end
            end
        end
    end
    for key in pairs(S.trains) do
        if not want[key] then trainIn(key) end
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

--- r30.1: the view's measure while the server moves the body (r31: the fallback)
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

-- ---- r31: the ride's measures (the game's log every 10 s and over the whole ride)
local function tmNew()
    return { n = 0, moves = 0, stills = 0, refused = 0, lag = { [0] = 0, [1] = 0, [2] = 0 }, unmatched = 0, offMax = 0.0,
             offSum = 0.0, offN = 0, over = 0, stepMax = 0.0, slow = 0, frameMax = 0, since = nowMs(),
             snaps = 0, paceOff = 0.0, unevenP = 0.0, unevenR = 0.0, uN = 0, stepSum = 0.0, stepN = 0 }     -- r35: the pacing
end

local function tmAdd(r, fn)
    fn(r.tm)
    fn(r.tmAll)
end

local function tmReport(r, final)
    local m = final and r.tmAll or r.tm
    if not m or m.n == 0 then return end
    local head = final and "over the whole ride" or ("over the last %.0f s"):format((nowMs() - m.since) / 1000)
    if r.body == "client" or m.moves > 0 then
        log("ride #%s: the body %s: %d frame(s), moved with the car in %d, standing in %d, %d move(s) refused; the drawn view "
            .. "against the car: at most %.2f m off (on average %.2f m, %d frame(s) over 0.25 m); the move the game drew: the same "
            .. "frame's %d, the one before %d, two before %d, not told %d (in use: %s); the largest frame step of the view %.2f m; "
            .. "frames over 100 ms: %d (the longest %d ms)", tostring(r.id), head, m.n, m.moves, m.stills, m.refused, m.offMax,
            m.offN > 0 and m.offSum / m.offN or 0.0, m.over, m.lag[0], m.lag[1], m.lag[2], m.unmatched,
            r.lagL == 0 and "the same frame's" or (r.lagL == 1 and "the one before" or "two before"), m.stepMax, m.slow, m.frameMax)
    end
    if m.stepN > 0 then                                        -- r35: the paced time's effect
        log("ride #%s: the car's steps %s: %.2f m a frame on average, %.2f m from one frame's to the next (the clock's would "
            .. "be %.2f m apart); the paced time at most %.0f ms off the clock, %d jump(s) back to it", tostring(r.id), head,
            m.stepSum / m.stepN, m.uN > 0 and m.unevenP / m.uN or 0.0, m.uN > 0 and m.unevenR / m.uN or 0.0, m.paceOff * 1000,
            m.snaps)
    end
    if not final then r.tm = tmNew() end
end

--- r31: which move did the game draw last frame? The view it drew (Open77.camera.view) against where each recent move put
--- the body (and the eye on it): the same frame's (L 0), the one before (1), two before (2). The car's props are put by
--- the move L frames back. Also how far the drawn view was from where this game drew the car (the floor's shake).
local function measureClient(r, C, fms)
    local fr = r.frames
    if #fr < 4 or type(C.view) ~= "function" then return end
    local okV, v = pcall(C.view)
    local vp = okV and type(v) == "table" and type(v.position) == "table" and v.position or nil
    if not vp or type(vp.x) ~= "number" then return end
    local last = fr[#fr]
    local step = r.lastVp and d3(vp, r.lastVp) or 0.0
    if r.lastVp and (r.viewSkip or 0) == 0 then tmAdd(r, function(m) if step > m.stepMax then m.stepMax = step end end) end
    r.lastVp = { x = vp.x, y = vp.y, z = vp.z }
    if (r.viewSkip or 0) > 0 then
        r.viewSkip = r.viewSkip - 1
        return
    end
    -- the floor's shake: the drawn view against the eye on the move the props were put by
    local qd = r.reqOf[last.drawn]
    if qd and last.off then
        local off = d3(vp, onBody(qd.x, qd.y, qd.z, qd.yaw, last.off))
        tmAdd(r, function(m)
            m.offN, m.offSum = m.offN + 1, m.offSum + off
            if off > m.offMax then m.offMax = off end
            if off > 0.25 then m.over = m.over + 1 end
        end)
        -- r34: a frame whose view was a metre or more off the car: what the ride was doing then (6 a ride at most)
        if off >= GLITCH_M and (r.glitches or 0) < GLITCH_MAX then
            r.glitches = (r.glitches or 0) + 1
            local p = qd.p or {}
            log("ride #%s: a frame %.2f m off the car (%d of at most %d said): %.1f s into the ride, leg %s (%s), view %s, "
                .. "this frame %d ms, the view's step %.2f m; the view at %.2f %.2f %.2f, the body asked at %.2f %.2f %.2f "
                .. "turned %.1f", tostring(r.id), off, r.glitches, GLITCH_MAX, (qd.T or 0) - (r.sch.Tb or 0), tostring(p.leg),
                tostring(p.kind), VIEWS[r.view or 1], fms or -1, step, vp.x, vp.y, vp.z, qd.x, qd.y, qd.z, qd.yaw)
        end
    end
    -- the drawn move
    local best, bestL, second = math.huge, nil, math.huge
    for L = 0, 2 do
        local f = fr[#fr - L]
        local q = f and r.reqOf[f.n]
        if q and f.off then
            local d = d3(vp, onBody(q.x, q.y, q.z, q.yaw, f.off))
            if d < best then second, best, bestL = best, d, L elseif d < second then second = d end
        end
    end
    if bestL and best < 0.3 and second - best > 0.25 then
        tmAdd(r, function(m) m.lag[bestL] = m.lag[bestL] + 1 end)
        r.lagCount[bestL] = (r.lagCount[bestL] or 0) + 1
        r.lagN = r.lagN + 1
        if r.lagN >= LAG_SAMPLES then
            local top, topN = nil, 0
            for L = 0, 2 do if (r.lagCount[L] or 0) > topN then top, topN = L, r.lagCount[L] end end
            if top and topN >= LAG_SHARE * r.lagN and top ~= r.lagL then
                log("ride #%s: the game draws the body's move %s (%d of %d frames): the car's props follow that move now",
                    tostring(r.id), top == 0 and "of the same frame" or (top == 1 and "of the frame before" or "of two frames before"),
                    topN, r.lagN)
                r.lagL = top
            end
            r.lagCount, r.lagN = {}, 0
        end
    else
        tmAdd(r, function(m) m.unmatched = m.unmatched + 1 end)
    end
end

--- r31: the body to where the car is this frame (when the car moves: a standing car's body stays put, so the game can
--- bring new entities in). true when moved (or standing), false when the move was refused. r34: pv, the car the view is
--- in (viewCar: the body's place); p, the rider's car (its props follow the move)
local function bodyStep(r, TV, p, pv, T, force)
    local bx, by, bz, yaw = bodyOf(r, pv or p)
    local q = r.req[#r.req]
    local move = force or not q or (bx - q.x) ^ 2 + (by - q.y) ^ 2 + (bz - q.z) ^ 2 > 1e-6 or math.abs(wrap180(yaw - q.yaw)) > 0.02
    if not move then
        tmAdd(r, function(m) m.stills = m.stills + 1 end)
        return true
    end
    local ok, res, why = pcall(TV.teleport, bx, by, bz, yaw)
    if not ok or res == false then
        r.tpFails = (r.tpFails or 0) + 1
        tmAdd(r, function(m) m.refused = m.refused + 1 end)
        failed("moving the body with the car", ok and why or res)
        r.tpWhy = tostring(ok and why or res)
        return false
    end
    r.tpFails = 0
    r.reqN = r.reqN + 1
    local e = { n = r.reqN, T = T, p = p, x = bx, y = by, z = bz, yaw = yaw }
    r.req[#r.req + 1] = e
    r.reqOf[e.n] = e
    if #r.req > REQ_KEEP then
        r.reqOf[r.req[1].n] = nil
        table.remove(r.req, 1)
    end
    tmAdd(r, function(m) m.moves = m.moves + 1 end)
    return true
end

--- r31: the camera to where the view is now -- on the body (client: an offset and a turn on it, set when they change) or in
--- the world (server: the eye on the car's body pose this frame, turned with the car)
local function camStep(r, C, p, off, rot)
    if r.body == "client" then
        local o, q = r.camOff, r.camRot
        if o and q and math.abs(o.x - off.x) < 0.001 and math.abs(o.y - off.y) < 0.001 and math.abs(o.z - off.z) < 0.001
            and math.abs(wrap180(q.yaw - rot.yaw)) < 0.01 and math.abs(q.pitch - rot.pitch) < 0.01 then return false end
        local ok, res, why = pcall(C.setTransform, r.cam, { position = off, rotation = rot })
        if not ok or res == false then failed("placing the view on the body", ok and why or res) end
        r.camOff, r.camRot = off, rot
        return true
    end
    local bx, by, bz, yaw = bodyOf(r, p)
    local eye = onBody(bx, by, bz, yaw, off)
    local ok, res, why = pcall(C.setTransform, r.cam, eye, { yaw = wrap180(yaw + rot.yaw), pitch = rot.pitch, roll = 0.0 })
    if not ok or res == false then failed("moving the view", ok and why or res) end
    r.camOff, r.camRot = off, rot
    r.eye = eye
    return true
end

--- r31: the server moves the body from now on (this game's moves refused, or the server's word): the view into the world
local function bodyToServer(r, C, why, told)
    if r.body ~= "client" then return end
    r.body = "server"
    if type(C.detachFrom) == "function" then pcall(C.detachFrom, r.cam) end
    r.camOff, r.camRot = nil, nil
    holdTurn(r, false)
    log("ride #%s: the server moves the body from now on (%s)%s", tostring(r.id), tostring(why), told and "" or "; the server is told")
    if not told then TriggerServerEvent("crystal_palace:ncart:body", { id = r.id, mode = "server", why = tostring(why):sub(1, 160) }) end
end

--- the view back to the player, this game's cars gone, the avatar seen
local function trainOff(r, why, cut)
    if not r or r.off then return end
    r.off = true
    r.stopBody = true
    local C = camApi()
    if C and r.cam then
        if hold(C, r) and type(C.deactivate) == "function" then
            pcall(C.deactivate, { blendMs = (not cut and (why == "arrived" or why == "skipped to the destination")) and 500 or 0 })
        end
        if type(C.destroy) == "function" then pcall(C.destroy, r.cam) end
    end
    r.cam = nil
    fxCall("rideEnd", r, why)                                   -- r31: the car's sounds and screens off
    carsIn(r)
    holdTurn(r, false)
    hidePuppet(false)
    log("ride #%s: the view in the train let go (%s%s) after %.0f s, %d time(s) taken back, view %s, the body moved by %s",
        tostring(r.id), tostring(why), cut and ", a cut under the fade" or "", (nowMs() - r.at) / 1000, r.retaken or 0,
        VIEWS[r.view or 1], r.body == "client" and "this game" or "the server")
    tmReport(r, true)
    if r.vm and r.vm.all then
        local a = r.vm.all
        log("ride #%s: the view over the whole ride: %d frame(s), off the set place by at most %.2f m (in height %.2f m); "
            .. "%d jump(s) over 0.5 m (%d right after the body moved, %d body move(s)); the largest frame step %.2f m",
            tostring(r.id), a.n, a.maxD, a.maxDz, a.jumps, a.jumpsAtMove, a.moves, a.maxStep)
    end
end

--- r35: the ride's time, paced (the owner, 2026-12-01: "still isnt looking right at lower fps it is like stuttering"). The
--- game ran 4 to 12 frames a second in the palace and its frames took 80 to 400 ms by turns: the car put where the
--- clock says each frame jumped 2 m, then 8 m, then 2 m -- a stutter on top of the low rate. The paced time moves on by
--- the frames' smoothed length (the last ~5 frames') and is pulled toward the clock by a share of the gap each frame --
--- PACE_GAIN when it is small, up to PACE_GAIN_HI as it nears PACE_KNEE (a sudden drop in frame rate is caught up in a
--- few frames, never with a jump) -- so each frame's step is about the same. Beyond PACE_MAX off the clock (a long
--- hitch: the game minimised, a load) it jumps to the clock, counted. The view, the car, the trains and the body all take
--- it; the server's watch allows 40 m (0.8 s is 13 m at the trains' speed).
local PACE_GAIN, PACE_GAIN_HI, PACE_KNEE, PACE_MAX, PACE_EMA, PACE_DT_MAX = 0.12, 0.35, 0.4, 0.8, 0.2, 0.5
local function paceT(r, Tc)
    local now = nowMs()
    if not r.paceT then r.paceT, r.paceAt = Tc, now return Tc end
    local dt = (now - r.paceAt) / 1000.0
    r.paceAt = now
    if dt <= 0.0 then return r.paceT end
    dt = math.min(dt, PACE_DT_MAX)
    r.paceDt = r.paceDt and (r.paceDt + PACE_EMA * (dt - r.paceDt)) or dt
    local T = r.paceT + r.paceDt
    local gap = Tc - T
    T = T + (PACE_GAIN + (PACE_GAIN_HI - PACE_GAIN) * math.min(1.0, math.abs(gap) / PACE_KNEE)) * gap
    if math.abs(Tc - T) > PACE_MAX then
        T = Tc
        tmAdd(r, function(m) m.snaps = m.snaps + 1 end)
    end
    if T < r.paceT then T = r.paceT end                        -- never back
    r.paceT = T
    return T
end

--- one frame of the ride: the body, the view, the car's props and the trains
local function rideFrame(r, C, TV)
    local Tc = clockT()
    local T = paceT(r, Tc)                                      -- r35: the paced time
    local okP, p = pcall(NC.rideAt, r.sch, T)
    if not okP or not p then failed("reckoning the ride", p) return end
    r.pose = p
    local fms = nowMs() - (r.frameAt or nowMs())
    r.frameAt = nowMs()
    -- r35: how even the car's steps are, paced and as the clock would have put it (a cut -- a step over 15 m -- left out)
    local okR, pr = pcall(NC.rideAt, r.sch, Tc)
    local sp, sr = r.lastP and d3(p, r.lastP) or nil, (okR and pr and r.lastPr) and d3(pr, r.lastPr) or nil
    r.lastP, r.lastPr = p, okR and pr or nil
    tmAdd(r, function(m)
        m.n = m.n + 1
        if fms > m.frameMax then m.frameMax = fms end
        if fms > 100 then m.slow = m.slow + 1 end
        local off = math.abs(Tc - T)
        if off > m.paceOff then m.paceOff = off end
        if sp and sr and sp < 15.0 and sr < 15.0 then
            if m.lastSp then
                m.unevenP, m.unevenR, m.uN = m.unevenP + math.abs(sp - m.lastSp), m.unevenR + math.abs(sr - m.lastSr), m.uN + 1
            end
            m.lastSp, m.lastSr = sp, sr
            m.stepSum, m.stepN = m.stepSum + sp, m.stepN + 1
        end
    end)
    local pv = viewCar(r, p, T)                                 -- r34: the car the view is in (the body's place)
    local off, rot = viewLocal(r, pv, T)
    fxCall("rideFrame", r, p, T)                                -- r31: the ride's sounds, the car's screens
    if not r.fxAt or nowMs() - r.fxAt >= FX_EVERY_MS then       -- r31: the platforms the car passes (their doors, boards)
        r.fxAt = nowMs()
        fxCall("step", p.x, p.y, p.z, T, true, r.own)
    end
    if r.body == "client" then
        measureClient(r, C, fms)
        local changed = camStep(r, C, pv, off, rot)
        if not r.stopBody and not bodyStep(r, TV, p, pv, T, changed) and (r.tpFails or 0) >= 3 then
            bodyToServer(r, C, "this game's moves of the body refused: " .. tostring(r.tpWhy))
        end
    end
    if r.body == "client" then
        local q = r.req[#r.req]
        r.frames[#r.frames + 1] = { n = q and q.n, off = r.camOff }
        if #r.frames > FRAMES_KEEP then table.remove(r.frames, 1) end
        local f = r.frames[#r.frames - (r.lagL or 0)] or r.frames[1]
        local drawn = f and r.reqOf[f.n] or q
        r.frames[#r.frames].drawn = drawn and drawn.n
        if drawn then
            carsAt(r, drawn.p)
            rideTrains(r, drawn.T, drawn.p.x, drawn.p.y, drawn.p.z)
        end
    else
        -- the server moves the body, the view is set in the world: it shows a frame late, so do the props (the frame
        -- before's pose)
        local prev = r.prevPose or { p = p, T = T }
        carsAt(r, prev.p)
        rideTrains(r, prev.T, prev.p.x, prev.p.y, prev.p.z)
        local prevEye = r.eye
        camStep(r, C, pv, off, rot)
        viewMeasure(r, C, r.eye, prevEye)
        r.prevPose = { p = p, T = T }
    end
end

local function trainLoop(r)
    local C = camApi()
    local TV = travelApi()
    local lastCheck, misses = 0, 0
    -- r30..r35 changed trains under a fade at the other line's turnout; r36's car goes on by itself (express or coupled
    -- behind that line's train: shared/ncart.lua NC.joinPlan) -- no cut, no fade. Only a schedule that still says so
    -- (sch.cut) gets the old change.
    local joinAt = nil
    if not r.sch.same and r.sch.cut then
        for i = #r.sch.legs, 1, -1 do
            if r.sch.legs[i].kind == "line" then joinAt = r.sch.legs[i].t0 break end
        end
    end
    while S.ride == r and not r.off and not S.stopped do
        local okF, err = pcall(rideFrame, r, C, TV)
        if not okF then failed("a frame of the ride", err) end
        local T = clockT()
        if joinAt and not r.joined and T >= joinAt then
            r.joined = true
            r.viewSkip = 3                                 -- the change of trains: a cut under the fade, not a jump
        end
        if joinAt and not r.faded and T >= joinAt - 0.45 then
            r.faded = true
            fade("the change of trains")
            log("ride #%s: changing into train %s of the %s", tostring(r.id), tostring(r.sch.k2), NC.lines[NC.stations[r.to].line].name)
        end
        if nowMs() - (r.tm and r.tm.since or nowMs()) >= TM_EVERY_MS then tmReport(r, false) end
        if nowMs() - lastCheck >= 500 then
            lastCheck = nowMs()
            if not hold(C, r) then
                local ok, why = activate(C, r, 0)
                if ok then
                    r.retaken = (r.retaken or 0) + 1
                    misses = 0
                    log("ride #%s: the view was taken back into the car (%d)", tostring(r.id), r.retaken)
                    r.viewSkip = math.max(r.viewSkip or 0, 2)  -- r34: the cut back in is no shake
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

--- the server's start of a ride in the train: true and the body's mover ("client": this game), or false and why
local function trainOn(r, msg)
    local C = camApi()
    if not C then return false, "this game has no scripted cameras (Open77.camera)" end
    if not propsOk then log("ride #%s: no props in this game: the view rides without the car's interior", tostring(r.id)) end
    local sch, why = NC.rideSchedule(msg.from, msg.to, tonumber(msg.k), tonumber(msg.Tb), tonumber(msg.unit))
    if not sch then return false, "no ride: " .. tostring(why) end
    if type(msg.seat) == "table" then                            -- r31: the seat the server gave the rider
        r.seat = { u = tonumber(msg.seat.u) or sch.unit, side = tonumber(msg.seat.side) or 1, j = tonumber(msg.seat.j) or 0 }
        log("ride #%s: seat %d on the %s side of car %d (of %d)", tostring(r.id), r.seat.j + 1, r.seat.side > 0 and "right" or "left",
            (sch.unit or 0) + 1, NC.units)
    end
    if math.abs((sch.T1 - sch.Tb) - (tonumber(msg.seconds) or 0)) > 0.5 then
        log("ride #%s: this game reckons %.1f s, the server %.1f s", tostring(r.id), sch.T1 - sch.Tb, tonumber(msg.seconds) or -1)
    end
    r.sch, r.view = sch, S.lastView or 1
    r.req, r.reqOf, r.frames, r.reqN, r.lagL, r.lagCount, r.lagN = {}, {}, {}, 0, 0, {}, 0
    r.tm, r.tmAll = tmNew(), tmNew()
    -- the ride's own trains (the one boarded, the one changed into) and lines
    local la, lb = NC.stations[msg.from].line, NC.stations[msg.to].line
    r.lines = { [la] = true, [lb] = true }
    r.own = { [la .. tostring(sch.k)] = true }
    if sch.k2 then r.own[lb .. tostring(sch.k2)] = true end
    if sch.join == "couple" then r.own[lb .. "1"] = true end          -- r36: the train the car couples on behind
    -- who moves the body: this game when the server lets it (msg.body) and it can
    local TV = travelApi()
    if msg.body ~= "client" then
        r.body, r.bodyWhy = "server", "the server's choice (" .. tostring(msg.body or "server") .. ")"
    elseif not TV then
        r.body, r.bodyWhy = "server", "this game has no Open77.travel.teleport"
    else
        r.body = "client"
    end
    local T = clockT()
    local p = NC.rideAt(sch, T)
    carsMake(r, p)
    local okT = pcall(rideTrains, r, T, p.x, p.y, p.z)
    if not okT then log("ride #%s: the trains could not be brought out at the start", tostring(r.id)) end
    if r.body == "client" then
        -- the car's interior drawn before the body moves (a moving body holds new entities back)
        local ids = {}
        if r.interior then ids[#ids + 1] = r.interior end
        for _, id in ipairs(r.shell or {}) do ids[#ids + 1] = id end
        if r.deck then ids[#ids + 1] = r.deck end
        if r.track then ids[#ids + 1] = r.track end
        local t0 = nowMs()
        while propsDrawn(ids) == false and nowMs() - t0 < PROPS_WAIT_MS do Wait(50) end
        local drawnMs = nowMs() - t0
        -- the body onto the car's floor (r34: the floor of the car the view is in)
        T = clockT()
        p = NC.rideAt(sch, T)
        local okB = bodyStep(r, TV, p, viewCar(r, p, T), T, true)
        if not okB then
            r.body, r.bodyWhy = "server", "this game's move of the body refused: " .. tostring(r.tpWhy)
        else
            local bx, by, bz = bodyOf(r, viewCar(r, p, T))
            t0 = nowMs()
            while nowMs() - t0 < START_WAIT_MS do
                local hx, hy, hz = here()
                if hx and (hx - bx) ^ 2 + (hy - by) ^ 2 + (hz - bz) ^ 2 < 0.25 then break end
                Wait(CrystalPalace.frameMs or 0)
                T = clockT()
                p = NC.rideAt(sch, T)
                local pv = viewCar(r, p, T)
                bx, by, bz = bodyOf(r, pv)
                bodyStep(r, TV, p, pv, T, false)
            end
            local hx, hy, hz = here()
            log("ride #%s: the body on the car's floor in %d ms (%s; the car's own props drawn in %d ms)", tostring(r.id),
                nowMs() - t0, hx and ("%.2f m from it"):format(math.sqrt((hx - bx) ^ 2 + (hy - by) ^ 2 + (hz - bz) ^ 2)) or "no position",
                drawnMs)
        end
    end
    -- the view: on the body (this game moves it) or in the world (the server does)
    local pv0 = viewCar(r, p, T)
    local off, rot = viewLocal(r, pv0, T)
    local ok, id, err
    if r.body == "client" then
        ok, id, err = pcall(C.create, { attachTo = 0, offset = off, rotation = rot, fov = 72 })
        if ok and id then r.camOff, r.camRot = off, rot end
    else
        local bx, by, bz, yaw = bodyOf(r, pv0)
        local eye = onBody(bx, by, bz, yaw, off)
        ok, id, err = pcall(C.create, { position = eye, rotation = { yaw = wrap180(yaw + rot.yaw), pitch = rot.pitch, roll = 0.0 },
                                        fov = 72 })
        r.eye = eye
    end
    if not ok or not id then
        carsIn(r)
        return false, "create: " .. tostring(ok and err or id)
    end
    r.cam = id
    local okA, whyA = activate(C, r, 0)
    if not okA then
        if type(C.destroy) == "function" then pcall(C.destroy, id) end
        r.cam = nil
        carsIn(r)
        return false, "activate: " .. tostring(whyA)
    end
    if r.body == "client" then holdTurn(r, true) end
    hidePuppet(true)
    r.frameAt = nowMs()
    r.viewSkip = math.max(r.viewSkip or 0, 2)          -- r34: the cut into the car (the game's last view was the platform's)
    fxCall("rideStart", r)                                      -- r31: the car's own sounds and screens
    CreateThread(function() trainLoop(r) end)
    log("ride #%s: in train %s of the %s (%s, %d legs, %.0f s), view %s; the body moved by %s", tostring(r.id), tostring(msg.k),
        NC.lines[NC.stations[msg.from].line].name, sch.same and "the same line" or (("then the train elevator and the %s, %s"):format(
        NC.lines[NC.stations[msg.to].line].name, sch.join == "couple" and "coupled on behind its train" or
        (sch.join == "express" and "the car alone, express" or ("train " .. tostring(sch.k2))))), #sch.legs, sch.T1 - sch.Tb, VIEWS[r.view],
        r.body == "client" and "this game, every frame" or ("the server (" .. tostring(r.bodyWhy) .. ")"))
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
                TriggerServerEvent("crystal_palace:ncart:view", { id = r.id, ok = ok, why = ok and ("view: " .. VIEWS[r.view or 1]) or why,
                                                                  body = ok and r.body or nil })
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
    r.stopBody = true                                    -- r31: this game's moves of the body stop at once (the server moves it next)
    local faded = msg.place ~= false and fade("the ride's end", RELEASE_HOLD_MS)
    log("ride #%s: the server ends the ride (%s): %s", tostring(r.id), tostring(msg.why),
        faded and "black, then the view lets go" or "the view lets go")
    SetTimeout(faded and RELEASE_FADE_MS or 0, function()
        if S.ride == r or S.ride == nil then trainOff(r, tostring(msg.why), true) end
    end)
end)

-- r31: the server moves the body from now on (its watch found the body away from the car): the view into the world
RegisterNetEvent("crystal_palace:ncart:body", function(msg)
    local r = S.ride
    if type(msg) ~= "table" or not r or r.mode ~= "train" or tostring(msg.id) ~= tostring(r.id) or r.off then
        log("a stray word on the body's mover from the server (%s): dropped", type(msg) == "table" and tostring(msg.id) or type(msg))
        return
    end
    local C = camApi()
    if msg.mode == "server" and C then bodyToServer(r, C, "the server's word: " .. tostring(msg.why), true) end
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
    local k, left, doors = doorsAt(S.promptFor, T)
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
            while rr and rr.mode == "train" and rr.sch and not rr.off and not S.stopped do
                Wait(100)                                -- r31: the ride's own loop moves the trains, every frame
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
                fxCall("away", "the player left the stations")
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
                local k, left, doors = doorsAt(S.pick.from, T)
                local far = k and NC.lines[NC.stations[S.pick.from].line].double and k ~= 1     -- r32: the far track's
                local txt = k and ((far and "Far track: " or "") .. (doors and ("Doors close in %d s"):format(
                        math.floor(left - NC.doorsClose)) or "Doors closing"))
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
                        if qx then
                            stepTrains(qx, qy, qz, T2)
                            fxCall("step", qx, qy, qz, T2, srv, nil)   -- r31: the doors' leaves, the boards, the sounds
                        end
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
