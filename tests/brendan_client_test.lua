-- crystal_palace client: Brendan's prompt, menu and speech bubbles (client/brendan.lua, r25). Run by run_tests.py after
-- harness.lua and shared/station.lua, with client/brendan.lua. The player's position, the anchors (the prompt and the
-- bubbles), the WebUI page and the E key are stand-ins; what the game asks the server is recorded.
-- BRENDAN_MODE = "nopage": a game without WebUI.
local L = CrystalPalace.layout
local me = { x = 0, y = 0, z = 0 }
local anchors = {}       -- handle -> { opts, live, updates }
local nAnchors = 0
local asks = {}          -- the server events: { name, payload }
local page = nil
local keyFn = nil

local function makePage()
    local pg = { handlers = {}, sent = {}, focus = {} }
    function pg.on(self, ev, fn) self.handlers[ev] = fn end
    function pg.send(self, ev, payload) self.sent[#self.sent + 1] = { ev = ev, payload = payload } return true end
    function pg.setFocus(self, a, b) self.focus[#self.focus + 1] = a return true end
    return pg
end

Open77 = {
    character = { position = function() return me.x, me.y, me.z end },
    anchors = {
        create = function(opts)
            nAnchors = nAnchors + 1
            local h = "a" .. nAnchors
            anchors[h] = { opts = opts, live = true, updates = 0 }
            return h
        end,
        update = function(h, patch)
            local a = anchors[h]
            if not a or not a.live then return false, "unknown" end
            a.updates = a.updates + 1
            if patch.presentation then a.opts.presentation = patch.presentation end
            return true
        end,
        remove = function(h) if anchors[h] then anchors[h].live = false end return true end,
    },
    webui = (BRENDAN_MODE ~= "nopage") and { create = function(opts) page = makePage() page.opts = opts return page end } or nil,
    time = { monotonic = function() return H.now / 1000 end },
}
function RegisterKeyMapping(id, desc, key, fn) keyFn = fn return true, key end
function TriggerServerEvent(name, payload) asks[#asks + 1] = { name = name, payload = payload } return true end

local T = {}
function T.run()
local results = {}
local function check(name, cond, detail)
    results[#results + 1] = { name = name, ok = cond and true or false, detail = detail }
end
local function live(filter)
    local out = {}
    for h, a in pairs(anchors) do if a.live and (not filter or filter(a)) then out[#out + 1] = a end end
    return out
end
local function prompts() return live(function(a) return a.opts.tag == "brendan-prompt" end) end
local function lastAsk() return asks[#asks] and asks[#asks].payload end
local function pageSent(ev)
    local out = {}
    for _, s in ipairs(page and page.sent or {}) do if s.ev == ev then out[#out + 1] = s.payload end end
    return out
end

local M = L.brendans or {}
local SKY
for _, m in ipairs(M) do if m.name == "sky deck vending" then SKY = m end end
local function stand(m, dx, dy) me.x, me.y, me.z = m.x + (dx or 0), m.y + (dy or 0), m.z end

stand(SKY, 30, 0)
H.run(H.now + 500)
if BRENDAN_MODE == "nopage" then
    check("r25 (no WebUI): the start line says the menu could not be made",
        H.find("brendan: 0%.18%.1 %-%- 16 machines, anchors available, key E, menu NOT made: no WebUI in this client") ~= nil)
    stand(SKY, 1.0, 0.5)
    H.run(H.now + 400)
    keyFn()
    H.run(H.now + 100)
    check("r25 (no WebUI): E still says hello (the line comes into the chat and the bubble)", lastAsk() and lastAsk().act == "hello")
    check("r25 (no WebUI): and the log says how to talk instead", H.find("brendan: no menu %(no WebUI in this client%): say it in the chat") ~= nil)
    check("r25 (no WebUI): no errors", (H.errors or 0) == 0, H.errors)
    return results
end
check("r25: the start line: 16 machines, the anchors, the E key, the menu made",
    H.find("brendan: 0%.18%.1 %-%- 16 machines, anchors available, key E, menu made") ~= nil)
check("r25: the page is a transparent full-screen layer (the menu draws itself)", page and page.opts.entry == "web/brendan.html"
    and page.opts.transparent == true and page.opts.layer == "menu")
-- 0. before the page says it is ready: E only says hello (a menu that may not draw never takes the keyboard)
stand(SKY, 1.0, 0.5)
H.run(H.now + 400)
keyFn()
H.run(H.now + 100)
check("r25: E before the page is ready: no menu, no keyboard taken, hello instead",
    #pageSent("open") == 0 and #page.focus == 0 and lastAsk() and lastAsk().act == "hello"
    and H.find("brendan: no menu %(the page has not said it is ready%)") ~= nil, page.focus)
asks = {}
stand(SKY, 30, 0)
H.run(H.now + 400)
page.handlers["ui:ready"]({})
check("r25: no prompt far from every machine", #prompts() == 0)

-- 1. walking up: the prompt over the machine; walking away: gone
stand(SKY, 2.0, 1.0)
H.run(H.now + 400)
local pr = prompts()
check("r25: within 3.2 m: the prompt (a native card: 'Talk to Brendan', E) 1.75 m over the machine",
    #pr == 1 and pr[1].opts.render == "card" and pr[1].opts.presentation.label == "Talk to Brendan" and pr[1].opts.presentation.key == "E"
    and math.abs(pr[1].opts.position.z - (SKY.z + 1.75)) < 1e-6, pr[1] and pr[1].opts)
stand(SKY, 6.0, 0.0)
H.run(H.now + 400)
check("r25: walking off: the prompt goes", #prompts() == 0)
keyFn()
H.run(H.now + 100)
check("r25: E away from every machine does nothing", #asks == 0, #asks)

-- 2. E at the machine: the menu
stand(SKY, 1.5, 0.0)
H.run(H.now + 400)
keyFn()
H.run(H.now + 100)
local op = pageSent("open")
check("r25: E: the menu opens with the place and the four drinks", #op == 1 and op[1].machine == SKY.id and op[1].place == "sky deck vending"
    and #op[1].drinks == 4 and op[1].drinks[4].id == "broseph", op[1])
check("r25: the menu takes the mouse and keyboard", page.focus[#page.focus] == true)
check("r25: the game tells the server (open) and says hello", #asks == 2 and asks[1].payload.act == "open" and asks[2].payload.act == "hello"
    and asks[2].payload.machine == SKY.id and asks[2].name == "crystal_palace:brendan:ask")
check("r25: with the menu open the prompt is down", #prompts() == 0)
keyFn()
H.run(H.now + 100)
check("r25: E again while it is open: nothing more", #asks == 2)

-- 3. the menu's buttons only ask the server
page.handlers["act"]({ act = "joke" })
page.handlers["act"]({ act = "drink" })
page.handlers["act"]({ act = "drink", drink = "nicola" })
page.handlers["act"]({ act = "say", text = "where is the casino?" })
page.handlers["act"]({ act = "chat" })
page.handlers["act"]({ act = "self-destruct" })
check("r25: joke, drink, drink nicola, say, chat each ask the server once; nonsense is dropped",
    #asks == 7 and asks[3].payload.act == "joke" and asks[4].payload.act == "drink" and asks[4].payload.drink == nil
    and asks[5].payload.drink == "nicola" and asks[6].payload.text == "where is the casino?" and asks[7].payload.act == "chat", #asks)

-- 4. his answers: the menu shows his line for its machine; the bubble over the machine for any
H.deliver("crystal_palace:brendan:reply", nil, { machine = SKY.id, text = "Here you go: Nicola!", act = "drink", given = "nicola" })
H.deliver("crystal_palace:brendan:reply", nil, { machine = "B01", text = "not this one", act = "joke" })
H.run(H.now + 100)
local ln = pageSent("line")
check("r25: his reply shows in the menu (only the open machine's)", #ln == 1 and ln[1].text == "Here you go: Nicola!", ln)
H.deliver("crystal_palace:brendan:say", nil, { machine = SKY.id, text = "One Nicola, ice cold.", ms = 5000 })
H.run(H.now + 100)
local bub = live(function(a) return a.opts.tag == "brendan-" .. SKY.id end)
check("r25: his line in a speech bubble (a native card) 2.85 m over the machine, seen within 30 m",
    #bub == 1 and bub[1].opts.presentation.label == "Brendan" and bub[1].opts.presentation.sublabel == "One Nicola, ice cold."
    and math.abs(bub[1].opts.position.z - (SKY.z + 2.85)) < 1e-6 and bub[1].opts.maxDistance == 30.0, bub[1] and bub[1].opts)
H.deliver("crystal_palace:brendan:say", nil, { machine = SKY.id, text = "And another thing!", ms = 5000 })
H.run(H.now + 100)
bub = live(function(a) return a.opts.tag == "brendan-" .. SKY.id end)
check("r25: his next line updates the same bubble (its whole presentation)", #bub == 1 and bub[1].updates == 1
    and bub[1].opts.presentation.sublabel == "And another thing!" and bub[1].opts.presentation.accent == "#FFC440")
H.run(H.now + 5300)
check("r25: the bubble goes after its time", #live(function(a) return a.opts.tag == "brendan-" .. SKY.id end) == 0)

-- 5. closing: Bye, Esc, walking away
page.handlers["act"]({ act = "bye" })
H.run(H.now + 100)
check("r25: Bye: says bye, the menu closes, the mouse and keyboard go back, the server is told",
    asks[#asks].payload.act == "close" and asks[#asks - 1].payload.act == "bye" and #pageSent("close") == 1
    and page.focus[#page.focus] == false and H.find("brendan: menu at " .. SKY.id .. " %(sky deck vending%) closed: said bye") ~= nil)
keyFn()
H.run(H.now + 100)
page.handlers["close"]({})
H.run(H.now + 100)
check("r25: Esc closes it", #pageSent("close") == 2 and H.find("closed: Esc") ~= nil)
keyFn()
H.run(H.now + 100)
stand(SKY, 8.0, 0.0)
H.run(H.now + 400)
check("r25: walking away closes it", #pageSent("close") == 3 and H.find("closed: walked away") ~= nil)

-- 6. never stuck: a menu left open with no choice gives the keyboard back
stand(SKY, 1.5, 0.0)
H.run(H.now + 400)
keyFn()
H.run(H.now + 100)
page.handlers["act"]({ act = "joke" })
H.run(H.now + 50000)
check("r25: a choice keeps the menu open", #pageSent("close") == 3)
H.run(H.now + 11000)
check("r25: 60 s with no choice: the menu closes and gives the mouse and keyboard back",
    #pageSent("close") == 4 and page.focus[#page.focus] == false and H.find("closed: nothing chosen for 60 s") ~= nil)
check("r25: no errors", (H.errors or 0) == 0, H.errors)
return results
end
return T
