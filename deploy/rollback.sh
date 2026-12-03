#!/usr/bin/env bash
# Crystal Palace -- put a server back exactly as it was before deploy.sh.
#
#   sudo bash rollback.sh <server-folder> <systemd-unit> [backup-dir]
#   backup-dir defaults to the newest <server-folder>/.crystal-palace-backup/*
#
# server.jsonc comes back byte for byte when nobody edited it since the deploy; otherwise only the
# crystal_palace entries are taken out of resources.load so other edits stay. The installed
# resource folders move into the backup (nothing is deleted); earlier versions are put back.
# Then the unit restarts and must report listening.
set -Eeuo pipefail

if [ "$#" -lt 2 ] || [ -z "$1" ] || [ -z "$2" ]; then
  echo "usage: sudo bash $0 <server-folder> <systemd-unit> [backup-dir]" >&2
  exit 2
fi
TARGET="$1"
UNIT="$2"
BACKUP="${3:-}"
TS="$(date -u +%Y%m%dT%H%M%SZ)"
LOGDIR="${CP_LOGDIR:-/var/log/crystal-palace}"
SYSTEMCTL="${CP_SYSTEMCTL:-systemctl}"
JOURNALCTL="${CP_JOURNALCTL:-journalctl}"
WAIT_SECONDS="${CP_WAIT_SECONDS:-300}"

mkdir -p "$LOGDIR"
LOG="$LOGDIR/rollback-$TS.log"
exec > >(tee -a "$LOG") 2>&1
log()  { printf '%s [rollback] %s\n' "$(date -u +%FT%TZ)" "$*"; }
in_main() { [ "${BASHPID:-$$}" = "$$" ]; }
fail() { in_main || exit 1; log "FAILED: $*"; log "log: $LOG"; exit 1; }
trap 'fail "unexpected error at line $LINENO: $BASH_COMMAND (exit $?)"' ERR
redact() { grep -viE 'pin|passkey|password|secret|token|warden|setup|licen[cs]e|credential|connectionstring' || true; }

[ "$(id -u)" = 0 ] || fail "run it with sudo"
if [ -z "$BACKUP" ]; then
  BACKUP="$(ls -d "$TARGET"/.crystal-palace-backup/*/ 2>/dev/null | sort | tail -n 1 || true)"
  BACKUP="${BACKUP%/}"
fi
[ -n "$BACKUP" ] && [ -f "$BACKUP/installed.list" ] && [ -f "$BACKUP/server.jsonc" ] || fail "no Crystal Palace backup under $TARGET/.crystal-palace-backup"
TOOLS="$BACKUP/tools"
log "rollback of $TARGET ($UNIT) from $BACKUP"

now="$(sha256sum "$TARGET/server.jsonc" | cut -d' ' -f1)"
if [ "$now" = "$(cat "$BACKUP/post-deploy-server.jsonc.sha256" 2>/dev/null)" ] || [ ! -f "$BACKUP/post-deploy-server.jsonc.sha256" ]; then
  install -m "$(stat -c %a "$TARGET/server.jsonc")" -o "$(stat -c %u "$TARGET/server.jsonc")" -g "$(stat -c %g "$TARGET/server.jsonc")" \
    "$BACKUP/server.jsonc" "$TARGET/.server.jsonc.cprb"
  mv -f "$TARGET/.server.jsonc.cprb" "$TARGET/server.jsonc"
  log "server.jsonc restored byte for byte"
else
  while read -r r; do
    [ -n "$r" ] || continue
    if [ ! -e "$BACKUP/resources/$r" ]; then python3 -B "$TOOLS/jsonc_load_rule.py" remove "$TARGET/server.jsonc" "$r" || fail "could not take $r out of resources.load"; fi
  done < "$BACKUP/installed.list"
  # r37.3: and Open77's own resources the deploy listed for the palace (the CCTV's service, what VANTA//OS needs)
  if [ -f "$BACKUP/listed.list" ]; then
    while read -r r; do
      [ -n "$r" ] || continue
      python3 -B "$TOOLS/jsonc_load_rule.py" remove "$TARGET/server.jsonc" "$r" || fail "could not take $r out of resources.load"
    done < "$BACKUP/listed.list"
  fi
  log "server.jsonc was edited after the deploy: only the new entries were taken out"
fi
mkdir -p "$BACKUP/removed-$TS"
while read -r r; do
  [ -n "$r" ] || continue
  if [ -e "$TARGET/resources/$r" ]; then mv "$TARGET/resources/$r" "$BACKUP/removed-$TS/$r"; log "resources/$r moved to $BACKUP/removed-$TS/"; fi
  if [ -e "$BACKUP/resources/$r" ]; then cp -a "$BACKUP/resources/$r" "$TARGET/resources/$r"; log "the earlier resources/$r is back"; fi
done < "$BACKUP/installed.list"

. "$TOOLS/serverlog.sh"
serverlog_init "$("$SYSTEMCTL" cat "$UNIT" 2>/dev/null || true)"
serverlog_mark
"$SYSTEMCTL" restart "$UNIT"
deadline=$(( $(date +%s) + WAIT_SECONDS )); listening=""
while [ "$(date +%s)" -lt "$deadline" ]; do
  sleep 3
  "$SYSTEMCTL" is-active --quiet "$UNIT" || { sleep 6; "$SYSTEMCTL" is-active --quiet "$UNIT" || fail "$UNIT is not running -- see ${SERVERLOG_FILE:-journalctl -u $UNIT}"; }
  listening="$(serverlog_since_start | grep -a -m1 -E 'listening on UDP' || true)"
  [ -z "$listening" ] || break
done
log "listening: ${listening:-<not seen>}"
[ -n "$listening" ] || fail "$UNIT did not report listening within ${WAIT_SECONDS}s"
# A resource this deploy added (no earlier copy in the backup) was moved out above while the server still ran it. As
# the server let go of it (its hot reload noticing the folder gone, or the restart) it wrote the resource's Open77.kvp
# store back into resources/<name>/data -- for crystal_palace_games the players' casino chips. That store goes after
# the folder it belongs to, so resources/ is exactly as it was before the deploy.
while read -r r; do
  [ -n "$r" ] || continue
  [ ! -e "$BACKUP/resources/$r" ] && [ -d "$TARGET/resources/$r" ] && [ ! -e "$TARGET/resources/$r/open77.lua" ] || continue
  if [ -d "$TARGET/resources/$r/data" ] && [ -n "$(ls -A "$TARGET/resources/$r/data")" ]; then
    dest="$BACKUP/removed-$TS/$r/data"
    if [ -e "$dest" ]; then mv "$dest" "$dest.before-stop"; fi
    mkdir -p "$BACKUP/removed-$TS/$r"
    mv "$TARGET/resources/$r/data" "$dest"
    log "resources/$r/data, written by the server as it let go of $r (its newest Open77.kvp store), moved to $dest"
  elif [ -d "$TARGET/resources/$r/data" ]; then
    rmdir "$TARGET/resources/$r/data" || true
  fi
  if rmdir "$TARGET/resources/$r" 2>/dev/null; then
    log "resources/$r: the folder the server left behind is gone again"
  else
    log "WARNING: resources/$r is still there with: $(ls -A "$TARGET/resources/$r" | head -n 5 | tr '\n' ' ')(left alone)"
  fi
done < "$BACKUP/installed.list"
sleep 5
serverlog_since_start | grep -a -E 'listening on UDP|ERR\]|FTL\]' | redact | tail -n 8 | sed 's/^/    | /' || true
# The server starts resources in resources.load order and stops at the first one that fails to start, so count them.
started="$(serverlog_since_start | { grep -a -oE '\[resource:[^]]+\] started generation=' || true; } | sort -u | wc -l)"
if [ -n "${CP_EXPECT_STARTED:-}" ]; then
  log "resources started after the put-back: $started (before the deploy: $CP_EXPECT_STARTED)"
  [ "$started" -ge "$CP_EXPECT_STARTED" ] || log "WARNING: fewer resources run than before the deploy -- see the [ERR] lines above and ${SERVERLOG_FILE:-journalctl -u $UNIT}"
else
  log "resources started after the put-back: $started"
fi
date -u +%FT%TZ > "$BACKUP/REVERTED-$TS"
log "done: $UNIT is back as it was before the deploy. log: $LOG"
trap - ERR
exit 0
