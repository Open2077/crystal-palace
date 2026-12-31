-- Crystal Palace (client): NCART in Night City (r33) -- the trains on the city's own rails, a station's prompt and stop
-- list, the ride.
--   * the trains: each line's one train (shared/citycart.lua, on the server's clock: client/clock.lua) drawn as this
--     game's props -- two of the city's NCART units back to back, pitched with the rails -- while it is within DRAW_R of
--     the player: moved every frame within NEAR_R, every FAR_FRAMES frames beyond. Every game draws the same train in
--     the same place: one clock, one timetable;
--   * the prompt: in a station's hall or on its platform (CC.stationAt) a card says which lines call there and when
--     their trains come; E opens the stop list: every station, the ride's time and the changes (CC.journey). The
--     server plans and keeps the seats (server/citycart.lua);
--   * the ride: when the train stands at the station the view goes into the car, at the rider's seat; the body is moved
--     with the car by this game every frame (the server watches; it takes over when this game cannot), the car's own
--     interior drawn round the view, the game's own NCART sounds; V changes the view, E twice skips to the stop; at the
--     stop the server sets the body down in the station's hall, under a fade. A change waits there for the next train.
-- Logged: the trains coming into and out of view, the prompt, the list, every ride's start, measures and end.
-- r36.5 (0.31.4): a train's props are removed only beyond DRAW_OUT (800 m), made within DRAW_R (700 m): a train running
-- along the edge of the view no longer has its six props made and removed again and again.
local VERSION = "0.42.1"
local DRAW_R = 700.0                   -- a train's props are made when its middle comes this close to the player (horizontally)
local DRAW_OUT = 800.0                 -- r36.5: ... and removed only when it is this far (a train along the edge: never made
                                       -- and removed again and again -- six props of the city's NCART units each time)
local NEAR_R = 350.0                   -- ... moved every frame this close, every FAR_FRAMES frames beyond
local FAR_FRAMES = 6
local SCAN_MS = 500
local CLOCK_WAIT_MS = 4000
local DOC = "ui/citycart.rml"
local INTERIOR = "base\\open_world\\metro\\ue_metro\\entities\\appearances\\ue_metro_train_01.ent"
local INT_AHEAD, INT_UP = 0.92, 0.48   -- the interior's pivot: this far ahead of the car's middle, this far over the path
local VIEWS = { "a seat", "the aisle", "the front window", "outside" }
local SKIP_MS = 4000
local LOST_AFTER = 3
local HOP_UP = 0.01
local CAR_FLOOR = 0.10                 -- the car's floor over its pivot (the palace's: 0.68 over the deck 0.58 under it)
local START_WAIT_MS = 1500
local PROPS_WAIT_MS = 1500
local LAG_SAMPLES, LAG_SHARE = 24, 0.75
local TM_EVERY_MS = 10000
local REQ_KEEP, FRAMES_KEEP = 24, 10
local RELEASE_FADE_MS, RELEASE_HOLD_MS = 300, 2600
local EV = { enter = "v_metro_ue_int_enter", exit = "v_metro_ue_int_exit", speedUp = "v_metro_ue_int_speed_up",
             slowDown = "v_metro_ue_int_slow_down", uiOpen = "ui_metro_open", uiBrowse = "ui_metro_browse",
             uiSelect = "ui_metro_select_destination_and_close", uiClose = "ui_metro_close" }

local CC = CrystalPalace and CrystalPalace.city
local D = CrystalPalace and CrystalPalace.cityData
local CLK = CrystalPalace and CrystalPalace.clock
local CFG = (CrystalPalace and CrystalPalace.config and CrystalPalace.config.city) or {}
local PR = type(Open77) == "table" and Open77.props or nil
local AN = type(Open77) == "table" and Open77.anchors or nil
local SFX = type(Open77) == "table" and Open77.sfx or nil
local EPOCH = (D and D.epoch) or 1790000000

local function log(fmt, ...)
    local ok, line = pcall(string.format, fmt, ...)
    print("[crystal_palace] city: " .. (ok and line or tostring(fmt)))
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
local S = { trains = {}, stats = { made = 0, removed = 0, failed = 0, moves = 0, out = 0, gone = 0 }, prompt = nil,
            promptFor = nil, promptText = nil, pick = nil, journey = nil, ride = nil, here = nil, stopped = false }
CrystalPalace.cityClient = S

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
    local ok, h, why = pcall(SFX.play, ev, { tag = "crystal_palace_city", unique = true })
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

-- ------------------------------------------------------------------ the trains
local function trainOut(lid, T)
    local tr = CC.trainAt(lid, T)
    local ids = {}
    for _, q in ipairs(CC.unitsAt(lid, tr.s, tr.par)) do
        for _, part in ipairs(CC.PARTS) do
            local ok, id, why = pcall(PR.create, { model = part, position = { x = q.x, y = q.y, z = q.z }, yaw = q.yaw,
                                                   pitch = q.pitch, appearance = CC.APPEARANCE, collision = false })
            if ok and id then
                ids[#ids + 1] = { id = id, u = q.u }
                S.stats.made = S.stats.made + 1
            else
                S.stats.failed = S.stats.failed + 1
                failed("making the " .. CC.lines[lid].name .. "'s train", ok and why or id)
            end
        end
    end
    S.trains[lid] = { ids = ids, frame = 0 }
    S.stats.out = S.stats.out + 1
    return #ids, tr
end

local function trainIn(lid)
    local t = S.trains[lid]
    if not t then return end
    for _, p in ipairs(t.ids) do
        local ok, done, why = pcall(PR.remove, p.id)
        if ok and done ~= false then S.stats.removed = S.stats.removed + 1 else failed("removing a train", ok and why or done) end
    end
    S.trains[lid] = nil
    S.stats.gone = S.stats.gone + 1
end

local function trainMove(lid, tr)
    local t = S.trains[lid]
    local us = CC.unitsAt(lid, tr.s, tr.par)
    for _, p in ipairs(t.ids) do
        local q = us[p.u + 1]
        local ok, done, why = pcall(PR.setTransform, p.id, { position = { x = q.x, y = q.y, z = q.z }, yaw = q.yaw, pitch = q.pitch })
        if ok and done ~= false then S.stats.moves = S.stats.moves + 1 else failed("moving a train", ok and why or done) end
    end
end

--- every line's train within DRAW_R of (px, py): out, moved; out beyond DRAW_OUT: in. own: the rider's line (always moved)
local function stepTrains(px, py, pz, T, own)
    if not propsOk then return end                    -- a game without props: no trains (the ride goes on without them)
    S.frame = (S.frame or 0) + 1
    for _, lid in ipairs(CC.order) do
        local tr = CC.trainAt(lid, T)
        local x, y = CC.pathAt(lid, tr.s)
        local d2 = (x - px) ^ 2 + (y - py) ^ 2
        if S.trains[lid] then
            if lid == own or d2 <= DRAW_OUT * DRAW_OUT then
                if lid == own or d2 <= NEAR_R * NEAR_R or S.frame % FAR_FRAMES == 0 then trainMove(lid, tr) end
            else
                trainIn(lid)
                log("the %s's train goes out of view (%.0f m away)", CC.lines[lid].name, math.sqrt(d2))
            end
        elseif lid == own or d2 <= DRAW_R * DRAW_R then
            local n = trainOut(lid, T)
            log("the %s's train comes into view (%s %s, %.0f m away): %d props", CC.lines[lid].name,
                tr.state == "dwell" and "standing at" or "running to", CC.stations[tr.station].name, math.sqrt(d2), n)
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
            if S.ride or S.journey then ui:merge("city", { mode = "ride" }) else ui:merge("city", { mode = "" }) ui:hide() end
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
    TriggerServerEvent("crystal_palace:city:board", { from = p.from, to = row.id })
    closePick("chose " .. row.id)
end

local function openPick(from, T)
    local d = doc()
    if not d then
        log("no stop list in this game (%s): /%s <station> rides from %s", tostring(uiWhy), CFG.command or "citycart", from)
        if type(Open77.notify) == "function" then pcall(Open77.notify, ("NCART: type /%s <station> to ride from here"):format(CFG.command or "citycart")) end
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

local function holdTurn(r, on)
    local P = type(Open77) == "table" and Open77.players or nil
    if type(P) ~= "table" or type(P.freezeRotation) ~= "function" then return end
    if not on and not r.turnHeld then return end
    local ok, res, why = pcall(P.freezeRotation, on)
    if ok and res ~= false then r.turnHeld = on
    elseif on then log("ride #%s: the mouse could not be kept from turning the body: %s", tostring(r.id), tostring(ok and why or res)) end
end

local function fade(why, holdMs)
    local SC = type(Open77) == "table" and Open77.screen or nil
    if type(SC) ~= "table" or type(SC.transition) ~= "function" then return false end
    local ok, id, err = pcall(SC.transition, "fade", { durationMs = holdMs and 300 or 400, holdMs = holdMs or 250, fadeInMs = 450 })
    if not ok or not id then failed("the fade (" .. why .. ")", ok and err or id) return false end
    return true
end

local function wrap180(a) return ((a + 180.0) % 360.0) - 180.0 end
local function d3(a, b) return math.sqrt((a.x - b.x) ^ 2 + (a.y - b.y) ^ 2 + (a.z - b.z) ^ 2) end

--- the body's place for the car at pose p: its feet on the deck under the car's middle, turned with the car
local function bodyOf(r, p)
    return p.x, p.y, p.floorZ + HOP_UP, (p.hdg - 90.0) % 360.0
end

local function onBody(bx, by, bz, yaw, o)
    local t = math.rad(yaw)
    local c, s = math.cos(t), math.sin(t)
    return { x = bx + c * o.x - s * o.y, y = by + s * o.x + c * o.y, z = bz + o.z }
end

--- view n in the car's own frame (the body's): its eye (x right, y ahead, z up from the body's feet) and its turn
local function viewLocal(r, p, T)
    local up = CC.FLOOR_DROP + CAR_FLOOR - HOP_UP               -- the car's floor over the body's feet
    local v = r.view or 1
    local off, rot
    if v == 1 then                                           -- the rider's own seat (the server's), looking across
        local SE = CC.SEATS
        local side = (r.seat and r.seat.side or 1) >= 0 and 1 or -1
        off = { x = side * SE.x, y = SE.y0 + (r.seat and r.seat.j or 5) * SE.dy, z = up + 1.15 }
        rot = { yaw = side * SE.yaw, pitch = -0.86, roll = 0.0 }
    elseif v == 2 then                                       -- standing in the aisle at the back, looking along the car
        off, rot = { x = 0.0, y = -7.5, z = up + 1.62 }, { yaw = 0.0, pitch = -2.92, roll = 0.0 }
    elseif v == 3 then                                       -- the front window: the leading cab, looking the way it runs
        local half = CC.UNIT_LEN / 2.0 - 0.9
        local tr = CC.trainAt(r.g.line, math.max(r.g.Tb, math.min(r.g.Ta, T)))
        local us = CC.unitsAt(r.g.line, tr.s, tr.par)
        local q = (us[1].sgn > 0) and us[1] or us[2]                 -- the unit whose nose leads
        local nr = math.rad(q.hdg)
        local ex, ey = q.mx + math.cos(nr) * half - p.x, q.my + math.sin(nr) * half - p.y
        local h = math.rad(p.hdg)
        off = { x = ex * math.sin(h) - ey * math.cos(h), y = ex * math.cos(h) + ey * math.sin(h), z = up + 2.1 }
        rot = { yaw = wrap180(q.hdg - p.hdg), pitch = -1.91, roll = 0.0 }
    else                                                     -- outside, behind the car (the way it runs)
        local back = CC.UNIT_LEN / 2.0 + 13.0
        off, rot = { x = 0.0, y = -back, z = up + 2.5 }, { yaw = 0.0, pitch = -2.48, roll = 0.0 }
        if p.back then off.y, rot.yaw = back, 180.0 end
    end
    return off, rot
end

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
    local h = math.rad(p.hdg)
    local fx, fy = math.cos(h), math.sin(h)
    local yaw = (p.hdg - 90.0) % 360
    if not r.interior and not r.noInterior then
        r.interior = propMake({ model = INTERIOR, kind = "prop", position = { x = p.x, y = p.y, z = p.z + INT_UP }, yaw = yaw,
                                pitch = p.pitch, collision = false }, "the car's interior")
        if r.interior then log("ride #%s: the car's interior is out (%s)", tostring(r.id), tostring(r.interior))
        else r.noInterior = true end
    end
    if r.interior then propPut(r.interior, p.x + fx * INT_AHEAD, p.y + fy * INT_AHEAD, p.z + INT_UP, yaw, p.pitch) end
end

local function carsIn(r)
    if r.interior then pcall(PR.remove, r.interior) r.interior = nil end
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

-- the ride's measures (as the palace's NCART: client/ncart.lua)
local function tmNew()
    return { n = 0, moves = 0, stills = 0, refused = 0, lag = { [0] = 0, [1] = 0, [2] = 0 }, unmatched = 0, offMax = 0.0,
             offSum = 0.0, offN = 0, over = 0, stepMax = 0.0, slow = 0, frameMax = 0, since = nowMs() }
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
            .. "frames over 100 ms: %d (the longest %d ms)", tostring(r.id), head, m.n, m.moves, m.stills, m.refused, m.offMax,
            m.offN > 0 and m.offSum / m.offN or 0.0, m.over, m.lag[0], m.lag[1], m.lag[2], m.unmatched,
            r.lagL == 0 and "the same frame's" or (r.lagL == 1 and "the one before" or "two before"), m.stepMax, m.slow, m.frameMax)
    end
    if r.paceT then
        log("ride #%s: the ride's time %s: paced, at most %d ms off the clock, %d jump(s) to it", tostring(r.id), head,
            math.floor((r.paceOff or 0) * 1000 + 0.5), r.paceSnaps or 0)
        if not final then r.paceOff = 0.0 end
    end
    if not final then r.tm = tmNew() end
end

local function measureClient(r, C)
    local fr = r.frames
    if #fr < 4 or type(C.view) ~= "function" then return end
    local okV, v = pcall(C.view)
    local vp = okV and type(v) == "table" and type(v.position) == "table" and v.position or nil
    if not vp or type(vp.x) ~= "number" then return end
    local last = fr[#fr]
    if r.lastVp then
        local step = d3(vp, r.lastVp)
        if (r.viewSkip or 0) == 0 then tmAdd(r, function(m) if step > m.stepMax then m.stepMax = step end end) end
    end
    r.lastVp = { x = vp.x, y = vp.y, z = vp.z }
    if (r.viewSkip or 0) > 0 then
        r.viewSkip = r.viewSkip - 1
        return
    end
    local qd = r.reqOf[last.drawn]
    if qd and last.off then
        local off = d3(vp, onBody(qd.x, qd.y, qd.z, qd.yaw, last.off))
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

local function bodyStep(r, TV, p, T, force)
    local bx, by, bz, yaw = bodyOf(r, p)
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

local function bodyToServer(r, C, why, told)
    if r.body ~= "client" then return end
    r.body = "server"
    if type(C.detachFrom) == "function" then pcall(C.detachFrom, r.cam) end
    r.camOff, r.camRot = nil, nil
    holdTurn(r, false)
    log("ride #%s: the server moves the body from now on (%s)%s", tostring(r.id), tostring(why), told and "" or "; the server is told")
    if not told then TriggerServerEvent("crystal_palace:city:body", { id = r.id, mode = "server", why = tostring(why):sub(1, 160) }) end
end

local function rideOff(r, why, cut)
    if not r or r.off then return end
    r.off = true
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
        play(EV.exit, "the ride ends")
        stopSound(r.snd.enter)
    end
    carsIn(r)
    holdTurn(r, false)
    hidePuppet(false)
    log("ride #%s: the view in the train let go (%s%s) after %.0f s, %d time(s) taken back, view %s, the body moved by %s",
        tostring(r.id), tostring(why), cut and ", a cut under the fade" or "", (nowMs() - r.at) / 1000, r.retaken or 0,
        VIEWS[r.view or 1], r.body == "client" and "this game" or "the server")
    tmReport(r, true)
end

--- the car's sounds: leaving a station, coming into one
local function rideSounds(r, T)
    local tr = CC.trainAt(r.g.line, T)
    local F = r.snd
    if F.state == "dwell" and tr.state ~= "dwell" then play(EV.speedUp, "leaving " .. tostring(F.station)) end
    if tr.state ~= "dwell" and tr.left < 6.0 and F.slowFor ~= tr.station .. ":" .. tostring(tr.stop) then
        F.slowFor = tr.station .. ":" .. tostring(tr.stop)
        play(EV.slowDown, "coming into " .. CC.stations[tr.station].name)
    end
    F.state, F.station = tr.state, tr.station
end

--- r41: the ride's time, paced (the palace's ring lines have had this since r35; the owner, 2026-12-14: "i want the ncart
--- train to be smoothed more"). A game's frames are not all as long as each other -- 80 ms, then 300, then 80 -- and a car
--- put where the clock says each frame steps 1 m, then 5 m, then 1 m: a stutter on top of the frame rate. The paced time
--- moves on by the frames' smoothed length (the last ~5 frames') and is pulled toward the clock by a share of the gap --
--- PACE_GAIN while it is small, up to PACE_GAIN_HI as it nears PACE_KNEE -- so each frame's step is about the same and a
--- change of frame rate is caught up in a few frames, never with a jump. Beyond PACE_MAX off the clock (a long hitch: a
--- load, the game minimised) it goes to the clock at once, counted. The car, the view, the body and the sounds take it;
--- the trains outside keep the clock (they are far and the server's).
local PACE_GAIN, PACE_GAIN_HI, PACE_KNEE, PACE_MAX, PACE_EMA, PACE_DT_MAX = 0.12, 0.35, 0.4, 0.8, 0.2, 0.5
local function paceT(r, Tc)
    local now = nowMs()
    if not r.paceT then r.paceT, r.paceAt, r.paceSnaps, r.paceOff = Tc, now, 0, 0.0 return Tc end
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
        r.paceSnaps = r.paceSnaps + 1
    end
    if T < r.paceT then T = r.paceT end                        -- never back
    r.paceT = T
    local off = math.abs(Tc - T)
    if off > r.paceOff then r.paceOff = off end
    return T
end

local function rideFrame(r, C, TV)
    local T = paceT(r, clockT())                               -- r41: the paced time
    local okP, p = pcall(CC.rideAt, r.g, r.unit, T)
    if not okP or not p then failed("reckoning the ride", p) return end
    r.pose = p
    local fms = nowMs() - (r.frameAt or nowMs())
    r.frameAt = nowMs()
    tmAdd(r, function(m)
        m.n = m.n + 1
        if fms > m.frameMax then m.frameMax = fms end
        if fms > 100 then m.slow = m.slow + 1 end
    end)
    local off, rot = viewLocal(r, p, T)
    if r.snd then rideSounds(r, T) end
    if r.body == "client" then
        measureClient(r, C)
        local changed = camStep(r, C, p, off, rot)
        if not r.stopBody and not bodyStep(r, TV, p, T, changed) and (r.tpFails or 0) >= 3 then
            bodyToServer(r, C, "this game's moves of the body refused: " .. tostring(r.tpWhy))
        end
        local q = r.req[#r.req]
        r.frames[#r.frames + 1] = { n = q and q.n, off = r.camOff }
        if #r.frames > FRAMES_KEEP then table.remove(r.frames, 1) end
        local f = r.frames[#r.frames - (r.lagL or 0)] or r.frames[1]
        local drawn = f and r.reqOf[f.n] or q
        r.frames[#r.frames].drawn = drawn and drawn.n
        if drawn then
            carsAt(r, drawn.p)
            stepTrains(drawn.p.x, drawn.p.y, drawn.p.z, drawn.T, r.g.line)
        end
    else
        local prev = r.prevPose or { p = p, T = T }
        carsAt(r, prev.p)
        stepTrains(prev.p.x, prev.p.y, prev.p.z, prev.T, r.g.line)
        camStep(r, C, p, off, rot)
        r.prevPose = { p = p, T = T }
    end
end

local function rideLoop(r)
    local C = camApi()
    local TV = travelApi()
    local lastCheck, misses = 0, 0
    while S.ride == r and not r.off and not S.stopped do
        local okF, err = pcall(rideFrame, r, C, TV)
        if not okF then failed("a frame of the ride", err) end
        local T = clockT()
        if nowMs() - (r.tm and r.tm.since or nowMs()) >= TM_EVERY_MS then tmReport(r, false) end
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
                        TriggerServerEvent("crystal_palace:city:lost", { id = r.id, why = tostring(why) })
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
        Wait(CrystalPalace.frameMs or 0)
    end
end

--- the server's start of a leg: true and the body's mover ("client": this game), or false and why
local function rideOn(r, msg)
    local C = camApi()
    if not C then return false, "this game has no scripted cameras (Open77.camera)" end
    r.g = { line = msg.line, Tb = tonumber(msg.Tb), Ta = tonumber(msg.Ta) }
    if not CC.lines[r.g.line] or not r.g.Tb or not r.g.Ta then return false, "a leg this game cannot reckon" end
    r.unit = tonumber(msg.unit) or 1
    if type(msg.seat) == "table" then
        r.seat = { u = tonumber(msg.seat.u) or r.unit, side = tonumber(msg.seat.side) or 1, j = tonumber(msg.seat.j) or 0 }
        log("ride #%s: seat %d on the %s side of car %d", tostring(r.id), r.seat.j + 1, r.seat.side > 0 and "right" or "left", r.unit + 1)
    end
    r.view = S.lastView or 1
    r.req, r.reqOf, r.frames, r.reqN, r.lagL, r.lagCount, r.lagN = {}, {}, {}, 0, 0, {}, 0
    r.tm, r.tmAll = tmNew(), tmNew()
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
    carsAt(r, p)
    pcall(stepTrains, p.x, p.y, p.z, T, r.g.line)
    if r.body == "client" then
        local ids = {}
        if r.interior then ids[#ids + 1] = r.interior end
        local t0 = nowMs()
        while propsDrawn(ids) == false and nowMs() - t0 < PROPS_WAIT_MS do Wait(50) end
        local drawnMs = nowMs() - t0
        T = clockT()
        p = CC.rideAt(r.g, r.unit, T)
        local okB = bodyStep(r, TV, p, T, true)
        if not okB then
            r.body, r.bodyWhy = "server", "this game's move of the body refused: " .. tostring(r.tpWhy)
        else
            local bx, by, bz = bodyOf(r, p)
            t0 = nowMs()
            while nowMs() - t0 < START_WAIT_MS do
                local hx, hy, hz = here()
                if hx and (hx - bx) ^ 2 + (hy - by) ^ 2 + (hz - bz) ^ 2 < 0.25 then break end
                Wait(CrystalPalace.frameMs or 0)
                T = clockT()
                p = CC.rideAt(r.g, r.unit, T)
                bx, by, bz = bodyOf(r, p)
                bodyStep(r, TV, p, T, false)
            end
            local hx, hy, hz = here()
            log("ride #%s: the body on the car's deck in %d ms (%s; the interior drawn in %d ms)", tostring(r.id), nowMs() - t0,
                hx and ("%.2f m from it"):format(math.sqrt((hx - bx) ^ 2 + (hy - by) ^ 2 + (hz - bz) ^ 2)) or "no position", drawnMs)
        end
    end
    local off, rot = viewLocal(r, p, T)
    local ok, id, err
    if r.body == "client" then
        ok, id, err = pcall(C.create, { attachTo = 0, offset = off, rotation = rot, fov = 72 })
        if ok and id then r.camOff, r.camRot = off, rot end
    else
        local bx, by, bz, yaw = bodyOf(r, p)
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
    r.snd = { state = "dwell", station = msg.from }
    r.snd.enter = play(EV.enter, "the ride starts")
    CreateThread(function() rideLoop(r) end)
    log("ride #%s: in the %s's train from %s to %s (%.0f s), view %s; the body moved by %s", tostring(r.id),
        CC.lines[r.g.line].name, tostring(msg.fromName), tostring(msg.toName), r.g.Ta - r.g.Tb, VIEWS[r.view],
        r.body == "client" and "this game, every frame" or ("the server (" .. tostring(r.bodyWhy) .. ")"))
    return true
end

-- r36 (the owner: "when i use the cart in the city and set a destination it chooses an entirely diffrenet one"): the
-- strip named the LEG's stop -- on a journey with a change, the station it changes at -- as if it were where the
-- journey went. It shows the stop chosen; a leg that ends at a change says so.
local function stripModel(r)
    local ln = CC.lines[r.line]
    local what = ln and ln.name:upper() or "NCART"
    local final = (r.final and r.final ~= "" and r.final ~= "nil") and r.final or r.toName
    if (r.legs or 1) > 1 then
        what = what .. ("  (%d/%d)"):format(r.leg or 1, r.legs)
        if final ~= r.toName then what = what .. ("  CHANGE AT %s"):format(r.toName:upper()) end
    end
    return { mode = "ride", color = ln and ln.color or "#E8B04A", what = what, route = r.fromName .. "  >  " .. final,
             now = "Doors closing", eta = "", pct = 0,
             keys = ("V  VIEW (%s)     E E  SKIP TO %s"):format(VIEWS[S.lastView or 1]:upper(), r.toName:upper()) }
end

RegisterNetEvent("crystal_palace:city:ride", function(msg)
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
    fade("the train comes in", 400)
    local d = doc()
    if d then pcall(function() d:merge("city", stripModel(r)) d:show() end) end
    CreateThread(function()
        local okRun, ok, why = pcall(rideOn, r, msg)
        if not okRun then ok, why = false, "raised: " .. tostring(ok) end
        if S.ride ~= r then
            if ok then rideOff(r, "ended before it began") end
            return
        end
        TriggerServerEvent("crystal_palace:city:view", { id = r.id, ok = ok, why = ok and ("view: " .. VIEWS[r.view or 1]) or why,
                                                         body = ok and r.body or nil })
        if not ok then
            log("ride #%s: cannot ride in the train here (%s): the server moves the body", tostring(r.id), tostring(why))
            r.noView = true
            if ui then pcall(function() ui:merge("city", { keys = "" }) end) end
        end
    end)
end)

RegisterNetEvent("crystal_palace:city:release", function(msg)
    local r = S.ride
    if type(msg) ~= "table" or not r or tostring(msg.id) ~= tostring(r.id) then
        log("a stray ride end from the server (%s): dropped", type(msg) == "table" and tostring(msg.id) or type(msg))
        return
    end
    if r.off or r.releasing then return end
    r.releasing = true
    r.stopBody = true
    local faded = msg.place ~= false and fade("the ride's end", RELEASE_HOLD_MS)
    log("ride #%s: the server ends the leg (%s): %s", tostring(r.id), tostring(msg.why), faded and "black, then the view lets go"
        or "the view lets go")
    SetTimeout(faded and RELEASE_FADE_MS or 0, function()
        rideOff(r, tostring(msg.why), true)
        if S.ride == r then S.ride = nil end
        if S.journey then S.journey.inTrain = false end
    end)
end)

RegisterNetEvent("crystal_palace:city:body", function(msg)
    local r = S.ride
    if type(msg) ~= "table" or not r or tostring(msg.id) ~= tostring(r.id) or r.off then return end
    local C = camApi()
    if msg.mode == "server" and C then bodyToServer(r, C, "the server's word: " .. tostring(msg.why), true) end
end)

RegisterNetEvent("crystal_palace:city:journey", function(msg)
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
            log("journey #%s: change at %s for the %s", tostring(j.id), tostring(msg.at), tostring(msg.line))
        end
    elseif msg.op == "end" then
        if S.ride then rideOff(S.ride, tostring(msg.why)) S.ride = nil end
        if S.journey then log("journey #%s over: %s", tostring(S.journey.id), tostring(msg.why)) end
        S.journey = nil
        if ui and not S.pick then pcall(function() ui:merge("city", { mode = "", keys = "" }) ui:hide() end) end
    end
end)

RegisterNetEvent("crystal_palace:city:refused", function(msg)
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
            TriggerServerEvent("crystal_palace:city:skip", { id = r.id })
        else
            r.skipArm = nowMs()
        end
        return
    end
    if S.ride or S.journey or not S.promptFor then return end
    openPick(S.promptFor, clockT())
end

local function onView()
    local r = S.ride
    if not (r and r.g and not r.off) then return end
    r.view = (r.view or 1) % #VIEWS + 1
    S.lastView = r.view
    r.viewSkip = 3
    log("ride #%s: the view: %s", tostring(r.id), VIEWS[r.view])
    if ui then pcall(function() ui:merge("city", { keys = ("V  VIEW (%s)     E E  SKIP TO %s"):format(VIEWS[r.view]:upper(),
        r.toName:upper()) }) end) end
end

local keyState = "no RegisterKeyMapping in this game"
if type(RegisterKeyMapping) == "function" then
    local ok, res, why = pcall(RegisterKeyMapping, "cp_city_use", "NCART (Night City): choose your stop / skip", "E", onUse)
    keyState = (ok and res) and "E ok" or ("E refused (" .. tostring(ok and why or res) .. ")")
    local okV, resV, whyV = pcall(RegisterKeyMapping, "cp_city_view", "NCART (Night City): change the view in the train", "V", onView)
    keyState = keyState .. ((okV and resV) and ", V ok" or (", V refused (" .. tostring(okV and whyV or resV) .. ")"))
end

-- ------------------------------------------------------------------ the loop
function S.describe()
    local T, server = clockT()
    local n = 0
    for _ in pairs(S.trains) do n = n + 1 end
    return ("%s; %s; %d trains out; props made %d, removed %d, failed %d, moves %d; prompt %s; list %s; journey %s; ride %s"):format(
        S.here and ("at " .. CC.stations[S.here].name) or "away from the stations", server and "the server's clock" or
        "this game's own clock", n, S.stats.made, S.stats.removed, S.stats.failed, S.stats.moves, S.promptFor or "-",
        S.pick and S.pick.from or "-", S.journey and (tostring(S.journey.from) .. ">" .. tostring(S.journey.to)) or "-",
        S.ride and (S.ride.from .. ">" .. S.ride.to .. ", view " .. VIEWS[S.ride.view or 1]) or "-")
end

if not CC or not CC.ok then
    log("%s: no city NCART in this build", VERSION)
elseif CFG.enabled == false then
    log("%s: city NCART switched off (config city.enabled)", VERSION)
else
    log("%s: %d lines, %d stations; trains %s; the list %s; the prompt %s; key %s", VERSION, #CC.order, #CC.stationOrder,
        propsOk and "as this game's props" or "NOT shown (no Open77.props)", nativeUi() and "NativeUI" or "not available",
        (AN and type(AN.create) == "function") and "card" or "not available", keyState)
    if CLK then CLK.want("city", true) end
    CreateThread(function()
        local waitedFrom = nowMs()
        local announced = false
        while CLK and not CLK.synced() and nowMs() - waitedFrom < CLOCK_WAIT_MS and not S.stopped do Wait(200) end
        local lastScan = 0
        while not S.stopped do
            local rr = S.ride
            if rr and rr.g and not rr.off then
                Wait(100)                                    -- the ride's own loop moves the trains, every frame
            elseif CLK and CLK.city == false then            -- r42: open77_ncart runs the city's NCART on this server
                if not S.standBack then
                    S.standBack = true
                    allIn("open77_ncart runs them on this server")
                    setPrompt(nil, 0)
                    closePick("open77_ncart runs the city's NCART")
                    S.here = nil
                    log("open77_ncart runs the city's NCART on this server: this copy stands back")
                end
                Wait(500)
            else
                if S.standBack then S.standBack = nil log("this copy runs the city's NCART again") end
                local px, py, pz = here()
                local T, server = clockT()
                if not announced then
                    announced = true
                    log("the trains run on %s", server and "the server's clock" or "this game's own clock (the server has not answered)")
                end
                if px and propsOk then
                    local ok, err = pcall(stepTrains, px, py, pz, T, nil)
                    if not ok then failed("the trains", err) end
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
                Wait(CrystalPalace.frameMs or 0)
            end
        end
    end)
end

AddEventHandler("onResourceStop", function(name)
    if name ~= GetCurrentResourceName() then return end
    S.stopped = true
    if S.ride then rideOff(S.ride, "the resource stopped") end
    allIn("the resource stopped")
    setPrompt(nil, 0)
    closePick("the resource stopped")
    if CLK then CLK.want("city", false) end
end)

RegisterCommand("cp_city_client", function()
    if not CC or not CC.ok then log("no city NCART in this build") return end
    log("%s", S.describe())
end, false)
