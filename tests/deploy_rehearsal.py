"""deploy_rehearsal (r29.1, r30): the deploy kit's deploy.sh and rollback.sh run end to end, for real, against a stand-in
server.

r29's first Staging deploy put itself back: deploy.sh counted 764 doors in the kit's station list (r29's NCART stations
name their entrances' doors a second time) where the server counts 740. The checks before it ran each piece alone; this
runs the whole kit the way the Windows runner does on the server, as root, with only the machine stood in for:

  * a server folder: server.jsonc (resources.load), package-manifest.json, ArchiveXL, Open77.Server (it answers
    --check-config), the palace's earlier resources and 74 other resources, and server.log with the earlier run;
  * systemctl (deploy.sh's CP_SYSTEMCTL): `cat` gives a unit whose output goes to that server.log, `restart` appends a
    new run to it a moment later -- when the kit's crystal_palace is installed, the start lines r29 logged on the real
    Staging server (tests/fixtures/deploy_r29_staging_start.log, its name and address masked) carried forward to r30 (its
    version, build and sectors, NCART's ride in the train, the opera house's package started: new_run); the earlier
    run, r29's as it was, otherwise (the put-back);
  * the server's status and resource-set queries (CP_QUERY_URL): a small HTTP server on 127.0.0.1.

Cases: the kit as built goes in over r29 (exit 0, every package installed and listed, nothing put back); a server whose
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
OTHERS = ["xb_res_%02d" % i for i in range(1, 74)] + ["open77_remote_camera"]          # 74: 82 resources with the palace's 8
# r30: the server runs r29 (NCART's and the Christmas set's packages with it); the kit adds the opera house's
PALACE_BEFORE = ["crystal_palace_world", "crystal_palace_casino", "crystal_palace_lights", "crystal_palace_skyport",
                 "crystal_palace_ncart", "crystal_palace_xmas", "crystal_palace", "crystal_palace_games"]
NEW_PKGS = ["crystal_palace_theater"]
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print("  %s  %s%s" % ("PASS" if ok else "FAIL", name, ("" if ok or not detail else "  -- " + str(detail)[:600])), flush=True)


class Stub(http.server.BaseHTTPRequestHandler):
    players = 0

    def do_GET(self):
        if self.path.startswith("/query/v1/status"):
            body = {"status": "online", "numplayers": Stub.players}
        elif self.path.startswith("/resources/v1/set"):
            body = {"resources": [{"name": n} for n in ["crystal_palace", "crystal_palace_games"] + OTHERS[:46]]}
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


def r29_run():
    return open(FIXTURE, encoding="utf-8").read().replace("@@OTHER_RESOURCES@@", started_lines(OTHERS))


# r30's start lines where they differ from r29's (as the r30 server logs them in tests/run_tests.py's runs)
R30_NCART = ("rides x0.50 between 20 and 110 s;", "rides in the train (the body moved every 2000 ms) (in the car x0.50 "
             "between 20 and 110 s);")


# r33: NCART in Night City's start line (as server/citycart.lua logs it in tests/run_tests.py's runs)
R33_CITY = ("2026-11-28 18:28:33.976 +00:00 [INF] [resource:crystal_palace] started generation=1",
            "2026-11-28 18:28:33.973 +00:00 [INF] [resource:crystal_palace] "
            "[crystal_palace] city: 0.27.0: 19 stations, 6 lines: CL City Loop (loop, 9.8 km, 11 stops, every 930 s); WL Watson Line (shuttle, 5.1 km, 6 stops, every 930 s); SL Santo Domingo Line (shuttle, 9.7 km, 6 stops, every 930 s); PL Pacifica Line (shuttle, 1.4 km, 2 stops, every 145 s); AL Arasaka Line (shuttle, 0.9 km, 2 stops, every 120 s); KL Kabuki Line (shuttle, 1.2 km, 2 stops, every 134 s); the trains on the server's wall clock; seats 56 a train; the body moved by the rider's game" "\n"
            "2026-11-28 18:28:33.976 +00:00 [INF] [resource:crystal_palace] started generation=1")


# r32: the palace NCART's two tracks, logged right after its start line (as server/ncart.lua logs it in tests/run_tests.py's runs)
R32_TRACKS = ("RS 15186.0, PH 14912.0)",
              "RS 15186.0, PH 14912.0)\n"
              "2026-11-28 18:28:33.970 +00:00 [INF] [resource:crystal_palace] [crystal_palace] ncart: tracks: PL: A 1756.8 m,"
              " B 1794.5 m (6.0 m outside), a lap 307.0 s, B stands 19.66 s a stop; RL: A 2606.2 m, B 2568.5 m (6.0 m inside)"
              ", a lap 387.0 s, B stands 20.27 s a stop; RS: A 2606.3 m, B 2568.6 m (6.0 m inside), a lap 348.2 s, B stands 2"
              "0.33 s a stop; PH: A 1536.7 m, B 1574.4 m (6.0 m outside), a lap 259.8 s, B stands 19.61 s a stop; a train on "
              "each track, B's half a lap after A's; to another line: the near track's (A) train")


def new_run(mutate=None):
    """What the kit's crystal_palace logs as it starts: r29's start lines carried forward to r30 (r33: with NCART in
    Night City's)."""
    text = r29_run()
    for a, b in (R32_TRACKS, ("0.24.0", "0.25.1"), ("build r29", "build r30"), (", 167 sectors,", ", 169 sectors,"), R30_NCART,
                 R33_CITY,
                 ("doors: 740 door(s) on the station", "doors: 730 door(s) on the station"),   # r36: NCART's entrances lifts
                 #                                       (-22 doors), the Medbay's twelve rooms (+12): the kit's list has 730
                 # r36: the maintenance level's three cameras and its security office's six screens (server/cctv.lua)
                 ("cctv: on -- 16 camera(s):", "cctv: on -- 19 camera(s):"),
                 ("CAM16 Pool deck and Sky Bar; 6 screen(s) on the monitoring office",
                  "CAM16 Pool deck and Sky Bar; CAM17 Maintenance lobby; CAM18 Maintenance corridor; CAM19 Maintenance security "
                  "office; 12 screen(s) on the monitoring office"),
                 ("16 of 16 camera(s) made; 6 of 6 screen(s) on the video wall",
                  "19 of 19 camera(s) made; 12 of 12 screen(s) on the video walls (dome 1..6, maintenance 7..12)"),
                 ("cctv view: on -- 16 camera(s), 16 with a body spot", "cctv view: on -- 19 camera(s), 19 with a body spot"),
                 ("2026-11-28 18:28:34.210 +00:00 [INF] [resource:crystal_palace_world] started generation=1",
                  "2026-11-28 18:28:34.194 +00:00 [INF] [resource:crystal_palace_theater] started generation=1\n"
                  "2026-11-28 18:28:34.210 +00:00 [INF] [resource:crystal_palace_world] started generation=1")):
        assert text.count(a) >= 1, a
        text = text.replace(a, b)
    for a, b in (mutate or []):
        assert a in text, a
        text = text.replace(a, b)
    return text


def old_run():
    """What the earlier palace (r29) logged: the put-back's restart, and the run before the deploy."""
    return r29_run() + "\n"


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def make_server(w, kit):
    target = os.path.join(w, "opt", "open77-staging")
    res = os.path.join(target, "resources")
    os.makedirs(res)
    for n in ["archivexl"] + OTHERS:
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
                      "load": ["archivexl"] + OTHERS + PALACE_BEFORE},
    }
    open(os.path.join(target, "server.jsonc"), "w").write("// the stand-in server's config\n" + json.dumps(server_jsonc, indent=2) + "\n")
    open(os.path.join(target, "package-manifest.json"), "w").write('{"version": "2.50.0+op77.258"}\n')
    srv = os.path.join(target, "Open77.Server")
    open(srv, "w").write('#!/bin/bash\nfor a in "$@"; do [ "$a" = --check-config ] && { echo "Configuration valid (no listeners '
                         'started, no files changed). Log level: info."; exit 0; }; done\necho "stand-in: not a server"; exit 2\n')
    os.chmod(srv, 0o755)
    open(os.path.join(target, "server.log"), "w").write(old_run())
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
      for d in "$T"/resources/crystal_palace*/; do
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


def rehearse(name, kit_tgz, mutate=None, players=0):
    w = tempfile.mkdtemp(prefix="cp-rehearsal-")
    _TMPS.append(w)
    kit = os.path.join(w, "kit")
    os.makedirs(kit)
    with tarfile.open(kit_tgz) as t:
        t.extractall(kit, filter="data")
    target = make_server(w, kit)
    open(os.path.join(w, "new_run.log"), "w").write(new_run(mutate) + "\n")
    open(os.path.join(w, "old_run.log"), "w").write(old_run())
    sc = os.path.join(w, "systemctl")
    open(sc, "w").write(SYSTEMCTL)
    os.chmod(sc, 0o755)
    before = {p: sha(os.path.join(target, p)) for p in ("server.jsonc", "resources/crystal_palace/open77.lua",
                                                         "resources/crystal_palace_world/open77.lua",
                                                         "resources/crystal_palace_ncart/open77.lua",
                                                         "resources/crystal_palace_xmas/open77.lua")}
    Stub.players = players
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
                 "resources started: 83 (before: 82)", "Required mods: 7 declared",
                 "city ncart: 2026-11-28 18:28:33.973 +00:00 [INF] [resource:crystal_palace] [crystal_palace] city: 0.27.0: 19 "
                 "stations, 6 lines",
                 "ncart trks: 2026-11-28 18:28:33.970 +00:00 [INF] [resource:crystal_palace] [crystal_palace] ncart: tracks: PL: "
                 "A 1756.8 m, B 1794.5 m (6.0 m outside)"):
        check("...the deploy log has '%s'" % want, want in out)
    check("...every world package served is the kit's (no warning about a package)",
          "as a required mod: players may not get it" not in out and "serves another" not in out,
          re.findall(r"WARNING: .*package.*", out))
    check("...no warnings at all", "WARNING" not in out, re.findall(r"WARNING: .*", out))
    m = re.search(r"kit: crystal_palace [0-9.]+ \(([0-9]+) doors", out)
    check("...the kit's door count is the server's (730)", m and m.group(1) == "730", m and m.group(0))

    # 2. a server whose doors differ from the kit's list: put back
    code, out, target, before, w = rehearse("doors", kit_tgz, mutate=[("doors: 730 door(s) on the station (r29)",
                                                                       "doors: 729 door(s) on the station (r29)")])
    check("doors differing from the kit's list: deploy.sh fails", code != 0)
    check("...it puts the server back", "PUTTING IT BACK: crystal_palace runs 729 doors, the kit's station list has 730" in out,
          re.findall(r"PUTTING IT BACK: .*", out))
    check("...the put-back passes its own checks", "[rollback] done:" in out, out[-1200:])
    after = {p: sha(os.path.join(target, p)) for p in before}
    check("...server.jsonc and the earlier crystal_palace, world, NCART and Christmas packages are back byte for byte",
          after == before, [p for p in before if before[p] != after[p]])
    check("...the opera house's package (new in the kit) taken out again",
          not any(os.path.exists(os.path.join(target, "resources", r)) for r in NEW_PKGS)
          and '"crystal_palace_theater"' not in open(os.path.join(target, "server.jsonc")).read())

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
    code, out, target, before, w = rehearse("city", kit_tgz, mutate=[("[crystal_palace] city: 0.27.0: 19 stations",
                                                                       "[crystal_palace] citx: 0.27.0: 19 stations")])
    check("r33: NCART in Night City not logging its start: deploy.sh fails and puts the server back",
          code != 0 and "PUTTING IT BACK: crystal_palace's NCART in Night City did not log its start line" in out and
          "[rollback] done:" in out, re.findall(r"PUTTING IT BACK: .*", out))
    code, out, target, before, w = rehearse("city19", kit_tgz, mutate=[("[crystal_palace] city: 0.27.0: 19 stations",
                                                                         "[crystal_palace] city: 0.27.0: 18 stations")])
    check("r33: ...or with another station count than the kit's data: put back",
          code != 0 and "PUTTING IT BACK: NCART in Night City runs 18 stations, the kit's data has 19" in out,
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
