"""Erzeugt die Sounddesign-Spur (ohne Stimme) synchron zur Animation.

Aufruf: python sfx.py <ticks.txt> <ausgabe.wav>
"""
import sys
import wave

import numpy as np

SR = 44100
FPS = 30
DUR = 10.0
LAND, CUT = 100, 121
rng = np.random.default_rng(7)
out = np.zeros(int(SR * DUR))


def add(sig, t, gain=1.0):
    i = int(t * SR)
    n = min(len(sig), len(out) - i)
    if n > 0:
        out[i:i + n] += sig[:n] * gain


def env(n, decay):
    return np.exp(-np.arange(n) / (decay * SR))


def tick():
    n = int(0.03 * SR)
    noise = rng.standard_normal(n)
    noise = np.diff(noise, prepend=0)              # hell, klickig
    t = np.arange(n) / SR
    return (noise * 0.5 + np.sin(2 * np.pi * 2400 * t)) * env(n, 0.006)


def boom(f0=55, dur=1.2):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = f0 + 90 * np.exp(-t * 25)                  # Pitch-Drop
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * env(n, 0.35) + rng.standard_normal(n) * env(n, 0.02) * 0.4


def whoosh(dur=0.6):
    n = int(dur * SR)
    noise = rng.standard_normal(n)
    # einfacher Tiefpass mit wandernder Grenzfrequenz
    y = np.zeros(n)
    a = np.linspace(0.02, 0.5, n)
    for i in range(1, n):
        y[i] = y[i - 1] + a[i] * (noise[i] - y[i - 1])
    shape = np.sin(np.linspace(0, np.pi, n)) ** 2
    return y * shape


def kick():
    n = int(0.35 * SR)
    t = np.arange(n) / SR
    f = 45 + 120 * np.exp(-t * 35)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.12)


def hat():
    n = int(0.05 * SR)
    return np.diff(rng.standard_normal(n), prepend=0) * env(n, 0.01) * 0.3


ticks = [int(x) for x in open(sys.argv[1]).read().split()]
for f in ticks:
    add(tick(), (f - 1) / FPS, 0.35)

add(boom(), (LAND - 1) / FPS, 0.9)
add(whoosh(), (CUT - 1) / FPS - 0.45, 0.8)
add(boom(48, 1.6), (CUT - 1) / FPS, 0.8)
add(boom(70, 0.8), (CUT + 15) / FPS, 0.6)          # "1986"

# leiser Beat (100 BPM) unter der ganzen Szene
beat = 60 / 100
t = 0.0
while t < DUR:
    add(kick(), t, 0.35 if t < (LAND - 1) / FPS or t > (CUT - 1) / FPS else 0.0)
    add(hat(), t + beat / 2, 0.5)
    t += beat

# Synth-Pad (tiefer Akkord) als Teppich
tt = np.arange(len(out)) / SR
pad = sum(np.sin(2 * np.pi * fr * tt + np.sin(tt * 0.7 + k)) for k, fr in
          enumerate([55.0, 82.41, 110.0, 130.81]))
out += pad * 0.025 * np.minimum(1, tt / 1.0) * np.minimum(1, (DUR - tt) / 0.6)

out = np.tanh(out * 1.2) * 0.8
data = (out * 32767).astype(np.int16)
with wave.open(sys.argv[2], "wb") as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(data.tobytes())
print(f"{len(ticks)} Klicks, {DUR}s geschrieben")
