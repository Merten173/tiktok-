"""Skandal-Akte Folge 1: Wirecard. Rote Text-Folien zum Beat, echte Fotos (Wikimedia Commons).

Aufruf:
  wirecard.py <work> --frames-dir <dir> [--jobs N] [--only t1,t2]
  wirecard.py <work> --audio      (schreibt <work>/beat.wav)
Fotos liegen in <work>/img (siehe credits.json).
"""
import math
import os
import sys
import wave

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import slides as K  # noqa: E402

FPS = 30
SUB = 50
BPM = 120
BEAT = 60.0 / BPM

# (Beats, Art, Daten)
#  art: text | num | photo | dark
HQ = "Wirecard_aschheim_2019.jpg"
BR = os.environ.get("SK_BRAUN", "braun.jpg")
MA = os.environ.get("SK_MARSALEK", "marsalek.jpg")

SLIDES = [
    (6, "photo", dict(img=HQ, lines=["DER GRÖSSTE", "SKANDAL"], sub="der deutschen Wirtschaft", focus=(0.35, 0.5))),
    (6, "num", dict(val=1.9, fmt="{:.1f}", unit="MILLIARDEN", sub="Euro", dec=True)),
    (4, "dark", dict(lines=["EINFACH", "WEG."])),
    (4, "text", dict(lines=["WIRECARD"], sub="Zahlungsdienstleister aus Aschheim", ghost=True)),
    (4, "text", dict(lines=["SEPTEMBER", "2018"], sub="Aufstieg in den DAX")),
    (4, "text", dict(lines=["RAUS:", "COMMERZBANK"], sub="rein: Wirecard")),
    (4, "num", dict(val=191, fmt="{:.0f} €", unit="PRO AKTIE", sub="Rekordhoch")),
    (4, "num", dict(val=24, fmt="{:.0f}", unit="MILLIARDEN", sub="Euro Börsenwert")),
    (4, "text", dict(lines=["ABER…"], sub="", ghost=True, stripes="vert")),
    (4, "text", dict(lines=["FINANCIAL", "TIMES"], sub="berichtet über Unstimmigkeiten")),
    (4, "text", dict(lines=["DIE", "AUFSICHT?"], sub="ermittelt gegen die Journalisten")),
    (4, "text", dict(lines=["VERBOT"], sub="von Leerverkäufen – erstmals für eine einzelne Aktie", ghost=True)),
    (4, "dark", dict(lines=["18. JUNI", "2020"])),
    (4, "photo", dict(img=HQ, lines=["KEIN", "TESTAT"], sub="die Prüfer von EY finden das Geld nicht", focus=(0.7, 0.5))),
    (4, "text", dict(lines=["TREUHAND-", "KONTEN"], sub="in Asien – angeblich")),
    (4, "num", dict(val=60, fmt="-{:.0f} %", unit="AKTIE", sub="an einem einzigen Tag")),
    (4, "photo", dict(img=BR, lines=["DER CHEF"], sub="Markus Braun tritt zurück", focus=(0.5, 0.3))),
    (4, "text", dict(lines=["FEST-", "GENOMMEN"], sub="wenige Tage später", ghost=True)),
    (4, "photo", dict(img=MA, lines=["DIE", "NUMMER 2"], sub="Jan Marsalek", focus=(0.5, 0.3))),
    (4, "dark", dict(lines=["FLUCHT"])),
    (4, "text", dict(lines=["MINSK"], sub="per Privatjet – laut Medienberichten", ghost=True)),
    (4, "text", dict(lines=["BIS HEUTE"], sub="international gesucht – vermutlich in Moskau")),
    (4, "text", dict(lines=["RUSSISCHER", "SPION?"], sub="so sehen es britische Behörden")),
    (4, "dark", dict(lines=["25. JUNI", "2020"])),
    (4, "text", dict(lines=["INSOLVENZ"], sub="als erster DAX-Konzern überhaupt", ghost=True)),
    (4, "num", dict(val=3.5, fmt="{:.1f}", unit="MILLIARDEN", sub="Euro Schulden", dec=True)),
    (4, "text", dict(lines=["DER", "PROZESS"], sub="läuft seit Dezember 2022")),
    (4, "num", dict(val=13, fmt="{:.0f}", unit="JAHRE HAFT", sub="fordert die Staatsanwaltschaft")),
    (4, "photo", dict(img=BR, lines=["BRAUN"], sub="bestreitet alle Vorwürfe", focus=(0.5, 0.3))),
    (4, "text", dict(lines=["DAS URTEIL"], sub="wird im Januar 2027 erwartet", ghost=True)),
    (6, "photo", dict(img=HQ, lines=["TÄTER ODER", "SÜNDENBOCK?"], sub="was denkst du?", focus=(0.2, 0.5))),
    (4, "text", dict(lines=["FOLG MIR"], sub="für mehr Skandale", heart=True)),
    (6, "text", dict(lines=["WELCHER", "SKANDAL", "ALS NÄCHSTES?"], sub="schreib's in die Kommentare", size=135)),
]

STARTS = []
_t = 0.0
for b, _, _ in SLIDES:
    STARTS.append(_t)
    _t += b * BEAT
TOTAL = _t
NFR = int(round(TOTAL * FPS))


def ease_out(k):
    k = min(max(k, 0.0), 1.0)
    return 1 - (1 - k) ** 3


def slide_at(T):
    for i in range(len(SLIDES) - 1, -1, -1):
        if T >= STARTS[i] - 1e-6:
            return i
    return 0


_PH = {}


def photo(work, name, box, focus):
    key = (name, box, focus)
    if key not in _PH:
        p = os.path.join(work, "img", name)
        if not os.path.exists(p):
            p = os.path.join(work, "img", HQ)
        _PH[key] = K.duotone(p, box, focus)
    return _PH[key]


def heart_layer(cx, cy, s):
    from PIL import ImageDraw
    lay = Image.new("RGBA", (K.W, K.H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    pts = []
    for i in range(80):
        t = i / 80 * 2 * math.pi
        x = 16 * math.sin(t) ** 3
        y = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))
        pts.append((cx + x * s, cy + y * s))
    d.polygon(pts, fill=K.INK + (255,))
    return lay


def scale_layer(lay, sc, cx=K.W / 2, cy=K.H / 2, dx=0.0):
    if abs(sc - 1) < 1e-3 and abs(dx) < 0.5:
        return lay
    a = 1 / sc
    return lay.transform((K.W, K.H), Image.AFFINE, (a, 0, cx - a * cx - dx * a, 0, a, cy - a * cy), Image.BICUBIC)


def frame(work, T):
    i = slide_at(T)
    beats, kind, D = SLIDES[i]
    t0 = STARTS[i]
    dur = beats * BEAT
    lt = T - t0
    k = lt / dur
    bp = (T / BEAT) % 1.0
    pulse = 0.55 + 0.45 * math.exp(-bp * 5)
    seed = int(T * FPS)
    punch = 1.0 + 0.16 * (1 - ease_out(lt / 0.22))  # Reinzoomen beim Schnitt
    drift = 1.0 + 0.035 * k
    jit = 0.0
    if lt < 0.12:
        jit = 1.0
    elif bp < 0.08 and (int(T / BEAT) % 4 == 2):
        jit = 0.6
    stripes = D.get("stripes", ["diag", "vert", "horiz"][i % 3])
    layers = []
    if kind == "dark":
        img = K.base(T, pulse=pulse, stripes=None, dark=True)
        t = K.text_layer(D["lines"], 150, 540, 930, italic=True, jitter=jit)
        layers.append(scale_layer(t, punch * drift))
        vign = 0.3
    else:
        img = K.base(T, pulse=pulse, stripes=stripes)
        vign = 0.55
        if kind == "photo":
            box = (1080, 1000)
            ph = photo(work, D["img"], box, D.get("focus", (0.5, 0.4)))
            zz = 1.0 + 0.07 * k
            pim = Image.fromarray(np.clip(ph, 0, 255).astype(np.uint8)).resize(
                (int(box[0] * zz), int(box[1] * zz)), Image.BILINEAR)
            ox = int((pim.width - box[0]) / 2); oy = int((pim.height - box[1]) / 2)
            ph = np.asarray(pim.crop((ox, oy, ox + box[0], oy + box[1])), np.float32)
            K.place_photo(img, ph, 0, 230 - int(60 * (1 - ease_out(lt / 0.3))), fade="bottom")
            lines = D["lines"]
            ml = max(len(s) for s in lines)
            size = 170 if ml <= 9 else 140
            cy = 1330 + (len(lines) - 1) * size * 0.3
            t = K.text_layer(lines, size, 540, cy, sub=D.get("sub"), sub_size=SUB, jitter=jit)
            layers.append(scale_layer(t, punch * drift, cy=cy))
        elif kind == "num":
            kk = ease_out(min(lt / (dur * 0.7), 1.0))
            v = D["val"] * kk
            txt = D["fmt"].format(v).replace(".", ",") if D.get("dec") else D["fmt"].format(v)
            size = 400 if len(txt) <= 4 else 300
            g = K.text_layer([txt], size, 540 - 120 * k, 860, ghost=0.0)
            ghost = K.text_layer([txt], size * 2.1, 540 + 200 * (k - 0.5), 900)
            ga = np.asarray(ghost).copy(); ga[..., 3] = (ga[..., 3] * 0.12).astype(np.uint8)
            layers.append(Image.fromarray(ga))
            t = K.text_layer([txt], size, 540, 820, jitter=jit)
            layers.append(scale_layer(t, punch * drift, cy=820))
            t2 = K.text_layer([D["unit"]], 120, 540, 1150, sub=D.get("sub"), sub_size=SUB)
            layers.append(scale_layer(t2, drift, cy=1150))
        else:
            lines = D["lines"]
            size = D.get("size") or (190 if max(len(s) for s in lines) <= 8 else 150 if max(len(s) for s in lines) <= 11 else 120)
            if D.get("ghost"):
                gl = K.text_layer([lines[0]], size * 2.4, 540 + 260 * (0.5 - k), 930)
                ga = np.asarray(gl).copy(); ga[..., 3] = (ga[..., 3] * 0.13).astype(np.uint8)
                layers.append(Image.fromarray(ga))
            cy = 960
            if D.get("heart"):
                hs = 7.5 * (1 + 0.12 * math.exp(-bp * 6))
                layers.append(heart_layer(540, 700, hs))
                cy = 960
            t = K.text_layer(lines, size, 540, cy, sub=D.get("sub"), sub_size=SUB, jitter=jit)
            layers.append(scale_layer(t, punch * drift, cy=cy))
    out = K.finish(img, layers, seed=seed, vign=vign)
    # kurzer Blitz am Schnitt
    if lt < 2 / FPS and i > 0:
        a = np.asarray(out, np.float32)
        a = a * 0.6 + np.array([255, 70, 60], np.float32) * 0.4
        out = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    return out


# ---------------- Audio: eigener dunkler Beat ----------------
SR = 44100


def audio(work):
    n = int(TOTAL * SR) + SR
    L = np.zeros(n, np.float32)
    rng = np.random.default_rng(7)

    def add(sig, t, g=1.0):
        s = int(t * SR)
        e = min(n, s + len(sig))
        if s < n:
            L[s:e] += sig[:e - s] * g

    tt = np.arange(int(0.5 * SR)) / SR
    kick = np.sin(2 * np.pi * (45 * tt + 90 * (1 - np.exp(-tt * 28)) / 28)) * np.exp(-tt * 7)
    kick += 0.3 * np.sin(2 * np.pi * 160 * tt) * np.exp(-tt * 60)
    tn = np.arange(int(0.25 * SR)) / SR
    noise = rng.normal(0, 1, len(tn)).astype(np.float32)
    clap = noise * np.exp(-tn * 22)
    clap = np.convolve(clap, np.ones(6) / 6, mode="same")
    hat = rng.normal(0, 1, int(0.05 * SR)).astype(np.float32)
    hat = np.diff(hat, prepend=0) * np.exp(-np.arange(len(hat)) / SR * 90)
    tb = np.arange(int(2.0 * SR)) / SR
    boom = (np.sin(2 * np.pi * (38 * tb + 30 * (1 - np.exp(-tb * 6)) / 6)) * np.exp(-tb * 1.6)
            + 0.25 * rng.normal(0, 1, len(tb)) * np.exp(-tb * 9)).astype(np.float32)

    nb = int(TOTAL / BEAT)
    dark_starts = [STARTS[i] for i, s in enumerate(SLIDES) if s[1] == "dark"]
    for b in range(nb):
        t = b * BEAT
        quiet = any(ds <= t < ds + 0.5 for ds in dark_starts)
        add(kick, t, 0.9 if not quiet else 0.0)
        if b % 2 == 1:
            add(clap, t, 0.33)
        for h in range(2):
            add(hat, t + h * BEAT / 2, 0.10 if h else 0.06)
        if b % 4 == 3:
            add(hat, t + BEAT * 0.75, 0.08)
    # Sub-Bass: a-Moll Muster, 2 Takte
    notes = [55.0, 55.0, 65.41, 49.0]
    for bar in range(int(TOTAL / (4 * BEAT)) + 1):
        f = notes[bar % 4]
        t0 = bar * 4 * BEAT
        tl = np.arange(int(4 * BEAT * SR)) / SR
        env = np.minimum(1, tl * 30) * np.minimum(1, (4 * BEAT - tl) * 20)
        sig = (np.sin(2 * np.pi * f * tl) + 0.25 * np.sin(2 * np.pi * 2 * f * tl)) * env
        add(sig.astype(np.float32), t0, 0.22)
    # Pad
    tp = np.arange(n) / SR
    pad = sum(np.sin(2 * np.pi * f * tp + p) for f, p in ((110, 0), (130.81, 1.3), (164.81, 2.1), (220.5, .4)))
    pad *= 0.018 * (0.6 + 0.4 * np.sin(2 * np.pi * tp / (8 * BEAT)))
    L += pad.astype(np.float32)
    # Impacts
    for ds in dark_starts:
        add(boom, ds, 0.9)
        rise = np.arange(int(1.0 * SR)) / SR
        rs = rng.normal(0, 1, len(rise)).astype(np.float32) * (rise / 1.0) ** 3
        add(np.convolve(rs, np.ones(12) / 12, mode="same"), ds - 1.0, 0.12)
    for i in (0, 1):
        add(boom, STARTS[i], 0.7)
    # Ende ausblenden
    fo = int(1.2 * SR)
    end = int(TOTAL * SR)
    L[end - fo:end] *= np.linspace(1, 0, fo)
    L[end:] = 0
    L = L[:end]
    L = np.tanh(L * 1.4) / np.tanh(1.4)
    pcm = (np.stack([L, L], 1) * 0.9 * 32767).astype(np.int16)
    with wave.open(os.path.join(work, "beat.wav"), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def render(work, out, idxs):
    for fi in idxs:
        p = os.path.join(out, "f%05d.png" % fi)
        if os.path.exists(p):
            continue
        im = frame(work, fi / FPS)
        im.save(p + ".tmp.png", compress_level=1)
        os.replace(p + ".tmp.png", p)


def main():
    work = sys.argv[1]
    if "--audio" in sys.argv:
        audio(work); print("beat.wav", TOTAL); return
    out = sys.argv[sys.argv.index("--frames-dir") + 1]
    os.makedirs(out, exist_ok=True)
    jobs = int(sys.argv[sys.argv.index("--jobs") + 1]) if "--jobs" in sys.argv else 3
    if "--only" in sys.argv:
        idxs = [int(round(float(x) * FPS)) for x in sys.argv[sys.argv.index("--only") + 1].split(",")]
    else:
        idxs = list(range(NFR))
    from multiprocessing import Pool
    chunks = [idxs[j::jobs] for j in range(jobs)]
    with Pool(jobs) as pool:
        pool.starmap(render, [(work, out, c) for c in chunks])
    print(len(idxs), "Frames", TOTAL)


if __name__ == "__main__":
    main()
