"""crystal_palace (r37.3): the Food Hall's menu page (web/food.html) and Orbital Air's booking page (web/flights.html) in a
real browser (Chromium through Playwright), served the way Open77 serves a page under its default "strict" policy. The
Open77 bridge is a recorder: the game's messages are sent through it, the page's asks recorded. Each page must say hello,
draw what the game sends, ask (and only ask) with its buttons, close on Esc, and raise no error.

usage: r373_pages_test.py <crystal_palace resource dir> [--shots <dir>]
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


with sync_playwright() as pw:
    browser = pw.chromium.launch()
    # ------------------------------------------------------------------ the Food Hall's menu
    pg = browser.new_page(viewport={"width": 1920, "height": 1080})
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    serve(pg)
    pg.add_init_script(BRIDGE)
    pg.goto(ORIGIN + "/web/food.html")
    pg.wait_for_function("window.__ready === true")
    em = pg.evaluate("() => window.__emits.map(e => e[0])")
    check("food page: says hello and is ready (under the strict policy); hidden until a menu comes",
          "food:hello" in em and pg.is_hidden("#menu"), em)
    menu = {"venue": "ramen", "name": "Ramen Bar", "kind": "counter", "open": True, "staff": True, "balance": 120,
            "currency": "eddies", "maxStock": 999,
            "items": [{"id": "tonkotsu", "label": "Tonkotsu Ramen", "desc": "Pork bone broth, chashu, soft egg.", "price": 55, "stock": 12},
                      {"id": "gyoza", "label": "Gyoza", "desc": "Six pan-fried dumplings.", "price": 30, "stock": 2},
                      {"id": "edamame", "label": "Edamame", "desc": "Sea salt.", "price": 15, "stock": 0}]}
    pg.evaluate("([e, p]) => window.__send(e, p)", ["food:menu", menu])
    pg.wait_for_timeout(200)
    txt = pg.inner_text("#menu")
    check("food page: the menu drawn: the venue, OPEN, the balance, each dish with its price and stock (low, sold out)",
          pg.is_visible("#menu") and "Ramen Bar" in txt and "OPEN" in txt and "Balance: 120 eddies" in txt and
          "Tonkotsu Ramen" in txt and "12 left" in txt and "2 left" in txt and "Sold out" in txt, txt[:300])
    disabled = pg.evaluate("() => Array.from(document.querySelectorAll('button[data-buy]')).map(b => b.disabled)")
    check("food page: a sold-out dish cannot be bought", disabled == [False, False, True], disabled)
    if shots:
        pg.screenshot(path=os.path.join(shots, "food_menu.png"))
    pg.click("button[data-buy='tonkotsu']")
    pg.wait_for_timeout(100)
    last = pg.evaluate("() => window.__emits[window.__emits.length - 1]")
    check("food page: Buy asks the game (food:buy, the dish) and waits for the answer (the button off)",
          last == ["food:buy", {"item": "tonkotsu"}] and pg.evaluate("() => document.querySelector(\"button[data-buy='tonkotsu']\").disabled"),
          last)
    pg.evaluate("([e, p]) => window.__send(e, p)", ["food:result", {"ok": True, "text": "Tonkotsu Ramen -- enjoy!"}])
    pg.wait_for_timeout(100)
    check("food page: the server's answer shown", "Tonkotsu Ramen -- enjoy!" in pg.inner_text("#toast"))
    pg.click("button[data-tab='staff']")
    pg.wait_for_timeout(100)
    pg.click("button[data-add='gyoza'][data-n='10']")
    pg.fill("#price_tonkotsu", "60")
    pg.click("button[data-price='tonkotsu']")
    pg.click("#openToggle")
    pg.click("button[data-all='25']")
    pg.wait_for_timeout(100)
    staff = [e for e in pg.evaluate("() => window.__emits") if e[0] == "food:staff"]
    check("food page: the staff side asks: +10, a price, close the venue, stock up all +25",
          staff == [["food:staff", {"op": "add", "item": "gyoza", "n": 10}], ["food:staff", {"op": "price", "item": "tonkotsu", "price": 60}],
                    ["food:staff", {"op": "close"}], ["food:staff", {"op": "stockall", "n": 25}]], staff)
    if shots:
        pg.screenshot(path=os.path.join(shots, "food_staff.png"))
    menu["staff"] = False
    pg.evaluate("([e, p]) => window.__send(e, p)", ["food:menu", menu])
    pg.wait_for_timeout(100)
    check("food page: a guest's menu has no staff tab", pg.is_hidden("#staffTab") and pg.is_hidden("#staff"))
    # r39: pay with Eddies or Bank -- the server's menu with both accounts and their balances
    accounts = [{"id": "EDDIES", "label": "Eddies", "short": "eddies", "balance": 120},
                {"id": "BANK", "label": "Bank", "short": "bank", "balance": 4500}]
    menu2 = dict(menu, staff=False, accounts=accounts, pay="EDDIES", payments="admitted")
    pg.evaluate("([e, p]) => window.__send(e, p)", ["food:menu", menu2])
    pg.wait_for_timeout(150)
    pt = pg.inner_text("#pay") if pg.is_visible("#pay") else ""
    sel = pg.evaluate("() => Array.from(document.querySelectorAll('#pay .payopt.sel')).map(b => b.getAttribute('data-pay'))")
    check("r39 food page: Pay with Eddies (120) or Bank (4,500): both shown, Eddies chosen (the server's), no plain balance line",
          "PAY WITH" in pt.upper() and "Eddies".upper() in pt.upper() and "120" in pt and "4,500" in pt and sel == ["EDDIES"] and
          pg.inner_text("#balance").strip() == "" and pg.is_hidden("#payNote"), (pt, sel))
    pg.click("button[data-pay='BANK']")
    pg.wait_for_timeout(100)
    sel = pg.evaluate("() => Array.from(document.querySelectorAll('#pay .payopt.sel')).map(b => b.getAttribute('data-pay'))")
    check("r39 food page: a click on Bank chooses it (and only asks nothing of the game)", sel == ["BANK"] and
          pg.evaluate("() => document.querySelector(\"#pay [data-pay='BANK']\").getAttribute('aria-checked')") == "true", sel)
    if shots:
        pg.screenshot(path=os.path.join(shots, "food_pay_bank.png"))
    pg.click("button[data-buy='gyoza']")
    pg.wait_for_timeout(100)
    last = pg.evaluate("() => window.__emits[window.__emits.length - 1]")
    check("r39 food page: Buy asks the game for the dish AND the account chosen (food:buy, gyoza, BANK)",
          last == ["food:buy", {"item": "gyoza", "pay": "BANK"}], last)
    pg.evaluate("([e, p]) => window.__send(e, p)", ["food:menu", menu2])
    pg.wait_for_timeout(100)
    sel = pg.evaluate("() => Array.from(document.querySelectorAll('#pay .payopt.sel')).map(b => b.getAttribute('data-pay'))")
    check("r39 food page: the menu again (after the sale): the player's choice kept", sel == ["BANK"], sel)
    pg.evaluate("([e, p]) => window.__send(e, p)", ["food:menu", dict(menu2, payments="refused")])
    pg.wait_for_timeout(100)
    check("r39 food page: payments not switched on by the server: the menu says so",
          pg.is_visible("#payNote") and "not switched on" in pg.inner_text("#payNote"))
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(100)
    check("food page: Esc closes it and tells the game", pg.is_hidden("#menu") and
          pg.evaluate("() => window.__emits[window.__emits.length - 1][0]") == "food:close")
    check("food page: no errors", not errors, errors[:3])

    # ------------------------------------------------------------------ Orbital Air
    fp = browser.new_page(viewport={"width": 1920, "height": 1080})
    ferr = []
    fp.on("pageerror", lambda e: ferr.append(str(e)))
    fp.on("console", lambda m: ferr.append(m.text) if m.type == "error" else None)
    serve(fp)
    fp.add_init_script(BRIDGE)
    fp.goto(ORIGIN + "/web/flights.html")
    fp.wait_for_function("window.__ready === true")
    check("flights page: says hello and is ready; hidden until the menu comes",
          "flights:hello" in fp.evaluate("() => window.__emits.map(e => e[0])") and fp.is_hidden("#panel"))
    fm = {"desk": "Orbital Air", "currency": "eddies", "balance": 900, "wait": 0,
          "classes": [{"id": "economy", "label": "Economy", "price": 250, "perks": "A seat aboard CP-7, the next departure."},
                      {"id": "business", "label": "Business", "price": 750, "perks": "Priority boarding."},
                      {"id": "first", "label": "First Class", "price": 2000, "perks": "Board first."}]}
    fp.evaluate("([e, p]) => window.__send(e, p)", ["flights:menu", fm])
    fp.wait_for_timeout(200)
    t = fp.inner_text("#panel")
    check("flights page: the classes and prices, the balance, the route", "Economy" in t and "2,000" in t and "Balance: 900 eddies" in t
          and "CRYSTAL PALACE" in t, t[:300])
    if shots:
        fp.screenshot(path=os.path.join(shots, "flights_menu.png"))
    fp.click("button[data-book='economy']")
    fp.wait_for_timeout(100)
    check("flights page: Pay & scan hand asks the game for the class; every button off meanwhile",
          fp.evaluate("() => window.__emits[window.__emits.length - 1]") == ["flights:book", {"class": "economy"}] and
          fp.evaluate("() => Array.from(document.querySelectorAll('button[data-book]')).every(b => b.disabled)"))
    fp.evaluate("([e, p]) => window.__send(e, p)", ["flights:scan", {"ms": 1500, "class": "Economy", "n": 5}])
    fp.wait_for_timeout(600)
    check("flights page: the hand scan: the scanner (the hand, the sweeping line), SCANNING", fp.is_visible("#scan") and
          "SCANNING" in fp.inner_text("#scanText"))
    if shots:
        fp.screenshot(path=os.path.join(shots, "flights_scan.png"))
    fp.keyboard.press("Escape")
    fp.wait_for_timeout(1300)
    check("flights page: Esc does nothing during the scan; then IDENTITY CONFIRMED", fp.is_visible("#panel") and
          "IDENTITY CONFIRMED" in fp.inner_text("#scanText"), fp.inner_text("#scanText"))
    fp.evaluate("([e, p]) => window.__send(e, p)", ["flights:hide", {}])
    fp.wait_for_timeout(100)
    check("flights page: hidden for the launch", fp.is_hidden("#panel"))
    # r39: pay with Eddies or Bank -- the server remembers Bank; the player picks Eddies and books Business
    fm2 = dict(fm, accounts=[{"id": "EDDIES", "label": "Eddies", "short": "eddies", "balance": 900},
                             {"id": "BANK", "label": "Bank", "short": "bank", "balance": 12000}], pay="BANK", payments="admitted")
    fp.evaluate("([e, p]) => window.__send(e, p)", ["flights:menu", fm2])
    fp.wait_for_timeout(150)
    ft = fp.inner_text("#pay") if fp.is_visible("#pay") else ""
    sel = fp.evaluate("() => Array.from(document.querySelectorAll('#pay .payopt.sel')).map(b => b.getAttribute('data-pay'))")
    check("r39 flights page: Pay with Eddies (900) or Bank (12,000), Bank chosen (the server's)",
          "900" in ft and "12,000" in ft and sel == ["BANK"] and fp.inner_text("#balance").strip() == "", (ft, sel))
    if shots:
        fp.screenshot(path=os.path.join(shots, "flights_pay.png"))
    fp.click("button[data-pay='EDDIES']")
    fp.click("button[data-book='business']")
    fp.wait_for_timeout(100)
    check("r39 flights page: Pay & scan hand asks for the class AND the account chosen (business, EDDIES)",
          fp.evaluate("() => window.__emits[window.__emits.length - 1]") == ["flights:book", {"class": "business", "pay": "EDDIES"}],
          fp.evaluate("() => window.__emits[window.__emits.length - 1]"))
    fp.evaluate("([e, p]) => window.__send(e, p)", ["flights:hide", {}])
    fp.wait_for_timeout(100)
    fm["wait"] = 22
    fp.evaluate("([e, p]) => window.__send(e, p)", ["flights:menu", fm])
    fp.wait_for_timeout(100)
    check("flights page: within the cooldown: the wait said, no booking possible",
          "boards in 22 s" in fp.inner_text("#wait") and fp.evaluate("() => Array.from(document.querySelectorAll('button[data-book]')).every(b => b.disabled)"))
    check("flights page: no errors", not ferr, ferr[:3])
    browser.close()

fails = 0
for name, ok, detail in results:
    print("  %s  %s%s" % ("PASS" if ok else "FAIL", name, "" if ok or detail is None else "  -- " + str(detail)[:300]))
    fails += 0 if ok else 1
sys.exit(1 if fails else 0)
