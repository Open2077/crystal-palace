#!/usr/bin/env python3
"""own_names.py (r45): the palace's own billboards in the package NCWE Studio exported.

  python3 own_names.py <ncwe_....archive> [...] --wolvenkit "dotnet .../WolvenKit.CLI.dll"

NCWE Studio exports an entity only when the game's own archives have it. So the world's project (world/crystal_palace_lights.ncwe) hangs up the
game's digital_billboard_*.ent, and here each of those names is replaced, in the exported sectors, by the one of our own entity that shows the
same picture with a lamp fit for a room (make_parts.py). The names are equally long: a name is overwritten where it stands and nothing else
in the file moves; the table's checksum and the header's are made anew. In the archive the files that were touched are written once more behind
the others (not compressed), the index and its checksum after them. Every other file's bytes stay as the editor wrote them."""
import os
import shlex
import struct
import subprocess
import sys
import tempfile
import zlib

GAME = "base\\gameplay\\devices\\advertising\\digital\\billboards\\digital_billboard_%s.ent"
OURS = "crystal_palace\\indoor\\advertising\\digital\\billboards\\digital_billboard_%s.ent"
NAMES = {(GAME % a).encode(): (OURS % b).encode() for a, b in (("16_9", "16_9"), ("9_16", "9_16"), ("10_33", "10_33"), ("4_3", "sml"))}
PAGE = 4096


def fnv1a64(text):
    h = 0xCBF29CE484222325
    for b in text.encode():
        h = ((h ^ b) * 0x100000001B3) & 0xFFFFFFFFFFFFFFFF
    return h


def _table():
    t = []
    for n in range(256):
        for _ in range(8):
            n = (n >> 1) ^ 0xC96C5795D7870F42 if n & 1 else n >> 1
        t.append(n)
    return t


TABLE = _table()


def crc64(data):
    c = 0xFFFFFFFFFFFFFFFF
    for b in data:
        c = TABLE[(c ^ b) & 255] ^ (c >> 8)
    return c ^ 0xFFFFFFFFFFFFFFFF


def renamed(raw):
    """a resource file's bytes with our names in its table of strings; how many were replaced"""
    assert raw[:4] == b"CR2W"
    at, size, was = struct.unpack("<III", raw[40:52])
    table = raw[at:at + size]
    head = raw[:32] + struct.pack("<I", 0xDEADBEEF) + raw[36:160]
    assert zlib.crc32(table) == was and zlib.crc32(head) == struct.unpack("<I", raw[32:36])[0], "not the checksums this file format has"
    n, new = 0, b""
    for s in table.split(b"\0"):
        t = NAMES.get(s, s)
        assert len(t) == len(s), (s, t)
        n += t != s
        new += t + b"\0"
    new = new[:-1]
    assert len(new) == size
    out = bytearray(raw)
    out[at:at + size] = new
    out[48:52] = struct.pack("<I", zlib.crc32(new))
    out[32:36] = struct.pack("<I", zlib.crc32(bytes(out[:32]) + struct.pack("<I", 0xDEADBEEF) + bytes(out[36:160])))
    return bytes(out), n


def patch(path, wolvenkit):
    for a, b in NAMES.items():
        assert len(a) == len(b), (a, b)
    A = open(path, "rb").read()
    assert A[:4] == b"RDAR"
    at, size = struct.unpack("<QI", A[8:20])
    index = bytearray(A[at:at + size])
    files, segments, links = struct.unpack("<III", index[16:28])
    assert crc64(bytes(index[16:])) == struct.unpack("<Q", index[8:16])[0], "not the checksum an archive's index has"
    base = 28 + 56 * files
    with tempfile.TemporaryDirectory() as d:
        r = subprocess.run(shlex.split(wolvenkit) + ["extract", path, "-o", d, "-v", "Minimal"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        raw = {}
        for folder, _, names in os.walk(d):
            for n in names:
                p = os.path.join(folder, n)
                k = os.path.relpath(p, d).replace(os.sep, "\\")
                raw[int(k.split(".")[0]) if k.split(".")[0].isdigit() else fnv1a64(k)] = p
        assert len(raw) == files, (r.returncode, len(raw), files, r.stdout.decode(errors="replace")[-600:])
        tail, done, count = bytearray(), 0, 0
        end = len(A)
        for f in range(files):
            name, _, _, s0, s1 = struct.unpack("<QqIII", index[28 + 56 * f:28 + 56 * f + 28])
            seg = [struct.unpack("<QII", index[base + 16 * s:base + 16 * s + 16]) for s in range(s0, s1)]
            b = open(raw[name], "rb").read()
            if b[:4] != b"CR2W" or not any(a in b for a in NAMES):
                continue
            assert struct.unpack("<I", b[24:28])[0] == seg[0][2] <= len(b), (name, seg, len(b))      # (the objects are the first segment, buffers the others)
            new, n = renamed(b[:seg[0][2]])
            assert n, "a name that stands outside of the table of strings"
            for j, (o, z, u) in enumerate(seg):
                part = new if j == 0 else A[o:o + z]
                index[base + 16 * (s0 + j):base + 16 * (s0 + j) + 16] = struct.pack("<QII", end + len(tail), len(part), u)
                tail += part
            done, count = done + 1, count + n
    if not done:
        return 0, 0
    out = bytearray(A) + tail
    out += b"\0" * (-len(out) % PAGE)
    index[8:16] = struct.pack("<Q", crc64(bytes(index[16:])))
    where = len(out)
    out += index
    out += b"\0" * (-len(out) % PAGE)
    out[8:20] = struct.pack("<QI", where, size)
    out[32:40] = struct.pack("<Q", len(out))
    open(path, "wb").write(out)
    return done, count


if __name__ == "__main__":
    a = sys.argv[1:]
    w = a.pop(a.index("--wolvenkit") + 1)
    a.remove("--wolvenkit")
    for p in a:
        print("%s: %d files, %d names" % ((os.path.basename(p),) + patch(p, w)))
