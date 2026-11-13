#!/usr/bin/env python3
"""Run `Open77.Server.dll --check-config` with the running service's own environment.

usage: checkconfig.py <main-pid> <workdir> <dotnet> <Open77.Server.dll> <server.jsonc>

The service gets secrets (database connection, licence) from its unit's environment,
and --check-config validates them, so the check runs with exactly that environment,
read from /proc/<pid>/environ. Nothing from the environment is printed.
"""
import os
import subprocess
import sys

pid, workdir, dotnet, dll, config = sys.argv[1:6]
env = {"PATH": "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin", "HOME": "/root"}
source = "a minimal environment (service not running)"
try:
    if int(pid) > 0:
        raw = open(f"/proc/{int(pid)}/environ", "rb").read()
        env = dict(item.split(b"=", 1) for item in raw.split(b"\0") if b"=" in item)
        env = {k.decode(errors="replace"): v.decode(errors="replace") for k, v in env.items()}
        source = f"the running service's environment ({len(env)} variables)"
except (OSError, ValueError):
    pass
print(f"check-config with {source}", flush=True)
result = subprocess.run([dotnet, dll, "--check-config", "--config", config], cwd=workdir, env=env,
                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=120)
sys.stdout.write(result.stdout.decode(errors="replace"))
sys.exit(result.returncode)
