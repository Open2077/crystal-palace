-- Crystal Palace (server): Brendan talks (r25, 0.17.0) -- and speaks (r26c, 0.18.2).
--
-- r26c (the owner: "breden is supposed to speak i cant hear him he is only responding in text ... he needs to be as
-- similar to base game bredan as possible"): every line is spoken. Each line has its clip (server/brendan_voice.lua,
-- generated with the clips: <topic>_<nn> -> audio/brendan/<id>.mp3, its length, the hash of the text it was spoken
-- from), and every speech bubble carries it: each game near the machine plays it at the machine (client/brendan.lua),
-- so everyone there hears him, and the bubble stays up while he speaks. The lines are rewritten in the manner of the
-- game's own Brendan (polite, earnest, curious, a drink first) and say no player name and no number: the voice is made
-- once, ahead: a stock natural voice (one of Microsoft Edge's, recorded by the owner on his PC: Windows' own voices sounded
-- robotic to him), cleaned and levelled -- it imitates no one; the game's own Brendan voice cannot be used (the game's
-- recorded audio: not ours to copy, and Open77 cannot play the game's dialogue lines).
--
-- The palace's Brendan vending machines (CrystalPalace.layout.brendans, 16 of them) answer the players near them:
--   * the menu: a player who walks up and presses E (client/brendan.lua) gets his menu -- a joke, a free drink, a chat,
--     or a line typed in its box -- and every choice comes here (crystal_palace:brendan:ask);
--   * the chat: a line said in the chat next to him (within hearRadius) gets an answer when it names Brendan, when the
--     speaker is alone with him, or while the speaker is talking with him (the menu open, or an answer in the last
--     talkingMs);
--   * /brendan [joke | drink [name] | chat | <anything>] talks to the nearest one.
-- His lines are server/brendan_lines.lua's (written for the palace), picked by what the player said (topics, first
-- match), never the same one twice in a row for a player in a topic. Every answer goes into the chat of the players
-- near him (tellRadius, same routing bucket, the "Brendan" author) and into the speech bubble over the machine in every
-- game near (bubbleRadius). A drink is a can or a bottle in the player's hand with the drinking pose
-- (Open77.animations.sequence: the item is the animation's own, gone when it ends), one per drinkCooldownMs per player;
-- a refused animation is logged with the game's reason and the player is told.
-- Everything is logged as "[crystal_palace] brendan: ...": the start line (with the voice: how many lines have their
-- clip), every exchange (who, which machine, the topic, the answer's start, the clip it is spoken with), every drink and
-- refusal with its reason, a line without a clip (once a minute), a summary every logEveryMs when anything happened.
local cfg = CrystalPalace.config
local bcfg = cfg.brendan or {}
local log, notify, fmtPos = CrystalPalace.log, CrystalPalace.notify, CrystalPalace.fmtPos

local LINES = CrystalPalace.brendanLines or {}
local DRINKS = CrystalPalace.brendanDrinks or {}
local TOPICS = CrystalPalace.brendanTopics or {}
local MACHINES = (CrystalPalace.layout and CrystalPalace.layout.brendans) or {}

local enabled = bcfg.enabled ~= false
local TALK = tonumber(bcfg.talkRadius) or 3.2
local HEAR = tonumber(bcfg.hearRadius) or 5.0
local TELL = tonumber(bcfg.tellRadius) or 14.0
local BUBBLE = tonumber(bcfg.bubbleRadius) or 30.0
local BUBBLE_MS = tonumber(bcfg.bubbleMs) or 7000
local GAP_MS = tonumber(bcfg.replyGapMs) or 1200
local DRINK_MS = tonumber(bcfg.drinkCooldownMs) or 90000
local TALKING_MS = tonumber(bcfg.talkingMs) or 90000
local LOG_EVERY_MS = tonumber(bcfg.logEveryMs) or 60000
local ASKS_PER_SECOND = tonumber(bcfg.asksPerSecond) or 4
local CHAT = bcfg.chat ~= false
local AUTHOR = bcfg.author or "Brendan"
local COLOR = bcfg.color or { 255, 196, 64 }
local MAX_BYTES = 190
-- r26c: his voice
local VOICE = CrystalPalace.brendanVoice or {}
local CLIPS = type(VOICE.lines) == "table" and VOICE.lines or {}
local VOICE_ON = bcfg.voice ~= false
local VOICE_HEAR = tonumber(bcfg.voiceRadius) or 16.0     -- the games this close to the machine play his line ...
local VOICE_FULL = tonumber(bcfg.voiceFull) or 2.5        -- ... at full volume this close, fading to silence at voiceRadius
local VOICE_VOLUME = tonumber(bcfg.voiceVolume) or 1.0
local VOICE_Z = tonumber(bcfg.voiceHeight) or 1.45        -- from his screen, over the machine's foot
local BUBBLE_AFTER_MS = 1500                              -- the bubble stays this long after he stops speaking

local byId = {}
for _, m in ipairs(MACHINES) do byId[m.id] = m end
local drinkById = {}
for _, d in ipairs(DRINKS) do drinkById[d.id] = d end

local stats = { asks = 0, chats = 0, commands = 0, said = 0, drinks = 0, drinkRefused = 0, refused = 0, voiced = 0, unvoiced = 0 }
local reasons = {}
local bags = {}        -- playerId -> topic -> { order, i }
local lastAt = {}      -- playerId -> GetGameTimer() of the last answer to them
local drinkAt = {}     -- playerId -> GetGameTimer() of their last drink
local talkingTo = {}   -- playerId -> { id = machine id, at = GetGameTimer() }
local askTimes = {}    -- playerId -> GetGameTimer() of their recent asks

local function nowMs() return math.floor(tonumber(GetGameTimer()) or 0) end

local function count(t) local n = 0 for _ in pairs(t) do n = n + 1 end return n end

local function why(what, reason)
    local k = what .. ": " .. tostring(reason)
    reasons[k] = (reasons[k] or 0) + 1
end

local function short(text, n)
    text = tostring(text or "")
    n = n or 60
    if #text <= n then return text end
    return text:sub(1, n - 3) .. "..."
end

--- The game's line, its {name}, {drink}, {place}, {wait} filled, cut to the bubble's size on a whole character.
local function fill(line, vars)
    local s = tostring(line or ""):gsub("{(%a+)}", function(k)
        local v = vars and vars[k]
        return v ~= nil and tostring(v) or ""
    end)
    if #s > MAX_BYTES then
        local cut = MAX_BYTES - 3
        while cut > 1 and s:byte(cut + 1) and s:byte(cut + 1) >= 0x80 and s:byte(cut + 1) < 0xC0 do cut = cut - 1 end
        s = s:sub(1, cut) .. "..."
    end
    return s
end
CrystalPalace.brendanFill = fill       -- for the tests

--- A line of `topic` for player `pid`, never the same twice in a row (a shuffled bag per player and topic); also its
--- place in the topic and the topic it came from (a topic with no lines answers with "unknown"'s): the clip's id.
local function pick(pid, topic)
    local list = LINES[topic]
    if type(list) ~= "table" or #list == 0 then list, topic = LINES.unknown or { "..." }, "unknown" end
    bags[pid] = bags[pid] or {}
    local bag = bags[pid][topic]
    if not bag or bag.i > #bag.order then
        local last = bag and bag.order[#bag.order]
        local order = {}
        for i = 1, #list do order[i] = i end
        for i = #order, 2, -1 do
            local j = math.random(i)
            order[i], order[j] = order[j], order[i]
        end
        if last and #order > 1 and order[1] == last then order[1], order[#order] = order[#order], order[1] end
        bag = { order = order, i = 1 }
        bags[pid][topic] = bag
    end
    local n = bag.order[bag.i]
    bag.i = bag.i + 1
    return list[n], n, topic
end
CrystalPalace.brendanPick = pick

local unvoicedNote = {}
--- The clip line n of `topic` is spoken with: { id, file, seconds }, or nil (logged once a minute per line).
local function voiceOf(topic, n)
    if not VOICE_ON or not topic or not n then return nil end
    local id = ("%s_%02d"):format(tostring(topic):lower(), tonumber(n) or 0)
    local c = CLIPS[id]
    if type(c) ~= "table" or type(c.file) ~= "string" then
        stats.unvoiced = stats.unvoiced + 1
        local t = nowMs()
        if not unvoicedNote[id] or t - unvoicedNote[id] >= 60000 then
            unvoicedNote[id] = t
            log("brendan: line %s has no clip in server/brendan_voice.lua: said in the bubble and the chat only", id)
        end
        return nil
    end
    return { id = id, file = c.file, seconds = tonumber(c.seconds) or 0 }
end
CrystalPalace.brendanVoiceOf = voiceOf

--- The line of `topic` for pid, filled, with its clip: text, voice
local function lineFor(pid, topic, vars)
    local text, n, from = pick(pid, topic)
    return fill(text, vars), voiceOf(from, n)
end

local function vtag(v)
    return v and (" [voice %s, %.1f s]"):format(v.id, v.seconds) or " [no voice]"
end

--- The text as words: lower case, letters, digits and apostrophes, one space between, a space at both ends.
local function words(text)
    local s = tostring(text or ""):lower():gsub("[^%w']+", " "):gsub("%s+", " ")
    return " " .. s:gsub("^ ", ""):gsub(" $", "") .. " "
end

local function has(w, phrase)
    return w:find(" " .. phrase .. " ", 1, true) ~= nil
end

--- The drink a text names (by its words), or nil.
local function drinkIn(w)
    for _, d in ipairs(DRINKS) do
        for _, k in ipairs(d.words or {}) do
            if has(w, k) then return d end
        end
    end
    return nil
end

local REQUEST = { "can", "could", "get", "give", "want", "have", "another", "please", "need", "grab", "gimme", "one" }

--- The topic of what the player said: the first topic whose word or phrase it contains, else "unknown".
local function topicOf(text)
    local w = words(text)
    local found = nil
    for _, t in ipairs(TOPICS) do
        for _, k in ipairs(t.words or {}) do
            if has(w, k) then found = t.topic break end
        end
        if found then break end
    end
    -- "thanks for the drink" thanks him; "thanks, can I have another" asks for one
    if found == "drink" then
        local thanked = false
        for _, t in ipairs(TOPICS) do
            if t.topic == "thanks" then
                for _, k in ipairs(t.words or {}) do if has(w, k) then thanked = true break end end
            end
        end
        if thanked then
            local asking = tostring(text or ""):find("?", 1, true) ~= nil
            for _, k in ipairs(REQUEST) do if has(w, k) then asking = true break end end
            if not asking then found = "thanks" end
        end
    end
    return found or "unknown", w
end
CrystalPalace.brendanTopicOf = topicOf

local function playerName(pid)
    local ok, n = pcall(GetPlayerName, pid)
    n = ok and n or nil
    if type(n) ~= "string" or n == "" then n = "choom" end
    return n
end

local function posOf(pid)
    local ok, p = pcall(Open77.players.position, pid)
    if ok and type(p) == "table" and type(p.x) == "number" then return p end
    return nil
end

local function dist(a, b)
    local dx, dy = a.x - b.x, a.y - b.y
    return math.sqrt(dx * dx + dy * dy), math.abs((a.z or 0) - (b.z or 0))
end

--- The nearest machine within `radius` of pos (and within 2.5 m in height), and how far.
local function nearest(pos, radius)
    local best, bd = nil, nil
    for _, m in ipairs(MACHINES) do
        local d, dz = dist(pos, m)
        if d <= radius and dz <= 2.5 and (not bd or d < bd) then best, bd = m, d end
    end
    return best, bd
end
CrystalPalace.brendanNearest = nearest

--- Every player within `radius` of the machine, in `bucket` when it is known: { [pid] = pos }.
local function near(m, radius, bucket)
    local out = {}
    local ok, all = pcall(Open77.players.positions)
    for id, p in pairs((ok and type(all) == "table") and all or {}) do
        local pid = tonumber(id)
        if pid and type(p) == "table" and type(p.x) == "number" then
            local d, dz = dist(p, m)
            if d <= radius and dz <= 6.0 and (bucket == nil or p.bucket == nil or tonumber(p.bucket) == tonumber(bucket)) then
                out[pid] = p
            end
        end
    end
    return out
end

--- He says `text` at machine m: a bubble in the games near, a chat line to the players near, a reply to `to`'s menu.
--- r26c: with `voice` (voiceOf's { id, file, seconds }) each of those games plays the line at the machine too, and the
--- bubble stays up while he speaks.
local function say(m, text, to, bucket, extra, voice)
    stats.said = stats.said + 1
    local bubbleTo = near(m, BUBBLE, bucket)
    if to then bubbleTo[to] = bubbleTo[to] or true end
    local ms = BUBBLE_MS
    local payload = { machine = m.id, text = text, ms = ms, to = to }
    if voice then
        stats.voiced = stats.voiced + 1
        payload.ms = math.max(BUBBLE_MS, math.floor(voice.seconds * 1000) + BUBBLE_AFTER_MS)
        payload.voice = { id = voice.id, file = voice.file, seconds = voice.seconds, volume = VOICE_VOLUME,
                          full = VOICE_FULL, hear = VOICE_HEAR, at = { x = m.x, y = m.y, z = m.z + VOICE_Z } }
    end
    local sent, failed = 0, 0
    for pid in pairs(bubbleTo) do
        local ok, res = pcall(TriggerClientEvent, "crystal_palace:brendan:say", pid, payload)
        if ok and res ~= false then sent = sent + 1 else failed = failed + 1 end
    end
    local told = 0
    if CHAT then
        local tellTo = near(m, TELL, bucket)
        if to then tellTo[to] = tellTo[to] or true end
        for pid in pairs(tellTo) do
            local ok, res, reason = pcall(Open77.chat.send, pid, { author = AUTHOR, text = text, color = COLOR })
            if ok and res ~= false then told = told + 1 else why("chat.send", ok and reason or res) end
        end
    end
    if to then
        local reply = { machine = m.id, text = text }
        for k, v in pairs(extra or {}) do reply[k] = v end
        pcall(TriggerClientEvent, "crystal_palace:brendan:reply", to, reply)
    end
    if failed > 0 then why("bubble", failed .. " send(s) failed") end
    return sent, told
end

--- A drink in the player's hand: can or bottle, sipped three times over ~20 s (the item goes with the animation).
local function giveDrink(pid, m, d, bucket, via)
    local t = nowMs()
    local name = playerName(pid)
    if drinkAt[pid] and t - drinkAt[pid] < DRINK_MS then
        local wait = math.ceil((DRINK_MS - (t - drinkAt[pid])) / 1000)
        local text, voice = lineFor(pid, "drinkWait", { name = name, wait = wait, place = m.name })
        log("brendan: %s (%s) to player %d: no %s yet, %d s to wait (%s)%s", m.id, m.name, pid, d.name, wait, via, vtag(voice))
        say(m, text, pid, bucket, { act = "drink", wait = wait }, voice)
        return false, "cooldown"
    end
    local steps = {
        { profile = "hold_item_walk", durationMs = 2000, item = d.item },
        { profile = d.sip, item = d.item },
        { profile = "hold_item_walk", durationMs = 4000, item = d.item },
        { profile = d.sip, item = d.item },
        { profile = "hold_item_walk", durationMs = 4000, item = d.item },
        { profile = d.sip, item = d.item },
        { profile = "hold_item_walk", durationMs = 3000, item = d.item },
    }
    local A = Open77.animations
    local ok, action, reason
    if type(A) == "table" and type(A.sequence) == "function" then
        ok, action, reason = pcall(A.sequence, pid, steps, { loop = false })
        if not ok then reason, action = action, nil end
    else
        reason = "no Open77.animations.sequence in this server"
    end
    if not action then
        stats.drinkRefused = stats.drinkRefused + 1
        why("drink", reason)
        drinkAt[pid] = t - DRINK_MS + 10000       -- a refusal would only repeat: not again for 10 s
        local text, voice = lineFor(pid, "drinkFailed", { name = name, drink = d.name, place = m.name })
        log("brendan: %s (%s) could NOT hand player %d a %s: %s (%s)%s", m.id, m.name, pid, d.name, tostring(reason), via,
            vtag(voice))
        say(m, text, pid, bucket, { act = "drink", failed = tostring(reason) }, voice)
        return false, reason
    end
    drinkAt[pid] = t
    stats.drinks = stats.drinks + 1
    -- r26c: each drink has its own lines (they name it: the voice cannot fill a name in)
    local given = LINES["drinkGiven_" .. tostring(d.id)] and ("drinkGiven_" .. tostring(d.id)) or "drinkGiven"
    local text, voice = lineFor(pid, given, { name = name, drink = d.name, place = m.name })
    log("brendan: %s (%s) handed player %d a %s (%s; playback %s) (%s)%s", m.id, m.name, pid, d.name, d.item,
        tostring(type(action) == "table" and action.playbackId or action), via, vtag(voice))
    say(m, text, pid, bucket, { act = "drink", given = d.id }, voice)
    return true
end
CrystalPalace.brendanGiveDrink = giveDrink

--- His answer to player pid at machine m: a topic (or a menu act) and what was said.
local function answer(pid, m, topic, text, w, bucket, via)
    local t = nowMs()
    lastAt[pid] = t
    talkingTo[pid] = { id = m.id, at = t }
    local name = playerName(pid)
    if topic == "drink" then
        local d = (w and drinkIn(w)) or nil
        if not d and via == "menu" then
            local said, voice = lineFor(pid, "drinkMenu", { name = name, place = m.name })
            log("brendan: %s (%s) to player %d (%s, drinkMenu) -> %q%s", m.id, m.name, pid, via, short(said, 70), vtag(voice))
            say(m, said, pid, bucket, { act = "drinkMenu" }, voice)
            return "drinkMenu"
        end
        d = d or DRINKS[math.random(#DRINKS)]
        giveDrink(pid, m, d, bucket, via)
        return "drink"
    end
    local said, voice = lineFor(pid, topic, { name = name, place = m.name })
    log("brendan: %s (%s) to player %d (%s, %s): %s -> %q%s", m.id, m.name, pid, via, topic, short(text, 50), short(said, 70),
        vtag(voice))
    say(m, said, pid, bucket, { act = topic }, voice)
    return topic
end

local function rateOk(pid)
    local t = nowMs()
    local keep = {}
    for _, at in ipairs(askTimes[pid] or {}) do if t - at < 1000 then keep[#keep + 1] = at end end
    if #keep >= ASKS_PER_SECOND then askTimes[pid] = keep return false end
    keep[#keep + 1] = t
    askTimes[pid] = keep
    return true
end

local ACTS = { hello = "greet", joke = "joke", chat = "chat", bye = "farewell", help = "help" }

--- The menu: a player's game asks (crystal_palace:brendan:ask { machine, act, drink, text }).
local function onAsk(pid, msg)
    stats.asks = stats.asks + 1
    if not enabled then return false, "off" end
    if type(msg) ~= "table" then stats.refused = stats.refused + 1 why("ask", "not a table") return false, "bad" end
    if not rateOk(pid) then stats.refused = stats.refused + 1 why("ask", "too many") return false, "too many" end
    local m = byId[tostring(msg.machine or "")]
    local pos = posOf(pid)
    if not m then stats.refused = stats.refused + 1 why("ask", "no machine") return false, "no machine" end
    if not pos then stats.refused = stats.refused + 1 why("ask", "no position") return false, "no position" end
    local d, dz = dist(pos, m)
    if d > TALK + 1.5 or dz > 2.5 then
        stats.refused = stats.refused + 1
        why("ask", "too far")
        log("brendan: player %d asked %s from %.1f m (%s): too far, ignored", pid, m.id, d, fmtPos(pos))
        return false, "too far"
    end
    local act = tostring(msg.act or "")
    if act == "open" or act == "close" then
        if act == "close" then talkingTo[pid] = nil else talkingTo[pid] = { id = m.id, at = nowMs() } end
        log("brendan: player %d %s %s's menu (%s)", pid, act == "open" and "opened" or "closed", m.id, m.name)
        return true, act
    end
    if act == "drink" then
        local dk = drinkById[tostring(msg.drink or "")]
        if msg.drink ~= nil and not dk then
            local said, voice = lineFor(pid, "drinkUnknown", { name = playerName(pid), place = m.name })
            log("brendan: %s (%s) to player %d (menu, drinkUnknown: %s) -> %q%s", m.id, m.name, pid, short(msg.drink, 30),
                short(said, 70), vtag(voice))
            say(m, said, pid, pos.bucket, { act = "drinkMenu" }, voice)
            return true, "drinkUnknown"
        end
        talkingTo[pid] = { id = m.id, at = nowMs() }
        lastAt[pid] = nowMs()
        if not dk then return true, answer(pid, m, "drink", nil, nil, pos.bucket, "menu") end
        giveDrink(pid, m, dk, pos.bucket, "menu")
        return true, "drink"
    end
    if act == "say" then
        local text = tostring(msg.text or ""):sub(1, 200)
        if text:match("^%s*$") then return false, "empty" end
        local topic, w = topicOf(text)
        return true, answer(pid, m, topic, text, w, pos.bucket, "menu")
    end
    local topic = ACTS[act]
    if not topic then stats.refused = stats.refused + 1 why("ask", "act " .. act) return false, "act" end
    return true, answer(pid, m, topic, act, nil, pos.bucket, "menu")
end
CrystalPalace.brendanAsk = onAsk

--- The chat: a line said near a machine (Open77.chat.onMessage).
local function onChat(pid, name, text)
    pid = tonumber(pid)
    if not enabled or not CHAT or not pid then return nil end
    text = tostring(text or "")
    if text == "" or text:sub(1, 1) == "/" then return nil end
    local pos = posOf(pid)
    if not pos then return nil end
    local m, d = nearest(pos, HEAR)
    if not m then return nil end
    local w = words(text)
    local named = has(w, "brendan")
    local t = nowMs()
    local conv = talkingTo[pid] and talkingTo[pid].id == m.id and t - talkingTo[pid].at < TALKING_MS
    local others = 0
    for other, p in pairs(near(m, HEAR + 1.0, pos.bucket)) do
        if other ~= pid then others = others + 1 end
    end
    if not (named or conv or others == 0) then return nil end
    if lastAt[pid] and t - lastAt[pid] < GAP_MS then
        stats.refused = stats.refused + 1
        why("chat", "too soon")
        return nil
    end
    stats.chats = stats.chats + 1
    local topic = topicOf(text)
    return answer(pid, m, topic, text, w, pos.bucket, ("chat, %.1f m%s"):format(d, named and ", named" or (conv and ", talking" or ", alone")))
end
CrystalPalace.brendanChat = onChat

RegisterNetEvent("crystal_palace:brendan:ask", function(msg)
    local pid = tonumber(source)
    if not pid then return end
    local ok, res, why_ = pcall(onAsk, pid, msg)
    if not ok then log("brendan: ask from player %d failed: %s", pid, tostring(res)) end
end)

local chatState = "off in the config"
if CHAT then
    if type(Open77.chat) == "table" and type(Open77.chat.onMessage) == "function" then
        local ok, id, reason = pcall(Open77.chat.onMessage, function(pid, name, text)
            local ok_, err = pcall(onChat, pid, name, text)
            if not ok_ then log("brendan: chat line from %s failed: %s", tostring(pid), tostring(err)) end
        end)
        chatState = (ok and id) and "listening" or ("NOT listening: " .. tostring(ok and reason or id))
    else
        chatState = "NOT listening: no Open77.chat.onMessage"
    end
end

AddEventHandler("playerDropped", function()
    local pid = tonumber(source)
    if pid then bags[pid], lastAt[pid], drinkAt[pid], talkingTo[pid], askTimes[pid] = nil, nil, nil, nil, nil end
end)

-- /brendan [joke | drink [name] | chat | <anything>]: the nearest machine within reach answers
RegisterCommand(bcfg.command or "brendan", function(src, args, raw)
    local pid = tonumber(src) or 0
    if pid == 0 then
        log("brendan: /%s is for players (the console has no position)", bcfg.command or "brendan")
        return
    end
    stats.commands = stats.commands + 1
    local pos = posOf(pid)
    local m = pos and nearest(pos, TALK + 1.5) or nil
    if not m then
        notify(pid, "info", "No Brendan within reach. There are " .. #MACHINES .. " round the Palace: the Sky Deck, the "
            .. "arrivals hall, the Galleria, the hotel lobby, the pool deck, the cinema...", 7000)
        log("brendan: /%s from player %d at %s: no machine within %.1f m", bcfg.command or "brendan", pid, fmtPos(pos), TALK + 1.5)
        return
    end
    local sub = (args and args[1] or ""):lower()
    if sub == "" then sub = "hello" end
    if sub == "joke" or sub == "chat" or sub == "hello" or sub == "bye" or sub == "help" then
        onAsk(pid, { machine = m.id, act = sub })
    elseif sub == "drink" then
        local rest = table.concat(args or {}, " ", 2)
        local dk = drinkIn(words(rest))
        if rest ~= "" and not dk then
            onAsk(pid, { machine = m.id, act = "drink", drink = rest })
        else
            onAsk(pid, { machine = m.id, act = "drink", drink = dk and dk.id or DRINKS[math.random(#DRINKS)].id })
        end
    else
        onAsk(pid, { machine = m.id, act = "say", text = table.concat(args or {}, " ") })
    end
end, false)

-- operators: /cp_brendan [status | on | off]
RegisterCommand(bcfg.adminCommand or "cp_brendan", function(src, args)
    src = tonumber(src) or 0
    local sub = (args and args[1] or "status"):lower()
    if sub == "on" or sub == "off" then
        enabled = sub == "on"
        log("brendan: turned %s by %s", sub, src == 0 and "the console" or ("player " .. tostring(src)))
    end
    local text = ("Brendan %s: %d machines, chat %s, voice %s; since start %d menu asks, %d chat answers, %d lines said "
        .. "(%d spoken), %d drinks (%d refused)"):format(
        enabled and "on" or "off", #MACHINES, chatState, VOICE_ON and "on" or "off", stats.asks, stats.chats, stats.said,
        stats.voiced, stats.drinks, stats.drinkRefused)
    log("brendan: status: %s", text)
    if src ~= 0 then notify(src, "info", text, 7000) end
end, true)

-- The start line (the deploy kit reads it), logged as the module loads like every other module's start line -- not
-- from a thread: on a busy server's start a thread's first wake-up can come seconds late (seen on a live server: the
-- deploy kit's check came first and put the server back).
do
    local nlines, ntopics, voiced, missing = 0, 0, 0, {}
    for topic, list in pairs(LINES) do
        ntopics = ntopics + 1
        for i = 1, (type(list) == "table" and #list or 0) do
            nlines = nlines + 1
            local id = ("%s_%02d"):format(tostring(topic):lower(), i)
            if type(CLIPS[id]) == "table" then voiced = voiced + 1 else missing[#missing + 1] = id end
        end
    end
    table.sort(missing)
    local where = {}
    for _, m in ipairs(MACHINES) do where[#where + 1] = tostring(m.id) .. " " .. tostring(m.name) end
    local voiceText
    if not VOICE_ON then
        voiceText = "voice OFF in the config (config.brendan.voice): bubbles and chat only"
    elseif voiced == 0 then
        voiceText = "voice: NO clips (server/brendan_voice.lua missing or empty): bubbles and chat only"
    else
        voiceText = ("voice: %d of %d lines spoken (%s, %.1f min), played at the machine by each game within "
            .. "%.0f m of the machine (full within %.1f m)%s"):format(voiced, nlines, tostring(VOICE.voice or "?"),
            (tonumber(VOICE.seconds) or 0) / 60, VOICE_HEAR, VOICE_FULL,
            #missing > 0 and (" -- NO clip for " .. table.concat(missing, ", ", 1, math.min(#missing, 8))
                .. (#missing > 8 and (" and %d more"):format(#missing - 8) or "")) or "")
    end
    log("brendan: %s -- %d machines, %d lines in %d topics, %d drinks (one per %.0f s), the menu within %.1f m, chat %s "
        .. "(heard within %.1f m, told within %.1f m), bubbles within %.0f m; %s",
        enabled and "on" or "off", #MACHINES, nlines, ntopics, #DRINKS, DRINK_MS / 1000, TALK, chatState, HEAR, TELL, BUBBLE,
        voiceText)
    log("brendan: machines: %s", table.concat(where, ", "))
end

CreateThread(function()
    local lastLog, last = nowMs(), { asks = 0, chats = 0, commands = 0, said = 0, drinks = 0, drinkRefused = 0, refused = 0,
                                     voiced = 0, unvoiced = 0 }
    while true do
        Wait(5000)
        local t = nowMs()
        if t - lastLog >= LOG_EVERY_MS then
            lastLog = t
            local d = {}
            local any = false
            for k, v in pairs(stats) do d[k] = v - (last[k] or 0) if d[k] ~= 0 then any = true end end
            if any then
                local rs = {}
                for k, v in pairs(reasons) do rs[#rs + 1] = ("%s x%d"):format(k, v) end
                table.sort(rs)
                log("brendan: last minute: %d menu asks, %d chat answers, %d commands, %d lines said (%d spoken, %d without a "
                    .. "clip), %d drinks, %d refused drinks, %d refused asks%s; %d player(s) talking", d.asks, d.chats,
                    d.commands, d.said, d.voiced, d.unvoiced, d.drinks, d.drinkRefused,
                    d.refused, #rs > 0 and (" (" .. table.concat(rs, ", ") .. ")") or "", count(talkingTo))
                reasons = {}
                for k, v in pairs(stats) do last[k] = v end
            end
        end
    end
end)
