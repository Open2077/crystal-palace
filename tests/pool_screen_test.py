"""crystal_palace_games (r29): POOL on the table's screen (web/pool.js in web/index.html) in a real browser (Chromium
through Playwright), fed the views the server code sent the two players at table P01 (pool_states.json, made by
pool_states.py), clicked, wheeled and typed at like a player. Every click and key must ask the server the right thing
(the Open77 bridge is a recorder here), the canvas must show what the view says, and nothing may throw.

usage: pool_screen_test.py <crystal_palace_games dir> <tests dir> [--shots <dir>]
"""
import json
import math
import os
import sys

from playwright.sync_api import sync_playwright

games, here = sys.argv[1], sys.argv[2]
shots = sys.argv[sys.argv.index("--shots") + 1] if "--shots" in sys.argv else None
web = os.path.join(os.path.abspath(games), "web")
snaps = {s["label"]: s for s in json.load(open(os.path.join(here, "pool_states.json")))}
results = []
R, XL, YL, SC, W, H = 0.0285, 1.39, 0.67, 380, 1160, 600
HEAD_X = -XL + 2 * XL / 4


def check(name, cond, detail=None):
    results.append((name, bool(cond), detail))


BRIDGE = """
window.__emits = []; window.__h = {};
window.Open77 = { on: (e, f) => { window.__h[e] = f; }, emit: (e, p) => { window.__emits.push([e, p]); }, ready: () => { window.__ready = true; } };
window.__send = (e, p) => window.__h[e] && window.__h[e](p);
"""

with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page(viewport={"width": 1920, "height": 1080})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.add_init_script(BRIDGE)
    page.goto("file://" + os.path.join(web, "index.html"))
    page.wait_for_function("window.__ready === true")
    check("r29 pool screen: the page loads with pool.js (window.CPPool)", page.evaluate("() => !!window.CPPool"))

    def send(ev, payload, wait=120):
        page.evaluate("([e, p]) => window.__send(e, p)", [ev, payload])
        page.wait_for_timeout(wait)

    def mark():
        return len(page.evaluate("() => window.__emits"))

    def emits(since=0):
        return page.evaluate("() => window.__emits")[since:]

    def acts(since):
        return [e[1] for e in emits(since) if e[0] == "act"]

    def shot(name):
        if shots:
            os.makedirs(shots, exist_ok=True)
            page.screenshot(path=os.path.join(shots, name + ".png"))

    def seat(label):
        s = snaps[label]
        st = s["state"]
        info = dict(s["seated"])
        info.update({"title": "Pool", "room": st["room"], "limits": st["limits"], "limitsText": "8-ball, no chips",
                     "seats": len(st["seats"]), "camera": "table"})
        send("left", {"why": "next"})
        send("seated", info)
        send("state", st, 250)

    def to_page(x, y):
        """a point on the felt (metres, the table frame) -> the page's pixels"""
        box = page.locator("#pool-canvas").bounding_box()
        return box["x"] + (W / 2 + x * SC) * box["width"] / W, box["y"] + (H / 2 - y * SC) * box["height"] / H

    def pixel(x, y):
        """the canvas pixel at a point on the felt"""
        return page.evaluate("""([x, y]) => { const c = document.getElementById('pool-canvas');
            const d = c.getContext('2d').getImageData(Math.round(x), Math.round(y), 1, 1).data; return [d[0], d[1], d[2]]; }""",
                             [W / 2 + x * SC, H / 2 - y * SC])

    def canvas_sum():
        return page.evaluate("""() => { const c = document.getElementById('pool-canvas'); const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data;
            let s = 0; for (let i = 0; i < d.length; i += 97) s = (s * 31 + d[i]) % 1000000007; return s; }""")

    # ---------------------------------------------------------------- the prompt
    send("hint", {"show": True, "kind": "seat", "key": "E", "game": "pool", "title": "Pool", "room": "Sky Lounge",
                  "limits": "8-ball, no chips", "chips": 10000, "seat": 1})
    hint = page.inner_text("#hint").lower()       # (the prompt's title is set in capitals by the style)
    check("r29 pool screen: the prompt: pick up a cue, Pool, the room, no chips", "pick up a cue - pool" in hint and "sky lounge" in hint and
          "8-ball, no chips" in hint, hint)
    send("hint", {"show": True, "kind": "seat", "key": "E", "game": "pool", "title": "Pool", "room": "Sky Lounge",
                  "limits": "8-ball, no chips", "taken": True, "by": "Riley", "seat": 2})
    hint = page.inner_text("#hint").lower()
    check("r29 pool screen: a taken place: Riley plays here", "pool - taken" in hint and "riley plays here" in hint, hint)
    send("hint", {"show": False})

    # ---------------------------------------------------------------- my break: ball in hand in the kitchen
    seat("pool my break (ball in hand in the kitchen)")
    st = snaps["pool my break (ball in hand in the kitchen)"]["state"]
    check("r29 pool screen: seated at pool: the table seen from above (the canvas, 1160 x 600), no chip rack, no wallet",
          page.evaluate("() => document.body.classList.contains('game-pool')") and page.is_visible("#pool-canvas") and
          page.evaluate("() => [document.getElementById('pool-canvas').width, document.getElementById('pool-canvas').height]") == [1160, 600] and
          not page.is_visible("#rack") and not page.is_visible("#wallet"))
    boxes = {k: page.locator(k).bounding_box() for k in ("#game", "#players", "#corner", "#topbar")}

    def overlap(a, b):
        return not (a["x"] + a["width"] <= b["x"] or b["x"] + b["width"] <= a["x"] or a["y"] + a["height"] <= b["y"] or b["y"] + b["height"] <= a["y"])
    check("r29 pool screen: the table's panel fits the 1920 x 1080 screen beside the players, the buttons and the title bar",
          not any(overlap(boxes["#game"], boxes[k]) for k in ("#players", "#corner", "#topbar")) and
          boxes["#game"]["x"] >= 0 and boxes["#game"]["y"] + boxes["#game"]["height"] <= 1080, boxes)
    check("r29 pool screen: the title bar: Pool (8-ball), the room, a friendly game", page.text_content("#tb-game") == "Pool (8-ball)" and
          "a friendly game, no chips" in page.text_content("#tb-sub").lower(), (page.text_content("#tb-game"), page.text_content("#tb-sub")))
    heads = page.inner_text(".pool-head")
    check("r29 pool screen: the heads: Matt (you) against Riley, an open table, the score 0 - 0", "Matt (you)" in heads and "Riley" in heads and
          "open table" in heads and "0 – 0" in heads, heads)
    check("r29 pool screen: the break's line: place the cue ball in the kitchen", "kitchen" in page.inner_text("#pool-last"))
    check("r29 pool screen: ball in hand: the cue ball follows the pointer until placed", page.evaluate("() => !!CPPool.P.placing"))
    # balls drawn where the view says: the 8 (black) and the 1 (yellow) are on the canvas at their spots
    b8 = [b for b in st["pool"]["balls"] if b["n"] == 8][0]
    px = pixel(b8["x"] - R * 0.7, b8["y"])
    check("r29 pool screen: the 8 ball is drawn black where the server racked it", max(px) < 60, px)
    shot("pool-1-break-in-hand")
    # put the ball on a pocket: refused on the screen, nothing asked
    m = mark()
    page.mouse.move(*to_page(-XL - 0.01, -YL - 0.01))
    page.mouse.down()
    page.mouse.up()
    page.wait_for_timeout(150)
    check("r29 pool screen: the cue ball cannot go on a pocket (the screen says so, asks nothing)", not acts(m) and
          "cannot go there" in page.inner_text("#toasts"), acts(m))
    # past the head string: held at the line
    page.mouse.move(*to_page(0.5, 0.2))
    page.wait_for_timeout(60)
    plc = page.evaluate("() => CPPool.P.placing")
    check("r29 pool screen: in the kitchen for the break: the pointer past the head string holds the ball on the line",
          plc and abs(plc["x"] - HEAD_X) < 1e-9 and abs(plc["y"] - 0.2) < 0.01, plc)
    m = mark()
    page.mouse.move(*to_page(-0.95, 0.06))
    page.wait_for_timeout(60)
    page.mouse.down()
    page.mouse.up()
    page.wait_for_timeout(150)
    a = acts(m)
    check("r29 pool screen: a click in the kitchen puts the cue ball down (asks \"place\")", len(a) == 1 and a[0]["act"] == "place" and
          abs(a[0]["x"] + 0.95) < 0.004 and abs(a[0]["y"] - 0.06) < 0.004, a)
    # aiming: the pointer right of the cue ball, a little above (r42: the time it took is the page's: a busy machine takes longer)
    m = mark()
    t0 = page.evaluate("() => performance.now()")
    for k in range(6):
        page.mouse.move(*to_page(0.2 + k * 0.1, 0.06 + 0.01 * k))
        page.wait_for_timeout(30)
    page.wait_for_timeout(400)
    took = page.evaluate("() => performance.now()") - t0
    ev = emits(m)
    local_aims = [e[1] for e in ev if e[0] == "aim"]
    server_aims = [e[1] for e in ev if e[0] == "act" and e[1]["act"] == "aim"]
    last = local_aims[-1] if local_aims else None
    want = math.atan2(0.11 - 0.06, 0.7 + 0.95)     # from where the ball was put down (the server's view comes later)
    check("r29 pool screen: the pointer aims: every move tells the game (the 3D cue), with the table",
          len(local_aims) == 6 and last and abs(last["angle"] - want) < 0.01 and last["table"] == "P01", (len(local_aims), last, want))
    check("r29 pool screen: ...the server at most 4 times a second, and always the resting aim",
          1 <= len(server_aims) <= max(3, 1 + took / 250.0) and abs(server_aims[-1]["angle"] - last["angle"]) < 1e-9,
          (round(took), [s_["angle"] for s_ in server_aims]))
    # power and spin
    p0 = page.evaluate("() => CPPool.P.power")
    page.keyboard.press("w")
    page.keyboard.press("w")
    p1 = page.evaluate("() => CPPool.P.power")
    page.mouse.move(*to_page(1.0, 0.2))
    page.mouse.wheel(0, -100)
    page.wait_for_timeout(50)
    p2 = page.evaluate("() => CPPool.P.power")
    check("r29 pool screen: W raises the power (5% a press), the wheel too (3% a notch)", abs(p1 - p0 - 0.10) < 1e-9 and abs(p2 - p1 - 0.03) < 1e-9,
          (p0, p1, p2))
    check("r29 pool screen: the power shows in percent and metres per second", "%" in page.inner_text("#pool-power-txt") and
          "m/s" in page.inner_text("#pool-power-txt"))
    page.keyboard.press("x")
    page.keyboard.press("x")
    check("r29 pool screen: X twice: follow 40%", abs(page.evaluate("() => CPPool.P.spin") - 0.4) < 1e-9 and
          "follow 40%" in page.inner_text("#pool-spin-txt"))
    # the click locks the aim; the pointer no longer moves it
    page.mouse.down()
    page.mouse.up()
    aim0 = page.evaluate("() => CPPool.P.aim")
    page.mouse.move(*to_page(0.0, -0.5))
    page.wait_for_timeout(50)
    check("r29 pool screen: a click locks the aim (the pointer then leaves it)", page.evaluate("() => CPPool.P.locked") and
          page.evaluate("() => CPPool.P.aim") == aim0)
    page.keyboard.press("ArrowLeft")
    check("r29 pool screen: the arrow keys turn the aim by a tenth of a degree", abs(page.evaluate("() => CPPool.P.aim") - aim0 - math.radians(0.1)) < 1e-9)
    shot("pool-2-aiming")
    m = mark()
    page.keyboard.press(" ")
    page.wait_for_timeout(100)
    a = [x for x in acts(m) if x["act"] == "shoot"]
    check("r29 pool screen: Space shoots: angle, power, spin, and where the cue ball was put down",
          len(a) == 1 and abs(a[0]["angle"] - aim0 - math.radians(0.1)) < 1e-9 and abs(a[0]["power"] - p2) < 1e-9 and abs(a[0]["spin"] - 0.4) < 1e-9 and
          abs(a[0]["x"] + 0.95) < 0.004, a)

    # ---------------------------------------------------------------- the break rolls
    roll = snaps["pool the break rolling"]["state"]
    send("state", roll, 200)
    check("r29 pool screen: the shot comes back: the balls are replayed from the server's segments", page.evaluate("() => !!CPPool.P.anim"))
    s1 = canvas_sum()
    page.wait_for_timeout(250)
    s2 = canvas_sum()
    check("r29 pool screen: the balls move on the canvas", s1 != s2)
    shot("pool-3-break-rolling")
    # where the screen's replay puts every ball at a moment = the Lua replay's segments (same motion)
    same = page.evaluate("""(shot) => { let worst = 0;
        for (let n = 0; n <= 15; n++) { const p = CPPool.P.ballAt(shot, n, 1.234); const segs = shot.segs[String(n)];
          if (!p || !segs) continue;
          let seg = segs[0]; for (const s of segs) if (s.t <= 1.234) seg = s;
          if (seg.pocket) continue;
          const q = CPPool.along(seg, 1.234 - seg.t); worst = Math.max(worst, Math.hypot(q[0] - p.x, q[1] - p.y)); }
        return worst; }""", roll["pool"]["shot"])
    check("r29 pool screen: the replay's motion is the server's (slowing at DECEL along each segment)", same < 1e-12, same)
    page.wait_for_function("() => !CPPool.P.anim", timeout=int(roll["pool"]["shot"]["t"] * 1000) + 3000)
    check("r29 pool screen: the replay ends after the shot's length", True)

    # ---------------------------------------------------------------- Riley's turn: watching
    after = snaps["pool after the break (the other's view)"]["state"]
    send("state", after, 200)
    check("r29 pool screen: not my turn: the Shoot button is off, Riley's head marked, the line says whose turn",
          page.is_disabled("#pool-shoot") and "turn" in page.get_attribute("#pool-p2", "class") and "Riley's turn" in page.inner_text("#pool-last"))
    m = mark()
    page.keyboard.press(" ")
    page.mouse.move(*to_page(0.3, 0.3))
    page.wait_for_timeout(300)
    check("r29 pool screen: ...Space and the pointer ask nothing", not [e for e in emits(m) if e[0] in ("act", "aim")], emits(m))
    other = snaps["pool aim after the break (the other's view)"]["state"]
    send("state", other, 250)
    aim = other["pool"]["aim"]
    cb = [b for b in other["pool"]["balls"] if b["n"] == 0][0]
    back = R + 0.08 + 0.22 * aim["power"] + 0.6
    cx, cy = cb["x"] - math.cos(aim["angle"]) * back, cb["y"] - math.sin(aim["angle"]) * back
    inside = abs(cx) < XL and abs(cy) < YL
    px = pixel(cx, cy) if inside else None
    check("r29 pool screen: Riley's cue is drawn where Riley aims (the cue's wood at its middle)",
          (not inside) or (abs(px[0] - 201) < 30 and abs(px[1] - 162) < 30 and abs(px[2] - 106) < 30), (inside, px, cx, cy))
    check("r29 pool screen: watching, the power and spin shown are Riley's (40%, draw 30%)",
          page.inner_text("#pool-power-txt").startswith("40%") and "their cue" in page.inner_text("#pool-power-txt") and
          "draw 30%" in page.inner_text("#pool-spin-txt"), (page.inner_text("#pool-power-txt"), page.inner_text("#pool-spin-txt")))
    shot("pool-4-their-aim")

    # ---------------------------------------------------------------- the game over
    over = snaps["pool game over (conceded)"]["state"]
    send("state", over, 300)
    check("r29 pool screen: the game over: the banner (Matt lost) and the line, the score 0 - 1",
          "game over" in page.inner_text("#banner").lower() and "riley wins" in page.inner_text("#banner").lower() and
          "Riley wins" in page.inner_text("#pool-last") and "0 – 1" in page.inner_text(".pool-head"), page.inner_text("#banner"))
    shot("pool-5-game-over")

    # ---------------------------------------------------------------- my turn in a game: concede twice
    seat("pool my aim")
    check("r29 pool screen: my turn in a game: Concede shows, Rack again does not", page.is_visible("#pool-concede") and
          not page.is_visible("#pool-rerack"))
    m = mark()
    page.click("#pool-concede")
    page.wait_for_timeout(100)
    first = acts(m)
    page.click("#pool-concede")
    page.wait_for_timeout(100)
    second = acts(m)
    check("r29 pool screen: Concede asks for a second press, then gives the game away", not first and len(second) == 1 and second[0]["act"] == "concede",
          (first, second))

    # ---------------------------------------------------------------- practice
    seat("pool practice (alone, ball in hand)")
    heads = page.inner_text(".pool-head")
    check("r29 pool screen: practice: the score says Practice, the free cue invites a second player", "Practice" in heads and
          "Free cue" in heads, heads)
    check("r29 pool screen: practice: Rack again shows, Concede does not", page.is_visible("#pool-rerack") and not page.is_visible("#pool-concede"))
    m = mark()
    page.click("#pool-rerack")
    page.wait_for_timeout(100)
    check("r29 pool screen: Rack again asks the server", [x["act"] for x in acts(m)] == ["rerack"], acts(m))
    # the help panel lists the pool keys
    page.click("#btn-help")
    page.wait_for_timeout(100)
    helptext = page.inner_text("body")
    check("r29 pool screen: the help lists the pool keys (aim, power, spin, shoot)", "power" in helptext and "Space" in helptext and
          "draw / follow" in helptext)
    page.click("#btn-help")
    shot("pool-6-practice")
    check("r29 pool screen: no script errors", not errors, errors[:5])
    browser.close()

fails = 0
for name, ok, detail in results:
    print("  %s  %s%s" % ("PASS" if ok else "FAIL", name, "" if ok or detail is None else "  -- " + str(detail)[:400]))
    fails += 0 if ok else 1
sys.exit(1 if fails else 0)
