"""r26d: the palace's sounds end to end -- client/audio.lua (in lupa, on the test harness's clock) driving web/audio.js on
the real pages in Chromium (web/brendan.html with brendan.js, and web/audio.html), with the real clips.

usage: audio_e2e.py <resource dir> [<log dir>]

The pages are served from the resource folder by a local HTTP server; open77://crystal_palace/<file> (the WebHost's
scheme, which a desktop Chromium does not have) is mapped to it by the page's fetch, unless a check makes the scheme fail as
on an old client (the page must then fetch by the relative path). window.Open77 is a stand-in for the WebHost's bridge:
what the page emits is handed to the Lua page's handlers, what Lua sends is delivered to the page's handlers. Every node
the page connects to the AudioContext's destination goes through a tap: the left and right levels are measured.
A browser that wants a click before it plays sound is simulated (the context stays suspended until a real click).
Checks: the page says it is ready (and only brendan.js says ui:ready on his page); a 3D line plays panned right at full
gain, follows the player walking off (gain) and the camera turning (pan), ends; a 2D sound stopped while playing; a clip
decoded ahead, then played from the cache; a missing clip (404 both ways) started again with the package audio; the
relative path when the scheme fails; a sound stopped while loading never plays; every clip of Brendan's and the airlock's
decodes in Chromium, as long as its table says (within 0.1 s: an mp3 frame or two); the palace's own page (no Brendan); Web Audio waiting for a click, the
package audio until then, the page from the click on.
"""
import functools
import http.server
import json
import math
import os
import re
import sys
import threading
import time

try:
    from lupa.lua54 import LuaRuntime
except ImportError:
    from lupa import LuaRuntime
try:
    from lupa.lua54 import lua_type
except ImportError:
    from lupa import lua_type
from playwright.sync_api import sync_playwright

RES = os.path.abspath(sys.argv[1])
LOGDIR = sys.argv[2] if len(sys.argv) > 2 else os.path.dirname(os.path.abspath(__file__))
HERE = os.path.dirname(os.path.abspath(__file__))
failures = 0


def report(name, ok, detail=None):
    global failures
    if not ok:
        failures += 1
    print("  %s  %s%s" % ("PASS" if ok else "FAIL", name, "" if ok or detail is None else "  -- " + str(detail)[:400]))


# ------------------------------------------------------------------ the clips and their lengths (the tables)
voice = open(os.path.join(RES, "server", "brendan_voice.lua")).read()
LINES = {f: float(s) for f, s in re.findall(r'file = "(audio/brendan/\w+\.mp3)", seconds = ([\d.]+)', voice)}
cfg = open(os.path.join(RES, "shared", "config.lua")).read()
AIR = {}
for f, s in re.findall(r'file = "(audio/airlock_\w+\.mp3)", seconds = ([\d.]+)', cfg):
    AIR[f] = float(s)
for f, z, d in re.findall(r'file = "(audio/airlock_\w+_%s\.mp3)", seconds = \{ heart = ([\d.]+), michael = ([\d.]+) \}', cfg):
    AIR[f.replace("%s", "heart")] = float(z)
    AIR[f.replace("%s", "michael")] = float(d)

# ------------------------------------------------------------------ the pages' server
seen = []


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        seen.append(self.path)
        return super().do_GET()


srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=RES))
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = "http://127.0.0.1:%d" % srv.server_address[1]

INIT = r"""
(() => {
  const handlers = {};
  window.__out = [];
  window.__readyCalls = 0;
  window.Open77 = {
    on: (ev, fn) => { (handlers[ev] = handlers[ev] || []).push(fn); return 1; },
    emit: (ev, payload) => { window.__out.push([ev, JSON.parse(JSON.stringify(payload === undefined ? {} : payload))]); },
    ready: () => { window.__readyCalls++; window.__out.push(["ui:ready", {}]); },
    invoke: async () => ({}),
  };
  window.__deliver = (ev, payload) => { (handlers[ev] || []).forEach(fn => fn(payload)); return (handlers[ev] || []).length; };
  // open77://crystal_palace/<file> -> this server; __scheme = "unknown": the scheme fails as on a client without it
  const realFetch = window.fetch.bind(window);
  window.__scheme = "serve";
  window.fetch = (u, o) => {
    const s = String(u);
    if (s.startsWith("open77://")) {
      if (window.__scheme === "unknown") return Promise.reject(new TypeError("Failed to fetch"));
      const m = s.match(/^open77:\/\/crystal_palace\/(.*)$/);
      return realFetch(location.origin + "/" + (m ? m[1] : "nope"), o);
    }
    return realFetch(u, o);
  };
  const RealAC = window.AudioContext;
  const realResume = RealAC.prototype.resume, realSuspend = RealAC.prototype.suspend;
  const stateGet = Object.getOwnPropertyDescriptor(BaseAudioContext.prototype, "state").get;
  function Tapped(...a) {
    const ctx = new RealAC(...a);
    if (window.__blockAudio) {
      // a browser that wants a click or a key first: suspended, resume() waits until there has been one
      let blocked = true;
      const waiting = [];
      Object.defineProperty(ctx, "state", { get: () => blocked ? "suspended" : stateGet.call(ctx) });
      realSuspend.call(ctx);
      ctx.resume = function () {
        if (blocked && navigator.userActivation && navigator.userActivation.isActive) {
          blocked = false;
          return realResume.call(ctx).then(() => { waiting.splice(0).forEach(r => r()); });
        }
        if (blocked) return new Promise(r => waiting.push(r));
        return realResume.call(ctx);
      };
    }
    const dest = ctx.destination;
    const tap = ctx.createGain();
    const split = ctx.createChannelSplitter(2);
    const L = ctx.createAnalyser(), R = ctx.createAnalyser();
    L.fftSize = R.fftSize = 2048;
    tap.connect(dest);
    tap.connect(split); split.connect(L, 0); split.connect(R, 1);
    Object.defineProperty(ctx, "destination", { get: () => tap });
    window.__tap = { ctx, L, R };
    return ctx;
  }
  Tapped.prototype = RealAC.prototype;
  window.AudioContext = Tapped;
  window.__levels = async (ms) => {
    let mL = 0, mR = 0;
    const t = Date.now();
    while (Date.now() - t < ms) {
      await new Promise(r => setTimeout(r, 40));
      if (!window.__tap) continue;
      const a = new Float32Array(2048), b = new Float32Array(2048);
      window.__tap.L.getFloatTimeDomainData(a); window.__tap.R.getFloatTimeDomainData(b);
      const rms = x => Math.sqrt(x.reduce((s, v) => s + v * v, 0) / x.length);
      mL = Math.max(mL, rms(a)); mR = Math.max(mR, rms(b));
    }
    return [mL, mR];
  };
  window.__node = (id) => {
    const s = window.PalaceAudio && window.PalaceAudio.live.get(id);
    return s ? { gain: s.gain.gain.value, pan: s.pan ? s.pan.pan.value : null } : null;
  };
})();
"""

LUA_SETUP = r"""
local cam = { pos = { x = 100.0, y = 200.0, z = 31.6 }, fwd = { x = 0.0, y = 1.0, z = 0.0 } }
E = { me = { x = 100.0, y = 200.0, z = 31.45 }, cam = cam, natives = {} }
Open77 = {
    time = { monotonic = function() return H.now / 1000 end },
    character = { position = function() return E.me.x, E.me.y, E.me.z end },
    camera = { view = function() return { position = cam.pos, forward = cam.fwd, fov = 70 } end },
    webui = { create = function(opts) return E.mkpage(E_create(opts.entry)) end },
}
E.pages = {}
function E.mkpage(link)
    local pg = { handlers = {}, link = link }
    function pg.on(self, ev, fn) self.handlers[ev] = fn return 1 end
    function pg.send(self, ev, payload) return E_send(self.link, ev, payload) end
    E.pages[#E.pages + 1] = pg
    return pg
end
local n = 0
local function alloc(kind, file, at, opts)
    n = n + 1
    E.natives[#E.natives + 1] = { h = n, kind = kind, file = file }
    return n
end
function Play2DSound(file, opts) return alloc("2D", file, nil, opts) end
function Play3DSound(file, at, opts) return alloc("3D", file, at, opts) end
function GetSoundState(h) return { status = "playing", position = 0.1, duration = 3.0, cached = false, error = "" } end
function DestroySound(h) return true end
function E.walk(x) E.me.x, cam.pos.x = x, x end
function E.face(x, y) cam.fwd = { x = x, y = y, z = 0.0 } end
function E.advance(ms) H.run(H.now + ms) end
"""


def to_py(v):
    if lua_type(v) == "table":
        return {(k if isinstance(k, str) else str(k)): to_py(v[k]) for k in list(v.keys())}
    return v


class Link:
    def __init__(self, ctx, entry):
        self.ctx, self.entry, self.page, self.queue, self.events, self.lua_page = ctx, entry, None, [], [], None


class World:
    """one game: a Lua runtime with client/audio.lua, its pages in one browser context"""

    def __init__(self, browser, block=False):
        self.ctx = browser.new_context()
        self.ctx.add_init_script(("window.__blockAudio = true;" if block else "") + INIT)
        self.links = []
        lua = LuaRuntime(unpack_returned_tuples=True)
        self.lua = lua
        lua.execute(open(os.path.join(HERE, "harness.lua")).read())
        lua.globals().E_send = self._send
        lua.globals().E_create = self._create
        lua.execute(LUA_SETUP)
        lua.execute("CrystalPalace = CrystalPalace or {}")
        fn = lua.eval("function(s, n) local f, e = load(s, n) if not f then error(e) end return f() end")
        fn(open(os.path.join(RES, "client", "audio.lua")).read(), "@client/audio.lua")
        self.E = lua.globals().E
        self.S = lua.eval("CrystalPalace.sound")
        self.last = time.time()

    def _send(self, link, ev, payload):
        link.queue.append((ev, to_py(payload)))
        return True

    def _create(self, entry):
        # called from Lua (Open77.webui.create): the Lua side makes the page's table (E.mkpage), found by flush()
        lk = Link(self.ctx, entry)
        self.links.append(lk)
        return lk

    def open_brendan(self):
        """client/brendan.lua's page: made by him, handed over to the audio module"""
        lk = self._create("web/brendan.html")
        pages = self.E["pages"]
        self.E.mkpage(lk)
        lk.lua_page = pages[len(pages)]
        return lk                      # opened by the next pump, after the caller handed it over (as brendan.lua does)

    def flush(self):
        for lk in self.links:
            if lk.lua_page is None:
                pages = self.E["pages"]
                for i in range(1, len(pages) + 1):
                    if pages[i]["link"] is lk:
                        lk.lua_page = pages[i]
            if lk.page is None:
                lk.page = self.ctx.new_page()
                lk.page.goto(BASE + "/" + lk.entry)
            while lk.queue:
                ev, payload = lk.queue.pop(0)
                lk.page.evaluate("([e, p]) => window.__deliver(e, p)", [ev, payload])
            out = lk.page.evaluate("() => window.__out.splice(0)")
            for ev, payload in out:
                lk.events.append((ev, payload))
                fn = lk.lua_page["handlers"][ev]
                if fn is not None:
                    fn(self.lua.table_from(payload, recursive=True))

    def pump(self, ms, until=None):
        end = time.time() + ms / 1000.0
        while True:
            self.flush()
            now = time.time()
            dt = int((now - self.last) * 1000)
            if dt > 0:
                self.E.advance(dt)
                self.last += dt / 1000.0
            if until is not None and until():
                return True
            if now >= end:
                return until is None
            time.sleep(0.015)

    def logs(self):
        L = self.lua.eval("H.logs")
        return [L[i] for i in range(1, len(L) + 1)]

    def find(self, pattern):
        rx = re.compile(pattern)
        for line in self.logs():
            if rx.search(line):
                return line
        return None

    def state(self, h):
        st = self.S.state(h)
        if isinstance(st, tuple):
            st = st[0]
        return to_py(st) if st is not None else None

    def save(self, name):
        with open(os.path.join(LOGDIR, name), "w") as f:
            f.write("\n".join(self.logs()) + "\n")

    def errors(self):
        return self.lua.eval("H.errors or 0")


def lit(s):
    return re.escape(s)


AT = None
OPTS = None
with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])

    # ============================================================== 1. Brendan's page carries the palace's sounds
    print("== audio end to end (r26d: client/audio.lua and web/audio.js on Brendan's page in Chromium, the real clips)")
    w = World(browser)
    lk = w.open_brendan()
    w.S.adopt(lk.lua_page, "web/brendan.html")
    AT = w.lua.table_from({"x": 102.0, "y": 200.0, "z": 31.45})
    OPTS = w.lua.table_from({"volume": 1.0, "minDistance": 2.5, "maxDistance": 16.0})
    ok = w.pump(8000, until=lambda: w.find(r"audio: the palace's page \(web/brendan\.html\) is ready in") is not None)
    line = w.find(r"audio: the palace's page \(web/brendan\.html\) is ready in \d+ ms: Web Audio running at \d+ Hz -- the "
                  r"palace's sounds play on it, where the game's sound plays")
    report("the page (brendan.html with audio.js) says it is ready: Web Audio running", ok and line is not None, line)
    report("on his page only brendan.js says ui:ready (audio.js leaves it to him)",
           lk.page.evaluate("() => window.__readyCalls") == 1, lk.page.evaluate("() => window.__readyCalls"))
    report("brendan.js is there too (his menu's handlers on the same page)",
           lk.page.evaluate("() => !!document.getElementById('menu')") and
           lk.page.evaluate("() => typeof window.PalaceAudio === 'object'"))

    # a long line of his, 3D, 2 m to the camera's right
    long_line = max(LINES, key=lambda f: LINES[f])
    h = w.S.play3D(long_line, AT, OPTS)
    w.pump(5000, until=lambda: (w.state(h) or {}).get("status") == "playing")
    w.pump(300)
    st = w.state(h) or {}
    node = lk.page.evaluate("(id) => window.__node(id)", h)
    lv = lk.page.evaluate("(ms) => window.__levels(ms)", 600)
    report("his longest line (%s, %.2f s) plays on the page: playing, fetched by open77://, as long as the table says"
           % (long_line, LINES[long_line]), st.get("status") == "playing" and st.get("via") == "open77"
           and abs(st.get("duration", 0) - LINES[long_line]) < 0.08 and st.get("output") == "page", st)
    report("...at full gain (2 m: within 2.5 m), panned right (0.8)", node and abs(node["gain"] - 1) < 0.01
           and abs(node["pan"] - 0.8) < 0.01, node)
    report("...heard: the right channel loud, the left ~6x quieter (equal-power pan 0.8)", lv[1] > 0.01 and lv[1] > 3 * lv[0], lv)
    w.E.walk(102.0 - 9.25)
    w.pump(500)
    node = lk.page.evaluate("(id) => window.__node(id)", h)
    report("the player walks off to 9.25 m: the page's gain follows (0.5)", node and abs(node["gain"] - 0.5) < 0.03, node)
    w.E.face(1.0, 0.0)
    w.pump(500)
    node = lk.page.evaluate("(id) => window.__node(id)", h)
    lv2 = lk.page.evaluate("(ms) => window.__levels(ms)", 600)
    report("the camera turns to face it: the pan goes to the middle, left and right alike",
           node and abs(node["pan"]) < 0.03 and lv2[0] > 0.003 and 0.7 < lv2[0] / max(lv2[1], 1e-9) < 1.4, [node, lv2])
    w.pump(int(LINES[long_line] * 1000) + 3000, until=lambda: (w.state(h) or {}).get("status") == "ended")
    report("it ends: the page says so; nothing left playing on the page", (w.state(h) or {}).get("status") == "ended"
           and lk.page.evaluate("() => window.PalaceAudio.live.size") == 0, w.state(h))
    w.S.destroy(h)
    w.E.walk(100.0)
    w.E.face(0.0, 1.0)

    # 2D, stopped while it plays
    h2 = w.S.play2D("audio/airlock_pressure_heart.mp3", w.lua.table_from({"volume": 0.8}))
    w.pump(4000, until=lambda: (w.state(h2) or {}).get("status") == "playing")
    node = lk.page.evaluate("(id) => window.__node(id)", h2)
    report("a 2D clip (the PA's pressure line) plays at its volume, in the middle", node and abs(node["gain"] - 0.8) < 0.01
           and abs(node["pan"]) < 0.01, node)
    w.S.destroy(h2)
    w.pump(400)
    stopped = [p for ev, p in lk.events if ev == "audio:state" and p.get("id") == h2 and p.get("status") == "stopped"]
    report("released while it plays: stopped on the page (said so), nothing left", len(stopped) == 1
           and lk.page.evaluate("() => window.PalaceAudio.live.size") == 0, stopped)

    # decoded ahead, then played from the cache
    h3 = w.S.play2D("audio/airlock_vent.mp3", w.lua.table_from({"volume": 0, "paused": True}))
    w.pump(4000, until=lambda: (w.state(h3) or {}).get("status") == "paused")
    st3 = w.state(h3) or {}
    report("decoded ahead (paused): decoded on the page, as long as the table says, never played",
           st3.get("status") == "paused" and abs(st3.get("duration", 0) - AIR["audio/airlock_vent.mp3"]) < 0.08
           and lk.page.evaluate("() => window.PalaceAudio.live.size") == 0, st3)
    w.S.destroy(h3)
    h4 = w.S.play2D("audio/airlock_vent.mp3", w.lua.table_from({"volume": 0.75}))
    w.pump(3000, until=lambda: (w.state(h4) or {}).get("status") == "playing")
    st4 = w.state(h4) or {}
    report("...then played: from the page's cache (cached, at once)", st4.get("status") == "playing" and st4.get("cached") is True
           and st4.get("startMs", 999) < 100, st4)
    w.S.destroy(h4)

    # a clip that is not there: 404 both ways -> the package audio at once
    nn = len(w.E["natives"])
    h5 = w.S.play3D("audio/brendan/zz_missing.mp3", AT, OPTS)
    w.pump(3000, until=lambda: len(w.E["natives"]) > nn)
    line = w.find(r"audio: the page could not play audio/brendan/zz_missing\.mp3: fetch_failed: HTTP 404 \(and by its relative "
                  r"path: HTTP 404\)")
    report("a clip that is not there: the page says why (404 by open77:// and by its relative path), the package audio plays "
           "it at once", line is not None and len(w.E["natives"]) == nn + 1
           and w.find(r"audio: audio/brendan/zz_missing\.mp3: started again with Open77's package audio") is not None, line)
    w.S.destroy(h5)

    # the scheme fails (an old client): the relative path
    lk.page.evaluate("() => { window.__scheme = 'unknown'; }")
    before = len(seen)
    h6 = w.S.play2D("audio/airlock_seal.mp3", w.lua.table_from({"volume": 0.85}))
    w.pump(4000, until=lambda: (w.state(h6) or {}).get("status") == "playing")
    st6 = w.state(h6) or {}
    report("open77:// fails (a client without it): the clip comes by its path relative to the page (../audio/...)",
           st6.get("status") == "playing" and st6.get("via") == "relative" and "/audio/airlock_seal.mp3" in seen[before:], st6)
    lk.page.evaluate("() => { window.__scheme = 'serve'; }")
    w.pump(3500)
    w.S.destroy(h6)

    # stopped while it loads: never plays
    big = sorted(LINES, key=lambda f: -LINES[f])[1]
    h7 = w.S.play3D(big, AT, OPTS)
    w.S.destroy(h7)
    w.pump(2500)
    played7 = [p for ev, p in lk.events if ev == "audio:state" and p.get("id") == h7]
    report("released before the page had it: it never plays (no state for it, nothing live)", played7 == []
           and lk.page.evaluate("() => window.PalaceAudio.live.size") == 0, played7)

    # every clip decodes in Chromium, as long as its table says
    allc = dict(LINES)
    allc.update(AIR)
    hs = {}
    for f in sorted(allc):
        hs[f] = w.S.play2D(f, w.lua.table_from({"volume": 0, "paused": True}))
    w.pump(90000, until=lambda: all((w.state(hh) or {}).get("status") in ("paused", "error") for hh in hs.values()))
    bad, worst = [], (0.0, None)
    for f, hh in hs.items():
        s = w.state(hh) or {}
        if s.get("status") != "paused":
            bad.append((f, s.get("status"), s.get("error")))
            continue
        dev = abs(s.get("duration", 0) - allc[f])
        if dev > worst[0]:
            worst = (dev, f)
        if dev >= 0.1:
            bad.append((f, "length %.3f, the table %.2f" % (s.get("duration", 0), allc[f])))
    report("every clip decodes in Chromium (%d of Brendan's, %d of the airlock's), each as long as its table says (worst "
           "%.3f s off: %s)" % (len(LINES), len(AIR), worst[0], worst[1]), len(hs) == len(LINES) + len(AIR) and not bad, bad[:5])
    for hh in hs.values():
        w.S.destroy(hh)
    w.pump(300)
    report("no task errors in the game", w.errors() == 0, w.errors())
    w.save("audio-e2e-brendanpage.log")
    w.ctx.close()

    # ============================================================== 2. no Brendan: the palace's own page
    print("== audio end to end (r26d: the palace's own page, web/audio.html, when there is no Brendan page)")
    w = World(browser)
    ok = w.pump(9000, until=lambda: w.find(r"audio: the palace's page \(web/audio\.html\) is ready in") is not None)
    report("after 5 s with no Brendan page the palace makes its own (web/audio.html) and it says it is ready",
           ok and len(w.links) == 1 and w.links[0].entry == "web/audio.html"
           and w.find(r"audio: \d+\.\d+\.\d+: the palace's sounds \(Brendan, the airlock\) play on its own audio page \(web/audio\.html") is not None,
           [lk_.entry for lk_ in w.links])
    report("on its own page audio.js says ui:ready itself (data-ready)", w.links and w.links[0].page.evaluate("() => window.__readyCalls") == 1)
    h = w.S.play2D("audio/airlock_welcome_heart.mp3", w.lua.table_from({"volume": 1.0}))
    w.pump(4000, until=lambda: (w.state(h) or {}).get("status") == "playing")
    lv = w.links[0].page.evaluate("(ms) => window.__levels(ms)", 600)
    report("the PA's welcome plays on it, heard on both sides alike", (w.state(h) or {}).get("status") == "playing"
           and lv[0] > 0.01 and 0.7 < lv[0] / max(lv[1], 1e-9) < 1.4, [w.state(h), lv])
    w.S.destroy(h)
    w.pump(300)
    report("no task errors in the game", w.errors() == 0, w.errors())
    w.save("audio-e2e-ownpage.log")
    w.ctx.close()

    # ============================================================== 3. a browser that wants a click first
    print("== audio end to end (r26d: Web Audio waiting for a click on the page)")
    w = World(browser, block=True)
    lk = w.open_brendan()
    w.S.adopt(lk.lua_page, "web/brendan.html")
    AT = w.lua.table_from({"x": 102.0, "y": 200.0, "z": 31.45})
    OPTS = w.lua.table_from({"volume": 1.0, "minDistance": 2.5, "maxDistance": 16.0})
    ok = w.pump(9000, until=lambda: w.find(r"audio: the palace's page \(web/brendan\.html\) is ready in") is not None)
    line = w.find(r"is ready in \d+ ms: Web Audio suspended at \d+ Hz -- not running yet \(audio_blocked: suspended\): "
                  r"Open77's package audio until it runs \(a click or a key on the page starts it\)")
    report("the page says it is ready, its Web Audio not running yet (waiting for a click)", ok and line is not None, line)
    nn = len(w.E["natives"])
    h = w.S.play3D(long_line, AT, OPTS)
    w.pump(300)
    report("meanwhile his lines play with the package audio at once (nothing sent to the page)", isinstance(h, int)
           and len(w.E["natives"]) == nn + 1 and not [1 for ev, p in lk.events if ev == "audio:state"])
    w.S.destroy(h)
    lk.page.mouse.click(5, 5)
    ok = w.pump(3000, until=lambda: w.find(r"audio: the page's Web Audio is running now: the palace's sounds play on it") is not None)
    report("a click on the page (as on his menu): its Web Audio runs, logged", ok)
    h = w.S.play3D(long_line, AT, OPTS)
    w.pump(4000, until=lambda: (w.state(h) or {}).get("status") == "playing")
    lv = lk.page.evaluate("(ms) => window.__levels(ms)", 500)
    report("...and from then on his lines play on the page, heard", isinstance(h, str) and (w.state(h) or {}).get("status") == "playing"
           and lv[1] > 0.01, [w.state(h), lv])
    w.S.destroy(h)
    w.pump(300)
    report("no task errors in the game", w.errors() == 0, w.errors())
    w.save("audio-e2e-click.log")
    w.ctx.close()
    browser.close()
srv.shutdown()
print("audio end to end: %s" % ("ALL PASS" if failures == 0 else "%d FAILED" % failures))
sys.exit(1 if failures else 0)
