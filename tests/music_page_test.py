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


def serve_one(route, csp):
    """r37.2: one of the page's own files (for a page whose /op77/media routes are stand-ins of their own)"""
    path = route.request.url[len(ORIGIN) + 1:].split("?")[0]
    full = os.path.join(os.path.abspath(res), path)
    if not os.path.isfile(full):
        route.fulfill(status=404, body="not declared")
        return
    ext = os.path.splitext(full)[1]
    route.fulfill(status=200, headers={"Content-Type": TYPES.get(ext, "application/octet-stream") + "; charset=utf-8",
                                       "Content-Security-Policy": csp}, body=open(full, "rb").read())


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
  this.loadVideoById = function (o) { rec('loadVideoById', o); window.__yt.t = o.startSeconds || 0;
    var n = (window.__yt.loads = (window.__yt.loads || 0) + 1), held = window.__yt.hold || window.__yt.holdAt === n;
    setTimeout(function () { to(held ? 3 : window.__yt.stuck ? -1 : 1); }, 30); };
  this.loadPlaylist = function (o) { rec('loadPlaylist', o); setTimeout(function () { to(window.__yt.stuck ? -1 : 1); }, 30); };
  this.setLoop = function (b) { rec('setLoop', b); };
  this.seekTo = function (s) { rec('seekTo', s); window.__yt.t = s; };
  this.getDuration = function () { return window.__yt.dur; };
  this.getCurrentTime = function () { return window.__yt.t; };
  this.getPlayerState = function () { return window.__yt.state; };
  this.getIframe = function () { return { getAttribute: function (n) { return n === 'allow' ? 'autoplay; encrypted-media' : null; } }; };
  this.isMuted = function () { return !!window.__yt.muted; };
  this.getVideoLoadedFraction = function () { return window.__yt.frac == null ? 0.5 : window.__yt.frac; };
  this.getPlaybackQuality = function () { return "small"; };
  this.getVideoData = function () { return { title: window.__yt.title || '', author: window.__yt.author || '', video_id: window.__yt.vid || '' }; };
  this.getPlaylistIndex = function () { return window.__yt.pidx == null ? 2 : window.__yt.pidx; };
  this.getPlaylist = function () { return window.__yt.plen ? Array.apply(null, Array(window.__yt.plen)).map(function () { return 'x'; }) : null; };
  this.getVolume = function () { return 40; };
  this.setVolume = function (v) { rec('setVolume', v); };
  this.unMute = function () { rec('unMute'); window.__yt.muted = false; };
  this.playVideo = function () { rec('playVideo'); if (!window.__yt.stuck && !window.__yt.hold && window.__yt.state !== 1) setTimeout(function () { to(1); }, 20); };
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
    lv = calls("loadVideoById")
    check("... and goes where the palace is in it (125.5 s from when it was set, on the server's clock) -- r36.4: by loading "
          "it there (startSeconds), not a seek", len(lv) == 2 and lv[0][1]["startSeconds"] == 0 and abs(lv[1][1]["startSeconds"] - 126.5) < 1.6
          and not calls("seekTo"), lv)
    logs = [e[1]["text"] for e in emits() if e[0] == "music:log"]
    check("r36.4: ... said in the log (going there, then in step)", any("going to the palace's place in it: 2 min 0" in t and "of 3 min 20 s" in t for t in logs)
          and any(t.startswith("in step with the palace: at 2 min 0") for t in logs), [t for t in logs if "palace" in t][-3:])
    vols = [c[1] for c in calls("setVolume")]
    check("it fades in from silence to 40", vols and vols[0] <= 5 and vols[-1] == 40 and len(vols) >= 5, vols[:3] + vols[-2:])
    allc = calls()
    i2 = [i for i, c in enumerate(allc) if c[0] == "loadVideoById"][1]
    before = [c[1] for c in allc[:i2] if c[0] == "setVolume"]
    check("r36.5: a video seen for the first time is silent until it plays at the palace's place -- its start and the jump "
          "(the owner's 'freeze and play') are not heard", before and max(before) == 0 and vols[-1] == 40, before)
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
    check("a playlist: faded over, played at the server's track (the first) and its place in it (r37.1: in step), YouTube "
          "looping it", lp and lp[0][1]["list"] == "PLx0sYbCqOb8TBPRdmBHs5Iftvv9TPboYG" and lp[0][1]["index"] == 0 and
          lp[0][1]["startSeconds"] in (125, 126) and calls("setLoop") and calls("setVolume")[-1][1] == 30, lp)
    # an error
    page.evaluate("() => window.__ytp.opts.events.onError({ data: 150 })")
    page.wait_for_timeout(50)
    err = [e[1] for e in emits() if e[0] == "music:state" and e[1].get("state") == "error"]
    check("YouTube's errors are reported with their reason (150: its owner does not allow it elsewhere)", err and err[-1]["code"] == 150 and
          "does not allow" in err[-1]["why"], err[-1:])
    # stop
    send("music:stop", {"fadeMs": 400}, wait=700)
    check("stop fades out and stops the player", calls("stopVideo") and calls("setVolume")[-1][1] == 0)
    # r40 (the owner: "the music player is not stopping now with error saying youtube will not play that playlist"): YouTube
    # moving on by itself after the stop -- a playlist going to its next track after the error -- is stopped again, and said
    s0 = len(calls("stopVideo"))
    page.evaluate("() => { window.__yt.state = 1; window.__ytp.opts.events.onStateChange({ data: 1 }); }")
    page.wait_for_timeout(100)
    lg = [e[1]["text"] for e in emits() if e[0] == "music:log"]
    check("r40: YouTube playing by itself after the stop (a playlist moving on after its error) is stopped again, and said",
          len(calls("stopVideo")) == s0 + 1 and any("stopped again" in t for t in lg), (len(calls("stopVideo")), lg[-2:]))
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

    # ---------------------------------------------------------------- r36.4: a video YouTube will not play is brought back
    def logs_since(i):
        return [e[1]["text"] for e in emits()[i:] if e[0] == "music:log"]

    def states_since(i):
        return [e[1] for e in emits()[i:] if e[0] == "music:state"]

    # the owner's game: the staff's 4 h 20 min mix, set 2 h 43 min ago; the load at the palace's place sits buffering and
    # YouTube answers error 5 -- the page plays it from its start instead of leaving the palace silent
    page.evaluate("() => { window.__yt.dur = 15600; window.__yt.stuck = false; window.__yt.hold = false; }")
    VID = "oXB0rNwomJU"
    e0, c0 = len(emits()), len(calls("loadVideoById"))
    page.evaluate("() => { window.__yt.holdAt = (window.__yt.loads || 0) + 2; }")      # the second load (at the palace's place) holds
    send("music:play", {"video": VID, "since": now - 9790000, "now": now, "volume": 40, "fadeMs": 300}, wait=400)
    lv = calls("loadVideoById")[c0:]
    check("r36.4: the staff's long mix: loaded from its start, then loaded at the palace's place (2 h 43 min)",
          len(lv) == 2 and lv[0][1]["startSeconds"] == 0 and abs(lv[1][1]["startSeconds"] - 9790) < 2, lv)
    # the load at the palace's place: buffering, then error 5 (as in the owner's log)
    page.evaluate("() => { window.__yt.state = 3; window.__ytp.opts.events.onStateChange({ data: 3 }); }")
    page.evaluate("() => window.__ytp.opts.events.onError({ data: 5 })")
    page.wait_for_timeout(300)
    lv = calls("loadVideoById")[c0:]
    lg = logs_since(e0)
    st = states_since(e0)
    check("r36.4: error 5 at the palace's place: the video loaded again from its start (not left silent)",
          len(lv) == 3 and lv[2][1]["startSeconds"] == 0 and lv[2][1]["videoId"] == VID, lv)
    check("r36.4: ... said in the log (the place, the error, from its start, not in step, the try)",
          any("the palace's place in it (2 h 43 min 10 s) did not play: YouTube error 5 (this player cannot play it) -- playing it "
              "from its start instead, not in step with the others (try 1 of 3 in 10 min)" in t for t in lg), lg[-3:])
    check("r36.4: ... the game told 'recovering', not an error (nothing for the server to tell the staff)",
          any(s.get("state") == "recovering" and s.get("from") == 0 for s in st) and not any(s.get("state") == "error" for s in st), st[-4:])
    check("r36.4: ... and it plays", page.evaluate("() => window.__yt.state") == 1 and any(t.startswith("playing again: at 0 s") for t in lg), lg[-2:])
    # error 5 while it plays (5 min in): loaded again a few seconds on from where it stopped
    page.evaluate("() => { window.__yt.t = 300; }")
    page.evaluate("() => window.__ytp.opts.events.onError({ data: 5 })")
    page.wait_for_timeout(200)
    lv = calls("loadVideoById")[c0:]
    lg = logs_since(e0)
    check("r36.4: error 5 while it plays (at 5 min): loaded again from 5 s on (5 min 05 s), try 2",
          lv[-1][1]["startSeconds"] == 305 and any("it stopped at 5 min 00 s: YouTube error 5" in t and "from 5 min 05 s (try 2 of 3" in t for t in lg), lg[-2:])
    page.evaluate("() => window.__ytp.opts.events.onError({ data: 5 })")
    page.wait_for_timeout(200)
    n3 = len(calls("loadVideoById"))
    # a fourth within 10 minutes: given up -- the error goes to the game, and the watchdog stops asking
    page.evaluate("() => { window.__yt.stuck = true; }")
    page.evaluate("() => window.__ytp.opts.events.onError({ data: 5 })")
    p4 = len(calls("playVideo"))
    page.wait_for_timeout(3000)
    st = states_since(e0)
    errs = [s for s in st if s.get("state") == "error"]
    check("r36.4: a fourth error within 10 minutes: not tried again, the error goes to the game (once)",
          len(calls("loadVideoById")) == n3 and len(errs) == 1 and errs[0].get("code") == 5, errs)
    check("r36.4: ... and the watchdog does not ask it to play after the error (r36.3 asked 8 times)", len(calls("playVideo")) == p4,
          len(calls("playVideo")) - p4)
    send("music:stop", {"fadeMs": 200}, wait=400)
    # a second visit: the length is known, so it is loaded at the palace's place at once (no start-then-jump)
    page.evaluate("() => { window.__yt.stuck = false; window.__yt.hold = false; }")
    e1, c1 = len(emits()), len(calls("loadVideoById"))
    send("music:play", {"video": VID, "since": now - 9790000, "now": now, "volume": 40, "fadeMs": 300}, wait=500)
    lv = calls("loadVideoById")[c1:]
    check("r36.4: back in the palace: loaded at the palace's place at once (the length kept), one load",
          len(lv) == 1 and abs(lv[0][1]["startSeconds"] - 9790) < 2 and any("loading it at the palace's place in it: 2 h 43 min" in t for t in logs_since(e1)), lv)
    send("music:stop", {"fadeMs": 200}, wait=400)
    # a load that sits buffering (no error at all): tried again after the stall time (10 s in the game; 1 s here)
    page.evaluate("() => { window.PalaceMusic.M.stallMs = 1000; window.__yt.hold = true; }")
    e2, c2 = len(emits()), len(calls("loadVideoById"))
    send("music:play", {"video": "aqz-KE-bpKQ", "since": now - 60000, "now": now, "volume": 40, "fadeMs": 300}, wait=200)
    page.evaluate("() => { window.__yt.hold = false; }")
    page.wait_for_timeout(5600)
    lg = logs_since(e2)
    lv = calls("loadVideoById")[c2:]
    check("r36.4: a load stuck buffering: tried again after the stall time, said with how long",
          len(lv) >= 2 and any("still buffering" in t and "s after the load at 1 min 00 s" in t for t in lg), (lv, lg[-3:]))
    check("r36.4: ... and then it plays", page.evaluate("() => window.__yt.state") == 1, page.evaluate("() => window.__yt.state"))
    page.evaluate("() => { window.PalaceMusic.M.stallMs = 10000; }")
    send("music:stop", {"fadeMs": 200}, wait=400)
    # an error no second try can change (150: not allowed elsewhere): said at once, never retried, the asks stop
    page.evaluate("() => { window.__yt.stuck = true; }")
    e3, c3 = len(emits()), len(calls("loadVideoById"))
    send("music:play", {"video": "M7lc1UVf-VE", "since": now - 60000, "now": now, "volume": 40, "fadeMs": 300}, wait=300)
    page.evaluate("() => window.__ytp.opts.events.onError({ data: 150 })")
    p5 = len(calls("playVideo"))
    page.wait_for_timeout(3000)
    st = states_since(e3)
    check("r36.4: error 150: reported at once, never loaded again, the watchdog quiet",
          [s.get("code") for s in st if s.get("state") == "error"] == [150] and len(calls("loadVideoById")) - c3 == 1 and
          len(calls("playVideo")) == p5 and not any(s.get("state") == "recovering" for s in st), (st[-3:], len(calls("playVideo")) - p5))
    page.evaluate("() => { window.__yt.stuck = false; }")
    send("music:stop", {"fadeMs": 200}, wait=400)

    # ---------------------------------------------------------------- r36.5: stalls said, a moving buffering left alone
    page.evaluate("() => { window.__yt.dur = 600; window.__yt.hold = false; window.__yt.stuck = false; window.PalaceMusic.M.stallMs = 1000; }")
    e5, c5, u5 = len(emits()), len(calls("loadVideoById")), len(calls("unMute"))
    send("music:play", {"video": "jfKfPfyJRdk", "since": now - 30000, "now": now, "volume": 40, "fadeMs": 600}, wait=1200)
    check("r36.5: the volume's fade does not call unMute at every step (only the start's one, the player not muted)",
          len(calls("unMute")) - u5 == 1 and len(calls("setVolume")) > 5, (len(calls("unMute")) - u5))
    # a stall while it plays: playing -> buffering (1.2 s) -> playing: said with how long and where
    page.evaluate("() => { window.__yt.t = 95; window.__yt.state = 3; window.__ytp.opts.events.onStateChange({ data: 3 }); }")
    page.wait_for_timeout(1200)
    page.evaluate("() => { window.__yt.state = 1; window.__ytp.opts.events.onStateChange({ data: 1 }); }")
    page.wait_for_timeout(100)
    lg = logs_since(e5)
    check("r36.5: a stall (playing, buffering, playing) is said with how long it lasted and where",
          any(t.startswith("a stall: 1.") and " s at 1 min 35 s (1 in the last minute)" in t for t in lg), lg[-3:])
    line = page.evaluate("() => window.PalaceMusic.M.status()")
    check("r36.5: the 30 s status line: where, of how long, buffered ahead, the quality, the volume, the last minute's stalls",
          line and line.startswith("playing the video jfKfPfyJRdk at 1 min 35 s of 10 min 00 s, 205 s buffered ahead, quality small, its volume 40")
          and "1 stall(s) in the last minute (1." in line, line)
    # a buffering that still moves on (the video's time advancing) is not called stuck, however long
    page.evaluate("() => { window.__yt.state = 3; window.__ytp.opts.events.onStateChange({ data: 3 }); "
                  "window.__tick = setInterval(function () { window.__yt.t += 0.5; }, 250); }")
    page.wait_for_timeout(5600)
    page.evaluate("() => { clearInterval(window.__tick); }")
    check("r36.5: a buffering that moves on (time advancing) is left alone past the stall time (r36.4 loaded it again)",
          len(calls("loadVideoById")) - c5 <= 2 and not any("not moving on" in t for t in logs_since(e5)), (len(calls("loadVideoById")) - c5))
    # ... and one that does not move on is loaded again after the stall time
    page.wait_for_timeout(5200)
    lg = logs_since(e5)
    check("r36.5: a buffering that does not move on is loaded again after the stall time (said: not moving on)",
          any("buffering for" in t and "not moving on" in t and "loading it again from" in t for t in lg), lg[-3:])
    page.evaluate("() => { window.__yt.state = 1; window.PalaceMusic.M.stallMs = 30000; }")
    send("music:stop", {"fadeMs": 200}, wait=400)
    # r36.5: a first video whose load at the palace's place sits buffering: silent (a volume change kept for later), then
    # heard from where it is after the quiet's limit (10 s in the game; 1 s here)
    page.evaluate("() => { window.__yt.dur = 240; window.__yt.hold = false; window.__yt.stuck = false; "
                  "window.PalaceMusic.M.quietMaxMs = 1000; window.__yt.holdAt = (window.__yt.loads || 0) + 2; }")
    e6, v6 = len(emits()), len(calls("setVolume"))
    send("music:play", {"video": "kXYiU_JCYtU", "since": now - 70000, "now": now, "volume": 40, "fadeMs": 300}, wait=300)
    send("music:volume", {"volume": 25}, wait=200)
    quiet = [c[1] for c in calls("setVolume")[v6:]]
    page.wait_for_timeout(3600)
    lg = logs_since(e6)
    vols = [c[1] for c in calls("setVolume")[v6:]]
    check("r36.5: a first video not yet in step stays silent -- a volume change meanwhile is kept, not faded to",
          quiet and max(quiet) == 0, quiet)
    check("r36.5: ... until the quiet's limit: then heard from where it is, at the volume asked last (said in the log)",
          vols and vols[-1] == 25 and any(t.startswith("not in step with the palace 1 s after it was asked for: heard from where it is") for t in lg),
          (vols[-3:], lg[-3:]))
    page.evaluate("() => { window.__yt.state = 1; window.PalaceMusic.M.quietMaxMs = 10000; window.__yt.holdAt = 0; }")
    send("music:stop", {"fadeMs": 200}, wait=400)

    # ---------------------------------------------------------------- r37: what plays, for the DJ booth's screens
    page.evaluate("() => { window.__yt.title = 'Never Gonna Give You Up'; window.__yt.author = 'Rick Astley'; window.__yt.vid = 'dQw4w9WgXcQ'; window.__yt.t = 61; window.__yt.dur = 213; }")
    n37 = len(emits())
    send("music:play", {"video": "dQw4w9WgXcQ", "since": since + 900000, "now": since + 900000, "volume": 40, "fadeMs": 200}, wait=1500)
    nw = [e[1] for e in emits()[n37:] if e[0] == "music:now"]
    playing = [m for m in nw if m.get("state") == "playing"]
    check("r37: the page tells what plays for the booth's screens (music:now): YouTube's title and channel, the video, where it "
          "is and how long, on the change of state", playing and playing[-1]["title"] == "Never Gonna Give You Up" and
          playing[-1]["author"] == "Rick Astley" and playing[-1]["video"] == "dQw4w9WgXcQ" and playing[-1]["dur"] == 213 and
          playing[-1]["at"] >= 0, nw[-2:])
    n37 = len(emits())
    page.wait_for_timeout(4300)
    ticks = [e[1] for e in emits()[n37:] if e[0] == "music:now"]
    check("r37: ... and every 2 s while it plays (not more often)", 2 <= len(ticks) <= 3 and all(t.get("why") == "tick" for t in ticks), len(ticks))
    send("music:stop", {"fadeMs": 200}, wait=400)

    # ---------------------------------------------------------------- r37.1: the deck (the playlist's track, songs played once)
    page.evaluate("() => { window.__yt.pidx = 3; window.__yt.plen = 12; window.__yt.dur = 200; window.__yt.t = 0; window.__yt.vid = 'xxxxxxxxxxx'; window.__yt.title = ''; }")
    d0, c0 = len(emits()), len(calls("loadPlaylist"))
    send("music:play", {"list": "PLdeck0000000000001", "index": 3, "since": since, "now": since + 42500, "volume": 40, "fadeMs": 200,
                        "loop": False, "scope": "all"}, wait=700)
    lp = calls("loadPlaylist")[c0:]
    check("r37.1: a playlist at the server's track and its place in it (index 3, 42 s in)", lp and lp[0][1]["index"] == 3 and
          lp[0][1]["startSeconds"] == 42, lp)
    tr = [e[1] for e in emits()[d0:] if e[0] == "music:track"]
    check("r37.1: its track's length and the playlist's tracks told once it plays (index 3 of 12, with the start it was given)",
          len(tr) == 1 and tr[0]["index"] == 3 and tr[0]["count"] == 12 and tr[0]["dur"] == 200 and tr[0]["ended"] is False and
          tr[0]["since"] == since and tr[0]["list"] == "PLdeck0000000000001", tr)
    page.evaluate("() => { window.__yt.t = 43.5; }")
    c1 = len(calls("loadPlaylist"))
    send("music:play", {"list": "PLdeck0000000000001", "index": 3, "since": since + 500, "now": since + 43500, "volume": 40, "fadeMs": 200,
                        "loop": False}, wait=400)
    check("r37.1: the same track already at its place (the server's word again, within 4 s): left playing, not loaded again (said)",
          len(calls("loadPlaylist")) == c1 and any("already playing it at the palace's place" in t for t in logs_since(d0)), logs_since(d0)[-3:])
    d1 = len(emits())
    page.evaluate("() => { window.__ytp.opts.events.onStateChange({ data: 0 }); window.__ytp.opts.events.onStateChange({ data: 0 }); }")
    page.wait_for_timeout(100)
    ends = [e[1] for e in emits()[d1:] if e[0] == "music:track" and e[1].get("ended")]
    check("r37.1: the track's end told once", len(ends) == 1 and ends[0]["index"] == 3 and ends[0]["since"] == since + 500, ends)
    page.evaluate("() => { window.__yt.pidx = 0; window.__yt.plen = 5; }")
    d2 = len(emits())
    send("music:play", {"list": "PLdeck0000000000002", "index": 7, "since": since, "now": since + 1000, "volume": 40, "fadeMs": 200,
                        "loop": False}, wait=700)
    past = [e[1] for e in emits()[d2:] if e[0] == "music:track"]
    check("r37.1: a track past the playlist's last (8 of 5): its end told at once, with the playlist's tracks (the server moves on)",
          past and past[0]["ended"] is True and past[0]["count"] == 5 and any("is past its last" in t for t in logs_since(d2)), past)
    # a video that plays once (a link queued after it): its length told, at its end no loop -- its end told
    page.evaluate("() => { window.__yt.pidx = null; window.__yt.plen = 0; window.__yt.dur = 200; window.__yt.t = 0; }")
    d3, s3 = len(emits()), len(calls("seekTo"))
    send("music:play", {"video": "onceonceonc", "since": since, "now": since + 10000, "volume": 40, "fadeMs": 200, "loop": False}, wait=800)
    tr3 = [e[1] for e in emits()[d3:] if e[0] == "music:track"]
    lv = calls("loadVideoById")
    check("r37.1: a video that plays once: loaded at the palace's place (10 s in), its length told", tr3 and tr3[0]["video"] == "onceonceonc" and
          tr3[0]["dur"] == 200 and tr3[0]["ended"] is False and abs(lv[-1][1]["startSeconds"] - 10) < 0.5, (tr3, lv[-1:]))
    page.evaluate("() => window.__ytp.opts.events.onStateChange({ data: 0 })")
    page.wait_for_timeout(100)
    tr3 = [e[1] for e in emits()[d3:] if e[0] == "music:track"]
    check("r37.1: ... at its end it is not looped (no seek to 0) -- its end told", tr3[-1]["ended"] is True and len(calls("seekTo")) == s3, tr3)
    d4 = len(emits())
    send("music:play", {"video": "overoverove", "since": since, "now": since + 250000, "volume": 40, "fadeMs": 200, "loop": False}, wait=800)
    tr4 = [e[1] for e in emits()[d4:] if e[0] == "music:track"]
    check("r37.1: a video that played its length on the palace's clock before this page came (250 s of 200): said, its end told",
          tr4 and tr4[-1]["ended"] is True and any("this song ended" in t for t in logs_since(d4)), tr4)
    send("music:stop", {"fadeMs": 200}, wait=400)

    # ---------------------------------------------------------------- the staff's panel
    panel = {"floors": [{"id": "ringL", "name": "Ring L (casino ring)"}, {"id": "skydeck", "name": "Sky Deck and Sky Port"}],
             "sectors": [{"id": "L8", "name": "Food Hall"}, {"id": "T1", "name": "Sky Port and Sky Deck"}],
             "all": {"on": True, "video": "dQw4w9WgXcQ", "volume": 40, "by": "Rhea (2)"},
             "floorSet": {"ringL": {"on": True, "list": "PLx0sYbCqOb8TBPRdmBHs5Iftvv9TPboYG", "volume": 60, "by": "Rhea (2)"}},
             "sectorSet": {"L8": {"on": False, "volume": 0, "by": "Rhea (2)"}}, "defaultVolume": 35,
             # r37: the places' sounds
             "fx": {"all": None, "floors": {}, "sectors": {"L8": "club"}},
             "fxPresets": [{"id": "flat", "name": "Flat (as recorded)"}, {"id": "club", "name": "Club (deep bass)"},
                           {"id": "hall", "name": "Grand hall"}],
             "fxDefault": {"all": "Walkway (light echo)", "sector:T1": "Grand hall", "sector:L8": "Walkway (light echo)"},
             "fxLive": False}
    send("panel:open", {"panel": panel, "place": {"sector": "T1", "floor": "skydeck"}})
    check("the panel opens: the palace, the floors, the sectors, each with what it plays", page.is_visible("#panel") and
          page.locator("#list .row").count() == 5 and "silent" in page.inner_text("#list") and "playlist 60%" in page.inner_text("#list"))
    check("where the player stands is marked", page.inner_text("#list").count("you are here") == 2)
    if shots:
        page.screenshot(path=os.path.join(shots, "music-panel.png"))
    page.click('#list .row[data-scope="sector:L8"]')
    check("a sector chosen: its setting shown (silent here)", "Silent" in page.inner_text("#now") and "L8 Food Hall" in page.inner_text("#where"))
    fxo = page.evaluate("() => Array.from(document.querySelectorAll('#fx option')).map(o => [o.value, o.textContent, o.selected])")
    check("r37: the sound for the chosen place: its own selected (club), the presets, and what it takes without one",
          fxo and fxo[0] == ["", "Inherit (Walkway (light echo))", False] and ["club", "Club (deep bass)", True] in fxo and len(fxo) == 4, fxo)
    check("r37: ... the note says the sounds are heard once Open77 applies page sound effects (this game cannot yet)",
          "once Open77 applies page sound effects" in page.inner_text("#fx-note"))
    m1 = len(emits())
    page.select_option("#fx", "hall")
    page.click("#b-fx")
    page.wait_for_timeout(50)
    fxa = [e[1] for e in emits()[m1:] if e[0] == "music:set"]
    check("r37: choosing a sound asks the server for it there (only asks)", fxa and fxa[-1] == {"scope": "sector:L8", "action": "fx", "fx": "hall"}, fxa)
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
    # r37.1: the deck in the panel -- what plays here (its title, the playlist's track), back, skip, the queue
    page.fill("#search", "")
    # r37.6: the Sky Studio is its own place to play music: opened in it (up, or down in its pit), the panel is on it
    panelS = dict(panel)
    panelS["sectors"] = panel["sectors"] + [{"id": "STU", "name": "The Sky Studio"}]
    send("panel:open", {"panel": panelS, "place": {"sector": "STU", "floor": "skydeck", "studio": True}})
    check("r37.6: opened in the Sky Studio, the panel is on it (its own place to play music), marked where the player is",
          page.inner_text("#where") == "STU The Sky Studio" and
          page.locator('#list .row.sel[data-scope="sector:STU"]').count() == 1 and
          "you are here" in page.inner_text('#list .row[data-scope="sector:STU"]'), page.inner_text("#where"))
    m6 = len(emits())
    page.fill("#link", "https://youtu.be/fffffffffff")
    page.click("#b-play")
    page.wait_for_timeout(50)
    a6 = [e[1] for e in emits()[m6:] if e[0] == "music:set"]
    check("r37.6: ... Play there asks for the studio (sector:STU)",
          a6 and a6[-1] == {"scope": "sector:STU", "action": "play", "link": "https://youtu.be/fffffffffff"}, a6)
    send("panel:open", {"panel": panelS, "place": {"sector": "T1", "floor": "skydeck"}})
    check("r37.6: opened elsewhere (the Sky Port, which has no setting of its own), as before: the selection is the floor's",
          page.inner_text("#where") == "Sky Deck and Sky Port", page.inner_text("#where"))
    panel2 = dict(panel)
    panel2["floorSet"] = {"ringL": {"on": True, "list": "PLx0sYbCqOb8TBPRdmBHs5Iftvv9TPboYG", "index": 2, "count": 9, "volume": 60,
                                    "by": "Rhea (2)", "title": "<b>Mix</b> Night", "loop": False,
                                    "queue": [{"video": "bbbbbbbbbbb", "title": "Take <i>On</i> Me", "by": "Rhea (2)"},
                                              {"video": "ccccccccccc", "by": "Kai (5)"}]}}
    panel2["maxQueue"] = 50
    send("panel:open", {"panel": panel2, "place": {"sector": "L2", "floor": "ringL"}})
    page.click('#list .row[data-scope="floor:ringL"]')
    dn = page.inner_text("#dnow")
    qrows = page.locator("#queue .q").count()
    check("r37.1: the deck says what plays here (the title as text, the playlist's track of how many) and what follows",
          "Now: <b>Mix</b> Night -- track 3 of 9 -- then its next track, the queue after its last" == dn, dn)
    check("r37.1: the queue's links in order (a title as text, else the video's id), who queued each, a Remove each; the count",
          qrows == 2 and page.inner_text("#queue .q:nth-child(1) .t") == "Take <i>On</i> Me" and
          page.inner_text("#queue .q:nth-child(2) .t") == "the video ccccccccccc" and "Kai (5)" in page.inner_text("#queue") and
          page.inner_text("#qinfo") == "2 queued (at most 50)", page.inner_text("#queue"))
    check("r37.1: the floor's row shows its queue (+2)", "playlist 60% +2" in page.inner_text('#list .row[data-scope="floor:ringL"]'))
    m2 = len(emits())
    page.fill("#link", "https://youtu.be/ddddddddddd")
    page.click("#b-queue")
    page.click("#b-next")
    page.click("#b-prev")
    page.click("#queue .q:nth-child(2) button")
    page.click("#b-qclear")
    page.fill("#link", "https://youtu.be/eeeeeeeeeee")
    page.focus("#link")
    page.keyboard.press("Shift+Enter")
    page.wait_for_timeout(80)
    asks = [e[1] for e in emits()[m2:] if e[0] == "music:set"]
    check("r37.1: Add to queue, Skip, Back, Remove (the 2nd), Empty the queue and Shift+Enter (queue) each only ask the server",
          asks == [{"scope": "floor:ringL", "action": "queue", "link": "https://youtu.be/ddddddddddd"},
                   {"scope": "floor:ringL", "action": "next"}, {"scope": "floor:ringL", "action": "prev"},
                   {"scope": "floor:ringL", "action": "unqueue", "n": 2}, {"scope": "floor:ringL", "action": "clearqueue"},
                   {"scope": "floor:ringL", "action": "queue", "link": "https://youtu.be/eeeeeeeeeee"}], asks)
    if shots:
        page.screenshot(path=os.path.join(shots, "music-panel-deck.png"))
    # the playlist at its last track: the queue next (as the server skips); without a queue, its first track again
    panel3 = dict(panel2)
    panel3["floorSet"] = {"ringL": dict(panel2["floorSet"]["ringL"], index=8)}
    send("panel:open", {"panel": panel3, "place": {"sector": "L2", "floor": "ringL"}})
    page.click('#list .row[data-scope="floor:ringL"]')
    dn3 = page.inner_text("#dnow")
    panel4 = dict(panel2)
    panel4["floorSet"] = {"ringL": dict(panel2["floorSet"]["ringL"], index=8, queue=[])}
    send("panel:open", {"panel": panel4, "place": {"sector": "L2", "floor": "ringL"}})
    page.click('#list .row[data-scope="floor:ringL"]')
    dn4 = page.inner_text("#dnow")
    check("r37.1: at the playlist's last track the deck says the queue comes next (else its first track again)",
          dn3 == "Now: <b>Mix</b> Night -- track 9 of 9 -- its last track: then the queue" and
          dn4 == "Now: <b>Mix</b> Night -- track 9 of 9 -- its last track: then its first again" and
          not page.is_disabled("#b-next"), [dn3, dn4])
    page.click('#list .row[data-scope="sector:L8"]')
    check("r37.1: a place that is silent: Back and Skip off, the queue empty (said how to fill it)", page.is_disabled("#b-next") and
          page.is_disabled("#b-prev") and page.is_disabled("#b-qclear") and "The queue is empty" in page.inner_text("#queue"))
    page.click('#list .row[data-scope="all"]')
    check("r37.1: a lone video with nothing queued: Skip off (nothing to skip to), Back on", page.is_disabled("#b-next") and
          not page.is_disabled("#b-prev"))
    m0 = len(emits())
    page.keyboard.press("Escape")
    page.wait_for_timeout(50)
    check("Esc closes the panel and tells the game", not page.is_visible("#panel") and any(e[0] == "music:close" for e in emits()[m0:]))
    check("no script errors", not errors, errors[:5])
    browser.close()

    # ---------------------------------------------------------------- r37.2: an mp3 / mp4 link -- the page plays the file
    # Real files, really decoded (tests/fixtures/media): a 6 s mp3; an mp4 this browser cannot decode -- the game's own
    # browser has no H.264 or AAC decoder, so an ordinary mp4 fails there; this test's Chromium has both, so the film here
    # is made of codecs no Chromium decodes (MPEG-4 part 2 video, AC-3 sound) -- and the WebM (VP9, Opus) the game's decoder
    # streams for it. The files' sites and Open77's /op77/media routes are stand-ins that record what is asked. Autoplay
    # is allowed, as in the game (its pages play without a click).
    FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "media")
    MP3, MP4, WEBM = (open(os.path.join(FIX, n), "rb").read() for n in ("night_drive.mp3", "show.mp4", "show_stream.webm"))
    SONG = "https://cdn.example.com/music/Night%20Drive.mp3"
    FILM = "https://media.example.net/clips/show.mp4?sig=a%3Ab"
    OTHER = "https://media.example.net/clips/other.mp4"
    MISSING = "https://cdn.example.com/music/missing.mp3"
    asked = {"probe": [], "stream": [], "files": []}

    def bytes_(route, data, ctype):
        """a file as a web server sends it: the whole of it, or the range the media element asks for (206)"""
        rng = route.request.headers.get("range")
        if rng and rng.startswith("bytes="):
            a, _, b = rng[6:].partition("-")
            a = int(a or 0)
            b = int(b) if b else len(data) - 1
            part = data[a:b + 1]
            route.fulfill(status=206, body=part, headers={"Content-Type": ctype, "Accept-Ranges": "bytes",
                                                          "Content-Range": "bytes %d-%d/%d" % (a, a + len(part) - 1, len(data))})
        else:
            route.fulfill(status=200, body=data, headers={"Content-Type": ctype, "Accept-Ranges": "bytes"})

    def files(route):
        u = route.request.url
        asked["files"].append(u)
        if u == SONG:
            bytes_(route, MP3, "audio/mpeg")
        elif u in (FILM, OTHER):
            bytes_(route, MP4, "video/mp4")
        else:
            route.fulfill(status=404, body="no such file")

    def media_routes(route):
        from urllib.parse import urlparse, parse_qs
        u = urlparse(route.request.url)
        q = parse_qs(u.query)
        src = q.get("u", [""])[0]
        if u.path == "/op77/media/probe":
            asked["probe"].append(src)
            if src == FILM:
                body = '{"verdict":"transcoded","video":"mpeg4","audio":"ac3","container":"mov,mp4,m4a,3gp,3g2,mj2","duration":5.0,"detail":""}'
            elif src == OTHER:      # Open77's host quotes the detail twice (not JSON): the page reads it all the same
                body = '{"verdict":"disabled","video":"","audio":"","container":"","duration":0,"detail":""ffmpeg is not set up""}'
            else:
                body = '{"verdict":"nothing","video":"","audio":"","container":"","duration":0,"detail":"HTTP 404"}'
            route.fulfill(status=200, body=body, headers={"Content-Type": "application/json", "Content-Security-Policy": MEDIA_CSP})
        elif u.path == "/op77/media/stream":
            asked["stream"].append((src, q.get("ss", [""])[0]))
            bytes_(route, WEBM, "video/webm")
        else:
            route.fulfill(status=404, body="not declared")

    fbrowser = pw.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
    fp = fbrowser.new_page(viewport={"width": 1280, "height": 720})
    ferrors = []
    fp.on("pageerror", lambda e: ferrors.append(str(e)))
    fp.route(lambda url: url.startswith(ORIGIN + "/op77/media/"), media_routes)
    fp.route(lambda url: url.startswith(ORIGIN + "/") and "/op77/media/" not in url,
             lambda route: serve_one(route, MEDIA_CSP))
    fp.route(lambda url: url.startswith("https://cdn.example.com/") or url.startswith("https://media.example.net/"), files)
    fp.route("https://www.youtube.com/iframe_api", lambda r: r.fulfill(status=200, content_type="text/javascript", body=FAKE_YT))
    fp.add_init_script(BRIDGE)
    fp.goto(ORIGIN + "/web/music.html")
    fp.wait_for_function("window.__ready === true")

    def femits():
        return fp.evaluate("() => window.__emits")

    def fsend(e, p):
        fp.evaluate("([e, p]) => window.__send(e, p)", [e, p])

    def el():
        return fp.evaluate("""() => { var a = document.getElementById('file');
            return a ? { src: a.getAttribute('src'), t: a.currentTime, vol: a.volume, loop: a.loop, paused: a.paused,
                         err: a.error ? a.error.code : 0, dur: a.duration } : null; }""")

    def flogs(n0=0):
        return [e[1]["text"] for e in femits()[n0:] if e[0] == "music:log"]

    def wait_state(state, url, n0, ms=12000):
        try:
            fp.wait_for_function("""([st, u, n0]) => window.__emits.slice(n0).some(e => e[0] === 'music:state' && e[1].state === st &&
                e[1].url === u)""", arg=[state, url, n0], timeout=ms)
        except Exception:
            # what the page said and did meanwhile, for the log: then the run stops here
            print("  waited %d ms for the page's %s state of %s: never came. The page said:" % (ms, state, url))
            for e in femits()[n0:]:
                print("    %s %s" % (e[0], str(e[1])[:200]))
            print("    the file element: %s; asked: %s; script errors: %s" % (el(), asked, ferrors[:3]))
            raise

    # 1. a sound file, at the palace's place in it (2.5 s), looping, faded in to its volume
    n0 = len(femits())
    fsend("music:play", {"url": SONG, "media": "audio", "name": "Night Drive.mp3", "since": 1000000, "now": 1002500,
                         "volume": 40, "fadeMs": 400, "loop": True, "scope": "all"})
    wait_state("playing", SONG, n0)
    a1 = el()
    fp.wait_for_timeout(700)
    a2 = el()
    ev = femits()[n0:]
    tr = [e[1] for e in ev if e[0] == "music:track"]
    lg = flogs(n0)
    check("r37.2: an mp3 link plays in the page itself (no YouTube): the file loaded from its link, at the palace's place in it "
          "(2.5 s), looping", a1 and a1["src"] == SONG and a1["t"] >= 2.3 and a1["loop"] is True and not a1["paused"] and
          asked["files"] and asked["files"][0] == SONG and
          not any(c[0] in ("loadVideoById", "loadPlaylist") for c in fp.evaluate("() => (window.__yt || {calls: []}).calls")), a1)
    check("r37.2: ... silent until in step, then faded in to its volume (40%)", abs(a2["vol"] - 0.40) < 0.02, a2)
    check("r37.2: its length goes to the game (for the server's deck), once", len(tr) == 1 and tr[0]["url"] == SONG and
          abs(tr[0]["dur"] - 6.1) < 0.1 and tr[0]["ended"] is False and tr[0]["video"] is None, tr)
    check("r37.2: the page says what it does (loading the file, its length and place, playing)",
          any(t == "loading the file Night Drive.mp3 (cdn.example.com), looping" for t in lg) and
          any(t in ("the file is 6 s long: from the palace's place in it, 3 s", "the file is 6 s long: from the palace's place in it, 2 s")
              for t in lg) and any(t.startswith("playing: at 2 s") or t.startswith("playing: at 3 s") for t in lg), lg)
    fp.evaluate("() => window.PalaceMusic && window.PalaceMusic.M.now && window.PalaceMusic.M.now('test')")
    nows = [e[1] for e in femits()[n0:] if e[0] == "music:now"]
    check("r37.2: what plays, for the booth's screens: the file's name as its title, its site as its channel, where it is, how long",
          nows and nows[-1].get("title") == "Night Drive.mp3" and nows[-1].get("author") == "cdn.example.com" and
          nows[-1].get("url") == SONG and abs((nows[-1].get("dur") or 0) - 6.1) < 0.1, nows[-1:] if nows else None)
    fsend("music:volume", {"volume": 20})
    fp.wait_for_timeout(900)
    check("r37.2: the game's volume reaches the file (faded)", abs(el()["vol"] - 0.20) < 0.02, el())
    fp.wait_for_timeout(3600)
    a3 = el()
    check("r37.2: a lone file loops: past its end it plays again from its start (no end said)", a3["t"] < 3.5 and not a3["paused"] and
          not any(e[0] == "music:state" and e[1].get("state") == "ended" for e in femits()[n0:]), a3)
    # 2. a film this browser cannot decode: the game's decoder asked, its stream played from the palace's place
    n1 = len(femits())
    fsend("music:play", {"url": FILM, "media": "video", "name": "show.mp4", "since": 2000000, "now": 2003000,
                         "volume": 40, "fadeMs": 300, "loop": False, "scope": "sector:L1"})
    wait_state("playing", FILM, n1)
    b1 = el()
    lg = flogs(n1)
    tr = [e[1] for e in femits()[n1:] if e[0] == "music:track"]
    check("r37.2: an mp4 the page's browser cannot decode: the game's decoder is asked what it is (the link itself)",
          asked["probe"] and asked["probe"][0] == FILM and
          any(t == "the file show.mp4: this browser cannot play it here -- asking the game's decoder" for t in lg), lg)
    check("r37.2: ... and its stream played from the palace's place (3 s in): the page says so",
          asked["stream"] and asked["stream"][0] == (FILM, "3") and b1["src"].startswith("/op77/media/stream?u=") and
          any(t == "the game's decoder plays it (ac3 with mpeg4 in mov,mp4,m4a,3gp,3g2,mj2, 5 s long): from 3 s" for t in lg) and
          any(t.startswith("playing through the game's decoder: at 3 s") for t in lg), (asked["stream"], lg))
    check("r37.2: the film's length (the decoder's) goes to the game", tr and tr[0]["url"] == FILM and tr[0]["dur"] == 5.0, tr)
    check("r37.2: the song before it stopped (said)", any(t == "the file Night Drive.mp3 stopped (another song)" for t in lg), lg)
    wait_state("ended", FILM, n1, ms=9000)
    tr = [e[1] for e in femits()[n1:] if e[0] == "music:track"]
    check("r37.2: a file that plays once: its end goes to the game (the server plays the next)", len(tr) == 2 and tr[1]["ended"] is True and
          tr[1]["url"] == FILM, tr)
    # 3. a link that is no file (404): the decoder asked, nothing there -- an error the game passes on
    n2 = len(femits())
    fsend("music:play", {"url": MISSING, "media": "audio", "since": 3000000, "now": 3000500, "volume": 40, "loop": True, "scope": "all"})
    wait_state("error", MISSING, n2)
    er = [e[1] for e in femits()[n2:] if e[0] == "music:state" and e[1].get("state") == "error" and e[1].get("code")]
    check("r37.2: a link with no file behind it: an error to the game (not a sound or film file, the decoder's word)",
          er and er[-1]["code"] == "not_media" and er[-1]["why"] == "it is not a sound or film file this game can play (HTTP 404)" and
          er[-1]["name"] == "missing.mp3", er)
    # 4. a game without its decoder (Open77's answer read as it comes)
    n3 = len(femits())
    fsend("music:play", {"url": OTHER, "media": "video", "since": 4000000, "now": 4000500, "volume": 40, "loop": True, "scope": "all"})
    wait_state("error", OTHER, n3)
    er = [e[1] for e in femits()[n3:] if e[0] == "music:state" and e[1].get("state") == "error" and e[1].get("code")]
    check("r37.2: a game whose decoder is not set up: said (its answer read even with its detail quoted twice)",
          er and er[-1]["code"] == "no_decoder" and er[-1]["why"] == "this game cannot decode it (its decoder is not set up here: ffmpeg is not set up)", er)
    # 5. silence, then a YouTube video: the file goes
    n4 = len(femits())
    fsend("music:play", {"url": SONG, "media": "audio", "since": 5000000, "now": 5001000, "volume": 30, "fadeMs": 300, "loop": True, "scope": "all"})
    wait_state("playing", SONG, n4)
    fsend("music:stop", {"fadeMs": 300})
    fp.wait_for_timeout(700)
    s1 = el()
    check("r37.2: silence here: the file faded out and stopped (said)", s1["src"] is None and
          any(t == "the file Night Drive.mp3 stopped (silence here)" for t in flogs(n4)), s1)
    n5 = len(femits())
    fsend("music:play", {"url": SONG, "media": "audio", "since": 6000000, "now": 6001000, "volume": 30, "fadeMs": 300, "loop": True, "scope": "all"})
    wait_state("playing", SONG, n5)
    fsend("music:play", {"video": "dQw4w9WgXcQ", "since": 7000000, "now": 7001000, "volume": 30, "fadeMs": 300, "loop": True})
    fp.wait_for_timeout(1500)
    yc = fp.evaluate("() => (window.__yt || {calls: []}).calls.map(c => c[0])")
    check("r37.2: a YouTube video after a file: the file stops, YouTube plays it", el()["src"] is None and "loadVideoById" in yc and
          any(t.startswith("the file Night Drive.mp3 stopped (a YouTube song") for t in flogs(n4)), yc)
    # 6. the staff's panel: a place playing a file (its name), a film queued; an mp3 link played there (only asked)
    fpanel = {"floors": [{"id": "ringL", "name": "Ring L (casino ring)"}], "sectors": [{"id": "L1", "name": "Arrivals Hall"}],
              "all": None, "floorSet": {},
              "sectorSet": {"L1": {"on": True, "url": SONG, "media": "audio", "title": "Night Drive.mp3", "volume": 40, "by": "Rhea (2)",
                                   "loop": False, "queue": [{"url": FILM, "title": "show.mp4", "by": "Rhea (2)"}]}},
              "defaultVolume": 35, "fx": {"all": None, "floors": {}, "sectors": {}}, "fxPresets": [], "fxDefault": {},
              "fxLive": False, "maxQueue": 50}
    fsend("panel:open", {"panel": fpanel, "place": {"sector": "L1", "floor": "ringL"}})
    fp.click('#list .row[data-scope="sector:L1"]')
    frow = fp.inner_text('#list .row[data-scope="sector:L1"]')
    fdet, fdeck, fq = fp.inner_text("#now"), fp.inner_text("#dnow"), fp.inner_text("#queue .q:nth-child(1) .t")
    check("r37.2: the panel says a place plays a file (its name), what is queued after it (a film's name)",
          "file 40% +1" in frow and fdet == "Playing the file Night Drive.mp3 at 40% (set by Rhea (2))." and
          fdeck == "Now: Night Drive.mp3 -- then the queue" and fq == "show.mp4", [frow, fdet, fdeck, fq])
    check("r37.2: the link box says an mp3 / mp4 link is taken", "mp3" in (fp.get_attribute("#link", "placeholder") or ""),
          fp.get_attribute("#link", "placeholder"))
    m6 = len(femits())
    fp.fill("#link", "https://cdn.example.com/music/b.mp3")
    fp.click("#b-play")
    fp.wait_for_timeout(50)
    fasks = [e[1] for e in femits()[m6:] if e[0] == "music:set"]
    check("r37.2: Play with an mp3 link only asks the server to play it there", fasks == [{"scope": "sector:L1", "action": "play",
          "link": "https://cdn.example.com/music/b.mp3"}], fasks)
    fp.keyboard.press("Escape")
    check("r37.2: no script errors with files", not ferrors, ferrors[:5])
    if shots:
        fp.screenshot(path=os.path.join(shots, "music-file.png"))
    fbrowser.close()

fails = 0
for name, ok_, detail in results:
    if not ok_:
        fails += 1
    print("  %s  %s%s" % ("PASS" if ok_ else "FAIL", name, "" if ok_ or detail is None else "  -- " + str(detail)[:300]))
print("%d checks, %d failed" % (len(results), fails))
sys.exit(1 if fails else 0)
