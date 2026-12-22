"""Musik + Soundeffekte für „The Billboard“ (synchron zu bb_shots.py).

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
TOTAL = 74.9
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



def chirp(seed):
    r = np.random.default_rng(seed)
    out = np.zeros(int(0.5 * SR))
    for k in range(r.integers(2, 5)):
        f0 = r.uniform(2800, 4200)
        x = A.sine_sweep(f0, f0 * r.uniform(1.1, 1.4), 0.07) * 0.25
        i = int(k * 0.09 * SR)
        out[i:i + len(x)] += x[: len(out) - i] * A.env(len(x[: len(out) - i]), 0.02)
    return out


def clang():
    t = tt(0.5)
    x = sum(np.sin(2 * np.pi * f * t) * np.exp(-t * d) for f, d in ((420, 9), (1130, 14), (2370, 20)))
    x = x * 0.25
    b = A.boom(120, 0.1) * 0.3
    x[:len(b)] += b[:len(x)]
    return x


def cash():
    t = tt(0.9)
    x = np.zeros(len(t))
    for k, f in enumerate((2093, 2637, 3136)):
        d = int(k * 0.05 * SR)
        x[d:] += np.sin(2 * np.pi * f * t[:len(t) - d]) * np.exp(-t[:len(t) - d] * 6) * 0.25
    b = A.boom(200, 0.08) * 0.2
    x[:len(b)] += b[:len(x)]
    return x


def beep(f=880, d=0.12):
    t = tt(d)
    return np.sign(np.sin(2 * np.pi * f * t)) * 0.12 * np.minimum(1, (d - t) * 60)


def tape():
    n = int(0.25 * SR)
    return lp(rng.standard_normal(n), 2) * np.linspace(1, 0.2, n) * 0.25


def skid():
    t = tt(0.5)
    return lp(rng.standard_normal(len(t)), 3) * np.exp(-t * 4) * 0.35


# ------------------------------------------------------------------ Musikbett
# Tag/Stadt: C-Dur-artig hell bis 27 s, danach A-Moll-Spannung
bright = [[60, 64, 67], [57, 60, 64], [53, 57, 60], [55, 59, 62]]
dark = [[57, 60, 64], [53, 57, 60], [50, 53, 57], [52, 56, 59]]
t0, k = 0.0, 0
while t0 < TOTAL:
    ch = bright if t0 < 26.0 else dark
    fr = [440 * 2 ** ((n - 69) / 12) / 2 for n in ch[k % 4]]
    g = 0.26 if t0 < 26.0 else 0.32
    add(fade(pad(fr, 4.6), 0.6, 0.8), t0, g, pan=0.15 * ((k % 2) * 2 - 1))
    add(fade(np.sin(2 * np.pi * fr[0] / 2 * tt(4.6)) * 0.5, 0.5, 0.5), t0, g)
    t0 += 4.0
    k += 1
mel_b = [72, 76, 79, 76, 74, 72, 74, 76, 72, 69, 72, 74, 76, 74, 72, 67]
mel_d = [69, 72, 76, 74, 72, 71, 72, 69, 64, 65, 69, 67, 65, 64, 62, 64]
for start, end, mel in ((0.3, 16.2, mel_b), (16.4, 20.1, mel_b), (32.4, 43.4, mel_d), (47.2, 54.9, mel_d)):
    t, i = start, 0
    while t < end:
        add(music_box(mel[i % len(mel)] + 12), t, 0.22, pan=0.3 * math.sin(i))
        t += 0.5
        i += 1
# leichter Beat im hellen Teil
for i in range(int(16.2 / 0.5)):
    t = i * 0.5
    if i % 2 == 0:
        add(A.kick(), t, 0.25)
    add(A.hat(), t + 0.25, 0.08)

# ------------------------------------------------------------------ Stadt-Atmosphäre
traffic = fade(lp(rng.standard_normal(N), 90) * 3.5, 1, 1)
mask = np.ones(N)
for a, b in ((27.3, 49.0), (55.0, 64.2)):
    mask[int(a * SR):int(b * SR)] = 0.25
add(traffic * lp(mask, 3000), 0, 0.25)
wind = lp(rng.standard_normal(N), 25) * 2.0 * (0.5 + 0.5 * np.sin(np.arange(N) / SR * 2 * np.pi * 0.07))
wm = np.zeros(N)
wm[int(25.0 * SR):int(44.6 * SR)] = 1
add(wind * lp(wm, 4000), 0, 0.28, pan=-0.3)
for i, t in enumerate((0.8, 2.1, 6.0, 11.5, 13.9, 17.2, 19.0, 50.6, 52.0, 66.9)):
    add(chirp(i), t, 0.35, pan=0.5 * math.sin(i * 2))

# ------------------------------------------------------------------ Effekte
add(A.boom(42, 2.0), 0.0, 0.45)
add(A.whoosh(0.5), 1.45, 0.3)
for i in range(3):
    add(A.tick(), 3.85 + i * 0.25, 0.4)
add(A.bell(), 4.5, 0.35)
add(A.glitch_snd(0.35), 5.35, 0.6)
add(A.boom(60, 0.9), 5.7, 0.5)
add(A.stamp_hit(), 5.7, 0.4)
for t in (6.85, 7.3, 7.75, 8.3):
    add(cash(), t, 0.55)
add(fade(A.sine_sweep(500, 1500, 1.5) * 0.1, 0.1, 0.5), 7.0, 0.5)
add(A.boom(40, 1.8), 9.35, 0.55)
add(A.whoosh(0.4), 11.0, 0.3)
for t in (12.6, 13.05, 13.6, 14.3):
    add(tape(), t, 0.6)
add(A.whoosh(0.6), 14.9, 0.3)
for i in range(10):
    add(step(), 16.5 + i * 0.36, 0.3, pan=0.2 * ((i % 2) * 2 - 1))
for i in range(9):
    add(clang(), 20.3 + i * 0.34, 0.35, pan=0.2 * ((i % 2) * 2 - 1))
for i in range(6):
    add(clang(), 23.5 + i * 0.25, 0.25)
for i in range(6):
    add(clang(), 25.1 + i * 0.3, 0.3)
add(A.whoosh(0.5), 27.2, 0.3)
add(A.boom(40, 1.8), 28.75, 0.6)
add(fade(hum(3.0) * 0.4, 0.5, 0.8), 29.0, 0.3)
add(A.boom(70, 0.6), 32.4, 0.5)
add(A.bell(), 32.45, 0.2)
add(A.boom(36, 2.0), 40.6, 0.8)
add(fade(A.sine_sweep(300, 80, 1.5) * 0.3, 0.05, 0.8), 40.6, 0.5)
for t in (42.2, 42.85):
    add(heartbeat(), t, 0.8)
add(A.whoosh(0.5), 44.5, 0.35)
add(fade(hum(1.2) * 0.5, 0.1, 0.3), 46.05, 0.35)
add(fade(A.sine_sweep(90, 60, 2.0) * 0.5, 0.4, 0.6), 47.2, 0.5)
add(A.boom(45, 1.4), 48.9, 0.5)
add(creak(1.0), 50.6, 0.4)
add(A.boom(40, 1.5), 51.5, 0.5)
add(creak(0.8), 53.3, 0.35)
add(A.whoosh(0.4), 53.0, 0.3)
add(buzz(2.0, 3), 55.1, 0.7)
for t in (55.3, 55.8, 56.4):
    add(A.glitch_snd(0.25), t, 0.5)
add(A.boom(34, 2.0), 57.1, 0.9)
add(fade(A.sine_sweep(400, 50, 1.0) * 0.3, 0.02, 0.6), 57.1, 0.6)
for i in range(6):
    add(beep(1320 if i == 0 else 880), 58.5 + i, 0.6)
add(A.boom(38, 1.8), 62.35, 0.9)
add(A.stamp_hit(), 62.35, 0.5)
add(fade(A.sine_sweep(150, 600, 1.8) * 0.2, 0.3, 0.2), 62.5, 0.5)
add(A.whoosh(0.5), 64.1, 0.5)
for i in range(4):
    add(step(), 64.35 + i * 0.17, 0.5)
for i in range(8):
    add(step(), 65.1 + i * 0.19, 0.4)
add(skid(), 66.75, 0.6)
add(A.boom(45, 1.2), 66.8, 0.5)
for t in (68.0, 68.65):
    add(heartbeat(), t, 0.9)
add(A.boom(34, 2.2), 69.7, 0.9)
add(creak(3.0), 70.2, 0.6)
add(fade(A.sine_sweep(120, 500, 3.0) * 0.25, 0.3, 0.2), 71.3, 0.6)
add(A.boom(30, 2.5), 74.0, 0.8)

mix = np.stack([L, R], 1)
mix *= 0.9 / max(1e-6, np.abs(mix).max())
out = os.path.join(sys.argv[1], "music_sfx.wav")
with wave.open(out, "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((mix * 32767).astype(np.int16).tobytes())
print("ok", out)
