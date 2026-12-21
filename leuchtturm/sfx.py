"""Mystische Musik + Soundeffekte für die Leuchtturm-Geschichte (synchron zu lt_shots.py).

  python sfx.py <work>   -> <work>/music_sfx.wav (44.1 kHz, stereo)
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
TOTAL = 86.13
N = int(TOTAL * SR)
rng = np.random.default_rng(21)
L = np.zeros(N)
R = np.zeros(N)


def add(x, t, g=1.0, pan=0.0):
    i = int(t * SR)
    if i >= N:
        return
    x = x[: N - i] * g
    L[i:i + len(x)] += x * (1 - max(0, pan))
    R[i:i + len(x)] += x * (1 + min(0, pan))


def tt(d):
    return np.arange(int(d * SR)) / SR


def fade(x, a=0.3, b=0.3):
    n = len(x)
    e = np.ones(n)
    na, nb = int(a * SR), int(b * SR)
    if na:
        e[:na] = np.linspace(0, 1, na)
    if nb:
        e[-nb:] = np.minimum(e[-nb:], np.linspace(1, 0, nb))
    return x * e


def lp(x, k):
    """Gleitender Mittelwert über k Samples (per cumsum, auch für große k schnell)."""
    c = np.cumsum(np.concatenate([np.zeros(k), x, np.zeros(k)]))
    y = (c[k:] - c[:-k]) / k
    o = k // 2
    return y[o:o + len(x)]


def pad(freqs, d, det=0.6):
    t = tt(d)
    x = np.zeros(len(t))
    for f in freqs:
        for dd in (-det, 0, det):
            x += np.sin(2 * np.pi * (f + dd) * t + rng.uniform(0, 6))
            x += 0.3 * np.sin(2 * np.pi * (2 * f + dd) * t)
    return x / (len(freqs) * 4)


def music_box(note, d=1.6):
    t = tt(d)
    f = 440 * 2 ** ((note - 69) / 12)
    x = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * 2 * f * t) + 0.15 * np.sin(2 * np.pi * 3.01 * f * t)
    return x * np.exp(-t * 2.6) * 0.5


def heartbeat():
    x = np.zeros(int(0.7 * SR))
    for o, g in ((0, 1.0), (0.18, 0.7)):
        b = A.boom(45, 0.3) * g
        i = int(o * SR)
        x[i:i + len(b)] += b[: len(x) - i]
    return lp(x, 8)


def buzz(d, seed=0):
    r = np.random.default_rng(seed)
    t = tt(d)
    x = np.sign(np.sin(2 * np.pi * 100 * t)) * 0.15 + r.standard_normal(len(t)) * 0.08
    gate = (r.random(int(d * 30) + 1) > 0.4).repeat(int(SR / 30) + 1)[: len(t)]
    return lp(x, 3) * gate


def creak(d=1.0):
    t = tt(d)
    f = 180 + 90 * np.sin(2 * np.pi * 1.3 * t) + 40 * rng.standard_normal(len(t)).cumsum() / SR
    x = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.2
    return lp(x, 5) * np.sin(np.linspace(0, np.pi, len(t)))


def rumble(d):
    x = lp(rng.standard_normal(int(d * SR)), 120) * 9
    return x * (1 + 0.4 * np.sin(tt(d) * 2 * np.pi * 3))


def hum(d):
    t = tt(d)
    return (np.sin(2 * np.pi * 55 * t) + 0.5 * np.sin(2 * np.pi * 110 * t) + 0.2 * np.sin(2 * np.pi * 165 * t)) * 0.25


def step():
    n = int(0.12 * SR)
    return lp(rng.standard_normal(n), 6) * A.env(n, 0.025) * 1.2 + A.boom(90, 0.12) * 0.3


# ------------------------------------------------------------------ Musikbett
# A-Moll-Drone, wechselt alle 8 s: Am - F - Dm - E
chords = [[57, 60, 64], [53, 57, 60], [50, 53, 57], [52, 56, 59]]
t0 = 0.0
k = 0
while t0 < TOTAL:
    d = 8.6
    fr = [440 * 2 ** ((n - 69) / 12) / 2 for n in chords[k % 4]]
    g = 0.32
    if 37.6 <= t0 < 47.9:
        g = 0.24                      # Tag: leiser
    add(fade(pad(fr, d), 1.5, 1.5), t0, g, pan=0.15 * ((k % 2) * 2 - 1))
    add(fade(np.sin(2 * np.pi * fr[0] / 2 * tt(d)) * 0.5, 1.0, 1.0), t0, g)
    t0 += 8.0
    k += 1
# Spieluhr-Melodie (nur in ruhigen Abschnitten)
mel = [69, 72, 76, 74, 72, 71, 72, 69, 64, 65, 69, 67, 65, 64, 62, 64]
for start, end in ((0.2, 17.0), (37.6, 47.5), (50.5, 62.5)):
    t = start
    i = 0
    while t < end:
        add(music_box(mel[i % len(mel)] + 12), t, 0.26, pan=0.3 * math.sin(i))
        t += 0.53
        i += 1

# ------------------------------------------------------------------ Atmosphäre
waves = fade(lp(rng.standard_normal(N), 60) * 4 * (0.6 + 0.4 * np.sin(np.arange(N) / SR * 2 * np.pi * 0.12)), 1, 1)
mask = np.ones(N)
for a, b in ((18.4, 22.7), (22.7, 28.5), (45.1, 70.7), (70.7, 71.9)):
    mask[int(a * SR):int(b * SR)] = 0.15
add(waves * lp(mask, 2000), 0, 0.35)
wind = lp(rng.standard_normal(N), 25) * 2.2 * (0.5 + 0.5 * np.sin(np.arange(N) / SR * 2 * np.pi * 0.07))
add(wind * lp(mask, 2000), 0, 0.22, pan=-0.3)

# ------------------------------------------------------------------ Effekte
add(A.boom(42, 2.5), 0.0, 0.5)                         # Hook
add(A.whoosh(0.5), 3.0, 0.25)
add(A.bell(), 4.6, 0.18)
add(creak(0.8), 12.5, 0.25)                            # Tür
for i in range(10):
    add(A.flip(), 14.5 + i * 0.22, 0.25)               # Lichter gehen aus (Klick)
add(A.whoosh(0.4, up=False), 20.4, 0.2)
for i in range(9):
    add(step(), 19.6 + i * 0.34, 0.35, pan=0.2 * ((i % 2) * 2 - 1))
add(music_box(81), 22.8, 0.25)                         # 3:07 Pling
add(music_box(81), 23.1, 0.2)
add(buzz(1.85, 1), 24.5, 0.6)                          # Flackern
add(A.boom(38, 2.0), 26.34, 0.9)                       # Licht aus
for i, t in enumerate((27.2, 27.75, 28.3)):
    add(heartbeat(), t, 0.9)
add(fade(A.sine_sweep(200, 900, 1.2) * 0.15, 0.4, 0.3), 28.7, 0.6)     # Lichter erscheinen
for b in (31.40, 31.95, 32.50):
    add(A.boom(110, 0.25), b, 0.35)                    # Blinzeln
add(A.whoosh(0.6), 33.6, 0.35)
add(A.boom(60, 1.2), 33.85, 0.6)                       # Licht zurück
add(creak(1.1), 43.4, 0.45)                            # Falltür
add(A.boom(48, 1.6), 44.3, 0.5)
for i in range(8):
    add(step(), 45.3 + i * 0.33, 0.4)
add(fade(hum(21.0), 0.8, 0.5), 47.9, 0.35)             # Maschine
add(A.boom(40, 2.0), 47.96, 0.7)
add(A.bell(), 52.94, 0.12)
add(fade(A.sine_sweep(80, 40, 3.5) * 0.5, 0.5, 1.0), 54.84, 0.7)
add(A.boom(36, 2.2), 60.9, 0.8)                        # „asleep“
for i in range(10):
    add(A.tick() if hasattr(A, "tick") else step(), 63.2 + i * 0.21, 0.3)
add(A.boom(70, 0.8), 65.3, 0.8)                        # 2 %
for t in (67.38, 68.66):
    add(buzz(0.3, int(t)), t, 0.9)
    add(A.boom(45, 1.0), t, 0.7)
add(fade(A.siren(4.4), 0.1, 0.3), 67.4, 0.30)          # Alarm
for i in range(5):
    add(step(), 69.8 + i * 0.18, 0.5)
add(A.whoosh(0.5), 71.8, 0.4)
add(fade(A.sine_sweep(150, 600, 4.5) * 0.25, 0.3, 0.2), 72.3, 0.6)     # Aufbau
add(A.boom(34, 2.5), 76.82, 1.0)                       # „Eyes“
add(fade(A.sine_sweep(60, 120, 1.2) * 0.4, 0.05, 0.4), 76.82, 0.6)
add(heartbeat(), 78.1, 0.9)
add(heartbeat(), 78.8, 0.9)
add(fade(rumble(6.3), 0.5, 0.6), 79.8, 0.55)           # Insel bewegt sich
add(A.thunder(3.0), 79.86, 0.6)
add(A.boom(30, 3.0), 83.0, 1.0)                        # Riesenauge
add(fade(A.sine_sweep(300, 70, 2.5) * 0.3, 0.05, 1.0), 83.0, 0.6)

mix = np.stack([L, R], 1)
mix *= 0.9 / max(1e-6, np.abs(mix).max())
out = os.path.join(sys.argv[1], "music_sfx.wav")
with wave.open(out, "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((mix * 32767).astype(np.int16).tobytes())
print("ok", out)
