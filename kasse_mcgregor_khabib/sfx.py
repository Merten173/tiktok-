"""Musikbett + Soundeffekte für das Kassen-Video, synchron zu compose.py.

  python sfx.py <work>   -> <work>/music_sfx.wav

Kein Publikums- oder Ladenrauschen. Dafür: Roulette-Ticks, Comic-Effekte (KLONK, SCHUBS,
PLATSCH, PLUMPS), Durchsage-Gong vor „Kasse 3“, Scanner-Piepen, Kassen-Klingeln, Grill-Zischen,
Whoosh bei jedem Schnitt und Sub-Boom bei jedem Kamera-Treffer.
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


K = _load("kkcompose", os.path.join(HERE, "compose.py"))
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
    for fn, t0, t1 in ((K.top_pos, 0.0, K.TOP_LAND + 0.05), (K.bot_pos, 6.5, 11.15)):
        prev = None
        for i in range(int(t0 * K.FPS), int(t1 * K.FPS)):
            cell = math.floor(fn(i / K.FPS) + 0.5)
            if prev is not None and cell != prev:
                add(A.tick(), i / K.FPS, 0.5)
            prev = cell
    add(A.boom(40, 1.2), 0.0, 0.6)
    add(A.stamp_hit(), K.TOP_LAND, 0.6)
    add(KS.stinger(), 3.62, 0.8)
    add(KS.heartbeat(2, 80, 0.5), 3.7)
    add(A.boom(45, 1.2), 4.52, 0.8)
    add(A.stamp_hit(), 4.95, 0.6)
    add(A.stamp_hit(), 7.76, 0.4)
    add(A.glitch_snd(), 8.46, 0.6)
    add(A.stamp_hit(), 9.34, 0.4)
    add(boing(), 10.06, 0.7)
    add(cash(), 11.1, 0.8)
    add(A.boom(50, 1.0), 11.95, 0.6)
    # Grill 1 + 2
    for t0, t1 in ((15.6, 18.85), (68.7, 71.6)):
        add(sizzle(t1 - t0), t0, 0.8)
        add(A.whoosh(0.4), t0 + 0.15, 0.4)
    for t in (16.9, 17.54, 70.0, 70.6):
        add(A.stamp_hit(), t, 0.6)
    # Laden
    add(click(), 18.88, 0.6)
    add(cash(), 20.58, 0.4)
    add(pop(), 22.2, 0.5)
    add(pop(), 23.8, 0.5)
    add(A.whoosh(0.4), 24.9, 0.6)
    add(boing(), 25.3, 0.4)
    add(A.stamp_hit(), 27.4, 0.4)
    add(A.whoosh(0.3, up=False), 28.65, 0.5)
    add(bonk(), 28.9, 1.0)
    add(A.whoosh(0.35), 31.35, 0.4)
    add(pop(), 33.16, 0.4)
    for t in (35.16, 38.18, 39.56, 41.32, 76.18, 78.38, 97.2, 104.22, 105.52):
        add(pop(), t, 0.45)
    add(A.punch(), 45.28, 0.9)
    add(splash(), 45.85, 0.8)
    add(KS.heartbeat(2, 110, 0.5), 47.2)
    for k in range(20):
        add(A.tick(), 48.3 + k * 0.07, 0.25)
    add(bonk(), 50.9, 0.5)
    add(gong(), 54.9, 0.9)
    add(A.boom(50, 1.0), 55.68, 0.5)
    add(A.boom(40, 1.4), 56.84, 0.7)
    add(KS.drone(3.6, 45), 57.5, 0.4)
    add(creak(), 61.22, 0.9)
    add(KS.stinger(), 62.2, 0.6)
    add(A.whoosh(0.4), 65.2, 0.5)
    add(A.boom(45, 1.3), 66.92, 0.8)
    add(A.stamp_hit(), 67.25, 0.5)
    add(pop(), 72.95, 0.8)
    add(A.whoosh(0.3), 79.25, 0.6)
    add(A.punch(), 79.5, 1.0)
    add(A.boom(35, 1.5), 79.5, 0.9)
    add(KS.thud(), 79.55, 0.8)
    for t in (83.32, 83.96, 84.70):
        add(scan_beep(), t, 1.0)
    add(A.whoosh(0.5), 87.3, 0.4)
    add(bonk(), 87.7, 0.7)
    add(scan_beep(), 88.82, 1.0)
    add(cash(), 90.44, 0.6)
    add(A.stamp_hit(), 92.70, 0.6)
    add(click(), 95.5, 0.8)
    add(A.stamp_hit(), 101.62, 0.4)
    add(gong(), 105.0, 0.7)
    add(A.boom(40, 1.4), 107.48, 0.8)
    add(A.stamp_hit(), 107.48, 0.7)
    for t in (108.38, 109.92):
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
    for a, b, g in ((3.62, 4.5, 0.15), (57.4, 61.2, 0.12), (15.6, 18.85, 0.35)):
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
