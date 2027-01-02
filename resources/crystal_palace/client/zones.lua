-- Crystal Palace (client): the name of the area you walk into (r16, 0.9.0).
--
-- client/main.lua raises crystal_palace:zone (a local event) whenever this game's sector changes on the station; this
-- shows the sector's name over the top of the screen for a few seconds with NativeUI (ui/zone.rml): the area's name,
-- the part of the palace it belongs to (CASINO RING, CINEMA LEVEL, SKY PORT...), and STAFF ONLY where staff
-- guard it. In the Grand Hotel each room is a place of its own ("Room 123", the wing under it).
-- r45 ("change the hud ui splash banners that display between levels floors zones"): no card any more. The name in wide
-- letters, under it a thin gold line that grows from its middle, with the station's nine levels on it; a light on the line
-- glides from the level of the last name to this one's. The same in the single-player palace. Walking back and
-- forth over a boundary does not repeat the banner: an area shows again only after 45 s. A game without NativeUI uses
-- Cyberpunk's own side toast instead (at most one every 8 s). /cp_zones off|on turns the names off or on for this game.
-- Logged as [crystal_palace] zones: in the game's Open77 log.
local DOC = "ui/zone.rml"
local SHOW_MS = 4600              -- how long a name stays up (ms)
local REPEAT_MS = 45000           -- the same area again within this: not shown again
local TOAST_GAP_MS = 8000         -- the vanilla side toast (it stays 5 s) at most this often

local function log(fmt, ...)
    print(("[crystal_palace] zones: " .. fmt):format(...))
end

local function nowMs()
    local t = (type(GetGameTimer) == "function" and GetGameTimer()) or (Open77.time.monotonic() * 1000)
    return math.floor(tonumber(t) or 0)
end

-- the part of the palace a sector belongs to: rules on its id, the first that matches (the single-player palace has the
-- same: tools/areas.py there)
local PARTS = {
    { "^T2", "HEAD ADMIN DOME" }, { "^SH[BC]?$", "SKY PORT" }, { "^T3[BC]?$", "SKY PORT" }, { "^T1$", "SKY PORT" }, { "^STU$", "SKY PORT" },
    { "^SR%d", "STAFF RESIDENCES" }, { "^S[LPR]$", "STAFF RESIDENCES" },
    { "^C0$", "GRAND LIFT" }, { "^C6$", "NORTH LIFT" }, { "^WL$", "WEST LIFT" },
    { "^C[17]$", "CASINO RING" }, { "^C[28]$", "RESORT RING" },
    { "^C[39EW]$", "CINEMA LEVEL" }, { "^CD$", "CINEMA LEVEL" }, { "^W1$", "CINEMA LEVEL" },
    { "^P[LP]$", "PENTHOUSES" }, { "^PH%d", "PENTHOUSES" },
    { "^C4$", "GALLERIA LEVEL" }, { "^W2C?$", "GALLERIA LEVEL" }, { "^V[PHS]$", "GALLERIA LEVEL" },
    { "^C5$", "SKY GARDEN LEVEL" }, { "^W3$", "SKY GARDEN LEVEL" },
    { "^H[EW]$", "GRAND HOTEL / RESORT RING" }, { "^U6$", "GRAND HOTEL / RESORT RING" },
    { "^O[BH]$", "HOLO OPERA HOUSE" }, { "^MB$", "MEDBAY" }, { "^RC$", "PALACE CORE" }, { "^CQ$", "PALACE CORE" }, { "^CN$", "CASINO RING" },
    { "^NC", "NCART" }, { "^MT$", "MAINTENANCE" },
    { "^L", "CASINO RING" }, { "^U", "RESORT RING" },
}

local function partOf(sectorId)
    for _, rule in ipairs(PARTS) do
        if tostring(sectorId):find(rule[1]) then return rule[2] end
    end
    return "THE CRYSTAL PALACE"
end

-- r45: the station's nine levels from the bottom: their floors (world z), and the parts that lie on one of them. A place
-- of no such part (a lift, an NCART station) goes by the height you are at.
local LEVELS = { 14908, 14918, 15042, 15116, 15192, 15250, 15394, 15416, 15451 }
local PART_LEVEL = { ["MAINTENANCE"] = 1, ["CINEMA LEVEL"] = 2, ["PENTHOUSES"] = 2, ["HOLO OPERA HOUSE"] = 2, ["CASINO RING"] = 3, ["MEDBAY"] = 3,
                     ["PALACE CORE"] = 3, ["GALLERIA LEVEL"] = 4, ["RESORT RING"] = 5, ["GRAND HOTEL / RESORT RING"] = 5, ["SKY GARDEN LEVEL"] = 6,
                     ["STAFF RESIDENCES"] = 7, ["SKY PORT"] = 8, ["HEAD ADMIN DOME"] = 9 }
local function levelAt(z, part)
    if type(z) ~= "number" or z < 14800 then return 0 end         -- not aboard: a line without levels
    if PART_LEVEL[part] then return PART_LEVEL[part] end
    if z < 14905.5 then return 2 end                              -- the penthouses' NCART stations hang under their level
    local best, bd = 0, nil
    for i, f in ipairs(LEVELS) do
        local d = math.abs(z - f)
        if not bd or d < bd then best, bd = i, d end
    end
    return best
end
CrystalPalace.levelAt = levelAt

-- what the banner says for a zone event: title, subtitle, staff only. A name's brackets go to the line under it:
-- "Penthouse 5 (Midnight Violet)" is PENTHOUSE 5, MIDNIGHT VIOLET / PENTHOUSES
local function words(z)
    local room = tostring(z.id):match("#(%d+)$")
    local part, staff = partOf(z.sector), z.guard ~= nil
    if room then return "Room " .. room, string.upper(tostring(z.name)) .. " / RESORT RING", staff end
    local name = tostring(z.name)
    local stop, what = name:match("^NCART (.+) (%a+)$")
    if stop and (what == "station" or what == "entrance") then return stop, what == "station" and "NCART STATION" or "NCART", staff end
    local base, note = name:match("^(.-) %((.-)%)$")
    if not base or base == "" then return name, part, staff end
    note = string.upper(note)
    local dock = note:match("^DOCK (%d+)$")
    if dock then return base, part .. " / DOCK " .. dock, staff end
    if note == "VIP" then return base, part .. " / VIP", staff end
    if part:find(note, 1, true) then return base, part, staff end
    return base, note .. " / " .. part, staff
end

CrystalPalace.zoneWords = words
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
        models = { zone = { title = "", sub = "", staff = false, small = false, level = 0 } },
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

local STEP, MID = 42, 5            -- the line: a level every 42 dp, the middle of the nine in its middle
local lastLevel = nil
local motion = true                -- this client moves things (ui:animate); told once when it cannot
local function move(sel, spec, done)
    if not motion then return false end
    local ok, err = pcall(ui.animate, ui, sel, spec, done)
    if not ok then
        motion = false
        log("banner: no motion on this client (%s); shown without it", tostring(err))
    end
    return ok
end

local function hideLater(mySeq)
    CreateThread(function()
        Wait(SHOW_MS)
        if seq ~= mySeq or not ui then return end
        move("#line", { to = { scaleX = 0.35 }, duration = 0.6, easing = "ease-in" })
        local moved = move("#banner", { to = { opacity = 0 }, duration = 0.6, easing = "ease-in" }, function()
            if seq == mySeq then ui:hide() end
        end)
        if moved then Wait(900) end                  -- (in case the end of it is never reported)
        if seq == mySeq then pcall(function() ui:hide() end) end
    end)
end

local function drawNative(title, sub, staff, level)
    if not ensure() then return false end
    seq = seq + 1
    local mySeq = seq
    local ok, err = pcall(function()
        ui:merge("zone", { title = title, sub = sub, staff = staff == true, small = #title > 24, level = level })
        ui:show()
    end)
    if not ok then
        why = tostring(err)
        return false
    end
    motion = motion and type(ui.animate) == "function"
    local to = level > 0 and (level - MID) * STEP or 0
    local from = (level > 0 and lastLevel) and (lastLevel - MID) * STEP or to
    lastLevel = level > 0 and level or lastLevel
    if motion then
        move("#banner", { from = { opacity = 1 }, to = { opacity = 1 }, duration = 0.01 })
        move("#shade", { from = { opacity = 0 }, to = { opacity = 1 }, duration = 0.6, easing = "ease-out" })
        move("#line", { from = { scaleX = 0 }, to = { scaleX = 1 }, duration = 0.8, easing = "emphasized" })
        move("#title", { from = { opacity = 0, y = 9 }, to = { opacity = 1, y = 0 }, duration = 0.6, delay = 0.12, easing = "ease-out" })
        move("#sub", { from = { opacity = 0, y = -6 }, to = { opacity = 1, y = 0 }, duration = 0.5, delay = 0.38, easing = "ease-out" })
        move(".dot", { from = { opacity = 0 }, to = { opacity = 1 }, duration = 0.3, delay = 0.25, stagger = 0.03 })
        move("#mark", { from = { x = from, opacity = 0 }, to = { x = to, opacity = 1 }, spring = { duration = 1.2, bounce = 0.05 }, delay = 0.3 })
    elseif type(ui.style) == "function" then         -- a client without motion: the light where it belongs
        pcall(ui.style, ui, "#mark", { left = ("%ddp"):format(210 + to) })
    end
    hideLater(mySeq)
    return true
end

local function myZ()
    local ok, x, _, z = pcall(Open77.character.position)
    if ok and type(x) == "table" then return x.z end
    return ok and z or nil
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
    local level = levelAt(myZ(), partOf(z.sector))
    if drawNative(title, sub, staff, level) then
        counts.shown = counts.shown + 1
        log("%s: \"%s\" (%s)%s, level %d", id, title, sub, staff and " STAFF ONLY" or "", level)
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
