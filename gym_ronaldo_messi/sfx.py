"""Musikbett + Soundeffekte für das Gym-Video (Ronaldo / Moni / Messi), synchron zu compose.py.

  python sfx.py <work>   -> <work>/music_sfx.wav

Kein Publikumsrauschen. Dafür: Roulette-Ticks, Comic-Effekte, Theken-Klingel, Saunadampf,
Gymnastikball-Boing, Klopfen an der Scheibe, Whoosh bei jedem Schnitt, Sub-Boom bei Kamera-Treffern.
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


K = _load("gymcompose", os.path.join(HERE, "compose.py"))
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


def ding():
    tt = t_(1.2)
    return (np.sin(2 * np.pi * 2350 * tt) + 0.4 * np.sin(2 * np.pi * 5900 * tt)) * np.exp(-tt * 3.5) * 0.4


def knock():
    tt = t_(0.12)
    return KS.lp_fft(A.noise(len(tt)), 900) * np.exp(-tt * 45) * 1.6 + np.sin(2 * np.pi * 140 * tt) * np.exp(-tt * 40)


def steam(dur):
    tt = t_(dur)
    n = A.noise(len(tt))
    return (n - KS.lp_fft(n, 1800)) * 0.25 * np.minimum(1, tt * 2) * np.minimum(1, (dur - tt) * 2)


def clank():
    tt = t_(0.5)
    s = sum(np.sin(2 * np.pi * f * tt) * np.exp(-tt * k) for f, k in ((520, 9), (1310, 12), (2270, 16)))
    return s * 0.3 + A.noise(len(tt)) * np.exp(-tt * 70) * 0.4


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
    for fn, t0, t1 in ((K.top_pos, 3.6, 11.2), (K.bot_pos, 13.2, 18.0)):
        prev = None
        for i in range(int(t0 * K.FPS), int(t1 * K.FPS)):
            cell = math.floor(fn(i / K.FPS) + 0.5)
            if prev is not None and cell != prev:
                add(A.tick(), i / K.FPS, 0.5)
            prev = cell
    add(A.boom(40, 1.2), 0.0, 0.6)
    for t in (4.7, 7.28, 14.56, 16.22):
        add(A.stamp_hit(), t, 0.5)
    add(boing(), 5.5, 0.6)
    add(A.glitch_snd(), 8.16, 0.5)
    add(bonk(), 10.02, 0.6)
    add(bonk(), 15.3, 0.6)
    add(pop(), 16.98, 0.6)
    add(KS.stinger(), 11.16, 0.7)
    add(cash(), 17.98, 0.7)
    add(A.stamp_hit(), 19.62, 0.5)
    add(splash(), 22.3, 0.6)
    add(A.boom(45, 1.2), 24.46, 0.8)
    add(pop(), 25.8, 0.5)
    add(pop(), 29.88, 0.4)
    add(pop(), 30.92, 0.4)
    add(creak(), 32.5, 0.7)
    add(A.whoosh(0.4), 33.4, 0.6)
    add(A.whoosh(0.5), 36.4, 0.6)
    for t in (39.6, 40.3):
        add(clank(), t, 0.4)
    for t in (41.36, 63.36):
        add(A.boom(40, 1.4), t, 0.9)
        add(A.stamp_hit(), t, 0.6)
    for k in range(8):
        add(clank(), 42.1 + k * 0.17, 0.35)
    add(A.whoosh(0.3), 44.4, 0.5)
    add(A.stamp_hit(), 44.9, 0.5)
    add(clank(), 46.6, 0.6)
    add(pop(), 47.88, 0.4)
    add(A.whoosh(0.4), 51.1, 0.4)
    add(A.stamp_hit(), 51.94, 0.5)
    for k in range(4):
        add(pop(), 54.5 + k * 0.2, 0.3)
    add(pop(), 55.92, 0.45)
    add(pop(), 59.16, 0.45)
    add(A.stamp_hit(), 59.94, 0.7)
    add(clank(), 61.6, 0.4)
    add(ding(), 65.1, 1.0)
    add(pop(), 66.5, 0.45)
    add(creak(), 67.8, 0.8)
    add(steam(3.0), 68.3, 0.9)
    add(KS.heartbeat(2, 80, 0.5), 70.2)
    add(KS.stinger(), 71.95, 0.8)
    add(pop(), 73.9, 0.4)
    add(pop(), 76.75, 0.5)
    for k in range(8):
        add(pop(), 80.82 + k * 0.08, 0.35)
    for k in range(5):
        add(pop(), 82.2 + k * 0.19, 0.35)
    add(A.stamp_hit(), 83.0, 0.7)
    add(KS.drone(1.4, 50), 83.9, 0.4)
    add(A.whoosh(0.8), 85.3, 0.7)
    add(A.boom(35, 1.6), 88.1, 1.0)
    add(A.whoosh(0.6, up=False), 88.76, 0.6)
    add(boing(), 89.64, 1.0)
    add(boing(), 89.95, 0.6)
    add(A.whoosh(0.4), 92.8, 0.6)
    add(bonk(), 94.3, 0.9)
    add(clank(), 96.5, 0.5)
    add(pop(), 97.84, 0.4)
    add(cash(), 98.8, 0.5)
    for t in (100.72, 100.9, 101.06, 101.24):
        add(knock(), t, 0.9)
    add(pop(), 102.6, 0.45)
    add(pop(), 105.64, 0.45)
    add(A.boom(40, 1.4), 106.96, 0.8)
    add(A.stamp_hit(), 106.96, 0.7)
    for t in (108.06, 109.54):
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
    for a, b, g in ((11.0, 11.8, 0.2), (70.2, 72.5, 0.15), (85.2, 88.1, 0.2)):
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
