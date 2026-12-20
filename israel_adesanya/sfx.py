"""Musikbett + Soundeffekte für das Adesanya-Video, synchron zu compose.py.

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


K = _load("iacompose", os.path.join(HERE, "compose.py"))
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
    te = 80.42
    prev = None
    for i in range(int(te * K.FPS), int((te + 2.8) * K.FPS)):
        T = i / K.FPS
        cell = math.floor(K.N * 2 + K.TARGET - 6 + K.ease_out(K.seg(T, te, te + 2.7), 2.5) * 6 + 0.5)
        if prev is not None and cell != prev:
            add(A.tick(), T, 0.4)
        prev = cell
    for i in range(int(13.74 * K.FPS)):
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
    add(A.stamp_hit(), 8.62, 0.9)
    add(A.boom(40, 1.4), 8.62, 0.7)
    add(A.boom(55, 1.0), 9.98, 0.6)
    add(A.stamp_hit(), 11.74, 0.4)
    cam = K.CAM
    for t, a, d in cam.punches:
        if a >= 0.05 and t > K.REVEAL + 0.5:
            add(A.boom(60, 0.5), t, min(0.6, a * 5))
    for t, px, d, pre in cam.whips:
        add(A.whoosh(0.35), t - 0.25, 0.35)
    # Teaser Zelle
    add(A.glitch_snd(), 13.74, 0.5)
    add(KS.drone(4.0, 45), 13.78, 0.45)
    add(A.stamp_hit(), 15.96, 0.8)
    add(KS.thud(), 16.0, 0.6)
    # Lagos
    add(A.stamp_hit(), 17.76, 0.5)
    add(A.whoosh(1.6), 20.7, 0.6)
    add(A.stamp_hit(), 21.46, 0.6)
    # Schule
    add(KS.wind(3.0), 22.46, 0.3)
    add(A.stamp_hit(), 24.56, 0.8)
    add(KS.thud(), 24.6, 0.6)
    # Tanz
    for k in range(4):
        add(A.boom(70, 0.3), 25.5 + k * 0.25, 0.4)
    # Kickboxen
    add(A.bell(), 26.6, 0.4)
    add(A.stamp_hit(), 27.74, 0.6)
    for h in (27.9, 28.2, 28.5, 29.1):
        add(A.punch(), h - 0.05, 0.6)
    for k in range(14):
        add(A.tick(), 28.5 + k * 0.08, 0.35)
    add(KS.thud(), 29.4, 0.6)
    # Pereira Kickboxen
    add(A.glitch_snd(), 30.54, 0.5)
    for h in (31.4, 31.9, 32.6):
        add(A.punch(), h - 0.05, 0.5)
    add(A.punch(), 33.2, 1.3)
    add(A.boom(30, 2.0), 33.3, 1.0)
    add(A.stamp_hit(), 33.42, 0.7)
    add(KS.thud(), 33.65, 0.8)
    add(A.stamp_hit(), 34.28, 0.4)
    # Melbourne
    add(A.boom(45, 1.2), 35.88, 0.6)
    for k in range(12):
        add(A.tick(), 38.02 + k * 0.07, 0.35)
    for h in (39.9, 40.6, 41.0, 41.5):
        add(A.punch(), h - 0.05, 0.5)
    add(A.bell(), 41.32, 0.5)
    add(riser(0.45), 41.8, 0.7)
    add(A.punch(), 42.2, 1.4)
    add(A.boom(30, 2.4), 42.3, 1.1)
    add(A.glitch_snd(), 42.3, 0.5)
    add(A.stamp_hit(), 42.46, 0.7)
    add(KS.thud(), 42.7, 0.8)
    add(KS.chime(), 43.32, 0.6)
    add(A.stamp_hit(), 43.5, 0.7)
    # Like
    add(pop(), 47.3, 0.9)
    for k in range(5):
        add(pop(), 47.7 + k * 0.25, 0.25)
    # Pereira Du-Sicht
    add(KS.heartbeat(6, 66, 0.7), 48.6)
    add(A.stamp_hit(), 50.24, 0.4)
    for k in range(3):
        add(A.tick(), 52.4 + k * 0.3, 0.5)
    add(A.stamp_hit(), 54.22, 0.5)
    # New York 2022
    add(A.glitch_snd(), 55.46, 0.5)
    add(A.stamp_hit(), 55.84, 0.4)
    for h in (56.0, 56.2, 56.5):
        add(A.punch(), h - 0.05, 0.5)
    add(A.punch(), 56.8, 1.1)
    add(KS.thud(), 57.2, 0.7)
    add(KS.chime(), 57.7, 0.5)
    add(A.stamp_hit(), 57.9, 0.6)
    # Miami 2023
    add(A.boom(45, 1.2), 59.08, 0.6)
    add(A.bell(), 61.94, 0.5)
    for h in (60.0, 60.4, 61.1, 61.6, 62.2, 63.8, 64.6, 65.3):
        add(A.punch(), h - 0.05, 0.5)
    add(A.stamp_hit(), 63.2, 0.5)
    add(riser(0.5), 66.3, 0.8)
    add(A.whoosh(0.3, up=False), 66.55, 0.9)
    add(A.punch(), 66.76, 1.4)
    add(A.boom(30, 2.2), 66.86, 1.0)
    add(A.glitch_snd(), 66.86, 0.5)
    add(A.punch(), 67.7, 1.5)
    add(A.boom(30, 2.6), 67.8, 1.2)
    add(KS.thud(), 68.4, 1.0)
    add(A.stamp_hit(), 68.54, 0.7)
    add(A.whoosh(0.6), 70.3, 0.5)
    add(A.whoosh(0.25), 71.8, 0.7)
    add(A.stamp_hit(), 71.7, 0.6)
    add(KS.chime(), 73.72, 0.6)
    add(A.stamp_hit(), 73.72, 0.7)
    # Fünf Niederlagen
    add(A.glitch_snd(), 75.4, 0.5)
    add(KS.drone(2.6, 44), 75.42, 0.4)
    for k in range(5):
        add(KS.thud(), 75.9 + k * 0.3, 0.45)
    # Miami vergisst niemand
    add(A.boom(30, 2.0), 77.98, 0.6)
    add(A.stamp_hit(), 78.22, 0.8)
    add(A.stamp_hit(), 78.7, 0.6)
    # CTA
    add(click(), 80.42, 0.8)
    add(KS.chime(), 80.9, 0.4)
    add(A.whoosh(0.4), 81.86, 0.6)
    add(KS.chime(), 82.3, 0.4)

    mus = A.music(total)
    tt = np.arange(n) / SR
    mgain = np.where(tt < 13.74, 0.55, 0.42)
    for a, b, g in ((17.76, 26.48, 0.34), (75.4, 77.98, 0.3), (48.54, 55.46, 0.32)):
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
