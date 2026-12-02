"""crystal_palace (r36): the palace's music page (web/music.html + web/music.js) in a real browser (Chromium through
Playwright). YouTube's player API is a stand-in served in place of https://www.youtube.com/iframe_api (it records every
call: the video, the seek, the volume); the Open77 bridge is a recorder. The page must play what the game says, in step
with the server's clock, fade every change, stop, report YouTube's states and errors, and draw the staff's panel whose
buttons only ask.

r36.2: the page is served the way Open77 serves it -- from an https origin of its own, with the Content-Security-Policy
header of the policy it is made with (webui/include/op77/WebUI/PagePolicy.hpp, copied below). Under "strict", the
default the r36 page was made with, the browser refuses YouTube's player script: the page must say so (this is why
nothing played in game). Under "media", what client/music.lua asks for now, the player loads and plays.

usage: music_page_test.py <crystal_palace resource dir> [--shots <dir>]
"""
import os
import sys

from playwright.sync_api import sync_playwright

res = sys.argv[1]
shots = sys.argv[sys.argv.index("--shots") + 1] if "--shots" in sys.argv else None
web = os.path.join(os.path.abspath(res), "web")
results = []


def check(name, cond, detail=None):
    results.append((name, bool(cond), detail))


ORIGIN = "https://crystal_palace.open77.test"
# Open77's page policies (webui/include/op77/WebUI/PagePolicy.hpp, op77 2.50.0): the header a page is served with
STRICT_CSP = ("default-src 'self'; img-src 'self' data: open77:; media-src 'self' open77:; font-src 'self' open77:; "
              "style-src 'self' 'unsafe-inline' open77:; script-src 'self' 'unsafe-inline' open77:; "
              "connect-src open77:; object-src 'none'; frame-src 'none'; base-uri 'none'; worker-src 'none'")
MEDIA_CSP = ("default-src 'self'; "
             "img-src 'self' data: open77: https://i.ytimg.com https://*.ytimg.com https://*.ggpht.com; "
             "media-src 'self' blob: https: open77:; font-src 'self' open77:; "
             "style-src 'self' 'unsafe-inline' open77: https://www.youtube.com; "
             "script-src 'self' 'unsafe-inline' open77: https://www.youtube.com https://s.ytimg.com; "
             "connect-src 'self' open77: https://www.youtube.com https://*.googlevideo.com https://*.ytimg.com; "
             "frame-src https:; "
             "worker-src 'none'; object-src 'none'; base-uri 'none'; form-action 'none'")
TYPES = {".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".png": "image/png"}


def serve(page, csp):
    """the page's own files from its https origin, with the policy's header (as Open77's web host serves them)"""
    def handler(route):
        path = route.request.url[len(ORIGIN) + 1:].split("?")[0]
        full = os.path.join(os.path.abspath(res), path)
        if not os.path.isfile(full):
            route.fulfill(status=404, body="not declared")
            return
        ext = os.path.splitext(full)[1]
        route.fulfill(status=200, headers={"Content-Type": TYPES.get(ext, "application/octet-stream") + "; charset=utf-8",
                                           "Content-Security-Policy": csp}, body=open(full, "rb").read())
    page.route(ORIGIN + "/**", handler)


BRIDGE = """
window.__emits = []; window.__h = {};
window.Open77 = { on: (e, f) => { window.__h[e] = f; }, emit: (e, p) => { window.__emits.push([e, p]); }, ready: () => { window.__ready = true; } };
window.__send = (e, p) => window.__h[e] && window.__h[e](p);
"""
FAKE_YT = """
window.__yt = { calls: [], t: 0, dur: 200, state: -1, stuck: false };
window.YT = { Player: function (el, opts) {
  var me = this; window.__ytp = this; this.opts = opts;
  function rec(n, a) { window.__yt.calls.push([n, a]); }
  function to(st) { window.__yt.state = st; opts.events.onStateChange({ data: st }); }
  this.loadVideoById = function (o) { rec('loadVideoById', o); window.__yt.t = o.startSeconds || 0; setTimeout(function () { to(window.__yt.stuck ? -1 : 1); }, 30); };
  this.loadPlaylist = function (o) { rec('loadPlaylist', o); setTimeout(function () { to(window.__yt.stuck ? -1 : 1); }, 30); };
  this.setLoop = function (b) { rec('setLoop', b); };
  this.seekTo = function (s) { rec('seekTo', s); window.__yt.t = s; };
  this.getDuration = function () { return window.__yt.dur; };
  this.getCurrentTime = function () { return window.__yt.t; };
  this.getPlayerState = function () { return window.__yt.state; };
  this.getIframe = function () { return { getAttribute: function (n) { return n === 'allow' ? 'autoplay; encrypted-media' : null; } }; };
  this.isMuted = function () { return false; };
  this.getVolume = function () { return 40; };
  this.setVolume = function (v) { rec('setVolume', v); };
  this.unMute = function () {};
  this.playVideo = function () { rec('playVideo'); if (!window.__yt.stuck && window.__yt.state !== 1) setTimeout(function () { to(1); }, 20); };
  this.stopVideo = function () { rec('stopVideo'); window.__yt.state = 5; };
  setTimeout(function () { opts.events.onReady({}); }, 20);
} };
window.onYouTubeIframeAPIReady && window.onYouTubeIframeAPIReady();
"""

with sync_playwright() as pw:
    browser = pw.chromium.launch()

    # ---------------------------------------------------------------- r36.2: under the strict policy (r36's page)
    strict = browser.new_page(viewport={"width": 1280, "height": 720})
    serve(strict, STRICT_CSP)
    strict.route("https://www.youtube.com/iframe_api", lambda r: r.fulfill(status=200, content_type="text/javascript", body=FAKE_YT))
    strict.add_init_script(BRIDGE)
    strict.goto(ORIGIN + "/web/music.html")
    strict.wait_for_function("window.__ready === true")
    strict.evaluate("([e, p]) => window.__send(e, p)", ["music:play", {"video": "dQw4w9WgXcQ", "since": 1, "now": 2, "volume": 40}])
    strict.wait_for_timeout(800)
    se = strict.evaluate("() => window.__emits")
    s_err = [e[1] for e in se if e[0] == "music:state" and e[1].get("state") == "error"]
    s_log = [e[1]["text"] for e in se if e[0] == "music:log"]
    check("r36.2: under Open77's strict policy (r36's page) YouTube's player script is refused: nothing can play (the bug)",
          not strict.evaluate("() => !!window.YT") and s_err and s_err[0].get("code") == "api", s_err)
    check("r36.2: ... and the page says so in the game's log (what was refused, which rule)",
          any("the page's policy refused https://www.youtube.com/iframe_api (script-src" in t for t in s_log), s_log)
    strict.close()

    # ---------------------------------------------------------------- under the media policy (client/music.lua now)
    page = browser.new_page(viewport={"width": 1920, "height": 1080})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    serve(page, MEDIA_CSP)
    page.route("https://www.youtube.com/iframe_api", lambda r: r.fulfill(status=200, content_type="text/javascript", body=FAKE_YT))
    page.add_init_script(BRIDGE)
    page.goto(ORIGIN + "/web/music.html")
    page.wait_for_function("window.__ready === true")
    emits = lambda: page.evaluate("() => window.__emits")
    check("the page says it is ready (Open77.ready and music:hello)", any(e[0] == "music:hello" for e in emits()))
    check("nothing is loaded from YouTube before the game asks", page.evaluate("() => !window.YT"))

    def send(ev, p, wait=150):
        page.evaluate("([e, p]) => window.__send(e, p)", [ev, p])
        page.wait_for_timeout(wait)

    def calls(name=None):
        c = page.evaluate("() => window.__yt ? window.__yt.calls : []")
        return [x for x in c if name is None or x[0] == name]

    # ---------------------------------------------------------------- a video, in step with the server's clock
    since = 1796000000000
    now = since + 125500                      # set 125.5 s ago: a 200 s video is 125.5 s in
    send("music:play", {"video": "dQw4w9WgXcQ", "since": since, "now": now, "volume": 40, "fadeMs": 600}, wait=1200)
    lv = calls("loadVideoById")
    check("the game's play loads YouTube's player and the video", page.evaluate("() => !!window.YT") and lv and lv[0][1]["videoId"] == "dQw4w9WgXcQ", lv)
    opts = page.evaluate("() => window.__ytp.opts")
    check("r36.2: under the media policy nothing is refused, and the player is YouTube's minimum size, told the page's origin",
          not any("policy refused" in e[1].get("text", "") for e in emits() if e[0] == "music:log") and
          opts["width"] == "356" and opts["height"] == "200" and opts["playerVars"].get("origin") == ORIGIN and
          opts["playerVars"].get("enablejsapi") == 1 and page.evaluate("() => document.getElementById('yt-wrap').offsetWidth") == 356, opts)
    seeks = calls("seekTo")
    check("... and seeks where the palace is in it (125.5 s from when it was set, on the server's clock)", seeks and abs(seeks[0][1] - 126.5) < 1.6, seeks)
    vols = [c[1] for c in calls("setVolume")]
    check("it fades in from silence to 40", vols and vols[0] <= 5 and vols[-1] == 40 and len(vols) >= 5, vols[:3] + vols[-2:])
    st = [e[1] for e in emits() if e[0] == "music:state"]
    check("YouTube's states are reported (playing, with the video)", any(s.get("state") == "playing" and s.get("video") == "dQw4w9WgXcQ" for s in st), st[-2:])
    # the volume
    n0 = len(calls("setVolume"))
    send("music:volume", {"volume": 10}, wait=900)
    vols = [c[1] for c in calls("setVolume")][n0:]
    check("a volume change fades to it (10)", vols and vols[-1] == 10, vols[-3:])
    # a video that ends loops
    page.evaluate("() => window.__ytp.opts.events.onStateChange({ data: 0 })")
    page.wait_for_timeout(100)
    check("a video that ends starts again (it loops)", calls("seekTo")[-1][1] == 0 and calls("playVideo"))
    # a playlist: the old one fades out first, then the list from its start
    send("music:play", {"list": "PLx0sYbCqOb8TBPRdmBHs5Iftvv9TPboYG", "since": since + 5, "now": now, "volume": 30, "fadeMs": 600}, wait=1300)
    lp = calls("loadPlaylist")
    check("a playlist: faded over, played from its start, looping", lp and lp[0][1]["list"] == "PLx0sYbCqOb8TBPRdmBHs5Iftvv9TPboYG" and
          calls("setLoop") and calls("setVolume")[-1][1] == 30, lp)
    # an error
    page.evaluate("() => window.__ytp.opts.events.onError({ data: 150 })")
    page.wait_for_timeout(50)
    err = [e[1] for e in emits() if e[0] == "music:state" and e[1].get("state") == "error"]
    check("YouTube's errors are reported with their reason (150: its owner does not allow it elsewhere)", err and err[-1]["code"] == 150 and
          "does not allow" in err[-1]["why"], err[-1:])
    # stop
    send("music:stop", {"fadeMs": 400}, wait=700)
    check("stop fades out and stops the player", calls("stopVideo") and calls("setVolume")[-1][1] == 0)
    # r36.2: a player that sits unstarted is asked again to play, every 2.5 s, logged
    page.evaluate("() => { window.__yt.stuck = true; }")
    p0 = len(calls("playVideo"))
    send("music:play", {"video": "aqz-KE-bpKQ", "since": since, "now": now, "volume": 40, "fadeMs": 300}, wait=5600)
    tries = [e[1]["text"] for e in emits() if e[0] == "music:log" and "asked it to play" in e[1].get("text", "")]
    check("r36.2: a player stuck unstarted is asked again to play (the watchdog, logged)",
          len(calls("playVideo")) - p0 >= 2 and tries and "the player is unstarted: asked it to play (1)" in tries[0], tries[:3])
    page.evaluate("() => { window.__yt.stuck = false; }")
    page.wait_for_timeout(2700)
    st = [e[1] for e in emits() if e[0] == "music:state"]
    check("r36.2: ... and once it plays, the asks stop", st and st[-1].get("state") == "playing", st[-1:])
    n1 = len(calls("playVideo"))
    page.wait_for_timeout(2700)
    check("r36.2: ... (no more asks while it plays)", len(calls("playVideo")) == n1)
    send("music:stop", {"fadeMs": 200}, wait=400)

    # ---------------------------------------------------------------- the staff's panel
    panel = {"floors": [{"id": "ringL", "name": "Ring L (casino ring)"}, {"id": "skydeck", "name": "Sky Deck and Sky Port"}],
             "sectors": [{"id": "L8", "name": "Food Hall"}, {"id": "T1", "name": "Sky Port and Sky Deck"}],
             "all": {"on": True, "video": "dQw4w9WgXcQ", "volume": 40, "by": "Rhea (2)"},
             "floorSet": {"ringL": {"on": True, "list": "PLx0sYbCqOb8TBPRdmBHs5Iftvv9TPboYG", "volume": 60, "by": "Rhea (2)"}},
             "sectorSet": {"L8": {"on": False, "volume": 0, "by": "Rhea (2)"}}, "defaultVolume": 35}
    send("panel:open", {"panel": panel, "place": {"sector": "T1", "floor": "skydeck"}})
    check("the panel opens: the palace, the floors, the sectors, each with what it plays", page.is_visible("#panel") and
          page.locator("#list .row").count() == 5 and "silent" in page.inner_text("#list") and "playlist 60%" in page.inner_text("#list"))
    check("where the player stands is marked", page.inner_text("#list").count("you are here") == 2)
    if shots:
        page.screenshot(path=os.path.join(shots, "music-panel.png"))
    page.click('#list .row[data-scope="sector:L8"]')
    check("a sector chosen: its setting shown (silent here)", "Silent" in page.inner_text("#now") and "L8 Food Hall" in page.inner_text("#where"))
    m0 = len(emits())
    page.click("#b-play")
    check("Play with no link asks nothing and says so", len([e for e in emits()[m0:] if e[0] == "music:set"]) == 0 and "Paste a YouTube link" in page.inner_text("#status"))
    page.fill("#link", "https://youtu.be/dQw4w9WgXcQ")
    page.click("#b-play")
    page.wait_for_timeout(50)
    asks = [e[1] for e in emits()[m0:] if e[0] == "music:set"]
    check("Play asks the server to play the link there (only asks)", asks and asks[-1] == {"scope": "sector:L8", "action": "play", "link": "https://youtu.be/dQw4w9WgXcQ"}, asks)
    page.click('#list .row[data-scope="floor:ringL"]')
    page.fill("#vol", "75")
    page.click("#b-vol")
    page.click("#b-stop")
    page.click("#b-clear")
    page.wait_for_timeout(50)
    asks = [e[1] for e in emits()[m0:] if e[0] == "music:set"]
    check("volume, silence and clear ask for the chosen floor", asks[-3:] == [{"scope": "floor:ringL", "action": "volume", "volume": 75},
                                                                           {"scope": "floor:ringL", "action": "stop"},
                                                                           {"scope": "floor:ringL", "action": "clear"}], asks[-3:])
    send("panel:result", {"ok": False, "why": "the volume is 0 to 100"})
    check("the server's answer is shown", "Not done: the volume is 0 to 100" in page.inner_text("#status"))
    page.fill("#search", "food")
    check("the search narrows the list", page.locator("#list .row").count() == 1)
    m0 = len(emits())
    page.keyboard.press("Escape")
    page.wait_for_timeout(50)
    check("Esc closes the panel and tells the game", not page.is_visible("#panel") and any(e[0] == "music:close" for e in emits()[m0:]))
    check("no script errors", not errors, errors[:5])
    browser.close()

fails = 0
for name, ok_, detail in results:
    if not ok_:
        fails += 1
    print("  %s  %s%s" % ("PASS" if ok_ else "FAIL", name, "" if ok_ or detail is None else "  -- " + str(detail)[:300]))
print("%d checks, %d failed" % (len(results), fails))
sys.exit(1 if fails else 0)
