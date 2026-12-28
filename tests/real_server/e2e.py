"""The rides end to end on a real Open77 server (real_server.py): real protocol clients (ride_bots), and in each client the
resources' own client scripts, all of them, in a stand-in of the game (game.lua). See README.md; the runs: rides_test.py."""
import json, math, os, queue, re, subprocess, sys, threading, time
from lupa.lua54 import LuaRuntime
import lupa.lua54 as lupa54
HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.environ.get("REAL_SERVER_DIR", "/tmp/cp-real-server")
SERVER = os.path.join(WORK, "opt", "open77-staging")
RES = os.path.join(SERVER, "resources")
BOTS = os.environ.get("RIDE_BOTS", os.path.join(WORK, "ride_bots", "Open77.Bots"))
HARNESS = os.path.join(HERE, "..", "harness.lua")
T0 = time.time()


def say(fmt, *a):
    print("[%7.2f] %s" % (time.time() - T0, fmt % a if a else fmt), flush=True)


class Bots:
    def __init__(self, n, at="127.0.0.1:42790"):
        self.p = subprocess.Popen([BOTS, at, str(n)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1, env=dict(os.environ, DOTNET_ROOT=os.environ.get("OPEN77_DOTNET") or os.environ.get("DOTNET_ROOT", "")))
        self.q = [queue.Queue() for _ in range(n)]
        self.odd = []
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self):
        for line in self.p.stdout:
            try:
                o = json.loads(line)
            except ValueError:
                self.odd.append(line)
                continue
            if "bot" in o:
                self.q[o["bot"]].put(o)
            else:
                self.odd.append(line)

    def send(self, o):
        self.p.stdin.write(json.dumps(o) + "\n")
        self.p.stdin.flush()

    def stop(self):
        try:
            self.send({"op": "stop"})
            self.p.wait(8)
        except Exception:
            self.p.kill()


def to_py(v):
    if lupa54.lua_type(v) == "table":
        keys = list(v.keys())
        if keys and all(isinstance(k, int) for k in keys) and sorted(keys) == list(range(1, len(keys) + 1)):
            return [to_py(v[i]) for i in range(1, len(keys) + 1)]
        return {str(k): to_py(v[k]) for k in keys}
    return v


class Vm:
    """One resource's client scripts, in the order of its manifest."""
    def __init__(self, name, skip=()):
        self.name = name
        d = os.path.join(RES, name)
        lua = self.lua = LuaRuntime(unpack_returned_tuples=True)
        lua.globals().py_json_decode = lambda text: lua.table_from(json.loads(text), recursive=True)
        lua.globals().py_json_encode = lambda t: json.dumps(to_py(t))
        lua.execute("json = { decode = function(t) return py_json_decode(t) end, encode = function(t) return py_json_encode(t) end }")
        lua.execute(open(HARNESS).read())
        lua.execute("H_LOAD = load")
        if os.environ.get("E2E_FRAMES"):
            lua.execute("E2E_FRAMES = true")
        lua.execute(open(os.path.join(HERE, "game.lua")).read())
        lua.execute('function GetCurrentResourceName() return "%s" end' % name)
        lua.execute("os, io, debug, package, dofile, loadfile, load, require = nil, nil, nil, nil, nil, nil, nil, nil")
        ld = lua.eval("function(s, n) local f, e = H_LOAD(s, n) if not f then error(e) end return f() end")
        man = open(os.path.join(d, "open77.lua")).read()
        man = "\n".join(l for l in man.split("\n") if not l.lstrip().startswith("--"))
        self.scripts = re.findall(r'^(?:shared_script|client_script) "([^"]+)"', man, re.M)
        sh = re.findall(r'^shared_script "([^"]+)"', man, re.M)
        order = sh + [s for s in self.scripts if s not in sh]
        self.failed = []
        for s in order:
            if s in skip:
                continue
            try:
                ld(open(os.path.join(d, s), encoding="utf-8").read(), "@" + s)
            except Exception as e:
                self.failed.append((s, str(e)[:300]))
        self.E, self.H = lua.eval("E"), lua.eval("H")
        self._frame, self._net = lua.eval("E.frame"), lua.eval("E.net")
        self.logpos = 0
        lua.eval('TriggerEvent')("onResourceStart", name)
        lua.eval('TriggerEvent')("onClientResourceStart", name)

    def logs(self):
        L = self.H.logs
        n = len(L)
        out = [L[i] for i in range(self.logpos + 1, n + 1)]
        self.logpos = n
        return out


class Game:
    """One player: the bot's connection, a Lua state per client resource, one body."""
    def __init__(self, bots, i, vms, name=None):
        self.bots, self.i, self.vms, self.name = bots, i, vms, name or ("P%d" % (i + 1))
        self.player, self.alive, self.closed = None, False, None
        self.body = [0.0, 0.0, 0.0, 0.0]
        self.events, self.log, self.travels, self.bucket = [], [], [], 0
        self.last = time.time()
        self.sent = None
        self.watch = None
        self.frames = 0
        self.out = []

    def setbody(self, x, y, z, yaw=None, by=None):
        self.body = [x, y, z, self.body[3] if yaw is None else yaw]
        for v in self.vms:
            if v is not by:
                b = v.E.body
                b.x, b.y, b.z = float(x), float(y), float(z)
                if yaw is not None:
                    b.yaw = float(yaw)

    def emit(self, name, args):
        self.out.append((time.time(), name, args))
        self.bots.send({"bot": self.i, "op": "event", "name": name, "json": json.dumps(args)})

    def command(self, line):
        say("%s: /%s", self.name, line)
        self.emit("open77:command:execute", line.split(" "))

    def step(self):
        now = time.time()
        ms = min(250.0, max(1.0, (now - self.last) * 1000))
        self.last = now
        q = self.bots.q[self.i]
        while True:
            try:
                o = q.get_nowait()
            except queue.Empty:
                break
            ev = o["ev"]
            if ev == "welcome":
                self.player = o["player"]
                self.last = now
            elif ev == "alive":
                self.alive = True
            elif ev == "closed":
                self.closed = o["why"]
                say("%s: closed: %s", self.name, o["why"])
            elif ev == "place":
                self.setbody(o["x"], o["y"], o["z"])
            elif ev == "bucket":
                self.events.append((now, "bucket", o["bytes"]))
            elif ev == "net":
                self.onnet(o["name"], o["json"], now)
        if self.player is None:                               # the client's scripts start once the session is up
            return
        for v in self.vms:
            n0 = v.E.tps
            v._frame(ms)
            if v.E.tps != n0:
                b = v.E.body
                self.setbody(b.x, b.y, b.z, b.yaw, by=v)
            out = v.E.out
            for k in range(1, len(out) + 1):
                m = out[k]
                self.emit(m.name, [to_py(m.args[j]) for j in range(1, m.args.n + 1)])
            if len(out):
                v.lua.execute("E.out = {}")
                v.E = v.lua.eval("E")
        self.frames += 1
        pose = tuple(self.body)
        if pose != self.sent:
            self.sent = pose
            self.bots.send({"bot": self.i, "op": "pose", "x": pose[0], "y": pose[1], "z": pose[2], "yaw": pose[3]})
        for v in self.vms:
            for line in v.logs():
                self.log.append((now, v.name, line))
        if self.watch:
            self.watch(self, ms)

    def onnet(self, name, text, now):
        args = json.loads(text)
        self.events.append((now, name, args))
        if name == "open77:travel:req":
            r = args[0]
            self.travels.append((now, r))
            if len(self.travels) == 1: say("%s: a travel request: %s", self.name, r)
            self.setbody(r["px"], r["py"], r["pz"], r.get("yaw"))
            self.bots.send({"bot": self.i, "op": "pose", "x": self.body[0], "y": self.body[1], "z": self.body[2], "yaw": self.body[3]})
            self.emit("open77:travel:res", [{"rid": r["rid"], "ok": True, "reason": "", "px": self.body[0], "py": self.body[1], "pz": self.body[2]}])
            return
        for v in self.vms:
            la = [v.lua.table_from(a, recursive=True) if isinstance(a, (dict, list)) else a for a in args]
            v._net(name, *la)


def pump(games, secs, until=None, fps=60.0):
    """The games' frames for so long, or until until() says so."""
    t1 = time.time() + secs
    while time.time() < t1:
        t = time.time()
        for g in games:
            g.step()
        if until and until():
            return True
        d = 1.0 / fps - (time.time() - t)
        if d > 0:
            time.sleep(d)
    return False


def server_log(pat, n0=0):
    p = os.path.join(SERVER, "server.log")
    with open(p, errors="replace") as f:
        f.seek(n0)
        return [l.rstrip("\n") for l in f if re.search(pat, l)]


def server_size():
    return os.path.getsize(os.path.join(SERVER, "server.log"))


def console(command):
    """A command to the server's own console (real_server.py's terminal)."""
    with open(os.path.join(WORK, "work", "console"), "w") as f:
        f.write(command + "\n")
