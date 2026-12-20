"""Musikbett + Soundeffekte für das Ngannou-Video, synchron zu compose.py.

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


K = _load("ngcompose", os.path.join(HERE, "compose.py"))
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


def waves(dur):
    tt = t_(dur)
    n = KS.lp_fft(A.noise(len(tt)), 700)
    env = 0.6 + 0.4 * np.sin(2 * np.pi * tt / 2.2) ** 2
    return n * env * 0.5 * np.minimum(1, tt * 2) * np.minimum(1, (dur - tt) * 2)


def shovel():
    tt = t_(0.25)
    return KS.lp_fft(A.noise(len(tt)), 2500) * np.exp(-tt * 14) * 0.7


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
    te = 89.74
    prev = None
    for i in range(int(te * K.FPS), int((te + 2.8) * K.FPS)):
        T = i / K.FPS
        cell = math.floor(K.N * 2 + K.TARGET - 6 + K.ease_out(K.seg(T, te, te + 2.7), 2.5) * 6 + 0.5)
        if prev is not None and cell != prev:
            add(A.tick(), T, 0.4)
        prev = cell
    for i in range(int(13.9 * K.FPS)):
        T = i / K.FPS
        r = random.Random(i)
        if r.random() < 0.08 or (1.92 <= T < 1.96) or i in (2, 3):
            add(A.thunder(), T, 0.3)
    add(A.boom(40, 1.2), 0.0, 0.7)
    t_on = K.stamp_time()
    if t_on is not None:
        add(A.stamp_hit(), t_on, 0.6)
    add(KS.stinger(), K.REVEAL - 0.45, 1.0)
    add(KS.heartbeat(3, 72, 0.6), K.REVEAL + 0.4)
    add(A.stamp_hit(), 8.72, 0.9)
    add(A.boom(40, 1.4), 8.72, 0.7)
    add(A.boom(55, 1.0), 10.7, 0.6)
    add(A.stamp_hit(), 12.4, 0.4)
    cam = K.CAM
    for t, a, d in cam.punches:
        if a >= 0.05 and t > K.REVEAL + 0.5:
            add(A.boom(60, 0.5), t, min(0.6, a * 5))
    for t, px, d, pre in cam.whips:
        add(A.whoosh(0.35), t - 0.25, 0.35)
    # Teaser Zelle
    add(A.glitch_snd(), 13.92, 0.5)
    add(KS.drone(3.8, 45), 13.95, 0.45)
    add(A.stamp_hit(), 16.52, 0.8)
    add(KS.thud(), 16.6, 0.6)
    # Sandmine
    add(KS.wind(6.0), 17.8, 0.4)
    add(A.stamp_hit(), 17.74, 0.5)
    for k in range(8):
        add(shovel(), 18.1 + k / 1.4, 0.5)
    add(A.stamp_hit(), 22.66, 0.6)
    # Sahara
    add(KS.wind(3.8), 23.74, 0.6)
    add(A.stamp_hit(), 27.0, 0.6)
    # Meer
    add(waves(3.3), 27.48, 0.8)
    for k in range(7):
        add(A.tick(), 28.0 + k * 0.23, 0.45)
    add(A.stamp_hit(), 29.78, 0.6)
    # Gefängnis
    add(KS.thud(), 30.7, 0.8)
    for k in range(12):
        add(A.tick(), 32.38 + k * 0.085, 0.35)
    add(A.stamp_hit(), 32.68, 0.6)
    # Paris
    add(A.boom(40, 1.2), 34.34, 0.6)
    add(A.stamp_hit(), 34.34, 0.5)
    add(KS.rain_snd(4.0), 35.3, 0.25)
    add(A.stamp_hit(), 38.42, 0.5)
    # Gym
    for h in (40.1, 40.4, 40.7, 41.0):
        add(A.punch(), h - 0.05, 0.6)
    # Messung
    add(beep(), 41.3, 0.6)
    add(riser(1.2), 42.5, 0.7)
    add(A.punch(), 42.35, 0.6)
    add(A.punch(), 43.6, 1.4)
    add(A.boom(30, 2.2), 43.68, 1.1)
    add(A.glitch_snd(), 43.68, 0.5)
    for k in range(12):
        add(A.tick(), 43.7 + k * 0.07, 0.4)
    add(cash(), 44.6, 0.5)
    add(A.stamp_hit(), 44.44, 0.7)
    # Like
    add(pop(), 48.4, 0.9)
    for k in range(5):
        add(pop(), 48.8 + k * 0.25, 0.25)
    # Stipe
    add(KS.heartbeat(5, 66, 0.7), 49.7)
    add(A.stamp_hit(), 50.0, 0.4)
    add(KS.chime(), 53.56, 0.5)
    add(A.stamp_hit(), 53.56, 0.5)
    add(A.glitch_snd(), 54.6, 0.5)
    for h in (54.9, 55.2, 55.5):
        add(A.punch(), h - 0.05, 0.4)
    add(A.bell(), 56.0, 0.4)
    # Las Vegas 2021
    add(A.boom(45, 1.2), 56.92, 0.6)
    add(A.bell(), 60.62, 0.5)
    for h in (59.6, 60.1, 60.7, 61.2, 61.7):
        add(A.punch(), h - 0.05, 0.5)
    add(riser(0.45), 61.95, 0.8)
    add(A.whoosh(0.3, up=False), 62.15, 0.9)
    add(A.punch(), 62.3, 1.4)
    add(A.boom(30, 2.4), 62.4, 1.1)
    add(A.glitch_snd(), 62.4, 0.6)
    add(KS.thud(), 65.2, 0.9)
    add(A.stamp_hit(), 65.56, 0.7)
    add(A.bell(), 66.3, 0.5)
    add(KS.chime(), 67.06, 0.6)
    add(A.stamp_hit(), 67.06, 0.7)
    # Fury
    add(A.boom(45, 1.2), 68.52, 0.6)
    add(A.bell(), 70.3, 0.4)
    for h in (71.1, 71.6, 72.0):
        add(A.punch(), h - 0.05, 0.5)
    add(A.punch(), 73.0, 1.2)
    add(KS.thud(), 73.4, 0.8)
    add(A.stamp_hit(), 73.1, 0.6)
    # Joshua
    add(A.boom(45, 1.2), 74.42, 0.6)
    for h in (76.2, 76.8):
        add(A.punch(), h - 0.05, 0.5)
    add(A.punch(), 77.8, 1.2)
    add(A.boom(35, 1.6), 77.9, 0.8)
    add(KS.thud(), 78.2, 0.8)
    # Kobe
    add(A.boom(30, 2.0), 78.92, 0.5)
    add(KS.rain_snd(2.9), 78.95, 0.45)
    add(KS.drone(2.9, 44), 78.95, 0.4)
    add(KS.candle_chime(), 80.6, 0.5)
    # PFL
    add(A.boom(45, 1.2), 81.8, 0.6)
    add(A.bell(), 83.42, 0.5)
    add(A.punch(), 83.0, 0.5)
    add(A.punch(), 83.45, 0.5)
    add(A.punch(), 84.3, 1.2)
    add(A.boom(35, 1.6), 84.4, 0.8)
    add(A.stamp_hit(), 84.4, 0.6)
    # 2026
    add(A.boom(45, 1.2), 85.5, 0.7)
    add(A.bell(), 87.76, 0.5)
    for h in (87.3, 87.8):
        add(A.punch(), h - 0.05, 0.5)
    add(A.punch(), 88.6, 1.3)
    add(A.boom(30, 2.0), 88.7, 0.9)
    add(A.stamp_hit(), 88.7, 0.7)
    add(KS.thud(), 89.0, 0.7)
    # CTA
    add(click(), 89.74, 0.8)
    add(KS.chime(), 90.2, 0.4)
    add(A.whoosh(0.4), 91.36, 0.6)
    add(KS.chime(), 91.8, 0.4)

    mus = A.music(total)
    tt = np.arange(n) / SR
    mgain = np.where(tt < 13.92, 0.55, 0.42)
    for a, b, g in ((17.74, 30.66, 0.34), (78.92, 81.8, 0.18), (49.62, 54.6, 0.32)):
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
