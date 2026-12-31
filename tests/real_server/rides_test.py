"""Six players ride everything at once on a real Open77 server (README.md): real connections, every client script of
crystal_palace and open77_ncart in each one's stand-in game, the real server between them.

  P1, P2   fly up in one rocket (P2 joins P1's flight), stand up at the dock; P1 flies down again, P2 rides the palace's
           NCART onto another line, by the train elevator
  P3, P4   one train of the city's NCART, by /citycart (the palace hands it on to open77_ncart); P3 looks from every view,
           stands up and sits down again
  P5       in the city's train when open77_ncart is restarted; rides again afterwards
  P6       leaves the server in flight

usage: python3 rides_test.py [--frames] [P1,P3,...]      (--frames: the server's Open77 has framed placements, and the games')
About eight minutes. Its log: <REAL_SERVER_DIR>/rides-client.log (every game's), server.log (the server's).
"""
import json, math, os, sys, time
if "--frames" in sys.argv:
    os.environ["E2E_FRAMES"] = "1"
import e2e
from e2e import say

FRAMES = "--frames" in sys.argv
ONLY = next((a.split(",") for a in sys.argv[1:] if a.startswith("P")), None)
CAR = "ue_metro_train_01"                             # the car's interior, in the palace and in the city
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    say("  %s  %s%s", "PASS" if ok else "FAIL", name, "" if ok else "  -- " + str(detail)[:700])


def wait(s):
    t = time.time()
    while time.time() - t < s:
        yield


def until(cond, s):
    t = time.time()
    while not cond() and time.time() - t < s:
        yield


class Eye:
    """The eye in the car (the cabin) as drawn, frame by frame, while the picture is not veiled: how far it strays."""
    def __init__(self, vm, model):
        self.vm, self.model, self.n, self.off, self.first, self.none, self.skip = vm, model, 0, 0.0, None, 0, 0

    def look(self):
        E = self.vm.E
        if self.skip > 0:                                 # (r42.1: a view changed by a key shows two frames after it)
            self.skip -= 1
            self.first = None
            return
        if not E.view.eye or max(E.veil("#black"), E.veil("#white"), E.veil("#veil")) > .9:
            self.first = None
            return
        r = E.eyeIn(self.model, 60)
        if not r or r[0] is None:
            self.none += 1
            return
        if self.first is None:
            self.first = r
        self.n += 1
        self.off = max(self.off, math.dist(r, self.first))


def events(g, name, n=0):
    return [e[2][0] for e in g.events[n:] if e[1] == name and isinstance(e[2], list) and e[2] and isinstance(e[2][0], dict)]


def own(vm):
    """The player's own view again, their body seen, the picture clear."""
    E = vm.E
    return not E.view.held and E.puppet.visible and E.veil("#black") < .05 and E.veil("#white") < .05


def fly(g, what):
    """One flight, from /shuttle to standing up."""
    vm, n, tr = g.vms[0], len(g.events), len(g.travels)
    up = what == "up"
    g.command("shuttle")
    yield from until(lambda: events(g, "crystal_palace:rocket:ride", n), 6)
    e = events(g, "crystal_palace:rocket:ride", n)
    check("%s: /shuttle: the flight %s starts" % (g.name, what), bool(e) and e[0]["op"] == "start" and e[0]["dir"] == what, g.events[-1:])
    if not e:
        return
    T0, eye = e[0]["T0"], Eye(vm, "shuttle_cabin")
    say("%s: flight %s, seat %s, it leaves in %.1f s", g.name, e[0]["key"], e[0]["seat"], T0 - time.time())
    while time.time() < T0 + (91 if up else 78):
        eye.look()
        yield
    there = (-14985.5, 10439.7, 15416.5) if up else (-3831.6, 381.2, 150.0)
    check("%s: %s, the body with the ship" % (g.name, "docked at the Sky Port" if up else "down on NCX's mount"), math.dist(g.body[:3], there) < 30, g.body)
    check("%s: the eye in the cabin as drawn: %.1f mm at most over %d frames" % (g.name, eye.off * 1000, eye.n), eye.n > 1000 and eye.off < .02 and eye.none < 60, (eye.n, eye.off, eye.none))
    vm.E.press("E")
    yield from wait(6)
    out = (-14985.0, 10440.0, 15416.1) if up else (-3576.3, 383.4, 32.1)
    end = [x for x in events(g, "crystal_palace:rocket:ride", n) if x["op"] == "end"]
    check("%s: E: %s; the view their own" % (g.name, "stood up in the docked cabin" if up else "in NCX's terminal"),
          bool(end) and len(g.travels) == tr + 1 and math.dist(g.body[:3], out) < 12 and own(vm), (end, g.body, g.travels[tr:]))


def cart(g, vm, where, command, at, to, exit_, views=False):
    """A ride on NCART, from the hall to the stop."""
    g.setbody(*at)
    yield from wait(2)
    tr = len(g.travels)
    for _ in range(90):                                   # (in the palace a ride boards a train that stands there: a lap at most)
        n = len(g.events)
        g.command(command)
        yield from wait(1)
        if not [e for e in g.events[n:] if e[1].endswith("ncart:refused")]:
            break
        yield from wait(4)
    eye, t0 = Eye(vm, CAR), time.time()
    yield from until(lambda: vm.E.view.held, 400)
    began = time.time()
    say("%s: %s: in the train", g.name, where)
    keys = [(9, "V"), (13, "V"), (17, "V"), (21, "V"), (25, "G"), (33, "G")] if views else []
    while time.time() - t0 < 560:
        eye.look()
        while keys and time.time() - began > keys[0][0]:
            vm.E.press(keys.pop(0)[1])
            eye.first, eye.skip = None, 4
        if not vm.E.view.held and time.time() - began > 5 and len(g.travels) > tr and math.dist(g.body[:3], exit_) < 30:
            break
        yield
    yield from wait(5)
    check("%s: %s: set down at %s" % (g.name, where, to), math.dist(g.body[:3], exit_) < 30, (g.body, exit_, g.travels[tr:]))
    check("%s: %s: the eye in the car as drawn: %.1f mm at most over %d frames" % (g.name, where, eye.off * 1000, eye.n), eye.n > 400 and eye.off < .03, (eye.n, eye.off, eye.none))
    check("%s: %s: the view their own" % (g.name, where), own(vm))


NCX = (-3576.3, 383.4, 32.1, 90)


def p1(g, first=0):
    yield from wait(first)
    g.setbody(*NCX)
    yield from wait(1.5)
    yield from fly(g, "up")
    if g.name == "P1":
        yield from wait(16)                               # (a flight per player each 15 s)
        yield from fly(g, "down")
    else:
        st = g.vms[0].lua.eval('CrystalPalace.layout.ncart.stations')
        a, b = st["NC6"], st["NC15"]
        yield from cart(g, g.vms[0], "the palace's NCART, onto another line", "ncart " + b.name.lower(), (a.board.x, a.board.y, a.board.z, 0.0), b.name,
                        (b.arrive.x, b.arrive.y, b.arrive.z), views=True)


def city(g):
    st = g.vms[1].lua.eval("Ncart.data.stations")
    a, b = st["C10"], st["C14"]
    return "citycart " + b.name.lower(), (a.exit[1], a.exit[2], a.exit[3], 0.0), b.name, (b.exit[1], b.exit[2], b.exit[3])


def p3(g, first=0):
    yield from wait(first)
    yield from cart(g, g.vms[1], "the city's NCART", *city(g), views=g.name == "P3")


def p5(g):
    yield from wait(200)
    command, at, _, _ = city(g)
    vm = g.vms[1]
    g.setbody(*at)
    yield from wait(2)
    g.command(command)
    yield from until(lambda: vm.E.view.held, 200)
    check("%s: in the city's train" % g.name, vm.E.view.held)
    yield from wait(12)
    n, tr = e2e.server_size(), len(g.travels)
    e2e.console("restart open77_ncart")
    yield from wait(.5)
    for ev in ("onResourceStop", "onClientResourceStop"):
        vm.lua.eval("TriggerEvent")(ev, "open77_ncart")
    yield from wait(6)
    said = e2e.server_log(r"open77_ncart\] journey .*the resource stops during", n)
    check("%s: open77_ncart restarted under way: the rider freed and set down, the view their own" % g.name, bool(said) and len(g.travels) > tr and own(vm), (said[:1], g.body))
    g.vms[1] = e2e.Vm("open77_ncart")
    yield from wait(5)
    g.setbody(*at)
    yield from wait(2)
    n = len(g.events)
    g.command(command)
    yield from wait(4)
    check("%s: ... and rides again afterwards" % g.name, [e for e in events(g, "open77_ncart:journey", n) if e["op"] == "start"], g.events[-3:])


def p6(g):
    yield from wait(150)
    g.setbody(*NCX)
    yield from wait(1.5)
    g.command("shuttle")
    yield from wait(40)
    check("%s: in flight" % g.name, g.body[2] > 200, g.body)
    n = e2e.server_size()
    g.bots.send({"bot": g.i, "op": "leave"})
    yield from wait(8)
    check("%s: gone in flight: the server closes the ride" % g.name, e2e.server_log(r"rocket: ride .* dropped in flight", n))


def main():
    n0 = e2e.server_size()
    bots = e2e.Bots(6)
    games = [e2e.Game(bots, i, [e2e.Vm("crystal_palace"), e2e.Vm("open77_ncart")]) for i in range(6)]
    for g in games:
        for v in g.vms:
            check("%s: every client script of %s loads" % (g.name, v.name), not v.failed, v.failed)
    check("six players in the world of the real server", e2e.pump(games, 20, lambda: all(g.alive for g in games)), [(g.player, g.alive, g.closed) for g in games])
    e2e.pump(games, 4)
    P = dict(P1=lambda: p1(games[0]), P2=lambda: p1(games[1], 5), P3=lambda: p3(games[2]), P4=lambda: p3(games[3], 2), P5=lambda: p5(games[4]), P6=lambda: p6(games[5]))
    runs = {k: f() for k, f in P.items() if not ONLY or k in ONLY}

    def tick():
        for k in list(runs):
            try:
                next(runs[k])
            except StopIteration:
                say("%s: done", k)
                del runs[k]
        return not runs
    check("everything ridden", e2e.pump(games, 1000, tick), list(runs))
    for g in games:
        for v in g.vms:
            bad = [x for _, name, x in g.log if name == v.name and ("TASK ERROR" in x or "script error" in x)]
            check("%s: %s's client scripts: no error" % (g.name, v.name), not v.H.errors and not bad, (v.H.errors, bad[:3]))
    bad = e2e.server_log(r"script error|\[ERR\]|\[FTL\]|ERROR in", n0)
    check("the server: no script error", not bad, bad[:4])
    lost = e2e.server_log(r"lost the ride|lost its view|does not fly|from now on|body is .* m from|NOT set|could NOT", n0)
    check("the server: no body lost, nobody left behind", not lost, lost[:4])
    seen = e2e.server_log(r"seen by the other riders|is seen by everyone in seat|seated for everyone", n0)
    if FRAMES:
        check("the riders seen by the others in the rocket (again after the jump), in the palace's train and in the city's",
              all(any(k in x for x in seen) for k in ("seen by the other riders:", "seen by the other riders again", "seen by everyone in seat", "seated for everyone in")), seen[:6])
    bots.stop()
    with open(os.path.join(e2e.WORK, "rides-client.log"), "w") as f:
        for g in games:
            for a, n, x in g.log:
                f.write("%s %8.2f %s %s\n" % (g.name, a - e2e.T0, n, x))
    failed = sum(1 for _, ok in results if not ok)
    say("%d checks, %s", len(results), "ALL PASS" if not failed else "%d FAILED" % failed)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
