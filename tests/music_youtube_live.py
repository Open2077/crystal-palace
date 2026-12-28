"""crystal_palace (r36.2): the palace's music page against the REAL YouTube -- a live run, not a stand-in.

The page (web/music.html + web/music.js) is served the way Open77's web host serves a resource's page: from an https
origin of its own, with the Content-Security-Policy header of the "media" policy client/music.lua asks for
(webui/include/op77/WebUI/PagePolicy.hpp). YouTube's own player script and embed are fetched from the Internet. The game
says "play" (as client/music.lua does); the player must load, reach "playing", move on in the video, and take the volume.
Under the "strict" policy (r36's page) the same steps must fail the way the game failed: the script refused.

Needs the network (www.youtube.com, *.googlevideo.com). Exit 0 all passed, 1 a failure, 2 no network (skipped).
usage: music_youtube_live.py <crystal_palace resource dir> [video id]
"""
import os
import sys
import time
import urllib.request

from playwright.sync_api import sync_playwright

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
res = sys.argv[1]
# a video YouTube lets every site embed, and that plays in a headless browser (some embeddable videos answer 150 to an
# automated browser only: the TV room's notes, docs/research/webui-media-and-audio.md, saw the same with 153)
VIDEO = sys.argv[2] if len(sys.argv) > 2 else "dQw4w9WgXcQ"
ORIGIN = "https://crystal_palace.open77.test"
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
TYPES = {".html": "text/html", ".js": "text/javascript", ".css": "text/css"}
BRIDGE = """
window.__emits = []; window.__h = {};
window.Open77 = { on: (e, f) => { window.__h[e] = f; }, emit: (e, p) => { window.__emits.push([e, p]); }, ready: () => { window.__ready = true; } };
window.__send = (e, p) => window.__h[e] && window.__h[e](p);
"""
results = []


def check(name, cond, detail=None):
    results.append((name, bool(cond), detail))
    print("  %s  %s%s" % ("PASS" if cond else "FAIL", name, "" if cond or detail is None else "  -- " + str(detail)[:400]),
          flush=True)


try:
    urllib.request.urlopen("https://www.youtube.com/iframe_api", timeout=15).read(64)
except Exception as e:  # noqa: BLE001
    print("SKIPPED: no network to YouTube (%s)" % e)
    sys.exit(2)


def serve(page, csp):
    def handler(route):
        path = route.request.url[len(ORIGIN) + 1:].split("?")[0]
        full = os.path.join(os.path.abspath(res), path)
        if not os.path.isfile(full):
            route.fulfill(status=404, body="not declared")
            return
        route.fulfill(status=200, headers={"Content-Type": TYPES.get(os.path.splitext(full)[1], "text/plain") + "; charset=utf-8",
                                           "Content-Security-Policy": csp}, body=open(full, "rb").read())
    page.route(ORIGIN + "/**", handler)


def open_page(browser, csp):
    page = browser.new_page(viewport={"width": 1920, "height": 1080})
    reqs = []
    page.on("request", lambda r: reqs.append(r.url.split("?")[0][:100]))
    serve(page, csp)
    page.add_init_script(BRIDGE)
    page.goto(ORIGIN + "/web/music.html")
    page.wait_for_function("window.__ready === true")
    return page, reqs


def emits(page, kind):
    return [e[1] for e in page.evaluate("() => window.__emits") if e[0] == kind]


print("== the palace's music page against the real YouTube (video %s)" % VIDEO)
with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])   # as Open77's web host runs

    # r36's page: the strict policy
    page, reqs = open_page(browser, STRICT_CSP)
    page.evaluate("([e, p]) => window.__send(e, p)", ["music:play", {"video": VIDEO, "since": 1, "now": 2, "volume": 40}])
    page.wait_for_timeout(3000)
    errs = [s for s in emits(page, "music:state") if s.get("state") == "error"]
    logs = [s["text"] for s in emits(page, "music:log")]
    check("strict policy (r36's page): YouTube's player script refused, nothing plays", errs and errs[0].get("code") == "api" and
          not page.evaluate("() => !!window.YT"), (errs, logs))
    page.close()

    # r36.2's page: the media policy, the real YouTube
    page, reqs = open_page(browser, MEDIA_CSP)
    now = int(time.time() * 1000)
    page.evaluate("([e, p]) => window.__send(e, p)", ["music:play", {"video": VIDEO, "since": now - 30000, "now": now,
                                                                      "volume": 40, "fadeMs": 800}])
    playing = False
    t0 = time.time()
    while time.time() - t0 < 45:
        page.wait_for_timeout(1000)
        states = [s.get("state") for s in emits(page, "music:state")]
        if "playing" in states or "error" in states:
            playing = "playing" in states
            break
    states = emits(page, "music:state")
    logs = [s["text"] for s in emits(page, "music:log")]
    print("     states: %s" % ", ".join("%s%s" % (s.get("state"), (" " + str(s.get("code"))) if s.get("code") else "") for s in states))
    print("     page log: %s" % " | ".join(logs[:8]))
    print("     YouTube requests: %s" % ", ".join(sorted(set(u for u in reqs if "youtube" in u or "googlevideo" in u or "ytimg" in u))[:8]))
    check("media policy: YouTube's player script and embed load (no refusal)", page.evaluate("() => !!window.YT && !!window.YT.Player") and
          not any("policy refused" in t for t in logs), logs)
    # r42: a network that lets the player load but starves the video's stream (YouTube slows data centres down) says nothing
    # of the page: no error, no refusal, only "buffering" -- said, not counted. Behind such a start the page is late too.
    starved = not any(s.get("state") == "error" for s in states) and any(s.get("state") == "buffering" for s in states)
    if not playing and starved:
        print("  SKIPPED: the video's stream does not come through this network (45 s of buffering, no error)")
    else:
        check("media policy: the real video plays (state playing)", playing, states)
    late = any(s.get("state") == "recovering" for s in states)
    if playing:
        t1 = page.evaluate("() => window.PalaceMusic.M.player.getCurrentTime()")
        page.wait_for_timeout(4000)
        t2 = page.evaluate("() => window.PalaceMusic.M.player.getCurrentTime()")
        check("... and moves on in the video (%.1f s -> %.1f s), %s" % (t1, t2, "from where the stream came back (a slow network)" if late
              else "in step with the server's clock (set 30 s ago)"), t2 > t1 + 2 and (late or t2 >= 25), (t1, t2))
        vol = page.evaluate("() => window.PalaceMusic.M.player.getVolume()")
        muted = page.evaluate("() => window.PalaceMusic.M.player.isMuted()")
        check("... at the game's volume (40), not muted", vol == 40 and not muted, (vol, muted))
        page.evaluate("([e, p]) => window.__send(e, p)", ["music:stop", {"fadeMs": 300}])
        page.wait_for_timeout(1500)
        st = page.evaluate("() => window.PalaceMusic.M.player.getPlayerState()")
        check("... and stops when the game says stop", st in (5, -1, 2, 0), st)
    browser.close()

fails = sum(1 for r in results if not r[1])
print("youtube live: %d checks, %d failed" % (len(results), fails))
sys.exit(1 if fails else 0)
