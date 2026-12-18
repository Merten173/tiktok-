"""Musikbett + Soundeffekte für das Kabayel-Video, synchron zu compose.py.

  python sfx.py <work>   -> <work>/music_sfx.wav

Wichtig: KEIN Publikumsrauschen in den Hallen-Szenen (Feedback zum McGregor-Video) –
die Stimmung kommt dort nur über die flackernden Handylichter im Bild.
Dazu: „Pop“ beim Like-Herz, Klick/Wisch bei Speichern/Teilen, Kamera-Auslöser, EKG-Piepen,
Whoosh bei jedem Wisch-Übergang, Sub-Boom bei jedem Kamera-Treffer.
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


K = _load("akcompose", os.path.join(HERE, "compose.py"))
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



def shutter():
    tt = t_(0.12)
    return (A.noise(len(tt)) * np.exp(-tt * 60) * 0.6 + np.sin(2 * np.pi * 900 * tt) * np.exp(-tt * 80) * 0.3)


def beep():
    tt = t_(0.14)
    return np.sin(2 * np.pi * 1000 * tt) * np.minimum(1, (0.14 - tt) * 60) * 0.35


def riser(dur=1.0):
    tt = t_(dur)
    f = 200 + 1800 * (tt / dur) ** 2
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.2 + KS.lp_fft(A.noise(len(tt)), 4000) * 0.4) * (tt / dur) ** 2


def main():
    work = sys.argv[1]
    K.init(work)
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

    prev = None
    for i in range(int(K.SPIN_END * K.FPS) + 2):
        cell = math.floor(K.roulette_pos(i / K.FPS) + 0.5)
        if prev is not None and cell != prev:
            add(A.tick(), i / K.FPS, 0.5)
        prev = cell
    prev = None
    for i in range(int(95.1 * K.FPS), int(97.9 * K.FPS)):
        T = i / K.FPS
        cell = math.floor(K.N * 2 + K.TARGET - 6 + K.ease_out(K.seg(T, 95.1, 97.8), 2.5) * 6 + 0.5)
        if prev is not None and cell != prev:
            add(A.tick(), T, 0.4)
        prev = cell
    for i in range(int(12.0 * K.FPS)):
        T = i / K.FPS
        r = random.Random(i)
        if r.random() < 0.08 or (1.92 <= T < 1.96) or i in (2, 3):
            add(A.thunder(), T, 0.3)
    add(A.boom(40, 1.2), 0.0, 0.7)
    t_on = K.stamp_time()
    if t_on is not None:
        add(A.stamp_hit(), t_on, 0.6)
    add(KS.stinger(), K.REVEAL - 0.45, 1.0)
    add(KS.heartbeat(4, 72, 0.6), K.REVEAL + 0.4)
    add(A.stamp_hit(), 7.32, 0.9)
    add(A.boom(40, 1.4), 7.32, 0.7)
    add(A.boom(55, 1.0), 9.52, 0.6)
    add(A.stamp_hit(), 10.52, 0.4)
    add(A.stamp_hit(), 10.75, 0.4)
    cam = K.CAM
    for t, a, d in cam.punches:
        if a >= 0.05 and t > K.REVEAL + 0.5:
            add(A.boom(60, 0.5), t, min(0.6, a * 5))
    for t, px, d, pre in cam.whips:
        add(A.whoosh(0.35), t - 0.25, 0.35)
    # Teaser
    add(A.glitch_snd(), 12.04, 0.6)
    add(KS.drone(4.3, 45), 12.1, 0.45)
    for h in (12.5, 13.3, 14.1, 14.9):
        add(A.punch(), h - 0.1, 0.8)
        add(KS.thud(), h + 0.2, 0.5)
    add(A.stamp_hit(), 15.28, 0.7)
    # Ruhrpott
    add(A.stamp_hit(), 17.04, 0.5)
    add(A.stamp_hit(), 19.94, 0.4)
    add(A.stamp_hit(), 21.78, 0.6)
    add(pop(), 23.66, 0.4)
    for h in (24.55, 24.85, 25.15):
        add(A.punch(), h - 0.05, 0.3)
    # 2017
    add(A.boom(45, 1.2), 25.38, 0.6)
    add(KS.chime(), 27.4, 0.6)
    add(A.stamp_hit(), 27.54, 0.7)
    for h in (29.3, 29.6, 30.0, 30.3):
        add(A.punch(), h - 0.05, 0.5)
    add(A.bell(), 30.5, 0.5)
    add(A.stamp_hit(), 30.66, 0.6)
    # Unterschätzt
    add(A.glitch_snd(), 31.44, 0.4)
    for h in (31.9, 32.3, 32.7, 33.1, 33.5, 33.9, 34.3):
        add(A.punch(), h - 0.08, 0.35)
    for k in range(6):
        add(pop(), 32.28 + k * 0.3, 0.25)
    add(A.stamp_hit(), 32.76, 0.6)
    # Makhmudov
    add(A.boom(45, 1.2), 34.52, 0.6)
    add(A.bell(), 35.0, 0.4)
    for h in (36.6, 37.0, 37.4, 38.0):
        add(A.punch(), h - 0.05, 0.5)
    for h in (38.6, 39.06, 39.26):
        add(A.punch(), h - 0.1, 0.9)
        add(A.stamp_hit(), h, 0.4)
    add(A.bell(), 40.0, 0.4)
    add(riser(0.45), 40.45, 0.6)
    add(A.punch(), 40.78, 1.1)
    add(A.boom(35, 2.0), 40.9, 1.0)
    add(KS.thud(), 41.25, 0.8)
    add(A.stamp_hit(), 41.06, 0.7)
    # Sanchez
    add(A.boom(45, 1.2), 42.06, 0.6)
    for h in (44.3, 44.7, 45.0, 45.5):
        add(A.punch(), h - 0.05, 0.5)
    add(A.bell(), 45.12, 0.3)
    add(riser(0.45), 45.6, 0.6)
    add(A.punch(), 45.98, 1.1)
    add(A.boom(35, 2.0), 46.1, 1.0)
    add(KS.thud(), 46.45, 0.8)
    add(A.stamp_hit(), 46.2, 0.7)
    # Like
    add(KS.chime(), 47.05, 0.4)
    add(pop(), 49.2, 0.9)
    for k in range(5):
        add(pop(), 49.7 + k * 0.3, 0.25)
    # Zhang
    add(KS.heartbeat(5, 66, 0.7), 50.5)
    add(A.stamp_hit(), 51.34, 0.4)
    add(A.boom(30, 2.0), 54.28, 0.9)
    add(A.stamp_hit(), 54.28, 0.7)
    add(A.stamp_hit(), 54.86, 0.4)
    add(A.bell(), 58.5, 0.5)
    for h in (59.0, 59.4):
        add(A.punch(), h - 0.05, 0.5)
    add(riser(0.4), 59.75, 0.6)
    add(A.punch(), 60.1, 1.2)
    add(A.boom(32, 2.4), 60.15, 1.1)
    add(A.glitch_snd(), 60.15, 0.5)
    add(KS.thud(), 61.0, 0.9)
    add(A.stamp_hit(), 61.46, 0.7)
    add(KS.drone(5.0, 41), 61.6, 0.5)
    add(KS.heartbeat(6, 78, 0.8), 62.0)
    add(pop(), 64.44, 0.4)
    add(riser(0.8), 66.0, 0.6)
    add(A.boom(45, 1.2), 66.72, 0.7)
    add(A.stamp_hit(), 66.8, 0.6)
    add(A.bell(), 67.84, 0.5)
    for h in (69.4, 69.9, 70.25, 70.55, 71.0):
        add(A.punch(), h - 0.05, 0.8)
    add(riser(0.4), 71.3, 0.6)
    add(KS.thud(), 71.7, 1.0)
    add(A.boom(32, 2.0), 71.7, 0.9)
    for h, g in ((72.5, 0.7), (73.3, 0.8), (74.12, 1.0)):
        add(A.stamp_hit(), h, g)
        add(A.boom(50, 0.8), h, 0.5 * g)
    add(A.bell(), 74.9, 0.6)
    add(A.bell(), 75.2, 0.6)
    add(KS.chime(), 74.9, 0.6)
    add(A.stamp_hit(), 74.9, 0.7)
    add(A.stamp_hit(), 75.3, 0.6)
    # Usyk
    add(A.boom(40, 1.6), 76.64, 0.6)
    add(A.stamp_hit(), 77.86, 0.4)
    for k in range(3):
        add(KS.thud(), 80.75 + k * 0.12, 0.6)
    add(A.stamp_hit(), 81.22, 0.8)
    # Weltmeister
    add(riser(1.2), 83.4, 0.6)
    add(KS.chime(), 84.56, 0.7)
    add(A.boom(35, 2.0), 84.86, 0.9)
    add(A.stamp_hit(), 84.86, 0.8)
    add(cash(), 84.9, 0.4)
    for k in range(10):
        add(shutter(), 84.6 + k * 0.13, 0.35)
    # Schmeling
    add(A.glitch_snd(), 86.04, 0.4)
    add(KS.drone(5.9, 44), 86.1, 0.4)
    add(A.stamp_hit(), 86.04, 0.4)
    add(KS.candle_chime(), 88.4, 0.5)
    add(A.boom(40, 1.6), 89.68, 0.7)
    # Bilanz
    for k in range(28):
        add(A.tick(), 91.94 + k * 0.024, 0.35)
    for k in range(28):
        add(A.tick(), 93.46 + k * 0.02, 0.35)
    add(A.stamp_hit(), 94.06, 0.8)
    add(A.boom(40, 1.4), 94.06, 0.6)
    # CTA
    add(click(), 95.1, 0.8)
    add(KS.chime(), 95.55, 0.4)
    add(A.whoosh(0.4), 96.6, 0.6)
    add(KS.chime(), 97.05, 0.4)

    mus = A.music(total)
    tt = np.arange(n) / SR
    mgain = np.where(tt < 12.04, 0.55, 0.42)
    for a, b, g in ((16.32, 25.38, 0.32), (31.44, 34.52, 0.3), (61.5, 66.7, 0.25), (86.04, 91.94, 0.3)):
        mgain = np.where((tt >= a) & (tt < b), g, mgain)
    mgain = mgain * np.minimum(1, (total - tt) / 1.0)
    mix = sfx * 0.85 + mus * mgain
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
