"""„STOPP DAS VIDEO!“ – Wer ist dein Gegner 2027? (Parodie, 2D-Figuren, ohne Stimme)

Pause-Format: Karten wechseln schnell, jede Karte ist für sich lesbar, wer anhält, hat seinen Gegner.
Ton: Musik + Ticks (ein Trend-Sound kann in TikTok darübergelegt werden).
    python compose2d.py <work> <frames> [--frames t1,t2] [--jobs N]
    python compose2d.py <work> --audio
"""
import importlib.util
import math
import os
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(ROOT, "charles_oliveira"))
_s = importlib.util.spec_from_file_location("it2d", os.path.join(ROOT, "ilia_topuria", "compose2d.py"))
T2 = importlib.util.module_from_spec(_s)
sys.modules["it2d"] = T2
_s.loader.exec_module(T2)
import insassen as INS  # noqa: E402

IT, H = T2.IT, T2.H
W, HH = 1080, 1920
lerp, seg, clamp, ease_out = T2.lerp, T2.seg, T2.clamp, T2.ease_out
put, finish, cache, fnt, camera, shake = T2.put, T2.finish, T2.cache, T2.fnt, T2.camera, T2.shake
GUARD, VICTORY, WAVE, HOLD = T2.GUARD, T2.VICTORY, T2.WAVE, T2.HOLD
stamp, paste_c = IT.stamp, IT.paste_c
RED, YEL, GRN, DARK = IT.RED, IT.YEL, IT.GRN, (30, 30, 36)

T_CARDS, T_OUT, TOTAL = 2.4, 13.2, 16.0
CARD = 0.30          # Sekunden pro Karte (9 Frames bei 30 fps)

sp = T2.sp
OMA = dict(skin=H.SKIN["pale"], female=True, hair="long", hair_col=(200, 200, 204), beard=None, outfit="dress",
           cloth=(150, 70, 120), shoes=(60, 40, 40), eye_col=(90, 110, 140), build=0.9, height=0.9, face_w=0.92,
           jaw=0.85, brow_col=(170, 170, 174))
OPTS = [  # (Specname, Spec, Name, Ergebnis, Farbe Ergebnis, Hintergrund)
    ("khab", sp(H.KHABIB, outfit="hoodie", cloth=(34, 34, 40), pants=(30, 30, 36), shoes=(30, 30, 34)),
     "KHABIB", "ER RINGT DICH BIS 2028", RED, (40, 90, 70)),
    ("conor", sp(H.CONOR, outfit="casual", cloth=(40, 60, 110), pants=(36, 50, 90), shoes=(70, 40, 30)),
     "CONOR", "ER REDET DICH K.O.", GRN, (30, 120, 70)),
    ("ngan", INS.NGANNOU, "NGANNOU", "EIN SCHLAG. GUTE NACHT.", RED, (150, 50, 40)),
    ("jones", INS.JONES, "JON JONES", "DU HÄLTST 8 SEKUNDEN", DARK, (60, 60, 90)),
    ("topu", sp(H.TOPURIA, outfit="tee", cloth=(170, 20, 30), pants=(30, 30, 36), shoes=(240, 240, 240),
                chain=True), "TOPURIA", "ER SAGT DIR DIE RUNDE VORHER", RED, (170, 120, 30)),
    ("pere", INS.PEREIRA, "PEREIRA", "LINKE HAND. FILM AUS.", GRN, (20, 130, 140)),
    ("makh", INS.MAKHACHEV, "MAKHACHEV", "DU SIEHST NUR NOCH DIE DECKE", DARK, (90, 90, 100)),
    ("oliv", INS.OLIVEIRA, "OLIVEIRA", "DU KLOPFST NACH 30 SEK. AB", RED, (30, 60, 140)),
    ("oma", OMA, "DEINE OMA", "SIE GEWINNT TROTZDEM", GRN, (180, 70, 130)),
]
for i, (k, s, *_rest) in enumerate(OPTS):
    T2.SPECS[k] = s
    T2.SEEDS[k] = 100 + i


def order():
    rng = np.random.default_rng(2027)
    seq, last = [], None
    while len(seq) < int((T_OUT - T_CARDS) / CARD) + 1:
        p = list(rng.permutation(len(OPTS)))
        if p[0] == last:
            p = p[1:] + p[:1]
        seq += p
        last = seq[-1]
    return seq


SEQ = order()


def burst(col):
    def mk():
        im = Image.new("RGBA", (W, HH), tuple(int(c * 0.55) for c in col) + (255,))
        d = ImageDraw.Draw(im)
        cx, cy = 540, 1050
        for j in range(24):
            a0, a1 = j * 15, j * 15 + 7.5
            pts = [(cx, cy)] + [(cx + math.cos(math.radians(a)) * 2400, cy + math.sin(math.radians(a)) * 2400)
                                for a in (a0, a1)]
            d.polygon(pts, fill=tuple(int(c * 0.72) for c in col) + (255,))
        g = Image.new("L", (W, HH), 0)
        ImageDraw.Draw(g).ellipse([cx - 520, cy - 520, cx + 520, cy + 520], fill=110)
        from PIL import ImageFilter
        im.paste(Image.new("RGBA", (W, HH), (255, 255, 255, 255)), (0, 0), g.filter(ImageFilter.GaussianBlur(160)))
        d = ImageDraw.Draw(im)
        d.ellipse([540 - 330, 1600, 540 + 330, 1690], fill=(0, 0, 0, 90))
        return im
    return cache(("burst", col), mk)


def text_c(img, txt, y, size, fill, stroke=10, sc=(10, 10, 14)):
    d = ImageDraw.Draw(img)
    f = fnt(size)
    while d.textlength(txt, font=f) > 1000 and size > 40:
        size -= 6
        f = fnt(size)
    d.text((540 - d.textlength(txt, font=f) / 2, y), txt, font=f, fill=fill, stroke_width=stroke, stroke_fill=sc)


def top_bar(img, T):
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([90, 70, 990, 230], radius=36, fill=(12, 12, 16), outline=YEL, width=8)
    text_c(img, "DEIN GEGNER 2027:", 92, 96, YEL, stroke=0)


def card(img, T, idx):
    k, s, name, res, rc, bg = OPTS[idx]
    img.alpha_composite(burst(bg))
    top_bar(img, T)
    text_c(img, name, 250, 190, (255, 255, 255), stroke=14)
    put(img, k, 540, 1660, 1120 * s.get("height", 1.0), "smirk" if k != "oma" else "happy",
        VICTORY if k in ("conor", "oma", "topu") else GUARD, shadow=False)
    stamp_res = IT.DM.stamp_img(res, (255, 255, 255) if rc != DARK else YEL, rc, 960, 96, -3)
    paste_c(img, stamp_res, 540, 1520)


def sc_hook(T):
    img = burst((60, 60, 80)).copy()
    k = ease_out(seg(T, 0, 0.25), 2)
    # Silhouetten im Hintergrund
    for j, (key, x) in enumerate((("ngan", 230), ("khab", 850), ("oliv", 540))):
        put(img, key, x, 1700 - (j == 2) * 60, 900 if j < 2 else 1000, "angry", GUARD, shadow=False)
    img.alpha_composite(Image.new("RGBA", (W, HH), (8, 8, 12, 150)))
    stamp(img, T, 0.0, T_CARDS, "STOPP DAS VIDEO!", cy=520, fill=(255, 255, 255), bg=RED, w=1000, size=150, rot=-4)
    stamp(img, T, 0.5, T_CARDS, "WER IST DEIN GEGNER 2027?", cy=780, fill=YEL, bg=DARK, w=980, size=96, rot=3)
    stamp(img, T, 1.2, T_CARDS, "KOMMENTIER, WEN DU HAST", cy=1420, fill=(255, 255, 255), bg=DARK, w=900, size=84,
          rot=-2)
    n = 3 - int(clamp((T - 0.9) / 0.5, 0, 2.99))
    if T >= 0.9:
        kk = ease_out(seg(T, 0.9 + (3 - n) * 0.5, 0.9 + (3 - n) * 0.5 + 0.2), 2)
        text_c(img, str(n), 940, int(lerp(420, 300, kk)), YEL, stroke=16)
    dx, dy = shake(T, [0.0, 0.5, 1.2], 26, 0.25)
    return finish(camera(img, lerp(1.1, 1.0, k), 540, 960, dx, dy), T, vig=0.5)


def sc_cards(T):
    i = int((T - T_CARDS) / CARD)
    img = Image.new("RGBA", (W, HH), (0, 0, 0, 255))
    card(img, T, SEQ[i])
    # kleiner Hinweis unten
    if int(T * 4) % 2 == 0:
        text_c(img, "JETZT TIPPEN = STOPP", 1700, 64, (255, 255, 255), stroke=8)
    return finish(img, T, vig=0.4)


def sc_out(T):
    img = burst((60, 60, 80)).copy()
    for j, (key, x) in enumerate((("conor", 200), ("jones", 880), ("oma", 540))):
        put(img, key, x, 1700, 900 if j < 2 else 820, "happy", VICTORY if j == 2 else GUARD, shadow=False)
    img.alpha_composite(Image.new("RGBA", (W, HH), (8, 8, 12, 120)))
    stamp(img, T, T_OUT, TOTAL + 1, "WEN HAST DU?", cy=480, fill=YEL, bg=RED, w=900, size=160, rot=-4)
    stamp(img, T, T_OUT + 0.5, TOTAL + 1, "SCHREIB'S IN DIE KOMMENTARE", cy=720, fill=(255, 255, 255), bg=DARK,
          w=980, size=84, rot=3)
    stamp(img, T, T_OUT + 1.2, TOTAL + 1, "OMA = NOCHMAL VERSUCHEN", cy=1420, fill=(255, 255, 255), bg=GRN, w=900,
          size=84, rot=-3)
    dx, dy = shake(T, [T_OUT, T_OUT + 0.5, T_OUT + 1.2], 22, 0.25)
    return finish(camera(img, 1.0, 540, 960, dx, dy), T, vig=0.5)


SHOTS = [(0.0, "hook"), (T_CARDS, "cards"), (T_OUT, "out")]
SCENES = {"hook": sc_hook, "cards": sc_cards, "out": sc_out}


def audio(work):
    sys.path.insert(0, os.path.join(ROOT, "boxer_roulette"))
    import audio as A
    SR = A.SR
    n = int(TOTAL * SR)
    sfx = np.zeros(n)

    def add(sig, t, g=1.0):
        i = int(t * SR)
        m = min(len(sig), n - i)
        if m > 0:
            sfx[i:i + m] += sig[:m] * g

    add(A.boom(40, 1.4), 0.0, 0.9)
    add(A.stamp_hit(), 0.0, 0.8)
    add(A.stamp_hit(), 0.5, 0.7)
    add(A.stamp_hit(), 1.2, 0.7)
    for j in range(3):
        add(A.tick(), 0.9 + j * 0.5, 0.9)
    t = T_CARDS
    while t < T_OUT:
        add(A.tick(), t, 0.6)
        t += CARD
    add(A.boom(40, 1.4), T_OUT, 0.8)
    for t in (T_OUT, T_OUT + 0.5, T_OUT + 1.2):
        add(A.stamp_hit(), t, 0.7)
    mus = A.music(TOTAL)
    xx = np.arange(n) / SR
    g = 0.55 * np.minimum(1, (TOTAL - xx) / 0.8)
    out = np.tanh((sfx * 0.85 + mus * g) * 1.0) * 0.85
    data = (np.stack([out, out], 1) * 32767).astype(np.int16)
    with wave.open(os.path.join(work, "music_sfx.wav"), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())
    print("music_sfx.wav")


IT.TOTAL = TOTAL
IT.SHOTS = SHOTS
IT.SCENES = SCENES
IT.overlays = lambda img, T: None
IT.load_words = lambda: []
IT.audio = audio

if __name__ == "__main__":
    IT.main()
