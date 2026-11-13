#!/usr/bin/env python3
"""Print the local URL of an Open77 server's public status query, from its server.jsonc.

The query lives on the resource download listener (resources.download.listenUrl)
at /query/v1/status. Prints nothing (exit 1) when downloads are disabled or the
URL cannot be worked out. Never prints anything but that URL.
"""
import os
import sys
from urllib.parse import urlparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from jsonc_load_rule import parse  # noqa: E402

config = parse(open(sys.argv[1], encoding="utf-8").read())
download = (config.get("resources") or {}).get("download") or {}
if download.get("enabled") is False or not download.get("listenUrl"):
    sys.exit(1)
url = urlparse(str(download["listenUrl"]).replace("*", "0.0.0.0").replace("+", "0.0.0.0"))
if not url.port:
    sys.exit(1)
host = url.hostname or "127.0.0.1"
if host in ("0.0.0.0", "::", "[::]") or not host.startswith("127."):
    host = "127.0.0.1"
print(f"{url.scheme or 'http'}://{host}:{url.port}/query/v1/status")
