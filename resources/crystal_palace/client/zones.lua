-- Crystal Palace (client): the name of the area you walk into (r16, 0.9.0).
--
-- client/main.lua raises crystal_palace:zone (a local event) whenever this game's sector changes on the station; this
-- shows the sector's name over the top of the screen for a few seconds with NativeUI (ui/zone.rml): the area's name,
-- the part of the palace it belongs to (RING L / CASINO RING, CINEMA LEVEL, SKY PORT...), and STAFF ONLY where staff
-- guard it. In the Grand Hotel each room is a place of its own ("Room 123", the wing under it). Walking back and
-- forth over a boundary does not repeat the banner: an area shows again only after 45 s. A game without NativeUI uses
-- Cyberpunk's own side toast instead (at most one every 8 s). /cp_zones off|on turns the names off or on for this game.
-- Logged as [crystal_palace] zones: in the game's Open77 log.
local DOC = "ui/zone.rml"
local SHOW_MS = 4500              -- how long a name stays up (ms)
local REPEAT_MS = 45000           -- the same area again within this: not shown again
local TOAST_GAP_MS = 8000         -- the vanilla side toast (it stays 5 s) at most this often

local function log(fmt, ...)
    print(("[crystal_palace] zones: " .. fmt):format(...))
end

local function nowMs()
    local t = (type(GetGameTimer) == "function" and GetGameTimer()) or (Open77.time.monotonic() * 1000)
    return math.floor(tonumber(t) or 0)
end

-- the part of the palace a sector belongs to: rules on its id, the first that matches
local PARTS = {
    { "^T2", "HEAD ADMIN DOME" }, { "^SH[BC]?$", "SKY PORT" }, { "^T3[BC]?$", "SKY PORT" }, { "^T1$", "SKY PORT" },
    { "^SR%d", "STAFF RESIDENCES" }, { "^S[LPR]$", "STAFF RESIDENCES" },
    { "^C0$", "GRAND LIFT" }, { "^C6$", "NORTH LIFT" },
    { "^C[17]$", "RING L / WALKWAY" }, { "^C[28]$", "RING U / WALKWAY" },
    { "^C[39EW]$", "CINEMA LEVEL" }, { "^CD$", "CINEMA LEVEL" }, { "^W1$", "CINEMA LEVEL" },
    { "^P[LP]$", "CINEMA LEVEL / PENTHOUSES" }, { "^PH%d", "CINEMA LEVEL / PENTHOUSES" },
    { "^C4$", "GALLERIA LEVEL" }, { "^W2$", "GALLERIA LEVEL" },
    { "^C5$", "SKY GARDEN LEVEL" }, { "^W3$", "SKY GARDEN LEVEL" },
    { "^H[EW]$", "RING U / GRAND HOTEL" }, { "^U6$", "RING U / GRAND HOTEL" },
    { "^L", "RING L / CASINO RING" }, { "^U", "RING U / RESORT RING" },
}

local function partOf(sectorId)
    for _, rule in ipairs(PARTS) do
        if tostring(sectorId):find(rule[1]) then return rule[2] end
    end
    return "THE PALACE"
end

-- what the banner says for a zone event: title, subtitle, staff only
local function words(z)
    local room = tostring(z.id):match("#(%d+)$")
    if room then
        return "Room " .. room, string.upper(tostring(z.name)), z.guard ~= nil
    end
    -- r28: the Sky Port's three docks: "Shuttle cabin (dock 2)" shows as Shuttle cabin, SKY PORT / DOCK 2
    local base, dock = tostring(z.name):match("^(.-) %(dock (%d+)%)$")
    if base then return base, partOf(z.sector) .. " / DOCK " .. dock, z.guard ~= nil end
    return tostring(z.name), partOf(z.sector), z.guard ~= nil
end

local enabled = true
local ui, why = nil, nil          -- the banner document; why it could not be made (checked again on the next area)
local seq = 0                     -- the banner on screen (a newer one cancels the older one's hide)
local lastShown = {}              -- area id -> when its name was last shown
local lastToast = nil
local counts = { shown = 0, repeats = 0, toasts = 0, failed = 0 }

local function nativeUi()
    return type(Open77) == "table" and type(Open77.ui) == "table" and type(Open77.ui.create) == "function"
end

local function ensure()
    if ui then return true end
    if not nativeUi() then
        why = "no NativeUI (Open77.ui) on this client"
        return false
    end
    local ok, doc, reason = pcall(Open77.ui.create, {
        document = DOC, layer = "hud", zIndex = 25, visible = false,
        models = { zone = { title = "", sub = "", staff = false } },
    })
    if not ok or not doc then
        why = tostring(ok and reason or doc)
        return false
    end
    ui, why = doc, nil
    pcall(function()
        ui:onEvent("error", function(name, detail)
            log("banner: %s failed: %s", tostring(name), tostring(type(detail) == "table" and detail.message or detail))
        end)
    end)
    log("banner created (%s)", DOC)
    return true
end

local function hideLater(mySeq)
    CreateThread(function()
        Wait(SHOW_MS)
        if seq ~= mySeq or not ui then return end
        local animated = type(ui.animate) == "function" and pcall(function()
            ui:animate("#card", { to = { opacity = 0, y = -10 }, duration = 0.35, easing = "ease-in" }, function()
                if seq == mySeq then ui:hide() end
            end)
        end)
        if not animated then pcall(function() ui:hide() end) return end
        Wait(700)                     -- in case the animation's end is never reported
        if seq == mySeq then pcall(function() ui:hide() end) end
    end)
end

local function drawNative(title, sub, staff)
    if not ensure() then return false end
    seq = seq + 1
    local mySeq = seq
    local ok, err = pcall(function()
        ui:merge("zone", { title = title, sub = sub, staff = staff == true })
        ui:show()
    end)
    if not ok then
        why = tostring(err)
        return false
    end
    if type(ui.animate) == "function" then   -- a slide in where the client has NativeUI motion (it shows without)
        local okA, errA = pcall(function()
            ui:animate("#card", { from = { y = -18, opacity = 0 }, to = { y = 0, opacity = 1 }, preset = "calm" })
        end)
        if not okA then log("banner: the slide-in failed (%s); shown without it", tostring(errA)) end
    end
    hideLater(mySeq)
    return true
end

local function drawToast(title, sub, staff)
    local hud = type(Open77) == "table" and Open77.hud
    if type(hud) ~= "table" or type(hud.notify) ~= "function" then return false, "no side toast either" end
    local now = nowMs()
    if lastToast and now - lastToast < TOAST_GAP_MS then return false, "a toast less than 8 s ago" end
    local ok, done, reason = pcall(hud.notify, ("%s  -  %s%s"):format(title, sub, staff and "  -  STAFF ONLY" or ""), { replace = true })
    if not ok or done == false then return false, tostring(ok and reason or done) end
    lastToast = now
    return true
end

AddEventHandler("crystal_palace:zone", function(z)
    if type(z) ~= "table" or z.id == nil or z.id == "-" or z.name == nil then return end
    if not enabled then return end
    if CrystalPalace.cctvViewing then return end    -- r28b.2: the CCTV view moves the body round the palace
    local id = tostring(z.id)
    local now = nowMs()
    if lastShown[id] and now - lastShown[id] < REPEAT_MS then
        counts.repeats = counts.repeats + 1
        return
    end
    lastShown[id] = now
    local title, sub, staff = words(z)
    if drawNative(title, sub, staff) then
        counts.shown = counts.shown + 1
        log("%s: \"%s\" (%s)%s", id, title, sub, staff and " STAFF ONLY" or "")
        return
    end
    local toasted, reason = drawToast(title, sub, staff)
    if toasted then
        counts.toasts = counts.toasts + 1
        log("%s: \"%s\" (%s)%s as a side toast -- no banner: %s", id, title, sub, staff and " STAFF ONLY" or "", tostring(why))
    else
        counts.failed = counts.failed + 1
        log("%s: \"%s\" not shown -- no banner (%s), no toast (%s)", id, title, tostring(why), tostring(reason))
    end
end)

RegisterCommand("cp_zones", function(_, args)
    local a = type(args) == "table" and tostring(args[1] or ""):lower() or ""
    if a == "on" then enabled = true elseif a == "off" then enabled = false else enabled = not enabled end
    if not enabled and ui then
        seq = seq + 1
        pcall(function() ui:hide() end)
    end
    log("area names %s (/cp_zones) -- so far %d shown, %d repeats skipped, %d side toasts, %d not shown", enabled and "on" or "off",
        counts.shown, counts.repeats, counts.toasts, counts.failed)
    local hud = type(Open77) == "table" and Open77.hud
    if type(hud) == "table" and type(hud.notify) == "function" then
        pcall(hud.notify, enabled and "Crystal Palace: area names on" or "Crystal Palace: area names off", { replace = true })
    end
end, false)

CreateThread(function()
    log("ready: banner %s, %.1f s on screen, an area again after %d s; /cp_zones off|on", nativeUi() and "NativeUI" or
        "not available yet (side toast instead)", SHOW_MS / 1000, REPEAT_MS // 1000)
end)
