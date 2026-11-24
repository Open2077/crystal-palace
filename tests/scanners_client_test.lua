-- crystal_palace client: the checkpoints' scanner in a player's game (client/scanners.lua, r28). Run by run_tests.py after
-- harness.lua and shared/station.lua, with client/scanners.lua. The palace's sound module (client/audio.lua's
-- CrystalPalace.sound) is a stand-in that records what it is asked to play; SCAN_CLIENT_MODE = "refused": it refuses.
local REFUSE = SCAN_CLIENT_MODE == "refused"
local played, released = {}, {}
local ME = { x = -14997.5, y = 10478.0, z = 15416.0 }
CrystalPalace.sound = {
    play3D = function(file, at, opts)
        if REFUSE then return nil, "page_failed" end
        played[#played + 1] = { file = file, at = at, opts = opts }
        return "w" .. #played
    end,
    destroy = function(h) released[#released + 1] = h end,
    output = function() return "the palace's page (Web Audio)" end,
}
Open77 = {
    character = { position = function() return ME.x, ME.y, ME.z end },
    time = { monotonic = function() return H.now / 1000 end },
}

local T = {}
function T.run()
local results = {}
local function check(name, cond, detail)
    results[#results + 1] = { name = name, ok = cond and true or false, detail = detail }
end
local G = { x = -14997.5, y = 10473.4, z = 15417.2 }
H.deliver("crystal_palace:scan", 0, { dock = 1, gate = 2, x = G.x, y = G.y, z = G.z, yaw = 0, file = "audio/checkpoint_scan.mp3",
    seconds = 1.85, volume = 0.85, full = 3.0, hear = 28.0, you = true, name = "Traveller 1", n = 1 })
H.run(H.now + 100)
if REFUSE then
    check("r28 client: a scanner the page will not play is logged with why", #played == 0 and
        H.find("scanners: scan #1 at dock 1, gate 2: the scanner did not play: page_failed") ~= nil)
else
    local p = played[1]
    check("r28 client: the scanner plays at the gate on the palace's page: the clip, full within 3 m, silent at 28 m",
        p ~= nil and p.file == "audio/checkpoint_scan.mp3" and p.at.x == G.x and p.at.y == G.y and p.at.z == G.z and
        p.opts.volume == 0.85 and p.opts.minDistance == 3.0 and p.opts.maxDistance == 28.0, p)
    check("r28 client: logged with the dock, the gate, whose scan, how far, where it plays",
        H.find("scanners: scan #1 at dock 1, gate 2 %(you%) 4%.8 m away: the scanner plays %(handle w1, the palace's page %(Web Audio%)%)") ~= nil,
        (select(2, H.find("scanners: scan #1"))))
    H.run(H.now + 3500)
    check("r28 client: the clip is let go once it has played", released[1] == "w1", released)
    H.deliver("crystal_palace:scan", 0, { dock = 3, gate = 1, x = G.x, y = G.y, z = G.z, file = "audio/checkpoint_scan.mp3",
        seconds = 1.85, you = false, name = "Traveller 6", n = 2 })
    H.run(H.now + 100)
    check("r28 client: another player's scan plays too, named", #played == 2 and H.find("scanners: scan #2 at dock 3, gate 1 %(Traveller 6%)") ~= nil)
end
H.deliver("crystal_palace:scan", 0, { dock = 1 })          -- nonsense: ignored
H.run(H.now + 100)
check("r28 client: no errors", (H.errors or 0) == 0, H.errors)
return results
end
return T
