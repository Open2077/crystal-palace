-- Crystal Palace (client): the spawn menu (r36, 0.31.0).
--
-- The owner (2026-12-01): "turn off the spawn location on join i want players to be able to pick a spawn location with a
-- spawn menu build a proper spawn menu that players get after join or after they create there charachter".
-- The server decides when (server/spawn.lua: once the player can be moved and a character framework's own placement
-- has landed) and sends the offer: the places, as ids, labels and a line of detail -- never coordinates. This game puts
-- the menu up once nothing else has been on the screen for quietMs (AFTER_MODAL_MS when another menu was up meanwhile:
-- a new character's name, outfit and the framework's own spawn choice come first), says so (the server's clock starts
-- then), and sends the pick back. Up/Down (or the mouse) choose, Enter goes, Esc stays where they are; the countdown is
-- the server's (nothing picked: they stay). The server takes the menu down (a pick, the deadline, a death or a
-- placement under it). Logged as "[crystal_palace] spawn menu: ...".
local VERSION = "0.31.0"
local DOC = "ui/spawn.rml"
local AFTER_MODAL_MS = 6000     -- another menu was up while the offer waited: the screen free this long before ours
local NO_ANSWER_MS = 6000       -- a pick the server never answers: the menu comes down by itself

local S = { offer = nil, ui = nil, uiWhy = nil, hooked = false, sel = 1 }

local function log(fmt, ...)
    local ok, line = pcall(string.format, fmt, ...)
    print("[crystal_palace] spawn menu: " .. (ok and line or tostring(fmt)))
end
local function nowMs() return math.floor(tonumber(GetGameTimer()) or 0) end

local function nativeUi()
    return type(Open77) == "table" and type(Open77.ui) == "table" and type(Open77.ui.create) == "function"
end

local function doc()
    if S.ui then return S.ui end
    if not nativeUi() then S.uiWhy = "no NativeUI (Open77.ui) in this game" return nil end
    local ok, d, why = pcall(Open77.ui.create, {
        document = DOC, layer = "menu", zIndex = 40, visible = false,
        models = { spawn = { rows = {}, sel = 0, left = "", sub = "", busy = false } },
        events = { spawn = { "pick" } },
    })
    if not ok or not d then
        S.uiWhy = tostring(ok and why or d)
        log("the menu could not be made: %s", S.uiWhy)
        return nil
    end
    S.ui = d
    pcall(function()
        d:onEvent("error", function(name, detail)
            log("screen: %s failed: %s", tostring(name), tostring(type(detail) == "table" and detail.message or detail))
        end)
    end)
    return d
end

--- Whether another menu is on the player's screen (Open77.session: a framework's form, the character creator, a vanilla
--- menu, the chat...), and which. Ours does not count.
local function otherMenu()
    local Ss = type(Open77) == "table" and Open77.session or nil
    if type(Ss) ~= "table" or type(Ss.isMenuOpen) ~= "function" then return false end
    local ok, open = pcall(Ss.isMenuOpen)
    if not ok or open ~= true then return false end
    local what, owner = "a menu", nil
    if type(Ss.menuState) == "function" then
        local ok2, st = pcall(Ss.menuState)
        if ok2 and type(st) == "table" then
            owner = st.overlayResource
            what = tostring(st.source or "a menu") .. (owner and (" of " .. tostring(owner)) or "") ..
                ((type(st.scenario) == "string" and st.scenario ~= "") and (" (" .. st.scenario .. ")") or "")
        end
    end
    if owner == GetCurrentResourceName() then return false end
    return true, what
end

local function secsLeft(o)
    return math.max(0, math.ceil((o.timeoutMs - (nowMs() - (o.shownAt or nowMs()))) / 1000))
end

local function hide(o, why)
    if S.offer == o then S.offer = nil end
    if o.shown and S.ui then
        pcall(function()
            S.ui:blur()
            S.ui:merge("spawn", { rows = {}, sel = 0, left = "", sub = "", busy = false })
            S.ui:hide()
        end)
    end
    log("the menu is down (%s)%s", tostring(why), o.shown and ("; it was up %.1f s"):format((nowMs() - o.shownAt) / 1000) or
        " -- it never went up")
end

local function choose(i, esc)
    local o = S.offer
    if not o or not o.shown or o.chosen then return end
    local r = o.view[i]
    if not r then return end
    o.chosen = r.id
    log("chose %s (%s)%s, %.1f s after it went up", tostring(r.label), tostring(r.id), esc and " -- Esc: staying" or "",
        (nowMs() - o.shownAt) / 1000)
    TriggerServerEvent("crystal_palace:spawn:choose", { token = o.token, id = r.id, esc = esc or nil })
    pcall(function()
        S.ui:merge("spawn", { busy = true, sub = r.id == "stay" and "Staying here." or ("Taking you to " .. tostring(r.label) .. "...") })
    end)
    SetTimeout(NO_ANSWER_MS, function()
        if S.offer == o then hide(o, "the server did not answer the pick") end
    end)
end

local function stayIndex(o)
    for i, r in ipairs(o.view or {}) do if r.id == "stay" then return i end end
    return 1
end

local function hookKeys(d)
    if S.hooked then return end
    S.hooked = true
    pcall(function()
        d:on("keydown", function(e)
            local o = S.offer
            if not o or not o.shown or o.chosen then return end
            local k = type(e) == "table" and e.key or e
            if k == "up" then
                S.sel = math.max(1, S.sel - 1)
                d:set("spawn", "sel", S.sel - 1)
                pcall(function() d:scrollTo(".row.sel", "nearest", true) end)
            elseif k == "down" then
                S.sel = math.min(#o.view, S.sel + 1)
                d:set("spawn", "sel", S.sel - 1)
                pcall(function() d:scrollTo(".row.sel", "nearest", true) end)
            elseif k == "enter" or k == "space" then
                choose(S.sel)
            elseif k == "escape" or k == "backspace" then
                choose(stayIndex(o), true)
            end
        end)
        d:onModel("pick", function(i) choose((tonumber(i) or 0) + 1) end)
    end)
end

local function show(o, waited)
    local d = doc()
    if not d then
        -- a game that cannot draw the menu stays where it is (the server would wait holdMaxS for nothing)
        log("no menu in this game (%s): staying where they are", tostring(S.uiWhy))
        TriggerServerEvent("crystal_palace:spawn:choose", { token = o.token, id = "stay", esc = true })
        if S.offer == o then S.offer = nil end
        return
    end
    -- a group's name on its first row only
    local view, last = {}, nil
    for i, r in ipairs(o.rows) do
        local g = tostring(r.group or "")
        view[i] = { id = tostring(r.id), label = tostring(r.label or r.id), detail = tostring(r.detail or ""),
                    group = (g ~= last and g or "") }
        last = g
    end
    o.view = view
    S.sel = 1
    local ok, err = pcall(function()
        d:merge("spawn", { rows = view, sel = 0, left = ("%d s"):format(math.ceil(o.timeoutMs / 1000)), sub = "", busy = false })
        d:show()
    end)
    if not ok then
        log("the menu could not be shown: %s -- staying where they are", tostring(err))
        TriggerServerEvent("crystal_palace:spawn:choose", { token = o.token, id = "stay", esc = true })
        if S.offer == o then S.offer = nil end
        return
    end
    local fok, freason = pcall(function() return d:focus() end)
    if not fok or freason == false then log("the menu could not take the keyboard: %s", tostring(freason)) end
    hookKeys(d)
    o.shown, o.shownAt = true, nowMs()
    log("the menu is up: %d places, %.1f s after the offer%s", #view, (o.shownAt - o.at) / 1000, waited and (" (" .. waited .. ")") or "")
    TriggerServerEvent("crystal_palace:spawn:opened", { token = o.token, waited = waited })
    CreateThread(function()
        while S.offer == o and not o.chosen do
            pcall(function() d:set("spawn", "left", ("%d s"):format(secsLeft(o))) end)
            Wait(1000)
        end
    end)
end

RegisterNetEvent("crystal_palace:spawn:offer", function(msg)
    if type(msg) ~= "table" or type(msg.rows) ~= "table" or not tonumber(msg.token) or #msg.rows == 0 then return end
    if S.offer then hide(S.offer, "a new offer came") end
    local o = { token = tonumber(msg.token), rows = msg.rows, timeoutMs = tonumber(msg.timeoutMs) or 60000,
                quietMs = tonumber(msg.quietMs) or 2500, at = nowMs() }
    S.offer = o
    log("offered: %d places (token %d), %.0f s to choose once it is up", #o.rows, o.token, o.timeoutMs / 1000)
    CreateThread(function()
        local quietSince, saw, sawAny = nil, nil, false
        while S.offer == o and not o.shown do
            local busy, what = otherMenu()
            if busy then
                if what ~= saw then log("waiting: %s is on the screen", tostring(what)) end
                saw, sawAny, quietSince = what, true, nil
            else
                if saw then log("the screen is free again (%s closed)", tostring(saw)) saw = nil end
                quietSince = quietSince or nowMs()
                local need = sawAny and math.max(o.quietMs, AFTER_MODAL_MS) or o.quietMs
                if nowMs() - quietSince >= need then
                    show(o, sawAny and ("after another menu, the screen free %.1f s"):format(need / 1000) or nil)
                    return
                end
            end
            Wait(250)
        end
    end)
end)

RegisterNetEvent("crystal_palace:spawn:close", function(msg)
    local o = S.offer
    if not o or type(msg) ~= "table" or tonumber(msg.token) ~= o.token then return end
    hide(o, "the server: " .. tostring(msg.reason) .. (msg.place and (", " .. tostring(msg.place)) or ""))
end)

-- Esc on a focused page is the platform's pause key, not a keydown: staying, as Esc in the list
AddEventHandler("open77:pauseKey", function()
    local o = S.offer
    if o and o.shown and not o.chosen then choose(stayIndex(o), true) end
end)

AddEventHandler("onClientResourceStop", function(name)
    if name ~= GetCurrentResourceName() then return end
    if S.offer then hide(S.offer, "the resource stops") end
end)

CreateThread(function()
    local Ss = type(Open77) == "table" and Open77.session or nil
    log("%s: %s; other menus seen %s", VERSION, nativeUi() and "the menu NativeUI" or "NO NativeUI (a pick cannot be made: they stay)",
        (type(Ss) == "table" and type(Ss.isMenuOpen) == "function") and "with Open77.session" or "not at all (no Open77.session)")
end)

RegisterCommand("cp_spawnmenu_state", function()
    local o = S.offer
    log("state: %s", o and ("token %d, %s, %d places%s"):format(o.token, o.shown and "up" or "waiting for the screen",
        #o.rows, o.chosen and (", chose " .. tostring(o.chosen)) or "") or "no offer")
end, false)
