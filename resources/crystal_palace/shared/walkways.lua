-- Crystal Palace (shared): r44 -- the moving walkways: where their belts are, how fast they run, how much push carries a
-- rider. Nothing but arithmetic: client/walkways.lua asks it every frame, the tests drive it with a model of the game's legs.
--
-- A player (2026-12-31): "Add airport-style moving walkways". The layout's walkways (generator/build44_walkways.py): a pair of
-- belts down the middle of each of the ten long bridges and spokes, keep right: seen along d, the belt at the right hand
-- runs along d, the one at the left comes back. Slow at both ends (1.5 m/s), 3 m/s for ten metres, 5 m/s in between: the
-- belts' pictures run as fast (models/m_walkway.py); a rider is brought from one speed to the next over a few metres.
CrystalPalace = CrystalPalace or {}
local L = CrystalPalace.layout or {}
local M = {}
CrystalPalace.walkways = M
local abs, min, max = math.abs, math.min, math.max

local W = type(L.walkways) == "table" and L.walkways or { list = {} }
M.list = W.list or {}
M.comb = tonumber(W.comb) or 2.2                         -- the belts begin this far inside a walkway's ends
M.inner, M.outer = tonumber(W.inner) or 0.17, tonumber(W.outer) or 1.47     -- a belt's edges, from the walkway's middle
M.slow, M.mid, M.fast = tonumber(W.slow) or 1.5, tonumber(W.mid) or 3.0, tonumber(W.fast) or 5.0
M.EDGE = 0.15                                            -- a body's middle this far past a belt's edge still stands on it
M.LOW, M.HIGH = -0.5, 1.3                                -- ... and its feet this far under or over the floor (a jump)
M.SET = 1.3                                              -- carried this far past the far comb, off the belt's end
M.NEAR = 30.0                                            -- a walkway this close is looked at every frame

-- speed over the way: { metres from the comb, metres a second }, getting on and (counted from the other comb) getting off
M.ON = { { 0.0, M.slow }, { 4.0, M.slow }, { 8.0, M.mid }, { 13.0, M.mid }, { 19.0, M.fast } }
M.OFF = { { 0.0, M.slow * 0.8 }, { 4.5, M.slow }, { 9.5, M.mid }, { 15.0, M.mid }, { 23.0, M.fast } }
local function along(T, s)
    if s <= T[1][1] then return T[1][2] end
    for i = 2, #T do
        if s <= T[i][1] then
            local a, b = T[i - 1], T[i]
            return a[2] + (b[2] - a[2]) * (s - a[1]) / (b[1] - a[1])
        end
    end
    return T[#T][2]
end
--- the belt's speed s metres from where one gets on, on a belt so long
function M.speedAt(s, long)
    return min(along(M.ON, s), along(M.OFF, long - s))
end

--- The walkway whose middle line is nearest to a place on its floor, and how far (horizontally, from its rectangle).
function M.nearest(x, y, z)
    local best, bd
    for _, w in ipairs(M.list) do
        if abs(z - w.z) < 8.0 then
            local rx, ry = x - w.x, y - w.y
            local s, t = rx * w.dx + ry * w.dy, rx * w.dy - ry * w.dx
            local ds = max(0.0, -s, s - w.length)
            local dt = max(0.0, abs(t) - 1.7)
            local d = math.sqrt(ds * ds + dt * dt)
            if not bd or d < bd then best, bd = w, d end
        end
    end
    return best, bd
end

--- The belt under a place on walkway w: { dir = 1 (along d) or -1, s = metres from the comb, long = the belt's length,
--- mx, my = the way it runs, lat = the place's distance from the belt's middle }, or nil: on no belt.
function M.belt(w, x, y, z)
    if z - w.z < M.LOW or z - w.z > M.HIGH then return nil end
    local rx, ry = x - w.x, y - w.y
    local s, t = rx * w.dx + ry * w.dy, rx * w.dy - ry * w.dx
    local side = abs(t)
    if side < M.inner - M.EDGE or side > M.outer + M.EDGE then return nil end
    local dir = t > 0 and 1 or -1
    local long = w.length - 2 * M.comb
    local from = dir > 0 and s - M.comb or (w.length - M.comb) - s
    if from < 0.0 or from > long + M.SET then return nil end    -- (past the comb it still sets one down on the plate)
    return { walkway = w, dir = dir, s = from, long = long, mx = w.dx * dir, my = w.dy * dir, lat = side - (M.inner + M.outer) / 2 }
end

-- ------------------------------------------------------------------ the push
-- The game's legs pull a body's speed to what its own steps ask for (nothing: to a stand), by so many m/s a second. A push
-- is a change of speed (the game's PSMImpulse: m/s), once a frame. Two parts: a share of what is missing, and the legs'
-- pull, learnt from what keeps missing. Never more than CAP a frame, and nothing at all across the belt.
M.P, M.I, M.CAP, M.PULL = 0.30, 0.06, 110.0, 100.0
--- C: the carry's memory ({} at the start; pull = the legs' pull, m/s a second). target, now: speeds along the belt (m/s);
--- dt: this frame (s); ground: the feet are on the floor. -> the push along the belt (m/s)
function M.push(C, target, now, dt, ground)
    dt = max(0.002, min(0.1, dt))
    local miss = target - now
    if ground then
        C.pull = max(-M.PULL, min(M.PULL, (C.pull or 0.0) + miss * M.I / dt))
    end
    local j = miss * M.P + (ground and C.pull or 0.0) * dt
    local cap = max(1.0, M.CAP * dt)
    return max(-cap, min(cap, j))
end
