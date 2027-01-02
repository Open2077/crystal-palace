-- Crystal Palace (client): the live staff monitor's panel. The server (server/monitor.lua) sends staff who watch it
-- the list of who is in which sector of the palace every few seconds -- after /cp_monitor, or at an operator desk in
-- the Head Admin Dome's monitoring office -- and this draws it on the right of the screen with NativeUI (ui/monitor.rml;
-- Open77 clients from op77.212). A game without NativeUI tells the server, which sends the list as a notification
-- instead. r28: at a Sky Port checkpoint desk too, and the panel lists the checkpoints' latest scans over the sectors.
-- r45: no panel over the screen while somebody sits at a VANTA//OS console (it lay over the desktop): there the list goes
-- to the console's own palace program (the event open77_vantaos:palace).
-- Logged as [crystal_palace] monitor: in the game's Open77 log.
local DOC = "ui/monitor.rml"

local function log(fmt, ...)
    print(("[crystal_palace] monitor: " .. fmt):format(...))
end

local function nowMs()
    local t = (type(GetGameTimer) == "function" and GetGameTimer()) or (Open77.time.monotonic() * 1000)
    return math.floor(tonumber(t) or 0)
end

local ui, broken = nil, nil       -- the panel; why it cannot be drawn on this client (once known)
local shown = false
local updates, lastLog, toldAt = 0, 0, nil

local function nativeUi()
    return type(Open77) == "table" and type(Open77.ui) == "table" and type(Open77.ui.create) == "function"
end

local function ensure()
    if ui then return true end
    if broken then return false, broken end
    if not nativeUi() then
        broken = "no NativeUI (Open77.ui) on this client"
        return false, broken
    end
    local ok, doc, why = pcall(Open77.ui.create, {
        document = DOC, layer = "hud", zIndex = 30, visible = false,
        models = { mon = { at = "--:--:--", online = 0, aboard = 0, occupied = 0, alerts = 0, rows = {}, scans = {}, cctv = {},
                           foot = "", source = "" } },
    })
    if not ok or not doc then
        broken = tostring(ok and why or doc)
        return false, broken
    end
    ui = doc
    ui:onEvent("loaded", function() log("panel loaded (document %s)", tostring(ui:id())) end)
    ui:onEvent("error", function(name, detail)
        log("panel: %s failed: %s", tostring(name), tostring(type(detail) == "table" and detail.message or detail))
    end)
    log("panel created (%s)", DOC)
    return true
end

local sitting = false       -- at a console
local function hidePanel(why)
    if ui and shown then
        local ok, err = pcall(function() ui:hide() end)
        if not ok then log("hiding the panel failed: %s", tostring(err)) end
        log("the panel stands back (%s)", why)
    end
    shown = false
end

AddEventHandler("open77_vantaos:sat", function(console, on)
    sitting = on == true
    log("%s the console %s", sitting and "at" or "up from", tostring(console))
    TriggerServerEvent("crystal_palace:monitor:console", sitting)
    if sitting then hidePanel("the console has the screen") else TriggerEvent("open77_vantaos:palace", nil) end
end)

RegisterNetEvent("crystal_palace:monitor", function(m)
    if type(m) ~= "table" then return end
    if m.on ~= false and sitting then
        TriggerEvent("open77_vantaos:palace", {
            at = tostring(m.at or ""), online = tonumber(m.online) or 0, aboard = tonumber(m.aboard) or 0,
            occupied = tonumber(m.occupied) or 0, alerts = tonumber(m.alerts) or 0,
            rows = type(m.rows) == "table" and m.rows or {}, scans = type(m.scans) == "table" and m.scans or {},
        })
        return
    end
    if m.console and not m.panel then return end       -- got up a moment ago: the server's word is on its way
    if m.on == false then
        if ui and shown then
            local ok, err = pcall(function() ui:hide() end)
            if not ok then log("hiding the panel failed: %s", tostring(err)) end
        end
        if shown or updates > 0 then log("off (%s) after %d update(s)", tostring(m.why), updates) end
        shown, updates = false, 0
        return
    end
    local ok, why = ensure()
    if not ok then
        if not toldAt or nowMs() - toldAt > 10000 then
            toldAt = nowMs()
            log("cannot draw the panel: %s -- the server sends the list as notifications instead", tostring(why))
            TriggerServerEvent("crystal_palace:monitor_noui", why)
        end
        return
    end
    local rows = type(m.rows) == "table" and m.rows or {}
    local scans = type(m.scans) == "table" and m.scans or {}
    local cctv = type(m.cctv) == "table" and m.cctv or {}
    local sent, err = pcall(function()
        ui:merge("mon", {
            at = tostring(m.at or ""), online = tonumber(m.online) or 0, aboard = tonumber(m.aboard) or 0,
            occupied = tonumber(m.occupied) or 0, alerts = tonumber(m.alerts) or 0, rows = rows, scans = scans, cctv = cctv,
            foot = tostring(m.foot or ""), source = tostring(m.source or ""),
        })
        if not shown then ui:show() end
    end)
    if not sent then
        log("updating the panel failed: %s", tostring(err))
        return
    end
    updates = updates + 1
    if not shown then
        shown = true
        lastLog = nowMs()
        log("on (%s, %s): %d aboard in %d sector(s), %d alert(s), %d checkpoint scan(s) listed, %d CCTV screen(s)",
            tostring(m.why), tostring(m.source), tonumber(m.aboard) or 0, #rows, tonumber(m.alerts) or 0, #scans, #cctv)
    elseif nowMs() - lastLog >= 60000 then
        lastLog = nowMs()
        log("%d update(s) so far; now %d aboard in %d sector(s), %d alert(s)", updates, tonumber(m.aboard) or 0, #rows,
            tonumber(m.alerts) or 0)
    end
end)
