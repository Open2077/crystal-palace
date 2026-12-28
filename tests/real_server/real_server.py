"""The deploy kit's deploy.sh and rollback.sh, end to end against a REAL Open77 server (tests/real_server/README.md).

usage: real_server.py setup [git-ref]       a server folder with that commit's palace installed (default: HEAD), started
       real_server.py deploy <kit.tgz> [name]   the kit deployed onto it (deploy.sh as root, as the Windows runner does it)
       real_server.py rollback              rollback.sh from the newest backup
       real_server.py console <command...>  a console command to the running server, and what it logs in the next moments
       real_server.py stop

OPEN77_SRC      an Open77 checkout with its server built (dotnet build server/Open77.Server.slnx -c Release)
OPEN77_DOTNET   the .NET runtime's folder (default: $DOTNET_ROOT)
REAL_SERVER_DIR where the server folder and the logs go (default: /tmp/cp-real-server)
"""
import glob, json, os, re, shutil, signal, subprocess, sys, tarfile, time
CODE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(CODE, "..", ".."))
HERE = os.environ.get("REAL_SERVER_DIR", "/tmp/cp-real-server")
BASE = os.environ.get("OPEN77_SRC", "")
EXE = BASE + "/server/src/Open77.Server/bin/Release/net10.0/Open77.Server"
DOTNET = os.environ.get("OPEN77_DOTNET") or os.environ.get("DOTNET_ROOT", "")
T = os.path.join(HERE, "opt", "open77-staging")
W = os.path.join(HERE, "work")
PORTS = {"game": 42790, "http": 42791, "warden": 42792}
FREEROAM = ["open77_shell", "open77_pause", "open77_watermark", "open77_chat", "open77_nameplates", "open77_notifications",
            "open77_death", "open77_appearance", "open77_equipment", "open77_wardrobe", "open77_wardrobe_ui", "open77_weapons",
            "open77_vehicles", "open77_props", "open77_interactions", "open77_worldui", "open77_zones", "open77_animations",
            "open77_weather", "open77_elevators", "open77_doors", "open77_contextmenu", "open77_admin", "open77_debug",
            "open77_creator", "open77_vehicle_siren", "open77_dash", "open77_effects", "open77_reflex", "open77_remote_camera", "open77_cyberware_lab",
            "freeroam"]

SYSTEMCTL = r'''#!/bin/bash
# the real server behind a systemctl: one unit, its output appended to <target>/server.log
T="%(T)s"; W="%(W)s"; PIDF="$W/server.pid"
start() {
  cd "$T" || exit 1
  [ -p "$W/console" ] || mkfifo "$W/console"
  DOTNET_ROOT=%(DOTNET)s DOTNET_CLI_TELEMETRY_OPTOUT=1 DOTNET_NOLOGO=1 TERM=xterm setsid python3 %(HERE)s/ptyrun.py "$W/console" "$T/Open77.Server" --config "$T/server.jsonc" --no-setup >> "$T/server.log" 2>&1 < /dev/null &
  echo $! > "$PIDF"
}
stop() { [ -f "$PIDF" ] || return 0; p="$(cat "$PIDF")"; kill -INT "$p" 2>/dev/null; for _ in $(seq 1 30); do kill -0 "$p" 2>/dev/null || break; sleep .5; done; kill -9 "$p" 2>/dev/null; rm -f "$PIDF"; }
case "$1" in
  cat) printf '[Unit]\nDescription=real\n[Service]\nWorkingDirectory=%%s\nExecStart=%%s/Open77.Server --config %%s/server.jsonc\nStandardOutput=append:%%s/server.log\n' "$T" "$T" "$T" "$T" ;;
  show) cat "$PIDF" 2>/dev/null || echo 0 ;;
  is-active) p="$(cat "$PIDF" 2>/dev/null)"; [ -n "$p" ] && kill -0 "$p" 2>/dev/null ;;
  restart) stop; start ;;
  start) start ;;
  stop) stop ;;
  *) echo "systemctl: $*" >&2 ;;
esac
'''


def sc(*a):
    return subprocess.run([os.path.join(W, "systemctl")] + list(a), capture_output=True, text=True)


def log_text():
    p = os.path.join(T, "server.log")
    return open(p, errors="replace").read() if os.path.isfile(p) else ""


def wait_listening(since, secs=120):
    t0 = time.time()
    while time.time() - t0 < secs:
        if "listening on UDP" in log_text()[since:]:
            return time.time() - t0
        if sc("is-active").returncode != 0:
            raise SystemExit("the server is gone:\n" + log_text()[-3000:])
        time.sleep(1)
    raise SystemExit("not listening:\n" + log_text()[-3000:])


def setup(ref="HEAD"):
    if not os.path.isfile(EXE):
        raise SystemExit("OPEN77_SRC: no built server at %s" % EXE)
    sc("stop") if os.path.isfile(os.path.join(W, "systemctl")) else None
    for d in (T, W):
        if os.path.isdir(d):
            shutil.rmtree(d)
        os.makedirs(d)
    res = os.path.join(T, "resources")
    os.makedirs(res)
    for name in ("system", "gamemodes", "open77_equipment", "open77_wardrobe", "standalone"):
        shutil.copytree(os.path.join(BASE, "resources", name), os.path.join(res, name))
    ax = os.path.join(res, "archivexl")
    os.makedirs(ax)                                     # ArchiveXL's own package is not needed for the server's scripts
    open(os.path.join(ax, "open77.lua"), "w").write('resource "archivexl"\nversion "1.29.3"\nauto_start true\nserver_script "s.lua"\n')
    open(os.path.join(ax, "s.lua"), "w").write("-- stand-in\n")
    p = subprocess.run("git -C '%s' archive '%s' resources | tar x -C '%s'" % (REPO, ref, W), shell=True)
    assert p.returncode == 0, ref
    shutil.rmtree(os.path.join(W, "resources", "open77_media"), ignore_errors=True)      # not part of the kit
    had = sorted(os.listdir(os.path.join(W, "resources")))
    for r in had:
        shutil.move(os.path.join(W, "resources", r), os.path.join(res, r))
    order = [r for r in ("crystal_palace_world", "crystal_palace_casino", "crystal_palace_lights", "crystal_palace_skyport", "crystal_palace_ncart",
                         "crystal_palace_xmas", "crystal_palace_theater", "open77_vantaos", "open77_ncart_city", "open77_ncart", "crystal_palace",
                         "crystal_palace_games") if r in had]
    assert sorted(order) == had, (sorted(order), had)
    cfg = {
        "schemaVersion": 1,
        "query": {"enabled": True, "gamemode": "roleplay"},
        "identity": {"name": "Rehearsal", "description": "the palace's kit, rehearsed", "locale": "en-US", "tags": ["development"],
                     "website": None, "discord": None, "icon": None, "visibility": "private"},
        "network": {"port": PORTS["game"], "publicEndpoint": "127.0.0.1:%d" % PORTS["game"], "maximumPlayers": 32},
        "simulation": {"tickRate": 30, "snapshotRate": 20, "expectedGameBuild": 25000, "helloTimeoutSeconds": 10},
        "accessControl": {"file": "acl.jsonc"},
        "warden": {"enabled": True, "listenUrl": "http://127.0.0.1:%d" % PORTS["warden"]},
        "database": {"enabled": False, "connectionStringEnvironmentVariable": "OP77_DATABASE_CONNECTION", "maxRows": 10000},
        "resources": {"enabled": True, "root": "resources", "load": ["archivexl"] + FREEROAM + order, "autoStart": True,
                      "watchIntervalMilliseconds": 0,
                      "download": {"enabled": True, "listenUrl": "http://127.0.0.1:%d" % PORTS["http"],
                                   "publicBaseUrl": "http://127.0.0.1:%d/" % PORTS["http"], "cacheDirectory": ".open77/resource-cache",
                                   "signingKeyFile": ".open77/resource-signing-key.json", "chunkSizeBytes": 1048576}},
        "requiredMods": {"enabled": True, "unsecured": True, "packages": []},
        "masterServer": {"enabled": False, "devLocalAuth": True, "requireConnectTicket": False}}
    open(os.path.join(T, "server.jsonc"), "w").write("// the rehearsal's server\n" + json.dumps(cfg, indent=2) + "\n")
    open(os.path.join(T, "package-manifest.json"), "w").write('{"version": "2.51.0+main.93ace46d"}\n')
    for f in glob.glob(os.path.dirname(EXE) + "/*"):    # the server's own files, linked beside its config as a package has them
        d = os.path.join(T, os.path.basename(f))
        if not os.path.exists(d):
            os.symlink(f, d) if os.path.isdir(f) or not f.endswith("Open77.Server") else shutil.copy2(f, d)
    if os.path.isfile(BASE + "/server/acl.jsonc"):
        shutil.copy2(BASE + "/server/acl.jsonc", T)
    p = os.path.join(W, "systemctl")
    open(p, "w").write(SYSTEMCTL % {"T": T, "W": W, "DOTNET": DOTNET, "HERE": CODE})
    os.chmod(p, 0o755)
    sc("start")
    print("the server listens after %.0f s; pid %s" % (wait_listening(0), sc("show").stdout.strip()))


def env():
    return dict(os.environ, CP_LOGDIR=os.path.join(W, "log"), CP_SYSTEMCTL=os.path.join(W, "systemctl"), CP_WAIT_SECONDS="180",
                CP_DOTNET=DOTNET + "/dotnet", CP_QUERY_WAIT_SECONDS="60")


def deploy(kit, name="deploy"):
    k = os.path.join(W, "kit")
    if os.path.isdir(k):
        shutil.rmtree(k)
    os.makedirs(k)
    with tarfile.open(kit) as t:
        t.extractall(k, filter="data")
    n0 = len(log_text())
    t0 = time.time()
    r = subprocess.run(["bash", os.path.join(k, "deploy.sh"), T, "open77-staging"], env=env(), capture_output=True, text=True, timeout=900)
    out = r.stdout + r.stderr
    open(os.path.join(HERE, name + ".log"), "w").write(out)
    open(os.path.join(HERE, name + "-server.log"), "w").write(log_text()[n0:])
    print("deploy.sh: exit %d after %.0f s; %s" % (r.returncode, time.time() - t0, os.path.join(HERE, name + ".log")))
    return r.returncode


def rollback():
    b = sorted(glob.glob(os.path.join(T, ".crystal-palace-backup", "*")))[-1]
    r = subprocess.run(["bash", os.path.join(b, "rollback.sh"), T, "open77-staging", b], env=env(), capture_output=True, text=True, timeout=900)
    open(os.path.join(HERE, "rollback.log"), "w").write(r.stdout + r.stderr)
    print("rollback.sh: exit %d" % r.returncode)


if __name__ == "__main__":
    a = sys.argv[1]
    if a == "setup":
        setup(*sys.argv[2:3])
    elif a == "deploy":
        sys.exit(deploy(sys.argv[2], *(sys.argv[3:4])))
    elif a == "rollback":
        rollback()
    elif a == "console":
        n0 = len(log_text())
        with open(os.path.join(W, "console"), "w") as f:
            f.write(" ".join(sys.argv[2:]) + "\n")
        time.sleep(2.5)
        print(log_text()[n0:])
    elif a == "stop":
        sc("stop")
