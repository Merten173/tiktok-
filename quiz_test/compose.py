"""„Dieser Test ist fies – schaffst du alle 10 Level?“ – eigenständiges Quiz-Video (ohne Stimme, ~80 s).

Mitmach-Format: Zuschauer zählen ihre Punkte und schreiben sie in die Kommentare.
    python compose.py <work> <frames> [--frames t1,t2] [--jobs N]
    python compose.py <work> --audio
<work>/fonts muss Anton.ttf und Mont800.ttf enthalten.
"""
import math
import os
import sys
import wave
from multiprocessing import Pool

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1080, 1920, 30
WORK = None
YEL, RED, GRN, WHITE, INK = (255, 214, 50), (235, 50, 70), (40, 200, 110), (255, 255, 255), (18, 18, 26)


def clamp(x, a, b):
    return max(a, min(b, x))


def seg(t, a, b):
    return clamp((t - a) / (b - a), 0.0, 1.0)


def ease_out(x, p=3):
    return 1 - (1 - x) ** p


def lerp(a, b, k):
    return a + (b - a) * k


_F = {}


def fnt(size, kind="Anton"):
    key = (size, kind)
    if key not in _F:
        _F[key] = ImageFont.truetype(os.path.join(WORK, "fonts", kind + ".ttf"), size)
    return _F[key]


# ------------------------------------------------------------------ Level
# kind: grid (Zeichen suchen), color (Farbfeld), text (Frage + Antwort), seq (Zahlenfolge)
LEVELS = [
    dict(kind="grid", diff="LEICHT", q="FINDE DIE 6", base="9", odd="6", cols=7, rows=9, pos=(4, 6), t=5.0),
    dict(kind="text", diff="LEICHT", q="2 + 2 × 2 = ?", sub="", a="6", why="PUNKT VOR STRICH", t=5.0),
    dict(kind="text", diff="LEICHT", q="WIE VIELE MONATE HABEN 28 TAGE?", sub="", a="ALLE 12", why="JEDER MONAT HAT MINDESTENS 28",
         t=5.0),
    dict(kind="grid", diff="MITTEL", q="FINDE DAS N", base="M", odd="N", cols=8, rows=11, pos=(1, 8), t=5.0),
    dict(kind="text", diff="MITTEL", q="DU ÜBERHOLST BEIM RENNEN DEN ZWEITEN.", sub="AUF WELCHEM PLATZ BIST DU?",
         a="PLATZ 2", why="NICHT PLATZ 1!", t=5.0),
    dict(kind="color", diff="MITTEL", q="WELCHES FELD IST ANDERS?", n=5, col=(70, 140, 230), d=30, pos=(3, 1), t=5.0),
    dict(kind="text", diff="SCHWER", q="SCHLÄGER + BALL KOSTEN 1,10 €.", sub="DER SCHLÄGER KOSTET 1 € MEHR ALS DER BALL. "
         "WAS KOSTET DER BALL?", a="5 CENT", why="NICHT 10 CENT! 1,05 € + 0,05 €", t=6.0),
    dict(kind="seq", diff="SCHWER", q="RECHNE IM KOPF MIT!", nums=["1000", "+ 40", "+ 1000", "+ 30", "+ 1000", "+ 20",
                                                                "+ 1000", "+ 10"], a="4100", why="NICHT 5000!", t=4.0),
    dict(kind="text", diff="GENIE", q="5 MASCHINEN BRAUCHEN 5 MINUTEN FÜR 5 TEILE.",
         sub="WIE LANGE BRAUCHEN 100 MASCHINEN FÜR 100 TEILE?", a="5 MINUTEN", why="JEDE MASCHINE: 5 MIN PRO TEIL", t=6.0),
    dict(kind="color", diff="GENIE", q="LETZTES LEVEL: WELCHES FELD?", n=7, col=(236, 96, 150), d=13, pos=(5, 4), t=6.0),
]
DIFF_COL = {"LEICHT": GRN, "MITTEL": YEL, "SCHWER": (255, 140, 40), "GENIE": RED}
BG = [(30, 90, 200), (120, 50, 200), (200, 60, 120), (20, 140, 140), (230, 110, 30), (40, 60, 160), (170, 30, 60),
      (30, 120, 70), (90, 30, 140), (20, 20, 30)]

T_INTRO, INTRO_TITLE, ANSWER, SEQ_STEP = 3.2, 0.7, 2.0, 0.75
TIMES = []
t = T_INTRO
for L in LEVELS:
    t0 = t
    tq = t0 + INTRO_TITLE + (len(L["nums"]) * SEQ_STEP if L["kind"] == "seq" else 0)
    TIMES.append((t0, tq, tq + L["t"]))
    t = tq + L["t"] + ANSWER
T_OUT = t
TOTAL = T_OUT + 6.0


# ------------------------------------------------------------------ Bausteine
_BG = {}


def bg(i):
    if i not in _BG:
        c = BG[i % len(BG)]
        im = Image.new("RGB", (W, H), c)
        d = ImageDraw.Draw(im)
        for y in range(0, H, 6):
            k = y / H
            d.rectangle([0, y, W, y + 6], fill=tuple(int(v * lerp(1.15, 0.55, k)) for v in c))
        # Muster: diagonale Streifen
        ov = Image.new("L", (W, H), 0)
        od = ImageDraw.Draw(ov)
        for x in range(-H, W, 90):
            od.polygon([(x, 0), (x + 40, 0), (x + 40 + H, H), (x + H, H)], fill=18)
        im.paste(Image.new("RGB", (W, H), (255, 255, 255)), (0, 0), ov)
        _BG[i] = im
    return _BG[i].copy()


def text_c(d, txt, y, size, fill, kind="Anton", stroke=0, sc=INK, cx=540, maxw=960):
    f = fnt(size, kind)
    while d.textlength(txt, font=f) > maxw and size > 30:
        y += 3
        size -= 6
        f = fnt(size, kind)
    d.text((cx - d.textlength(txt, font=f) / 2, y), txt, font=f, fill=fill, stroke_width=stroke, stroke_fill=sc)


def wrap(d, txt, size, kind, maxw):
    f = fnt(size, kind)
    out, cur = [], ""
    for w in txt.split():
        tst = (cur + " " + w).strip()
        if d.textlength(tst, font=f) <= maxw:
            cur = tst
        else:
            out.append(cur)
            cur = w
    out.append(cur)
    return out


def header(img, i, T):
    d = ImageDraw.Draw(img)
    L = LEVELS[i]
    d.rounded_rectangle([60, 70, 520, 200], radius=40, fill=INK)
    text_c(d, f"LEVEL {i + 1}/10", 84, 84, WHITE, cx=290)
    dc = DIFF_COL[L["diff"]]
    d.rounded_rectangle([560, 70, 1020, 200], radius=40, fill=dc)
    text_c(d, L["diff"], 84, 84, INK, cx=790)
    for j in range(10):
        x = 540 + (j - 4.5) * 80
        col = WHITE if j < i else (dc if j == i else (255, 255, 255, 0))
        if j <= i:
            d.ellipse([x - 22, 236, x + 22, 280], fill=col, outline=INK, width=5)
        else:
            d.ellipse([x - 22, 236, x + 22, 280], outline=WHITE, width=5)


def timer(img, T, ts, te):
    d = ImageDraw.Draw(img)
    k = seg(T, ts, te)
    x0, x1, y = 100, 980, 1690
    d.rounded_rectangle([x0, y, x1, y + 56], radius=28, fill=(0, 0, 0))
    col = GRN if k < 0.5 else (YEL if k < 0.8 else RED)
    if k < 1:
        d.rounded_rectangle([x0 + 8, y + 8, x0 + 8 + (x1 - x0 - 16) * (1 - k), y + 48], radius=20, fill=col)
    left = max(0, math.ceil(te - T - 1e-6))
    if ts <= T < te:
        r = 70 + (8 if (te - T) % 1 > 0.85 else 0)
        d.ellipse([540 - r, 1560 - r, 540 + r, 1560 + r], fill=INK, outline=col, width=10)
        text_c(d, str(left), 1560 - r * 0.78, int(r * 1.35), WHITE)


def panel(img, y0, y1):
    d = ImageDraw.Draw(img)
    sh = Image.new("L", (W, H), 0)
    ImageDraw.Draw(sh).rounded_rectangle([70, y0 + 16, 1010, y1 + 16], radius=50, fill=110)
    img.paste((0, 0, 0), (0, 0), sh.filter(ImageFilter.GaussianBlur(14)))
    d.rounded_rectangle([60, y0, 1020, y1], radius=50, fill=WHITE, outline=INK, width=10)
    return d


def stamp(img, word, cy, fill, bg_, size=120, rot=-4, scale=1.0, w=900, sub=None):
    im = Image.new("RGBA", (w, 260 if not sub else 340), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([8, 8, w - 8, im.height - 8], radius=40, fill=bg_, outline=INK, width=12)
    f = fnt(size)
    while d.textlength(word, font=f) > w - 80:
        size -= 6
        f = fnt(size)
    d.text((w / 2 - d.textlength(word, font=f) / 2, (130 if not sub else 110) - size * 0.62), word, font=f, fill=fill)
    if sub:
        fs = fnt(58, "Mont800")
        while d.textlength(sub, font=fs) > w - 70:
            fs = fnt(fs.size - 4, "Mont800")
        d.text((w / 2 - d.textlength(sub, font=fs) / 2, 236), sub, font=fs, fill=fill)
    im = im.rotate(rot, expand=True, resample=Image.BICUBIC)
    if scale != 1.0:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.BILINEAR)
    img.paste(im, (int(540 - im.width / 2), int(cy - im.height / 2)), im)


def grid_geom(L):
    gx0, gx1, gy0, gy1 = 110, 970, 560, 1450
    cw, ch = (gx1 - gx0) / L["cols"], (gy1 - gy0) / L["rows"]
    return gx0, gy0, cw, ch


def draw_grid(img, L, reveal):
    d = panel(img, 520, 1490)
    gx0, gy0, cw, ch = grid_geom(L)
    size = int(min(cw, ch) * 0.9)
    f = fnt(size, "Mont800")
    for r in range(L["rows"]):
        for c in range(L["cols"]):
            s = L["odd"] if (c, r) == L["pos"] else L["base"]
            x, y = gx0 + (c + 0.5) * cw, gy0 + (r + 0.5) * ch
            d.text((x - d.textlength(s, font=f) / 2, y - size * 0.62), s, font=f, fill=INK)
    if reveal:
        c, r = L["pos"]
        x, y = gx0 + (c + 0.5) * cw, gy0 + (r + 0.5) * ch
        rr = max(cw, ch) * 0.62
        d.ellipse([x - rr, y - rr, x + rr, y + rr], outline=RED, width=12)


def draw_color(img, L, reveal):
    d = panel(img, 520, 1490)
    n = L["n"]
    gx0, gy0, s = 120, 580, 840 / n
    col = L["col"]
    oc = tuple(clamp(v + L["d"], 0, 255) for v in col)
    for r in range(n):
        for c in range(n):
            x, y = gx0 + c * s, gy0 + r * s
            d.rounded_rectangle([x + 8, y + 8, x + s - 8, y + s - 8], radius=18, fill=oc if (c, r) == L["pos"] else col)
    if reveal:
        c, r = L["pos"]
        x, y = gx0 + c * s, gy0 + r * s
        d.rounded_rectangle([x - 4, y - 4, x + s + 4, y + s + 4], radius=24, outline=RED, width=14)


def draw_text(img, L):
    d = ImageDraw.Draw(img)
    lines = wrap(d, L["q"], 104, "Anton", 860)
    sub = wrap(d, L["sub"], 66, "Mont800", 860) if L["sub"] else []
    hgt = len(lines) * 124 + (30 + len(sub) * 86 if sub else 0)
    y0 = 1000 - hgt / 2 - 70
    d = panel(img, y0, y0 + hgt + 140)
    y = y0 + 64
    for ln in lines:
        text_c(d, ln, y, 104, INK)
        y += 124
    if sub:
        y += 30
        for ln in sub:
            text_c(d, ln, y, 66, (60, 60, 80), kind="Mont800")
            y += 86


def frame(T):
    if T < T_INTRO:
        return intro(T)
    if T >= T_OUT:
        return outro(T)
    i = max(j for j, tt in enumerate(TIMES) if tt[0] <= T)
    L = LEVELS[i]
    t0, tq, te = TIMES[i]
    img = bg(i)
    header(img, i, T)
    d = ImageDraw.Draw(img)
    # Fragezeile oben
    if L["kind"] in ("grid", "color", "seq"):
        text_c(d, L["q"], 330, 118, WHITE, stroke=10)
    reveal = T >= te
    if L["kind"] == "grid":
        draw_grid(img, L, reveal)
    elif L["kind"] == "color":
        draw_color(img, L, reveal)
    elif L["kind"] == "text":
        draw_text(img, L)
    elif L["kind"] == "seq":
        ts = t0 + INTRO_TITLE
        dd = panel(img, 620, 1360)
        if T < tq:
            j = int((T - ts) / SEQ_STEP)
            if j >= 0:
                k = ease_out(seg(T, ts + j * SEQ_STEP, ts + j * SEQ_STEP + 0.15), 2)
                text_c(dd, L["nums"][j], 990 - 150 * lerp(1.3, 1.0, k), int(300 * lerp(1.3, 1.0, k)), INK)
        else:
            text_c(dd, "ERGEBNIS?", 860, 200, INK, maxw=840)
    # Level-Titel einblenden
    if T < t0 + INTRO_TITLE + 0.1 and L["kind"] != "seq":
        k = ease_out(seg(T, t0, t0 + 0.2), 2)
        a = 1 - seg(T, t0 + INTRO_TITLE - 0.1, t0 + INTRO_TITLE + 0.1)
        if a > 0:
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            stamp(ov, f"LEVEL {i + 1}", 960, WHITE, DIFF_COL[L["diff"]] if L["diff"] != "MITTEL" else (230, 150, 0),
                  size=220, scale=lerp(1.6, 1.0, k), w=760)
            ov.putalpha(ov.getchannel("A").point(lambda v: int(v * a)))
            img.paste(ov, (0, 0), ov)
    elif L["kind"] == "seq" and T < t0 + INTRO_TITLE:
        stamp(img, f"LEVEL {i + 1}", 960, WHITE, (255, 140, 40), size=220, w=760)
    if not reveal:
        timer(img, T, tq, te)
    else:
        k = ease_out(seg(T, te, te + 0.2), 2)
        cy = 1600 if L["kind"] in ("grid", "color") else 1560
        stamp(img, L.get("a", "GEFUNDEN!") if L["kind"] not in ("grid", "color") else "HIER!", cy, WHITE, GRN,
              size=130, rot=-3, scale=lerp(1.5, 1.0, k), sub=L.get("why"))
        if L["kind"] in ("text", "seq"):
            pass
    # Rehooks in den Antwortphasen
    REHOOK = {2: "AB JETZT WIRD'S SCHWERER", 4: "HALBZEIT – ZÄHL DEINE PUNKTE!", 5: "JETZT WIRD'S FIES",
              7: "NUR NOCH 2 LEVEL", 8: "LETZTES LEVEL – ALLES ODER NICHTS"}
    if i in REHOOK and T >= te + 0.5:
        d = ImageDraw.Draw(img)
        text_c(d, REHOOK[i], 1800, 64, YEL, stroke=8)
    return img


def intro(T):
    img = bg(9)
    d = ImageDraw.Draw(img)
    k1 = ease_out(seg(T, 0, 0.25), 2)
    stamp(img, "DIESER TEST IST FIES", 560, WHITE, RED, size=130, rot=-4, scale=lerp(1.6, 1.0, k1), w=980)
    if T >= 0.7:
        k2 = ease_out(seg(T, 0.7, 0.95), 2)
        stamp(img, "SCHAFFST DU ALLE 10?", 830, INK, YEL, size=120, rot=3, scale=lerp(1.6, 1.0, k2), w=940)
    if T >= 1.5:
        k3 = ease_out(seg(T, 1.5, 1.75), 2)
        stamp(img, "ZÄHL DEINE PUNKTE MIT", 1260, WHITE, INK, size=96, rot=-2, scale=lerp(1.6, 1.0, k3), w=900)
        for j in range(10):
            x = 540 + (j - 4.5) * 80
            if T > 1.8 + j * 0.1:
                d.ellipse([x - 22, 1440, x + 22, 1484], outline=WHITE, width=5)
    return img


def outro(T):
    img = bg(9)
    d = ImageDraw.Draw(img)
    k1 = ease_out(seg(T, T_OUT, T_OUT + 0.25), 2)
    stamp(img, "WIE VIELE HAST DU?", 430, INK, YEL, size=130, rot=-4, scale=lerp(1.6, 1.0, k1), w=980)
    rows = [("10/10", "GENIE", RED), ("7–9", "SEHR SCHLAU", (255, 140, 40)), ("4–6", "SOLIDE", YEL),
            ("0–3", "WEITER ÜBEN", GRN)]
    for j, (sc, lab, col) in enumerate(rows):
        tj = T_OUT + 0.6 + j * 0.3
        if T >= tj:
            k = ease_out(seg(T, tj, tj + 0.2), 2)
            y = 650 + j * 150
            x0 = int(lerp(-900, 110, k))
            d.rounded_rectangle([x0, y, x0 + 860, y + 120], radius=34, fill=WHITE, outline=INK, width=8)
            d.rounded_rectangle([x0, y, x0 + 260, y + 120], radius=34, fill=col, outline=INK, width=8)
            f = fnt(80)
            d.text((x0 + 130 - d.textlength(sc, font=f) / 2, y + 12), sc, font=f, fill=INK)
            f2 = fnt(74)
            d.text((x0 + 290, y + 16), lab, font=f2, fill=INK)
    if T >= T_OUT + 2.2:
        k = ease_out(seg(T, T_OUT + 2.2, T_OUT + 2.45), 2)
        stamp(img, "SCHREIB'S IN DIE KOMMENTARE", 1350, WHITE, RED, size=90, rot=3, scale=lerp(1.6, 1.0, k), w=980)
    if T >= T_OUT + 3.2:
        k = ease_out(seg(T, T_OUT + 3.2, T_OUT + 3.45), 2)
        stamp(img, "SCHICK'S DEM SCHLAUSTEN FREUND", 1600, INK, YEL, size=80, rot=-3, scale=lerp(1.6, 1.0, k), w=980)
    return img


# ------------------------------------------------------------------ Ton
SR = 44100


def env(n, d):
    return np.exp(-np.arange(n) / SR / d)


def tone(f, dur, d=0.3, a=0.3):
    n = int(dur * SR)
    t = np.arange(n) / SR
    return np.sin(2 * np.pi * f * t) * env(n, d) * a


def audio(work):
    n = int(TOTAL * SR)
    out = np.zeros(n)
    rng = np.random.default_rng(7)

    def add(sig, t, g=1.0):
        i = int(t * SR)
        m = min(len(sig), n - i)
        if m > 0 and i >= 0:
            out[i:i + m] += sig[:m] * g

    # Musik: fröhliches Bett, 118 bpm, C-G-Am-F
    beat = 60 / 118
    chords = [(261.6, 329.6, 392.0), (196.0, 246.9, 293.7), (220.0, 261.6, 329.6), (174.6, 220.0, 261.6)]
    k = 0
    tt = 0.0
    mus = np.zeros(n)

    def madd(sig, t, g):
        i = int(t * SR)
        m = min(len(sig), n - i)
        if m > 0:
            mus[i:i + m] += sig[:m] * g
    kick_n = int(0.25 * SR)
    kt = np.arange(kick_n) / SR
    kick = np.sin(2 * np.pi * (50 + 90 * np.exp(-kt * 30)) * kt) * env(kick_n, 0.09)
    hatn = int(0.05 * SR)
    hat = np.diff(rng.standard_normal(hatn + 1)) * env(hatn, 0.01) * 0.15
    clap_n = int(0.15 * SR)
    clap = rng.standard_normal(clap_n) * env(clap_n, 0.04) * 0.25
    while tt < TOTAL:
        bar = (k // 4) % 4
        pos = k % 4
        madd(kick, tt, 0.8)
        if pos in (1, 3):
            madd(clap, tt, 0.6)
        madd(hat, tt + beat / 2, 1.0)
        f = chords[bar][0] / 2
        madd(tone(f, beat * 0.9, 0.25, 0.35), tt, 1.0)
        for j, fc in enumerate(chords[bar]):
            madd(tone(fc * 2, beat * 0.45, 0.12, 0.08), tt + beat / 2, 1.0)
        tt += beat
        k += 1
    # Musik während des Timers etwas leiser, Spannung über Ticks
    g = np.full(n, 0.55)
    x = np.arange(n) / SR
    for t0, tq, te in TIMES:
        g = np.where((x >= tq) & (x < te), 0.32, g)
    g *= np.minimum(1, (TOTAL - x) / 1.0)
    out += mus * g
    # Effekte
    whoosh_n = int(0.3 * SR)
    whoosh = rng.standard_normal(whoosh_n) * np.sin(np.linspace(0, np.pi, whoosh_n)) * 0.12
    ding = tone(1318.5, 1.2, 0.4, 0.35) + tone(1975.5, 1.2, 0.3, 0.2)
    buzz_tick = tone(2400, 0.05, 0.01, 0.4)
    pop = tone(600, 0.15, 0.05, 0.5)
    for t in (0.0, 0.7, 1.5):
        add(pop, t)
        add(whoosh, t)
    for i, (t0, tq, te) in enumerate(TIMES):
        add(whoosh, t0, 1.0)
        add(pop, t0)
        L = LEVELS[i]
        if L["kind"] == "seq":
            for j in range(len(L["nums"])):
                add(pop, t0 + INTRO_TITLE + j * SEQ_STEP, 0.8)
        tk = tq
        while tk < te - 0.01:
            add(buzz_tick, tk, 0.7 if te - tk > 2 else 1.0)
            tk += 0.5
        add(ding, te, 1.0)
    add(whoosh, T_OUT)
    add(pop, T_OUT)
    for j in range(4):
        add(pop, T_OUT + 0.6 + j * 0.3, 0.7)
    add(pop, T_OUT + 2.2)
    add(pop, T_OUT + 3.2)
    out = np.tanh(out * 1.1) * 0.85
    data = (np.stack([out, out], 1) * 32767).astype(np.int16)
    with wave.open(os.path.join(work, "music_sfx.wav"), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())
    print("music_sfx.wav", round(TOTAL, 2), "s")


def _init(work):
    global WORK
    WORK = work


def _job(a):
    i, dst = a
    if os.path.exists(dst):
        return
    frame(i / FPS).convert("RGB").save(dst, compress_level=1)


def main():
    global WORK
    WORK = sys.argv[1]
    if "--audio" in sys.argv:
        audio(WORK)
        return
    dst = sys.argv[2]
    args = sys.argv[3:]
    jobs = int(args[args.index("--jobs") + 1]) if "--jobs" in args else 3
    if "--frames" in args:
        fl = [int(round(float(x) * FPS)) for x in args[args.index("--frames") + 1].split(",")]
    else:
        fl = list(range(int(TOTAL * FPS)))
    os.makedirs(dst, exist_ok=True)
    with Pool(jobs, initializer=_init, initargs=(WORK,)) as p:
        p.map(_job, [(i, os.path.join(dst, f"f{i:05d}.png")) for i in fl], chunksize=4)
    print(len(fl), "Frames,", round(TOTAL, 2), "s")


if __name__ == "__main__":
    main()
