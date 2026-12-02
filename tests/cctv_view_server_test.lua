-- crystal_palace server: the CCTV view (server/cctv_view.lua, r28b.2) -- any camera full screen in any game: the
-- player's own view at the lens, the body by a far camera hidden, non-solid, held still and out of proximity voice, and
-- back where it stood after. Run by run_tests.py after harness.lua, shared/station.lua and shared/config.lua, with
-- server/main.lua, server/hotel.lua, server/cctv.lua and server/cctv_view.lua. The player levers (visibility, ghost,
-- freeze, proximity voice) and the teleport are stand-ins that keep their state and record every call.
local cfg = CrystalPalace.config
local L = CrystalPalace.layout
local P = {}             -- playerId -> { pos = {x,y,z}, heading, bucket }
local notes = {}
local allowedPerms = {}
local settleMs = 1800
local LV = { visible = {}, ghost = {}, ghostOpts = {}, frozen = {}, prox = {}, calls = {} }
local TP = { calls = {}, fail = nil, hang = false }

local function promiseNew()
    local p = { done = false }
    function p:await()
        while not self.done do Wait(50) end
        if self.err then return nil, self.err end
        return self.value
    end
    return p
end

local function lever(name, ...) LV.calls[#LV.calls + 1] = { name = name, args = table.pack(...), at = H.now } end

function GetResourceState() return "missing" end   -- the wall's service is not part of this test

Open77 = {
    ready = { isReady = function(id) return P[id] ~= nil end },
    time = { unix = function() return 1795000000 + H.now / 1000 end },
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
            return { id = id, name = "Officer " .. id, position = { x = p.pos.x, y = p.pos.y, z = p.pos.z }, heading = p.heading,
                     bucket = p.bucket, ready = true }
        end,
        teleport = function(id, dest, opts)
            if not P[id] then return nil, "invalid_player" end
            TP.calls[#TP.calls + 1] = { id = id, dest = { x = dest.x, y = dest.y, z = dest.z }, opts = opts, at = H.now,
                                        frozen = LV.frozen[id] == true }
            if TP.refuse then local r = TP.refuse TP.refuse = nil return nil, r end
            local pr = promiseNew()
            if TP.hang then return pr end
            local fail = TP.fail
            TP.fail = nil
            if opts and opts.bucket then P[id].bucket = opts.bucket end
            SetTimeout(settleMs, function()
                if not P[id] then pr.err = "player_gone" pr.done = true return end
                if fail then pr.err = fail pr.done = true return end
                P[id].pos = { x = dest.x, y = dest.y, z = dest.z }
                P[id].heading = opts and opts.heading or P[id].heading
                pr.value = { x = dest.x, y = dest.y, z = dest.z, state = "settled" }
                pr.done = true
            end)
            return pr
        end,
        setVisible = function(id, on) lever("setVisible", id, on) LV.visible[id] = on return true end,
        setGhosted = function(id, on, opts) lever("setGhosted", id, on, opts) LV.ghost[id] = on LV.ghostOpts[id] = opts return true end,
        setFrozen = function(id, on) lever("setFrozen", id, on) LV.frozen[id] = on return true end,
    },
    voice = {
        getParticipant = function(id) return { playerId = id, muted = false, deaf = false, proximity = { enabled = true, distance = 22 } } end,
        setProximity = function(id, opts) lever("setProximity", id, opts) LV.prox[id] = opts return true end,
    },
    routingBuckets = {
        getPlayer = function(id) return P[id] and P[id].bucket or nil end,
        setPlayer = function(id, b) if not P[id] then return false, "invalid_player" end P[id].bucket = b return true end,
    },
    notifications = { send = function(id, n) notes[id] = notes[id] or {} table.insert(notes[id], n.message) return 1 end },
    acl = { isAllowed = function(id, perm) return allowedPerms[id] ~= nil and allowedPerms[id][perm] == true end },
    environment = { setTime = function() return nil, "environment_unavailable" end },
    exports = { callSync = function() error("resource_not_running") end },
}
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
local CAMS = L.cctv.cameras
local NC = #CAMS
local function camN(id) for n, c in ipairs(CAMS) do if c.id == id then return n end end end
local MO = L.monitorDesks[2] or L.monitorDesks[1]
local DOME = { x = MO.x, y = MO.y, z = MO.z + 0.05 }
local DECK = { x = -15000.0, y = 10470.0, z = 15416.05 }
local function views(pid, since)
    local out = {}
    for i = (since or 0) + 1, #H.sent do
        local s = H.sent[i]
        if s.name == "crystal_palace:cctv:view" and s.to == pid then out[#out + 1] = s.payload end
    end
    return out
end
local function lastView(pid) local v = views(pid) return v[#v] end
local function lastNote(pid) local n = notes[pid] or {} return n[#n] end
local function near(a, b, m) return math.abs(a.x - b.x) < (m or 0.01) and math.abs(a.y - b.y) < (m or 0.01) and math.abs(a.z - b.z) < (m or 0.01) end
local function ask(pid, op, arg) H.deliver("crystal_palace:cctv:ask", pid, op, arg) end
-- moves of one player's body (the dome's guard walks a guest out with a move of its own)
local function tps(pid) local k = 0 for _, c in ipairs(TP.calls) do if c.id == pid then k = k + 1 end end return k end
local function answer(pid, ok, reason)
    local v = lastView(pid)
    H.deliver("crystal_palace:cctv:shown", pid, v and v.seq or 0, ok, reason)
end

H.run(H.now + 3000)
local spots = 0
for _, c in ipairs(CAMS) do if type(c.body) == "table" then spots = spots + 1 end end
check("r28b.2 cctv view: every camera in the station list has its body spot (on the floor by it)", spots == NC and NC >= 12, { spots, NC })
check("r28b.2 cctv view: the start line names the cameras, the spots, the local radius and how to watch",
    H.find("cctv view: on %-%- " .. NC .. " camera%(s%), " .. NC .. " with a body spot; a camera within 150 m is watched from where "
        .. "the player stands; staff in T2/T2M/T2S/MT or operators anywhere; E at the CCTV screens or /cp_cctv watch") ~= nil,
    (select(2, H.find("cctv view: on"))))

-- a guest in the dome: refused, told why
P[1] = { pos = DOME, heading = 90, bucket = cfg.bucket }
ask(1, "start")
H.run(H.now + 500)
check("r28b.2 cctv view: a guest in the dome is refused (not staff), told, and nothing moves",
    H.find("cctv view: player 1 %(Officer 1%) asked for the CCTV view %(the CCTV screens' key%): refused %-%- not staff") ~= nil
    and lastNote(1) == "The CCTV is for palace staff." and #LV.calls == 0 and #views(1) == 0, lastNote(1))
-- staff on the Sky Deck: refused (the dome only), operators anywhere
allowedPerms[2] = { ["crystal_palace.staff"] = true }
P[2] = { pos = DECK, heading = 0, bucket = cfg.bucket }
ask(2, "start")
H.run(H.now + 500)
check("r28b.2 cctv view: staff outside the dome are refused (the monitoring office only)",
    H.find("cctv view: player 2 %(Officer 2%) asked for the CCTV view %(the CCTV screens' key%): refused %-%- not in the dome") ~= nil
    and #views(2) == 0)

-- staff in the dome: the first camera (CAM01, the Sky Port, 10 m under the dome) is watched from where they stand
allowedPerms[3] = { ["crystal_palace.staff"] = true }
P[3] = { pos = { x = DOME.x, y = DOME.y, z = DOME.z }, heading = 135, bucket = cfg.bucket }
local h0 = #H.sent
ask(3, "start")
H.run(H.now + 500)
local v3 = views(3, h0)
check("r28b.2 cctv view: staff in the dome: the view opens on CAM01 and shows it at once, the body staying where it stands",
    #v3 == 2 and v3[1].op == "open" and v3[1].n == 1 and v3[2].op == "show" and v3[2].n == 1 and v3[2].away == false
    and tps(3) == 0 and LV.frozen[3] == true and LV.visible[3] == nil and LV.ghost[3] == nil,
    v3)
check("r28b.2 cctv view: the start is logged (where, the permission, the first camera, watched from where they stand)",
    H.find("cctv view: player 3 %(Officer 3%) starts the CCTV view %(the CCTV screens' key%) at .- in T2M, staff: "
        .. "crystal_palace.staff: CAM01 Sky Port %- dock 1 checkpoint first %(%d+ m away: watched from where they stand%)") ~= nil,
    (select(2, H.find("starts the CCTV view"))))
answer(3, true)
H.run(H.now + 300)
check("r28b.2 cctv view: the game's answer makes it live (logged)",
    H.find("cctv view: player 3 watches CAM01 Sky Port %- dock 1 checkpoint %(from where they stand%)") ~= nil)
check("r28b.2 cctv view: CrystalPalace.cctvViewing is true, cctvAway false (the body is where it stood)",
    CrystalPalace.cctvViewing(3) == true and CrystalPalace.cctvAway(3) == false)
-- the next camera (CAM02, also on the Sky Port): shown at once
h0 = #H.sent
ask(3, "next")
H.run(H.now + 300)
v3 = views(3, h0)
check("r28b.2 cctv view: the next camera on the Sky Port is shown at once, the body still where it stood",
    #v3 == 1 and v3[1].op == "show" and v3[1].n == 2 and v3[1].away == false and tps(3) == 0, v3)
answer(3, true)
H.run(H.now + 300)

-- a far camera (CAM07, the Sky Garden): the body hidden, non-solid, out of proximity voice, freed for the move, taken
-- to the camera's spot; held still there, then shown
local sg = camN("CAM07")
h0 = #H.sent
local l0 = #LV.calls
H.deliver("crystal_palace:cctv:ask", 3, "goto", "CAM07")
H.run(H.now + 200)
v3 = views(3, h0)
local tp = TP.calls[#TP.calls]
local spot = CAMS[sg].body
check("r28b.2 cctv view: a far camera: the game is told the body moves (CONNECTING), the body hidden, ghosted without an "
    .. "automatic clear and out of proximity voice before it goes",
    #v3 == 1 and v3[1].op == "moving" and v3[1].n == sg and LV.visible[3] == false and LV.ghost[3] == true and
    LV.ghostOpts[3] and LV.ghostOpts[3].autoClear == false and LV.prox[3] and LV.prox[3].enabled == false, v3)
check("r28b.2 cctv view: the body moves unfrozen to the camera's body spot, in the palace's bucket",
    tp and tp.id == 3 and near(tp.dest, spot) and tp.frozen == false and tp.opts.bucket == cfg.bucket, tp)
H.run(H.now + settleMs + 500)
v3 = views(3, h0)
check("r28b.2 cctv view: landed: held still and the camera shown (away)", #v3 == 2 and v3[2].op == "show" and v3[2].n == sg and
    v3[2].away == true and LV.frozen[3] == true and near(P[3].pos, spot), v3)
check("r28b.2 cctv view: the move is logged (from where, to which spot, how long)",
    H.find("cctv view: player 3's body moved from where they stood to the spot of CAM07 Sky Garden in 1%.%d s %(settled%)") ~= nil,
    (select(2, H.find("body moved from"))))
answer(3, true)
H.run(H.now + 300)
check("r28b.2 cctv view: while the body is away the guards and the hotel leave it alone (cctvAway)", CrystalPalace.cctvAway(3) == true)
-- the next far camera while away: straight from spot to spot, still hidden; asked twice while moving: the last one wins
h0 = #H.sent
local t0 = #TP.calls
ask(3, "next")
H.run(H.now + 400)
ask(3, "next")
H.run(H.now + settleMs + 300)
v3 = views(3, h0)
local nn = sg % NC + 1
local nn2 = nn % NC + 1
check("r28b.2 cctv view: the next far camera: the body goes from spot to spot; a camera asked for while it moves goes after it",
    #TP.calls >= t0 + 2 and near(TP.calls[t0 + 1].dest, CAMS[nn].body) and near(TP.calls[t0 + 2].dest, CAMS[nn2].body),
    { #TP.calls - t0, v3 })
H.run(H.now + settleMs + 500)
v3 = views(3, h0)
check("r28b.2 cctv view: ... and the last one is shown", v3[#v3].op == "show" and v3[#v3].n == nn2 and LV.visible[3] == false, v3)
answer(3, true)
H.run(H.now + 300)
-- back to a camera near where they stood (CAM04): the body comes home, then seen, solid and heard again (as it was)
h0 = #H.sent
l0 = #LV.calls
H.deliver("crystal_palace:cctv:ask", 3, "goto", "CAM04")
H.run(H.now + settleMs + 600)
v3 = views(3, h0)
tp = TP.calls[#TP.calls]
check("r28b.2 cctv view: back to a near camera: the body goes home where it stood, then visible, solid and in proximity "
    .. "voice again (its distance as it was), held still, the camera shown",
    near(tp.dest, DOME) and tp.opts.heading == 135 and LV.visible[3] == true and LV.ghost[3] == false and LV.prox[3] and
    LV.prox[3].enabled == true and LV.prox[3].distance == 22 and LV.frozen[3] == true and v3[#v3].op == "show" and
    v3[#v3].n == camN("CAM04") and v3[#v3].away == false, { tp, v3 })
answer(3, true)
H.run(H.now + 300)
-- leaving from far away: the game closes the view, the body comes back, everything given back, one log line
H.deliver("crystal_palace:cctv:ask", 3, "goto", "CAM12")
H.run(H.now + settleMs + 600)
answer(3, true)
H.run(H.now + 300)
h0 = #H.sent
ask(3, "leave")
H.run(H.now + settleMs + 800)
v3 = views(3, h0)
tp = TP.calls[#TP.calls]
local closes = 0
for _, m in ipairs(v3) do if m.op == "close" then closes = closes + 1 end end
check("r28b.2 cctv view: E to leave from a far camera: the view closes in the game (once), the body comes back where it stood",
    v3[1] and v3[1].op == "close" and closes == 1 and near(tp.dest, DOME) and near(P[3].pos, DOME), v3)
check("r28b.2 cctv view: ... then seen, solid, in proximity voice and free again; the session is over",
    LV.visible[3] == true and LV.ghost[3] == false and LV.prox[3].enabled == true and LV.frozen[3] == false and
    CrystalPalace.cctvViewing(3) == false and CrystalPalace.cctvAway(3) == false)
check("r28b.2 cctv view: the end is logged with how long and how many cameras",
    H.find("cctv view: player 3 %(Officer 3%) left the CCTV view after %d+ s, 6 camera%(s%) shown: they left %(key%)") ~= nil,
    (select(2, H.find("left the CCTV view"))))
-- the next time they start where they left off
h0 = #H.sent
ask(3, "start")
H.run(H.now + 200)
v3 = views(3, h0)
check("r28b.2 cctv view: starting again begins on the camera they watched last", v3[1] and v3[1].op == "open" and v3[1].n == camN("CAM12"), v3)
H.run(H.now + settleMs + 500)
answer(3, true)
H.run(H.now + 300)

-- the game cannot show a camera (the scripted camera refused): the view ends, the body comes back, the player is told
h0 = #H.sent
ask(3, "next")
H.run(H.now + settleMs + 500)
answer(3, false, "activate: invalid_argument")
H.run(H.now + settleMs + 800)
local closes2 = 0
for _, m in ipairs(views(3, h0)) do if m.op == "close" then closes2 = closes2 + 1 end end
check("r28b.2 cctv view: the game could not show the camera: closed once in the game", closes2 == 1, closes2)
check("r28b.2 cctv view: the game could not show the camera: told why, the body back, given back, logged",
    lastNote(3) == "Your game could not show the camera (activate: invalid_argument)." and near(P[3].pos, DOME) and
    LV.visible[3] == true and LV.frozen[3] == false and not CrystalPalace.cctvViewing(3) and
    H.find("their game could not show CAM13 Arms Market %(activate: invalid_argument%)") ~= nil, lastNote(3))
-- the game lost the camera while live (taken by another resource, a death): ended the same way
ask(3, "start")
H.run(H.now + settleMs + 500)
answer(3, true)
H.run(H.now + 300)
H.deliver("crystal_palace:cctv:shown", 3, 0, "lost", "the view is held by opx_infinity")
H.run(H.now + settleMs + 800)
check("r28b.2 cctv view: the game lost the camera: the view ends, the body comes back",
    not CrystalPalace.cctvViewing(3) and near(P[3].pos, DOME) and LV.visible[3] == true and
    H.find("their game lost the camera %(the view is held by opx_infinity%)") ~= nil)
-- the game never answers a show: ended after showTimeoutMs
ask(3, "start")
H.run(H.now + settleMs + 500)
H.run(H.now + cfg.cctv.view.showTimeoutMs + 1500)
H.run(H.now + settleMs + 800)
check("r28b.2 cctv view: a game that never says it shows the camera: the view ends after the timeout, the body back",
    not CrystalPalace.cctvViewing(3) and near(P[3].pos, DOME) and H.find("their game did not show CAM13 Arms Market within 10 s") ~= nil,
    (select(2, H.find("did not show"))))

-- the body's move fails on the way out: the view ends, everything given back, the player told
local fails0 = H.count("FAILED")
P[3].pos = { x = DOME.x, y = DOME.y, z = DOME.z }
TP.fail = "settle_timeout"
H.command("cp_cctv", 3, { "watch", "CAM05" })
H.run(H.now + settleMs + 12000)
check("r28b.2 cctv view: /cp_cctv watch CAM05 whose move does not settle: the view ends, the body given back, told",
    not CrystalPalace.cctvViewing(3) and LV.visible[3] == true and LV.ghost[3] == false and LV.frozen[3] == false and
    lastNote(3) ~= nil and H.count("FAILED") > fails0 and H.find("the body's move from where they stood to the spot of "
        .. "CAM05 Galleria FAILED") ~= nil, lastNote(3))

-- an operator anywhere may watch; /cp_cctv leave ends it
allowedPerms[4] = { ["command.cp_cctv"] = true }
P[4] = { pos = DECK, heading = 10, bucket = cfg.bucket }
H.command("cp_cctv", 4, { "watch", "CAM02" })
H.run(H.now + 400)
check("r28b.2 cctv view: an operator on the Sky Deck may watch (CAM02, near: from where they stand)",
    CrystalPalace.cctvViewing(4) and lastView(4).op == "show" and lastView(4).n == camN("CAM02") and
    H.find("cctv view: player 4 %(Officer 4%) starts the CCTV view %(/cp_cctv watch%) at .- outside the dome, operator") ~= nil)
answer(4, true)
H.run(H.now + 200)
H.command("cp_cctv", 4, { "leave" })
H.run(H.now + 400)
check("r28b.2 cctv view: /cp_cctv leave ends it (the body was where it stood: no move)",
    not CrystalPalace.cctvViewing(4) and LV.frozen[4] == false and H.find("player 4 %(Officer 4%) left the CCTV view") ~= nil)

-- a game that floods its keys: at most asksPerSecond a second are heard
P[5] = { pos = { x = DOME.x + 0.4, y = DOME.y, z = DOME.z }, heading = 0, bucket = cfg.bucket }
allowedPerms[5] = { ["crystal_palace.staff"] = true }
ask(5, "start")
H.run(H.now + 300)
answer(5, true)
H.run(H.now + 300)
local s0 = #views(5)
for _ = 1, 30 do ask(5, "next") end
H.run(H.now + 100)
check("r28b.2 cctv view: a flood of requests from one game: at most " .. cfg.cctv.view.asksPerSecond .. " a second are heard",
    #views(5) - s0 <= cfg.cctv.view.asksPerSecond, #views(5) - s0)
-- the player drops while watching: the session goes with them
for _, fn in ipairs(H.handlers["playerDropped"] or {}) do source = 5 fn("quit") end
P[5] = nil
H.run(H.now + 1500)
check("r28b.2 cctv view: a player who drops while watching: the session goes with them, logged",
    not CrystalPalace.cctvViewing(5) and H.find("cctv view: player 5 dropped while watching") ~= nil)

-- the palace stops while someone watches from far away: the body is sent back where it stood, voice given back
P[3].pos = { x = DOME.x, y = DOME.y, z = DOME.z }
H.deliver("crystal_palace:cctv:ask", 3, "start", "CAM16")
H.run(H.now + settleMs + 600)
answer(3, true)
H.run(H.now + 300)
local tpn = #TP.calls
for _, fn in ipairs(H.handlers["onResourceStop"] or {}) do fn("crystal_palace") end
H.run(H.now + 300)
tp = TP.calls[#TP.calls]
check("r28b.2 cctv view: the palace stops while a body is at a far camera: sent back where it stood (no fade), proximity "
    .. "voice back, the game's view closed, logged",
    #TP.calls == tpn + 1 and near(tp.dest, DOME) and tp.opts.fade == false and LV.prox[3].enabled == true and
    lastView(3).op == "close" and H.find("cctv view: the palace stops while player 3 watches CAM16") ~= nil, tp)

-- /cp_cctv status from the console carries the view's line
H.command("cp_cctv", 0, { "status" })
H.run(H.now + 200)
check("r28b.2 cctv view: /cp_cctv status (console) carries the view's line (starts, refusals, moves, failures, ends)",
    H.find("cctv view: on, " .. NC .. " camera%(s%) %(" .. NC .. " with a body spot%), local within 150 m; %d+ watching") ~= nil,
    (select(2, H.find("cctv view: on, "))))
check("r28b.2 cctv view: no errors", (H.errors or 0) == 0, H.errors)
return results
end
return T
