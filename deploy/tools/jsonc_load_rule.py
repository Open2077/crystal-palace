#!/usr/bin/env python3
"""Add or remove one resource name in resources.load of an Open77 server.jsonc.

The file is JSONC (comments, trailing commas). It is edited as text so every
comment, key order and indentation the operator wrote stays as it is; only the
one array element is inserted or removed. The result is parsed again and must
equal the original configuration except for that one element, otherwise the
file is left untouched and the script exits 1.

usage: jsonc_load_rule.py add|remove|check <server.jsonc> <resource-name>
exit:  0 changed or already in the wanted state, 1 refused (nothing written), 2 usage
"""
import json
import os
import re
import sys
import tempfile


def log(message):
    print(f"[load-rule] {message}", flush=True)


def tokens(text):
    """Yield (kind, start, end) for strings, comments and single characters outside them."""
    i, n = 0, len(text)
    while i < n:
        c = text[i]
        if c == '"':
            j = i + 1
            while j < n:
                if text[j] == '\\':
                    j += 2
                    continue
                if text[j] == '"':
                    break
                j += 1
            yield ("string", i, j + 1)
            i = j + 1
        elif text.startswith("//", i):
            j = text.find("\n", i)
            j = n if j < 0 else j
            yield ("comment", i, j)
            i = j
        elif text.startswith("/*", i):
            j = text.find("*/", i + 2)
            j = n if j < 0 else j + 2
            yield ("comment", i, j)
            i = j
        elif c.isspace():
            i += 1
        else:
            yield ("char", i, i + 1)
            i += 1


def strip_jsonc(text):
    out, last = [], 0
    for kind, start, end in tokens(text):
        if kind == "comment":
            out.append(text[last:start])
            last = end
    out.append(text[last:])
    return re.sub(r",(\s*[}\]])", r"\1", "".join(out))


def parse(text):
    return json.loads(strip_jsonc(text))


def find_load_array(text):
    """Return (open_index, close_index) of the resources.load array, or None."""
    toks = list(tokens(text))
    depth_stack = []   # entries: key that opened the container ('' for arrays/unknown)
    pending_key = None
    for idx, (kind, start, end) in enumerate(toks):
        if kind == "comment":
            continue
        if kind == "string":
            # a key if the next significant token is ':'
            nxt = next((t for t in toks[idx + 1:] if t[0] != "comment"), None)
            if nxt and nxt[0] == "char" and text[nxt[1]] == ":":
                pending_key = json.loads(text[start:end])
            continue
        ch = text[start]
        if ch in "{[":
            path = [k for k in depth_stack]
            if ch == "[" and pending_key == "load" and path == ["", "resources"]:
                # find the matching close bracket
                level = 0
                for kind2, s2, e2 in toks[idx:]:
                    if kind2 != "char":
                        continue
                    c2 = text[s2]
                    if c2 in "[{":
                        level += 1
                    elif c2 in "]}":
                        level -= 1
                        if level == 0:
                            return start, s2
                return None
            depth_stack.append(pending_key if pending_key is not None else "")
            pending_key = None
        elif ch in "}]":
            if depth_stack:
                depth_stack.pop()
            pending_key = None
        elif ch == ",":
            pending_key = None
    return None


def elements(text, open_i, close_i):
    """Significant tokens inside the array: list of (kind, start, end)."""
    return [t for t in tokens(text[: close_i]) if t[1] > open_i and t[0] != "comment"]


def add(text, name):
    span = find_load_array(text)
    if span is None:
        return None, "resources.load is not an array in this file (a wildcard default?) -- add the name by hand"
    open_i, close_i = span
    inner = elements(text, open_i, close_i)
    values = [json.loads(text[s:e]) for k, s, e in inner if k == "string"]
    if name in values:
        return text, "already listed"
    last_value = next((t for t in reversed(inner) if t[0] == "string"), None)
    if last_value is None:
        insert_at = open_i + 1
        return text[:insert_at] + json.dumps(name) + text[insert_at:], "added as the only element"
    line_start = text.rfind("\n", 0, last_value[1]) + 1
    indent = re.match(r"[ \t]*", text[line_start:last_value[1]]).group(0)
    trailing_comma = inner[-1][0] == "char" and text[inner[-1][1]] == ","
    anchor = inner[-1][2]                       # end of the last element or of its trailing comma
    line_end = text.find("\n", anchor)
    rest_of_line = text[anchor:line_end if line_end >= 0 else len(text)]
    own_lines = (text.rfind("\n", open_i, last_value[1]) >= 0 and line_end >= 0 and line_end < close_i
                 and re.fullmatch(r"\s*(//[^\n]*|/\*.*?\*/)?\s*", rest_of_line, re.S) is not None)
    if own_lines:
        # one element per line: a new line after the last one, its comment stays where it was
        if trailing_comma:
            return text[:line_end] + "\n" + indent + json.dumps(name) + "," + text[line_end:], "added"
        edited = text[:last_value[2]] + "," + text[last_value[2]:line_end] + "\n" + indent + json.dumps(name) + text[line_end:]
        return edited, "added"
    piece = (" " + json.dumps(name) + ",") if trailing_comma else (", " + json.dumps(name))
    return text[:anchor] + piece + text[anchor:], "added"


def remove(text, name):
    span = find_load_array(text)
    if span is None:
        return text, "resources.load is not an array; nothing to remove"
    open_i, close_i = span
    inner = elements(text, open_i, close_i)
    for pos, (kind, s, e) in enumerate(inner):
        if kind != "string" or json.loads(text[s:e]) != name:
            continue
        has_comma_after = pos + 1 < len(inner) and inner[pos + 1][0] == "char" and text[inner[pos + 1][1]] == ","
        is_last = not any(t[0] == "string" for t in inner[pos + 1:])
        line_start = text.rfind("\n", 0, s) + 1
        line_end = text.find("\n", e)
        tail = text[e:line_end if line_end >= 0 else len(text)]
        if text[line_start:s].strip() == "" and re.fullmatch(r"\s*,?\s*", tail) and line_start > 0 and line_end >= 0:
            # the element sits on a line of its own: drop that line
            edited = text[:line_start - 1] + text[line_end:]
            if is_last and not has_comma_after and pos > 0 and inner[pos - 1][0] == "char" and text[inner[pos - 1][1]] == ",":
                comma = inner[pos - 1][1]           # the comma add() put after the previous element
                edited = edited[:comma] + edited[comma + 1:]
            return edited, "removed"
        # inline array: drop the element with one adjoining comma
        start, end = s, e
        if has_comma_after and not is_last:
            end = inner[pos + 1][2]
            while end < len(text) and text[end] in " \t":
                end += 1
        elif pos > 0 and inner[pos - 1][0] == "char" and text[inner[pos - 1][1]] == ",":
            start = inner[pos - 1][1]
            if has_comma_after:
                end = inner[pos + 1][1]           # keep the trailing comma that belongs to the array
        return text[:start] + text[end:], "removed"
    return text, "not listed"


def main(argv):
    if len(argv) != 4 or argv[1] not in ("add", "remove", "check"):
        print(__doc__.strip(), file=sys.stderr)
        return 2
    action, path, name = argv[1], argv[2], argv[3]
    if not re.fullmatch(r"[a-z][a-z0-9_]{2,63}", name):
        log(f"refused: '{name}' is not a resource name")
        return 1
    with open(path, encoding="utf-8") as handle:
        original = handle.read()
    try:
        before = parse(original)
    except ValueError as error:
        log(f"refused: {path} does not parse as JSONC ({error})")
        return 1
    load = (before.get("resources") or {}).get("load")
    log(f"{path}: resources.load has {len(load) if isinstance(load, list) else 'no list'} entries; "
        f"'{name}' {'is' if isinstance(load, list) and name in load else 'is not'} listed")
    if action == "check":
        return 0
    edited, what = (add if action == "add" else remove)(original, name)
    if edited is None:
        log(f"refused: {what}")
        return 1
    if edited == original:
        log(f"no change: {what}")
        return 0
    try:
        after = parse(edited)
    except ValueError as error:
        log(f"refused: the edit would not parse ({error}); nothing written")
        return 1
    expected = json.loads(json.dumps(before))
    wanted = list(expected["resources"]["load"])
    if action == "add":
        wanted.append(name)
    else:
        wanted = [x for x in wanted if x != name]
    expected["resources"]["load"] = wanted
    if after != expected:
        log("refused: the edited file differs from the original in more than that one element; nothing written")
        return 1
    stat = os.stat(path)
    directory = os.path.dirname(os.path.abspath(path))
    fd, temp = tempfile.mkstemp(prefix=".server.jsonc.", dir=directory)
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write(edited)
    os.chmod(temp, stat.st_mode & 0o7777)
    try:
        os.chown(temp, stat.st_uid, stat.st_gid)
    except PermissionError:
        pass
    os.replace(temp, path)
    log(f"{what} '{name}' ({len(wanted)} entries now); file mode and owner kept")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
