"""Names of the resources a server sends to players' games, from its /resources/v1/set JSON on stdin."""
import json
import sys

data = json.load(sys.stdin)
names = {str(r.get("name") or "") for r in data.get("resources", []) if isinstance(r, dict)}
print(" ".join(sorted(n for n in names if n)))
