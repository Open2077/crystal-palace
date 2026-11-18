"""Brendan's voice (r26c): every line he says is spoken -- made once, ahead, never cloned from anyone.

  python3 brendan_voice.py lines <lines.tsv>
      server/brendan_lines.lua -> the voice kit's list: id, what the text-to-speech is given (the line with a few
      spellings it says better), the line. The ids: <topic>_<nn> in lower case, nn from 01 in the topic's order.
  python3 brendan_voice.py page <out dir>
      -> <out dir>/Brendan-Voice-Edge.html (from voice/brendan-voice-edge.template.html, every line in it as the
      text-to-speech is given it) and Record-Brendan-Voice-in-Edge.bat (opens the page in Microsoft Edge): on a Windows
      PC the page has one of Edge's natural voices read each line and records it from the PC's shared sound, then saves
      one zip of the takes (<id>.webm) and its log.
  python3 brendan_voice.py process <take dir> <mp3 dir> [--only id,id]
      the owner's takes (<id>.webm from Brendan-Voice-Edge.html: one of Microsoft Edge's natural voices, recorded on
      his PC; or <id>.wav) -> Brendan's clips: mono, the silence before and after trimmed (60 ms kept), a clean, smooth
      voice (the owner: "the voice needs to be smooth" -- no robot effect: only the rumble cut, a touch of presence
      and gentle levelling), loudness -17 LUFS (EBU R128; a limiter holds the peaks under -2 dBTP), mono mp3 64 kb/s at 24 kHz, with levels.txt
      (each clip's loudness, peak, length and the hash of its line).
  python3 brendan_voice.py table <mp3 dir> <voice name>
      -> resources/crystal_palace/server/brendan_voice.lua: for every line its clip (audio/brendan/<id>.mp3), its
      length and the hash of the text it was spoken from (the tests check each line against it), and copies the clips
      into resources/crystal_palace/audio/brendan/.
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "..", "resources", "crystal_palace")
LINES_LUA = os.path.join(RES, "server", "brendan_lines.lua")
VOICE_LUA = os.path.join(RES, "server", "brendan_voice.lua")
AUDIO = os.path.join(RES, "audio", "brendan")
TEMPLATE = os.path.join(HERE, "voice", "brendan-voice-edge.template.html")

# what the text-to-speech says better spelled another way (the line itself is unchanged)
SAY = [("NCX", "N C X"), ("Broseph", "Bro-seph")]

# Brendan's voice: smooth and clean (r26c, the owner after hearing Windows' David: "he sound like a robot the voice
# needs to be smooth") -- a stock natural voice, nothing added that makes it robotic: the rumble cut, a touch of
# presence, gentle levelling. It imitates no one.
CHAIN = ("highpass=f=75,"
         "equalizer=f=3000:t=q:w=1.2:g=1.5,"
         "acompressor=threshold=-22dB:ratio=2:attack=12:release=180:makeup=1.5")
LUFS, TP = -17, -2.0
RATE, KBPS = 24000, "64k"


def text_hash(text):
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:10]


def load_lines():
    from lupa.lua54 import LuaRuntime
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute("CrystalPalace = {}")
    lua.execute(open(LINES_LUA, encoding="utf-8").read())
    L = lua.globals().CrystalPalace.brendanLines
    out = []
    for topic in sorted(L.keys()):
        lst = L[topic]
        for i in range(1, len(lst) + 1):
            text = lst[i]
            lid = "%s_%02d" % (topic.lower(), i)
            assert re.match(r"^[a-z0-9_]+$", lid), lid
            assert "\t" not in text and '"' not in text and "{" not in text, (lid, text)
            assert all(ord(c) < 128 for c in text), (lid, text)
            out.append((lid, topic, i, text))
    return out


def say_text(text):
    s = text
    for a, b in SAY:
        s = re.sub(r"\b%s\b" % re.escape(a), b, s)
    return s


def cmd_lines(path):
    rows = load_lines()
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write("id\tsay\ttext\r\n")
        for lid, _, _, text in rows:
            f.write("%s\t%s\t%s\r\n" % (lid, say_text(text), text))
    print("lines.tsv: %d line(s), %d characters" % (len(rows), sum(len(r[3]) for r in rows)))


def cmd_page(outdir):
    rows = load_lines()
    t = open(TEMPLATE, encoding="utf-8").read()
    assert t.count("__LINES__") == 1, "the template's __LINES__"
    os.makedirs(outdir, exist_ok=True)
    page = t.replace("__LINES__", json.dumps([[lid, say_text(text)] for lid, _, _, text in rows]))
    with open(os.path.join(outdir, "Brendan-Voice-Edge.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(page)
    with open(os.path.join(outdir, "Record-Brendan-Voice-in-Edge.bat"), "w", encoding="ascii", newline="\r\n") as f:
        f.write('@echo off\ntitle Crystal Palace - Brendan\'s voice in Microsoft Edge\n'
                'start "" msedge "%~dp0Brendan-Voice-Edge.html"\n')
    print("Brendan-Voice-Edge.html: %d line(s); open it with Record-Brendan-Voice-in-Edge.bat on a Windows PC" % len(rows))


def r128(path, af=None):
    """EBU R128 integrated loudness (LUFS) and true peak (dBTP) of a file (after `af`), with ffmpeg's ebur128 meter."""
    args = ["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", (af + "," if af else "") + "ebur128=peak=true", "-f", "null", "-"]
    err = subprocess.run(args, capture_output=True, text=True).stderr
    summ = err[err.rfind("Summary:"):]
    i = re.search(r"I:\s+(-?[\d.]+|-inf) LUFS", summ)
    tp = re.search(r"Peak:\s+(-?[\d.]+|-inf) dBFS", summ)
    if not i or not tp:
        raise SystemExit("ffmpeg gave no loudness for %s: %s" % (path, err[-300:]))
    return float(i.group(1)), float(tp.group(1))


def ffjson(args):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats"] + args, capture_output=True, text=True)
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr, re.S)
    if not m:
        raise SystemExit("ffmpeg gave no loudness: " + r.stderr[-400:])
    return json.loads(m.group(0))


def channels(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=channels", "-of",
                        "csv=p=0", path], capture_output=True, text=True, check=True)
    return int(r.stdout.strip().split(",")[0] or 1)


def duration(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                       capture_output=True, text=True, check=True)
    return float(r.stdout.strip())


def cmd_process(wavdir, mp3dir, only=None):
    rows = load_lines()
    os.makedirs(mp3dir, exist_ok=True)
    levels = []
    trims = json.load(open(os.path.join(wavdir, "trims.json"))) if os.path.exists(os.path.join(wavdir, "trims.json")) else {}
    for lid, _, _, text in rows:
        if only and lid not in only:
            continue
        src = None
        for ext in (".webm", ".wav", ".flac"):
            if os.path.exists(os.path.join(wavdir, lid + ext)):
                src = os.path.join(wavdir, lid + ext)
                break
        if not src:
            raise SystemExit("no take for %s in %s" % (lid, wavdir))
        # mono, the silence at both ends trimmed (60 ms kept), the voice, then two-pass loudness; a take with something else
        # before the voice (trims.json in the take folder: id -> seconds to cut from its start) is cut there first
        cut = trims.get(lid)
        pre = ("atrim=start=%.3f,asetpts=PTS-STARTPTS," % cut if cut else "") + ("pan=mono|c0=0.5*c0+0.5*c1," if channels(src) == 2 else "") + ("silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.06,"
               "areverse,silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.06,areverse,"
               "apad=pad_dur=0.12," + CHAIN)
        # the gain that brings the line to LUFS (measured with the EBU R128 meter: right for short lines too), then a
        # brick-wall limiter so a short, peaky line reaches it as well (its few loudest instants held under TP)
        before, _ = r128(src, pre)
        gain = LUFS - before
        af = pre + (",volume=%.2fdB,alimiter=limit=%.4f:attack=1:release=60:level=disabled,aresample=%d"
                    % (gain, 10 ** ((TP - 0.5) / 20), RATE))
        dst = os.path.join(mp3dir, lid + ".mp3")
        subprocess.run(["ffmpeg", "-hide_banner", "-v", "error", "-y", "-i", src, "-af", af, "-ac", "1", "-ar", str(RATE),
                        "-c:a", "libmp3lame", "-b:a", KBPS, "-id3v2_version", "0", "-write_xing", "1",
                        "-map_metadata", "-1", dst], check=True)
        i_out, tp_out = r128(dst)
        d = duration(dst)
        levels.append("%-26s %6.2f s  I %6.1f LUFS  TP %5.1f dBTP  gain %+5.1f dB  %6d bytes  %s" % (
            lid, d, i_out, tp_out, gain, os.path.getsize(dst), text_hash(text)))
        print(levels[-1], flush=True)
    with open(os.path.join(mp3dir, "levels.txt"), "w") as f:
        f.write("\n".join(levels) + "\n")


def cmd_table(mp3dir, voice_name):
    rows = load_lines()
    os.makedirs(AUDIO, exist_ok=True)
    keep = set()
    entries = []
    total = 0.0
    nbytes = 0
    for lid, topic, i, text in rows:
        src = os.path.join(mp3dir, lid + ".mp3")
        if not os.path.exists(src):
            raise SystemExit("no clip for %s" % lid)
        d = duration(src)
        assert 0.6 <= d <= 12.0, (lid, d)
        dst = os.path.join(AUDIO, lid + ".mp3")
        shutil.copyfile(src, dst)
        keep.add(lid + ".mp3")
        total += d
        nbytes += os.path.getsize(dst)
        entries.append('    %s = { topic = "%s", n = %d, file = "audio/brendan/%s.mp3", seconds = %.2f, text = "%s" },'
                       % (lid, topic, i, lid, d, text_hash(text)))
    stray = sorted(f for f in os.listdir(AUDIO) if f not in keep)
    assert not stray, ("clips no line uses", stray)
    lua = ['-- Crystal Palace (server): Brendan\'s voice (r26c) -- GENERATED by generator/brendan_voice.py table; do not edit.',
           '-- Every line in server/brendan_lines.lua has its clip: its id (<topic>_<nn>), the file, its length, and the',
           '-- first 10 hex digits of the SHA-1 of the line it was spoken from (tests/run_tests.py checks each line against',
           '-- it, so a line changed without a new clip fails the tests). The voice:',
           '-- %s,' % voice_name,
           '-- recorded by the owner on his PC (Brendan-Voice-Edge.html), cleaned and levelled; a stock voice: it imitates',
           '-- no one.',
           'CrystalPalace = CrystalPalace or {}',
           'CrystalPalace.brendanVoice = {',
           '  voice = "%s",' % voice_name,
           '  count = %d, seconds = %.1f, bytes = %d,' % (len(entries), total, nbytes),
           '  lines = {'] + entries + ['  },', '}', '']
    open(VOICE_LUA, "w", encoding="utf-8").write("\n".join(lua))
    print("brendan_voice.lua: %d clips, %.1f min, %.2f MB" % (len(entries), total / 60, nbytes / 1e6))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["lines"]:
        cmd_lines(a[1])
    elif a[:1] == ["page"]:
        cmd_page(a[1])
    elif a[:1] == ["process"]:
        only = None
        if "--only" in a:
            only = set(a[a.index("--only") + 1].split(","))
        cmd_process(a[1], a[2], only)
    elif a[:1] == ["table"]:
        cmd_table(a[1], a[2])
    else:
        raise SystemExit(__doc__)
