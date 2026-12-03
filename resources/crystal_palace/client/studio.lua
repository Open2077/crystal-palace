-- Crystal Palace (client): r37.4 -- the Sky Studio, drawn in this game and moved up and down on the server's clock.
--
-- The owner (2026-12-02): "build a super high tech futristic elevator ... brings the entire studio up to inside the
-- skydeck wrapped in glass ... it can retract underneath the skydeck as a white floor", "the booth is to small make it
-- larger", "it doesnt have the cloud nine clouds at the roof like i asked for". The studio is one model (the layout's
-- studio.body: shell, door, the DJ's counter, the PA stacks, the bars, the screens' still pictures), drawn here as this
-- game's own prop, with its lights, Cloud Nine's clouds under its ceiling and whatever rides it (the DJ screens' panels:
-- client/djbooth.lua, CrystalPalace.studioRide). The server (server/studio.lua) says the state -- down, rising, up,
-- lowering -- and when the ride began on its clock; every frame of a ride this game works out the height from the clock
-- (CrystalPalace.clock: the server's time here) and moves every part to it in the same frame, so nothing slides against
-- the frame however low the frame rate: the parts move together or not at all. Down, its roof is the deck's floor (6 mm
-- proud); its sector (STU) is off here then (CrystalPalace.sectorOff), as on the server.
-- The call point (the white pillar beside its door) shows a card within reach; E asks the server (staff only: it checks).
-- Drawn within studio.near (across) and dz (height); nothing is drawn farther. Logged as "[crystal_palace] studio: ..." in
-- the game's Open77 log: the start line (the parts, the clock, the key), every state from the server, every ride (its
-- frames and the slowest one), parts made and dropped, every failure (the first five, then one in a hundred);
-- /cp_studio_client prints the state.
-- r37.5 (0.37.0): the owner: "add more clouds", "make button on inside to retract under floor while dj is inside booth",
-- "it doesnt have collision", "make ... the visulizer dance", "there isnt actual glass walls". Forty-four clouds; the
-- control post inside (a card, E: the server takes the studio down with whoever is in it, or up) -- a ride that carries
-- riders moves this game's own body with the floor every frame (Open77.travel.teleport) when it stands in it, down into
-- its pit (a room under the deck: the world's floor and walls) and up again; the glass is the game's own window glass,
-- each pane a prop (there while the studio is up or moving, or down with this player in its pit); the fence keeps this
-- game's own body out of its glass and furniture while it is up (in and out by its doorway only); the visualizer's 40
-- bars are props sliding up out of the ledge's slot with the music (the DJ booth's levels when it has them).
local VERSION = "0.37.0"
local L = CrystalPalace and CrystalPalace.layout or {}
local ST = type(L.studio) == "table" and L.studio or nil
local PR = type(Open77) == "table" and Open77.props or nil
local AN = type(Open77) == "table" and Open77.anchors or nil
local CLK = CrystalPalace and CrystalPalace.clock
local SC = (CrystalPalace.config and CrystalPalace.config.studio) or {}
local NEAR = tonumber(SC.near) or 160.0
local DZ = tonumber(SC.dz) or 60.0
local CALL_R = tonumber(SC.callRadius) or 2.2
local SCAN_MS = 250

local S = { state = "down", t0 = nil, dur = 0, recvMono = 0, age = 0, seq = -1, have = false, drawn = false,
            body = nil, lights = {}, clouds = {}, riders = {}, off = nil, prompt = nil, lastAsk = -10000,
            panes = {}, bars = {}, barH = {}, riding = nil, inPrompt = nil, ridersRide = false, fence = { pushes = 0 },
            stats = { states = 0, made = 0, dropped = 0, moves = 0, failed = 0, rides = 0, frames = 0, slowMs = 0, asks = 0 },
            said = {} }
CrystalPalace.sectorOff = CrystalPalace.sectorOff or {}

local function log(fmt, ...)
    local ok, line = pcall(string.format, fmt, ...)
    print("[crystal_palace] studio: " .. (ok and line or tostring(fmt)))
end
local function failed(what, err)
    S.stats.failed = S.stats.failed + 1
    if S.stats.failed <= 5 or S.stats.failed % 100 == 0 then
        log("%s failed (%d so far): %s", what, S.stats.failed, tostring(err))
    end
end
local function nowMs() return math.floor(tonumber(GetGameTimer()) or 0) end
local function here()
    if type(Open77) ~= "table" or type(Open77.character) ~= "table" or type(Open77.character.position) ~= "function" then
        return nil
    end
    local ok, x, y, z = pcall(Open77.character.position)
    if ok and type(x) == "table" then return { x = x.x, y = x.y, z = x.z } end
    if ok and type(x) == "number" then return { x = x, y = y, z = z } end
    return nil
end

-- ------------------------------------------------------------------ where it is: the offset from its up place
local function ease(t) return t * t * (3 - 2 * t) end
--- seconds into the current ride, on the server's clock when this game has it, else on the time since the state came
local function rideAge()
    if S.t0 and CLK and CLK.synced and CLK.synced() then
        local t = CLK.now()
        if t then return t - S.t0, true end
    end
    return S.age + (nowMs() - S.recvMono) / 1000.0, false
end
--- the studio's height against its up place (m, 0 up, -drop down) and whether it is moving
local function offset()
    local drop = tonumber(ST and ST.drop) or 0
    if S.state == "up" then return 0.0, false end
    if S.state == "down" or S.dur <= 0 then return -drop, false end
    local t = math.max(0.0, math.min(1.0, rideAge() / (S.dur / 1000.0)))
    local e = ease(t)
    if S.state == "rising" then return -drop * (1.0 - e), t < 1.0 end
    return -drop * e, t < 1.0                                    -- lowering
end

function CrystalPalace.studioOffset() return (offset()) end
function CrystalPalace.studioState() return S.state end

-- ------------------------------------------------------------------ the parts
local function make(opts, what)
    if not PR or type(PR.create) ~= "function" then return nil end
    local ok, id, why = pcall(PR.create, opts)
    if not ok or not id then failed("making " .. what, ok and why or id) return nil end
    S.stats.made = S.stats.made + 1
    return id
end
local function move(id, x, y, z, yaw, what)
    local ok, done, why = pcall(PR.setTransform, id, { position = { x = x, y = y, z = z }, yaw = yaw })
    if not ok or done == false then failed("moving " .. what, ok and why or done) return false end
    S.stats.moves = S.stats.moves + 1
    return true
end
local function drop(id, what)
    if not id then return end
    local ok, err = pcall(PR.remove, id)
    if not ok then failed("dropping " .. what, err) else S.stats.dropped = S.stats.dropped + 1 end
end
local function rgbOf(l)
    if type(l.color) == "table" then return { x = l.color[1], y = l.color[2], z = l.color[3] } end
    local k = tonumber(l.temp) or 5500                           -- a white light by its temperature (warm to cool)
    local t = math.max(0, math.min(1, (k - 3000) / 4000))
    return { x = 1.0, y = 0.80 + 0.17 * t, z = 0.62 + 0.36 * t }
end

--- every part at the offset: the body, the lights, the clouds, the riders -- one frame, all of them
local function placeAll(off)
    if not S.drawn then return end
    if S.body then move(S.body, ST.x, ST.y, ST.floor + off, ST.yaw, "the studio") end
    for _, l in ipairs(S.lights) do move(l.id, l.def.x, l.def.y, l.def.z + off, 0.0, "a light") end
    for _, c in ipairs(S.clouds) do move(c.id, c.def.x, c.def.y, c.def.z + off, c.def.yaw or 0.0, "a cloud") end
    for id, r in pairs(S.riders) do move(id, r.x, r.y, r.z + off, r.yaw, r.what) end
    for _, q in ipairs(S.panes) do move(q.id, q.def.x, q.def.y, q.def.z + off, q.def.yaw or 0.0, "a pane") end
    for i, b in ipairs(S.bars) do move(b.id, b.x, b.y, b.z0 + off + (S.barH[i] or 0), ST.yaw, "a bar") end
    S.off = off
end

local function drawUp(why)
    if S.drawn or not ST then return end
    local off = offset()
    S.body = make({ model = ST.body, position = { x = ST.x, y = ST.y, z = ST.floor + off }, yaw = ST.yaw, collision = false },
        "the studio")
    if not S.body then
        if not S.said.body then S.said.body = true log("the studio's model could not be drawn here (see above): nothing of it shows") end
        return
    end
    S.drawn = true
    for i, l in ipairs(ST.lights or {}) do
        local light = { color = rgbOf(l), intensity = tonumber(l.intensity) or 500, radius = tonumber(l.radius) or 6,
                        spot = false, enabled = true }
        local id = make({ kind = "light", model = "light", position = { x = l.x, y = l.y, z = l.z + off }, light = light },
            "light " .. i)
        if id then S.lights[#S.lights + 1] = { id = id, def = l } end
    end
    if SC.clouds ~= false then
        for i, c in ipairs(ST.clouds or {}) do
            local sc = tonumber(c.scale) or 1.0
            local id = make({ model = c.model, position = { x = c.x, y = c.y, z = c.z + off }, yaw = c.yaw or 0.0,
                              scale = { x = sc, y = sc, z = sc }, collision = false }, "cloud " .. i)
            if id then S.clouds[#S.clouds + 1] = { id = id, def = c } end
        end
    end
    for id, r in pairs(S.riders) do move(id, r.x, r.y, r.z + off, r.yaw, r.what) end
    S.off = off
    log("drawn (%s): the studio, %d lights, %d clouds, %d riding it; %s, %.2f m from its up place", why, #S.lights,
        #S.clouds, (function() local n = 0 for _ in pairs(S.riders) do n = n + 1 end return n end)(), S.state, off)
end

local panesDown, barsDown
local function drawDown(why)
    if not S.drawn then return end
    panesDown(why)
    barsDown(why)
    drop(S.body, "the studio")
    for _, l in ipairs(S.lights) do drop(l.id, "a light") end
    for _, c in ipairs(S.clouds) do drop(c.id, "a cloud") end
    S.body, S.lights, S.clouds, S.drawn, S.off = nil, {}, {}, false, nil
    log("dropped (%s)", why)
end

--- a prop that rides the studio (its place when the studio is up); moved with it from now on
function CrystalPalace.studioRide(id, upPos, yaw, what)
    if not id or type(upPos) ~= "table" then return end
    S.riders[id] = { x = upPos.x, y = upPos.y, z = upPos.z, yaw = yaw or 0.0, what = what or "a rider" }
    if S.off and S.off ~= 0 then move(id, upPos.x, upPos.y, upPos.z + S.off, yaw or 0.0, what or "a rider") end
end
function CrystalPalace.studioUnride(id) if id then S.riders[id] = nil end end

-- ------------------------------------------------------------------ r37.5: the glass, the bars, the fence, riding
local GLASS = ST and ST.glass
local BARS = ST and ST.bars
local FENCE = ST and ST.fence
local BTN = ST and ST.button
local PIT = tonumber(ST and ST.pitFloor)
local BARS_NEAR = tonumber(SC.barsNear) or 40.0      -- the bars dance this close (across)
local FENCE_NEAR = 18.0                               -- the fence watches this close
local BAR_HZ = 30

local function frame(lx, ly)
    local a = math.rad(ST.yaw or 0)
    local c, s_ = math.cos(a), math.sin(a)
    return ST.x + c * lx - s_ * ly, ST.y + s_ * lx + c * ly
end
local function toLocal(x, y)
    local a = math.rad(ST.yaw or 0)
    local c, s_ = math.cos(a), math.sin(a)
    local dx, dy = x - ST.x, y - ST.y
    return c * dx + s_ * dy, -s_ * dx + c * dy
end
--- in its pit (it is down, the player under the deck within its footprint)
local function inPit(p)
    if not p or not PIT then return false end
    local lx, ly = toLocal(p.x, p.y)
    return math.abs(lx) <= (ST.w or 0) / 2 and math.abs(ly) <= (ST.d or 0) / 2 and p.z > PIT - 1.0 and p.z < ST.deck - 0.4
end
--- inside it where it is now (z within its floor and ceiling at the offset)
local function insideNow(p, off)
    if not p then return false end
    local lx, ly = toLocal(p.x, p.y)
    local fl = ST.floor + (off or 0)
    return math.abs(lx) <= (ST.w or 0) / 2 - 0.1 and math.abs(ly) <= (ST.d or 0) / 2 - 0.1 and p.z > fl - 0.6 and p.z < fl + 3.0
end
local function headingNow()
    local C = type(Open77) == "table" and Open77.character or nil
    if type(C) == "table" and type(C.state) == "function" then
        local ok, st = pcall(C.state)
        if ok and type(st) == "table" then
            local f = st.forward
            if type(f) == "table" and type(f.x) == "number" and (f.x ~= 0 or f.y ~= 0) then return math.deg(math.atan(-f.x, f.y)) end
            if type(st.yaw) == "number" then return st.yaw end
        end
    end
    return 0.0
end
local function teleport(x, y, z, why)
    local TV = type(Open77) == "table" and Open77.travel or nil
    if type(TV) ~= "table" or type(TV.teleport) ~= "function" then
        if not S.said.notv then S.said.notv = true log("no Open77.travel.teleport in this game: %s cannot be done here", why) end
        return false
    end
    local ok, res, err = pcall(TV.teleport, x, y, z, headingNow())
    if not ok or res == false then failed(why, ok and err or res) return false end
    return true
end

-- the glass: the game's window glass, a pane a prop (solid where the game's glass is); there while the studio is up or
-- moving, or down with this player in its pit (never a pane left standing in the deck)
function panesDown(why)
    if #S.panes == 0 then return end
    for _, q in ipairs(S.panes) do drop(q.id, "a pane") end
    S.panes = {}
    log("its glass dropped (%s)", tostring(why))
end
local function panesUp(why)
    if #S.panes > 0 or not GLASS or type(ST.panes) ~= "table" then return end
    local off = offset()
    for i, q in ipairs(ST.panes) do
        local id = make({ model = GLASS, position = { x = q.x, y = q.y, z = q.z + off }, yaw = q.yaw or 0.0,
                          scale = { x = q.sx, y = q.sy, z = q.sz } }, "pane " .. i)
        if id then S.panes[#S.panes + 1] = { id = id, def = q } end
    end
    log("its glass up (%s): %d of %d panes, the game's window glass", tostring(why), #S.panes, #ST.panes)
end

-- the bars: each a prop sliding up out of the ledge's slot with the music (the DJ booth's levels when it has them)
function barsDown(why)
    if #S.bars == 0 then return end
    for _, b in ipairs(S.bars) do drop(b.id, "a bar") end
    S.bars = {}
    log("the bars dropped (%s)", tostring(why))
end
local function barsUp(why)
    if #S.bars > 0 or type(BARS) ~= "table" or type(BARS.x) ~= "table" then return end
    local off = offset()
    for i, lx in ipairs(BARS.x) do
        local x, y = frame(lx, BARS.y)
        local z0 = ST.floor + BARS.z0 - BARS.len
        S.barH[i] = BARS.hmin
        local id = make({ model = BARS.meshes[BARS.mesh[i]] or BARS.meshes[1], position = { x = x, y = y, z = z0 + off + BARS.hmin },
                          yaw = ST.yaw, scale = { x = 1.0, y = 1.0, z = BARS.len }, collision = false }, "bar " .. i)
        if id then S.bars[#S.bars + 1] = { id = id, x = x, y = y, z0 = z0 } end
    end
    log("the bars up (%s): %d of %d, dancing within %.0f m", tostring(why), #S.bars, #BARS.x, BARS_NEAR)
end
local function barLevels(t)
    local n = #S.bars
    if CrystalPalace.djBarsAt then
        local ok, b = pcall(CrystalPalace.djBarsAt, n, t)
        if ok and type(b) == "table" and #b >= n then return b, "the booth's" end
    end
    local st = CrystalPalace.musicState and select(2, pcall(CrystalPalace.musicState)) or nil
    local on = type(st) == "table" and (st.playing or st.on)
    local o = {}
    for i = 1, n do
        local w = 0.5 + 0.5 * math.sin(t * 7.3 + i * 0.55) * math.sin(t * 2.1 + i * 0.21)
        o[i] = on and math.floor(18 + 70 * w * (0.6 + 0.4 * math.abs(math.sin(t * 4.0)))) or 4
    end
    return o, "its own"
end
local function danceBars(off)
    local t = nowMs() / 1000.0
    local lv, src = barLevels(t)
    if src ~= S.barSrc then S.barSrc = src log("the bars dance to %s levels", src) end
    for i, b in ipairs(S.bars) do
        local v = math.max(0, math.min(100, tonumber(lv[i]) or 0))
        local h = BARS.hmin + (BARS.hmax - BARS.hmin) * v / 100.0
        if math.abs(h - (S.barH[i] or 0)) > 0.004 then
            S.barH[i] = h
            move(b.id, b.x, b.y, b.z0 + off + h, ST.yaw, "a bar")
        end
    end
end

-- the fence (the owner: "add colliosn to the whole studio"): while it is up, this game keeps its own body out of its glass,
-- its counter, its PA stacks, behind its media wall and its control post -- in and out by the doorway only
local function classify(lx, ly)
    local F = FENCE
    if math.abs(lx) > F.outer[1] or math.abs(ly) > F.outer[2] then return "out" end
    if ly > F.inner[2] - 0.05 and lx >= F.door[1] and lx <= F.door[2] then return "door" end
    if math.abs(lx) < F.inner[1] and ly < F.inner[2] and ly > F.back then
        for _, b in ipairs(F.boxes) do
            if lx > b[1] and lx < b[2] and ly > b[3] and ly < b[4] then return "wall" end
        end
        return "in"
    end
    return "wall"
end
local function fenceTick(p)
    local Fs = S.fence
    if not FENCE or S.state ~= "up" or not p or math.abs(p.z - ST.floor) > 2.6 then Fs.last, Fs.good = nil, nil return end
    local lx, ly = toLocal(p.x, p.y)
    local c = classify(lx, ly)
    local crossed = (c == "in" and Fs.last == "out") or (c == "out" and Fs.last == "in")
    if (c == "wall" or crossed) and Fs.good then
        local t = nowMs()
        if not Fs.at or t - Fs.at >= 50 then
            Fs.at = t
            Fs.pushes = Fs.pushes + 1
            if Fs.pushes <= 3 or Fs.pushes % 50 == 0 then
                log("fence: kept out of %s (%d so far)", crossed and "crossing its glass" or "its glass or furniture", Fs.pushes)
            end
            teleport(Fs.good.x, Fs.good.y, p.z, "the fence")
        end
        return
    end
    if c ~= "wall" then Fs.good, Fs.last = { x = p.x, y = p.y }, c end
end

-- riding (the owner: "retract under floor while dj is inside booth"): a ride that carries riders moves this game's own
-- body with the floor every frame when it stands in it -- down into its pit, or up out of it
local function rideStart()
    local p = here()
    S.riding = nil
    if not S.ridersRide or not p then return end
    local off0 = S.state == "rising" and -(tonumber(ST.drop) or 0) or 0.0
    if not insideNow(p, off0) then return end
    S.riding = { from = nowMs(), frames = 0, pushes = 0 }
    log("riding the studio %s (standing in it at %.2f m)", S.state == "rising" and "up" or "down", p.z - (ST.floor + off0))
end
local function rideStep(off, moving)
    local r = S.riding
    if not r then return end
    local p = here()
    if not p then return end
    local lx, ly = toLocal(p.x, p.y)
    local hx, hy = (ST.w or 0) / 2 - 0.45, (ST.d or 0) / 2 - 0.45
    lx, ly = math.max(-hx, math.min(hx, lx)), math.max(-hy, math.min(hy, ly))
    local x, y = frame(lx, ly)
    if teleport(x, y, ST.floor + off + 0.02, "riding the studio") then r.frames = r.frames + 1 end
    if not moving then
        log("the ride with the studio is over: %d frames, %.1f s, at %.2f m", r.frames, (nowMs() - r.from) / 1000, off)
        S.riding = nil
    end
end

-- the control post inside: a card, E (the same key as the call point's: whichever card shows)
local function setInPrompt(on)
    if not AN or type(AN.create) ~= "function" then return end
    if not on then
        if S.inPrompt then
            if type(AN.remove) == "function" then pcall(AN.remove, S.inPrompt) else pcall(AN.update, S.inPrompt, { visible = false }) end
            S.inPrompt = nil
        end
        return
    end
    local label = S.state == "down" and "Take the Sky Studio up" or "Take the Sky Studio down (with you)"
    if S.inPrompt and S.inLabel == label then return end
    if S.inPrompt then setInPrompt(false) end
    local off = offset()
    local ok, h, why = pcall(AN.create, { render = "card", position = { x = BTN.x, y = BTN.y, z = BTN.z + off + 1.45 },
        maxDistance = (BTN.r or 1.6) + 3.0, tag = "sky-studio-inside", presentation = { label = label,
        sublabel = S.state == "down" and "Staff only (anyone else: E takes you out to the deck)" or "Staff only",
        key = "E", color = "#FFE8FB", accent = "#FF5FD2", background = "#1A0618F0" } })
    if ok and h then S.inPrompt, S.inLabel = h, label else failed("the control post's card", ok and why or h) end
end
local function atButton(p)
    if not BTN or not p or S.state == "rising" or S.state == "lowering" then return false end
    local off = offset()
    if not insideNow(p, off) then return false end
    return math.sqrt((p.x - BTN.x) ^ 2 + (p.y - BTN.y) ^ 2) <= (BTN.r or 1.6)
end

-- ------------------------------------------------------------------ the server's word
RegisterNetEvent("crystal_palace:studio:state", function(msg)
    if type(msg) ~= "table" or type(msg.state) ~= "string" then return end
    local seq = tonumber(msg.seq) or 0
    S.stats.states = S.stats.states + 1
    local was = S.state
    S.state, S.dur, S.t0, S.age = msg.state, tonumber(msg.dur) or 0, tonumber(msg.t0), tonumber(msg.age) or 0
    S.recvMono, S.seq, S.have = nowMs(), seq, true
    CrystalPalace.sectorOff[ST and ST.sector or "STU"] = (S.state == "down") or nil
    S.ridersRide = msg.riders == true
    if S.state == "rising" or S.state == "lowering" then
        S.stats.rides = S.stats.rides + 1
        S.rideFrames, S.rideSlow, S.rideFrom, S.rideLogged = 0, 0, nowMs(), false
        if CLK then CLK.want("studio", true) end
        rideStart()                                   -- r37.5: standing in it, this game rides with it
    else
        if CLK then CLK.want("studio", false) end
        if S.riding then rideStep(S.state == "up" and 0.0 or -(tonumber(ST.drop) or 0), false) end
    end
    local age, onServer = rideAge()
    log("the server: %s -> %s (#%d%s, by %s)%s", was, S.state, seq,
        S.dur > 0 and (", %.1f s ride, %.2f s in on %s clock"):format(S.dur / 1000, age, onServer and "the server's" or "this game's") or "",
        tostring(msg.by or "-"), S.drawn and "" or " -- not drawn here (far)")
    if S.drawn then placeAll((offset())) end
end)

-- ------------------------------------------------------------------ the call point: a card, E
local function setPrompt(on)
    if not AN or type(AN.create) ~= "function" then return end
    if not on then
        if S.prompt then
            if type(AN.remove) == "function" then pcall(AN.remove, S.prompt) else pcall(AN.update, S.prompt, { visible = false }) end
            S.prompt = nil
        end
        return
    end
    local label = (S.state == "down" or S.state == "lowering") and "Call the Sky Studio up" or "Send the Sky Studio down"
    if S.prompt and S.promptLabel == label then return end
    if S.prompt then setPrompt(false) end
    local pl = ST.pillar
    local ok, h, why = pcall(AN.create, { render = "card", position = { x = pl.x, y = pl.y, z = pl.z + (pl.h or 1.16) + 0.45 },
        maxDistance = CALL_R + 4.0, tag = "sky-studio", presentation = { label = label, sublabel = "Staff only", key = "E",
        color = "#E8FBFF", accent = "#4FE3FF", background = "#061722F0" } })
    if ok and h then S.prompt, S.promptLabel = h, label else failed("the call point's card", ok and why or h) end
end

local function onKey()
    local t = nowMs()
    if S.inPrompt and t - S.lastAsk >= 1500 then
        -- r37.5: the control post inside -- down with whoever is in it, or up
        S.lastAsk = t
        S.stats.asks = S.stats.asks + 1
        log("E at the control post inside: asking the server to take it %s (it is %s)", S.state == "down" and "up" or "down", S.state)
        TriggerServerEvent("crystal_palace:studio:inside", {})
        return
    end
    if not S.prompt or t - S.lastAsk < 1500 then return end
    S.lastAsk = t
    S.stats.asks = S.stats.asks + 1
    local want = (S.state == "down" or S.state == "lowering") and "up" or "down"
    log("E at the call point: asking the server to send it %s (it is %s)", want, S.state)
    TriggerServerEvent("crystal_palace:studio:call", { want = want })
end

local keyState = "no RegisterKeyMapping in this game"
if ST and type(RegisterKeyMapping) == "function" then
    local ok, res, why = pcall(RegisterKeyMapping, "cp_studio_call", "Sky Studio: call it up / send it down (staff)", "E", onKey)
    keyState = (ok and res ~= false) and "E" or ("refused: " .. tostring(ok and why or res))
end

if type(RegisterCommand) == "function" then
    RegisterCommand("cp_studio_client", function()
        local off, moving = 0, false
        if ST then off, moving = offset() end
        log("%s: %s (#%d%s), %.2f m from its up place%s; %s; %d lights, %d clouds, %d riders; states %d, rides %d, frames %d "
            .. "(slowest %d ms), made %d, dropped %d, moves %d, failed %d; E %s, asks %d", VERSION, S.state, S.seq,
            S.have and "" or ", no word from the server yet", off, moving and " (moving)" or "", S.drawn and "drawn" or "not drawn",
            #S.lights, #S.clouds, (function() local n = 0 for _ in pairs(S.riders) do n = n + 1 end return n end)(),
            S.stats.states, S.stats.rides, S.stats.frames, S.stats.slowMs, S.stats.made, S.stats.dropped, S.stats.moves,
            S.stats.failed, keyState, S.stats.asks)
    end, false)
end

-- ------------------------------------------------------------------ the loops
-- near or far (every SCAN_MS): drawn or dropped, the card; asks the server for the state until it says it
CreateThread(function()
    if not ST or type(ST.body) ~= "string" then
        log("%s: no rising Sky Studio in this build's layout", VERSION)
        return
    end
    if not PR or type(PR.create) ~= "function" or type(PR.setTransform) ~= "function" then
        log("%s: no Open77.props (create, setTransform) in this game: the Sky Studio is not drawn here", VERSION)
        return
    end
    CrystalPalace.sectorOff[ST.sector or "STU"] = true                -- down until the server says otherwise
    log("%s: the Sky Studio at %.1f %.1f (floor %.2f; %.1f x %.1f m; %.3f m down in its pit), %d lights, %d clouds; drawn "
        .. "within %.0f m (%.0f m in height); the call point at %.1f %.1f (E within %.1f m: %s)", VERSION, ST.x, ST.y, ST.floor,
        ST.w or 0, ST.d or 0, ST.drop or 0, #(ST.lights or {}), #(ST.clouds or {}), NEAR, DZ, ST.pillar.x, ST.pillar.y, CALL_R,
        keyState)
    local lastHello = -60000
    while true do
        local p = here()
        local t = nowMs()
        if not S.have and t - lastHello > 10000 then
            lastHello = t
            TriggerServerEvent("crystal_palace:studio:hello")
        end
        if p then
            local d = math.sqrt((p.x - ST.x) ^ 2 + (p.y - ST.y) ^ 2)
            local near = d <= NEAR and math.abs(p.z - ST.deck) <= DZ
            if near and not S.drawn then drawUp(("%.0f m away"):format(d))
            elseif not near and S.drawn and (d > NEAR + 20 or math.abs(p.z - ST.deck) > DZ + 10) then drawDown(("%.0f m away"):format(d)) end
            -- r37.5: the glass while it is up or moving, or down with this player in its pit; the bars near
            if S.drawn then
                if S.state ~= "down" or inPit(p) then panesUp(S.state) else panesDown("it is down and you are not in its pit") end
                if d <= BARS_NEAR and math.abs(p.z - ST.deck) <= 12.0 then barsUp(("%.0f m away"):format(d))
                elseif d > BARS_NEAR + 8 or math.abs(p.z - ST.deck) > 16.0 then barsDown(("%.0f m away"):format(d)) end
            end
            if atButton(p) and (not CrystalPalace.promptWins or CrystalPalace.promptWins("studio-inside", 0.1)) then
                setInPrompt(true)
            else
                if S.inPrompt and CrystalPalace.promptWins then CrystalPalace.promptWins("studio-inside", nil) end
                if S.inPrompt then setInPrompt(false) end
            end
            local pl = ST.pillar
            local dp = math.sqrt((p.x - pl.x) ^ 2 + (p.y - pl.y) ^ 2)
            local atPillar = dp <= CALL_R and math.abs(p.z - pl.z) <= 2.0
            if atPillar and (not CrystalPalace.promptWins or CrystalPalace.promptWins("studio", dp)) then
                setPrompt(true)
            else
                if not atPillar and CrystalPalace.promptWins then CrystalPalace.promptWins("studio", nil) end
                if S.prompt then setPrompt(false) end
            end
        end
        Wait(SCAN_MS)
    end
end)

-- every frame of a ride: every part to the height on the clock (and once more at its end, exactly)
CreateThread(function()
    if not ST or type(ST.body) ~= "string" or not PR then return end
    while true do
        if S.drawn and (S.state == "rising" or S.state == "lowering") then
            local t0 = nowMs()
            local off, moving = offset()
            if off ~= S.off then placeAll(off) end
            if S.riding then rideStep(off, moving) end
            S.stats.frames = S.stats.frames + 1
            S.rideFrames = (S.rideFrames or 0) + 1
            local dt = nowMs() - t0
            if dt > S.stats.slowMs then S.stats.slowMs = dt end
            if not moving and not S.rideLogged then
                S.rideLogged = true
                log("the ride (%s) is over here: %d frames, %.1f s, at %.3f m", S.state, S.rideFrames, (nowMs() - (S.rideFrom or t0)) / 1000, off)
            end
            Wait(CrystalPalace.frameMs or 0)                         -- every frame (0: the next one)
        else
            S.rideLogged = false
            local fast = false
            if S.drawn then
                local off = offset()
                if off ~= S.off then placeAll(off) end               -- a state that came in while far, now near
                -- r37.5: the fence near it while it is up; the bars dancing (30 a second at most)
                local p = here()
                if p and S.state == "up" and math.sqrt((p.x - ST.x) ^ 2 + (p.y - ST.y) ^ 2) <= FENCE_NEAR then
                    fenceTick(p)
                    fast = true
                end
                if #S.bars > 0 then
                    local t = nowMs()
                    if not S.barAt or t - S.barAt >= 1000 / BAR_HZ then
                        S.barAt = t
                        danceBars(off)
                    end
                    fast = true
                end
            end
            Wait(fast and (CrystalPalace.frameMs or 0) or 100)
        end
    end
end)
