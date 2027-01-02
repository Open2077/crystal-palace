-- Crystal Palace table games (client): the table cameras. Seated, the view leaves the player's head for a shot of the
-- felt: "seat" (your own eyes over your hands -- r45: shared/rails.lua has every seat's, found so that all you play with is in the
-- picture), "table" (from above, your side at the bottom; the pool table from its head end, under the lamp; a slot machine: the glass that
-- says what pays), "dealer" (across from you) and "wide" (the whole table and its players). V (or the middle mouse button) cycles them.
-- Roulette's wheel and craps' dice take the shot while they roll and give it back. Every switch blends; standing up blends back to the
-- player's own view.
local CC = CasinoClient
local D, RL = CasinoData, CasinoRails
local M = {}
CC.cam = M
local log = CC.log

local CAM = Open77.camera
local MODES = { "seat", "table", "dealer", "wide" }
local cur = { id = nil, mode = "seat", user = "seat", def = nil, seat = nil, auto = nil }
local old = {}            -- cameras blended away from: { id, at }
local movingTill = 0      -- a blend is under way until then
local lens = nil          -- "height" or "width": what a camera's angle means in this game (found out at the first sitting)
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
    local rail = RL and RL.kinds[def.spots] and (RL.kinds[def.spots][seat] or RL.kinds[def.spots][1])
    if mode == "seat" and rail and rail.eye then
        local ex, ey, ez = CC.world(def, rail.eye[1], rail.eye[2], rail.eye[3])
        local lx, ly, lz = CC.world(def, rail.look[1], rail.look[2], rail.look[3])
        return V(ex, ey, ez), V(lx, ly, lz), RL.fov[def.spots] or RL.fov.default
    end
    if def.game == "slots" then
        -- r45: a slot machine -- "seat" its reels, "table" the glass that says what pays, "dealer" the machine from the side, "wide" the bank
        if mode == "table" and RL and RL.reels then
            local p = RL.reels.pays
            local ex, ey, ez = CC.world(def, p.eye[1], p.eye[2], p.eye[3])
            local lx, ly, lz = CC.world(def, p.look[1], p.look[2], p.look[3])
            return V(ex, ey, ez), V(lx, ly, lz), p.fov
        elseif mode == "dealer" then
            return V(cx - dx * 1.2 + rx * 1.1, cy - dy * 1.2 + ry * 1.1, cz + 0.45), V(cx, cy, cz + 0.3), 50
        end
        return V(s.x - dx * 1.3 - rx * 1.6, s.y - dy * 1.3 - ry * 1.6, eye + 0.9), V(cx, cy, cz + 0.1), 52
    end
    if def.game == "pool" then
        -- r45: pool -- every view goes under the lamp (three shades 1.52 m up, a quarter of a metre either side of the middle): "table" along
        -- the table from its head, "dealer" from across, "wide" from a corner
        local ax, ay = CC.world(def, 1.0, 0.0, 0.0)            -- the table's long axis
        local lx, ly = ax - def.x, ay - def.y
        if mode == "table" then
            -- (beside the lamp's post, which stands 1.95 m out on the middle line)
            return V(cx - lx * 2.60 - dx * 0.78, cy - ly * 2.60 - dy * 0.78, cz + 0.95), V(cx - lx * 0.10, cy - ly * 0.10, cz), 48
        elseif mode == "dealer" then
            return V(cx + dx * 1.73, cy + dy * 1.73, cz + 1.45), V(cx + dx * 0.2, cy + dy * 0.2, cz - 0.1), 58
        end
        return V(cx - lx * 2.5 - dx * 1.6, cy - ly * 2.5 - dy * 1.6, cz + 1.35), V(cx, cy, cz), 50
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

local go
go = function(mode, blendMs)
    if not available() then
        CC.logOnce("nocam", "no Open77.camera in this client: the table is played from the player's own view")
        return false
    end
    local def, seat = cur.def, cur.seat
    if not def then return false end
    local pos, look, fov = M.shot(def, seat, mode)
    -- (the views are made for 16:9; a picture less wide than that -- 16:10, 4:3 -- shows as much to the sides and more above and below)
    local aspect = CC.felt.aspect()
    local more = math.max(1, math.min(1.5, 16 / 9 / aspect))
    if more > 1.001 then fov = math.deg(2 * math.atan(math.tan(math.rad(fov) / 2) * more)) end
    cur.fov, cur.pos, cur.look = fov, pos, look
    if lens == "width" then fov = math.deg(2 * math.atan(math.tan(math.rad(fov) / 2) * aspect)) end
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
    movingTill = CC.now() + (blendMs or 700) + 250
    M.measure((blendMs or 700) + 300)
    return true
end

function M.start(def, seat)
    cur.def, cur.seat, cur.auto = def, seat, nil
    cur.user = "seat"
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
end

function M.moving() return cur.def ~= nil and CC.now() < movingTill end

local function project(x, y, z)
    if type(CAM) ~= "table" or type(CAM.project) ~= "function" then return nil end
    local ok, p = pcall(CAM.project, { x = x, y = y, z = z })
    if not ok or type(p) ~= "table" or not tonumber(p.x) or not tonumber(p.y) then return nil end
    return tonumber(p.x), tonumber(p.y)
end

--- So many metres upright at x, y, z of a table's frame: how many pixels of the picture.
function M.px(def, x, y, z, metres)
    local wx, wy, wz = CC.world(def, x, y, z)
    local _, a = project(wx, wy, wz - metres / 2)
    local _, b = project(wx, wy, wz + metres / 2)
    local _, h = CC.felt.size()
    return a and b and math.max(8, math.abs(a - b) * h) or nil
end

--- r45: a camera's angle is the height of its picture in the games seen so far. Should another game take it for the width, the first sitting
--- notices -- a quarter of a metre beside the middle stands elsewhere than it should -- and every view is made again accordingly.
function M.measure(after)
    if lens or cur.measuring then return end
    cur.measuring = true
    CC.after(after, function()
        cur.measuring = nil
        if lens or not cur.def or CC.now() < movingTill - 200 or not cur.pos then return end
        local p, l = cur.pos, cur.look
        local dx, dy, dz = l.x - p.x, l.y - p.y, l.z - p.z
        local flat, far = math.sqrt(dx * dx + dy * dy), math.sqrt(dx * dx + dy * dy + dz * dz)
        if flat < 0.05 then return end
        local rx, ry = dy / flat, -dx / flat
        local x0, x1 = project(l.x, l.y, l.z), project(l.x + rx * 0.25, l.y + ry * 0.25, l.z)
        if not x0 or not x1 or math.abs(x0 - 0.5) > 0.03 then
            CC.logOnce("lens?", "camera: the angle could not be measured (the middle stands at %s)", tostring(x0))
            return
        end
        local t, aspect = math.tan(math.rad(cur.fov) / 2), CC.felt.aspect()
        local tall, wide, is = 0.25 / (2 * far * t * aspect), 0.25 / (2 * far * t), math.abs(x1 - x0)
        lens = math.abs(is - tall) <= math.abs(is - wide) and "height" or "width"
        log("camera: an angle of %.0f is the picture's %s in this game (0.25 m beside the middle: %.4f of the width, %.4f as height, %.4f as width)", cur.fov, lens, is, tall, wide)
        if lens == "width" then go(cur.auto or cur.user, 500) end
    end)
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
    if cur.auto then return end            -- the wheel or the dice hold the shot; the choice comes after
    go(mode, 650)
end

--- The game's moments take the shot: roulette's spin, craps' roll.
function M.onState(v)
    if not cur.def or v.id ~= cur.def.id then return end
    local want = nil
    if v.game == "roulette" and v.phase == "spinning" then want = "wheel" end
    if v.game == "craps" and v.phase == "rolling" then want = "dice" end
    if want and cur.auto ~= want then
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
