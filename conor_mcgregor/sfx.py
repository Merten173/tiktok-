"""Musikbett + Soundeffekte für das McGregor-Video, synchron zu compose.py.

  python sfx.py <work>   -> <work>/music_sfx.wav
"""
import math
import os
import random
import sys
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "boxer_roulette"))
sys.path.insert(0, HERE)
import audio as A  # noqa: E402
import compose as M  # noqa: E402

SR = A.SR


def beep(f=1800, dur=0.12):
    n = int(dur * SR)
    t = np.arange(n) / SR
    return np.sin(2 * np.pi * f * t) * A.env(n, dur / 3) * 0.5


def drumroll(dur):
    out = np.zeros(int(dur * SR))
    t = 0.0
    while t < dur:
        s = A.snare() * (0.25 + 0.5 * t / dur)
        i = int(t * SR)
        m = min(len(s), len(out) - i)
        out[i:i + m] += s[:m]
        t += 0.055
    return out


def glass():
    n = int(0.9 * SR)
    t = np.arange(n) / SR
    out = A.noise(n) * A.env(n, 0.12) * 0.6
    r = np.random.default_rng(3)
    for _ in range(14):
        f = r.uniform(2500, 7000)
        d = int(r.uniform(0, 0.35) * SR)
        out[d:] += np.sin(2 * np.pi * f * t[:n - d]) * A.env(n - d, 0.08) * 0.12
    return out


def crack():
    n = int(0.25 * SR)
    return A.noise(n) * A.env(n, 0.03) * 0.9


def cash():
    n = int(0.6 * SR)
    t = np.arange(n) / SR
    out = np.zeros(n)
    for k, f in enumerate((2637, 3520)):
        d = int(k * 0.08 * SR)
        out[d:] += np.sin(2 * np.pi * f * t[:n - d]) * A.env(n - d, 0.2) * 0.35
    return out


def main():
    work = sys.argv[1]
    total = M.TOTAL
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

    # Roulette-Ticks
    prev = None
    for i in range(int(M.SPIN_END * M.FPS) + 2):
        cell = math.floor(M.roulette_pos(i / M.FPS) + 0.5)
        if prev is not None and cell != prev:
            add(A.tick(), i / M.FPS, 0.5)
        prev = cell
    prev = None
    for i in range(int(95.2 * M.FPS), int(98.3 * M.FPS)):
        T = i / M.FPS
        cell = math.floor(M.N * 2 + M.TARGET - 6 + M.ease_out(M.seg(T, 95.2, 98.2), 2.5) * 6 + 0.5)
        if prev is not None and cell != prev:
            add(A.tick(), T, 0.45)
        prev = cell
    # Donner (gleiche Zufallslogik wie compose.render_frame)
    for i in range(int(total * M.FPS)):
        T = i / M.FPS
        name = M.shot_at(T)[1]
        if name in ("roulette", "reveal") or (name == "outro" and T > 95.2):
            r = random.Random(i)
            if r.random() < 0.08 or (1.92 <= T < 1.96) or i == 2:
                add(A.thunder(), T, 0.32)
    t_on = M.stamp_time()
    if t_on is not None:
        add(A.stamp_hit(), t_on, 0.6)
    for t0, name, _, _ in M.SHOTS[1:]:
        add(A.whoosh(), t0 - 0.3, 0.4)
    add(A.whoosh(), 49.1, 0.4)
    add(A.boom(45, 1.8), M.REVEAL, 1.0)
    add(A.glitch_snd(), M.REVEAL, 0.5)
    add(A.stamp_hit(), 8.14, 0.9)
    add(A.boom(40, 1.4), 8.14, 0.7)
    add(A.boom(55, 1.0), 9.86, 0.5)
    # Teaser
    add(A.glitch_snd(), 12.4, 0.6)
    add(A.boom(40, 2.0), 12.4, 0.5)
    add(A.stamp_hit(), 15.46, 0.6)
    # Dublin
    add(A.stamp_hit(), 18.98, 0.6)
    add(beep(400, 0.25), 20.14, 0.4)
    add(A.whoosh(0.25), 21.15, 0.4)
    # Pressekonferenz
    add(A.crowd(7.4, 0.35), 23.1, 0.45)
    add(A.boom(80, 0.4), 26.9, 0.4)
    add(A.whoosh(0.3), 27.6, 0.5)
    # Publikum in den Kämpfen
    for a, b, lvl in ((30.5, 36.9, 0.5), (36.9, 47.6, 0.45), (47.6, 52.2, 0.5), (52.2, 55.2, 0.45),
                      (59.3, 65.3, 0.55), (65.3, 69.5, 0.5), (74.0, 91.8, 0.55)):
        add(A.crowd(b - a, lvl), a, 0.5)
    # Aldo
    add(A.bell(), 30.7, 0.5)
    add(A.punch(), 32.6, 1.0)
    add(A.boom(45, 1.6), 32.7, 0.9)
    add(A.stamp_hit(), 32.9, 0.6)
    add(A.crowd(3.0, 1.0), 32.75, 0.8)
    add(A.whoosh(0.3), 35.1, 0.4)
    # Diaz
    for h in (39.6, 39.9, 40.2):
        add(A.punch(), h + 0.08, 0.6)
    for k in range(4):
        add(A.punch(), 43.4 + k * 0.12, 0.25)
    add(A.stamp_hit(), 43.8, 0.6)
    add(A.boom(40, 2.0), 44.5, 0.4)
    # Rückkampf + zwei Gürtel
    for h in (47.95, 48.2, 48.4, 48.7, 48.9):
        add(A.punch(), h + 0.08, 0.55)
    add(A.crowd(3.0, 1.0), 49.4, 0.7)
    add(A.stamp_hit(), 50.64, 0.6)
    # Mayweather
    add(A.bell(), 52.3, 0.5)
    for h in (52.6, 52.85, 53.55, 53.9, 54.3):
        add(A.punch(), h + 0.08, 0.5)
    add(cash(), 53.24, 0.8)
    # Bus
    add(A.whoosh(0.4), 56.45, 0.6)
    add(glass(), 57.25, 0.9)
    add(A.boom(60, 0.8), 57.25, 0.6)
    # Khabib
    add(A.bell(), 59.4, 0.5)
    add(A.boom(50, 0.8), 60.4, 0.6)
    for k in range(4):
        add(A.tick(), 60.9 + k * 0.35, 0.6)
    for k in range(4):
        add(A.punch(), 62.7 + k * 0.12, 0.25)
    add(A.stamp_hit(), 63.66, 0.6)
    add(A.siren(1.0), 64.4, 0.25)
    add(A.crowd(1.0, 1.0), 64.4, 0.8)
    # Poirier
    for h in (65.7, 66.0, 66.35):
        add(A.punch(), h + 0.08, 0.6)
    add(crack(), 66.55, 1.0)
    add(A.boom(45, 1.5), 66.6, 0.8)
    add(A.stamp_hit(), 66.86, 0.6)
    # Doping
    for t in (70.06, 70.58, 71.16):
        add(beep(300, 0.25), t, 0.5)
    add(A.stamp_hit(), 73.02, 0.7)
    # Finale
    add(A.boom(40, 2.0), 76.62, 0.8)
    add(A.whoosh(0.3), 79.45, 0.4)
    add(A.crowd(2.5, 1.0), 83.38, 0.8)
    add(drumroll(1.6), 85.8, 0.5)
    for h in (87.3, 87.55, 87.8):
        add(A.punch(), h + 0.08, 0.6)
    add(crack(), 89.1, 1.0)
    add(A.boom(45, 1.6), 89.1, 0.8)
    add(A.stamp_hit(), 89.5, 0.5)
    add(A.crowd(1.5, 1.0), 90.3, 0.8)
    add(A.stamp_hit(), 90.9, 0.6)
    # Outro
    add(A.boom(40, 2.0), 95.2, 0.7)
    add(A.stamp_hit(), 96.7, 0.6)
    add(beep(1200, 0.15), 99.14, 0.4)

    mus = A.music(total)
    tt = np.arange(n) / SR
    mgain = np.where(tt < 12.4, 0.55, 0.42) * np.minimum(1, (total - tt) / 1.0)
    mix = sfx * 0.9 + mus * mgain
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
