"""Musikbett + Soundeffekte für das Mayweather-Video, synchron zu compose.py.

  python sfx.py <work>   -> <work>/music_sfx.wav

Wichtig: KEIN Publikumsrauschen in den Hallen-Szenen (Feedback zum McGregor-Video) –
die Stimmung kommt dort nur über die flackernden Handylichter im Bild.
Neu: „Pop“ beim Like-Herz, Klick beim Speichern, Wisch beim Teilen, Kasse beim Geld.
"""
import importlib.util
import math
import os
import random
import sys
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(ROOT, "boxer_roulette"))
import audio as A  # noqa: E402


def _load(name, path, first=None):
    if first:
        sys.path.insert(0, first)
    sp = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


K = _load("fmcompose", os.path.join(HERE, "compose.py"))
KS = _load("khsfx", os.path.join(ROOT, "khabib", "sfx.py"), os.path.join(ROOT, "khabib"))
SR = A.SR


def t_(dur):
    return np.arange(int(dur * SR)) / SR


def pop():
    tt = t_(0.18)
    f = 380 + 900 * (tt / 0.18) ** 0.5
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 22) * 0.8


def click():
    tt = t_(0.06)
    return (np.sin(2 * np.pi * 1800 * tt) * 0.5 + A.noise(len(tt)) * 0.3) * np.exp(-tt * 90)


def cash():
    tt = t_(0.9)
    out = np.zeros(len(tt))
    for k, f in enumerate((2093, 2637, 3136)):
        d = int(k * 0.05 * SR)
        out[d:] += np.sin(2 * np.pi * f * tt[:len(tt) - d]) * np.exp(-tt[:len(tt) - d] * 6) * 0.25
    out[:int(0.08 * SR)] += A.noise(int(0.08 * SR)) * np.exp(-t_(0.08) * 50) * 0.4
    return out


def main():
    work = sys.argv[1]
    total = K.TOTAL
    n = int(total * SR)
    sfx = np.zeros(n)

    def add(sig, t, g=1.0):
        i = int(t * SR)
        if i < 0:
            sig = sig[-i:]
            i = 0
        m = min(len(sig), n - i)
        if m > 0:
            sfx[i:i + m] += sig[:m] * g

    # Roulette-Ticks (Anfang und Ende)
    prev = None
    for i in range(int(K.SPIN_END * K.FPS) + 2):
        cell = math.floor(K.roulette_pos(i / K.FPS) + 0.5)
        if prev is not None and cell != prev:
            add(A.tick(), i / K.FPS, 0.5)
        prev = cell
    prev = None
    for i in range(int(103.4 * K.FPS), int(106.3 * K.FPS)):
        T = i / K.FPS
        cell = math.floor(K.N * 2 + K.TARGET - 6 + K.ease_out(K.seg(T, 103.4, 106.2), 2.5) * 6 + 0.5)
        if prev is not None and cell != prev:
            add(A.tick(), T, 0.4)
        prev = cell
    for i in range(int(12.0 * K.FPS)):
        T = i / K.FPS
        r = random.Random(i)
        if r.random() < 0.08 or (1.92 <= T < 1.96) or i in (2, 3):
            add(A.thunder(), T, 0.3)
    t_on = K.stamp_time()
    if t_on is not None:
        add(A.stamp_hit(), t_on, 0.6)
    # Schreck-Stinger beim Zoom in die Zelle
    add(KS.stinger(), K.REVEAL - 0.45, 1.0)
    add(KS.heartbeat(4, 72, 0.6), K.REVEAL + 0.4)
    add(A.stamp_hit(), 7.26, 0.9)
    add(A.boom(40, 1.4), 7.26, 0.6)
    add(cash(), 8.4, 0.6)
    add(A.boom(55, 1.0), 9.02, 0.5)
    # Teaser
    add(A.glitch_snd(), 12.0, 0.6)
    add(KS.drone(5.3, 49), 12.1, 0.45)
    add(A.stamp_hit(), 13.0, 0.5)
    add(A.stamp_hit(), 13.4, 0.5)
    add(A.boom(45, 1.2), 13.78, 0.5)
    add(A.stamp_hit(), 16.06, 0.6)
    # Grand Rapids
    add(A.whoosh(), 17.1, 0.4)
    add(A.siren(2.6), 20.9, 0.18)
    add(A.stamp_hit(), 22.74, 0.6)
    add(KS.thud(), 22.6, 0.6)
    add(A.whoosh(), 25.6, 0.4)
    for h in (26.3, 26.6, 26.9, 27.2, 27.5):
        add(A.punch(), h, 0.35)
    # Atlanta 1996 (ohne Publikum)
    add(A.boom(45, 1.4), 27.88, 0.6)
    add(A.bell(), 28.2, 0.45)
    for h in (29.4, 30.3, 31.2, 31.8, 29.8, 30.9):
        add(A.punch(), h - 0.05, 0.6)
    add(A.stamp_hit(), 34.42, 0.5)
    add(KS.chime(), 35.68, 0.5)
    # Siegesserie
    for h in (37.38, 38.06, 38.7):
        add(A.punch(), h - 0.15, 0.7)
        add(KS.thud(), h + 0.2, 0.5)
    add(A.stamp_hit(), 40.1, 0.6)
    add(A.stamp_hit(), 42.26, 0.7)
    add(cash(), 41.4, 0.7)
    for h in (44.2, 44.5, 44.9, 46.2, 46.6, 46.9):
        add(A.punch(), h - 0.05, 0.6)
    add(A.whoosh(), 43.3, 0.4)
    add(A.whoosh(), 45.3, 0.4)
    add(cash(), 47.32, 0.8)
    add(A.stamp_hit(), 47.66, 0.5)
    # CTA Like
    add(pop(), 51.0, 0.9)
    for k in range(6):
        add(pop(), 51.5 + k * 0.32, 0.25)
    # Gefängnis 2012
    add(KS.drone(6.3, 41), 53.4, 0.45)
    add(A.boom(40, 1.6), 54.26, 0.7)
    add(KS.thud(), 55.98, 0.7)
    add(A.stamp_hit(), 55.98, 0.6)
    for k in range(10):
        add(A.tick(), 58.44 + k * 0.1, 0.3)
    add(A.whoosh(), 59.6, 0.4)
    add(cash(), 60.8, 0.5)
    # McGregor 2017 (ohne Publikum)
    add(A.boom(35, 2.0), 62.5, 0.7)
    add(KS.heartbeat(3, 60, 0.6), 62.6)
    add(A.boom(45, 1.4), 64.6, 0.6)
    add(A.whoosh(), 65.8, 0.4)
    add(A.bell(), 66.3, 0.45)
    add(A.stamp_hit(), 69.82, 0.5)
    for h in (74.4, 74.9, 75.5):
        add(A.punch(), h - 0.05, 0.6)
    add(KS.heartbeat(4, 52, 0.8), 76.5)
    add(A.bell(), 78.18, 0.45)
    for h in (78.6, 78.85, 79.1):
        add(A.punch(), h - 0.05, 0.8)
        add(A.boom(55, 0.6), h, 0.4)
    add(A.stamp_hit(), 80.0, 0.6)
    add(A.boom(45, 1.6), 80.56, 0.8)
    add(KS.chime(), 80.56, 0.6)
    add(A.stamp_hit(), 82.64, 0.6)
    add(cash(), 84.2, 0.8)
    add(A.stamp_hit(), 85.74, 0.5)
    # 2026
    add(A.boom(40, 1.6), 88.3, 0.6)
    for t in (90.62, 91.74):
        add(A.whoosh(0.4), t - 0.15, 0.4)
    add(A.stamp_hit(), 94.0, 0.6)
    add(A.stamp_hit(), 95.06, 0.6)
    add(A.flip(), 95.98, 0.6)
    tt = t_(0.5)
    add(A.noise(len(tt)) * np.exp(-tt * 6) * 0.5, 96.6, 0.6)  # Vertrag reißt
    add(A.stamp_hit(), 97.58, 0.6)
    add(KS.drone(5.0, 44), 98.5, 0.4)
    add(A.boom(45, 1.4), 98.54, 0.6)
    add(A.stamp_hit(), 102.4, 0.5)
    # CTA Speichern / Teilen
    add(click(), 103.42, 0.8)
    add(KS.chime(), 103.87, 0.4)
    add(A.whoosh(0.4), 105.02, 0.6)
    add(KS.chime(), 105.47, 0.4)

    mus = A.music(total)
    tt = np.arange(n) / SR
    mgain = np.where(tt < 12.0, 0.55, 0.42)
    for a, b, g in ((53.3, 62.5, 0.28), (98.5, 103.4, 0.3)):
        mgain = np.where((tt >= a) & (tt < b), g, mgain)
    mgain = mgain * np.minimum(1, (total - tt) / 1.0)
    mix = sfx * 0.9 + mus * mgain
    mix = np.tanh(mix * 0.9) * 0.9
    data = (np.stack([mix, mix], axis=1) * 32767 * 0.8).astype(np.int16)
    with wave.open(os.path.join(work, "music_sfx.wav"), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())
    print(f"Ton: {total:.2f}s")


if __name__ == "__main__":
    main()
