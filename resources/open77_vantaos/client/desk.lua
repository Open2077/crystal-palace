-- open77_vantaos -- client/desk.lua -- the Crystal Palace's consoles (r45; ours, not upstream's).
--
-- A console placed with `desk = true` stands on a desk whose monitors belong to the world (their picture is always lit,
-- on every game version). E at it sits the player down: the view goes up to the monitor and VANTA//OS opens over the
-- whole screen (web/full.html) with the mouse and the keyboard, until Esc. Nothing here needs a world screen: those
-- find the page's texture through a table that only game 2.50 has, and stay black on 2.51 ("security monitor vanta//os
-- still not working"). The desktop is still one and the same for everyone at that console: whoever comes second watches
-- the first one's pointer live, and can ask for the console (a click).
--
-- One web page, only while somebody here sits at a console: it is made when they sit down and destroyed when they leave.
--
-- For the palace (client events, any resource): "open77_vantaos:sat" (station id, true | false), "open77_vantaos:camera"
-- (a camera's id: "Watch live" in its program); it may send "open77_vantaos:palace" (the staff monitor's list, a table).
--
-- Logged as "[open77_vantaos] desk ...": every sitting down and getting up with its reason and how long, what the page,
-- the camera and the mouse answered, and how long the page took; /vos_client prints the state.
VantaDesk = {}
local D = VantaDesk
local cfg = VantaConfig

local READY_MS = 15000        -- the page must have said it is ready by then
local WATCH_MS = 500
local desks = {}              -- station id -> { id, meta, ctl, poi, label }
local at = nil                -- the console this player sits at: { id, since, page, ready, cam, taken, tries }
local palace = nil            -- the staff monitor's last list
local stats = { sat = 0, failed = 0, lastMs = 0, last = "nobody has sat at one yet" }

local function log(fmt, ...) print(("[open77_vantaos] desk " .. fmt):format(...)) end
local function nowMs() return math.floor(tonumber(GetGameTimer()) or 0) end
local function me() return Open77.players.localId() end
local function hudLog(text)
    if Open77.hud and Open77.hud.log then pcall(Open77.hud.log, text) end
end

function D.is(meta) return type(meta) == "table" and meta.desk == true end
function D.busy() return at ~= nil end
function D.count() local n = 0 for _ in pairs(desks) do n = n + 1 end return n end

local function here()
    local ok, x, y, z = pcall(Open77.character.position)
    if ok and type(x) == "table" then return x.x, x.y, x.z end
    if ok and type(x) == "number" then return x, y, z end
    return nil
end

-- ---------------------------------------------------------------------------
-- The prompt in front of a console
-- ---------------------------------------------------------------------------
local function labelOf(d)
    local op = d.ctl and d.ctl.op or 0
    if op ~= 0 and op ~= me() then
        return "Look over the shoulder", ("%s is at this console"):format(tostring(d.ctl.name))
    end
    return "Use the console", "VANTA//OS, the palace's security desk"
end

local function dropPrompt(d)
    if d.poi then
        pcall(Open77.exports.call, "open77_worldui", "remove", d.poi)
        d.poi = nil
    end
end

local function showPrompt(d)
    local label, text = labelOf(d)
    if d.poi and d.label == label .. text then return end
    d.label, d.asked = label .. text, (d.asked or 0) + 1
    local ask = d.asked
    CreateThread(function()
        local f = d.meta.front
        local promise, why = Open77.exports.call("open77_worldui", "create", {
            id = "vos_" .. d.id, position = { x = f.x, y = f.y, z = f.z }, style = "interaction",
            radius = 0.6, maxDistance = 20.0, promptDistance = 2.6, label = label, description = text,
            key = "E", color = "#FF2B45", event = "open77_vantaos:use",
        })
        if not promise then log("%s: no prompt: %s", d.id, tostring(why)) return end
        local result = promise:await()
        local handle = result and result.ok and result.handle or nil
        if not handle then log("%s: the prompt was refused: %s", d.id, tostring(result and result.error)) return end
        if desks[d.id] ~= d or d.asked ~= ask or (at and at.id == d.id) then
            pcall(Open77.exports.call, "open77_worldui", "remove", handle)
            return
        end
        if d.poi and d.poi ~= handle then pcall(Open77.exports.call, "open77_worldui", "remove", d.poi) end
        d.poi = handle
    end)
end

-- ---------------------------------------------------------------------------
-- The view up to the monitor
-- ---------------------------------------------------------------------------
local function lookIn(d)
    local C = Open77.camera
    if type(C) ~= "table" or type(C.create) ~= "function" or type(C.activate) ~= "function" then return nil, "no scripted cameras here" end
    local m, v = d.meta, cfg.desk
    local r = math.rad(tonumber(m.yaw) or 0)
    local fx, fy = -math.sin(r), math.cos(r)
    local z = m.z + v.up
    local ok, id, why = pcall(C.create, {
        position = { x = m.x + fx * ((v.face or 0) + v.away), y = m.y + fy * ((v.face or 0) + v.away), z = z + v.over },
        lookAt = { x = m.x + fx * (v.face or 0), y = m.y + fy * (v.face or 0), z = z }, fov = v.fov,
    })
    if not ok or not id then return nil, tostring(ok and why or id) end
    local okA, done, whyA = pcall(C.activate, id, { blendMs = v.blendMs })
    if okA and done then return id end
    pcall(C.destroy, id)
    return nil, tostring(okA and whyA or done)
end

local function lookAway(id)
    local C = Open77.camera
    if not id or type(C) ~= "table" then return end
    pcall(C.deactivate, { blendMs = 350 })
    SetTimeout(900, function() pcall(C.destroy, id) end)
end

-- ---------------------------------------------------------------------------
-- Sitting down, getting up
-- ---------------------------------------------------------------------------
local function grab(s, on)
    if not s.page then return false, "no page" end
    local ok, res, why = pcall(s.page.setFocus, s.page, on, on)
    return ok and res ~= false, tostring(ok and why or res)
end

--- Gets up from the console: the mouse back at once, the page faded and destroyed, the view back.
local function getUp(why, quiet)
    local s = at
    if not s then return end
    at = nil
    local d = desks[s.id]
    grab(s, false)
    if s.page then
        local page = s.page
        if s.ready then pcall(page.send, page, "os:bye", {}) end
        SetTimeout(s.ready and 200 or 0, function() pcall(page.destroy, page) end)
    end
    lookAway(s.cam)
    if d and d.ctl then
        if d.ctl.op == me() then TriggerServerEvent("vantaos:release", s.id) end
        for _, r in ipairs(d.ctl.reqs or {}) do
            if r.id == me() then TriggerServerEvent("vantaos:cancel", s.id) break end
        end
    end
    stats.last = ("%s, %.0f s, %s"):format(s.id, (nowMs() - s.since) / 1000, tostring(why))
    log("%s: up after %.0f s (%s)", s.id, (nowMs() - s.since) / 1000, tostring(why))
    TriggerEvent("open77_vantaos:sat", s.id, false)
    if d then
        d.label = nil
        SetTimeout(quiet and 1500 or 600, function()
            if desks[d.id] == d and not (at and at.id == d.id) then showPrompt(d) end
        end)
    end
end
D.getUp = getUp

local function toPage(event, payload)
    if at and at.ready then pcall(at.page.send, at.page, event, payload) end
end

local function openPage(s)
    if at ~= s then return end
    s.tries = (s.tries or 0) + 1
    local ok, page, why = pcall(WebUI.create, {
        entry = "web/full.html", layer = "menu", width = 1778, height = 1000, fps = cfg.page.fps, zIndex = 40,
        transparent = true, visible = true,
        -- the Glint browser: `media` may frame https sites, frameAnySite also those that refuse it (webui.frame_any)
        policy = "media", frameAnySite = true,
    })
    if not ok or not page then
        why = tostring(ok and why or page)
        if why == "resource_preparing" and s.tries < 40 then
            SetTimeout(300, function() openPage(s) end)
            return
        end
        stats.failed = stats.failed + 1
        log("%s: the page could not be made: %s", s.id, why)
        hudLog("The console does not answer: " .. why)
        getUp("no page")
        return
    end
    s.page = page
    local function on(event, fn)
        page:on(event, function(p)
            if at ~= s then return end
            local okH, err = pcall(fn, type(p) == "table" and p or {})
            if not okH then log("%s: %s failed: %s", s.id, event, tostring(err)) end
        end)
    end
    on("os:ready", function(p)
        local first = not s.ready
        s.ready = true
        local d = desks[s.id]
        page:send("os:hello", { me = me(), station = s.id })
        if d and d.ctl then page:send("os:ctl", d.ctl) end
        if palace then page:send("os:palace", palace) end
        TriggerServerEvent("vantaos:resync", s.id)
        local got, whyNot = grab(s, true)
        s.taken = got
        stats.lastMs = nowMs() - s.since
        if first then
            log("%s: VANTA//OS is up after %d ms (%sx%s), mouse and keyboard %s, the view %s", s.id, stats.lastMs,
                tostring(p.w), tostring(p.h), got and "taken" or ("REFUSED: " .. whyNot), s.cam and "at the monitor" or ("stays: " .. tostring(s.camWhy)))
        end
    end)
    on("os:out", function(p)
        local d = desks[s.id]
        if d and d.ctl and d.ctl.op == me() and type(p.d) == "string" then TriggerServerEvent("vantaos:in", s.id, p.d) end
    end)
    on("os:use", function() TriggerServerEvent("vantaos:use", s.id) end)
    on("os:resync", function() TriggerServerEvent("vantaos:resync", s.id) end)
    on("os:leave", function(p) getUp(tostring(p.how or "left"):sub(1, 20)) end)
    on("os:diag", function(p) log("%s: the page says: %s", s.id, tostring(p.text):sub(1, 300)) end)
    on("os:camera", function(p)
        local cam = tostring(p.id or ""):sub(1, 12)
        getUp("to camera " .. cam, true)
        TriggerEvent("open77_vantaos:camera", cam, s.id)
    end)
    -- the mouse at once: while the page loads, a key must not reach the game behind it
    local got, whyNot = grab(s, true)
    s.taken = got
    if not got then log("%s: mouse and keyboard not yet (%s)", s.id, whyNot) end
end

local function sitDown(d)
    if at then return end
    if Open77.camera and type(Open77.camera.cameras) == "function" then
        local okH, held = pcall(Open77.camera.cameras)
        if okH and type(held) == "table" and held.held then
            hudLog("Not now: something else has your view.")
            log("%s: not now, the view is held by %s", d.id, tostring(held.holder))
            return
        end
    end
    local s = { id = d.id, since = nowMs() }
    at = s
    stats.sat = stats.sat + 1
    dropPrompt(d)
    TriggerEvent("open77_vantaos:sat", d.id, true)
    s.cam, s.camWhy = lookIn(d)
    TriggerServerEvent("vantaos:use", d.id)
    log("%s: sits down (%s)", d.id, (d.ctl and d.ctl.op or 0) == 0 and "the console is free" or ("%s has it"):format(tostring(d.ctl.name)))
    SetTimeout(cfg.desk.pageAfterMs, function() openPage(s) end)
end

--- alive, as far as this client tells
local function standing()
    local ok, st = pcall(function() return Open77.character.state() end)
    return not (ok and type(st) == "table" and st.alive == false)
end

-- what ends it without the page's word: no page in time, the player moved or dead, the page taken down by its host
CreateThread(function()
    while true do
        Wait(WATCH_MS)
        local s = at
        if s then
            local d = desks[s.id]
            local x, y, z = here()
            if not d then
                getUp("the console is gone")
            elseif not s.ready and nowMs() - s.since > READY_MS then
                stats.failed = stats.failed + 1
                log("%s: the page never said it is ready (%d tries)", s.id, s.tries or 0)
                hudLog("The console does not answer. Please try again.")
                getUp("the page did not come up")
            elseif x and ((x - d.meta.front.x) ^ 2 + (y - d.meta.front.y) ^ 2 + (z - d.meta.front.z) ^ 2) > cfg.operatorMaxDistance ^ 2 then
                getUp("moved away")
            elseif not standing() then
                getUp("down")
            elseif s.ready and not s.taken then
                s.taken = grab(s, true)
                if s.taken then log("%s: mouse and keyboard taken at last", s.id) end
            end
        end
    end
end)

-- ---------------------------------------------------------------------------
-- Messages from the server (main.lua keeps the consoles that have a panel of their own)
-- ---------------------------------------------------------------------------
RegisterNetEvent("vantaos:snap", function(meta, ctl, ...)
    if not D.is(meta) or type(meta.id) ~= "string" then return end
    local d = desks[meta.id]
    if not d then
        d = { id = meta.id }
        desks[meta.id] = d
        log("%s: within reach (%d here)", meta.id, D.count())
    end
    d.meta, d.ctl = meta, ctl
    if at and at.id == meta.id and at.ready then
        toPage("os:snap", { d = table.concat({ ... }) })
        toPage("os:ctl", ctl)
    end
    if not (at and at.id == meta.id) then showPrompt(d) end
end)

RegisterNetEvent("vantaos:ops", function(id, rev, t, ops, cursor)
    if at and at.id == id then toPage("os:ops", { r = rev, t = t, o = ops, c = cursor }) end
end)

RegisterNetEvent("vantaos:ctl", function(id, ctl)
    local d = desks[id]
    if not d or type(ctl) ~= "table" then return end
    d.ctl = ctl
    if at and at.id == id then toPage("os:ctl", ctl) else showPrompt(d) end
end)

RegisterNetEvent("vantaos:drop", function(id)
    local d = desks[id]
    if not d then return end
    if at and at.id == id then getUp("out of reach") end
    desks[id] = nil
    dropPrompt(d)
end)

RegisterNetEvent("vantaos:notice", function(id, text)
    if at and at.id == id then toPage("os:notice", { text = text }) end
end)

-- the palace's staff monitor: shown in its own program instead of over the screen
AddEventHandler("open77_vantaos:palace", function(list)
    palace = type(list) == "table" and list or nil
    toPage("os:palace", palace or {})
end)

-- ---------------------------------------------------------------------------
-- E, J, /vos
-- ---------------------------------------------------------------------------
--- The nearest desk console and how far, for main.lua's `use`; sits down when it is within reach.
function D.use()
    if at then return true end            -- the page has the keys: Esc or its button leaves
    local x, y, z = here()
    if not x then return false end
    local best, bestD
    for _, d in pairs(desks) do
        local f = d.meta.front
        local dist = math.sqrt((f.x - x) ^ 2 + (f.y - y) ^ 2 + (f.z - z) ^ 2)
        if not bestD or dist < bestD then best, bestD = d, dist end
    end
    if not best or bestD > cfg.useDistance then return false end
    sitDown(best)
    return true
end

RegisterCommand("vos_client", function()
    local list = {}
    for id, d in pairs(desks) do list[#list + 1] = ("%s (%s)"):format(id, (d.ctl and d.ctl.op or 0) == 0 and "free" or tostring(d.ctl.name)) end
    log("state: consoles within reach: %s; sits at %s; sat down %d time(s), %d failed, the page took %d ms last time; last: %s",
        #list > 0 and table.concat(list, ", ") or "none", at and at.id or "none", stats.sat, stats.failed, stats.lastMs, stats.last)
end, false)

AddEventHandler("onClientResourceStop", function(name)
    if name ~= GetCurrentResourceName() then return end
    if at then
        if at.cam then pcall(Open77.camera.deactivate, { blendMs = 0 }) pcall(Open77.camera.destroy, at.cam) end
        if at.page then pcall(at.page.destroy, at.page) end
        at = nil
    end
    for _, d in pairs(desks) do dropPrompt(d) end
end)

log("consoles ready: the desktop opens over the whole screen, a page only while somebody sits at one")
