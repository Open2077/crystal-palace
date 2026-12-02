-- Crystal Palace (client): the palace's map (r29).
--
-- The map is one picture a level (ui/maps/<level>.png, drawn from the build's layout by generator/gen_maps.py: every
-- sector and its name, the walkways, the lifts, NCART's entrances, the map boards). The world has 27 map boards (in every
-- walkway near both its ends, two on the Sky Deck, one in each Penthouse Line station hall: layout.maps.boards). Near one (BOARD_R, its front) a prompt card says
-- "Palace map  -  E"; E opens the map (ui/map.rml, NativeUI, focused) at the player's level with a "you are here" marker
-- that follows them; UP/DOWN or a click on a level shows another, ESC (or E again) closes it. /palacemap opens it
-- anywhere on the station. A game without NativeUI is told so once.
-- Logged as "[crystal_palace] map: ..." in the game's Open77 log: the start line, the boards' prompt, the map opened and
-- closed (the level, why), every failure (at most once a minute each); /cp_map prints the state.
-- r36 (0.36.0; the owner: "THE MAP - IMPROVE THE DETAIL TO BE 3D LOOKING"): the pictures are 3D -- each level seen from
-- the south, looking north and down (generator/mapview.py, gen_maps.py): floors with their walls, the walkways at their
-- heights, the lifts' shafts, NCART's pins. A point is on the picture where the view puts it: its height lifts it up the
-- picture (the level's `tilt`: (z - floor) * tilt metres of y), so the marker stands where the player is drawn -- on a
-- walkway 13 m over the ring's floor too.
local VERSION = "0.36.0"
local BOARD_R, BOARD_DZ = 4.5, 3.0
local SCAN_MS = 300
local DOC = "ui/map.rml"
local LY = CrystalPalace and CrystalPalace.layout
local M = LY and LY.maps
local AN = type(Open77) == "table" and Open77.anchors or nil
local S = { open = false, cur = 1, prompt = nil, promptFor = nil, opened = 0, stats = { opens = 0, closes = 0 } }
CrystalPalace.mapClient = S

local function log(fmt, ...)
    local ok, line = pcall(string.format, fmt, ...)
    print("[crystal_palace] map: " .. (ok and line or tostring(fmt)))
end

local failNote = {}
local function failed(what, reason)
    local t = math.floor(tonumber(GetGameTimer()) or 0)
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
    if ok and type(x) == "table" then return x.x, x.y, x.z end
    if ok and type(x) == "number" then return x, y, z end
    return nil
end

--- the level a height is on (the nearest floor when between levels)
local function levelAt(z)
    local best, bd = 1, math.huge
    for i, lv in ipairs(M.levels) do
        if z >= lv.z0 and z <= lv.z1 then return i end
        local d = math.min(math.abs(z - lv.z0), math.abs(z - lv.z1))
        if d < bd then best, bd = i, d end
    end
    return best
end

--- a world point in level i's picture: percent from the left and from the top, and whether it is inside (r36: the
--- picture is 3D -- a height over the level's floor moves the point up it by (z - floor) * tilt metres of y)
local function toPicture(i, x, y, z)
    local lv = M.levels[i]
    local b = lv.bounds
    if type(z) == "number" and type(lv.tilt) == "number" and type(lv.floor) == "number" then
        y = y + (z - lv.floor) * lv.tilt
    end
    local px = (x - b.x0) / (b.x1 - b.x0) * 100
    local py = (b.y1 - y) / (b.y1 - b.y0) * 100
    return px, py, px >= 0 and px <= 100 and py >= 0 and py <= 100
end
S.toPicture, S.levelAt = toPicture, levelAt

-- ------------------------------------------------------------------ the map's document
local ui, uiWhy = nil, nil
local function nativeUi()
    return type(Open77) == "table" and type(Open77.ui) == "table" and type(Open77.ui.create) == "function"
end

local function levelsModel()
    local out = {}
    for _, lv in ipairs(M.levels) do out[#out + 1] = { id = lv.id, name = lv.name } end
    return out
end

local function doc()
    if ui then return ui end
    if not nativeUi() then uiWhy = "no NativeUI (Open77.ui) in this game" return nil end
    local ok, d, why = pcall(Open77.ui.create, {
        document = DOC, layer = "menu", zIndex = 35, visible = false,
        models = { map = { open = false, img = "", levels = levelsModel(), cur = 0, you = -1, youHere = false, hx = 50, hy = 50,
                           where = "" } },
        events = { map = { "level" } },
    })
    if not ok or not d then uiWhy = tostring(ok and why or d) log("the map could not be made: %s", uiWhy) return nil end
    ui = d
    pcall(function()
        ui:onEvent("error", function(name, detail)
            log("screen: %s failed: %s", tostring(name), tostring(type(detail) == "table" and detail.message or detail))
        end)
        ui:on("keydown", function(e)
            if not S.open then return end
            local k = e.key
            if k == "up" or k == "left" then S.show(math.max(1, S.cur - 1), "a key")
            elseif k == "down" or k == "right" then S.show(math.min(#M.levels, S.cur + 1), "a key")
            elseif k == "escape" or k == "backspace" or k == "e" then S.close("closed by the player") end
        end)
        ui:onModel("level", function(i) S.show((tonumber(i) or 0) + 1, "a click") end)
    end)
    return ui
end

--- the marker (where the player is) on the level shown
local function marker()
    if not S.open or not ui then return end
    local x, y, z = here()
    local you = x and levelAt(z) or nil
    local px, py, inside = 50, 50, false
    if x and you == S.cur then px, py, inside = toPicture(S.cur, x, y, z) end
    local _, sector = nil, nil
    if x and type(CrystalPalace.describe) == "function" then
        local ok, name, sec = pcall(CrystalPalace.describe, { x = x, y = y, z = z })
        if ok then _, sector = name, sec end
    end
    local where = sector and ("You are in %s (%s)"):format(tostring(sector.name or sector.id), tostring(sector.id)) or
        (you and ("You are on the %s level"):format(M.levels[you].name) or "")
    pcall(function()
        ui:merge("map", { youHere = inside, hx = math.floor(px * 10 + 0.5) / 10, hy = math.floor(py * 10 + 0.5) / 10,
                          you = (you or 0) - 1, where = where })
    end)
end

function S.show(i, why)
    if not S.open or not ui then return end
    S.cur = i
    pcall(function() ui:merge("map", { img = M.levels[i].image, cur = i - 1 }) end)
    log("showing the %s level (%s)", M.levels[i].name, why)
    marker()
end

function S.open_(why)
    local d = doc()
    if not d then
        log("no map in this game (%s)", tostring(uiWhy))
        return false
    end
    local _, _, z = here()
    S.cur = z and levelAt(z) or 1
    S.open, S.opened = true, math.floor(tonumber(GetGameTimer()) or 0)
    S.stats.opens = S.stats.opens + 1
    local ok, err = pcall(function()
        d:merge("map", { open = true, img = M.levels[S.cur].image, cur = S.cur - 1 })
        d:show()
    end)
    if not ok then failed("showing the map", err) S.open = false return false end
    local fok, fres = pcall(function() return d:focus() end)
    if not fok or fres == false then log("the map could not take the keyboard: %s", tostring(fres)) end
    log("the map opens at the %s level (%s)", M.levels[S.cur].name, why)
    marker()
    return true
end

function S.close(why)
    if not S.open then return end
    S.open, S.openedAt = false, nil
    S.stats.closes = S.stats.closes + 1
    if ui then pcall(function() ui:blur() ui:merge("map", { open = false }) ui:hide() end) end
    log("the map closes (%s)", why)
end

-- ------------------------------------------------------------------ the boards' prompt
local function setPrompt(b)
    if not AN or type(AN.create) ~= "function" then return end
    if not b then
        if S.prompt then
            if type(AN.remove) == "function" then pcall(AN.remove, S.prompt) else pcall(AN.update, S.prompt, { visible = false }) end
            S.prompt, S.promptFor = nil, nil
        end
        return
    end
    if S.promptFor == b.id then return end
    if S.prompt then setPrompt(nil) end
    local ok, h, why = pcall(AN.create, { render = "card", position = { x = b.x + b.fx * 0.4, y = b.y + b.fy * 0.4, z = b.z + 1.5 },
        maxDistance = BOARD_R + 4.0, tag = "palace-map", presentation = { label = "Palace map", sublabel = "Every level, and where you are",
        key = "E", color = "#F2F6F8", accent = "#7FD3FF", background = "#07101CF0" } })
    if ok and h then
        S.prompt, S.promptFor = h, b.id
        log("the prompt at map board %s (%s)", b.id, b.where)
    else
        failed("the prompt", ok and why or h)
    end
end

local function nearBoard(x, y, z)
    for _, b in ipairs(M.boards) do
        local dx, dy = x - b.x, y - b.y
        -- in front of it (its face's side), close, on its floor
        if math.abs(z - b.z) <= BOARD_DZ and dx * dx + dy * dy <= BOARD_R * BOARD_R and dx * b.fx + dy * b.fy > -0.3 then
            return b
        end
    end
    return nil
end

local function onKey()
    if S.open then S.close("closed by the player") return end
    if S.promptFor then
        local x, y = here()
        if S.open_("map board " .. S.promptFor) and x then S.openedAt = { x = x, y = y } end
    end
end

local keyState = "no RegisterKeyMapping in this game"
if type(RegisterKeyMapping) == "function" then
    local ok, res, why = pcall(RegisterKeyMapping, "cp_map_use", "Palace map: open at a map board / close", "E", onKey)
    keyState = (ok and res) and "E ok" or ("E refused (" .. tostring(ok and why or res) .. ")")
end

RegisterCommand("palacemap", function()
    if not M then log("no palace map in this build") return end
    if S.open then S.close("/palacemap again") return end
    local x, y, z = here()
    if x and type(CrystalPalace.onStation) == "function" and not CrystalPalace.onStation({ x = x, y = y, z = z }) then
        log("/palacemap: not on the station")
        return
    end
    S.open_("/palacemap")
end, false)

RegisterCommand("cp_map", function()
    if not M then log("no palace map in this build") return end
    log("%s; %d levels, %d boards; the prompt %s; opened %d, closed %d", S.open and ("open at the " .. M.levels[S.cur].name .. " level")
        or "closed", #M.levels, #M.boards, S.promptFor or "-", S.stats.opens, S.stats.closes)
end, false)

if not M then
    log("%s: this build's layout has no palace map", VERSION)
else
    log("%s: %d levels, %d map boards; the map %s; the prompt %s; key %s; /palacemap", VERSION, #M.levels, #M.boards,
        nativeUi() and "NativeUI" or "not available", (AN and type(AN.create) == "function") and "card" or "not available", keyState)
    CreateThread(function()
        while not S.stopped do
            Wait(SCAN_MS)
            local x, y, z = here()
            local b = x and nearBoard(x, y, z) or nil
            setPrompt((not S.open) and b or nil)
            if S.open then
                marker()
                -- a map opened at a board closes when the player walks 10 m away from where they opened it
                if S.openedAt and x then
                    local dx, dy = x - S.openedAt.x, y - S.openedAt.y
                    if dx * dx + dy * dy > 100 then S.close("the player walked away") end
                end
            end
        end
    end)
end

AddEventHandler("onResourceStop", function(name)
    if name ~= GetCurrentResourceName() then return end
    S.stopped = true
    S.close("the resource stopped")
    setPrompt(nil)
end)
