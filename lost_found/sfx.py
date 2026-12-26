"""Musik + Soundeffekte für „The Lost & Found“ (synchron zu lf_shots.py).

  python sfx.py <work>   -> <work>/music_sfx.wav
"""
import math
import os
import sys
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "boxer_roulette"))
import audio as A  # noqa: E402

SR = A.SR
TOTAL = 70.3
N = int(TOTAL * SR)
rng = np.random.default_rng(7)
L = np.zeros(N)
R = np.zeros(N)


def add(x, t, g=1.0, pan=0.0):
    i = int(t * SR)
    if i >= N or i < 0:
        return
    x = x[: N - i] * g
    L[i:i + len(x)] += x * (1 - max(0, pan))
    R[i:i + len(x)] += x * (1 + min(0, pan))


def tt(d):
    return np.arange(int(d * SR)) / SR


def fade(x, a=0.3, b=0.3):
    n = len(x)
    e = np.ones(n)
    na, nb = min(n, int(a * SR)), min(n, int(b * SR))
    if na:
        e[:na] = np.linspace(0, 1, na)
    if nb:
        e[-nb:] = np.minimum(e[-nb:], np.linspace(1, 0, nb))
    return x * e


def lp(x, k):
    c = np.cumsum(np.concatenate([np.zeros(k), x, np.zeros(k)]))
    y = (c[k:] - c[:-k]) / k
    o = k // 2
    return y[o:o + len(x)]


def hz(n):
    return 440 * 2 ** ((n - 69) / 12)


def pad(freqs, d, det=0.5):
    t = tt(d)
    x = np.zeros(len(t))
    for f in freqs:
        for dd in (-det, 0, det):
            x += np.sin(2 * np.pi * (f + dd) * t + rng.uniform(0, 6))
    return x / (len(freqs) * 3)


def pluck(n, d=1.2):
    t = tt(d)
    f = hz(n)
    x = np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t) + 0.1 * np.sin(6 * np.pi * f * t)
    return x * np.exp(-t * 4.5) * A.env(len(t), 0.004)


def noise(d, k):
    return lp(rng.standard_normal(int(d * SR)), k)


def thud(f=70, d=0.35):
    return A.boom(f, d) * 0.8 + noise(d, 12) * A.env(int(d * SR), 0.01) * np.exp(-tt(d) * 25) * 2


def clack():
    d = 0.08
    return rng.standard_normal(int(d * SR)) * np.exp(-tt(d) * 70) * 0.6


def creak(d=1.0, f0=170):
    t = tt(d)
    f = f0 + 40 * np.sin(2 * np.pi * 1.7 * t) + 25 * rng.standard_normal(len(t)).cumsum() / SR
    ph = np.cumsum(f) / SR * 2 * np.pi
    x = np.sign(np.sin(ph)) * 0.3 * (0.5 + 0.5 * np.sin(2 * np.pi * 9 * t) ** 2)
    return fade(lp(x, 6), 0.05, 0.2)


def tick():
    return A.tick() if hasattr(A, "tick") else clack() * 0.5


def hiss(d=0.6):
    return fade(lp(rng.standard_normal(int(d * SR)), 2) - lp(rng.standard_normal(int(d * SR)), 30), 0.02, 0.4) * 0.6


def engine(d, f=42):
    t = tt(d)
    x = np.sin(2 * np.pi * f * t + 0.6 * np.sin(2 * np.pi * 7 * t)) + 0.4 * np.sign(np.sin(2 * np.pi * f * 2 * t))
    return lp(x, 8) * 0.5


# ------------------------------------------------------------------ Musik
# ruhig-mysteriös (Moll), wird nach „Wednesday“ dunkler, Stille vor dem Deckel
ch = [[57, 60, 64], [53, 57, 60], [48, 52, 55], [52, 55, 59]]
t0, k = 0.0, 0
while t0 < TOTAL:
    if not (35.3 < t0 < 39.5):
        g = 0.22 if t0 < 25 else 0.3
        fr = [hz(n) / 2 for n in ch[k % 4]]
        add(fade(pad(fr, 4.4), 0.6, 0.8), t0, g, pan=0.15 * ((k % 2) * 2 - 1))
    t0 += 4.0
    k += 1
mel = [69, 72, 76, 74, 72, 71, 69, 64, 65, 69, 72, 71, 69, 67, 64, 64]
for a, b in ((0.2, 10.0), (10.2, 24.8), (40.0, 49.0)):
    t, i = a, 0
    while t < b:
        add(pluck(mel[i % len(mel)] + 12), t, 0.16, pan=0.35 * math.sin(i))
        t += 0.5
        i += 1
# Puls im Mittelteil (Herzschlag)
t = 25.2
while t < 35.3:
    add(A.boom(48, 0.3), t, 0.35)
    add(A.boom(48, 0.25), t + 0.22, 0.2)
    t += 1.1
# Drone bis zum Ende ab dem Rucksack
add(fade(pad([hz(45), hz(46)], 28.0, 0.3), 2.0, 2.0), 42.0, 0.35)
add(fade(A.sine_sweep(60, 200, 6.0) * 0.15, 3.0, 0.1), 56.9, 0.5)

# ------------------------------------------------------------------ Atmosphäre
amb = noise(TOTAL, 40) * 1.5
add(fade(amb, 1, 1), 0, 0.12)
rain = (noise(TOTAL, 2) - noise(TOTAL, 14)) * 1.4
rm = np.zeros(N)
rm[int(13.6 * SR):int(17.4 * SR)] = 1
add(rain * lp(rm, 3000), 0, 0.5)
add(A.boom(40, 1.5), 13.6, 0.45)  # Donner-Rumpeln

# ------------------------------------------------------------------ Effekte
add(A.whoosh(0.5), 1.35, 0.3)
for i, t in enumerate((4.45, 5.45, 6.1)):
    add(thud(110 + i * 20, 0.25), t, 0.35)
for t in (3.95, 9.0):
    add(creak(0.5, 200), t, 0.25)
add(A.boom(38, 1.6), 9.04, 0.5)
add(A.whoosh(0.4), 10.15, 0.3)
add(thud(120, 0.3), 11.35, 0.5)
add(engine(2.6), 14.85, 0.35)
add(hiss(0.7), 16.4, 0.3)
add(A.whoosh(0.4), 17.4, 0.3)
add(thud(140, 0.25), 18.62, 0.5)
add(clack(), 18.65, 0.4)
for i, t in enumerate((21.05, 21.33, 21.62, 21.9)):
    add(clack(), t, 0.7 - i * 0.1, pan=0.2)
add(A.glitch_snd(0.3) if hasattr(A, "glitch_snd") else clack(), 22.8, 0.4)
add(A.boom(40, 1.4), 23.9, 0.45)
add(A.whoosh(0.5), 25.15, 0.3)
for i in range(6):
    add(thud(90, 0.12), 25.3 + i * 0.33, 0.3)
# Uhr: Zeitraffer-Ticks, dann echte Ticks
t = 31.15
while t < 34.5:
    add(tick(), t, 0.25)
    t += 0.12
for i in range(5):
    add(tick(), 35.5 + i * 0.25, 0.5)
add(A.bell() if hasattr(A, "bell") else A.boom(400, 0.8), 36.42, 0.45)
add(A.boom(34, 2.0), 36.42, 0.6)
add(creak(1.1, 140), 37.56, 0.7)
for i in range(6):
    add(thud(160, 0.08), 37.6 + i * 0.17, 0.35)
add(creak(0.9, 120), 38.7, 0.55)
add(A.whoosh(0.6), 39.95, 0.3)
add(A.boom(36, 1.8), 42.12, 0.7)
add(A.whoosh(0.4), 43.3, 0.25)
add(hiss(0.35), 45.6, 0.25)
add(A.boom(32, 2.0), 48.98, 0.8)
add(A.whoosh(0.5), 53.8, 0.3)
add(A.boom(30, 2.2), 55.24, 0.9)
add(fade(A.sine_sweep(500, 60, 1.0) * 0.3, 0.02, 0.6), 55.24, 0.5)
add(fade(engine(5.0, 38), 1.0, 0.8), 56.85, 0.5)
add(hiss(0.8), 58.6, 0.45)
for t in np.arange(60.9, 66.0, 0.37):
    add(A.glitch_snd(0.12) if hasattr(A, "glitch_snd") else clack(), t, 0.12)
add(A.boom(34, 2.0), 61.0, 0.6)
add(A.boom(30, 2.5), 64.2, 0.9)
add(fade(A.sine_sweep(120, 500, 3.0) * 0.2, 0.3, 0.2), 66.0, 0.5)
add(A.boom(30, 2.0), 69.0, 0.7)

mix = np.stack([L, R], 1)
mix *= 0.9 / max(1e-6, np.abs(mix).max())
out = os.path.join(sys.argv[1], "music_sfx.wav")
with wave.open(out, "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((mix * 32767).astype(np.int16).tobytes())
print("ok", out)
