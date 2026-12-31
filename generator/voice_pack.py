#!/usr/bin/env python3
"""The palace's voices (r43): Brendan's lines and the airlocks' announcer, made with Kokoro-82M, an open voice model whose licence
(Apache 2.0, https://huggingface.co/hexgrad/Kokoro-82M) allows any use of what it says, commercial use too. Nobody's voice is
imitated. They took the place of r26c's (a Microsoft Edge voice) and r26's (Windows' text-to-speech), which had no such licence.

  python3 voice_pack.py --list
      every line by id, as the model is given it (tests/run_tests.py holds it against server/brendan_lines.lua)
  python3 voice_pack.py make <model folder> <out folder> [--only id,id]
      Brendan's clips (<out>/brendan/<topic>_<nn>.mp3) and the announcer's (<out>/airlock_<line>_<voice>.mp3)
  python3 voice_pack.py install <out folder>
      the clips into resources/crystal_palace/audio/, server/brendan_voice.lua written from them (each line's clip, its length, the
      SHA-1 of its text), and the announcer's lengths printed for shared/config.lua (airlock.sounds)

The model folder is a download of https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX: tokenizer.json, onnx/model.onnx (the
half-precision one gives silence on some lines) and voices/am_puck.bin, am_fenrir.bin, af_heart.bin, am_michael.bin. `make` needs
ffmpeg on PATH and the packages misaki, spacy with en_core_web_sm, espeakng-loader, phonemizer-fork, onnxruntime, numpy, scipy,
soundfile (and lupa for the lines, or --lines: a JSON list of [id, text])."""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import warnings

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "..", "resources", "crystal_palace")
AUDIO = os.path.join(RES, "audio")
VOICE_NAME = "Kokoro, an open voice model: am_puck 0.6 and am_fenrir 0.4, at speed 0.88"
BRENDAN, BRENDAN_SPEED = {"am_puck": 0.6, "am_fenrir": 0.4}, 0.88
# what is said another way than it is spelled, in the model's own notation (the line itself is unchanged)
SAY = [(r"\bNCX\b", "N C X"), (r"\bBroseph\b", "[Broseph](/bɹˈOsəf/)"), (r"\b(the|a) can (?=say|opening)", r"\1 [can](/kˈæn/) "),
       (r"\bCans\b", "[Cans](/kˈænz/)")]
# the announcer: config.airlock.voice -> the model's voice, its speed, the pauses that let the pressure line's words end 5.43 s into its
# clip (the door opens a beat later)
ANNOUNCERS = {"heart": ("af_heart", 0.95, 0.535), "michael": ("am_michael", 0.95, 0.39)}
CHAIN = ("silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.06,areverse,"
         "silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.06,areverse,apad=pad_dur=0.12,"
         "highpass=f=75,equalizer=f=3000:t=q:w=1.2:g=1.5,acompressor=threshold=-22dB:ratio=2:attack=12:release=180:makeup=1.5")


def announcements(gap):
    """line -> (words, the pause after them in seconds, half tones up)"""
    done = [("Operation completed.", 0.38, 0), ("Operation completed.", 0.42, -0.7)]
    return {"pressure": [("Pressure differential detected.", gap, 0), ("Pressure stabilizing.", gap, 0), ("Please wait.", 0, 0)],
            "welcome": done + [("Welcome to the Crystal Palace.", 0, 0)], "departure": done + [("Have a safe flight.", 0, 0)]}


def text_hash(text):
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:10]


def load_lines():
    """[(id, topic, number, text)] of server/brendan_lines.lua"""
    from lupa.lua54 import LuaRuntime
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute("CrystalPalace = {}")
    lua.execute(open(os.path.join(RES, "server", "brendan_lines.lua"), encoding="utf-8").read())
    L, out = lua.globals().CrystalPalace.brendanLines, []
    for topic in sorted(L.keys()):
        for i in range(1, len(L[topic]) + 1):
            text, lid = L[topic][i], "%s_%02d" % (topic.lower(), i)
            assert re.match(r"^[a-z0-9_]+$", lid) and all(32 <= ord(c) < 127 for c in text), (lid, text)
            out.append((lid, topic, i, text))
    return out


def said(text):
    for a, b in SAY:
        text = re.sub(a, b, text)
    return text


class Voice:
    def __init__(self, folder):
        warnings.filterwarnings("ignore")
        import onnxruntime as ort
        from misaki import en, espeak
        self.folder, self.styles = folder, {}
        self.vocab = json.load(open(os.path.join(folder, "tokenizer.json"), encoding="utf-8"))["model"]["vocab"]
        self.net = ort.InferenceSession(os.path.join(folder, "onnx", "model.onnx"), providers=["CPUExecutionProvider"])
        self.sounds = en.G2P(trf=False, british=False, fallback=espeak.EspeakFallback(british=False), unk="?")

    def style(self, name):
        import numpy as np
        if name not in self.styles:
            self.styles[name] = np.fromfile(os.path.join(self.folder, "voices", name + ".bin"), np.float32).reshape(-1, 1, 256)
        return self.styles[name]

    def say(self, text, who, speed):
        """24 kHz, mono"""
        import numpy as np
        ids = [self.vocab[c] for c in self.sounds(said(text))[0] if c in self.vocab]
        style = sum(self.style(n) * w for n, w in who.items()) if isinstance(who, dict) else self.style(who)
        x = self.net.run(None, {"input_ids": np.array([[0] + ids + [0]], np.int64), "style": style[len(ids)].astype(np.float32),
                                "speed": np.array([speed], np.float32)})[0]
        x = np.asarray(x, np.float32).reshape(-1)
        assert np.isfinite(x).all() and np.abs(x).max() > 0.05, "silence: " + text
        return x


def loudness(path, before=""):
    """EBU R128 integrated loudness (LUFS) of a file, after `before`"""
    e = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", (before + "," if before else "") + "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    return float(re.search(r"I:\s+(-?[\d.]+)", e[e.rfind("Summary:"):])[1])


def encode(wav, mp3, before, lufs, peak, rate, bits):
    """the gain that brings it to `lufs`, a limiter that holds the peaks under `peak`, a mono mp3"""
    af = (before + "," if before else "") + "volume=%.2fdB,alimiter=limit=%.4f:attack=1:release=60:level=disabled,aresample=%d" % (
        lufs - loudness(wav, before), 10 ** ((peak - 0.5) / 20), rate)
    subprocess.run(["ffmpeg", "-hide_banner", "-v", "error", "-y", "-i", wav, "-af", af, "-ac", "1", "-ar", str(rate), "-c:a", "libmp3lame", "-b:a", bits,
                    "-id3v2_version", "0", "-write_xing", "1", "-map_metadata", "-1", mp3], check=True)


def announce(voice, parts, who, speed, R=44100, at=0.72, tail=1.0):
    """a chime (880, then 698 Hz: a small bell), the words through a loudspeaker, a little room"""
    import numpy as np
    from scipy.signal import butter, fftconvolve, resample_poly, sosfilt

    def bell(f, a):
        t = np.arange(int(R * 0.9)) / R
        return a * (np.sin(2 * np.pi * f * t) * np.exp(-t / 0.30) + 0.28 * np.sin(4 * np.pi * f * t) * np.exp(-t / 0.20)
                    + 0.20 * np.sin(2 * np.pi * 2.76 * f * t) * np.exp(-t / 0.12)) * np.minimum(1, t / 0.004)
    words = []
    for text, gap, half in parts:
        x = voice.say(text, who, speed)
        k = np.where(np.convolve(np.abs(x), np.ones(240) / 240, "same") > 0.006)[0]
        x = resample_poly(x[max(0, k[0] - 480):k[-1] + 720], 147, 80)
        if half:
            f = 2 ** (half / 12)
            x = np.interp(np.arange(int(len(x) / f)) * f, np.arange(len(x)), x)
        words += [x / np.abs(x).max() * 0.8, np.zeros(int(R * gap))]
    s = np.concatenate(words)
    y = np.zeros(int(R * at) + len(s) + int(R * tail))
    for t0, b in ((0.0, bell(880, 0.30)), (0.30, bell(698.46, 0.34))):
        y[int(R * t0):int(R * t0) + len(b)] += b
    p = np.tanh(1.7 * sosfilt(butter(3, [260, 6200], "band", fs=R, output="sos"), s)) / np.tanh(1.7)
    y[int(R * at):int(R * at) + len(p)] += 0.62 * p
    n = int(R * 0.9)
    room = sosfilt(butter(2, [350, 4500], "band", fs=R, output="sos"), np.random.default_rng(77).standard_normal(n) * np.exp(-np.arange(n) / (R * 0.13)))
    y = y + 0.17 * fftconvolve(y, room / np.sqrt((room ** 2).sum()))[:len(y)]
    y[-int(R * 0.25):] *= np.linspace(1, 0, int(R * 0.25))
    return y * 0.86 / np.abs(y).max(), len(y) / R - tail - 0.03        # (the clip, where its words end)


def duration(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path], capture_output=True, text=True, check=True)
    return float(r.stdout.strip())


def make(a):
    import soundfile as sf
    rows = json.load(open(a.lines, encoding="utf-8")) if a.lines else [(i, t) for i, _, _, t in load_lines()]
    only, voice, t0, n, ends = set(a.only.split(",")) - {""}, Voice(a.model), time.time(), 0, {}
    os.makedirs(os.path.join(a.out, "brendan"), exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, "take.wav")
        for lid, text in rows:
            if only and lid not in only:
                continue
            sf.write(wav, voice.say(text, BRENDAN, BRENDAN_SPEED), 24000, subtype="PCM_16")
            encode(wav, os.path.join(a.out, "brendan", lid + ".mp3"), CHAIN, -17, -2.0, 24000, "64k")
            n += 1
            print("%4d %-26s %s" % (n, lid, text), flush=True)
        for name, (who, speed, gap) in ANNOUNCERS.items():
            for line, parts in announcements(gap).items():
                lid = "airlock_%s_%s" % (line, name)
                if only and lid not in only:
                    continue
                y, ends[lid] = announce(voice, parts, who, speed)
                sf.write(wav, y, 44100, subtype="PCM_16")
                encode(wav, os.path.join(a.out, lid + ".mp3"), "", -16.4, -1.9, 44100, "96k")
                n += 1
                print("%4d %-26s words end at %.2f s: %s" % (n, lid, ends[lid], " ".join(p[0] for p in parts)), flush=True)
    print(n, "clips in", round(time.time() - t0), "s")


def install(a):
    rows, entries, total, nbytes = load_lines(), [], 0.0, 0
    dst = os.path.join(AUDIO, "brendan")
    os.makedirs(dst, exist_ok=True)
    for lid, topic, i, text in rows:
        src = os.path.join(a.out, "brendan", lid + ".mp3")
        d = duration(src)
        assert 0.6 <= d <= 12.0, (lid, d)
        shutil.copyfile(src, os.path.join(dst, lid + ".mp3"))
        total, nbytes = total + d, nbytes + os.path.getsize(src)
        entries.append('    %s = { topic = "%s", n = %d, file = "audio/brendan/%s.mp3", seconds = %.2f, text = "%s" },' % (lid, topic, i, lid, d, text_hash(text)))
    stray = sorted(set(os.listdir(dst)) - {r[0] + ".mp3" for r in rows})
    assert not stray, ("clips no line uses", stray)
    lua = ["-- Crystal Palace (server): Brendan's voice (r26c; r43: a new one) -- GENERATED by generator/voice_pack.py install; do not edit.",
           "-- Every line in server/brendan_lines.lua has its clip: its id (<topic>_<nn>), the file, its length, and the",
           "-- first 10 hex digits of the SHA-1 of the line it was spoken from (tests/run_tests.py checks each line against",
           "-- it, so a line changed without a new clip fails the tests). The voice:",
           "-- %s." % VOICE_NAME,
           "-- Its licence (Apache 2.0) allows any use; it imitates no one.",
           "CrystalPalace = CrystalPalace or {}", "CrystalPalace.brendanVoice = {", '  voice = "%s",' % VOICE_NAME,
           "  count = %d, seconds = %.1f, bytes = %d," % (len(entries), total, nbytes), "  lines = {"] + entries + ["  },", "}", ""]
    open(os.path.join(RES, "server", "brendan_voice.lua"), "w", encoding="utf-8").write("\n".join(lua))
    print("brendan_voice.lua: %d clips, %.1f min, %.2f MB" % (len(entries), total / 60, nbytes / 1e6))
    for line in ("pressure", "welcome", "departure"):
        d = {}
        for name in ANNOUNCERS:
            f = "airlock_%s_%s.mp3" % (line, name)
            shutil.copyfile(os.path.join(a.out, f), os.path.join(AUDIO, f))
            d[name] = duration(os.path.join(AUDIO, f))
        print("airlock.sounds.%s.seconds = { %s }" % (line, ", ".join("%s = %.2f" % x for x in d.items())))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--list", action="store_true")
    sub = ap.add_subparsers(dest="what")
    m = sub.add_parser("make")
    m.add_argument("model")
    m.add_argument("out")
    m.add_argument("--only", default="")
    m.add_argument("--lines", default="", help="the lines from a JSON list of [id, text], for a Python without lupa")
    i = sub.add_parser("install")
    i.add_argument("out")
    a = ap.parse_args()
    if a.list:
        print(json.dumps([[lid, said(text)] for lid, _, _, text in load_lines()]))
    elif a.what == "make":
        make(a)
    elif a.what == "install":
        install(a)
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
