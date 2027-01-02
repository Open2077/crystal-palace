-- hand_stub.lua (r45): what the tables are played with, for the tests -- a NativeUI document that remembers what it shows, a camera that
-- really projects (a pinhole; its angle is the picture's height, as in the game), and a hand: point at a place in the world, click, wheel, key.
-- Loaded before the client scripts; HS.install() puts the stand-ins into Open77 (ui, camera, sfx).
HS = { w = 2560, h = 1440, lensWide = false }

local function cross(a, b) return { x = a.y * b.z - a.z * b.y, y = a.z * b.x - a.x * b.z, z = a.x * b.y - a.y * b.x } end
local function norm(a) local l = math.sqrt(a.x * a.x + a.y * a.y + a.z * a.z) return { x = a.x / l, y = a.y / l, z = a.z / l } end
local function dot(a, b) return a.x * b.x + a.y * b.y + a.z * b.z end

--- the camera's three ways and its halves (the tangent of half the picture's width and height)
local function frame(c)
    local f = norm({ x = c.look.x - c.pos.x, y = c.look.y - c.pos.y, z = c.look.z - c.pos.z })
    local r = cross(f, { x = 0, y = 0, z = 1 })
    if dot(r, r) < 1e-9 then r = { x = 1, y = 0, z = 0 } end
    r = norm(r)
    local u = cross(r, f)
    local t = math.tan(math.rad(c.fov or 50) / 2)
    if HS.lensWide then return f, r, u, t, t * HS.h / HS.w end
    return f, r, u, t * HS.w / HS.h, t
end

function HS.project(c, p)
    local f, r, u, tx, ty = frame(c)
    local d = { x = p.x - c.pos.x, y = p.y - c.pos.y, z = p.z - c.pos.z }
    local z = dot(d, f)
    if z < 0.02 then return { x = -1, y = -1, onScreen = false } end
    local x, y = 0.5 + dot(d, r) / z / tx / 2, 0.5 - dot(d, u) / z / ty / 2
    return { x = x, y = y, onScreen = x >= 0 and x <= 1 and y >= 0 and y <= 1 }
end
function HS.unproject(c, x, y)
    local f, r, u, tx, ty = frame(c)
    local a, b = (x - 0.5) * 2 * tx, (0.5 - y) * 2 * ty
    return { origin = { x = c.pos.x, y = c.pos.y, z = c.pos.z }, direction = norm({ x = f.x + r.x * a + u.x * b, y = f.y + r.y * a + u.y * b, z = f.z + r.z * a + u.z * b }) }
end

-- ------------------------------------------------------------------ the document
HS.docs = {}
local function document(opts)
    local d = { opts = opts, on_ = {}, text_ = {}, class_ = {}, style_ = {}, anim_ = {}, focus_ = false, log = {} }
    function d:on(what, sel, fn) if type(sel) == "function" then fn, sel = sel, nil end table.insert(self.on_, { what = what, sel = sel, fn = fn }) return #self.on_ end
    function d:onEvent(kind, fn) self["ev_" .. kind] = fn return 1 end
    function d:state() return { width = HS.w, height = HS.h } end
    function d:text(sel, s) self.text_[sel] = s return true end
    function d:setClasses(sel, s) self.class_[sel] = s return true end
    function d:style(sel, prop, v)
        local st = self.style_[sel] or {}
        self.style_[sel] = st
        if type(prop) == "table" then for k, x in pairs(prop) do st[k] = x or nil end else st[prop] = v end
        return true
    end
    function d:animate(sel, spec) if spec.to and spec.to.opacity then self.style_[sel] = self.style_[sel] or {} self.style_[sel].opacity = spec.to.opacity end self.anim_[sel] = spec return true end
    function d:batch(fn) fn() return true end
    function d:focus(o) if HS.noFocus then return false, "focus_unavailable" end self.focus_ = o or true return true end
    function d:blur() self.focus_ = false return true end
    function d:hasFocus() return self.focus_ ~= false end
    function d:fire(what, e) for _, l in ipairs(self.on_) do if l.what == what then l.fn(e or {}) end end end
    HS.docs[#HS.docs + 1] = d
    HS.doc = d
    return d
end

--- cams: the test's own table of cameras ({ active = id, [id] = { pos, look, fov } }).
function HS.install(cams)
    HS.cams = cams
    Open77.ui = { create = function(o) if HS.noUi then return nil, "permission_denied" end return document(o) end }
    Open77.camera.project = function(p) local c = cams[cams.active or -1] if not c then return { x = -1, y = -1, onScreen = false } end return HS.project(c, p) end
    Open77.camera.unproject = function(x, y) local c = cams[cams.active or -1] if not c then return nil, "camera_unavailable" end return HS.unproject(c, x, y) end
    HS.sounds = {}
    Open77.sfx = { play2d = function(n) HS.sounds[#HS.sounds + 1] = n return true end }
end

-- ------------------------------------------------------------------ the hand
--- the numbers and words now in the picture: { { text, class, x, y } }
function HS.labels()
    local out = {}
    for i = 1, 40 do
        local st = HS.doc.style_["#n" .. i]
        if st and st.display == "block" then
            out[#out + 1] = { text = HS.doc.text_["#n" .. i], class = HS.doc.class_["#n" .. i], x = tonumber((st.left or ""):match("[%d.]+")), y = tonumber((st.top or ""):match("[%d.]+")),
                px = tonumber((tostring(st["font-size"] or "")):match("[%d.]+")) }
        end
    end
    return out
end
function HS.label(pattern) for _, l in ipairs(HS.labels()) do if tostring(l.text):find(pattern) then return l end end end
--- all the words in the picture, one a line: text, class, x, y, pixels high (or 0), with tabs between; then the dealer's words and the help
function HS.words()
    local o = {}
    for _, l in ipairs(HS.labels()) do o[#o + 1] = ("%s\t%s\t%.3f\t%.3f\t%.1f"):format(l.text, l.class or "", l.x, l.y, l.px or 0) end
    local k = HS.doc.style_["#keys"]
    -- the plates that can be pressed: their word and their box in the picture
    local S, c, pl = CasinoClient.felt.S(), HS.cams[HS.cams.active or -1], {}
    for i, w in pairs(S and c and S.plates or {}) do
        local p = S.rail.plates[i]
        local a, l, t, r, b = math.rad(p[4] or 0), 2, 2, -1, -1
        for _, q in ipairs({ { -1, -1 }, { 1, -1 }, { 1, 1 }, { -1, 1 } }) do
            local x, y = q[1] * 0.058, q[2] * 0.026
            local wx, wy, wz = CasinoClient.world(S.def, p[1] + x * math.cos(a) - y * math.sin(a), p[2] + x * math.sin(a) + y * math.cos(a), p[3])
            local s = HS.project(c, { x = wx, y = wy, z = wz })
            l, t, r, b = math.min(l, s.x), math.min(t, s.y), math.max(r, s.x), math.max(b, s.y)
        end
        pl[#pl + 1] = ("%s\t%.4f\t%.4f\t%.4f\t%.4f"):format(tostring(w[1]), l, t, r, b)
    end
    return table.concat(o, "\n"), HS.say() or "", k and (k.opacity or 0) > 0 and HS.doc.text_["#keys"] or "", table.concat(pl, "\n"), (HS.doc.class_["#keys"] or ""):find("low") ~= nil
end
function HS.say() local st = HS.doc.style_["#say"] return st and (st.opacity or 0) > 0 and HS.doc.text_["#say"] or nil end
function HS.hint() local st = HS.doc.style_["#hint"] return st and (st.opacity or 0) > 0 and { what = HS.doc.text_["#what"], where = HS.doc.text_["#where"], taken = HS.doc.class_["#hint"] == "taken" } or nil end

--- the pointer goes to a place in the world; nil when that is not in the picture
function HS.point(p)
    local c = HS.cams[HS.cams.active or -1]
    if not c then return nil, "no camera" end
    local s = HS.project(c, p)
    if not s.onScreen then return nil, ("outside the picture (%.2f, %.2f)"):format(s.x, s.y) end
    HS.mx, HS.my = s.x * HS.w, s.y * HS.h
    HS.doc:fire("mousemove", { mouse_x = HS.mx, mouse_y = HS.my })
    return s
end
function HS.down(button) HS.doc:fire("mousedown", { mouse_x = HS.mx, mouse_y = HS.my, button = button or 0 }) end
function HS.up(button) HS.doc:fire("mouseup", { mouse_x = HS.mx, mouse_y = HS.my, button = button or 0 }) end
function HS.wheel(up) HS.doc:fire("mousescroll", { wheel_delta_y = -up }) end
function HS.key(k) HS.doc:fire("keydown", { key = k }) end
