-- Crystal Palace (client): Brendan's prompt, menu and speech bubbles (r25, 0.17.0).
--
-- Near a Brendan vending machine (station.lua's brendans, within TALK m) this game shows the prompt over the machine
-- ("Talk to Brendan", the E key: a native anchor card); E opens his menu (web/brendan.html: a joke, a free drink, a
-- chat, a box to say anything, Bye or Esc), which takes the mouse and keyboard until it closes (Esc, Bye, walking away
-- past LEAVE m, or IDLE_MS with no choice). It only opens once the page has said it is ready (a menu that may not draw
-- never holds the keyboard); before that, E says hello instead. Every choice only ASKS the server
-- (crystal_palace:brendan:ask); its answers come back as
-- crystal_palace:brendan:reply (the menu shows the line) and, for every game near the machine, as
-- crystal_palace:brendan:say (the speech bubble over the machine, a native card anchor, for BUBBLE_MS). Talking to him in
-- the chat works without any of this (the server listens to the chat).
-- Logged as "[crystal_palace] brendan: ..." in the game's Open77 log: the start line (machines, anchors, key, page), the
-- menu opening and closing and why, each ask, refusals and failures (at most once a minute each).
-- r26c (0.18.2): he SPEAKS. A bubble from the server carries the line's clip (voice = { id, file, seconds, at, full,
-- hear, volume }); this game plays it at the machine (Play3DSound: full within `full`, silent at `hear`), so every game
-- near hears him say exactly what the bubble shows; a new line at the same machine cuts the one he is still saying.
-- Logged: every line (which, how far, how loud, the handle), its decoder state 0.4 s in (playing, cached, or its error),
-- a line that has not ended when it should, a line cut short, one too far off to play, and a summary every minute after
-- anything happened.
-- r26d (0.18.3): his lines play with Web Audio on the palace's sound page (client/audio.lua: CrystalPalace.sound, the same
-- calls as Play3DSound / GetSoundState / DestroySound), which plays where the game's sound plays: Open77's package audio
-- plays to Windows' default communications device, which on some PCs is not the speakers the game uses (the owner heard
-- nothing). Open77's package audio stays the fallback.
-- r45 (0.45.0): his menu's page is there only while somebody is near him. Every full-screen web page keeps pictures as big as
-- the screen in the graphics card's memory (62 MiB at 2560 x 1600) whether anything is on it or not, and the halls ran slow
-- once the card was full. The page is made some steps before a machine (NEAR_PAGE), is ready when E is pressed, and goes
-- PAGE_IDLE_MS after its last use; E before it is ready opens the menu as soon as it is. His voice has the sound page.
local VERSION = "0.45.0"
local MACHINES = (CrystalPalace.layout and CrystalPalace.layout.brendans) or {}
local TALK = 3.2          -- the prompt and E work this close (the server's config.brendan.talkRadius)
local LEAVE = 5.0         -- the menu closes past this
local NEAR_PAGE = 6.5     -- r45: his page is made this close to a machine ...
local FAR_PAGE = 9.0      -- ... and, when none is within this ...
local PAGE_IDLE_MS = 15000   -- ... for so long, it goes again
local READY_MS = 15000    -- a page that has not said it is ready by then is no use
local WISH_MS = 4000      -- E before the page is ready: the menu opens when it is, within this
local IDLE_MS = 60000     -- and after this long with no choice (the menu holds the keyboard: never leave a player stuck)
local SCAN_MS = 200
local PROMPT_Z = 1.75     -- the prompt's height over the machine's foot
local BUBBLE_Z = 2.85     -- the speech bubble's
local BUBBLE_FAR = 30.0   -- games this close draw it (the server sends it to them)
local KEY_ID = "cp_brendan_talk"
local DRINKS = {          -- the server's brendan_lines.lua list (names for the menu's buttons)
    { id = "nicola", name = "Nicola" }, { id = "spunky", name = "Spunky Monkey" },
    { id = "chromanticore", name = "Chromanticore" }, { id = "broseph", name = "Broseph Ale" },
}

local function log(fmt, ...)
    print(("[crystal_palace] " .. fmt):format(...))
end

local lastOnce = {}
local function logOnce(key, fmt, ...)
    local t = (type(GetGameTimer) == "function" and GetGameTimer()) or 0
    if lastOnce[key] and t - lastOnce[key] < 60000 then return end
    lastOnce[key] = t
    log(fmt, ...)
end

local function nowMs()
    local t = (type(GetGameTimer) == "function" and GetGameTimer()) or (Open77.time.monotonic() * 1000)
    return math.floor(tonumber(t) or 0)
end

local byId = {}
for _, m in ipairs(MACHINES) do byId[m.id] = m end

local function myPos()
    local ok, x, y, z = pcall(Open77.character.position)
    if ok and type(x) == "table" then return x end
    if ok and type(x) == "number" then return { x = x, y = y, z = z } end
    return nil
end

local function nearest(pos, radius)
    local best, bd = nil, nil
    for _, m in ipairs(MACHINES) do
        local dx, dy = pos.x - m.x, pos.y - m.y
        local d = math.sqrt(dx * dx + dy * dy)
        if d <= radius and math.abs((pos.z or 0) - m.z) <= 2.5 and (not bd or d < bd) then best, bd = m, d end
    end
    return best, bd
end

-- ------------------------------------------------------------------ anchors: the prompt and the speech bubbles
local AN = type(Open77.anchors) == "table" and Open77.anchors or nil
local anchorsState = AN and "available" or "no Open77.anchors in this client"

local function anchorCreate(opts)
    if not AN then return nil end
    local ok, h, reason = pcall(AN.create, opts)
    if ok and h then return h end
    logOnce("anchor-create", "brendan: an anchor was refused: %s", tostring(ok and reason or h))
    return nil
end

local function anchorUpdate(h, patch)
    if not (AN and h) then return false end
    local ok, res, reason = pcall(AN.update, h, patch)
    if ok and res ~= false then return true end
    logOnce("anchor-update", "brendan: an anchor update was refused: %s", tostring(ok and reason or res))
    return false
end

local function anchorRemove(h)
    if not (AN and h) then return end
    if type(AN.remove) == "function" then
        local ok = pcall(AN.remove, h)
        if ok then return end
    end
    anchorUpdate(h, { visible = false })
end

local PROMPT_PRESENTATION = { label = "Talk to Brendan", sublabel = "Jokes, a free drink, a chat", key = "E",
                              color = "#F2F6F8", accent = "#FFC440", background = "#0A1220F0" }
local prompt = { handle = nil, machine = nil }

local function showPrompt(m)
    if prompt.machine == m then return end
    if prompt.handle then anchorRemove(prompt.handle) prompt.handle = nil end
    prompt.machine = m
    if m then
        prompt.handle = anchorCreate({ render = "card", position = { x = m.x, y = m.y, z = m.z + PROMPT_Z },
                                       maxDistance = TALK + 3.0, tag = "brendan-prompt", presentation = PROMPT_PRESENTATION })
    end
end

local bubbles = {}   -- machine id -> { handle, untilMs }

local function showBubble(m, text, ms)
    local b = bubbles[m.id]
    local presentation = { label = "Brendan", sublabel = text, color = "#F2F6F8", accent = "#FFC440", background = "#0A1220E6" }
    if b and b.handle and anchorUpdate(b.handle, { presentation = presentation, visible = true }) then
        b.untilMs = nowMs() + ms
        return
    end
    if b and b.handle then anchorRemove(b.handle) end
    local h = anchorCreate({ render = "card", position = { x = m.x, y = m.y, z = m.z + BUBBLE_Z }, maxDistance = BUBBLE_FAR,
                             tag = "brendan-" .. m.id, presentation = presentation })
    bubbles[m.id] = h and { handle = h, untilMs = nowMs() + ms } or nil
end

-- ------------------------------------------------------------------ the menu (WebUI)
local page, pageReady, pageWhy = nil, false, nil
local pageMs, usedMs = 0, 0          -- when it was made, when it was last of use
local made, longest = 0, 0           -- how often, and how long it took at most (for the log)
local wish = nil                     -- { machine, untilMs }: E was pressed before the page was ready
local menu = nil          -- { machine = m, since = ms } while open
local queue = {}

local function send(event, payload)
    if not page then return false end
    if not pageReady then
        queue[#queue + 1] = { event, payload }
        if #queue > 20 then table.remove(queue, 1) end
        return false
    end
    local ok, err = pcall(page.send, page, event, payload)
    if not ok then logOnce("send:" .. event, "brendan: menu: send %s failed: %s", event, tostring(err)) end
    return ok
end

local focused = false
local function focus(on, why)
    if not page or focused == on then return end
    local ok, res, reason = pcall(page.setFocus, page, on, on)
    focused = on
    log("brendan: menu %s the mouse and keyboard (%s)%s", on and "takes" or "gives back", why,
        (ok and res ~= false) and "" or (" -- refused: " .. tostring(ok and reason or res)))
end

local function ask(m, act, extra)
    local msg = { machine = m.id, act = act }
    for k, v in pairs(extra or {}) do msg[k] = v end
    local ok, err = pcall(TriggerServerEvent, "crystal_palace:brendan:ask", msg)
    if not ok then logOnce("ask", "brendan: asking the server failed: %s", tostring(err)) end
end

local function closeMenu(why)
    if not menu then return end
    local m = menu.machine
    menu = nil
    send("close", {})
    focus(false, why)
    ask(m, "close")
    log("brendan: menu at %s (%s) closed: %s", m.id, m.name, why)
end

local createPage
local function openMenu(m)
    if menu then return end
    if not page and not pageWhy then createPage() end
    if page and not pageReady and nowMs() - pageMs < READY_MS then
        -- (never take the keyboard for a menu that may not draw: it opens when the page says it is ready)
        wish = { machine = m, untilMs = nowMs() + WISH_MS }
        return
    end
    if not page or not pageReady then
        logOnce("nopage", "brendan: no menu (%s): say it in the chat next to him, or /brendan",
            page and "the page has not said it is ready" or tostring(pageWhy))
        ask(m, "hello")
        return
    end
    wish = nil
    menu = { machine = m, since = nowMs(), lastAct = nowMs() }
    showPrompt(nil)
    send("open", { machine = m.id, place = m.name, drinks = DRINKS, key = "E" })
    focus(true, "talking to " .. m.id)
    ask(m, "open")
    ask(m, "hello")
    log("brendan: menu at %s (%s) opened", m.id, m.name)
end

local function onPage(event, fn)
    if not page then return end
    page:on(event, function(payload, requestId)
        local ok, err = pcall(fn, type(payload) == "table" and payload or {}, requestId)
        if not ok then log("brendan: menu: %s handler failed: %s", event, tostring(err)) end
    end)
end

local function dropPage(why)
    local p = page
    if not p then return end
    page, pageReady, queue, wish, focused = nil, false, {}, nil, false
    if type(p.destroy) == "function" then pcall(p.destroy, p) end
    log("brendan: his menu's page is gone (%s)", why)
end

createPage = function()
    local make = (type(Open77.webui) == "table" and Open77.webui.create) or (type(WebUI) == "table" and WebUI.create) or nil
    if not make then
        pageWhy = "no WebUI in this client"
        return
    end
    local ok, p, why = pcall(make, { entry = "web/brendan.html", layer = "menu", width = 1920, height = 1080, fps = 30,
                                     transparent = true, visible = true })
    if not ok or not p then
        why = tostring(ok and why or p)
        if why ~= "resource_preparing" then pageWhy = why end          -- (that one is asked again at the next look)
        logOnce("make:" .. why, "brendan: his menu's page could not be made: %s", why)
        return
    end
    page, pageReady, pageMs, usedMs = p, false, nowMs(), nowMs()
    made = made + 1
    onPage("ui:ready", function()
        pageReady = true
        longest = math.max(longest, nowMs() - pageMs)
        logOnce("ready", "brendan: his menu's page is ready after %d ms (made %d time(s), %d ms at most)", nowMs() - pageMs, made, longest)
        for _, q in ipairs(queue) do pcall(page.send, page, q[1], q[2]) end
        queue = {}
        if menu then
            focused = false
            send("open", { machine = menu.machine.id, place = menu.machine.name, drinks = DRINKS, key = "E" })
            focus(true, "the menu came back while talking")
        elseif wish then
            local w, pos = wish, myPos()
            wish = nil
            if nowMs() <= w.untilMs and pos and nearest(pos, TALK) == w.machine then openMenu(w.machine) end
        end
    end)
    onPage("act", function(a)
        if not menu then return end
        menu.lastAct = nowMs()
        local act = tostring(a.act or "")
        if act == "joke" or act == "chat" or act == "help" then
            ask(menu.machine, act)
        elseif act == "drink" then
            ask(menu.machine, "drink", { drink = a.drink })
        elseif act == "say" then
            local text = tostring(a.text or ""):sub(1, 200)
            if text ~= "" then ask(menu.machine, "say", { text = text }) end
        elseif act == "bye" then
            ask(menu.machine, "bye")
            closeMenu("said bye")
        end
    end)
    onPage("close", function() closeMenu("Esc") end)
    onPage("log", function(a) logOnce("pagelog:" .. tostring(a.text), "brendan: menu says: %s", tostring(a.text)) end)
end

RegisterNetEvent("crystal_palace:brendan:reply", function(r)
    if type(r) ~= "table" or not menu or r.machine ~= menu.machine.id then return end
    send("line", r)
end)

-- ------------------------------------------------------------------ r26c: his voice
local VOICE_LOOK_MS = 400          -- a line's state is looked at this long after it started ...
local VOICE_END_MARGIN_MS = 800    -- ... and again this long after it should have ended, then it is released
local VOICE_SUMMARY_MS = 60000
local vstats = { lines = 0, played = 0, failed = 0, far = 0, errors = 0, late = 0, cut = 0, bad = 0 }
local speaking = {}                -- machine id -> { handle, id } while he says a line there

local function snd()
    return type(CrystalPalace.sound) == "table" and CrystalPalace.sound or nil
end

local function vstate(h)
    if snd() then return snd().state(h) end
    if type(GetSoundState) ~= "function" then return nil, "this game has no GetSoundState" end
    local ok, st, why = pcall(GetSoundState, h)
    if not ok then return nil, st end
    if type(st) ~= "table" then return nil, why or "no state" end
    return st
end

--- "playing, cached=true, duration=4.21, position=0.38": the status first, then every other plain field
local function vstateText(st)
    if type(st) ~= "table" then return tostring(st) end
    local parts = {}
    for k, v in pairs(st) do
        if k ~= "status" and (type(v) == "number" or type(v) == "boolean" or type(v) == "string") then
            parts[#parts + 1] = ("%s=%s"):format(tostring(k), type(v) == "number" and ("%.2f"):format(v) or tostring(v))
        end
    end
    table.sort(parts)
    table.insert(parts, 1, tostring(st.status or "?"))
    return table.concat(parts, ", ")
end

local function vrelease(h)
    if snd() then snd().destroy(h) return end
    if type(DestroySound) == "function" then pcall(DestroySound, h) end
end

local function speak(m, v)
    if type(v) ~= "table" then return end
    if type(v.file) ~= "string" or not v.file:match("^audio/brendan/[%w_]+%.mp3$") then
        vstats.bad = vstats.bad + 1
        logOnce("badvoice", "brendan: a line's clip is not one of his (%s): not played", tostring(v.file))
        return
    end
    vstats.lines = vstats.lines + 1
    local tag = ("%s says %s"):format(m.id, tostring(v.id))
    local at = (type(v.at) == "table" and type(v.at.x) == "number") and v.at or { x = m.x, y = m.y, z = m.z + 1.45 }
    local hear, full = tonumber(v.hear) or 16.0, tonumber(v.full) or 2.5
    local p = myPos()
    local dist = p and math.sqrt((p.x - at.x) ^ 2 + (p.y - at.y) ^ 2 + ((p.z or at.z) - at.z) ^ 2) or nil
    if dist and dist > hear then
        vstats.far = vstats.far + 1
        log("brendan: %s: %.1f m from the machine, beyond %.0f m -- not played", tag, dist, hear)
        return
    end
    local S = snd()
    if not (S and S.available()) and type(Play3DSound) ~= "function" then
        vstats.failed = vstats.failed + 1
        logOnce("novoice", "brendan: his voice cannot play here: %s", S and S.describe() or "this game has no Play3DSound (audio.play)")
        return
    end
    -- a new line cuts the one he is still saying at this machine
    local prev = speaking[m.id]
    if prev then
        local st = vstate(prev.handle)
        if st and (st.status == "playing" or st.status == "loading" or st.status == "paused") then
            vstats.cut = vstats.cut + 1
            log("brendan: %s: %s cut short by the next line (%s)", m.id, tostring(prev.id), vstateText(st))
        end
        vrelease(prev.handle)
        speaking[m.id] = nil
    end
    local vol = math.max(0, math.min(1, tonumber(v.volume) or 1.0))
    local ok, h, why
    if S then
        ok, h, why = pcall(S.play3D, v.file, { x = at.x, y = at.y, z = at.z }, { volume = vol, minDistance = full, maxDistance = hear })
    else
        ok, h, why = pcall(Play3DSound, v.file, { x = at.x, y = at.y, z = at.z },
            { volume = vol, minDistance = full, maxDistance = hear })
    end
    if not ok or not h then
        vstats.failed = vstats.failed + 1
        log("brendan: %s (%s): could not play it: %s", tag, v.file, tostring(ok and why or h))
        return
    end
    vstats.played = vstats.played + 1
    local cur = { handle = h, id = v.id }
    speaking[m.id] = cur
    log("brendan: %s (%s, %.2f s) at the machine (3D: full within %.1f m, silent at %.0f m) at volume %.2f, %s away -- "
        .. "handle %s, %s", tag, v.file, tonumber(v.seconds) or -1, full, hear, vol, dist and ("%.1f m"):format(dist) or "? m",
        tostring(h), S and S.output(h) or "Play3DSound")
    CreateThread(function()
        Wait(VOICE_LOOK_MS)
        if speaking[m.id] ~= cur then return end
        local st, why2 = vstate(h)
        log("brendan: %s %.1f s in: %s", tag, VOICE_LOOK_MS / 1000, st and vstateText(st) or ("no state (" .. tostring(why2) .. ")"))
        if st and st.status == "error" then
            -- the decoder failed on it: nothing will play; let it go now
            vstats.errors = vstats.errors + 1
            vrelease(h)
            speaking[m.id] = nil
            return
        end
        Wait(math.max(0, math.floor((tonumber(v.seconds) or 5) * 1000) - VOICE_LOOK_MS + VOICE_END_MARGIN_MS))
        if speaking[m.id] ~= cur then return end
        local st2 = vstate(h)
        if st2 and st2.status ~= "ended" then
            vstats.late = vstats.late + 1
            log("brendan: %s: %s %.1f s after it should have ended -- released", tag, vstateText(st2), VOICE_END_MARGIN_MS / 1000)
        end
        vrelease(h)
        speaking[m.id] = nil
    end)
end

local vsummary = { at = 0, text = "" }
local function voiceSummary()
    local t = nowMs()
    if t - vsummary.at < VOICE_SUMMARY_MS then return end
    vsummary.at = t
    local text = ("brendan: %d line(s) from the server with his voice: %d played, %d could not be played, %d too far off, "
        .. "%d decoder error(s), %d not ended in time, %d cut short by the next"):format(vstats.lines, vstats.played,
        vstats.failed, vstats.far, vstats.errors, vstats.late, vstats.cut)
    if vstats.lines > 0 and text ~= vsummary.text then
        vsummary.text = text
        log("%s", text)
    end
end

RegisterNetEvent("crystal_palace:brendan:say", function(s)
    if type(s) ~= "table" then return end
    local m = byId[tostring(s.machine or "")]
    if not m or type(s.text) ~= "string" then return end
    showBubble(m, s.text, tonumber(s.ms) or 7000)
    if s.voice ~= nil then
        local ok, err = pcall(speak, m, s.voice)
        if not ok then logOnce("speak", "brendan: playing his line failed: %s", tostring(err)) end
    end
end)

-- ------------------------------------------------------------------ E
local function onKey()
    if menu then return end
    local pos = myPos()
    if not pos then return end
    local m = nearest(pos, TALK)
    if m then openMenu(m) end
end

local keyState = "no RegisterKeyMapping"
if #MACHINES > 0 and type(RegisterKeyMapping) == "function" then
    local ok, res, why = pcall(RegisterKeyMapping, KEY_ID, "Brendan: talk to the vending machine", "E", onKey)
    keyState = (ok and res == true) and ("key " .. tostring(why or "E")) or ("refused: " .. tostring(ok and why or res))
end

CreateThread(function()
    if #MACHINES == 0 then
        log("brendan: no machines in the station list (%s): nothing to do", tostring(CrystalPalace.layout and CrystalPalace.layout.build))
        return
    end
    if not (type(Open77.webui) == "table" and Open77.webui.create) and not (type(WebUI) == "table" and WebUI.create) then
        pageWhy = "no WebUI in this client"
    end
    log("brendan: %s -- %d machines, anchors %s, %s, menu %s, voice %s", VERSION, #MACHINES, anchorsState, keyState,
        pageWhy and ("NOT shown: " .. pageWhy) or ("made within %.1f m of a machine"):format(NEAR_PAGE),
        snd() and (snd().available() and ("plays his lines at the machine through " .. snd().describe())
                                       or ("NOT played: " .. snd().describe()))
            or (type(Play3DSound) == "function" and "plays his lines at the machine (Play3DSound)"
                or "NOT played: no Play3DSound in this game (audio.play)"))
    while true do
        Wait(SCAN_MS)
        local t = nowMs()
        local pos = myPos()
        if pos then
            if menu then
                local dx, dy = pos.x - menu.machine.x, pos.y - menu.machine.y
                if math.sqrt(dx * dx + dy * dy) > LEAVE or math.abs(pos.z - menu.machine.z) > 3.0 then
                    closeMenu("walked away")
                elseif t - (menu.lastAct or menu.since) > IDLE_MS then
                    closeMenu(("nothing chosen for %d s"):format(math.floor(IDLE_MS / 1000)))
                end
                showPrompt(nil)
            else
                showPrompt((nearest(pos, TALK)))
            end
            -- r45: the page while one is near a machine, and no longer
            if menu or nearest(pos, page and FAR_PAGE or NEAR_PAGE) then
                usedMs = t
                if not page and not pageWhy then createPage() end
            elseif page and t - usedMs >= PAGE_IDLE_MS then
                dropPage(("nobody at a machine for %d s"):format(math.floor(PAGE_IDLE_MS / 1000)))
            end
        end
        for id, b in pairs(bubbles) do
            if t >= b.untilMs then
                anchorRemove(b.handle)
                bubbles[id] = nil
            end
        end
        voiceSummary()
    end
end)
