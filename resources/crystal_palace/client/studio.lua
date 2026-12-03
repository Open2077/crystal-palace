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
local VERSION = "0.36.0"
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

local function drawDown(why)
    if not S.drawn then return end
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

-- ------------------------------------------------------------------ the server's word
RegisterNetEvent("crystal_palace:studio:state", function(msg)
    if type(msg) ~= "table" or type(msg.state) ~= "string" then return end
    local seq = tonumber(msg.seq) or 0
    S.stats.states = S.stats.states + 1
    local was = S.state
    S.state, S.dur, S.t0, S.age = msg.state, tonumber(msg.dur) or 0, tonumber(msg.t0), tonumber(msg.age) or 0
    S.recvMono, S.seq, S.have = nowMs(), seq, true
    CrystalPalace.sectorOff[ST and ST.sector or "STU"] = (S.state == "down") or nil
    if S.state == "rising" or S.state == "lowering" then
        S.stats.rides = S.stats.rides + 1
        S.rideFrames, S.rideSlow, S.rideFrom, S.rideLogged = 0, 0, nowMs(), false
        if CLK then CLK.want("studio", true) end
    elseif CLK then
        CLK.want("studio", false)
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
            if S.drawn then
                local off = offset()
                if off ~= S.off then placeAll(off) end               -- a state that came in while far, now near
            end
            Wait(100)
        end
    end
end)
