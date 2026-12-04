-- crystal_palace client: r37.3 -- the benches' and stools' cards (client/seats.lua), the Food Hall's menus (client/food.lua)
-- and Orbital Air's desk, its booking menu, the launch and the arrival (client/flights.lua). Run by run_tests.py after
-- harness.lua and shared/station.lua, with the three scripts in the manifest's order. Stand-ins record the cards (anchors),
-- the WebUI pages (what they are sent, their focus; their buttons fired through the page's handlers), the scripted camera,
-- the effects, the local light, the fade and what is asked of the server. FLIGHTS_MODE "nocamera": no Open77.camera.
local L = CrystalPalace.layout
local player = { x = 0, y = 0, z = 0 }
local cards, nextCard = {}, 0
local keys, out, pages = {}, {}, {}
local cam = { created = 0, moves = 0, active = false, destroyed = 0, shakes = 0 }
local fx, lights, fades, rockets = {}, {}, 0, {}

Open77 = {
    character = { position = function() return player.x, player.y, player.z end },
    anchors = {
        create = function(o)
            nextCard = nextCard + 1
            local id = "card" .. nextCard
            cards[id] = { pos = o.position, pres = o.presentation, tag = o.tag }
            return id
        end,
        update = function(id) return true end,
        remove = function(id) cards[id] = nil return true end,
    },
    webui = {
        create = function(o)
            local pg = { opts = o, sent = {}, handlers = {}, focused = false }
            function pg:on(ev, fn) self.handlers[ev] = fn end
            function pg:send(ev, payload) self.sent[#self.sent + 1] = { ev = ev, payload = payload } return true end
            function pg:setFocus(on) self.focused = on return true end
            pages[o.entry] = pg
            return pg
        end,
    },
    vfx = { play = function(name, o) fx[#fx + 1] = { name = name, at = o.position, dur = o.duration } return tostring(#fx) end },
    props = {   -- r40: the launch's rocket (a .ent prop) kept apart from the lights
        create = function(o)
            if o.kind == "light" then lights[#lights + 1] = o return "light" .. #lights end
            rockets[#rockets + 1] = { opts = o, zs = {}, removed = false }
            return "rocket" .. #rockets
        end,
        setTransform = function(id, t)
            local r = rockets[tonumber(tostring(id):match("^rocket(%d+)$") or "")]
            if r then r.zs[#r.zs + 1] = t.position.z r.yaw = t.yaw end
            return true
        end,
        remove = function(id)
            local r = rockets[tonumber(tostring(id):match("^rocket(%d+)$") or "")]
            if r then r.removed = true end
            return true
        end,
    },
    screen = { transition = function() fades = fades + 1 return "fade" .. fades end },
}
if FLIGHTS_MODE ~= "nocamera" then
    Open77.camera = {
        create = function(o) cam.created = cam.created + 1 cam.last = o return "cam" .. cam.created end,
        activate = function() cam.active = true return true end,
        setTransform = function(id, t) cam.moves = cam.moves + 1 cam.pos = t.position return true end,
        lookAt = function(id, at) cam.aim = at return true end,
        deactivate = function() cam.active = false return true end,
        destroy = function() cam.destroyed = cam.destroyed + 1 return true end,
        shake = function() cam.shakes = cam.shakes + 1 return true end,
    }
end
CrystalPalace.frameMs = 16          -- the harness's Wait(0) does not move the clock: frames here are 16 ms
function RegisterKeyMapping(cmd, label, key, fn) keys[cmd] = { label = label, key = key, fn = fn } return true end
function TriggerServerEvent(name, payload) out[#out + 1] = { name = name, payload = payload, at = H.now } return true end

local function count(t) local n = 0 for _ in pairs(t) do n = n + 1 end return n end
local function cardTagged(tag) for _, c in pairs(cards) do if c.tag == tag then return c end end end
local function lastOut(name) for i = #out, 1, -1 do if out[i].name == name then return out[i].payload end end end
local function lastSent(pg, ev) for i = #pg.sent, 1, -1 do if pg.sent[i].ev == ev then return pg.sent[i].payload end end end

local T = {}
function T.run()
local results = {}
local function check(name, cond, detail) results[#results + 1] = { name = name, ok = cond and true or false, detail = detail } end
H.run(H.now + 500)

if FLIGHTS_MODE == "nocamera" then
    H.deliver("crystal_palace:flights:launch", nil, { n = 9, pad = { x = -3847.16, y = 383.57, z = 27.29 }, maxMs = 30000 })
    H.run(H.now + 500)
    local la = lastOut("crystal_palace:flights:launched")
    check("r37.3 flights client: a game without scripted cameras skips the launch's view: the server told at once",
        la and la.n == 9 and la.why == "no launch view" and H.find("flights: #9: no launch view here %(no scripted cameras%)") ~= nil, la)
    check("r37.3 flights client: no Lua errors", (H.errors or 0) == 0, H.errors)
    return results
end

check("r37.3 client: the start lines (seats: the places; food: the venues; flights: the desk asked for)",
    H.find("seats: 0%.36%.0: %d+ places %(benches and the Food Hall's stools; r37%.6: the Sky Studio's chairs") ~= nil and
    H.find("food: 0%.39%.0: 6 venues") ~= nil and lastOut("crystal_palace:flights:hello") ~= nil)

-- 1. a bench: its card; E asks the server
local b = L.benches.list[1]
local a = math.rad(b[4])
player.x, player.y, player.z = b[1] - math.sin(a) * 1.0, b[2] + math.cos(a) * 1.0, b[3]
H.run(H.now + 700)
local sc = cardTagged("palace-seat")
check("r37.3 seats client: by a bench a card shows on its nearer place (Sit, Bench, E)", sc and sc.pres.label == "Sit" and
    sc.pres.sublabel == "Bench" and sc.pres.key == "E", sc and sc.pres)
keys.cp_sit.fn()
H.run(H.now + 100)
local ask = lastOut("crystal_palace:seats:sit")
check("r37.3 seats client: E asks the server to sit (the card's place)", ask and type(ask.key) == "string" and ask.key:find("^bench:1:") ~= nil, ask)
H.deliver("crystal_palace:seats:state", nil, { seated = true, label = "a bench (seat 1)", kind = "bench" })
H.run(H.now + 900)
check("r37.3 seats client: seated: the card gone; E asks to stand up", cardTagged("palace-seat") == nil and
    (function() keys.cp_sit.fn() return true end)() and (lastOut("crystal_palace:seats:sit") or {}).stand == true)
H.deliver("crystal_palace:seats:state", nil, { seated = false, why = "E" })
H.run(H.now + 900)

-- r37.6: a chair of the Sky Studio: its card where the studio stands now (client/studio.lua says: up, down in its pit,
-- moving); none while it rides
local STU = L.studio
local chairsNow = { state = "up" }
CrystalPalace.studioChairs = function()
    local out = {}
    local off = chairsNow.state == "down" and -STU.drop or 0
    for i = 1, #STU.chairs do out[i] = { z = STU.floor + off, moving = chairsNow.state == "moving" } end
    return out
end
local c1 = STU.chairs[1]
local ca, sa = math.cos(math.rad(STU.yaw)), math.sin(math.rad(STU.yaw))
local cx, cy = STU.x + ca * c1[1] - sa * c1[2], STU.y + sa * c1[1] + ca * c1[2]
player.x, player.y, player.z = cx + 0.4, cy, STU.floor + 0.02
H.run(H.now + 700)
sc = cardTagged("palace-seat")
check("r37.6 seats client: in the Sky Studio by a chair, its card (Sit, The Sky Studio, E) at the chair, the studio up",
    sc and sc.pres.sublabel == "The Sky Studio" and math.abs(sc.pos.z - (STU.floor + 1.15)) < 1e-6, sc and { sc.pres, sc.pos })
chairsNow.state = "moving"
H.run(H.now + 700)
check("r37.6 seats client: ... while the studio rides, no card (nobody sits down)", cardTagged("palace-seat") == nil)
chairsNow.state = "down"
player.z = STU.floor - STU.drop + 0.02
H.run(H.now + 700)
sc = cardTagged("palace-seat")
check("r37.6 seats client: ... down in its pit by the chair, its card there (the pit's floor)", sc and
    math.abs(sc.pos.z - (STU.floor - STU.drop + 1.15)) < 1e-6, sc and sc.pos)
keys.cp_sit.fn()
H.run(H.now + 100)
ask = lastOut("crystal_palace:seats:sit")
check("r37.6 seats client: ... E asks the server to sit (that chair)", ask and ask.key == "studio:1", ask)
CrystalPalace.studioChairs = nil
H.run(H.now + 900)

-- 2. a Food Hall venue: its order point's card wins over its stools' (nearer); E: the menu; the page; buy; staff; close
local v = L.food.venues[2]                                     -- the Ramen Bar
player.x, player.y, player.z = v.x, v.y, v.z
H.run(H.now + 1200)
local fc = cardTagged("food-venue")
check("r37.3 food client: at the Ramen Bar's order point its card shows (the venue's name, Menu, E) and the stools' does not",
    fc and fc.pres.label == "Ramen Bar" and fc.pres.sublabel == "Menu" and cardTagged("palace-seat") == nil, { fc and fc.pres, count(cards) })
keys.cp_food.fn()
H.run(H.now + 100)
check("r37.3 food client: E asks the server for the venue's menu", (lastOut("crystal_palace:food:open") or {}).venue == "ramen")
H.deliver("crystal_palace:food:menu", nil, { venue = "ramen", name = "Ramen Bar", open = true, staff = true, balance = 120,
    items = { { id = "tonkotsu", label = "Tonkotsu Ramen", price = 55, stock = 12 } } })
H.run(H.now + 100)
local pg = pages["web/food.html"]
check("r37.3 food client: the menu page made (full screen, the menu layer), sent the menu once ready, the mouse given to it",
    pg and pg.opts.layer == "menu" and pg.focused == true, pg and pg.opts)
pg.handlers["ui:ready"]({})
H.run(H.now + 100)
check("r37.3 food client: the page is sent the menu (queued until it was ready)", (lastSent(pg, "food:menu") or {}).venue == "ramen")
pg.handlers["food:buy"]({ item = "tonkotsu" })
pg.handlers["food:staff"]({ op = "add", item = "tonkotsu", n = 10 })
H.run(H.now + 100)
check("r37.3 food client: Buy and the staff's buttons only ask the server (the venue, the dish, the change)",
    (lastOut("crystal_palace:food:buy") or {}).item == "tonkotsu" and (lastOut("crystal_palace:food:buy") or {}).venue == "ramen" and
    (lastOut("crystal_palace:food:staff") or {}).op == "add" and (lastOut("crystal_palace:food:staff") or {}).n == 10)
check("r39 food client: Buy without a choice (an old page) asks without an account (the server uses the player's last)",
    (lastOut("crystal_palace:food:buy") or {}).pay == nil)
H.run(H.now + 300)
pg.handlers["food:buy"]({ item = "gyoza", pay = "BANK" })
H.run(H.now + 100)
check("r39 food client: Buy with Bank chosen asks the server for the dish AND the account (pay = BANK); logged",
    (lastOut("crystal_palace:food:buy") or {}).item == "gyoza" and (lastOut("crystal_palace:food:buy") or {}).pay == "BANK" and
    H.find("food: asks to buy gyoza at ramen, paying with BANK") ~= nil, lastOut("crystal_palace:food:buy"))
H.deliver("crystal_palace:food:result", nil, { ok = true, text = "Tonkotsu Ramen -- enjoy!" })
H.run(H.now + 100)
check("r37.3 food client: the server's answer goes to the page", (lastSent(pg, "food:result") or {}).text == "Tonkotsu Ramen -- enjoy!")
player.x = v.x + 9
H.run(H.now + 700)
check("r37.3 food client: walking away closes the menu (the mouse given back)", pg.focused == false and lastSent(pg, "food:hide") ~= nil
    and H.find("food: the ramen menu closed %(walked away%)") ~= nil)

-- 3. Orbital Air's desk: the server says where; the card; E; the menu; book; the scan; the launch; the arrival
local D = { name = "Orbital Air -- flights to the Crystal Palace", x = -3564.84, y = 384.03, z = 32.87, heading = 94.4 }
H.deliver("crystal_palace:flights:desk", nil, D)
player.x, player.y, player.z = D.x - 1.0, D.y, D.z
H.run(H.now + 700)
local oc = cardTagged("orbital-air")
check("r37.3 flights client: at the desk the card (Orbital Air, Fly to the Crystal Palace, E)", oc and oc.pres.label == "Orbital Air"
    and oc.pres.key == "E", oc and oc.pres)
keys.cp_flights.fn()
H.run(H.now + 100)
check("r37.3 flights client: E asks for the booking menu", lastOut("crystal_palace:flights:open") ~= nil)
H.deliver("crystal_palace:flights:menu", nil, { classes = { { id = "economy", label = "Economy", price = 250 } }, balance = 900, wait = 0 })
H.run(H.now + 100)
local fp = pages["web/flights.html"]
fp.handlers["ui:ready"]({})
fp.handlers["flights:book"]({ class = "economy", pay = "EDDIES" })
H.run(H.now + 100)
check("r37.3 flights client: the booking page shown (focused), Book asks the server for the class (r39: and the account)",
    fp.focused == true and (lastSent(fp, "flights:menu") or {}).balance == 900 and (lastOut("crystal_palace:flights:book") or {}).class == "economy"
    and (lastOut("crystal_palace:flights:book") or {}).pay == "EDDIES" and H.find("flights: books economy, paying with EDDIES") ~= nil)
H.deliver("crystal_palace:flights:result", nil, { ok = true, stage = "scan", n = 5, ms = 3000, class = "Economy" })
H.run(H.now + 100)
check("r37.3 flights client: paid: the page shows the hand scan (its length, the class)", (lastSent(fp, "flights:scan") or {}).ms == 3000)
local pad = { x = -3847.16, y = 383.57, z = 27.29 }
-- r40: what the server sends from config.flights (the server's test checks it is config's)
local RK = { model = "ep1\\vehicles\\special\\orbital_air_rocket_basic_01.ent", appearance = "orbital_air_rocket_default",
             x = -3831.6, y = 381.2, z = 40.99, yaw = 0.0 }
local VW = { x = -3880.0, y = 110.0, z = 75.0, fov = 45 }
H.deliver("crystal_palace:flights:launch", nil, { n = 5, pad = pad, maxMs = 35000, rocket = RK, view = VW })
H.run(H.now + 3500)
local r1 = rockets[1]
check("r40 flights client: the launch: black a moment (a fade), Orbital Air's rocket made on the mount (this game's prop, its "
    .. "appearance, no collision), the camera south of it on the rocket's middle", fades == 1 and r1 ~= nil and
    r1.opts.model == "ep1\\vehicles\\special\\orbital_air_rocket_basic_01.ent" and r1.opts.appearance == "orbital_air_rocket_default"
    and r1.opts.collision == false and r1.opts.position.x == RK.x and r1.opts.position.z == RK.z and cam.created == 1 and
    cam.last.position.x == VW.x and cam.last.position.y == VW.y and math.abs(cam.last.lookAt.z - (RK.z + 88)) < 1e-6 and
    cam.last.fov == VW.fov and H.find("flights: the rocket on the mount at %-3831%.6 381%.2 41%.0") ~= nil, r1 and r1.opts)
H.run(H.now + 3000)
check("r40 flights client: on the mount while the thrust builds (fire under it, the mount's clouds, a light, the camera shaking): "
    .. "not lifted yet", fp.focused == false and cam.active == true and cam.shakes == 1 and #fx > 15 and #lights == 1 and
    #r1.zs > 50 and r1.zs[#r1.zs] == RK.z and H.find("flights: #5: the launch from %-3831%.6 381%.2 41%.0 %(Orbital Air's rocket") ~= nil,
    { #fx, #r1.zs, r1.zs[#r1.zs] })
H.run(H.now + 9000)
local z9 = r1.zs[#r1.zs]
check("r40 flights client: lift-off: the rocket climbs, faster and faster, the camera following it up (on its middle, zooming in)",
    z9 > RK.z + 150 and z9 > r1.zs[#r1.zs - 30] and cam.aim and math.abs(cam.aim.z - (z9 + 88)) < 1e-6 and cam.moves > 300,
    { z9, cam.aim })
H.run(H.now + 7000)
local la = lastOut("crystal_palace:flights:launched")
check("r40 flights client: the launch over (18 s, a fade at its end): the rocket out of sight (over 1 km up) and taken away, the "
    .. "camera given back, the server told", la and la.n == 5 and la.why == "watched" and cam.active == false and cam.destroyed == 1 and
    fades >= 2 and r1.zs[#r1.zs] > RK.z + 1000 and r1.removed == true and #rockets == 1 and
    H.find("flights: #5: the launch over %(%d+ effects, 0 refused%)") ~= nil and H.find("flights: the rocket taken away %(the launch is over%)") ~= nil,
    { la, r1.zs[#r1.zs], r1.removed })
local fx0 = #fx
H.deliver("crystal_palace:flights:arrived", nil, { n = 5, ok = true, dock = 1, seat = "4B",
    cabin = { x = -14986.1, y = 10439.7, z = 15416.0, heading = 90 }, axis = L.axis })
H.run(H.now + 3000)
check("r37.3 flights client: aboard: the shuttle at its dock from outside (the camera out from the palace, looking at the cabin)",
    cam.active == true and cam.created == 2 and cam.aim and math.abs(cam.aim.x - (-14986.1)) < 1e-6, cam.aim)
H.run(H.now + 6000)
check("r37.3 flights client: then the view given back (the player in their seat)", cam.active == false and cam.destroyed == 2 and
    H.find("flights: the camera given back %(the arrival shown%)") ~= nil)
-- r40: an older server's launch (the pad only): the fire and the smoke, no rocket
H.deliver("crystal_palace:flights:launch", nil, { n = 6, pad = pad, maxMs = 30000 })
H.run(H.now + 19500)
local la6 = lastOut("crystal_palace:flights:launched")
check("r40 flights client: a launch without a rocket (an older server): the fire and the smoke from the pad, no prop made",
    la6 and la6.n == 6 and la6.why == "watched" and #rockets == 1 and cam.destroyed == 3 and
    H.find("flights: #6: the launch from %-3847%.2 383%.6 27%.3 %(no rocket here") ~= nil, la6)
H.command("cp_flights_client", nil, {})
H.command("cp_food_client", nil, {})
H.command("cp_seats_client", nil, {})
H.run(H.now + 100)
check("r37.3 client: /cp_flights_client, /cp_food_client, /cp_seats_client print the state",
    H.find("flights: 0%.40%.0: desk known") ~= nil and H.find("food: 0%.39%.0: 6 venues") ~= nil and H.find("seats: 0%.36%.0: %d+ places; seated false") ~= nil)
check("r37.3 client: no Lua errors", (H.errors or 0) == 0, H.errors)
return results
end

return T
