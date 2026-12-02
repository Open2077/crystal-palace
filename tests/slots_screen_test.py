"""crystal_palace_games (r36): the slot machines' screen (web/slots.js in web/index.html) in a real browser (Chromium
through Playwright), fed the views the server sends a player at a machine -- built here with the games' own rules
(shared/slots.lua, run in Lua): the game, its strips, lines and paytable, and spins evaluated by the same code. Every
key and click must ask the server the right thing (the Open77 bridge is a recorder), the reels must land on what the
server stopped them at, the wins light up, the chips count only once the reels stop, free spins play themselves, and
nothing may throw.

usage: slots_screen_test.py <resource dir> <tests dir> [--shots <dir>]
"""
import json
import os
import sys

from lupa import LuaRuntime
from playwright.sync_api import sync_playwright

res, here = sys.argv[1], sys.argv[2]
shots = sys.argv[sys.argv.index("--shots") + 1] if "--shots" in sys.argv else None
web = os.path.join(os.path.abspath(res), "web")
results = []


def check(name, cond, detail=None):
    results.append((name, bool(cond), detail))


lua = LuaRuntime(unpack_returned_tuples=True)
lua.execute(open(os.path.join(res, "shared", "slots.lua")).read())
SL = lua.globals().CasinoSlots


def py(v):
    """A Lua value as JSON-able Python (a table with keys 1..n a list, as the game's codec sends it)."""
    if lua.eval("type")(v) != "table":
        return v
    keys = list(v.keys())
    if keys and all(isinstance(k, int) for k in keys) and sorted(keys) == list(range(1, len(keys) + 1)):
        return [py(v[k]) for k in range(1, len(keys) + 1)]
    return {str(k): py(v[k]) for k in keys}


def theme_view(tid):
    G = SL.THEMES[tid]
    syms = {}
    for k in G.symbols.keys():
        d = G.symbols[k]
        syms[k] = {"name": d.name, "wild": d.wild, "scatter": d.scatter, "jackpot": d.jackpot, "blank": d.blank}
    sc = G.scatter
    return {"id": G.id, "name": G.name, "tagline": G.tagline, "reels": G.reels, "rows": G.rows, "lines": py(G.lines),
            "strips": py(G.strips), "symbols": syms, "paytable": py(SL.paytable(G)), "color": G.color, "accent": G.accent,
            "scatter": {"sym": sc.sym, "pays": py(sc.pays), "free": py(sc.free), "mult": sc.mult} if sc else None,
            "jackpot": {"sym": G.jackpot.sym} if G.jackpot else None, "rtp": G.rtp}


def first_stop(tid, r, sym, row):
    G = SL.THEMES[tid]
    st = py(G.strips)[r - 1]
    n = len(st)
    for i in range(1, n + 1):
        if st[(i + row - 2) % n] == sym:
            return i
    raise ValueError((tid, r, sym, row))


def spin_view(tid, stops, bet, sid, free=False, mult=1, free_left=0, jackpot=None):
    G = SL.THEMES[tid]
    t = lua.table_from(stops)
    res_ = SL.evaluate(G, t)
    win = SL.payOf(G, res_, bet, mult)
    if jackpot:
        win += jackpot
    sc = res_.scatter
    feature = sc.free if (sc is not None and sc.free and sc.free > 0) else None
    last = {"id": sid, "stops": stops, "grid": py(res_.grid), "wins": py(res_.wins), "win": win, "bet": bet, "free": free,
            "mult": mult, "scatter": py(sc) if sc is not None else None, "feature": feature,
            "freeLeft": free_left + (feature or 0)}
    if jackpot:
        last["jackpot"] = jackpot
        last["jackpotAt"] = py(res_.jackpot)
    return last


def state(tid, chips, last=None, bet=10, free=None, jackpot=None, busy=0):
    return {"id": "S100", "game": "slots", "room": "Slots", "tier": "std", "limits": [10, 2000], "seq": 1, "phase": "idle",
            "seats": [{"n": 1, "name": "Vee", "me": True}], "you": {"chips": chips, "seat": 1},
            "slots": {"theme": theme_view(tid), "bets": [10, 20, 50, 100, 200, 500, 1000, 2000], "bet": bet, "last": last,
                      "free": free, "busyMs": busy, "spinMs": 2400, "featureMs": 4200, "jackpot": jackpot}}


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
    check("the screen loads web/slots.js (window.CPSlots)", page.evaluate("() => !!window.CPSlots"))

    def send(ev, payload, wait=120):
        page.evaluate("([e, p]) => window.__send(e, p)", [ev, payload])
        page.wait_for_timeout(wait)

    def mark():
        return len(page.evaluate("() => window.__emits"))

    def acts(since):
        return [e[1] for e in page.evaluate("() => window.__emits")[since:] if e[0] == "act"]

    def seat(tid, title, chips):
        send("left", {"why": "next"})
        send("seated", {"table": "S100", "seat": 1, "game": "slots", "title": title, "room": "Slots", "tier": "std",
                        "limits": [10, 2000], "limitsText": "stakes 10 - 2,000", "seats": 1, "chips": chips, "camera": "seat"})

    # ---------------------------------------------------------------- the prompt
    send("hint", {"show": True, "kind": "seat", "key": "E", "game": "slots", "title": "CRYSTAL FORTUNE", "room": "Slots",
                  "limits": "stakes 10 - 2,000", "chips": 5000})
    hint = page.inner_text("#hint").lower()
    check("the prompt: Play - CRYSTAL FORTUNE, its stakes", "play - crystal fortune" in hint and "stakes 10 - 2,000" in hint, hint)

    # ---------------------------------------------------------------- CRYSTAL FORTUNE: the machine
    seat("crystal", "CRYSTAL FORTUNE", 5000)
    send("state", state("crystal", 5000))
    cells = page.evaluate("() => [...document.querySelectorAll('#sl-reels .sl-reel')].map(r => r.querySelectorAll('.sl-cell svg').length)")
    check("five reels of three symbols, each drawn (SVG)", cells == [3, 3, 3, 3, 3], cells)
    check("the machine's screen replaces the chips rack and the players' list", page.evaluate(
        "() => document.body.classList.contains('game-slots') && getComputedStyle(document.getElementById('rack')).display === 'none' && getComputedStyle(document.getElementById('players')).display === 'none'"))
    check("the top bar names the game; the stake shows 10", page.inner_text("#tb-game") == "CRYSTAL FORTUNE" and page.inner_text("#sl-stake") == "10",
          (page.inner_text("#tb-game"), page.inner_text("#sl-stake")))
    if shots:
        page.screenshot(path=os.path.join(shots, "slots-crystal-idle.png"))
    m = mark()
    page.keyboard.press("ArrowUp")
    page.keyboard.press("ArrowUp")
    page.wait_for_timeout(100)
    a = acts(m)
    check("Up raises the stake: asks bet 20 then 50", [x.get("amount") for x in a if x.get("act") == "bet"] == [20, 50], a)
    m = mark()
    page.keyboard.press("Space")
    page.wait_for_timeout(100)
    check("Space asks the server to spin (and only that)", [x.get("act") for x in acts(m)] == ["spin"], acts(m))
    # the server's answer: three palaces on the bottom line (a star follows the palace on the first reels' strips: in
    # the bottom row nothing below it shows)
    stops = [first_stop("crystal", r, "PL", 3) for r in (1, 2, 3)] + [1, 1]
    last = spin_view("crystal", stops, 50, 1)
    check("(the spin pays lines, no feature)", not last["feature"] and last["win"] > 0, (last["feature"], last["win"]))
    send("state", state("crystal", 5000 - 50 + last["win"], last=last, bet=50, busy=2400), wait=200)
    check("while the reels turn the chips show the stake taken, not yet the win", page.inner_text("#w-chips") == "{:,}".format(4950),
          page.inner_text("#w-chips"))
    m = mark()
    page.keyboard.press("Space")
    page.wait_for_timeout(100)
    check("Space while the reels turn asks nothing", acts(m) == [], acts(m))
    page.wait_for_timeout(2700)
    shown = page.evaluate("() => [...document.querySelectorAll('#sl-reels .sl-reel')].map(r => [...r.querySelectorAll('.sl-cell')].map(c => c.dataset.s))")
    check("the reels land exactly where the server stopped them", shown == [[last["grid"][r][k] for k in range(3)] for r in range(5)],
          (shown, last["grid"]))
    nwins = len([w for w in last["wins"] if not w.get("jackpot")])
    lines_drawn = page.evaluate("() => document.querySelectorAll('#sl-lines polyline').length")
    lit = page.evaluate("() => document.querySelectorAll('.sl-cell.win').length")
    check("every winning line is drawn and its symbols light up (%d lines)" % nwins, lines_drawn == nwins and lit >= 3, (lines_drawn, lit))
    page.wait_for_timeout(1700)
    check("the win counts up to what the server paid; then the chips show it", page.inner_text("#sl-win") == "WIN {:,}".format(last["win"])
          and page.inner_text("#w-chips") == "{:,}".format(5000 - 50 + last["win"]), (page.inner_text("#sl-win"), page.inner_text("#w-chips")))
    if shots:
        page.screenshot(path=os.path.join(shots, "slots-crystal-win.png"))
    # the paytable
    page.keyboard.press("p")
    page.wait_for_timeout(100)
    rows = page.evaluate("() => document.querySelectorAll('#sl-pay tr').length")
    check("P shows the paytable (every paying symbol, the scatter's free spins)", page.is_visible("#sl-pay") and rows == 8 and
          "free spins" in page.inner_text("#sl-pay"), rows)
    if shots:
        page.screenshot(path=os.path.join(shots, "slots-crystal-paytable.png"))
    page.keyboard.press("p")

    # ---------------------------------------------------------------- free spins play themselves
    stops = [first_stop("crystal", 1, "SC", 1), first_stop("crystal", 2, "SC", 2), first_stop("crystal", 3, "SC", 3), 1, 1]
    last = spin_view("crystal", stops, 50, 2)
    check("(three stars win 8 free spins)", last["feature"] == 8, last["feature"])
    m = mark()
    send("state", state("crystal", 6000, last=last, bet=50, free={"left": 8, "mult": 2, "won": 0, "bet": 50}, busy=4200), wait=100)
    page.wait_for_timeout(4400)
    check("the feature is announced (FREE SPINS)", "FREE SPINS" in page.inner_text("#sl-big"), page.inner_text("#sl-big"))
    if shots:
        page.screenshot(path=os.path.join(shots, "slots-crystal-free.png"))
    page.wait_for_timeout(2600)
    check("the first free spin is asked by itself", "spin" in [x.get("act") for x in acts(m)], acts(m))
    check("the screen counts the free spins left", "FREE SPINS: 8 LEFT" in page.inner_text("#sl-free"), page.inner_text("#sl-free"))

    # ---------------------------------------------------------------- auto-spin
    seat("neon", "NEON SEVENS", 3000)
    send("state", state("neon", 3000))
    m = mark()
    page.keyboard.press("a")
    page.wait_for_timeout(150)
    check("A starts auto-spin: a spin is asked at once", [x.get("act") for x in acts(m)] == ["spin"], acts(m))
    blank = [first_stop("neon", r, "XX", 2) for r in (1, 2, 3)]
    lastN = spin_view("neon", blank, 10, 1)
    m = mark()
    send("state", state("neon", 2990 - 0 + lastN["win"], last=lastN, bet=10, busy=2400), wait=100)
    page.wait_for_timeout(2400 + 900)
    check("... and the next one once the reels stop (auto goes on)", "spin" in [x.get("act") for x in acts(m)], acts(m))
    page.keyboard.press("a")
    check("A again stops it", "on" not in (page.get_attribute("#sl-auto", "class") or ""))
    if shots:
        page.screenshot(path=os.path.join(shots, "slots-neon.png"))

    # ---------------------------------------------------------------- the jackpot
    seat("jackpot", "NIGHT CITY JACKPOT", 9000)
    send("state", state("jackpot", 9000, jackpot=31415))
    check("NIGHT CITY JACKPOT shows its pool", "31,415" in page.inner_text("#sl-jp"), page.inner_text("#sl-jp"))
    stops = [first_stop("jackpot", r, "JP", 1 + (r % 3)) for r in range(1, 6)]
    lastJ = spin_view("jackpot", stops, 100, 1, jackpot=31415)
    send("state", state("jackpot", 9000 - 100 + lastJ["win"], last=lastJ, bet=100, jackpot=25000, busy=4200), wait=100)
    page.wait_for_timeout(4600)
    check("a jackpot: JACKPOT! with the pool won, the jackpot symbols lit", "JACKPOT!" in page.inner_text("#sl-big") and
          "31,415" in page.inner_text("#sl-big") and page.evaluate("() => document.querySelectorAll('.sl-cell.win').length") >= 5,
          page.inner_text("#sl-big"))
    if shots:
        page.screenshot(path=os.path.join(shots, "slots-jackpot.png"))
    # every symbol of every game is drawn (no unknown glyph falls back to its code)
    missing = page.evaluate("""() => { const out = []; for (const s of %s) { const h = window.CPSlots.svg(s); if (h.indexOf('<text') >= 0 && h.indexOf('>' + s + '<') >= 0) out.push(s); } return out; }"""
                            % json.dumps(sorted({k for tid in ("neon", "crystal", "combat", "jackpot") for k in theme_view(tid)["symbols"]})))
    check("every symbol of the four games has its drawing", missing == [], missing)
    send("left", {"why": "done"})
    check("standing up leaves the machine (the screen hidden, the page clean)", not page.evaluate("() => document.body.classList.contains('game-slots')"))
    check("no script errors", not errors, errors[:5])
    browser.close()

fails = 0
for name, ok_, detail in results:
    if not ok_:
        fails += 1
    print("  %s  %s%s" % ("PASS" if ok_ else "FAIL", name, "" if ok_ or detail is None else "  -- " + str(detail)[:300]))
print("%d checks, %d failed" % (len(results), fails))
sys.exit(1 if fails else 0)
