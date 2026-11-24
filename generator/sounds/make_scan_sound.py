"""r28: the Sky Port checkpoint's scanner sound (audio/checkpoint_scan.mp3), synthesized: a soft sweep as the gate's
light passes over the traveller (0.0-0.95 s), then a two-note chime, "clear" (1.05-1.55 s). Mono 44.1 kHz.
Usage: python3 make_scan_sound.py <out.mp3>   (needs numpy and ffmpeg)"""
import subprocess, sys, tempfile, wave
import numpy as np

RATE = 44100
out = sys.argv[1]
t_total = 1.85
n = int(RATE * t_total)
t = np.arange(n) / RATE
y = np.zeros(n)
rng = np.random.default_rng(28)

# the sweep: a sine gliding 700 -> 1500 -> 900 Hz with a faint airy noise band, rising and falling
s0, s1 = 0.0, 0.95
m = (t >= s0) & (t < s1)
u = (t[m] - s0) / (s1 - s0)
freq = 700 + 800 * np.sin(np.pi * u) ** 1.2 + 200 * u
phase = 2 * np.pi * np.cumsum(freq) / RATE
env = np.sin(np.pi * u) ** 1.5
tone = 0.30 * np.sin(phase) + 0.08 * np.sin(2 * phase)
noise = rng.standard_normal(m.sum())
# band-limit the noise (moving average high-cut, minus a slower one for a low-cut)
k1, k2 = 6, 60
nf = np.convolve(noise, np.ones(k1) / k1, "same") - np.convolve(noise, np.ones(k2) / k2, "same")
y[m] += env * (tone + 0.10 * nf)
# a fast shimmer on top (the light's scan lines)
y[m] += env * 0.05 * np.sin(2 * np.pi * 3200 * t[m]) * (0.5 + 0.5 * np.sin(2 * np.pi * 14 * t[m]))


def chime(start, f, dur, amp):
    mm = (t >= start) & (t < start + dur + 0.35)
    tt = t[mm] - start
    a = np.minimum(1.0, tt / 0.008) * np.exp(-tt / (dur * 0.9))
    return mm, amp * a * (np.sin(2 * np.pi * f * tt) + 0.25 * np.sin(2 * np.pi * 2 * f * tt) + 0.08 * np.sin(2 * np.pi * 3 * f * tt))


for start, f, dur, amp in ((1.05, 1318.5, 0.14, 0.42), (1.21, 1760.0, 0.30, 0.46)):
    mm, c = chime(start, f, dur, amp)
    y[mm] += c

y *= 0.89 / np.max(np.abs(y))                                  # -1 dBFS peak
fade = int(0.02 * RATE)
y[-fade:] *= np.linspace(1, 0, fade)
pcm = (y * 32767).astype(np.int16)
with tempfile.NamedTemporaryFile(suffix=".wav") as tmp:
    with wave.open(tmp.name, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE); w.writeframes(pcm.tobytes())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp.name, "-codec:a", "libmp3lame", "-b:a", "128k",
                    "-ac", "1", "-ar", str(RATE), out], check=True)
print("%s: %.2f s" % (out, t_total))
