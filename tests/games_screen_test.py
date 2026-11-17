"""crystal_palace_games (r21): the table's screen (web/) in a real browser (Chromium through Playwright), fed the views
the server code sent a seated player (games_states.json), clicked and typed at like a player. Every click and key must
ask the server the right thing (the Open77 bridge is a recorder here), and nothing may throw.

usage: games_screen_test.py <resource dir> <tests dir> [--shots <dir>]
"""
import json
import os
import sys

from playwright.sync_api import sync_playwright

res, here = sys.argv[1], sys.argv[2]
shots = sys.argv[sys.argv.index("--shots") + 1] if "--shots" in sys.argv else None
web = os.path.join(os.path.abspath(res), "web")
snaps = {s["label"]: s for s in json.load(open(os.path.join(here, "games_states.json")))}
results = []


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
    check("the screen says it is ready (Open77.ready)", True)
    imgs = page.evaluate("""() => Promise.all(['AS','TD','KH','2C','back'].map(c => new Promise(r => { const i = new Image(); i.onload = () => r(i.naturalWidth); i.onerror = () => r(0); i.src = 'cards/' + c + '.webp'; })))""")
    check("the card pictures load (200 px wide)", all(w == 200 for w in imgs), imgs)

    def send(ev, payload):
        page.evaluate("([e, p]) => window.__send(e, p)", [ev, payload])
        page.wait_for_timeout(120)

    def emits(since=0):
        return page.evaluate("() => window.__emits")[since:]

    def mark():
        return len(page.evaluate("() => window.__emits"))

    def acts(since):
        return [e[1] for e in emits(since) if e[0] == "act"]

    def seat(label):
        s = snaps[label]
        info = dict(s["seated"])
        st = s["state"]
        info.update({"title": {"blackjack": "Blackjack", "baccarat": "Baccarat", "roulette": "Roulette", "craps": "Craps",
                               "poker": "Texas Hold'em"}[st["game"]], "room": st["room"], "limits": st["limits"],
                     "limitsText": "", "seats": len(st["seats"]), "camera": "seat"})
        send("left", {"why": "next"})
        send("seated", info)
        send("state", st)

    # ---------------------------------------------------------------- the prompt
    send("hint", {"show": True, "kind": "seat", "key": "E", "game": "poker", "title": "Texas Hold'em", "room": "Poker Room",
                  "limits": "blinds 25/50", "chips": 4321})
    hint = page.inner_text("#hint").lower()
    check("the prompt names the game, the room and the blinds", "texas hold'em" in hint and "blinds 25/50" in hint and "4,321" in hint, hint)
    send("hint", {"show": False})
    check("and goes away", "hidden" in page.get_attribute("#hint", "class"))

    # ---------------------------------------------------------------- blackjack
    seat("blackjack betting")
    check("seated: the table's screen shows (the prompt hidden)", page.is_visible("#game") and not page.is_visible("#hint"))
    check("the default chip is the smallest at the table minimum or over (25 at a 10 table)",
          page.get_attribute("#rack-chips .chip.sel", "data-v") == "25")
    m = mark()
    page.click('#game button[data-act="bet"]')
    page.keyboard.press("2")
    page.keyboard.press("b")
    page.keyboard.press("Space")
    a = acts(m)
    check("Bet (click), chip 5 (key 2) then B, then Space: bet 25, bet 5, deal", [x.get("act") for x in a] == ["bet", "bet", "deal"]
          and a[0]["amount"] == 25 and a[1]["amount"] == 5, a)
    seat("blackjack my turn (pair of 8s)")
    check("my turn: Hit, Stand, Double, Split offered", all(page.is_enabled('#game button[data-act="%s"]' % x) for x in ("hit", "stand", "double", "split")))
    m = mark()
    for k in ("h", "s", "d", "p"):
        page.keyboard.press(k)
    check("H S D P ask hit, stand, double, split", [x["act"] for x in acts(m)] == ["hit", "stand", "double", "split"], acts(m))
    m = mark()
    page.keyboard.press("v")
    check("V asks for the next camera", [e for e in emits(m) if e[0] == "camera"] == [["camera", {"mode": "next"}]])
    send("camera", {"mode": "free"})
    check("the camera's name shows", page.inner_text("#cam-mode") == "free")
    m = mark()
    page.mouse.move(900, 300)
    page.mouse.down(button="right")
    page.mouse.move(1000, 320, steps=5)
    page.mouse.up(button="right")
    page.wait_for_timeout(120)
    orbit = [e[1] for e in emits(m) if e[0] == "orbit"]
    check("the free camera: a right-drag turns it", sum(o["dx"] for o in orbit) == 100 and sum(o["dy"] for o in orbit) == 20, orbit)
    send("camera", {"mode": "seat"})
    seat("blackjack settle")
    page.wait_for_timeout(300)
    check("the settle: a win banner", "hidden" not in page.get_attribute("#banner", "class") and "+" in page.inner_text("#banner-sub"))
    page.keyboard.press("F1")
    check("F1: the help shows the game's keys", page.is_visible("#help") and "hit, stand, double, split" in page.inner_text("#help"))
    m = mark()
    page.keyboard.press("Escape")
    check("Esc closes the help first", not page.is_visible("#help") and not [e for e in emits(m) if e[0] == "leave"])
    m = mark()
    page.keyboard.press("Backspace")
    check("Backspace stands up (nothing at stake: at once)", [e[0] for e in emits(m)] == ["leave"])
    if shots:
        page.screenshot(path=os.path.join(shots, "screen-blackjack.png"))

    # ---------------------------------------------------------------- baccarat
    seat("baccarat betting")
    m = mark()
    page.click('.bet-box[data-spot="banker"]')
    page.keyboard.press("p")
    page.keyboard.press("t")
    a = acts(m)
    check("baccarat: the Banker box (click), P and T bet on banker, player, tie", [(x["act"], x.get("spot")) for x in a] ==
          [("bet", "banker"), ("bet", "player"), ("bet", "tie")], a)
    check("a first chip on an empty box goes down as at least the minimum", a[1]["amount"] >= 10 and a[2]["amount"] >= 10, a)

    # ---------------------------------------------------------------- roulette: the layout's every kind of bet
    seat("roulette betting")
    page.wait_for_timeout(200)
    g = page.evaluate("() => { const r = document.getElementById('rou-grid').getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; }")
    gx, gy, gw, gh = g
    cw, ch = (gw - 116) / 12, gh / 3

    def at(col, row, fx=0.5, fy=0.5):
        """A point of the number grid: column 0..11 (1-3 | 4-6 ...), row 0 = top (3, 6, ...), fraction inside."""
        return gx + 58 + (col + fx) * cw, gy + (row + fy) * ch

    def key_at(x, y):
        return page.evaluate("([x, y]) => window.CasinoUI.rouHit({ clientX: x, clientY: y, target: document.elementFromPoint(x, y) })", [x, y])

    cases = [
        ("n17", at(5, 1)), ("s17_20", at(5, 1, 0.97)), ("s16_17", at(5, 1, 0.5, 0.97)), ("c13", at(4, 1, 0.97, 0.97)),
        ("st31", at(10, 2, 0.5, 0.95)), ("l25", at(8, 2, 0.97, 0.95)), ("f4", at(0, 2, 0.03, 0.95)), ("s0_3", at(0, 0, 0.03)),
        ("t012", at(0, 1, 0.03, 0.97)), ("t023", at(0, 0, 0.03, 0.97)), ("n0", (gx + 20, gy + gh / 2)), ("n36", at(11, 0)),
    ]
    bad = []
    for want, (x, y) in cases:
        got = key_at(x, y)
        if got != want:
            bad.append((want, got))
    check("the layout reads every inside bet from where it is clicked: straight, split, corner, street, line, zero splits, trios, "
          "first four", not bad, bad)
    for key in ("doz2", "red", "col3", "high"):
        box = page.locator('#rou-board [data-key="%s"]' % key).bounding_box()
        got = key_at(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        if got != key:
            bad.append((key, got))
    check("and the outside bets (dozens, red, columns, 19-36)", not bad, bad)
    m = mark()
    x, y = at(5, 1, 0.97)
    page.mouse.move(x, y)
    page.wait_for_timeout(80)
    hover = page.inner_text("#rou-hover")
    hl = page.evaluate("() => Array.from(document.querySelectorAll('#rou-grid .rcell.hl')).map(e => e.getAttribute('data-n'))")
    check("hovering a line names the bet and lights its numbers", "Split 17/20" in hover and sorted(hl) == ["17", "20"], (hover, hl))
    page.mouse.click(x, y)
    a = acts(m)
    check("clicking it bets on split 17/20", a and a[-1]["act"] == "bet" and a[-1]["key"] == "s17_20", a)
    marks = page.evaluate("() => document.querySelectorAll('#rou-marks .rmark').length")
    seats_bets = sum(len(s.get("bets") or []) for s in snaps["roulette betting"]["state"]["seats"])
    check("every bet on the table has its chip on the layout (%d)" % seats_bets, marks == seats_bets, (marks, seats_bets))
    m = mark()
    for k in ("u", "x", "d", "Space"):
        page.keyboard.press(k)
    check("U X D Space: undo, clear, double, spin", [x["act"] for x in acts(m)] == ["undo", "clear", "double", "spin"], acts(m))
    seat("roulette settle (17)")
    page.wait_for_timeout(200)
    check("the settle: 17 lit, the result shows black", "win" in (page.get_attribute('#rou-grid [data-n="17"]', "class") or "")
          and page.inner_text("#rou-result") == "17" and "black" in page.get_attribute("#rou-result", "class"))
    m = mark()
    page.mouse.click(*at(2, 2))
    check("no bets during the settle: the screen says so and asks nothing", not acts(m) and "No more bets" in page.inner_text("#toasts"))

    # ---------------------------------------------------------------- craps
    seat("craps come-out")
    m = mark()
    page.click('[data-spot="pass"]')
    page.click('[data-spot="place8"]', button="right")
    page.click('[data-spot="hard8"]', modifiers=["Shift"])
    page.keyboard.press("Space")
    a = acts(m)
    check("craps: click bets the pass line, right-click and shift-click take bets down, Space rolls",
          [(x["act"], x.get("spot")) for x in a] == [("bet", "pass"), ("take", "place8"), ("take", "hard8"), ("roll", None)], a)
    seat("craps point on, odds and place 8")
    check("the puck says ON 6 and the six is marked", "ON 6" in page.inner_text("#cr-puck") and "point" in page.get_attribute('[data-spot="place6"]', "class"))
    check("my bets show on their spots (odds 150, place 8 60, hard 8 10)", page.inner_text('[data-amt="odds"]') == "150"
          and page.inner_text('[data-amt="place8"]') == "60" and page.inner_text('[data-amt="hard8"]') == "10")
    m = mark()
    page.keyboard.press("Backspace")
    check("standing up with a pass line bet and the point on asks again first", not [e for e in emits(m) if e[0] == "leave"]
          and "pass line bet stays with the house" in page.inner_text("#toasts"))
    page.keyboard.press("Backspace")
    check("the second Backspace stands up", [e for e in emits(m) if e[0] == "leave"])

    # ---------------------------------------------------------------- poker: the buy-in, a turn
    send("left", {"why": "x"})
    send("buyin", {"table": "G061", "seat": 3, "min": 1000, "max": 5000, "step": 50, "chips": 7000, "default": 5000, "title": "Texas Hold'em",
                   "room": "Poker Room", "limits": "blinds 25/50"})
    check("the buy-in shows: the default 5,000, the range 1,000-5,000", page.is_visible("#buyin") and page.inner_text("#buyin-amount") == "5,000")
    for _ in range(4):
        page.keyboard.press("ArrowLeft")
    m = mark()
    page.keyboard.press("Enter")
    b = [e[1] for e in emits(m) if e[0] == "buyin"]
    check("arrows move it a big blind at a time; Enter sits down with 4,800", b == [{"ok": True, "amount": 4800}], b)
    seat("poker my turn on the flop")
    t = snaps["poker my turn on the flop"]["state"]["you"]["turn"]
    m = mark()
    page.click('#game [data-size="pot"]')
    page.keyboard.press("r")
    page.keyboard.press("c")
    page.keyboard.press("f")
    a = acts(m)
    pot_to = min(t["maxTo"], max(t["minTo"], t["current"] + t["pot"] + t["toCall"]))
    check("poker: Pot sizes the bet to the pot (%d), R bets it, C checks (no bet to call), F folds" % pot_to,
          [x["act"] for x in a] == ["raise", "check", "fold"] and a[0]["to"] == pot_to, a)
    m = mark()
    page.fill("#pk-num", "777")
    page.keyboard.press("Enter")
    a = acts(m)
    check("a typed amount and Enter bets exactly that", a and a[-1] == {"act": "raise", "to": 777}, a)
    m = mark()
    page.keyboard.press("Backspace")
    check("standing up in the middle of a hand asks again first (the hand would be folded)", not [e for e in emits(m) if e[0] == "leave"]
          and "hand will be folded" in page.inner_text("#toasts"))
    seat("poker showdown")
    page.wait_for_timeout(300)
    check("the showdown: the board, the hands' names, the pot that was won", "Three of a kind, Queens" in page.inner_text("#game")
          and "Pot 1,350" in page.inner_text("#game") and "Straight, King high" in page.inner_text("#players-list"))
    if shots:
        page.screenshot(path=os.path.join(shots, "screen-poker.png"))
    # ---------------------------------------------------------------- a list the game's codec sent as {}
    st = json.loads(json.dumps(snaps["roulette betting"]["state"]))
    for s in st["seats"]:
        if not s.get("bets"):
            s["bets"] = {}
    st["history"] = {}
    seat("roulette betting")
    send("state", st)
    check("empty lists sent as {} (the Lua JSON codec) are read as empty lists", not [e for e in emits() if e[0] == "log" and "render" in e[1]["text"]])
    check("the screen threw nothing", not errors, errors[:3])
    browser.close()

fails = 0
for name, ok, detail in results:
    if not ok:
        fails += 1
    print("  %s  %s%s" % ("PASS" if ok else "FAIL", name, "" if ok or detail is None else "  -- " + str(detail)[:300]))
print("%d checks, %d failed" % (len(results), fails))
sys.exit(1 if fails else 0)
