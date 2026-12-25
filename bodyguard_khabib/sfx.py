"""Musikbett + Soundeffekte für „Dein Bodyguard für einen Tag – Folge 1: Khabib“, synchron zu compose.py.

  python sfx.py <work>   -> <work>/music_sfx.wav

Kein Publikumsrauschen. Dafür: Roulette-Ticks, Comic-Effekte, Wecker, Bus-Brummen,
Kamera-Auslöser der Handys, Mampfen, Whoosh bei jedem Schnitt und Sub-Boom bei jedem Kamera-Treffer.
"""
import importlib.util
import math
import os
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


K = _load("bgkcompose", os.path.join(HERE, "compose.py"))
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


def scan_beep():
    tt = t_(0.16)
    return np.sin(2 * np.pi * 2400 * tt) * np.minimum(1, (0.16 - tt) * 80) * 0.4


def gong():
    """Ding-Dong der Ladendurchsage."""
    out = np.zeros(int(1.3 * SR))
    for k, f in enumerate((784, 622)):
        tt = t_(0.9)
        s = (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * 2 * f * tt)) * np.exp(-tt * 4) * 0.35
        i = int(k * 0.4 * SR)
        out[i:i + len(s)] += s[:len(out) - i]
    return out


def cash():
    tt = t_(0.9)
    out = np.zeros(len(tt))
    for k, f in enumerate((2093, 2637, 3136)):
        d = int(k * 0.05 * SR)
        out[d:] += np.sin(2 * np.pi * f * tt[:len(tt) - d]) * np.exp(-tt[:len(tt) - d] * 6) * 0.25
    return out


def sizzle(dur):
    tt = t_(dur)
    n = A.noise(len(tt))
    hp = n - KS.lp_fft(n, 3000)
    crackle = (np.random.default_rng(3).random(len(tt)) > 0.9993) * 0.8
    return (hp * 0.22 + crackle) * np.minimum(1, tt * 4) * np.minimum(1, (dur - tt) * 4)


def bonk():
    tt = t_(0.35)
    f = 220 * np.exp(-tt * 5)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 9) * 0.9 + A.noise(len(tt)) * np.exp(-tt * 60) * 0.3


def splash():
    tt = t_(0.5)
    return KS.lp_fft(A.noise(len(tt)), 2500) * np.exp(-tt * 7) * 0.9


def creak():
    tt = t_(0.8)
    f = 180 + 120 * np.sin(tt * 9)
    saw = ((np.cumsum(f) / SR) % 1.0) * 2 - 1
    return KS.lp_fft(saw, 1500) * 0.25 * np.minimum(1, tt * 8) * np.minimum(1, (0.8 - tt) * 6)


def boing():
    tt = t_(0.5)
    f = 300 + 200 * np.sin(tt * 40) * np.exp(-tt * 4)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 5) * 0.5


def gulp():
    tt = t_(0.22)
    f = 160 + 140 * np.exp(-tt * 18)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 14) * 0.7


def treadmill_hum(dur, speed=1.0):
    tt = t_(dur)
    f = 90 + 40 * speed
    s = np.sin(2 * np.pi * f * tt) * 0.25 + KS.lp_fft(A.noise(len(tt)), 900) * 0.25
    thump = (np.sin(2 * np.pi * 2.4 * speed * tt) > 0.96) * 0.5
    return (s + KS.lp_fft(thump, 300) * 0.8) * np.minimum(1, tt * 4) * np.minimum(1, (dur - tt) * 4)


def ring(dur):
    tt = t_(dur)
    s = np.sign(np.sin(2 * np.pi * 1900 * tt)) * 0.18 + np.sin(2 * np.pi * 2600 * tt) * 0.12
    gate = (np.sin(2 * np.pi * 14 * tt) > 0).astype(float)
    return s * gate * np.minimum(1, (dur - tt) * 10)


def bus_hum(dur):
    tt = t_(dur)
    s = np.sin(2 * np.pi * 55 * tt) * 0.3 + KS.lp_fft(A.noise(len(tt)), 400) * 0.35
    return s * (0.8 + 0.2 * np.sin(tt * 1.7)) * np.minimum(1, tt * 2) * np.minimum(1, (dur - tt) * 2)


def shutter():
    tt = t_(0.09)
    return (A.noise(len(tt)) * np.exp(-tt * 70) * 0.6 + np.sin(2 * np.pi * 900 * tt) * np.exp(-tt * 90) * 0.3)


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
    for i in range(0, int((K.T_KH + 0.05) * K.FPS)):
        cell = math.floor(K.wheel_pos(i / K.FPS) + 0.5)
        if prev is not None and cell != prev:
            add(A.tick(), i / K.FPS, 0.5)
        prev = cell
    add(A.boom(40, 1.2), 0.0, 0.6)
    add(A.stamp_hit(), K.T_OPA, 0.5)
    add(A.glitch_snd(), 5.9, 0.6)
    add(A.stamp_hit(), K.T_COU, 0.5)
    add(boing(), 7.9, 0.7)
    add(cash(), K.T_KH, 0.8)
    add(A.boom(50, 1.0), 9.12, 0.7)
    add(A.stamp_hit(), 9.35, 0.5)
    add(pop(), 10.0, 0.4)
    # Teaser
    add(KS.drone(3.5, 45), 10.75, 0.5)
    add(KS.heartbeat(3, 80, 0.5), 11.0)
    for t in (10.8, 11.7):
        add(A.stamp_hit(), t, 0.5)
    add(A.boom(40, 1.3), 12.55, 0.8)
    # Kinderzimmer
    add(click(), 14.4, 0.5)
    add(ring(1.2), 15.8, 0.7)
    add(A.whoosh(0.4), 16.8, 0.5)
    add(KS.stinger(), 17.0, 0.6)
    add(pop(), 19.5, 0.5)
    for t in (21.55, 30.15, 35.4, 38.9, 53.9, 63.95, 71.75, 75.5, 77.95, 82.25, 83.8, 88.85, 90.2):
        add(pop(), t, 0.45)
    add(boing(), 21.95, 0.5)
    # Küche
    add(A.whoosh(0.3), 23.6, 0.5)
    add(bonk(), 23.9, 0.4)
    add(KS.heartbeat(2, 100, 0.5), 26.3)
    add(A.boom(45, 1.0), 26.3, 0.6)
    add(A.whoosh(0.3), 28.7, 0.4)
    # Bus
    add(bus_hum(45.3 - 31.4), 31.4, 0.5)
    add(bus_hum(49.0 - 45.3), 45.3, 0.35)
    add(click(), 31.6, 0.5)
    add(pop(), 34.4, 0.4)
    add(A.whoosh(0.4), 40.3, 0.6)
    add(A.boom(45, 1.0), 40.4, 0.6)
    add(A.stamp_hit(), 41.7, 0.4)
    add(A.whoosh(0.5), 43.0, 0.5)
    add(KS.thud(), 44.4, 0.7)
    add(pop(), 47.8, 0.8)
    # Schulhof
    add(click(), 49.3, 0.5)
    add(A.stamp_hit(), 50.8, 0.4)
    add(A.whoosh(0.3), 55.1, 0.5)
    add(KS.heartbeat(2, 110, 0.5), 55.5)
    add(A.whoosh(0.3), 56.9, 0.6)
    add(A.punch(), 57.2, 1.0)
    add(A.boom(35, 1.5), 57.2, 0.9)
    add(KS.thud(), 57.25, 0.8)
    for t in (58.3, 60.3, 61.3):
        add(A.stamp_hit(), t, 0.4)
    for k in range(7):
        add(click(), 66.5 + k * 0.14, 0.5)
    r = np.random.default_rng(5)
    for k in range(14):
        add(shutter(), 67.5 + r.uniform(0, 1.6), 0.5)
    # Klassenzimmer
    add(A.stamp_hit(), 69.4, 0.6)
    add(A.whoosh(0.3), 71.6, 0.4)
    add(KS.thud(), 73.45, 0.6)
    add(A.boom(45, 1.2), 73.45, 0.6)
    add(KS.heartbeat(3, 90, 0.5), 74.5)
    add(cash(), 79.7, 0.5)
    # Flur
    add(click(), 80.6, 0.5)
    add(bonk(), 86.25, 0.6)
    for k in range(5):
        add(pop(), 86.4 + k * 0.25, 0.25)
    add(scan_beep(), 90.45, 0.6)
    for t in (91.4, 92.9):
        add(click(), t + 0.45, 0.7)
        add(pop(), t, 0.5)
    cam = K.CAM
    for t, a, d in cam.punches:
        if a >= 0.05 and t > 9:
            add(A.boom(60, 0.5), t, min(0.5, a * 4))
    for t, px, d, pre in cam.whips:
        add(A.whoosh(0.35), t - 0.25, 0.3)

    mus = A.music(total)
    tt = np.arange(n) / SR
    mgain = np.full(n, 0.42)
    for a, b, g in ((10.75, 14.3, 0.2), (26.3, 27.6, 0.2), (74.5, 77.9, 0.2), (80.4, 91.2, 0.32)):
        mgain = np.where((tt >= a) & (tt < b), g, mgain)
    mgain = mgain * np.minimum(1, (total - tt) / 1.0)
    out = np.tanh((sfx * 0.85 + mus * mgain) * 0.9) * 0.9 * 0.8
    st = np.stack([out, out], axis=1)
    data = (st * 32767).astype(np.int16)
    with wave.open(os.path.join(work, "music_sfx.wav"), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())
    print("music_sfx.wav", total)


if __name__ == "__main__":
    main()
