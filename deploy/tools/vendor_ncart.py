#!/usr/bin/env python3
"""Bring open77_ncart (Night City's NCART) and its boards' world package into this repository's resources/, as the palace's
kit installs them.

usage: python3 deploy/tools/vendor_ncart.py <a checkout of open77-ncart>

resources/open77_ncart and resources/open77_ncart_city are copies, never edited here: change them in open77-ncart and run
this again. Only their settings differ, where the palace is there too (tests/run_tests.py checks it):
  command                  "citycart": the palace's own lines have /ncart
  baseGame.disableGates    false: the palace's client/vanilla.lua turns the game's own NCART gates off ...
  baseGame.removeTrains    false: ... and takes its trains off the rails
"""
import hashlib
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "..", "..", "resources")
# (the setting as open77-ncart has it, as the palace needs it; the comments behind them stay in their column)
SETTINGS = [(r'^(    command = )"ncart",   ', r'\1"citycart",'), (r'^(        disableGates = )true, ', r'\1false,'),
            (r'^(        removeTrains = )true, ', r'\1false,')]


def config(text):
    for pat, to in SETTINGS:
        text, n = re.subn(pat, to, text, flags=re.M)
        if n != 1:
            raise SystemExit("vendor_ncart: the setting %s was found %d times" % (pat, n))
    return text


NOTE = """# open77_ncart in the Crystal Palace

This is open77_ncart %(v)s, copied from its own repository (open77-ncart, commit %(c)s) by `deploy/tools/vendor_ncart.py`:
NCART in Night City as a resource of its own, with its stations' departure boards beside it (`open77_ncart_city`, an NCWE
world package). Three of its settings (`shared/config.lua`) differ here, where the palace runs too:

- `command = "citycart"`: the palace's own lines have `/ncart`;
- `baseGame.disableGates = false` and `baseGame.removeTrains = false`: the palace's `client/vanilla.lua` turns the game's own
  NCART gates off and takes its trains off the rails.

Nothing else is changed, and nothing is edited here: change it in open77-ncart and run the tool again (`tests/run_tests.py`
checks the copy against `deploy/tools/open77_ncart.sha256`). While it runs, `crystal_palace`'s own copy of the city's trains
(`server/citycart.lua`, `client/citycart.lua`) stands back, and its `/citycart` is handed on to this resource.
"""


def main(src):
    sums = []
    for name in ("open77_ncart", "open77_ncart_city"):
        a, b = os.path.join(src, "resources", name), os.path.join(RES, name)
        if not os.path.isfile(os.path.join(a, "open77.lua")):
            raise SystemExit("vendor_ncart: no %s in %s" % (name, src))
        if os.path.isdir(b):
            shutil.rmtree(b)
        shutil.copytree(a, b, ignore=shutil.ignore_patterns("data", "__pycache__"))
    p = os.path.join(RES, "open77_ncart", "shared", "config.lua")
    s = config(open(p, encoding="utf-8").read())
    open(p, "w", encoding="utf-8", newline="\n").write(s)
    v = re.search(r'^version "([^"]+)"', open(os.path.join(RES, "open77_ncart", "open77.lua"), encoding="utf-8").read(), re.M).group(1)
    r = subprocess.run(["git", "-C", src, "log", "-1", "--format=%h"], capture_output=True, text=True)
    dirty = subprocess.run(["git", "-C", src, "status", "--porcelain", "resources"], capture_output=True, text=True).stdout.strip()
    if dirty:
        print("vendor_ncart: WARNING: the checkout has changes that are not committed")
    open(os.path.join(RES, "open77_ncart", "CRYSTAL_PALACE.md"), "w", encoding="utf-8", newline="\n").write(
        NOTE % {"v": v, "c": (r.stdout.strip() or "?") + (" and later changes" if dirty else "")})
    for name in ("open77_ncart", "open77_ncart_city"):
        for d, _, fs in sorted(os.walk(os.path.join(RES, name))):
            for f in sorted(fs):
                q = os.path.join(d, f)
                sums.append("%s  %s" % (hashlib.sha256(open(q, "rb").read()).hexdigest(), os.path.relpath(q, RES).replace(os.sep, "/")))
    open(os.path.join(HERE, "open77_ncart.sha256"), "w", newline="\n").write("\n".join(sorted(sums, key=lambda l: l[66:])) + "\n")
    print("vendor_ncart: open77_ncart %s and open77_ncart_city copied (%d files), the palace's settings set" % (v, len(sums)))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(sys.argv[1])
