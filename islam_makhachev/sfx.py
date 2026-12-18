"""Musikbett + Soundeffekte für das Makhachev-Video, synchron zu compose.py.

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


K = _load("imcompose", os.path.join(HERE, "compose.py"))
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
    for i in range(int(123.88 * K.FPS), int(126.7 * K.FPS)):
        T = i / K.FPS
        cell = math.floor(K.N * 2 + K.TARGET - 6 + K.ease_out(K.seg(T, 123.88, 126.6), 2.5) * 6 + 0.5)
        if prev is not None and cell != prev:
            add(A.tick(), T, 0.4)
        prev = cell
    for i in range(int(12.1 * K.FPS)):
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
    add(A.stamp_hit(), 7.98, 0.9)
    add(A.boom(40, 1.4), 7.98, 0.7)
    add(A.boom(55, 1.0), 9.64, 0.6)
    add(A.stamp_hit(), 11.04, 0.4)
    cam = K.CAM
    for t, a, d in cam.punches:
        if a >= 0.05 and t > K.REVEAL + 0.5:
            add(A.boom(60, 0.5), t, min(0.6, a * 5))
    for t, px, d, pre in cam.whips:
        add(A.whoosh(0.35), t - 0.25, 0.35)
    # Teaser
    add(A.glitch_snd(), 12.16, 0.6)
    add(KS.drone(5.6, 45), 12.2, 0.45)
    for h in (12.6, 13.4, 14.2, 15.0):
        add(A.punch(), h - 0.1, 0.8)
        add(KS.thud(), h + 0.2, 0.5)
    add(A.stamp_hit(), 16.6, 0.7)
    # Dagestan / Gym
    add(KS.wind(5.8), 17.8, 0.45)
    add(A.stamp_hit(), 17.76, 0.4)
    for k in range(10):
        add(A.punch(), 27.72 + k * 0.3, 0.3)
    add(A.stamp_hit(), 27.72, 0.6)
    for k in range(8):
        add(A.tick(), 28.44 + k * 0.14, 0.3)
    # 2015
    add(A.boom(45, 1.2), 29.62, 0.6)
    add(A.bell(), 30.0, 0.4)
    add(A.punch(), 32.45, 0.8)
    add(KS.thud(), 32.8, 0.5)
    add(A.punch(), 35.45, 0.5)
    add(A.punch(), 36.15, 0.5)
    add(riser(0.5), 36.5, 0.6)
    add(A.punch(), 36.95, 1.1)
    add(A.boom(35, 2.0), 37.04, 1.0)
    add(A.glitch_snd(), 37.04, 0.5)
    add(KS.thud(), 37.4, 0.8)
    add(KS.drone(2.6, 41), 38.2, 0.5)
    add(A.stamp_hit(), 39.4, 0.6)
    for h in (41.1, 41.7, 42.3, 42.9):
        add(A.punch(), h - 0.1, 0.7)
    add(A.stamp_hit(), 42.22, 0.6)
    # Gedenken
    add(A.boom(30, 2.0), 43.42, 0.6)
    add(KS.rain_snd(7.0), 43.5, 0.5)
    add(KS.candle_chime(), 44.4, 0.6)
    add(KS.drone(7.0, 44), 43.5, 0.4)
    add(KS.thud(), 47.0, 0.5)
    add(pop(), 48.74, 0.4)
    # Oliveira
    add(A.boom(45, 1.2), 50.56, 0.6)
    add(A.bell(), 51.0, 0.4)
    for h in (54.8, 55.2, 55.6):
        add(A.punch(), h - 0.05, 0.6)
    add(KS.thud(), 55.95, 0.7)
    add(A.stamp_hit(), 56.32, 0.6)
    for k in range(4):
        add(click(), 56.4 + k * 0.12, 0.5)
    add(A.bell(), 57.2, 0.5)
    add(KS.chime(), 57.36, 0.6)
    add(A.stamp_hit(), 58.4, 0.7)
    # Like
    add(pop(), 62.02, 0.9)
    for k in range(6):
        add(pop(), 62.5 + k * 0.3, 0.25)
    # Volkanovski
    add(KS.heartbeat(6, 66, 0.7), 63.4)
    add(A.stamp_hit(), 64.22, 0.4)
    add(A.stamp_hit(), 67.9, 0.6)
    add(A.glitch_snd(), 70.98, 0.5)
    for h in (71.6, 71.9, 72.3, 72.7, 73.0):
        add(A.punch(), h - 0.05, 0.4)
    add(A.bell(), 73.4, 0.4)
    add(A.stamp_hit(), 75.88, 0.8)
    add(A.boom(40, 1.4), 75.88, 0.6)
    add(A.stamp_hit(), 76.3, 0.4)
    for k in range(11):
        add(A.tick(), 80.74 + k * 0.2, 0.45)
    add(riser(1.0), 82.1, 0.6)
    add(A.bell(), 83.2, 0.5)
    add(A.whoosh(0.3), 84.3, 0.6)
    add(riser(0.45), 84.85, 0.8)
    add(A.whoosh(0.3, up=False), 85.05, 0.9)
    add(A.punch(), 85.22, 1.3)
    add(A.boom(32, 2.4), 85.26, 1.1)
    add(A.glitch_snd(), 85.26, 0.6)
    add(KS.thud(), 86.0, 0.9)
    add(A.stamp_hit(), 85.26, 0.7)
    add(A.stamp_hit(), 87.8, 0.6)
    add(A.bell(), 88.8, 0.5)
    add(A.stamp_hit(), 90.24, 0.6)
    add(A.stamp_hit(), 90.6, 0.6)
    # Poirier
    add(A.boom(45, 1.2), 92.9, 0.6)
    for h in (94.2, 94.6, 95.0, 95.4):
        add(A.punch(), h - 0.05, 0.5)
    add(KS.thud(), 95.95, 0.6)
    add(A.stamp_hit(), 96.16, 0.6)
    for k in range(4):
        add(click(), 96.3 + k * 0.12, 0.5)
    add(A.bell(), 97.1, 0.5)
    # MSG
    add(A.boom(45, 1.2), 98.44, 0.6)
    add(riser(0.8), 99.3, 0.6)
    add(A.stamp_hit(), 100.12, 0.7)
    add(A.bell(), 101.2, 0.4)
    for h in (102.0, 102.5, 103.0):
        add(A.punch(), h - 0.05, 0.5)
    add(KS.thud(), 104.45, 0.6)
    for k in range(5):
        add(A.bell(), 104.6 + k * 0.5, 0.18)
    add(KS.chime(), 107.24, 0.6)
    add(A.stamp_hit(), 107.24, 0.7)
    add(cash(), 107.3, 0.5)
    # Rekord
    for k in range(16):
        add(A.tick(), 107.94 + k * 0.104, 0.45)
    add(A.stamp_hit(), 109.6, 0.5)
    add(A.stamp_hit(), 111.38, 0.6)
    # Garry
    add(A.boom(45, 1.2), 113.44, 0.6)
    for h in (115.0, 115.5, 116.0, 116.5, 116.9):
        add(A.punch(), h - 0.05, 0.5)
    add(A.bell(), 117.6, 0.5)
    add(A.stamp_hit(), 117.96, 0.6)
    # Frage
    add(KS.drone(5.0, 41), 118.84, 0.45)
    add(KS.heartbeat(3, 56, 0.6), 119.5)
    add(A.stamp_hit(), 120.12, 0.4)
    add(A.boom(40, 1.6), 122.26, 0.7)
    add(A.stamp_hit(), 122.26, 0.6)
    # CTA
    add(click(), 123.88, 0.8)
    add(KS.chime(), 124.33, 0.4)
    add(A.whoosh(0.4), 124.94, 0.6)
    add(KS.chime(), 125.39, 0.4)

    mus = A.music(total)
    tt = np.arange(n) / SR
    mgain = np.where(tt < 12.16, 0.55, 0.42)
    for a, b, g in ((17.76, 23.6, 0.32), (43.42, 50.56, 0.22), (70.98, 76.3, 0.3), (118.84, 123.88, 0.3)):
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
