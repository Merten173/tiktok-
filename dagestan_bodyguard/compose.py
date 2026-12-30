"""„Wer greift dich an? Wer verteidigt dich?“ – Islam greift an, Khabib verteidigt (Gym in Dagestan).

  python compose.py <work> <outframes> [--frames t1,t2,...] [--jobs N]
  python compose.py <work> --audio

Flacher 2D-Comic-Look wie das Döner-Video (Bausteine aus kasse_mcgregor_khabib/compose.py):
Doppel-Roulette, Karten, Gym in Machatschkala, Handtuch, Takedowns, Flüstern, Auflösung, Kommentar-Ende
und ein Loop zurück ins Roulette.
"""
import importlib.util
import json
import math
import os
import random
import sys
import wave
from multiprocessing import Pool

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


KC = _load("kassecompose", os.path.join(ROOT, "kasse_mcgregor_khabib", "compose.py"))
D, fx, FM, C, P, F, M = KC.D, KC.fx, KC.FM, KC.C, KC.P, KC.F, KC.M
W, H, FPS = C.W, C.H, C.FPS
RED, YEL, WHITE, OUT = C.RED, C.YEL, C.WHITE, P.OUT
TOTAL = 122.8
flash, glow_spot, confetti = C.flash, C.glow_spot, C.confetti
seg, ease, ease_out, lerp, clamp = C.seg, C.ease, C.ease_out, C.lerp, C.clamp
font, speech = C.font, M.speech
put, blink, pop_text, burst, chip, qmark = KC.put, KC.blink, KC.pop_text, KC.burst, KC.chip, KC.qmark
sweat, paste_rot, view, arrow_label, sunburst = KC.sweat, KC.paste_rot, KC.view, KC.arrow_label, KC.sunburst
GROUPS = CAM = None

# ------------------------------------------------------------------ Figuren
KH = KC.KH
DU = KC.DU
DAG = dict(skin=(214, 170, 136), hair="buzz", hair_col=(22, 17, 14), beard_col=(28, 22, 18), height=1.78,
           mouth="flat", brows="angry")
IM = F.mma(**DAG, beard="stubble", build=1.08, bottom_col=(20, 20, 24), band_col=(30, 120, 60), name="islam")
UMAR = F.mma(**dict(DAG, skin=(210, 166, 130)), beard="full", build=1.0, bottom_col=(30, 30, 36),
             band_col=(200, 30, 30), name="umar")
USMAN = F.mma(**dict(DAG, skin=(206, 160, 124)), beard="stubble", build=1.02, bottom_col=(240, 240, 240),
              band_col=(30, 30, 36), name="usman")
KH_MMA = F.mma(skin=(214, 168, 130), hair="buzz", hair_col=(28, 22, 18), beard="full", beard_col=(34, 26, 20),
               height=1.78, build=1.12, mouth="flat", brows="angry", name="kh_mma", bottom_col=(20, 20, 24),
               band_col=(200, 30, 30))
_bx = {n: sp for n, sp in P.roulette_boxers()}
JJ = F.mma(skin=(104, 66, 44), hair="buzz", hair_col=(18, 14, 12), beard="stubble", beard_col=(20, 15, 12),
           height=1.93, build=1.0, name="jj", bottom_col=(20, 20, 24), band_col=(240, 240, 240))
NG = F.mma(skin=(70, 44, 32), hair="buzz", hair_col=(30, 20, 15), beard="stubble", beard_col=(20, 14, 10),
           height=1.93, build=1.3, name="ng", bottom_col=(20, 20, 24), band_col=(200, 30, 30))
WRESTLERS = [F.mma(skin=P.SKIN[sk], hair="buzz", hair_col=(30, 22, 16), beard=bd, beard_col=(30, 22, 16),
                   height=1.76, build=1.05, bottom_col=c, band_col=(240, 240, 240), name=f"wr{i}")
             for i, (sk, bd, c) in enumerate((("tan", "full", (30, 60, 150)), ("light", "stubble", (150, 30, 30)),
                                              ("tan", None, (30, 30, 36)), ("light", "full", (30, 110, 60))))]

TOP_CELLS = [("USYK", KC.USYK, "LÄCHELT NUR"), ("TYSON", _bx["TYSON"], "BEISST"),
             ("FURY", _bx["FURY"], "SINGT DANACH"), ("ALI", _bx["ALI"], "TANZT"),
             ("McGREGOR", dict(F.MC["mma"], name="mc_mma"), "REDET NOCH"), ("ISLAM", IM, "RINGT DICH"),
             ("WILDER", _bx["WILDER"], "HAUT ZU"), ("MAYWEATHER", _bx["MAYWEATHER"], "ZÄHLT GELD"),
             ("CANELO", _bx["CANELO"], "KOMMT ROT")]
BOT_CELLS = [("OPA HEINZ", KC.OPA, "HAT EINEN STOCK"), ("JON JONES", JJ, "DREHT KICKS"),
             ("UMAR", UMAR, "KLEINER COUSIN"), ("HAUSMEISTER", KC.HAUS, "HAT SCHLÜSSEL"),
             ("USMAN", USMAN, "GROSSER COUSIN"), ("KHABIB", KH_MMA, "SMASH"),
             ("DEIN COUSIN", KC.COUSIN, "FILMT NUR"), ("NGANNOU", NG, "HAUT AM HÄRTESTEN")]
NT, NB = len(TOP_CELLS), len(BOT_CELLS)
I_TY, I_MC, I_IM = 1, 4, 5
I_UM, I_US, I_KH = 2, 4, 5
CH = KC.CH
TOP_Y, BOT_Y = KC.TOP_Y, KC.BOT_Y

# ------------------------------------------------------------------ Wortzeiten
T_TY, T_NEIN1, T_MC, T_FAST1, T_IM = 4.68, 5.82, 6.44, 7.16, 8.04
T_UND, T_UM, T_NEIN2, T_US, T_FAST2, T_KH = 10.14, 11.46, 12.14, 12.94, 13.64, 14.58
T_MOM, T_TRAINER, T_WEM, T_LIKE, T_FOLG, T_BLEIB, T_PLAN = 16.96, 19.0, 20.16, 22.6, 23.22, 24.24, 28.48
T_DAG, T_UHR, T_GRAD, T_GYM, T_NEU, T_TUCH, T_HALLE = 29.22, 30.84, 32.06, 33.6, 35.18, 37.96, 39.96
T_PLOETZ, T_STILLE, T_BRU, T_PLATZ, T_SEIT = 40.62, 43.02, 43.8, 45.38, 46.08
T_TUER, T_IMREIN, T_SIEHT, T_DREI, T_W1, T_W2, T_W3 = 47.56, 48.74, 50.12, 51.3, 53.0, 53.86, 54.62
T_UM2, T_KEINER, T_TUER2, T_MANN, T_PAPA, T_KH2, T_ECKE, T_ICH = 55.58, 56.66, 57.94, 60.32, 61.0, 62.04, 63.04, 65.44
T_R1, T_TD1, T_LIEG, T_RUHIG, T_STEH1, T_AUF1, T_TD2, T_STEH2, T_TD3, T_TD7 = (67.12, 69.02, 69.82, 71.06, 72.8,
                                                                               73.74, 74.84, 75.64, 76.66, 77.44)
T_ABER, T_FLUE, T_PACK, T_PACKT, T_FAELLT, T_STILL = 78.66, 81.74, 83.46, 84.9, 86.68, 88.22
T_IMAUF, T_SCHAUT, T_LACH, T_ZUFALL, T_JEDER, T_TEST, T_WER, T_KLOPF, T_WILL = (90.08, 91.44, 92.74, 95.88, 96.88,
                                                                              100.98, 101.96, 104.02, 106.4)
T_FRAGE, T_SCHREIB, T_SCHICK, T_PASS, T_MORGEN, T_OBEN = 108.1, 112.44, 113.94, 117.62, 118.8, 120.48


# ------------------------------------------------------------------ Roulette
def _stops(T, pts, start_speed):
    """pts: [(t_ankunft, pos)]; vor dem ersten Stopp freies Drehen."""
    t0, p0 = pts[0]
    spin0 = t0 - 1.6
    if T < spin0:
        return start_speed * T
    if T < t0:
        a = start_speed * spin0
        return lerp(a, p0, ease_out(seg(T, spin0, t0), 3.0))
    for (ta, pa), (tb, pb) in zip(pts, pts[1:]):
        if T < tb - 0.55:
            return pa
        if T < tb:
            return lerp(pa, pb, ease(seg(T, tb - 0.55, tb)))
    return pts[-1][1]


def top_pos(T):
    return _stops(T, [(T_TY, NT * 2 + I_TY), (T_MC, NT * 2 + I_MC), (T_IM, NT * 2 + I_IM)], 3.4)


def bot_pos(T):
    if T < T_UND:
        return 0.35 * T - 0.2
    tt = T - T_UND
    base = 0.35 * T_UND - 0.2
    pts = [(T_UM - T_UND, NB * 2 + I_UM), (T_US - T_UND, NB * 2 + I_US), (T_KH - T_UND, NB * 2 + I_KH)]
    t0, p0 = pts[0]
    if tt < t0:
        return lerp(base, p0, ease_out(seg(tt, 0, t0), 2.6))
    for (ta, pa), (tb, pb) in zip(pts, pts[1:]):
        if tt < tb - 0.55:
            return pa
        if tt < tb:
            return lerp(pa, pb, ease(seg(tt, tb - 0.55, tb)))
    return pts[-1][1]


def roulette(T, loop=False):
    img = Image.new("RGBA", (W, H), (10, 12, 20, 255))
    if loop:
        tp = 3.4 * (T - T_PASS) + 7
        bp = 0.35 * (T - T_PASS) + 3
        KC.title_row(img, 22, "WER ", "GREIFT", " DICH AN?", (235, 40, 45), 0.0)
        KC.strip(img, TOP_CELLS, tp, TOP_Y, 0.0, None, 1.0)
        KC.title_row(img, 622, "WER ", "VERTEIDIGT", " DICH?", (255, 200, 40), 0.55)
        KC.strip(img, BOT_CELLS, bp, BOT_Y, 0.55, None, 0.0)
        return img
    top_on = T < T_UND
    landed_t = I_IM if T >= T_IM else None
    landed_b = I_KH if T >= T_KH else None
    KC.title_row(img, 22, "WER ", "GREIFT", " DICH AN?", (235, 40, 45), 0.0 if top_on else 0.35)
    KC.strip(img, TOP_CELLS, top_pos(T), TOP_Y, 0.0 if top_on else 0.35, landed_t, 1.0 if top_on else 0.0)
    KC.title_row(img, 622, "WER ", "VERTEIDIGT", " DICH?", (255, 200, 40), 0.55 if top_on else 0.0)
    KC.strip(img, BOT_CELLS, bot_pos(T), BOT_Y, 0.55 if top_on else 0.0, landed_b, 0.0 if top_on else 1.0)
    cyt, cyb = TOP_Y + CH / 2, BOT_Y + CH / 2
    if T_TY <= T < T_NEIN1:
        chip(img, "TYSON?", W / 2, TOP_Y + 70, 40, age=T - T_TY, angle=-5)
    if T_NEIN1 <= T < T_NEIN1 + 0.6:
        burst(img, "NEIN!", W / 2, cyt, T - T_NEIN1, size=96, dur=0.6)
    if T_MC <= T < T_FAST1:
        chip(img, "CONOR?", W / 2, TOP_Y + 70, 40, age=T - T_MC, angle=5)
    if T_FAST1 <= T < T_FAST1 + 0.6:
        burst(img, "FAST!", W / 2, cyt, T - T_FAST1, size=90, col=(40, 40, 46), bg=(255, 255, 255), dur=0.6)
    if T_UM <= T < T_NEIN2:
        chip(img, "UMAR?", W / 2, BOT_Y + 70, 40, age=T - T_UM, angle=-5)
    if T_NEIN2 <= T < T_NEIN2 + 0.6:
        burst(img, "NEIN!", W / 2, cyb, T - T_NEIN2, size=96, dur=0.6)
    if T_US <= T < T_FAST2:
        chip(img, "USMAN?", W / 2, BOT_Y + 70, 40, age=T - T_US, angle=5)
    if T_FAST2 <= T < T_FAST2 + 0.6:
        burst(img, "FAST!", W / 2, cyb, T - T_FAST2, size=90, col=(40, 40, 46), bg=(255, 255, 255), dur=0.6)
    if T >= T_KH:
        confetti(img, T, T_KH, gold=True, n=60)
    for t in (T_IM, T_KH):
        if t <= T < t + 0.25:
            flash(img, 0.5 * (1 - seg(T, t, t + 0.2)))
    return img


def sc_roulette(T):
    return roulette(T)


def sc_im_card(T):
    return KC.card(T, T_IM, IM, dict(blink=blink(T, 2), mouth="flat", brows="angry"), (120, 24, 30), (160, 40, 44),
                   "ISLAM", "MAKHACHEV", T_IM + 0.05, T_IM + 0.5, col2=(255, 214, 40))


def sc_kh_card(T):
    img = KC.card(T, T_KH, KH, dict(blink=blink(T, 6), mouth="flat"), (30, 40, 70), (50, 66, 110), "KHABIB",
                  "NURMAGOMEDOV", T_KH + 0.05, T_KH + 0.55)
    if T >= T_KH + 1.2:
        chip(img, "VERTEIDIGT DICH", W / 2, 1010, 46, age=T - T_KH - 1.2, angle=-4)
    return img


def sc_moment(T):
    """Islam links, Khabib rechts, Pfeil TRAINER, großes Fragezeichen."""
    img = Image.new("RGBA", (W, H), (20, 20, 30, 255))
    sunburst(img, T, (40, 30, 60), (60, 46, 90), cy=640)
    z = lerp(1.0, 1.06, seg(T, T_MOM, T_LIKE - 0.2))
    put(img, IM, dict(blink=blink(T, 2), gaze=(1, 0), mouth="flat", brows="angry"), W * 0.27, 1220, 760 * z)
    put(img, KH, dict(blink=blink(T, 6), gaze=(-1, 0), mouth="smile" if T > T_WEM else "flat"), W * 0.73, 1220,
        780 * z)
    if T >= T_MOM:
        pop_text(img, "MOMENT...", W / 2, 170, T - T_MOM, 96, WHITE, 8)
    if T >= T_TRAINER - 0.6:
        d = ImageDraw.Draw(img)
        k = ease_out(seg(T, T_TRAINER - 0.6, T_TRAINER - 0.2))
        x0, x1 = W * 0.62, lerp(W * 0.62, W * 0.4, k)
        d.line([(x0, 760), (x1, 760)], fill=(255, 214, 40), width=14)
        if k > 0.9:
            d.polygon([(x1 - 30, 760), (x1 + 6, 734), (x1 + 6, 786)], fill=(255, 214, 40), outline=OUT)
        chip(img, "SEIN TRAINER", W / 2, 690, 44, age=T - T_TRAINER + 0.6, angle=-3)
    if T >= T_WEM:
        pop_text(img, "WEM HILFT ER?", W / 2, 1060, T - T_WEM, 92, (255, 214, 40), 8, angle=-3)
        qmark(img, W / 2, 330, T - T_WEM, "?")
    return img


def sc_like(T):
    img = Image.new("RGBA", (W, H), (30, 40, 70, 255))
    sunburst(img, T, (30, 40, 70), (50, 66, 110), cy=560)
    put(img, IM, dict(blink=blink(T, 2), gaze=(1, 0), mouth="flat", brows="angry"), W * 0.24, 1230, 760)
    put(img, KH, dict(blink=blink(T, 6), gaze=(-1, 0), mouth="smile"), W * 0.76, 1230, 780)
    FM.cta_like(img, T - (T_LIKE - 0.5), cy=420)
    if T >= T_FOLG + 0.6:
        chip(img, "+ FOLGEN", W / 2, 330, 46, fill=RED, fg=WHITE, age=T - T_FOLG - 0.6, angle=-3)
    if T >= T_BLEIB:
        pop_text(img, "BLEIB BIS ZUM ENDE", W / 2, 230, T - T_BLEIB, 72, WHITE, 7)
    if T >= 26.2:
        chip(img, "WAS HABEN SIE GEPLANT?", W / 2, 1010, 42, age=T - 26.2, angle=3)
    return img


# ------------------------------------------------------------------ Dagestan draußen
def mountains(d, y, col, peaks, snow=True):
    pts = [(-20, H)]
    for x, hh in peaks:
        pts.append((x, y - hh))
    pts.append((W + 20, H))
    d.polygon(pts, fill=col, outline=OUT)
    if snow:
        for x, hh in peaks:
            if hh > 160:
                d.polygon([(x - 40, y - hh + 60), (x, y - hh), (x + 40, y - hh + 60), (x + 14, y - hh + 48),
                           (x - 10, y - hh + 62)], fill=(245, 248, 255), outline=OUT)


def sc_outside(T):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    d = ImageDraw.Draw(img)
    for y in range(H):
        k = min(1, y / 800)
        d.line([(0, y), (W, y)], fill=(int(lerp(14, 70, k)), int(lerp(18, 60, k)), int(lerp(50, 110, k))))
    for i in range(40):
        r = random.Random(i)
        x, y = r.uniform(10, W - 10), r.uniform(20, 420)
        a = 0.5 + 0.5 * math.sin(T * 3 + i)
        d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(255, 255, 230, int(200 * a)))
    z = lerp(1.0, 1.1, seg(T, T_DAG, T_GYM))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    mountains(ld, 700, (70, 80, 120), [(60, 260), (240, 380), (420, 300), (600, 420), (760, 280)])
    mountains(ld, 820, (50, 60, 90), [(0, 150), (200, 220), (380, 160), (560, 240), (740, 150)], snow=True)
    # Gym-Gebäude mit Licht
    ld.rectangle([90, 760, 630, 1080], fill=(90, 70, 60), outline=OUT, width=6)
    ld.polygon([(70, 770), (360, 640), (650, 770)], fill=(60, 50, 46), outline=OUT)
    for x in (130, 290, 450):
        ld.rectangle([x, 820, x + 120, 920], fill=(255, 226, 150), outline=OUT, width=5)
    ld.rectangle([310, 950, 410, 1080], fill=(255, 236, 180), outline=OUT, width=5)
    f = font("anton", 46)
    ld.rounded_rectangle([200, 680, 520, 744], radius=10, fill=(200, 30, 36), outline=OUT, width=4)
    tw = ld.textlength("WRESTLING GYM", font=f)
    ld.text((360 - tw / 2, 684), "WRESTLING GYM", font=f, fill=WHITE)
    ld.rectangle([-20, 1080, W + 20, H + 20], fill=(236, 240, 248))
    for x in range(-20, W, 90):
        ld.ellipse([x, 1066, x + 90, 1096], fill=(236, 240, 248))
    big = lay.resize((int(W * z), int(H * z)), Image.BICUBIC)
    img.alpha_composite(big, (int(W / 2 - W * z / 2), int(H / 2 - H * z / 2)))
    # Schnee
    lay2 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(lay2)
    for i in range(90):
        r = random.Random(100 + i)
        x = (r.uniform(0, W) + math.sin(T * 1.3 + i) * 30) % W
        y = (r.uniform(0, H) + T * r.uniform(60, 140)) % H
        s = r.uniform(2, 5)
        sd.ellipse([x - s, y - s, x + s, y + s], fill=(255, 255, 255, 220))
    img.alpha_composite(lay2)
    if T >= T_DAG:
        pop_text(img, "DAGESTAN", W / 2, 180, T - T_DAG, 120, WHITE, 9)
    if T >= T_UHR:
        chip(img, "5:00 UHR", W / 2 - 150, 330, 50, age=T - T_UHR, angle=-4)
    if T >= T_GRAD:
        chip(img, "-10 °C", W / 2 + 170, 330, 50, fill=(120, 200, 255), age=T - T_GRAD, angle=5)
    return img


# ------------------------------------------------------------------ Gym (Welt 2200 x 1280)
WW = 2200
FEET = 1150
PH = 640
FACE_Y = 600
X_DOOR = 220
X_TUCH = 1180
_BG = {}


def hgt(sp):
    return PH * sp["height"] / 1.8


def bg_gym():
    if "gym" in _BG:
        return _BG["gym"]
    im = Image.new("RGBA", (WW, H), (210, 196, 170, 255))
    d = ImageDraw.Draw(im)
    # Wand: Holzpaneele unten, helle Wand oben
    d.rectangle([0, 0, WW, 120], fill=(50, 50, 58))
    for x in range(120, WW, 360):
        d.rounded_rectangle([x, 96, x + 200, 112], radius=6, fill=(255, 250, 220), outline=OUT, width=2)
    for x in range(0, WW, 90):
        d.rectangle([x, 560, x + 90, 800], fill=(150, 104, 66) if (x // 90) % 2 else (162, 114, 72),
                    outline=(120, 84, 52), width=3)
    # Fenster mit Bergen
    for wx in (760, 1640):
        d.rectangle([wx, 190, wx + 300, 470], fill=(40, 50, 90), outline=OUT, width=6)
        mountains(d, 470, (90, 100, 140), [(wx + 40, 160), (wx + 130, 220), (wx + 230, 150)], snow=False)
        d.rectangle([wx, 190, wx + 300, 470], outline=OUT, width=6)
        d.line([(wx + 150, 190), (wx + 150, 470)], fill=OUT, width=5)
        d.rectangle([wx - 10, 470, wx + 310, 486], fill=(230, 230, 236), outline=OUT, width=3)
    # Uhr 5:00
    d.ellipse([1290, 200, 1430, 340], fill=(250, 250, 250), outline=OUT, width=6)
    d.line([(1360, 270), (1360, 216)], fill=OUT, width=6)
    d.line([(1360, 270), (1394, 290)], fill=OUT, width=5)
    # Banner
    f = font("anton", 58)
    d.rounded_rectangle([280, 180, 700, 270], radius=12, fill=(200, 30, 36), outline=OUT, width=5)
    tw = d.textlength("RINGEN · 5:00", font=f)
    d.text((490 - tw / 2, 186), "RINGEN · 5:00", font=f, fill=WHITE)
    # Tür links
    d.rectangle([X_DOOR - 130, 300, X_DOOR + 130, 800], fill=(90, 96, 106), outline=OUT, width=6)
    # Boden + Matte
    d.rectangle([0, 800, WW, H], fill=(120, 110, 100))
    d.polygon([(120, 1250), (300, 820), (WW - 300, 820), (WW - 120, 1250)], fill=(40, 90, 170), outline=OUT)
    d.ellipse([560, 880, 1800, 1220], fill=(200, 40, 40), outline=OUT, width=6)
    d.ellipse([700, 930, 1660, 1170], fill=(40, 90, 170), outline=OUT, width=5)
    d.ellipse([1110, 1030, 1250, 1080], outline=(250, 250, 250), width=6)
    _BG["gym"] = im
    return im


def door(d, open_k, T):
    x0, x1, y0, y1 = X_DOOR - 112, X_DOOR + 112, 318, 800
    d.rectangle([x0, y0, x1, y1], fill=(220, 230, 245))
    r = random.Random(3)
    for k in range(20):
        x, y = r.uniform(x0 + 10, x1 - 10), (r.uniform(y0, y1) + T * 80) % (y1 - y0) + y0
        d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(255, 255, 255))
    dw = (x1 - x0) * (1 - 0.88 * open_k)
    d.polygon([(x0, y0), (x0 + dw, y0 + 20 * open_k), (x0 + dw, y1 - 20 * open_k), (x0, y1)], fill=(130, 90, 60),
              outline=OUT)
    d.line([(x0, y0), (x0 + dw, y0 + 20 * open_k), (x0 + dw, y1 - 20 * open_k), (x0, y1), (x0, y0)], fill=OUT,
           width=6)


def towel(d, x, y, s=1.0):
    d.polygon([(x - 120 * s, y), (x + 110 * s, y - 6 * s), (x + 130 * s, y + 34 * s), (x - 104 * s, y + 40 * s)],
              fill=(255, 200, 40), outline=OUT)
    for k in range(3):
        yy = y + (8 + k * 10) * s
        d.line([(x - 110 * s, yy + 2), (x + 116 * s, yy - 2)], fill=(230, 160, 30), width=max(2, int(3 * s)))


class Gym:
    def __init__(self, T, door_k=0.0, tuch=True):
        self.T = T
        self.w = bg_gym().copy()
        d = ImageDraw.Draw(self.w)
        door(d, door_k, T)
        if tuch:
            towel(d, X_TUCH, 1040)
        self.back = []
        self.people = []
        self.front = []

    def person(self, sp, pose, x, y=FEET, scale=1.0, rot=0.0, tint=None, alpha=1.0):
        self.people.append((sp, pose, x, y, hgt(sp) * scale, rot, tint, alpha))

    def bg_person(self, sp, pose, x, y=900, scale=0.78):
        self.back.append((sp, pose, x, y, hgt(sp) * scale, 0.0, (0.82, 0.82, 0.86), 1.0))

    def render(self, cx, z, fy=470, face_y=FACE_Y):
        w = self.w
        hands = {}
        for sp, pose, x, y, h, rot, tint, al in self.back + self.people:
            hands[sp["name"]] = put(w, sp, pose, x, y, h, rot, tint=tint, alpha=al)
        for fn in self.front:
            fn(w, hands)
        cy = face_y - fy / z + H / (2 * z)
        img, to_s = view(w, cx, cy, z)
        return img, to_s, hands


def wrestlers(g, T, frozen=False, look=None):
    """Zwei Paare im Hintergrund, die ringen (oder erstarren)."""
    for j, (x, a, b) in enumerate(((560, 0, 1), (1720, 2, 3))):
        wob = 0 if frozen else math.sin(T * 5 + j) * 10
        ga = look if look else (1, 0)
        gb = look if look else (-1, 0)
        g.bg_person(WRESTLERS[a], dict(blink=blink(T, a), gaze=ga, la=(70 + wob, -40), ra=(70 - wob, -40),
                                       mouth="flat"), x - 70)
        g.bg_person(WRESTLERS[b], dict(blink=blink(T, b), gaze=gb, la=(70 - wob, -40), ra=(70 + wob, -40),
                                       mouth="flat"), x + 70)


def du_p(T, **kw):
    p = dict(blink=blink(T, 1), gaze=(1, 0), mouth="flat")
    p.update(kw)
    return p


def sc_gym(T):
    g = Gym(T, tuch=T >= T_TUCH + 0.3)
    wrestlers(g, T)
    walk = ease(seg(T, T_GYM, T_NEU + 0.4))
    x = lerp(X_DOOR + 40, X_TUCH - 240, walk)
    bend = T_TUCH - 0.2 <= T < T_TUCH + 0.6
    g.person(DU, du_p(T, walk=(T * 2) % 1 if walk < 1 else 0, head_dy=8 if bend else 0,
                      la=(30, -60) if bend else (6, -8), ra=(30, -60) if bend else (6, -8)), x)
    if T < T_TUCH:
        cx, z = lerp(800, 1000, seg(T, T_GYM, T_TUCH)), 1.0
    else:
        cx, z = lerp(1050, 1120, seg(T, T_TUCH, T_PLOETZ)), lerp(1.2, 1.3, seg(T, T_TUCH, T_PLOETZ))
    img, to_s, _ = g.render(cx, z, fy=520)
    if T_GYM <= T < T_NEU:
        chip(img, "MACHATSCHKALA", W / 2, 330, 48, age=T - T_GYM, angle=-3)
    if T_NEU <= T < T_TUCH:
        chip(img, "DU BIST NEU", W / 2, 330, 48, fill=WHITE, age=T - T_NEU, angle=3)
    if T >= T_TUCH + 0.4:
        x, y = to_s(X_TUCH, 1010)
        arrow_label(img, "DEIN HANDTUCH", x, y, T - T_TUCH - 0.4)
    return img


def sc_stille(T):
    g = Gym(T)
    frozen = T >= T_PLOETZ + 0.5
    wrestlers(g, T, frozen=frozen, look=(0.3, 0.6) if frozen else None)
    g.person(DU, du_p(T, gaze=(-1, 0), mouth="o" if frozen else "flat", brows="raised" if frozen else "normal"),
             X_TUCH - 260)
    if T < T_BRU:
        img, to_s, _ = g.render(1150, lerp(1.0, 1.05, seg(T, T_PLOETZ, T_BRU)), fy=520)
    else:
        img, to_s, _ = g.render(X_TUCH, lerp(2.2, 2.4, seg(T, T_BRU, T_TUER)), fy=760, face_y=1050)
    if frozen and T < T_STILLE:
        pop_text(img, "...", W / 2, 230, T - T_PLOETZ - 0.5, 120, WHITE, 8)
    if T_STILLE <= T < T_BRU:
        pop_text(img, "STILLE.", W / 2, 230, T - T_STILLE, 130, WHITE, 9)
    if T >= T_PLATZ - 0.3:
        pop_text(img, "ISLAMS PLATZ", W / 2, 260, T - T_PLATZ + 0.3, 110, RED, 9, angle=-4)
    if T >= T_SEIT:
        chip(img, "SEIT 10 JAHREN", W / 2, 400, 50, age=T - T_SEIT, angle=3)
    return img


def sc_islam(T):
    open_k = ease_out(seg(T, T_TUER, T_TUER + 0.3))
    g = Gym(T, door_k=open_k)
    wrestlers(g, T, frozen=True, look=(-1, 0))
    walk = ease(seg(T, T_IMREIN, T_SIEHT))
    stare = T >= T_SIEHT
    g.person(IM, dict(blink=blink(T, 2), gaze=(1, 0.5) if stare else (1, 0), mouth="flat", brows="angry",
                      walk=(T * 2) % 1 if 0 < walk < 1 else 0),
             lerp(X_DOOR, X_TUCH - 420, walk), tint=None if T > T_TUER + 0.5 else (0.2, 0.2, 0.3))
    g.person(DU, du_p(T, gaze=(-1, 0), mouth="o", brows="raised"), X_TUCH + 220)
    if T < T_DREI:
        img, to_s, _ = g.render(lerp(500, 900, ease(seg(T, T_TUER, T_DREI))), lerp(1.05, 1.25, seg(T, T_TUER, T_DREI)),
                                fy=520)
    else:
        img, to_s, _ = g.render(X_TUCH - 420, lerp(2.0, 2.15, seg(T, T_DREI, T_UM2)), fy=560)
    if T_TUER <= T < T_TUER + 0.9:
        burst(img, "RUMMS!", W / 2, 260, T - T_TUER, size=100, dur=0.9, angle=-8)
    if T >= T_IMREIN:
        C.name_plate(img, "ISLAM", "MAKHACHEV", T - T_IMREIN, y=200, dur=1.6, size=58)
    if T >= T_DREI:
        words = ["BRUDER."]
        if T >= T_W2:
            words.append("RINGEN.")
        if T >= T_W3:
            words.append("JETZT.")
        if T >= T_W1:
            speech(img, W / 2 + 60, 200, "\n".join(words), T - T_W1, size=74, tail=(-1, 1))
    return img


def sc_keiner(T):
    g = Gym(T)
    wrestlers(g, T, frozen=True, look=(0, -1))
    look = math.sin((T - T_UM2) * 3.2)
    g.person(DU, du_p(T, gaze=(look, 0), mouth="o", brows="sad"), X_TUCH + 220)
    g.person(IM, dict(blink=blink(T, 2), gaze=(1, 0), mouth="flat", brows="angry"), X_TUCH - 420)
    img, _, _ = g.render(X_TUCH + 100, lerp(1.25, 1.35, seg(T, T_UM2, T_TUER2)), fy=520)
    sweat(img, W / 2 + 120, 400, T, 1.2)
    if T >= T_KEINER:
        pop_text(img, "KEINER HILFT DIR", W / 2, 230, T - T_KEINER, 84, WHITE, 8, angle=-3)
    return img


def sc_khabib(T):
    open_k = ease_out(seg(T, T_TUER2 + 0.9, T_TUER2 + 1.2))
    g = Gym(T, door_k=open_k)
    wrestlers(g, T, frozen=True, look=(-1, 0))
    walk = ease(seg(T, T_KH2 + 0.2, T_ECKE + 0.6))
    g.person(IM, dict(blink=blink(T, 2), gaze=(-1, 0), mouth="o" if T > T_KH2 else "flat",
                      brows="raised" if T > T_KH2 else "angry"), X_TUCH - 420)
    g.person(DU, du_p(T, gaze=(-1, 0), mouth="teeth" if T > T_ICH else "o", brows="raised"), X_TUCH + 220)
    if T >= T_TUER2 + 1.0:
        g.person(KH, dict(blink=blink(T, 6), gaze=(1, 0), mouth="smile" if T > T_ICH + 0.5 else "flat",
                          walk=(T * 2) % 1 if 0 < walk < 1 else 0),
                 lerp(X_DOOR, X_TUCH + 470, walk), tint=(0.08, 0.08, 0.1) if T < T_KH2 else None,
                 alpha=seg(T, T_TUER2 + 1.0, T_TUER2 + 1.4))
    if T < T_MANN:
        img, _, _ = g.render(lerp(700, 420, ease(seg(T, T_TUER2, T_MANN))), 1.1, fy=520)
    elif T < T_KH2:
        img, _, _ = g.render(X_DOOR + 60, lerp(1.9, 2.1, seg(T, T_MANN, T_KH2)), fy=600, face_y=560)
    elif T < T_ECKE:
        img, _, _ = g.render(X_DOOR + 40, 1.6, fy=520)
    else:
        img, _, _ = g.render(lerp(900, X_TUCH + 300, ease(seg(T, T_ECKE, T_ICH))), 1.35, fy=520)
    if T_TUER2 + 0.9 <= T < T_TUER2 + 1.7:
        burst(img, "RUMMS!", W / 2, 260, T - T_TUER2 - 0.9, size=100, dur=0.8, angle=8)
    if T_PAPA <= T < T_KH2:
        qmark(img, W / 2 + 180, 330, T - T_PAPA, "?!")
    if T >= T_KH2:
        C.name_plate(img, "KHABIB", "NURMAGOMEDOV", T - T_KH2, y=200, dur=1.0, size=56)
        if T < T_KH2 + 0.3:
            flash(img, 0.5 * (1 - seg(T, T_KH2, T_KH2 + 0.3)))
    if T >= T_ECKE + 0.2 and T < T_ICH:
        chip(img, "IN DEINER ECKE", W / 2, 1010, 50, age=T - T_ECKE - 0.2, angle=-3)
    if T >= T_ICH:
        speech(img, W / 2 + 40, 200, "ICH BIN HEUTE\nDEIN TRAINER.", T - T_ICH, size=62, tail=(1, 1))
    return img


# ------------------------------------------------------------------ Takedowns
TDS = [T_TD1, T_TD2, T_TD3, T_TD7]
UPS = [T_AUF1, T_STEH2 + 0.5, T_TD7 - 0.45]
X_FIGHT = X_TUCH


def n_takedowns(T):
    n = sum(1 for t in TDS[:3] if T >= t)
    if T >= T_TD7 - 0.7:
        n = 3 + min(4, int(seg(T, T_TD7 - 0.7, T_TD7) * 4.0 + 0.999))
    return n


def du_down(T):
    """Liegt der Spieler gerade?"""
    for t in TDS:
        ups = [u for u in UPS if u > t]
        up = ups[0] if ups else 1e9
        if t <= T < up:
            return True
    return T >= T_TD7


def sc_runde(T):
    g = Gym(T, tuch=False)
    wrestlers(g, T, frozen=True, look=(0, 0.3))
    down = du_down(T)
    shoot = any(t - 0.25 <= T < t for t in TDS)
    g.person(KH, dict(blink=blink(T, 6), gaze=(-1, 0.4), mouth="open" if T_STEH1 <= T < T_AUF1 or
                      T_STEH2 <= T < T_STEH2 + 0.5 else "flat", la=(40, -40), ra=(40, -40)), X_FIGHT + 440)
    if down:
        g.person(IM, dict(blink=False, gaze=(1, 0.6), mouth="flat", brows="angry", la=(60, -60), ra=(60, -60),
                          head_dy=-6), X_FIGHT - 90)
        g.person(DU, du_p(T, blink=False, mouth="o", brows="sad", la=(150, 20), ra=(150, 20)), X_FIGHT + 380,
                 FEET - 20, rot=90)
    else:
        g.person(DU, du_p(T, gaze=(-1, 0), mouth="flat" if T < T_TD1 else "frown", brows="normal" if T < T_TD1 else
                          "sad", la=(60, -50), ra=(60, -50)), X_FIGHT + 150)
        g.person(IM, dict(blink=blink(T, 2), gaze=(1, 0), mouth="flat", brows="angry",
                          la=(70, -40) if not shoot else (100, -10), ra=(70, -40) if not shoot else (100, -10),
                          head_dy=10 if shoot else 0), X_FIGHT - 150 + (100 if shoot else 0))
    z = 1.0 if T < T_TD1 else lerp(1.0, 1.12, seg(T, T_TD1, T_ABER))
    img, to_s, _ = g.render(X_FIGHT + 140, z, fy=560, face_y=760)
    for t in TDS:
        if t <= T < t + 0.1:
            img = D.impact_frame(img, 1 - (T - t) / 0.1)
    if T < T_TD1:
        chip(img, "RUNDE 1", W / 2, 190, 56, fill=WHITE, age=T - T_R1, angle=-3)
        if T >= 67.96:
            chip(img, "2 SEKUNDEN", W / 2, 290, 46, age=T - 67.96, angle=3)
    n = n_takedowns(T)
    if n:
        last = max([t for t in TDS if T >= t] + [T_TD7 - 0.7])
        burst(img, "TAKEDOWN!", W / 2, 380, T - last, size=96, dur=0.9, angle=-6)
        d = ImageDraw.Draw(img)
        f = font("anton", 64)
        s = f"TAKEDOWN #{n}"
        tw = d.textlength(s, font=f)
        d.rounded_rectangle([W / 2 - tw / 2 - 24, 150, W / 2 + tw / 2 + 24, 236], radius=16,
                            fill=(200, 30, 36) if n >= 7 else (14, 14, 18), outline=OUT, width=4)
        d.text((W / 2 - tw / 2, 154), s, font=f, fill=WHITE)
    if T_STEH1 <= T < T_AUF1 + 0.4:
        speech(img, W / 2 + 170, 520, "STEH AUF.", T - T_STEH1, size=60, tail=(1, 1))
    if T_STEH2 <= T < T_TD3:
        speech(img, W / 2 + 170, 520, "STEH AUF.", T - T_STEH2, size=60, tail=(1, 1))
    if T_RUHIG <= T < T_STEH1:
        chip(img, "GANZ RUHIG", W / 2, 300, 46, fill=WHITE, age=T - T_RUHIG, angle=-3)
    return img


def sc_whisper(T):
    """Nahaufnahme: Khabib beugt sich runter und flüstert."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    lay = bg_gym().crop((700, 500, 700 + W, 500 + H)).copy()
    img.alpha_composite(lay)
    flash(img, 0.45, (0, 0, 0))
    bend = ease(seg(T, 79.64, 80.4))
    put(img, KH, dict(blink=blink(T, 6), gaze=(-1, 0.6), mouth="o" if T >= T_FLUE else "flat"),
        W / 2 + 330, 1700 + 60 * bend, 1300, rot=4 + 9 * bend)
    put(img, DU, du_p(T, blink=False, gaze=(1, -0.6), mouth="o", brows="sad", la=(150, 20), ra=(150, 20)),
        W + 260, 1080, 900, rot=90)
    if T >= T_ABER:
        pop_text(img, "ABER DANN...", W / 2, 180, T - T_ABER, 96, WHITE, 8)
    if T >= T_FLUE:
        chip(img, "*FLÜSTER*", W / 2 - 150, 330, 46, fill=WHITE, age=T - T_FLUE, angle=-5)
    if T >= T_PACK:
        speech(img, W / 2 - 60, 450, "PACK DAS\nLINKE BEIN.", T - T_PACK, size=60, tail=(1, 1))
    return img


def sc_fall(T):
    g = Gym(T, tuch=False)
    wrestlers(g, T, frozen=True, look=(0, 0.3))
    fallen = T >= T_FAELLT
    shoot = ease_out(seg(T, T_PACKT, T_PACKT + 0.4))
    g.person(KH, dict(blink=blink(T, 6), gaze=(-1, 0.4), mouth="smile" if T > T_IMAUF else "flat"), X_FIGHT + 480)
    if not fallen:
        g.person(IM, dict(blink=blink(T, 2), gaze=(1, 0), mouth="o" if T > T_FAELLT - 0.4 else "flat",
                          brows="raised" if T > T_FAELLT - 0.4 else "angry", la=(70, -40), ra=(70, -40)),
                 X_FIGHT - 110)
        g.person(DU, du_p(T, gaze=(-1, 0), mouth="teeth", brows="angry", la=(100, -10), ra=(100, -10),
                          head_dy=int(14 * shoot)), lerp(X_FIGHT + 150, X_FIGHT + 40, shoot))
    elif T < T_IMAUF:
        g.person(IM, dict(blink=False, mouth="o", brows="raised", la=(150, 20), ra=(150, 20)), X_FIGHT - 440,
                 FEET - 20, rot=-90)
        g.person(DU, du_p(T, gaze=(-1, 0.5), mouth="o", brows="raised", la=(30, -30), ra=(30, -30)), X_FIGHT + 300)
    else:
        up = T >= T_SCHAUT
        g.person(IM, dict(blink=blink(T, 2), gaze=(1, 0) if up else (1, 0.4), mouth="flat", brows="normal"),
                 X_FIGHT - 130)
        g.person(DU, du_p(T, gaze=(-1, 0), mouth="o", brows="raised"), X_FIGHT + 170)
    if T < T_FAELLT:
        img, _, _ = g.render(X_FIGHT + 120, lerp(1.0, 1.15, seg(T, T_PACKT, T_FAELLT)), fy=560, face_y=760)
    else:
        img, _, _ = g.render(X_FIGHT + 140, lerp(1.0, 1.06, seg(T, T_FAELLT, T_LACH)), fy=560, face_y=760)
    if T_FAELLT <= T < T_FAELLT + 0.1:
        img = D.impact_frame(img, 1 - (T - T_FAELLT) / 0.1)
    if T_PACKT <= T < T_FAELLT:
        chip(img, "LINKES BEIN!", W / 2, 230, 54, age=T - T_PACKT, angle=-3)
    if T_FAELLT <= T < T_STILL:
        burst(img, "BUMM!", W / 2, 260, T - T_FAELLT, size=120, dur=1.4, angle=-7)
    if T_STILL <= T < T_IMAUF:
        pop_text(img, "STILLE.", W / 2, 230, T - T_STILL, 120, WHITE, 9)
    return img


def sc_lachen(T):
    g = Gym(T, tuch=True)
    wrestlers(g, T, look=(0, 0))
    laugh = T >= T_LACH + 0.3
    bob = abs(math.sin(T * 10)) * 6 if laugh else 0
    g.person(IM, dict(blink=laugh, gaze=(1, 0), mouth="teeth" if laugh else "flat", head_dy=bob), X_TUCH - 220)
    g.person(KH, dict(blink=laugh, gaze=(-1, 0), mouth="teeth" if laugh else "smile", head_dy=bob), X_TUCH + 270)
    g.person(DU, du_p(T, gaze=(1, 0) if int(T * 1.5) % 2 else (-1, 0), mouth="o", brows="raised"), X_TUCH + 25)
    img, to_s, _ = g.render(X_TUCH + 25, lerp(0.98, 1.05, seg(T, T_LACH, T_JEDER)), fy=520)
    if laugh:
        for k, (x, y) in enumerate(((W / 2 - 250, 330), (W / 2 + 260, 330))):
            pop_text(img, "HAHA", x, y + math.sin(T * 8 + k) * 10, T - T_LACH - 0.3, 64, (255, 214, 40), 6,
                     angle=-8 + 16 * k)
    if T >= T_ZUFALL - 0.3:
        pop_text(img, "KEIN ZUFALL.", W / 2, 230, T - T_ZUFALL + 0.3, 104, RED, 9, angle=-4)
    return img


def sc_test(T):
    """Tafel an der Wand: die Regel. Davor ein neuer Kerl mit Handtuch (grau, Rückblende)."""
    img = Image.new("RGBA", (W, H), (30, 34, 40, 255))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([50, 140, W - 50, 900], radius=20, fill=(34, 70, 52), outline=(130, 90, 50), width=22)
    f, f2 = font("anton", 64), font("anton", 52)
    lines = [("REGEL NR. 1", 0.0, f, (255, 214, 40)), ("JEDER NEUE LEGT SEIN", T_JEDER - 96.4, f2, WHITE),
             ("HANDTUCH AUF ISLAMS PLATZ.", 97.9 - 96.4, f2, WHITE), ("JEDER NEUE WIRD GETESTET.", T_TEST - 96.4, f2,
                                                                     WHITE),
             ("WER 7x AUFSTEHT,", T_WER - 96.4, f, (255, 120, 120)), ("DARF BLEIBEN.", 103.46 - 96.4, f,
                                                                      (255, 120, 120))]
    y = 200
    for s, t, ff, col in lines:
        if T - 96.4 >= t:
            k = clamp((T - 96.4 - t) / 0.25)
            tw = d.textlength(s, font=ff)
            d.text((W / 2 - tw / 2, y), s[:max(1, int(len(s) * k))], font=ff, fill=col)
        y += ff.size + 36
    put(img, DU, du_p(T, gaze=(0, -0.3), mouth="o", brows="raised"), W / 2, 1300, 560)
    if T >= T_WER:
        k = ease_out(seg(T, T_WER, T_WER + 0.3))
        d = ImageDraw.Draw(img)
        d.ellipse([W / 2 - 300, 700 - 40 * k, W / 2 + 300, 760 + 40 * k], outline=(255, 60, 60), width=8)
    return img


def sc_team(T):
    g = Gym(T, tuch=True)
    wrestlers(g, T, look=(0, 0))
    pat = abs(math.sin((T - T_KLOPF) * 9)) if T_KLOPF + 0.9 <= T < T_KLOPF + 1.8 else 0
    g.person(KH, dict(blink=blink(T, 6), gaze=(1, 0), mouth="smile", ra=(lerp(60, 90, pat), lerp(-20, 0, pat))),
             X_TUCH - 100)
    g.person(DU, du_p(T, gaze=(-1, 0), mouth="teeth"), X_TUCH + 130)
    g.person(IM, dict(blink=blink(T, 2), gaze=(-1, 0), mouth="smile", la=(150, 15) if T > T_WILL else (6, -8)),
             X_TUCH + 360)
    img, _, _ = g.render(X_TUCH + 130, lerp(1.0, 1.06, seg(T, T_KLOPF, T_FRAGE)), fy=520)
    if T >= T_WILL:
        confetti(img, T, T_WILL, gold=True, n=70)
        speech(img, W / 2 - 40, 200, "WILLKOMMEN IM\nTEAM, BRUDER.", T - T_WILL, size=60, tail=(-1, 1))
    elif T >= T_KLOPF + 0.9:
        burst(img, "KLOPF KLOPF", W / 2 - 120, 330, T - T_KLOPF - 0.9, size=52, col=(40, 40, 46),
              bg=(255, 255, 255), dur=1.4, angle=-6)
    return img


def sc_frage(T):
    img = Image.new("RGBA", (W, H), (30, 40, 70, 255))
    sunburst(img, T, (30, 40, 70), (50, 66, 110), cy=640)
    put(img, IM, dict(blink=blink(T, 2), gaze=(1, 0), mouth="smile"), W * 0.24, 1250, 700)
    put(img, DU, du_p(T, gaze=(0, 0), mouth="teeth"), W * 0.5, 1250, 620)
    put(img, KH, dict(blink=blink(T, 6), gaze=(-1, 0), mouth="smile"), W * 0.77, 1250, 720)
    if T >= T_FRAGE:
        pop_text(img, "HÄTTEST DU", W / 2, 170, T - T_FRAGE, 90, WHITE, 8)
        pop_text(img, "7x AUFGESTANDEN?", W / 2, 280, T - T_FRAGE - 0.3, 88, (255, 214, 40), 8, angle=-3)
    if T >= 110.36:
        chip(img, "WEN HÄTTEST DU ALS VERTEIDIGER?", W / 2, 420, 38, fill=WHITE, age=T - 110.36, angle=3)
    if T >= T_SCHREIB:
        chip(img, "SCHREIB'S IN DIE KOMMENTARE", W / 2, 520, 46, fill=RED, fg=WHITE, age=T - T_SCHREIB, angle=-3)
    D.cta_end(img, T, 999, T_SCHICK)
    return img


def sc_loop(T):
    img = roulette(T, loop=True)
    if T >= T_MORGEN:
        chip(img, "MORGEN · 5:00 UHR", W / 2, 1010, 50, age=T - T_MORGEN, angle=-3)
    if T > TOTAL - 0.25:
        flash(img, seg(T, TOTAL - 0.25, TOTAL) * 0.5)
    return img


SHOTS = [
    (0.0, "roulette", sc_roulette),
    (T_IM + 0.25, "im_card", sc_im_card),
    (T_UND, "roulette2", sc_roulette),
    (T_KH + 0.25, "kh_card", sc_kh_card),
    (T_MOM, "moment", sc_moment),
    (T_LIKE - 0.8, "like", sc_like),
    (T_DAG, "outside", sc_outside),
    (T_GYM, "gym", sc_gym),
    (T_PLOETZ, "stille", sc_stille),
    (T_TUER, "islam", sc_islam),
    (T_UM2, "keiner", sc_keiner),
    (T_TUER2, "khabib", sc_khabib),
    (T_R1, "runde", sc_runde),
    (T_ABER, "whisper", sc_whisper),
    (T_PACKT, "fall", sc_fall),
    (T_LACH, "lachen", sc_lachen),
    (T_JEDER, "test", sc_test),
    (T_KLOPF, "team", sc_team),
    (T_FRAGE, "frage", sc_frage),
    (T_PASS, "loop", sc_loop),
]
CUTS = [T_BRU, T_DREI, T_MANN, T_KH2, T_ECKE, T_FAELLT]


def shot_at(T):
    cur = SHOTS[0]
    for s in SHOTS:
        if T >= s[0]:
            cur = s
    return cur


RED_WORDS = {"greift", "verteidigt", "nein.", "fast.", "makhachev!", "nurmagomedov!", "trainer.", "wirklich?",
             "like", "folg", "ende,", "geplant", "dagestan.", "grad.", "neu.", "handtuch", "halle.", "stille.",
             "islams", "platz.", "jahren.", "tür", "jetzt!", "dir.", "papakha.", "khabib!", "trainer.", "takedown.",
             "matte.", "7.", "ohr.", "bein.", "fällt.", "still.", "lachen.", "zufall.", "getestet.", "bleiben.",
             "team,", "aufgestanden?", "kommentare", "klaut.", "nächste"}
FIX = {"-Macherchef!": " Makhachev!", "Habib": "Khabib", "Habib!": "Khabib!", "Umer?": "Umar?", "Connor?": "Conor?",
       "folgt": "folg", "bleibt": "bleib", "Machatchkala.": "Machatschkala.", "Papaker.": "Papakha.",
       "5": "5", "10": "zehn", "3": "drei", "2": "Zwei", "1.": "eins.", "7.": "sieben.", "Mal": "mal"}


def load_words():
    raw = json.load(open(os.path.join(C.WORK, "words.json")))
    out = []
    for w in raw:
        s = FIX.get(w["w"], w["w"])
        if s.startswith(" "):
            out[-1]["w"] += s
            out[-1]["t1"] = w["e"]
            continue
        if out and s.startswith("-"):
            out[-1]["w"] += s
            out[-1]["t1"] = w["e"]
            continue
        out.append({"w": s, "t0": w["s"], "t1": w["e"]})
    for o in out:
        o["red"] = o["w"].lower() in RED_WORDS or o["w"].lower().strip(",.!?") in {"islam", "khabib", "islam makhachev"}
    return out


def caption_y(name):
    return {"roulette": 548, "roulette2": 548, "loop": 548, "im_card": 1040, "kh_card": 1080, "moment": 1150,
            "like": 1150, "outside": 1120, "whisper": 1150, "test": 960, "frage": 1150, "gym": 140,
            "runde": 1110, "fall": 1110, "lachen": 1110, "team": 1110}.get(name, 905)


# ------------------------------------------------------------------ Kamera
def build_cam():
    cam = fx.Cam(W, H)
    prev = None
    for i in range(int(T_IM * FPS) + 2):
        T = i / FPS
        cell = math.floor(top_pos(T) + 0.5)
        if prev is not None and cell != prev and T > 2.0:
            cam.punch(T, 0.02, 0.1)
        prev = cell
    for t, s in ((T_TY, 0.6), (T_NEIN1, 0.9), (T_MC, 0.6), (T_FAST1, 0.7), (T_IM, 1.2), (T_UM, 0.6), (T_NEIN2, 0.9),
                 (T_US, 0.6), (T_FAST2, 0.7), (T_KH, 1.2), (T_MOM, 0.8), (T_TRAINER, 0.7), (T_WEM, 1.0), (T_LIKE, 0.6),
                 (T_BLEIB, 0.6), (T_DAG, 0.8), (T_UHR, 0.5), (T_GRAD, 0.5), (T_TUCH, 0.6), (T_STILLE, 1.0),
                 (T_PLATZ, 1.0), (T_TUER, 1.4), (T_W1, 0.6), (T_W2, 0.7), (T_W3, 1.2), (T_KEINER, 0.6),
                 (T_TUER2 + 0.9, 1.2), (T_KH2, 1.4), (T_ICH, 0.6), (T_TD1, 1.8), (T_TD2, 1.6), (T_TD3, 1.6),
                 (T_TD7, 2.0), (T_ABER, 0.7), (T_PACK, 0.7), (T_FAELLT, 2.0), (T_STILL, 0.8), (T_ZUFALL, 1.2),
                 (T_WER, 0.8), (T_WILL, 0.9), (T_FRAGE, 0.7), (T_SCHREIB, 0.7), (T_PASS, 0.8), (T_MORGEN, 0.6)):
        cam.hit(t, s)
    for t in (T_IM, T_KH, T_W3, T_KH2, T_TD7, T_FAELLT):
        cam.pulse(t, a=0.4, dur=0.5)
    for t in (T_TUER, T_TUER2 + 0.9, T_TD1, T_TD7, T_FAELLT):
        cam.shake(t, 16, 0.5)
    for t0, name, fn in SHOTS[1:]:
        if name not in ("im_card", "kh_card", "roulette2"):
            cam.whip(t0, 70)
    for t in CUTS:
        cam.whip(t, 50)
    return cam


def render_frame(args):
    try:
        i, dst = args
        if os.path.exists(dst):
            return
        T = i / FPS
        t0, name, fn = shot_at(T)
        img = fn(T)
        if img.mode != "RGBA":
            img = img.convert("RGBA")
        img = CAM.apply(img, T)
        if name not in ("im_card", "kh_card", "test"):
            C.captions(img, GROUPS, T, y=caption_y(name), size=58 if name.startswith("roulette") else 62)
        KC.parody(img)
        KC.grade(img, i).save(dst, compress_level=1)
    except Exception:
        import traceback
        print("FEHLER bei", args[0] / FPS, traceback.format_exc()[-1500:], flush=True)


def init(work):
    global GROUPS, CAM
    C.WORK = work
    GROUPS = C.caption_groups(load_words())
    CAM = build_cam()


# ------------------------------------------------------------------ Ton
def audio(work):
    sys.path.insert(0, os.path.join(ROOT, "boxer_roulette"))
    import audio as A
    KS = _load("khsfx", os.path.join(ROOT, "khabib", "sfx.py"))
    SR = A.SR
    n = int(TOTAL * SR)
    sfx = np.zeros(n)

    def add(sig, t, g=1.0):
        i = int(t * SR)
        m = min(len(sig), n - i)
        if m > 0 and i >= 0:
            sfx[i:i + m] += sig[:m] * g

    def slam():
        p_, t_ = A.punch(), KS.thud()
        m = max(len(p_), len(t_))
        return np.pad(p_, (0, m - len(p_))) * 0.8 + np.pad(t_, (0, m - len(t_))) * 0.6

    def ding():
        x = np.arange(int(1.4 * SR)) / SR
        return sum(np.sin(2 * np.pi * f * x) * np.exp(-x * 3) * a for f, a in ((1320, 0.4), (1980, 0.25)))

    for fn_pos, t_end in ((top_pos, T_IM), (lambda T: bot_pos(T), T_KH)):
        last = None
        t = 0.0 if fn_pos is top_pos else T_UND
        while t < t_end:
            c = int(fn_pos(t) + 0.5)
            if c != last:
                add(A.tick(), t, 0.5)
                last = c
            t += 1 / 400
    for t in (T_IM, T_KH):
        add(ding(), t, 0.9)
        add(A.boom(40, 1.4), t, 0.7)
    for t in (T_NEIN1, T_NEIN2, T_FAST1, T_FAST2):
        add(A.stamp_hit(), t, 0.7)
    add(A.boom(34, 1.6), T_MOM, 0.5)
    add(ding(), T_LIKE, 0.6)
    add(A.stamp_hit(), T_FOLG + 0.6, 0.7)
    add(KS.wind(T_GYM - T_DAG), T_DAG, 0.5)
    add(A.stamp_hit(), T_STILLE, 0.6)
    add(KS.heartbeat(4, 70, 0.7), T_STILLE + 0.3)
    add(slam(), T_PLATZ, 0.7)
    add(slam(), T_TUER, 0.9)
    for t in (T_W1, T_W2, T_W3):
        add(A.stamp_hit(), t, 0.7)
    add(slam(), T_TUER2 + 0.9, 0.9)
    add(A.boom(40, 1.4), T_KH2, 0.8)
    add(A.bell(), T_R1, 0.7)
    for t in TDS:
        add(slam(), t, 1.0)
        add(A.boom(44, 1.0), t, 0.5)
    for k in range(4):
        add(KS.thud(), T_TD7 - 0.7 + k * 0.18, 0.6)
    add(KS.heartbeat(3, 80, 0.6), T_ABER + 0.2)
    add(A.whoosh(0.5), T_PACKT + 0.2, 0.7)
    add(slam(), T_FAELLT, 1.1)
    add(A.boom(40, 1.4), T_FAELLT, 0.8)
    add(A.stamp_hit(), T_ZUFALL, 0.7)
    for t in (T_JEDER, T_TEST, T_WER):
        add(A.stamp_hit(), t, 0.5)
    add(ding(), T_WILL, 0.8)
    add(A.crowd(3.0, 0.6), T_WILL)
    add(ding(), T_SCHREIB, 0.6)
    mus = A.music(TOTAL)
    xx = np.arange(n) / SR
    g = np.full(n, 0.40)
    g = np.where((xx >= T_PLOETZ) & (xx < T_TUER), 0.18, g)
    g = np.where((xx >= T_ABER) & (xx < T_PACKT), 0.2, g)
    g = np.where((xx >= T_STILL) & (xx < T_LACH), 0.15, g)
    g *= np.minimum(1, (TOTAL - xx) / 1.2)
    out = np.tanh((sfx * 0.85 + mus * g) * 0.95) * 0.85
    data = (np.stack([out, out], 1) * 32767).astype(np.int16)
    with wave.open(os.path.join(work, "music_sfx.wav"), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())
    print("music_sfx.wav")


def main():
    work = sys.argv[1]
    C.WORK = work
    if sys.argv[2] == "--audio":
        audio(work)
        return
    dst = sys.argv[2]
    args = sys.argv[3:]
    jobs = int(args[args.index("--jobs") + 1]) if "--jobs" in args else 4
    if "--frames" in args:
        fl = [int(round(float(x) * FPS)) for x in args[args.index("--frames") + 1].split(",")]
    else:
        fl = list(range(int(TOTAL * FPS)))
    os.makedirs(dst, exist_ok=True)
    todo = [(i, os.path.join(dst, f"f{i:05d}.png")) for i in fl]
    with Pool(jobs, initializer=init, initargs=(work,)) as p:
        p.map(render_frame, todo, chunksize=4)
    print(f"{len(todo)} Frames")


if __name__ == "__main__":
    main()
