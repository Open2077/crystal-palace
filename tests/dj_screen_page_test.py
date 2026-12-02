"""crystal_palace (r37): the DJ booth's screens as a web page (web/dj_screen.html + web/dj_screen.js) in a real browser
(Chromium through Playwright) -- what client/djbooth.lua puts on a booth screen when its NativeUI document draws nothing on
the game. The page is served the way Open77 serves a page made with the default policy ("strict": its own files only,
webui/include/op77/WebUI/PagePolicy.hpp); the Open77 bridge is a recorder. The page must say hello, take its layout from the
game (now / viz / zones), show every model as text (never as markup), draw the bars and their reflection, and stay free of
errors.

usage: dj_screen_page_test.py <crystal_palace resource dir> [--shots <dir>]
"""
import os
import sys

from playwright.sync_api import sync_playwright

res = sys.argv[1]
shots = sys.argv[sys.argv.index("--shots") + 1] if "--shots" in sys.argv else None
results = []


def check(name, cond, detail=None):
    results.append((name, bool(cond), detail))


ORIGIN = "https://crystal_palace.open77.test"
STRICT_CSP = ("default-src 'self'; img-src 'self' data: open77:; media-src 'self' open77:; font-src 'self' open77:; "
              "style-src 'self' 'unsafe-inline' open77:; script-src 'self' 'unsafe-inline' open77:; "
              "connect-src open77:; object-src 'none'; frame-src 'none'; base-uri 'none'; worker-src 'none'")
TYPES = {".html": "text/html", ".js": "text/javascript", ".css": "text/css"}
BRIDGE = """
window.__emits = []; window.__h = {};
window.Open77 = { on: (e, f) => { window.__h[e] = f; }, emit: (e, p) => { window.__emits.push([e, p]); }, ready: () => { window.__ready = true; } };
window.__send = (e, p) => window.__h[e] && window.__h[e](p);
"""


def serve(page):
    def handler(route):
        path = route.request.url[len(ORIGIN) + 1:].split("?")[0]
        full = os.path.join(os.path.abspath(res), path)
        if not os.path.isfile(full):
            route.fulfill(status=404, body="not declared")
            return
        ext = os.path.splitext(full)[1]
        route.fulfill(status=200, headers={"Content-Type": TYPES.get(ext, "application/octet-stream") + "; charset=utf-8",
                                           "Content-Security-Policy": STRICT_CSP}, body=open(full, "rb").read())
    page.route(ORIGIN + "/**", handler)


def bars(n, phase):
    import math
    return [max(3, min(100, int(55 + 40 * math.sin(i * 0.45 + phase) * (1 - i / (n * 1.4))))) for i in range(n)]


with sync_playwright() as p:
    browser = p.chromium.launch()
    for size, kind in (((1280, 720), "now"), ((1024, 576), "viz"), ((1024, 576), "zones")):
        ctx = browser.new_context(viewport={"width": size[0], "height": size[1]})
        page = ctx.new_page()
        errors = []
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.add_init_script(BRIDGE)
        serve(page)
        page.goto(ORIGIN + "/web/dj_screen.html")
        page.wait_for_timeout(300)
        hello = page.evaluate("window.__emits.filter(e => e[0] === 'dj:hello')")
        check("r37 dj screen page (%s): it says hello once it runs (the game then sends its layout and the last models), and "
              "Open77.ready()" % kind, len(hello) == 1 and page.evaluate("!!window.__ready"), hello)
        page.evaluate("k => window.__send('dj:kind', { kind: k })", kind)
        page.wait_for_timeout(50)
        shown = page.evaluate("['now','viz','zones'].filter(id => getComputedStyle(document.getElementById(id)).display !== 'none')")
        check("r37 dj screen page (%s): the game's dj:kind shows that layout alone" % kind, shown == [kind], shown)
        if kind == "now":
            page.evaluate("""() => window.__send('dj:now', { badge: 'LIVE', live: true, wait: false, clock: '21:47',
                title: 'Never Gonna Give You Up <b>x</b>', artist: 'Rick Astley', pos: '1:04', dur: '3:33', pct: 30,
                place: 'T2  Head Admin Dome', vol: 54, by: 'set by Rhea', next: 'UP NEXT: Take <i>On</i> Me  (+1)' })""")
            page.evaluate("b => window.__send('dj:bars', { bars: b })", bars(32, 0.3))
            page.wait_for_timeout(100)
            got = page.evaluate("""() => ({ title: document.querySelector('#now .title').textContent,
                bold: document.querySelectorAll('#now b').length, badge: document.querySelector('#now .badge').className,
                fill: document.querySelector('#now .fill').style.width, bars: document.querySelectorAll('#now .bars div').length,
                h0: document.querySelector('#now .bars div').style.height, vol: document.querySelector('#now [data-k=vol]').textContent,
                next: document.querySelector('#now [data-k=next]').textContent, italic: document.querySelectorAll('#now i').length,
                nextH: document.querySelector('#now .next').getBoundingClientRect().height,
                barsBottom: document.querySelector('#now .bars').getBoundingClientRect().bottom,
                footBottom: document.querySelector('#now .foot').getBoundingClientRect().bottom })""")
            check("r37 dj screen page (now): the title as text (its markup shown, never made), LIVE lit, the progress at 30%, "
                  "32 bars, the volume", got["title"] == "Never Gonna Give You Up <b>x</b>" and got["bold"] == 0 and
                  got["badge"] == "badge live" and got["fill"] == "30%" and got["bars"] == 32 and got["h0"].endswith("%") and
                  got["vol"] == "54", got)
            check("r37.1 dj screen page (now): what plays next as text (no markup made), on its line, everything still on the "
                  "720 px screen", got["next"] == "UP NEXT: Take <i>On</i> Me  (+1)" and got["italic"] == 0 and got["nextH"] > 20 and
                  got["footBottom"] <= 720, got)
        elif kind == "viz":
            page.evaluate("""() => window.__send('dj:viz', { state: 'LIVE', live: true, foot: 'Never Gonna Give You Up  --  Rick Astley' })""")
            b = bars(40, 1.1)
            page.evaluate("b => window.__send('dj:bars', { bars: b, refl: b.map(v => Math.floor(v * 0.6)) })", b)
            page.evaluate("() => window.__send('dj:viz', { ring: 1.08, ring2: 1.03 })")
            page.wait_for_timeout(100)
            got = page.evaluate("""() => ({ n: document.querySelectorAll('#viz .bars div').length,
                r: document.querySelectorAll('#viz .refl div').length, ring: document.querySelector('#viz .ring').style.transform,
                state: document.querySelector('#viz .state').className, foot: document.querySelector('#viz .foot').textContent })""")
            check("r37 dj screen page (viz): 40 bars and their reflection, the ring scaled on the beat, LIVE, the song",
                  got["n"] == 40 and got["r"] == 40 and got["ring"] == "scale(1.08)" and got["state"] == "state mono live" and
                  got["foot"] == "Never Gonna Give You Up  --  Rick Astley", got)
        else:
            page.evaluate("""() => window.__send('dj:zones', { here: 'YOU ARE IN: T2  Head Admin Dome', foot: 'Sound here: Club (deep bass)',
                rows: [ { name: 'The whole palace', what: 'Never Gonna Give You Up  --  Rhea', fx: 'Walkway', vol: 60, on: true, mute: false, here: true },
                        { name: 'Ring L (casino ring)', what: 'playlist PLx0  --  Rhea', fx: 'Grand hall', vol: 45, on: true, mute: false, here: false },
                        { name: 'L8  Food Hall', what: 'silence  --  Rhea', fx: 'Club', vol: 0, on: false, mute: true, here: false },
                        { name: 'OH  <img src=x onerror=alert(1)>', what: 'inherits', fx: '', vol: 0, on: false, mute: false, here: false } ] })""")
            page.wait_for_timeout(100)
            got = page.evaluate("""() => ({ rows: document.querySelectorAll('#zones .row').length,
                here: document.querySelectorAll('#zones .row.here').length, mute: document.querySelectorAll('#zones .row.mute').length,
                imgs: document.querySelectorAll('#zones img').length, empty: getComputedStyle(document.querySelector('#zones .empty')).display,
                name4: document.querySelectorAll('#zones .row .name')[3].textContent })""")
            check("r37 dj screen page (zones): a row a place (the player's marked, a silenced one red), the names as text (no "
                  "markup made), the empty note hidden", got["rows"] == 4 and got["here"] == 1 and got["mute"] == 1 and
                  got["imgs"] == 0 and got["empty"] == "none" and got["name4"] == "OH  <img src=x onerror=alert(1)>", got)
            if shots:
                page.screenshot(path=os.path.join(shots, "dj_screen_zones.png"))
            page.evaluate("() => window.__send('dj:zones', { here: '', foot: '', rows: [] })")
            page.wait_for_timeout(50)
            check("r37 dj screen page (zones): no places set: the note says how to set one", page.evaluate(
                "getComputedStyle(document.querySelector('#zones .empty')).display") == "block")
        if shots and kind != "zones":
            page.screenshot(path=os.path.join(shots, "dj_screen_%s.png" % kind))
        check("r37 dj screen page (%s): no errors under Open77's strict page policy" % kind, not errors and
              not page.evaluate("window.__emits.filter(e => e[0] === 'dj:log').length"), errors)
        ctx.close()
    browser.close()

fails = 0
for name, ok, detail in results:
    print("  %s  %s%s" % ("PASS" if ok else "FAIL", name, "" if ok or detail is None else "  -- %r" % (detail,)))
    fails += 0 if ok else 1
sys.exit(1 if fails else 0)
