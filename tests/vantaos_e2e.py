#!/usr/bin/env python3
"""VANTA//OS on the palace's desks, end to end (r45): the real server script, the real client scripts of two players and the
real page, in two real browser windows of different shapes -- clicked, typed into, dragged, handed over, left.

  python3 tests/vantaos_e2e.py [resources/open77_vantaos] [--shots DIR]
"""
import json, os, subprocess, sys, time
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
args = [a for a in sys.argv[1:] if not a.startswith("--")]
SHOTS = sys.argv[sys.argv.index("--shots") + 1] if "--shots" in sys.argv else None
if SHOTS: args = [a for a in args if a != SHOTS]
RES = os.path.abspath(args[0] if args else os.path.join(HERE, "..", "resources", "open77_vantaos"))
LOG = open(os.path.join(HERE, "vantaos-e2e-test.log"), "w", encoding="utf-8")
bad = 0


def check(name, ok, detail=None):
    global bad
    bad += not ok
    line = "  %s  %s%s" % ("PASS" if ok else "FAIL", name, "" if ok or detail is None else "  -- %s" % (str(detail)[:400],))
    print(line); LOG.write(line + "\n")


BRIDGE = """() => { const H = {}; window.__fire = (n, v) => (H[n] || []).forEach((h) => h(v));
  window.Open77 = { on(n, h) { (H[n] = H[n] || []).push(h); return () => {}; }, cursor: { set: async (s) => { window.__cursor = s; } },
    emit(n, v) { window.__emit(JSON.stringify([n, v === undefined ? {} : v])); } }; }"""


class World:
    def __init__(self, browser, shapes):
        self.lua = subprocess.Popen([os.environ.get("LUA", "lua5.4"), os.path.join(HERE, "vantaos_world.lua"), RES], stdin=subprocess.PIPE,
                                    stdout=subprocess.PIPE, text=True, encoding="utf-8", bufsize=1)
        self.browser, self.shapes, self.pages, self.events, self.logs, self.hud, self.cams, self.queue, self.state_, self.errors = browser, shapes, {}, [], [], [], [], [], None, []
        self.opts, self.focus, self.pid = {}, {}, {}
        self.hold = False               # a page whose loading never ends

    def order(self, **q):
        self.lua.stdin.write(json.dumps(q) + "\n"); self.lua.stdin.flush(); got = []
        while True:
            line = self.lua.stdout.readline()
            if not line: raise SystemExit("the Lua side ended: " + str(self.lua.poll()))
            m = json.loads(line)
            if m["t"] == "done": break
            got.append(m)
        for m in got: self.take(m)
        return got

    def take(self, m):
        t = m["t"]
        if t == "log": self.logs.append(m["text"]); LOG.write("      [%s] %s\n" % (m["who"], m["text"]))
        elif t == "error": self.errors.append(m["text"]); LOG.write("      ERROR %s\n" % m["text"])
        elif t == "hud": self.hud.append((m["pid"], m["text"]))
        elif t == "event": self.events.append((m["who"], m["name"], m["args"]))
        elif t == "cam": self.cams.append(m)
        elif t == "state": self.state_ = m
        elif t == "page_create":
            w, h = self.shapes[m["pid"]]; ref = m["opts"]["height"]; cw = round(ref * w / h)          # the host's rule: the height given, the width the screen's shape
            ctx = self.browser.new_context(viewport={"width": cw, "height": ref}); pg = ctx.new_page(); n = m["pg"]
            pg.expose_function("__emit", lambda s, n=n: self.queue.append((n, json.loads(s))))
            pg.on("pageerror", lambda e: self.errors.append("page: " + str(e)))
            pg.add_init_script("(" + BRIDGE + ")()")
            self.pages[n], self.opts[n], self.pid[n] = pg, m["opts"], m["pid"]
            if not self.hold: pg.goto("file://" + os.path.join(RES, m["opts"]["entry"]))
        elif t == "page_send":
            pg = self.pages.get(m["pg"])
            if pg and not self.hold: pg.evaluate("([n, v]) => window.__fire && window.__fire(n, v)", [m["ev"], m.get("p") or {}])
        elif t == "page_focus": self.focus[m["pid"]] = m["on"]
        elif t == "page_destroy":
            pg = self.pages.pop(m["pg"], None)
            if pg: pg.context.close()

    def run(self, ms, slice_=60):
        """the world's clock and the browser's go together"""
        t = 0
        while t < ms:
            t0 = time.time(); self.order(**{"do": "run", "ms": slice_}); t += slice_
            q, self.queue = self.queue, []
            for n, (ev, p) in q: self.order(**{"do": "page", "pg": n, "ev": ev, "p": p})
            left = slice_ - (time.time() - t0) * 1000
            p = next(iter(self.pages.values()), None)
            if p: p.wait_for_timeout(max(1, left))
            elif left > 0 and ms < 3000: time.sleep(left / 1000)

    def state(self): self.order(**{"do": "state"}); return self.state_
    def doc(self):
        n = len(self.logs); self.order(**{"do": "dump"}); return " ".join(self.logs[n:])
    def page(self, pid): return next((p for n, p in self.pages.items() if self.pid[n] == pid), None)


def at(pg, x, y):
    """a place of the 1600 x 900 desktop in the window"""
    r = pg.evaluate("() => { const r = document.querySelector('#screen').getBoundingClientRect(); return [r.x, r.y, r.width, r.height]; }")
    return r[0] + x * r[2] / 1600, r[1] + y * r[3] / 900


def click(w, pg, x, y, n=1):
    X, Y = at(pg, x, y); pg.mouse.move(X, Y); w.run(120)
    for _ in range(n): pg.mouse.down(); pg.mouse.up()
    w.run(240)


def mid(pg, sel):
    r = pg.evaluate("(s) => { const e = document.querySelector(s); if (!e) return null; const r = e.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; }", sel)
    return r


def press(w, pg, sel):
    r = mid(pg, sel)
    if not r: return False
    pg.mouse.move(*r); w.run(120); pg.mouse.down(); pg.mouse.up(); w.run(300); return True


def shot(pg, name):
    if SHOTS: os.makedirs(SHOTS, exist_ok=True); pg.screenshot(path=os.path.join(SHOTS, name + ".png"))


DEF = {"id": "palace_monitoring_2", "position": {"x": 0.0, "y": 0.0, "z": 0.0}, "yaw": 0.0, "bucket": 0, "desk": True}
with sync_playwright() as pw:
    b = pw.chromium.launch()
    w = World(b, {1: (2560, 1600), 2: (5120, 1440)})
    w.order(**{"do": "place", "def": DEF}); w.order(**{"do": "join", "pid": 1}); w.order(**{"do": "join", "pid": 2}); w.run(2500)
    s = w.state()
    check("a desk console is placed without a prop of its own", s["props"] == 0 and s["list"][0]["id"] == DEF["id"] and s["list"][0]["desk"] is True, s)
    check("both players get its prompt; no page is open while nobody sits there", s["pages"] == 0 and s["prompts"] == {"p1": ["Use the console"], "p2": ["Use the console"]}, s)
    # ------------------------------------------------------------------ sitting down
    t0 = s["now"]; w.order(**{"do": "event", "pid": 1, "name": "open77_vantaos:use"}); w.run(900)
    p1 = w.page(1); s = w.state()
    check("E: one page, over the whole screen, in front, with the keyboard and the mouse", p1 is not None and s["pages"] == 1 and w.focus.get(1) is True
          and w.opts[1]["entry"] == "web/full.html" and w.opts[1]["layer"] == "menu" and "worldScreen" not in w.opts[1], (s, w.opts))
    check("the view goes up to the monitor", w.cams and w.cams[0]["on"] and abs(w.cams[0]["at"]["y"] - w.cams[0]["look"]["y"] - 0.92) < .01 and abs(w.cams[0]["look"]["y"] + 0.50) < .01 and abs(w.cams[0]["look"]["z"] - 1.2175) < .01, w.cams)
    check("its own prompt is away, the other player's says who is there", s["prompts"] == {"p1": ["-"], "p2": ["Look over the shoulder"]}, s["prompts"])
    check("the palace is told that somebody sits there", ("P1", "open77_vantaos:sat", [DEF["id"], True]) in w.events, w.events)
    w.run(600); boot = p1.evaluate("() => !document.querySelector('#boot').classList.contains('hidden')")
    check("the console starts up (VANTA//OS's boot)", boot and "power=true" in w.doc(), w.doc())
    w.run(5600)
    check("then the desktop, the player its operator", p1.evaluate("() => document.querySelector('#boot').classList.contains('hidden') && !document.body.classList.contains('viewer') && document.body.classList.contains('in')")
          and "PANAM" in p1.inner_text("#bar .chip"), p1.inner_text("#bar .chip"))
    r = p1.evaluate("() => { const m = document.querySelector('#bezel').getBoundingClientRect(); return [m.left, m.top, innerWidth - m.right, innerHeight - m.bottom]; }")
    check("16:10: the whole monitor is on the screen, in its middle", min(r) >= 0 and abs(r[0] - r[2]) < 3 and max(r) < 200, r)
    # ------------------------------------------------------------------ working with it
    press(w, p1, '#dock [data-app="palace"]'); w.run(300)
    check("a click on the dock opens the palace's program (on the server too)", "palace@" in w.doc() and p1.locator('.win[data-win="palace"]').count() == 1, w.doc())
    shot(p1, "1-palace")
    w.order(**{"do": "event", "pid": 1, "name": "open77_vantaos:palace", "arg": {"at": "23:10:05 UTC", "online": 9, "aboard": 7, "occupied": 2, "alerts": 1,
             "rows": [{"id": "L2", "name": "West casino", "who": "Judy, River", "count": 2}, {"id": "U1", "name": "Resort lobby", "who": "!Jackie", "count": 1, "alert": True}],
             "scans": [{"at": "23:08", "name": "Judy", "where": "Dock 1", "result": "CLEAR"}]}}); w.run(300)
    press(w, p1, '[data-tab="station"]')
    check("the staff's list is in it: who is where", "West casino" in p1.inner_text(".pal .lvls") and "7" in p1.inner_text(".pal .live"), p1.inner_text(".pal"))
    shot(p1, "2-station"); press(w, p1, '[data-tab="scans"]')
    check("the checkpoints' scans too", "Dock 1" in p1.inner_text(".pal .scans"), p1.inner_text(".pal .scans"))
    press(w, p1, '[data-tab="cams"]'); press(w, p1, '[data-cam="CAM11"]')
    check("a camera picked", p1.inner_text(".pal .info .nm").strip().lower() == "terrarium", p1.inner_text(".pal .info"))
    missing = p1.evaluate("async () => { const out = []; for (const d of document.querySelectorAll('.pal .th')) { const u = getComputedStyle(d).backgroundImage.slice(5, -2); await new Promise((r) => { const i = new Image(); i.onload = r; i.onerror = () => { out.push(u.split('/').pop()); r(); }; i.src = u; }); } return out; }")
    check("every camera has its picture", not missing, missing)
    press(w, p1, '#dock [data-app="notes"]'); press(w, p1, '.win[data-win="notes"] textarea'); p1.keyboard.type("eE jJ meet at the Afterlife", delay=15); w.run(500)
    check("typing stays in the console (an E or a J does not leave it)", w.state()["pages"] == 1 and p1.input_value('.win[data-win="notes"] textarea') == "eE jJ meet at the Afterlife", w.state())
    # ------------------------------------------------------------------ somebody else comes
    w.order(**{"do": "event", "pid": 2, "name": "open77_vantaos:use"}); w.run(1500); p2 = w.page(2)
    check("a second player's E: a page of theirs on the same desktop", p2 is not None and p2.locator(".win").count() == 2 and p2.input_value('.win[data-win="notes"] textarea') == "eE jJ meet at the Afterlife", w.state())
    check("they watch: the monitor's edge says who has it, and that they asked", "PANAM" in p2.inner_text("#role") and p2.evaluate("() => document.body.classList.contains('viewer')"), p2.inner_text("#role"))
    r = p2.evaluate("() => { const m = document.querySelector('#bezel').getBoundingClientRect(); return [m.left, m.top, innerWidth - m.right, innerHeight - m.bottom]; }")
    check("32:9: the whole monitor is on the screen, in its middle", min(r) >= 0 and abs(r[0] - r[2]) < 3 and abs(r[1]) < 60, r)
    X, Y = at(p1, 700, 300); p1.mouse.move(X, Y); w.run(500)
    c = p2.evaluate("() => { const m = new DOMMatrix(document.querySelector('#cursor').style.transform); return [m.e, m.f, document.querySelector('#cursor').classList.contains('hidden')]; }")
    check("they see the first one's pointer where it is", abs(c[0] - 700) < 4 and abs(c[1] - 300) < 4 and not c[2], c)
    check("the first one is told who waits", p1.locator("#banner button").count() == 2 and "JUDY" in p1.inner_text("#banner"), p1.inner_text("#banner"))
    shot(p1, "3-asked"); shot(p2, "4-watching")
    press(w, p1, '#banner [data-act="allow"]'); w.run(400)
    check("handed over: the second one has it, the first one watches", "JUDY" in p1.inner_text("#role") and p1.evaluate("() => document.body.classList.contains('viewer')") and not p2.evaluate("() => document.body.classList.contains('viewer')"), (p1.inner_text("#role"), p2.inner_text("#role")))
    a = p2.evaluate("() => { const r = document.querySelector('.win[data-win=\"notes\"]').style.transform; return r; }")
    r = mid(p2, '.win[data-win="notes"] .tb .title'); p2.mouse.move(*r); w.run(80); p2.mouse.down(); w.run(80)
    for k in range(1, 9): p2.mouse.move(r[0] + 22 * k, r[1] + 9 * k); w.run(60)
    p2.mouse.up(); w.run(500)
    a2, b2 = p2.evaluate("() => document.querySelector('.win[data-win=\"notes\"]').style.transform"), p1.evaluate("() => document.querySelector('.win[data-win=\"notes\"]').style.transform")
    check("a window dragged on a 32:9 screen moves the same on the other one's 16:10", a2 != a and a2 == b2, (a, a2, b2))
    X, Y = at(p1, 800, 120); p1.mouse.move(X, Y); w.run(60); p1.mouse.down(); p1.mouse.up(); w.run(500)
    check("a click of the one who watches asks for it", "PANAM" in p2.inner_text("#banner") and "asked" in p1.inner_text("#role").lower(), (p2.inner_text("#banner"), p1.inner_text("#role")))
    # ------------------------------------------------------------------ a camera, live
    press(w, p2, '.win[data-win="palace"] .tb .title'); press(w, p2, '[data-tab="cams"]'); press(w, p2, '[data-cam="CAM08"]'); press(w, p2, '[data-watch]'); w.run(600)
    check("Watch live: the page goes, the palace is asked for that camera", ("P2", "open77_vantaos:camera", ["CAM08", DEF["id"]]) in w.events and w.page(2) is None and w.focus.get(2) is False, [e for e in w.events if "camera" in e[1]])
    check("the console goes to whoever waited", "viewer" not in (p1.evaluate("() => document.body.className")), p1.evaluate("() => document.body.className"))
    # ------------------------------------------------------------------ leaving
    p1.keyboard.press("Escape"); w.run(900); s = w.state()
    check("Esc: no page, the keyboard back, the view back, the console free, the prompts back", s["pages"] == 0 and w.focus.get(1) is False and not w.cams[-1]["on"]
          and s["list"][0]["operator"] == 0 and s["prompts"] == {"p1": ["Use the console"], "p2": ["Use the console"]}, s)
    check("nothing went wrong in the scripts or the pages", not w.errors and s["errors"] == 0, w.errors[:2])
    # ------------------------------------------------------------------ what can go wrong
    w.order(**{"do": "fail", "p": {"create": 3, "focus": 2}}); w.order(**{"do": "event", "pid": 1, "name": "open77_vantaos:use"}); w.run(3200)
    p1 = w.page(1)
    check("the page not ready to be made, the keyboard refused at first: both had in the end", p1 is not None and w.focus.get(1) is True, (w.state(), w.focus))
    check("the desktop was kept: its windows are where they were", p1 is not None and p1.locator(".win").count() == 2, w.doc())
    press(w, p1, "#leave"); w.run(600); check("the button at the monitor's edge leaves too", w.state()["pages"] == 0)
    w.order(**{"do": "event", "pid": 1, "name": "open77_vantaos:use"}); w.run(1500); w.order(**{"do": "set", "pid": 1, "p": {"y": 14.0}}); w.run(900)
    check("carried away from the desk: up from it", w.state()["pages"] == 0 and any("moved away" in l for l in w.logs), w.logs[-3:])
    w.order(**{"do": "set", "pid": 1, "p": {"y": 1.7}}); w.run(900); w.order(**{"do": "event", "pid": 1, "name": "open77_vantaos:use"}); w.run(1500)
    w.order(**{"do": "set", "pid": 1, "p": {"dead": True}}); w.run(900); check("down: up from it", w.state()["pages"] == 0 and any("(down)" in l for l in w.logs), w.logs[-3:])
    w.order(**{"do": "set", "pid": 1, "p": {"dead": False}}); w.run(900); w.hold = True; w.order(**{"do": "event", "pid": 1, "name": "open77_vantaos:use"}); w.run(16500, 300); w.hold = False
    check("a page that never comes up: after 15 s the player is up again and told", w.state()["pages"] == 0 and w.focus.get(1) is False and any("does not answer" in t for p, t in w.hud if p == 1), w.hud[-2:])
    w.order(**{"do": "fail", "p": {"deny": "webui_unavailable"}}); w.order(**{"do": "event", "pid": 1, "name": "open77_vantaos:use"}); w.run(900); s = w.state()
    check("no page at all: told at once, the console free, the view back", any("webui_unavailable" in t for _, t in w.hud) and s["list"][0]["operator"] == 0 and not w.cams[-1]["on"], (w.hud[-1:], s))
    w.order(**{"do": "fail", "p": {}}); w.order(**{"do": "set", "pid": 1, "p": {"nocam": True}}); w.run(900); w.order(**{"do": "event", "pid": 1, "name": "open77_vantaos:use"}); w.run(1500)
    check("no scripted camera: the desktop all the same", w.page(1) is not None and any("the view stays" in l for l in w.logs), w.logs[-3:])
    w.order(**{"do": "stop", "pid": 1}); check("the resource stopped while somebody sits there: the page is gone", w.state()["pages"] == 0)
    w.order(**{"do": "cmd", "pid": 2, "name": "vos_client"})
    check("/vos_client tells the state", "sat down 2 time(s)" in w.logs[-1] or "sat down 1 time(s)" in w.logs[-1], w.logs[-1])
    check("no error anywhere", not w.errors and w.state()["errors"] == 0, w.errors[:3])
    b.close()
print("VANTAOS E2E:", "ALL PASS" if not bad else "%d FAILED" % bad); sys.exit(1 if bad else 0)
