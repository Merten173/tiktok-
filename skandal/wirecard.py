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
SUB = 54
BPM = 120
BEAT = 60.0 / BPM
PULSE_P = 1.2     # Sekunden pro Puls (Hintergrund + Text)
PULSE_A = 0.45    # Stärke des Pulses
BEAT_ZOOM = 0.0   # zusätzliches Mitpumpen des Bildes pro Puls

# (Beats, Art, Daten)
#  art: text | num | photo | dark
HQ = "Wirecard_aschheim_2019.jpg"
BR = os.environ.get("SK_BRAUN", "braun.jpg")
MA = os.environ.get("SK_MARSALEK", "marsalek.jpg")

SLIDES = [
    (0.0, "photo", dict(img=HQ, lines=["DER GRÖSSTE", "SKANDAL"], sub="der deutschen Wirtschaft", focus=(0.35, 0.5))),
    (3.1, "num", dict(val=1.9, fmt="{:.1f}", unit="MILLIARDEN", sub="Euro", dec=True)),
    (5.7, "dark", dict(lines=["EINFACH", "WEG."])),
    (7.6, "photo", dict(img=HQ, lines=["WIRECARD"], sub="Zahlungsdienstleister aus Aschheim", focus=(0.5, 0.5))),
    (12.4, "text", dict(lines=["SEPTEMBER", "2018"], sub="")),
    (14.6, "art", dict(art="dax", lines=["DAX"], sub="Wirecard steigt auf")),
    (16.9, "art", dict(art="dax", akw=dict(out=True), lines=["RAUS:", "COMMERZBANK"], sub="")),
    (18.9, "art", dict(art="chart", akw=dict(upto=2018.68, mark=(2018.68, "191 €")), lines=["191 €"],
                       sub="pro Aktie")),
    (22.0, "num", dict(val=24, fmt="{:.0f}", unit="MILLIARDEN", sub="Euro Börsenwert")),
    (25.1, "art", dict(art="paper", lines=["FINANCIAL", "TIMES"], sub="berichtet über Unstimmigkeiten")),
    (28.2, "text", dict(lines=["DIE", "AUFSICHT?"], sub="ermittelt gegen die Journalisten")),
    (32.2, "text", dict(lines=["VERBOT"], sub="von Wetten auf fallende Kurse – erstmals für eine einzelne Aktie",
                        ghost=True)),
    (38.1, "dark", dict(lines=["18. JUNI", "2020"])),
    (40.7, "art", dict(art="stamp", lines=["KEIN TESTAT"], sub="die Prüfer von EY")),
    (43.6, "art", dict(art="account", lines=["TREUHANDKONTEN"], sub="in Asien – gibt es wohl gar nicht")),
    (47.4, "art", dict(art="chart", akw=dict(upto=2020.465, mark=(2020.465, "-60 %"), crash=True),
                       lines=["-60 %"], sub="an einem einzigen Tag")),
    (52.3, "photo", dict(img=BR, lines=["DER CHEF"], sub="Markus Braun tritt zurück", focus=(0.5, 0.3))),
    (54.5, "art", dict(art="cuffs", lines=["FESTGENOMMEN"], sub="wenige Tage später")),
    (56.6, "art", dict(art="wanted", lines=["DIE NUMMER 2"], sub="Jan Marsalek")),
    (59.1, "dark", dict(lines=["VER-", "SCHWUNDEN"])),
    (60.1, "art", dict(art="route", akw=dict(legs=1), lines=["MINSK"], sub="per Privatjet – laut Medienberichten")),
    (63.2, "text", dict(lines=["BIS HEUTE"], sub="international gesucht")),
    (65.8, "art", dict(art="route", akw=dict(legs=2), lines=["MOSKAU?"], sub="vermutlich")),
    (67.7, "text", dict(lines=["RUSSISCHER", "SPION?"], sub="so sehen es britische Behörden")),
    (71.2, "dark", dict(lines=["25. JUNI", "2020"])),
    (74.0, "art", dict(art="chart", akw=dict(upto=2020.48, mark=(2020.48, "PLEITE"), crash=True),
                       lines=["INSOLVENZ"], sub="als erster DAX-Konzern überhaupt")),
    (79.0, "num", dict(val=3.5, fmt="{:.1f}", unit="MILLIARDEN", sub="Euro Schulden", dec=True)),
    (82.1, "text", dict(lines=["DER", "PROZESS"], sub="läuft seit Dezember 2022")),
    (85.2, "art", dict(art="bars", lines=["13 JAHRE HAFT"], sub="fordert die Staatsanwaltschaft")),
    (89.1, "photo", dict(img=BR, lines=["BRAUN"], sub="bestreitet alle Vorwürfe", focus=(0.5, 0.3))),
    (91.5, "art", dict(art="gavel", lines=["DAS URTEIL"], sub="wird im Januar erwartet")),
    (93.9, "photo", dict(img=HQ, lines=["TÄTER ODER", "SÜNDENBOCK?"], sub="was denkst du?", focus=(0.2, 0.5))),
    (96.9, "text", dict(lines=["FOLG MIR"], sub="für mehr Skandale", heart=True)),
    (98.9, "text", dict(lines=["WELCHER", "SKANDAL", "ALS NÄCHSTES?"], sub="schreib's in die Kommentare", size=135)),
]
TOTAL = 103.2
STARTS = [s[0] for s in SLIDES]
DURS = [(STARTS[i + 1] if i + 1 < len(STARTS) else TOTAL) - STARTS[i] for i in range(len(STARTS))]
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
    _, kind, D = SLIDES[i]
    t0 = STARTS[i]
    dur = DURS[i]
    lt = T - t0
    k = lt / dur
    bp = (T / PULSE_P) % 1.0 if PULSE_P < 1.0 else (lt / PULSE_P) % 1.0
    pulse = (1 - PULSE_A) + PULSE_A * math.exp(-bp * 5)
    bz = 1.0 + BEAT_ZOOM * math.exp(-bp * 7)
    seed = int(T * FPS)
    punch = 1.0 + 0.16 * (1 - ease_out(lt / 0.22))  # Reinzoomen beim Schnitt
    drift = (1.0 + 0.035 * k) * bz
    jit = 0.0
    if lt < 0.12:
        jit = 1.0
    elif False:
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
            zz = (1.0 + 0.07 * k) * bz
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
        elif kind == "art":
            import motifs as M
            art = M.draw(D["art"], lt, **D.get("akw", {}))
            layers.append(scale_layer(art, 1.0 + 0.06 * (1 - ease_out(lt / 0.3)) + 0.02 * k, cy=660))
            lines = D["lines"]
            ml = max(len(s) for s in lines)
            size = 170 if ml <= 9 else 140 if ml <= 12 else 118
            cy = 1330 + (len(lines) - 1) * size * 0.3
            t = K.text_layer(lines, size, 540, cy, sub=D.get("sub"), sub_size=SUB, jitter=jit)
            layers.append(scale_layer(t, punch * drift, cy=cy))
        elif kind == "num":
            kk = ease_out(min(lt / min(1.3, dur * 0.7), 1.0))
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
    out = K.finish(img, layers, seed=i, vign=vign)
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

    # keine Musik: nur dezente Effekte an den Schnitten (Stimme kommt im Build dazu)
    dark_starts = [STARTS[i] for i, s in enumerate(SLIDES) if s[1] == "dark"]
    tw = np.arange(int(0.35 * SR)) / SR
    wn = rng.normal(0, 1, len(tw)).astype(np.float32)
    wn = np.convolve(wn, np.ones(18) / 18, mode="same")
    whoosh = wn * np.sin(np.pi * tw / tw[-1]) ** 2
    for i, st in enumerate(STARTS):
        if i == 0 or st in dark_starts:
            continue
        add(whoosh, st - 0.12, 0.35)
        add(hat, st, 0.12)
    for i, (st, kind, _) in enumerate(SLIDES):
        if kind == "num":
            add(kick, st, 0.5)
    for ds in dark_starts:
        add(boom, ds, 0.8)
        rise = np.arange(int(1.0 * SR)) / SR
        rs = rng.normal(0, 1, len(rise)).astype(np.float32) * (rise / 1.0) ** 3
        add(np.convolve(rs, np.ones(12) / 12, mode="same"), ds - 1.0, 0.1)
    add(boom, 0.0, 0.6)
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
