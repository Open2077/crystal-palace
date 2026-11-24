#!/usr/bin/env python3
"""Run the server's own --check-config on the new server.jsonc, the way the service runs the server.

usage: checkconfig.py <main-pid> <workdir> <dotnet> <Open77.Server.dll> <server.jsonc>

The service gets secrets (database connection, licence) from its unit's environment, and --check-config validates
them, so the check runs with exactly that environment, read from /proc. And it runs the binary the service runs
(r28, op77.258: a server published as one executable, Open77.Server, with no Open77.Server.dll beside it -- the
check used to run `dotnet Open77.Server.dll`, which such a server does not have):
  * the server process: the unit's main process, or the first of its descendants that is the server (a unit can start
    the server through a wrapper -- a port guard, a shell script -- that stays its parent; the check never runs the
    wrapper, which may refuse to start a second server while the first holds its ports);
  * its command, as /proc has it: a dotnet host running Open77.Server.dll (the dll made absolute from the process's
    working directory), or the server's own executable (Open77.Server: an apphost, a single file or a native build);
    its own arguments are kept ("append --check-config to the same production startup command", the server's
    documentation), --config is pointed at the new server.jsonc and --check-config appended;
  * the service not running: <workdir>/Open77.Server if it is there, else the dotnet host with the dll.
Exit 0 is a valid configuration (the server prints "Configuration valid"), anything else is not. Prints which binary
and how it was found, and the server's own output; never the environment or the arguments' values.
"""
import os
import subprocess
import sys

pid_s, workdir, dotnet, dll, config = sys.argv[1:6]
config = os.path.abspath(config)


def read(path, mode="rb"):
    try:
        with open(path, mode) as f:
            return f.read()
    except OSError:
        return None


def link(path):
    try:
        return os.readlink(path)
    except OSError:
        return None


def argv_of(pid):
    raw = read("/proc/%d/cmdline" % pid)
    return [a.decode(errors="replace") for a in raw.split(b"\0") if a] if raw else []


def children():
    out = {}
    for d in os.listdir("/proc"):
        if not d.isdigit():
            continue
        stat = read("/proc/%s/stat" % d)
        if not stat:
            continue
        try:
            ppid = int(stat.rsplit(b")", 1)[1].split()[1])
        except (IndexError, ValueError):
            continue
        out.setdefault(ppid, []).append(int(d))
    return out


def server_form(pid):
    """(kind, binary, dll, args after them) when pid is the server, else None."""
    argv = argv_of(pid)
    exe = link("/proc/%d/exe" % pid) or ""
    cwd = link("/proc/%d/cwd" % pid) or workdir
    if not argv:
        return None
    for i, a in enumerate(argv):
        if os.path.basename(a) == "Open77.Server.dll":
            host = exe if os.path.basename(exe).startswith("dotnet") else argv[0]
            return ("dotnet host", host, a if os.path.isabs(a) else os.path.normpath(os.path.join(cwd, a)), argv[i + 1:], cwd)
    if os.path.basename(exe).startswith("Open77.Server") or os.path.basename(argv[0]).startswith("Open77.Server"):
        binary = exe if os.path.basename(exe).startswith("Open77.Server") else (
            argv[0] if os.path.isabs(argv[0]) else os.path.normpath(os.path.join(cwd, argv[0])))
        return ("the server's own executable", binary, None, argv[1:], cwd)
    return None


def environ_of(pid):
    raw = read("/proc/%d/environ" % pid)
    if not raw:
        return None
    env = dict(item.split(b"=", 1) for item in raw.split(b"\0") if b"=" in item)
    return {k.decode(errors="replace"): v.decode(errors="replace") for k, v in env.items()}


def with_check(args):
    """The server's own arguments with --config on the new file and --check-config once, at the end."""
    out, i, had = [], 0, False
    while i < len(args):
        a = args[i]
        if a == "--check-config":
            i += 1
            continue
        if a == "--config" and i + 1 < len(args):
            out += ["--config", config]
            had, i = True, i + 2
            continue
        if a.startswith("--config="):
            out.append("--config=" + config)
            had, i = True, i + 1
            continue
        out.append(a)
        i += 1
    if not had:
        out += ["--config", config]
    return out + ["--check-config"]


env = {"PATH": "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin", "HOME": "/root"}
env_note = "a minimal environment (service not running)"
cmd, cwd, how = None, workdir, None
try:
    main_pid = int(pid_s)
except ValueError:
    main_pid = 0
if main_pid > 0 and os.path.isdir("/proc/%d" % main_pid):
    kids = children()
    queue, seen, found = [main_pid], set(), None
    while queue and not found:
        p = queue.pop(0)
        if p in seen:
            continue
        seen.add(p)
        form = server_form(p)
        if form:
            found = (p, form)
            break
        queue += sorted(kids.get(p, []))
    if found:
        p, (kind, binary, dll_path, args, cwd) = found
        cmd = [binary] + ([dll_path] if dll_path else []) + with_check(args)
        e = environ_of(p)
        if e is not None:
            env, env_note = e, "the running server's own environment (%d variables)" % len(e)
        wrapper = "" if p == main_pid else " (the unit's main process %d is %s, a wrapper: not run)" % (
            main_pid, os.path.basename((argv_of(main_pid) or ["?"])[0]))
        how = "the running server (pid %d%s): %s %s%s, its %d argument(s) kept, --config the new server.jsonc, --check-config" % (
            p, wrapper, kind, binary, (" " + dll_path) if dll_path else "", len(args))
    else:
        how_none = "no server process under the unit's main process %d" % main_pid
else:
    how_none = "the service is not running"
if cmd is None:
    exe = os.path.join(workdir, "Open77.Server")
    if os.path.isfile(exe) and os.access(exe, os.X_OK):
        cmd = [exe, "--config", config, "--check-config"]
        how = "%s: the server's own executable %s" % (how_none, exe)
    elif os.path.isfile(dll) and os.path.isfile(dotnet):
        cmd = [dotnet, dll, "--config", config, "--check-config"]
        how = "%s: the dotnet host %s with %s" % (how_none, dotnet, dll)
    else:
        print("check-config: %s, and no server binary in %s (no Open77.Server, no Open77.Server.dll with %s): cannot "
              "validate the new server.jsonc" % (how_none, workdir, dotnet), flush=True)
        print("check-config: exit 3")
        sys.exit(3)
print("check-config with %s" % env_note, flush=True)
print("check-config: %s" % how, flush=True)
try:
    result = subprocess.run(cmd, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=120)
except (OSError, subprocess.TimeoutExpired) as e:
    print("check-config: could not run it: %s" % type(e).__name__, flush=True)
    print("check-config: exit 4")
    sys.exit(4)
sys.stdout.write(result.stdout.decode(errors="replace"))
print("check-config: exit %d%s" % (result.returncode, " (valid)" if result.returncode == 0 else ""))
sys.exit(result.returncode)
