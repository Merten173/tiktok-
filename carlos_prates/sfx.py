"""Musikbett + Soundeffekte für das Carlos-Prates-Video, synchron zu compose.py.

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


K = _load("cpcompose", os.path.join(HERE, "compose.py"))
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
    for i in range(int(12.6 * K.FPS)):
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
    add(A.boom(55, 1.0), 10.0, 0.6)
    add(A.stamp_hit(), 11.45, 0.4)
    cam = K.CAM
    for t, a, d in cam.punches:
        if a >= 0.05 and t > K.REVEAL + 0.5:
            add(A.boom(60, 0.5), t, min(0.6, a * 5))
    for t, px, d, pre in cam.whips:
        add(A.whoosh(0.35), t - 0.25, 0.35)
    # Teaser Zelle
    add(A.glitch_snd(), 12.6, 0.5)
    add(KS.drone(5.5, 45), 12.64, 0.45)
    add(A.stamp_hit(), 15.1, 0.5)
    add(A.stamp_hit(), 17.1, 0.8)
    add(KS.thud(), 17.2, 0.6)
    # Taubaté
    add(KS.wind(6.7), 18.1, 0.3)
    add(A.stamp_hit(), 18.25, 0.6)
    add(A.stamp_hit(), 19.25, 0.6)
    add(KS.chime(), 20.2, 0.35)
    add(KS.drone(2.5, 42), 22.35, 0.45)
    add(A.stamp_hit(), 24.15, 0.8)
    add(A.boom(40, 1.0), 24.15, 0.5)
    # Muay Thai
    for h in (26.3, 26.6, 26.9, 27.35, 27.65, 28.2, 28.5):
        add(A.punch(), h - 0.05, 0.55)
    add(A.stamp_hit(), 26.55, 0.7)
    add(KS.chime(), 29.05, 0.6)
    add(A.stamp_hit(), 29.05, 0.6)
    # Vier Niederlagen
    add(A.glitch_snd(), 30.05, 0.5)
    for k in range(4):
        add(KS.thud(), 30.4 + k * 0.3, 0.5)
    add(A.stamp_hit(), 31.4, 0.8)
    # Thailand
    add(waves(4.4), 32.45, 0.25)
    for k in range(7):
        add(A.punch(), 32.5 + k / 1.6 + 0.12, 0.45)
    add(A.stamp_hit(), 33.35, 0.7)
    for k in range(6):
        add(A.tick(), 34.45 + k * 0.12, 0.35)
    add(A.stamp_hit(), 35.55, 0.7)
    # Zigarette
    add(click(), 36.95, 0.6)
    add(KS.drone(3.4, 48), 36.9, 0.35)
    add(A.stamp_hit(), 38.55, 0.7)
    # Contender Series
    add(A.boom(45, 1.2), 40.35, 0.6)
    for h in (40.45, 40.6, 40.85):
        add(A.punch(), h - 0.05, 0.5)
    add(A.punch(), 41.05, 1.3)
    add(A.boom(30, 2.0), 41.15, 1.0)
    add(A.stamp_hit(), 41.95, 0.6)
    add(KS.chime(), 43.25, 0.6)
    add(cash(), 43.3, 0.6)
    add(A.stamp_hit(), 43.25, 0.7)
    # K.o.-Serie
    for t0 in K.KO_T:
        add(A.punch(), t0 + 0.2, 1.3)
        add(A.boom(32, 1.2), t0 + 0.28, 0.9)
        add(A.stamp_hit(), t0 + 0.3, 0.6)
    # Like
    add(pop(), 50.55, 0.9)
    for k in range(5):
        add(pop(), 50.95 + k * 0.25, 0.25)
    # Leon Edwards
    add(KS.heartbeat(7, 66, 0.7), 52.1)
    add(A.stamp_hit(), 53.95, 0.4)
    add(KS.chime(), 55.85, 0.5)
    add(A.stamp_hit(), 58.35, 0.7)
    # UFC 322
    add(A.boom(45, 1.2), 59.95, 0.6)
    for h in (63.8, 64.0, 64.4, 64.8, 65.0):
        add(A.punch(), h - 0.05, 0.45)
    add(A.bell(), 63.65, 0.5)
    for t in (65.55, 66.05):
        add(KS.thud(), t, 0.9)
    add(A.stamp_hit(), 65.55, 0.7)
    add(A.bell(), 66.85, 0.5)
    for h in (67.1, 67.4, 67.7):
        add(A.punch(), h - 0.05, 0.5)
    add(riser(0.5), 67.85, 0.8)
    add(A.punch(), 68.25, 1.5)
    add(A.boom(30, 2.4), 68.35, 1.1)
    add(A.glitch_snd(), 68.35, 0.6)
    add(KS.thud(), 69.6, 1.0)
    add(A.stamp_hit(), 69.95, 0.8)
    for k in range(10):
        add(shutter(), 69.8 + k * 0.18, 0.3)
    # Perth
    add(A.boom(45, 1.2), 72.45, 0.6)
    add(A.stamp_hit(), 74.55, 0.7)
    for h in (75.2, 75.6, 76.4, 76.8, 77.3, 77.6):
        add(A.punch(), h - 0.05, 0.45)
    for kk in (78.15, 78.75, 79.45):
        add(A.whoosh(0.25), kk - 0.2, 0.6)
        add(A.punch(), kk - 0.03, 1.2)
        add(KS.thud(), kk + 0.2, 0.8)
    for k in range(3):
        add(A.tick(), 79.45 + k * 0.12, 0.4)
    add(A.bell(), 80.45, 0.5)
    for h in (80.8, 81.2, 81.6):
        add(A.punch(), h - 0.05, 0.6)
    add(A.stamp_hit(), 81.95, 0.9)
    add(A.boom(30, 1.8), 81.95, 0.8)
    add(KS.chime(), 82.1, 0.5)
    # Titel
    add(A.boom(35, 1.6), 82.75, 0.6)
    for k in range(10):
        add(shutter(), 82.9 + k * 0.4, 0.25)
    add(KS.chime(), 84.15, 0.7)
    add(A.stamp_hit(), 84.15, 0.8)
    add(A.whoosh(0.4), 84.9, 0.6)
    add(A.stamp_hit(), 85.15, 0.5)
    # CTA
    add(click(), 87.45, 0.8)
    add(KS.chime(), 87.95, 0.4)
    add(A.whoosh(0.4), 89.05, 0.6)
    add(KS.chime(), 89.5, 0.4)

    mus = A.music(total)
    tt = np.arange(n) / SR
    mgain = np.where(tt < 12.6, 0.55, 0.42)
    for a, b, g in ((18.1, 24.85, 0.34), (36.85, 40.35, 0.32), (52.05, 59.95, 0.32)):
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
