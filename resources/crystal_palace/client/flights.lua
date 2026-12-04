-- Crystal Palace (client): r37.3 -- flights to the palace in the game (server/flights.lua books, web/flights.html shows).
--
-- At Orbital Air's desk in NCX Spaceport (the server sends where: crystal_palace:flights:desk) a card shows; E asks the
-- server for the booking menu and this game opens it (web/flights.html, the mouse given to it): the classes, their prices,
-- the balance. Book: the server takes the payment and starts the hand scan (the page's scanner, the player's hand held
-- up); then the launch -- this game's scripted camera on the launch pad: the thrust, the craft climbing into the sky with
-- its trail (the game's own fire and smoke effects, played here only), the camera following it up, a fade -- and tells the
-- server it is over; the server takes the player aboard a shuttle docked at the palace and seats them; this game shows the
-- ship at its dock from outside for a few seconds, then gives the view back: the player in their seat (E stands up).
-- A game without scripted cameras skips the launch's view (the server boards them at once). Logged as
-- "[crystal_palace] flights: ..." in the game's Open77 log: every step, every refusal, the camera's and the effects'
-- failures; /cp_flights_client prints the state.
-- r40 (0.40.0): the launch has its rocket -- Orbital Air's own on NCX's launch mount (config.flights.rocket), a prop
-- made here for the launch: it fires on the mount, lifts off and climbs out of sight, the camera south of the mount
-- (config.flights.launchView) following it up; black for a moment first while it comes in.
local VERSION = "0.40.0"
local SCAN_MS = 300
local REACH = 2.6
local AN = type(Open77) == "table" and Open77.anchors or nil
local S = { desk = nil, prompt = nil, page = nil, ready = false, queue = {}, why = nil, open = false, asks = 0, lastAsk = -10000,
            stage = nil, n = nil, cam = nil, fx = 0, fxFailed = 0, light = nil, launches = 0 }
CrystalPalace.flightsClient = S

local function log(fmt, ...)
    local ok, line = pcall(string.format, fmt, ...)
    print("[crystal_palace] flights: " .. (ok and line or tostring(fmt)))
end
local function nowMs() return math.floor(tonumber(GetGameTimer()) or 0) end
local failNote = {}
local function failed(what, reason)
    local t = nowMs()
    if failNote[what] == nil or t - failNote[what] >= 60000 then
        failNote[what] = t
        log("%s failed: %s", what, tostring(reason))
    end
end

local function here()
    if type(Open77) ~= "table" or type(Open77.character) ~= "table" or type(Open77.character.position) ~= "function" then
        return nil
    end
    local ok, x, y, z = pcall(Open77.character.position)
    if ok and type(x) == "table" then return { x = x.x, y = x.y, z = x.z } end
    if ok and type(x) == "number" then return { x = x, y = y, z = z } end
    return nil
end

-- ------------------------------------------------------------------ the page
local function send(ev, payload)
    if not S.page then return false end
    if not S.ready then
        S.queue[#S.queue + 1] = { ev, payload }
        if #S.queue > 10 then table.remove(S.queue, 1) end
        return true
    end
    local ok, err = pcall(S.page.send, S.page, ev, payload)
    if not ok then log("the page refused %s: %s", ev, tostring(err)) end
    return ok
end

local function focus(on, why)
    if not S.page then return end
    local ok, res, reason = pcall(S.page.setFocus, S.page, on, on)
    log("the booking menu %s the keyboard and mouse (%s)%s", on and "takes" or "gives back", why,
        (ok and res ~= false) and "" or (" -- refused: " .. tostring(ok and reason or res)))
end

local function close(why)
    if not S.open then return end
    S.open = false
    send("flights:hide", {})
    focus(false, why)
    log("the booking menu closed (%s)", why)
end
S.close = close

local function makePage()
    if S.page or S.why then return S.page end
    local make = (type(Open77) == "table" and type(Open77.webui) == "table" and Open77.webui.create) or
        (type(WebUI) == "table" and WebUI.create) or nil
    if not make then
        S.why = "no WebUI in this game"
        log("NO WebUI in this game: the booking menu cannot be shown")
        return nil
    end
    local ok, p, why = pcall(make, { entry = "web/flights.html", layer = "menu", width = 1920, height = 1080, fps = 30,
                                     transparent = true, visible = true, zIndex = 6 })
    if not ok or not p then
        S.why = tostring(ok and why or p)
        log("the booking page could not be made: %s", S.why)
        return nil
    end
    S.page = p
    local function on(ev, fn)
        pcall(p.on, p, ev, function(payload)
            local okH, err = pcall(fn, type(payload) == "table" and payload or {})
            if not okH then log("the page's %s failed here: %s", ev, tostring(err)) end
        end)
    end
    local function ready()
        if S.ready then return end
        S.ready = true
        log("the booking page is ready (%d message(s) waited)", #S.queue)
        local q = S.queue
        S.queue = {}
        for _, m in ipairs(q) do send(m[1], m[2]) end
    end
    on("ui:ready", ready)
    on("flights:hello", ready)
    on("flights:book", function(m)
        S.asks = S.asks + 1
        log("books %s, paying with %s", tostring(m.class), tostring(m.pay))
        TriggerServerEvent("crystal_palace:flights:book", { class = tostring(m.class or ""):sub(1, 24),
            pay = m.pay ~= nil and tostring(m.pay):sub(1, 16) or nil })
    end)
    on("flights:close", function() close("closed on the page") end)
    on("flights:log", function(m) log("page: %s", tostring(m.text):sub(1, 200)) end)
    log("the booking page made (web/flights.html)")
    return p
end

-- ------------------------------------------------------------------ the camera, the effects
local function camApi()
    local C = type(Open77) == "table" and Open77.camera or nil
    if type(C) ~= "table" or type(C.create) ~= "function" or type(C.activate) ~= "function" then return nil end
    return C
end

local function vfx(name, at, seconds)
    local V = type(Open77) == "table" and Open77.vfx or nil
    if type(V) ~= "table" or type(V.play) ~= "function" then failed("the effects", "no Open77.vfx in this game") return end
    local ok, h, why = pcall(V.play, name, { position = at, orientation = { x = 0, y = 0, z = 0, w = 1 }, duration = seconds or 2.0 })
    if ok and h then S.fx = S.fx + 1 else S.fxFailed = S.fxFailed + 1 failed("the effect " .. tostring(name), ok and why or h) end
end

local function light(at, on)
    local PR = type(Open77) == "table" and Open77.props or nil
    if type(PR) ~= "table" or type(PR.create) ~= "function" then return end
    if not on then
        if S.light and type(PR.remove) == "function" then pcall(PR.remove, S.light) end
        S.light = nil
        return
    end
    if not S.light then
        local ok, id, why = pcall(PR.create, { kind = "light", model = "light", position = at, light = {
            color = { x = 1.0, y = 0.62, z = 0.25 }, intensity = 900.0, radius = 80.0, spot = false, enabled = true } })
        if ok and id then S.light = id else failed("the thrust's light", ok and why or id) end
    elseif type(PR.setTransform) == "function" then
        pcall(PR.setTransform, S.light, { position = at })
    end
end

local function fade(holdMs)
    local SC = type(Open77) == "table" and Open77.screen or nil
    if type(SC) ~= "table" or type(SC.transition) ~= "function" then return false end
    local ok, id, err = pcall(SC.transition, "fade", { durationMs = 700, holdMs = holdMs or 1200, fadeInMs = 700 })
    if not ok or not id then failed("the fade", ok and err or id) return false end
    return true
end

local function releaseCamera(why)
    local C = camApi()
    if not (C and S.cam) then return end
    if type(C.deactivate) == "function" then pcall(C.deactivate, { blendMs = 0 }) end
    if type(C.destroy) == "function" then pcall(C.destroy, S.cam) end
    S.cam = nil
    log("the camera given back (%s)", why)
end

--- Put the scripted camera at pos looking at aim (made the first time). true, or false and why.
local function camera(pos, aim, fov)
    local C = camApi()
    if not C then return false, "no scripted cameras (Open77.camera)" end
    if not S.cam then
        local ok, id, why = pcall(C.create, { position = pos, lookAt = aim, fov = fov or 55 })
        if not ok or not id then return false, "create: " .. tostring(ok and why or id) end
        S.cam = id
        local okA, res, whyA = pcall(C.activate, id, { blendMs = 0 })
        if not okA or not res then return false, "activate: " .. tostring(okA and whyA or res) end
        return true
    end
    pcall(C.setTransform, S.cam, { position = pos, fov = fov })
    pcall(C.lookAt, S.cam, aim)
    return true
end

local function ease(t) return t * t * (3 - 2 * t) end

-- r40: the rocket. r37.3's launch had no ship in it: fire, smoke and a light climbed from an empty pad while the camera
-- watched from behind a wall ("i dont see the rocket ship in the cutscene anim taking off it just stays frozen idle").
-- Now Orbital Air's own rocket (Phantom Liberty's launcher, config.flights.rocket: about 176 m) stands on NCX's launch
-- mount -- a prop made in this game for the launch only (nobody else sees it) -- fires on the mount, lifts off and
-- climbs out of sight; the camera stands south of the mount (config.flights.launchView), the rocket between the two
-- lattice masts, and follows it up, zooming in.
local function props()
    local PR = type(Open77) == "table" and Open77.props or nil
    if type(PR) ~= "table" or type(PR.create) ~= "function" or type(PR.setTransform) ~= "function" then return nil end
    return PR
end

local function rocketGone(why)
    if not S.rocket then return end
    local PR = props()
    if PR and type(PR.remove) == "function" then pcall(PR.remove, S.rocket) end
    S.rocket = nil
    log("the rocket taken away (%s)", why)
end

local function rocketMake(rk)
    local PR = props()
    if not PR then failed("the rocket", "no Open77.props in this game") return nil end
    if type(rk.model) ~= "string" or rk.model == "" then return nil end
    rocketGone("a new launch")
    local ok, id, why = pcall(PR.create, { kind = "prop", model = rk.model, appearance = rk.appearance,
        position = { x = rk.x, y = rk.y, z = rk.z }, yaw = tonumber(rk.yaw) or 0.0, pitch = 0.0, collision = false })
    if ok and id then
        S.rocket = id
        S.rockets = (S.rockets or 0) + 1
        log("the rocket on the mount at %.1f %.1f %.1f (%s)", rk.x, rk.y, rk.z, tostring(id))
        return id
    end
    failed("the rocket", ok and why or id)
    return nil
end

local function rocketAt(rk, z)
    local PR = props()
    if not (PR and S.rocket) then return end
    local ok, done, why = pcall(PR.setTransform, S.rocket, { position = { x = rk.x, y = rk.y, z = z }, yaw = tonumber(rk.yaw) or 0.0,
                                                             pitch = 0.0 })
    if not ok or done == false then failed("moving the rocket", ok and why or done) end
end

--- The launch: the rocket on the mount, the thrust, the lift-off, the climb, the fade. Then the server is told.
local function runLaunch(msg)
    local pad = type(msg.pad) == "table" and msg.pad or nil
    local rk = type(msg.rocket) == "table" and type(msg.rocket.x) == "number" and msg.rocket or nil
    local view = type(msg.view) == "table" and type(msg.view.x) == "number" and msg.view or nil
    local n = msg.n
    S.stage, S.n = "launch", n
    S.launches = S.launches + 1
    close("the launch")
    local base = rk or pad
    if not base or not camApi() then
        log("#%s: no launch view here (%s): straight aboard", tostring(n), base and "no scripted cameras" or "no pad")
        TriggerServerEvent("crystal_palace:flights:launched", { n = n, why = "no launch view" })
        return
    end
    base = { x = base.x, y = base.y, z = base.z, yaw = rk and rk.yaw or 0.0, model = rk and rk.model or nil,
             appearance = rk and rk.appearance or nil }
    -- black while the rocket and the camera come in (the rocket's meshes stream in), then the picture comes up on it
    local black = fade(2600)
    if black then Wait(700) end
    local rocket = rk and rocketMake(base) or nil
    local MID = rocket and 88.0 or 4.0                  -- the camera looks at the rocket's middle (the craft's point without it)
    local eye = view and { x = view.x, y = view.y, z = view.z } or { x = base.x + 120.0, y = base.y - 95.0, z = base.z + 9.0 }
    local fov0 = view and tonumber(view.fov) or 50.0
    local ok, why = camera(eye, { x = base.x, y = base.y, z = base.z + MID }, fov0)
    if not ok then
        rocketGone("the camera failed")
        log("#%s: the launch's camera failed (%s): straight aboard", tostring(n), tostring(why))
        TriggerServerEvent("crystal_palace:flights:launched", { n = n, why = "camera: " .. tostring(why) })
        return
    end
    if black then Wait(2600) end
    local T, IGN = rocket and 18000 or 15000, rocket and 4000 or 2500
    local TOP = rocket and 1250.0 or 1100.0
    log("#%s: the launch from %.1f %.1f %.1f (%s; the camera %.0f m off, %d s)", tostring(n), base.x, base.y, base.z,
        rocket and "Orbital Air's rocket" or "no rocket here: the fire and the smoke", math.sqrt((eye.x - base.x) ^ 2 + (eye.y - base.y) ^ 2),
        T / 1000)
    local C = camApi()
    if type(C.shake) == "function" then pcall(C.shake, S.cam, "medium", 0.6, IGN + 1500) end
    local NOZ = rocket and 8.0 or 0.0                   -- the engines' bells: 8 m over the rocket's foot
    vfx("steam.column", { x = base.x, y = base.y, z = base.z }, 14)
    vfx("weather.dust", { x = base.x, y = base.y, z = base.z + 1.0 }, 8)
    local t0, lastFx, lastTrail, lastSteam, faded = nowMs(), -1000, -1000, 0, false
    while true do
        local t = nowMs() - t0
        if t >= T then break end
        -- on the mount for IGN (the thrust building), then climbing, faster and faster, straight up
        local up = t < IGN and 0.0 or ((t - IGN) / (T - IGN))
        local lift = TOP * (up ^ 2.2)
        local foot = { x = base.x, y = base.y, z = base.z + lift }
        if rocket then rocketAt(base, foot.z) end
        local nozzle = { x = foot.x, y = foot.y, z = foot.z + NOZ }
        if t - lastFx >= 160 then
            lastFx = t
            vfx(t < IGN and "fire.large" or "fire.gas", nozzle, 1.2)
        end
        if t < IGN and t - lastSteam >= 1800 then          -- the mount's clouds while the thrust builds
            lastSteam = t
            vfx("steam.column", { x = base.x + 18.0, y = base.y - 10.0, z = base.z }, 10)
            vfx("steam.column", { x = base.x - 18.0, y = base.y + 12.0, z = base.z }, 10)
        end
        if up > 0 and t - lastTrail >= 400 then
            lastTrail = t
            vfx("race.flare.smoke", { x = nozzle.x, y = nozzle.y, z = nozzle.z - 6.0 }, 7)
        end
        light({ x = nozzle.x, y = nozzle.y, z = nozzle.z - 2.0 }, true)
        -- the camera: where it stands, rising a little; on the rocket's middle; zooming in as it climbs
        local k = ease(math.min(1.0, up * 1.2))
        local cz = eye.z + 30.0 * k
        local fov = fov0 - (fov0 - 18.0) * ease(math.min(1.0, up * 1.05))
        camera({ x = eye.x, y = eye.y, z = cz }, { x = foot.x, y = foot.y, z = foot.z + MID }, fov)
        if not faded and t >= T - 1300 then faded = fade(1600) or true end
        Wait(CrystalPalace.frameMs or 0)
    end
    light(nil, false)
    releaseCamera("the launch is over")
    rocketGone("the launch is over")
    S.stage = "boarding"
    log("#%s: the launch over (%d effects, %d refused): the server takes over", tostring(n), S.fx, S.fxFailed)
    TriggerServerEvent("crystal_palace:flights:launched", { n = n, why = "watched" })
end

--- The arrival: the ship at its dock from outside the palace, then the player's own view (seated).
local function runArrival(msg)
    S.stage = "aboard"
    local cab, axis = type(msg.cabin) == "table" and msg.cabin or nil, type(msg.axis) == "table" and msg.axis or nil
    if not msg.ok or not cab or not axis or not camApi() then
        log("#%s: aboard%s", tostring(msg.n), msg.ok and " (no arrival view here)" or " -- NOT: the arrival failed")
        S.stage = nil
        return
    end
    -- outward from the palace's axis through the cabin: the ship lies that way; the camera out there, a little above
    local ox, oy = cab.x - axis.x, cab.y - axis.y
    local len = math.sqrt(ox * ox + oy * oy)
    if len < 1 then S.stage = nil return end
    ox, oy = ox / len, oy / len
    local sx, sy = -oy, ox
    local T = 6500
    local t0 = nowMs()
    log("#%s: the arrival: the shuttle at dock %s from outside (%d s), then the seat", tostring(msg.n), tostring(msg.dock), T / 1000)
    local ok, why = camera({ x = cab.x + ox * 70 + sx * 30, y = cab.y + oy * 70 + sy * 30, z = cab.z + 18 }, cab, 45)
    if not ok then
        log("#%s: the arrival's camera failed (%s)", tostring(msg.n), tostring(why))
        S.stage = nil
        return
    end
    while nowMs() - t0 < T do
        local u = ease((nowMs() - t0) / T)
        camera({ x = cab.x + ox * (70 - 45 * u) + sx * (30 - 22 * u), y = cab.y + oy * (70 - 45 * u) + sy * (30 - 22 * u),
                 z = cab.z + 18 - 12 * u }, cab, 45 - 10 * u)
        Wait(CrystalPalace.frameMs or 0)
    end
    fade(400)
    Wait(600)
    releaseCamera("the arrival shown")
    S.stage = nil
end

RegisterNetEvent("crystal_palace:flights:desk", function(msg)
    if type(msg) ~= "table" or type(msg.x) ~= "number" then return end
    S.desk = msg
    log("the desk: %s at %.1f %.1f %.1f", tostring(msg.name), msg.x, msg.y, msg.z)
end)

RegisterNetEvent("crystal_palace:flights:menu", function(menu)
    if type(menu) ~= "table" then return end
    if not makePage() then return end
    S.open = true
    send("flights:menu", menu)
    focus(true, "the booking menu")
    local acc = {}
    for _, a in ipairs(type(menu.accounts) == "table" and menu.accounts or {}) do
        acc[#acc + 1] = ("%s %s"):format(tostring(a.id), tostring(a.balance))
    end
    log("the booking menu: %d classes, %s, paying with %s%s%s", #(menu.classes or {}), #acc > 0 and table.concat(acc, ", ")
        or ("balance " .. tostring(menu.balance)), tostring(menu.pay), menu.payments == "refused" and " -- PAYMENTS REFUSED by the server's framework" or "",
        (tonumber(menu.wait) or 0) > 0 and (", the next shuttle in " .. tostring(menu.wait) .. " s") or "")
end)

RegisterNetEvent("crystal_palace:flights:result", function(msg)
    if type(msg) ~= "table" then return end
    log("the server: %s%s", msg.ok and "ok" or "refused", msg.text and (": " .. tostring(msg.text)) or (msg.stage and (" -- " .. msg.stage) or ""))
    if msg.stage == "scan" then
        S.stage, S.n = "scan", msg.n
        if not S.open and makePage() then S.open = true focus(true, "the hand scan") end
        send("flights:scan", { ms = tonumber(msg.ms) or 3000, class = msg.class, n = msg.n })
    else
        send("flights:result", { ok = msg.ok == true, text = tostring(msg.text or "") })
    end
end)

RegisterNetEvent("crystal_palace:flights:launch", function(msg)
    if type(msg) ~= "table" then return end
    CreateThread(function() runLaunch(msg) end)
end)

RegisterNetEvent("crystal_palace:flights:arrived", function(msg)
    if type(msg) ~= "table" then return end
    CreateThread(function() runArrival(msg) end)
end)

-- ------------------------------------------------------------------ the card and E
local function setPrompt(on)
    if not AN or type(AN.create) ~= "function" or not S.desk then return end
    if not on then
        if S.prompt then
            if type(AN.remove) == "function" then pcall(AN.remove, S.prompt) else pcall(AN.update, S.prompt, { visible = false }) end
            S.prompt = nil
        end
        return
    end
    if S.prompt then return end
    local d = S.desk
    local ok, h, why = pcall(AN.create, { render = "card", position = { x = d.x, y = d.y, z = d.z + 1.5 }, maxDistance = REACH + 5.0,
        tag = "orbital-air", presentation = { label = "Orbital Air", sublabel = "Fly to the Crystal Palace", key = "E",
        color = "#EAF6FF", accent = "#7FD8FF", background = "#06101CF0" } })
    if ok and h then S.prompt = h else failed("the prompt", ok and why or h) end
end

local function onKey()
    local now = nowMs()
    if now - S.lastAsk < 800 or S.open or S.stage or not S.prompt then return end
    S.lastAsk = now
    S.asks = S.asks + 1
    log("E: the booking menu")
    TriggerServerEvent("crystal_palace:flights:open", {})
end
S.onKey = onKey

local keyState = "no RegisterKeyMapping in this game"
if type(RegisterKeyMapping) == "function" then
    local ok, res, why = pcall(RegisterKeyMapping, "cp_flights", "Orbital Air: book a flight to the Crystal Palace", "E", onKey)
    keyState = (ok and res ~= false) and "E" or ("refused: " .. tostring(ok and why or res))
elseif type(RegisterCommand) == "function" then
    RegisterCommand("cp_flights_book", function() onKey() end, false)
    keyState = "/cp_flights_book (no key mapping)"
end

if type(RegisterCommand) == "function" then
    RegisterCommand("cp_flights_client", function()
        log("%s: desk %s; card %s; menu %s; stage %s (#%s); %d asks, %d launches (%d with the rocket), %d effects (%d refused); key %s",
            VERSION, S.desk and "known" or "not yet", S.prompt and "shown" or "-", S.open and "open" or "closed",
            tostring(S.stage or "-"), tostring(S.n or "-"), S.asks, S.launches, S.rockets or 0, S.fx, S.fxFailed, keyState)
    end, false)
end

CreateThread(function()
    log("%s: the Orbital Air desk's card within %.1f m, E opens the booking menu (key %s)", VERSION, REACH, keyState)
    TriggerServerEvent("crystal_palace:flights:hello", {})
    local asked = nowMs()
    while true do
        if not S.desk and nowMs() - asked >= 15000 then          -- the server not up yet at the first ask: again
            asked = nowMs()
            TriggerServerEvent("crystal_palace:flights:hello", {})
        end
        Wait(SCAN_MS)
        local p = S.desk and here() or nil
        local near = false
        if p then
            local d = math.sqrt((p.x - S.desk.x) ^ 2 + (p.y - S.desk.y) ^ 2)
            near = d <= REACH and math.abs((p.z or S.desk.z) - S.desk.z) <= 3.0
            if S.open and S.stage == nil and d > REACH + 3.0 then close("walked away") end
        end
        setPrompt(near and not S.open and not S.stage)
    end
end)
