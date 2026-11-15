#!/usr/bin/env python3
"""How many players are connected to an Open77 server, from its public status query (/query/v1/status).

Prints the count when the server answers 200 with status "online". Anything else prints one line starting with
"unknown" and the reason: the HTTP status and the server's own state ("starting" while it comes up after a restart,
"stopping", "unresponsive"), the query budget used up for this second (429), or the connection error. A count the
server marks as "last known" (with a 503) is never taken as the answer.

usage: players.py <query url>      (asks the server directly, no proxy, 5 s timeout; prints no other field)
"""
import json
import sys
import urllib.error
import urllib.request

url = sys.argv[1] if len(sys.argv) > 1 else ""
if not url:
    print("unknown (no query URL: resource downloads are off in server.jsonc?)")
    sys.exit(0)
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
try:
    with opener.open(url, timeout=5) as reply:
        code, body = reply.status, reply.read(65536)
except urllib.error.HTTPError as error:
    code, body = error.code, error.read(65536)
except Exception as error:  # refused, timed out, reset ...
    reason = getattr(error, "reason", None) or error
    print("unknown (no answer: %s)" % (str(reason) or type(error).__name__)[:120])
    sys.exit(0)
try:
    data = json.loads(body.decode("utf-8", "replace"))
except ValueError:
    print("unknown (HTTP %d, not JSON)" % code)
    sys.exit(0)
if not isinstance(data, dict):
    print("unknown (HTTP %d, not a JSON object)" % code)
    sys.exit(0)
if code == 429 or data.get("error") == "rate_limited":
    print("unknown (HTTP 429: the server's query budget for this second was used up)")
    sys.exit(0)
state = data.get("status")
count = data.get("numplayers")
counted = isinstance(count, int) and not isinstance(count, bool)
if code == 200 and state == "online" and counted:
    print(count)
else:
    print("unknown (HTTP %d, the server says %s%s)" % (code, state if isinstance(state, str) else "nothing about its state",
                                                      ", last known %d player(s)" % count if counted else ""))
