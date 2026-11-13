# Sourced by install.sh and rollback.sh: read what the newest server process logged.
#
# Open77 units on this host write their output to a file
# (StandardOutput=append:/opt/<server>/server.log); others log to the journal.
# serverlog_init picks the source from the unit text, serverlog_mark remembers
# where that log ends before a restart, and serverlog_since_start prints only
# the lines of the process started after the mark: everything from its first
# line ("Server configuration: ...") on, so lines the old process wrote while
# it was stopping never count.

serverlog_init() {  # $1 = output of `systemctl cat <unit>`
  SERVERLOG_FILE="$(sed -n -E 's/^Standard(Output|Error)=(append|file|truncate):(.+)$/\3/p' <<<"$1" | head -n 1)"
  SERVERLOG_OFFSET=0
  SERVERLOG_SINCE="$(date +%s)"
  if [ -n "$SERVERLOG_FILE" ]; then
    log "server output goes to $SERVERLOG_FILE (from the unit)"
  else
    log "server output goes to the journal (journalctl -u $UNIT)"
  fi
}

serverlog_mark() {
  SERVERLOG_SINCE="$(date +%s)"
  if [ -n "$SERVERLOG_FILE" ] && [ -f "$SERVERLOG_FILE" ]; then
    SERVERLOG_OFFSET="$(stat -c %s "$SERVERLOG_FILE")"
  else
    SERVERLOG_OFFSET=0
  fi
}

serverlog_raw() {
  if [ -n "$SERVERLOG_FILE" ]; then
    [ -f "$SERVERLOG_FILE" ] || return 0
    local size; size="$(stat -c %s "$SERVERLOG_FILE" 2>/dev/null || echo 0)"
    if [ "$size" -lt "$SERVERLOG_OFFSET" ]; then cat "$SERVERLOG_FILE"           # rotated or truncated
    else tail -c +"$((SERVERLOG_OFFSET + 1))" "$SERVERLOG_FILE"; fi
  else
    "$JOURNALCTL" -u "$UNIT" --since "@$SERVERLOG_SINCE" -o cat --no-pager 2>/dev/null || true
  fi
}

serverlog_since_start() {
  serverlog_raw | awk '/Server configuration:/ { n = NR } { line[NR] = $0 } END { if (n) for (i = n; i <= NR; i++) print line[i] }'
}

serverlog_current_run() {  # what the running process has logged since it started
  if [ -n "$SERVERLOG_FILE" ]; then
    [ -f "$SERVERLOG_FILE" ] || return 0
    local line; line="$(grep -a -n 'Server configuration:' "$SERVERLOG_FILE" | tail -n 1 | cut -d: -f1)"
    [ -n "$line" ] && tail -n +"$line" "$SERVERLOG_FILE"
  else
    "$JOURNALCTL" -u "$UNIT" -o cat --no-pager 2>/dev/null \
      | awk '/Server configuration:/ { n = NR } { line[NR] = $0 } END { if (n) for (i = n; i <= NR; i++) print line[i] }'
  fi
}
