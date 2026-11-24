-- crystal_palace server: the Sky Port's arrival checkpoints (server/scanners.lua, r28) and their desks in the live staff
-- monitor (server/monitor.lua). Run by run_tests.py after harness.lua, shared/station.lua and shared/config.lua, with
-- server/main.lua, server/monitor.lua and server/scanners.lua. Players are fake positions moved between the server's
-- looks; Open77.effects.create (the gates' scan light) and the cues to the games are recorded.
-- SCAN_MODE = "noeffects": a server without Open77.effects (the scans go on, the light is logged as not on).
local cfg = CrystalPalace.config
local L = CrystalPalace.layout
local P = {}             -- playerId -> { pos = {x,y,z}, bucket = n }
local notes = {}
local allowedPerms = {}
local FX = {}            -- the Open77.effects.create calls
local NOFX = SCAN_MODE == "noeffects"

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
            return { id = id, name = "Traveller " .. id, position = { x = p.pos.x, y = p.pos.y, z = p.pos.z } }
        end,
        teleport = function() return nil, "not in this test" end,
    },
    routingBuckets = {
        getPlayer = function(id) return P[id] and P[id].bucket or nil end,
        setPlayer = function(id, b) if not P[id] then return false, "invalid_player" end P[id].bucket = b return true end,
    },
    notifications = { send = function(id, n) notes[id] = notes[id] or {} table.insert(notes[id], n.message) return 1 end },
    acl = { isAllowed = function(id, perm) return allowedPerms[id] ~= nil and allowedPerms[id][perm] == true end },
    environment = { setTime = function() return nil, "environment_unavailable" end },
}
if not NOFX then
    Open77.effects = { create = function(spec)
        FX[#FX + 1] = spec
        return "fx" .. #FX
    end }
end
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
local function near(a, b, eps) return math.abs(a - b) <= (eps or 1e-6) end
local function lastNote(pid) local n = notes[pid] or {} return n[#n] end
local function sent(name, to, since)
    local out = {}
    for i = (since or 0) + 1, #H.sent do
        local m = H.sent[i]
        if m.name == name and (to == nil or m.to == to) then out[#out + 1] = m end
    end
    return out
end

-- each dock's checkpoint in its own frame: along (towards the lobby) and across (the row of gates)
local SP = L.skyport
local DOCK = {}
for _, d in ipairs(SP.docks) do
    local ox, oy, oz = 0, 0, 0
    for _, g in ipairs(d.gates) do ox, oy, oz = ox + g.x, oy + g.y, oz + g.z end
    ox, oy, oz = ox / #d.gates, oy / #d.gates, oz / #d.gates
    DOCK[d.n] = { d = d, ox = ox, oy = oy, oz = oz, ix = d.inward.x, iy = d.inward.y, ax = d.inward.y, ay = -d.inward.x }
end
local function spot(n, along, across, dz)
    local k = DOCK[n]
    return { x = k.ox + k.ix * along + k.ax * across, y = k.oy + k.iy * along + k.ay * across, z = k.oz + (dz or 0) }
end
local function walk(id, n, across, from, to, dz)          -- two looks: from `from` m along, then `to`
    P[id] = { pos = spot(n, from, across, dz), bucket = cfg.bucket }
    H.run(H.now + 400)
    P[id].pos = spot(n, to, across, dz)
    H.run(H.now + 400)
end

check("r28: the layout has three docks, each with 3 scanner gates in a row 2.95 m apart, turned with its dock",
    #SP.docks == 3 and SP.docks[2].rot == 120 and SP.docks[3].rot == 240 and (function()
        for _, d in ipairs(SP.docks) do
            if #d.gates ~= 3 then return false end
            local k = DOCK[d.n]
            for i, g in ipairs(d.gates) do
                local across = (g.x - k.ox) * k.ax + (g.y - k.oy) * k.ay
                if not near(across, (i - 2) * 2.95, 0.01) or not near((g.x - k.ox) * k.ix + (g.y - k.oy) * k.iy, 0, 0.01) then return false end
            end
        end
        return true
    end)())
check("r28: the shipped settings: on, a look every 150 ms, one scan per player and checkpoint per 20 s, the security gate's scan light, the scanner heard within 28 m",
    cfg.scanners.enabled == true and cfg.scanners.tickMs == 150 and cfg.scanners.cooldownMs == 20000 and
    cfg.scanners.effect == "base\\fx\\quest\\q000\\q000_sec_gate_scan.effect" and cfg.scanners.hearRadius == 28.0 and
    cfg.scanners.sound == "audio/checkpoint_scan.mp3" and cfg.monitor.checkpointDesks == true and cfg.monitor.scansShown == 6)

TriggerEvent("onResourceStart", "crystal_palace")
H.run(H.now + 1500)
check("r28: the start line names the three checkpoints and their gates, the timings, the light and the sound",
    H.find("scanners: on %-%- 3 checkpoint%(s%): dock 1 %(D028%): gates 1 at %-15000%.5 10473%.4 15416%.0, 2 at %-14997%.5 10473%.4 "
        .. "15416%.0, 3 at %-14994%.5 10473%.4 15416%.0; dock 2 %(D713%): gates .-; dock 3 %(D715%): gates .-; a look every 150 ms, "
        .. "one scan per player and checkpoint per 20 s; the light " .. (NOFX and "NO Open77%.effects" or "Open77%.effects")
        .. " %(base\\fx\\quest\\q000\\q000_sec_gate_scan%.effect, 2%.5 s%), the scanner audio/checkpoint_scan%.mp3 heard within 28 m") ~= nil,
    (select(2, H.find("scanners: on"))))
check("r28: the monitor's start line names the three checkpoint desks", H.find("monitor: .- at 3 Sky Port checkpoint desk%(s%): dock 1 "
    .. "%-14989%.8 10477%.5 15416%.0 %(2%.6 m%); dock 2 .-; dock 3 .-; the latest 6 checkpoint scan%(s%) shown") ~= nil,
    (select(2, H.find("monitor: /cp_monitor for staff"))))

-- 1. an arrival walks through dock 1's middle gate: scanned -- the light, the scanner in the games near, the readout, the log
P[20] = { pos = spot(1, 6.0, 1.0), bucket = cfg.bucket }        -- a bystander in the lobby, 6 m in
P[21] = { pos = spot(1, 40.0, 0.0), bucket = cfg.bucket }       -- far off: out of hearing
local s1, f1 = #H.sent, #FX
walk(1, 1, 0.1, -1.0, 0.8)
local cue1 = sent("crystal_palace:scan", 1, s1)[1]
check("r28: through dock 1's gate 2 from the gangway: scanned (logged with the dock, the gate, the light, the games told)",
    H.find("scanners: #1 player 1 %(Traveller 1%) scanned at dock 1, gate 2 %(.-%): clear; the light " .. (NOFX and "NOT on %(this server has no Open77%.effects %(world%.effects%)%)" or "on %(effect fx1%)")
        .. ", the scanner to 2 game%(s%)") ~= nil, (select(2, H.find("scanners: #1"))))
check("r28: the player gets the readout", lastNote(1) == cfg.scanners.readout, lastNote(1))
check("r28: the player's game plays the scanner at the gate, 1.2 m up (the sound, its length, how loud, full within 3 m, silent at 28 m)",
    cue1 ~= nil and cue1.payload.you == true and cue1.payload.dock == 1 and cue1.payload.gate == 2 and
    near(cue1.payload.x, SP.docks[1].gates[2].x) and near(cue1.payload.y, SP.docks[1].gates[2].y) and
    near(cue1.payload.z, SP.docks[1].gates[2].z + 1.2) and cue1.payload.file == "audio/checkpoint_scan.mp3" and
    cue1.payload.seconds == 1.85 and cue1.payload.full == 3.0 and cue1.payload.hear == 28.0, cue1 and cue1.payload)
check("r28: ...and so does the bystander's within 28 m (not the scanned player's), nobody's further off",
    #sent("crystal_palace:scan", 20, s1) == 1 and sent("crystal_palace:scan", 20, s1)[1].payload.you == false and
    #sent("crystal_palace:scan", 21, s1) == 0)
if NOFX then
    check("r28 (no effects API): the scan goes on without the light", #FX == 0 and #CrystalPalace.recentScans(5) == 1)
else
    local fx = FX[f1 + 1]
    check("r28: the scan light: the security gate's scan effect at the gate, turned with it, in the station's bucket, for 2.5 s",
        #FX == f1 + 1 and fx.effect == cfg.scanners.effect and near(fx.position.x, SP.docks[1].gates[2].x) and
        near(fx.position.y, SP.docks[1].gates[2].y) and near(fx.position.z, SP.docks[1].gates[2].z) and
        near(fx.orientation.z, 0) and near(fx.orientation.w, 1) and fx.bucket == cfg.bucket and fx.ttlMs == 2500 and
        fx.streamingRadius == 60.0, fx)
end

-- 2. back out (lobby -> gangway): counted, not scanned; through again within the cooldown: not scanned twice
local n2 = #CrystalPalace.recentScans(40)
walk(1, 1, 0.1, 0.8, -1.0)
check("r28: walking out through a gate is not a scan", #CrystalPalace.recentScans(40) == n2)
walk(1, 1, 0.1, -1.0, 0.8)
check("r28: through again 1 s later: not scanned twice (logged)", #CrystalPalace.recentScans(40) == n2 and
    H.find("scanners: player 1 through dock 1's gate 2 again [%d%.]+ s after their scan: not scanned twice") ~= nil)
-- 3. after the cooldown: scanned again, at the side gate this time
H.run(H.now + 21000)
walk(1, 1, -2.95, 0.5, -0.5)          -- out first
walk(1, 1, -2.95 + 0.6, -0.6, 0.6)    -- 0.6 m off the gate's middle: inside its opening (0.55 + 0.15 slack)
check("r28: after the cooldown, through gate 1: scanned again", H.find("scanners: #2 player 1 %(Traveller 1%) scanned at dock 1, gate 1") ~= nil)

-- 4. a crossing outside every gate's opening (between two gates): logged, no scan
local n4 = #CrystalPalace.recentScans(40)
walk(2, 1, 1.475, -0.7, 0.7)
check("r28: a crossing between two gates is logged and not scanned", #CrystalPalace.recentScans(40) == n4 and
    H.find("scanners: player 2 crossed dock 1's checkpoint 1%.4[78] m across, outside every gate's opening") ~= nil)
-- 5. a teleport across the plane (a flight, cp_go): no scan; another level (12 m up): no scan
P[3] = { pos = spot(1, -20.0, 0.0), bucket = cfg.bucket }
H.run(H.now + 400)
P[3].pos = spot(1, 2.0, 0.0)
H.run(H.now + 400)
walk(4, 1, 0.0, -1.0, 1.0, 12.0)
check("r28: a teleport across the gates' plane and a walk on another level are not scans", #CrystalPalace.recentScans(40) == n4)

-- 6. docks 2 and 3: their gates scan in their own frames
walk(5, 2, 2.95, -0.8, 0.8)
walk(6, 3, -2.95, -0.8, 0.8)
check("r28: dock 2's gate 3 and dock 3's gate 1 scan their arrivals", H.find("scanners: #%d+ player 5 %(Traveller 5%) scanned at dock 2, gate 3") ~= nil
    and H.find("scanners: #%d+ player 6 %(Traveller 6%) scanned at dock 3, gate 1") ~= nil)
if not NOFX then
    local fx = FX[#FX]
    check("r28: dock 3's light turned with its gate (yaw 240)", near(fx.orientation.z, math.sin(math.rad(-120) / 2), 1e-6) and
        near(fx.orientation.w, math.cos(math.rad(-120) / 2), 1e-6), fx.orientation)
end
local list = CrystalPalace.recentScans(3)
check("r28: the latest scans, newest first, with the time, the name, the dock and gate, the result",
    #list == 3 and list[1].name == "Traveller 6" and list[1].where == "DOCK 3  ·  GATE 1" and list[1].result == "CLEAR" and
    list[2].name == "Traveller 5" and list[2].where == "DOCK 2  ·  GATE 3" and list[1].at:match("^%d%d:%d%d:%d%d$") ~= nil, list)

-- 7. the checkpoint desk: staff behind dock 2's desk get the monitor, with the scans; a guest does not
allowedPerms[30] = { ["crystal_palace.staff"] = true }
local desk2 = SP.docks[2].desk
P[30] = { pos = { x = desk2.staff.x + 0.3, y = desk2.staff.y, z = desk2.z }, bucket = cfg.bucket }
P[31] = { pos = { x = SP.docks[3].desk.staff.x, y = SP.docks[3].desk.staff.y, z = SP.docks[3].desk.z }, bucket = cfg.bucket }
local s7 = #H.sent
H.run(H.now + 1500)
local mon = sent("crystal_palace:monitor", 30, s7)[1]
check("r28: staff at dock 2's checkpoint desk get the live monitor (logged)", mon ~= nil and mon.payload.on == true and
    mon.payload.source == "CHECKPOINT" and H.find("monitor: player 30 on %(desk, dock 2's checkpoint desk, 0%.3 m; crystal_palace%.staff%)") ~= nil,
    mon and mon.payload.source)
check("r28: ...listing the latest scans over the sectors", mon ~= nil and #mon.payload.scans == 4 and
    mon.payload.scans[1].name == "Traveller 6" and mon.payload.scans[1].where == "DOCK 3  ·  GATE 1" and
    mon.payload.scans[1].result == "CLEAR", mon and mon.payload.scans)
check("r28: a guest behind dock 3's desk gets no monitor (logged)", #sent("crystal_palace:monitor", 31, s7) == 0 and
    H.find("monitor: player 31 at dock 3's checkpoint desk %(.-%) without permission") ~= nil)
P[30].pos = spot(2, 10.0, 0.0)
H.run(H.now + 1500)
check("r28: walking away from the checkpoint desk turns it off", H.find("monitor: player 30 off %(left the operator desks%)") ~= nil)

-- 8. operators: list, test, the light's effect, off and on
H.command("cp_scanners", 0, { "list" })
H.run(H.now + 10)
check("r28: /cp_scanners list prints the latest scans", H.find("scanners:   #%d+ %d%d:%d%d:%d%d  Traveller 6 +DOCK 3  ·  GATE 1  CLEAR") ~= nil)
local f8 = #FX
H.command("cp_scanners", 0, { "effect", "ep1\\fx\\quest\\q306\\scenes\\q306_07_somi_duty_free\\q306_07_duty_free_scan.effect" })
H.run(H.now + 10)
H.command("cp_scanners", 0, { "test", "2", "1" })
H.run(H.now + 10)
check("r28: /cp_scanners test runs a scan at a gate with the light chosen by /cp_scanners effect", H.find("scanners: #%d+ player 0 %(.-%) scanned at dock 2, gate 1 %[test%]") ~= nil and
    (NOFX or (FX[f8 + 1] and FX[f8 + 1].effect:find("q306_07_duty_free_scan") ~= nil)))
H.command("cp_scanners", 0, { "off" })
H.run(H.now + 10)
local n8 = #CrystalPalace.recentScans(40)
H.run(H.now + 21000)
walk(7, 1, 0.0, -1.0, 1.0)
check("r28: /cp_scanners off: nobody is scanned", #CrystalPalace.recentScans(40) == n8)
H.command("cp_scanners", 0, { "on" })
H.run(H.now + 10)
walk(8, 1, 0.0, -1.0, 1.0)
check("r28: /cp_scanners on: scanning again", #CrystalPalace.recentScans(40) == n8 + 1)
H.command("cp_scanners", 0, { "status" })
H.run(H.now + 10)
check("r28: /cp_scanners status logs the counts", H.find("status: scanners on, 3 checkpoint%(s%), %d+ scan%(s%)") ~= nil)
H.run(H.now + 61000)
check("r28: a summary line a minute after anything happened", H.find("scanners: last minute: %d+ scan%(s%)") ~= nil)
check("r28: no errors in the server's tasks", (H.errors or 0) == 0, H.errors)
return results
end
return T
