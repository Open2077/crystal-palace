#!/usr/bin/env python3
"""The rocket ride's sounds (r42), synthesised here (no recording): python3 make_rocket_sounds.py <out dir>

client/rocket.lua plays them on the palace's audio page (client/audio.lua) at the ride's own times (shared/rocket.lua):
  rocket_count.mp3      10.4 s from T-10: a tone a second, a higher one at the lift-off
  rocket_launch.mp3     38 s from T-3.4: the pumps' whine, the ignition, the roar at the lift-off, thinning as the air does,
                        gone in the clouds (T+32)
  rocket_burn.mp3       15 s from 0.4 s before the deorbit burn: engines, then the entry's rumble
  rocket_landing.mp3    35 s from the jump: wind, the landing burn (19 s before the touchdown), the touchdown (31 s), steam
  rocket_cabin.mp3      60 s: the cabin in space: air, a hum, a relay now and then
  rocket_thrusters.mp3  3.2 s: attitude thrusters, puffs
  rocket_shades.mp3     3.4 s: the window shades' motors
  rocket_dock.mp3       3 s: the docking latches
Mono, 44.1 kHz, MP3. Deterministic."""
import os
import subprocess
import sys
import tempfile
import wave

import numpy as np
from scipy.signal import butter, sosfilt

SR = 44100
OUT = sys.argv[1] if len(sys.argv) > 1 else "."


def n_(s):
    return int(round(s * SR))


def noise(s, seed):
    return np.random.default_rng(seed).standard_normal(n_(s))


def band(x, lo, hi, order=2):
    if lo and hi:
        sos = butter(order, [lo, hi], "bandpass", fs=SR, output="sos")
    elif lo:
        sos = butter(order, lo, "highpass", fs=SR, output="sos")
    else:
        sos = butter(order, hi, "lowpass", fs=SR, output="sos")
    return sosfilt(sos, x)


def env(s, pts):
    """a line through (second, value) points"""
    t = np.arange(n_(s)) / SR
    return np.interp(t, [p[0] for p in pts], [p[1] for p in pts])


def norm(x):
    return x / (np.std(x) + 1e-9)


def swell(s, seed, rate):
    """a slow random swing about 1 (rate: swings a second)"""
    k = max(4, int(s * rate) + 4)
    v = np.random.default_rng(seed).standard_normal(k)
    t = np.arange(n_(s)) / SR * rate
    i = np.clip(t.astype(int), 0, k - 3)
    f = t - i
    f = f * f * (3 - 2 * f)
    return v[i] * (1 - f) + v[i + 1] * f


def crackle(s, seed, rate):
    """a big engine's crackle: sharp fronts with slower tails, `rate` a second"""
    r = np.random.default_rng(seed)
    x = np.zeros(n_(s) + SR)
    for at in np.sort(r.uniform(0, s, int(rate * s))):
        i = n_(at)
        ln = int(r.uniform(0.002, 0.012) * SR)
        a = r.uniform(0.3, 1.0) ** 2
        x[i:i + ln] += a * np.exp(-np.arange(ln) / (0.25 * ln))
        x[i + ln:i + 3 * ln] -= a * 0.18 * np.hanning(2 * ln)
    return band(x[:n_(s)], 60, 7000)


def engine(s, seed):
    """a rocket engine near by: a floor of low noise that swings, a body, the crackle, a hiss over it"""
    low = norm(band(noise(s, seed), 18, 70)) * (1 + 0.25 * swell(s, seed + 1, 3.0))
    body = norm(band(noise(s, seed + 2), 70, 420)) * (1 + 0.20 * swell(s, seed + 3, 7.0))
    mid = norm(band(noise(s, seed + 4), 420, 1800)) * (1 + 0.30 * swell(s, seed + 5, 11.0))
    top = norm(band(noise(s, seed + 6), 1800, 6500))
    cr = norm(crackle(s, seed + 7, 90))
    return low, body, mid, top, cr


def save(name, x, peak=0.92, kbps=112, fade=0.02):
    x = np.tanh(x * 1.0)
    k = n_(fade)
    x[:k] *= np.linspace(0, 1, k)
    x[-k:] *= np.linspace(1, 0, k)
    x = x / np.max(np.abs(x)) * peak
    pcm = (x * 32767).astype("<i2").tobytes()
    with tempfile.TemporaryDirectory() as d:
        w = os.path.join(d, "a.wav")
        with wave.open(w, "wb") as f:
            f.setnchannels(1), f.setsampwidth(2), f.setframerate(SR)
            f.writeframes(pcm)
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", w, "-map_metadata", "-1", "-fflags", "+bitexact",
                        "-c:a", "libmp3lame", "-b:a", "%dk" % kbps, os.path.join(OUT, name)], check=True)
    print("%-22s %5.1f s %7d bytes" % (name, len(x) / SR, os.path.getsize(os.path.join(OUT, name))))


def tone(f, s, a=0.004, d=0.08):
    t = np.arange(n_(s)) / SR
    return np.sin(2 * np.pi * f * t) * np.minimum(1, t / a) * np.minimum(1, (s - t) / d)


# ---- the countdown
x = np.zeros(n_(10.4))
for k in range(10):
    b = tone(880 if k < 7 else 1175, 0.13) * 0.7
    x[n_(k):n_(k) + len(b)] += b
b = (tone(1760, 0.36, d=0.25) + 0.5 * tone(880, 0.36, d=0.25)) * 0.7
x[n_(10.0):n_(10.0) + len(b)] += b[:len(x) - n_(10.0)]
save("rocket_count.mp3", x, 0.7, 64)

# ---- the launch: 0 = T-3.4
S = 38.0
low, body, mid, top, cr = engine(S, 11)
t = np.arange(n_(S)) / SR
f = np.interp(t, [0, 0.5, 2.6, 3.4], [180, 420, 1500, 1750])
whine = np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.5 * np.sin(2 * np.pi * np.cumsum(f * 1.503) / SR)
g = env(S, [(0, 0), (0.35, 0.0), (0.55, 0.55), (1.6, 0.5), (3.1, 0.95), (3.6, 1.0), (12, 1.0), (22, 0.62), (32, 0.30), (35.4, 0.12), (S, 0.0)])
high = env(S, [(0, 1), (4, 1), (14, 0.75), (26, 0.25), (S, 0.05)])                       # the air thins: the hiss and the crackle go first
x = g * (0.75 * low + 0.55 * body + high * (0.34 * mid + 0.13 * top + 0.40 * cr))
x += 0.10 * whine * env(S, [(0, 0), (0.6, 0.5), (2.6, 1.0), (3.6, 0.35), (6, 0.0), (S, 0)])
bang = norm(band(noise(1.6, 91), 25, 900)) * env(1.6, [(0, 1), (0.08, 1), (0.5, 0.3), (1.6, 0)])
x[n_(0.5):n_(0.5) + len(bang)] += 0.9 * bang
save("rocket_launch.mp3", x * 0.8, 0.96, 128, 0.05)

# ---- the deorbit burn and the entry
S = 15.0
low, body, mid, top, cr = engine(S, 41)
g = env(S, [(0, 0), (0.25, 0.1), (0.6, 0.9), (2.0, 0.8), (8.0, 0.85), (12.4, 1.0), (13.8, 0.6), (S, 0)])
ent = env(S, [(0, 0), (8.0, 0.0), (11.0, 0.8), (13.0, 1.0), (S, 0.1)])
wind = norm(band(noise(S, 47), 250, 2600)) * (1 + 0.5 * swell(S, 48, 5.0))
x = g * (0.70 * low + 0.45 * body + 0.10 * mid) + ent * (0.35 * wind + 0.5 * body * (1 + 0.6 * swell(S, 49, 14.0)))
save("rocket_burn.mp3", x * 0.8, 0.92, 112, 0.05)

# ---- the fall and the landing: 0 = 0.5 s after the jump; the burn from 11.5 s, the touchdown at 30.5 s
S = 35.0
low, body, mid, top, cr = engine(S, 71)
wind = norm(band(noise(S, 77), 180, 2200)) * (1 + 0.45 * swell(S, 78, 3.0))
rush = norm(band(noise(S, 79), 40, 200)) * (1 + 0.4 * swell(S, 80, 6.0))
fall = env(S, [(0, 0.1), (1.5, 1.0), (10, 0.85), (20, 0.45), (30, 0.10), (31, 0.0), (S, 0)])
g = env(S, [(0, 0), (11.4, 0.0), (11.7, 0.8), (14.0, 0.75), (24.0, 0.85), (29.6, 1.0), (30.6, 0.9), (31.4, 0.10), (32.4, 0.0), (S, 0)])
steam = norm(band(noise(S, 81), 1200, 9000)) * env(S, [(0, 0), (30.8, 0), (31.4, 0.5), (32.6, 0.32), (34.6, 0.05), (S, 0)])
x = fall * (0.30 * wind + 0.35 * rush) + g * (0.75 * low + 0.55 * body + 0.30 * mid + 0.10 * top + 0.38 * cr) + 0.35 * steam
bang = norm(band(noise(1.2, 92), 25, 700)) * env(1.2, [(0, 1), (0.06, 1), (0.4, 0.25), (1.2, 0)])
x[n_(11.45):n_(11.45) + len(bang)] += 0.8 * bang
thud = tone(46, 0.9, d=0.7) * 1.6 + tone(83, 0.9, d=0.85) * 0.7
x[n_(30.5):n_(30.5) + len(thud)] += 1.6 * thud
save("rocket_landing.mp3", x * 0.8, 0.96, 128, 0.05)

# ---- the cabin in space
S = 60.0
t = np.arange(n_(S)) / SR
air = norm(band(noise(S, 101), 200, 1400)) * (1 + 0.10 * swell(S, 102, 0.5))
hum = np.sin(2 * np.pi * 98 * t) + 0.5 * np.sin(2 * np.pi * 147 * t + 1) + 0.25 * np.sin(2 * np.pi * 294 * t + 2)
x = 0.16 * air + 0.05 * hum * (1 + 0.15 * swell(S, 103, 0.3))
r = np.random.default_rng(104)
for at in (4.3, 9.1, 9.6, 17.8, 24.2, 31.5, 31.9, 32.2, 41.0, 48.7, 49.3):
    c = band(noise(0.03, int(at * 10)), 900, 5200) * np.exp(-np.arange(n_(0.03)) / (0.004 * SR))
    x[n_(at):n_(at) + len(c)] += 0.35 * r.uniform(0.5, 1.0) * c
x *= env(S, [(0, 0), (2.0, 1), (S - 3.0, 1), (S, 0)])
save("rocket_cabin.mp3", x, 0.55, 64, 0.05)

# ---- the attitude thrusters
S = 3.2
x = np.zeros(n_(S))
for k, (at, ln, a) in enumerate(((0.0, 0.42, 1.0), (0.62, 0.20, 0.7), (1.05, 0.55, 0.9), (2.1, 0.25, 0.6))):
    p = norm(band(noise(ln + 0.35, 120 + k), 700, 6000)) * env(ln + 0.35, [(0, 0), (0.012, 1), (ln, 0.8), (ln + 0.05, 0.15), (ln + 0.35, 0)])
    q = norm(band(noise(ln + 0.35, 140 + k), 60, 260)) * env(ln + 0.35, [(0, 0), (0.01, 1), (ln, 0.6), (ln + 0.06, 0.05), (ln + 0.35, 0)])
    x[n_(at):n_(at) + len(p)] += a * (0.5 * p + 0.5 * q)
save("rocket_thrusters.mp3", x * 0.6, 0.85, 80)

# ---- the shades
S = 3.4
t = np.arange(n_(S)) / SR
f = np.interp(t, [0, 0.25, 3.0, 3.3, S], [90, 210, 226, 120, 100])
m = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.35 + np.sin(2 * np.pi * np.cumsum(f * 3.98) / SR) * 0.3
m = band(m, 120, 2400) + 0.25 * norm(band(noise(S, 160), 900, 4000)) * (0.6 + 0.4 * np.sign(np.sin(2 * np.pi * 26 * t)))
x = m * env(S, [(0, 0), (0.15, 1), (3.05, 1), (3.2, 0), (S, 0)])
k = band(noise(0.12, 161), 80, 1500) * np.exp(-np.arange(n_(0.12)) / (0.018 * SR))
x[n_(3.15):n_(3.15) + len(k)] += 3.0 * k
save("rocket_shades.mp3", x, 0.7, 80)

# ---- the docking latches
S = 3.0
x = np.zeros(n_(S))
for k, (at, a, f0) in enumerate(((0.12, 1.0, 58), (0.50, 0.55, 74), (0.68, 0.5, 71), (1.35, 0.7, 63))):
    ln = 1.2
    tt = np.arange(n_(ln)) / SR
    h = sum(w * np.sin(2 * np.pi * f0 * r_ * tt + 0.7 * k) * np.exp(-tt * dec) for r_, w, dec in
            ((1, 1.0, 5), (2.31, 0.5, 8), (4.1, 0.35, 11), (6.73, 0.22, 16), (11.2, 0.12, 24)))
    h += 0.8 * norm(band(noise(ln, 170 + k), 90, 2600)) * np.exp(-tt * 38)
    i = n_(at)
    x[i:i + len(h)] += (a * h)[:len(x) - i]
save("rocket_dock.mp3", x * 0.7, 0.92, 96)
