"""Komponiert alle Frames für „Wer nervt dich? Wer rettet dich?“ – Ronaldo im Fitnessstudio.

  python compose.py <work> <outframes> [--range a b] [--frames t1,t2,...] [--jobs N]

Flacher 2D-Comic-Look wie das Kassen-Video (Bausteine kommen aus kasse_mcgregor_khabib/compose.py):
Doppel-Roulette, Namenskarten, Kreisliga-Gag, Fitnessstudio mit Spiegelwand, Hantelbank, Theke und
Sauna, SIUUU-Sprünge mit Drehung, Spiegel-Verteilung 8:5, Gymnastikball-Roller bis auf den Parkplatz.
Alle Figuren sind Karikaturen (Parodie).
"""
import importlib.util
import json
import math
import os
import random
import sys
from multiprocessing import Pool

from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, HERE)


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


KK = _load("kkcompose", os.path.join(ROOT, "kasse_mcgregor_khabib", "compose.py"))
import chars as CH  # noqa: E402

D, C, P, FM, fx = KK.D, KK.C, KK.P, KK.FM, KK.fx
W, H, FPS = C.W, C.H, C.FPS
RED, WHITE, OUT = C.RED, C.WHITE, P.OUT
YEL = (255, 214, 40)
TOTAL = 113.6
seg, ease, ease_out, lerp, clamp = C.seg, C.ease, C.ease_out, C.lerp, C.clamp
font, flash, glow_spot, confetti = C.font, C.flash, C.glow_spot, C.confetti
burst, pop_text, chip, speech, sweat, qmark = KK.burst, KK.pop_text, KK.chip, KK.speech, KK.sweat, KK.qmark
arrow_label, view, blink = KK.arrow_label, KK.view, KK.blink
GROUPS = None
CAM = None

RON, RON_SHIRT, RON_SAD, MESSI, MONI, DU = CH.RON, CH.RON_SHIRT, CH.RON_SAD, CH.MESSI, CH.MONI, CH.DU


# ------------------------------------------------------------------ Figur zeichnen (mit Drehung in der Luft)
def put(img, sp, pose, x, y, h, xs=1.0, rot=0.0, alpha=1.0, tint=None):
    if abs(xs - 1.0) < 1e-3 and not rot:
        return KK.put(img, sp, pose, x, y, h, alpha=alpha, tint=tint)
    im, (fx_, fy_), hands = KK.sprite(sp, pose, h, tint)
    w0 = im.width
    w2 = max(2, int(w0 * abs(xs)))
    im = im.resize((w2, im.height), Image.BICUBIC)
    fx2 = fx_ * w2 / max(1, w0)
    if xs < 0:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
        fx2 = w2 - fx2
    if alpha < 1:
        im.putalpha(im.split()[3].point(lambda v: int(v * alpha)))
    if rot:
        R = int(max(im.size) * 1.1)
        can = Image.new("RGBA", (2 * R, 2 * R), (0, 0, 0, 0))
        can.paste(im, (int(R - fx2), int(R - fy_)))
        can = can.rotate(rot, resample=Image.BICUBIC, center=(R, R))
        img.alpha_composite(can, (int(x - R), int(y - R)))
    else:
        img.alpha_composite(im, (int(round(x - fx2)), int(round(y - fy_))))
    return {}


# ------------------------------------------------------------------ Roulette
def _mbappe():
    return P.spec(skin=P.SKIN["brown"], hair="buzz", hair_col=(20, 16, 14), top="tshirt", top_col=(30, 40, 110),
                  sleeve="short", bottom="shorts", bottom_col=(250, 250, 250), height=1.78, mouth="teeth",
                  name="mbappe")


def _ramos():
    return P.spec(skin=(214, 170, 130), hair="bun", hair_col=(40, 30, 24), beard="trim", beard_col=(50, 38, 30),
                  top="tshirt", top_col=(250, 250, 250), sleeve="short", bottom="shorts", bottom_col=(250, 250, 250),
                  height=1.84, build=1.05, mouth="flat", brows="angry", name="ramos")


NACHBAR = P.spec(skin=P.SKIN["light"], hair="short", hair_col=(120, 90, 60), top="shirt", top_col=(200, 220, 240),
                 sleeve="short", bottom="pants", bottom_col=(90, 80, 70), belly=True, height=1.75, build=1.1,
                 mouth="smile", name="nachbar")
TOP_CELLS = [("HAALAND", CH.HAALAND, "ISST ROH"), ("NEYMAR", CH.NEYMAR, "FÄLLT UM"),
             ("MBAPPÉ", _mbappe(), "RENNT WEG"), ("ZLATAN", CH.ZLATAN, "IST ZLATAN"),
             ("RAMOS", _ramos(), "ROTE KARTE"), ("RONALDO", RON, "SIUUU")]
BOT_CELLS = [("OPA HEINZ", CH.OPA, "HAT EINEN STOCK"), ("NEUER", CH.NEUER, "HÄLT ALLES"),
             ("COACH KEVIN", CH.COACH, "NUR BIZEPS"), ("KROOS", CH.KROOS, "PASST NUR"),
             ("DEIN NACHBAR", NACHBAR, "GRILLT"), ("MONI", MONI, "THEKE SEIT 1998")]
NT, NB = len(TOP_CELLS), len(BOT_CELLS)
TOP_KEYS = [(3.7, 4.7, NT + 1), (6.6, 7.28, NT + 3), (10.1, 11.16, 2 * NT + 5)]
BOT_KEYS = [(13.3, 14.56, NB + 1), (15.5, 16.22, NB + 3), (17.0, 17.98, 2 * NB + 5)]
TOP_Y, BOT_Y = 95, 695


def keyed(T, keys, idle0=-0.2):
    pos = idle0 + 0.3 * min(T, keys[0][0])
    for t0, t1, target in keys:
        if T < t0:
            return pos
        pos = lerp(pos, target, ease_out(seg(T, t0, t1), 2.6))
    return pos


def top_pos(T):
    return keyed(T, TOP_KEYS)


def bot_pos(T):
    return keyed(T, BOT_KEYS)


def roulette(T):
    img = Image.new("RGBA", (W, H), (10, 12, 20, 255))
    if T < 1.7:
        top_dim, bot_dim, lit_t, lit_b = 0.0, 0.55, 1.0, 0.0
    elif T < 3.7:
        top_dim, bot_dim, lit_t, lit_b = 0.0, 0.0, 0.0, 1.0
    elif T < 13.2:
        top_dim, bot_dim, lit_t, lit_b = 0.0, 0.5, 1.0, 0.0
    else:
        top_dim, bot_dim, lit_t, lit_b = 0.35, 0.0, 0.0, 1.0
    landed_t = 5 if T >= 11.16 else None
    landed_b = 5 if T >= 17.98 else None
    KK.title_row(img, 22, "WER ", "NERVT", " DICH?", (235, 40, 45), top_dim)
    KK.strip(img, TOP_CELLS, top_pos(T), TOP_Y, top_dim, landed_t, lit_t)
    KK.title_row(img, 622, "WER ", "RETTET", " DICH?", YEL, bot_dim)
    KK.strip(img, BOT_CELLS, bot_pos(T), BOT_Y, bot_dim, landed_b, lit_b)
    cyt, cyb = TOP_Y + 200, BOT_Y + 200
    if 5.5 <= T < 6.6:
        burst(img, "FÄLLT UM!", W / 2, cyt, T - 5.5, size=78, dur=1.1)
    if 8.16 <= T < 10.0:
        burst(img, "ZLATAN!", W / 2, cyt, T - 8.16, size=84, col=(40, 40, 46), bg=(255, 255, 255), dur=1.8)
    if 10.02 <= T < 10.6:
        burst(img, "NEIN!", W / 2, cyt, T - 10.02, size=96, dur=0.6)
    if 15.3 <= T < 15.9:
        burst(img, "NEIN!", W / 2, cyb, T - 15.3, size=96, dur=0.6)
    if 16.98 <= T < 17.5:
        burst(img, "FAST!", W / 2, cyb, T - 16.98, size=90, col=(40, 40, 46), bg=(255, 255, 255), dur=0.5)
    if T >= 17.98:
        confetti(img, T, 17.98, gold=True, n=60)
    if 11.16 <= T < 11.4:
        flash(img, 0.5 * (1 - seg(T, 11.16, 11.4)))
    return img


def sc_roulette(T):
    return roulette(T)


def sc_ron_card(T):
    img = KK.card(T, 11.3, RON, dict(blink=blink(T, 2), mouth="grin"), (30, 90, 60), (46, 120, 80),
                  "CRISTIANO", "RONALDO", 11.3, 11.86)
    if T >= 12.4:
        chip(img, "SIUUU", W / 2, 1010, 54, age=T - 12.4, angle=-4)
    return img


def sc_moni_card(T):
    img = KK.card(T, 17.98, MONI, dict(blink=blink(T, 4), mouth="flat"), (200, 40, 70), (230, 70, 96),
                  "MONI", "TRAINERIN", 17.98, 18.72, col2=YEL)
    if T >= 19.62:
        chip(img, "SEIT 1998 AN DER THEKE", W / 2, 1010, 42, age=T - 19.62, angle=-3)
    return img


def sc_messi_card(T):
    return KK.card(T, 71.95, MESSI, dict(blink=blink(T, 7), mouth="flat"), (60, 120, 190), (100, 160, 220),
                   "LIONEL", "MESSI", 71.98, 72.48, col2=WHITE)


# ------------------------------------------------------------------ Kreisliga-Gag
def sc_kreisliga(T):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    d = ImageDraw.Draw(img)
    for y in range(H):
        k = y / H
        d.line([(0, y), (W, y)], fill=(int(70 + 40 * k), int(80 + 30 * k), int(100 + 10 * k)))
    d.rectangle([0, 700, W, H], fill=(166, 84, 58))
    r = random.Random(3)
    for i in range(140):
        x, y = r.uniform(0, W), r.uniform(705, H)
        d.ellipse([x - 3, y - 2, x + 3, y + 2], fill=(140, 66, 46))
    for i in range(6):
        x, y = r.uniform(40, W - 40), r.uniform(900, 1250)
        d.ellipse([x - 60, y - 14, x + 60, y + 14], fill=(110, 80, 70))
    d.line([(0, 820), (W, 790)], fill=(235, 235, 225), width=6)
    # Zaun + Schild
    for x in range(0, W, 30):
        d.line([(x, 560), (x, 700)], fill=(90, 96, 104), width=3)
    d.line([(0, 560), (W, 560)], fill=(90, 96, 104), width=4)
    d.rounded_rectangle([40, 470, 330, 560], radius=8, fill=(250, 250, 250), outline=OUT, width=4)
    f = font("anton", 44)
    d.text((60, 480), "KREISLIGA C", font=f, fill=(30, 110, 60))
    # schiefes Tor
    d.line([(420, 820), (440, 600), (700, 615), (690, 830)], fill=(240, 240, 240), width=10)
    for k in range(6):
        d.line([(440 + k * 45, 605 + k * 2), (430 + k * 45, 825)], fill=(200, 200, 200), width=2)
    # Bratwurststand
    d.rectangle([520, 380, 720, 520], fill=(200, 60, 50), outline=OUT, width=4)
    f2 = font("anton", 30)
    d.text((540, 400), "BRATWURST", font=f2, fill=WHITE)
    d.text((560, 440), "2,50 €", font=f2, fill=YEL)
    # Du im matschigen Trikot
    k = ease_out(seg(T, 22.2, 22.6))
    pose = dict(blink=False, mouth="frown", brows="sad", la=(10, -6), ra=(10, -6))
    sp = dict(DU, top="tshirt", top_col=(140, 140, 150), sleeve="short", name="du_kreis")
    put(img, sp, pose, W / 2 - 60, lerp(1400, 1180, k), 620)
    d = ImageDraw.Draw(img)
    for i in range(10):
        x = W / 2 - 60 + r.uniform(-90, 90)
        y = r.uniform(900, 1150)
        d.ellipse([x - 12, y - 8, x + 12, y + 8], fill=(120, 70, 50))
    # Regen
    for i in range(70):
        rr = random.Random(i)
        x = (rr.uniform(0, W) + T * 80) % W
        y = (rr.uniform(0, H) + T * 1400) % H
        d.line([(x, y), (x - 6, y + 26)], fill=(200, 220, 255, 150), width=2)
    if T >= 22.8:
        pop_text(img, "DU BIST AB HEUTE", W / 2, 160, T - 22.8, 74, WHITE, 7)
    if T >= 24.46:
        pop_text(img, "KREISLIGA", W / 2, 270, T - 24.46, 128, (60, 200, 100), 9, angle=-4)
    return img


# ------------------------------------------------------------------ Fitnessstudio (Welt 2400 x 1280)
GW = 2400
FLOOR = 1180
WALL_Y = 800
GPH = 560
FACE_Y = FLOOR - 0.86 * GPH
X_SAUNA, X_MIRROR0, X_MIRROR1, X_BENCH, X_THEKE, X_DOOR = 250, 900, 1700, 1180, 2000, 2300
_BG = {}


def ghgt(sp):
    return GPH * sp["height"] / 1.8


def dumbbell(d, cx, cy, s=1.0, label="10 KG"):
    d.rounded_rectangle([cx - 50 * s, cy - 6 * s, cx + 50 * s, cy + 6 * s], radius=3, fill=(160, 160, 170),
                        outline=OUT, width=3)
    for sx in (-1, 1):
        d.rounded_rectangle([cx + sx * 34 * s - 12 * s, cy - 28 * s, cx + sx * 34 * s + 12 * s, cy + 28 * s],
                            radius=int(4 * s), fill=(40, 40, 46), outline=OUT, width=3)
        d.rounded_rectangle([cx + sx * 52 * s - 8 * s, cy - 20 * s, cx + sx * 52 * s + 8 * s, cy + 20 * s],
                            radius=int(3 * s), fill=(40, 40, 46), outline=OUT, width=3)
    if label:
        f = font("anton", int(18 * s))
        tw = d.textlength(label, font=f)
        d.text((cx - tw / 2, cy - 40 * s - f.size), label, font=f, fill=YEL, stroke_width=3, stroke_fill=OUT)


def bench(d, cx, by):
    d.rounded_rectangle([cx - 170, by - 130, cx + 170, by - 96], radius=12, fill=(30, 30, 34), outline=OUT, width=4)
    for sx in (-1, 1):
        d.rectangle([cx + sx * 130 - 8, by - 96, cx + sx * 130 + 8, by], fill=(150, 150, 160), outline=OUT, width=3)
        d.rectangle([cx + sx * 150 - 30, by - 8, cx + sx * 150 + 30, by], fill=(150, 150, 160), outline=OUT, width=3)
    d.rectangle([cx + 150, by - 330, cx + 164, by - 96], fill=(150, 150, 160), outline=OUT, width=3)
    d.rectangle([cx - 164, by - 330, cx - 150, by - 96], fill=(150, 150, 160), outline=OUT, width=3)
    d.rounded_rectangle([cx - 230, by - 342, cx + 230, by - 330], radius=4, fill=(190, 190, 200), outline=OUT,
                        width=3)
    for sx in (-1, 1):
        d.ellipse([cx + sx * 205 - 22, by - 400, cx + sx * 205 + 22, by - 272], fill=(40, 40, 46), outline=OUT,
                  width=4)


def bg_gym():
    if "gym" in _BG:
        return _BG["gym"]
    im = Image.new("RGBA", (GW, H), (52, 58, 76, 255))
    d = ImageDraw.Draw(im)
    for x in range(0, GW, 120):
        d.line([(x, 120), (x, WALL_Y)], fill=(58, 64, 84), width=3)
    d.rectangle([0, 0, GW, 120], fill=(30, 32, 40))
    for x in range(40, GW, 200):
        d.rounded_rectangle([x, 40, x + 140, 60], radius=8, fill=(240, 250, 255))
    d.rectangle([0, WALL_Y - 40, GW, WALL_Y - 22], fill=YEL)
    for y in range(WALL_Y, H, 70):
        for x in range(0, GW, 70):
            c = (44, 46, 54) if ((x + y) // 70) % 2 else (50, 52, 60)
            d.rectangle([x, y, x + 70, y + 70], fill=c)
    d.line([(0, WALL_Y), (GW, WALL_Y)], fill=OUT, width=4)
    # Sauna-Fassade
    d.rectangle([60, 200, 470, WALL_Y], fill=(178, 116, 64), outline=OUT, width=5)
    for x in range(60, 470, 34):
        d.line([(x, 200), (x, WALL_Y)], fill=(150, 96, 52), width=3)
    d.rounded_rectangle([140, 140, 380, 200], radius=10, fill=(250, 250, 250), outline=OUT, width=4)
    f = font("anton", 42)
    tw = d.textlength("SAUNA 2", font=f)
    d.text((260 - tw / 2, 144), "SAUNA 2", font=f, fill=(178, 90, 40))
    # Poster + Hantelablage
    d.rectangle([540, 220, 820, 520], fill=(220, 40, 60), outline=OUT, width=5)
    f2 = font("anton", 52)
    for j, s in enumerate(("NO PAIN", "NO GAIN")):
        tw = d.textlength(s, font=f2)
        d.text((680 - tw / 2, 270 + j * 90), s, font=f2, fill=WHITE, stroke_width=3, stroke_fill=OUT)
    d.rectangle([520, 690, 840, 720], fill=(120, 124, 134), outline=OUT, width=3)
    for i in range(5):
        dumbbell(d, 560 + i * 65, 670, 0.55, None)
    # Spiegelwand
    n = 5
    mw = (X_MIRROR1 - X_MIRROR0) / n
    for i in range(n):
        x0 = X_MIRROR0 + i * mw
        d.rectangle([x0 + 6, 200, x0 + mw - 6, 760], fill=(170, 210, 230), outline=(200, 205, 215), width=8)
        d.line([(x0 + 30, 260), (x0 + 80, 210)], fill=(230, 245, 255), width=6)
        d.line([(x0 + 30, 320), (x0 + 120, 230)], fill=(230, 245, 255), width=3)
    # Schild über der Theke
    d.rounded_rectangle([1790, 250, 2220, 420], radius=12, fill=(250, 250, 250), outline=OUT, width=5)
    f3 = font("anton", 40)
    for j, s in enumerate(("GERÄTE NACH 10 MIN.", "FREIGEBEN!")):
        tw = d.textlength(s, font=f3)
        d.text((2005 - tw / 2, 270 + j * 62), s, font=f3, fill=(200, 30, 40))
    # Drehtür / Glasfront
    d.rectangle([2250, 180, GW, WALL_Y], fill=(150, 200, 225), outline=OUT, width=5)
    d.line([(2325, 180), (2325, WALL_Y)], fill=OUT, width=4)
    d.rounded_rectangle([2260, 120, 2390, 175], radius=8, fill=(40, 140, 80), outline=OUT, width=3)
    f4 = font("anton", 34)
    d.text((2272, 124), "EINGANG", font=f4, fill=WHITE)
    _BG["gym"] = im
    return im


def theke(d):
    d.rectangle([1800, 880, 2210, FLOOR + 10], fill=(60, 60, 70), outline=OUT, width=5)
    d.rectangle([1780, 860, 2230, 892], fill=(200, 40, 70), outline=OUT, width=5)
    for x in range(1830, 2200, 60):
        d.line([(x, 900), (x, FLOOR)], fill=(70, 70, 82), width=3)
    for i, col in enumerate(((240, 140, 180), (140, 90, 60), (250, 250, 250))):
        x = 1840 + i * 60
        d.rounded_rectangle([x, 790, x + 40, 862], radius=8, fill=col, outline=OUT, width=3)
        d.rectangle([x + 4, 778, x + 36, 792], fill=(40, 40, 46), outline=OUT, width=2)
    # Klingel
    d.ellipse([2130, 846, 2190, 866], fill=(120, 120, 130), outline=OUT, width=3)
    d.chord([2136, 820, 2184, 868], 180, 360, fill=(230, 190, 60), outline=OUT, width=3)
    d.ellipse([2154, 812, 2166, 824], fill=(230, 190, 60), outline=OUT, width=2)


class Gym:
    def __init__(self, T):
        self.T = T
        self.w = bg_gym().copy()
        self.back = []     # hinter der Theke
        self.people = []   # im Raum
        self.front = []
        self.items = []
        self.show_bench = True

    def person(self, sp, pose, x, y=FLOOR, xs=1.0, rot=0.0, scale=1.0, alpha=1.0, tint=None):
        self.people.append((sp, pose, x, y, ghgt(sp) * scale, xs, rot, alpha, tint))

    def render(self, cx, z, fy=470):
        w = self.w
        d = ImageDraw.Draw(w)
        for fn in self.back:
            fn(w)
        theke(ImageDraw.Draw(w))
        if self.show_bench:
            bench(ImageDraw.Draw(w), X_BENCH, FLOOR - 30)
        for fn in self.items:
            fn(w)
        for sp, pose, x, y, h, xs, rot, alpha, tint in sorted(self.people, key=lambda c: c[3]):
            put(w, sp, pose, x, y, h, xs, rot, alpha, tint)
        for fn in self.front:
            fn(w)
        del d
        cy = FACE_Y - fy / z + H / (2 * z)
        img, to_s = view(w, cx, cy, z)
        return img, to_s


def moni_back(T, pose=None):
    p = pose or dict(blink=blink(T, 4), mouth="flat")

    def fn(w):
        put(w, MONI, p, X_THEKE + 20, FLOOR - 30, ghgt(MONI))
    return fn


LIFTERS = [P.spec(skin=sk, hair=hr, hair_col=hc, top="tank", top_col=tc, bottom="shorts", bottom_col=(30, 30, 36),
                  height=1.8, build=1.08, mouth="flat", name=f"lifter{i}")
           for i, (sk, hr, hc, tc) in enumerate(((P.SKIN["light"], "buzz", (60, 40, 30), (230, 120, 40)),
                                                (P.SKIN["brown"], "short", (20, 16, 14), (60, 170, 120)),
                                                (P.SKIN["pale"], "short", (200, 160, 90), (150, 80, 190))))]


def lifters(g, T, n=3):
    xs = (560, 760, 1550)[:n]
    for i, x in enumerate(xs):
        sp = LIFTERS[i]
        up = 0.5 + 0.5 * math.sin(T * 3 + i)
        g.person(sp, dict(blink=blink(T, i), la=(lerp(20, 150, up), 15),
                                                       ra=(lerp(20, 150, up), 15)), x, FLOOR - 60, scale=0.82)


def sc_gym_intro(T):
    g = Gym(T)
    g.back.append(moni_back(T))
    lifters(g, T)
    g.person(DU, dict(blink=blink(T, 1), gaze=(1, 0)), X_BENCH - 330)
    if T < 29.8:
        cx, z = lerp(500, 1300, ease(seg(T, 25.8, 29.6))), 1.0
    else:
        k = ease_out(seg(T, 29.88, 30.3))
        cx, z = lerp(1300, 1000, k), lerp(1.0, 1.3, k)
    img, to_s = g.render(cx, z)
    if T >= 25.8:
        chip(img, "MONTAG · 18:00 · BRUSTTAG", W / 2, 210, 44, age=T - 25.8, angle=-3)
    if T >= 30.92:
        x, y = to_s(X_BENCH, FLOOR - 400)
        arrow_label(img, "HANTELBANK", x, y, T - 30.92)
    elif T >= 29.88:
        x, y = to_s(X_BENCH - 330, FLOOR - ghgt(DU))
        arrow_label(img, "DU", x, y - 10, T - 29.88)
    return img


def sc_enter(T):
    g = Gym(T)
    g.back.append(moni_back(T, dict(blink=blink(T, 4), mouth="o", gaze=(1, 0))))
    k = ease_out(seg(T, 33.6, 34.3))
    xr = lerp(2600, 1950 - 200, k)
    walk = round(math.sin(T * 12) * 4) / 4 if k < 1 else 0.0
    g.person(RON_SHIRT, dict(blink=blink(T, 2), gaze=(-1, 0), mouth="grin", walk=walk), xr)
    g.person(DU, dict(blink=False, gaze=(1, 0), mouth="o" if T > 33.6 else "flat"), X_BENCH - 330)
    door_open = seg(T, 32.46, 33.0)
    if door_open > 0:
        g.front.append(lambda w: glow_spot(w, 2320, 480, 420, (255, 250, 220), 0.6 * door_open))
    img, to_s = g.render(lerp(2000, 1850, k), 1.15)
    if T >= 34.3:
        C.name_plate(img, "CRISTIANO", "RONALDO", T - 34.3, y=330, dur=1.6, size=58)
    if 33.42 <= T < 34.3:
        burst(img, "TÜR AUF!", W / 2, 260, T - 33.42, size=70, col=(40, 40, 46), bg=(255, 255, 255), dur=0.9)
    return img


def siu_pose(T, t_jump, dur=1.0):
    """SIUUU-Sprung: Anlauf, Sprung mit halber Drehung, Landung mit gespreizten Armen."""
    u = (T - t_jump) / dur
    if u < 0:
        return dict(), 0.0, 1.0
    if u < 0.55:
        k = u / 0.55
        lift = math.sin(k * math.pi) * 1.0
        xs = math.cos(k * math.pi)
        return dict(la=(150, 10), ra=(150, 10), mouth="o", blink=False), lift, xs if abs(xs) > 0.15 else 0.15
    return dict(la=(118, 2), ra=(118, 2), mouth="o", blink=False, brows="angry"), 0.0, 1.0


def sc_mirror(T):
    """Shirt aus, vor alle Spiegel, SIUUU nach jeder Wiederholung, Studio wackelt."""
    g = Gym(T)
    g.back.append(moni_back(T, dict(blink=blink(T, 4), mouth="flat", gaze=(-1, 0))))
    shirt_off = T >= 36.5
    sp = RON if shirt_off else RON_SHIRT
    xr = 1300
    pose = dict(blink=blink(T, 2), gaze=(1, 0), mouth="grin")
    if 36.14 <= T < 36.6:
        k = seg(T, 36.14, 36.6)
        pose["la"] = (lerp(6, 160, k), 10)
        pose["ra"] = (lerp(6, 160, k), 10)
    lift = 0.0
    xs = 1.0
    if T >= 37.46 and T < 39.3:
        pose.update(la=(150, -150), ra=(150, -150), mouth="grin")   # Bizeps-Pose
    if T >= 39.3:
        rep = seg(T, 39.3, 40.9)
        a = abs(math.sin(rep * math.pi * 2))
        pose.update(ra=(lerp(10, 40, a), lerp(-10, -140, a)))
        sp_pose, lift, xs = siu_pose(T, 40.9, 1.0)
        pose.update(sp_pose)
    # Spiegelbilder
    if T >= 37.46:
        for i, mx in enumerate((990, 1150, 1450, 1610)):
            g.back.append(lambda w, mx=mx: put(w, sp, dict(pose), mx, 760, ghgt(sp) * 0.75, alpha=0.38,
                                               tint=(0.75, 0.9, 1.05)))
    g.person(sp, pose, xr, FLOOR - lift * 380, xs=xs)
    g.person(DU, dict(blink=blink(T, 1), gaze=(1, 0), mouth="o" if T > 41.3 else "flat"), 860)
    if 36.4 <= T < 37.4:
        k = seg(T, 36.4, 37.4)
        g.front.append(lambda w: KK.paste_rot(w, shirt_sprite(), lerp(xr, xr - 500, k),
                                              lerp(FLOOR - 450, FLOOR - 650, k) + 900 * k * k, rot=k * 500))
    wob = 0.0
    if 41.36 <= T < 43.6:
        wob = math.sin((T - 41.36) * 30) * 14 * (1 - seg(T, 41.36, 43.6))
    if T >= 42.06:
        for i, x in enumerate((640, 1650)):
            jump = abs(math.sin((T - 42.06) * 14 + i)) * 40 * (1 - seg(T, 42.06, 43.8))
            g.front.append(lambda w, x=x, jump=jump: dumbbell(ImageDraw.Draw(w), x, FLOOR - 40 - jump, 0.9))
    z = 1.15 if T < 37.4 else (1.25 if T < 39.3 else lerp(1.2, 1.3, seg(T, 39.3, 44.0)))
    cx = 1150 if T < 39.3 else 1120
    img, to_s = g.render(cx + wob, z, fy=470 + wob)
    if 37.46 <= T < 39.3:
        chip(img, "VOR ALLEN SPIEGELN", W / 2, 1010, 44, age=T - 37.46, angle=-3)
    if T >= 41.36:
        pop_text(img, "SIUUU!", W / 2, 260, T - 41.36, 140, YEL, 10, angle=-6, dur=1.6)
    if T >= 42.06:
        burst(img, "WACKEL!", 160, 640, T - 42.06, size=60, col=(40, 40, 46), bg=(255, 255, 255), dur=1.2,
              angle=8)
    return img


_SHIRT = {}


def shirt_sprite():
    if "s" not in _SHIRT:
        im = Image.new("RGBA", (220, 200), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.polygon([(40, 20), (90, 10), (110, 30), (130, 10), (180, 20), (215, 70), (175, 90), (170, 190),
                   (50, 190), (45, 90), (5, 70)], fill=(250, 250, 250), outline=OUT, width=5)
        _SHIRT["s"] = im
    return _SHIRT["s"]


def sc_steal(T):
    """Ronaldo nimmt dir die Bank und die 10-kg-Hanteln weg."""
    g = Gym(T)
    g.back.append(moni_back(T))
    k = ease_out(seg(T, 44.3, 44.8))
    du_x = lerp(X_BENCH - 60, X_BENCH - 300, k)
    g.person(DU, dict(blink=False, gaze=(1, 0), mouth="o" if T > 44.5 else "flat",
                      brows="sad" if T > 45.3 else "normal"), du_x)
    xr = lerp(X_BENCH + 420, X_BENCH + 40, k)
    hk = seg(T, 46.2, 46.8)
    pose = dict(blink=blink(T, 2), gaze=(-1, 0), mouth="grin")
    if T >= 46.6:
        up = 0.5 + 0.5 * math.sin((T - 46.6) * 9)
        pose.update(la=(lerp(10, 40, up), lerp(-10, -150, up)), ra=(lerp(10, 40, up), lerp(-10, -150, up)))
    g.person(RON, pose, xr)

    def dbs(w):
        d = ImageDraw.Draw(w)
        if T < 46.6:
            for i, x in enumerate((X_BENCH - 210, X_BENCH - 120)):
                xx = lerp(x, xr + (i * 2 - 1) * 90, ease_out(hk))
                yy = lerp(FLOOR - 30, FLOOR - 260, ease_out(hk))
                dumbbell(d, xx, yy, 0.8)
    g.front.append(dbs)
    img, to_s = g.render(X_BENCH - 150, 1.3)
    if T >= 46.6:
        hands_y = 600 + 0 * T
        up = 0.5 + 0.5 * math.sin((T - 46.6) * 9)
        d = ImageDraw.Draw(img)
        x, y = to_s(xr, FLOOR - ghgt(RON) * lerp(0.45, 0.82, up))
        del hands_y
        dumbbell(d, x - 105, y, 0.9)
        dumbbell(d, x + 105, y, 0.9)
    if T >= 44.9:
        burst(img, "MEINS!", W / 2 + 130, 240, T - 44.9, size=70, dur=1.0)
    if T >= 47.88:
        chip(img, "ZUM AUFWÄRMEN", W / 2, 1010, 50, age=T - 47.88, angle=-3)
    return img


def sc_theke(T):
    g = Gym(T)
    point = ease_out(seg(T, 50.4, 50.8))
    g.back.append(moni_back(T, dict(blink=blink(T, 4), mouth="flat", gaze=(0, 0),
                                    ra=(lerp(6, 150, point), lerp(-8, 10, point)))))
    k = ease(seg(T, 48.9, 49.8))
    g.person(DU, dict(blink=blink(T, 1), gaze=(1, 0), mouth="frown", walk=round(math.sin(T * 12) * 4) / 4 if k < 1
                      else 0.0), lerp(1400, 1680, k))
    if T < 51.2:
        img, to_s = g.render(lerp(1500, 1880, ease(seg(T, 48.9, 50.0))), 1.25)
    else:
        img, to_s = g.render(2005, lerp(1.6, 1.8, seg(T, 51.2, 54.5)), fy=820)
        if T >= 51.94:
            flash(img, 0.0)
    return img


def sc_ron_talk(T):
    g = Gym(T)
    laugh = 54.5 <= T < 55.8
    g.person(RON, dict(blink=blink(T, 2), mouth="teeth" if laugh else "grin", head_dy=round(math.sin(T * 22) * 2)
                       if laugh else 0, la=(150, -150), ra=(150, -150)), X_BENCH + 40)
    g.show_bench = True
    img, to_s = g.render(X_BENCH + 40, lerp(1.75, 1.85, seg(T, 54.5, 57.6)), fy=640)
    if laugh:
        burst(img, "HAHA!", 160, 260, T - 54.5, size=78, col=(40, 140, 80), bg=(255, 255, 255), dur=1.3,
              angle=-12)
    speech(img, W / 2, 200, "ICH BIN\nCRISTIANO RONALDO.", T - 55.92, size=52, tail=(-1, 1))
    return img


def sc_moni_talk(T):
    g = Gym(T)
    g.back.append(moni_back(T, dict(blink=blink(T, 4), mouth="flat" if T < 59.16 else "open")))
    img, to_s = g.render(X_THEKE + 20, lerp(2.0, 2.15, seg(T, 57.6, 60.9)), fy=700)
    speech(img, W / 2, 200, "UND ICH BIN DIE\nHAUSORDNUNG.", T - 59.16, size=54, tail=(1, 1))
    if T >= 59.94:
        C.stamp(img, "HAUSORDNUNG", W / 2, 1010, T - 59.94, size=54, angle=-6)
    return img


def sc_siu2(T):
    g = Gym(T)
    g.back.append(moni_back(T, dict(blink=blink(T, 4), mouth="frown")))
    pose = dict(blink=blink(T, 2), gaze=(1, 0), mouth="grin")
    rep = seg(T, 61.3, 62.6)
    a = abs(math.sin(rep * math.pi * 2))
    pose.update(ra=(lerp(10, 40, a), lerp(-10, -140, a)), la=(lerp(10, 40, a), lerp(-10, -140, a)))
    sp_pose, lift, xs = siu_pose(T, 62.9, 1.0)
    pose.update(sp_pose)
    g.person(RON, pose, X_BENCH + 40, FLOOR - lift * 380, xs=xs)
    g.person(DU, dict(blink=blink(T, 1), gaze=(1, 0), mouth="frown"), X_BENCH - 420)
    wob = math.sin((T - 63.36) * 30) * 14 * (1 - seg(T, 63.36, 64.14)) if T >= 63.36 else 0.0
    img, to_s = g.render(X_BENCH + wob, 1.2)
    if T < 63.36:
        x, y = to_s(X_BENCH + 40, FLOOR - ghgt(RON) - 20)
        chip(img, "NOCH EIN SATZ", W / 2, 1010, 46, age=T - 60.95, angle=-3)
    if T >= 63.36:
        pop_text(img, "SIUUU!", W / 2, 260, T - 63.36, 150, YEL, 10, angle=6, dur=0.9)
    return img


def sc_bell(T):
    g = Gym(T)
    press = ease_out(seg(T, 64.9, 65.12)) * (1 - seg(T, 65.25, 65.5))
    g.back.append(moni_back(T, dict(blink=False, mouth="flat" if T < 66.4 else "open", gaze=(1, 0),
                                    ra=(lerp(6, 50, press), lerp(-8, -30, press)))))
    img, to_s = g.render(lerp(2050, 2100, seg(T, 64.14, 67.8)), lerp(1.7, 1.9, seg(T, 64.14, 67.8)), fy=700)
    if T >= 65.12:
        burst(img, "DING!", W / 2 + 190, 760, T - 65.12, size=84, col=(40, 40, 46), bg=YEL, dur=1.0, angle=8)
    if T >= 66.5:
        pop_text(img, "SAUNA 2, BITTE!", W / 2, 240, T - 66.5, 96, YEL, 8, angle=-4)
    return img


def steam(img, T, t0, cx, cy, n=14, spread=260, a=200):
    if T < t0:
        return
    age = T - t0
    for i in range(n):
        r_ = random.Random(i)
        ph = (age * 0.35 + r_.random()) % 1.0
        x = cx + r_.uniform(-spread, spread) * (0.4 + ph)
        y = cy - ph * 380 + r_.uniform(-60, 60)
        rad = 60 + ph * 120
        sm = Image.new("RGBA", (int(rad * 4), int(rad * 4)), (0, 0, 0, 0))
        ImageDraw.Draw(sm).ellipse([rad, rad, rad * 3, rad * 3], fill=(240, 240, 245, int(a * (1 - ph) *
                                                                                          min(1, age * 2))))
        img.alpha_composite(sm.filter(ImageFilter.GaussianBlur(rad * 0.45)), (int(x - rad * 2), int(y - rad * 2)))


def sc_sauna(T):
    g = Gym(T)
    open_k = ease_out(seg(T, 67.86, 68.4))
    lit = seg(T, 70.6, 71.4)

    def door(w):
        d = ImageDraw.Draw(w)
        x0, x1, y0, y1 = 160, 360, 300, WALL_Y
        d.rectangle([x0, y0, x1, y1], fill=(255, 230, 190) if open_k > 0.05 else (120, 72, 36))
        dw = (x1 - x0) * (1 - 0.85 * open_k)
        d.rectangle([x0, y0, x0 + dw, y1], fill=(150, 92, 44), outline=OUT, width=5)
        if dw > 80:
            d.rectangle([x0 + dw * 0.3, y0 + 60, x0 + dw * 0.7, y0 + 160], fill=(255, 220, 150), outline=OUT,
                        width=3)
    g.back.append(door)
    if T >= 70.0:
        al = seg(T, 70.0, 70.6)
        tint = None if lit >= 1 else (0.15 + 0.85 * lit, 0.15 + 0.85 * lit, 0.18 + 0.82 * lit)
        g.person(MESSI, dict(blink=blink(T, 7), mouth="flat"), 260, FLOOR - 40, alpha=al, tint=tint)
    g.person(DU, dict(blink=False, gaze=(-1, 0), mouth="o"), 760)
    g.person(RON, dict(blink=False, gaze=(-1, 0), mouth="flat", brows="raised"), 980)
    if T < 70.2:
        img, to_s = g.render(lerp(600, 380, ease(seg(T, 67.8, 70.0))), lerp(1.1, 1.25, seg(T, 67.8, 70.2)))
    else:
        img, to_s = g.render(300, lerp(1.6, 1.8, seg(T, 70.2, 71.95)), fy=560)
    steam(img, T, 68.3, W / 2 - 60 if T < 70.2 else W / 2, 900, a=170 if T < 70.6 else 110)
    if T >= 69.28 and T < 70.2:
        pop_text(img, "DAMPF ...", W / 2, 240, T - 69.28, 84, WHITE, 7)
    return img


def sc_silent(T):
    g = Gym(T)
    g.person(MESSI, dict(blink=blink(T, 7), mouth="flat", gaze=(1, 0)), 880)
    g.person(RON, dict(blink=False, gaze=(-1, 0), mouth="o", brows="raised"), 1150)
    img, to_s = g.render(1000, lerp(1.55, 1.7, seg(T, 73.3, 75.3)), fy=520)
    if T >= 73.9:
        speech(img, 230, 200, " ... ", T - 73.9, size=70, tail=(-1, 1))
    if T >= 74.46:
        chip(img, "KEIN EINZIGES WORT", W / 2, 1010, 46, fill=WHITE, age=T - 74.46, angle=-3)
    return img


def sc_like(T):
    g = Gym(T)
    up = ease_out(seg(T, 75.4, 75.7))
    g.back.append(moni_back(T, dict(blink=blink(T, 4), mouth="teeth", la=(lerp(6, 150, up), 15),
                                    ra=(lerp(6, 150, up), 15))))
    img, to_s = g.render(X_THEKE + 20, 1.7, fy=600)
    confetti(img, T, 75.3, gold=True, n=50)
    if T >= 77.76:
        chip(img, "MONI VERTEILT DIE SPIEGEL", W / 2, 1010, 44, age=T - 77.76, angle=-3)
    FM.cta_like(img, T - 76.75, cy=560)
    return img


# ------------------------------------------------------------------ Spiegel-Verteilung
_HEAD = {}


def head_icon(sp, size):
    key = (sp["name"], size)
    if key not in _HEAD:
        h = 900
        im, (fx_, fy_), _ = KK.sprite(sp, dict(), h)
        top = fy_ - h * 1.04
        box = (int(fx_ - h * 0.2), int(top), int(fx_ + h * 0.2), int(top + h * 0.42))
        _HEAD[key] = im.crop(box).resize((int(size * 1.0), int(size * 1.05)), Image.LANCZOS)
    return _HEAD[key]


def gold_ball(d, cx, cy, r):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(236, 186, 50), outline=OUT, width=3)
    d.arc([cx - r * 0.7, cy - r * 0.7, cx + r * 0.5, cy + r * 0.5], 200, 280, fill=(255, 240, 160), width=3)


def sc_mirrors(T):
    img = Image.new("RGBA", (W, H), (52, 58, 76, 255))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 1120, W, H], fill=(44, 46, 54))
    if T >= 79.52:
        pop_text(img, "NACH BALLON D'OR", W / 2, 120, T - 79.52, 66, YEL, 7)
    rows = ((MESSI, 8, 80.82, 81.38, 330, "MESSI"), (RON, 5, 82.2, 82.96, 720, "RONALDO"))
    cols, mw, mh, gap = 4, 128, 132, 14
    for sp, n, t0, t1, y, name in rows:
        if T >= 79.6:
            for i in range(n):
                r_, c_ = divmod(i, cols)
                cx = W / 2 + (c_ - (cols - 1) / 2) * (mw + gap)
                cy = y + r_ * (mh + gap)
                d.rounded_rectangle([cx - mw / 2, cy - mh / 2, cx + mw / 2, cy + mh / 2], radius=10,
                                    outline=(90, 98, 120), width=4)
                d.text((cx - 12, cy - 30), "?", font=font("anton", 44), fill=(90, 98, 120))
        if T < t0:
            continue
        for i in range(n):
            ti = t0 + (t1 - t0) * i / max(1, n - 1)
            if T < ti:
                continue
            k = ease_out(clamp((T - ti) / 0.15))
            r_, c_ = divmod(i, cols)
            cx = W / 2 + (c_ - (cols - 1) / 2) * (mw + gap)
            cy = y + r_ * (mh + gap)
            ww, hh = mw * (0.5 + 0.5 * k), mh * (0.5 + 0.5 * k)
            d.rounded_rectangle([cx - ww / 2, cy - hh / 2, cx + ww / 2, cy + hh / 2], radius=10,
                                fill=(170, 210, 230), outline=(220, 224, 232), width=6)
            ic = head_icon(sp, max(4, int(96 * k)))
            img.alpha_composite(ic, (int(cx - ic.width / 2), int(cy - ic.height / 2 + 6)))
            d = ImageDraw.Draw(img)
        if T >= t1:
            chip(img, f"{name}: {n} SPIEGEL", W / 2, y - 105, 44, fill=WHITE, age=T - t1, angle=-2)
            d = ImageDraw.Draw(img)
    if T >= 83.0:
        pop_text(img, "8 : 5", W / 2, 1050, T - 83.0, 130, RED, 10, angle=-4)
    return img


# ------------------------------------------------------------------ Sprung, Ball, Parkplatz
def sc_jump(T):
    g = Gym(T)
    g.back.append(moni_back(T, dict(blink=blink(T, 4), mouth="frown")))
    crouch = seg(T, 84.2, 85.2)
    jt0, jt1 = 85.3, 88.1
    u = seg(T, jt0, jt1)
    lift = math.sin(u * math.pi * 0.5) * 2400 if T >= jt0 else 0.0
    pose = dict(blink=False, mouth="grin" if T < jt0 else "o", gaze=(1, 0), brows="angry")
    if T < jt0:
        pose.update(la=(lerp(6, 40, crouch), lerp(-8, -60, crouch)), ra=(lerp(6, 40, crouch), lerp(-8, -60, crouch)),
                    head_dy=round(-6 * crouch))
    else:
        pose.update(la=(150, 10), ra=(150, 10))
    xs = math.cos((T - jt0) * 9) if T >= jt0 else 1.0
    xs = xs if abs(xs) > 0.15 else 0.15
    g.person(RON, pose, X_BENCH, FLOOR - lift, xs=xs)
    g.person(MESSI, dict(blink=blink(T, 7), mouth="flat", gaze=(1, 0)), X_BENCH - 400)
    cy_face = FACE_Y - lift
    z = 1.2
    if lift < 400:
        img, to_s = g.render(X_BENCH - 120, z, fy=lerp(470, 700, seg(T, jt0, jt0 + 0.4)))
    else:
        img = _sky(T, lift, pose, xs)
    if T < jt0:
        if T >= 83.86:
            chip(img, "KONTER!", W / 2, 1010, 54, age=T - 83.86, angle=-4)
    if T >= 88.1:
        pop_text(img, "SIUUUUU!", W / 2, 250, T - 88.1, 150, YEL, 11, angle=-6)
    del cy_face
    return img


def _sky(T, lift, pose, xs):
    """Ronaldo hoch über dem Studio: Himmel mit Wolken, Studio-Dach unten."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    d = ImageDraw.Draw(img)
    k = clamp((lift - 400) / 2000)
    for y in range(H):
        q = y / H
        d.line([(0, y), (W, y)], fill=(int(lerp(70, 40, k) + 60 * q), int(lerp(140, 90, k) + 50 * q),
                                       int(lerp(220, 180, k) + 20 * q)))
    for i in range(7):
        r_ = random.Random(i)
        x = r_.uniform(0, W)
        y = (r_.uniform(0, H) + lift * 0.5) % (H + 300) - 150
        for j in range(3):
            d.ellipse([x - 70 + j * 50, y - 30 - (j % 2) * 20, x + 30 + j * 50, y + 30], fill=(250, 250, 255))
    roof_y = 1000 + (lift - 400) * 0.25
    if roof_y < H - 2:
        d.rectangle([0, roof_y, W, H], fill=(60, 64, 76))
        d.rounded_rectangle([W / 2 - 160, roof_y - 70, W / 2 + 160, roof_y], radius=10, fill=(40, 140, 80),
                            outline=OUT, width=4)
        f = font("anton", 44)
        tw = d.textlength("POWER GYM", font=f)
        d.text((W / 2 - tw / 2, roof_y - 64), "POWER GYM", font=f, fill=WHITE)
    put(img, RON, pose, W / 2, 880, 640, xs=xs)
    D.speedlines(img, T, 0.5)
    return img


def gymball(d, cx, cy, r, ang):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(60, 140, 230), outline=OUT, width=6)
    for k in range(3):
        a = ang + k * 2 * math.pi / 3
        d.arc([cx - r * 0.8, cy - r * 0.8, cx + r * 0.8, cy + r * 0.8], math.degrees(a), math.degrees(a) + 50,
              fill=(150, 200, 255), width=8)


BALL_T0, BALL_V = 89.64, 300.0


def ball_x(T):
    return X_BENCH + 300 + max(0.0, T - BALL_T0 - 0.4) * BALL_V


def ron_on_ball(img, x, y_top, h, T, scale=1.0):
    wob = math.sin(T * 11) * 22
    pose = dict(blink=False, mouth="o", brows="sad", la=(140 + wob, 30), ra=(140 - wob, 30))
    put(img, RON, pose, x, y_top + 6, h * scale, rot=wob * 0.6)


def sc_ball(T):
    if T >= 93.4:
        return parking(T)
    g = Gym(T)
    g.back.append(moni_back(T, dict(blink=False, mouth="o")))
    g.person(MESSI, dict(blink=blink(T, 7), mouth="flat", gaze=(1, 0)), X_BENCH - 400)
    r = 130
    bx = ball_x(T)
    ang = (bx - X_BENCH) / r

    def ball(w):
        gymball(ImageDraw.Draw(w), bx, FLOOR - r, r, ang)
    g.items.append(ball)
    if T < BALL_T0:
        k = seg(T, 88.76, BALL_T0)
        y = lerp(-300, FLOOR - 2 * r, k * k)
        g.front.append(lambda w: put(w, RON, dict(blink=False, mouth="o", la=(150, 30), ra=(150, 30)), bx, y,
                                     ghgt(RON)))
    else:
        hop = abs(math.sin((T - BALL_T0) * 7)) * 50 * max(0.0, 1 - (T - BALL_T0))
        g.front.append(lambda w: ron_on_ball(w, bx, FLOOR - 2 * r - hop, ghgt(RON), T))
    cx = clamp(bx - 40, 900, 2050)
    img, to_s = g.render(cx, 1.0, fy=560)
    if T >= BALL_T0:
        burst(img, "BOING!", 150, 300, T - BALL_T0, size=80, col=(40, 110, 220), bg=(255, 255, 255), dur=0.9,
              angle=-8)
    if 90.9 <= T < 92.5:
        burst(img, "ROLL ROLL", 170, 640, T - 90.9, size=58, dur=1.6, angle=4)
    if T >= 92.8:
        burst(img, "WUSCH!", 180, 300, T - 92.8, size=74, col=(40, 40, 46), bg=YEL, dur=0.8, angle=6)
    return img


def parking(T):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    d = ImageDraw.Draw(img)
    for y in range(H):
        q = min(1, y / 700)
        d.line([(0, y), (W, y)], fill=(int(lerp(40, 230, q)), int(lerp(30, 120, q)), int(lerp(90, 120, q))))
    d.rectangle([-10, 330, W + 10, 880], fill=(70, 76, 94), outline=OUT, width=5)
    d.rounded_rectangle([170, 360, 550, 440], radius=12, fill=(40, 140, 80), outline=OUT, width=5)
    f = font("anton", 60)
    tw = d.textlength("POWER GYM", font=f)
    d.text((W / 2 - tw / 2, 364), "POWER GYM", font=f, fill=WHITE)
    for x in (40, 400):
        d.rectangle([x, 480, x + 280, 860], fill=(150, 200, 225), outline=OUT, width=5)
    d.rectangle([-10, 880, W + 10, H + 10], fill=(66, 66, 72))
    for x in range(-40, W, 160):
        d.line([(x + 60, 1000), (x + 20, 1260)], fill=(240, 240, 240), width=6)
    u = T - 93.4
    r = 105
    gy = 1170
    if u < 0.9:
        bx = lerp(-150, W / 2 - 40, ease_out(clamp(u / 0.9)))
        gymball(d, bx, gy - r, r, bx / r)
        ron_on_ball(img, bx, gy - 2 * r, 430, T)
    else:
        bx = W / 2 - 40 + (u - 0.9) * 380
        gymball(d, bx, gy - r, r, bx / r)
        k = ease_out(clamp((u - 0.9) / 0.35))
        put(img, RON_SAD, dict(blink=False, mouth="frown", brows="sad", la=(30, -20), ra=(30, -20)),
            lerp(W / 2 - 40, W / 2 + 190, k), gy - 10, 430, rot=90 * k)
        if u > 1.3:
            for i in range(3):
                a = T * 5 + i * 2.1
                x, y = W / 2 - 170 + math.cos(a) * 70, gy - 90 + math.sin(a) * 18
                d = ImageDraw.Draw(img)
                d.regular_polygon((x, y, 14), 5, fill=YEL, outline=OUT)
    if T >= 94.16:
        burst(img, "RAUS!", W / 2, 220, T - 94.16, size=84, col=(40, 40, 46), bg=YEL, dur=1.0, angle=-5)
    return img


def sc_return(T):
    g = Gym(T)
    g.back.append(moni_back(T, dict(blink=blink(T, 4), mouth="smile")))
    place = ease_out(seg(T, 95.5, 96.9))
    g.person(MESSI, dict(blink=blink(T, 7), mouth="smile" if T > 97.7 else "flat", gaze=(-1, 0),
                         head_dy=round(-6 * math.sin(seg(T, 97.8, 98.3) * math.pi)),
                         la=(lerp(40, 20, place), lerp(-100, -20, place))), X_BENCH + 120)
    g.person(DU, dict(blink=blink(T, 1), gaze=(1, 0), mouth="teeth" if T > 98.8 else "o",
                      brows="raised" if T < 98.8 else "normal"), X_BENCH - 180)

    def dbs(w):
        d = ImageDraw.Draw(w)
        for i, x in enumerate((X_BENCH - 60, X_BENCH + 50)):
            yy = lerp(FLOOR - 330, FLOOR - 150, place)
            dumbbell(d, lerp(X_BENCH + 60 + i * 60, x, place), yy, 0.8)
    g.front.append(dbs)
    img, to_s = g.render(X_BENCH - 20, lerp(1.35, 1.5, seg(T, 95.1, 99.8)))
    if T >= 97.84 and T < 98.8:
        x, y = to_s(X_BENCH + 120, FLOOR - ghgt(MESSI) - 30)
        chip(img, "*NICK*", x, y - 20, 40, fill=WHITE, age=T - 97.84)
    if T >= 98.8:
        pop_text(img, "DU BIST DRAN!", W / 2, 250, T - 98.8, 96, YEL, 8, angle=-4)
    return img


def sc_knock(T):
    """Ronaldo klebt draußen an der Glasscheibe."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    d = ImageDraw.Draw(img)
    for y in range(H):
        q = y / 900
        d.line([(0, y), (W, y)], fill=(int(lerp(60, 220, min(1, q))), int(lerp(50, 120, min(1, q))),
                                       int(lerp(110, 130, min(1, q)))))
    d.rectangle([0, 980, W, H], fill=(66, 66, 72))
    knock = 100.72 <= T < 102.4 and int((T - 100.72) * 6) % 2 == 0
    pose = dict(blink=False, mouth="frown" if T < 102.6 else "open", brows="sad",
                ra=(150, -60) if knock else (130, -40), la=(10, -8))
    put(img, RON_SAD, pose, W / 2, 1290 + (8 if knock else 0), 1000)
    glass = Image.new("RGBA", (W, H), (170, 210, 235, 70))
    gd = ImageDraw.Draw(glass)
    for i in range(3):
        gd.line([(80 + i * 60, 80), (260 + i * 60, -100)], fill=(255, 255, 255, 120), width=14)
        gd.line([(460 + i * 40, 1280), (700 + i * 40, 1000)], fill=(255, 255, 255, 90), width=10)
    img.alpha_composite(glass)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 24, H], fill=(200, 205, 215), outline=OUT, width=4)
    d.rectangle([W - 24, 0, W, H], fill=(200, 205, 215), outline=OUT, width=4)
    if 100.72 <= T < 102.4:
        burst(img, "KLOPF KLOPF", W / 2 + 120, 130, T - 100.72, size=66, col=(40, 40, 46), bg=WHITE, dur=1.7,
              angle=6)
    if T >= 102.6:
        speech(img, W / 2, 200, "WEISST DU,\nWER ICH BIN?", T - 102.6, size=58, tail=(-1, 1))
    return img


def sc_kuendigung(T):
    g = Gym(T)
    look = T >= 105.5
    g.back.append(moni_back(T, dict(blink=not look, mouth="flat" if T < 105.64 else "open", gaze=(0, -1),
                                    la=(40, -120), ra=(40, -120))))

    def mag(w):
        d = ImageDraw.Draw(w)
        x, y = X_THEKE - 60, 860
        d.polygon([(x - 80, y), (x + 80, y), (x + 90, y - 16), (x - 70, y - 16)], fill=(250, 250, 250), outline=OUT)
        d.line([(x + 5, y), (x + 10, y - 16)], fill=(200, 40, 70), width=3)
    g.front.append(mag)
    img, to_s = g.render(X_THEKE + 20, lerp(1.75, 1.85, seg(T, 103.74, 108.0)), fy=720)
    if T >= 104.16 and T < 105.64:
        chip(img, "SCHAUT NICHT MAL HOCH", W / 2, 1010, 44, fill=WHITE, age=T - 104.16, angle=-3)
    if T >= 105.64:
        speech(img, W / 2, 200, "JA. MITGLIEDSCHAFT\nGEKÜNDIGT.", T - 105.64, size=52, tail=(1, 1))
    if T >= 106.96:
        C.stamp(img, "GEKÜNDIGT", W / 2, 1010, T - 106.96, size=64, angle=-7)
    return img


def sc_end(T):
    g = Gym(T)
    g.back.append(moni_back(T, dict(blink=blink(T, 4), mouth="teeth", ra=(150, 15))))
    g.person(DU, dict(blink=blink(T, 1), mouth="teeth", la=(150, 15)), X_BENCH - 200)
    g.person(MESSI, dict(blink=blink(T, 7), mouth="smile"), X_BENCH + 220)
    img, to_s = g.render(X_BENCH + 200, 1.0)
    flash(img, 0.55, (0, 0, 0))
    D.cta_end(img, T, 108.06, 109.54)
    if T > 113.2:
        flash(img, seg(T, 113.2, 113.6), (0, 0, 0))
    return img


SHOTS = [
    (0.0, "roulette", sc_roulette),
    (11.3, "ron_card", sc_ron_card),
    (13.3, "roulette2", sc_roulette),
    (18.0, "moni_card", sc_moni_card),
    (22.1, "kreisliga", sc_kreisliga),
    (25.8, "gym_intro", sc_gym_intro),
    (32.4, "enter", sc_enter),
    (35.9, "mirror", sc_mirror),
    (44.0, "steal", sc_steal),
    (48.85, "theke", sc_theke),
    (54.45, "ron_talk", sc_ron_talk),
    (57.55, "moni_talk", sc_moni_talk),
    (60.9, "siu2", sc_siu2),
    (64.1, "bell", sc_bell),
    (67.75, "sauna", sc_sauna),
    (71.95, "messi_card", sc_messi_card),
    (73.3, "silent", sc_silent),
    (75.25, "like", sc_like),
    (79.4, "mirrors", sc_mirrors),
    (83.8, "jump", sc_jump),
    (88.7, "ball", sc_ball),
    (95.1, "return", sc_return),
    (99.75, "knock", sc_knock),
    (103.7, "kuendigung", sc_kuendigung),
    (108.0, "end", sc_end),
]
CUTS = [51.2, 70.2, 93.4]


def shot_at(T):
    cur = SHOTS[0]
    for s in SHOTS:
        if T >= s[0]:
            cur = s
    return cur


RED_WORDS = {"nervt", "rettet", "ronaldo.", "moni.", "kreisliga.", "brusttag.", "hantelbank.", "siuuu!",
             "wackelt.", "weg.", "aufwärmen.", "freigeben.", "hausordnung.", "sauna", "messi.", "wort.", "like",
             "8.", "5.", "kontern.", "gymnastikball.", "drehtür.", "parkplatz.", "dran.", "bin?", "gekündigt.",
             "speicher", "video.", "freund,", "spiegel", "spiegel.", "neymar?", "zlatan?", "nein.", "fast."}
FIX = {"Neymer?": "Neymar?", "Slatern?": "Zlatan?", "rette": "rettet", "Groß?": "Kroos?", "Puh,": "",
       "Handelbank.": "Hantelbank.", "Suuuu.": "SIUUU!", "handeln.": "Hanteln.", "Handeln": "Hanteln",
       "Saunatur": "Saunatür", "Klopf": "Klopft", "dem": "dem", "schicke": "schick", "2": "2,"}


def load_words():
    raw = json.load(open(os.path.join(C.WORK, "words.json")))
    out = []
    i = 0
    while i < len(raw):
        w = dict(raw[i])
        s = FIX.get(w["w"], w["w"])
        if w["w"] == "d" and i + 1 < len(raw) and raw[i + 1]["w"].startswith("'Or"):
            out[-1]["w"] = "Ballon"
            out.append({"w": "d'Or.", "t0": w["s"], "t1": raw[i + 1]["e"], "red": True})
            i += 2
            continue
        if w["w"] == "dem" and i > 0 and raw[i - 1]["w"] == "auf":
            s = "den"
        if not s:
            i += 1
            continue
        out.append({"w": s, "t0": w["s"], "t1": w["e"], "red": s.lower() in RED_WORDS or s.lower().strip(",.!?") in RED_WORDS})
        i += 1
    return out


def caption_y(name):
    return {"roulette": 548, "roulette2": 548, "ron_card": 1100, "moni_card": 1100, "messi_card": 1100,
            "kreisliga": 1100, "mirrors": 1180, "kuendigung": 1120, "end": 1090, "knock": 1080, "jump": 905}.get(name, 905)


def build_cam():
    cam = fx.Cam(W, H)
    cam.punch(0.03, 0.08, 0.5)
    for keys, fn in ((TOP_KEYS, top_pos), (BOT_KEYS, bot_pos)):
        for t0, t1, target in keys:
            cam.hit(t1, 0.6)
    for t, s in ((11.86, 1.0), (17.98, 0.9), (18.72, 0.7), (19.62, 0.5), (22.8, 0.6), (24.46, 1.4), (25.8, 0.5),
                 (30.92, 0.6), (33.42, 0.7), (34.3, 0.8), (36.5, 0.7), (37.46, 0.6), (41.36, 1.6), (42.06, 0.8),
                 (44.9, 0.9), (47.88, 0.6), (51.3, 0.6), (55.92, 0.7), (59.94, 1.0), (63.36, 1.6), (65.12, 0.9),
                 (66.5, 1.0), (68.52, 0.6), (71.98, 1.2), (72.48, 0.9), (74.46, 0.5), (76.96, 0.6), (79.52, 0.6),
                 (81.38, 1.0), (82.96, 1.0), (83.0, 0.8), (85.3, 0.8), (88.1, 1.8), (89.64, 1.0), (92.8, 0.7),
                 (94.16, 0.9), (98.8, 0.9), (100.72, 0.4), (101.06, 0.4), (102.6, 0.7), (105.64, 0.7),
                 (106.96, 1.4)):
        cam.hit(t, s)
    for t in (24.46, 41.36, 63.36, 71.98, 88.1, 106.96):
        cam.pulse(t, a=0.4, dur=0.5)
    cam.shake(41.36, 16, 0.9)
    cam.shake(63.36, 16, 0.7)
    cam.shake(88.1, 20, 0.8)
    cam.shake(89.64, 10, 0.4)
    cam.zblur(71.6, 71.95, 0.18)
    for t0, name, fn in SHOTS[1:]:
        if name not in ("end",):
            cam.whip(t0, 70)
    for t in CUTS:
        cam.whip(t, 50)
    return cam


def render_frame(args):
    try:
        _render_frame(args)
    except Exception:
        import traceback
        print("FEHLER bei", args[0] / FPS, traceback.format_exc()[-900:], flush=True)


def _render_frame(args):
    i, dst = args
    if os.path.exists(dst):
        return
    T = i / FPS
    t0, name, fn = shot_at(T)
    img = fn(T)
    if img.mode != "RGBA":
        img = img.convert("RGBA")
    img = CAM.apply(img, T)
    if name not in ("ron_card", "messi_card"):
        C.captions(img, GROUPS, T, y=caption_y(name), size=58 if name.startswith("roulette") else 62)
    KK.parody(img)
    KK.grade(img, i).save(dst, compress_level=1)


def init(work):
    global GROUPS, CAM
    C.WORK = work
    GROUPS = C.caption_groups(load_words())
    CAM = build_cam()


def main():
    work, dst = sys.argv[1:3]
    C.WORK = work
    a, b = 0, int(TOTAL * FPS)
    jobs = 4
    args = sys.argv[3:]
    if "--range" in args:
        i = args.index("--range")
        a, b = int(float(args[i + 1]) * FPS), int(float(args[i + 2]) * FPS)
    if "--jobs" in args:
        jobs = int(args[args.index("--jobs") + 1])
    if "--frames" in args:
        fl = [int(round(float(x) * FPS)) for x in args[args.index("--frames") + 1].split(",")]
    else:
        fl = list(range(a, b))
    os.makedirs(dst, exist_ok=True)
    todo = [(i, os.path.join(dst, f"f{i:05d}.png")) for i in fl]
    with Pool(jobs, initializer=init, initargs=(work,)) as p:
        p.map(render_frame, todo, chunksize=4)
    print(f"{len(todo)} Frames")


if __name__ == "__main__":
    main()
