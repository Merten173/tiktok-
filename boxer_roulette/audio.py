"""Musikbett + Soundeffekte synchron zur Timeline, gemischt mit der Stimme.

python audio.py <workdir>   -> <workdir>/music_sfx.wav (44.1 kHz, stereo)
"""
import json
import math
import os
import random
import sys
import wave

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

SR = 44100
rng = np.random.default_rng(3)


def env(n, decay):
    return np.exp(-np.arange(n) / (decay * SR))


def lp_fast(x, k):
    """Tiefpass per gleitendem Mittel (schnell)."""
    ker = np.ones(k) / k
    return np.convolve(x, ker, mode="same")


def noise(n):
    return rng.standard_normal(n)


def sine_sweep(f0, f1, dur):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = f0 * (f1 / f0) ** (t / dur)
    return np.sin(2 * np.pi * np.cumsum(f) / SR)


# ------------------------------------------------------------------ Sounds
def kick():
    n = int(0.4 * SR)
    t = np.arange(n) / SR
    f = 42 + 110 * np.exp(-t * 30)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.16)


def snare():
    n = int(0.25 * SR)
    t = np.arange(n) / SR
    return (noise(n) * 0.6 * env(n, 0.06) + np.sin(2 * np.pi * 190 * t) * env(n, 0.04)) * 0.7


def hat(open_=False):
    n = int((0.18 if open_ else 0.05) * SR)
    x = np.diff(noise(n + 1))
    return x * env(n, 0.05 if open_ else 0.012) * 0.25


def tick():
    n = int(0.035 * SR)
    t = np.arange(n) / SR
    return (np.diff(noise(n + 1)) * 0.4 + np.sin(2 * np.pi * 2800 * t)) * env(n, 0.006)


def thunder(dur=2.2):
    n = int(dur * SR)
    x = lp_fast(noise(n), 40) * 6
    crack = np.diff(noise(int(0.12 * SR) + 1)) * env(int(0.12 * SR), 0.03)
    x[:len(crack)] += crack * 1.5
    rumble = env(n, 0.6) * (1 + 0.5 * np.sin(np.arange(n) / SR * 13))
    return x * rumble


def boom(f0=50, dur=1.4):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = f0 + 110 * np.exp(-t * 22)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.4) + noise(n) * env(n, 0.03) * 0.5


def whoosh(dur=0.45, up=True):
    n = int(dur * SR)
    x = noise(n)
    ks = np.linspace(30, 4, n) if up else np.linspace(4, 30, n)
    y = np.zeros(n)
    acc = 0.0
    for i in range(n):
        acc += (1 / ks[i]) * (x[i] - acc)
        y[i] = acc
    return y * np.sin(np.linspace(0, np.pi, n)) ** 2 * 2.2


def punch():
    n = int(0.3 * SR)
    t = np.arange(n) / SR
    body = np.sin(2 * np.pi * (70 + 200 * np.exp(-t * 40)) * t) * env(n, 0.08)
    slap = lp_fast(noise(n), 3) * env(n, 0.015) * 2
    return body + slap


def bell():
    n = int(2.0 * SR)
    t = np.arange(n) / SR
    x = sum(a * np.sin(2 * np.pi * f * t) for f, a in [(1180, 1), (2950, 0.5), (4100, 0.3), (590, 0.4)])
    return x * env(n, 0.5) * 0.35


def crowd(dur, level=1.0):
    n = int(dur * SR)
    x = lp_fast(noise(n), 12) * 3
    mod = 1 + 0.3 * np.sin(np.arange(n) / SR * 1.7) + 0.2 * np.sin(np.arange(n) / SR * 4.1)
    fade = np.minimum(1, np.arange(n) / (0.3 * SR)) * np.minimum(1, (n - np.arange(n)) / (0.3 * SR))
    return x * mod * fade * level


def siren(dur):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = 750 + 350 * np.sin(2 * np.pi * 0.8 * t)
    x = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.25
    return lp_fast(x, 6) * np.minimum(1, t / 0.3)


def stamp_hit():
    return boom(80, 0.5) * 0.8


def glitch_snd(dur=0.25):
    n = int(dur * SR)
    x = np.sign(np.sin(np.arange(n) / SR * 2 * np.pi * rng.uniform(200, 900))) * 0.3
    x *= (np.arange(n) // int(0.02 * SR)) % 2
    return x + noise(n) * 0.1


def flip():
    n = int(0.08 * SR)
    return np.diff(noise(n + 1)) * env(n, 0.01) * 0.8


# ------------------------------------------------------------------ Musik
def music(total):
    n = int(total * SR)
    out = np.zeros(n)
    bpm = 92
    beat = 60 / bpm
    # A-Moll: Am F C G (Grundtöne)
    roots = [55.0, 43.65, 65.41, 49.0]
    t = 0.0
    k = 0
    while t < total:
        bar = (k // 4) % 4
        pos = k % 4
        i = int(t * SR)

        def put(sig, g):
            m = min(len(sig), n - i)
            if m > 0:
                out[i:i + m] += sig[:m] * g
        if pos in (0, 2) or (pos == 3 and bar % 2 == 1):
            put(kick(), 0.7)
        if pos in (1, 3):
            put(snare(), 0.35)
        put(hat(), 0.6)
        j = int((t + beat / 2) * SR)
        if j < n:
            h = hat(open_=(pos == 3))
            m = min(len(h), n - j)
            out[j:j + m] += h[:m] * 0.5
        # Sub-Bass
        f = roots[bar]
        ln = int(beat * 0.95 * SR)
        tt = np.arange(ln) / SR
        b = np.sin(2 * np.pi * f * tt) * np.minimum(1, tt / 0.01) * env(ln, 0.5)
        put(b, 0.35)
        t += beat
        k += 1
    # Pad (dunkler Akkord)
    tt = np.arange(n) / SR
    bar_len = beat * 4
    chord_tab = [(220.0, 261.63, 329.63), (174.61, 220.0, 261.63), (196.0, 261.63, 329.63), (196.0, 246.94, 293.66)]
    pad = np.zeros(n)
    for c in range(int(total / bar_len) + 1):
        a, b_ = int(c * bar_len * SR), min(n, int((c + 1) * bar_len * SR))
        if a >= n:
            break
        seg = tt[a:b_]
        for f in chord_tab[c % 4]:
            pad[a:b_] += np.sin(2 * np.pi * f * seg + np.sin(seg * 3) * 0.3)
    pad = lp_fast(pad, 8)
    out += pad * 0.05
    return out


def main():
    work = sys.argv[1]
    tl = C.load_timeline(work)
    total = tl["frames"] / C.FPS
    n = int(total * SR)
    sfx = np.zeros(n)
    shots = {s["shot"]: s for s in tl["shots"]}

    def add(sig, t, g=1.0):
        i = int(t * SR)
        if i < 0:
            sig = sig[-i:]
            i = 0
        m = min(len(sig), n - i)
        if m > 0:
            sfx[i:i + m] += sig[:m] * g

    def st(shot):
        return shots[shot]["f0"] / C.FPS

    def wt(shot, word, d=1.0):
        return st(shot) + C.word_time(shots[shot], word, d)

    # Roulette: Ticks bei jeder Zelle, Donner bei Blitzen (gleiche Logik wie overlay.py)
    prev = None
    for i in range(C.ROLL + 1):
        cell = math.floor(C.roulette_x(i) / C.PITCH + 0.5)
        if prev is not None and cell != prev:
            add(tick(), i / C.FPS, 0.5)
        prev = cell
    for name in ("roulette", "reveal", "outro"):
        s = shots[name]
        for i in range(s["f1"] - s["f0"]):
            g = s["f0"] + i
            r = random.Random(g)
            if r.random() < (0.09 if name != "outro" else 0.05) or (name == "roulette" and i in (2, 3)):
                if i not in (3,):
                    add(thunder(), g / C.FPS, 0.35)
    # Stempel "AUSGEBROCHEN"
    last = None
    for i in range(C.ROLL + 1):
        x = C.roulette_x(i)
        near = round(x / C.PITCH)
        on = abs(x - near * C.PITCH) < C.PITCH * 0.3 and C.CELLS[near][1]
        if on and last != near:
            add(stamp_hit(), i / C.FPS, 0.6)
            last = near
    # Übergänge
    for s in tl["shots"][1:]:
        add(whoosh(), s["f0"] / C.FPS - 0.35, 0.45)
    add(boom(45, 1.8), st("reveal"), 1.0)
    add(glitch_snd(), st("reveal"), 0.5)
    # Szenen
    add(punch(), wt("fight", "zurück", 1.0), 0.7)
    for k in range(4):
        add(punch(), wt("fight", "zurück", 1.0) + 0.45 * (k + 1), 0.35)
    add(siren(st("tryon") - wt("fight", "klaust", 2.0)), wt("fight", "klaust", 2.0), 0.18)
    s = shots["tryon"]
    tt = 0.3
    while tt < (s["f1"] - s["f0"]) / C.FPS:
        add(punch(), st("tryon") + tt, 0.35)
        tt += 1 / 1.6 / 2
    for name in ("debut", "vegas", "tokyo", "holyfield", "arena"):
        s = shots[name]
        add(crowd((s["f1"] - s["f0"]) / C.FPS, 0.35 if name != "arena" else 0.5), st(name), 0.5)
    add(bell(), st("debut") + 0.1, 0.6)
    add(punch(), wt("debut", "Fünfzehn", 2.0) - 0.1, 0.9)
    add(boom(60, 1.0), wt("debut", "Fünfzehn", 2.0) + 0.5, 0.5)
    add(punch(), wt("vegas", "K.o.", 2.2), 0.9)
    add(boom(50, 1.4), wt("vegas", "K.o.", 2.2) + 0.5, 0.6)
    add(bell(), wt("vegas", "zwanzig", 3.5) - 0.2, 0.6)
    add(crowd(3.0, 1.0), wt("vegas", "zwanzig", 3.5), 0.6)
    add(punch(), wt("tokyo", "K.o.", 5.0) - 0.1, 1.0)
    add(boom(40, 1.8), wt("tokyo", "K.o.", 5.0) + 0.3, 0.8)
    s = shots["prison"]
    t0 = wt("prison", "Drei", 2.0)
    for k in range(4):
        add(flip(), t0 + 0.45 * k, 0.7)
    add(boom(35, 2.0), st("prison"), 0.7)
    add(stamp_hit(), wt("holyfield", "Disqualifiziert", 4.5), 0.8)
    add(boom(55, 1.0), wt("holyfield", "Ohr", 3.5), 0.6)
    add(bell(), st("arena") + 0.2, 0.5)
    # Faktenboxen / Zähler Pop
    for shot, word in (("vegas", "jüngste"), ("tokyo", "Dann"), ("arena", "achtundfünfzig")):
        add(whoosh(0.2), wt(shot, word, 1.0), 0.4)

    mus = music(total)
    # Musik in Roulette/Reveal leiser, ab Story voll; Ende ausblenden
    tt = np.arange(n) / SR
    mgain = np.where(tt < st("street"), 0.55, 0.42) * np.minimum(1, (total - tt) / 1.5)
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
