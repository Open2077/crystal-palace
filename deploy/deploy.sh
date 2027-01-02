#!/usr/bin/env bash
# Crystal Palace -- install or update the station world + travel resources on an Open77 server.
#
#   sudo bash deploy.sh <server-folder> <systemd-unit>
#   e.g.  sudo bash deploy.sh /opt/open77-live open77-live
#
# The server starts its resources one after another and stops at the first one that fails to start, so a
# broken station would keep every resource after it down: step 5 watches for that and puts everything back.
#
# Every step goes to /var/log/crystal-palace/deploy-<time>.log:
#   1. checks: this kit, the unit runs from the target, archivexl is there (the world needs it)
#   2. refuses while players are connected (a restart drops them); a server that restarted moments ago is asked again
#      until it answers (up to 4 minutes)
#   3. backup: server.jsonc and any earlier crystal_palace* folders -> <target>/.crystal-palace-backup/<time>/;
#      reports what the join spawn, the shuttle's seats and the landings did since the server last started (the
#      restart wipes it)
#   4. installs resources/crystal_palace_world (the NCWE world package), resources/crystal_palace_casino (r20: the
#      Galleria Casino, an NCWE world package of its own), resources/crystal_palace_lights (r24: the accent strip
#      lights, an NCWE world package of its own), resources/crystal_palace_skyport (r28: the round Sky Deck, its three
#      docks and their arrival checkpoints, an NCWE world package of its own), resources/crystal_palace (its data/ folder -- the lifts' learned
#      hashes, Open77.kvp -- carried over from the earlier install) and resources/crystal_palace_games (r21: the table
#      games; its data/ folder -- every player's casino chips -- carried over the same way), lists them in
#      resources.load (text edit, comments kept), validates with --check-config
#   5. restarts the unit and checks: listening, the five resources started, crystal_palace's own start line (version,
#      build, sectors), its sky report, its hotel line, its lifts line, its staff monitor line, its doors line (as
#      many doors as the kit's station list has) and, from r19, its Night City doors line; r21: crystal_palace_games'
#      start line (as many tables as the kit's table list has); r22: crystal_palace's guards line (every guarded
#      sector has its guard's settings; the VIP rooms' guard holds as many sectors as the kit's station list gives it)
#      and as many VIP tables as the kit's table list has; r23: crystal_palace's Terrarium line (the kit's snakes and
#      iguanas); no script errors from them, at least as many resources started as before. r24: reports each world
#      package the server serves as a required mod (the kit's zip, a warning if not) and its required-mods line; a
#      server that does not start at all is put back with the line it left ("Server startup failed: ...").
#      r25: crystal_palace's Brendan line (the kit's Brendan machines; his chat listening, else a warning)
#      r26: crystal_palace's airlock line (the kit's airlocks; a server without package audio or effects: a warning)
#      r26b: before the restart, what the airlock and the round doors did on this server since it last started (the
#      cycles, the sounds, the games' door reports and timings); the airlock line says who plays the sounds
#      r26c: Brendan speaks -- his line says how many of his lines have their clip: every one of the kit's (the kit's
#      audio/brendan/ clips), else the server is put back; his voice off in the config: a warning
#      r26d: (step 1) every file crystal_palace's manifest declares for players' games (files, web_files) is in the
#      kit -- the palace's sounds play with Web Audio on a page of their own (web/audio.html, r45) -- else nothing is changed
#      r27: the Sky Port's two doors are Cynosure's airlock door: the airlock line says its steam comes out of the
#      door's crevices (its jets and vapour, reported), and the kit's config has those crevices, else a warning
#      r27b: the slow doors (the Sky Port's two airlock doors, followed in every game: told again, acknowledged, held
#      longer) -- their start line is reported, a warning when it is missing or says a door is not on the station
#      r28: crystal_palace_skyport (the round Sky Deck, docks 2 and 3, the checkpoints) started; crystal_palace's
#      scanners line (as many checkpoints as the kit's station list has docks), the shuttle's three shuttles and the join
#      spawn's three docks are reported, a warning when one is missing
#      r28c.1: crystal_palace's left-behind line (a player moved off the station by something else -- an admin's /send,
#      a respawn -- is put back in Night City's bucket): missing = its start handler failed, the server is put back;
#      switched off in the config: a warning
#      r29: crystal_palace_ncart (NCART: four hidden lines, 24 stations, the train elevator) and crystal_palace_xmas
#      (the Sky Deck's Christmas tree, its train and the decorations) -- NCWE world packages of their own, installed
#      and started like the Sky Port's when the kit has them; crystal_palace's NCART line (as many stations as the
#      kit's station list has; missing = server/ncart.lua failed to load: put back); crystal_palace_games' start line
#      names every game the kit's table list has (r29: pool too, its tables in the count)
#      r30: crystal_palace_theater (the Holo Opera House, the North Lift's new first stop) -- an NCWE world package
#      of its own, installed and started like NCART's when the kit has it (required when the kit's station list has the
#      opera's sector)
#      r42: open77_ncart (NCART in Night City, Open2077's: a client resource) and open77_ncart_city (its stations' departure
#      boards, an NCWE world package) go in together, unless this server has an open77_ncart of its own in another folder:
#      both must start, with as many stations as the palace's own city data; crystal_palace's own city trains stand back
#      while it runs. crystal_palace's rocket line (the flight between NCX and the Sky Port) is reported
#   6. anything off -> puts the backup back and restarts (rollback.sh), exit 1
set -Eeuo pipefail

if [ "$#" -lt 2 ] || [ -z "$1" ] || [ -z "$2" ]; then
  echo "usage: sudo bash $0 <server-folder> <systemd-unit>   (e.g. /opt/open77-live open77-live)" >&2
  exit 2
fi
TARGET="$1"
UNIT="$2"
KIT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TS="$(date -u +%Y%m%dT%H%M%SZ)"
LOGDIR="${CP_LOGDIR:-/var/log/crystal-palace}"
SYSTEMCTL="${CP_SYSTEMCTL:-systemctl}"
JOURNALCTL="${CP_JOURNALCTL:-journalctl}"
DOTNET="${CP_DOTNET:-/opt/dotnet/dotnet}"
WAIT_SECONDS="${CP_WAIT_SECONDS:-300}"
# r29: NCART's and the Christmas set's own world packages, when the kit has them (after the Sky Port's); r30: the Holo
# Opera House's
EXTRA_PKGS=()
for r in crystal_palace_ncart crystal_palace_xmas crystal_palace_theater; do [ -f "$KIT/resources/$r/open77.lua" ] && EXTRA_PKGS+=("$r"); done
RESOURCES=(crystal_palace_world crystal_palace_casino crystal_palace_lights crystal_palace_skyport ${EXTRA_PKGS[@]+"${EXTRA_PKGS[@]}"} crystal_palace crystal_palace_games)
# Sent to players' games on purpose (client scripts, no dependencies). Everything else must stay server only.
CLIENT_OK=(crystal_palace crystal_palace_games)
# r37.3: VANTA//OS (Open2077's open77_vantaos, MIT: the kit's resources/open77_vantaos) on the palace's four operator
# desks and the maintenance level's security desk. A client resource with a dependency: open77_worldui (Open77's own,
# which depends on open77_interactions). It goes in only when both run on this server, or are on it to list, and never
# beside an open77_vantaos the server has of its own (two resources of one name stop both); step 2 decides.
VOS=open77_vantaos; VOS_DEPS=(open77_interactions open77_worldui); VOS_KIT=0; VOS_INSTALL=0; VOS_LIST=(); VOS_CLIENT_OK=""
[ -f "$KIT/resources/$VOS/open77.lua" ] && VOS_KIT=1
# r42: NCART in Night City as a resource of its own (Open2077's open77_ncart: the kit's resources/open77_ncart with the
# palace's settings, deploy/tools/vendor_ncart.py) with its stations' departure boards (open77_ncart_city, a world package).
# The palace's own copy of the city's trains stands back while it runs. Both go in, or neither: never beside an open77_ncart
# this server has in another folder (two resources of one name stop both); step 2 decides.
NCC=open77_ncart; NCC_PKG=open77_ncart_city; NCC_KIT=0; NCC_INSTALL=0; NCC_CLIENT_OK=""
[ -f "$KIT/resources/$NCC/open77.lua" ] && [ -f "$KIT/resources/$NCC_PKG/open77.lua" ] && NCC_KIT=1

mkdir -p "$LOGDIR"
LOG="$LOGDIR/deploy-$TS.log"
exec > >(tee -a "$LOG") 2>&1
log()  { printf '%s [deploy] %s\n' "$(date -u +%FT%TZ)" "$*"; }
# set -E hands the ERR trap to every $(...) too: only the main shell may report, undo or exit the
# deploy -- a subshell just fails and the main shell's own ERR trap takes over from there.
in_main() { [ "${BASHPID:-$$}" = "$$" ]; }
fail() { in_main || exit 1; log "FAILED: $*"; log "log: $LOG"; exit 1; }
trap 'fail "unexpected error at line $LINENO: $BASH_COMMAND (exit $?)"' ERR
redact() { grep -viE 'pin|passkey|password|secret|token|warden|setup|licen[cs]e|credential|connectionstring' || true; }
started_count() { { grep -a -oE '\[resource:[^]]+\] started generation=' || true; } | sort -u | wc -l; }

[ "$(id -u)" = 0 ] || fail "run it with sudo"
log "Crystal Palace deploy -- kit=$KIT target=$TARGET unit=$UNIT host=$(hostname)"
# r29.1: the station list's own door entries only (a line that starts with one) -- r29's NCART stations name the
# doors of their entrances again (door = { id = "D717", ... }), which the server does not count twice
KIT_DOORS="$(grep -cE '^[[:space:]]*\{ id = "D[0-9]+"' "$KIT/resources/crystal_palace/shared/station.lua" || true)"
KIT_TABLE_ROWS="$(grep -cE '^      id = "([GL][0-9]{3}|P[0-9]{2})",' "$KIT/resources/crystal_palace_games/shared/tables.lua" || true)"
# r36: the slot machines (shared/slots_data.lua, one line each) join the table list as one-seat tables of the game
# "slots" when the resource loads (shared/slots.lua): the server's start line counts them with the tables. r36's first
# Staging deploy put itself back here: it counted the table list alone (260) where the server ran 1796 (1536 machines)
KIT_SLOTS=0
if [ -f "$KIT/resources/crystal_palace_games/shared/slots_data.lua" ]; then
  KIT_SLOTS="$(grep -cE '^  \{ "S[0-9]+", ' "$KIT/resources/crystal_palace_games/shared/slots_data.lua" || true)"
fi
KIT_TABLES=$(( ${KIT_TABLE_ROWS:-0} + ${KIT_SLOTS:-0} ))
# r29: the games the kit's table list has (pool joined the five card and dice games), as the start line names them
# (r36: slots too, when the kit has machines)
KIT_GAMES="$({ { grep -oE '^      game = "[a-z]+",' "$KIT/resources/crystal_palace_games/shared/tables.lua" || true; } | sed -E 's/.*"([a-z]+)".*/\1/'; if [ "${KIT_SLOTS:-0}" -gt 0 ]; then echo slots; fi; } | sort -u | paste -sd, - | sed 's/,/, /g')"
# r29: NCART's stations (the station list's ncart.stations)
KIT_NCART_STATIONS="$(grep -cE '^            NC[0-9]+ = \{ line = ' "$KIT/resources/crystal_palace/shared/station.lua" || true)"
# r22: the VIP rooms -- their tables (vip = true in the table list) and their sectors (guard "vip" in the station list)
KIT_VIP_TABLES="$(grep -cE '^      vip = true,' "$KIT/resources/crystal_palace_games/shared/tables.lua" || true)"
KIT_VIP_SECTORS="$(grep -E '^ *\{ id = "[A-Z][A-Z0-9]*", name = ' "$KIT/resources/crystal_palace/shared/station.lua" | grep -vE '\{ id = "D[0-9]{3}"' | grep -c 'guard = "vip"' || true)"
# r23: the Terrarium's animals (the station list's wildlife: snakes and iguanas)
KIT_SNAKES="$(grep -cE '^            \{ id = "S[0-9]+", species = ' "$KIT/resources/crystal_palace/shared/station.lua" || true)"
KIT_IGUANAS="$(grep -cE '^            \{ id = "I[0-9]+", seed = ' "$KIT/resources/crystal_palace/shared/station.lua" || true)"
# r25: Brendan's vending machines (the station list's brendans)
KIT_BRENDANS="$(grep -cE '^        \{ id = "B[0-9]+", name = ' "$KIT/resources/crystal_palace/shared/station.lua" || true)"
# r26c: his voice -- one clip per line (audio/brendan/*.mp3)
KIT_BRENDAN_CLIPS=0
[ -d "$KIT/resources/crystal_palace/audio/brendan" ] && KIT_BRENDAN_CLIPS="$(find "$KIT/resources/crystal_palace/audio/brendan" -maxdepth 1 -type f -name '*.mp3' | wc -l)"
# r26: the airlocks (config.airlock.doors: door id = { arrive = ... }, comments left out)
KIT_AIRLOCKS="$({ grep -vE '^[[:space:]]*--' "$KIT/resources/crystal_palace/shared/config.lua" || true; } | { grep -oE 'D[0-9]{3} = \{ arrive = "(back|front)" \}' || true; } | wc -l)"
log "kit: casino package $(python3 -c 'import json,sys;d=json.load(open(sys.argv[1]));print(d["sha256"][:16], d["bytes"], "bytes, exported", d["exportedUtc"])' "$KIT/resources/crystal_palace_casino/ncwe-export.json")"
log "kit: accent lights package (r24) $(python3 -c 'import json,sys;d=json.load(open(sys.argv[1]));print(d["sha256"][:16], d["bytes"], "bytes,", d["changes"]["Added"], "strips,", d["changes"]["Elements"], "glows, exported", d["exportedUtc"])' "$KIT/resources/crystal_palace_lights/ncwe-export.json")"
log "kit: Sky Port package (r28) $(python3 -c 'import json,sys;d=json.load(open(sys.argv[1]));print(d["sha256"][:16], d["bytes"], "bytes,", d["changes"]["Added"], "meshes,", d["changes"]["Elements"], "elements, exported", d["exportedUtc"])' "$KIT/resources/crystal_palace_skyport/ncwe-export.json")"
for r in ${EXTRA_PKGS[@]+"${EXTRA_PKGS[@]}"}; do
  log "kit: $r package (r29/r30) $(python3 -c 'import json,sys;d=json.load(open(sys.argv[1]));print(d["sha256"][:16], d["bytes"], "bytes,", d["changes"]["Added"], "meshes,", d["changes"]["Elements"], "elements, exported", d["exportedUtc"])' "$KIT/resources/$r/ncwe-export.json")"
done
[ "${KIT_NCART_STATIONS:-0}" -gt 0 ] && log "kit: NCART (r29): ${KIT_NCART_STATIONS} stations in its station list; games in the table list: ${KIT_GAMES}"
# r28: the Sky Port's docks (the station list's skyport docks: each with its checkpoint)
KIT_DOCKS="$(grep -cE '^            \{ n = [0-9]+, rot = [0-9.]+, gate = "D[0-9]{3}"' "$KIT/resources/crystal_palace/shared/station.lua" || true)"
# r28b: the palace's CCTV (the station list's cctv: its cameras, and the dome's video-wall screens they are shown on)
KIT_CCTV_CAMERAS="$(grep -cE '^            \{ id = "CAM[0-9]+", name = ' "$KIT/resources/crystal_palace/shared/station.lua" || true)"
KIT_CCTV_SCREENS="$(grep -cE '^            \{ n = [0-9]+, x = [-0-9.]+, y = [-0-9.]+, z = [-0-9.]+, nx = ' "$KIT/resources/crystal_palace/shared/station.lua" || true)"
[ "$KIT_CCTV_CAMERAS" -gt 0 ] && log "kit: the palace's CCTV (r28b): ${KIT_CCTV_CAMERAS} camera(s) and ${KIT_CCTV_SCREENS} screen(s) of the dome's video wall in its station list"
log "kit: crystal_palace_games $(sed -n 's/^version "\(.*\)"/\1/p' "$KIT/resources/crystal_palace_games/open77.lua") (${KIT_TABLES} tables: ${KIT_TABLE_ROWS} in its table list and ${KIT_SLOTS} slot machines; ${KIT_VIP_TABLES} of them for VIP members)"
log "kit: crystal_palace $(sed -n 's/^version "\(.*\)"/\1/p' "$KIT/resources/crystal_palace/open77.lua") (${KIT_DOORS} doors, ${KIT_VIP_SECTORS} VIP rooms, ${KIT_SNAKES} snakes and ${KIT_IGUANAS} iguanas, ${KIT_BRENDANS} Brendan machines in its station list and ${KIT_BRENDAN_CLIPS} clips of his voice, ${KIT_AIRLOCKS} airlock(s) in its config), world package $(python3 -c 'import json,sys;d=json.load(open(sys.argv[1]));print(d["sha256"][:16], d["bytes"], "bytes, exported", d["exportedUtc"])' "$KIT/resources/crystal_palace_world/ncwe-export.json")"

# ---------------------------------------------------------------- 1. checks
log "step 1/6: checks"
# A dependency on a resource without client scripts makes every player's game refuse the set (and the join).
for r in "${CLIENT_OK[@]}"; do
  if grep -Eq '^[[:space:]]*dependenc' "$KIT/resources/$r/open77.lua"; then fail "$r declares a dependency; players' games would refuse it"; fi
  grep -Eq '^[[:space:]]*client_script' "$KIT/resources/$r/open77.lua" || fail "$r has no client_script; it would be refused as a client resource"
done
log "client resources in the kit: ${CLIENT_OK[*]} (no dependencies)"
if [ "$VOS_KIT" = 1 ]; then
  grep -Eq '^[[:space:]]*client_script' "$KIT/resources/$VOS/open77.lua" || fail "$VOS has no client_script"
  vos_deps="$(sed -n 's/^[[:space:]]*dependency "\([a-z0-9_]*\).*$/\1/p' "$KIT/resources/$VOS/open77.lua" | tr '\n' ' ')"
  [ "$vos_deps" = "open77_worldui " ] || fail "$VOS depends on '${vos_deps% }' (the kit expects open77_worldui alone)"
  grep -Eq '^auto_start true$' "$KIT/resources/$VOS/open77.lua" || fail "$VOS would not start on its own (auto_start)"
  log "kit: $VOS $(sed -n 's/^version "\(.*\)"/\1/p' "$KIT/resources/$VOS/open77.lua") (r37.3: VANTA//OS for the palace's desks; it needs open77_worldui and open77_interactions, Open77's own)"
fi
if [ "$NCC_KIT" = 1 ]; then
  grep -Eq '^[[:space:]]*client_script' "$KIT/resources/$NCC/open77.lua" || fail "$NCC has no client_script"
  if grep -Eq '^[[:space:]]*dependenc' "$KIT/resources/$NCC/open77.lua"; then fail "$NCC declares a dependency; players' games would refuse it"; fi
  grep -Eq '^auto_start true$' "$KIT/resources/$NCC/open77.lua" || fail "$NCC would not start on its own (auto_start)"
  grep -q '^    command = "citycart",' "$KIT/resources/$NCC/shared/config.lua" ||
    fail "the kit's $NCC has not the palace's settings (its command would take the palace's /ncart) -- nothing changed"
  log "kit: $NCC $(sed -n 's/^version "\(.*\)"/\1/p' "$KIT/resources/$NCC/open77.lua") and $NCC_PKG $(sed -n 's/^version "\(.*\)"/\1/p' "$KIT/resources/$NCC_PKG/open77.lua") (r42: NCART in Night City and its stations' departure boards)"
fi
# r29: the station list's NCART and Christmas set draw their trains with meshes from their own world packages: a kit
# without those packages would install a palace whose games cannot draw them -- nothing is changed
if [ "${KIT_NCART_STATIONS:-0}" -gt 0 ] && [ ! -f "$KIT/resources/crystal_palace_ncart/open77.lua" ]; then
  fail "the kit's station list has NCART (${KIT_NCART_STATIONS} stations) but the kit has no crystal_palace_ncart package -- nothing changed"
fi
if grep -qE '^    xmas = \{' "$KIT/resources/crystal_palace/shared/station.lua" && [ ! -f "$KIT/resources/crystal_palace_xmas/open77.lua" ]; then
  fail "the kit's station list has the Christmas set but the kit has no crystal_palace_xmas package -- nothing changed"
fi
# r30: the opera house (its sector OH, the North Lift's first stop) is its own world package: without it the lift would
# open onto a bridge to nothing
if grep -qE '\{ id = "OH", name = "Holo Opera House"' "$KIT/resources/crystal_palace/shared/station.lua" && [ ! -f "$KIT/resources/crystal_palace_theater/open77.lua" ]; then
  fail "the kit's station list has the Holo Opera House but the kit has no crystal_palace_theater package -- nothing changed"
fi
( cd "$KIT" && sha256sum --quiet -c SHA256SUMS ) || fail "kit files do not match SHA256SUMS -- copy the kit again"
# r26d: every file crystal_palace's manifest declares for players' games (files, web_files) is in the kit: a game that
# joins downloads them -- web/audio.js plays the palace's sounds (Brendan's voice, the airlock) on web/audio.html, a page
# of 16 x 16 points that is never drawn (r45; before: on Brendan's page)
CP_DECLARED="$(python3 - "$KIT/resources/crystal_palace" <<'PY'
import glob, os, re, sys
root = sys.argv[1]
text = "\n".join(l for l in open(os.path.join(root, "open77.lua")).read().split("\n") if not l.lstrip().startswith("--"))
names = []
for block in re.findall(r"^\s*(?:files|web_files)\s*\{(.*?)\}", text, re.S | re.M):
    names += re.findall(r'"([^"]+)"', block)
missing = [n for n in names if not glob.glob(os.path.join(root, n))]
print(len(names), " ".join(missing))
PY
)" || fail "cannot read crystal_palace's manifest in the kit -- nothing changed"
CP_DECLARED_N="${CP_DECLARED%% *}"
CP_MISSING="${CP_DECLARED#* }"
[ "$CP_DECLARED" != "$CP_DECLARED_N" ] || CP_MISSING=""
[ "${CP_DECLARED_N:-0}" -gt 0 ] || fail "crystal_palace's manifest in the kit declares no files for players' games -- nothing changed"
[ -z "$CP_MISSING" ] || fail "the kit's crystal_palace lacks files its manifest declares for players' games: $CP_MISSING -- nothing changed"
grep -q '<script src="audio.js"' "$KIT/resources/crystal_palace/web/audio.html" \
  || fail "the kit's web/audio.html does not carry web/audio.js (the palace's sounds) -- nothing changed"
log "crystal_palace's ${CP_DECLARED_N} declared file patterns for players' games are all in the kit (r26d, r45: the palace's sounds play with Web Audio on a page of their own)"
[ -d "$TARGET/resources" ] && [ -f "$TARGET/server.jsonc" ] || fail "$TARGET is not an Open77 server folder"
UNIT_TEXT="$("$SYSTEMCTL" cat "$UNIT" 2>/dev/null || true)"
[ -n "$UNIT_TEXT" ] || fail "no systemd unit $UNIT"
grep -qF -- "$TARGET" <<<"$UNIT_TEXT" || fail "unit $UNIT does not run from $TARGET"
. "$KIT/tools/serverlog.sh"
serverlog_init "$UNIT_TEXT"
VERSION="$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["version"])' "$TARGET/package-manifest.json" 2>/dev/null || echo unknown)"
log "server version: $VERSION"
# which server this is (name, game port, slots) -- so the log says plainly where the station went
IDENT="$(python3 -B -c '
import sys
sys.path.insert(0, sys.argv[1])
import jsonc_load_rule as j
d = j.parse(open(sys.argv[2]).read())
i, n = d.get("identity") or {}, d.get("network") or {}
print("%s (UDP %s, %s slots)" % (i.get("name", "?"), n.get("port", "?"), n.get("maximumPlayers", "?")))
' "$KIT/tools" "$TARGET/server.jsonc" 2>/dev/null || echo "<unreadable>")"
log "server: $IDENT"
[ -f "$TARGET/resources/archivexl/open77.lua" ] || fail "resources/archivexl is missing: the station world needs ArchiveXL"
python3 -B "$KIT/tools/jsonc_load_rule.py" check "$TARGET/server.jsonc" archivexl >/dev/null || fail "server.jsonc does not parse"
python3 -B "$KIT/tools/jsonc_load_rule.py" check "$TARGET/server.jsonc" archivexl | grep -q "is listed" \
  || fail "archivexl is not in resources.load: the station world needs it loaded"
AXL_HAVE="$(sed -n 's/^version "\(.*\)"/\1/p' "$TARGET/resources/archivexl/open77.lua" | head -n 1)"
AXL_NEED="$(sed -n 's/^dependency "archivexl >=\(.*\)"/\1/p' "$KIT/resources/crystal_palace_world/open77.lua" | head -n 1)"
log "archivexl on the server: ${AXL_HAVE:-<unreadable>}; the station world needs >= ${AXL_NEED:-<any>}"
if [ -n "$AXL_NEED" ]; then
  [ -n "$AXL_HAVE" ] || fail "cannot read the version in resources/archivexl/open77.lua -- nothing changed"
  [ "$(printf '%s\n%s\n' "$AXL_NEED" "$AXL_HAVE" | sort -V | head -n 1)" = "$AXL_NEED" ] \
    || fail "the server's archivexl is $AXL_HAVE but the station world needs >= $AXL_NEED -- nothing changed"
fi

# ---------------------------------------------------------------- 2. guard
log "step 2/6: nobody-connected guard"
QUERY_URL="${CP_QUERY_URL:-$(python3 -B "$KIT/tools/query_url.py" "$TARGET/server.jsonc" 2>/dev/null || true)}"
# The player count comes from the server's own status query (tools/players.py). A server that restarted moments ago
# -- in the update kit the builder step restarts it just before this one -- answers 503 ("starting", or
# "unresponsive" while it loads) for a while: ask again every 5 s for up to CP_QUERY_WAIT_SECONDS. Only a 0 from a
# server that says it is online lets the deploy go on; anything else after the wait stops it, changing nothing.
QUERY_WAIT="${CP_QUERY_WAIT_SECONDS:-240}"
q_t0="$(date +%s)"; q_said=""; q_tries=0
while :; do
  q_tries=$((q_tries + 1))
  players="$(python3 -B "$KIT/tools/players.py" "$QUERY_URL" 2>/dev/null || echo "unknown (tools/players.py failed)")"
  case "$players" in unknown*) ;; *) break ;; esac
  [ -n "$QUERY_URL" ] || break
  [ $(( $(date +%s) - q_t0 )) -lt "$QUERY_WAIT" ] || break
  if [ "$players" != "$q_said" ]; then
    log "no player count yet: $players -- asking again every 5 s, for up to ${QUERY_WAIT} s"
    q_said="$players"
  fi
  sleep 5
done
q_waited=$(( $(date +%s) - q_t0 ))
log "players connected: $players (query: ${QUERY_URL:-none}; asked $q_tries time(s) over $q_waited s)"
[ "$players" = 0 ] || fail "players connected: $players -- nothing changed. Run again when it is empty."
SET_URL="${QUERY_URL%/query/v1/status}/resources/v1/set"
client_set() { curl -fsS -m 10 "$SET_URL" 2>/dev/null | python3 -B "$KIT/tools/client_set.py" 2>/dev/null || true; }
CLIENT_BEFORE="$(client_set)"
log "resources sent to players' games now: $(wc -w <<<"$CLIENT_BEFORE") (${SET_URL})"
# r28b: the CCTV's feeds need Open77's remote camera service (open77_remote_camera, a system resource that comes with
# the server). Running now (sent to players' games, or started in this run's log): nothing to do. On the server but
# neither running nor in resources.load: step 4 lists it (the server owner's choice for r28b), and it must start after
# the restart (else everything is put back; a put-back or an undo takes it out again with server.jsonc). Excluded by
# its own rule, or listed and not running: left as it is, a warning (someone chose that, or it fails to start). Not on
# the server: a warning. Without it the CCTV's screens stay dark; nothing else depends on it.
CCTV_PROVIDER=open77_remote_camera; CCTV_ENABLE=0; CLIENT_EXTRA_OK=""
if [ -f "$KIT/resources/crystal_palace/server/cctv.lua" ]; then
  prov_file="$(find "$TARGET/resources" -maxdepth 3 -type f -path "*/$CCTV_PROVIDER/open77.lua" 2>/dev/null | head -n 1 || true)"
  prov_ver=""; [ -z "$prov_file" ] || prov_ver="$(sed -n 's/^version "\(.*\)"/\1/p' "$prov_file" | head -n 1 || true)"
  prov_rule="$(python3 -B -c '
import sys
sys.path.insert(0, sys.argv[1])
import jsonc_load_rule as j
load = (j.parse(open(sys.argv[2]).read()).get("resources") or {}).get("load")
n = sys.argv[3]
print("not a list" if not isinstance(load, list) else "excluded" if "!" + n in load else "listed" if n in load else "not listed")
' "$KIT/tools" "$TARGET/server.jsonc" "$CCTV_PROVIDER" 2>/dev/null || echo unreadable)"
  prov_running=no
  case " $CLIENT_BEFORE " in *" $CCTV_PROVIDER "*) prov_running=yes ;; esac
  if [ "$prov_running" = no ]; then
    cur_run="$(serverlog_current_run || true)"
    if grep -a -q -E "\[resource:$CCTV_PROVIDER\] started" <<<"$cur_run"; then prov_running=yes; fi
    cur_run=""
  fi
  if [ "$prov_running" = yes ]; then
    log "the CCTV's service: $CCTV_PROVIDER ${prov_ver:+$prov_ver }runs on this server (resources.load: $prov_rule)"
  elif [ -z "$prov_file" ]; then
    log "WARNING: the CCTV's service $CCTV_PROVIDER is not on this server (no resources/.../$CCTV_PROVIDER): the CCTV installs, its six screens stay dark"
  else
    case "$prov_rule" in
      "not listed")
        CCTV_ENABLE=1; CLIENT_EXTRA_OK="$CCTV_PROVIDER"
        log "the CCTV's service: $CCTV_PROVIDER ${prov_ver:+$prov_ver }is on this server (${prov_file#"$TARGET"/}) but not loaded: step 4 lists it in resources.load (r28b), and it must start after the restart" ;;
      excluded) log "WARNING: the CCTV's service $CCTV_PROVIDER is excluded in resources.load (\"!$CCTV_PROVIDER\"): left as it is; the CCTV's six screens stay dark until that rule goes" ;;
      listed) log "WARNING: the CCTV's service $CCTV_PROVIDER is in resources.load but did not start on the running server (its lines in the server log say why): left as it is; the CCTV's screens stay dark" ;;
      *) log "WARNING: resources.load is $prov_rule here: the CCTV's service $CCTV_PROVIDER is not added; the CCTV's screens stay dark unless it loads" ;;
    esac
  fi
fi

# r37.3: a system resource the palace needs: "running (<rule>)" when it runs now (sent to players' games, or started in
# this run's log), else its resources.load rule ("not listed", "listed", "excluded", ...), or "missing" (not on the server)
sys_res_state() {
  local n="$1" f rule run=no cur
  f="$(find "$TARGET/resources" -maxdepth 3 -type f -path "*/$n/open77.lua" 2>/dev/null | head -n 1 || true)"
  case " $CLIENT_BEFORE " in *" $n "*) run=yes ;; esac
  if [ "$run" = no ]; then
    cur="$(serverlog_current_run || true)"
    if grep -a -q -E "\[resource:$n\] started" <<<"$cur"; then run=yes; fi
  fi
  rule="$(python3 -B -c '
import sys
sys.path.insert(0, sys.argv[1])
import jsonc_load_rule as j
load = (j.parse(open(sys.argv[2]).read()).get("resources") or {}).get("load")
n = sys.argv[3]
print("not a list" if not isinstance(load, list) else "excluded" if "!" + n in load else "listed" if n in load else "not listed")
' "$KIT/tools" "$TARGET/server.jsonc" "$n" 2>/dev/null || echo unreadable)"
  if [ "$run" = yes ]; then echo "running (resources.load: $rule)"
  elif [ -z "$f" ]; then echo "missing"
  else echo "$rule"; fi
  return 0
}
if [ "$VOS_KIT" = 1 ]; then
  vos_why=""
  # an open77_vantaos of the server's own (any folder whose manifest names it; the kit's earlier copy is the kit's)
  vos_other="$(find "$TARGET/resources" -maxdepth 4 -type f -name open77.lua -print0 2>/dev/null | xargs -0 -r grep -l -E '^resource "open77_vantaos"' 2>/dev/null | grep -v -x -F "$TARGET/resources/$VOS/open77.lua" | head -n 1 || true)"
  if [ -n "$vos_other" ]; then
    vos_why="the server has an open77_vantaos of its own (${vos_other#"$TARGET"/}): the kit's copy stays out (two resources of one name stop both)"
  else
    for d in "${VOS_DEPS[@]}"; do
      st="$(sys_res_state "$d")"
      case "$st" in
        running*) log "VANTA//OS (r37.3): $d is $st on this server" ;;
        "not listed") VOS_LIST+=("$d"); log "VANTA//OS (r37.3): $d is on this server but not loaded: step 4 lists it in resources.load (Open77's own)" ;;
        *) vos_why="$d, which it needs, is $st on this server"; break ;;
      esac
    done
  fi
  if [ -z "$vos_why" ]; then
    VOS_INSTALL=1
    VOS_CLIENT_OK="$VOS${VOS_LIST[@]+ ${VOS_LIST[*]}}"
    vos_res=()
    for r in "${RESOURCES[@]}"; do [ "$r" = crystal_palace ] && vos_res+=("$VOS"); vos_res+=("$r"); done
    RESOURCES=("${vos_res[@]}")
    log "VANTA//OS (r37.3): $VOS goes in with the palace (resources/$VOS, listed in resources.load): the consoles on the operators' and the security desks"
  else
    log "WARNING: VANTA//OS (r37.3) is not installed: $vos_why -- the palace's desks stand without their consoles; nothing else depends on it"
  fi
fi

# r42: NCART in Night City (above)
if [ "$NCC_KIT" = 1 ]; then
  ncc_other="$(find "$TARGET/resources" -maxdepth 4 -type f -name open77.lua -print0 2>/dev/null | xargs -0 -r grep -l -E '^resource "open77_ncart(_city)?"' 2>/dev/null | grep -v -x -F -e "$TARGET/resources/$NCC/open77.lua" -e "$TARGET/resources/$NCC_PKG/open77.lua" | head -n 1 || true)"
  if [ -n "$ncc_other" ]; then
    log "WARNING: NCART in Night City (r42) is not installed: the server has one of its own (${ncc_other#"$TARGET"/}) and the kit's copy stays out (two resources of one name stop both) -- update that one yourself; the palace's own city trains stand back while it runs"
  else
    NCC_INSTALL=1; NCC_CLIENT_OK="$NCC"
    EXTRA_PKGS+=("$NCC_PKG")
    ncc_res=()
    for r in "${RESOURCES[@]}"; do [ "$r" = crystal_palace ] && ncc_res+=("$NCC_PKG" "$NCC"); ncc_res+=("$r"); done
    RESOURCES=("${ncc_res[@]}")
    ncc_have=""
    [ ! -f "$TARGET/resources/$NCC/open77.lua" ] || ncc_have="$(sed -n 's/^version "\(.*\)"/\1/p' "$TARGET/resources/$NCC/open77.lua" | head -n 1 || true)"
    log "NCART in Night City (r42): $NCC goes in with the palace (resources/$NCC and resources/$NCC_PKG, listed in resources.load)"
    [ -z "$ncc_have" ] || log "NCART in Night City (r42): the $NCC $ncc_have on this server goes to the backup (its own settings with it: resources/$NCC/shared/config.lua)"
  fi
fi

# ---------------------------------------------------------------- 3. backup
BACKUP="$TARGET/.crystal-palace-backup/$TS"
log "step 3/6: backup to $BACKUP"
mkdir -p "$BACKUP/resources"
cp -a "$TARGET/server.jsonc" "$BACKUP/server.jsonc"
for r in "${RESOURCES[@]}"; do
  if [ -e "$TARGET/resources/$r" ]; then cp -a "$TARGET/resources/$r" "$BACKUP/resources/$r"; log "backed up the earlier resources/$r"; fi
done
printf '%s\n' "${RESOURCES[@]}" > "$BACKUP/installed.list"
cp -a "$KIT/rollback.sh" "$BACKUP/"; mkdir -p "$BACKUP/tools"; cp -a "$KIT"/tools/* "$BACKUP/tools/"
BEFORE_STARTED="$(serverlog_current_run | started_count)"
log "resources started by the running server: $BEFORE_STARTED"
# What the join spawn, the shuttle's seats and the landings did on this server since it last started -- the restart
# below wipes the resource's memory, so this is the one place they are reported together (players who joined, how
# they were placed or why not, who sat where, which landing had to be put back).
JOINLINES="$(serverlog_current_run | grep -a -E '\[crystal_palace\] (join|join spawn|cp_spawn|landing|cp_seat)|\[crystal_palace\] travel: player [0-9]+ -> Here|\[crystal_palace\] shuttle #[0-9]+: player [0-9]+ (boards|sits|stands|could not|is no longer|landed|docked)' | redact | tail -n 80 || true)"
if [ -n "$JOINLINES" ]; then
  log "joins, seats and landings on this server since its last start (the last 80 lines, before this restart):"
  printf '%s\n' "$JOINLINES" | sed 's/^/    | /'
else
  log "joins, seats and landings on this server since its last start: no lines (nobody joined or flew, or an older crystal_palace)"
fi
# The lifts the server adopted and the games that showed them synced (0.6.0 and later): the hashes are kept in
# crystal_palace's data/ folder, which step 4 carries over.
LIFTLINES="$(serverlog_current_run | grep -a -E '\[crystal_palace\] lifts: .*(adopted as elevator|kept for the next start|NOT kept|is synced in player|has not received|has no lift with that hash|adoption refused|already adopted by|the world changed)' | redact | tail -n 40 || true)"
if [ -n "$LIFTLINES" ]; then
  log "lifts on this server since its last start (the last 40 lines, before this restart):"
  printf '%s\n' "$LIFTLINES" | sed 's/^/    | /'
fi
# r26b: what the Sky Deck's airlock and the Sky Port's two doors (D028 the gate, D712 the ship's hatch; r25..r26d the
# round doors, r27 Cynosure's airlock doors) did since the server last started -- each cycle, its sounds and steam, the
# games' reports and timings of those doors -- read before the restart wipes the resource's memory
AIRLOCKLINES="$(serverlog_current_run | grep -a -E '\[crystal_palace\] airlock: |\[crystal_palace\] doors: .*(D028|D712|D71[3-6])' | redact | tail -n 80 || true)"
if [ -n "$AIRLOCKLINES" ]; then
  log "the airlock and the Sky Port's doors (D028, D712) on this server since its last start (the last 80 lines, before this restart):"
  printf '%s\n' "$AIRLOCKLINES" | sed 's/^/    | /'
else
  log "the airlock and the Sky Port's doors (D028, D712) on this server since its last start: no lines (nobody used them, or an older crystal_palace)"
fi

PUT_BACK_STARTED=""
put_back() {
  in_main || exit 1
  [ -z "$PUT_BACK_STARTED" ] || fail "$1"
  PUT_BACK_STARTED=1
  trap - ERR
  log "PUTTING IT BACK: $1"
  CP_LOGDIR="$LOGDIR" CP_SYSTEMCTL="$SYSTEMCTL" CP_JOURNALCTL="$JOURNALCTL" CP_WAIT_SECONDS="$WAIT_SECONDS" \
    CP_EXPECT_STARTED="$BEFORE_STARTED" \
    bash "$BACKUP/rollback.sh" "$TARGET" "$UNIT" "$BACKUP" || log "the put-back reported a problem too -- see $LOGDIR"
  fail "$1"
}
trap 'put_back "unexpected error at line $LINENO: $BASH_COMMAND"' ERR

# ---------------------------------------------------------------- 4. install
log "step 4/6: installing ${RESOURCES[*]}"
owner="$(stat -c '%u:%g' "$TARGET/resources")"
for r in "${RESOURCES[@]}"; do
  rm -rf "${TARGET:?}/resources/.$r.cpnew"
  cp -a "$KIT/resources/$r" "$TARGET/resources/.$r.cpnew"
  # a resource's own store (Open77.kvp: crystal_palace keeps the lifts' hashes there) survives the update
  if [ -d "$TARGET/resources/$r/data" ] && [ ! -e "$TARGET/resources/.$r.cpnew/data" ]; then
    cp -a "$TARGET/resources/$r/data" "$TARGET/resources/.$r.cpnew/data"
    log "resources/$r/data carried over ($(find "$TARGET/resources/$r/data" -type f | wc -l) file(s): the resource's Open77.kvp store)"
  fi
  chown -R "$owner" "$TARGET/resources/.$r.cpnew"
  rm -rf "${TARGET:?}/resources/$r"
  mv "$TARGET/resources/.$r.cpnew" "$TARGET/resources/$r"
  log "resources/$r: $(find "$TARGET/resources/$r" -type f | wc -l) file(s), owner $owner"
  python3 -B "$KIT/tools/jsonc_load_rule.py" add "$TARGET/server.jsonc" "$r" || put_back "could not list $r in resources.load"
done
if [ "$CCTV_ENABLE" = 1 ]; then
  if python3 -B "$KIT/tools/jsonc_load_rule.py" add "$TARGET/server.jsonc" "$CCTV_PROVIDER"; then
    echo "$CCTV_PROVIDER" >> "$BACKUP/listed.list"
    log "resources.load: $CCTV_PROVIDER listed (r28b: the CCTV's service, Open77's own)"
  else
    CCTV_ENABLE=0; CLIENT_EXTRA_OK=""
    log "WARNING: could not list $CCTV_PROVIDER in resources.load (above; nothing written): the CCTV's screens stay dark"
  fi
fi
for d in ${VOS_LIST[@]+"${VOS_LIST[@]}"}; do
  python3 -B "$KIT/tools/jsonc_load_rule.py" add "$TARGET/server.jsonc" "$d" || put_back "could not list $d in resources.load (VANTA//OS needs it)"
  echo "$d" >> "$BACKUP/listed.list"
  log "resources.load: $d listed (r37.3: VANTA//OS needs it; Open77's own)"
done
sha256sum "$TARGET/server.jsonc" | cut -d' ' -f1 > "$BACKUP/post-deploy-server.jsonc.sha256"
MAINPID="$("$SYSTEMCTL" show -p MainPID --value "$UNIT" 2>/dev/null || echo 0)"
# r28 fix: the check runs the binary the service runs, found from its process (an op77.258 server is one executable,
# Open77.Server, with no Open77.Server.dll for `dotnet` to run), with the service's environment (tools/checkconfig.py)
check_out="$(python3 -B "$KIT/tools/checkconfig.py" "$MAINPID" "$TARGET" "$DOTNET" "$TARGET/Open77.Server.dll" "$TARGET/server.jsonc" 2>&1 || true)"
redact <<<"$check_out" | sed 's/^/    | /'
{ grep -q 'Configuration valid' <<<"$check_out" && grep -q '^check-config: exit 0' <<<"$check_out"; } ||
  put_back "the server does not accept the new server.jsonc (lines above)"

# ---------------------------------------------------------------- 5. restart + verify
log "step 5/6: restarting $UNIT (up to 90 s to stop)"
serverlog_mark
t0="$(date +%s)"
"$SYSTEMCTL" restart "$UNIT"
log "restart issued after $(( $(date +%s) - t0 )) s"
deadline=$(( $(date +%s) + WAIT_SECONDS )); listening=""; world=""; casino=""; lights=""; skyport=""; travel=""; station=""; sky=""; hotel=""; lifts=""; doors=""
games=""; gamesline=""
# r25: Brendan's line too (kits with server/brendan.lua): on a busy server it can come after the rest
NEED_BRENDAN=0; [ -f "$KIT/resources/crystal_palace/server/brendan.lua" ] && NEED_BRENDAN=1; brendanline=""
# r26: and the airlock's (kits with server/airlock.lua)
NEED_AIRLOCK=0; [ -f "$KIT/resources/crystal_palace/server/airlock.lua" ] && NEED_AIRLOCK=1; airlockline=""
# r28b: and the CCTV's (kits with server/cctv.lua; it logs 1.5 s after the resource starts)
NEED_CCTV=0; [ -f "$KIT/resources/crystal_palace/server/cctv.lua" ] && NEED_CCTV=1; cctvline=""; provline=""
# r28b.2: and the CCTV view's (kits with server/cctv_view.lua; it logs 2 s after the resource starts)
NEED_VIEW=0; [ -f "$KIT/resources/crystal_palace/server/cctv_view.lua" ] && NEED_VIEW=1; viewline=""
# r29: NCART's line (kits with server/ncart.lua) and the extra packages' start lines
NEED_NCART=0; [ -f "$KIT/resources/crystal_palace/server/ncart.lua" ] && NEED_NCART=1; ncartline=""
# r33: NCART in Night City -- the kit's own station count (shared/citycart_data.lua: one "Cnn = { name" a station)
NEED_CITY=0; [ -f "$KIT/resources/crystal_palace/server/citycart.lua" ] && NEED_CITY=1; cityline=""
KIT_CITY_STATIONS="$( { grep -o 'C[0-9][0-9] = { name' "$KIT/resources/crystal_palace/shared/citycart_data.lua" 2>/dev/null || true; } | wc -l | tr -d ' ')"
# r42: open77_ncart's own start and its line (NCART <version>: <n> stations, <n> lines)
nccline=""; nccown=""
ncc_look() {
  [ "$NCC_INSTALL" = 1 ] || return 0
  [ -n "$nccline" ] || nccline="$(grep -a -m1 -E "\[resource:$NCC\] (started|failed)" <<<"$1" || true)"
  [ -n "$nccown" ] || nccown="$(grep -a -m1 -E "\[$NCC\] NCART [0-9.]+: [0-9]+ stations, [0-9]+ lines" <<<"$1" || true)"
}
ncc_seen() { [ "$NCC_INSTALL" = 0 ] || { [ -n "$nccline" ] && [ -n "$nccown" ]; }; }
declare -A PKG_SEEN=()
pkgs_seen() { local r; for r in ${EXTRA_PKGS[@]+"${EXTRA_PKGS[@]}"}; do [ -n "${PKG_SEEN[$r]:-}" ] || return 1; done; return 0; }
pkgs_look() { local r; for r in ${EXTRA_PKGS[@]+"${EXTRA_PKGS[@]}"}; do [ -n "${PKG_SEEN[$r]:-}" ] || PKG_SEEN[$r]="$(grep -a -m1 -E "\[resource:$r\] (started|failed)" <<<"$1" || true)"; done; }
while [ "$(date +%s)" -lt "$deadline" ]; do
  sleep 3
  # a server that cannot start at all exits with one line (r24, seen on the copy: "Server startup failed: Resource
  # pattern 'server/x.lua' matched no files."): show it with the put-back
  "$SYSTEMCTL" is-active --quiet "$UNIT" || { sleep 6; "$SYSTEMCTL" is-active --quiet "$UNIT" || {
    { serverlog_raw | grep -a -E 'startup failed|Unhandled exception|\[(ERR|FTL)\]' || true; } | redact | tail -n 8 | sed 's/^/    | /'
    put_back "$UNIT is not running after the restart (the server's lines above say why)"; }; }
  out="$(serverlog_since_start)"
  [ -n "$listening" ] || listening="$(grep -a -m1 -E 'listening on UDP' <<<"$out" || true)"
  [ -n "$world" ] || world="$(grep -a -m1 -E '\[resource:crystal_palace_world\] (started|failed)' <<<"$out" || true)"
  [ -n "$casino" ] || casino="$(grep -a -m1 -E '\[resource:crystal_palace_casino\] (started|failed)' <<<"$out" || true)"
  [ -n "$lights" ] || lights="$(grep -a -m1 -E '\[resource:crystal_palace_lights\] (started|failed)' <<<"$out" || true)"
  [ -n "$skyport" ] || skyport="$(grep -a -m1 -E '\[resource:crystal_palace_skyport\] (started|failed)' <<<"$out" || true)"
  [ -n "$travel" ] || travel="$(grep -a -m1 -E '\[resource:crystal_palace\] (started|failed)' <<<"$out" || true)"
  [ -n "$station" ] || station="$(grep -a -m1 -E '\[crystal_palace\] started [0-9]' <<<"$out" || true)"
  [ -n "$sky" ] || sky="$(grep -a -m1 -E '\[crystal_palace\] station sky' <<<"$out" || true)"
  [ -n "$hotel" ] || hotel="$(grep -a -m1 -E '\[crystal_palace\] hotel: [0-9]+ rooms' <<<"$out" || true)"
  [ -n "$lifts" ] || lifts="$(grep -a -m1 -E '\[crystal_palace\] lifts: [0-9]+ station lifts' <<<"$out" || true)"
  [ -n "$doors" ] || doors="$(grep -a -m1 -E '\[crystal_palace\] doors: [0-9]+ door\(s\) on the station' <<<"$out" || true)"
  [ -n "$games" ] || games="$(grep -a -m1 -E '\[resource:crystal_palace_games\] (started|failed)' <<<"$out" || true)"
  [ -n "$gamesline" ] || gamesline="$(grep -a -m1 -E '\[crystal_palace_games\] crystal_palace_games [0-9.]+ \(tables ' <<<"$out" || true)"
  [ -n "$brendanline" ] || brendanline="$(grep -a -m1 -E '\[crystal_palace\] brendan: (on|off) -- [0-9]+ machines' <<<"$out" || true)"
  [ -n "$airlockline" ] || airlockline="$(grep -a -m1 -E '\[crystal_palace\] airlock: (on|off) -- [0-9]+ door\(s\)' <<<"$out" || true)"
  [ -n "$cctvline" ] || cctvline="$(grep -a -m1 -E '\[crystal_palace\] cctv: (on|OFF \(config\.cctv\.enabled\)) -- [0-9]+ camera\(s\)' <<<"$out" || true)"
  [ -n "$provline" ] || provline="$(grep -a -m1 -E "\[resource:$CCTV_PROVIDER\] (started|failed)" <<<"$out" || true)"
  [ -n "$viewline" ] || viewline="$(grep -a -m1 -E '\[crystal_palace\] cctv view: (on|OFF \(config\.cctv\.view\.enabled\)) -- [0-9]+ camera\(s\)' <<<"$out" || true)"
  [ -n "$ncartline" ] || ncartline="$(grep -a -m1 -E '\[crystal_palace\] ncart: [0-9.]+: [0-9]+ lines, [0-9]+ stations' <<<"$out" || true)"
  [ -n "$cityline" ] || cityline="$(grep -a -m1 -E '\[crystal_palace\] city: [0-9.]+: [0-9]+ stations, [0-9]+ lines' <<<"$out" || true)"
  pkgs_look "$out"; ncc_look "$out"
  if [ -n "$listening" ] && [ -n "$world" ] && [ -n "$casino" ] && [ -n "$lights" ] && [ -n "$skyport" ] && [ -n "$travel" ] && [ -n "$station" ] && [ -n "$sky" ] && [ -n "$hotel" ] \
     && [ -n "$lifts" ] && [ -n "$doors" ] && [ -n "$games" ] && [ -n "$gamesline" ] \
     && { [ "$NEED_BRENDAN" = 0 ] || [ -n "$brendanline" ]; } && { [ "$NEED_AIRLOCK" = 0 ] || [ -n "$airlockline" ]; } \
     && { [ "$NEED_CCTV" = 0 ] || [ -n "$cctvline" ]; } && { [ "$CCTV_ENABLE" = 0 ] || [ -n "$provline" ]; } \
     && { [ "$NEED_VIEW" = 0 ] || [ -n "$viewline" ]; } && { [ "$NEED_NCART" = 0 ] || [ -n "$ncartline" ]; } \
     && { [ "$NEED_CITY" = 0 ] || [ -n "$cityline" ]; } && pkgs_seen && ncc_seen; then break; fi
  # the server starts resources in resources.load order and STOPS at the first one that fails: no point waiting
  if grep -a -q -E '\[(ERR|FTL)\] Automatic resource start failed' <<<"$out"; then
    log "the server reported a resource that failed to start -- not waiting any longer"; break
  fi
done
sleep 5
out="$(serverlog_since_start)"
[ -n "$listening" ] || listening="$(grep -a -m1 -E 'listening on UDP' <<<"$out" || true)"
[ -n "$world" ] || world="$(grep -a -m1 -E '\[resource:crystal_palace_world\] (started|failed)' <<<"$out" || true)"
[ -n "$casino" ] || casino="$(grep -a -m1 -E '\[resource:crystal_palace_casino\] (started|failed)' <<<"$out" || true)"
[ -n "$lights" ] || lights="$(grep -a -m1 -E '\[resource:crystal_palace_lights\] (started|failed)' <<<"$out" || true)"
[ -n "$skyport" ] || skyport="$(grep -a -m1 -E '\[resource:crystal_palace_skyport\] (started|failed)' <<<"$out" || true)"
[ -n "$travel" ] || travel="$(grep -a -m1 -E '\[resource:crystal_palace\] (started|failed)' <<<"$out" || true)"
[ -n "$station" ] || station="$(grep -a -m1 -E '\[crystal_palace\] started [0-9]' <<<"$out" || true)"
[ -n "$sky" ] || sky="$(grep -a -m1 -E '\[crystal_palace\] station sky' <<<"$out" || true)"
[ -n "$hotel" ] || hotel="$(grep -a -m1 -E '\[crystal_palace\] hotel: [0-9]+ rooms' <<<"$out" || true)"
[ -n "$lifts" ] || lifts="$(grep -a -m1 -E '\[crystal_palace\] lifts: [0-9]+ station lifts' <<<"$out" || true)"
[ -n "$doors" ] || doors="$(grep -a -m1 -E '\[crystal_palace\] doors: [0-9]+ door\(s\) on the station' <<<"$out" || true)"
[ -n "$games" ] || games="$(grep -a -m1 -E '\[resource:crystal_palace_games\] (started|failed)' <<<"$out" || true)"
[ -n "$gamesline" ] || gamesline="$(grep -a -m1 -E '\[crystal_palace_games\] crystal_palace_games [0-9.]+ \(tables ' <<<"$out" || true)"
liftstart="$(grep -a -m1 -E '\[crystal_palace\] lifts: [0-9]+ of [0-9]+ lifts adopted at start' <<<"$out" || true)"
spawnline="$(grep -a -m1 -E '\[crystal_palace\] join spawn: ' <<<"$out" || true)"
shuttleline="$(grep -a -m1 -E '\[crystal_palace\] shuttle: /' <<<"$out" || true)"
seatline="$(grep -a -m1 -E '\[crystal_palace\] shuttle: seats ' <<<"$out" || true)"
landline="$(grep -a -m1 -E '\[crystal_palace\] landing guard: ' <<<"$out" || true)"
ncxline="$(grep -a -m1 -E '\[crystal_palace\] ncx: flights down land at ' <<<"$out" || true)"
leftline="$(grep -a -m1 -E '\[crystal_palace\] left behind: (on|OFF)' <<<"$out" || true)"
monitorline="$(grep -a -m1 -E '\[crystal_palace\] monitor: /' <<<"$out" || true)"
ncdoorsline="$(grep -a -m1 -E "\[crystal_palace\] ncdoors: Night City's doors that ask for a skill: " <<<"$out" || true)"
guardsline="$(grep -a -m1 -E '\[crystal_palace\] guards: ' <<<"$out" || true)"
terrariumline="$(grep -a -m1 -E "\[crystal_palace\] terrarium: [0-9.]+: the animals' clock answers the games" <<<"$out" || true)"
brendanline="$(grep -a -m1 -E '\[crystal_palace\] brendan: (on|off) -- [0-9]+ machines' <<<"$out" || true)"
airlockline="$(grep -a -m1 -E '\[crystal_palace\] airlock: (on|off) -- [0-9]+ door\(s\)' <<<"$out" || true)"
scannersline="$(grep -a -m1 -E '\[crystal_palace\] scanners: (on|off) -- [0-9]+ checkpoint\(s\)' <<<"$out" || true)"
shuttlesline="$(grep -a -m1 -E '\[crystal_palace\] shuttle: [0-9]+ shuttle\(s\), one at each dock' <<<"$out" || true)"
spawndocksline="$(grep -a -m1 -E "\[crystal_palace\] join spawn: joiners take turns between [0-9]+ docks' cabins" <<<"$out" || true)"
# r36: the spawn menu (server/spawn.lua), the palace's music (server/music.lua) and the opera's seats (server/opera.lua)
menuline="$(grep -a -m1 -E '\[crystal_palace\] spawn menu: (on|off)' <<<"$out" || true)"
musicline="$(grep -a -m1 -E '\[crystal_palace\] music: [0-9.]+ (on|OFF)' <<<"$out" || true)"
operaline="$(grep -a -m1 -E '\[crystal_palace\] opera: [0-9]+ seats to sit in' <<<"$out" || true)"
# r37.1: the DJ booth's screens' props (server/djbooth.lua): made 1.5 s after the start (tried again every 5 s while
# Open77's props are not up): its line may come a little after the rest -- up to 9 s more
djline="$(grep -a -m1 -E '\[crystal_palace\] dj booth: [0-9.]+: ' <<<"$out" || true)"
if [ -z "$djline" ] && [ -f "$KIT/resources/crystal_palace/server/djbooth.lua" ]; then
  for _ in 1 2 3; do
    sleep 3
    out="$(serverlog_since_start)"
    djline="$(grep -a -m1 -E '\[crystal_palace\] dj booth: [0-9.]+: ' <<<"$out" || true)"
    [ -z "$djline" ] || break
  done
fi
# r37.3: the palace's seats (benches, the Food Hall's stools), the Food Hall's vendors, Orbital Air's desk, what pays for
# them, and VANTA//OS (open77_vantaos's start, and the consoles crystal_palace places through it 3 s after its start,
# or 1 s after open77_vantaos starts: up to 12 s more)
seatsline="$(grep -a -m1 -E '\[crystal_palace\] seats [0-9.]+: [0-9]+ places to sit' <<<"$out" || true)"
foodline="$(grep -a -m1 -E '\[crystal_palace\] food [0-9.]+: ' <<<"$out" || true)"
flightsline="$(grep -a -m1 -E '\[crystal_palace\] flights [0-9.]+: ' <<<"$out" || true)"
launchline="$(grep -a -m1 -E '\[crystal_palace\] flights [0-9.]+: the launch shows ' <<<"$out" || true)"   # r40: the rocket
rocketline="$(grep -a -m1 -E '\[crystal_palace\] rocket: [0-9.]+: ' <<<"$out" || true)"                        # r42: the rocket ride
moneyline="$(grep -a -m1 -E '\[crystal_palace\] money: ' <<<"$out" || true)"
# r39: the palace's payment check (whether opx_infinity lets it take payments: its EXPORTS.WRITERS)
paycheck="$(grep -a -E '\[crystal_palace\] money: [A-Za-z0-9_]+: writes (ADMITTED|REFUSED)' <<<"$out" | tail -n 1 || true)"
# r37.4: the Sky Studio (server/studio.lua): its start line (where it stands, down at the start, the call point)
studioline="$(grep -a -m1 -E '\[crystal_palace\] studio [0-9.]+: ' <<<"$out" || true)"
vosline="$(grep -a -m1 -E "\[resource:$VOS\] (started|failed)" <<<"$out" || true)"
vantaosline="$(grep -a -m1 -E '\[crystal_palace\] vantaos [0-9.]+: ' <<<"$out" || true)"
vosplaced="$( { grep -a -E '\[crystal_palace\] vantaos: [0-9]+ of [0-9]+ consoles placed' <<<"$out" || true; } | tail -n 1)"
if [ "$VOS_INSTALL" = 1 ] && [ -z "$vosplaced" ]; then
  for _ in 1 2 3 4; do
    sleep 3
    out="$(serverlog_since_start)"
    vosplaced="$( { grep -a -E '\[crystal_palace\] vantaos: [0-9]+ of [0-9]+ consoles placed' <<<"$out" || true; } | tail -n 1)"
    [ -z "$vosplaced" ] || break
  done
  [ -n "$vosline" ] || vosline="$(grep -a -m1 -E "\[resource:$VOS\] (started|failed)" <<<"$out" || true)"
fi
[ -n "$cctvline" ] || cctvline="$(grep -a -m1 -E '\[crystal_palace\] cctv: (on|OFF \(config\.cctv\.enabled\)) -- [0-9]+ camera\(s\)' <<<"$out" || true)"
[ -n "$provline" ] || provline="$(grep -a -m1 -E "\[resource:$CCTV_PROVIDER\] (started|failed)" <<<"$out" || true)"
cctvsetup="$(grep -a -m1 -E '\[crystal_palace\] cctv: set up \(' <<<"$out" || true)"
[ -n "$viewline" ] || viewline="$(grep -a -m1 -E '\[crystal_palace\] cctv view: (on|OFF \(config\.cctv\.view\.enabled\)) -- [0-9]+ camera\(s\)' <<<"$out" || true)"
case "$cctvline" in *"cctv: on -- "*)
  # the set-up follows the start line at once, or the service's start (a service this update listed starts after
  # crystal_palace: the CCTV's first try fails, then it sets up as the service starts): give it up to 15 s more
  for _ in 1 2 3 4 5; do
    [ -z "$cctvsetup" ] || break
    sleep 3
    out="$(serverlog_since_start)"
    cctvsetup="$(grep -a -m1 -E '\[crystal_palace\] cctv: set up \(' <<<"$out" || true)"
  done ;;
esac
[ -n "$cctvsetup" ] || cctvsetup="$(grep -a -m1 -E '\[crystal_palace\] cctv: setting up FAILED: ' <<<"$out" || true)"
[ -n "$ncartline" ] || ncartline="$(grep -a -m1 -E '\[crystal_palace\] ncart: [0-9.]+: [0-9]+ lines, [0-9]+ stations' <<<"$out" || true)"
# r32: each palace line's two tracks (A, B), one train on each (logged right after NCART's start line)
trackline="$(grep -a -m1 -E '\[crystal_palace\] ncart: tracks: ' <<<"$out" || true)"
[ -n "$cityline" ] || cityline="$(grep -a -m1 -E '\[crystal_palace\] city: [0-9.]+: [0-9]+ stations, [0-9]+ lines' <<<"$out" || true)"
pkgs_look "$out"; ncc_look "$out"
AFTER_STARTED="$(started_count <<<"$out")"
log "listening : ${listening:-<not seen>}"
log "world     : ${world:-<not seen>}"
log "casino    : ${casino:-<not seen>}"
log "lights    : ${lights:-<not seen>}"
log "sky port  : ${skyport:-<not seen>}"
for r in ${EXTRA_PKGS[@]+"${EXTRA_PKGS[@]}"}; do log "$r: ${PKG_SEEN[$r]:-<not seen>}"; done
log "travel    : ${travel:-<not seen>}"
log "station   : ${station:-<not seen>}"
log "sky       : ${sky:-<not seen>}"
log "hotel     : ${hotel:-<not seen>}"
log "lifts     : ${lifts:-<not seen>}"
log "lifts now : ${liftstart:-<not seen>}"
log "spawn     : ${spawnline:-<not seen>}"
log "shuttle   : ${shuttleline:-<not seen>}"
log "seats     : ${seatline:-<not seen>}"
log "landing   : ${landline:-<not seen>}"
log "ncx       : ${ncxline:-<not seen>}"
log "left behind: ${leftline:-<not seen>}"
log "monitor   : ${monitorline:-<not seen>}"
log "doors     : ${doors:-<not seen>}"
log "nc doors  : ${ncdoorsline:-<not seen>}"
log "guards    : ${guardsline:-<not seen>}"
log "terrarium : ${terrariumline:-<not seen>}"
log "brendan   : ${brendanline:-<not seen>}"
log "airlock   : ${airlockline:-<not seen>}"
log "scanners  : ${scannersline:-<not seen>}"
log "shuttles  : ${shuttlesline:-<not seen>}"
log "spawn docks: ${spawndocksline:-<not seen>}"
log "spawn menu: ${menuline:-<not seen>}"
log "music     : ${musicline:-<not seen>}"
log "opera     : ${operaline:-<not seen>}"
[ ! -f "$KIT/resources/crystal_palace/server/seats.lua" ] || log "seats r37.3: ${seatsline:-<not seen>}"
[ ! -f "$KIT/resources/crystal_palace/server/food.lua" ] || log "food      : ${foodline:-<not seen>}"
[ ! -f "$KIT/resources/crystal_palace/server/flights.lua" ] || log "flights   : ${flightsline:-<not seen>}"
[ ! -f "$KIT/resources/crystal_palace/server/money.lua" ] || log "money     : ${moneyline:-<not seen>}"
[ "$VOS_INSTALL" = 0 ] || log "vantaos   : ${vosline:-<not seen>}"
[ "$VOS_INSTALL" = 0 ] || log "consoles  : ${vosplaced:-${vantaosline:-<not seen>}}"
[ ! -f "$KIT/resources/crystal_palace/server/djbooth.lua" ] || log "dj booth  : ${djline:-<not seen>}"
log "cctv      : ${cctvline:-<not seen>}"
[ "$CCTV_ENABLE" = 0 ] || log "cctv svc  : ${provline:-<not seen>}"
log "cctv set up: ${cctvsetup:-<not seen>}"
[ "$NEED_VIEW" = 0 ] || log "cctv view : ${viewline:-<not seen>}"
[ "$NEED_NCART" = 0 ] || log "ncart     : ${ncartline:-<not seen>}"
[ "$NEED_NCART" = 0 ] || log "ncart trks: ${trackline:-<not seen>}"
[ "$NEED_CITY" = 0 ] || log "city ncart: ${cityline:-<not seen>}"
[ "$NCC_INSTALL" = 0 ] || log "$NCC: ${nccline:-<not seen>}"
[ "$NCC_INSTALL" = 0 ] || log "city lines: ${nccown:-<not seen>}"
log "games     : ${games:-<not seen>}"
log "tables    : ${gamesline:-<not seen>}"
log "resources started: $AFTER_STARTED (before: $BEFORE_STARTED)"
# A resource that fails to start ("[ERR] Automatic resource start failed: ...") also keeps every resource after it in
# resources.load down, so it is named first, whichever resource it is.
startfail="$(grep -a -E '\[(ERR|FTL)\] Automatic resource start failed|\[(ERR|FTL)\] .*crystal_palace' <<<"$out" | redact || true)"
if [ -n "$startfail" ]; then
  printf '%s\n' "$startfail" | tail -n 10 | sed 's/^/    | /'
  put_back "the server could not start a resource (lines above), so only $AFTER_STARTED of $BEFORE_STARTED resources run"
fi
# Lua errors are logged as "[INF] [resource:<name>] script error: ..." (and load/reload failures as [ERR]) -- any
# from the station's resources undo the deploy. Checked before the modules' own start lines (r25): a module that
# failed to load shows its error here, not only its missing line below.
errs="$(grep -a -E '\[resource:crystal_palace(_world|_casino|_lights|_skyport|_ncart|_xmas|_theater|_games)?\] script error|\[(ERR|FTL)\] \[resource:crystal_palace(_world|_casino|_lights|_skyport|_ncart|_xmas|_theater|_games)?\]' <<<"$out" | redact || true)"
[ -z "$errs" ] || { printf '%s\n' "$errs" | tail -n 20 | sed 's/^/    | /'; put_back "the station's resources logged errors (lines above)"; }
if [ "$NCC_INSTALL" = 1 ]; then
  ncc_errs="$(grep -a -E "\[resource:$NCC(_city)?\] script error|\[(ERR|FTL)\] \[resource:$NCC(_city)?\]" <<<"$out" | redact || true)"
  [ -z "$ncc_errs" ] || { printf '%s\n' "$ncc_errs" | tail -n 20 | sed 's/^/    | /'; put_back "NCART in Night City ($NCC) logged errors (lines above)"; }
fi
if [ "$VOS_INSTALL" = 1 ]; then
  vos_errs="$(grep -a -E "\[resource:$VOS\] script error|\[(ERR|FTL)\] \[resource:$VOS\]" <<<"$out" | redact || true)"
  [ -z "$vos_errs" ] || { log "WARNING: $VOS logged errors (kept: the palace does not depend on it):"; printf '%s\n' "$vos_errs" | tail -n 8 | sed 's/^/    | /'; }
fi
[ -n "$listening" ] || put_back "the server did not report listening within ${WAIT_SECONDS}s"
grep -q 'started' <<<"$world" || put_back "crystal_palace_world did not start"
grep -q 'started' <<<"$casino" || put_back "crystal_palace_casino did not start"
grep -q 'started' <<<"$lights" || put_back "crystal_palace_lights did not start"
grep -q 'started' <<<"$skyport" || put_back "crystal_palace_skyport did not start"
for r in ${EXTRA_PKGS[@]+"${EXTRA_PKGS[@]}"}; do grep -q 'started' <<<"${PKG_SEEN[$r]:-}" || put_back "$r did not start"; done
[ "$VOS_INSTALL" = 0 ] || grep -q 'started' <<<"$vosline" || put_back "$VOS did not start (VANTA//OS, r37.3)"
[ "$NCC_INSTALL" = 0 ] || grep -q 'started' <<<"$nccline" || put_back "$NCC did not start (NCART in Night City, r42)"
grep -q 'started' <<<"$travel" || put_back "crystal_palace did not start"
grep -q 'started' <<<"$games" || put_back "crystal_palace_games did not start"
# the table games' start line names how many tables they run: no line = it failed to load; another count = another
# table list than the kit's
[ -n "$gamesline" ] || put_back "crystal_palace_games did not log its start line (a server script failed to load?)"
RUN_TABLES="$(sed -n 's/.*\[crystal_palace_games\] crystal_palace_games [0-9.]* (tables [^)]*): \([0-9][0-9]*\) tables.*/\1/p' <<<"$gamesline" | head -n 1)"
[ "${RUN_TABLES:-x}" = "$KIT_TABLES" ] || put_back "crystal_palace_games runs ${RUN_TABLES:-?} tables, the kit has $KIT_TABLES ($KIT_TABLE_ROWS in its table list and $KIT_SLOTS slot machines)"
# ...and names the games whose scripts loaded: a game that failed to load is named MISSING (its tables stay closed)
# r22: ...and how many of them seat VIP members only (the VIP rooms'): another count = another table list
if [ "${KIT_VIP_TABLES:-0}" -gt 0 ]; then
  RUN_VIP_TABLES="$(sed -n 's/.* tables (\([0-9][0-9]*\) for VIP members).*/\1/p' <<<"$gamesline" | head -n 1)"
  [ "${RUN_VIP_TABLES:-x}" = "$KIT_VIP_TABLES" ] || put_back "crystal_palace_games keeps ${RUN_VIP_TABLES:-?} tables for VIP members, the kit's table list has $KIT_VIP_TABLES"
fi
case "$gamesline" in *MISSING*) put_back "crystal_palace_games could not load every game: MISSING${gamesline##*MISSING}" ;; esac
grep -qF "games: ${KIT_GAMES}" <<<"$gamesline" \
  || put_back "crystal_palace_games does not name every game of the kit's table list (${KIT_GAMES}) in its start line: ${gamesline##*games: }"
# r29: NCART's module logs its lines and stations when it loads: no line = server/ncart.lua failed; another count =
# another station list than the kit's
if [ "$NEED_NCART" = 1 ]; then
  [ -n "$ncartline" ] || put_back "crystal_palace's NCART module did not log its start line (server/ncart.lua failed to load?)"
  RUN_NCART_STATIONS="$(sed -n 's/.* ncart: [0-9.]*: [0-9]* lines, \([0-9][0-9]*\) stations.*/\1/p' <<<"$ncartline" | head -n 1)"
  [ "${RUN_NCART_STATIONS:-x}" = "$KIT_NCART_STATIONS" ] || put_back "NCART runs ${RUN_NCART_STATIONS:-?} stations, the kit's station list has $KIT_NCART_STATIONS"
fi
# r33: NCART in Night City logs its stations and lines when it loads: no line = server/citycart.lua (or its data) failed
if [ "$NEED_CITY" = 1 ]; then
  [ -n "$cityline" ] || put_back "crystal_palace's NCART in Night City did not log its start line (server/citycart.lua failed to load?)"
  RUN_CITY_STATIONS="$(sed -n 's/.* city: [0-9.]*: \([0-9][0-9]*\) stations, .*/\1/p' <<<"$cityline" | head -n 1)"
  [ "${RUN_CITY_STATIONS:-x}" = "$KIT_CITY_STATIONS" ] || put_back "NCART in Night City runs ${RUN_CITY_STATIONS:-?} stations, the kit's data has $KIT_CITY_STATIONS"
fi
# r42: ...and so does open77_ncart, which runs the city's trains now: the same stations as the palace's own data (the spawn
# menu's places, /citycart); the palace's copy stands back for it (it says so as open77_ncart starts)
if [ "$NCC_INSTALL" = 1 ]; then
  [ -n "$nccown" ] || put_back "$NCC did not log its stations and lines (its server scripts failed to load?)"
  RUN_NCC_STATIONS="$(sed -n 's/.* NCART [0-9.]*: \([0-9][0-9]*\) stations, .*/\1/p' <<<"$nccown" | head -n 1)"
  [ "${RUN_NCC_STATIONS:-x}" = "$KIT_CITY_STATIONS" ] || put_back "$NCC runs ${RUN_NCC_STATIONS:-?} stations, the kit's data has $KIT_CITY_STATIONS"
  nccback="$(grep -a -m1 -E '\[crystal_palace\] city: .*stands? back' <<<"$out" || true)"
  if [ -n "$nccback" ]; then log "NCART in Night City (r42): ${nccown##*] NCART } -- ${nccback##*] city: }"
  else log "WARNING: NCART in Night City (r42) runs, but crystal_palace did not say that its own city trains stand back: two sets of trains may be drawn (/cp_city says who runs)"; fi
fi
# crystal_palace's own start line comes from its onResourceStart handler: no line = the handler failed.
[ -n "$station" ] || put_back "crystal_palace did not log its own start line (its start handler failed?)"
# the Grand Hotel's module (server/hotel.lua) logs its room count when it loads: no line = it failed to load.
[ -n "$hotel" ] || put_back "crystal_palace's hotel module did not log its rooms (server/hotel.lua failed to load?)"
# the lifts module (server/lifts.lua) logs the station's lifts when it loads: no line = it failed to load.
[ -n "$lifts" ] || put_back "crystal_palace's lifts module did not log its start line (server/lifts.lua failed to load?)"
case "$lifts" in
  *"network elevators on"*) log "lifts: the server adopts the station's lifts as games report them (one lift for everyone)" ;;
  *) log "WARNING: the station's lifts are not synced on this server (${lifts}): every game runs its own copy" ;;
esac
# the join spawn (server/spawn.lua) and the shuttle (server/shuttle.lua) log their settings at start: no line = no module.
[ -n "$spawnline" ] || put_back "crystal_palace's join spawn did not log its start line (server/spawn.lua failed to load?)"
[ -n "$shuttleline" ] || put_back "crystal_palace's shuttle did not log its start line (server/shuttle.lua failed to load?)"
# r28c.1: a player moved off the station by something that is not the palace (an admin's /send keeps the bucket they are
# in, so does a respawn after a death on the station) is put back in Night City's bucket: its line comes from the start
# handler (server/main.lua) after the landing guard's -- none = the handler failed there
if grep -q 'leftBehind' "$KIT/resources/crystal_palace/shared/config.lua"; then
  [ -n "$leftline" ] || put_back "crystal_palace did not log its left-behind line (r28c.1: its start handler failed after the landing guard's line?)"
  case "$leftline" in
    *"left behind: on"*) log "players left behind (r28c.1): ${leftline##*left behind: }" ;;
    *) log "WARNING: a player moved off the station by something else (an admin's /send, a respawn) keeps the palace's bucket in Night City: config.leftBehind.enabled is false" ;;
  esac
fi
# the live staff monitor (server/monitor.lua) logs its command and operator desks at start: no line = no module.
[ -n "$monitorline" ] || put_back "crystal_palace's staff monitor did not log its start line (server/monitor.lua failed to load?)"
# the doors (server/doors.lua, r17) log how many doors the station has: no line = no module; another count = the
# server runs another station list than the kit's
[ -n "$doors" ] || put_back "crystal_palace's doors did not log their start line (server/doors.lua failed to load?)"
RUN_DOORS="$(sed -n 's/.*\[crystal_palace\] doors: \([0-9][0-9]*\) door(s) on the station.*/\1/p' <<<"$doors" | head -n 1)"
[ "${RUN_DOORS:-x}" = "$KIT_DOORS" ] || put_back "crystal_palace runs ${RUN_DOORS:-?} doors, the kit's station list has $KIT_DOORS"
# r22: the guards line (crystal_palace's start, from config.guards and the station list): a guarded sector whose guard
# has no settings would be open to everyone; the VIP rooms' guard must hold the kit's VIP rooms
if [ "${KIT_VIP_SECTORS:-0}" -gt 0 ]; then
  [ -n "$guardsline" ] || put_back "crystal_palace did not log its guards line (its start handler failed?)"
  case "$guardsline" in *"NO SETTINGS"*) put_back "guarded sectors without their guard's settings would be open to everyone: ${guardsline##*open to everyone: }" ;; esac
  case "$guardsline" in *" vip $KIT_VIP_SECTORS (out)"*) log "VIP rooms: $KIT_VIP_SECTORS, for the crystal_palace.vip permission (staff and admins too); a guest who gets in is walked back out" ;;
    *) put_back "crystal_palace's guards line does not give the VIP rooms' guard the kit's $KIT_VIP_SECTORS rooms: ${guardsline##*guards: }" ;; esac
fi
# r23: the Terrarium's clock (server/terrarium.lua) logs the animals it serves: no line = no module; other counts =
# another station list than the kit's
if [ -f "$KIT/resources/crystal_palace/server/terrarium.lua" ]; then
  [ -n "$terrariumline" ] || put_back "crystal_palace's Terrarium clock did not log its start line (server/terrarium.lua failed to load?)"
  case "$terrariumline" in
    *"the Terrarium's animals: $KIT_SNAKES snakes, $KIT_IGUANAS iguanas"*) log "the Terrarium: $KIT_SNAKES snakes and $KIT_IGUANAS iguanas, on the server's clock" ;;
    *) put_back "crystal_palace's Terrarium does not run the kit's $KIT_SNAKES snakes and $KIT_IGUANAS iguanas: ${terrariumline##*animals: }" ;;
  esac
  case "$terrariumline" in *"no iguana model"*) log "WARNING: no iguana model in this build: the iguanas stay in" ;; esac
fi
# r25: Brendan (server/brendan.lua) logs his machines as he loads (waited for above, like the others): no line = no
# module (its last lines are shown); another count = another station list than the kit's; his chat not listening = he
# still answers the menu and /brendan (a warning)
if [ -f "$KIT/resources/crystal_palace/server/brendan.lua" ]; then
  if [ -z "$brendanline" ]; then
    log "crystal_palace's last lines since the start:"
    { grep -a -E '\[resource:crystal_palace\]' <<<"$out" || true; } | redact | tail -n 12 | sed 's/^/    | /'
    put_back "crystal_palace's Brendan did not log his start line within ${WAIT_SECONDS}s (server/brendan.lua failed to load?)"
  fi
  case "$brendanline" in
    *"brendan: on -- $KIT_BRENDANS machines,"*) log "Brendan: $KIT_BRENDANS machines talk (the menu, the chat, a free drink)" ;;
    *"brendan: off -- $KIT_BRENDANS machines,"*) log "WARNING: Brendan is OFF in this config (config.brendan.enabled): ${brendanline}" ;;
    *) put_back "crystal_palace's Brendan does not run the kit's $KIT_BRENDANS machines: ${brendanline##*brendan: }" ;;
  esac
  case "$brendanline" in *"chat listening "*) ;; *) log "WARNING: Brendan does not hear the chat (${brendanline##*chat }): he answers his menu and /brendan only" ;; esac
  # r26c: his voice -- every line with its clip, as many as the kit carries
  if [ "$KIT_BRENDAN_CLIPS" -gt 0 ]; then
    case "$brendanline" in
      *"voice: $KIT_BRENDAN_CLIPS of $KIT_BRENDAN_CLIPS lines spoken ("*)
        case "$brendanline" in
          *"NO clip for"*) put_back "Brendan has lines without a clip: ${brendanline##*NO clip for }" ;;
          *) log "Brendan speaks: all $KIT_BRENDAN_CLIPS of his lines -- ${brendanline##*bubbles within * m; }" ;;
        esac ;;
      *"voice OFF in the config"*) log "WARNING: Brendan's voice is OFF in this config (config.brendan.voice): bubbles and chat only" ;;
      *) put_back "crystal_palace's Brendan does not speak the kit's $KIT_BRENDAN_CLIPS clips: ${brendanline##*bubbles within * m; }" ;;
    esac
  fi
fi
# r26: the Sky Deck's airlock (server/airlock.lua) logs its doors as it loads (waited for above): no line = no module
# (crystal_palace's last lines are shown); another count = another config than the kit's; a server without package
# audio or without the effects registry still cycles the door, silently or without steam (a warning each)
if [ -f "$KIT/resources/crystal_palace/server/airlock.lua" ]; then
  if [ -z "$airlockline" ]; then
    log "crystal_palace's last lines since the start:"
    { grep -a -E '\[resource:crystal_palace\]' <<<"$out" || true; } | redact | tail -n 12 | sed 's/^/    | /'
    put_back "crystal_palace's airlock did not log its start line within ${WAIT_SECONDS}s (server/airlock.lua failed to load?)"
  fi
  case "$airlockline" in
    *"airlock: on -- $KIT_AIRLOCKS door(s):"*) log "the airlock: $KIT_AIRLOCKS door(s) cycle with steam and the announcer (${airlockline##*door(s): })" ;;
    *"airlock: off -- $KIT_AIRLOCKS door(s):"*) log "WARNING: the airlock is OFF in this config (config.airlock.enabled): ${airlockline}" ;;
    *) put_back "crystal_palace's airlock does not run the kit's $KIT_AIRLOCKS airlock(s): ${airlockline##*airlock: }" ;;
  esac
  case "$airlockline" in *"NO Play3DSound"*) log "WARNING: this server has no package audio (Play3DSound): the airlock cycles without its sounds and announcer" ;; esac
  # r26b: the games play the sounds on the server's cue (config airlock.audio = "client"), or the server does ("server")
  case "$airlockline" in
    *"which this server does not have"*) log "WARNING: config airlock.audio asks for the server's Play3DSound, which this server does not have: each game plays the airlock's sounds instead" ;;
    *"sounds each game's own"*) log "the airlock's sounds: each game plays them on the server's cue (the announcer as the station's PA, the machine at the door; the games log what they played)" ;;
    *"sounds the server's Play3DSound"*) log "the airlock's sounds: the server plays them (config airlock.audio = server, r26's way)" ;;
  esac
  case "$airlockline" in *"NO Open77.effects"*) log "WARNING: this server has no effects registry (Open77.effects): the airlock cycles without its steam" ;; esac
  # r27: Cynosure's airlock door -- the steam comes out of the door's own crevices (config airlock.steam sides/top/bottom)
  if grep -q -E '^ *sides = \{ across = ' "$KIT/resources/crystal_palace/shared/config.lua"; then
    case "$airlockline" in
      *"out of the door's crevices"*)
        log "the airlock's steam: out of the door's crevices -- $(grep -o -E '[0-9]+ jets: [^;]*; [0-9]+ vapour' <<<"$airlockline" | head -n 1)" ;;
      *) log "WARNING: the airlock's start line does not say its steam comes out of the door's crevices (an older server/airlock.lua?): ${airlockline##*: }" ;;
    esac
  fi
fi
# r27b: the slow doors (the Sky Port's two Cynosure airlock doors) followed in every game -- their start line says so
if grep -q -E '^ *slow = \{ ' "$KIT/resources/crystal_palace/shared/config.lua"; then
  slowline="$(grep -a -m1 -E '\[crystal_palace\] doors: slow doors \(r27b\): ' <<<"$out" || true)"
  case "$slowline" in
    "") log "WARNING: crystal_palace did not log its slow doors (r27b): the Sky Port's airlock doors may not be followed in every game" ;;
    *"WARNING"*) log "WARNING: the slow doors' line: ${slowline##*] doors: }" ;;
    *) log "the Sky Port's airlock doors in every game (r27b): ${slowline##*] doors: slow doors (r27b): }" ;;
  esac
fi
# r28: the Sky Port's arrival checkpoints (server/scanners.lua): one per dock of the kit's station list; the three
# shuttles; the join spawn taking turns between the docks
if [ -f "$KIT/resources/crystal_palace/server/scanners.lua" ]; then
  [ -n "$scannersline" ] || put_back "crystal_palace's checkpoint scanners did not log their start line (server/scanners.lua failed to load?)"
  RUN_CHECKPOINTS="$(sed -n 's/.*scanners: \(on\|off\) -- \([0-9][0-9]*\) checkpoint(s).*/\2/p' <<<"$scannersline" | head -n 1)"
  [ "${RUN_CHECKPOINTS:-0}" = "${KIT_DOCKS:-0}" ] || put_back "crystal_palace's scanners run ${RUN_CHECKPOINTS:-no} checkpoint(s), the kit's station list has ${KIT_DOCKS:-0} dock(s)"
  case "$scannersline" in
    *"scanners: on"*) log "the Sky Port's checkpoints (r28): $RUN_CHECKPOINTS, scan and log -- ${scannersline##*; a look every }" ;;
    *) log "WARNING: the Sky Port's checkpoint scanners are OFF in this config (config.scanners.enabled)" ;;
  esac
  case "$scannersline" in *"NO Open77.effects"*) log "WARNING: this server has no effects registry (Open77.effects): the scanners scan and log without their light" ;; esac
  case "$shuttlesline" in
    "") log "WARNING: crystal_palace did not log its shuttles (r28: one at each dock)" ;;
    *) log "shuttles (r28): ${shuttlesline##*shuttle: }" ;;
  esac
  case "$spawndocksline" in
    "")
      case "$spawnline" in
        *"join spawn: off"*) log "the join spawn is off (r36: every joiner is offered the spawn menu instead)" ;;
        *) log "the join spawn: one dock (config.spawn.docks off, or the spawn point is not at the Sky Port)" ;;
      esac ;;
    *) log "the join spawn (r28): ${spawndocksline##*join spawn: }" ;;
  esac
fi
# r36: the spawn menu, the palace's music and the opera's seats log their start lines: none = that module did not load.
# The rest of the palace runs without them: a warning each, not undone
if [ -f "$KIT/resources/crystal_palace/client/spawn.lua" ]; then
  case "$menuline" in
    *"spawn menu: on"*) log "the spawn menu (r36): ${menuline##*spawn menu: on -- }" ;;
    "") log "WARNING: crystal_palace did not log its spawn menu line (r36, server/spawn.lua): joiners may not be offered the menu" ;;
    *) log "the spawn menu (r36): ${menuline##*spawn menu: }" ;;
  esac
fi
if [ -f "$KIT/resources/crystal_palace/server/music.lua" ]; then
  case "$musicline" in
    *" on: "*) log "the palace's music (r36): ${musicline##*music: }" ;;
    "") log "WARNING: crystal_palace's music did not log its start line (server/music.lua failed to load?): the speakers stay quiet" ;;
    *) log "WARNING: the palace's music is OFF in this config (config.music.enabled): ${musicline##*music: }" ;;
  esac
fi
# r37.1: the DJ booth's screens drawn the TV rooms' way need the server's three props; without them every game draws the
# screens as world screens (r37's way): a warning, not undone
if [ -f "$KIT/resources/crystal_palace/server/djbooth.lua" ]; then
  case "$djline" in
    *": 3 of 3 anchor(s) "*"the Sky Studio's pit"*) log "the DJ booth's screens (r37.5): live the TV rooms' way, riding the Sky Studio (${djline##*dj booth: })" ;;
    *": 3 of 3 anchor(s) "*) log "the DJ booth's screens (r37.1): ${djline##*dj booth: }" ;;
    *"no anchors and no world screens"*) log "the DJ booth's screens (r37.3): ${djline##*dj booth: }" ;;
    *"no anchors (config.djBooth.media = false)"*) log "the DJ booth's screens (r37.4): world screens riding the Sky Studio (${djline##*dj booth: })" ;;
    "") log "WARNING: crystal_palace's DJ booth logged no line in 9 s (server/djbooth.lua failed to load?): the games draw the booth's screens as world screens" ;;
    *) log "WARNING: the DJ booth's screens: ${djline##*dj booth: } -- the games draw a screen without its prop as a world screen" ;;
  esac
fi
if [ -f "$KIT/resources/crystal_palace/server/studio.lua" ]; then
  case "$studioline" in
    *"the Sky Studio at "*"follows it"*"a glass door"*) log "the Sky Studio (r37.6): ${studioline##*] studio }" ;;
    *"the Sky Studio at "*"the control post inside"*) log "the Sky Studio (r37.5): ${studioline##*] studio }" ;;
    *"the Sky Studio at "*) log "the Sky Studio (r37.4): ${studioline##*] studio }" ;;
    "") log "WARNING: crystal_palace's Sky Studio did not log its start line (r37.4, server/studio.lua): it stays down in its pit" ;;
    *) log "WARNING: the Sky Studio (r37.4): ${studioline##*] studio }" ;;
  esac
fi
if [ -f "$KIT/resources/crystal_palace/server/seats.lua" ]; then
  case "$seatsline" in
    "") log "WARNING: crystal_palace's seats did not log their start line (r37.3, server/seats.lua): nobody can sit on the benches or the Food Hall's stools" ;;
    *"chairs in the Sky Studio"*) log "the palace's seats (r37.6, the Sky Studio's chairs): ${seatsline##*] seats }" ;;
    *) log "the palace's seats (r37.3): ${seatsline##*] seats }" ;;
  esac
fi
if [ -f "$KIT/resources/crystal_palace/server/food.lua" ]; then
  case "$foodline" in
    "") log "WARNING: crystal_palace's Food Hall did not log its start line (r37.3, server/food.lua): its vendors sell nothing" ;;
    *) log "the Food Hall's vendors (r37.3): ${foodline##*] food }" ;;
  esac
fi
if [ -f "$KIT/resources/crystal_palace/server/flights.lua" ]; then
  case "$flightsline" in
    "") log "WARNING: crystal_palace's Orbital Air desk did not log its start line (r37.3, server/flights.lua): no flights to the palace" ;;
    *) log "Orbital Air (r37.3): ${flightsline##*] flights }" ;;
  esac
  case "$launchline" in
    *"Orbital Air's rocket on the mount"*) log "the launch (r40): ${launchline##*: the launch shows }" ;;
    "") ;;
    *) log "WARNING: the launch (r40): ${launchline##*: the launch shows } -- check config.flights.rocket" ;;
  esac
fi
if [ -f "$KIT/resources/crystal_palace/server/rocket.lua" ]; then
  case "$rocketline" in
    *": the ship's way "*) log "the rocket ride (r42): ${rocketline##*] rocket: }" ;;
    "") log "WARNING: crystal_palace's rocket ride did not log its start line (r42, server/rocket.lua): flights go the old way" ;;
    *) log "WARNING: the rocket ride (r42): ${rocketline##*] rocket: }" ;;
  esac
fi
if [ -f "$KIT/resources/crystal_palace/server/money.lua" ]; then
  case "$moneyline" in
    *"paid from free ("*) log "WARNING: the palace's purchases (r37.3): ${moneyline##*money: } -- food and flights cost nothing here" ;;
    *"(started;"*|*"(running;"*|*"(discovered;"*|*"(starting;"*) log "the palace's purchases (r37.3): ${moneyline##*money: } -- opx_infinity takes money only for the resources in its EXPORTS.WRITERS (config/server.lua): crystal_palace must be one of them, else every sale is refused (each refusal says so in this log)" ;;
    "") log "WARNING: crystal_palace's purchases did not log their start line (r37.3, server/money.lua)" ;;
    *) log "WARNING: the palace's purchases (r37.3): ${moneyline##*money: } -- the RP framework is not running: nothing is sold until it does" ;;
  esac
fi
case "$paycheck" in
  *"writes ADMITTED"*) log "the palace's payment check (r39): ${paycheck##*money: }" ;;
  *"writes REFUSED"*) log "the palace's payment check (r39): ${paycheck##*money: } -- purchases are refused until crystal_palace is in opx_infinity's EXPORTS.WRITERS" ;;
  *) [ ! -f "$KIT/resources/crystal_palace/server/money.lua" ] || log "the palace's payment check (r39): not logged yet (it waits for opx_infinity to run; /cp_money asks again)" ;;
esac
if [ "$VOS_INSTALL" = 1 ]; then
  if [[ "$vosplaced" =~ vantaos:\ ([0-9]+)\ of\ ([0-9]+)\ consoles\ placed ]] && [ "${BASH_REMATCH[1]}" = "${BASH_REMATCH[2]}" ]; then
    log "VANTA//OS (r37.3): ${vosplaced##*vantaos: } -- ${vantaosline##*] vantaos }"
  else
    log "WARNING: VANTA//OS's consoles (r37.3): ${vosplaced:-${vantaosline:-crystal_palace logged nothing about them}} (/cp_vantaos place tries again)"
  fi
fi
if [ -f "$KIT/resources/crystal_palace/server/opera.lua" ]; then
  case "$operaline" in
    "") log "WARNING: crystal_palace's opera seats did not log their start line (server/opera.lua failed to load?): nobody can sit down in the opera" ;;
    *) log "the opera's seats (r36): ${operaline##*opera: }" ;;
  esac
fi
# r28b: the palace's CCTV (server/cctv.lua): the kit's cameras, live on the dome's video-wall screens through Open77's
# remote camera service (open77_remote_camera, a system resource). The counts must be the kit's (else put back); a
# server without the service is a warning, not undone: the screens stay dark, nothing else depends on them
if [ "$NEED_CCTV" = 1 ]; then
  [ -n "$cctvline" ] || put_back "crystal_palace's CCTV did not log its start line (server/cctv.lua failed to load?)"
  if [ "$CCTV_ENABLE" = 1 ]; then
    case "$provline" in
      *"] started"*) log "the CCTV's service $CCTV_PROVIDER, listed by this update, started: ${provline##*] }" ;;
      *) put_back "the CCTV's service $CCTV_PROVIDER, listed by this update, did not start (${provline:-no start line})" ;;
    esac
  fi
  RUN_CAMS="$(sed -n 's/.*cctv: [^-]* -- \([0-9][0-9]*\) camera(s).*/\1/p' <<<"$cctvline" | head -n 1)"
  RUN_SCREENS="$(sed -n 's/.*; \([0-9][0-9]*\) screen(s) on the monitoring office.*/\1/p' <<<"$cctvline" | head -n 1)"
  { [ "${RUN_CAMS:-0}" = "${KIT_CCTV_CAMERAS:-0}" ] && [ "${RUN_SCREENS:-0}" = "${KIT_CCTV_SCREENS:-0}" ]; } ||
    put_back "crystal_palace's CCTV runs ${RUN_CAMS:-no} camera(s) and ${RUN_SCREENS:-no} screen(s), the kit's station list has ${KIT_CCTV_CAMERAS:-0} and ${KIT_CCTV_SCREENS:-0}"
  case "$cctvline" in
    *"cctv: OFF"*) log "WARNING: the CCTV is OFF in this config (config.cctv.enabled): the dome's CCTV screens stay dark" ;;
    *)
      case "$cctvsetup" in
        *"cctv: set up ("*) log "the palace's CCTV (r28b): ${cctvsetup##*cctv: set up }" ;;
        *"FAILED"*) log "WARNING: the CCTV is on but its live feeds are not: ${cctvsetup##*cctv: } -- the dome's six CCTV screens need Open77's remote camera service (open77_remote_camera, a system resource that comes with the server) running: it is in resources/system but not started, or not there at all; the rest of the palace does not depend on it" ;;
        *) log "WARNING: the CCTV did not say it set its cameras up: ${cctvline##*cctv: }" ;;
      esac ;;
  esac
  case "$cctvsetup" in *"(refused: "*) log "WARNING: the remote camera service refused some of the CCTV's cameras or screens (above): those stay dark" ;; esac
fi
# r28b.2: the CCTV view (any camera full screen, in any game: the player's own view at its lens) logs its start line;
# every camera must have its body spot (where a far camera's watcher waits, from the kit's station list)
if [ "$NEED_VIEW" = 1 ]; then
  [ -n "$viewline" ] || put_back "crystal_palace's CCTV view did not log its start line (server/cctv_view.lua failed to load?)"
  VIEW_CAMS="$(sed -n 's/.*cctv view: [^-]* -- \([0-9][0-9]*\) camera(s), \([0-9][0-9]*\) with a body spot.*/\1 \2/p' <<<"$viewline" | head -n 1)"
  [ "$VIEW_CAMS" = "${KIT_CCTV_CAMERAS:-0} ${KIT_CCTV_CAMERAS:-0}" ] ||
    put_back "crystal_palace's CCTV view runs ${VIEW_CAMS:-no} camera(s) / body spot(s), the kit's station list has ${KIT_CCTV_CAMERAS:-0}"
  case "$viewline" in
    *"cctv view: OFF"*) log "WARNING: the CCTV view is OFF in this config (config.cctv.view.enabled)" ;;
    *) log "the CCTV view (r28b.2): ${viewline##*cctv view: }" ;;
  esac
fi
# Night City's doors that ask for a skill (server/ncdoors.lua, r19) log their settings at start: no line = no module
if [ -f "$KIT/resources/crystal_palace/server/ncdoors.lua" ]; then
  [ -n "$ncdoorsline" ] || put_back "crystal_palace's Night City doors did not log their start line (server/ncdoors.lua failed to load?)"
  case "$ncdoorsline" in
    *"skill: on "*) log "Night City's doors: players can force a shut door that asks for a skill (F by default)" ;;
    *) log "WARNING: forcing Night City's doors is OFF in this config (config.ncDoors.enabled): ${ncdoorsline}" ;;
  esac
fi
# seats need the platform's chair posture (Open77.animations.playAt): without it flights still run, standing
case "$seatline" in *"seats on"*) ;; *) log "WARNING: the shuttle's seats are not on (${seatline:-no seats line}): flights run standing" ;; esac
# r24: the world packages the launcher installs before the game starts -- the server names each one it serves as a
# required mod ("Resource '<r>' preloads '<zip>' as required mod '<r>-assets' (<n> bytes, sha256=<h>)"): it should
# be the kit's zip. Reported (a warning if not), not undone: the packages' own resources started (checked above).
for r in "${RESOURCES[@]}"; do
  z="$(sed -n 's/^preload_mod "\(.*\)"$/\1/p' "$KIT/resources/$r/open77.lua" | head -n 1)"
  [ -n "$z" ] || continue
  want="$(sha256sum "$KIT/resources/$r/$z" | cut -d' ' -f1)"
  pl="$(grep -a -m1 -F "Resource '$r' preloads '$z' as required mod" <<<"$out" || true)"
  case "$pl" in
    *"sha256=$want)"*) log "package   : $r: ${pl##*as required mod }" ;;
    "") log "WARNING: the server did not report serving $r's package ($z) as a required mod: players may not get it" ;;
    *) log "WARNING: the server serves another $r package than the kit's ($z, sha256 ${want:0:16}...): ${pl##*as required mod }" ;;
  esac
done
reqline="$(grep -a -E 'Required mods: [0-9]+ declared' <<<"$out" | tail -n 1 || true)"
log "required  : ${reqline:-<not seen>}"
warns="$(grep -a -E '\[WRN\] \[resource:(crystal_palace(_world|_casino|_lights|_skyport|_ncart|_xmas|_theater|_games)?|open77_ncart(_city)?)\]' <<<"$out" | redact || true)"
[ -z "$warns" ] || { log "warnings from the station's resources (kept, worth a look):"; printf '%s\n' "$warns" | tail -n 10 | sed 's/^/    | /'; }
# The players' games hold the space sky themselves (crystal_palace's client script). A server-side sky for the
# station's bucket is a bonus on servers with a weather API; without it nothing else changes.
case "$sky" in
  *"set by the server"*) log "station sky: set by the server for the station's bucket, and held by the players' games" ;;
  "") log "WARNING: crystal_palace did not report on the station sky; the players' games still hold it (look for 'sky:' lines in their logs)" ;;
  *) log "station sky: held by the players' games (the server has no sky for the station's bucket -- that is fine)" ;;
esac
[ "$AFTER_STARTED" -ge "$BEFORE_STARTED" ] || put_back "only $AFTER_STARTED resources started, $BEFORE_STARTED before"
# Players' games refuse resources they cannot load, and one refusal stops every join. Only crystal_palace
# (CLIENT_OK) may join the set sent to players; the world package stays server only (the launcher preloads it).
CLIENT_AFTER=""
for _ in $(seq 1 20); do CLIENT_AFTER="$(client_set)"; [ -n "$CLIENT_AFTER" ] && break; sleep 3; done
log "resources sent to players' games after: $(wc -w <<<"$CLIENT_AFTER")"
# Plain word matching: no sort/comm, whose order checks depend on the server's locale.
if [ -n "$CLIENT_BEFORE" ] && [ -n "$CLIENT_AFTER" ]; then
  added=""; removed=""
  set -f
  for n in $CLIENT_AFTER; do
    case " $CLIENT_BEFORE ${CLIENT_OK[*]} $CLIENT_EXTRA_OK $VOS_CLIENT_OK $NCC_CLIENT_OK " in *" $n "*) ;; *) added="$added $n" ;; esac
  done
  for n in $CLIENT_BEFORE; do case " $CLIENT_AFTER " in *" $n "*) ;; *) removed="$removed $n" ;; esac; done
  set +f
  [ -z "$added" ] || put_back "the server now sends players' games resources it did not send before:$added"
  [ -z "$removed" ] || log "no longer sent to players' games:$removed"
else
  log "WARNING: could not read the resource set sent to players (${SET_URL}); join once to check"
fi
for r in "${RESOURCES[@]}"; do
  case " ${CLIENT_OK[*]} $VOS_CLIENT_OK $NCC_CLIENT_OK " in *" $r "*) continue ;; esac
  case " $CLIENT_AFTER " in *" $r "*) put_back "$r is sent to players' games; it must stay server only" ;; esac
done
for n in $VOS_CLIENT_OK; do
  case " $CLIENT_AFTER " in
    *" $n "*) log "$n is sent to players' games (r37.3: VANTA//OS on the palace's desks)" ;;
    *) [ -z "$CLIENT_AFTER" ] || log "WARNING: $n is not in the set sent to players' games: VANTA//OS's consoles do not show" ;;
  esac
done
[ -z "$NCC_CLIENT_OK" ] || case " $CLIENT_AFTER " in
  *" $NCC_CLIENT_OK "*) log "$NCC_CLIENT_OK is sent to players' games (r42: NCART in Night City)" ;;
  *) [ -z "$CLIENT_AFTER" ] || log "WARNING: $NCC_CLIENT_OK is not in the set sent to players' games: Night City's trains do not show" ;;
esac
[ -z "$CLIENT_EXTRA_OK" ] || case " $CLIENT_AFTER " in
  *" $CLIENT_EXTRA_OK "*) log "$CLIENT_EXTRA_OK is sent to players' games now (r28b: listed for the CCTV; it draws only for staff in the dome)" ;;
  *) [ -z "$CLIENT_AFTER" ] || log "WARNING: $CLIENT_EXTRA_OK is not in the set sent to players' games: the CCTV's screens stay dark" ;;
esac
for r in "${CLIENT_OK[@]}"; do
  case " $CLIENT_AFTER " in *" $r "*) log "$r is sent to players' games (expected)" ;;
    *) [ -z "$CLIENT_AFTER" ] || log "WARNING: $r is NOT in the set sent to players' games: it does nothing for them until it is" ;; esac
done

# ---------------------------------------------------------------- 6. report
log "step 6/6: done"
grep -a -E 'crystal_palace|open77_ncart|preloads .*crystal|listening on UDP|ERR\]|FTL\]' <<<"$out" | redact | tail -n 20 | sed 's/^/    | /' || true
case "$spawnline" in
  *"join spawn: off"*) log "in game (r36): every player who joins is offered the spawn menu (the palace's Sky Port, NCX Spaceport, the NCART stations -- or staying where they are); /shuttle (or /cp_shuttle) anywhere on the station flies down to NCX Spaceport's terminal, seated, and at NCX (the terminal, the gate or the pad) flies back up; /cp_where names your sector" ;;
  *) log "in game: every player who joins starts on the Sky Deck (\"Here\"); /shuttle (or /cp_shuttle) anywhere on the station flies down to NCX Spaceport's terminal, seated, and at NCX (the terminal, the gate or the pad) flies back up; /cp_where names your sector" ;;
esac
if [ -f "$KIT/resources/crystal_palace/server/music.lua" ]; then
  log "in game (r36): the palace's music -- staff at the audio console in the Head Admin Dome (or /cp_music) paste a YouTube link for the whole palace, a floor or a sector and set its volume; it plays from the speakers up in the corners for everyone there (/palacemusic: what plays where you stand)"
  log "in game (r36.2): the music page can reach YouTube now (it could not in r36: nothing played); a link YouTube refuses tells whoever set it. The base game's trains are found and removed round every player (r36's scan never ran: Open77's world query was never made ready); /cp_vanilla shows the counts"
  log "in game (r36.3): the music plays from a small page never drawn over the game (r36.2's repainted the whole screen while it played: the low FPS), the staff's panel its own page; the base game's trains are looked for only near the city's NCART rails, never on the station, every scan timed in the game's log"
  log "in game (r36.4): the base game's trains looked for only by the city's NCART rails (60 m), one look every 2.5 s (each look is the engine's whole targeting search: r36.3 made two every half second within 300 m); the Christmas glows no longer switched (each switch made a light entity again: 160 a minute on the Sky Deck); the palace's music comes back when YouTube stops (error 5 at the palace's place in a long mix: played from its start instead)"
  log "in game (r36.5): the base game's trains watched for by rays across the city's NCART rails -- the vehicle scan (the engine's whole targeting search: the stutter by the stations) only when a ray finds a vehicle there, and a check now and then (/cp_vanilla shows the watch); the palace's music silent until it plays at the palace's place (no start-then-jump), its page painted 30 times a second, a floor's change held 3 s"
  log "in game (r37): the Head Admin Dome's DJ booth -- a club stage where the audio console stood, three screens on its truss (what plays where you stand, the visualizer, the palace's places; staff: E at the DJ's spot or /cp_music; /cp_djbooth says how they are); each place's own sound (an equalizer preset per sector, floor or palace, set in the staff's panel: heard once the game's Open77 applies page sound effects); every lift landing, the Grand, North and West Lifts' portals, every sliding door and storefront framed, the lifts' shafts clad"
  log "in game (r37.1): the DJ booth's screens drawn the way the TV rooms draw their televisions (a page on a prop the server hides in each screen; the world screens for a game that cannot): never black -- a game that cannot draw one says so on screen, and every game's screens are in this server's log ('[crystal_palace] dj booth: <player> ...'); the deck at the booth's panel: Add to queue, Skip, Back, Remove, Empty the queue (also /cp_music <place> queue <link> | skip | back), the server moving every game on to the next song together; UP NEXT on the booth's middle screen"
  log "in game (r37.2): the palace's music takes an mp3 or mp4 link too (a direct https link to the file: played by every game's music page, an mp4 it cannot decode through the game's own decoder; queued, skipped and named on the DJ booth's screens like a YouTube link); the base game's phone off (its HUD row hidden, and a client mod that brings the base game's missions back told by its own switch to hand them back: no more calls or texts -- /cp_vanilla shows it); every staircase closed (no seeing through its frame), the lifts' walkways clear, the desk monitors facing their chairs, no gold rods in the Head Admin Dome, its lounge sofa out of the palm"
  log "in game (r37.3): the Sky Studio -- the DJ booth moved out of the Head Admin Dome into a staff-only glass studio on the Sky Deck; the resort's pools gone but the long infinity pool; 25 infinity water falls round the Galleria Casino; the arrival docks' checkpoints framed, red scanner lines in every gate; no map board under the Christmas tree; the CCTV wall's screens show their cameras' pictures; every lift landing's doorway clear; no occluders on the walkways; the Food Hall's six vendors (E at a counter: the menu, paid in eddies; staff stock and price each dish), TVs over the booths and stools to sit on; E on a bench or a stool sits down (the opera's seats fixed: on the seat, not above it); VANTA//OS on the operators' desks and the security desk; Orbital Air's desk at NCX (E: a ticket to the palace, a hand scan, the launch seen from the ground, then aboard a docked shuttle, seated)"
  log "in game (r37.4): the Sky Studio rises out of the Sky Deck's floor (staff: E at the white call point by its door, or /cp_studio up | down) and sinks back into its pit, its roof the deck's white floor again; larger (12 x 7.6 m), Cloud Nine's clouds under its ceiling, its three screens live (world screens in their panels' own material, low resolution, moving with it -- the still pictures, now facing the room, where a game cannot draw them); every sector screen of the monitoring wall shows its sector (one low-resolution sheet); the CCTV pictures read the right way round (r37.3's were mirrored)"
  log "in game (r37.5): the Sky Studio -- E at the control post inside (by the DJ's counter; staff) takes it down WITH whoever is in it (they ride down into its pit, a room under the deck, and up again; anyone else down there: E walks them out, and nobody is left in its empty pit); solid -- its glass, counter and walls keep players out (in and out by the doorway), the game's own window glass in its frame; its screens live again the way the TV rooms draw (the server's props riding it up and down: /cp_music status); its visualizer's 40 bars dance; 44 of Cloud Nine's clouds under its ceiling with two glows"
  log "in game (r37.6): the Sky Studio -- everything works with it down in its pit as up on the deck: its DJ booth's panel (staff: E at the DJ's spot), its own music (the panel opens on the Sky Studio: a song set there plays in it, full volume), its three screens; solid -- each game tries the game's glass for real collision and logs which (/cp_studio_client), hidden solid boxes in its counter, PA stacks, control post, media wall and chairs; a sliding glass door that opens for anyone near it; six chairs along its side walls (E sits down, stood up before it rides)"
fi
if [ -f "$KIT/resources/crystal_palace/server/rocket.lua" ]; then
  log "in game (r42): the rocket ride -- /shuttle, or a seat booked at NCX's Orbital Air desk, flies in the rocket itself: a window seat in its cabin, the countdown on the launch mount, lift-off over Night City, orbit round the palace, the docking at the Sky Port (83 s; 70 s down again to the mount at NCX). Whoever boards up to 8 s before the lift-off flies along; the mouse looks round, V changes the view, E stands up at the end; from the ground everybody sees the launch and the landing"
  log "in game (r42): the palace's NCART -- the cars run on a smoothed way (no jerk in the bends, at a slope's foot or at a stop), the view keeps its place in the seat, in the aisle and at the front window, G walks through the car, the mouse looks round; the stations' boards show the trains' real times (rolling numerals, both tracks); nothing stands in the tracks' way"
fi
if [ "$NCC_INSTALL" = 1 ]; then
  log "in game (r42): Night City's NCART -- its trains, rides and stations are open77_ncart's now (/citycart as before, or E in a station): the same smooth ride, slower through sharp bends, the stations' own timetables show the trains' real times; ducts, a scaffold and a handrail out of the trains' way (open77_ncart_city: players get it with the launcher)"
fi
if [ -f "$KIT/resources/crystal_palace/client/launchpad.lua" ]; then
  log "in game (r45): the rocket is seen from Night City -- the ship stands on NCX Spaceport's launch mount at the Tycho terminal, and whoever is in the city sees it lift off with every flight to the palace and come down with every flight back; beside the ship (V) the riders see the same one; the game's log has 'launchpad:' lines"
fi
if [ -f "$KIT/resources/crystal_palace_games/client/felt.lua" ]; then
  log "in game (r45): the casino's tables, pool, hold'em and the slot machines are played on the tables themselves, with the mouse alone: no page over the picture any more -- engraved plates on the rim (HIT, STAND, SPIN ...), your chips on the rail, the box under the pointer lights up; the game's log has 'the hand is on ...' lines"
fi
if [ -f "$KIT/resources/open77_vantaos/web/full.html" ]; then
  log "in game (r45): VANTA//OS on the security office's and the monitoring office's consoles -- E at a console opens its desktop over the whole screen (ESC leaves), with the palace's own program: the cameras (WATCH LIVE), the station, the checkpoints"
  log "in game (r45): NPCs can walk in the palace (a walking map, in the world's package): an operator aboard types /cp_walker -- somebody appears and follows them; again: they go, and the log says how far both walked"
fi
if [ -f "$KIT/resources/crystal_palace/server/opera.lua" ]; then
  log "in game (r36): the Holo Opera House -- E at a seat sits down (E again stands up), an aisle down the middle, a lift in each tower; NCART: a lift down to every platform; the slot machines in the Galleria Casino (four games); the Medbay's rooms and the Palace Core's engineering; /palacemap shows each level in 3D"
fi
log "in game: /room on the station checks you into the Grand Hotel (a private copy of your room); /room leave, /room invite <id>, /room visit <id>"
log "in game (operator): /cp_go = Sky Port, /cp_back = NCX, /cp_status = report in the server log, /cp_debug = sector toasts, /cp_rooms = the hotel, /cp_spawn [id] = put a player at the join spawn, /cp_spawn on|off = the join spawn itself, /cp_seat [seat] [forward] [up] = try the shuttle seat posture (/cp_seat off)"
log "in game (operator): /cp_lifts = the station's lifts in the server log, /cp_lifts call <lift> <floor> = send one (a test with two games: both see it go), /cp_lifts forget <lift|all> = learn a lift's hash again"
log "in game: every doorway has a door: press the interact key on it and it opens for everyone in the same place, then shuts again 5 s after the doorway is clear; staff doors stay locked for guests (crystal_palace's guards)"
log "in game (operator): /cp_doors = the doors in the server log, /cp_doors open|close <id or name> = one door for everyone in your place, /cp_doors find <words> = where a door is"
if [ -f "$KIT/resources/crystal_palace/server/ncdoors.lua" ]; then
  log "in game: a shut Night City door that asks for a skill (Force Open: Body 6 and up) -- press F at it (the force key, rebindable) and it is forced open for everyone near; operators: /cp_ncdoors [status | list | on | off | clear]"
fi
log "in game (staff): /cp_monitor = the live staff monitor (who is in which sector, every 3 s; it also comes on at the operator desks in the Head Admin Dome's monitoring office); the Staff Residences (North Lift) are staff only"
log "in game (r21): the casino's tables (the Galleria Casino, ring L's halls) -- walk up to a free seat, press E, play blackjack, Texas hold'em, roulette, craps or baccarat with casino chips (10,000 to start; the cashier's window tops a short wallet up once a day; /chips); V changes the table camera, Backspace stands up"
log "in game (r23): the Terrarium (L6): three snakes slither round its gardens (a python by the walk, two boas) and four iguanas dart about and bask -- every player sees each one in the same place; /cp_terrarium writes where they are into the game's log"
log "in game (r25): the NCX ship -- Orbital Air's rocket from NCX Spaceport -- docked at the Sky Port (its cabin with the Space Force One seats inside it), Cynosure's doors at the ship's hatch and the Sky Deck's gate (r27: its airlock doors; press the interact key: they open for everyone near), Orbital Air's signs at the gate and on every third portrait billboard, NCX's departures and arrivals boards and the Moon and Mars holograms on the Sky Deck; players see them after their next game launch"
log "in game (r25): Brendan talks -- walk up to a Brendan vending machine and press E (a joke, a free drink in your hand, a chat, or type anything), or just say it in the chat next to him; /brendan [joke | drink [name] | <anything>] at the nearest one; operators: /cp_brendan [status | on | off]"
if [ -f "$KIT/resources/crystal_palace/server/airlock.lua" ]; then
  log "in game (r26): the Sky Deck's gate is an airlock -- press F (or interact) at it: steam fights at the door (r27: out of its crevices), the announcer says 'Pressure differential detected. Pressure stabilizing. Please wait.', the door opens for everyone with 'Operation completed. Operation completed. Welcome to the Crystal Palace.' (arrivals) or '... Have a safe flight.' (departures), and seals again with a clunk and a puff 14 s later; Arasaka, Militech and the EUROPEAN SPACE AGENCY on the Sky Deck; operators: /cp_airlock [status | cycle D028 [depart] | on | off]"
  log "in game (r26b): every joiner starts in the NCX ship's cabin at the Sky Port; out through the ship's hatch and the Sky Deck's airlock; each game plays the airlock's sounds itself (the announcer as the station's PA, on both sides of the door; the game's log has an 'airlock:' line for each sound)"
fi
if grep -q -E '^ *sides = \{ across = ' "$KIT/resources/crystal_palace/shared/config.lua"; then
  log "in game (r27): the Sky Port's two doors -- the Sky Deck's gate and the ship's hatch -- are Cynosure's airlock door (the one in the little airlock chamber where V sees Songbird's memory), each in a thick industrial bulkhead with Cynosure's hoods, air conditioners, screens, screw panels, CAUTION signs and cold smoke; the airlock's steam comes out of the door's own crevices -- up both sides of the leaf, over and under it, on both faces -- with Cynosure's vapour over the doorway; arrivals come up the gangway to the gate's front; players see the world after their next game launch (new world and lights packages)"
fi
if grep -q -E '^ *slow = \{ ' "$KIT/resources/crystal_palace/shared/config.lua"; then
  log "in game (r27b): the Sky Port's airlock doors open and shut in every game near them, not only for the player who pressed F -- each game near is told again until its door is at rest that way, a door that did not move is told again by the game itself, and each game tells the server; the server log has a line per opening and shutting saying in which games it was shown ('doors: D028 ... shown in N of N game(s)'); the ship's hatch stays open 12 s"
fi
if [ "$KIT_BRENDAN_CLIPS" -gt 0 ]; then
  log "in game (r26c): Brendan speaks -- every line he says is heard at his machine by everyone near (within 16 m), the same words as his bubble and the chat, in the manner of the game's own Brendan; the game's log has a 'brendan: B.. says' line for each"
fi
if [ -f "$KIT/resources/crystal_palace/client/audio.lua" ]; then
  log "in game (r26d): Brendan's voice and the airlock's sounds play on the speakers the game uses, on every PC (Web Audio on a small page that is never drawn, as the TVs play; no Windows setting); the game's log has 'audio: the palace's page (web/audio.html) is ready ...' and each line '-- handle w.., the palace's page'; Open77's own sound only as the fallback"
fi
if [ -f "$KIT/resources/crystal_palace/server/scanners.lua" ]; then
  log "in game (r28): the Sky Deck is a perfect circle round the lift core with three docks 120 degrees apart, an NCX ship and its shuttle cabin at each (dock 1 where it was, docks 2 and 3 new), each dock's gate an airlock; between each gate and the deck an NCX-style arrival checkpoint -- three scanner gates, lockers, queue lanes, SECURITY over the gates and ARRIVALS / DOCK n on the deck's side -- and a staff desk beside it. Walking in through a scanner gate scans you: its light sweeps, the scanner sounds, 'SCAN COMPLETE' (never stops anyone); staff at a checkpoint desk (and in /cp_monitor) see the latest scans; joiners and arriving flights take turns between the three docks; players see the world after their next game launch (new world, lights and Sky Port packages)"
  log "in game (operator, r28): /cp_scanners [status | list | on | off | test <dock> [gate] | effect <path>]"
fi
if [ "$NEED_VIEW" = 1 ]; then
  log "in game (r28b.2, staff): in the Head Admin Dome's monitoring office press E at the CCTV screens (\"Watch the CCTV\") -- any of the palace's cameras full screen, live, in any game (no remote camera renderer needed); LEFT / RIGHT switch cameras, E or BACKSPACE leave; /cp_cctv watch [camera] | leave (operators anywhere); a far camera's watcher waits by it hidden and held still, and comes back to the dome"
fi
if [ "$NEED_CCTV" = 1 ]; then
  log "in game (r28b): security cameras all round the palace (the three checkpoints, the Sky Deck, the Galleria, the cinema, the Sky Garden, both casinos, the Sky Lounge, the Terrarium, the Snow Realm, the Arms Market, the Food Hall, the Grand Hotel's lobby and the pool deck) live on six screens of the monitoring office's video wall in the Head Admin Dome (CCTV 1..6): only staff in the dome see them (their games draw them); while someone watches, the six cycle round the cameras (one moves on every 10 s); staff in the dome: /cp_cctv [status | list | pin <camera> [screen] | unpin [screen | all]]; operators also: /cp_cctv [next | cycle <seconds> | on | off]"
fi
log "in game (r24): accent strip lights all through the palace -- along the floor edges of its halls, walkways and corridors, under the bars' and counters' lips, on every stair's nosing and along the railings -- each area in its own colour (a subtle glow); players see them after their next game launch (the launcher installs the new package)"
log "in game (r22): the Galleria Casino's VIP rooms (the Platinum Room, High Limit, the Private Salon) under their cloud roofs: their glass doors and their tables are for VIP members (ACL permission crystal_palace.vip; staff and admins too); a guest who gets in is walked back out to the casino floor"
log "in game (r21, staff): /cp_tables [status | reset <id> | pose <chair|stool|stand> <fwd> <up> | find]; admins: /cp_chips <id> [set|add|take <n>]; the wallets live in resources/crystal_palace_games/data (kept by every deploy)"
if grep -q 'leftBehind' "$KIT/resources/crystal_palace/shared/config.lua"; then
  log "in game (r28c.1, operator): send a player from the station to the city (an admin's /send) -- 2 to 4 s later the server log says 'left behind: player N was off the station ... back into Night City's bucket 0' (the player's own game log too) and Night City answers them again (a ripperdoc's chair); /cp_status counts them"
fi
log "undo: sudo bash $BACKUP/rollback.sh $TARGET $UNIT $BACKUP"
log "backup: $BACKUP   log: $LOG"
trap - ERR
exit 0
