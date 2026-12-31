"""deploy_rehearsal (r29.1, r30, r42): the deploy kit's deploy.sh and rollback.sh run end to end, for real, against a stand-in
server.

r29's first Staging deploy put itself back: deploy.sh counted 764 doors in the kit's station list (r29's NCART stations
name their entrances' doors a second time) where the server counts 740. The checks before it ran each piece alone; this
runs the whole kit the way the Windows runner does on the server, as root, with only the machine stood in for:

  * a server folder: server.jsonc (resources.load), package-manifest.json, ArchiveXL, Open77.Server (it answers
    --check-config), the palace's earlier resources and 74 other resources, and server.log with the earlier run;
  * systemctl (deploy.sh's CP_SYSTEMCTL): `cat` gives a unit whose output goes to that server.log, `restart` appends a
    new run to it a moment later -- when the kit's crystal_palace is installed, the start lines r42 logged on a real
    Open77 server (tests/fixtures/deploy_r42_start.log: new_run); the earlier run, r29's as the real Staging server logged
    it (tests/fixtures/deploy_r29_staging_start.log, its name and address masked), otherwise (the put-back);
  * the server's status and resource-set queries (CP_QUERY_URL): a small HTTP server on 127.0.0.1.

r36: the table games' start line is the one the kit's own server scripts log (kit_games_line: in lupa, as the server
loads them) -- r36's first Staging deploy put itself back over it: the line carried forward from r29 said 260 tables, the
real server ran 1796 (the slot machines join the tables as the resource loads) and deploy.sh had counted the table list
alone; here it passed.

r42: until r41 the new run was r29's log with r30's to r37.6's lines edited in by hand. Now it is what a real server
logged: the kit deployed by its own deploy.sh onto Open77's server (main of 2026-12-12, in the cloud) with r41 on it, its
log from the restart on, the addresses masked, the lines of its other resources left out (this stand-in's 76 go in for
them) and the RP framework's state set to "started", as on the owner's servers. After a change of a start line that deploy.sh reads,
take a new one.

Cases: the kit as built goes in over r29 (exit 0, every package installed and listed, nothing put back); r42: with an
open77_ncart of the server's own in another folder (the kit's stays out); a server whose
doors differ from the kit's list is put back (the earlier resources and server.jsonc restored byte for byte, the opera
house's package taken out, the rollback's own checks passed); a package that does not start (r30: the opera house's)
is put back; a server with a player on it is left alone.

usage: python3 tests/deploy_rehearsal.py [cp-kit.tgz]     (default: dist/cp-kit.tgz, built by deploy/build-kit.sh)
"""
import hashlib
import http.server
import json
import atexit
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FIXTURE = os.path.join(HERE, "fixtures", "deploy_r29_staging_start.log")
FIXTURE42 = os.path.join(HERE, "fixtures", "deploy_r42_start.log")
# r37.3: with Open77's open77_interactions and open77_worldui (what the kit's VANTA//OS needs: running, sent to the games)
OTHERS = ["xb_res_%02d" % i for i in range(1, 74)] + ["open77_remote_camera", "open77_interactions", "open77_worldui"]
#                                                      76: 84 resources with the palace's 8
SYS_CLIENT = ["open77_interactions", "open77_worldui"]
# r30: the server runs r29 (NCART's and the Christmas set's packages with it); the kit adds the opera house's
PALACE_BEFORE = ["crystal_palace_world", "crystal_palace_casino", "crystal_palace_lights", "crystal_palace_skyport",
                 "crystal_palace_ncart", "crystal_palace_xmas", "crystal_palace", "crystal_palace_games"]
NEW_PKGS = ["crystal_palace_theater", "open77_ncart_city"]          # r42: the city's NCART stations' departure boards
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print("  %s  %s%s" % ("PASS" if ok else "FAIL", name, ("" if ok or not detail else "  -- " + str(detail)[:600])), flush=True)


class Stub(http.server.BaseHTTPRequestHandler):
    players = 0
    target = None
    drop = ()

    def do_GET(self):
        if self.path.startswith("/query/v1/status"):
            body = {"status": "online", "numplayers": Stub.players}
        elif self.path.startswith("/resources/v1/set"):
            # r37.3: Open77's world UI and its interactions run (client resources); the kit's VANTA//OS joins the set
            # once it is installed
            vos = Stub.target and os.path.isfile(os.path.join(Stub.target, "resources", "open77_vantaos", "open77.lua"))
            names = ["crystal_palace", "crystal_palace_games"] + OTHERS[:46] + [n for n in SYS_CLIENT if n not in Stub.drop]
            # r42: and so does open77_ncart (the kit's, or one the server had)
            ncc = Stub.target and any(os.path.isfile(os.path.join(Stub.target, "resources", d_, "open77.lua"))
                                      for d_ in ("open77_ncart", "transport/open77_ncart"))
            body = {"resources": [{"name": n} for n in names + (["open77_vantaos"] if vos else []) + (["open77_ncart"] if ncc else [])]}
        else:
            self.send_response(404)
            self.end_headers()
            return
        data = json.dumps(body).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *a):
        pass


def started_lines(names, t="2026-11-28 18:28:33.900"):
    return "\n".join("%s +00:00 [INF] [resource:%s] started generation=1" % (t, n) for n in names)


def r29_run(drop=()):
    return open(FIXTURE, encoding="utf-8").read().replace("@@OTHER_RESOURCES@@", started_lines([n for n in OTHERS if n not in drop]))


def kit_games_line(kit):
    """r36: crystal_palace_games' start line as the kit's own server scripts log it: its shared and server scripts in
    the order of the kit's open77.lua, in lupa on Lua 5.4 without os, io and load (as Open77 runs them), the platform
    stood in for by tests/games_server_test.lua's stand-ins; its thread run once."""
    try:
        from lupa.lua54 import LuaRuntime
    except ImportError:
        from lupa import LuaRuntime
    g = os.path.join(kit, "resources", "crystal_palace_games")
    man = open(os.path.join(g, "open77.lua")).read()
    shared = re.findall(r'^shared_script "([^"]+)"', man, re.M)
    server = re.findall(r'^server_script "([^"]+)"', man, re.M)
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.globals().py_json_decode = lambda text: lua.table_from(json.loads(text), recursive=True)
    lua.execute("json = { decode = function(text) return py_json_decode(text) end }")
    lua.execute(open(os.path.join(HERE, "harness.lua")).read())
    lua.execute("H_OS, H_IO, H_LOAD, H_DEBUG = os, io, load, debug")
    lua.execute("os, io, debug, package, dofile, loadfile, load, require = nil, nil, nil, nil, nil, nil, nil, nil")
    ld = lua.eval("function(s, n) local f, e = H_LOAD(s, n) if not f then error(e) end return f() end")
    for f in shared:
        ld(open(os.path.join(g, f)).read(), "@" + f)
    ld(open(os.path.join(HERE, "games_server_test.lua")).read(), "@games_server_test.lua")
    for f in server:
        ld(open(os.path.join(g, f)).read(), "@" + f)
    lua.eval("H.run")(1000)
    logs = lua.eval("H.logs")
    lines = [logs[i] for i in range(1, len(logs) + 1)]
    for line in lines:
        m = re.search(r"\[crystal_palace_games\] (crystal_palace_games [0-9.]+ \(tables .*)$", line)
        if m:
            return m.group(1)
    raise RuntimeError("the kit's crystal_palace_games logged no start line: %s" % lines[-5:])


def new_run(mutate=None, games_line=None, vos=True, drop=(), ncc=True):
    """What the server logs as it starts with the kit's palace: r42's own lines from a real server (FIXTURE42), the table
    games' line the kit's own code logs; without VANTA//OS where it was not installed, without the kit's open77_ncart where
    the server has its own."""
    text = open(FIXTURE42, encoding="utf-8").read()
    names = [n for n in OTHERS if n not in drop]
    text = text.replace("@@OTHER_RESOURCES@@", started_lines(names, t="2026-12-28 03:32:45.100"))
    # the owner's servers run the RP framework (a real server's word for it: "started")
    n0 = text.count("(missing; payments unknown; nothing sold while it is not running)")
    assert n0 == 2, n0
    text = text.replace("(missing; payments unknown; nothing sold while it is not running)",
                        "(started; payments unknown; nothing sold while it is not running)")
    lines = text.split("\n")
    if not vos:
        lines = [l for l in lines if "[resource:open77_vantaos]" not in l and "[crystal_palace] vantaos: " not in l]
        lines = [l.replace("open77_vantaos is discovered", "open77_vantaos is missing") for l in lines]
    if not ncc:                               # (a server with an open77_ncart of its own starts that one)
        lines = [l for l in lines if "[resource:open77_ncart_city]" not in l]
    text = "\n".join(lines)
    if games_line:
        text, n3 = re.subn(r"(\[crystal_palace_games\] )crystal_palace_games [0-9.]+ \(tables .*", lambda m_: m_.group(1) + games_line,
                           text)
        assert n3 == 1, n3
    for a, b in (mutate or []):
        assert a in text, a
        text = text.replace(a, b)
    return text


def old_run(drop=()):
    """What the earlier palace (r29) logged: the put-back's restart, and the run before the deploy."""
    return r29_run(drop) + "\n"


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def make_server(w, kit, drop=()):
    target = os.path.join(w, "opt", "open77-staging")
    res = os.path.join(target, "resources")
    os.makedirs(res)
    others = [n for n in OTHERS if n not in drop]
    for n in ["archivexl"] + others:
        os.makedirs(os.path.join(res, n))
        open(os.path.join(res, n, "open77.lua"), "w").write('resource "%s"\nversion "%s"\n' % (n, "1.28.0" if n == "archivexl" else "1.0.0"))
    # the palace's earlier resources: the kit's own, their versions stepped back (what is in them does not matter here)
    for n in PALACE_BEFORE:
        shutil.copytree(os.path.join(kit, "resources", n), os.path.join(res, n))
        m = os.path.join(res, n, "open77.lua")
        s = open(m).read()
        s = re.sub(r'^version "([0-9]+)\.([0-9]+)\.([0-9]+)"', lambda mm: 'version "%s.%s.%d"' % (
            mm.group(1), mm.group(2), max(0, int(mm.group(3)) - 1)) if n != "crystal_palace" else 'version "0.24.0"', s, flags=re.M)
        open(m, "w").write(s)
    server_jsonc = {
        "identity": {"name": "Open77 Staging"},
        "network": {"port": 11840, "maximumPlayers": 1024},
        "resources": {"download": {"enabled": True, "listenUrl": "http://0.0.0.0:11841"},
                      "load": ["archivexl"] + others + PALACE_BEFORE},
    }
    open(os.path.join(target, "server.jsonc"), "w").write("// the stand-in server's config\n" + json.dumps(server_jsonc, indent=2) + "\n")
    open(os.path.join(target, "package-manifest.json"), "w").write('{"version": "2.50.0+op77.258"}\n')
    srv = os.path.join(target, "Open77.Server")
    open(srv, "w").write('#!/bin/bash\nfor a in "$@"; do [ "$a" = --check-config ] && { echo "Configuration valid (no listeners '
                         'started, no files changed). Log level: info."; exit 0; }; done\necho "stand-in: not a server"; exit 2\n')
    os.chmod(srv, 0o755)
    open(os.path.join(target, "server.log"), "w").write(old_run(drop))
    return target


SYSTEMCTL = r'''#!/bin/bash
# the stand-in's systemctl: one unit, its output appended to the server folder's server.log
T="$FAKE_TARGET"
case "$1" in
  cat) printf '[Unit]\nDescription=stand-in\n[Service]\nWorkingDirectory=%s\nExecStart=%s/Open77.Server\nStandardOutput=append:%s/server.log\n' "$T" "$T" "$T" ;;
  show) echo 0 ;;
  is-active) exit 0 ;;
  restart|start)
    v="$(sed -n 's/^version "\(.*\)"/\1/p' "$T/resources/crystal_palace/open77.lua" | head -n 1)"
    echo "$(date -u +%FT%TZ) restart: crystal_palace $v installed" >> "$FAKE_W/systemctl.log"
    if [ "$v" = "$FAKE_NEW_VERSION" ]; then src="$FAKE_W/new_run.log"; else src="$FAKE_W/old_run.log"; fi
    ( sleep 1
      cat "$src" >> "$T/server.log"
      # the server names each world package it serves as a required mod (r24's check reads these lines)
      n=0
      for d in "$T"/resources/crystal_palace*/ "$T"/resources/open77_ncart_city/; do
        r="$(basename "$d")"; z="$(sed -n 's/^preload_mod "\(.*\)"$/\1/p' "$d/open77.lua" | head -n 1)"
        [ -n "$z" ] && [ -f "$d/$z" ] || continue
        n=$((n + 1))
        echo "2026-11-28 18:28:36.500 +00:00 [INF] Resource '$r' preloads '$z' as required mod '$r-assets' ($(stat -c %s "$d/$z") bytes, sha256=$(sha256sum "$d/$z" | cut -d' ' -f1))" >> "$T/server.log"
      done
      echo "2026-11-28 18:28:36.600 +00:00 [INF] Required mods: $n declared, served from the resource download listener" >> "$T/server.log"
    ) &
    ;;
  stop) ;;
  *) echo "stand-in systemctl: $*" >&2 ;;
esac
exit 0
'''


_TMPS = []      # r36: every rehearsal's stand-in server is removed at the end (130 MB each: a run left 1.3 GB in /tmp)
atexit.register(lambda: [shutil.rmtree(d_, ignore_errors=True) for d_ in _TMPS])


def rehearse(name, kit_tgz, mutate=None, players=0, drop=(), own=False):
    w = tempfile.mkdtemp(prefix="cp-rehearsal-")
    _TMPS.append(w)
    kit = os.path.join(w, "kit")
    os.makedirs(kit)
    with tarfile.open(kit_tgz) as t:
        t.extractall(kit, filter="data")
    target = make_server(w, kit, drop)
    if own:                                   # r42: the server has an open77_ncart of its own, in a folder of its own
        shutil.copytree(os.path.join(kit, "resources", "open77_ncart"), os.path.join(target, "resources", "transport", "open77_ncart"))
    vos = os.path.isfile(os.path.join(kit, "resources", "open77_vantaos", "open77.lua")) and "open77_worldui" not in drop
    open(os.path.join(w, "new_run.log"), "w").write(new_run(mutate, kit_games_line(kit), vos, drop, ncc=not own) + "\n")
    open(os.path.join(w, "old_run.log"), "w").write(old_run(drop))
    sc = os.path.join(w, "systemctl")
    open(sc, "w").write(SYSTEMCTL)
    os.chmod(sc, 0o755)
    before = {p: sha(os.path.join(target, p)) for p in ("server.jsonc", "resources/crystal_palace/open77.lua",
                                                         "resources/crystal_palace_world/open77.lua",
                                                         "resources/crystal_palace_ncart/open77.lua",
                                                         "resources/crystal_palace_xmas/open77.lua")}
    Stub.players = players
    Stub.target, Stub.drop = target, tuple(drop)
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Stub)
    th = threading.Thread(target=httpd.serve_forever, daemon=True)
    th.start()
    new_version = re.search(r'^version "(.*)"', open(os.path.join(kit, "resources", "crystal_palace", "open77.lua")).read(), re.M).group(1)
    env = dict(os.environ, CP_LOGDIR=os.path.join(w, "log"), CP_SYSTEMCTL=sc, CP_WAIT_SECONDS="25",
               CP_QUERY_URL="http://127.0.0.1:%d/query/v1/status" % httpd.server_address[1], CP_QUERY_WAIT_SECONDS="3",
               FAKE_TARGET=target, FAKE_W=w, FAKE_NEW_VERSION=new_version)
    r = subprocess.run(["bash", os.path.join(kit, "deploy.sh"), target, "open77-staging"], env=env,
                       capture_output=True, text=True, timeout=300)
    httpd.shutdown()
    out = r.stdout + r.stderr
    open(os.path.join(HERE, "deploy-rehearsal-%s.log" % name), "w").write(out)
    return r.returncode, out, target, before, w


def main():
    kit_tgz = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "dist", "cp-kit.tgz")
    if os.geteuid() != 0:
        print("== deploy rehearsal: needs root (deploy.sh refuses otherwise), skipped")
        return 0
    print("== deploy rehearsal (r29.1, r30): the kit's deploy.sh and rollback.sh, end to end against a stand-in server")
    print("   kit: %s (sha256 %s)" % (kit_tgz, sha(kit_tgz)[:16]))

    # 1. the kit as built goes in
    code, out, target, before, w = rehearse("good", kit_tgz)
    check("the kit deploys: deploy.sh exits 0", code == 0, out[-1500:])
    check("...nothing put back", "PUTTING IT BACK" not in out, re.findall(r"PUTTING IT BACK: .*", out))
    kit_v = re.search(r'^version "(.*)"', open(os.path.join(w, "kit", "resources", "crystal_palace", "open77.lua")).read(), re.M).group(1)
    have = re.search(r'^version "(.*)"', open(os.path.join(target, "resources", "crystal_palace", "open77.lua")).read(), re.M).group(1)
    check("...the kit's crystal_palace %s is installed" % kit_v, have == kit_v, have)
    load = open(os.path.join(target, "server.jsonc")).read()
    check("...the NCART, Christmas and (r30) opera house packages installed and in resources.load",
          all(os.path.isfile(os.path.join(target, "resources", r, "open77.lua")) and '"%s"' % r in load
              for r in ["crystal_palace_ncart", "crystal_palace_xmas"] + NEW_PKGS))
    _tv = re.search(r'^version "(.*)"', open(os.path.join(w, "kit", "resources", "crystal_palace_theater", "open77.lua")).read(), re.M)
    check("...the opera house's package (crystal_palace_theater %s) listed and seen starting" % (_tv and _tv.group(1)),
          "kit: crystal_palace_theater package" in out and "crystal_palace_theater: " in out
          and re.search(r"crystal_palace_theater: .*\[resource:crystal_palace_theater\] started", out),
          re.findall(r".*crystal_palace_theater.*", out)[:4])
    for want in ("doors: 730 door(s) on the station", "NCART", "players connected: 0", "check-config: exit 0 (valid)",
                 "resources started: 88 (before: 84)", "Required mods: 8 declared", "[crystal_palace] started 0.26.0: build r42,",
                 "[crystal_palace] city: 0.42.1: 19 stations, 6 lines", "[crystal_palace] ncart: 0.42.1: 4 lines, 24 stations",
                 "[crystal_palace] ncart: tracks: PL: A 1757.0 m, B 1794.7 m (6.0 m outside)"):
        check("...the deploy log has '%s'" % want, want in out)
    check("...every world package served is the kit's (no warning about a package)",
          "as a required mod: players may not get it" not in out and "serves another" not in out,
          re.findall(r"WARNING: .*package.*", out))
    check("...no warnings at all", "WARNING" not in out, re.findall(r"WARNING: .*", out))
    m = re.search(r"kit: crystal_palace [0-9.]+ \(([0-9]+) doors", out)
    check("...the kit's door count is the server's (730)", m and m.group(1) == "730", m and m.group(0))
    # r36: the table games -- the kit's count (its table list and its slot machines) is what the kit's own code runs
    g_ = os.path.join(w, "kit", "resources", "crystal_palace_games", "shared")
    rows_ = len(re.findall(r'(?m)^      id = "([GL][0-9]{3}|P[0-9]{2})",', open(os.path.join(g_, "tables.lua")).read()))
    slots_ = len(re.findall(r'(?m)^  \{ "S[0-9]+", ', open(os.path.join(g_, "slots_data.lua")).read()))
    gl_ = kit_games_line(os.path.join(w, "kit"))
    run_ = re.search(r"\): ([0-9]+) tables \(", gl_)
    check("...r36: the kit's own code runs %s tables, its table list's %d and %d slot machines" % (run_ and run_.group(1), rows_, slots_),
          run_ and int(run_.group(1)) == rows_ + slots_ and slots_ > 1000, gl_)
    check("...r36: deploy.sh counts them so (%d tables: %d in its table list and %d slot machines)" % (rows_ + slots_, rows_, slots_),
          "(%d tables: %d in its table list and %d slot machines;" % (rows_ + slots_, rows_, slots_) in out
          and "[crystal_palace_games] " + gl_ in out, re.findall(r".*kit: crystal_palace_games.*|tables    : .*", out))
    check("...r36: the spawn menu, the music and the opera's seats reported; the join spawn said to be off",
          all(k_ in out for k_ in ("the spawn menu (r36): every join is offered 21 places", "the palace's music (r36): 0.34.0 on:",
                                   "the opera's seats (r36): 8970 seats to sit in", "the join spawn is off (r36",
                                   "in game (r36): every player who joins is offered the spawn menu")),
          re.findall(r".*(?:spawn menu|music|opera|join spawn).*", out)[:8])
    check("...r37.5, r37.6: the DJ booth's screens with the shipped settings reported (live the TV rooms' way, the anchors "
          "riding the Sky Studio), the Sky Studio's start line (the control post inside; r37.6: its sector following it, its "
          "chairs, its door, solid), and what r37.1, r37.4, r37.5 and r37.6 brought said in game",
          "the DJ booth's screens (r37.5): live the TV rooms' way, riding the Sky Studio (0.33.0: 3 of 3 anchor(s)" in out and
          "the Sky Studio (r37.6): 0.38.0: the Sky Studio at -15001.0 10519.4" in out and
          "the control post inside at -14999.0 10520.4 15416.0" in out and
          "its sector STU follows it (its music, guard, DJ's panel and screens down in its pit too); 6 chairs, a glass door" in out and
          "in game (r37.4): the Sky Studio rises out of the Sky Deck's floor" in out and
          "in game (r37.5): the Sky Studio -- E at the control post inside" in out and
          "in game (r37.6): the Sky Studio -- everything works with it down in its pit as up on the deck" in out and
          "dj booth  : " in out and "in game (r37.1): the DJ booth's screens drawn the way the TV rooms draw" in out,
          re.findall(r".*(?:dj booth|DJ booth).*", out)[:4])
    vk_ = re.search(r'^version "(.*)"', open(os.path.join(w, "kit", "resources", "open77_vantaos", "open77.lua")).read(), re.M).group(1)
    check("...r37.3: VANTA//OS (open77_vantaos %s) installed and listed, its needs found running, its five consoles placed, "
          "it is sent to players' games" % vk_,
          os.path.isfile(os.path.join(target, "resources", "open77_vantaos", "open77.lua")) and '"open77_vantaos"' in load and
          "VANTA//OS (r37.3): open77_interactions is running (resources.load: listed) on this server" in out and
          "VANTA//OS (r37.3): open77_worldui is running (resources.load: listed) on this server" in out and
          re.search(r"vantaos   : \S+ \S+ \S+ \[INF\] \[resource:open77_vantaos\] started", out) and
          re.search(r"VANTA//OS \(r37\.3\): 5 of 5 consoles placed \(.*\).* -- 0\.41\.0: 5 consoles from the layout", out) and
          "open77_vantaos is sent to players' games (r37.3" in out,
          re.findall(r".*(?:VANTA|vantaos|consoles).*", out)[:8])
    check("...r37.3: the seats, the Food Hall, Orbital Air and the purchases (opx_infinity's WRITERS said) reported; what is "
          "new in game said",
          all(k_ in out for k_ in ("the palace's seats (r37.6, the Sky Studio's chairs): 0.36.0: 743 places to sit",
                                   "the Food Hall's vendors (r37.3): 0.39.0: 6 venues", "Orbital Air (r37.3): 0.42.1: the Orbital Air desk",
                                   "the palace's purchases (r37.3): purchases are paid from opx_infinity's accounts: Eddies (EDDIES) or Bank (BANK) (started;",
                                   "EXPORTS.WRITERS", "in game (r37.3): the Sky Studio")),
          re.findall(r".*\(r37\.3\).*", out)[:8])
    check("...r37.2: what is new in game said (mp3 and mp4 links, the base game's phone off, the staircases, walkways, monitors)",
          "in game (r37.2): the palace's music takes an mp3 or mp4 link too" in out and "the base game's phone off" in out,
          re.findall(r".*in game \(r37\.2\).*", out)[:2])

    nv_ = {n_: re.search(r'^version "(.*)"', open(os.path.join(w, "kit", "resources", n_, "open77.lua")).read(), re.M).group(1)
           for n_ in ("open77_ncart", "open77_ncart_city")}
    check("...r42: NCART in Night City (open77_ncart %s with its boards' package open77_ncart_city %s) installed and listed, "
          "started, its stations counted, sent to players' games; the palace's own city trains stand back" %
          (nv_["open77_ncart"], nv_["open77_ncart_city"]),
          all(os.path.isfile(os.path.join(target, "resources", n_, "open77.lua")) and '"%s"' % n_ in load for n_ in nv_) and
          load.index('"open77_ncart_city"') < load.index('"open77_ncart"') and
          "NCART in Night City (r42): %s: 19 stations, 6 lines" % nv_["open77_ncart"] in out and
          "this copy stands back (open77_ncart starts)" in out and
          "open77_ncart is sent to players' games (r42: NCART in Night City)" in out and
          re.search(r"open77_ncart_city: .*\[resource:open77_ncart_city\] started", out) is not None,
          re.findall(r".*(?:NCART in Night City|open77_ncart).*", out)[:8])
    check("...r42: the rocket ride reported (the ship's way, who flies it), and what r42 brought said in game",
          "the rocket ride (r42): 0.42.1: the ship's way 1.0.1: up 83 s, down 70 s" in out and "in game (r42): the rocket ride" in out and
          "in game (r42): the palace's NCART" in out and "in game (r42): Night City's NCART" in out, re.findall(r".*(?:rocket|r42).*", out)[:6])

    # r42: a server with an open77_ncart of its own in another folder: that one stays, the kit's copy stays out, all else goes in
    code, out, target, before, w = rehearse("ownncart", kit_tgz, own=True)
    load = open(os.path.join(target, "server.jsonc")).read()
    check("r42: a server with an open77_ncart of its own in another folder: the kit deploys (exit 0, nothing put back), its own "
          "copy and boards' package left out with a warning that says why",
          code == 0 and "PUTTING IT BACK" not in out and not os.path.exists(os.path.join(target, "resources", "open77_ncart")) and
          not os.path.exists(os.path.join(target, "resources", "open77_ncart_city")) and '"open77_ncart' not in load and
          "WARNING: NCART in Night City (r42) is not installed: the server has one of its own (resources/transport/open77_ncart/"
          "open77.lua)" in out and "resources started: 87 (before: 84)" in out,
          re.findall(r".*(?:NCART in Night City|PUTTING|resources started).*", out)[:6])

    # r37.3: a server without Open77's world UI: VANTA//OS stays out (a warning), the palace goes in
    code, out, target, before, w = rehearse("novos", kit_tgz, drop=("open77_worldui",))
    load = open(os.path.join(target, "server.jsonc")).read()
    check("r37.3: a server without open77_worldui: the kit deploys (exit 0, nothing put back), VANTA//OS left out with a "
          "warning that says why",
          code == 0 and "PUTTING IT BACK" not in out and not os.path.exists(os.path.join(target, "resources", "open77_vantaos"))
          and '"open77_vantaos"' not in load and "WARNING: VANTA//OS (r37.3) is not installed: open77_worldui, which it needs, "
          "is missing on this server" in out and "resources started: 86 (before: 83)" in out,
          re.findall(r".*(?:VANTA|vantaos|PUTTING|resources started).*", out)[:6])

    # 2. a server whose doors differ from the kit's list: put back
    code, out, target, before, w = rehearse("doors", kit_tgz, mutate=[("doors: 730 door(s) on the station (r42)",
                                                                       "doors: 729 door(s) on the station (r42)")])
    check("doors differing from the kit's list: deploy.sh fails", code != 0)
    check("...it puts the server back", "PUTTING IT BACK: crystal_palace runs 729 doors, the kit's station list has 730" in out,
          re.findall(r"PUTTING IT BACK: .*", out))
    check("...the put-back passes its own checks", "[rollback] done:" in out, out[-1200:])
    after = {p: sha(os.path.join(target, p)) for p in before}
    check("...server.jsonc and the earlier crystal_palace, world, NCART and Christmas packages are back byte for byte",
          after == before, [p for p in before if before[p] != after[p]])
    check("...the opera house's package, (r37.3) VANTA//OS and (r42) the city's NCART (new in the kit) taken out again",
          not any(os.path.exists(os.path.join(target, "resources", r)) for r in NEW_PKGS + ["open77_vantaos", "open77_ncart"])
          and '"open77_ncart' not in open(os.path.join(target, "server.jsonc")).read()
          and '"crystal_palace_theater"' not in open(os.path.join(target, "server.jsonc")).read()
          and '"open77_vantaos"' not in open(os.path.join(target, "server.jsonc")).read())

    # 3. a package that does not start: put back (r30: the opera house's, new in the kit)
    code, out, target, before, w = rehearse("theater", kit_tgz, mutate=[(
        "[resource:crystal_palace_theater] started generation=1", "[resource:crystal_palace_theater] failed: stand-in")])
    check("the opera house's package not starting: deploy.sh fails and puts the server back",
          code != 0 and "PUTTING IT BACK: crystal_palace_theater did not start" in out and "[rollback] done:" in out,
          re.findall(r"PUTTING IT BACK: .*", out))
    after = {p: sha(os.path.join(target, p)) for p in before}
    check("...r29 back as it was (server.jsonc, crystal_palace, the world, NCART, Christmas), the opera's package out",
          after == before and not os.path.exists(os.path.join(target, "resources", "crystal_palace_theater")),
          [p for p in before if before[p] != after[p]])

    # r33: NCART in Night City not starting (its start line missing): put back
    code, out, target, before, w = rehearse("city", kit_tgz, mutate=[("[crystal_palace] city: 0.42.1: 19 stations",
                                                                       "[crystal_palace] citx: 0.42.1: 19 stations")])
    check("r33: NCART in Night City not logging its start: deploy.sh fails and puts the server back",
          code != 0 and "PUTTING IT BACK: crystal_palace's NCART in Night City did not log its start line" in out and
          "[rollback] done:" in out, re.findall(r"PUTTING IT BACK: .*", out))
    code, out, target, before, w = rehearse("city19", kit_tgz, mutate=[("[crystal_palace] city: 0.42.1: 19 stations",
                                                                         "[crystal_palace] city: 0.42.1: 18 stations")])
    check("r33: ...or with another station count than the kit's data: put back",
          code != 0 and "PUTTING IT BACK: NCART in Night City runs 18 stations, the kit's data has 19" in out,
          re.findall(r"PUTTING IT BACK: .*", out))

    # r42: the city's NCART not starting, or with another network than the palace's data: put back
    code, out, target, before, w = rehearse("ncc", kit_tgz, mutate=[("[resource:open77_ncart] started generation=1",
                                                                      "[resource:open77_ncart] failed: stand-in")])
    after = {p: sha(os.path.join(target, p)) for p in before}
    check("r42: open77_ncart not starting: deploy.sh fails and puts the server back, both of the city's resources out again",
          code != 0 and "PUTTING IT BACK: open77_ncart did not start" in out and "[rollback] done:" in out and after == before and
          not any(os.path.exists(os.path.join(target, "resources", r)) for r in ("open77_ncart", "open77_ncart_city")),
          re.findall(r"PUTTING IT BACK: .*", out))
    code, out, target, before, w = rehearse("ncc18", kit_tgz, mutate=[("[open77_ncart] NCART 1.2.1: 19 stations",
                                                                        "[open77_ncart] NCART 1.2.1: 18 stations")])
    check("r42: ...or with another station count than the palace's own data: put back",
          code != 0 and "PUTTING IT BACK: open77_ncart runs 18 stations, the kit's data has 19" in out,
          re.findall(r"PUTTING IT BACK: .*", out))

    # r36: the table games running another count than the kit's (its table list and its slot machines): put back
    code, out, target, before, w = rehearse("games", kit_tgz, mutate=[("): %d tables (" % (rows_ + slots_),
                                                                        "): %d tables (" % (rows_ + slots_ - 1))])
    check("r36: the table games running another table count than the kit's: deploy.sh fails and puts the server back",
          code != 0 and "PUTTING IT BACK: crystal_palace_games runs %d tables, the kit has %d (%d in its table list and %d slot "
          "machines)" % (rows_ + slots_ - 1, rows_ + slots_, rows_, slots_) in out and "[rollback] done:" in out,
          re.findall(r"PUTTING IT BACK: .*", out))

    # 4. somebody on the server: left alone
    code, out, target, before, w = rehearse("players", kit_tgz, players=1)
    after = {p: sha(os.path.join(target, p)) for p in before}
    check("a player on the server: deploy.sh stops before anything changes",
          code != 0 and "players connected: 1 -- nothing changed" in out and after == before,
          re.findall(r"FAILED: .*", out))

    bad = sum(1 for _, ok in results if not ok)
    print("deploy rehearsal: %d checks, %d failed" % (len(results), bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
