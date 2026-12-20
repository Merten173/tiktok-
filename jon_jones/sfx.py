"""Musikbett + Soundeffekte für das Jon-Jones-Video, synchron zu compose.py.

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


K = _load("jjcompose", os.path.join(HERE, "compose.py"))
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
    te = 87.4
    prev = None
    for i in range(int(te * K.FPS), int((te + 2.8) * K.FPS)):
        T = i / K.FPS
        cell = math.floor(K.N * 2 + K.TARGET - 6 + K.ease_out(K.seg(T, te, te + 2.7), 2.5) * 6 + 0.5)
        if prev is not None and cell != prev:
            add(A.tick(), T, 0.4)
        prev = cell
    for i in range(int(12.94 * K.FPS)):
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
    add(A.stamp_hit(), 8.5, 0.9)
    add(A.boom(40, 1.4), 8.5, 0.7)
    add(A.boom(55, 1.0), 10.42, 0.6)
    add(A.stamp_hit(), 11.84, 0.4)
    cam = K.CAM
    for t, a, d in cam.punches:
        if a >= 0.05 and t > K.REVEAL + 0.5:
            add(A.boom(60, 0.5), t, min(0.6, a * 5))
    for t, px, d, pre in cam.whips:
        add(A.whoosh(0.35), t - 0.25, 0.35)
    # Teaser Zelle
    add(A.glitch_snd(), 12.94, 0.5)
    add(KS.drone(5.0, 45), 12.98, 0.45)
    add(A.stamp_hit(), 16.22, 0.8)
    add(KS.thud(), 16.3, 0.6)
    # Rochester
    add(KS.wind(6.0), 18.0, 0.35)
    add(A.stamp_hit(), 18.0, 0.5)
    add(A.whoosh(0.4), 19.6, 0.5)
    add(A.stamp_hit(), 21.2, 0.8)
    add(A.boom(50, 0.8), 21.2, 0.5)
    add(A.stamp_hit(), 23.1, 0.7)
    # Hamill 2009
    add(A.boom(45, 1.2), 24.3, 0.6)
    for k in range(7):
        add(A.punch(), 24.6 + k / 2.6, 0.45)
    add(A.bell(), 27.2, 0.6)
    add(A.stamp_hit(), 27.26, 0.8)
    add(A.glitch_snd(), 27.3, 0.4)
    add(A.stamp_hit(), 30.44, 0.4)
    # Diebesjagd
    for k in range(14):
        add(A.tick(), 33.6 + k * 0.17, 0.3)
    add(A.whoosh(0.4), 35.6, 0.6)
    add(KS.thud(), 35.9, 0.7)
    add(A.stamp_hit(), 35.86, 0.6)
    # Shogun
    add(A.boom(45, 1.2), 37.3, 0.6)
    for h in (37.6, 37.9, 38.3):
        add(A.punch(), h - 0.05, 0.5)
    add(A.punch(), 38.5, 1.3)
    add(A.boom(30, 2.0), 38.6, 1.0)
    add(A.stamp_hit(), 38.9, 0.6)
    for k in range(12):
        add(A.tick(), 39.76 + k * 0.06, 0.35)
    add(KS.chime(), 41.3, 0.6)
    add(A.stamp_hit(), 41.44, 0.7)
    # Like
    add(pop(), 46.18, 0.9)
    for k in range(5):
        add(pop(), 46.6 + k * 0.25, 0.25)
    # Cormier Pressekonferenz
    add(KS.heartbeat(6, 66, 0.7), 47.5)
    add(A.stamp_hit(), 49.3, 0.4)
    add(A.stamp_hit(), 52.08, 0.6)
    add(A.whoosh(0.3), 53.6, 0.7)
    for h in (53.9, 54.15, 54.4, 54.7, 55.0, 55.3):
        add(A.punch(), h - 0.05, 0.6)
    for k in range(8):
        add(shutter(), 53.9 + k * 0.2, 0.35)
    add(A.stamp_hit(), 53.82, 0.8)
    # UFC 182
    add(A.boom(45, 1.2), 55.7, 0.6)
    for h in (56.2, 56.5, 56.9, 57.0, 57.3):
        add(A.punch(), h - 0.05, 0.45)
    add(A.bell(), 57.4, 0.5)
    # UFC 214
    add(A.boom(45, 1.2), 59.08, 0.6)
    for h in (60.3, 60.8, 61.2, 61.5):
        add(A.punch(), h - 0.05, 0.5)
    add(A.bell(), 61.38, 0.5)
    add(riser(0.5), 62.1, 0.8)
    add(A.whoosh(0.3, up=False), 62.3, 0.9)
    add(A.punch(), 62.5, 1.5)
    add(A.boom(30, 2.4), 62.6, 1.1)
    add(A.glitch_snd(), 62.6, 0.6)
    add(KS.thud(), 64.2, 1.0)
    add(A.stamp_hit(), 64.48, 0.8)
    # Annulliert
    add(A.glitch_snd(), 65.64, 0.6)
    add(KS.drone(4.8, 44), 65.66, 0.45)
    add(A.stamp_hit(), 66.72, 1.0)
    add(A.boom(30, 1.8), 66.72, 0.6)
    # Gane
    add(A.boom(45, 1.2), 70.46, 0.6)
    for h in (72.6, 73.0, 73.6):
        add(A.punch(), h - 0.05, 0.5)
    add(KS.thud(), 74.1, 0.8)
    for k in range(3):
        add(A.tick(), 75.0 + k * 0.12, 0.6)
    add(A.bell(), 75.4, 0.6)
    add(A.stamp_hit(), 75.2, 0.7)
    # Miocic
    add(A.boom(45, 1.2), 76.12, 0.6)
    for h in (78.2, 78.6, 79.4, 79.9, 80.2):
        add(A.punch(), h - 0.05, 0.5)
    add(riser(0.5), 80.85, 0.8)
    add(A.whoosh(0.35), 80.95, 0.9)
    add(A.punch(), 81.3, 1.5)
    add(A.boom(30, 2.4), 81.4, 1.1)
    add(A.glitch_snd(), 81.4, 0.5)
    add(KS.thud(), 81.8, 0.8)
    add(A.stamp_hit(), 82.7, 0.8)
    add(KS.chime(), 83.0, 0.6)
    # Rücktritt
    add(A.boom(35, 1.6), 83.68, 0.6)
    add(KS.thud(), 85.6, 0.6)
    add(A.stamp_hit(), 85.44, 0.8)
    add(KS.chime(), 86.32, 0.6)
    add(A.stamp_hit(), 86.32, 0.6)
    # CTA
    add(click(), 87.4, 0.8)
    add(KS.chime(), 87.9, 0.4)
    add(A.whoosh(0.4), 88.92, 0.6)
    add(KS.chime(), 89.4, 0.4)

    mus = A.music(total)
    tt = np.arange(n) / SR
    mgain = np.where(tt < 12.94, 0.55, 0.42)
    for a, b, g in ((18.0, 24.3, 0.34), (65.64, 70.46, 0.3), (47.42, 53.8, 0.32)):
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
