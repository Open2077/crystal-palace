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
--   * r42 (the owner, 2026-12-27: "fix polish ncart ride smoothness fully end to end and all passener clients sitting down
--     and standing in ncart while it is moving make sure nothing is odd or off while it is moving"): the car and the view turn
--     and climb with the smoothed way (shared/ncart.lua); the views stand by client/ncart_rig.lua: the seat on the car's own
--     benches, the front window at the train's head (walking through the car to its other end in the train elevator, where the
--     car then runs tail first), outside on the rails behind the train, never through a wall; the car's outside and its
--     interior are no longer drawn over each other; the car that leaves its train is not drawn twice; G stands the rider up to
--     walk in the car; the mouse looks round in every view; every rider is seen by the others in the car where this Open77 can
--     (Open77.frames); black over the ride's start, its end and its cuts also where Open77's screen transitions are not
--     available (2.51).
-- Logged as "[crystal_palace] ncart: ..." in the game's Open77 log: the start line, the trains coming out and going in,
-- the prompt, the list, every ride, every failure (at most once a minute each); /cp_ncart_client prints the state,
-- /cp_ncart_sync 1..3 changes how the view keeps step with the car (config ncart.viewSync).
local VERSION = "0.42.0"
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
local RIG = CrystalPalace and CrystalPalace.rig                          -- r42: client/ncart_rig.lua (the views, the walk)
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
            parked = 0 }, prompt = nil, promptText = nil, pick = nil, ride = nil, source = nil, pool = {}, cars = {} }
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
local OFF = ((tonumber(TR.back) or 9.706) - (tonumber(TR.front) or 11.041)) / 2.0      -- the props' pivot ahead of a unit's middle
local PARK_DOWN = 300.0                -- r42: put away during a ride: this far under its place, not hidden (still drawn there)

-- r42: the riders seen in the trains (an Open77 with framed placements): each car's frame, published from the same numbers in
-- the same moment as its props are put -- NC.carName for the riders of the line, and under the names of the rides bound for
-- another line (S.cars, the server's list) until their car leaves the train. From then on that car is seen by its own riders
-- only: here its frame waits PARK_DOWN under its place (a frame cleared would end their placement after a second, and this
-- game would show them where their bodies really are, gliding along the rails). None on an older Open77: riders unseen
local FR = type(Open77) == "table" and type(Open77.frames) == "table" and type(Open77.frames.set) == "function" and Open77.frames or nil
local function framePut(name, p, down)
    if not FR then return end
    local ok, done, why = pcall(FR.set, name, NC.carFrame(down and { x = p.x, y = p.y, z = p.z - PARK_DOWN, hdg = p.hdg } or p))
    if not ok or done == false then failed("a car's frame for its riders", ok and why or done) end
end
local function frameClear(name)
    if FR and type(FR.clear) == "function" then pcall(FR.clear, name) end
end
--- the cars of the rides bound for other lines that have left their trains (but this game's own): their frames put away once
local function carsAway(T)
    if not FR then return end
    for _, c in ipairs(S.cars) do
        if T >= c.till and c.at ~= "away" and not (S.ride and S.ride.sch and S.ride.sch.key == c.key) then
            local ln = NC.lines[c.line]
            local x, y, h = NC.pointAt(c.line, 0.0, c.k)
            framePut(NC.rideName(c.key), { x = x, y = y, z = ln.z, hdg = h }, true)
            c.at = "away"
        end
    end
end

--- a train's props at its units' places -- a unit's put away (t.away) PARK_DOWN under it -- and its cars' frames
local moveTrain
moveTrain = function(key, lineId, s, T)
    local t = S.trains[key]
    local z = NC.lines[lineId].z
    local at = {}
    for u = 0, NC.units - 1 do
        local mx, my, hdg, px, py, yaw = NC.unitAt(lineId, s, u, t.k)
        at[u] = { x = px, y = py, yaw = yaw }
        if FR then
            local p = { x = mx, y = my, z = z, hdg = hdg, pitch = 0.0 }
            framePut(NC.carName(lineId, t.k, u), p, t.gone and t.gone[u])        -- (gone: this game's rider left with the car)
            for _, c in ipairs(S.cars) do
                if c.line == lineId and c.k == t.k and c.u == u and (T or 0.0) < c.till
                    and not (S.ride and S.ride.sch and S.ride.sch.key == c.key) then
                    framePut(NC.rideName(c.key), p)
                    c.at = "train"
                end
            end
        end
    end
    for _, p in ipairs(t.ids) do
        local c = at[p.u]
        local ok, done, why = pcall(PR.setTransform, p.id, { position = { x = c.x, y = c.y, z = z - (t.away[p.u] and PARK_DOWN or 0.0) },
                                                             yaw = c.yaw })
        if ok and done ~= false then S.stats.moves = S.stats.moves + 1 else failed("moving a train", ok and why or done) end
    end
    t.x, t.y, t.z = at[0].x, at[0].y, z
end

--- a train's props made at its place, `down` m under it: { { id, u }, ... }
local function trainMake(lineId, s, k, down)
    local ln = NC.lines[lineId]
    local ids = {}
    for u = 0, NC.units - 1 do
        local _, _, _, x, y, yaw = NC.unitAt(lineId, s, u, k)
        for _, part in ipairs(TR.parts or {}) do
            local ok, id, why = pcall(PR.create, { model = part, position = { x = x, y = y, z = ln.z - (down or 0.0) }, yaw = yaw,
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
    return ids
end

-- r35: a train's props are made once and kept: a train that goes out of view is parked far out in space (POOL_PARK m
-- east of where it was; r42: during a ride PARK_DOWN under the rider's car, where the game keeps drawing it) and the next
-- train to come into view takes them back -- no new entities while riding (each new one is a load and a spawn for the game: a
-- hitch at 5 frames a second, and not drawn at all while the game moves the rider). Kept for at most POOL_MAX trains; all
-- removed when the player leaves the stations.
local POOL_MAX, POOL_PARK = 4, 3000.0
local function poolPut(ids, x, y, z)
    for _, p in ipairs(ids) do pcall(PR.setTransform, p.id, { position = { x = x, y = y, z = z }, yaw = 0.0 }) end
end
--- the parked trains under x, y, z (riding), or -- x nil -- far out in space from where they were left
local function poolPark(x, y, z, riding)
    for _, set in ipairs(S.pool) do
        if riding then
            set.x, set.y, set.z = x, y, z
            poolPut(set.ids, x, y, z - PARK_DOWN)
        elseif set.x then
            poolPut(set.ids, set.x + POOL_PARK, set.y, set.z)
            set.x = nil
        end
    end
end

local function trainOut(key, lineId, s, k, T)
    local set = table.remove(S.pool)
    S.trains[key] = { line = lineId, ids = set and set.ids or trainMake(lineId, s, k, 0.0), k = k, away = {} }
    if set then S.stats.reused = S.stats.reused + 1 end
    S.stats.out = S.stats.out + 1
    moveTrain(key, lineId, s, T)
    return #S.trains[key].ids, set ~= nil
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
    for u = 0, NC.units - 1 do frameClear(NC.carName(t.line, t.k, u)) end
    for _, c in ipairs(S.cars) do
        if c.at == "train" and c.line == t.line and c.k == t.k then frameClear(NC.rideName(c.key)) c.at = nil end
    end
    if not forget and #S.pool < POOL_MAX and #t.ids > 0 then
        local riding = S.ride and S.ride.sch and not S.ride.off and S.ride.pose
        if riding then poolPut(t.ids, riding.x, riding.y, riding.z - PARK_DOWN)
        else poolPut(t.ids, (t.x or 0.0) + POOL_PARK, t.y or 0.0, t.z or 0.0) end
        S.pool[#S.pool + 1] = { ids = t.ids, x = riding and riding.x or nil, y = riding and riding.y or nil, z = riding and riding.z or nil }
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
                        moveTrain(key, lid, tr.s, T)
                    else
                        local n, reused = trainOut(key, lid, tr.s, k, T)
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
    carsAway(T)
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
-- r31 (the owner: "make the train ride silky smooth and stop the train floor from vibrating"): this game moves the rider's
-- body itself, every frame the car moves (Open77.travel.teleport), and the view rides ON the body (a scripted camera
-- attached to it: the game places it from the body's own pose every frame, so body and view never part). A game that cannot
-- move its body (no Open77.travel, refused) says so and the server moves it as in r30.1 (crystal_palace:ncart:body), the
-- view placed in the world and the props put a frame behind it (as the game shows them).
-- r42: where the body and the view on it stand is client/ncart_rig.lua's (a "stand"): in the car, on the rails at the front
-- window, or on the rails behind the train; the views follow the car's pitch; none of them changes ends when the car runs
-- backwards (the seat and the aisle turned round with it: a jump of up to 19 m at the train elevator). On this game (2.51)
-- the car's props are drawn a frame after they are put, the body in the same frame: the body goes where the car was put the
-- frame before (config ncart.viewSync = 1: open77_ncart 1.1.2's finding), so the car stands still round the rider.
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
local HALF_LEN = (tonumber(TR.unitLen) or 20.747) / 2.0
local FLOOR = (tonumber(TR.pivotUp) or 0.58) + (NC and NC.CAR_FLOOR or 0.10)      -- the car's floor over the deck
local WIN = { y = HALF_LEN - 0.9, up = 2.1, look = -1.91 }     -- the front window: this far ahead of the car's middle, over its floor
local OUT = { back = 12.5, up = 3.2, look = -2.5,              -- outside: this far behind the last car's end, over the deck ...
              roofY = -(HALF_LEN - 0.6), roofUp = 4.85, roofLook = -5.0 }   -- ... and in the train elevator over its roof's end
local GLIDE = { away = 9.0, back = 7.0, turn = 0.45 }          -- the front window's walk to the car's other end and back (s)
local DIP_MS = 260                                             -- a cut of the front window's view: black this long before it
local SELF_WAIT_MS = 600               -- the rider's own body is shown this long after the server seated it
S.sync = 1                             -- the server's setting comes with the ride (config ncart.viewSync); /cp_ncart_sync
local SYNC_NAMES = { "the body where the car was put the frame before (in step with the car as drawn)",
                     "the car where the game draws the body", "the car a frame behind the body" }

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

--- r42: the rider's own avatar on their screen: seated in its seat on this game too (the server seats the rider for
--- everyone, config ncart.seats.showSelf) and seen from the views off the seat; never in the seat's own view (the view is its
--- eyes), nor while up (or still shown standing to the others: r.poseUp); hidden all ride when it is not seated
local function selfShown(r)
    return r.showSelf == true and r.seatShown == true and not r.selfFailed and not r.standing and not r.poseUp and (r.view or 1) ~= 1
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

--- r42: NCART's own fade, a black veil over the screen in its own document (ui/ncart.rml #veil), where Open77's screen
--- transitions are not available (2.51: "screen_unavailable" -- the ride's start, its end and its cuts were bare). Black at
--- once, held holdMs (or until veilRelease), then faded out
local veil = { on = false, gen = 0, note = nil }
local function veilOut()
    if not veil.on then return end
    veil.on = false
    local d, gen = ui, veil.gen
    if not d then return end
    pcall(function() d:animate("#veil", { from = { opacity = 1 }, to = { opacity = 0 }, duration = 0.4, easing = "ease-out" }) end)
    SetTimeout(450, function()                               -- the screen was held up for the veil alone: put away again
        if veil.gen == gen and not veil.on and not S.ride and not S.pick then pcall(function() d:hide() end) end
    end)
end
local function veilFade(why, holdMs, reason)
    local d = doc()
    if not d then return false end
    local ok, err = pcall(function()
        d:show()
        d:animate("#veil", { from = { opacity = 0 }, to = { opacity = 1 }, duration = 0.12, easing = "linear" })
    end)
    if not ok then failed("NCART's own fade (" .. why .. ")", err) return false end
    veil.on, veil.gen = true, veil.gen + 1
    local gen = veil.gen
    SetTimeout(math.max(200, holdMs or 250) + 120, function() if veil.gen == gen then veilOut() end end)
    if veil.note ~= reason then
        veil.note = reason
        log("the fades: NCART's own black veil (Open77's screen transitions: %s)", tostring(reason))
    end
    return true
end
--- the view in the train is on: the veil goes (two frames later)
local function veilRelease()
    if not veil.on then return end
    local gen = veil.gen
    SetTimeout(120, function() if veil.gen == gen then veilOut() end end)
end

--- veilMs: how long NCART's own veil may hold where it stands in (veilRelease lets it go sooner); outMs: black after this long
local function fade(why, holdMs, veilMs, outMs)
    local SC = type(Open77) == "table" and Open77.screen or nil
    if type(SC) ~= "table" or type(SC.transition) ~= "function" then
        return veilFade(why, veilMs or holdMs or 250, "not in this game")
    end
    local ok, id, err = pcall(SC.transition, "fade", { durationMs = outMs or (holdMs and 300 or 400), holdMs = holdMs or 250,
                                                        fadeInMs = outMs and 250 or 450 })
    if not ok or not id then
        local w = tostring(ok and err or id)
        if veilFade(why, veilMs or holdMs or 250, w) then return true end
        failed("the fade (" .. why .. ")", w)
        return false
    end
    return true
end
local RELEASE_FADE_MS = 300            -- r30.1: the end of the ride: black after this long, then the view lets go (a cut)
local RELEASE_HOLD_MS = 2600           -- ... black this long while the server moves the body to the platform
local RELEASE_VEIL_MS = 7000           -- r42: ... NCART's own veil until the server says the ride is over, this long at most
local START_VEIL_MS = 3000             -- r42: the ride's start: black until the view is in the car, this long at most

-- ------------------------------------------------------------------ r42: where each view stands
--- the front window's view: how far it has gone to the car's other end (0 at the nose, 1 at the tail) and its turn. It
--- walks there through the car as the train elevator takes it (the car then runs tail first), and back while the driver
--- changes ends on the other line
local function windowWalk(r, T)
    local G = r.glide
    if not G or T <= G.a0 then return 0.0, 0.0 end
    if T < G.a1 then
        local x = (T - G.a0) / (G.a1 - G.a0)
        return RIG.ease(x), 180.0 * RIG.ease(x / GLIDE.turn)
    end
    if T <= G.b0 then return 1.0, 180.0 end
    if T < G.b1 then
        local x = (T - G.b0) / (G.b1 - G.b0)
        return 1.0 - RIG.ease(x), 180.0 + 180.0 * RIG.ease(x / GLIDE.turn)
    end
    return 0.0, 0.0
end

--- is the front window's view at the head of a train the rider's car is in (its first car's nose), or in the car's own?
local function atHead(r, p, T)
    if p.kind ~= "line" or not p.k or (p.unit or 0) == 0 then return false end
    return not p.link or T >= r.sch.legs[p.leg].t0 + 1.2      -- (coupled on behind a train: a moment after)
end

--- how far the view outside has come in over the car's roof (0 on the rails behind it, 1 over its end): in the train
--- elevator there is no room behind the car
local function roofIn(r, p, T)
    if p.kind == "traverse" or p.kind == "lift" then return 1.0 end
    if p.kind ~= "bay" then return 0.0 end
    local g = r.sch.legs[p.leg]
    local x = RIG.ease((T - g.t0) / math.max(0.5, g.t1 - g.t0))
    return p.back and (1.0 - x) or x
end

--- view v's stand at time T, the rider's car at pose p: the body's place and the view on it
local function standAt(r, p, T)
    if r.standing and r.walk then return RIG.walkStand(r.walk, p, FLOOR) end
    local v = r.view or 1
    local ly, lu = r.look and r.look.yaw or 0.0, r.look and r.look.up or 0.0        -- the rider looking round (the mouse)
    if v == 1 then                                           -- the rider's own seat, looking across and a little ahead
        local SE = NC.seatsOf()
        local side = (r.seat and r.seat.side or 1) >= 0 and 1 or -1
        return RIG.inCar(p, { x = side * SE.x, y = NC.seatY(r.seat and r.seat.j or 4), z = FLOOR + 1.15 }, side * SE.yaw + ly, -0.86 + lu)
    elseif v == 2 then
        local side = (r.seat and r.seat.side or 1) >= 0 and 1 or -1
        if r.showSelf and not r.selfFailed then              -- standing in the aisle, turned to the rider's own seat
            local sx, sy = side * NC.SEAT_POSE.x, NC.seatY(r.seat and r.seat.j or 4)
            local ahead = sy + 2.8 <= HALF_LEN - 3.0         -- room ahead of the seat: look back at it; else ahead
            local cx, cy = -side * 0.35, ahead and (sy + 2.8) or (sy - 2.8)
            return RIG.inCar(p, { x = cx, y = cy, z = FLOOR + 1.62 }, RIG.atan2d(-(sx - cx), sy - cy) + ly, -11.0 + lu)
        end
        return RIG.inCar(p, { x = 0.0, y = -7.5, z = FLOOR + 1.62 }, ly, -2.92 + lu)      -- ... at its back, looking along the car
    elseif v == 3 then                                       -- the front window
        if atHead(r, p, T) then
            local tr = NC.trainAt(p.line, p.k, T)
            local x, y, h = NC.unitAt(p.line, tr.s, 0, p.k)
            local q = { deckX = x, deckY = y, deckZ = NC.lines[p.line].deck, hdg = h, pitch = 0.0 }
            return RIG.inCar(q, { x = 0.0, y = WIN.y, z = FLOOR + WIN.up }, ly, WIN.look + lu)
        end
        local e, turn = windowWalk(r, T)
        return RIG.inCar(p, { x = 0.0, y = WIN.y * (1.0 - 2.0 * e), z = FLOOR + WIN.up - 0.4 * math.sin(math.pi * e) }, turn + ly, WIN.look + lu)
    end
    -- outside: on the rails behind the last car, looking along them at it
    local f = roofIn(r, p, T)
    local function turned(st) st.rot = { yaw = ly, pitch = st.rot.pitch + lu, roll = 0.0 } return st end
    if f > 0.0 or p.kind == "bay" then
        local y = -(HALF_LEN + OUT.back) * (1.0 - f) + OUT.roofY * f
        local h = math.rad(p.hdg)
        return turned(RIG.onWay(p.deckX + math.cos(h) * y, p.deckY + math.sin(h) * y, p.deckZ, p.hdg, OUT.up + (OUT.roofUp - OUT.up) * f,
                                0.0, OUT.look + (OUT.roofLook - OUT.look) * f))
    end
    local x, y, z, h
    if p.spur then
        x, y, z, h = NC.spurWay(p.line, p.at - HALF_LEN - OUT.back)
    else
        local u = p.at - HALF_LEN - OUT.back                 -- (behind the train's last car, whichever the rider's is)
        if p.kind == "line" and not p.link then u = NC.behindTrain(NC.trainAt(p.line, p.k, T).s, OUT.back) end
        x, y, h = NC.pointAt(p.line, u, p.k or 1)
        z = NC.lines[p.line].deck
    end
    return turned(RIG.onWay(x, y, z, h, OUT.up, 0.0, OUT.look))
end

--- the way the front window's view is held now, for its cuts: "head" (the train's first car) or "own" (the rider's car)
local function windowOf(r, p, T) return atHead(r, p, T) and "head" or "own" end

-- ------------------------------------------------------------------ the rider's car: its props
local function propPut(id, x, y, z, yaw, pitch)
    local ok, done, why = pcall(PR.setTransform, id, { position = { x = x, y = y, z = z }, yaw = yaw, pitch = pitch or 0.0 })
    if not ok or done == false then failed("moving the ride's car", ok and why or done) end
end

local function propMake(o, what)
    local ok, id, why = pcall(PR.create, o)
    if ok and id then return id end
    failed("making " .. what, ok and why or id)
    return nil
end

--- r31: the lift table at pose tp (a car's: its middle on the track, its heading): the deck (6 x 24 m, 0.62 m under the
--- track's top) and the track on it (the city's trough, 24 m, flattened to 0.61 m)
local TABLE_TRACK = "base\\environment\\architecture\\common\\railtrack\\railtrack_a_trough_single_w600_l1500_h300_straight_a.mesh"
local function tablePut(r, tp, where)
    local h = math.rad(tp.hdg)
    local fx, fy = math.cos(h), math.sin(h)
    local rx, ry = math.sin(h), -math.cos(h)
    local yaw = (tp.hdg - 90.0) % 360
    local cx, cy, fz = tp.deckX, tp.deckY, tp.deckZ                  -- the track's top under the car's middle
    local dx, dy, dz = cx + rx * 3.0 + fx * 12.0, cy + ry * 3.0 + fy * 12.0, fz - 0.62
    local tx, ty, tz = cx + fx * 12.0, cy + fy * 12.0, fz - 0.305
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
        log("ride #%s: the lift table %s (x %.2f, y %.2f, its track's top at z %.2f)", tostring(r.id), where, cx, cy, fz)
    end
end

--- a train unit's parts made at pose p, `down` m under it
local function shellMake(p, down, what)
    local out = {}
    for _, part in ipairs(TR.parts or {}) do
        local x, y, z = RIG.onCar(p, 0.0, OFF, 0.0)
        local id = propMake({ model = part, position = { x = x, y = y, z = z - down }, yaw = (p.hdg - 90.0) % 360, pitch = p.pitch or 0.0,
                              appearance = TR.appearance, collision = false }, what)
        if id then out[#out + 1] = id end
    end
    return out
end

--- r42: what of the rider's car this game shows: from inside, the metro's interior and not the car's outside (their floors
--- and walls over each other flickered); from outside, the outside and not the interior. The car is one of its train's (its
--- unit's own props) until it leaves it, then the ride's own; the train's props of that unit stay away for the rest of the
--- ride (they would run through the rider's car as the train pulls ahead). Away: PARK_DOWN under its place, never hidden (a
--- prop shown again is a new body, and the game holds new bodies back while it moves the rider)
local function showCar(r, p)
    local inside = r.standing == true or (r.view or 1) ~= 4
    local t = S.trains[r.trainKey]
    local alone = p.link == true
    if t then
        t.away[r.sch.unit] = (alone or r.left or inside) and true or nil
        t.gone = (alone or r.left) and { [r.sch.unit] = true } or nil
    end
    if alone and not r.left then
        r.left = true
        log("ride #%s: the car runs alone now (%s, %.1f m before the turnout): %d props; its place in the train stays empty here",
            tostring(r.id), p.kind, p.spur and -p.at or 0.0, #(r.shell or {}))
    end
    r.shellAway, r.intAway = inside or not alone, not inside
    local now = (inside and "inside" or "outside") .. (alone and "/alone" or "/train")
    if now ~= r.shown then
        r.shown = now
        log("ride #%s: shown: %s", tostring(r.id), inside and "the car's interior (its outside put away while the view is inside)"
            or "the car's outside (its interior put away)")
    end
end

--- this game's own car round the rider: the interior, the train elevator's table (the bay, the traverser, the lift), the
--- outside of the car while it runs alone. Made at the start (carsMake) and put away when unused; made here only if missing
local function carsAt(r, p)
    if not propsOk then return end
    local yaw, pitch = (p.hdg - 90.0) % 360, p.pitch or 0.0
    local ix, iy, iz = RIG.onCar(p, 0.0, INT_AHEAD, INT_UP)
    if r.intAway then iz = iz - PARK_DOWN end
    if not r.interior and not r.noInterior then
        r.interior = propMake({ model = INTERIOR, kind = "prop", position = { x = ix, y = iy, z = iz }, yaw = yaw, pitch = pitch,
                                collision = false }, "the car's interior")
        if r.interior then log("ride #%s: the car's interior is out (%s)", tostring(r.id), tostring(r.interior))
        else r.noInterior = true end
    end
    if r.interior then propPut(r.interior, ix, iy, iz, yaw, pitch) end
    -- r31: the lift table -- its deck and its own track (the bays have none fixed): waiting in the bay the car comes into,
    -- under the car in the bay, on the traverser and in the lift, and left in the bay it arrives at
    if not r.sch.same and r.tableLegs then
        local tp = p
        if p.leg < r.tableLegs[1] then tp = r.tableA elseif p.leg > r.tableLegs[2] then tp = r.tableB end
        if tp then tablePut(r, tp, tp == p and "under the car" or (tp == r.tableA and "waiting in the bay" or "left in the bay")) end
    end
    if r.sch.same then return end
    if not r.shell then r.shell = shellMake(p, PARK_DOWN, "the train elevator's car") end
    local sx, sy, sz = RIG.onCar(p, 0.0, OFF, 0.0)
    if r.shellAway then sz = sz - PARK_DOWN end
    for _, id in ipairs(r.shell) do propPut(id, sx, sy, sz, yaw, pitch) end
end

--- r31: the ride's own props made at the start, before the body moves (a body moved every frame holds new entities back):
--- the interior where the car is, the lift table waiting in the bay and the car's own outside put away (train elevator
--- rides); r42: and a spare train, for one that comes into view on the way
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
    if #S.pool == 0 then
        local lid = NC.stations[r.from].line
        local T = clockT()
        local set = trainMake(lid, NC.trainAt(lid, r.sch.k, T).s, r.sch.k, PARK_DOWN)
        if #set > 0 then
            S.pool[#S.pool + 1] = { ids = set }
            log("ride #%s: a spare train made under the car (%d props): for one that comes into view on the way", tostring(r.id), #set)
        end
    else
        poolPark(p.x, p.y, p.z, true)
    end
end

local function carsIn(r)
    if r.interior then pcall(PR.remove, r.interior) r.interior = nil end
    if r.deck then pcall(PR.remove, r.deck) r.deck = nil end
    if r.track then pcall(PR.remove, r.track) r.track = nil end
    for _, id in ipairs(r.shell or {}) do pcall(PR.remove, id) end
    r.shell = nil
    local t = r.trainKey and S.trains[r.trainKey]
    if t then t.away, t.gone = {}, nil end                     -- the train whole again (the next step puts it back)
    if r.sch and r.sch.key then frameClear(NC.rideName(r.sch.key)) end
end

--- r31: has the game drawn these props yet (Open77.props.list: rendered or failed)? true, false, or nil (no way to tell)
local function propsDrawn(ids)
    if type(PR) ~= "table" or type(PR.list) ~= "function" then return nil end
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
--- always: the boarded one and the one coupled on behind), moved to the time Tr of the car's props -- every frame within
--- NEAR_TRAIN_M, every FAR_TRAIN_FRAMES frames beyond
local function rideTrains(r, Tr, p)
    if not propsOk then return end
    r.trainFrame = (r.trainFrame or 0) + 1
    local want = {}
    for _, lid in ipairs(NC.order) do
        local ln = NC.lines[lid]
        if math.abs(p.z - ln.plat) < 60.0 or r.lines[lid] then
            for k = 1, ln.trains do
                local key = lid .. k
                local tr = NC.trainAt(lid, k, Tr)
                local x, y = NC.pointAt(lid, tr.s, k)
                local d2 = (x - p.x) ^ 2 + (y - p.y) ^ 2
                if r.own[key] or d2 <= TRAIN_R * TRAIN_R then
                    want[key] = true
                    if S.trains[key] then
                        if r.own[key] or d2 <= NEAR_TRAIN_M * NEAR_TRAIN_M or r.trainFrame % FAR_TRAIN_FRAMES == 0 then
                            moveTrain(key, lid, tr.s, Tr)
                        end
                    else
                        local n, reused = trainOut(key, lid, tr.s, k, Tr)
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
    if r.trainFrame % FAR_TRAIN_FRAMES == 0 then poolPark(p.x, p.y, p.z, true) end
    if r.sch.key then framePut(NC.rideName(r.sch.key), p) end       -- r42: the riders of this car, on this game
    carsAway(Tr)
end

local function hold(C, r)
    local st = type(C.cameras) == "function" and C.cameras() or nil
    return type(st) == "table" and st.held and st.activeCamera == r.cam
end

local function activate(C, r, blend, tries)
    local last
    for _ = 1, tries or 6 do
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
    local m = final and r.vm and r.vm.all or r.vm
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
        return RIG.d3(vp, e), math.abs(vp.z - e.z)
    end
    local d1, z1 = off(eye)
    local d2, z2 = off(prevEye)
    local d, dz = math.min(d1, d2), (d1 <= d2) and z1 or z2
    local step = 0.0
    if r.viewSkip and r.viewSkip > 0 then
        r.viewSkip = r.viewSkip - 1                    -- V changed the view: these frames' step is the change itself
    elseif r.lastView then
        step = RIG.d3(vp, r.lastView)
    end
    r.lastView = { x = vp.x, y = vp.y, z = vp.z }
    local bx, by, bz = here()
    local moved = false
    if bx and r.lastBody then moved = RIG.d3({ x = bx, y = by, z = bz }, r.lastBody) > 2.0 end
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
    if nowMs() - m.since >= TM_EVERY_MS then viewReport(r, false) end
end

-- ---- r31: the ride's measures (the game's log every 10 s and over the whole ride)
local function tmNew()
    return { n = 0, moves = 0, stills = 0, refused = 0, lag = { [0] = 0, [1] = 0, [2] = 0 }, unmatched = 0, offMax = 0.0,
             offSum = 0.0, offN = 0, over = 0, stepMax = 0.0, slow = 0, frameMax = 0, since = nowMs(),
             paceOff = 0.0, unevenP = 0.0, unevenR = 0.0, uN = 0, stepSum = 0.0, stepN = 0, turnMax = 0.0, pitchMax = 0.0 }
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
            .. "frame's %d, the one before %d, two before %d, not told %d (sync %d, in use: %s); the largest frame step of the view "
            .. "%.2f m; frames over 100 ms: %d (the longest %d ms)", tostring(r.id), head, m.n, m.moves, m.stills, m.refused, m.offMax,
            m.offN > 0 and m.offSum / m.offN or 0.0, m.over, m.lag[0], m.lag[1], m.lag[2], m.unmatched, S.sync,
            r.lagL == 0 and "the same frame's" or (r.lagL == 1 and "the one before" or "two before"), m.stepMax, m.slow, m.frameMax)
    end
    if m.stepN > 0 then                                        -- r35: the paced time's effect
        log("ride #%s: the car's steps %s: %.2f m a frame on average, %.2f m from one frame's to the next (the clock's would "
            .. "be %.2f m apart); it turned at most %.1f degrees a second, climbed at most %.1f degrees; the paced time at most "
            .. "%.0f ms off the clock, %d jump(s) back to it in the ride", tostring(r.id), head, m.stepSum / m.stepN,
            m.uN > 0 and m.unevenP / m.uN or 0.0, m.uN > 0 and m.unevenR / m.uN or 0.0, m.turnMax, m.pitchMax, m.paceOff * 1000,
            r.pace.snaps)
    end
    if not final then r.tm = tmNew() end
end

--- r31: which move did the game draw last frame? The view it drew (Open77.camera.view) against where each recent move put
--- the body (and the eye on it): the same frame's (L 0), the one before (1), two before (2). Also how far the drawn view was
--- from where this game had it stand (a shake).
local function measureClient(r, C, fms)
    local fr = r.frames
    if #fr < 4 or type(C.view) ~= "function" then return end
    local okV, v = pcall(C.view)
    local vp = okV and type(v) == "table" and type(v.position) == "table" and v.position or nil
    if not vp or type(vp.x) ~= "number" then return end
    local last = fr[#fr]
    local step = r.lastVp and RIG.d3(vp, r.lastVp) or 0.0
    if r.lastVp and (r.viewSkip or 0) == 0 then tmAdd(r, function(m) if step > m.stepMax then m.stepMax = step end end) end
    r.lastVp = { x = vp.x, y = vp.y, z = vp.z }
    if (r.viewSkip or 0) > 0 then
        r.viewSkip = r.viewSkip - 1
        return
    end
    -- the shake: the drawn view against the eye on the move the game draws now
    local qd = r.reqOf[last.drawn]
    if qd and last.off then
        local off = RIG.d3(vp, RIG.onBody(qd.x, qd.y, qd.z, qd.yaw, last.off))
        tmAdd(r, function(m)
            m.offN, m.offSum = m.offN + 1, m.offSum + off
            if off > m.offMax then m.offMax = off end
            if off > 0.25 then m.over = m.over + 1 end
        end)
        -- r34: a frame whose view was a metre or more off: what the ride was doing then (6 a ride at most)
        if off >= GLITCH_M and (r.glitches or 0) < GLITCH_MAX then
            r.glitches = (r.glitches or 0) + 1
            local p = qd.p or {}
            log("ride #%s: a frame %.2f m off the car (%d of at most %d said): %.1f s into the ride, leg %s (%s), view %s, "
                .. "this frame %d ms, the view's step %.2f m; the view at %.2f %.2f %.2f, the body asked at %.2f %.2f %.2f "
                .. "turned %.1f", tostring(r.id), off, r.glitches, GLITCH_MAX, (qd.T or 0) - (r.sch.Tb or 0), tostring(p.leg),
                tostring(p.kind), r.standing and "standing" or VIEWS[r.view or 1], fms or -1, step, vp.x, vp.y, vp.z, qd.x, qd.y,
                qd.z, qd.yaw)
        end
    end
    -- the drawn move
    local best, bestL, second = math.huge, nil, math.huge
    for L = 0, 2 do
        local f = fr[#fr - L]
        local q = f and r.reqOf[f.n]
        if q and f.off then
            local d = RIG.d3(vp, RIG.onBody(q.x, q.y, q.z, q.yaw, f.off))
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
                log("ride #%s: the game draws the body's move %s (%d of %d frames)%s", tostring(r.id),
                    top == 0 and "of the same frame" or (top == 1 and "of the frame before" or "of two frames before"),
                    topN, r.lagN, S.sync == 2 and ": the car's props follow that move now" or "")
                r.lagL = top
            end
            r.lagCount, r.lagN = {}, 0
        end
    else
        tmAdd(r, function(m) m.unmatched = m.unmatched + 1 end)
    end
end

--- r31: the body to its stand st this frame (when it moves: a standing car's body stays put, so the game can bring new
--- entities in). true when moved (or standing), false when the move was refused. p, T: the car's pose the stand is of
local function bodyStep(r, TV, st, p, T, force)
    local q = r.req[#r.req]
    local move = force or not q or (st.x - q.x) ^ 2 + (st.y - q.y) ^ 2 + (st.z - q.z) ^ 2 > 1e-6
        or math.abs(RIG.wrap180(st.yaw - q.yaw)) > 0.02
    if not move then
        tmAdd(r, function(m) m.stills = m.stills + 1 end)
        return true
    end
    local ok, res, why = pcall(TV.teleport, st.x, st.y, st.z, st.yaw)
    if not ok or res == false then
        r.tpFails = (r.tpFails or 0) + 1
        tmAdd(r, function(m) m.refused = m.refused + 1 end)
        failed("moving the body with the car", ok and why or res)
        r.tpWhy = tostring(ok and why or res)
        return false
    end
    r.tpFails = 0
    r.reqN = r.reqN + 1
    local e = { n = r.reqN, T = T, p = p, x = st.x, y = st.y, z = st.z, yaw = st.yaw }
    r.req[#r.req + 1] = e
    r.reqOf[e.n] = e
    if #r.req > REQ_KEEP then
        r.reqOf[r.req[1].n] = nil
        table.remove(r.req, 1)
    end
    tmAdd(r, function(m) m.moves = m.moves + 1 end)
    return true
end

--- r31: the camera to its stand st -- on the body (client: an offset and a turn on it, set when they change) or in the world
--- (server: the eye where the body would be). True when it was set
local function camStep(r, C, st)
    local off, rot = st.off, st.rot
    if r.body == "client" then
        local o, q = r.camOff, r.camRot
        if o and q and math.abs(o.x - off.x) < 0.001 and math.abs(o.y - off.y) < 0.001 and math.abs(o.z - off.z) < 0.001
            and math.abs(RIG.wrap180(q.yaw - rot.yaw)) < 0.01 and math.abs(q.pitch - rot.pitch) < 0.01
            and math.abs(q.roll - rot.roll) < 0.01 then return false end
        local ok, res, why = pcall(C.setTransform, r.cam, { position = off, rotation = rot })
        if not ok or res == false then failed("placing the view on the body", ok and why or res) end
        r.camOff, r.camRot = off, rot
        return true
    end
    local eye = RIG.onBody(st.x, st.y, st.z, st.yaw, off)
    local ok, res, why = pcall(C.setTransform, r.cam, eye, { yaw = RIG.wrap180(st.yaw + rot.yaw), pitch = rot.pitch, roll = rot.roll })
    if not ok or res == false then failed("moving the view", ok and why or res) end
    r.camOff, r.camRot = off, rot
    r.eye = eye
    return true
end

local sitDown                                                  -- r42 (below): a rider who stood up sat down again
--- r31: the server moves the body from now on (this game's moves refused, or the server's word): the view into the world
local function bodyToServer(r, C, why, told)
    if r.body ~= "client" then return end
    if r.standing then sitDown(r, "the server moves the body") end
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
    if r.standing then sitDown(r, "the ride ends") end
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
    poolPark(nil)                                               -- r42: the spare trains far out in space again
    holdTurn(r, false)
    hidePuppet(false)
    log("ride #%s: the view in the train let go (%s%s) after %.0f s, %d time(s) taken back, view %s, the body moved by %s",
        tostring(r.id), tostring(why), cut and ", a cut under the fade" or "", (nowMs() - r.at) / 1000, r.retaken or 0,
        VIEWS[r.view or 1], r.body == "client" and "this game" or "the server")
    if r.tmAll then tmReport(r, true) end
    viewReport(r, true)
end

--- r42: one frame of a rider who is up: the look, the steps; the server told where they stopped (their pose for the others)
local SPOT_M, SPOT_DEG, SPOT_MS = 0.5, 60.0, 700
local function walkFrame(r)
    local w = r.walk
    local now = nowMs()
    local walking = RIG.walkStep(w, now, NC.walkClamp, function(text) log("ride #%s: %s", tostring(r.id), text) end)
    if now - w.since >= TM_EVERY_MS then log("ride #%s: %s", tostring(r.id), RIG.walkReport(w, now, false)) end
    if walking or now - w.stopped < SPOT_MS or now - (w.told or 0) < 1000 then return end
    local s = w.spot
    if s and math.abs(s.x - w.x) + math.abs(s.y - w.y) < SPOT_M and math.abs(RIG.wrap180(s.yaw - w.yaw)) < SPOT_DEG then return end
    w.spot, w.told = { x = w.x, y = w.y, yaw = w.yaw }, now
    TriggerServerEvent("crystal_palace:ncart:stand", { id = r.id, up = true, x = w.x, y = w.y, yaw = w.yaw })
end

--- r42: the front window's view changes cars (its train's head and the rider's own car): cut under a moment of black
local function windowCut(r, p, T)
    if (r.view or 1) ~= 3 or r.standing then r.window = nil return end
    local now = windowOf(r, p, T)
    if r.window and now ~= r.window then
        r.viewSkip = math.max(r.viewSkip or 0, 3)
        log("ride #%s: the front window's view: %s", tostring(r.id), now == "head" and "at the head of the train" or "in the rider's own car")
    end
    r.window = now
    local ahead = NC.rideAt(r.sch, T + DIP_MS / 1000.0)
    local soon = windowOf(r, ahead, T + DIP_MS / 1000.0)
    if soon ~= now and r.dipped ~= ahead.leg then
        r.dipped = ahead.leg
        fade("the front window's cut", 160, DIP_MS + 160, DIP_MS - 60)
    end
end

--- one frame of the ride: the body, the view, the car's props and the trains
local function rideFrame(r, C, TV)
    local Tc = clockT()
    local T = RIG.pace(r.pace, Tc, nowMs())                     -- r35: the paced time
    local okP, p = pcall(NC.rideAt, r.sch, T)
    if not okP or not p then failed("reckoning the ride", p) return end
    r.pose = p
    local fms = nowMs() - (r.frameAt or nowMs())
    r.frameAt = nowMs()
    -- r35: how even the car's steps are, paced and as the clock would have put it
    local okR, pr = pcall(NC.rideAt, r.sch, Tc)
    local lp = r.lastP
    local sp, sr = lp and RIG.d3(p, lp) or nil, (okR and pr and r.lastPr) and RIG.d3(pr, r.lastPr) or nil
    local dT = r.lastT and T - r.lastT or 0.0
    r.lastP, r.lastPr, r.lastT = p, okR and pr or nil, T
    tmAdd(r, function(m)
        m.n = m.n + 1
        if fms > m.frameMax then m.frameMax = fms end
        if fms > 100 then m.slow = m.slow + 1 end
        m.paceOff = math.max(m.paceOff, math.abs(Tc - T))
        if sp and sr and sp < 15.0 and sr < 15.0 then
            if m.lastSp then
                m.unevenP, m.unevenR, m.uN = m.unevenP + math.abs(sp - m.lastSp), m.unevenR + math.abs(sr - m.lastSr), m.uN + 1
            end
            m.lastSp, m.lastSr = sp, sr
            m.stepSum, m.stepN = m.stepSum + sp, m.stepN + 1
            if lp and dT > 0.004 then m.turnMax = math.max(m.turnMax, math.abs(RIG.wrap180(p.hdg - lp.hdg)) / dT) end
        end
        m.pitchMax = math.max(m.pitchMax, math.abs(p.pitch or 0.0))
    end)
    if r.standing then walkFrame(r)
    elseif r.look and RIG.lookStep(r.look, nowMs(), 150.0, -60.0, 60.0) and not r.lookSaid then
        r.lookSaid = true
        log("ride #%s: looking round by %s", tostring(r.id), tostring(r.look.src))
    end
    windowCut(r, p, T)
    fxCall("rideFrame", r, p, T)                                -- r31: the ride's sounds, the car's screens
    if not r.fxAt or nowMs() - r.fxAt >= FX_EVERY_MS then       -- r31: the platforms the car passes (their doors, boards)
        r.fxAt = nowMs()
        fxCall("step", p.x, p.y, p.z, T, true, r.own)
    end
    if r.body == "client" then
        measureClient(r, C, fms)
        -- r42: the body (and the view on it) against the car (S.sync, see SYNC_NAMES)
        local pb, Tb = p, T
        if S.sync == 1 and r.carPrev then pb, Tb = r.carPrev.p, r.carPrev.T end
        local st = standAt(r, pb, Tb)
        camStep(r, C, st)
        if not r.stopBody and not bodyStep(r, TV, st, pb, Tb, false) and (r.tpFails or 0) >= 3 then
            bodyToServer(r, C, "this game's moves of the body refused: " .. tostring(r.tpWhy))
        end
        local q = r.req[#r.req]
        r.frames[#r.frames + 1] = { n = q and q.n, off = r.camOff }
        if #r.frames > FRAMES_KEEP then table.remove(r.frames, 1) end
        local f = r.frames[#r.frames - (r.lagL or 0)] or r.frames[1]
        local drawn = f and r.reqOf[f.n] or q
        r.frames[#r.frames].drawn = drawn and drawn.n
        local cp, cT = p, T
        if S.sync == 2 and drawn then cp, cT = drawn.p, drawn.T
        elseif S.sync == 3 and r.bodyPrev then cp, cT = r.bodyPrev.p, r.bodyPrev.T end
        showCar(r, cp)
        carsAt(r, cp)
        rideTrains(r, cT, cp)
        r.carPrev, r.bodyPrev = { p = cp, T = cT }, { p = pb, T = Tb }
    else
        -- the server moves the body, the view is set in the world: it shows a frame late, so do the props (the frame
        -- before's pose)
        local prev = r.prevPose or { p = p, T = T }
        showCar(r, prev.p)
        carsAt(r, prev.p)
        rideTrains(r, prev.T, prev.p)
        local prevEye = r.eye
        camStep(r, C, standAt(r, p, T))
        viewMeasure(r, C, r.eye, prevEye)
        r.prevPose = { p = p, T = T }
    end
end

--- r42: the view in the car: attached to the body (this game moves it) or placed in the world; withBody: the rider's own
--- body drawn too (Open77's thirdPersonBody: the body seated in its seat, seen from the views off the seat)
local function camMake(r, C, st, withBody)
    local ok, id, err
    local body = withBody and true or nil
    if r.body == "client" then
        ok, id, err = pcall(C.create, { attachTo = 0, offset = st.off, rotation = st.rot, fov = 72, thirdPersonBody = body })
        if ok and id then r.camOff, r.camRot = st.off, st.rot end
    else
        local eye = RIG.onBody(st.x, st.y, st.z, st.yaw, st.off)
        ok, id, err = pcall(C.create, { position = eye, rotation = { yaw = RIG.wrap180(st.yaw + st.rot.yaw), pitch = st.rot.pitch,
                                        roll = st.rot.roll }, fov = 72, thirdPersonBody = body })
        r.eye = eye
    end
    if not ok or not id then return nil, tostring(ok and err or id) end
    r.camBody = withBody == true
    return id
end

--- the view drawn with the rider's own body refused or lost: the view without it, the body hidden here from now on (the
--- others still see it seated)
local function camPlain(r, C, T, why)
    r.selfFailed = true
    local st = standAt(r, r.pose or NC.rideAt(r.sch, T), T)
    local id, err = camMake(r, C, st, false)
    log("ride #%s: the view with the rider's own seated body %s: the view without it (%s)", tostring(r.id), why,
        id and "made" or ("NOT made: " .. tostring(err)))
    if id then
        if r.cam and type(C.destroy) == "function" then pcall(C.destroy, r.cam) end
        r.cam = id
    end
    hidePuppet(true)
    return id ~= nil, err
end

local function trainLoop(r)
    local C = camApi()
    local TV = travelApi()
    local lastCheck, misses = 0, 0
    r.looping = true
    while S.ride == r and not r.off and not S.stopped do
        local okF, err = pcall(rideFrame, r, C, TV)
        if not okF then failed("a frame of the ride", err) end
        local T = clockT()
        if nowMs() - (r.tm and r.tm.since or nowMs()) >= TM_EVERY_MS then tmReport(r, false) end
        if nowMs() - lastCheck >= 500 then
            lastCheck = nowMs()
            if not hold(C, r) then
                if r.camBody then camPlain(r, C, T, "did not hold") end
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
    r.looping = false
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
    r.tm, r.tmAll, r.pace, r.look = tmNew(), tmNew(), RIG.paceNew(), RIG.lookNew(nowMs())
    -- the server's settings (config ncart: this game does not have the file): seats a bench, the view's sync, walking
    NC.seatsOf(tonumber(msg.perBench))
    if tonumber(msg.sync) and not S.syncSet then S.sync = math.max(1, math.min(3, math.floor(tonumber(msg.sync)))) end
    r.walkOk = type(msg.walk) == "table"
    RIG.walkConfig(msg.walk)
    -- seated for everyone by the server (a framed placement in the car's frame this game publishes): this game seats its own
    -- body too, and shows it from the views off the seat
    r.seated = msg.seated == true and FR ~= nil
    r.showSelf = r.seated and msg.showSelf ~= false
    -- the ride's own trains (the one boarded, the one coupled on behind) and lines
    local la, lb = NC.stations[msg.from].line, NC.stations[msg.to].line
    r.lines = { [la] = true, [lb] = true }
    r.trainKey = la .. tostring(sch.k)
    r.own = { [r.trainKey] = true }
    if sch.join == "couple" then r.own[lb .. "1"] = true end
    -- r42: the front window's walk to the car's other end in the train elevator, and back as the driver changes ends
    for _, g in ipairs(sch.legs) do
        if g.kind == "bay" and not r.glide then r.glide = { a0 = g.t0 + 1.0, a1 = g.t0 + 1.0 + GLIDE.away } end
        if g.kind == "run" and r.glide then r.glide.b0, r.glide.b1 = g.t0 - GLIDE.back, g.t0 end
    end
    if r.glide and not r.glide.b1 then r.glide = nil end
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
    r.pose = p
    showCar(r, p)
    carsMake(r, p)
    local okT = pcall(rideTrains, r, T, p)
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
        -- the body to where the view stands
        T = clockT()
        p = NC.rideAt(sch, T)
        local st = standAt(r, p, T)
        local okB = bodyStep(r, TV, st, p, T, true)
        if not okB then
            r.body, r.bodyWhy = "server", "this game's move of the body refused: " .. tostring(r.tpWhy)
        else
            t0 = nowMs()
            while nowMs() - t0 < START_WAIT_MS do
                local hx, hy, hz = here()
                if hx and (hx - st.x) ^ 2 + (hy - st.y) ^ 2 + (hz - st.z) ^ 2 < 0.25 then break end
                Wait(CrystalPalace.frameMs or 0)
                T = clockT()
                p = NC.rideAt(sch, T)
                st = standAt(r, p, T)
                bodyStep(r, TV, st, p, T, false)
            end
            local hx, hy, hz = here()
            log("ride #%s: the body on the car's floor in %d ms (%s; the car's own props drawn in %d ms)", tostring(r.id),
                nowMs() - t0, hx and ("%.2f m from it"):format(math.sqrt((hx - st.x) ^ 2 + (hy - st.y) ^ 2 + (hz - st.z) ^ 2)) or "no position",
                drawnMs)
        end
    end
    r.pose = p
    -- the view: on the body (this game moves it) or in the world (the server does)
    local id, err = camMake(r, C, standAt(r, p, T), r.showSelf)
    if not id and r.showSelf then                               -- a game whose cameras do not take thirdPersonBody
        r.selfFailed = true
        id, err = camMake(r, C, standAt(r, p, T), false)
    end
    if not id then
        carsIn(r)
        return false, "create: " .. tostring(err)
    end
    r.cam = id
    local okA, whyA = activate(C, r, 0)
    if not okA and r.camBody then
        -- the view drawn with the rider's own body refused (its stand-in body not ready): the view without it, rather than
        -- no view at all
        local okP, errP = camPlain(r, C, clockT(), "refused (" .. tostring(whyA) .. ")")
        if okP then okA, whyA = activate(C, r, 0, 20) else whyA = "create: " .. tostring(errP) end
    end
    if not okA then
        if r.cam and type(C.destroy) == "function" then pcall(C.destroy, r.cam) end
        r.cam = nil
        carsIn(r)
        return false, "activate: " .. tostring(whyA)
    end
    veilRelease()
    if r.body == "client" then holdTurn(r, true) end
    hidePuppet(not selfShown(r))
    r.frameAt = nowMs()
    r.viewSkip = math.max(r.viewSkip or 0, 2)          -- r34: the cut into the car (the game's last view was the platform's)
    fxCall("rideStart", r)                                      -- r31: the car's own sounds and screens
    CreateThread(function() trainLoop(r) end)
    log("ride #%s: in train %s of the %s (%s, %d legs, %.0f s), view %s, sync %d (%s); the body moved by %s", tostring(r.id), tostring(msg.k),
        NC.lines[NC.stations[msg.from].line].name, sch.same and "the same line" or (("then the train elevator and the %s, %s"):format(
        NC.lines[NC.stations[msg.to].line].name, sch.join == "couple" and "coupled on behind its train" or "the car alone, express")),
        #sch.legs, sch.T1 - sch.Tb, VIEWS[r.view], S.sync, SYNC_NAMES[S.sync],
        r.body == "client" and "this game, every frame" or ("the server (" .. tostring(r.bodyWhy) .. ")"))
    return true
end

-- ------------------------------------------------------------------ r42: standing up in the car
local function rideKeys(r)
    local skip = ("E E  SKIP TO %s"):format(r.toName:upper())
    if r.standing then return "W A S D  WALK     MOUSE  LOOK     G  SIT DOWN     " .. skip end
    return ("V  VIEW (%s)     MOUSE  LOOK     %s%s"):format(VIEWS[r.view or S.lastView or 1]:upper(), skip, r.walkOk and "     G  STAND UP" or "")
end

local function keysShow(r)
    if ui then pcall(function() ui:merge("ncart", { keys = rideKeys(r) }) end) end
end

--- G: up into the aisle by the seat, facing along it towards the car's longer part, the view at a standing rider's eyes on
--- the car's floor; the server tells the others where they stand (crystal_palace:ncart:stand)
local function standUp(r)
    local side = (r.seat and r.seat.side or 1) >= 0 and 1 or -1
    local x0, y0 = NC.walkClamp(side * 0.9, NC.seatY(r.seat and r.seat.j or 4))
    r.walk = RIG.walkNew(x0, y0, (y0 <= 0) and 0.0 or 180.0, nowMs())
    r.walk.spot, r.walk.told = { x = x0, y = y0, yaw = r.walk.yaw }, nowMs()
    r.standing = true
    r.viewSkip = 3
    hidePuppet(true)
    TriggerServerEvent("crystal_palace:ncart:stand", { id = r.id, up = true, x = x0, y = y0, yaw = r.walk.yaw })
    log("ride #%s: stood up at %.1f %.1f in car %d, facing the car's %s; %s turns the view, W A S D walks, SHIFT faster, G sits "
        .. "down again", tostring(r.id), x0, y0, (r.sch.unit or 0) + 1, r.walk.yaw == 0.0 and "nose" or "tail",
        r.walk.lookWhy and ("A and D (" .. r.walk.lookWhy .. ")") or "the mouse (or a gamepad's right stick)")
end

sitDown = function(r, why)
    if not r.standing then return end
    log("ride #%s: %s", tostring(r.id), RIG.walkReport(r.walk, nowMs(), true))
    r.standing = false
    r.viewSkip = 3
    r.look = RIG.lookNew(nowMs())
    if why ~= "the ride ends" then
        hidePuppet(not selfShown(r))
        TriggerServerEvent("crystal_palace:ncart:stand", { id = r.id, up = false })
    end
    log("ride #%s: sat down again (%s): the view %s", tostring(r.id), why, VIEWS[r.view or 1])
end

local function onStand()
    local r = S.ride
    if not (r and r.mode == "train" and r.sch and not r.off) then return end
    if not r.walkOk then log("ride #%s: standing up is off on this server (config ncart.walk.enabled)", tostring(r.id)) return end
    if r.body ~= "client" or not r.looping then
        log("ride #%s: standing up needs this game to move the body (now: %s)", tostring(r.id), tostring(r.bodyWhy or r.body))
        return
    end
    if r.standing then sitDown(r, "G") else standUp(r) end
    keysShow(r)
end

-- r42: the server has placed the rider in the car for everyone (or could not: hidden from the others for the ride)
RegisterNetEvent("crystal_palace:ncart:seat", function(msg)
    local r = S.ride
    if type(msg) ~= "table" or not r or r.mode ~= "train" or tostring(msg.id) ~= tostring(r.id) or r.off then return end
    if msg.ok and msg.again then                               -- stood up or sat down, for the others too now
        r.seatAnim, r.poseUp = msg.anim, msg.standing == true
        hidePuppet(not selfShown(r))
        log("ride #%s: seen by the others %s (%s)", tostring(r.id), r.poseUp and "standing in the car" or "in the seat", tostring(msg.anim))
    elseif msg.ok then
        r.seatAnim = msg.anim
        log("ride #%s: seated for everyone (%s)%s", tostring(r.id), tostring(msg.anim), r.showSelf and not r.selfFailed
            and "; this game's own body seen from the views off the seat" or "; this game's own body hidden here")
        SetTimeout(SELF_WAIT_MS, function()                    -- (its seat taken by now: before, it stood in the car's floor)
            if S.ride ~= r or r.off then return end
            r.seatShown = true
            hidePuppet(not selfShown(r))
        end)
    else
        r.seated, r.seatAnim, r.showSelf = false, nil, false
        hidePuppet(true)
        log("ride #%s: not seen by the others for the ride: %s", tostring(r.id), tostring(msg.why))
    end
end)

-- Open77's animations say this game could not present the rider's own seated body: the others still see it; hidden here
AddEventHandler("onAnimationPlaybackFailed", function(_, playback, reason)
    local r = S.ride
    if not r or r.off or not r.seatAnim or tostring(playback) ~= tostring(r.seatAnim) or r.selfFailed then return end
    r.selfFailed = true
    hidePuppet(true)
    log("ride #%s: this game could not seat the rider's own body (%s): hidden here; the others still see it", tostring(r.id),
        tostring(reason))
end)

-- r42: the cars of riders bound for other lines: cars of their trains until they leave them (their frames: moveTrain)
RegisterNetEvent("crystal_palace:ncart:cars", function(msg)
    local list, have = {}, {}
    for _, c in ipairs(type(msg) == "table" and type(msg.cars) == "table" and msg.cars or {}) do
        if type(c) == "table" and type(c.key) == "string" and NC.lines[c.line] and tonumber(c.k) and tonumber(c.u) and tonumber(c.till) then
            list[#list + 1] = { key = c.key, line = c.line, k = tonumber(c.k), u = tonumber(c.u), till = tonumber(c.till) }
            have[c.key] = true
        end
    end
    for _, c in ipairs(S.cars) do
        if have[c.key] then
            for _, n in ipairs(list) do if n.key == c.key then n.at = c.at end end
        elseif c.at then
            frameClear(NC.rideName(c.key))
        end
    end
    S.cars = list
end)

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
        if r.mode == "train" then veilFade("the ride's start", START_VEIL_MS, "the ride's start: held until the view is in the car") end
        local d = doc()
        if d then
            local what = NC.lines[r.line] and NC.lines[r.line].name:upper() or "NCART"
            if r.toLine and r.toLine ~= r.line and NC.lines[r.toLine] then what = what .. "  >  " .. NC.lines[r.toLine].name:upper() end
            pcall(function()
                d:merge("ncart", { mode = "ride", color = hexColor(r.line), what = what, route = r.fromName .. "  >  " .. r.toName,
                                   now = "Doors closing", eta = "", pct = 0,
                                   keys = r.mode == "train" and rideKeys(r) or "" })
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
                if ok then keysShow(r) end
                if not ok then
                    log("ride #%s: cannot ride in the train here (%s): the server takes over", tostring(r.id), tostring(why))
                    veilRelease()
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
        if ui and not S.pick then pcall(function() ui:merge("ncart", { mode = "", keys = "" }) end) end
        if veil.on then veilRelease()                          -- r42: on the platform: the black goes (then the page)
        elseif ui and not S.pick then pcall(function() ui:hide() end) end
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
    local faded = msg.place ~= false and fade("the ride's end", RELEASE_HOLD_MS, RELEASE_VEIL_MS)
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
    if not (r and r.mode == "train" and r.sch and not r.off) then return end
    if r.standing then log("ride #%s: V: sit down first (G)", tostring(r.id)) return end
    r.view = (r.view or 1) % #VIEWS + 1
    S.lastView = r.view
    r.viewSkip = 3                       -- the view's measure: the step to the new view (a frame or two late) is no jump
    r.window = nil
    r.look = RIG.lookNew(nowMs())        -- (the new view straight on)
    hidePuppet(not selfShown(r))
    log("ride #%s: the view: %s", tostring(r.id), VIEWS[r.view])
    keysShow(r)
end

local keyState = "no RegisterKeyMapping in this game"
if type(RegisterKeyMapping) == "function" then
    local ok, res, why = pcall(RegisterKeyMapping, "cp_ncart_use", "NCART: board / choose your stop", "E", onUse)
    keyState = (ok and res) and "E ok" or ("E refused (" .. tostring(ok and why or res) .. ")")
    local okV, resV, whyV = pcall(RegisterKeyMapping, "cp_ncart_view", "NCART: change the view in the train", "V", onView)
    keyState = keyState .. ((okV and resV) and ", V ok" or (", V refused (" .. tostring(okV and whyV or resV) .. ")"))
    local okG, resG, whyG = pcall(RegisterKeyMapping, "cp_ncart_stand", "NCART: stand up / sit down in the train", "G", onStand)
    keyState = keyState .. ((okG and resG) and ", G ok" or (", G refused (" .. tostring(okG and whyG or resG) .. ")"))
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
            and ("in the train, " .. (S.ride.standing and "standing" or ("view " .. VIEWS[S.ride.view or 1]))
                .. (S.ride.pose and (", " .. S.ride.pose.kind) or "")) or "in the car")) or "-")
        .. ("; sync %d; the riders %s"):format(S.sync, FR and "seen in the cars (Open77.frames)" or "unseen by each other (no Open77.frames)")
end

if not NC or not NC.ok then
    log("%s: this build's layout has no NCART", VERSION)
else
    local n = 0
    for _ in pairs(NC.stations) do n = n + 1 end
    log("%s: %d lines, %d stations; trains %s; the riders %s; the list %s; the prompt %s; key %s", VERSION, #NC.order, n,
        propsOk and "as this game's props" or "NOT shown (no Open77.props)", FR and "seen in the cars (Open77.frames)"
        or "unseen by each other (this Open77 has no frames)", nativeUi() and "NativeUI" or "not available",
        (AN and type(AN.create) == "function") and "card" or "not available", keyState)
    if FR then TriggerServerEvent("crystal_palace:ncart:cars?") end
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

RegisterCommand("cp_ncart_sync", function(_, args)
    local n = tonumber(type(args) == "table" and args[1] or nil)
    if n and n >= 1 and n <= 3 then
        S.sync, S.syncSet = math.floor(n), true
        if S.ride then S.ride.carPrev, S.ride.bodyPrev, S.ride.viewSkip = nil, nil, 3 end
    end
    log("the view's sync with the car: %d (%s)", S.sync, SYNC_NAMES[S.sync])
end, false)

RegisterCommand("cp_ncart_client", function()
    if not NC or not NC.ok then log("no NCART in this build") return end
    log("%s", S.describe())
end, false)
