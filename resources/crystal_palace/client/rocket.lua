-- Crystal Palace (client): the rocket ride between NCX Spaceport and the Sky Port, seen from inside the rocket (r42).
--
-- The owner (2026-12-28): "also the crystal palace shuttle ride has many issues", "also make the rocket ride acutual rocket
-- ride please add that aswell". Until r41 a flight was a line of messages in a cabin that never moved. Now the rider sits
-- by a window of a cabin that flies: the server names the flight (crystal_palace:rocket:ride: its way, its departure time,
-- the rider's seat), shared/rocket.lua says where the ship is at every moment, and this game carries it out, every frame:
--   * the cabin (one model, the one that stands in the docked ships), its window shades, its hatch, its 44 seats and its lights
--     are props of this game, put where the ship is;
--   * the rider's body goes along (Open77.travel.teleport; the server hides it and holds it still) straight under the view, and
--     the view -- a scripted camera on that body -- turns with the ship: on the mount the rider lies on their back;
--   * V: the window seat, the aisle, outside (the whole ship from off its side, its engines burning); the mouse looks round;
--   * the picture goes white in the clouds and black into space (the entry's glow and the clouds on the way down) while the ship
--     goes from over the city to orbit; the space sky is taken there (client/main.lua);
--   * at the dock the cabin that flew coincides with the one that is docked: the hatch opens, E stands the rider up in the
--     aisle of the docked cabin; down on the mount E steps out into the terminal. E twice in the flight skips to its end.
-- Other games near the pad see the launches and the landings (crystal_palace:rocket:flights): the ship, its fire, its smoke.
-- r42.1 (the owner, 2026-12-30: "im falling down to other seats when i take off in rocket make sure it anchors me to seat",
-- "also make sure the rocket ride is smooth all through"). What this game draws when (Open77's own measurements,
-- docs/research/webui-media-and-audio.md and Props::FollowLead, and this ride's log): a prop where it was put, in the same
-- frame; a body moved by travel.teleport too; the turn of a view on a body a frame later. r42 took the props for a frame late
-- and put the rider where the cabin had been the frame before: a frame's flight behind their seat, 4 m at full thrust. Now
-- each frame shows the place reckoned in the frame before -- the cabin, the ship and the rider together, the view's turn
-- given a frame ahead -- so the seat holds at any speed and any frame rate. The view's side of it is measured as the ship
-- flies and followed if a game draws it otherwise. The time is paced (client/ncart_rig.lua), after a hitch it catches up
-- gently, and the shaking is a slow rumble that fades out at a low frame rate.
-- Logged as "[crystal_palace] rocket: ..." in the game's Open77 log: every step, every refusal, what the ride looked like
-- (every 10 s and as a whole); /cp_rocket_client prints the state.
local VERSION = "0.42.1"
local DOC = "ui/rocket.rml"
local VIEWS = { "THE WINDOW", "THE AISLE", "OUTSIDE" }
local EYE_UP = 1.62                    -- the body's feet this far under the view
local PARK = 400.0                     -- what the view must not see now waits this far under the cabin (its own down): never in a window
local SKIP_MS = 4000
local LOST_AFTER = 3
local BUILD_DOWN = 60.0                -- the cabin is made this far under where the rider stands, then goes to the ship
local DRAW_WAIT_MS = 5000              -- ... and is waited for this long
local REVEAL_MAX = 6.0                 -- over the jump the picture stays veiled up to this much longer while the cabin is not drawn
local HOLD_FROM, HOLD_TO = 0.05, 1.9   -- after the jump the body stands still this long (s): the game brings the place in
local HOLD_MS = 200                    -- ... put back on its place this often
local PACE = { GAIN = 0.05, GAIN_HI = 0.05, KNEE = 1.0, MAX = 4.0, EMA = 0.15, DT_MAX = 0.25, RATE = 0.15 }     -- (RIG.pace: at most 15 % faster or slower)
local TM_EVERY_MS = 10000
local SEE_R = 2600.0                   -- others see a launch or a landing this close to the pad
local SMOKE_MS = 350

local RK = CrystalPalace and CrystalPalace.rocket
local RIG = CrystalPalace and CrystalPalace.rig
local CLK = CrystalPalace and CrystalPalace.clock
local L = CrystalPalace and CrystalPalace.layout and CrystalPalace.layout.rocket
local PR = type(Open77) == "table" and Open77.props or nil
local SFX = type(Open77) == "table" and Open77.sfx or nil
local VFX = type(Open77) == "table" and Open77.vfx or nil
local FR = type(Open77) == "table" and type(Open77.frames) == "table" and type(Open77.frames.set) == "function" and Open77.frames or nil
local propsOk = type(PR) == "table" and type(PR.create) == "function" and type(PR.setTransform) == "function"
    and type(PR.remove) == "function"

local S = { ride = nil, seen = {}, flights = {}, view = 1, stats = { rides = 0, props = 0, propFails = 0, smoke = 0, smokeFails = 0,
            sounds = 0, soundFails = 0, seen = 0 } }
CrystalPalace.rocketClient = S

local function log(fmt, ...)
    local ok, line = pcall(string.format, fmt, ...)
    print("[crystal_palace] rocket: " .. (ok and line or tostring(fmt)))
end
local function nowMs() return math.floor(tonumber(GetGameTimer()) or 0) end
local failNote = {}
local function failed(what, reason)
    local t = nowMs()
    if failNote[what] == nil or t - failNote[what] >= 60000 then
        failNote[what] = t
        log("%s failed: %s", what, tostring(reason))
    end
end
local function here()
    if type(Open77) ~= "table" or type(Open77.character) ~= "table" or type(Open77.character.position) ~= "function" then return nil end
    local ok, x, y, z = pcall(Open77.character.position)
    if ok and type(x) == "table" then return x.x, x.y, x.z end
    if ok and type(x) == "number" then return x, y, z end
    return nil
end
local function camApi()
    local C = type(Open77) == "table" and Open77.camera or nil
    if type(C) ~= "table" or type(C.create) ~= "function" or type(C.activate) ~= "function"
        or type(C.setTransform) ~= "function" then return nil end
    return C
end
local function travelApi()
    local TV = type(Open77) == "table" and Open77.travel or nil
    return type(TV) == "table" and type(TV.teleport) == "function" and TV or nil
end

if not RK or not RK.ok or not L or not RIG then
    log("%s: off (no %s in this build)", VERSION, not RIG and "client/ncart_rig.lua" or "rocket in shared/station.lua")
    return
end

--- the flight's time: seconds from its departure, by the palace's clock (else by the server's word when it began)
local function clockT(r)
    if r.byClock and CLK then return CLK.nowOrLocal() - r.T0 end
    return nowMs() / 1000.0 + r.base - r.T0
end

-- ------------------------------------------------------------------ the screen: the strip, the veils
local ui, uiWhy = nil, nil
local MODEL = { mode = "", big = "", text = "", sub = "", left = "", right = "", keys = "", pct = 0 }
local function doc()
    if ui then return ui end
    if type(Open77.ui) ~= "table" or type(Open77.ui.create) ~= "function" then uiWhy = "no NativeUI (Open77.ui) in this game" return nil end
    local model = {}
    for k, v in pairs(MODEL) do model[k] = v end
    local ok, d, why = pcall(Open77.ui.create, { document = DOC, layer = "menu", zIndex = 32, visible = false, models = { rocket = model } })
    if not ok or not d then uiWhy = tostring(ok and why or d) log("the flight's screen could not be made: %s", uiWhy) return nil end
    ui = d
    pcall(function()
        ui:onEvent("error", function(name, detail)
            log("screen: %s failed: %s", tostring(name), tostring(type(detail) == "table" and detail.message or detail))
        end)
    end)
    return ui
end
local shown = {}
local function strip(t)
    local d = doc()
    if not d then return end
    local out, any = {}, false
    for k, v in pairs(t) do if shown[k] ~= v then out[k], shown[k], any = v, v, true end end
    if any then pcall(function() d:merge("rocket", out) end) end
end

local veils = { white = 0.0, black = 0.0, glow = 0.0 }
--- a veil's opacity to `to` in ms (black as the rides' own fade: Open77's screen transitions are not in every game)
local function veil(layer, to, ms)
    local d = doc()
    if not d then return false end
    local from = veils[layer] or 0.0
    if from == to then return true end
    veils[layer] = to
    local ok, err = pcall(function()
        d:show()
        d:animate("#" .. layer, { from = { opacity = from }, to = { opacity = to }, duration = math.max(0.02, ms / 1000.0), easing = "linear" })
    end)
    if not ok then failed("the picture's " .. layer .. " veil", err) end
    return ok
end
local function veilsOff(ms) for k in pairs(veils) do veil(k, 0.0, ms or 300) end end
local function hideSoon(ms)
    SetTimeout(ms or 600, function() if not S.ride and ui then pcall(function() ui:hide() end) end end)
end

-- ------------------------------------------------------------------ sounds
local function sfx(ev, what)
    if not SFX or type(SFX.play) ~= "function" then return nil end
    local ok, h, why = pcall(SFX.play, ev, { tag = "crystal_palace_rocket", unique = true })
    if ok and h then S.stats.sounds = S.stats.sounds + 1 return h end
    S.stats.soundFails = S.stats.soundFails + 1
    failed("the sound " .. ev .. " (" .. tostring(what) .. ")", ok and why or h)
    return nil
end
local function sfxStop(h) if h and SFX and type(SFX.stop) == "function" then pcall(SFX.stop, h) end end
local function clip(file, opts, at)
    local SND = CrystalPalace.sound
    if type(SND) ~= "table" then return nil end
    local ok, h, why
    if at then ok, h, why = pcall(SND.play3D, file, at, opts) else ok, h, why = pcall(SND.play2D, file, opts) end
    if ok and h then S.stats.sounds = S.stats.sounds + 1 return h end
    S.stats.soundFails = S.stats.soundFails + 1
    failed("the clip " .. file, ok and why or h)
    return nil
end
local function clipStop(h) if h and type(CrystalPalace.sound) == "table" then pcall(CrystalPalace.sound.destroy, h) end end

--- the game's own events of its shuttle (Phantom Liberty's ride to the Moon), and the palace's clips (audio/rocket_*.mp3)
local EV = { cabin = "amb_q203_space_shuttle_cockpit", devices = "amb_q203_space_shuttle_devices",
             hatchOpen = "dev_doors_space_shuttle_open", hatchShut = "dev_doors_space_shuttle_close",
             air = "q203_sc_06_decompression_steam", airlock = "amb_q201_space_station_roomtone_airlock_01" }
--- what sounds when: at (s on the flight's time), file or event; len: a clip's length (a rider who comes in late hears it from there)
local CUES = {
    up = { { at = -60.0, ev = "cabin", keep = true }, { at = -10.0, file = "audio/rocket_count.mp3", len = 10.4, vol = 0.45 },
           { at = -3.4, file = "audio/rocket_launch.mp3", len = 38.0, vol = 0.6 },
           { at = RK.JUMP.up + 4.0, file = "audio/rocket_cabin.mp3", len = 60.0, vol = 0.35 },
           { at = RK.T1.up - 32.0, file = "audio/rocket_thrusters.mp3", len = 3.2, vol = 0.45 },
           { at = RK.T1.up - RK.IN.SHADE0, file = "audio/rocket_shades.mp3", len = 3.4, vol = 0.5 },
           { at = RK.T1.up - 9.0, file = "audio/rocket_thrusters.mp3", len = 3.2, vol = 0.5 },
           { at = RK.T1.up - 0.15, file = "audio/rocket_dock.mp3", len = 3.0, vol = 0.9 },
           { at = RK.T1.up + 0.5, ev = "air" }, { at = RK.T1.up + 1.0, ev = "hatchOpen" } },
    down = { { at = -60.0, ev = "cabin", keep = true }, { at = -8.0, ev = "hatchShut" }, { at = -0.2, file = "audio/rocket_dock.mp3", len = 3.0, vol = 0.7 },
             { at = 0.6, file = "audio/rocket_thrusters.mp3", len = 3.2, vol = 0.5 }, { at = 3.0, file = "audio/rocket_cabin.mp3", len = 60.0, vol = 0.35 },
             { at = RK.OUT.SHADE0, file = "audio/rocket_shades.mp3", len = 3.4, vol = 0.5 },
             { at = 14.0, file = "audio/rocket_thrusters.mp3", len = 3.2, vol = 0.35 },
             { at = RK.OUT.BURN - 0.4, file = "audio/rocket_burn.mp3", len = 15.0, vol = 0.5 },
             { at = RK.JUMP.down + 0.5, file = "audio/rocket_landing.mp3", len = 35.0, vol = 0.6 } },
}
local function cuesStep(r, t)
    r.cue = r.cue or 1
    local list = CUES[r.dir]
    while list[r.cue] and t >= list[r.cue].at do
        local c = list[r.cue]
        r.cue = r.cue + 1
        if c.ev then
            if c.keep or t - c.at < 1.5 then
                local h = sfx(EV[c.ev], c.ev)
                if c.keep and h then r.sounds[#r.sounds + 1] = { ev = h } end
            end
        elseif t - c.at < c.len - 0.5 then
            local h = clip(c.file, { volume = c.vol, offset = math.max(0.0, t - c.at) })
            if h then r.sounds[#r.sounds + 1] = { clip = h } end
        end
    end
end
local function soundsOff(r)
    for _, s in ipairs(r.sounds or {}) do
        if s.ev then sfxStop(s.ev) end
        if s.clip then clipStop(s.clip) end
    end
    r.sounds = {}
end

-- ------------------------------------------------------------------ the props: the cabin, the ship
local function make(o, what)
    local ok, id, why = pcall(PR.create, o)
    if ok and id then S.stats.props = S.stats.props + 1 return id end
    S.stats.propFails = S.stats.propFails + 1
    failed("making " .. what, ok and why or id)
    return nil
end
local function put(id, x, y, z, yaw, pitch, roll)
    local ok, done, why = pcall(PR.setTransform, id, { position = { x = x, y = y, z = z }, yaw = yaw, pitch = pitch, roll = roll })
    if not ok or done == false then failed("moving the ship", ok and why or done) end
    return ok and done ~= false
end
local function gone(id) if id then pcall(PR.remove, id) end end

local SEAM, LEAF_X = (L.portal[1] + L.portal[2]) / 2.0, L.wall + 0.055       -- the hatch: its two leaves' seam, their plane behind the wall
--- the cabin round the rider: every part with its place in the cabin (x, y, z) and its turn about the cabin's up (yaw)
local function cabinMake(at)
    local parts = {}
    local function part(model, x, y, z, yaw, what, extra)
        local o = { model = model, position = { x = at.x, y = at.y, z = at.z }, yaw = 0.0, pitch = 0.0, roll = 0.0, collision = false }
        for k, v in pairs(extra or {}) do o[k] = v end
        local id = make(o, what)
        if id then parts[#parts + 1] = { id = id, x = x, y = y, z = z, yaw = yaw, kind = what } end
        return id
    end
    local M = L.models
    local shell = part(M.cabin, 0.0, 0.0, 0.0, 0.0, "the cabin")
    part(M.shades, 0.0, 0.0, 0.0, 0.0, "the shades")
    part(M.leaf, LEAF_X, SEAM, 0.0, 90.0, "the hatch's fore leaf")
    part(M.leaf, LEAF_X, SEAM, 0.0, -90.0, "the hatch's aft leaf")
    for _, y in ipairs(L.rows) do
        for _, c in ipairs({ "A", "B", "C", "D" }) do if L.cols[c] then part(M.seat, L.cols[c], y, 0.0, 0.0, "a seat", { appearance = "default" }) end end
    end
    for _, y in ipairs(L.lights) do
        part("light", 0.0, y, L.lightZ, 0.0, "a light", { kind = "light", light = { color = { x = 1.0, y = 0.72, z = 0.46 }, intensity = 650.0,
                                                                                    radius = 7.0, spot = false, enabled = true } })
    end
    return parts, shell
end
--- the cabin at pose p
local function cabinPut(parts, p)
    local rx, ry, rz, fx, fy, fz, ux, uy, uz = RK.axes(p.yaw, p.pitch, p.roll)
    local turns = {}
    local up, slide = L.shadeUp * p.shades, (L.leaf[1] - 0.02) * p.hatch
    for _, q in ipairs(parts) do
        local x, y, z = q.x, q.y, q.z
        if q.kind == "the shades" then z = z + up
        elseif q.kind == "the hatch's fore leaf" then y = y + slide
        elseif q.kind == "the hatch's aft leaf" then y = y - slide end
        local w = turns[q.yaw]
        if not w then
            if q.yaw == 0.0 then w = { p.yaw, p.pitch, p.roll }
            else
                local c, s = math.cos(math.rad(q.yaw)), math.sin(math.rad(q.yaw))
                w = { RK.angles(rx * c + fx * s, ry * c + fy * s, rz * c + fz * s, fx * c - rx * s, fy * c - ry * s, fz * c - rz * s, ux, uy, uz) }
            end
            turns[q.yaw] = w
        end
        local lights = q.kind == "a light" and p.state == "docked"          -- docked: the docked cabin's own lights are on
        if lights then z = z - PARK end
        put(q.id, p.x + rx * x + fx * y + ux * z, p.y + ry * x + fy * y + uy * z, p.z + rz * x + fz * y + uz * z, w[1], w[2], w[3])
    end
end
local function cabinGone(parts) for _, q in ipairs(parts or {}) do gone(q.id) end end

local SHIP = { model = "ep1\\vehicles\\special\\orbital_air_rocket_basic_01.ent", appearance = "orbital_air_rocket_default" }
local FLAME_IN = 34.0                  -- with the engines off the fire is this far up in the ship; it comes out as they start
--- the whole ship and its engines' fire
local function shipMake(at)
    local o = {}
    o.ship = make({ kind = "prop", model = SHIP.model, appearance = SHIP.appearance, position = { x = at.x, y = at.y, z = at.z },
                    yaw = 0.0, pitch = 0.0, roll = 0.0, collision = false }, "the ship")
    o.fire = make({ model = L.models.flame, position = { x = at.x, y = at.y, z = at.z }, yaw = 0.0, pitch = 0.0, roll = 0.0, collision = false },
        "the engines' fire")
    return o
end
--- ... at pose p; away: PARK under the cabin. The fire flickers by turning a third of a turn
local function shipPut(o, p, away)
    local x, y, z, yaw, pitch, roll = RK.ship(p)
    if away then
        local _, _, _, _, _, _, ux, uy, uz = RK.axes(p.yaw, p.pitch, p.roll)
        x, y, z = x - ux * PARK, y - uy * PARK, z - uz * PARK
    end
    if o.ship then put(o.ship, x, y, z, yaw, pitch, roll) end
    if o.fire then
        local rx, ry, rz, fx, fy, fz, ux, uy, uz = RK.axes(p.yaw, p.pitch, p.roll)
        o.turn = ((o.turn or 0) + 1) % 3
        local a = math.rad(120.0 * o.turn)
        local c, s = math.cos(a), math.sin(a)
        -- the ship's own axes: x the cabin's up, y its right, z its nose
        local f = (p.fire or 0.0)
        local back = FLAME_IN * (1.0 - f) - 1.2 * (o.turn - 1) * f
        if f <= 0.02 and not away then x, y, z = x - ux * PARK, y - uy * PARK, z - uz * PARK end      -- the engines off
        put(o.fire, x + fx * back, y + fy * back, z + fz * back,
            RK.angles(ux * c + rx * s, uy * c + ry * s, uz * c + rz * s, rx * c - ux * s, ry * c - uy * s, rz * c - uz * s, fx, fy, fz))
    end
end
local function shipGone(o) if o then gone(o.ship) gone(o.fire) end end

--- has the game drawn these props (Open77.props.list)? true, false, or nil (no way to tell)
local function drawn(ids)
    if type(PR.list) ~= "function" then return nil end
    local ok, list = pcall(PR.list)
    if not ok or type(list) ~= "table" then return nil end
    local want, n = {}, 0
    for _, id in ipairs(ids) do if id then want[tostring(id)] = true n = n + 1 end end
    for _, e in ipairs(list) do
        if type(e) == "table" and want[tostring(e.id)] and (e.rendered or e.failed) then want[tostring(e.id)] = nil n = n - 1 end
    end
    return n == 0
end

-- ------------------------------------------------------------------ smoke and steam (the game's own effects), seen from outside
local function puff(name, x, y, z, seconds)
    if type(VFX) ~= "table" or type(VFX.play) ~= "function" then return end
    local ok, h, why = pcall(VFX.play, name, { position = { x = x, y = y, z = z }, orientation = { x = 0, y = 0, z = 0, w = 1 }, duration = seconds })
    if ok and h then S.stats.smoke = S.stats.smoke + 1 else S.stats.smokeFails = S.stats.smokeFails + 1 failed("the effect " .. name, ok and why or h) end
end
--- the smoke of a ship at pose p with its engines on: round the mount while it is near the ground, its trail as it goes
local function smoke(o, p)
    if p.place ~= "city" or (p.fire or 0) < 0.15 then return end
    local now = nowMs()
    if o.smokeAt and now - o.smokeAt < SMOKE_MS then return end
    o.smokeAt = now
    local P = RK.PAD
    local x, y, z = RK.ship(p)
    if (p.alt or 0) < 160.0 and now - (o.steamAt or -10000) >= 1500 then
        o.steamAt = now
        for k = 0, 2 do
            local a = math.rad(120.0 * k + (now % 360))
            puff("steam.column", P.x + 20.0 * math.cos(a), P.y + 20.0 * math.sin(a), P.z - 3.0, 9)
        end
        puff("weather.dust", P.x, P.y, P.z, 6)
    end
    local _, _, _, fx, fy, fz = RK.axes(p.yaw, p.pitch, p.roll)
    puff("fire.gas", x - fx * 2.0, y - fy * 2.0, z - fz * 2.0, 0.8)
    if p.state ~= "pad" then puff("race.flare.smoke", x - fx * 22.0, y - fy * 22.0, z - fz * 22.0, 6) end
end

-- ------------------------------------------------------------------ the view
--- where the view stands with the ship at pose p (world), and how it is turned (a quaternion): t is the flight's time (the shaking's)
local function standAt(r, p, t)
    local lk = r.look or { yaw = 0.0, up = 0.0 }
    local k = (p.shake or 0.0) * (r.calm or 1.0)
    local v = r.view
    if v == 3 and r.outOk then
        local x, y, z, yaw, up = RK.chase(p)
        local q = 0.25 * k
        local sy, sp = RK.shaking(t, q)
        local a1, a2, a3, a4, a5, a6, a7, a8, a9 = RK.axes(yaw + lk.yaw + sy, up + lk.up + sp, 0.0)
        return x, y, z, { RK.quat(a1, a2, a3, a4, a5, a6, a7, a8, a9) }
    end
    local sy, sp, sr, sx, sz = RK.shaking(t, k)
    local ex, ey, ez, yaw, up
    if v == 2 then ex, ey, ez, yaw, up = 0.0, -12.4, 1.62, 0.0, -4.0
    else
        ex, ey, ez = r.seatX + RK.EYE.x, r.seatY + RK.EYE.y, RK.EYE.z
        yaw, up = (r.seatX >= 0 and -1.0 or 1.0) * 72.0, -3.0
    end
    local x, y, z = RK.point(p, ex + sx, ey, ez + sz)
    -- the shaking rolls the head as well: the look, then its own small roll
    local rx, ry, rz, fx, fy, fz, ux, uy, uz = RK.look(p, yaw + lk.yaw + sy, up + lk.up + sp)
    local c, s = math.cos(math.rad(sr)), math.sin(math.rad(sr))
    return x, y, z, { RK.quat(rx * c - ux * s, ry * c - uy * s, rz * c - uz * s, fx, fy, fz, ux * c + rx * s, uy * c + ry * s, uz * c + rz * s) }
end

local puppetHidden = false
local function hidePuppet(hide)
    local P = type(Open77) == "table" and Open77.players or nil
    if type(P) ~= "table" or type(P.setLocalPuppetVisible) ~= "function" or hide == puppetHidden then return end
    local ok, res, why = pcall(P.setLocalPuppetVisible, not hide)
    if ok and res ~= false then puppetHidden = hide
    else log("the avatar could not be %s: %s", hide and "hidden" or "shown again", tostring(ok and why or res)) end
end
local function holdTurn(r, on)
    local P = type(Open77) == "table" and Open77.players or nil
    if type(P) ~= "table" or type(P.freezeRotation) ~= "function" or (not on and not r.turnHeld) then return end
    local ok, res, why = pcall(P.freezeRotation, on)
    if ok and res ~= false then r.turnHeld = on elseif on then failed("keeping the mouse from turning the body", ok and why or res) end
end

local function hold(C, r)
    local st = type(C.cameras) == "function" and C.cameras() or nil
    return type(st) == "table" and st.held and st.activeCamera == r.cam
end
local function activate(C, r, tries)
    local last
    for _ = 1, tries or 6 do
        local ok, res, why = pcall(C.activate, r.cam, { blendMs = 0 })
        if ok and res then return true end
        last = tostring(ok and why or res)
        if not last:find("camera_unavailable", 1, true) then break end         -- (a change of perspective under way: again)
        Wait(150)
    end
    return false, last
end

--- the body straight under the view; false when the game refused the move
local function bodyPut(r, TV, x, y, z)
    local ok, res, why = pcall(TV.teleport, x, y, z - EYE_UP, 0.0)
    if not ok or res == false then
        r.tpFails = (r.tpFails or 0) + 1
        r.tpWhy = tostring(ok and why or res)
        failed("moving the body with the ship", r.tpWhy)
        return false
    end
    r.tpFails = 0
    r.eye = { x = x, y = y, z = z }
    return true
end
local function camTurn(r, C, q)
    local o = r.camQ
    if o and math.abs(o[1] - q[1]) + math.abs(o[2] - q[2]) + math.abs(o[3] - q[3]) + math.abs(o[4] - q[4]) < 2e-5 then return end
    local ok, res, why = pcall(C.setTransform, r.cam, { position = { x = 0.0, y = 0.0, z = EYE_UP }, rotation = { x = q[1], y = q[2], z = q[3], w = q[4] } })
    if not ok or res == false then failed("turning the view", ok and why or res) return end
    r.camQ = q
end

-- ------------------------------------------------------------------ what a flight looked like (the log)
local function tmNew()
    return { n = 0, frameMax = 0, slow = 0, offMax = 0.0, offSum = 0.0, offN = 0, stepMax = 0.0, turnMax = 0.0, since = nowMs(), paceOff = 0.0 }
end
local function tmReport(r, final)
    local m = final and r.tmAll or r.tm
    if m.n == 0 then return end
    log("flight #%s: %s: %d frame(s), the longest %d ms, %d over 100 ms; the drawn eye at most %.3f m off its place in the cabin (%.3f m on average, "
        .. "%d looked at), the ship's largest step %.1f m a frame; it turned at most %.1f degrees a second; the paced time at most %.0f ms off the "
        .. "clock; view %s, looked round %.0f degrees; %s; props %s", tostring(r.id), final and "the whole flight" or ("the last %.0f s"):format((nowMs() - m.since) / 1000),
        m.n, m.frameMax, m.slow, m.offMax, m.offN > 0 and m.offSum / m.offN or 0.0, m.offN, m.stepMax, m.turnMax, m.paceOff * 1000, VIEWS[r.view],
        r.look and r.look.turned or 0.0, RIG.drawnReport(r.drawn),
        S.propsLate and "taken for a frame late (/cp_rocket_sync 2)" or "in their own frame")
    if not final then r.tm = tmNew() end
end
--- which of the last frames' moves and turns the game drew (Open77.camera.view: the camera of the frame before this one), and
--- how far the drawn eye was off its seat in the cabin as put there
local function measure(r, C, p, t, fms, gap)
    local vp, vf = nil, nil
    if type(C.view) == "function" then
        local ok, v = pcall(C.view)
        vp = ok and type(v) == "table" and type(v.position) == "table" and type(v.position.x) == "number" and v.position or nil
        vf = vp and type(v.forward) == "table" and type(v.forward.x) == "number" and v.forward or nil
    end
    local telling = vp and r.seatAt and (r.quiet or 0) <= 0
    local off = telling and RIG.d3(vp, r.seatAt) or nil
    for _, m in ipairs({ r.tm, r.tmAll }) do
        m.n = m.n + 1
        m.frameMax = math.max(m.frameMax, fms)
        if fms > 100 then m.slow = m.slow + 1 end
        m.paceOff = math.max(m.paceOff, math.abs(gap))
        local q = r.lastP
        if q and q.place == p.place and p.t - q.t > 0.004 then
            local dt = p.t - q.t
            m.turnMax = math.max(m.turnMax, (math.abs(RK.wrap180(p.pitch - q.pitch)) + math.abs(RK.wrap180(p.yaw - q.yaw)) * math.cos(math.rad(p.pitch))) / dt)
            m.stepMax = math.max(m.stepMax, math.sqrt((p.x - q.x) ^ 2 + (p.y - q.y) ^ 2 + (p.z - q.z) ^ 2))
        end
        if off then
            m.offN, m.offSum = m.offN + 1, m.offSum + off
            m.offMax = math.max(m.offMax, off)
        end
    end
    if telling then
        RIG.drawnLook(r.drawn, vp, vf, function(what, lag, votes, of)
            log("flight #%s: this game draws the %s %s (%d of %d frames that tell): followed", tostring(r.id), what == "body" and "body's move" or "view's turn",
                lag == 0 and "in the frame it is given" or ("%d frame(s) later"):format(lag), votes, of)
        end)
    end
    r.quiet = math.max(0, (r.quiet or 0) - 1)
end

-- ------------------------------------------------------------------ the strip's words
local function keysOf(r, p)
    if r.arrived then return r.dir == "up" and "E  STAND UP     V  VIEW     MOUSE  LOOK" or "E  STEP OUT     V  VIEW     MOUSE  LOOK" end
    return ("V  VIEW (%s)     MOUSE  LOOK     E E  SKIP THE FLIGHT"):format(VIEWS[(r.view == 3 and not r.outOk) and 1 or r.view])
end
local function clock(t)
    if t < 0 then return ("T-%d"):format(math.ceil(-t)) end
    return ("T+%d:%02d"):format(math.floor(t / 60), math.floor(t % 60))
end
local function words(r, p, t)
    local now = nowMs()
    if r.wordsAt and now - r.wordsAt < 120 then return end
    r.wordsAt = now
    local m, i = RK.mark(r.dir, t)
    if i ~= r.markN then
        r.markN = i
        if m then log("flight #%s: %s %s -- %s", tostring(r.id), clock(t), m.text, m.sub) end
    end
    local right
    if p.place == "city" then right = ("%s m   %d km/h"):format(tostring(math.max(0, math.floor((p.alt or 0) + 0.5))), math.floor((p.v or 0) * 3.6 + 0.5))
    elseif (p.togo or 0) > 0.05 then right = ("%s %d m   %d km/h"):format(r.dir == "up" and "DOCK 1 IN" or "FROM THE PALACE", math.floor(p.togo + 0.5), math.floor((p.v or 0) * 3.6 + 0.5))
    else right = "SKY PORT, DOCK 1" end
    local T1 = RK.T1[r.dir]
    strip({ mode = "ride", big = (t < 0 and t >= -10.0) and tostring(math.ceil(-t)) or "", text = m and m.text or "", sub = m and m.sub or "",
            left = clock(math.min(t, T1)), right = right, keys = keysOf(r, p),
            pct = math.floor(math.max(0.0, math.min(1.0, (t + 15.0) / (T1 + 15.0))) * 200 + 0.5) / 2 })
end

-- ------------------------------------------------------------------ the flight
local flightOff
local function sky(on, why)
    if type(CrystalPalace.skyHold) == "function" then CrystalPalace.skyHold(on, why)
    elseif on ~= nil then failed("the space sky", "client/main.lua has no skyHold") end
end

--- the veils as the time passes them; the last one (reveal) waits for the cabin to be drawn where the ship is now
local function veilsStep(r, t)
    local list = RK.VEILS[r.dir]
    r.veilN = r.veilN or 1
    while list[r.veilN] and t >= list[r.veilN].at do
        local v = list[r.veilN]
        if v.reveal then
            local d = drawn({ r.shell, r.out and r.view == 3 and r.out.ship or nil })
            if d == false and t < v.at + REVEAL_MAX then
                if not r.lateNote then r.lateNote = true log("flight #%s: the cabin is not drawn %.1f s after the jump: the picture stays veiled", tostring(r.id), t - RK.JUMP[r.dir]) end
                return
            end
            log("flight #%s: the picture back %.1f s after the jump (the cabin %s)", tostring(r.id), t - RK.JUMP[r.dir],
                d == nil and "drawn or not: this game cannot tell" or d and "drawn" or "NOT drawn")
        end
        r.veilN = r.veilN + 1
        if t - v.at < 20.0 then veil(v.layer, v.to, v.ms) end
    end
end

local function frame(r, C, TV)
    local Tc = clockT(r)
    local t = RIG.pace(r.pace, Tc, nowMs(), PACE)
    local p = RK.at(r.dir, t)
    r.calm = RIG.calm(r.calm, r.pace.dt)                       -- (the shaking: none at a low frame rate, where it is a jitter)
    local fms = nowMs() - (r.frameAt or nowMs())
    r.frameAt = nowMs()
    -- outside only where the ship is alone (at the dock another lies in its place)
    local out = not RK.nearDock(p)
    if out ~= r.outOk then
        r.outOk = out
        if r.view == 3 then
            log("flight #%s: the view %s", tostring(r.id), out and "outside again" or "inside for the docking")
            r.quiet = 3
        end
    end
    if RIG.lookStep(r.look, nowMs(), 165.0, -75.0, 75.0) and not r.lookSaid then
        r.lookSaid = true
        log("flight #%s: looking round by %s", tostring(r.id), tostring(r.look.src))
    end
    veilsStep(r, t)
    cuesStep(r, t)
    words(r, p, t)
    local J = RK.JUMP[r.dir]
    if not r.jumped and t >= J then
        r.jumped = true
        r.quiet = 4
        sky(r.dir == "up", r.dir == "up" and "the rocket in orbit" or "the rocket back over the city")
        log("flight #%s: %s (%.1f s): the body %s", tostring(r.id), r.dir == "up" and "out of the clouds into orbit" or "out of orbit into the clouds", t,
            ("put at %.0f %.0f %.0f"):format(p.x, p.y, p.z))
    end
    measure(r, C, p, t, fms, Tc - t)
    -- this frame shows q, the place reckoned in the frame before: the cabin, the ship and the rider there, the view turned for
    -- it already; the turn given now is p's, drawn with it in the next frame
    local q, qt = r.lastP or p, r.lastP and r.t or t
    local ex, ey, ez, turn, _
    if t >= J + HOLD_FROM and t < J + HOLD_TO then            -- behind the veil: standing still where the ship comes out of it
        if not r.heldAt then r.heldP = RK.at(r.dir, J + HOLD_TO + 0.1) end
        ex, ey, ez, turn = standAt(r, r.heldP, t)
        if not r.stopBody and (not r.heldAt or nowMs() - r.heldAt >= HOLD_MS) then
            r.heldAt = nowMs()
            bodyPut(r, TV, ex, ey, ez)
        end
        p, q = r.heldP, r.heldP
        if r.quiet < 3 then r.quiet = 3 end
    else
        r.heldAt = nil
        -- (a game that draws a body's move a frame later gets it a frame earlier; one that draws the turn at once gets q's)
        local late = r.drawn.eye.use >= 1
        ex, ey, ez = standAt(r, late and p or q, late and t or qt)
        if not r.stopBody then bodyPut(r, TV, ex, ey, ez) end
        local soon = r.drawn.fwd.use == 0
        _, _, _, turn = standAt(r, soon and q or p, soon and qt or t)
    end
    camTurn(r, C, turn)
    local props = S.propsLate and p or q                      -- (/cp_rocket_sync 2: a game that draws props a frame late)
    cabinPut(r.cabin, props)
    local outside = r.view == 3 and r.outOk
    shipPut(r.out, props, not outside)
    if outside then smoke(r.out, q) end
    -- what was given in this frame, for the next one's look at what was drawn; seatAt: the eye's place in the cabin shown now (q's:
    -- a game that draws props a frame late shows what it was given in the frame before, that is q again)
    local sx, sy, sz = standAt(r, q, qt)
    r.seatAt = { x = sx, y = sy, z = sz }
    RIG.drawnAdd(r.drawn, not r.stopBody and { x = ex, y = ey, z = ez } or nil, RIG.forward(turn))
    if FR then
        local ok, done, why = pcall(FR.set, RK.frameName(r.key), { x = p.x, y = p.y, z = p.z, yaw = p.yaw, pitch = p.pitch, roll = p.roll })
        if not ok or done == false then failed("the cabin's frame for its riders", ok and why or done) end
    end
    r.lastP, r.t = p, t
    if t >= RK.T1[r.dir] and not r.arrived then
        r.arrived = nowMs()
        log("flight #%s: %s after %.1f s: E %s", tostring(r.id), r.dir == "up" and "docked at the Sky Port" or "down on the mount", t,
            r.dir == "up" and "stands up" or "steps out")
    end
end

local function loop(r)
    local C, TV = camApi(), travelApi()
    local lastCheck, misses = 0, 0
    r.looping = true
    while S.ride == r and not r.off do
        local ok, err = pcall(frame, r, C, TV)
        if not ok then failed("a frame of the flight", err) end
        if (r.tpFails or 0) >= 5 and not r.lost then
            r.lost = true
            log("flight #%s: this game does not move the body (%s): the server ends the flight", tostring(r.id), tostring(r.tpWhy))
            TriggerServerEvent("crystal_palace:rocket:lost", { id = r.id, why = "the body: " .. tostring(r.tpWhy) })
        end
        if nowMs() - r.tm.since >= TM_EVERY_MS then tmReport(r, false) end
        if nowMs() - lastCheck >= 500 and not r.lost then
            lastCheck = nowMs()
            if not hold(C, r) then
                local okA, why = activate(C, r, 1)
                r.quiet = 3
                if okA then
                    misses = 0
                    r.retaken = (r.retaken or 0) + 1
                    log("flight #%s: the view was taken back into the ship (%d)", tostring(r.id), r.retaken)
                else
                    misses = misses + 1
                    if misses >= LOST_AFTER then
                        r.lost = true
                        log("flight #%s: the view is lost (%s): the server ends the flight", tostring(r.id), tostring(why))
                        TriggerServerEvent("crystal_palace:rocket:lost", { id = r.id, why = "the view: " .. tostring(why) })
                    end
                end
            else misses = 0 end
        end
        if (r.t or 0) > RK.T1[r.dir] + 180.0 then
            log("flight #%s: no word from the server %.0f s after the arrival: letting go", tostring(r.id), r.t - RK.T1[r.dir])
            flightOff(r, "no end from the server")
            S.ride = nil
            strip({ mode = "" })
            veilsOff()
            hideSoon()
            return
        end
        Wait(CrystalPalace.frameMs or 0)
    end
    r.looping = false
end

--- the view back to the player, this game's cabin and ship gone
flightOff = function(r, why)
    if not r or r.off then return end
    r.off = true
    r.stopBody = true
    local C = camApi()
    if C and r.cam then
        if hold(C, r) and type(C.deactivate) == "function" then pcall(C.deactivate, { blendMs = 0 }) end
        if type(C.destroy) == "function" then pcall(C.destroy, r.cam) end
    end
    r.cam = nil
    soundsOff(r)
    cabinGone(r.cabin)
    shipGone(r.out)
    r.cabin, r.out = {}, nil
    if FR and type(FR.clear) == "function" then pcall(FR.clear, RK.frameName(r.key)) end
    holdTurn(r, false)
    hidePuppet(false)
    sky(nil, "the flight is over")
    log("flight #%s: the view in the ship let go (%s), %d time(s) taken back", tostring(r.id), tostring(why), r.retaken or 0)
    if r.tmAll then tmReport(r, true) end
end

--- the server's start of a flight: the cabin made, the body and the view in it. true, or false and why
local function flightOn(r)
    local C, TV = camApi(), travelApi()
    if not C then return false, "this game has no scripted cameras (Open77.camera)" end
    if not TV then return false, "this game has no Open77.travel.teleport" end
    if not propsOk then return false, "this game has no local props (Open77.props)" end
    local _, _, sx, sy = RK.seat(r.seatName)
    if not sx then return false, "no such seat: " .. tostring(r.seatName) end
    r.seatX, r.seatY = sx, sy
    if CLK and type(CLK.want) == "function" then CLK.want("rocket", true) end
    -- the cabin made under the rider's feet, out of sight, and drawn before the body moves (a body moved every frame holds
    -- new props back)
    local hx, hy, hz = here()
    if not hx then return false, "no position in this game yet" end
    local at = { x = hx, y = hy, z = hz - BUILD_DOWN }
    local t0 = nowMs()
    r.cabin, r.shell = cabinMake(at)
    r.out = shipMake({ x = hx, y = hy, z = hz - 260.0 })
    if not r.shell then return false, "the cabin could not be made (is the palace's world package in this game?)" end
    cabinPut(r.cabin, { x = at.x, y = at.y, z = at.z, yaw = 0.0, pitch = 0.0, roll = 0.0, shades = 1.0, hatch = 0.0 })
    local ids = {}
    for _, q in ipairs(r.cabin) do ids[#ids + 1] = q.id end
    if r.out.ship then ids[#ids + 1] = r.out.ship end
    while drawn(ids) == false and nowMs() - t0 < DRAW_WAIT_MS do Wait(50) end
    local d = drawn(ids)
    log("flight #%s: the cabin made: %d props%s, %s after %d ms", tostring(r.id), #r.cabin, r.out.ship and " and the ship" or " (no ship)",
        d == nil and "this game cannot say whether they are drawn" or d and "all drawn" or "NOT all drawn", nowMs() - t0)
    if S.ride ~= r then return false, "ended before it began" end
    r.byClock = CLK ~= nil and type(CLK.synced) == "function" and CLK.synced() == true
    r.pace, r.tm, r.tmAll, r.look, r.drawn = RIG.paceNew(), tmNew(), tmNew(), RIG.lookNew(nowMs()), RIG.drawnNew()
    r.view, r.outOk, r.quiet = S.view, true, 6
    local t = clockT(r)
    local p = RK.at(r.dir, t)
    r.outOk = not RK.nearDock(p)
    cabinPut(r.cabin, p)
    shipPut(r.out, p, true)
    r.lastP, r.t = p, t
    if r.dir == "down" then sky(true, "the flight begins at the palace") end
    local x, y, z, q = standAt(r, p, t)
    if not bodyPut(r, TV, x, y, z) then return false, "this game's move of the body refused: " .. tostring(r.tpWhy) end
    local ok, id, err = pcall(C.create, { attachTo = 0, offset = { x = 0.0, y = 0.0, z = EYE_UP }, rotation = { x = q[1], y = q[2], z = q[3], w = q[4] }, fov = 74 })
    if not ok or not id then return false, "create: " .. tostring(ok and err or id) end
    r.cam, r.camQ = id, q
    t0 = nowMs()                                          -- the body there (the move is the next frame's) before the view
    while nowMs() - t0 < 1500 do
        local bx, by, bz = here()
        if bx and (bx - x) ^ 2 + (by - y) ^ 2 + (bz - (z - EYE_UP)) ^ 2 < 1.0 then break end
        bodyPut(r, TV, x, y, z)
        Wait(CrystalPalace.frameMs or 0)
    end
    local okA, whyA = activate(C, r, 20)
    if not okA then return false, "activate: " .. tostring(whyA) end
    holdTurn(r, true)
    hidePuppet(true)
    r.frameAt = nowMs()
    CreateThread(function() loop(r) end)
    log("flight #%s: aboard, seat %s (%s), %.1f s before the %s; the time by %s; %s", tostring(r.id), r.seatName, VIEWS[r.view],
        -t, r.dir == "up" and "lift-off" or "undocking", r.byClock and "the palace's clock" or "the server's word when it began",
        FR and "the other riders seen (Open77.frames)" or "riders unseen by each other (no Open77.frames)")
    return true
end

RegisterNetEvent("crystal_palace:rocket:ride", function(msg)
    if type(msg) ~= "table" then return end
    if msg.op == "start" then
        if S.ride then flightOff(S.ride, "a new flight") end
        if CrystalPalace.flightsClient and type(CrystalPalace.flightsClient.close) == "function" then pcall(CrystalPalace.flightsClient.close, "the flight") end
        local r = { id = msg.id, key = tostring(msg.key or msg.id), dir = msg.dir == "down" and "down" or "up", T0 = tonumber(msg.T0) or 0.0, seatName = tostring(msg.seat or ""),
                    base = (tonumber(msg.now) or 0.0) - nowMs() / 1000.0, at = nowMs(), sounds = {}, view = 1 }
        S.ride = r
        S.stats.rides = S.stats.rides + 1
        log("flight #%s: %s, seat %s, %s in %.1f s", tostring(r.id), r.dir == "up" and "NCX Spaceport -> the Crystal Palace" or "the Crystal Palace -> NCX Spaceport",
            r.seatName, r.dir == "up" and "lift-off" or "undocking", r.T0 - (tonumber(msg.now) or r.T0))
        veil("black", 1.0, 160)
        strip({ mode = "ride", big = "", text = "BOARDING", sub = r.dir == "up" and "Orbital Air shuttle CP-7 to the Crystal Palace" or "Shuttle CP-7 to NCX Spaceport",
                left = "", right = "SEAT " .. r.seatName, keys = "", pct = 0 })
        CreateThread(function()
            Wait(200)                                         -- black first
            local okRun, ok, why = pcall(flightOn, r)
            if not okRun then ok, why = false, "raised: " .. tostring(ok) end
            if S.ride ~= r then flightOff(r, "ended before it began") return end
            TriggerServerEvent("crystal_palace:rocket:view", { id = r.id, ok = ok == true, why = not ok and tostring(why) or nil })
            if ok then
                SetTimeout(150, function() if S.ride == r and not r.off then veil("black", 0.0, 700) end end)
            else
                log("flight #%s: cannot fly in this game (%s): the server takes over", tostring(r.id), tostring(why))
                flightOff(r, "no flight here")
                S.ride = nil
                strip({ mode = "" })
                SetTimeout(1500, function() if not S.ride then veilsOff(400) hideSoon() end end)
            end
        end)
    elseif msg.op == "end" then
        local r = S.ride
        log("flight #%s over: %s", tostring(msg.id), tostring(msg.why))
        if r then flightOff(r, tostring(msg.why)) end
        S.ride = nil
        if CLK and type(CLK.want) == "function" then CLK.want("rocket", false) end
        strip({ mode = "" })
        veilsOff(450)
        hideSoon(700)
    end
end)

-- the server ends the flight (the rider stands up, steps out, skips, the view lost): black, then the view lets go; the server
-- puts the body where the rider steps out
RegisterNetEvent("crystal_palace:rocket:release", function(msg)
    local r = S.ride
    if type(msg) ~= "table" or not r or tostring(msg.id) ~= tostring(r.id) or r.releasing then return end
    r.releasing = true
    log("flight #%s: the server ends the flight (%s): black, then the view lets go", tostring(r.id), tostring(msg.why))
    veil("black", 1.0, 220)
    strip({ keys = "", text = tostring(msg.text or ""), sub = "", big = "" })
    SetTimeout(300, function()
        r.stopBody = true
        flightOff(r, tostring(msg.why))
        SetTimeout(12000, function()                          -- the server's end never came: never leave a player in the dark
            if S.ride == r then
                log("flight #%s: no end from the server: the picture back", tostring(r.id))
                S.ride = nil
                strip({ mode = "" })
                veilsOff()
                hideSoon()
            end
        end)
    end)
end)

-- ------------------------------------------------------------------ keys
local lastE = -10000
local function onE()
    local r = S.ride
    if not r or r.off or r.releasing or not r.cam then return end
    if r.arrived then
        if nowMs() - r.arrived < 600 or r.asked then return end
        r.asked = true
        log("flight #%s: E: %s", tostring(r.id), r.dir == "up" and "stand up" or "step out")
        TriggerServerEvent("crystal_palace:rocket:stand", { id = r.id })
        SetTimeout(3000, function() r.asked = nil end)
        return
    end
    local now = nowMs()
    if now - lastE <= SKIP_MS then
        lastE = -10000
        log("flight #%s: E twice: skip the flight", tostring(r.id))
        TriggerServerEvent("crystal_palace:rocket:skip", { id = r.id })
    else
        lastE = now
        r.wordsAt = nowMs() + 1200
        strip({ keys = "E AGAIN TO SKIP THE FLIGHT" })
    end
end
local function onV()
    local r = S.ride
    if not r or r.off or r.releasing or not r.cam then return end
    local v = r.view % #VIEWS + 1
    if v == 3 and not r.outOk then v = 1 end
    r.view, S.view = v, v
    r.look = RIG.lookNew(nowMs())
    r.quiet = 4
    r.wordsAt = nil
    log("flight #%s: view %s", tostring(r.id), VIEWS[v])
end
S.onE, S.onV = onE, onV
local function map(cmd, text, key, fn)
    if type(RegisterKeyMapping) == "function" then
        local ok, res, why = pcall(RegisterKeyMapping, cmd, text, key, fn)
        return (ok and res ~= false) and key or ("refused: " .. tostring(ok and why or res))
    end
    if type(RegisterCommand) == "function" then RegisterCommand(cmd, function() fn() end, false) end
    return "/" .. cmd .. " (no key mapping)"
end
local keyE = map("cp_rocket", "Orbital Air: stand up after a flight (twice in the flight: skip it)", "E", onE)
local keyV = map("cp_rocket_view", "Orbital Air: the view in a flight", "V", onV)

-- ------------------------------------------------------------------ launches and landings seen from the ground
-- the server says which flights there are; near the pad this game shows their ship over the city (never its own rider's)
RegisterNetEvent("crystal_palace:rocket:flights", function(msg)
    local list = {}
    for _, f in ipairs(type(msg) == "table" and type(msg.list) == "table" and msg.list or {}) do
        if type(f) == "table" and tonumber(f.T0) and (f.dir == "up" or f.dir == "down") then
            list[#list + 1] = { key = tostring(f.key), dir = f.dir, T0 = tonumber(f.T0) }
        end
    end
    S.flights = list
    S.flightsBase = (tonumber(type(msg) == "table" and msg.now or nil) or 0.0) - nowMs() / 1000.0
end)
--- a flight's time in this game, and is its ship over the city now (from the boarding to the clouds; from the clouds down
--- to a while on the mount)
local function seenAt(f)
    local t = ((CLK and type(CLK.synced) == "function" and CLK.synced()) and CLK.nowOrLocal() or (nowMs() / 1000.0 + (S.flightsBase or 0.0))) - f.T0
    if f.dir == "up" then return t, t > -40.0 and t < RK.JUMP.up end
    return t, t >= RK.JUMP.down and t < RK.T1.down + 25.0
end
local function seenGone(key, why)
    local o = S.seen[key]
    if not o then return end
    shipGone(o)
    clipStop(o.clip)
    S.seen[key] = nil
    log("the ship of flight %s goes out of sight (%s)", tostring(key), why)
end
CreateThread(function()
    if not propsOk then return end
    local asked = false
    while true do
        local busy = false
        if not asked then asked = true TriggerServerEvent("crystal_palace:rocket:flights?", {}) end
        local own = S.ride and S.ride.key or nil
        local have = {}
        if #S.flights > 0 then
            local x, y = here()
            local P = RK.PAD
            local near = x and (x - P.x) ^ 2 + (y - P.y) ^ 2 < SEE_R * SEE_R
            for _, f in ipairs(S.flights) do
                local t, there = seenAt(f)
                if near and there and f.key ~= own and not S.ride then
                    have[f.key], busy = true, true
                    local p = RK.at(f.dir, t)
                    local o = S.seen[f.key]
                    if not o then
                        o = shipMake({ x = p.x, y = p.y, z = p.z })
                        S.seen[f.key] = o
                        S.stats.seen = S.stats.seen + 1
                        log("the ship of flight %s (%s) is in sight: %s", f.key, f.dir, f.dir == "up" and ("lift-off in %.0f s"):format(-t) or "coming down")
                    end
                    shipPut(o, p, false)
                    smoke(o, p)
                    local from, file, len = -3.4, "audio/rocket_launch.mp3", 38.0
                    if f.dir == "down" then from, file, len = RK.JUMP.down + 0.5, "audio/rocket_landing.mp3", 35.0 end
                    if not o.heard and t >= from then
                        o.heard = true
                        if t < from + len - 2.0 then
                            o.clip = clip(file, { volume = 0.9, minDistance = 150.0, maxDistance = 2200.0, offset = math.max(0.0, t - from) }, { x = P.x, y = P.y, z = P.z })
                        end
                    end
                end
            end
        end
        for key in pairs(S.seen) do if not have[key] then seenGone(key, S.ride and "this player flies" or "over, or far away") end end
        Wait(busy and (CrystalPalace.frameMs or 0) or 500)
    end
end)

if type(RegisterCommand) == "function" then
    RegisterCommand("cp_rocket_client", function()
        local r = S.ride
        log("%s: %s; %d flight(s) flown here, %d ship(s) seen from the ground (%d now); props %d made, %d refused; smoke %d (%d refused); sounds %d (%d "
            .. "refused); screen %s; keys E %s, V %s", VERSION, r and ("flight #%s %s, %.1f s, view %s, %s"):format(tostring(r.id), r.dir, r.t or 0.0, VIEWS[r.view],
            r.arrived and "arrived" or (r.cam and "flying" or "boarding")) or "no flight", S.stats.rides, S.stats.seen, (function() local n = 0 for _ in pairs(S.seen) do n = n + 1 end return n end)(),
            S.stats.props, S.stats.propFails, S.stats.smoke, S.stats.smokeFails, S.stats.sounds, S.stats.soundFails, ui and "made" or tostring(uiWhy or "not needed yet"), keyE, keyV)
    end, false)
    -- /cp_rocket_sync 1 | 2: the cabin's props taken for drawn in the frame they are put (1), or a frame later (2, as r42 did)
    RegisterCommand("cp_rocket_sync", function(_, args)
        local n = tonumber(type(args) == "table" and args[1] or nil)
        if n == 1 or n == 2 then S.propsLate = n == 2 end
        log("the cabin's props are taken for drawn %s (/cp_rocket_sync 1 | 2)", S.propsLate and "a frame after they are put (2)" or "in the frame they are put (1)")
    end, false)
end

AddEventHandler("onClientResourceStop", function(name)
    if name ~= GetCurrentResourceName() then return end
    if S.ride then flightOff(S.ride, "the resource stops") end
    for key in pairs(S.seen) do seenGone(key, "the resource stops") end
end)

log("%s: the ship's way %s: %.0f s up, %.0f s down; %s; keys E %s, V %s", VERSION, RK.VERSION, RK.T1.up, RK.T1.down,
    FR and "riders see each other (Open77.frames)" or "riders unseen by each other (no Open77.frames)", keyE, keyV)
