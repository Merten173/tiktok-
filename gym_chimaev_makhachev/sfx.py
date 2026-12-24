"""Musikbett + Soundeffekte für das Gym-Video (Chimaev vs. Makhachev), synchron zu compose.py.

  python sfx.py <work>   -> <work>/music_sfx.wav

Kein Publikumsrauschen. Dafür: Roulette-Ticks, Comic-Effekte, Laufband-Surren und -Piepen,
Schluck-Geräusche, Grill-Zischen, Whoosh bei jedem Schnitt und Sub-Boom bei jedem Kamera-Treffer.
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


K = _load("gcmcompose", os.path.join(HERE, "compose.py"))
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

    # Roulette-Ticks oben und unten
    for fn, t0, t1 in ((K.top_pos, 0.0, K.TOP_LAND + 0.05), (K.bot_pos, K.B0, K.T_IM + 0.05)):
        prev = None
        for i in range(int(t0 * K.FPS), int(t1 * K.FPS)):
            cell = math.floor(fn(i / K.FPS) + 0.5)
            if prev is not None and cell != prev:
                add(A.tick(), i / K.FPS, 0.5)
            prev = cell
    add(A.boom(40, 1.2), 0.0, 0.6)
    add(A.stamp_hit(), K.TOP_LAND, 0.6)
    add(KS.stinger(), 4.4, 0.8)
    add(KS.heartbeat(2, 80, 0.5), 4.45)
    add(A.boom(45, 1.2), 5.2, 0.8)
    add(A.stamp_hit(), 6.15, 0.6)
    add(A.stamp_hit(), 9.45, 0.4)
    add(A.glitch_snd(), 10.45, 0.6)
    add(A.stamp_hit(), 11.4, 0.4)
    add(boing(), 12.45, 0.7)
    add(cash(), K.T_IM, 0.8)
    add(A.boom(50, 1.0), 13.5, 0.6)
    add(A.stamp_hit(), 13.85, 0.5)
    # Grill
    add(sizzle(19.4 - 15.0), 15.0, 0.8)
    add(A.whoosh(0.4), 15.15, 0.4)
    for t in (16.3, 17.4):
        add(A.stamp_hit(), t, 0.6)
    # Gym
    add(click(), 19.7, 0.6)
    add(pop(), 21.5, 0.5)
    add(A.stamp_hit(), 22.7, 0.7)
    for t in (24.4, 25.6):
        add(pop(), t, 0.45)
    add(A.punch(), 27.5, 0.9)
    add(A.boom(40, 1.2), 27.5, 0.7)
    add(A.stamp_hit(), 28.45, 0.4)
    add(pop(), 30.6, 0.45)
    add(A.boom(45, 1.2), 32.05, 0.7)
    for t in (32.05, 35.5, 37.9, 48.65, 64.4, 67.9, 90.6, 93.45):
        add(pop(), t, 0.45)
    add(A.whoosh(0.3), 41.1, 0.4)
    for k in range(6):
        add(gulp(), 42.65 + k * 0.23, 0.7)
    add(A.stamp_hit(), 44.0, 0.7)
    add(KS.heartbeat(2, 100, 0.5), 45.6)
    add(A.boom(45, 1.2), 48.65, 0.7)
    add(treadmill_hum(54.6 - 49.6, 1.4), 49.6, 0.6)
    add(pop(), 51.9, 0.4)
    add(scan_beep(), 54.4, 0.8)
    add(scan_beep(), 54.6, 0.8)
    add(A.boom(45, 1.3), 55.55, 0.8)
    add(A.stamp_hit(), 56.0, 0.5)
    add(KS.heartbeat(3, 110, 0.5), 57.4)
    add(pop(), 62.9, 0.8)
    for t in (69.75, 70.65):
        add(A.stamp_hit(), t, 0.5)
    add(A.whoosh(0.3), 71.4, 0.6)
    add(A.punch(), 71.7, 1.0)
    add(A.boom(35, 1.5), 71.7, 0.9)
    add(KS.thud(), 71.75, 0.8)
    add(pop(), 72.6, 0.4)
    add(A.stamp_hit(), 76.2, 0.6)
    for k in range(8):
        add(click(), 77.85 + k * 0.2, 0.5)
    add(A.whoosh(0.4), 79.1, 0.5)
    add(A.whoosh(0.5), 80.7, 0.6)
    add(boing(), 80.8, 0.6)
    add(pop(), 82.4, 0.4)
    add(A.whoosh(0.5), 84.3, 0.5)
    add(bonk(), 85.3, 0.6)
    add(scan_beep(), 86.6, 0.6)
    add(treadmill_hum(97.2 - 86.7, 0.4), 86.7, 0.35)
    add(pop(), 88.4, 0.4)
    add(A.boom(40, 1.6), 96.45, 0.9)
    add(A.stamp_hit(), 96.45, 0.8)
    for t in (97.3, 98.9):
        add(click(), t + 0.45, 0.7)
        add(pop(), t, 0.5)
    cam = K.CAM
    for t, a, d in cam.punches:
        if a >= 0.05 and t > 4:
            add(A.boom(60, 0.5), t, min(0.5, a * 4))
    for t, px, d, pre in cam.whips:
        add(A.whoosh(0.35), t - 0.25, 0.3)

    mus = A.music(total)
    tt = np.arange(n) / SR
    mgain = np.full(n, 0.45)
    for a, b, g in ((4.4, 5.1, 0.15), (15.0, 19.4, 0.35), (44.7, 49.6, 0.2), (94.9, 97.2, 0.2)):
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
