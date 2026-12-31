"""Kurzfassung (~80 s) des Chimaev-Videos: ganze Sätze aus Stimme und Bild herausgeschnitten.

  python short.py <work> <frames> [--frames t1,t2] [--jobs N]
  python short.py <work> --audio          (braucht vorher: compose.py <work> --audio  -> sfx_only.npy)

Die neue Zeit wird stückweise auf die Zeit des langen Videos abgebildet (SEGS = behaltene Stücke).
"""
import os
import sys
import wave
from multiprocessing import Pool

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import compose as K  # noqa: E402

FPS = 30
# behaltene Stücke der langen Fassung (Schnitte liegen in Sprechpausen)
SEGS = [(0.0, 25.95),       # Hook, Roulette, Like/Folgen, Rehook „aufhören“, Tschetschenien, Schweden
        (32.30, 35.50),     # Spitzname Borz – der Wolf
        (48.62, 51.60),     # Ein Schlag. 17 Sekunden. Vorbei.
        (54.78, 61.92),     # krank, monatelang, „ich höre auf“
        (64.33, 71.50),     # „Nein. Ich komme zurück.“ / Du bist Gilbert Burns
        (82.97, 88.64),     # Runde 2, Treffer, Chimaev wackelt
        (94.62, 98.35),     # Urteil: Chimaev gewinnt knapp
        (110.25, 111.50),   # 2025.
        (116.95, 126.25),   # UFC-Champion, ungeschlagen, bis Mai 2026, Sean Strickland
        (130.05, 143.80)]   # Richter, geteilte Entscheidung, erste Niederlage, wer als Nächstes, Kommentare
STARTS = []
_t = 0.0
for a, b in SEGS:
    STARTS.append(_t)
    _t += b - a
TOTAL = round(_t, 2)

# Szenenwechsel, die kurz hinter einem Schnitt liegen, auf den Schnitt vorziehen (sonst blitzt die alte Szene auf)
_new = []
for t0, n in K.SHOTS:
    for a, _ in SEGS[1:]:
        if a < t0 <= a + 0.35:
            t0 = a - 0.01
    _new.append((t0, n))
K.SHOTS[:] = _new
K.SHOTS.sort()

# Einblendungen, deren Satz herausgeschnitten ist
HIDE = {"KAMPF NR. 3", "WIEDER DAS URTEIL"}
_stamp = K.stamp


def _stamp_short(img, T, t0, t1, word, *a, **kw):
    if word not in HIDE:
        _stamp(img, T, t0, t1, word, *a, **kw)


K.stamp = _stamp_short


def orig(t):
    for (a, b), s0 in zip(SEGS, STARTS):
        if t < s0 + (b - a):
            return a + (t - s0)
    a, b = SEGS[-1]
    return b + (t - STARTS[-1] - (b - a))


def frame(t):
    img = K.frame(orig(t)).convert("RGBA")
    for s0 in STARTS[1:]:
        if s0 <= t < s0 + 0.07:
            img.alpha_composite(Image.new("RGBA", img.size, (255, 255, 255, 110)))
    return img.convert("RGB")


def _init(work):
    K._init(work)
    words = K.load_words()
    keep = [w for w in words if any(a - 0.05 <= w["t0"] and w["t1"] <= b + 0.1 for a, b in SEGS)]
    K.GROUPS = K.C.caption_groups(keep)


def _job(args):
    i, dst = args
    if os.path.exists(dst):
        return
    try:
        frame(i / FPS).save(dst, compress_level=1)
    except Exception:
        import traceback
        print("FEHLER", i / FPS, traceback.format_exc()[-2500:], flush=True)


def _cut(x, sr, fade=0.012):
    out = []
    nf = int(fade * sr)
    ramp = np.linspace(0, 1, nf)
    for a, b in SEGS:
        p = x[int(a * sr):int(b * sr)].copy()
        p[:nf] *= ramp[:len(p[:nf])].reshape(-1, *([1] * (p.ndim - 1)))
        p[-nf:] *= ramp[::-1][:len(p[-nf:])].reshape(-1, *([1] * (p.ndim - 1)))
        out.append(p)
    return np.concatenate(out)


def audio(work):
    sys.path.insert(0, os.path.join(K.ROOT, "boxer_roulette"))
    import audio as A
    SR = A.SR
    sfx = _cut(np.load(os.path.join(work, "sfx_only.npy")), SR)
    n = len(sfx)
    mus = A.music(n / SR)[:n]
    x = np.arange(n) / SR
    g = np.full(n, 0.42)
    for a, b, gg in ((9.75, K.T_NAME, 0.25), (K.T_KRANK, 61.92, 0.14), (130.05, K.T_GETEILT, 0.18)):
        g = np.where((x >= _new_t(a)) & (x < _new_t(b)), gg, g)
    g *= np.minimum(1, (n / SR - x) / 1.0)
    out = np.tanh((sfx * 0.85 + mus * g) * 0.95) * 0.85
    data = (np.stack([out, out], 1) * 32767).astype(np.int16)
    with wave.open(os.path.join(work, "music_sfx_short.wav"), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())
    # Stimme schneiden
    import subprocess
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(HERE, "voice.mp3"), "-ac", "1", "-ar", "44100",
                          "-f", "s16le", "-"], capture_output=True, check=True).stdout
    v = np.frombuffer(raw, np.int16).astype(np.float32)
    vc = _cut(v, 44100).astype(np.int16)
    with wave.open(os.path.join(work, "voice_short.wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(44100)
        w.writeframes(vc.tobytes())
    print("music_sfx_short.wav, voice_short.wav", n / SR, len(vc) / 44100)


def _new_t(t):
    for (a, b), s0 in zip(SEGS, STARTS):
        if t < a:
            return s0
        if t < b:
            return s0 + t - a
    return TOTAL


def main():
    work = sys.argv[1]
    K.set_work(work)
    if "--audio" in sys.argv:
        audio(work)
        return
    dst = sys.argv[2]
    args = sys.argv[3:]
    jobs = int(args[args.index("--jobs") + 1]) if "--jobs" in args else 3
    if "--frames" in args:
        fl = [int(round(float(x) * FPS)) for x in args[args.index("--frames") + 1].split(",")]
    else:
        fl = list(range(int(TOTAL * FPS)))
    os.makedirs(dst, exist_ok=True)
    todo = [(i, os.path.join(dst, f"f{i:05d}.png")) for i in fl]
    with Pool(jobs, initializer=_init, initargs=(work,), maxtasksperchild=150) as p:
        p.map(_job, todo, chunksize=1)
    print(len(todo), "Frames, Länge", TOTAL)


if __name__ == "__main__":
    main()
