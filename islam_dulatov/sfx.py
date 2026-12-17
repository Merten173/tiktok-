"""Musikbett + Soundeffekte für das Dulatov-Video, synchron zu compose.py.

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


K = _load("idcompose", os.path.join(HERE, "compose.py"))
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
    for i in range(int(113.34 * K.FPS), int(116.3 * K.FPS)):
        T = i / K.FPS
        cell = math.floor(K.N * 2 + K.TARGET - 6 + K.ease_out(K.seg(T, 113.34, 116.2), 2.5) * 6 + 0.5)
        if prev is not None and cell != prev:
            add(A.tick(), T, 0.4)
        prev = cell
    for i in range(int(11.9 * K.FPS)):
        T = i / K.FPS
        r = random.Random(i)
        if r.random() < 0.08 or (1.92 <= T < 1.96) or i in (2, 3):
            add(A.thunder(), T, 0.3)
    add(A.boom(40, 1.2), 0.0, 0.7)          # Einstieg knallt
    t_on = K.stamp_time()
    if t_on is not None:
        add(A.stamp_hit(), t_on, 0.6)
    add(KS.stinger(), K.REVEAL - 0.45, 1.0)
    add(KS.heartbeat(4, 72, 0.6), K.REVEAL + 0.4)
    add(A.stamp_hit(), 7.98, 0.9)
    add(A.boom(40, 1.4), 7.98, 0.7)
    add(A.boom(55, 1.0), 9.76, 0.6)
    add(A.stamp_hit(), 11.0, 0.4)
    # Kamera-Treffer und Wisch-Übergänge automatisch vertonen
    cam = K.CAM
    for t, a, d in cam.punches:
        if a >= 0.05 and t > K.REVEAL + 0.5:
            add(A.boom(60, 0.5), t, min(0.6, a * 5))
    for t, px, d, pre in cam.whips:
        add(A.whoosh(0.35), t - 0.25, 0.35)
    # Teaser
    add(shutter(), 12.4, 0.4)
    add(shutter(), 13.1, 0.4)
    add(shutter(), 14.0, 0.4)
    add(A.glitch_snd(), 15.56, 0.7)
    add(KS.drone(3.0, 45), 15.56, 0.5)
    for h in (15.7, 16.3, 16.9):
        add(A.punch(), h, 0.7)
    add(A.stamp_hit(), 17.66, 0.6)
    # Tschetschenien
    add(KS.wind(4.5), 18.6, 0.5)
    add(A.stamp_hit(), 19.3, 0.5)
    add(A.stamp_hit(), 22.04, 0.4)
    # Düsseldorf / Mailand
    add(A.stamp_hit(), 23.1, 0.5)
    add(pop(), 25.2, 0.5)
    add(KS.chime(), 26.46, 0.5)
    for k in range(10):
        add(shutter(), 27.9 + k * 0.28, 0.3)
    add(A.stamp_hit(), 28.74, 0.5)
    add(A.stamp_hit(), 29.76, 0.7)
    add(riser(1.2), 32.1, 0.6)
    add(A.boom(45, 1.2), 33.3, 0.8)
    for h in (33.7, 34.1, 34.4):
        add(A.punch(), h, 0.5)
    # Debüt-Niederlage
    add(A.boom(45, 1.2), 34.56, 0.6)
    add(A.bell(), 35.0, 0.4)
    for h in (36.4, 37.1, 37.9, 38.3, 38.7):
        add(A.punch(), h - 0.05, 0.6)
    add(KS.thud(), 38.94, 0.7)
    add(A.stamp_hit(), 38.94, 0.6)
    # Serie
    for h in (40.9, 41.5, 42.1, 42.7, 43.3):
        add(A.punch(), h - 0.1, 0.7)
        add(KS.thud(), h + 0.2, 0.4)
    # Contender Series
    add(A.boom(45, 1.2), 44.94, 0.6)
    add(A.bell(), 45.4, 0.4)
    add(A.punch(), 47.3, 0.5)
    add(A.punch(), 47.85, 0.5)
    add(riser(0.8), 48.0, 0.5)
    add(A.punch(), 48.7, 1.0)
    add(A.boom(40, 1.6), 48.8, 0.8)
    add(A.stamp_hit(), 48.8, 0.6)
    add(A.flip(), 50.82, 0.6)
    add(cash(), 51.32, 0.6)
    add(A.stamp_hit(), 51.32, 0.6)
    # Like
    add(pop(), 54.84, 0.9)
    for k in range(6):
        add(pop(), 55.3 + k * 0.3, 0.25)
    # UFC 318
    add(KS.heartbeat(5, 64, 0.7), 55.7)
    add(A.boom(45, 1.4), 58.48, 0.6)
    add(A.stamp_hit(), 60.28, 0.7)
    add(A.bell(), 63.7, 0.45)
    add(A.stamp_hit(), 64.6, 0.4)
    for k in range(7):
        add(pop(), 65.6 + k * 0.25, 0.2)
    add(A.bell(), 68.64, 0.4)
    add(A.punch(), 69.8, 0.7)
    add(riser(0.5), 70.8, 0.7)
    add(A.punch(), 71.25, 1.2)
    add(A.boom(35, 2.2), 71.3, 1.0)
    add(A.glitch_snd(), 71.3, 0.5)
    add(KS.thud(), 72.8, 0.9)
    add(A.stamp_hit(), 72.84, 0.6)
    add(A.bell(), 73.6, 0.5)
    add(A.stamp_hit(), 73.76, 0.6)
    add(KS.chime(), 75.84, 0.6)
    add(A.stamp_hit(), 76.0, 0.6)
    # Fotoshooting
    for k in range(10):
        add(shutter(), 77.6 + k * 0.45, 0.5)
    add(A.stamp_hit(), 80.26, 0.5)
    # Krankenhaus
    add(KS.drone(10.4, 41), 82.22, 0.55)
    add(A.boom(30, 2.0), 82.22, 0.7)
    for k in range(int((92.6 - 82.5) / 0.83)):
        add(beep(), 82.5 + k * 0.83 + 0.33, 0.35)
    add(A.stamp_hit(), 83.42, 0.4)
    add(A.stamp_hit(), 88.68, 0.6)
    add(A.stamp_hit(), 91.3, 0.7)
    add(KS.thud(), 91.3, 0.6)
    # Riad
    add(A.boom(45, 1.4), 93.08, 0.6)
    add(A.bell(), 93.5, 0.45)
    for h in (96.8, 97.83, 99.3, 99.78):
        add(A.punch(), h - 0.05, 0.6)
    for h in (97.95, 99.9):
        add(A.boom(35, 1.6), h, 0.9)
        add(A.glitch_snd(), h, 0.4)
        add(KS.thud(), h + 0.3, 0.7)
    for h in (101.8, 102.3, 102.8, 103.3):
        add(A.punch(), h - 0.05, 0.5)
    add(A.stamp_hit(), 103.06, 0.5)
    for k in range(3):
        add(A.stamp_hit(), 104.0 + k * 0.35, 0.4)
    add(A.bell(), 105.6, 0.4)
    add(A.stamp_hit(), 105.7, 0.7)
    add(A.boom(40, 2.0), 107.48, 0.6)
    add(A.stamp_hit(), 107.48, 0.6)
    # Angezählt / nicht fertig
    add(KS.heartbeat(2, 50, 0.7), 109.6)
    add(A.stamp_hit(), 110.6, 0.5)
    add(riser(0.8), 110.55, 0.6)
    add(A.boom(45, 1.4), 111.34, 0.8)
    add(A.stamp_hit(), 111.96, 0.6)
    # CTA
    add(click(), 113.34, 0.8)
    add(KS.chime(), 113.79, 0.4)
    add(A.whoosh(0.4), 114.72, 0.6)
    add(KS.chime(), 115.17, 0.4)

    mus = A.music(total)
    tt = np.arange(n) / SR
    mgain = np.where(tt < 11.96, 0.55, 0.42)
    for a, b, g in ((18.6, 23.1, 0.3), (82.2, 92.7, 0.25), (109.6, 111.3, 0.3)):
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
