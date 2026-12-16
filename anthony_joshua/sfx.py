"""Musikbett + Soundeffekte für das Joshua-Video, synchron zu compose.py.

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
import compose as C  # noqa: E402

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


def chime():
    n = int(1.2 * SR)
    t = np.arange(n) / SR
    out = np.zeros(n)
    for k, f in enumerate((1568, 2093, 2637, 3136)):
        d = int(k * 0.07 * SR)
        out[d:] += np.sin(2 * np.pi * f * t[:n - d]) * A.env(n - d, 0.35) * 0.25
    return out


def main():
    work = sys.argv[1]
    total = C.TOTAL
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

    # Roulette-Ticks (gleiche Bewegung wie compose.roulette_pos)
    prev = None
    for i in range(int(C.SPIN_END * C.FPS) + 2):
        cell = math.floor(C.roulette_pos(i / C.FPS) + 0.5)
        if prev is not None and cell != prev:
            add(A.tick(), i / C.FPS, 0.5)
        prev = cell
    prev = None
    for i in range(int(121.2 * C.FPS), int(total * C.FPS)):
        T = i / C.FPS
        cell = math.floor(C.N * 2 + C.TARGET + C.ease_out(C.seg(T, 121.2, 123.4), 2) * 7.3 + 0.5)
        if prev is not None and cell != prev:
            add(A.tick(), T, 0.45)
        prev = cell
    # Blitze -> Donner (gleiche Zufallslogik wie compose.render_frame)
    for i in range(int(total * C.FPS)):
        T = i / C.FPS
        name = C.shot_at(T)[1]
        if name in ("roulette", "reveal") or (name == "outro" and T > 120.9):
            r = random.Random(i)
            if r.random() < 0.08 or (1.92 <= T < 1.96) or i == 2:
                add(A.thunder(), T, 0.32)
    # Stempel AUSGEBROCHEN (wenn die leere Zelle in der Mitte steht)
    was = False
    for i in range(int(5.2 * C.FPS)):
        pos = C.roulette_pos(i / C.FPS)
        near = round(pos)
        on = near % C.N == C.TARGET and abs(pos - near) < 0.3
        if on and not was:
            add(A.stamp_hit(), i / C.FPS, 0.6)
        was = on
    # Übergänge
    for t0, name, _, _ in C.SHOTS[1:]:
        add(A.whoosh(), t0 - 0.3, 0.4)
    for t in (51.7, 115.45, 116.45, 118.55, 120.9):
        add(A.whoosh(), t - 0.3, 0.4)
    add(A.boom(45, 1.8), 5.55, 1.0)
    add(A.glitch_snd(), 5.55, 0.5)
    add(A.whoosh(0.25), 8.35, 0.35)
    # Gym
    for h in (16.75, 17.2, 17.62, 18.05, 18.45):
        add(A.punch(), h, 0.7)
    # Zelle / Tor / Polizei
    add(A.boom(70, 0.9), 18.9, 0.7)
    add(A.stamp_hit(), 18.9, 0.5)
    for k in range(4):
        add(beep(), 24.7 + k * 0.5, 0.35)
    add(A.siren(7.4), 25.9, 0.15)
    add(A.stamp_hit(), 30.22, 0.8)
    # Kämpfe: Publikum
    for a, b, lvl in ((33.35, 42.45, 0.35), (42.45, 47.55, 0.3), (47.55, 55.2, 0.3), (55.2, 68.65, 0.55),
                      (68.65, 78.15, 0.45), (78.15, 83.25, 0.4), (83.25, 90.05, 0.45), (90.05, 97.85, 0.5),
                      (99.45, 112.6, 0.55)):
        add(A.crowd(b - a, lvl), a, 0.5)
    # Olympia
    add(A.bell(), 33.5, 0.5)
    for h in (34.2, 34.7, 35.3, 35.75, 36.0, 36.7, 37.1):
        add(A.punch(), h + 0.08, 0.45)
    add(drumroll(0.9), 39.9, 0.6)
    add(A.boom(55, 1.2), 40.82, 0.7)
    add(A.crowd(3.0, 1.0), 40.82, 0.7)
    # Podium
    add(A.whoosh(0.2), 42.55, 0.4)
    add(chime(), 45.4, 0.6)
    add(A.crowd(2.5, 1.0), 45.4, 0.5)
    # Debüt + WM
    add(A.bell(), 49.18, 0.6)
    for h in (48.4, 48.9, 49.5, 49.9):
        add(A.punch(), h + 0.08, 0.45)
    add(A.punch(), 50.7, 1.0)
    add(A.boom(50, 1.4), 50.75, 0.8)
    add(A.stamp_hit(), 50.85, 0.7)
    add(A.crowd(3.0, 1.0), 54.1, 0.6)
    add(A.whoosh(0.2), 54.4, 0.4)
    # Wembley 2017
    add(A.crowd(3.5, 1.0), 55.2, 0.5)
    for h in (61.6, 62.05):
        add(A.punch(), h + 0.08, 0.8)
    add(A.boom(45, 1.4), 62.15, 0.8)
    add(A.whoosh(0.3), 63.6, 0.4)
    for h in (64.85, 65.0, 65.3):
        add(A.punch(), h + 0.08, 0.9)
    add(A.boom(50, 1.2), 65.05, 0.8)
    add(A.bell(), 66.0, 0.6)
    add(A.crowd(3.0, 1.0), 67.18, 0.8)
    # New York
    for h in (74.72, 75.12, 75.52, 75.92):
        add(A.punch(), h + 0.06, 0.9)
        add(A.boom(60, 0.5), h + 0.1, 0.4)
    add(A.whoosh(0.4), 76.6, 0.5)
    add(A.stamp_hit(), 77.4, 0.7)
    # Saudi
    for h in (78.9, 79.4, 79.95, 80.5, 81.0):
        add(A.punch(), h + 0.08, 0.6)
    add(A.whoosh(0.4), 81.6, 0.5)
    add(A.crowd(2.5, 1.0), 82.25, 0.6)
    # Usyk
    for h in (84.55, 84.75, 85.25, 85.45):
        add(A.punch(), h + 0.08, 0.7)
    add(A.whoosh(0.5, up=False), 88.5, 0.6)
    add(A.whoosh(0.5, up=False), 88.6, 0.4)
    # Dubois
    add(A.punch(), 95.98, 1.0)
    add(A.boom(40, 1.8), 96.05, 0.9)
    for k in range(3):
        add(A.tick(), 96.8 + k * 0.4, 0.6)
    add(A.stamp_hit(), 97.16, 0.7)
    # Presse
    for t in (97.95, 98.35, 98.75):
        add(A.flip(), t, 0.8)
        add(A.boom(90, 0.3), t + 0.05, 0.3)
    # Cardiff
    add(A.crowd(3.5, 1.0), 99.45, 0.5)
    add(A.bell(), 105.7, 0.5)
    for h in (105.8, 106.05, 106.3, 106.55, 106.75):
        add(A.punch(), h + 0.08, 0.6)
    add(A.bell(), 106.95, 0.5)
    add(drumroll(2.2), 107.1, 0.55)
    add(A.boom(55, 1.4), 109.34, 0.8)
    add(A.crowd(3.5, 1.0), 109.34, 0.8)
    add(A.stamp_hit(), 109.4, 0.6)
    add(A.stamp_hit(), 112.04, 0.6)
    add(chime(), 112.04, 0.5)
    # Outro
    add(A.glitch_snd(), 115.45, 0.5)
    add(A.glitch_snd(), 116.45, 0.5)
    add(A.boom(40, 2.0), 118.55, 0.6)
    add(A.boom(55, 1.2), 119.75, 0.7)
    add(A.boom(45, 1.8), 120.9, 0.9)

    mus = A.music(total)
    tt = np.arange(n) / SR
    mgain = np.where(tt < 8.95, 0.55, 0.42) * np.minimum(1, (total - tt) / 1.0)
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
