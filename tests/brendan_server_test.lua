-- crystal_palace server: Brendan talks (server/brendan.lua, r25) and speaks (r26c). Run by run_tests.py after harness.lua,
-- shared/station.lua and shared/config.lua, with server/main.lua, server/brendan_lines.lua, server/brendan_voice.lua (not
-- in BRENDAN_SERVER_MODE "noclips") and server/brendan.lua. BRENDAN_SERVER_MODE "novoice": config brendan.voice = false.
-- Players are fake positions; the chat (Open77.chat.send / onMessage), the drink animations
-- (Open77.animations.sequence, which can refuse) and every event to the games are recorded.
local cfg = CrystalPalace.config
local L = CrystalPalace.layout
local P = {}             -- playerId -> { pos = {x,y,z}, bucket = n }
local names = {}
local notes = {}
local chats = {}         -- { to, author, text, color }
local seqs = {}          -- { pid, steps, opts }
local seqRefuse = {}     -- playerId -> reason the animation answers instead
local chatHandler = nil

local shipped = {}
for k, v in pairs(cfg.brendan or {}) do shipped[k] = v end
local MODE = BRENDAN_SERVER_MODE or "voice"
if MODE == "novoice" then cfg.brendan.voice = false end

Open77 = {
    ready = { isReady = function(id) return P[id] ~= nil end },
    players = {
        position = function(id)
            local p = P[id]
            if not p then return nil end
            return { x = p.pos.x, y = p.pos.y, z = p.pos.z, bucket = p.bucket }
        end,
        positions = function()
            local out = {}
            for id, p in pairs(P) do out[id] = { x = p.pos.x, y = p.pos.y, z = p.pos.z, bucket = p.bucket } end
            return out
        end,
        get = function(id)
            local p = P[id]
            if not p then return nil end
            return { id = id, position = { x = p.pos.x, y = p.pos.y, z = p.pos.z } }
        end,
        teleport = function() return nil, "not in this test" end,
    },
    routingBuckets = {
        getPlayer = function(id) return P[id] and P[id].bucket or nil end,
        setPlayer = function(id, b) if not P[id] then return false, "invalid_player" end P[id].bucket = b return true end,
    },
    notifications = { send = function(id, n) notes[id] = notes[id] or {} table.insert(notes[id], n.message) return 1 end },
    acl = { isAllowed = function() return false end },
    environment = { setTime = function() return nil, "environment_unavailable" end },
    chat = {
        send = function(id, msg)
            if type(id) ~= "number" then return false, "invalid_chat_target" end
            chats[#chats + 1] = { to = id, author = msg.author, text = msg.text, color = msg.color }
            return true
        end,
        onMessage = function(fn) chatHandler = fn return 7 end,
    },
    animations = {
        sequence = function(pid, steps, opts)
            seqs[#seqs + 1] = { pid = pid, steps = steps, opts = opts }
            if seqRefuse[pid] then return nil, seqRefuse[pid] end
            return { playbackId = "pb-" .. #seqs }
        end,
    },
}
function GetPlayerName(id) return names[id] end
function TriggerClientEvent(name, target, payload)
    table.insert(H.sent, { name = name, to = target, payload = payload, at = H.now })
    return true
end

local T = {}
function T.run()
local results = {}
local function check(name, cond, detail)
    results[#results + 1] = { name = name, ok = cond and true or false, detail = detail }
end
local function sentTo(name, pid, from)
    local out = {}
    for i = from or 1, #H.sent do
        local e = H.sent[i]
        if e.name == name and e.to == pid then out[#out + 1] = e end
    end
    return out
end
local function chatsTo(pid, from)
    local out = {}
    for i = from or 1, #chats do if chats[i].to == pid then out[#out + 1] = chats[i] end end
    return out
end
local function lastReply(pid)
    local r = sentTo("crystal_palace:brendan:reply", pid)
    return r[#r] and r[#r].payload or nil
end

-- the machines, from the station list
local M = L.brendans or {}
local byName = {}
for _, m in ipairs(M) do byName[m.name] = byName[m.name] or m end
local SKY = byName["sky deck vending"]
local GAL = byName["galleria vending"]
check("r25: the station list has 16 Brendan machines with ids B01..B16, each with its place and sector",
    #M == 16 and M[1].id == "B01" and M[16].id == "B16" and SKY ~= nil and GAL ~= nil and SKY.sector == "T1",
    { #M, SKY and SKY.id, SKY and SKY.sector })
-- the lines
local LN = CrystalPalace.brendanLines
local nlines, short, long, filled = 0, {}, {}, {}
for topic, list in pairs(LN) do
    nlines = nlines + #list
    for _, line in ipairs(list) do
        if #line > 180 then long[#long + 1] = topic .. ": " .. line end
        if line:find("{", 1, true) then filled[#filled + 1] = topic .. ": " .. line end
    end
end
for _, t in ipairs(CrystalPalace.brendanTopics) do      -- (a drink is answered by the drink's own lines)
    if t.topic ~= "drink" and (not LN[t.topic] or #LN[t.topic] < 5) then short[#short + 1] = t.topic end
end
for _, k in ipairs({ "drinkMenu", "drinkWait", "drinkFailed", "drinkUnknown" }) do
    if not LN[k] or #LN[k] < 3 then short[#short + 1] = k end
end
for _, d in ipairs(CrystalPalace.brendanDrinks) do      -- r26c: each drink's own lines (they name it)
    local list = LN["drinkGiven_" .. d.id]
    if not list or #list < 3 then short[#short + 1] = "drinkGiven_" .. d.id
    else for _, line in ipairs(list) do if not line:find(d.name, 1, true) then short[#short + 1] = "drinkGiven_" .. d.id .. " (no name)" end end end
end
check("r26c: his lines: 150 or more, every topic with 5 or more (the drinks' with 3 or more, each drink's naming it), none over "
    .. "180 bytes, none with a {gap} to fill (each is spoken as it is: no player name, no number)",
    nlines >= 150 and #short == 0 and #long == 0 and #filled == 0 and LN.drinkGiven == nil and LN.busy == nil,
    nlines .. " lines; short: " .. table.concat(short, ", ") .. "; long: " .. tostring(long[1]) .. "; filled: " .. tostring(filled[1]))
check("r26c: 12 or more jokes, 12 or more of his musings, 8 or more lines for what he does not catch",
    #LN.joke >= 12 and #LN.chat >= 12 and #LN.unknown >= 8, { #LN.joke, #LN.chat, #LN.unknown })
-- r26c: his voice -- every line has its clip
local VO = CrystalPalace.brendanVoice
local CL = VO and VO.lines or {}
local nclips, missingClip, badClip = 0, {}, {}
for topic, list in pairs(LN) do
    for i = 1, #list do
        local id = ("%s_%02d"):format(topic:lower(), i)
        local c = CL[id]
        if not c then missingClip[#missingClip + 1] = id
        else
            nclips = nclips + 1
            if c.file ~= "audio/brendan/" .. id .. ".mp3" or type(c.seconds) ~= "number" or c.seconds < 0.6 or c.seconds > 12
                or c.topic ~= topic or c.n ~= i or type(c.text) ~= "string" or #c.text ~= 10 then badClip[#badClip + 1] = id end
        end
    end
end
local extra = {}
for id in pairs(CL) do
    local topic, n = id:match("^(.+)_(%d%d)$")
    local found = false
    for t2, list in pairs(LN) do if t2:lower() == topic and list[tonumber(n)] then found = true end end
    if not found then extra[#extra + 1] = id end
end
if MODE == "noclips" then
    check("r26c (no voice file): no clips are loaded", VO == nil, VO)
else
    check("r26c: every line has its clip (audio/brendan/<topic>_<nn>.mp3, 0.6..12 s, the hash of its text), and no clip is "
        .. "left over", nclips == nlines and #missingClip == 0 and #badClip == 0 and #extra == 0 and VO.count == nlines,
        { nclips, nlines, missingClip[1], badClip[1], extra[1] })
end
local D = CrystalPalace.brendanDrinks
check("r25: four drinks: three cans (drink_walk) and a bottle of ale (bottle_walk, the game's beer bottle)",
    #D == 4 and D[1].item == "Items.crowd_soda_can_a" and D[1].sip == "drink_walk" and D[4].item == "Items.crowd_bottle_i_beer"
    and D[4].sip == "bottle_walk", { #D })
check("r25: the shipped settings: on, /brendan, /cp_brendan, the menu within 3.2 m, heard within 5 m, told within 14 m, "
    .. "one drink per 90 s, chat on",
    shipped.enabled == true and shipped.command == "brendan" and shipped.adminCommand == "cp_brendan" and shipped.talkRadius == 3.2
    and shipped.hearRadius == 5.0 and shipped.tellRadius == 14.0 and shipped.drinkCooldownMs == 90000 and shipped.chat == true
    and type(shipped.color) == "table" and #shipped.color == 3)
check("r26c: the shipped voice settings: on, played within 16 m of the machine, full within 2.5 m, volume 1, from 1.45 m up",
    shipped.voice == true and shipped.voiceRadius == 16.0 and shipped.voiceFull == 2.5 and shipped.voiceVolume == 1.0
    and shipped.voiceHeight == 1.45, { shipped.voice, shipped.voiceRadius, shipped.voiceFull })

-- what the player said, by topic
local topicOf = CrystalPalace.brendanTopicOf
local want = {
    { "tell me a joke", "joke" }, { "tell me a joke about beer", "joke" }, { "can I have a beer?", "drink" },
    { "Thanks for the drink!", "thanks" }, { "thanks, can I get another drink please", "drink" }, { "hi brendan", "greet" },
    { "where is the casino?", "palace" }, { "how are you", "howareyou" }, { "what's up", "howareyou" }, { "lol", "laugh" },
    { "you suck", "insult" }, { "you're awesome", "compliment" }, { "who are you", "whoareyou" }, { "bye!", "farewell" },
    { "I'm hungry", "food" }, { "when does the rocket launch", "orbital" }, { "look at the Earth", "space" },
    { "I miss Night City", "nightcity" }, { "how much does it cost", "money" }, { "blah blah", "unknown" },
}
local bad = {}
for _, w in ipairs(want) do
    local got = topicOf(w[1])
    if got ~= w[2] then bad[#bad + 1] = w[1] .. " -> " .. tostring(got) end
end
check("r25: what the player said finds its topic (jokes before drinks, thanks for a drink is thanks, his name alone is a hello)",
    #bad == 0, bad)

-- the start line is logged as the module loads, before any thread runs: on a busy server's start a thread's first
-- wake-up can come seconds late, and the deploy kit reads the line right after the start (a live server's deploy was
-- put back for it)
check("r25: the start line and the machines are logged as the module loads (no thread, no wait)",
    H.find("brendan: on %-%- 16 machines, ") ~= nil and H.find("brendan: machines: B01 ") ~= nil and H.now == 0, { H.now })
H.run(H.now + 1500)
check("r25: the start line: on, 16 machines, the lines, 4 drinks, the menu's reach, the chat listening",
    H.find("brendan: on %-%- 16 machines, %d+ lines in %d+ topics, 4 drinks %(one per 90 s%), the menu within 3%.2 m, chat "
        .. "listening %(heard within 5%.0 m, told within 14%.0 m%), bubbles within 30 m") ~= nil)
check("r25: the machines are listed in the log", H.find("brendan: machines: B01 ") ~= nil)
if MODE == "voice" then
    check("r26c: the start line says how many lines he speaks, in which voice, and where the games play them",
        H.find(("bubbles within 30 m; voice: %d of %d lines spoken %%(%s, %%d+%%.%%d min%%), played at the machine by each game "
            .. "within 16 m of the machine %%(full within 2%%.5 m%%)$"):format(nlines, nlines, (VO.voice:gsub("%p", "%%%0")))) ~= nil)
elseif MODE == "novoice" then
    check("r26c (config voice = false): the start line says the voice is off", H.find("bubbles within 30 m; voice OFF in the config") ~= nil)
else
    check("r26c (no voice file): the start line says there are no clips", H.find("bubbles within 30 m; voice: NO clips") ~= nil)
end
check("r25: the chat listener is registered", type(chatHandler) == "function")

-- players: 1 at the Sky Deck's machine, 2 next to it, 3 far across the deck, 6 in another bucket at the machine
local function at(m, dx, dy) return { x = m.x + (dx or 0), y = m.y + (dy or 0), z = m.z } end
names[1], names[2], names[3], names[4], names[5], names[6] = "Vee", "Jackie", "Judy", "Panam", "Kerry", "Ghost"
P[1] = { pos = at(SKY, 1.5, 0.5), bucket = 0 }
P[2] = { pos = at(SKY, 2.0, -1.0), bucket = 0 }
P[3] = { pos = at(SKY, 20.0, 0.0), bucket = 0 }
P[6] = { pos = at(SKY, 1.0, 1.0), bucket = 77 }

-- 1. the menu: open, hello
local s0, c0 = #H.sent, #chats
H.deliver("crystal_palace:brendan:ask", 1, { machine = SKY.id, act = "open" })
H.deliver("crystal_palace:brendan:ask", 1, { machine = SKY.id, act = "hello" })
H.run(H.now + 100)
check("r25: opening the menu is logged", H.find("brendan: player 1 opened " .. SKY.id .. "'s menu %(sky deck vending%)") ~= nil)
local r = lastReply(1)
check("r25: hello: a greeting comes back to the player's menu", r and r.act == "greet" and type(r.text) == "string" and #r.text > 10, r)
local b2, b3, b6 = sentTo("crystal_palace:brendan:say", 2, s0 + 1), sentTo("crystal_palace:brendan:say", 3, s0 + 1),
    sentTo("crystal_palace:brendan:say", 6, s0 + 1)
check("r25: the speech bubble goes to the games near the machine (30 m), not to another bucket's",
    #sentTo("crystal_palace:brendan:say", 1, s0 + 1) == 1 and #b2 == 1 and #b3 == 1 and #b6 == 0, { #b2, #b3, #b6 })
local c1, c2, c3, c6 = chatsTo(1, c0 + 1), chatsTo(2, c0 + 1), chatsTo(3, c0 + 1), chatsTo(6, c0 + 1)
check("r25: his line goes into the chat of the players within 14 m (author Brendan, his colour), not the far one's",
    #c1 == 1 and #c2 == 1 and #c3 == 0 and #c6 == 0 and c1[1].author == "Brendan" and c1[1].color[1] == 255, { #c1, #c2, #c3, #c6 })
check("r26c: the greeting is said as it is (no name to fill in, no braces)", not (r.text or ""):find("{", 1, true))
-- r26c: the voice in the bubble
local bubble = sentTo("crystal_palace:brendan:say", 1, s0 + 1)[1]
local bp = bubble and bubble.payload or {}
local gi = nil
for i, l in ipairs(LN.greet) do if l == bp.text then gi = i end end
local gid = gi and ("greet_%02d"):format(gi)
if MODE == "voice" then
    local c = gid and CL[gid]
    check("r26c: the bubble carries the line's clip -- its id (greet_<nn> of that very line), the file, its length -- at "
        .. "the machine's screen (1.45 m up), played within 16 m, full within 2.5 m",
        c ~= nil and type(bp.voice) == "table" and bp.voice.id == gid and bp.voice.file == c.file and bp.voice.seconds == c.seconds
        and bp.voice.hear == 16.0 and bp.voice.full == 2.5 and bp.voice.volume == 1.0 and bp.voice.at.x == SKY.x
        and bp.voice.at.y == SKY.y and math.abs(bp.voice.at.z - (SKY.z + 1.45)) < 1e-6, bp.voice)
    check("r26c: the bubble stays up while he speaks (7 s, or the line and 1.5 s more)",
        c ~= nil and bp.ms == math.max(7000, math.floor(c.seconds * 1000) + 1500), { bp.ms, c and c.seconds })
    check("r26c: every game near gets the same clip (player 2 beside him, player 3 20 m off: each game plays it or finds it "
        .. "too far)", b2[1] and b2[1].payload.voice and b2[1].payload.voice.id == gid and b3[1] and b3[1].payload.voice
        and b3[1].payload.voice.id == gid)
    check("r26c: the exchange is logged with its clip",
        H.find("brendan: " .. SKY.id .. " %(sky deck vending%) to player 1 %(menu, greet%): hello %-> \".-\" %[voice "
            .. tostring(gid) .. ", %d+%.%d s%]") ~= nil)
else
    check("r26c (" .. MODE .. "): the bubble carries no clip and stays 7 s, as before r26c", gi ~= nil and bp.voice == nil and bp.ms == 7000, bp)
    check("r26c (" .. MODE .. "): the exchange is logged as unspoken", H.find("to player 1 %(menu, greet%): hello %-> \".-\" %[no voice%]") ~= nil)
    if MODE == "noclips" then
        check("r26c (no voice file): a line without a clip is logged", H.find("brendan: line " .. tostring(gid)
            .. " has no clip in server/brendan_voice.lua: said in the bubble and the chat only") ~= nil)
    else
        check("r26c (config voice = false): nothing is logged about clips", H.find("has no clip in server/brendan_voice.lua") == nil)
    end
end

-- 2. jokes: never the same twice in a row
local jokes = {}
H.run(H.now + 1100)
for i = 1, 6 do
    H.deliver("crystal_palace:brendan:ask", 1, { machine = SKY.id, act = "joke" })
    H.run(H.now + 1100)
    local rr = lastReply(1)
    jokes[#jokes + 1] = rr and rr.text
end
local dupe = false
for i = 2, #jokes do if jokes[i] == jokes[i - 1] then dupe = true end end
local seen = {}
for _, j in ipairs(jokes) do seen[j] = true end
local distinct = 0
for _ in pairs(seen) do distinct = distinct + 1 end
check("r25: six jokes in a row: six different ones", not dupe and distinct == 6, table.concat(jokes, " | "))
check("r25: each answer is logged with the machine, the player and the topic",
    H.find("brendan: " .. SKY.id .. " %(sky deck vending%) to player 1 %(menu, joke%)") ~= nil)

-- 3. drinks: the menu's drink button shows the choices; a choice puts a can in the hand
local q0 = #seqs
H.deliver("crystal_palace:brendan:ask", 1, { machine = SKY.id, act = "drink" })
H.run(H.now + 300)
r = lastReply(1)
check("r25: 'a drink, please' without a choice: he offers the four (the menu shows them), nothing in the hand yet",
    r and r.act == "drinkMenu" and #seqs == q0, r)
H.deliver("crystal_palace:brendan:ask", 1, { machine = SKY.id, act = "drink", drink = "nicola" })
H.run(H.now + 300)
local sq = seqs[#seqs]
r = lastReply(1)
check("r25: a Nicola: one sequence for the player (hold, sip, hold, sip, hold, sip, hold), the can in every step, not looped",
    #seqs == q0 + 1 and sq.pid == 1 and #sq.steps == 7 and sq.steps[1].profile == "hold_item_walk" and sq.steps[2].profile == "drink_walk"
    and sq.steps[7].profile == "hold_item_walk" and sq.steps[2].item == "Items.crowd_soda_can_a" and sq.steps[4].item == sq.steps[1].item
    and sq.opts.loop == false, sq and sq.steps)
check("r25: every step lasts 1 s or more where it is timed (the platform's minimum)", (function()
    for _, st in ipairs(sq.steps) do if st.durationMs and st.durationMs < 1000 then return false end end return true end)())
check("r25: he says so (the drink's name in the line), and it is logged with the playback",
    r and r.act == "drink" and r.given == "nicola" and (r.text or ""):find("Nicola", 1, true) ~= nil
    and H.find("brendan: " .. SKY.id .. " %(sky deck vending%) handed player 1 a Nicola %(Items.crowd_soda_can_a; playback pb%-") ~= nil, r)
do
    local all1 = sentTo("crystal_palace:brendan:say", 1)
    local v = all1[#all1].payload.voice
    local ni = nil
    for i, l in ipairs(LN.drinkGiven_nicola) do if l == r.text then ni = i end end
    if MODE == "voice" then
        check("r26c: a Nicola is said in one of the Nicola's own lines, spoken with its clip (drinkgiven_nicola_<nn>)",
            ni ~= nil and v and v.id == ("drinkgiven_nicola_%02d"):format(ni) and v.file == "audio/brendan/" .. v.id .. ".mp3", { ni, v })
    else
        check("r26c (" .. MODE .. "): a Nicola is said in one of the Nicola's own lines, unspoken", ni ~= nil and v == nil, { ni, v })
    end
end
H.deliver("crystal_palace:brendan:ask", 1, { machine = SKY.id, act = "drink", drink = "broseph" })
H.run(H.now + 300)
r = lastReply(1)
check("r26c: another drink at once: not yet (the seconds to wait go to the menu; his spoken line names no number), no new "
    .. "animation", #seqs == q0 + 1 and r and r.act == "drink" and (r.wait or 0) > 80 and not (r.text or ""):find("%d"), r)
check("r25: the wait is logged", H.find("brendan: " .. SKY.id .. " %(sky deck vending%) to player 1: no Broseph Ale yet, %d+ s to wait") ~= nil)
H.run(H.now + 91000)
H.deliver("crystal_palace:brendan:ask", 1, { machine = SKY.id, act = "drink", drink = "broseph" })
H.run(H.now + 300)
sq = seqs[#seqs]
check("r25: 90 s later: a Broseph Ale, sipped from the bottle (bottle_walk), the game's beer bottle",
    #seqs == q0 + 2 and sq.steps[2].profile == "bottle_walk" and sq.steps[2].item == "Items.crowd_bottle_i_beer"
    and sq.steps[1].item == "Items.crowd_bottle_i_beer", sq and sq.steps[2])
H.deliver("crystal_palace:brendan:ask", 2, { machine = SKY.id, act = "drink", drink = "tequila" })
H.run(H.now + 300)
r = lastReply(2)
check("r25: a drink he does not stock: he names the four, nothing handed", r and r.act == "drinkMenu" and #seqs == q0 + 2, r)
-- a refused animation: logged with its reason, the player is told, no retry for 10 s
seqRefuse[2] = "animations_unavailable"
H.deliver("crystal_palace:brendan:ask", 2, { machine = SKY.id, act = "drink", drink = "spunky" })
H.run(H.now + 300)
r = lastReply(2)
check("r25: the game refuses the drink's animation: logged with the reason, he says his dispenser jammed",
    H.find("brendan: " .. SKY.id .. " %(sky deck vending%) could NOT hand player 2 a Spunky Monkey: animations_unavailable") ~= nil
    and r and r.failed == "animations_unavailable", r)
local n2 = #seqs
H.deliver("crystal_palace:brendan:ask", 2, { machine = SKY.id, act = "drink", drink = "spunky" })
H.run(H.now + 300)
check("r25: ... and does not try again at once", #seqs == n2)
seqRefuse[2] = nil
H.run(H.now + 11000)
H.deliver("crystal_palace:brendan:ask", 2, { machine = SKY.id, act = "drink", drink = "spunky" })
H.run(H.now + 300)
check("r25: ... 10 s later it does", #seqs == n2 + 1 and seqs[#seqs].pid == 2)

-- 4. say: the menu's box
H.deliver("crystal_palace:brendan:ask", 1, { machine = SKY.id, act = "say", text = "where is the hotel?" })
H.run(H.now + 300)
r = lastReply(1)
check("r25: the menu's box: 'where is the hotel?' gets a line about the palace", r and r.act == "palace", r)

-- 5. refusals: too far, no such machine, too many at once
H.deliver("crystal_palace:brendan:ask", 3, { machine = SKY.id, act = "joke" })
H.run(H.now + 300)
check("r25: a game asking from 20 m away: ignored and logged", lastReply(3) == nil
    and H.find("brendan: player 3 asked " .. SKY.id .. " from 20%.0 m") ~= nil)
H.deliver("crystal_palace:brendan:ask", 1, { machine = "B99", act = "joke" })
H.deliver("crystal_palace:brendan:ask", 1, "rubbish")
H.run(H.now + 300)
check("r25: an unknown machine or a malformed ask: nothing happens", (H.errors or 0) == 0)
local before = #sentTo("crystal_palace:brendan:reply", 2)
H.run(H.now + 2000)
for i = 1, 7 do H.deliver("crystal_palace:brendan:ask", 2, { machine = SKY.id, act = "joke" }) end
H.run(H.now + 200)
local after = #sentTo("crystal_palace:brendan:reply", 2)
check("r25: seven asks in one second from a game: four answered", after - before == 4, after - before)

-- 6. the chat
local function say(pid, text) chatHandler(pid, names[pid], text) H.run(H.now + 50) end
H.run(H.now + 100000)       -- everyone's conversation is over
P[2] = nil
P[4] = { pos = at(GAL, 1.0, 0.5), bucket = 0 }
local cc = #chats
say(4, "hello there")
local c4 = chatsTo(4, cc + 1)
check("r25: alone with Brendan, a hello in the chat gets his answer in the chat", #c4 == 1 and c4[1].author == "Brendan", c4)
H.run(H.now + 1500)
P[5] = { pos = at(GAL, -1.5, 0.0), bucket = 0 }
H.run(H.now + 100000)
cc = #chats
say(4, "nice weather today")
check("r25: two players chatting by him: he keeps out of it (not named, not talking with him)", #chatsTo(4, cc + 1) == 0)
say(5, "brendan, tell me a joke")
local c5 = chatsTo(5, cc + 1)
check("r25: ... until one names him: an answer (a joke), to both of them", #c5 == 1 and #chatsTo(4, cc + 1) == 1, c5)
H.run(H.now + 1500)
cc = #chats
say(5, "lol good one")
check("r25: talking with him, the next line needs no name", #chatsTo(5, cc + 1) == 1)
cc = #chats
say(5, "and another thing")
check("r25: at most one chat answer per player per 1.2 s", #chatsTo(5, cc + 1) == 0)
cc = #chats
say(5, "/brendan joke")
check("r25: a command is not chat", #chatsTo(5, cc + 1) == 0)
H.run(H.now + 1500)
P[3].pos = at(SKY, 7.0, 0.0)
cc = #chats
say(3, "brendan hello")
check("r25: farther than 5 m from every machine: he does not hear", #chatsTo(3, cc + 1) == 0)

-- 7. /brendan
H.run(H.now + 2000)
local nreply = #sentTo("crystal_palace:brendan:reply", 1)
H.command("brendan", 1, { "joke" })
H.run(H.now + 300)
r = lastReply(1)
check("r25: /brendan joke at a machine: a joke", #sentTo("crystal_palace:brendan:reply", 1) == nreply + 1 and r.act == "joke", r)
H.command("brendan", 3, { "joke" })
H.run(H.now + 300)
check("r25: /brendan away from every machine: told where to find one",
    notes[3] and (notes[3][#notes[3]] or ""):find("No Brendan within reach", 1, true) ~= nil, notes[3])
H.command("brendan", 1, { "drink", "nicola" })
H.run(H.now + 300)
check("r25: /brendan drink nicola: the can (when the 90 s are up)", seqs[#seqs].pid == 1 and seqs[#seqs].steps[2].profile == "drink_walk")

-- 8. a long name: the line still fits the bubble
names[1] = string.rep("Q", 120)
H.run(H.now + 2000)
H.deliver("crystal_palace:brendan:ask", 1, { machine = SKY.id, act = "hello" })
H.run(H.now + 300)
local all = sentTo("crystal_palace:brendan:say", 1)
local last = all[#all].payload.text
check("r26c: a very long player name: his line names no one, so nothing changes (and it fits the bubble)", #last <= 190
    and not last:find("QQQ", 1, true), #last)
check("r25: fill() keeps whole characters (UTF-8)", #CrystalPalace.brendanFill(string.rep("\u{00e9}", 150), {}) <= 190
    and utf8.len(CrystalPalace.brendanFill(string.rep("\u{00e9}", 150), {})) ~= nil)

-- 9. the operators' switch, the summary
H.command("cp_brendan", 0, { "off" })
H.run(H.now + 300)
local nr = #sentTo("crystal_palace:brendan:reply", 1)
H.deliver("crystal_palace:brendan:ask", 1, { machine = SKY.id, act = "joke" })
H.run(H.now + 300)
check("r25: /cp_brendan off: he says nothing", #sentTo("crystal_palace:brendan:reply", 1) == nr)
H.command("cp_brendan", 0, { "on" })
H.run(H.now + 1300)
H.deliver("crystal_palace:brendan:ask", 1, { machine = SKY.id, act = "joke" })
H.run(H.now + 300)
check("r25: /cp_brendan on: he talks again", #sentTo("crystal_palace:brendan:reply", 1) == nr + 1)
check("r25: the switch and the status are logged", H.find("brendan: turned off by the console") ~= nil
    and H.find("brendan: status: Brendan on: 16 machines, chat listening") ~= nil)
H.run(H.now + 61000)
check("r25: a summary line once a minute (r26c: the lines spoken and those without a clip)", H.find("brendan: last minute: %d+ menu "
    .. "asks, %d+ chat answers, %d+ commands, %d+ lines said %(%d+ spoken, %d+ without a clip%), %d+ drinks, %d+ refused drinks, "
    .. "%d+ refused asks") ~= nil)

-- 10. a player who leaves: forgotten (a new drink is fine at once)
source = 1
for _, fn in ipairs(H.handlers["playerDropped"] or {}) do fn() end
P[1] = nil
H.run(H.now + 1000)
check("r25: no errors in the server's tasks", (H.errors or 0) == 0, H.errors)
return results
end
return T
