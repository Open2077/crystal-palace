-- open77_ncart (client): NCART in Night City in a player's game -- the trains on the city's own rails, a station's card
-- and stop list, the ride.
--   * the trains: each line's one train (shared/timetable.lua, on the server's clock: client/clock.lua) drawn as this
--     game's props -- two of the city's NCART units back to back, pitched with the rails -- while it is within DRAW_R of
--     the player: moved every frame within NEAR_R, every FAR_FRAMES frames beyond. Every game draws the same train in
--     the same place: one clock, one timetable;
--   * the card: in a station's hall or on its platform (CC.stationAt) a card says which lines call there and when their
--     trains come; E opens the stop list: every station, the ride's time and the changes (CC.journey). The server plans
--     and keeps the seats (server/journeys.lua);
--   * the ride: when the train stands at the station the view goes into the car, at the rider's seat; the body is moved
--     with the car by this game every frame (the server watches; it takes over when this game cannot), the car's own
--     interior drawn round the view, the game's own NCART sounds; V changes the view, E twice skips to the stop; at the
--     stop the server sets the body down outside the station's gates, under a fade. A change waits there for the next
--     train.
-- Logged: the trains coming into and out of view, the card, the list, every ride's start, measures and end.
local VERSION = "1.2.0"
local DRAW_R = 700.0                   -- a train's props exist while its middle is this close to the player (horizontally)
local NEAR_R = 350.0                   -- ... moved every frame this close, every FAR_FRAMES frames beyond
local FAR_FRAMES = 6
local SCAN_MS = 500
local CLOCK_WAIT_MS = 4000
local DOC = "ui/ncart.rml"
local INTERIOR = "base\\open_world\\metro\\ue_metro\\entities\\appearances\\ue_metro_train_01.ent"
local INT_AHEAD, INT_UP = 0.92, 0.48   -- the interior's pivot: this far ahead of the car's middle, this far over the path
local VIEWS = { "a seat", "the aisle", "the front window", "outside" }
local SKIP_MS = 4000
local LOST_AFTER = 3
local START_WAIT_MS = 1500
local PROPS_WAIT_MS = 1500
local LAG_SAMPLES, LAG_SHARE = 24, 0.75
local TM_EVERY_MS = 10000
local REQ_KEEP, FRAMES_KEEP = 24, 10
local RELEASE_FADE_MS, RELEASE_HOLD_MS = 300, 2600
local RELEASE_VEIL_MS = 7000           -- 1.2.0: NCART's own veil at a leg's end holds until the server has set the rider down, this long at most
-- 1.1.2 (the first ride on 2.51, 2026-12-09: "the car shook, the city smooth"; the floor and the walls flickered; the own
-- seated body never seen): the view kept in step with the car as this game draws it (SYNC), the rider's own car's outside
-- shell hidden while the view is inside it (it and the metro interior were drawn over each other), the aisle view turned
-- to the rider's own seat, and NCART's own fade where Open77's screen transitions are not available (2.51: the 40 m jump
-- of the view's first two frames was seen).
-- 1.1.3 (the second ride on 2.51, 2026-12-09, at 13 frames a second): Open77 refused the view drawn with the rider's own
-- body (camera_unavailable: its stand-in body lost the rider as NCART moved the body onto the train) and the ride went
-- on with no view, no train drawn and no cabin -- "invisible going down the track". The view without the rider's own body
-- when the one with it is refused; a ride without any view keeps its train moving and the cabin round the rider; the
-- server seats the rider only once this game has answered (client/trains.lua's open77_ncart:seat).
-- 1.1.6 (the first walk, 2026-12-09): the mouse did not turn a standing rider's view -- NCART put the body every frame
-- with the body's own old heading, and the game's teleport sets the view's heading too (Open77's noclip turns its view
-- from the raw mouse for that reason) -- and the fake riders seated in the car were never drawn: every move of this
-- game's body makes the game hold new bodies back (Open77's noclip: "every teleport makes the engine hold new entities
-- back"), and 1.1.5 put a standing rider's body every frame, the train standing or not (their seated bodies timed out,
-- twice; the train coming into view and the car's outside shown again were never drawn either). Now a standing rider's
-- view is the ride's own camera on the car's floor, turned by the mouse (a gamepad's right stick) and walked by the keys,
-- the body left where the seated ride keeps it -- put only as the car moves -- and nothing in the ride needs a new body
-- while the train runs: a rider keeps their seat for the others while up, the car's outside and interior are put away
-- under the ground instead of hidden (a prop shown again is a new body), and a train that comes into view while the ride
-- runs takes a spare set of props made at the station.
-- 1.1.7: the train is heard -- in the car (standing, the doors, pulling away and running, braking into a station) and
-- outside, near a train (config.sound) -- and /ncart_sounds plays every sound NCART can use in turn (a sound check). The
-- stop list in NCART's yellow with black edges under the README's banner.
-- 1.2.0 (the owner, 2026-12-27: "fix polish ncart ride smoothness fully end to end and all passener clients sitting down and
-- standing in ncart while it is moving make sure nothing is odd or off while it is moving"): the cars turn and climb evenly
-- with the smoothed way (shared/timetable.lua) and the views stand by client/rig.lua (the palace's own lines share it): on a
-- climb the seat, the aisle and a standing rider keep to the car's own floor (they were up to 3.3 m off it at the car's ends on
-- the city's steepest: 22 degrees); the front window pitches with the leading car; the view outside stands on the rails
-- behind the train, never in a wall; the mouse looks round in every view; where the train turns round, a view that changes
-- ends does so under a moment of black; a standing rider is seen standing where they stopped (Open77.frames, at the next
-- stop); the black at a leg's end holds until the rider stands in the station. N no longer changes the sync (/ncart_sync).
local SYNC_NAMES = { "the view a frame behind the car (in step with the car drawn)", "the view and the car on the same frame",
                     "the view a frame ahead of the car" }
local EV = { uiOpen = "ui_metro_open", uiBrowse = "ui_metro_browse", uiSelect = "ui_metro_select_destination_and_close",
             uiClose = "ui_metro_close" }

local CC = Ncart and Ncart.city
local D = Ncart and Ncart.data
local CLK = Ncart and Ncart.clock
local CFG = (Ncart and Ncart.config) or {}
local PR = type(Open77) == "table" and Open77.props or nil
local AN = type(Open77) == "table" and Open77.anchors or nil
local SFX = type(Open77) == "table" and Open77.sfx or nil
-- each car's frame for the riders seated in it (an Open77 with framed placements; none on an older one: riders unseen)
local FR = type(Open77) == "table" and type(Open77.frames) == "table" and type(Open77.frames.set) == "function"
    and Open77.frames or nil
local EPOCH = (D and D.epoch) or 1790000000
local SEATS = type(CFG.seats) == "table" and CFG.seats or {}
local SYNC = math.max(1, math.min(3, math.floor(tonumber(CFG.viewSync) or 1)))
local WALK = type(CFG.walk) == "table" and CFG.walk or {}
local WALK_ON = WALK.enabled ~= false                -- 1.1.5: G stands the rider up to walk in the car (config.walk)
local PARK_DOWN = 300.0                -- 1.1.6: a prop put away during a ride goes this far under its place, not hidden
local SPARES_MAX = 2                   -- 1.1.6: train sets kept, put away, while the ride runs
local VEIL_START_MS = 3000             -- 1.1.2: NCART's own veil at the start holds until the view is on, this long at most
local AISLE_BACK_M = 2.8                 -- 1.1.2: the aisle view stands this far from the rider's own seat, turned to it

local function log(fmt, ...)
    local ok, line = pcall(string.format, fmt, ...)
    print("[open77_ncart] " .. (ok and line or tostring(fmt)))
end
local function nowMs() return math.floor(tonumber(GetGameTimer()) or 0) end
local fails = {}
local function failed(what, reason)
    local t = nowMs()
    if fails[what] == nil or t - fails[what] >= 60000 then
        fails[what] = t
        log("%s failed: %s", what, tostring(reason))
    end
end

local propsOk = type(PR) == "table" and type(PR.create) == "function" and type(PR.setTransform) == "function"
    and type(PR.remove) == "function"
local S = { trains = {}, stats = { made = 0, removed = 0, failed = 0, moves = 0, out = 0, gone = 0, spared = 0, reused = 0 },
            prompt = nil, promptFor = nil, promptText = nil, pick = nil, journey = nil, ride = nil, here = nil, stopped = false,
            -- 1.1.6: props put away under the ground (not hidden: a prop shown again is a new body, held back by the game
            -- while it moves the rider with a running train) and the spare train sets kept so while the ride runs
            parked = {}, spares = {} }
Ncart.client = S

local function clockT()
    if CLK then
        local t, server = CLK.nowOrLocal()
        return t - EPOCH, server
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

local function play(ev, what)
    if CFG.sounds == false or not SFX or type(SFX.play) ~= "function" then return nil end
    local ok, h, why = pcall(SFX.play, ev, { tag = "open77_ncart", unique = true })
    if ok and h then return h end
    failed("the sound " .. ev .. " (" .. tostring(what) .. ")", ok and why or h)
    return nil
end
local function play2d(ev)
    if CFG.sounds == false or not SFX or type(SFX.play2d) ~= "function" then return end
    local ok, done, why = pcall(SFX.play2d, ev)
    if not ok or done == false then failed("the list's sound " .. ev, ok and why or done) end
end
local function stopSound(h) if h and SFX and type(SFX.stop) == "function" then pcall(SFX.stop, h) end end

-- ------------------------------------------------------------------ 1.1.7: the train's sounds
-- The game's own Wwise events, by name (Open77.sfx: none of the game's audio is shipped), in slots (config.sound): in
-- the car (the rider's own game) standing at a station, the doors closing, pulling away (sound.departS), running,
-- braking into a station (sound.brakeS before it stands), the doors opening, the ride's end; outside, near a train a
-- player is not riding (sound.outsideM; its doors within sound.doorsM), the train running, its stop, the doors. Every
-- event of a slot plays at once; a slot's loops stop when its state ends. 1.1.0-1.1.6 played only the game's metro ride
-- events, and a rider heard nothing (they are the game's metro train's, posted with that train round them): the slots
-- now carry sounds the game plays on their own as well. All are played on the player -- Open77 posts a sound on an
-- entity and a train NCART draws is props Lua cannot name -- so outside, the sound is near the player while a train is
-- near them (not quieter further off).
local SND = type(CFG.sound) == "table" and CFG.sound or {}
local SOUND_ON = CFG.sounds ~= false and SND.enabled ~= false
local function soundSlot(t, k, def)
    local v = type(t) == "table" and t[k] or nil
    if v == nil then v = def end
    if type(v) == "string" then v = v ~= "" and { v } or {} end
    local out = {}
    for _, ev in ipairs(type(v) == "table" and v or {}) do
        if type(ev) == "string" and ev:match("^[%w_]+$") and #ev <= 128 then out[#out + 1] = ev end
    end
    return out
end
local CABIN = {
    idle = soundSlot(SND.cabin, "idle", { "v_metro_ue_int_enter" }),
    doorsClose = soundSlot(SND.cabin, "doorsClose", { "dev_doors_metro_station_close" }),
    depart = soundSlot(SND.cabin, "depart", { "v_metro_ue_int_speed_up", "q306_sc_09_monorail_start" }),
    run = soundSlot(SND.cabin, "run", { "q306_02a_cosmodrome_train_loop" }),
    runStop = soundSlot(SND.cabin, "runStop", { "q306_02a_cosmodrome_train_loop_stop" }),
    brake = soundSlot(SND.cabin, "brake", { "v_metro_ue_int_slow_down", "q306_sc_09_monorail_stop" }),
    doorsOpen = soundSlot(SND.cabin, "doorsOpen", { "dev_doors_metro_station_open" }),
    off = soundSlot(SND.cabin, "off", { "v_metro_ue_int_exit" }),
}
local OUTSIDE = {
    run = soundSlot(SND.outside, "run", { "v_metro_default_traffic_01_start" }),
    stop = soundSlot(SND.outside, "stop", { "v_metro_default_traffic_01_stop" }),
    doorsOpen = soundSlot(SND.outside, "doorsOpen", { "dev_doors_metro_station_open" }),
    doorsClose = soundSlot(SND.outside, "doorsClose", { "dev_doors_metro_station_close" }),
}
local BRAKE_S = math.max(2.0, math.min(30.0, tonumber(SND.brakeS) or 11.0))
local DEPART_S = math.max(0.0, math.min(30.0, tonumber(SND.departS) or 7.0))
local OUT_M = math.max(10.0, math.min(300.0, tonumber(SND.outsideM) or 60.0))
local OUT_OFF_M = OUT_M + 20.0
local DOORS_M = math.max(0.0, math.min(OUT_M, tonumber(SND.doorsM) or 25.0))

--- a slot's events played on the player: their handles, and what was played (logged)
local function playSlot(list, what)
    local hs, names = {}, {}
    if not SOUND_ON then return hs, "off (config)" end
    for _, ev in ipairs(list) do
        local h = play(ev, what)
        if h then hs[#hs + 1] = h end
        names[#names + 1] = h and ev or (ev .. " REFUSED")
    end
    return hs, #names > 0 and table.concat(names, ", ") or "none"
end
local function stopSlot(hs) for _, h in ipairs(hs or {}) do stopSound(h) end end

--- the running sound's own end (its stop event), once it is over: what was played, or nil
local function cabinRunEnds(F)
    if not F.runOn then return nil end
    F.runOn = false
    local _, n = playSlot(CABIN.runStop, "the running sound ends")
    return n
end

local CABIN_SAY = { idle = "standing", closing = "the doors closing", depart = "pulling away", run = "running",
                    brake = "braking" }
--- the car's sounds, each frame of a ride: the train's state on the timetable -- standing with its doors open, its doors
--- closing, pulling away (sound.departS from the doors), running, braking into its next station -- and the slot of a new
--- state played (logged)
local function cabinSounds(r, T)
    local F = r.snd
    local tr = CC.trainAt(r.g and r.g.line or r.line, T)          -- (a game without scripted cameras: no leg reckoned)
    if not tr then return end
    local st
    if tr.state == "dwell" then st = tr.doors and "idle" or "closing"
    elseif tr.left < BRAKE_S then st = "brake"
    elseif F.st == "idle" or F.st == "closing" or (F.st == "depart" and T - (F.at or T) < DEPART_S) then st = "depart"
    else st = "run" end
    if st == F.st then return end
    local prev = F.st
    F.st, F.at = st, T
    local where = CC.stations[tr.station] and CC.stations[tr.station].name or tostring(tr.station)
    local names, extra
    if st == "closing" then
        local _, n2 = playSlot(CABIN.doorsClose, "the doors close at " .. where)
        names = "(still standing) the doors: " .. n2
    else
        stopSlot(F.loops)
        F.loops = nil
        local ended = st ~= "run" and cabinRunEnds(F) or nil
        if ended then extra = "the running sound's end: " .. ended end
        if st == "idle" then
            F.loops, names = playSlot(CABIN.idle, "standing at " .. where)
            if prev ~= nil and prev ~= "closing" then
                local _, n2 = playSlot(CABIN.doorsOpen, "the doors open at " .. where)
                extra = (extra and (extra .. "; ") or "") .. "the doors: " .. n2
            end
        elseif st == "depart" then
            F.loops, names = playSlot(CABIN.depart, "leaving for " .. where)
        elseif st == "run" then
            F.loops, names = playSlot(CABIN.run, "running to " .. where)
            F.runOn = #CABIN.runStop > 0
        else
            F.loops, names = playSlot(CABIN.brake, "braking into " .. where)
        end
    end
    F.changes = (F.changes or 0) + 1
    log("ride #%s: the car's sounds: %s (%s %s): %s%s", tostring(r.id), CABIN_SAY[st], tr.state == "dwell" and "at" or "to",
        where, names, extra and ("; " .. extra) or "")
end

local function cabinOff(r, why)
    local F = r.snd
    if not F then return end
    stopSlot(F.loops)
    F.loops = nil
    local ended = cabinRunEnds(F)
    local _, names = playSlot(CABIN.off, "the ride ends")
    log("ride #%s: the car's sounds end (%s): %s%s; %d change(s) of sound in the ride", tostring(r.id), tostring(why), names,
        ended and ("; the running sound's end: " .. ended) or "", F.changes or 0)
    r.snd = nil
end

--- outside: the train nearest a player not riding it, within OUT_M (heard until OUT_OFF_M): running, standing with its
--- doors open, its doors closing -- the slot of a new state played (logged). own: a ride without the view (no sounds)
local outside = { lid = nil, st = "off", loops = nil }
local function outsideOff(why)
    local O = outside
    if O.st == "off" then return end
    stopSlot(O.loops)
    O.loops = nil
    if O.st == "run" then playSlot(OUTSIDE.stop, "a train's sound ends") end
    log("outside: the %s's train no longer heard (%s)", O.lid and CC.lines[O.lid] and CC.lines[O.lid].name or "?", why)
    O.lid, O.st = nil, "off"
end

local function outsideSounds(px, py, pz, T)
    if not SOUND_ON then return end
    local best, bd, btr
    for _, lid in ipairs(CC.order) do
        local tr = CC.trainAt(lid, T)
        local x, y, z = CC.pathAt(lid, tr.s)
        local d = math.sqrt((x - px) ^ 2 + (y - py) ^ 2 + ((z or pz) - pz) ^ 2)
        if not bd or d < bd then best, bd, btr = lid, d, tr end
    end
    local O = outside
    if O.seed and O.seed ~= best then O.seed = nil end
    local near = best ~= nil and (bd <= OUT_M or (O.lid == best and bd <= OUT_OFF_M))
    if not near then
        if O.st ~= "off" then outsideOff(("%.0f m away"):format(bd or -1)) end
        return
    end
    if O.lid ~= best and O.st ~= "off" then outsideOff("another train is nearer") end
    local st = btr.state == "dwell" and (btr.doors and "open" or "closing") or "run"
    if O.lid == best and O.st == st then return end
    if O.seed == best and st == "open" then return end              -- just off it: its doors heard open in the car
    O.seed = nil
    local prev = O.lid == best and O.st or "off"
    O.lid, O.st = best, st
    local where = CC.stations[btr.station] and CC.stations[btr.station].name or tostring(btr.station)
    local doorsNear = bd <= DOORS_M
    local function doors(slot, what)
        if not doorsNear then return ("the doors not heard (over %.0f m)"):format(DOORS_M) end
        local _, n = playSlot(slot, what)
        return "the doors: " .. n
    end
    local names
    if st == "run" then
        stopSlot(O.loops)
        O.loops, names = playSlot(OUTSIDE.run, "a train running")
    elseif st == "open" then
        stopSlot(O.loops)
        O.loops = nil
        local n1 = ""
        if prev == "run" then local _, n0 = playSlot(OUTSIDE.stop, "a train stops") n1 = n0 .. "; " end
        names = n1 .. doors(OUTSIDE.doorsOpen, "a train's doors open")
    else
        names = doors(OUTSIDE.doorsClose, "a train's doors close")
    end
    log("outside: the %s's train %.0f m away %s %s: %s", CC.lines[best].name, bd, st == "run" and "running to" or
        (st == "open" and "standing at" or "closing its doors at"), where, names)
end

--- 1.1.7: the sound check -- every sound NCART can use, one after another, each named on the screen and in the log:
--- the player says which they heard (/ncart_sounds; the server's ncart_soundcheck <player>)
local SOUND_CHECK = {
    { "ui_metro_open", "the stop list opening (the game's own menu sound: a control)", 4.2, d2 = true },
    { "v_metro_ue_int_enter", "inside the game's metro train: standing", 5.0, loop = true },
    { "v_metro_ue_int_speed_up", "inside the game's metro train: pulling away, running", 6.0, loop = true },
    { "v_metro_ue_int_slow_down", "inside the game's metro train: slowing down", 6.0, loop = true },
    { "v_metro_ue_int_exit", "inside the game's metro train: the end", 2.0 },
    { "v_metro_default_traffic_01_start", "the game's metro train outside, running", 6.0, loop = true,
      stop = "v_metro_default_traffic_01_stop" },
    { "amb_g_city_el_vehicles_train_01_rnd_01", "the city's trains in the distance", 8.0, loop = true },
    { "q306_sc_09_monorail_start", "a monorail pulling away and running", 7.0, loop = true },
    { "q306_sc_09_monorail_stop", "a monorail braking to a stop", 11.2 },
    { "q306_sc_09_monorail_entrance", "a monorail coming in", 7.3 },
    { "q306_02a_cosmodrome_train_approach", "a train approaching", 8.8 },
    { "q306_02a_cosmodrome_train_loop", "a train running", 6.0, loop = true, stop = "q306_02a_cosmodrome_train_loop_stop" },
    { "q306_02a_cosmodrome_train_passingby_short", "a train passing by", 4.9 },
    { "sq027_sc_04_train_start", "a big train running", 6.0, loop = true, stop = "sq027_sc_04_train_stop" },
    { "q003_intro_conveyor_train_driveby_oneshot", "a train driving by", 9.6 },
    { "dev_doors_metro_station_open", "station doors opening", 1.6 },
    { "dev_doors_metro_station_close", "station doors closing", 1.6 },
    { "q306_sc_09_monorail_open", "monorail doors opening", 2.0 },
    { "q306_sc_09_monorail_close", "monorail doors closing", 2.0 },
}
S.soundCheckList = SOUND_CHECK

-- ------------------------------------------------------------------ the trains
--- the frames of a train's cars (Open77.frames), from the same poses as its props in the same frame: the riders seated in
--- them sit in the car this game draws, wherever it is drawn
local frameNote = nil
local function framesPut(lid, us)
    if not FR then return end
    for _, q in ipairs(us) do
        local ok, done, why = pcall(FR.set, CC.frameName(lid, q.u), CC.carFrame(q))
        if not ok or done == false then
            local w = tostring(ok and why or done)
            if w ~= frameNote then frameNote = w failed("a car's frame for its seated riders", w) end
        end
    end
end

local function framesIn(lid)
    if not FR or type(FR.clear) ~= "function" then return end
    for u = 0, CC.UNITS - 1 do pcall(FR.clear, CC.frameName(lid, u)) end
end

--- a train's props at its units' poses -- a prop put away (S.parked) PARK_DOWN under its place
local function propsPlace(ids, us)
    for _, p in ipairs(ids) do
        local q = us[p.u + 1]
        if q then
            local z = q.z - (S.parked[p.id] and PARK_DOWN or 0.0)
            local ok, done, why = pcall(PR.setTransform, p.id, { position = { x = q.x, y = q.y, z = z }, yaw = q.yaw,
                                                                 pitch = q.pitch })
            if ok and done ~= false then S.stats.moves = S.stats.moves + 1 else failed("moving a train", ok and why or done) end
        end
    end
end

--- a train's props made: every unit's parts (CC.PARTS) at its pose, dz under it
local function propsMake(us, dz, what)
    local ids = {}
    for _, q in ipairs(us) do
        for _, part in ipairs(CC.PARTS) do
            local ok, id, why = pcall(PR.create, { model = part, position = { x = q.x, y = q.y, z = q.z - (dz or 0.0) },
                                                   yaw = q.yaw, pitch = q.pitch, appearance = CC.APPEARANCE, collision = false })
            if ok and id then
                ids[#ids + 1] = { id = id, u = q.u }
                S.stats.made = S.stats.made + 1
            else
                S.stats.failed = S.stats.failed + 1
                failed("making " .. what, ok and why or id)
            end
        end
    end
    return ids
end

local function riding() local r = S.ride return r ~= nil and r.g ~= nil and not r.off and not r.noView end

--- a train comes into view: its props. 1.1.6: while this game rides a running train it holds new bodies back (every
--- move of the rider's body): a train that comes into view then takes a spare set made at the station
local function trainOut(lid, T)
    local tr = CC.trainAt(lid, T)
    local us = CC.unitsAt(lid, tr.s, tr.par)
    local ids, how
    if riding() and #S.spares > 0 then
        ids = table.remove(S.spares)
        for _, p in ipairs(ids) do S.parked[p.id] = nil end
        S.stats.reused = S.stats.reused + 1
        how = "a spare set, made at the station"
    else
        ids = propsMake(us, 0.0, "the " .. CC.lines[lid].name .. "'s train")
        how = riding() and "made now: drawn once the game lets new bodies in" or "made"
    end
    S.trains[lid] = { ids = ids, frame = 0 }
    S.stats.out = S.stats.out + 1
    propsPlace(ids, us)
    framesPut(lid, us)
    return #ids, tr, how
end

--- a train goes out of view: its props removed -- 1.1.6: while the ride runs, kept (put away) as a spare set
local function trainIn(lid, tr)
    local t = S.trains[lid]
    if not t then return nil end
    S.trains[lid] = nil
    S.stats.gone = S.stats.gone + 1
    framesIn(lid)
    if tr and riding() and #S.spares < SPARES_MAX and #t.ids == CC.UNITS * #CC.PARTS then
        for _, p in ipairs(t.ids) do S.parked[p.id] = true end
        propsPlace(t.ids, CC.unitsAt(lid, tr.s, tr.par))
        S.spares[#S.spares + 1] = t.ids
        S.stats.spared = S.stats.spared + 1
        return "kept, put away under the ground, for the next train that comes into view"
    end
    for _, p in ipairs(t.ids) do
        S.parked[p.id] = nil
        local ok, done, why = pcall(PR.remove, p.id)
        if ok and done ~= false then S.stats.removed = S.stats.removed + 1 else failed("removing a train", ok and why or done) end
    end
    return "removed"
end

local function trainMove(lid, tr)
    local t = S.trains[lid]
    local us = CC.unitsAt(lid, tr.s, tr.par)
    propsPlace(t.ids, us)
    framesPut(lid, us)
end

--- 1.1.6: the spare train sets kept under the rider's car (every FAR_FRAMES frames) -- and let go at the ride's end
local function sparesUnder(p)
    if #S.spares == 0 or not p then return end
    S.spareTick = (S.spareTick or 0) + 1
    if S.spareTick % FAR_FRAMES ~= 0 then return end
    for _, set in ipairs(S.spares) do
        for _, q in ipairs(set) do
            pcall(PR.setTransform, q.id, { position = { x = p.x, y = p.y, z = p.z - PARK_DOWN }, yaw = 0.0, pitch = 0.0 })
        end
    end
end

local function sparesIn(why)
    if #S.spares == 0 then return end
    local n, sets = 0, #S.spares
    for _, set in ipairs(S.spares) do
        for _, q in ipairs(set) do
            S.parked[q.id] = nil
            local ok, done = pcall(PR.remove, q.id)
            if ok and done ~= false then S.stats.removed = S.stats.removed + 1 n = n + 1 end
        end
    end
    S.spares = {}
    log("the spare train set(s) removed (%s): %d set(s), %d prop(s)", why, sets, n)
end

--- the spare sets' props the game has drawn (Open77.props.list: rendered), of all of them
local function sparesDrawn()
    if not PR or type(PR.list) ~= "function" then return nil, 0 end
    local want, n = {}, 0
    for _, set in ipairs(S.spares) do for _, q in ipairs(set) do want[tostring(q.id)] = true n = n + 1 end end
    if n == 0 then return 0, 0 end
    local ok, list = pcall(PR.list)
    if not ok or type(list) ~= "table" then return nil, n end
    local drawn = 0
    for _, e in ipairs(list) do if type(e) == "table" and want[tostring(e.id)] and e.rendered then drawn = drawn + 1 end end
    return drawn, n
end

--- every line's train within DRAW_R of (px, py): out, moved; the others in. own: the rider's line (always moved)
local function stepTrains(px, py, pz, T, own)
    if not propsOk then return end                    -- a game without props: no trains (the ride goes on without them)
    S.frame = (S.frame or 0) + 1
    for _, lid in ipairs(CC.order) do
        local tr = CC.trainAt(lid, T)
        local x, y = CC.pathAt(lid, tr.s)
        local d2 = (x - px) ^ 2 + (y - py) ^ 2
        if lid == own or d2 <= DRAW_R * DRAW_R then
            if S.trains[lid] then
                if lid == own or d2 <= NEAR_R * NEAR_R or S.frame % FAR_FRAMES == 0 then trainMove(lid, tr) end
            else
                local n, _, how = trainOut(lid, T)
                log("the %s's train comes into view (%s %s, %.0f m away): %d props (%s)", CC.lines[lid].name,
                    tr.state == "dwell" and "standing at" or "running to", CC.stations[tr.station].name, math.sqrt(d2), n, how)
            end
        elseif S.trains[lid] then
            local how = trainIn(lid, tr)
            log("the %s's train goes out of view (%.0f m away): its props %s", CC.lines[lid].name, math.sqrt(d2), tostring(how))
        end
    end
end

local function allIn(why)
    local n = 0
    for lid in pairs(S.trains) do trainIn(lid) n = n + 1 end
    if n > 0 then log("the trains go in (%s): %d removed", why, n) end
end

-- ------------------------------------------------------------------ the prompt
local function mmss(s)
    s = math.max(0, math.floor(s + 0.5))
    return ("%d:%02d"):format(s // 60, s % 60)
end

--- the lines calling at a station and when: "City Loop now (17 s) - Watson Line 4:12"
local function callingText(sid, T)
    local parts = {}
    local standing = {}
    for _, d in ipairs(CC.standingAt(sid, T)) do standing[d.line] = d end
    for _, lid in ipairs(CC.stations[sid].lines) do
        local d = standing[lid]
        if d and d.doors then
            parts[#parts + 1] = ("%s here (%d s)"):format(CC.lines[lid].name, math.floor(d.left - CC.doorsClose))
        else
            local best = math.huge
            for _, j in ipairs(CC.stopsOf(CC.lines[lid], sid)) do
                local Tn = CC.nextDwell(lid, j, T, false)
                if Tn and Tn - T < best then best = Tn - T end
            end
            parts[#parts + 1] = ("%s in %s"):format(CC.lines[lid].name, mmss(best))
        end
    end
    return table.concat(parts, "  -  ")
end

--- where the station's card stands: in its hall at the arrival marker (the game's own, where its NCART sets a rider
--- down); on a platform -- the halls are often far under the platforms (Downtown North's 67 m) -- over the train's spot
--- nearest the player. And which of them (the card is made again when the player goes from one to the other)
local function promptAt(sid, where, px, py)
    local st = CC.stations[sid]
    if where == "platform" and px then
        local best, bk, bd = nil, nil, math.huge
        for k, p in pairs(st.platforms) do
            local d = (p[1] - px) ^ 2 + (p[2] - py) ^ 2
            if d < bd then best, bk, bd = p, k, d end
        end
        if best then return { x = best[1], y = best[2], z = best[3] + 2.2 }, "platform " .. tostring(bk) end
    end
    local a = st.arrival
    return { x = a[1], y = a[2], z = a[3] + 1.7 }, "hall"
end

local function setPrompt(sid, T, where, px, py)
    if not AN or type(AN.create) ~= "function" then return end
    if not sid then
        if S.prompt then
            if type(AN.remove) == "function" then pcall(AN.remove, S.prompt) else pcall(AN.update, S.prompt, { visible = false }) end
            S.prompt, S.promptFor, S.promptText, S.promptSpot = nil, nil, nil, nil
        end
        return
    end
    local pos, spot = promptAt(sid, where, px, py)
    local st = CC.stations[sid]
    local j = S.journey
    local sub, key
    if j and not j.inTrain then
        local g = j.legs[j.leg or 1]
        -- that leg's train has come and gone: the rider is being set down (the server's word on the next train, or the
        -- journey's end, follows): no card meanwhile
        if not g or T > g.Tb + 1.0 then setPrompt(nil, T) return end
        sub, key = ("Your train: the %s to %s in %s"):format(CC.lines[g.line].name, CC.stations[g.to].name,
            mmss(g.Tb - T)), nil
    else
        sub, key = callingText(sid, T) .. "  -  E: choose your stop", "E"
    end
    local first = st.lines[1]
    local pres = { label = ("NCART  %s"):format(st.name), sublabel = sub, key = key, color = "#F2F6F8",
                   accent = CC.lines[first] and CC.lines[first].color or "#E8B04A", background = "#07101CF0" }
    local text = pres.label .. "|" .. pres.sublabel .. "|" .. tostring(key)
    if S.prompt and (S.promptFor ~= sid or S.promptSpot ~= spot) then setPrompt(nil, T) end
    if not S.prompt then
        local ok, h, why = pcall(AN.create, { render = "card", position = pos, maxDistance = CC.HALL_R + 10.0,
                                              tag = "city-prompt", presentation = pres })
        if ok and h then
            S.prompt, S.promptFor, S.promptText, S.promptSpot = h, sid, text, spot
            log("the prompt at %s (%s, its %s): %s", st.name, sid, spot, sub)
        else
            failed("the prompt", ok and why or h)
        end
    elseif text ~= S.promptText then
        local ok, done, why = pcall(AN.update, S.prompt, { presentation = pres })
        if ok and done ~= false then S.promptText = text else failed("updating the prompt", ok and why or done) end
    end
end

-- ------------------------------------------------------------------ the stop list and the strip (NativeUI)
local ui, uiWhy = nil, nil
local veil = { on = false, at = 0, note = nil, gen = 0 }    -- 1.1.2: NCART's own black veil (veilFade, below)
local function nativeUi()
    return type(Open77) == "table" and type(Open77.ui) == "table" and type(Open77.ui.create) == "function"
end

local function doc()
    if ui then return ui end
    if not nativeUi() then uiWhy = "no NativeUI (Open77.ui) in this game" return nil end
    local ok, d, why = pcall(Open77.ui.create, {
        document = DOC, layer = "menu", zIndex = 30, visible = false,
        models = { city = { mode = "", color = "#E8B04A", here = "", calling = "", rows = {}, sel = 0,
                            what = "", eta = "", route = "", now = "", pct = 0, keys = "" } },
        events = { city = { "pick" } },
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
    if not S.pick.chosen then play2d(EV.uiClose) end
    S.pick = nil
    if ui then
        pcall(function()
            ui:blur()
            if S.ride or S.journey then ui:merge("city", { mode = "ride" })
            else ui:merge("city", { mode = "" }) if not veil.on then ui:hide() end end
        end)
    end
    log("the stop list closed (%s)", why)
end

local function rowsFor(from, T)
    local rows = {}
    local direct, other = {}, {}
    for _, sid in ipairs(CC.stationOrder) do
        if sid ~= from then
            local plan = CC.journey(from, sid, T)
            if plan then
                local first = plan.legs[1]
                local via = {}
                for i = 1, #plan.legs - 1 do via[#via + 1] = CC.stations[plan.legs[i].to].name end
                local row = { id = sid, name = CC.stations[sid].name, color = CC.lines[plan.legs[#plan.legs].line].color,
                              eta = mmss(plan.seconds), via = #via > 0 and ("change at " .. table.concat(via, ", ")) or "",
                              group = "", legs = #plan.legs, first = first.line }
                if #plan.legs == 1 then direct[#direct + 1] = row else other[#other + 1] = row end
            end
        end
    end
    table.sort(direct, function(a, b) return a.first < b.first or (a.first == b.first and a.name < b.name) end)
    table.sort(other, function(a, b) return a.name < b.name end)
    local lastLine = nil
    for _, r in ipairs(direct) do
        if r.first ~= lastLine then r.group = CC.lines[r.first].name:upper() lastLine = r.first end
        rows[#rows + 1] = r
    end
    for i, r in ipairs(other) do
        if i == 1 then r.group = "WITH A CHANGE" end
        rows[#rows + 1] = r
    end
    return rows
end

local function choose(i)
    local p = S.pick
    if not p or not p.rows[i] then return end
    local row = p.rows[i]
    log("journey asked: %s (%s) -> %s (%s)", CC.stations[p.from].name, p.from, row.name, row.id)
    play2d(EV.uiSelect)
    p.chosen = true
    TriggerServerEvent("open77_ncart:board", { from = p.from, to = row.id })
    closePick("chose " .. row.id)
end

local function openPick(from, T)
    local d = doc()
    if not d then
        log("no stop list in this game (%s): /%s <station> rides from %s", tostring(uiWhy), CFG.command or "ncart", from)
        if type(Open77.notify) == "function" then pcall(Open77.notify, ("NCART: type /%s <station> to ride from here"):format(CFG.command or "ncart")) end
        return
    end
    local rows = rowsFor(from, T)
    S.pick = { from = from, rows = rows, sel = 1, opened = nowMs() }
    local st = CC.stations[from]
    local ok, err = pcall(function()
        d:merge("city", { mode = "pick", color = CC.lines[st.lines[1]].color, here = st.name, calling = callingText(from, T),
                          rows = rows, sel = 0 })
        d:show()
    end)
    if not ok then failed("showing the list", err) S.pick = nil return end
    local fok, freason = pcall(function() return d:focus() end)
    if not fok or freason == false then log("the list could not take the keyboard: %s", tostring(freason)) end
    play2d(EV.uiOpen)
    if not S.keysHooked then
        S.keysHooked = true
        pcall(function()
            d:on("keydown", function(e)
                if not S.pick then return end
                local k = e.key
                if k == "up" then
                    play2d(EV.uiBrowse)
                    S.pick.sel = math.max(1, S.pick.sel - 1)
                    d:set("city", "sel", S.pick.sel - 1)
                    d:scrollTo(".row.sel", "nearest", true)
                elseif k == "down" then
                    play2d(EV.uiBrowse)
                    S.pick.sel = math.min(#S.pick.rows, S.pick.sel + 1)
                    d:set("city", "sel", S.pick.sel - 1)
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
    log("the stop list open at %s: %d stations (%d without a change)", st.name, #rows,
        (function() local n = 0 for _, r in ipairs(rows) do if r.legs == 1 then n = n + 1 end end return n end)())
end

-- ------------------------------------------------------------------ the ride
-- 1.2.0: where each view stands (client/rig.lua: the stands, the walk, the look, the paced time)
local RIG = Ncart and Ncart.rig
local HALF_LEN = (CC and CC.UNIT_LEN or 20.747) / 2.0
local FLOOR = CC and (CC.FLOOR_DROP + CC.CAR_FLOOR) or 0.14        -- the car's floor over the deck its rider's body stands on
local WIN = { y = HALF_LEN - 0.9, up = 2.1, look = -1.91 }         -- the front window: this far ahead of the car's middle, over its floor
local OUT = { back = 12.5, up = 2.7, aim = 1.7, turn = 16.5 }      -- outside: on the rails this far from the train's end, this high over
                                       -- the deck, looking at its end car (this high on it); before it where there is less rail behind
local DIP_MS = 260                     -- a cut of a view to the train's other end: black this long before it
local SPOT_M, SPOT_DEG, SPOT_MS = 0.5, 60.0, 700       -- a standing rider's place is told once they have stopped there this long
local SELF_WAIT_MS = 600               -- the rider's own body is shown this long after the server seated it
S.sync = SYNC                          -- the view's step with the car (config viewSync); /ncart_sync 1..3 on this game
if RIG then RIG.walkConfig(WALK) end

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
    if ok and res ~= false then puppetHidden = hide
    else log("the avatar could not be %s: %s", hide and "hidden" or "shown again", tostring(ok and why or res)) end
end

--- the rider's own avatar on their screen: seated in its seat on this game too (the server seats the rider for everyone,
--- seats.showSelf) and seen from the aisle, the front and outside; never in the seat's own view (the view is its eyes) nor
--- while up (or still shown standing: r.poseUp), and hidden all ride when it is not seated here (as in 1.0)
local function selfShown(r)
    return r.showSelf == true and r.seatShown == true and not r.selfFailed and not r.standing and not r.poseUp and (r.view or 1) ~= 1
end

local function holdTurn(r, on)
    local P = type(Open77) == "table" and Open77.players or nil
    if type(P) ~= "table" or type(P.freezeRotation) ~= "function" then return end
    if not on and not r.turnHeld then return end
    local ok, res, why = pcall(P.freezeRotation, on)
    if ok and res ~= false then r.turnHeld = on
    elseif on then log("ride #%s: the mouse could not be kept from turning the body: %s", tostring(r.id), tostring(ok and why or res)) end
end

--- 1.1.2: NCART's own fade, a black veil over the screen in its own document, where Open77's screen transitions are not
--- available (2.51: "screen_unavailable"; the view's first frames in the train were seen 40 m off). Black at once, held
--- holdMs (or until veilRelease), then faded out.
local function veilOut()
    if not veil.on then return end
    veil.on = false
    local d = ui
    if not d then return end
    pcall(function() d:animate("#veil", { from = { opacity = 1 }, to = { opacity = 0 }, duration = 0.4, easing = "ease-out" }) end)
    local gen = veil.gen
    SetTimeout(450, function()                               -- the screen was held up for the veil alone: put away again
        if veil.gen == gen and not veil.on and not S.ride and not S.journey and not S.pick then pcall(function() d:hide() end) end
    end)
end
local function veilFade(why, holdMs, reason)
    local d = doc()
    if not d then return false end
    local ok, err = pcall(function()
        d:show()
        d:animate("#veil", { from = { opacity = 0 }, to = { opacity = 1 }, duration = 0.1, easing = "linear" })
    end)
    if not ok then failed("NCART's own fade (" .. why .. ")", err) return false end
    veil.on, veil.at, veil.gen = true, nowMs(), veil.gen + 1
    local gen = veil.gen
    SetTimeout(math.max(200, holdMs or 250) + 100, function() if veil.gen == gen then veilOut() end end)
    if veil.note ~= reason then
        veil.note = reason
        log("the fades: NCART's own black veil (Open77's screen transitions: %s)", tostring(reason))
    end
    return true
end
--- the view in the train is on, or the rider set down: the veil goes (two frames later)
local function veilRelease()
    if not veil.on then return end
    local gen = veil.gen
    SetTimeout(120, function() if veil.gen == gen then veilOut() end end)
end

--- veilMs: how long NCART's own veil may hold where it stands in (veilRelease lets it go sooner); outMs: black after this long
local function fade(why, holdMs, veilMs, outMs)
    local SC = type(Open77) == "table" and Open77.screen or nil
    if type(SC) ~= "table" or type(SC.transition) ~= "function" then
        if veilFade(why, veilMs or holdMs or 2500, "not in this game") then return true end
        failed("the fade (" .. why .. ")", "no screen transitions in this game, no NCART screen")
        return false
    end
    local ok, id, err = pcall(SC.transition, "fade", { durationMs = outMs or (holdMs and 300 or 400), holdMs = holdMs or 250,
                                                       fadeInMs = outMs and 250 or 450 })
    if not ok or not id then                                 -- 2.51: "screen_unavailable" (said once, by the veil)
        local w = tostring(ok and err or id)
        if veilFade(why, veilMs or holdMs or 2500, w) then return true end
        failed("the fade (" .. why .. ")", w)
        return false
    end
    return true
end

-- ---- where each view stands
--- the train's two cars at pose p, and which of them leads
local function carsOf(p)
    local us = CC.unitsAt(p.line, p.s, p.par)
    return us, us[1].sgn > 0 and 1 or 2
end

--- the view outside stands on the rails behind the train -- or before it while it has less than OUT.turn m of rail behind it
--- (it has just turned round at the end of its line): "behind" or "ahead"
local function outsideOf(p)
    local d = CC.railBehind(p.line, p.s)
    return (d and d < OUT.turn) and "ahead" or "behind"
end

--- what the front window's view and the one outside hang on at pose p: the train's car (u) they stand in or look at. The
--- same car before and after the train turns round at its line's end (the view stays); another one: a cut
local function viewCar(r, p)
    local v = r.view or 1
    if r.standing or v < 3 then return nil end
    local us, lead = carsOf(p)
    if v == 4 and outsideOf(p) == "behind" then lead = 3 - lead end
    return us[lead].u
end

--- view v's stand, the rider's car at pose p: the body's place and the view on it (client/rig.lua)
local function standAt(r, p)
    if r.standing and r.walk then return RIG.walkStand(r.walk, p, FLOOR) end
    local v = r.view or 1
    local ly, lu = r.look and r.look.yaw or 0.0, r.look and r.look.up or 0.0        -- the rider looking round (the mouse)
    local side = (r.seat and r.seat.side or 1) >= 0 and 1 or -1
    local j = r.seat and r.seat.j or 4
    if v == 1 then                                           -- the rider's own seat, looking across and a little ahead
        return RIG.inCar(p, { x = side * CC.SEATS.x, y = CC.seatY(j), z = FLOOR + 1.15 }, side * CC.SEATS.yaw + ly, -0.86 + lu)
    elseif v == 2 then
        if r.showSelf and not r.selfFailed then              -- standing in the aisle, turned to the rider's own seat
            local sx, sy = side * (tonumber(SEATS.x) or CC.SEAT_POSE.x), CC.seatY(j)
            local ahead = sy + AISLE_BACK_M <= HALF_LEN - 3.0            -- room ahead of the seat: look back at it; else ahead
            local cx, cy = -side * 0.35, ahead and (sy + AISLE_BACK_M) or (sy - AISLE_BACK_M)
            return RIG.inCar(p, { x = cx, y = cy, z = FLOOR + 1.62 }, RIG.atan2d(-(sx - cx), sy - cy) + ly, -11.0 + lu)
        end
        return RIG.inCar(p, { x = 0.0, y = -7.5, z = FLOOR + 1.62 }, ly, -2.92 + lu)      -- ... at its back, looking along the car
    end
    local us, lead = carsOf(p)
    if v == 3 then                                           -- the front window: the leading car's, looking the way it runs
        local q = us[lead]
        local dx, dy, dz = CC.deckOf(q)
        return RIG.inCar({ deckX = dx, deckY = dy, deckZ = dz, hdg = q.hdg, pitch = q.pitch },
            { x = 0.0, y = WIN.y, z = FLOOR + WIN.up }, ly, WIN.look + lu)
    end
    -- outside: on the rails the train has just run over (nothing stands there), looking along at its end car
    local behind = outsideOf(p) == "behind"
    local x, y, z = CC.wayAt(p.line, p.s + (behind and -1.0 or 1.0) * (CC.LENGTH / 2.0 + OUT.back))
    local q = us[behind and 3 - lead or lead]
    local dx, dy = q.mx - x, q.my - y
    local pitch = RIG.atan2d((q.mz + OUT.aim) - (z + OUT.up), math.sqrt(dx * dx + dy * dy))
    local st = RIG.onWay(x, y, z - CC.FLOOR_DROP, RIG.atan2d(dy, dx), OUT.up, 0.0, pitch)
    st.rot = { yaw = ly, pitch = pitch + lu, roll = 0.0 }
    return st
end

--- the front window's view and the one outside when they change ends (the train turns round, or has room behind it again): a
--- cut, under a moment of black
local function viewCut(r, p, T)
    local now = viewCar(r, p)
    if not now then r.window, r.dipFor = nil, nil return end
    if r.window and now ~= r.window then
        r.viewSkip = math.max(r.viewSkip or 0, 3)
        r.look = RIG.lookNew(nowMs())
        log("ride #%s: the view (%s) goes to the train's other end (car %d)", tostring(r.id), VIEWS[r.view or 1], now + 1)
    end
    r.window = now
    if now == r.dipFor then r.dipFor = nil end
    local soon = viewCar(r, CC.rideAt(r.g, r.unit, T + DIP_MS / 1000.0))
    if soon ~= now and r.dipFor ~= soon then
        r.dipFor = soon
        fade("the view's cut", 160, DIP_MS + 160, DIP_MS - 60)
    end
end

-- ---- the rider's car: its props
local function propPut(id, x, y, z, yaw, pitch)
    local ok, done, why = pcall(PR.setTransform, id, { position = { x = x, y = y, z = z }, yaw = yaw, pitch = pitch or 0.0 })
    if not ok or done == false then failed("moving the car's interior", ok and why or done) end
end

local function propMake(o, what)
    local ok, id, why = pcall(PR.create, o)
    if ok and id then return id end
    failed("making " .. what, ok and why or id)
    return nil
end

--- this game's own car round the rider: the interior
local function carsAt(r, p)
    if not propsOk then return end
    local yaw = (p.hdg - 90.0) % 360
    local x, y, z = RIG.onCar(p, 0.0, INT_AHEAD, INT_UP)
    if r.intAway then z = z - PARK_DOWN end
    if not r.interior and not r.noInterior then
        r.interior = propMake({ model = INTERIOR, kind = "prop", position = { x = x, y = y, z = z }, yaw = yaw,
                                pitch = p.pitch, collision = false }, "the car's interior")
        if r.interior then log("ride #%s: the car's interior is out (%s)", tostring(r.id), tostring(r.interior))
        else r.noInterior = true end
    end
    if r.interior then propPut(r.interior, x, y, z, yaw, p.pitch) end
end

local function carsIn(r)
    if r.interior then pcall(PR.remove, r.interior) r.interior = nil end
end

--- 1.1.2: the rider's own car: its outside (the train's own props of that unit) hidden while the view is inside the car --
--- the metro interior is drawn there, and the two floors and sets of walls over each other flickered -- and the interior
--- hidden from outside. Done when the view or the train changes, not every frame. 1.1.6: put away under the ground (the
--- props are placed so every frame), no longer hidden: a prop shown again is a new body, and the game holds new bodies
--- back while it moves the rider with a running train (the outside never came back in the view outside, 2026-12-09)
local function ownShell(r, off)
    if not propsOk or not r.g then return end
    local inside = not off and (r.standing == true or (r.view or 1) ~= 4)
    local t = S.trains[r.g.line]
    if inside == r.shellInside and t == r.shellTrain then return end
    local n = 0
    for _, pr in ipairs(t and t.ids or {}) do
        if pr.u == r.unit then
            S.parked[pr.id] = inside or nil
            n = n + 1
        end
    end
    r.intAway = not (inside or off)
    r.shellInside, r.shellTrain = inside, t
    log("ride #%s: the car's outside %s (%d prop(s)), its interior %s", tostring(r.id),
        inside and "put away under the ground while the view is inside" or "shown", n,
        (inside or off) and "shown" or "put away under the ground (the view outside)")
end

local function propsDrawn(ids)
    if not PR or type(PR.list) ~= "function" then return nil end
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

-- ---- the ride's measures (the game's log every 10 s and over the whole ride)
local function tmNew()
    return { n = 0, moves = 0, stills = 0, refused = 0, lag = { [0] = 0, [1] = 0, [2] = 0 }, unmatched = 0, offMax = 0.0,
             offSum = 0.0, offN = 0, over = 0, stepMax = 0.0, slow = 0, frameMax = 0, since = nowMs(),
             paceOff = 0.0, uneven = 0.0, uN = 0, stepSum = 0.0, stepN = 0, turnMax = 0.0, pitchMax = 0.0 }
end
local function tmAdd(r, fn) fn(r.tm) fn(r.tmAll) end
local function tmReport(r, final)
    local m = final and r.tmAll or r.tm
    if not m or m.n == 0 then return end
    local head = final and "over the whole ride" or ("over the last %.0f s"):format((nowMs() - m.since) / 1000)
    if r.body == "client" or m.moves > 0 then
        log("ride #%s: the body %s: %d frame(s), moved with the car in %d, standing in %d, %d move(s) refused; the drawn view "
            .. "against the car: at most %.2f m off (on average %.2f m, %d frame(s) over 0.25 m); the move the game drew: the same "
            .. "frame's %d, the one before %d, two before %d, not told %d (in use: %s); the largest frame step of the view %.2f m; "
            .. "frames over 100 ms: %d (the longest %d ms); sync %d", tostring(r.id), head, m.n, m.moves, m.stills, m.refused, m.offMax,
            m.offN > 0 and m.offSum / m.offN or 0.0, m.over, m.lag[0], m.lag[1], m.lag[2], m.unmatched,
            r.lagL == 0 and "the same frame's" or (r.lagL == 1 and "the one before" or "two before"), m.stepMax, m.slow, m.frameMax,
            S.sync)
    end
    if m.stepN > 0 then
        log("ride #%s: the car %s: %.2f m a frame on average, %.3f m from one frame's step to the next; it turned at most %.1f "
            .. "degrees a second, climbed at most %.1f degrees; the paced time at most %.0f ms off the clock, %d jump(s) back to it "
            .. "in the ride", tostring(r.id), head, m.stepSum / m.stepN, m.uN > 0 and m.uneven / m.uN or 0.0, m.turnMax, m.pitchMax,
            m.paceOff * 1000, r.pace.snaps)
    end
    if not final then r.tm = tmNew() end
end

--- which move did the game draw last frame? The view it drew (Open77.camera.view) against where each recent move put the
--- body (and the eye on it): the same frame's (L 0), the one before (1), two before (2). Also how far the drawn view was from
--- where this game had it stand (a shake)
local function measureClient(r, C)
    local fr = r.frames
    if #fr < 4 or type(C.view) ~= "function" then return end
    local okV, v = pcall(C.view)
    local vp = okV and type(v) == "table" and type(v.position) == "table" and v.position or nil
    if not vp or type(vp.x) ~= "number" then return end
    local last = fr[#fr]
    if r.lastVp then
        local step = RIG.d3(vp, r.lastVp)
        if (r.viewSkip or 0) == 0 then tmAdd(r, function(m) if step > m.stepMax then m.stepMax = step end end) end
    end
    r.lastVp = { x = vp.x, y = vp.y, z = vp.z }
    if (r.viewSkip or 0) > 0 then
        r.viewSkip = r.viewSkip - 1
        return
    end
    local qd = r.reqOf[last.drawn]
    if qd and last.off then
        local off = RIG.d3(vp, RIG.onBody(qd.x, qd.y, qd.z, qd.yaw, last.off))
        tmAdd(r, function(m)
            m.offN, m.offSum = m.offN + 1, m.offSum + off
            if off > m.offMax then m.offMax = off end
            if off > 0.25 then m.over = m.over + 1 end
        end)
    end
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

--- the body to its stand st this frame, when it moves (a standing car's body stays put, so the game can bring new bodies in).
--- True when moved or standing, false when the move was refused. p, T: the car's pose the stand is of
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

--- the camera to its stand st: on the body (this game moves it: an offset and a turn on it, set when they change) or in the
--- world (the server moves the body: the eye where the body would be). True when it was set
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

local sitDown                                        -- 1.1.5 (below): a standing rider sat down again
local function bodyToServer(r, C, why, told)
    if r.body ~= "client" then return end
    if r.standing then sitDown(r, "the server moves the body") end
    r.body = "server"
    if type(C.detachFrom) == "function" then pcall(C.detachFrom, r.cam) end
    r.camOff, r.camRot = nil, nil
    holdTurn(r, false)
    log("ride #%s: the server moves the body from now on (%s)%s", tostring(r.id), tostring(why), told and "" or "; the server is told")
    if not told then TriggerServerEvent("open77_ncart:body", { id = r.id, mode = "server", why = tostring(why):sub(1, 160) }) end
end

local function rideOff(r, why, cut)
    if not r or r.off then return end
    if r.standing then sitDown(r, "the ride ends") end
    r.off = true
    r.looping = false
    r.stopBody = true
    local C = camApi()
    if C and r.cam then
        if hold(C, r) and type(C.deactivate) == "function" then
            pcall(C.deactivate, { blendMs = (not cut and why == "arrived") and 500 or 0 })
        end
        if type(C.destroy) == "function" then pcall(C.destroy, r.cam) end
    end
    r.cam = nil
    if r.snd then
        cabinOff(r, why)
        -- 1.1.7: off the train while it stands, its doors already heard opening in the car: not again from outside
        outside.seed = r.g and r.g.line or r.line
    end
    ownShell(r, true)
    carsIn(r)
    sparesIn("the ride ends")
    holdTurn(r, false)
    hidePuppet(false)
    log("ride #%s: the view in the train let go (%s%s) after %.0f s, %d time(s) taken back, view %s, the body moved by %s",
        tostring(r.id), tostring(why), cut and ", a cut under the fade" or "", (nowMs() - r.at) / 1000, r.retaken or 0,
        VIEWS[r.view or 1], r.body == "client" and "this game" or "the server")
    if r.tmAll then tmReport(r, true) end
end

-- ---- standing up and walking in the car
-- 1.1.5: G stands the rider up in the moving car; 1.1.6: the view is the ride's own camera at a standing rider's eyes, turned
-- by the mouse and walked by the keys within CC.WALK (the aisle and the door bays; the benches, walls, doors and the car's ends
-- hard edges), the body left where the seated ride keeps it. 1.2.0: by client/rig.lua -- the floor under them is the car's own,
-- also on a climb -- and where they stop is told to the server: the others see them stand there.
local function walkFrame(r)
    local w = r.walk
    local now = nowMs()
    local walking = RIG.walkStep(w, now, CC.walkClamp, function(text) log("ride #%s: %s", tostring(r.id), text) end)
    if now - w.since >= TM_EVERY_MS then log("ride #%s: %s", tostring(r.id), RIG.walkReport(w, now, false)) end
    if walking or now - w.stopped < SPOT_MS or now - (w.told or 0) < 1000 then return end
    local s = w.spot
    if s and math.abs(s.x - w.x) + math.abs(s.y - w.y) < SPOT_M and math.abs(RIG.wrap180(s.yaw - w.yaw)) < SPOT_DEG then return end
    w.spot, w.told = { x = w.x, y = w.y, yaw = w.yaw }, now
    TriggerServerEvent("open77_ncart:stand", { id = r.id, up = true, x = w.x, y = w.y, yaw = w.yaw })
end

--- one frame of the ride: the body, the view, the car's props and the trains. The car, the view, the body and the sounds take
--- the paced time (1.1.8; RIG.pace); in the ride the trains outside take it too
local function rideFrame(r, C, TV)
    local Tc = clockT()
    local T = RIG.pace(r.pace, Tc, nowMs())
    local okP, p = pcall(CC.rideAt, r.g, r.unit, T)
    if not okP or not p then failed("reckoning the ride", p) return end
    local lp, dT = r.pose, r.lastT and T - r.lastT or 0.0
    r.pose, r.lastT = p, T
    local fms = nowMs() - (r.frameAt or nowMs())
    r.frameAt = nowMs()
    local step = lp and RIG.d3(p, lp) or nil
    tmAdd(r, function(m)
        m.n = m.n + 1
        if fms > m.frameMax then m.frameMax = fms end
        if fms > 100 then m.slow = m.slow + 1 end
        m.paceOff = math.max(m.paceOff, math.abs(Tc - T))
        if step and step < 15.0 then
            if m.last then m.uneven, m.uN = m.uneven + math.abs(step - m.last), m.uN + 1 end
            m.last = step
            m.stepSum, m.stepN = m.stepSum + step, m.stepN + 1
            if dT > 0.004 then m.turnMax = math.max(m.turnMax, math.abs(RIG.wrap180(p.hdg - lp.hdg)) / dT) end
        end
        m.pitchMax = math.max(m.pitchMax, math.abs(p.pitch or 0.0))
    end)
    if r.standing then walkFrame(r)
    elseif r.look and RIG.lookStep(r.look, nowMs(), 150.0, -60.0, 60.0) and not r.lookSaid then
        r.lookSaid = true
        log("ride #%s: looking round by %s", tostring(r.id), tostring(r.look.src))
    end
    viewCut(r, p, T)
    if r.snd then cabinSounds(r, T) end
    if r.body == "client" then
        measureClient(r, C)
        -- 1.1.2: the body (and the view on it) against the car. The car's props are drawn a frame after they are placed:
        -- sync 1 puts the body where the car was placed the tick before (the car as drawn now); 2 both on this tick's pose
        -- (1.1.0); 3 the car a tick behind the body
        local pb, Tb = p, T
        if S.sync == 1 and r.carPrev then pb, Tb = r.carPrev.p, r.carPrev.T end
        local st = standAt(r, pb)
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
        ownShell(r)
        carsAt(r, cp)
        stepTrains(cp.x, cp.y, cp.z, cT, r.g.line)
        sparesUnder(cp)
        r.carPrev, r.bodyPrev = { p = cp, T = cT }, { p = pb, T = Tb }
    else
        -- the server moves the body, the view is set in the world: it shows a frame late, so do the props (the frame
        -- before's pose)
        local prev = r.prevPose or { p = p, T = T }
        ownShell(r)
        carsAt(r, prev.p)
        stepTrains(prev.p.x, prev.p.y, prev.p.z, prev.T, r.g.line)
        sparesUnder(prev.p)
        camStep(r, C, standAt(r, p))
        r.prevPose = { p = p, T = T }
    end
end

--- the view in the car: attached to the body (this game moves it) or placed in the world; withBody: the rider's own body
--- drawn too (Open77's thirdPersonBody: the body seated in its seat, seen from the views off the seat)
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

--- the view drawn with the rider's own body refused or lost (1.1.3: Open77's stand-in body not ready, lost, or the seated
--- pose holding the view -- 2026-12-09 at 13 frames a second): the view without it, the body hidden here from now on (the
--- others still see it seated)
local function camPlain(r, C, T, why)
    r.selfFailed = true
    local st = standAt(r, CC.rideAt(r.g, r.unit, T))
    local id, err = camMake(r, C, st, false)
    log("ride #%s: the view with the rider's own body %s: the view without it (%s)", tostring(r.id), why,
        id and "made" or ("NOT made: " .. tostring(err)))
    if id then
        if r.cam and type(C.destroy) == "function" then pcall(C.destroy, r.cam) end
        r.cam = id
    end
    hidePuppet(true)
    return id ~= nil, err
end

local function rideLoop(r)
    local C = camApi()
    local TV = travelApi()
    local lastCheck, misses = 0, 0
    r.looping = true
    while S.ride == r and not r.off and not S.stopped do
        local okF, err = pcall(rideFrame, r, C, TV)
        if not okF then failed("a frame of the ride", err) end
        local T = clockT()
        if nowMs() - (r.tm and r.tm.since or nowMs()) >= TM_EVERY_MS then
            tmReport(r, false)
            if #S.spares > 0 then
                local drawn, n = sparesDrawn()
                log("ride #%s: spare train sets put away: %d (%s of %d props drawn by the game); reused %d time(s)", tostring(r.id),
                    #S.spares, tostring(drawn or "?"), n, S.stats.reused)
            end
        end
        if nowMs() - lastCheck >= 500 then
            lastCheck = nowMs()
            if not hold(C, r) then
                if r.camBody then camPlain(r, C, T, "did not hold") end
                local ok, why = activate(C, r, 0)
                if ok then
                    r.retaken = (r.retaken or 0) + 1
                    misses = 0
                    r.viewSkip = math.max(r.viewSkip or 0, 2)
                    log("ride #%s: the view was taken back into the car (%d)", tostring(r.id), r.retaken)
                else
                    misses = misses + 1
                    if misses >= LOST_AFTER then
                        log("ride #%s: the view is lost (%s)", tostring(r.id), tostring(why))
                        TriggerServerEvent("open77_ncart:lost", { id = r.id, why = tostring(why) })
                        rideOff(r, "lost: " .. tostring(why))
                        return
                    end
                end
            end
            if T > r.g.Ta + 30.0 then
                log("ride #%s: no word from the server %.0f s after the arrival: letting go", tostring(r.id), T - r.g.Ta)
                rideOff(r, "no end from the server")
                S.ride = nil
                return
            end
        end
        Wait(Ncart.frameMs or 0)
    end
    r.looping = false
end

--- the server's start of a leg: true and the body's mover ("client": this game), or false and why
local function rideOn(r, msg)
    local C = camApi()
    if not C then return false, "this game has no scripted cameras (Open77.camera)" end
    if not RIG then return false, "client/rig.lua is missing from this build" end
    r.g = { line = msg.line, Tb = tonumber(msg.Tb), Ta = tonumber(msg.Ta) }
    if not CC.lines[r.g.line] or not r.g.Tb or not r.g.Ta then return false, "a leg this game cannot reckon" end
    r.unit = tonumber(msg.unit) or 1
    if type(msg.seat) == "table" then
        r.seat = { u = tonumber(msg.seat.u) or r.unit, side = tonumber(msg.seat.side) or 1, j = tonumber(msg.seat.j) or 0 }
        log("ride #%s: seat %d on the %s side of car %d", tostring(r.id), r.seat.j + 1, r.seat.side > 0 and "right" or "left", r.unit + 1)
    end
    r.view = S.lastView or 1
    -- seated for everyone by the server (a framed placement in the car's frame this game publishes): this game seats its
    -- own body too, and shows it from the views off the seat
    r.seated = msg.seated == true and FR ~= nil
    r.showSelf = r.seated and msg.showSelf ~= false and SEATS.showSelf ~= false
    r.req, r.reqOf, r.frames, r.reqN, r.lagL, r.lagCount, r.lagN = {}, {}, {}, 0, 0, {}, 0
    r.tm, r.tmAll, r.pace, r.look = tmNew(), tmNew(), RIG.paceNew(), RIG.lookNew(nowMs())
    local TV = travelApi()
    if msg.body ~= "client" then
        r.body, r.bodyWhy = "server", "the server's choice (" .. tostring(msg.body or "server") .. ")"
    elseif not TV then
        r.body, r.bodyWhy = "server", "this game has no Open77.travel.teleport"
    else
        r.body = "client"
    end
    local T = clockT()
    local p = CC.rideAt(r.g, r.unit, T)
    r.pose = p
    r.intAway = r.view == 4
    carsAt(r, p)
    pcall(stepTrains, p.x, p.y, p.z, T, r.g.line)
    -- 1.1.6: a spare set of a train's props under the car, made now -- the train stands -- for a train that comes into
    -- view while this one runs (the game holds new bodies back while it moves the rider with a running train)
    if propsOk and #S.spares == 0 then
        local tr = CC.trainAt(r.g.line, T)
        local set = propsMake(CC.unitsAt(r.g.line, tr.s, tr.par), PARK_DOWN, "a spare train set")
        for _, q in ipairs(set) do S.parked[q.id] = true end
        if #set > 0 then
            S.spares[#S.spares + 1] = set
            S.stats.spared = S.stats.spared + 1
            log("ride #%s: a spare train set made under the car (%d props, put away): for a train that comes into view while "
                .. "this one runs", tostring(r.id), #set)
        end
    end
    if r.body == "client" then
        local ids = {}
        if r.interior then ids[#ids + 1] = r.interior end
        local t0 = nowMs()
        while propsDrawn(ids) == false and nowMs() - t0 < PROPS_WAIT_MS do Wait(50) end
        local drawnMs = nowMs() - t0
        T = clockT()
        p = CC.rideAt(r.g, r.unit, T)
        local st = standAt(r, p)
        local okB = bodyStep(r, TV, st, p, T, true)
        if not okB then
            r.body, r.bodyWhy = "server", "this game's move of the body refused: " .. tostring(r.tpWhy)
        else
            t0 = nowMs()
            while nowMs() - t0 < START_WAIT_MS do
                local hx, hy, hz = here()
                if hx and (hx - st.x) ^ 2 + (hy - st.y) ^ 2 + (hz - st.z) ^ 2 < 0.25 then break end
                Wait(Ncart.frameMs or 0)
                T = clockT()
                p = CC.rideAt(r.g, r.unit, T)
                st = standAt(r, p)
                bodyStep(r, TV, st, p, T, false)
            end
            local hx, hy, hz = here()
            log("ride #%s: the body on the car's deck in %d ms (%s; the interior drawn in %d ms)", tostring(r.id), nowMs() - t0,
                hx and ("%.2f m from it"):format(math.sqrt((hx - st.x) ^ 2 + (hy - st.y) ^ 2 + (hz - st.z) ^ 2)) or "no position", drawnMs)
        end
    end
    r.pose = p
    local id, err = camMake(r, C, standAt(r, p), r.showSelf)
    if not id and r.showSelf then
        -- a game whose cameras do not take thirdPersonBody: the view without the rider's own body, as in 1.0
        r.selfFailed = true
        log("ride #%s: the view with the rider's own body could not be made (%s): without it", tostring(r.id), tostring(err))
        id, err = camMake(r, C, standAt(r, p), false)
    end
    if not id then
        return false, "create: " .. tostring(err)             -- 1.1.3: the car's interior kept (the cabin round the rider)
    end
    r.cam = id
    local okA, whyA = activate(C, r, 0)
    if not okA and r.camBody then
        -- 1.1.3: Open77 refused the view drawn with the rider's own body: the view without it rather than no view at all
        local okP, errP = camPlain(r, C, clockT(), "refused (" .. tostring(whyA) .. ")")
        if okP then okA, whyA = activate(C, r, 0, 20) else whyA = "create: " .. tostring(errP) end
    end
    if not okA then
        if r.cam and type(C.destroy) == "function" then pcall(C.destroy, r.cam) end
        r.cam = nil
        return false, "activate: " .. tostring(whyA)          -- 1.1.3: the car's interior kept (the cabin round the rider)
    end
    veilRelease()
    if r.body == "client" then holdTurn(r, true) end
    hidePuppet(not selfShown(r))
    r.frameAt = nowMs()
    r.viewSkip = math.max(r.viewSkip or 0, 2)                    -- (the cut into the car: the game's last view was the station's)
    outsideOff("riding")
    r.snd = { st = nil, loops = nil, changes = 0 }                -- 1.1.7: the car's sounds, by the train's state
    CreateThread(function() rideLoop(r) end)
    log("ride #%s: in the %s's train from %s to %s (%.0f s), view %s, sync %d (%s); the body moved by %s; %s", tostring(r.id),
        CC.lines[r.g.line].name, tostring(msg.fromName), tostring(msg.toName), r.g.Ta - r.g.Tb, VIEWS[r.view], S.sync, SYNC_NAMES[S.sync],
        r.body == "client" and "this game, every frame" or ("the server (" .. tostring(r.bodyWhy) .. ")"),
        not r.seated and (msg.seated and "seated for the others (this game has no Open77.frames: not here)" or "unseen by the others")
        or (r.showSelf and not r.selfFailed and "seated for everyone, this game's own body seen from the views off the seat"
        or "seated for everyone (this game's own body hidden here)"))
    return true
end

local function rideKeys(r)
    local skip = ("E E  SKIP TO %s"):format(r.toName:upper())
    if r.standing then return "W A S D  WALK     MOUSE  LOOK     G  SIT DOWN     " .. skip end
    return ("V  VIEW (%s)     MOUSE  LOOK     %s%s"):format(VIEWS[r.view or S.lastView or 1]:upper(), skip, WALK_ON and "     G  STAND UP" or "")
end

-- The strip names the journey's destination (the stop chosen), not the leg's stop: on a journey with a change a leg
-- ends at the station it changes at, and the strip says so.
local function stripModel(r)
    local ln = CC.lines[r.line]
    local what = ln and ln.name:upper() or "NCART"
    local final = (r.final and r.final ~= "" and r.final ~= "nil") and r.final or r.toName
    if (r.legs or 1) > 1 then
        what = what .. ("  (%d/%d)"):format(r.leg or 1, r.legs)
        if final ~= r.toName then what = what .. ("  CHANGE AT %s"):format(r.toName:upper()) end
    end
    return { mode = "ride", color = ln and ln.color or "#E8B04A", what = what, route = r.fromName .. "  >  " .. final,
             now = "Doors closing", eta = "", pct = 0, keys = rideKeys(r) }
end

RegisterNetEvent("open77_ncart:ride", function(msg)
    if type(msg) ~= "table" or msg.op ~= "start" then return end
    closePick("the ride starts")
    setPrompt(nil, 0)
    if S.ride then rideOff(S.ride, "a new start") end
    S.ride = { id = msg.id, leg = tonumber(msg.leg) or 1, legs = tonumber(msg.legs) or 1, line = msg.line, from = msg.from,
               to = msg.to, fromName = tostring(msg.fromName), toName = tostring(msg.toName), final = tostring(msg.final),
               passed = type(msg.passed) == "table" and msg.passed or {}, at = nowMs() }
    if S.journey then S.journey.inTrain = true end
    local r = S.ride
    log("ride #%s (leg %d of %d): the %s from %s to %s", tostring(r.id), r.leg, r.legs, CC.lines[r.line] and CC.lines[r.line].name or "?",
        r.fromName, r.toName)
    fade("the train comes in", 400, VEIL_START_MS)
    local d = doc()
    if d then pcall(function() d:merge("city", stripModel(r)) d:show() end) end
    CreateThread(function()
        local okRun, ok, why = pcall(rideOn, r, msg)
        if not okRun then ok, why = false, "raised: " .. tostring(ok) end
        if S.ride ~= r then
            if ok then rideOff(r, "ended before it began") end
            return
        end
        if ok and ui then pcall(function() ui:merge("city", { keys = rideKeys(r) }) end) end
        TriggerServerEvent("open77_ncart:view", { id = r.id, ok = ok, why = ok and ("view: " .. VIEWS[r.view or 1]) or why,
                                                         body = ok and r.body or nil })
        if not ok then
            log("ride #%s: cannot ride in the train here (%s): the server moves the body", tostring(r.id), tostring(why))
            r.noView = true
            veilRelease()
            outsideOff("riding")
            r.snd = r.snd or { st = nil, loops = nil, changes = 0 }   -- 1.1.7: the car still heard without the view
            if ui then pcall(function() ui:merge("city", { keys = "" }) end) end
        end
    end)
end)

-- 1.1.3: the server seats the rider once this game has put the body on the deck and the view in the car (or has not
-- answered): the seated pose's handle (its failures below are this ride's), or why the rider is not seated
RegisterNetEvent("open77_ncart:seat", function(msg)
    local r = S.ride
    if type(msg) ~= "table" or not r or tostring(msg.id) ~= tostring(r.id) or r.off then return end
    if msg.ok and msg.again then                               -- 1.2.0: stood up or sat down, for the others too now
        r.seatAnim, r.poseUp = msg.anim, msg.standing == true
        hidePuppet(not selfShown(r))
        log("ride #%s: seen by the others %s (%s)", tostring(r.id), r.poseUp and "standing in the car" or "in the seat", tostring(msg.anim))
    elseif msg.ok then
        r.seatAnim = msg.anim
        log("ride #%s: seated for everyone (%s)%s", tostring(r.id), tostring(msg.anim), r.selfFailed and
            "; this game's own body hidden here" or (r.showSelf and "; this game's own body seen from the views off the seat"
            or ""))
        SetTimeout(SELF_WAIT_MS, function()                    -- (its seat taken by now: before, it stood in the car's floor)
            if S.ride ~= r or r.off then return end
            r.seatShown = true
            hidePuppet(not selfShown(r))
        end)
    else
        r.seated, r.seatAnim, r.showSelf = false, nil, false
        hidePuppet(true)
        log("ride #%s: not seated (%s): hidden from the others for the ride", tostring(r.id), tostring(msg.why))
    end
end)

-- Open77's animations say this game could not present the rider's own seated body (its perspective refused, its camera
-- held elsewhere): the others still see the rider seated; here the body stays hidden for the rest of the ride
AddEventHandler("onAnimationPlaybackFailed", function(player, playback, reason)
    local r = S.ride
    if not r or r.off or not r.seatAnim or tostring(playback) ~= tostring(r.seatAnim) or r.selfFailed then return end
    r.selfFailed = true
    hidePuppet(true)
    log("ride #%s: this game could not seat the rider's own body (%s): hidden here; the others still see it seated",
        tostring(r.id), tostring(reason))
end)

RegisterNetEvent("open77_ncart:release", function(msg)
    local r = S.ride
    if type(msg) ~= "table" or not r or tostring(msg.id) ~= tostring(r.id) then
        log("a stray ride end from the server (%s): dropped", type(msg) == "table" and tostring(msg.id) or type(msg))
        return
    end
    if r.off or r.releasing then return end
    r.releasing = true
    r.stopBody = true
    local faded = msg.place ~= false and fade("the ride's end", RELEASE_HOLD_MS, RELEASE_VEIL_MS)
    log("ride #%s: the server ends the leg (%s): %s", tostring(r.id), tostring(msg.why), faded and "black, then the view lets go"
        or "the view lets go")
    SetTimeout(faded and RELEASE_FADE_MS or 0, function()
        rideOff(r, tostring(msg.why), true)
        if S.ride == r then S.ride = nil end
        if S.journey then S.journey.inTrain = false end
    end)
end)

RegisterNetEvent("open77_ncart:body", function(msg)
    local r = S.ride
    if type(msg) ~= "table" or not r or tostring(msg.id) ~= tostring(r.id) or r.off then return end
    local C = camApi()
    if msg.mode == "server" and C then bodyToServer(r, C, "the server's word: " .. tostring(msg.why), true) end
end)

RegisterNetEvent("open77_ncart:journey", function(msg)
    if type(msg) ~= "table" then return end
    if msg.op == "start" then
        S.journey = { id = msg.id, from = msg.from, to = msg.to, legs = type(msg.legs) == "table" and msg.legs or {}, leg = 1,
                      inTrain = false, at = nowMs() }
        local j = S.journey
        log("journey #%s: %s -> %s, %d leg(s), %.0f s", tostring(j.id), tostring(msg.from), tostring(msg.to), #j.legs,
            tonumber(msg.seconds) or -1)
        local d = doc()
        local g = j.legs[1]
        if d and g then
            pcall(function()
                d:merge("city", { mode = "ride", color = CC.lines[g.line].color, what = CC.lines[g.line].name:upper(),
                                  route = CC.stations[g.from].name .. "  >  " .. CC.stations[j.to].name, now = "Waiting for the train",
                                  eta = "", pct = 0, keys = "" })
                d:show()
            end)
        end
    elseif msg.op == "change" then
        local j = S.journey
        if j and tostring(j.id) == tostring(msg.id) then
            j.leg = tonumber(msg.leg) or ((j.leg or 1) + 1)
            j.inTrain = false
            veilRelease()                                    -- (set down in the hall: the black goes)
            log("journey #%s: change at %s for the %s", tostring(j.id), tostring(msg.at), tostring(msg.line))
        end
    elseif msg.op == "end" then
        if S.ride then rideOff(S.ride, tostring(msg.why)) S.ride = nil end
        if S.journey then log("journey #%s over: %s", tostring(S.journey.id), tostring(msg.why)) end
        S.journey = nil
        if ui and not S.pick then pcall(function() ui:merge("city", { mode = "", keys = "" }) if not veil.on then ui:hide() end end) end
        veilRelease()
    end
end)

RegisterNetEvent("open77_ncart:refused", function(msg)
    log("the server refused the journey: %s", tostring(type(msg) == "table" and msg.why or msg))
end)

-- the strip: where the train is, what comes next
CreateThread(function()
    while not S.stopped do
        Wait(250)
        local r, j = S.ride, S.journey
        if ui and (r or j) then
            local T = clockT()
            if r and r.g then
                local el = T - r.g.Tb
                local total = math.max(1.0, r.g.Ta - r.g.Tb)
                local tr = CC.trainAt(r.g.line, T)
                local nowText
                if r.skipArm and nowMs() - r.skipArm < SKIP_MS then nowText = "E again: skip to " .. r.toName
                elseif tr.state == "dwell" then nowText = "Calling at " .. CC.stations[tr.station].name
                else nowText = "Next: " .. CC.stations[tr.station].name end
                pcall(function()
                    ui:merge("city", { now = nowText, pct = math.max(0, math.min(100, el / total * 100)),
                                       eta = mmss(r.g.Ta - T) })
                end)
            elseif j and not j.inTrain then
                local g = j.legs[j.leg or 1]
                if g then
                    local what = CC.lines[g.line].name:upper()
                    if #j.legs > 1 then
                        what = what .. ("  (%d/%d)"):format(j.leg or 1, #j.legs)
                        if g.to ~= j.to then what = what .. ("  CHANGE AT %s"):format(CC.stations[g.to].name:upper()) end
                    end
                    pcall(function()
                        ui:merge("city", { mode = "ride", color = CC.lines[g.line].color, what = what,
                                           route = CC.stations[g.from].name .. "  >  " .. CC.stations[j.to].name,
                                           now = ("Your train comes in %s -- stay at the station"):format(mmss(g.Tb - T)),
                                           eta = "", pct = 0, keys = "" })
                    end)
                end
            end
        end
    end
end)

-- ------------------------------------------------------------------ the keys
local function onUse()
    if S.pick then choose(S.pick.sel) return end
    local r = S.ride
    if r and r.g and not r.off then
        if r.skipArm and nowMs() - r.skipArm < SKIP_MS then
            r.skipArm = nil
            log("ride #%s: E twice: skipping to %s", tostring(r.id), r.toName)
            TriggerServerEvent("open77_ncart:skip", { id = r.id })
        else
            r.skipArm = nowMs()
        end
        return
    end
    if S.ride or S.journey or not S.promptFor then return end
    openPick(S.promptFor, clockT())
end

local function keysShow(r)
    if ui then pcall(function() ui:merge("city", { keys = rideKeys(r) }) end) end
end

--- G in the train: up into the aisle by the seat, facing along it towards the car's middle (the longer walk); the server
--- tells the others where they stand (open77_ncart:stand)
local function standUp(r)
    local side = (r.seat and r.seat.side or 1) >= 0 and 1 or -1
    local x0, y0 = CC.walkClamp(side * 0.9, CC.seatY(r.seat and r.seat.j or 4))
    r.walk = RIG.walkNew(x0, y0, (y0 <= 0) and 0.0 or 180.0, nowMs())
    r.walk.spot, r.walk.told = { x = x0, y = y0, yaw = r.walk.yaw }, nowMs()
    r.standing = true
    r.viewSkip = 3
    hidePuppet(true)                         -- the rider's own seated body not drawn while they are up
    TriggerServerEvent("open77_ncart:stand", { id = r.id, up = true, x = x0, y = y0, yaw = r.walk.yaw })
    log("ride #%s: stood up at %.1f %.1f in car %d, facing the car's %s; %s turns the view, W A S D walks, SHIFT faster, G sits "
        .. "down again", tostring(r.id), x0, y0, (r.unit or 0) + 1, r.walk.yaw == 0.0 and "nose" or "tail",
        r.walk.lookWhy and ("A and D (" .. r.walk.lookWhy .. ")") or ("the mouse (%.3f degrees a count; or a gamepad's right "
        .. "stick)"):format(RIG.walkCfg.mouse))
end

sitDown = function(r, why)
    if not r.standing then return end
    log("ride #%s: %s", tostring(r.id), RIG.walkReport(r.walk, nowMs(), true))
    r.standing = false
    r.viewSkip = 3
    r.look = RIG.lookNew(nowMs())
    if why ~= "the ride ends" then
        hidePuppet(not selfShown(r))
        TriggerServerEvent("open77_ncart:stand", { id = r.id, up = false })
    end
    log("ride #%s: sat down again (%s): the view %s", tostring(r.id), why, VIEWS[r.view or 1])
end

local function onStand()
    local r = S.ride
    if not (r and r.g and not r.off) then return end
    if not WALK_ON then log("ride #%s: standing up is off on this server (config walk.enabled)", tostring(r.id)) return end
    if r.body ~= "client" or not r.looping then
        log("ride #%s: standing up needs this game to move the body (now: %s)", tostring(r.id), tostring(r.bodyWhy or r.body))
        return
    end
    if r.standing then sitDown(r, "G") else standUp(r) end
    keysShow(r)
end

local function onView()
    local r = S.ride
    if not (r and r.g and not r.off) then return end
    if r.standing then log("ride #%s: V: sit down first (G)", tostring(r.id)) return end
    r.view = (r.view or 1) % #VIEWS + 1
    S.lastView = r.view
    r.viewSkip = 3
    r.window, r.dipFor = nil, nil
    if RIG then r.look = RIG.lookNew(nowMs()) end            -- (the new view straight on)
    hidePuppet(not selfShown(r))
    log("ride #%s: the view: %s", tostring(r.id), VIEWS[r.view])
    keysShow(r)
end

local keyState = "no RegisterKeyMapping in this game"
if type(RegisterKeyMapping) == "function" then
    local ok, res, why = pcall(RegisterKeyMapping, "ncart_use", "NCART (Night City): choose your stop / skip", "E", onUse)
    keyState = (ok and res) and "E ok" or ("E refused (" .. tostring(ok and why or res) .. ")")
    local okV, resV, whyV = pcall(RegisterKeyMapping, "ncart_view", "NCART (Night City): change the view in the train", "V", onView)
    keyState = keyState .. ((okV and resV) and ", V ok" or (", V refused (" .. tostring(okV and whyV or resV) .. ")"))
    local okG, resG, whyG = pcall(RegisterKeyMapping, "ncart_stand", "NCART (Night City): stand up / sit down in the train",
                                  "G", onStand)
    keyState = keyState .. ((okG and resG) and ", G ok" or (", G refused (" .. tostring(okG and whyG or resG) .. ")"))
end

-- ------------------------------------------------------------------ the loop
function S.describe()
    local T, server = clockT()
    local n, away = 0, 0
    for _ in pairs(S.trains) do n = n + 1 end
    for _ in pairs(S.parked) do away = away + 1 end
    return ("%s; %s; %d trains out; props made %d, removed %d, failed %d, moves %d; spare sets %d (taken %d time(s)), "
        .. "props put away %d; prompt %s; list %s; journey %s; ride %s"):format(
        S.here and ("at " .. CC.stations[S.here].name) or "away from the stations", server and "the server's clock" or
        "this game's own clock", n, S.stats.made, S.stats.removed, S.stats.failed, S.stats.moves, #S.spares, S.stats.reused,
        away, S.promptFor or "-", S.pick and S.pick.from or "-",
        S.journey and (tostring(S.journey.from) .. ">" .. tostring(S.journey.to)) or "-",
        S.ride and (S.ride.from .. ">" .. S.ride.to .. ", view " .. (S.ride.standing and "standing" or VIEWS[S.ride.view or 1])) or "-")
end

if not CC or not CC.ok then
    log("%s: no NCART network in this build (shared/network.lua)", VERSION)
elseif CFG.enabled == false then
    log("%s: NCART switched off (config: enabled = false)", VERSION)
else
    log("%s: %d lines, %d stations; trains %s; the list %s; the prompt %s; key %s", VERSION, #CC.order, #CC.stationOrder,
        propsOk and "as this game's props" or "NOT shown (no Open77.props)", nativeUi() and "NativeUI" or "not available",
        (AN and type(AN.create) == "function") and "card" or "not available", keyState)
    if not RIG then log("client/rig.lua is missing: no ride in the train on this game") end
    if CLK then CLK.want("city", true) end
    CreateThread(function()
        local waitedFrom = nowMs()
        local announced = false
        while CLK and not CLK.synced() and nowMs() - waitedFrom < CLOCK_WAIT_MS and not S.stopped do Wait(200) end
        local lastScan = 0
        while not S.stopped do
            local rr = S.ride
            if rr and rr.g and not rr.off and rr.looping then
                Wait(100)                                    -- the ride's own loop moves the trains, every frame
            else
                local px, py, pz = here()
                local T, server = clockT()
                if not announced then
                    announced = true
                    log("the trains run on %s", server and "the server's clock" or "this game's own clock (the server has not answered)")
                end
                local own = rr and rr.g and not rr.off and rr.g.line or nil
                local riding = rr ~= nil and not rr.off
                -- 1.1.7: a rider without the view hears the car all the same; nothing from outside while riding
                if riding then
                    pcall(outsideOff, "riding")
                    if rr.snd then
                        local okR, errR = pcall(cabinSounds, rr, T)
                        if not okR then failed("the car's sounds", errR) end
                    end
                end
                if px and propsOk then
                    -- 1.1.3: a ride without the view in the car (the server moves the body): its train still drawn
                    -- every frame and the car's interior round the rider (1.1.2 drew neither: "invisible going down the
                    -- track", no train seen)
                    local ok, err = pcall(stepTrains, px, py, pz, T, own)
                    if not ok then failed("the trains", err) end
                    -- 1.1.7: a train drawn near a player not riding it is heard
                    if not riding and not S.soundCheck then
                        local okS, errS = pcall(outsideSounds, px, py, pz, T)
                        if not okS then failed("a train's sounds outside", errS) end
                    end
                    if own then
                        local okC, errC = pcall(function() carsAt(rr, CC.rideAt(rr.g, rr.unit, T)) end)
                        if not okC then failed("the car's interior round a rider without the view", errC) end
                    end
                end
                if px and nowMs() - lastScan >= SCAN_MS then
                    lastScan = nowMs()
                    local sid, d, where = CC.stationAt(px, py, pz)
                    if sid ~= S.here then
                        if sid then log("%s %s's %s (%.0f m from its mark)", where == "platform" and "on" or "in",
                            CC.stations[sid].name, where, d)
                        elseif S.here then log("out of %s", CC.stations[S.here].name) end
                        S.here = sid
                    end
                    if not S.ride then setPrompt(sid, T, where, px, py) else setPrompt(nil, T) end
                    if S.pick and S.pick.from ~= sid then closePick("the player left the station") end
                    if S.pick and ui then pcall(function() ui:merge("city", { calling = callingText(S.pick.from, T) }) end) end
                end
                Wait(Ncart.frameMs or 0)
            end
        end
    end)
end

AddEventHandler("onResourceStop", function(name)
    if name ~= GetCurrentResourceName() then return end
    S.stopped = true
    if S.ride then rideOff(S.ride, "the resource stopped") end
    allIn("the resource stopped")
    sparesIn("the resource stopped")
    setPrompt(nil, 0)
    closePick("the resource stopped")
    if CLK then CLK.want("city", false) end
end)

local function soundCheck(who)
    if S.soundCheck then log("the sound check is already running") return end
    if S.ride or S.journey or S.pick then
        log("the sound check (%s): not during a journey or with the stop list open -- after it", tostring(who))
        return
    end
    if not SFX or type(SFX.play) ~= "function" then log("the sound check: this game has no Open77.sfx") return end
    S.soundCheck = true
    outsideOff("the sound check")
    CreateThread(function()
        local d = doc()
        log("the sound check (%s): %d sounds, one after another, each numbered on the screen -- say which numbers you heard "
            .. "and what they sounded like", tostring(who), #SOUND_CHECK)
        for i, c in ipairs(SOUND_CHECK) do
            if S.stopped or S.ride or S.journey or S.pick then
                log("the sound check stopped at %d (%s)", i, S.stopped and "the resource stopped" or (S.pick and "the stop list "
                    .. "opened" or "a journey"))
                break
            end
            if d then pcall(function()
                d:merge("city", { mode = "ride", color = "#29e3ec", what = ("SOUND CHECK  %d / %d"):format(i, #SOUND_CHECK),
                                  route = ("%d.  %s"):format(i, c[2]), now = c[1], eta = "", pct = math.floor(i * 100 / #SOUND_CHECK),
                                  keys = "LISTEN -- THEN TELL CLAUDE THE NUMBERS YOU HEARD" })
                d:show()
            end) end
            local h, why
            if c.d2 then
                local okP, res, w = pcall(SFX.play2d, c[1])
                h, why = okP and res or nil, okP and w or res
            else
                local okP, res, w = pcall(SFX.play, c[1], { tag = "open77_ncart", unique = true })
                h, why = okP and res or nil, okP and w or res
            end
            log("sound check %d/%d: %s -- %s: %s", i, #SOUND_CHECK, c[1], c[2], h and "posted" or ("REFUSED: " .. tostring(why)))
            Wait(math.floor(c[3] * 1000))
            if c.loop and h and not c.d2 then stopSound(h) end
            if c.stop then pcall(SFX.play, c.stop, { tag = "open77_ncart", unique = true }) end
            Wait(900)
        end
        if d and not S.ride and not S.journey and not S.pick then
            pcall(function() d:merge("city", { mode = "", keys = "" }) if not veil.on then d:hide() end end)
        end
        S.soundCheck = nil
        log("the sound check is over: tell which numbers you heard (1 is the game's own menu sound)")
    end)
end
RegisterCommand("ncart_sounds", function() soundCheck("/ncart_sounds") end, false)
RegisterNetEvent("open77_ncart:soundcheck", function() soundCheck("the server's ncart_soundcheck") end)

--- /ncart_sync 1..3: the view's step with the car on this PC (1.1.2's N key): 1 the body where the car was put the frame before
--- (in step with the car as drawn), 2 both on the same frame's pose, 3 the car a frame behind the body
RegisterCommand("ncart_sync", function(_, args)
    local n = math.floor(tonumber(type(args) == "table" and args[1] or nil) or 0)
    if n >= 1 and n <= 3 then
        S.sync = n
        if S.ride then S.ride.carPrev, S.ride.bodyPrev, S.ride.viewSkip = nil, nil, 3 end
    end
    log("the view's sync: %d (%s); /ncart_sync 1..3 changes it on this game", S.sync or SYNC, SYNC_NAMES[S.sync or SYNC])
end, false)

RegisterCommand("ncart_client", function()
    if not CC or not CC.ok then log("no NCART network in this build") return end
    log("%s", S.describe())
end, false)
