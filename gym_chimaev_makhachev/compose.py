"""Komponiert alle Frames für „Wer greift dich an? Wer verteidigt dich?“ – Chimaev im Fitnessstudio.

  python compose.py <work> <outframes> [--range a b] [--frames t1,t2,...] [--jobs N]

Flacher 2D-Comic-Look (PIL), Bausteine aus dem Kassen- und Döner-Video (Roulette, Karten, Grill,
Untertitel, Kamera). Neu: Fitnessstudio am Morgen, Hantelbank, Protein-Shake, Empfang, Laufband mit
Stufen-Anzeige, Matte, Armdreieck und der „Khamzat in der Yogamatte“.
"""
import importlib.util
import math
import os
import random
import sys
from multiprocessing import Pool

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
TOTAL = 102.4
flash, glow_spot, confetti = C.flash, C.glow_spot, C.confetti
seg, ease, ease_out, lerp, clamp = C.seg, C.ease, C.ease_out, C.lerp, C.clamp
font, speech = C.font, M.speech
put, blink, pop_text, burst, chip = KC.put, KC.blink, KC.pop_text, KC.burst, KC.chip
sweat, paste_rot, view, arrow_label, sunburst = KC.sweat, KC.paste_rot, KC.view, KC.arrow_label, KC.sunburst
GROUPS = None
CAM = None
GREEN = (30, 110, 60)

# ------------------------------------------------------------------ Figuren
KZ_BASE = dict(skin=(222, 180, 148), hair="buzz", hair_col=(26, 20, 16), beard="full", beard_col=(30, 22, 18),
               height=1.88, build=1.32, mouth="teeth", brows="angry")
KZ = P.spec(**KZ_BASE, top="hoodie", top_col=(34, 34, 38), hat="hood", hat_col=(34, 34, 38), bottom="pants",
            bottom_col=(30, 30, 34), shoes=(240, 240, 240), name="kz")
KZ_OFF = dict(KZ, hat=None, name="kz_off")          # Kapuze unten (Ringen)
KZ_SAD = dict(KZ_OFF, mouth="o", brows="sad", name="kz_sad")
KZ_MMA = F.mma(**KZ_BASE, bottom_col=(20, 20, 24), band_col=(200, 30, 30), name="kz_mma")
IM_BASE = dict(skin=(214, 170, 136), hair="buzz", hair_col=(22, 17, 14), beard="trim", beard_col=(26, 20, 16),
               height=1.78, build=1.08, mouth="flat", brows="normal")
IM = P.spec(**IM_BASE, top="tshirt", top_col=GREEN, sleeve="short", bottom="shorts", bottom_col=(30, 30, 34),
            shoes=(240, 240, 240), name="im")
IM_MMA = F.mma(**IM_BASE, bottom_col=(20, 20, 24), band_col=(30, 120, 60), name="im_mma")
DU = KC.DU
TR = P.spec(skin=P.SKIN["tan"], hair="short", hair_col=(40, 30, 24), beard="mustache", beard_col=(40, 30, 24),
            top="tshirt", top_col=(220, 40, 40), sleeve="short", bottom="pants", bottom_col=(30, 30, 34),
            height=1.76, build=1.15, mouth="smile", brows="normal", name="tr")

# Roulette (oben: wer greift an, unten: wer verteidigt)
_bx = {n: sp for n, sp in P.roulette_boxers()}
JJ = F.mma(skin=(104, 66, 44), hair="buzz", hair_col=(18, 14, 12), beard="stubble", beard_col=(20, 15, 12),
           height=1.93, build=1.0, mouth="flat", brows="angry", name="jj", bottom_col=(20, 20, 24),
           band_col=(240, 240, 240))
KH_MMA = F.mma(skin=(214, 168, 130), hair="buzz", hair_col=(28, 22, 18), beard="full", beard_col=(34, 26, 20),
               height=1.78, build=1.12, mouth="flat", brows="angry", name="kh_mma", bottom_col=(20, 20, 24),
               band_col=(200, 30, 30))
NG = F.mma(skin=(70, 44, 32), hair="buzz", hair_col=(30, 20, 15), beard="stubble", beard_col=(20, 14, 10),
           height=1.93, build=1.3, mouth="flat", brows="angry", name="ng", bottom_col=(20, 20, 24),
           band_col=(200, 30, 30))
TOP_CELLS = list(KC.TOP_CELLS)
I_KZ = KC.I_MC
TOP_CELLS[I_KZ] = ("CHIMAEV", KZ_MMA, "MACHT ALLE KAPUTT")
BOT_CELLS = [("OPA HEINZ", KC.OPA, "HAT EINEN STOCK"), ("KHABIB", KH_MMA, "SMASH"),
             ("TYSON", _bx["TYSON"], "BEISST"), ("JON JONES", JJ, "DREHT KICKS"),
             ("USYK", KC.USYK, "LÄCHELT NUR"), ("MAKHACHEV", IM_MMA, "GANZ RUHIG"),
             ("NGANNOU", NG, "HAUT AM HÄRTESTEN"), ("HAUSMEISTER", KC.HAUS, "HAT SCHLÜSSEL")]
NT, NB = len(TOP_CELLS), len(BOT_CELLS)
I_KH, I_JJ, I_IM = 1, 3, 5
CH = KC.CH
TOP_Y, BOT_Y = KC.TOP_Y, KC.BOT_Y
TOP_LAND = 3.9
POS_T = 2 * NT + I_KZ
POS_KH, POS_JJ, POS_IM = NB + I_KH, NB + I_JJ, NB + I_IM
T_KH, T_JJ0, T_JJ, T_IM0, T_IM = 9.4, 10.95, 11.35, 12.85, 13.45
B0 = 7.4


def top_pos(T):
    return ease_out(seg(T, 0.0, TOP_LAND), 3.0) * POS_T


def bot_pos(T):
    if T < B0:
        return 0.35 * T - 0.2
    if T < T_KH:
        a = 0.35 * B0 - 0.2
        return lerp(a, POS_KH, ease_out(seg(T, B0, T_KH), 3.0))
    if T < T_JJ0:
        return POS_KH
    if T < T_JJ:
        return lerp(POS_KH, POS_JJ, ease(seg(T, T_JJ0, T_JJ)))
    if T < T_IM0:
        return POS_JJ
    return lerp(POS_JJ, POS_IM, ease_out(seg(T, T_IM0, T_IM), 2.4))


def roulette(T):
    img = Image.new("RGBA", (W, H), (10, 12, 20, 255))
    top_dim = bot_dim = lit_t = lit_b = 0.0
    if T < 2.0:
        bot_dim, lit_t = 0.55, 1.0
    elif T < 4.4:
        lit_b = 1.0
    else:
        top_dim = 0.35
        lit_b = 1.0
    landed_t = I_KZ if T > TOP_LAND else None
    landed_b = I_IM if T >= T_IM else None
    KC.title_row(img, 22, "WER ", "GREIFT", " DICH AN?", (235, 40, 45), top_dim)
    KC.strip(img, TOP_CELLS, top_pos(T), TOP_Y, top_dim, landed_t, lit_t)
    KC.title_row(img, 622, "WER ", "VERTEIDIGT", " DICH?", (255, 200, 40), bot_dim)
    KC.strip(img, BOT_CELLS, bot_pos(T), BOT_Y, bot_dim, landed_b, lit_b)
    cyb = BOT_Y + CH / 2
    if 9.45 <= T < 10.45:
        chip(img, "KHABIB?", W / 2, BOT_Y + 70, 40, age=T - 9.45, angle=-5)
    if 10.45 <= T < 11.1:
        burst(img, "NEIN!", W / 2, cyb, T - 10.45, size=96, dur=0.65)
    if 11.4 <= T < 12.45:
        chip(img, "JON JONES?", W / 2, BOT_Y + 70, 40, age=T - 11.4, angle=5)
    if 12.45 <= T < 12.95:
        burst(img, "FAST!", W / 2, cyb, T - 12.45, size=90, col=(40, 40, 46), bg=(255, 255, 255), dur=0.5)
    if T >= T_IM:
        confetti(img, T, T_IM, gold=True, n=60)
    if TOP_LAND <= T < 4.3:
        flash(img, 0.5 * (1 - seg(T, TOP_LAND, TOP_LAND + 0.2)))
    return img


def sc_roulette(T):
    return roulette(T)


def sc_eyes(T):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    k = seg(T, 4.45, 4.8)
    d = ImageDraw.Draw(img)
    for sx in (-1, 1):
        glow_spot(img, W / 2 + sx * 70, 560, 150, (255, 70, 60), 0.7 * k)
        if k > 0:
            r = 22 * (0.6 + 0.4 * k)
            d.ellipse([W / 2 + sx * 70 - r, 560 - r * 0.6, W / 2 + sx * 70 + r, 560 + r * 0.6], fill=(255, 220, 210))
    return img


def sc_kz_card(T):
    return KC.card(T, 5.1, KZ_MMA, dict(blink=blink(T, 2), mouth="teeth"), (120, 20, 24), (160, 34, 38), "KHAMZAT",
                   "CHIMAEV", 5.2, 6.15, col2=(255, 214, 40))


def sc_im_card(T):
    img = KC.card(T, 13.45, IM_MMA, dict(blink=blink(T, 6), mouth="flat"), (20, 70, 40), (34, 100, 58), "ISLAM",
                  "MAKHACHEV", 13.5, 13.85)
    chip(img, "VERTEIDIGT DICH", W / 2, 1010, 46, age=T - 14.2, angle=-4)
    return img


def sc_grill(T):
    return KC.grill(T, 15.0, KZ_SAD, "BRUDER...", 15.1, "KHAMZAT WEISS", 16.3, "NOCH NICHTS", 17.4)


# ------------------------------------------------------------------ Requisiten
def shake_sprite(s=1.0, full=1.0, col=(120, 70, 40)):
    w, h = int(70 * s), int(150 * s)
    im = Image.new("RGBA", (w + 12, h + 12), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    lw = max(2, int(4 * s))
    d.rounded_rectangle([6, 34 * s, w + 6, h + 6], radius=int(14 * s), fill=(236, 240, 246), outline=OUT, width=lw)
    top = 34 * s + (h - 34 * s) * (1 - full) + 8 * s
    if full > 0.02 and h - top > 22 * s:
        d.rounded_rectangle([12, top, w, h], radius=int(10 * s), fill=col)
    d.rectangle([10, 70 * s, w + 2, 96 * s], fill=GREEN, outline=OUT, width=max(1, lw - 1))
    d.rounded_rectangle([12, 6, w, 38 * s], radius=int(8 * s), fill=(30, 30, 34), outline=OUT, width=lw)
    d.rectangle([w / 2 - 4 * s, 0, w / 2 + 10 * s, 12 * s], fill=(30, 30, 34))
    return im


def treadmill(d, x, T, label, speed, y=1190):
    """Laufband: Grundplatte, laufendes Band, Holm und Display mit Stufe."""
    x0, x1 = x - 230, x + 250
    d.polygon([(x0, y - 40), (x1, y - 40), (x1 + 20, y + 10), (x0 - 10, y + 10)], fill=(50, 52, 58), outline=OUT)
    d.line([(x0, y - 40), (x1, y - 40), (x1 + 20, y + 10), (x0 - 10, y + 10), (x0, y - 40)], fill=OUT, width=5)
    d.rectangle([x0 + 10, y - 52, x1 - 10, y - 34], fill=(28, 28, 32), outline=OUT, width=3)
    off = (T * speed * 160) % 60
    for k in range(10):
        xx = x0 + 20 + ((k * 60 - off) % (x1 - x0 - 40))
        d.line([(xx, y - 50), (xx, y - 36)], fill=(70, 72, 80), width=3)
    # Holme + Konsole vorne rechts
    d.line([(x1 - 30, y - 50), (x1 + 20, y - 470)], fill=(90, 92, 100), width=16)
    d.line([(x1 - 30, y - 50), (x1 + 20, y - 470)], fill=OUT, width=3)
    d.rounded_rectangle([x1 - 110, y - 540, x1 + 80, y - 430], radius=14, fill=(40, 42, 48), outline=OUT, width=5)
    d.rounded_rectangle([x1 - 92, y - 526, x1 + 62, y - 470], radius=8, fill=(10, 30, 14), outline=OUT, width=3)
    f = font("anton", 34)
    tw = d.textlength(label, font=f)
    d.text((x1 - 15 - tw / 2, y - 524), label, font=f, fill=(90, 255, 120))
    d.ellipse([x1 - 60, y - 462, x1 - 36, y - 440], fill=(220, 40, 40), outline=OUT, width=2)


def yoga_roll(d, x, y, k, s=1.0):
    """Lila Yogamatte, von den Füßen her um den liegenden Khamzat gerollt (k = 0..1). Kopf schaut rechts raus."""
    if k <= 0:
        return
    L = hgt(KZ) * 0.9 * s
    x0, x1 = x - 40 * s, x + L * 0.76
    yt, yb = y - 92 * s, y + 92 * s
    xr = lerp(x0 + 90 * s, x1, k)
    d.rounded_rectangle([x0, yt, xr, yb], radius=int(80 * s), fill=(150, 70, 190), outline=OUT, width=6)
    for i in range(6):
        xx = lerp(x0, xr, (i + 0.5) / 6)
        d.arc([xx - 40 * s, yt, xx + 40 * s, yb], 250, 110, fill=(110, 40, 150), width=5)
    d.ellipse([xr - 50 * s, yt, xr + 50 * s, yb], fill=(170, 90, 210), outline=OUT, width=5)
    d.ellipse([xr - 22 * s, y - 40 * s, xr + 22 * s, y + 40 * s], outline=(110, 40, 150), width=5)


# ------------------------------------------------------------------ Fitnessstudio (Welt 2400 x H)
WW = 2400
FEET = 1190
PH = 640
FACE_Y = 640
X_DOOR, X_REC = 170, 520
X_BENCH, X_SHAKE = 1350, 1530
X_TM = 1940
BENCH_Y = 1040
LIE_Y = BENCH_Y - 58
REC_Y = 900
_BG = {}


def hgt(sp):
    return PH * sp["height"] / 1.8


def bg_gym():
    if "gym" in _BG:
        return _BG["gym"]
    im = Image.new("RGBA", (WW, H + 320), (60, 64, 74, 255))
    d = ImageDraw.Draw(im)
    # Wand: Beton oben, Akzentstreifen
    for y in range(120, 760, 90):
        for x in range(0, WW, 180):
            c = (78, 82, 92) if ((x // 180) + (y // 90)) % 2 else (72, 76, 86)
            d.rectangle([x, y, x + 180, y + 90], fill=c, outline=(64, 68, 78))
    d.rectangle([0, 560, WW, 600], fill=(255, 200, 30))
    # Spiegelwand
    for x in range(760, 1760, 200):
        d.rectangle([x, 220, x + 190, 540], fill=(150, 175, 195), outline=OUT, width=4)
        d.line([(x + 30, 240), (x + 90, 520)], fill=(200, 220, 235), width=6)
    # Logo
    f = font("anton", 120)
    d.text((420, 150), "GYM", font=f, fill=(255, 200, 30), stroke_width=5, stroke_fill=OUT)
    f2 = font("anton", 44)
    d.text((428, 290), "24 / 7", font=f2, fill=WHITE, stroke_width=3, stroke_fill=OUT)
    # Hantelablage hinten rechts
    d.rectangle([1780, 600, 2040, 760], fill=(40, 42, 48), outline=OUT, width=4)
    for k in range(5):
        xx = 1800 + k * 48
        d.rectangle([xx, 640, xx + 30, 660], fill=(20, 20, 24))
        d.ellipse([xx - 6, 625, xx + 10, 675], fill=(30, 30, 34), outline=OUT, width=2)
        d.ellipse([xx + 22, 625, xx + 38, 675], fill=(30, 30, 34), outline=OUT, width=2)
    # Boden: Gummimatten
    for y in range(760, H + 320, 80):
        for x in range(0, WW, 160):
            c = (44, 46, 52) if ((x // 160) + (y // 80)) % 2 else (50, 52, 58)
            d.rectangle([x, y, x + 160, y + 80], fill=c, outline=(36, 38, 44))
    d.line([(0, 760), (WW, 760)], fill=OUT, width=4)
    # Decke mit Lampen
    d.rectangle([0, 0, WW, 120], fill=(28, 30, 36))
    for x in range(120, WW, 330):
        d.rounded_rectangle([x, 96, x + 180, 112], radius=6, fill=(255, 250, 220), outline=OUT, width=2)
    # Tür links
    d.rectangle([X_DOOR - 130, 250, X_DOOR + 130, 760], fill=(90, 96, 106), outline=OUT, width=6)
    _BG["gym"] = im
    return im


def door(d, open_k):
    x0, x1, y0, y1 = X_DOOR - 112, X_DOOR + 112, 268, 760
    d.rectangle([x0, y0, x1, y1], fill=(255, 190, 120))
    d.ellipse([x0 + 60, y0 + 60, x0 + 140, y0 + 140], fill=(255, 240, 200))
    dw = (x1 - x0) * (1 - 0.88 * open_k)
    d.polygon([(x0, y0), (x0 + dw, y0 + 20 * open_k), (x0 + dw, y1 - 20 * open_k), (x0, y1)], fill=(170, 210, 235),
              outline=OUT)
    d.line([(x0, y0), (x0 + dw, y0 + 20 * open_k), (x0 + dw, y1 - 20 * open_k), (x0, y1), (x0, y0)], fill=OUT,
           width=6)


def reception(w):
    d = ImageDraw.Draw(w)
    d.rectangle([X_REC - 190, REC_Y, X_REC + 190, H + 320], fill=(240, 240, 244), outline=OUT, width=5)
    d.rectangle([X_REC - 205, REC_Y - 18, X_REC + 205, REC_Y + 6], fill=(255, 200, 30), outline=OUT, width=4)
    f = font("anton", 46)
    tw = d.textlength("EMPFANG", font=f)
    d.text((X_REC - tw / 2, REC_Y + 50), "EMPFANG", font=f, fill=(40, 42, 48))


def bench(w):
    d = ImageDraw.Draw(w)
    y = BENCH_Y
    d.rounded_rectangle([X_BENCH - 470, y, X_BENCH + 170, y + 40], radius=14, fill=(200, 30, 36), outline=OUT, width=5)
    for xx in (X_BENCH - 420, X_BENCH + 120):
        d.rectangle([xx, y + 40, xx + 24, FEET], fill=(60, 60, 66), outline=OUT, width=3)
    d.rectangle([X_BENCH - 470, FEET - 14, X_BENCH + 170, FEET], fill=(60, 60, 66), outline=OUT, width=3)
    # Ständer + Stange
    for xx in (X_BENCH - 500, X_BENCH - 260):
        d.rectangle([xx, 780, xx + 18, FEET], fill=(90, 92, 100), outline=OUT, width=3)
    d.rectangle([X_BENCH - 640, 800, X_BENCH - 120, 812], fill=(180, 182, 190), outline=OUT, width=2)
    for xx in (X_BENCH - 610, X_BENCH - 150):
        d.rounded_rectangle([xx - 14, 740, xx + 14, 872], radius=6, fill=(30, 30, 34), outline=OUT, width=3)


def shake_stand(w, full):
    d = ImageDraw.Draw(w)
    d.rectangle([X_SHAKE - 60, 1000, X_SHAKE + 60, FEET], fill=(70, 72, 80), outline=OUT, width=4)
    spr = shake_sprite(1.0, full)
    paste_rot(w, spr, X_SHAKE, 1000 - spr.height / 2 + 4)


class Gym:
    def __init__(self, T, door_k=0.0, shake=1.0, tm_label="STUFE 20", tm_speed=1.0, show_shake=True):
        self.T = T
        self.w = bg_gym().copy()
        d = ImageDraw.Draw(self.w)
        door(d, door_k)
        treadmill(d, X_TM, T, tm_label, tm_speed)
        bench(self.w)
        if show_shake:
            shake_stand(self.w, shake)
        self.behind = []
        self.people = []
        self.top = []
        self.front = []

    def person(self, sp, pose, x, y=FEET, scale=1.0, rot=0.0, tint=None, alpha=1.0):
        self.people.append((sp, pose, x, y, hgt(sp) * scale, rot, tint, alpha))

    def staff(self, sp, pose, x):
        self.behind.append((sp, pose, x, FEET, hgt(sp), 0.0, None, 1.0))

    def render(self, cx, z, fy=470, face_y=FACE_Y):
        w = self.w
        hands = {}
        for sp, pose, x, y, h, rot, tint, al in self.behind:
            hands[sp["name"]] = put(w, sp, pose, x, y, h, rot, tint=tint, alpha=al)
        reception(w)
        for fn in self.top:
            fn(w, hands)
        for sp, pose, x, y, h, rot, tint, al in self.people:
            hands[sp["name"]] = put(w, sp, pose, x, y, h, rot, tint=tint, alpha=al)
        for fn in self.front:
            fn(w, hands)
        cy = face_y - fy / z + H / (2 * z)
        img, to_s = view(w, cx, cy, z)
        return img, to_s, hands


X_KZ = X_BENCH - 620


def frame(g, x, y, z, sx=W / 2, sy=640):
    """Weltpunkt (x, y) landet bei Zoom z auf Bildpunkt (sx, sy)."""
    return g.render(x + (W / 2 - sx) / z, z, fy=sy, face_y=y)


def tr_pose(T, **kw):
    p = dict(blink=blink(T, 5), gaze=(1, 0), mouth="smile")
    p.update(kw)
    return p


def lying_du(gym, T, mouth="smile", brows="normal"):
    """Du liegst auf der Hantelbank (Kopf links)."""
    def fn(w, hands):
        put(w, DU, dict(blink=blink(T, 1), mouth=mouth, brows=brows, gaze=(0, -1), la=(170, 10), ra=(170, 10)),
            X_BENCH + 160, LIE_Y, hgt(DU) * 0.92, 90)
    gym.top.append(fn)


def running(T, rate=2.2):
    ph = (T * rate) % 1.0
    return dict(walk=ph, la=(30 + 25 * math.sin(T * rate * 6.28), -80), ra=(30 - 25 * math.sin(T * rate * 6.28), -80),
                bob=abs(math.sin(T * rate * 6.28)) * 1.2)


# ------------------------------------------------------------------ Szenen
def sc_outside(T):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    d = ImageDraw.Draw(img)
    for y in range(H):
        k = min(1, y / 900)
        d.line([(0, y), (W, y)], fill=(int(lerp(255, 120, k)), int(lerp(170, 90, k)), int(lerp(110, 110, k))))
    d.ellipse([700, 380, 920, 600], fill=(255, 236, 170))
    z = lerp(1.0, 1.1, seg(T, 19.4, 21.4))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    ld.rectangle([-20, 470, W + 20, 1010], fill=(70, 74, 86), outline=OUT, width=5)
    ld.rounded_rectangle([60, 360, W - 60, 470], radius=18, fill=(30, 30, 34), outline=OUT, width=6)
    f = font("anton", 78)
    s = "GYM · 24 / 7"
    tw = ld.textlength(s, font=f)
    ld.text((W / 2 - tw / 2, 366), s, font=f, fill=(255, 200, 30), stroke_width=3, stroke_fill=OUT)
    ld.rectangle([60, 560, 470, 900], fill=(255, 236, 190), outline=OUT, width=6)
    ld.rectangle([500, 600, 660, 1010], fill=(255, 236, 180), outline=OUT, width=6)
    ld.rectangle([700, 560, 1020, 900], fill=(255, 236, 190), outline=OUT, width=6)
    ld.rectangle([-20, 1010, W + 20, H + 20], fill=(56, 56, 62))
    for x in range(-20, W, 140):
        ld.line([(x + 30, 1080), (x + 100, 1080)], fill=(220, 220, 220), width=6)
    big = lay.resize((int(W * z), int(H * z)), Image.BICUBIC)
    img.alpha_composite(big, (int(W / 2 - W * z / 2), int(H / 2 - H * z / 2)))
    if T >= 19.7:
        chip(img, "6:00 UHR MORGENS", W / 2, 230, 44, age=T - 19.7, angle=-3)
    if T >= 21.5:
        pop_text(img, "FITNESSSTUDIO", W / 2, 300, T - 21.5, 80, WHITE, 7, angle=3)
    return img


def sc_empty(T):
    g = Gym(T, tm_label="STUFE 0", tm_speed=0.0)
    img, _, _ = g.render(lerp(700, 1700, ease(seg(T, 22.3, 23.5))), 1.0, fy=560)
    if T >= 22.7:
        pop_text(img, "LEER.", W / 2, 260, T - 22.7, 150, RED, 9, angle=-6)
    return img


def sc_bench(T):
    g = Gym(T, tm_label="STUFE 0", tm_speed=0.0)
    lying_du(g, T)
    img, to_s, _ = frame(g, lerp(X_BENCH - 200, X_BENCH - 140, ease(seg(T, 23.5, 27.3))), LIE_Y, 1.0, sy=760)
    if T >= 24.4:
        x, y = to_s(X_BENCH + 60, BENCH_Y - 10)
        arrow_label(img, "HANTELBANK", x, y, T - 24.4)
    if T >= 25.6:
        x, y = to_s(X_SHAKE - 90, 820)
        arrow_label(img, "DEIN SHAKE", x, y, T - 25.6)
    return img


def sc_door(T):
    open_k = ease_out(seg(T, 27.5, 27.8))
    g = Gym(T, door_k=open_k, tm_label="STUFE 0", tm_speed=0.0)
    lying_du(g, T, mouth="o" if T > 27.6 else "smile", brows="raised" if T > 27.6 else "normal")
    walk = ease(seg(T, 28.6, 30.2))
    if T >= 27.7:
        g.person(KZ, dict(blink=blink(T, 2), gaze=(1, 0), mouth="teeth", walk=(T * 2) % 1 if 28.6 < T < 30.2 else 0,
                          la=(150, 20) if T >= 32.1 else (6, -8), ra=(150, 20) if T >= 32.1 else (6, -8)),
                 lerp(X_DOOR, X_KZ, walk), tint=None if T > 28.1 else (0.2, 0.2, 0.3))
    if T < 28.4:
        img, _, _ = g.render(lerp(430, 400, seg(T, 27.3, 28.4)), 1.0, fy=520)
    elif T < 32.0:
        img, _, _ = g.render(lerp(X_DOOR, X_KZ, walk), lerp(1.5, 1.7, seg(T, 28.4, 32.0)), fy=500)
    else:
        img, _, _ = g.render(X_KZ, 1.9, fy=470)
    if 27.5 <= T < 28.5:
        burst(img, "RUMMS!", W / 2, 260, T - 27.5, size=104, dur=0.95, angle=-8)
        if T < 27.8:
            D.speedlines(img, T, 0.5)
    if 28.45 <= T < 32.0:
        C.name_plate(img, "KHAMZAT", "CHIMAEV", T - 28.45, y=200, dur=1.6, size=58)
    if 30.6 <= T < 32.0:
        chip(img, "KAPUZE AUF", W / 2, 1060, 50, age=T - 30.6, angle=-4)
    if T >= 32.05:
        speech(img, W / 2, 200, "ICH MACH ALLE\nKAPUTT!", T - 32.05, size=76, tail=(-1, 1))
    return img


def two_shot(T, kz_pose, du_mouth="flat", du_brows="normal", shake=1.0):
    g = Gym(T, shake=shake, tm_label="STUFE 0", tm_speed=0.0)
    lying_du(g, T, mouth=du_mouth, brows=du_brows)
    g.person(KZ, kz_pose, X_KZ)
    return g


def sc_dialog(T):
    point = ease_out(seg(T, 34.5, 34.8))
    kz = dict(blink=blink(T, 2), gaze=(1, 0.3), mouth="teeth" if T < 37.6 else "flat",
              ra=(lerp(6, 95, point), lerp(-8, 0, point)))
    if T < 37.6:
        g = two_shot(T, kz, du_mouth="o")
        img, _, _ = g.render(lerp(850, 880, seg(T, 33.9, 37.6)), 1.35, fy=520)
        if T >= 35.5:
            speech(img, W / 2 - 60, 190, "DIE BANK\nGEHÖRT MIR.", T - 35.5, size=70, tail=(-1, 1))
        return img
    g = two_shot(T, kz, du_mouth="open")
    img, _, _ = frame(g, lerp(X_BENCH - 330, X_BENCH - 310, seg(T, 37.6, 40.5)), LIE_Y, 1.55, sy=800)
    if T >= 37.9:
        speech(img, W / 2, 190, "ICH HAB GERADE\nERST ANGEFANGEN.", T - 37.9, size=58, tail=(1, 1))
    return img


def sc_drink(T):
    grab = ease_out(seg(T, 41.1, 41.6))
    walk = ease(seg(T, 40.6, 41.1))
    drink = seg(T, 42.6, 44.0)
    g = Gym(T, tm_label="STUFE 0", tm_speed=0.0, show_shake=False)
    lying_du(g, T, mouth="o", brows="raised")
    kx = lerp(X_KZ, X_SHAKE - 160, walk)
    lift = T >= 42.4
    g.person(KZ, dict(blink=blink(T, 2) if not lift else True, gaze=(1, 0), mouth="o" if lift else "grin",
                      ra=(lerp(6, 80, grab), lerp(-8, -60, grab)) if not lift else (60, -150)), kx)
    spr_full = shake_sprite(1.0, 1.0 - drink)
    d = ImageDraw.Draw(g.w)
    d.rectangle([X_SHAKE - 60, 1000, X_SHAKE + 60, FEET], fill=(70, 72, 80), outline=OUT, width=4)

    def sfn(w, hands):
        if T < 41.1:
            paste_rot(w, spr_full, X_SHAKE, 1000 - spr_full.height / 2 + 4)
            return
        hx, hy = hands["kz"]["R"]
        if not lift:
            x, y = lerp(X_SHAKE, hx, grab), lerp(1000 - spr_full.height / 2, hy - 30, grab)
            paste_rot(w, spr_full, x, y, rot=-10)
        else:
            paste_rot(w, spr_full, hx - 10, hy - 20, rot=150)
    g.front.append(sfn)
    if T < 42.4:
        img, _, _ = g.render(lerp(1000, 1380, ease(seg(T, 40.5, 42.4))), 1.2, fy=520)
    else:
        img, _, _ = g.render(kx, lerp(1.9, 2.0, seg(T, 42.4, 44.7)), fy=470)
    if 42.6 <= T < 44.0 and int(T * 6) % 2 == 0:
        burst(img, "GLUCK GLUCK", W / 2, 160, 0.5, size=80, col=(120, 70, 40), bg=(255, 236, 190), dur=1.0,
              angle=7)
    if T >= 44.0:
        pop_text(img, "LEER.", W / 2, 420, T - 44.0, 140, RED, 9, angle=-6)
    return img


def sc_look(T):
    g = Gym(T, tm_label="STUFE 20", tm_speed=1.0, shake=0.0)
    shout = T >= 48.6
    g.staff(TR, tr_pose(T, gaze=(1, 0) if T < 46.9 else (1, -0.2), mouth="open" if shout else "flat",
                        brows="angry" if T > 45.8 else "normal", ra=(150, 20) if shout else (6, -8)), X_REC)
    img, to_s, _ = g.render(X_REC, 1.9 if T < 48.5 else 2.15, fy=560)
    if 45.0 <= T < 46.9:
        chip(img, "DER TRAINER", W / 2, 1060, 50, age=T - 45.0, angle=-3)
    if shout:
        speech(img, W / 2, 200, "ISLAM!", T - 48.65, size=120, tail=(1, 1))
    return img


def sc_treadmill(T):
    stop = T >= 54.4
    speed = 1.0 if not stop else max(0.0, 1 - (T - 54.4) * 1.5)
    g = Gym(T, tm_label="STUFE 20" if not stop else "STOPP", tm_speed=speed * 1.8, shake=0.0)
    if speed > 0.05:
        pose = dict(running(T, 2.4 * speed), blink=blink(T, 6), gaze=(1, 0), mouth="flat", brows="normal")
    else:
        pose = dict(blink=blink(T, 6), gaze=(-1, 0), mouth="flat", brows="normal")
    if 54.2 <= T < 54.6:
        pose["ra"] = (80, -10)
    g.person(IM, pose, X_TM, FEET - 50)
    img, to_s, _ = g.render(lerp(X_TM + 20, X_TM + 80, ease(seg(T, 49.6, 55.5))), lerp(1.2, 1.3, seg(T, 49.6, 55.5)),
                            fy=520)
    if T < 51.0:
        img = img.copy()
        flash(img, 0.6 * (1 - seg(T, 49.6, 50.2)), (0, 0, 0))
    if 51.9 <= T < 53.0:
        chip(img, "GANZ RUHIG", W / 2, 1060, 56, age=T - 51.9, angle=-3)
    if 53.0 <= T < 54.4:
        x, y = to_s(X_TM + 235, 650)
        arrow_label(img, "STUFE 20", x, y, T - 53.0)
    if T >= 54.4:
        burst(img, "PIEP!", W / 2 + 160, 300, T - 54.4, size=84, col=(40, 40, 46), bg=(255, 255, 255), dur=0.9,
              angle=6)
    return img


def sc_im_reveal(T):
    return KC.card(T, 55.5, IM, dict(blink=blink(T, 6), mouth="flat", brows="normal"), (20, 70, 40), (34, 100, 58),
                   "ISLAM", "MAKHACHEV", 55.6, 56.0)


def im_gym(T, im_pose, im_x=X_BENCH - 120, kz_pose=None, kz_x=X_KZ, du=True, shake=0.0):
    g = Gym(T, shake=shake, tm_label="STOPP", tm_speed=0.0)
    if du:
        lying_du(g, T, mouth="o")
    if kz_pose is not None:
        g.person(KZ, kz_pose, kz_x)
    g.person(IM, im_pose, im_x)
    return g


def sc_stare(T):
    on_kz = T >= 59.0
    ip = dict(blink=blink(T, 6), gaze=(1, 0.4) if not on_kz else (-1, 0), mouth="flat", brows="normal")
    g = im_gym(T, ip, im_x=X_SHAKE - 120, kz_pose=dict(blink=blink(T, 2), gaze=(1, 0), mouth="o" if on_kz else "grin",
                                                       brows="raised" if on_kz else "angry"),
               kz_x=X_KZ)
    if not on_kz:
        img, to_s, _ = g.render(lerp(1470, 1500, seg(T, 57.0, 59.0)), 1.7, fy=520)
        if T >= 57.8:
            x, y = to_s(X_SHAKE, 840)
            arrow_label(img, "LEER", x, y, T - 57.8)
    else:
        img, _, _ = g.render(lerp(X_KZ, X_KZ + 20, seg(T, 59.0, 60.4)), 1.9, fy=500)
        sweat(img, W / 2 + 120, 380, T, 1.2)
    return img


def sc_like(T):
    g = Gym(T, shake=0.0, tm_label="STOPP", tm_speed=0.0)
    up = ease_out(seg(T, 60.6, 60.9))
    g.staff(TR, tr_pose(T, mouth="teeth", la=(lerp(6, 150, up), 15), ra=(lerp(6, 150, up), 15)), X_REC)
    img, _, _ = g.render(X_REC, 1.7, fy=600)
    confetti(img, T, 60.5, gold=True, n=50)
    FM.cta_like(img, T - 62.9, cy=560)
    return img


def sc_faceoff(T):
    point = ease_out(seg(T, 64.4, 64.7))
    ip = dict(blink=blink(T, 6), gaze=(-1, 0), mouth="open" if 64.4 <= T < 66.8 else "flat",
              la=(lerp(6, 92, point), lerp(-8, 0, point)))
    kp = dict(blink=blink(T, 2), gaze=(1, 0), mouth="teeth" if T > 67.9 else "flat", brows="angry")
    g = im_gym(T, ip, im_x=X_KZ + 400, kz_pose=kp)
    if T < 67.3:
        img, _, _ = g.render(lerp(X_KZ + 190, X_KZ + 210, seg(T, 64.0, 67.3)), 1.4, fy=520)
        if T >= 64.4:
            speech(img, W - 300, 190, "BRUDER.\nSTELL DEN SHAKE\nZURÜCK.", T - 64.4, size=56, tail=(-1, 1))
        return img
    img, _, _ = g.render(X_KZ, lerp(2.0, 2.12, seg(T, 67.3, 69.6)), fy=560)
    if T >= 67.9:
        speech(img, W / 2 + 40, 200, "KOMM DOCH!", T - 67.9, size=84, tail=(-1, 1))
    return img


def sc_mat(T):
    """Zwei Ringer auf der Matte, geduckt voreinander."""
    g = Gym(T, shake=0.0, tm_label="STOPP", tm_speed=0.0)
    sw = math.sin(T * 3) * 6
    g.person(KZ_OFF, dict(blink=blink(T, 2), gaze=(1, 0), mouth="teeth", brows="angry", la=(70, -40), ra=(70, -40),
                          head_dy=-4), 720 + sw, rot=-12)
    g.person(IM, dict(blink=blink(T, 6), gaze=(-1, 0), mouth="flat", la=(70, -40), ra=(70, -40), head_dy=-4),
             1120 - sw, rot=12)
    img, _, _ = g.render(920, lerp(1.35, 1.45, seg(T, 69.6, 71.6)), fy=520)
    if T >= 69.75:
        chip(img, "2 RINGER", W / 2, 1060, 60, age=T - 69.75, angle=-3)
    if T >= 70.65:
        chip(img, "1 MATTE", W / 2, 1160, 60, fill=RED, fg=WHITE, age=T - 70.65, angle=4)
    return img


X_LIE = 800


def lying_kz(x, y, pose=None, sp=None, s=1.0):
    p = pose or dict(blink=False, mouth="o", brows="sad", la=(150, 20), ra=(150, 20))

    def fn(w, hands):
        put(w, sp or KZ_SAD, p, x, y, hgt(KZ) * 0.9 * s, -90)
    return fn


def kz_head(x, s=1.0):
    return x + hgt(KZ) * 0.9 * s * 0.86


GROUND = FEET - 62
TM_S = 0.72
TM_Y = FEET - 40 - 62 * TM_S


def sc_takedown(T):
    tk = 71.7
    g = Gym(T, shake=0.0, tm_label="STOPP", tm_speed=0.0)
    if T < tk:
        g.person(KZ_OFF, dict(blink=False, mouth="o", brows="raised", la=(70, -40), ra=(70, -40)), 720)
        g.person(IM, dict(blink=False, la=(60, -60), ra=(60, -60), mouth="open"),
                 lerp(1120, 880, seg(T, 71.6, tk)), rot=25)
        img, _, _ = g.render(920, 1.45, fy=520)
        return img
    g.person(DU, dict(blink=False, gaze=(-1, 0), mouth="o", brows="raised"), X_LIE + 700)
    g.top.append(lying_kz(X_LIE, GROUND, sp=KZ_SAD))
    g.person(IM, dict(sit=True, blink=blink(T, 6), la=(40, -60), ra=(40, -60), mouth="flat", head_dy=-6,
                      gaze=(1, 0.6)), X_LIE + 300, GROUND + 10)
    if T < 73.9:
        img, to_s, _ = frame(g, X_LIE + 470, GROUND, 1.05, sy=930)
    else:
        img, to_s, _ = frame(g, X_LIE + 380, GROUND, lerp(1.3, 1.4, seg(T, 73.9, 76.1)), sy=930)
    if T < tk + 0.1:
        img = D.impact_frame(img, 1 - (T - tk) / 0.1)
    if T < 73.9:
        burst(img, "TAKEDOWN!", W / 2, 260, T - tk, size=104, dur=1.5, angle=-7)
    if 72.6 <= T < 74.0:
        chip(img, "ISLAM OBEN", W / 2, 400, 54, age=T - 72.6, angle=3)
    if T >= 74.1:
        chip(img, "GANZ RUHIG. WIE IMMER.", W / 2, 300, 50, age=T - 74.1, angle=-3)
    if T < tk + 0.5:
        r = random.Random(int(T * 30))
        d = ImageDraw.Draw(img)
        for i in range(10):
            x = W / 2 + r.uniform(-300, 300)
            y = 960 + r.uniform(-60, 60)
            rr = r.uniform(20, 50) * (1 + (T - tk) * 2)
            d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=(200, 200, 200, int(200 * (1 - (T - tk) / 0.5))))
    return img


def sc_triangle(T):
    tap = T >= 77.8
    g = Gym(T, shake=0.0, tm_label="STOPP", tm_speed=0.0)
    pose = dict(blink=False, mouth="open" if tap else "o", brows="sad", la=(150, 20),
                ra=(lerp(150, 110, abs(math.sin(T * 14))) if tap else 150, 20))
    g.top.append(lying_kz(X_LIE, GROUND, pose=pose))
    g.person(IM, dict(sit=True, blink=blink(T, 6), gaze=(1, 0.6), mouth="flat", la=(100, 30), ra=(100, 30),
                      head_dy=-8), X_LIE + 360, GROUND + 10, rot=-10)
    hx = kz_head(X_LIE)
    img, _, _ = frame(g, lerp(hx - 120, hx - 100, seg(T, 76.1, 78.7)), GROUND, lerp(1.55, 1.7, seg(T, 76.1, 78.7)),
                      sy=880)
    if T < 77.8:
        burst(img, "ARMDREIECK", W / 2, 260, T - 76.2, size=92, dur=1.6, angle=-6)
    if tap and int(T * 7) % 2 == 0:
        burst(img, "TAP TAP", W / 2 - 170, 620, 0.5, size=64, col=(40, 40, 46), bg=(255, 255, 255), dur=1.0,
              angle=-6)
    if tap:
        pop_text(img, "ABGEKLOPFT", W / 2, 300, T - 77.8, 96, RED, 8, angle=4)
    return img


def sc_roll(T):
    g = Gym(T, shake=0.0, tm_label="STOPP", tm_speed=0.0)
    lift = ease_out(seg(T, 79.1, 79.7))
    roll = ease(seg(T, 80.8, 81.9))
    g.top.append(lying_kz(X_LIE, GROUND, pose=dict(blink=blink(T, 3), mouth="o",
                                                   brows="raised" if T >= 80.8 else "sad",
                                                   la=(150, 20), ra=(150, 20))))
    ix = kz_head(X_LIE) + 210
    if T >= 80.8:
        g.top.append(lambda w, h: yoga_roll(ImageDraw.Draw(w), X_LIE, GROUND, roll))
        g.person(IM, dict(blink=blink(T, 6), gaze=(-1, 0.4), mouth="flat", la=(80, -30), ra=(80, -30)), ix)
    else:
        g.person(IM, dict(blink=blink(T, 6), gaze=(-1, 0), mouth="flat", la=(lerp(6, 150, lift), 10),
                          ra=(lerp(6, 150, lift), 10)), ix)

        def mfn(w, hands):
            if T < 79.1:
                return
            hx = (hands["im"]["L"][0] + hands["im"]["R"][0]) / 2
            hy = min(hands["im"]["L"][1], hands["im"]["R"][1])
            d = ImageDraw.Draw(w)
            d.rounded_rectangle([hx - 230, hy - 20, hx + 230, hy + 20], radius=18, fill=(150, 70, 190), outline=OUT,
                                width=5)
        g.front.append(mfn)
    img, _, _ = frame(g, X_LIE + 440, GROUND, lerp(1.0, 1.08, seg(T, 78.7, 84.0)), sy=930)
    if 79.4 <= T < 80.8:
        chip(img, "YOGAMATTE", W / 2, 300, 56, age=T - 79.4, angle=-3)
    if 80.8 <= T < 82.3:
        burst(img, "ROLL!", W / 2, 260, T - 80.8, size=110, dur=1.5, angle=6)
    if T >= 82.4:
        chip(img, "NUR NOCH DER KOPF", W / 2, 300, 52, age=T - 82.4, angle=3)
    return img


TM_X = X_TM - 210


def tm_x(T):
    return TM_X - min(110, max(0.0, T - 86.6) * 9)


def roll_on_tm(g, T, x, mouth="o", brows="sad"):
    g.top.append(lying_kz(x, TM_Y, s=TM_S, pose=dict(blink=blink(T, 3), mouth=mouth, brows=brows,
                                                     la=(150, 20), ra=(150, 20))))
    g.top.append(lambda w, h: yoga_roll(ImageDraw.Draw(w), x, TM_Y, 1.0, TM_S))


def sc_tm_roll(T):
    on = T >= 85.3
    g = Gym(T, shake=0.0, tm_label="STUFE 1" if T >= 86.6 else "STOPP", tm_speed=0.25 if T >= 86.6 else 0.0)
    if on:
        roll_on_tm(g, T, tm_x(T))
        g.person(IM, dict(blink=blink(T, 6), gaze=(1, 0), mouth="flat", ra=(80, -10) if T < 86.8 else (6, -8)),
                 X_TM - 230)
    else:
        k = ease(seg(T, 84.2, 85.3))
        x = lerp(X_LIE, TM_X, k)
        y = lerp(GROUND, TM_Y, k) - math.sin(k * math.pi) * 140
        sc_ = lerp(1.0, TM_S, k)
        g.top.append(lying_kz(x, y, s=sc_, pose=dict(blink=False, mouth="o", brows="raised", la=(150, 20),
                                                     ra=(150, 20))))
        g.top.append(lambda w, h: yoga_roll(ImageDraw.Draw(w), x, y, 1.0, sc_))
        g.person(IM, dict(blink=blink(T, 6), gaze=(1, 0), mouth="flat", la=(150, -10), ra=(150, -10)),
                 x + 200)
    cx = lerp(X_LIE + 500, X_TM + 20, ease(seg(T, 84.0, 85.4)))
    img, to_s, _ = frame(g, cx, 1000, 1.2, sy=840)
    if T >= 86.7:
        pop_text(img, "STUFE 1", W / 2, 200, T - 86.7, 120, (90, 255, 120), 9, angle=-4)
    return img


def sc_give(T):
    g = Gym(T, shake=0.0, tm_label="STUFE 1", tm_speed=0.25)
    give = ease_out(seg(T, 88.1, 88.6))
    roll_on_tm(g, T, tm_x(T))
    g.person(DU, dict(blink=blink(T, 1), gaze=(1, 0), mouth="teeth" if T > 90.9 else "o",
                      brows="raised" if T < 90.9 else "normal", ra=(lerp(6, 60, give), lerp(-8, -50, give))),
             X_BENCH - 190)
    g.person(IM, dict(blink=blink(T, 6), gaze=(-1, 0), mouth="smile" if T > 90.6 else "flat",
                      la=(lerp(6, 70, give), lerp(-8, -40, give))), X_BENCH + 50)
    spr = shake_sprite(1.0, 1.0, col=(240, 210, 230))

    def sfn(w, hands):
        hx, hy = hands["im"]["L"] if give < 0.6 else hands["du"]["R"]
        paste_rot(w, spr, hx, hy - 40, rot=8)
    g.front.append(sfn)
    img, _, _ = g.render(lerp(X_BENCH - 80, X_BENCH - 60, seg(T, 87.6, 91.6)), lerp(1.3, 1.38, seg(T, 87.6, 91.6)),
                         fy=520)
    if 88.4 <= T < 90.6:
        chip(img, "NEUER SHAKE", W / 2, 1060, 54, age=T - 88.4, angle=-3)
    if T >= 90.6:
        speech(img, W / 2 + 70, 190, "TRAINING,\nBRUDER.", T - 90.6, size=70, tail=(1, 1))
    return img


def sc_shout(T):
    g = Gym(T, shake=0.0, tm_label="STUFE 1", tm_speed=0.25)
    yell = T >= 93.4
    x = tm_x(T)
    roll_on_tm(g, T, x, mouth="open" if yell else "o", brows="angry" if yell else "sad")
    img, _, _ = frame(g, kz_head(x, TM_S), TM_Y, lerp(2.2, 2.35, seg(T, 91.6, 94.9)), sx=W / 2 + 60, sy=720)
    if yell:
        speech(img, W / 2, 200, "ICH MACH ALLE\nKAPUTT!", T - 93.45, size=74, tail=(1, 1))
    sweat(img, W / 2 + 60, 560, T, 1.0)
    return img


def sc_morgen(T):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    sunburst(img, T, (20, 70, 40), (34, 100, 58), cy=560)
    z = lerp(1.0, 1.06, seg(T, 94.9, 97.2))
    put(img, IM, dict(blink=blink(T, 6), mouth="open" if 96.4 <= T < 96.9 else "flat", brows="normal"),
        W / 2, 560 + 1450 * z * 0.84, 1450 * z)
    if T >= 96.45:
        pop_text(img, "MORGEN.", W / 2, 1040, T - 96.45, 180, (255, 214, 40), 10, angle=-5)
    return img


def sc_end(T):
    g = Gym(T, shake=0.0, tm_label="STUFE 1", tm_speed=0.25)
    roll_on_tm(g, T, tm_x(T))
    g.person(DU, dict(blink=blink(T, 1), gaze=(1, 0), mouth="teeth", ra=(60, -50)), 1560)
    g.person(IM, dict(blink=blink(T, 6), mouth="smile", ra=(150, 15)), 1760)
    spr = shake_sprite(1.0, 1.0, col=(240, 210, 230))
    g.front.append(lambda w, h: paste_rot(w, spr, h["du"]["R"][0], h["du"]["R"][1] - 40, rot=8))
    img, _, _ = g.render(1900, 1.0)
    flash(img, 0.55, (0, 0, 0))
    D.cta_end(img, T, 97.3, 98.9)
    if T > TOTAL - 0.4:
        flash(img, seg(T, TOTAL - 0.4, TOTAL), (0, 0, 0))
    return img


SHOTS = [
    (0.0, "roulette", sc_roulette),
    (4.4, "eyes", sc_eyes),
    (5.1, "kz_card", sc_kz_card),
    (7.4, "roulette2", sc_roulette),
    (13.45, "im_card", sc_im_card),
    (15.0, "grill", sc_grill),
    (19.4, "outside", sc_outside),
    (22.3, "empty", sc_empty),
    (23.5, "bench", sc_bench),
    (27.3, "door", sc_door),
    (33.9, "dialog", sc_dialog),
    (40.5, "drink", sc_drink),
    (44.7, "look", sc_look),
    (49.6, "treadmill", sc_treadmill),
    (55.5, "im_reveal", sc_im_reveal),
    (57.0, "stare", sc_stare),
    (60.4, "like", sc_like),
    (64.0, "faceoff", sc_faceoff),
    (69.6, "mat", sc_mat),
    (71.6, "takedown", sc_takedown),
    (76.1, "triangle", sc_triangle),
    (78.7, "roll", sc_roll),
    (84.0, "tm_roll", sc_tm_roll),
    (87.6, "give", sc_give),
    (91.6, "shout", sc_shout),
    (94.9, "morgen", sc_morgen),
    (97.2, "end", sc_end),
]
CUTS = [28.4, 32.0, 37.6, 42.4, 48.5, 59.0, 67.3, 73.9]


def shot_at(T):
    cur = SHOTS[0]
    for s in SHOTS:
        if T >= s[0]:
            cur = s
    return cur


RED_WORDS = {"greift", "verteidigt", "chimaev.", "nein.", "fast.", "makhachev.", "passiert.", "fitnessstudio.",
             "leer.", "hantelbank.", "protein-shake", "tür", "kaputt!", "mir.", "angefangen.", "shake", "islam!",
             "20.", "stopp.", "like", "zurück.", "doch!", "ringer.", "matte.", "takedown.", "armdreieck.", "ab.",
             "yogamatte", "1.", "bruder.", "morgen.", "speicher", "video.", "klaut."}
FIX = {"Hamzad": "Khamzat", "Hamzad.": "Khamzat.", "Chimayev.": "Chimaev.", "Kabib?": "Khabib?", "John": "Jon",
       "Islam-Macherchef.": "Makhachev.", "Lehr.": "Leer.", "Handelbank.": "Hantelbank.",
       "Proteinshake": "Protein-Shake", "Stop.": "Stopp.", "raus": "raus-"}


def load_words():
    import json
    raw = json.load(open(os.path.join(C.WORK, "words.json")))
    merged = []
    for w in raw:
        w = dict(w)
        if merged and w["w"].startswith("-"):
            merged[-1]["w"] += w["w"]
            merged[-1]["e"] = w["e"]
            continue
        merged.append(w)
    out = []
    for i, w in enumerate(merged):
        s = w["w"]
        if s == "Islam-Macherchef.":
            out.append({"w": "Islam", "t0": w["s"], "t1": w["s"] + 0.3, "red": False})
            out.append({"w": "Makhachev.", "t0": w["s"] + 0.3, "t1": w["e"], "red": True})
            continue
        if s == "Shake" and i + 1 < len(merged) and merged[i + 1]["w"] == "ist" and w["s"] > 95:
            s = "schick"
        if s == "ist" and w["s"] > 95:
            s = "es"
        s = FIX.get(s, s)
        out.append({"w": s, "t0": w["s"], "t1": w["e"], "red": s.lower() in RED_WORDS})
    # „raus- schaut.“ -> „rausschaut.“
    for i in range(len(out) - 1):
        if out[i]["w"] == "raus-" and out[i + 1]["w"] == "schaut.":
            out[i]["w"] = "rausschaut."
            out[i]["t1"] = out[i + 1]["t1"]
            out[i + 1]["w"] = ""
    return [w for w in out if w["w"]]


def caption_y(name):
    return {"roulette": 548, "roulette2": 548, "eyes": 760, "kz_card": 1040, "im_card": 1080,
            "grill": 1130, "end": 1090, "outside": 1120, "empty": 1100, "im_reveal": 1080, "morgen": 230,
            "takedown": 1150, "triangle": 1150, "roll": 1150, "tm_roll": 1150, "shout": 1120}.get(name, 905)


# ------------------------------------------------------------------ Kamera
def build_cam():
    cam = fx.Cam(W, H)
    cam.punch(0.03, 0.08, 0.5)
    prev = None
    for i in range(int(TOP_LAND * FPS) + 2):
        T = i / FPS
        cell = math.floor(top_pos(T) + 0.5)
        if prev is not None and cell != prev and T > 1.6:
            cam.punch(T, 0.02, 0.1)
        prev = cell
    cam.hit(TOP_LAND, 0.7)
    for t, s in ((5.2, 1.2), (6.15, 1.0), (T_KH, 0.6), (10.45, 0.9), (11.4, 0.6), (12.45, 0.6), (T_IM, 1.1),
                 (13.5, 0.9), (13.85, 0.8), (14.2, 0.5), (15.1, 0.6), (16.3, 0.9), (17.4, 1.2), (19.7, 0.6),
                 (21.5, 0.6), (22.7, 1.0), (24.4, 0.5), (25.6, 0.5), (27.5, 1.4), (28.45, 0.6), (30.6, 0.6),
                 (32.05, 1.3), (35.5, 0.7), (37.9, 0.7), (41.1, 0.5), (44.0, 1.1), (48.65, 1.5), (51.9, 0.5),
                 (53.0, 0.6), (54.4, 0.8), (55.55, 1.0), (59.0, 0.8), (62.9, 0.6), (64.4, 0.7), (67.9, 1.0),
                 (69.75, 0.6), (70.65, 0.6), (71.7, 1.8), (72.6, 0.6), (74.1, 0.6), (76.2, 1.2), (77.8, 1.2),
                 (79.4, 0.6), (80.8, 1.2), (82.4, 0.7), (85.3, 0.9), (86.7, 1.0), (88.4, 0.5), (90.6, 0.7),
                 (93.45, 1.0), (96.45, 1.6)):
        cam.hit(t, s)
    for t in (5.2, 17.4, 32.05, 48.65, 71.7, 96.45):
        cam.pulse(t, a=0.4, dur=0.5)
    cam.zblur(4.2, 4.4, 0.15)
    cam.shake(27.5, 14, 0.5)
    cam.shake(32.05, 12, 0.6)
    cam.shake(48.65, 16, 0.6)
    cam.shake(71.7, 20, 0.6)
    cam.shake(77.8, 10, 0.8)
    cam.shake(96.45, 16, 0.5)
    for t0, name, fn in SHOTS[1:]:
        if name not in ("end", "eyes", "kz_card"):
            cam.whip(t0, 70)
    for t in CUTS:
        cam.whip(t, 50)
    return cam


def render_frame(args):
    try:
        _render_frame(args)
    except Exception:
        import traceback
        print("FEHLER bei", args[0] / FPS, traceback.format_exc()[-1500:], flush=True)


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
    if name not in ("kz_card", "im_card", "im_reveal"):
        C.captions(img, GROUPS, T, y=caption_y(name), size=58 if name.startswith("roulette") else 62)
    KC.parody(img)
    KC.grade(img, i).save(dst, compress_level=1)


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
