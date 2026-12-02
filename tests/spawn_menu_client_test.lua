-- crystal_palace client: the spawn menu in the game (r36, 0.31.0: client/spawn.lua). Run by run_tests.py after
-- harness.lua and shared/station.lua, with client/spawn.lua. NativeUI (Open77.ui) is a stand-in document that records
-- what it is told; Open77.session says which other menu is on the screen; the server's offers and closes are delivered
-- as network events, and what the game sends back is recorded. SPAWN_CLIENT_MODE = 'noui': a game without NativeUI.
local MODE = SPAWN_CLIENT_MODE
local docs = {}
local out = {}           -- TriggerServerEvent: { name, payload, at }
local SESSION = { open = false, source = "none", overlayResource = nil }

Open77 = {
    session = {
        isMenuOpen = function() return SESSION.open end,
        menuState = function()
            return { open = SESSION.open, source = SESSION.source, overlayResource = SESSION.overlayResource, scenario = "" }
        end,
    },
}
if MODE ~= "noui" then
    Open77.ui = {
        create = function(o)
            local d = { opts = o, model = {}, sets = {}, visible = o.visible, focused = 0, blurred = 0, handlers = {},
                        modelHandlers = {} }
            function d:merge(_, t) for k, v in pairs(t) do self.model[k] = v end end
            function d:set(_, k, v) self.model[k] = v self.sets[#self.sets + 1] = { k = k, v = v } end
            function d:show() self.visible = true end
            function d:hide() self.visible = false end
            function d:focus() self.focused = self.focused + 1 return true end
            function d:blur() self.blurred = self.blurred + 1 end
            function d:on(kind, fn) self.handlers[kind] = fn end
            function d:onModel(ev, fn) self.modelHandlers[ev] = fn end
            function d:onEvent() end
            function d:scrollTo() end
            docs[#docs + 1] = d
            return d
        end,
    }
end
function TriggerServerEvent(name, payload) out[#out + 1] = { name = name, payload = payload, at = H.now } end

local T = {}
function T.run()
local results = {}
local function check(name, cond, detail)
    results[#results + 1] = { name = name, ok = cond and true or false, detail = detail }
end
local function sent(name, from)
    local t = {}
    for _, m in ipairs(out) do if m.name == name and (not from or m.at >= from) then t[#t + 1] = m end end
    return t
end
local function lastSent(name) local t = sent(name) return t[#t] end
local ROWS = {
    { id = "stay", group = "", label = "Stay here", detail = "Night City" },
    { id = "skyport", group = "THE CRYSTAL PALACE", label = "Sky Port", detail = "the NCX shuttle's cabin" },
    { id = "casino", group = "THE CRYSTAL PALACE", label = "Crystal Casino", detail = "the Galleria" },
    { id = "ncx", group = "NIGHT CITY", label = "NCX Spaceport", detail = "the terminal" },
    { id = "city_C05", group = "NCART STATIONS", label = "Japantown North", detail = "City Loop" },
}
local function offer(token) H.deliver("crystal_palace:spawn:offer", nil, { token = token, rows = ROWS, timeoutMs = 60000, quietMs = 2500 }) end
local function close(token, reason, place) H.deliver("crystal_palace:spawn:close", nil, { token = token, reason = reason, place = place }) end

H.run(H.now + 100)
if MODE == "noui" then
    check("r36 spawn client (no NativeUI): the start line says a pick cannot be made",
        H.find("spawn menu: 0%.31%.0: NO NativeUI %(a pick cannot be made: they stay%); other menus seen with Open77%.session") ~= nil)
    offer(7)
    H.run(H.now + 3500)
    local c = lastSent("crystal_palace:spawn:choose")
    check("r36 spawn client (no NativeUI): the game answers stay at once (the server does not wait holdMaxS for nothing)",
        c and c.payload.token == 7 and c.payload.id == "stay" and #sent("crystal_palace:spawn:opened") == 0 and
        H.find("spawn menu: no menu in this game %(no NativeUI %(Open77%.ui%) in this game%): staying where they are") ~= nil)
    check("r36 spawn client (no NativeUI): no Lua errors", (H.errors or 0) == 0, H.errors)
    return results
end
check("r36 spawn client: the start line", H.find("spawn menu: 0%.31%.0: the menu NativeUI; other menus seen with Open77%.session") ~= nil)

-- 1. an offer with a free screen: up after quietMs, said to the server, the rows grouped
local t0 = H.now
offer(1)
H.run(H.now + 2000)
check("r36 spawn client: not up before the screen has been free quietMs", #docs == 0 or not docs[1].visible)
H.run(H.now + 1000)
local d = docs[1]
check("r36 spawn client: up once the screen has been free 2.5 s: shown, focused, the server told (token)",
    d and d.visible and d.focused == 1 and lastSent("crystal_palace:spawn:opened") and lastSent("crystal_palace:spawn:opened").payload.token == 1)
local rows = d and d.model.rows or {}
check("r36 spawn client: the rows: a group's name on its first row only, stay first",
    #rows == 5 and rows[1].id == "stay" and rows[1].group == "" and rows[2].group == "THE CRYSTAL PALACE" and rows[3].group == ""
    and rows[4].group == "NIGHT CITY" and rows[5].group == "NCART STATIONS", rows[3] and rows[3].group)
check("r36 spawn client: the document: the menu layer, the keys and the click", d and d.opts.document == "ui/spawn.rml" and
    d.opts.layer == "menu" and d.handlers.keydown ~= nil and d.modelHandlers.pick ~= nil)
check("r36 spawn client: the countdown shows the server's time", d and d.model.left == "60 s", d and d.model.left)
H.run(H.now + 5000)
check("r36 spawn client: ... and counts down", d.model.left == "55 s" or d.model.left == "56 s", d.model.left)
-- the keys: down twice, up once, Enter: the second place
d.handlers.keydown({ key = "down" })
d.handlers.keydown({ key = "down" })
d.handlers.keydown({ key = "up" })
check("r36 spawn client: Up and Down move the selection", d.model.sel == 1, d.model.sel)
d.handlers.keydown({ key = "enter" })
local ch = lastSent("crystal_palace:spawn:choose")
check("r36 spawn client: Enter sends the selected place's id (and the token)", ch and ch.payload.id == "skyport" and ch.payload.token == 1,
    ch and ch.payload.id)
check("r36 spawn client: the panel says where they are going", d.model.busy == true and d.model.sub == "Taking you to Sky Port...", d.model.sub)
d.handlers.keydown({ key = "enter" })
check("r36 spawn client: one pick only", #sent("crystal_palace:spawn:choose") == 1)
close(1, "chosen", "Sky Port")
H.run(H.now + 200)
check("r36 spawn client: the server's close takes it down (blurred, hidden, logged)", not d.visible and d.blurred >= 1 and
    H.find("spawn menu: the menu is down %(the server: chosen, Sky Port%); it was up") ~= nil)

-- 2. another menu on the screen (a framework's name form): ours waits; then the screen free AFTER_MODAL_MS
SESSION.open, SESSION.source, SESSION.overlayResource = true, "overlay", "opx_infinity"
offer(2)
H.run(H.now + 20000)
check("r36 spawn client: while another resource's menu is up, ours waits (logged: which)", not d.visible and
    H.find("spawn menu: waiting: overlay of opx_infinity is on the screen") ~= nil)
SESSION.open, SESSION.source, SESSION.overlayResource = false, "none", nil
H.run(H.now + 4000)
check("r36 spawn client: after another menu, not up after quietMs alone", not d.visible)
H.run(H.now + 2500)
check("r36 spawn client: ... up once the screen has been free 6 s", d.visible and lastSent("crystal_palace:spawn:opened").payload.token == 2 and
    tostring(lastSent("crystal_palace:spawn:opened").payload.waited):find("after another menu") ~= nil)
-- the mouse: a click on the casino's row
d.modelHandlers.pick(2)
check("r36 spawn client: a click sends that row's id", lastSent("crystal_palace:spawn:choose").payload.id == "casino")
close(2, "chosen", "Crystal Casino")
H.run(H.now + 200)

-- 3. Esc: stay (the keydown, and the platform's pause key on a focused page)
offer(3)
H.run(H.now + 3000)
d.handlers.keydown({ key = "escape" })
local c3 = lastSent("crystal_palace:spawn:choose")
check("r36 spawn client: Esc stays where they are (flagged)", c3.payload.token == 3 and c3.payload.id == "stay" and c3.payload.esc == true)
close(3, "closed", "here")
H.run(H.now + 200)
offer(4)
H.run(H.now + 3000)
TriggerEvent("open77:pauseKey")
H.run(H.now + 100)
local c4 = lastSent("crystal_palace:spawn:choose")
check("r36 spawn client: the pause key (Esc swallowed by a focused page) stays too", c4.payload.token == 4 and c4.payload.id == "stay")
close(4, "closed")
H.run(H.now + 200)

-- 4. our own page counts as no other menu; the server's close of a stale token is ignored; a death closes it (server's word)
SESSION.open, SESSION.source, SESSION.overlayResource = true, "overlay", "crystal_palace"
offer(5)
H.run(H.now + 3000)
check("r36 spawn client: crystal_palace's own page on the screen does not hold the menu back", d.visible)
SESSION.open, SESSION.source, SESSION.overlayResource = false, "none", nil
close(4, "died")
H.run(H.now + 200)
check("r36 spawn client: a close for an older token is ignored", d.visible)
close(5, "died")
H.run(H.now + 200)
check("r36 spawn client: the server's close (a death) takes it down", not d.visible)

-- 5. a pick the server never answers: down by itself after 6 s
offer(6)
H.run(H.now + 3000)
d.handlers.keydown({ key = "enter" })
H.run(H.now + 6500)
check("r36 spawn client: a pick never answered: the menu comes down by itself", not d.visible and
    H.find("spawn menu: the menu is down %(the server did not answer the pick%)") ~= nil)
-- 6. a new offer replaces one still waiting for the screen
SESSION.open, SESSION.source, SESSION.overlayResource = true, "creator", nil
offer(8)
H.run(H.now + 1000)
offer(9)
SESSION.open = false
H.run(H.now + 7000)
check("r36 spawn client: a new offer replaces the one waiting (only the newest goes up)",
    lastSent("crystal_palace:spawn:opened").payload.token == 9 and #sent("crystal_palace:spawn:opened") == 7 and
    H.find("spawn menu: the menu is down %(a new offer came%) %-%- it never went up") ~= nil)
TriggerEvent("onClientResourceStop", "crystal_palace")
H.run(H.now + 200)
check("r36 spawn client: the resource stopping takes it down", not d.visible)
check("r36 spawn client: one document made for every offer", #docs == 1, #docs)
check("r36 spawn client: no Lua errors", (H.errors or 0) == 0, H.errors)
return results
end

return T
