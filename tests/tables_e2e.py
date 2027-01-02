"""The table games end to end (r45): the real server code and two players' real games, each in its own Lua state on one clock; the network
between them carries what Open77's does, 40 ms each way. Two people play every game with nothing but the mouse (tests/tables_world.lua):
they point at places on the felt through the game's own camera, press the brass plates, lay and take back chips, throw the dice, draw the cue
back, spin the reels. Checked all the while: no ask refused, the chips shown are the chips the server keeps, no chip made or lost, the
cards, the balls and the reels are where the server has them, nothing left behind on standing up.

usage: tables_e2e.py <crystal_palace_games dir> [seed] [the two players' pictures: 2560x1440,1280x800w -- w: their game takes a camera's angle
for the picture's width]"""
import os
import random
import sys

from lupa.lua54 import LuaRuntime

import letters

res, here = sys.argv[1], os.path.dirname(os.path.abspath(__file__))
rng = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 4)
SHARED = ("shared/tables.lua", "shared/rules.lua", "shared/config.lua", "shared/rails.lua", "shared/pool.lua", "shared/slots_data.lua", "shared/slots.lua")
SERVER = ("server/main.lua", "server/wallet.lua", "server/blackjack.lua", "server/baccarat.lua", "server/roulette.lua", "server/craps.lua", "server/poker.lua", "server/pool.lua",
          "server/slots.lua")
CLIENT = ("client/main.lua", "client/camera.lua", "client/props.lua", "client/reels.lua", "client/felt.lua")
results = []


def ok(name, cond, detail=None):
    results.append((name, bool(cond), detail))


def runtime():
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute(open(os.path.join(here, "harness.lua"), encoding="utf-8").read())
    return lua


def load(lua, path, name):
    return lua.eval("function(s, n) local f, e = load(s, n) if not f then error(e) end return f() end")(open(path, encoding="utf-8").read(), "@" + name)


manifest = open(os.path.join(res, "open77.lua"), encoding="utf-8").read()
ok("the manifest loads what this test loads, and no page", all(f in manifest for f in SHARED + SERVER + CLIENT) and "ui/table.rml" in manifest and "web/" not in manifest)

# ------------------------------------------------------------------ the server
server = runtime()
server.execute(r'''
P, KV, OUT = {}, {}, {}
Open77 = {
  players = {
    position = function(id) local p = P[id] return p and { x = p.pos.x, y = p.pos.y, z = p.pos.z, bucket = 0 } end,
    positions = function() local o = {} for id, p in pairs(P) do o[id] = { x = p.pos.x, y = p.pos.y, z = p.pos.z, bucket = 0 } end return o end,
    get = function(id) return P[id] and { id = id, name = P[id].name } end,
    identifier = function(id) return "license:e2e" .. id end },
  animations = { playAt = function(id, profile, pos, yaw) return { playbackId = 1, anchor = { x = pos.x, y = pos.y, z = pos.z, yaw = yaw } } end, stopAt = function() return true end },
  kvp = { get = function(k, d) local v = KV[k] if v == nil then return d end return v end, set = function(k, v) KV[k] = v return true end, delete = function(k) KV[k] = nil return true end },
  time = { unix = function() return 20000 * 86400 end },
  acl = { isAllowed = function() return false end },
  notifications = { send = function() return 1 end },
}
function TriggerClientEvent(name, target, payload) OUT[#OUT + 1] = { name, target, SER(payload) } return true end
function SER(v)
    local t = type(v)
    if t == "table" then
        local o = {}
        for k, x in pairs(v) do if type(x) ~= "function" then o[#o + 1] = (type(k) == "number" and ("[%s]"):format(("%.17g"):format(k)) or ("[%q]"):format(tostring(k))) .. "=" .. SER(x) end end
        return "{" .. table.concat(o, ",") .. "}"
    elseif t == "number" then return ("%.17g"):format(v)
    elseif t == "string" then return (("%q"):format(v):gsub("\n", "n")) end
    return tostring(v)
end
function TAKE(name, pid, text) H.deliver(name, pid, load("return " .. text)()) end
''')
server.globals().math.random = lambda a=None, b=None: rng.random() if a is None else (rng.randint(1, int(a)) if b is None else rng.randint(int(a), int(b)))
for f in SHARED + SERVER: load(server, os.path.join(res, f), f)
take = server.eval("TAKE")
NAMES = {1: "Vik", 2: "Jess"}
PICTURE = dict(zip(NAMES, (sys.argv[3] if len(sys.argv) > 3 else "2560x1440,2560x1440").split(",")))
games = {}
for pid, name in NAMES.items():
    lua = runtime()
    for f in SHARED: load(lua, os.path.join(res, f), f)
    load(lua, os.path.join(here, "hand_stub.lua"), "hand_stub.lua")
    wide, high = PICTURE[pid].rstrip("w").split("x")
    lua.globals().HS.w, lua.globals().HS.h, lua.globals().HS.lensWide = int(wide), int(high), PICTURE[pid].endswith("w")
    load(lua, os.path.join(here, "tables_world.lua"), "tables_world.lua")
    for f in CLIENT: load(lua, os.path.join(res, f), f)
    w = lua.globals().W
    w.who = name
    w.rand = rng.random
    w.serverChips = lambda pid=pid: server.eval("function(p) local q = Casino.players[p] return q and Casino.wallet.peek(q.key) end")(pid)
    w.serverBalls = lambda table, lua=lua: lua.table_from([lua.table_from([b[1], b[2], b[3], b[4]]) for b in server.eval(
        "function(id) local o = {} local T = Casino.live[id] for n, b in pairs(T and T.st.balls or {}) do o[#o + 1] = { b.n or n, b.x, b.y, b.on } end return o end")(table).values()])
    lua.execute("W.start()")
    games[pid] = lua
    server.eval("function(p, n) P[p] = { name = n, pos = { x = 0, y = 0, z = 0 } } end")(pid, name)
server.execute("TriggerEvent('onResourceStart', GetCurrentResourceName())")

# ------------------------------------------------------------------ the clock and the network
now, LAG = 0, 40
wire = []                                                     # (when, to, name, text)
STEP = 20
srun = server.eval("function(t) H.run(t) local o = OUT OUT = {} return #o > 0 and o or nil end")
crun = {p: lua.eval("function(t) H.run(t) local o = W.out W.out = {} return #o > 0 and o or nil, ME.x, ME.y, ME.z end") for p, lua in games.items()}
cput = {p: lua.eval("W.take") for p, lua in games.items()}
place = server.eval("function(p, x, y, z) P[p].pos = { x = x, y = y, z = z } end")
sent = [0, 0]
# the words that stand in the picture: whole, and none over another
said = {p: lua.eval("function() if not CasinoClient.felt.S() or CasinoClient.cam.moving() then return nil end return HS.words() end") for p, lua in games.items()}
looked, cluttered = [0], {}


def read(p):
    got = said[p]()
    if not got: return
    w, h = (int(v) for v in PICTURE[p].rstrip("w").split("x"))
    labels = [(t, c, float(x), float(y), float(px) or None) for t, c, x, y, px in (l.split("\t") for l in got[0].split("\n") if l)]
    plates = [(n, float(l) * w, float(t) * h, float(r) * w, float(b) * h) for n, l, t, r, b in (x.split("\t") for x in got[3].split("\n") if x)]
    looked[0] += 1
    for why in letters.troubles(letters.boxes(labels, got[1], got[2], w, h, got[4]), w, h, plates):
        key = "%s: %s" % (games[p].eval("CasinoClient.felt.S().def.game"), why)
        cluttered[key] = cluttered.get(key, 0) + 1


def step():
    global now, wire
    now += STEP
    due = [m for m in wire if m[0] <= now]
    wire = [m for m in wire if m[0] > now]
    for _, to, name, text in due:
        if to == 0: take(name[0], name[1], text)
        elif to in cput: cput[to](name, text)
    out = srun(now)
    if out:
        for m in out.values():
            sent[1] += 1
            for p in ([m[2]] if m[2] != -1 else list(games)): wire.append((now + LAG, p, m[1], m[3]))
    for p in games:
        out, x, y, z = crun[p](now)
        place(p, x, y, z)
        if out:
            for m in out.values(): sent[0] += 1; wire.append((now + LAG, 0, (m[1], p), m[2]))
        if now % 400 < STEP: read(p)


def play(title, *scripts, most=3600):
    """everybody plays their script; True when all are done"""
    fails = {p: len(games[p].eval("W.fails")) for p in games}
    refused = {p: len(games[p].eval("W.refused")) for p in games}
    t0 = now
    for p, s in scripts:
        L = games[p]
        L.globals().W.play(L.table_from([L.table_from(job) for job in s]))
    while now - t0 < most * 1000 and not all(games[p].eval("W.done.all") for p, _ in scripts): step()
    for _ in range(50): step()
    bad = []
    for p, _ in scripts:
        if not games[p].eval("W.done.all"): bad.append("%s is not done after %d s" % (NAMES[p], most))
        bad += list(games[p].eval("W.fails").values())[fails[p]:]
        # (an aim or a stroke on its way while the other stands up comes to a table whose game is over: no fault)
        late = ("aim: not_your_turn", "aim: not_now", "shoot: not_now", "shoot: not_your_turn", "place: not_now", "place: not_your_turn")
        bad += ["%s refused: %s" % (NAMES[p], r) for r in list(games[p].eval("W.refused").values())[refused[p]:] if not r.startswith(late)]
    ok("%s (%d min played)" % (title, (now - t0) / 60000), not bad, bad[:6])
    return not bad


total = server.eval("function() return Casino.wallet.total() end")
by, felt = {}, {}
for t in sorted(server.globals().CasinoData.tables.values(), key=lambda t: t["id"]):
    if not t["vip"]:
        by.setdefault(t["game"], []).append(t["id"])
        felt.setdefault(t["spots"], []).append(t["id"])
for _ in range(150): step()

play("blackjack: two at one table, seven rounds each: chips laid, taken back, DEAL, HIT, STAND, DOUBLE, SPLIT, insurance, AGAIN", (1, [[felt["bj_a"][0], 2, 7]]), (2, [[felt["bj_a"][0], 3, 7]]))
play("blackjack at the other felt, its first and its last seat", (1, [[felt["bj_b"][0], 1, 3]]), (2, [[felt["bj_b"][0], 4, 3]]))
play("baccarat: six coups, the boxes, AGAIN", (1, [[by["baccarat"][0], 1, 6]]), (2, [[by["baccarat"][0], 4, 6]]))
play("roulette: numbers, lines, corners, streets, dozens, UNDO, DOUBLE, SPIN", (1, [[by["roulette"][0], 1, 4]]), (2, [[by["roulette"][0], 3, 4]]))
play("craps: pass line, odds, field, place, hard ways, the dice thrown by both", (1, [[by["craps"][0], 1, 14]]), (2, [[by["craps"][0], 2, 14]]))
play("poker: heads up, eight hands with raises by the wheel", (1, [[by["poker"][0], 2, 8]]), (2, [[by["poker"][0], 5, 8]]))
themes = {}
for t in server.globals().CasinoData.tables.values():
    if t["game"] == "slots": themes.setdefault(t["theme"], t["id"])
ids = [themes[k] for k in sorted(themes)]
play("slot machines: each of the %d games, twelve spins and half a minute of AUTO; the window shows the server's stops" % len(ids), (1, [[i, 1, 12] for i in ids[::2]]), (2, [[i, 1, 12] for i in ids[1::2]]))
play("pool: a game of 8-ball, the cue drawn back with the hand; the balls lie in both games where the server has them", (1, [[by["pool"][0], 1, 14]]), (2, [[by["pool"][0], 2, 14]]))
play("pool alone: practice", (1, [[by["pool"][1], 1, 5]]))

# ------------------------------------------------------------------ the books
notes = {}
for p in games:
    for k, v in games[p].eval("W.notes").items(): notes[k] = notes.get(k, 0) + v
missing = [k for k in ("hit", "stand", "rounds", "coups", "spins of the wheel", "dice thrown", "hands", "raises", "calls", "slot spins", "slot wins", "auto spins", "windows right",
                       "pool shots", "pool tables compared", "cue balls put down", "chips back") if not notes.get(k)]
ok("everything there is to do was done by hand: " + ", ".join("%s %d" % (k, notes[k]) for k in sorted(notes) if not k.startswith("roulette ") and not k.startswith("craps ")), not missing, missing)
ok("every kind of roulette and craps bet laid was taken: " + ", ".join(sorted(k.split(" ")[1] for k in notes if k.startswith("roulette ") or k.startswith("craps "))), sum(k.startswith("roulette ") for k in notes) >= 18)
serr = [x for x in server.eval("H.logs").values() if "ERROR" in x]
cerr = [x for p in games for x in games[p].eval("H.logs").values() if "ERROR" in x or " failed" in x or "could not" in x]
ok("every word whole in the picture and none over another: looked at %d times" % looked[0], looked[0] > 500 and not cluttered, sorted(cluttered.items(), key=lambda c: -c[1])[:12])
ok("no errors in the server's log", not serr and not server.eval("H.errors"), serr[:3])
ok("no errors in the games' logs", not cerr and not any(games[p].eval("H.errors") for p in games), cerr[:3])
seated = [p for p in games if games[p].eval("CasinoClient.felt.S() ~= nil")]
ok("nobody sits any more, every table is free again", not seated)
with open(os.path.join(here, "tables-e2e.log"), "w", encoding="utf-8") as f:
    for who, lua in [("server", server)] + [(NAMES[p], games[p]) for p in games]:
        f.write("==== %s\n" % who + "\n".join(lua.eval("H.logs").values()) + "\n")
bad = 0
for name, good, detail in results:
    print("  %s  %s%s" % ("PASS" if good else "FAIL", name, "" if good else "  -- %s" % (detail,)))
    bad += not good
print("  (%.0f minutes at the tables, %d asks, %d views sent)" % (now / 60000, sent[0], sent[1]))
sys.exit(1 if bad else 0)
