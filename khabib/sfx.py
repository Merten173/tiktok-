"""Musikbett + Soundeffekte für das Khabib-Video, synchron zu compose.py.

  python sfx.py <work>   -> <work>/music_sfx.wav

Neu gegenüber den anderen Videos: Schreck-Stinger beim Zoom in die Zelle, Herzschlag,
Wind im Schnee, Bärengebrüll, Regen, Zeitlupen-Dröhnen und gedämpfter Ton beim
Bewusstlos-Werden.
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
import compose as K  # noqa: E402

SR = A.SR
RNG = np.random.default_rng(5)


def t_(dur):
    return np.arange(int(dur * SR)) / SR


def lowpass(x, cutoff):
    """Einfacher Tiefpass (exponentiell)."""
    a = math.exp(-2 * math.pi * cutoff / SR)
    y = np.empty_like(x)
    acc = 0.0
    for i in range(len(x)):
        acc = (1 - a) * x[i] + a * acc
        y[i] = acc
    return y


def lp_fft(x, cutoff):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= 1 / (1 + (f / cutoff) ** 4)
    return np.fft.irfft(X, len(x))


def stinger():
    """Schreck: anschwellendes Rauschen + schiefer Streicher-Cluster + Tiefschlag."""
    rise_d, hit_d = 0.45, 2.2
    tr = t_(rise_d)
    rise = lp_fft(A.noise(len(tr)), 3000) * (tr / rise_d) ** 3 * 0.8
    th = t_(hit_d)
    env = np.exp(-th * 1.6)
    cl = np.zeros(len(th))
    for f in (311.1, 329.6, 466.2, 493.9, 987.8, 1046.5):
        vib = 1 + 0.006 * np.sin(2 * np.pi * 6.5 * th)
        ph = 2 * np.pi * np.cumsum(f * vib) / SR
        saw = 2 * ((ph / (2 * np.pi)) % 1.0) - 1
        cl += saw * 0.11
    cl = lp_fft(cl, 4200) * env
    scr = np.sin(2 * np.pi * np.cumsum(1800 + 900 * th) / SR) * np.exp(-th * 3) * 0.12
    sub = np.sin(2 * np.pi * np.cumsum(70 * np.exp(-th * 1.2) + 28) / SR) * np.exp(-th * 1.8) * 0.9
    hit = cl + scr + sub + A.noise(len(th)) * np.exp(-th * 25) * 0.5
    return np.concatenate([rise, hit])


def heartbeat(n=4, bpm=60, gain=1.0):
    gap = 60 / bpm
    out = np.zeros(int((n * gap + 0.5) * SR))
    for k in range(n):
        for off, g in ((0.0, 1.0), (0.22, 0.7)):
            tt = t_(0.25)
            b = np.sin(2 * np.pi * (55 + 20 * np.exp(-tt * 30)) * tt) * np.exp(-tt * 18) * g
            i = int((k * gap + off) * SR)
            out[i:i + len(b)] += b
    return out * gain


def wind(dur):
    tt = t_(dur)
    x = lp_fft(A.noise(len(tt)), 600)
    mod = 0.5 + 0.5 * np.sin(2 * np.pi * 0.23 * tt) * np.sin(2 * np.pi * 0.071 * tt + 1)
    return x * (0.3 + 0.7 * mod) * 0.6


def rain_snd(dur):
    tt = t_(dur)
    x = lp_fft(A.noise(len(tt)), 5000) * 0.25
    drops = np.zeros(len(tt))
    r = random.Random(3)
    for _ in range(int(dur * 25)):
        i = r.randrange(len(tt) - 2000)
        dt = t_(0.04)
        drops[i:i + len(dt)] += np.sin(2 * np.pi * r.uniform(2000, 5000) * dt) * np.exp(-dt * 120) * 0.15
    return x + drops


def growl(dur=1.1):
    tt = t_(dur)
    f0 = 85 + 25 * np.sin(2 * np.pi * 3 * tt)
    ph = 2 * np.pi * np.cumsum(f0) / SR
    src = np.sign(np.sin(ph)) * 0.5 + A.noise(len(tt)) * 0.3
    x = lp_fft(src, 900)
    env = np.minimum(1, tt / 0.15) * np.exp(-np.maximum(0, tt - dur * 0.6) * 6)
    return x * env * 0.8


def drone(dur, f=55):
    tt = t_(dur)
    x = sum(np.sin(2 * np.pi * f * m * tt + m) / m for m in (1, 2, 3, 5)) * 0.25
    return x * np.minimum(1, tt / 0.6) * np.minimum(1, (dur - tt) / 0.6)


def candle_chime():
    tt = t_(2.5)
    out = np.zeros(len(tt))
    for k, f in enumerate((523.3, 659.3, 784.0)):
        d = int(k * 0.35 * SR)
        out[d:] += np.sin(2 * np.pi * f * tt[:len(tt) - d]) * np.exp(-tt[:len(tt) - d] * 1.5) * 0.25
    return out


def chime():
    tt = t_(1.2)
    out = np.zeros(len(tt))
    for k, f in enumerate((1568, 2093, 2637, 3136)):
        d = int(k * 0.07 * SR)
        out[d:] += np.sin(2 * np.pi * f * tt[:len(tt) - d]) * A.env(len(tt) - d, 0.35) * 0.25
    return out


def glass():
    n = int(0.9 * SR)
    tt = np.arange(n) / SR
    out = A.noise(n) * A.env(n, 0.12) * 0.6
    for _ in range(14):
        f = RNG.uniform(2500, 7000)
        d = int(RNG.uniform(0, 0.35) * SR)
        out[d:] += np.sin(2 * np.pi * f * tt[:n - d]) * A.env(n - d, 0.08) * 0.12
    return out


def thud():
    tt = t_(0.4)
    return np.sin(2 * np.pi * (90 * np.exp(-tt * 8) + 40) * tt) * np.exp(-tt * 12) * 0.9


def main():
    work = sys.argv[1]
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

    # Roulette-Ticks
    prev = None
    for i in range(int(K.SPIN_END * K.FPS) + 2):
        cell = math.floor(K.roulette_pos(i / K.FPS) + 0.5)
        if prev is not None and cell != prev:
            add(A.tick(), i / K.FPS, 0.5)
        prev = cell
    prev = None
    for i in range(int(89.9 * K.FPS), int(92.7 * K.FPS)):
        T = i / K.FPS
        cell = math.floor(K.N * 2 + K.TARGET - 6 + K.ease_out(K.seg(T, 89.9, 92.6), 2.5) * 6 + 0.5)
        if prev is not None and cell != prev:
            add(A.tick(), T, 0.45)
        prev = cell
    for i in range(int(total * K.FPS)):
        T = i / K.FPS
        name = K.shot_at(T)[1]
        if name in ("roulette", "reveal") or (name == "end" and T > 89.9):
            r = random.Random(i)
            if r.random() < 0.08 or (1.92 <= T < 1.96) or i == 2:
                add(A.thunder(), T, 0.3)
    t_on = K.stamp_time()
    if t_on is not None:
        add(A.stamp_hit(), t_on, 0.6)
    # Schreck-Stinger: endet genau, wenn der Zoom in die Zelle fertig ist
    add(stinger(), K.REVEAL - 0.4 - 0.45 + 0.4, 1.0)
    add(heartbeat(5, 72, 0.7), K.REVEAL + 0.4)
    add(A.stamp_hit(), 7.74, 0.9)
    add(A.boom(40, 1.4), 7.74, 0.6)
    add(A.boom(55, 1.0), 9.36, 0.5)
    for t0, name, _, _ in K.SHOTS[2:]:
        add(A.whoosh(), t0 - 0.3, 0.4)
    # Teaser
    add(A.glitch_snd(), 12.4, 0.6)
    add(drone(5.3, 49), 12.5, 0.5)
    add(A.stamp_hit(), 15.32, 0.6)
    # Dagestan
    add(wind(7.4), 17.9, 0.55)
    add(growl(1.2), 20.1, 0.9)
    add(growl(0.9), 21.9, 0.7)
    for k in range(6):
        add(A.tick(), 24.64 + k * 0.1, 0.4)
    # Siegesserie
    add(A.crowd(7.7, 0.45), 25.3, 0.5)
    for h in (26.4, 27.74, 28.78):
        add(A.punch(), h - 0.1, 0.8)
        add(A.boom(50, 0.8), h, 0.6)
        add(thud(), h + 0.25, 0.6)
    # Champion
    add(A.crowd(2.5, 1.0), 33.0, 0.8)
    add(chime(), 33.3, 0.5)
    add(A.stamp_hit(), 34.4, 0.6)
    # Pressekonferenz
    add(A.crowd(5.9, 0.35), 35.3, 0.4)
    for t in (38.36, 39.34, 40.5):
        add(A.stamp_hit(), t, 0.5)
    # Bus
    add(A.whoosh(0.4), 41.95, 0.6)
    add(glass(), 42.9, 0.9)
    add(A.boom(60, 0.8), 42.9, 0.6)
    # UFC 229
    add(A.crowd(7.4, 0.55), 44.2, 0.5)
    add(A.bell(), 44.3, 0.5)
    add(A.boom(50, 0.8), 45.14, 0.6)
    for k in range(4):
        add(A.tick(), 45.76 + k * 0.3, 0.6)
    for k in range(5):
        add(A.punch(), 47.95 + k * 0.12, 0.25)
    add(A.stamp_hit(), 48.5, 0.6)
    add(A.whoosh(0.5), 49.5, 0.6)
    add(A.siren(1.0), 51.64, 0.25)
    add(A.crowd(1.0, 1.0), 51.64, 0.8)
    # Poirier
    add(A.crowd(5.4, 0.45), 52.5, 0.5)
    for h in (52.9, 53.1, 53.3):
        add(A.punch(), h + 0.08, 0.6)
    add(A.boom(45, 1.2), 54.98, 0.6)
    add(A.stamp_hit(), 56.6, 0.6)
    # Trauer
    add(rain_snd(4.4), 57.9, 0.6)
    add(candle_chime(), 58.44, 0.6)
    add(drone(4.2, 41), 58.0, 0.4)
    # Finale
    add(drone(4.0, 49), 62.2, 0.35)
    add(A.boom(40, 2.0), 64.72, 0.8)
    add(A.bell(), 66.3, 0.4)
    for h in (68.3, 68.75, 69.25, 70.1):
        add(A.punch(), h + 0.08, 0.8)
    add(A.whoosh(1.0, up=False), 71.6, 0.6)
    add(heartbeat(4, 50, 1.0), 71.7)
    add(drone(4.6, 36), 71.6, 0.6)
    add(A.stamp_hit(), 73.88, 0.6)
    add(A.boom(30, 2.5), 75.1, 0.8)
    add(heartbeat(2, 40, 0.6), 75.3)
    add(drone(10.0, 44), 76.3, 0.35)
    add(thud(), 77.25, 0.7)
    add(thud(), 80.1, 0.6)
    add(thud(), 80.35, 0.5)
    add(candle_chime(), 83.5, 0.5)
    # 29:0
    add(A.boom(45, 1.6), 86.22, 0.8)
    add(chime(), 86.22, 0.6)
    add(A.crowd(3.0, 0.8), 86.22, 0.5)
    add(A.stamp_hit(), 87.92, 0.6)
    add(A.boom(40, 2.0), 89.9, 0.7)
    add(A.stamp_hit(), 91.48, 0.6)
    add(A.tick(), 93.8, 0.5)

    mus = A.music(total)
    tt = np.arange(n) / SR
    mgain = np.where(tt < 12.4, 0.55, 0.42)
    for a, b, g in ((57.9, 62.2, 0.25), (71.6, 86.2, 0.3)):
        mgain = np.where((tt >= a) & (tt < b), g, mgain)
    mgain = mgain * np.minimum(1, (total - tt) / 1.0)
    mix = sfx * 0.9 + mus * mgain
    # Bewusstlos: alles gedämpft (Tiefpass) zwischen 74.9 und 76.4
    i0, i1 = int(74.9 * SR), int(76.4 * SR)
    seg_ = lp_fft(mix[i0 - SR:i1 + SR], 350)
    fade = np.clip((np.arange(len(seg_)) - SR) / (0.4 * SR), 0, 1)
    fade = np.minimum(fade, np.clip((len(seg_) - SR - np.arange(len(seg_))) / (0.4 * SR), 0, 1))
    mix[i0 - SR:i1 + SR] = mix[i0 - SR:i1 + SR] * (1 - fade) + seg_ * fade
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
