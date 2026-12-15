-- Crystal Palace table games (client): the table cameras. Seated, the view leaves the player's head for a shot of the
-- felt, GTA style: "seat" (over your shoulder), "table" (from above, your side at the bottom), "dealer" (across from
-- you), "wide" (the whole table and its players) and "free" (drag with the mouse to turn round the table, the wheel to
-- come closer). V (or the camera button) cycles them. Roulette's wheel and craps' dice take the shot while they roll
-- and give it back. Every switch blends; standing up blends back to the player's own view.
local CC = CasinoClient
local D = CasinoData
local M = {}
CC.cam = M
local log = CC.log

local CAM = Open77.camera
local MODES = { "seat", "table", "dealer", "wide", "free" }
local cur = { id = nil, mode = "seat", user = "seat", def = nil, seat = nil, auto = nil }
local old = {}            -- cameras blended away from: { id, at }
local orbitS = nil        -- the free camera: { yaw, pitch, dist, centre }
local failures = 0

local function V(x, y, z)
    if type(vector3) == "function" then return vector3(x, y, z) end
    return { x = x, y = y, z = z }
end

local function available()
    return type(CAM) == "table" and type(CAM.create) == "function" and type(CAM.activate) == "function"
end

local SEAT_EYE = { chair = 1.22, stool = 1.40, stand = 1.62 }

--- Where a view puts the camera and what it looks at, for a seat at a table: pos, look, fov.
function M.shot(def, seat, mode)
    local K = CC.kind(def)
    local s = def.seats[seat]
    local cx, cy, cz = CC.world(def, K.center[1], K.center[2], K.felt or 0.8)
    local dx, dy = cx - s.x, cy - s.y
    local L = math.sqrt(dx * dx + dy * dy)
    if L < 0.01 then dx, dy, L = 0, 1, 1 end
    dx, dy = dx / L, dy / L                      -- from the seat to the table's middle
    local rx, ry = dy, -dx                       -- to the sitter's right
    local eye = def.z + (SEAT_EYE[s.type] or 1.3)
    if def.game == "slots" then
        -- r36: a slot machine -- "seat" over the player's shoulder onto the screen, "table" the screen close up, "dealer"
        -- the machine from the side, "wide" the bank
        if mode == "table" then
            return V(cx - dx * 0.95, cy - dy * 0.95, cz + 0.08), V(cx, cy, cz), 50
        elseif mode == "dealer" then
            return V(cx - dx * 1.2 + rx * 1.1, cy - dy * 1.2 + ry * 1.1, cz + 0.35), V(cx, cy, cz - 0.1), 56
        elseif mode == "wide" then
            return V(s.x - dx * 1.3 - rx * 1.6, s.y - dy * 1.3 - ry * 1.6, eye + 0.9), V(cx, cy, cz - 0.2), 60
        end
        return V(s.x - dx * 0.45 + rx * 0.18, s.y - dy * 0.45 + ry * 0.18, eye + 0.30), V(cx, cy, cz), 55
    end
    if def.game == "pool" then
        -- r29: pool -- "table" straight down over the felt (the screen's own view), "seat" high over the player's
        -- shoulder, "dealer" from across, "wide" from a corner
        local ax, ay = CC.world(def, 1.0, 0.0, 0.0)            -- the table's long axis
        local lx, ly = ax - cx, ay - cy
        if mode == "table" then
            return V(cx + 0.001, cy + 0.001, cz + 3.25), V(cx, cy, cz), 64
        elseif mode == "dealer" then
            return V(cx + dx * 2.1, cy + dy * 2.1, cz + 1.55), V(cx - dx * 0.2, cy - dy * 0.2, cz), 60
        elseif mode == "wide" then
            return V(cx - lx * 3.2 - dx * 1.6, cy - ly * 3.2 - dy * 1.6, cz + 2.2), V(cx, cy, cz), 58
        end
        return V(s.x - dx * 0.55, s.y - dy * 0.55, cz + 1.85), V(cx + dx * 0.35, cy + dy * 0.35, cz), 62
    end
    local big = def.game == "poker" or def.game == "craps"
    if mode == "table" then
        local up = big and 3.4 or 2.45
        return V(cx - dx * 0.30, cy - dy * 0.30, cz + up), V(cx + dx * 0.05, cy + dy * 0.05, cz), big and 62 or 55
    elseif mode == "dealer" then
        return V(cx + dx * (big and 1.9 or 1.45), cy + dy * (big and 1.9 or 1.45), eye + 0.35), V(s.x, s.y, cz + 0.15), 52
    elseif mode == "wide" then
        local a = math.rad(38)
        local wx, wy = dx * math.cos(a) - dy * math.sin(a), dx * math.sin(a) + dy * math.cos(a)
        local far = big and 3.6 or 2.9
        return V(cx - wx * far, cy - wy * far, cz + (big and 2.4 or 1.9)), V(cx, cy, cz), 58
    elseif mode == "wheel" and K.wheel then
        local wx, wy, wz = CC.world(def, K.wheel.x, K.wheel.y, K.wheel.z)
        return V(wx - dx * 0.38, wy - dy * 0.38, wz + 0.95), V(wx, wy, wz + 0.05), 48
    elseif mode == "dice" and K.dice then
        -- r41: close enough to read the dice (they come to rest in a patch 30 x 60 cm): 1.1 m off, 46 degrees
        local lx, ly = (K.dice.x0 + K.dice.x1) / 2, (K.dice.y0 + K.dice.y1) / 2
        local px, py, pz = CC.world(def, lx, ly, K.felt)
        return V(px - dx * 0.62, py - dy * 0.62, pz + 0.92), V(px, py, pz), 46
    end
    -- "seat": over the shoulder, onto the near half of the felt
    local back = def.game == "poker" and 0.55 or 0.42
    local tx, ty = s.x + dx * (L * 0.62), s.y + dy * (L * 0.62)
    return V(s.x - dx * back + rx * 0.12, s.y - dy * back + ry * 0.12, eye + 0.48), V(tx, ty, cz), 58
end

local function retire(id)
    if id then old[#old + 1] = { id = id, at = CC.now() + 1600 } end
end

local function go(mode, blendMs)
    if not available() then
        CC.logOnce("nocam", "no Open77.camera in this client: the table is played from the player's own view")
        return false
    end
    local def, seat = cur.def, cur.seat
    if not def then return false end
    local pos, look, fov = M.shot(def, seat, mode)
    local okC, id, why = pcall(CAM.create, { position = pos, lookAt = look, fov = fov })
    if not okC or not id then
        failures = failures + 1
        log("camera %s: not made: %s", mode, tostring(okC and why or id))
        return false
    end
    local okA, done, res = pcall(CAM.activate, id, { blendMs = blendMs or 700 })
    if not okA or not done then
        failures = failures + 1
        log("camera %s: not taken: %s", mode, tostring(okA and res or done))
        pcall(CAM.destroy, id)
        return false
    end
    retire(cur.id)
    cur.id, cur.mode = id, mode
    if mode == "free" then
        local cx, cy, cz = CC.world(def, CC.kind(def).center[1], CC.kind(def).center[2], CC.kind(def).felt or 0.8)
        local px, py, pz = pos.x - cx, pos.y - cy, pos.z - cz
        local dist = math.sqrt(px * px + py * py + pz * pz)
        orbitS = { cx = cx, cy = cy, cz = cz, dist = dist, yaw = math.deg(math.atan(py, px)),
                   pitch = math.deg(math.asin(math.max(-1, math.min(1, pz / math.max(dist, 0.01))))) }
    end
    return true
end

function M.start(def, seat)
    cur.def, cur.seat, cur.auto = def, seat, nil
    if cur.user == "free" then cur.user = "seat" end
    if def.game == "pool" and not cur.poolChosen then cur.user = "table" end     -- r29: pool starts from above
    if go(cur.user, 900) then
        log("camera: %s view of %s seat %d", cur.user, def.id, seat)
    end
end

function M.stop()
    if cur.id and available() then
        pcall(CAM.deactivate, { blendMs = 650 })
        retire(cur.id)
    end
    cur.id, cur.def, cur.seat, cur.auto = nil, nil, nil, nil
    orbitS = nil
end

function M.mode() return cur.auto or cur.user end

--- The player's choice: a mode name, or "next".
function M.choose(mode)
    if not cur.def then return end
    if mode == "next" or mode == nil then
        local i = 1
        for k, m in ipairs(MODES) do if m == cur.user then i = k end end
        mode = MODES[i % #MODES + 1]
    end
    local okMode = false
    for _, m in ipairs(MODES) do if m == mode then okMode = true end end
    if not okMode then return end
    cur.user = mode
    if cur.def.game == "pool" then cur.poolChosen = true end
    if cur.auto then return end            -- the wheel or the dice hold the shot; the choice comes after
    if go(mode, 650) then CC.ui("camera", { mode = mode }) end
end

--- The free camera: dragged (degrees per pixel) and zoomed (the wheel).
function M.orbit(dx, dy, zoom)
    if cur.mode ~= "free" or not orbitS or not cur.id then return end
    local o = orbitS
    o.yaw = o.yaw - dx * 0.25
    o.pitch = math.max(8, math.min(80, o.pitch + dy * 0.2))
    o.dist = math.max(1.0, math.min(6.0, o.dist * (1 + zoom * 0.1)))
    local p, y = math.rad(o.pitch), math.rad(o.yaw)
    local x = o.cx + o.dist * math.cos(p) * math.cos(y)
    local yy = o.cy + o.dist * math.cos(p) * math.sin(y)
    local z = o.cz + o.dist * math.sin(p)
    pcall(CAM.setTransform, cur.id, V(x, yy, z))
end

--- The game's moments take the shot: roulette's spin, craps' roll.
function M.onState(v)
    if not cur.def or v.id ~= cur.def.id then return end
    local want = nil
    if v.game == "roulette" and v.phase == "spinning" then want = "wheel" end
    if v.game == "craps" and v.phase == "rolling" then want = "dice" end
    if want and cur.auto ~= want and cur.user ~= "free" then
        cur.auto = want
        go(want, 800)
    elseif not want and cur.auto then
        local after = cur.auto
        cur.auto = nil
        -- the result stays in the shot a moment (the settle), then the player's own view
        CC.after(after == "wheel" and 2500 or 1200, function()
            if cur.def and not cur.auto and cur.mode ~= cur.user then go(cur.user, 900) end
        end)
    end
end

function CC.after(ms, fn)
    CreateThread(function()
        Wait(ms)
        local ok, err = pcall(fn)
        if not ok then log("after: %s", tostring(err)) end
    end)
end

-- cameras blended away from are destroyed once the blend is over
CreateThread(function()
    while true do
        Wait(500)
        local now = CC.now()
        for i = #old, 1, -1 do
            if old[i].at <= now then
                if available() then pcall(CAM.destroy, old[i].id) end
                table.remove(old, i)
            end
        end
    end
end)
