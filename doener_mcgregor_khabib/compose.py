"""Komponiert alle Frames für „Wer greift dich an? Wer verteidigt dich?“ – McGregor im Dönerladen.

  python compose.py <work> <outframes> [--range a b] [--frames t1,t2,...] [--jobs N]

Flacher 2D-Comic-Look (PIL), Bausteine aus dem Kassen-Video (Roulette, Karten, Grill, Takedown,
Untertitel, Kamera). Neu: Dönerladen bei Nacht, Spieß, Tresen, Vorhang, Fladenbrot und der
„Conor im Dürüm“.
"""
import importlib.util
import math
import os
import random
import sys
from multiprocessing import Pool

from PIL import Image, ImageDraw, ImageFilter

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
TOTAL = 97.6
flash, glow_spot, confetti = C.flash, C.glow_spot, C.confetti
seg, ease, ease_out, lerp, clamp = C.seg, C.ease, C.ease_out, C.lerp, C.clamp
font, speech = C.font, M.speech
put, blink, pop_text, burst, chip, qmark = KC.put, KC.blink, KC.pop_text, KC.burst, KC.chip, KC.qmark
sweat, paste_rot, view, arrow_label, sunburst = KC.sweat, KC.paste_rot, KC.view, KC.arrow_label, KC.sunburst
GROUPS = None
CAM = None

# ------------------------------------------------------------------ Figuren
MC = dict(KC.MC, extras=tuple(KC.MC.get("extras", ())) + ("shades",), name="mc_sh")
MC_SAD = dict(KC.MC_SAD, name="mc_sad")
MC_SAD_SH = dict(MC_SAD, extras=tuple(MC_SAD.get("extras", ())) + ("shades",), name="mc_sad_sh")
KH, KH_AP = KC.KH, KC.KH_AP
DU = KC.DU
DM = P.spec(skin=P.SKIN["tan"], hair="short", hair_col=(30, 24, 20), beard="mustache", beard_col=(30, 24, 20),
            top="tshirt", top_col=(245, 245, 245), sleeve="short", bottom="pants", bottom_col=(40, 40, 44),
            extras=("apron",), height=1.76, build=1.12, belly=True, mouth="smile", brows="normal", name="dm")
DM["apron_col"] = (230, 230, 232)

# Roulette
_bx = {n: sp for n, sp in P.roulette_boxers()}
JJ = F.mma(skin=(104, 66, 44), hair="buzz", hair_col=(18, 14, 12), beard="stubble", beard_col=(20, 15, 12),
           height=1.93, build=1.0, mouth="flat", brows="angry", name="jj", bottom_col=(20, 20, 24),
           band_col=(240, 240, 240))
NG = F.mma(skin=(70, 44, 32), hair="buzz", hair_col=(30, 20, 15), beard="stubble", beard_col=(20, 14, 10),
           height=1.93, build=1.3, mouth="flat", brows="angry", name="ng", bottom_col=(20, 20, 24),
           band_col=(200, 30, 30))
KH_MMA = F.mma(skin=(214, 168, 130), hair="buzz", hair_col=(28, 22, 18), beard="full", beard_col=(34, 26, 20),
               height=1.78, build=1.12, mouth="flat", brows="angry", name="kh_mma", bottom_col=(20, 20, 24),
               band_col=(200, 30, 30))
TOP_CELLS = KC.TOP_CELLS
BOT_CELLS = [("OPA HEINZ", KC.OPA, "HAT EINEN STOCK"), ("JON JONES", JJ, "DREHT KICKS"),
             ("TYSON", _bx["TYSON"], "BEISST"), ("NGANNOU", NG, "HAUT AM HÄRTESTEN"),
             ("USYK", KC.USYK, "LÄCHELT NUR"), ("KHABIB", KH_MMA, "SMASH"),
             ("DEIN COUSIN", KC.COUSIN, "FILMT NUR"), ("HAUSMEISTER", KC.HAUS, "HAT SCHLÜSSEL")]
NT, NB = len(TOP_CELLS), len(BOT_CELLS)
I_MC, I_JJ, I_NG, I_KH = KC.I_MC, 1, 3, 5
CH = KC.CH
TOP_Y, BOT_Y = KC.TOP_Y, KC.BOT_Y
TOP_LAND = 3.5
POS_T = 2 * NT + I_MC
POS_JJ, POS_NG, POS_KH = NB + I_JJ, NB + I_NG, NB + I_KH
T_JJ, T_NG0, T_NG, T_KH0, T_KH = 7.9, 9.75, 10.2, 11.45, 12.1


def top_pos(T):
    return ease_out(seg(T, 0.0, TOP_LAND), 3.0) * POS_T


def bot_pos(T):
    if T < 6.6:
        return 0.35 * T - 0.2
    if T < T_JJ:
        a = 0.35 * 6.6 - 0.2
        return lerp(a, POS_JJ, ease_out(seg(T, 6.6, T_JJ), 3.0))
    if T < T_NG0:
        return POS_JJ
    if T < T_NG:
        return lerp(POS_JJ, POS_NG, ease(seg(T, T_NG0, T_NG)))
    if T < T_KH0:
        return POS_NG
    return lerp(POS_NG, POS_KH, ease_out(seg(T, T_KH0, T_KH), 2.4))


def roulette(T):
    img = Image.new("RGBA", (W, H), (10, 12, 20, 255))
    top_dim = bot_dim = lit_t = lit_b = 0.0
    if T < 1.64:
        bot_dim, lit_t = 0.55, 1.0
    elif T < 3.9:
        lit_b = 1.0
    else:
        top_dim = 0.35 if T > 6.6 else 0.0
        lit_b = 1.0 if T > 6.6 else 0.0
    landed_t = I_MC if T > TOP_LAND else None
    landed_b = I_KH if T >= T_KH else None
    KC.title_row(img, 22, "WER ", "GREIFT", " DICH AN?", (235, 40, 45), top_dim)
    KC.strip(img, TOP_CELLS, top_pos(T), TOP_Y, top_dim, landed_t, lit_t)
    KC.title_row(img, 622, "WER ", "VERTEIDIGT", " DICH?", (255, 200, 40), bot_dim)
    KC.strip(img, BOT_CELLS, bot_pos(T), BOT_Y, bot_dim, landed_b, lit_b)
    cyb = BOT_Y + CH / 2
    if 8.22 <= T < 9.3:
        chip(img, "JON JONES?", W / 2, BOT_Y + 70, 40, age=T - 8.22, angle=-5)
    if 9.3 <= T < 9.95:
        burst(img, "NEIN!", W / 2, cyb, T - 9.3, size=96, dur=0.65)
    if 10.22 <= T < 11.12:
        chip(img, "NGANNOU?", W / 2, BOT_Y + 70, 40, age=T - 10.22, angle=5)
    if 11.12 <= T < 11.6:
        burst(img, "FAST!", W / 2, cyb, T - 11.12, size=90, col=(40, 40, 46), bg=(255, 255, 255), dur=0.48)
    if T >= T_KH:
        confetti(img, T, T_KH, gold=True, n=60)
    if TOP_LAND <= T < 3.9:
        flash(img, 0.5 * (1 - seg(T, TOP_LAND, TOP_LAND + 0.2)))
    return img


def sc_roulette(T):
    return roulette(T)


def sc_eyes(T):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    k = seg(T, 3.95, 4.3)
    d = ImageDraw.Draw(img)
    for sx in (-1, 1):
        glow_spot(img, W / 2 + sx * 70, 560, 150, (90, 255, 140), 0.7 * k)
        if k > 0:
            r = 22 * (0.6 + 0.4 * k)
            d.ellipse([W / 2 + sx * 70 - r, 560 - r * 0.6, W / 2 + sx * 70 + r, 560 + r * 0.6], fill=(220, 255, 230))
    return img


def sc_mc_card(T):
    return KC.card(T, 4.7, MC, dict(blink=blink(T, 2), mouth="grin"), (30, 110, 60), (44, 140, 76), "CONOR",
                   "McGREGOR", 4.8, 5.54)


def sc_kh_card(T):
    img = KC.card(T, 12.15, KH, dict(blink=blink(T, 6), mouth="flat"), (30, 40, 70), (50, 66, 110), "KHABIB",
                  "NURMAGOMEDOV", 12.18, 12.64)
    if T >= 13.2:
        chip(img, "VERTEIDIGT DICH", W / 2, 1010, 46, age=T - 13.2, angle=-4)
    return img


def sc_grill_mc(T):
    return KC.grill(T, 14.0, MC_SAD_SH, "BRUDER...", 14.08, "CONOR IST SCHON", 15.24, "GEGRILLT", 16.48)


# ------------------------------------------------------------------ Requisiten
def doener_sprite(s, bitten=False):
    s *= 0.55
    w, h = int(230 * s), int(170 * s)
    im = Image.new("RGBA", (w + 20, h + 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    lw = max(2, int(4 * s))
    cx = w / 2 + 10
    # Füllung oben raus
    for i, col in enumerate(((120, 70, 40), (90, 170, 60), (220, 50, 40), (250, 250, 250), (150, 90, 50))):
        r = random.Random(i)
        for k in range(5):
            x = 30 * s + r.uniform(0, w - 60 * s)
            y = 26 * s + r.uniform(-8, 14) * s
            d.ellipse([x, y, x + 34 * s, y + 24 * s], fill=col, outline=OUT, width=max(1, lw - 2))
    d.pieslice([10, -h * 0.55, w + 10, h + 10], 0, 180, fill=(232, 190, 120), outline=OUT, width=lw)
    for k in range(4):
        x = 40 * s + k * 45 * s
        d.ellipse([x, h * 0.55, x + 12 * s, h * 0.55 + 8 * s], fill=(200, 150, 80))
    if bitten:
        for k in range(3):
            d.ellipse([w - 40 * s + k * 18 * s, 10 + k * 26 * s, w + 30 * s + k * 18 * s, 80 * s + k * 26 * s],
                      fill=(0, 0, 0, 0))
        mask = Image.new("L", im.size, 255)
        md = ImageDraw.Draw(mask)
        for k in range(3):
            md.ellipse([w - 30 * s, -20 * s + k * 40 * s, w + 50 * s, 40 * s + k * 40 * s], fill=0)
        im.putalpha(Image.composite(im.split()[3], Image.new("L", im.size, 0), mask))
    return im


def spit(d, x, top, bot, meat, T=0.0):
    """Drehspieß: meat 1 = voll, 0 = leer."""
    d.line([(x, top - 40), (x, bot + 30)], fill=(150, 150, 160), width=10)
    d.rectangle([x - 70, bot + 30, x + 70, bot + 50], fill=(90, 90, 96), outline=OUT, width=3)
    if meat > 0.02:
        rt, rb = 30 + 80 * meat, 20 + 55 * meat
        pts = [(x - rt, top), (x + rt, top), (x + rb, bot), (x - rb, bot)]
        d.polygon(pts, fill=(150, 86, 44), outline=OUT, width=4)
        for k in range(7):
            y = top + (bot - top) * (k + 0.5) / 7 + (T * 40) % 20
            if y < bot:
                ww = lerp(rt, rb, (y - top) / (bot - top))
                d.line([(x - ww + 6, y), (x + ww - 6, y)], fill=(110, 60, 30), width=4)
    else:
        d.rectangle([x - 20, top - 6, x + 20, top + 6], fill=(170, 170, 180), outline=OUT, width=2)
    # Heizwand
    d.rounded_rectangle([x + 110, top - 30, x + 150, bot + 20], radius=10, fill=(80, 80, 86), outline=OUT, width=3)
    for k in range(5):
        y = top + k * (bot - top) / 5 + 20
        d.rectangle([x + 116, y, x + 144, y + 30], fill=(255, int(120 + 30 * math.sin(T * 6 + k)), 40))


def flatbread_sprite(s):
    w, h = int(520 * s), int(120 * s)
    im = Image.new("RGBA", (w + 20, h + 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([10, 10, w + 10, h + 10], fill=(236, 198, 132), outline=OUT, width=max(2, int(5 * s)))
    r = random.Random(4)
    for k in range(26):
        x, y = r.uniform(40, w - 30) * 1, r.uniform(25, h - 10)
        d.ellipse([x, y, x + 14 * s, y + 9 * s], fill=(196, 140, 70))
    return im


# ------------------------------------------------------------------ Dönerladen (Welt 2200 x 1280)
WW = 2200
FEET = 1190
CNT_Y = 870          # Tresenoberkante
CNT_X0 = 1280        # Tresen beginnt hier (rechts davon)
PH = 640
FACE_Y = 640
X_DOOR, X_CUR = 170, 520
X_DU, X_MC, X_KH = 990, 1180, 860
X_DM, X_SPIT = 1640, 1930
_BG = {}


def hgt(sp):
    return PH * sp["height"] / 1.8


def bg_shop():
    if "shop" in _BG:
        return _BG["shop"]
    im = Image.new("RGBA", (WW, H), (236, 236, 240, 255))
    d = ImageDraw.Draw(im)
    # Fliesen
    for y in range(120, 760, 56):
        for x in range(0, WW, 56):
            c = (232, 236, 242) if ((x + y) // 56) % 2 else (214, 226, 240)
            d.rectangle([x, y, x + 56, y + 56], fill=c, outline=(200, 206, 216))
    for x in range(0, WW, 56):
        d.rectangle([x, 640, x + 56, 668], fill=(30, 110, 190) if (x // 56) % 2 else (220, 40, 40))
    # Boden
    for y in range(760, H, 64):
        for x in range(0, WW, 64):
            c = (176, 128, 90) if ((x + y) // 64) % 2 else (196, 146, 104)
            d.rectangle([x, y, x + 64, y + 64], fill=c)
    d.line([(0, 760), (WW, 760)], fill=OUT, width=4)
    # Decke mit Lampen
    d.rectangle([0, 0, WW, 120], fill=(40, 44, 54))
    for x in range(120, WW, 330):
        d.rounded_rectangle([x, 96, x + 180, 112], radius=6, fill=(255, 250, 220), outline=OUT, width=2)
    # Menütafel hinter dem Tresen
    d.rounded_rectangle([1340, 150, 2160, 400], radius=16, fill=(24, 26, 30), outline=OUT, width=6)
    f, f2 = font("anton", 46), font("anton", 40)
    for j, (n, pz) in enumerate((("DÖNER", "7,50 €"), ("DÜRÜM", "8,00 €"), ("LAHMACUN", "6,00 €"))):
        y = 166 + j * 74
        d.text((1380, y), n, font=f, fill=(255, 214, 40))
        tw = d.textlength(pz, font=f2)
        d.text((2120 - tw, y + 4), pz, font=f2, fill=WHITE)
    # Eingangstür links
    d.rectangle([X_DOOR - 130, 250, X_DOOR + 130, 760], fill=(90, 96, 106), outline=OUT, width=6)
    _BG["shop"] = im
    return im


def door(d, open_k, T):
    x0, x1, y0, y1 = X_DOOR - 112, X_DOOR + 112, 268, 760
    d.rectangle([x0, y0, x1, y1], fill=(14, 18, 40))
    r = random.Random(2)
    for k in range(14):
        x, y = r.uniform(x0 + 10, x1 - 10), r.uniform(y0 + 10, y0 + 200)
        d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(255, 255, 230))
    dw = (x1 - x0) * (1 - 0.88 * open_k)
    d.polygon([(x0, y0), (x0 + dw, y0 + 20 * open_k), (x0 + dw, y1 - 20 * open_k), (x0, y1)], fill=(170, 210, 235),
              outline=OUT)
    d.line([(x0, y0), (x0 + dw, y0 + 20 * open_k), (x0 + dw, y1 - 20 * open_k), (x0, y1), (x0, y0)], fill=OUT,
           width=6)
    if dw > 150:
        f = font("anton", 34)
        d.rounded_rectangle([x0 + dw / 2 - 70, 360, x0 + dw / 2 + 70, 410], radius=8, fill=(220, 40, 40),
                            outline=OUT, width=3)
        d.text((x0 + dw / 2 - 48, 362), "OFFEN", font=f, fill=WHITE)


def curtain(d, open_k, T):
    x0, x1, y0, y1 = X_CUR - 140, X_CUR + 140, 230, 760
    d.rectangle([x0 - 14, y0 - 14, x1 + 14, y1], fill=(110, 70, 40), outline=OUT, width=5)
    d.rectangle([x0, y0, x1, y1], fill=(20, 16, 14) if open_k < 0.05 else (255, 230, 180))
    half = (x1 - x0) / 2 * (1 - 0.82 * open_k)
    for side in (-1, 1):
        xa = x0 if side < 0 else x1
        xb = xa - side * half
        n = 5
        for k in range(n):
            xx0 = lerp(xa, xb, k / n)
            xx1 = lerp(xa, xb, (k + 1) / n)
            sway = math.sin(T * 4 + k) * 6 * open_k
            col = (200, 40, 50) if k % 2 else (230, 60, 66)
            d.polygon([(xx0, y0), (xx1, y0), (xx1 + sway, y1), (xx0 + sway, y1)], fill=col, outline=OUT)
    d.rectangle([x0 - 20, y0 - 24, x1 + 20, y0], fill=(60, 60, 66), outline=OUT, width=3)


def counter_fg():
    if "cnt" in _BG:
        return _BG["cnt"]
    im = Image.new("RGBA", (WW, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([CNT_X0, CNT_Y, WW + 5, 1230], fill=(176, 180, 190), outline=OUT, width=5)
    for x in range(CNT_X0 + 30, WW, 140):
        d.rectangle([x, CNT_Y + 60, x + 100, 1180], fill=(160, 164, 174), outline=(120, 124, 134), width=3)
    d.rectangle([CNT_X0 - 10, CNT_Y - 6, WW + 5, CNT_Y + 20], fill=(210, 214, 222), outline=OUT, width=4)
    # Glasaufsatz mit Salatschalen
    gx0 = CNT_X0 + 220
    for k, col in enumerate(((90, 170, 60), (220, 50, 40), (250, 250, 250), (240, 180, 60), (120, 60, 120))):
        x = gx0 + k * 120
        d.rounded_rectangle([x, CNT_Y - 40, x + 100, CNT_Y - 4], radius=6, fill=(200, 204, 212), outline=OUT, width=3)
        d.ellipse([x + 8, CNT_Y - 56, x + 92, CNT_Y - 26], fill=col, outline=OUT, width=2)
    g = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(g).polygon([(gx0 - 20, CNT_Y - 6), (gx0 - 20, CNT_Y - 150), (gx0 + 620, CNT_Y - 150),
                               (gx0 + 620, CNT_Y - 6)], fill=(190, 230, 250, 70))
    im.alpha_composite(g)
    d.line([(gx0 - 20, CNT_Y - 150), (gx0 + 620, CNT_Y - 150)], fill=OUT, width=4)
    d.line([(gx0 - 20, CNT_Y - 150), (gx0 - 20, CNT_Y - 6)], fill=OUT, width=4)
    _BG["cnt"] = im
    return im


class Shop:
    def __init__(self, T, meat=1.0, door_k=0.0, cur_k=0.0):
        self.T = T
        self.w = bg_shop().copy()
        d = ImageDraw.Draw(self.w)
        door(d, door_k, T)
        curtain(d, cur_k, T)
        spit(d, X_SPIT, 470, 820, meat, T)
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
        w.alpha_composite(counter_fg())
        for fn in self.top:
            fn(w, hands)
        for sp, pose, x, y, h, rot, tint, al in self.people:
            hands[sp["name"]] = put(w, sp, pose, x, y, h, rot, tint=tint, alpha=al)
        for fn in self.front:
            fn(w, hands)
        cy = face_y - fy / z + H / (2 * z)
        img, to_s = view(w, cx, cy, z)
        return img, to_s, hands


def dm_pose(T, **kw):
    p = dict(blink=blink(T, 5), gaze=(-1, 0), mouth="smile")
    p.update(kw)
    return p


def doener_at(x, y, s=1.0, rot=0.0, bitten=False):
    spr = doener_sprite(s, bitten)

    def fn(w, hands):
        paste_rot(w, spr, x, y - spr.height / 2 + 6, rot)
    return fn


# ------------------------------------------------------------------ Szenen
def sc_outside(T):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    d = ImageDraw.Draw(img)
    for y in range(H):
        k = min(1, y / 900)
        d.line([(0, y), (W, y)], fill=(int(lerp(8, 30, k)), int(lerp(10, 26, k)), int(lerp(36, 70, k))))
    for i in range(30):
        r = random.Random(i)
        x, y = r.uniform(10, W - 10), r.uniform(20, 340)
        a = 0.5 + 0.5 * math.sin(T * 3 + i)
        d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(255, 255, 220, int(220 * a)))
    d.ellipse([520, 70, 640, 190], fill=(250, 246, 220))
    z = lerp(1.0, 1.1, seg(T, 17.9, 21.2))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    ld.rectangle([-20, 470, W + 20, 1010], fill=(70, 60, 56), outline=OUT, width=5)
    for x in range(-20, W, 60):
        for y in range(470, 1010, 30):
            ld.rectangle([x + (15 if (y // 30) % 2 else 0), y, x + 58 + (15 if (y // 30) % 2 else 0), y + 28],
                         outline=(56, 48, 44), width=2)
    on = T >= 20.26
    ld.rounded_rectangle([60, 360, W - 60, 470], radius=18, fill=(200, 30, 36), outline=OUT, width=6)
    f = font("anton", 78)
    s = "DÖNER · 24H"
    tw = ld.textlength(s, font=f)
    ld.text((W / 2 - tw / 2, 366), s, font=f, fill=(255, 236, 120) if on else (120, 70, 60), stroke_width=3,
            stroke_fill=OUT)
    ld.rectangle([60, 560, 470, 900], fill=(255, 226, 150) if on else (90, 80, 60), outline=OUT, width=6)
    ld.rectangle([500, 600, 660, 1010], fill=(255, 236, 180) if on else (90, 80, 60), outline=OUT, width=6)
    if on:
        spit(ld, 260, 640, 860, 0.25, T)
    ld.rectangle([-20, 1010, W + 20, H + 20], fill=(46, 46, 52))
    for x in range(-20, W, 140):
        ld.line([(x + 30, 1080), (x + 100, 1080)], fill=(220, 220, 220), width=6)
    big = lay.resize((int(W * z), int(H * z)), Image.BICUBIC)
    img.alpha_composite(big, (int(W / 2 - W * z / 2), int(H / 2 - H * z / 2)))
    if on:
        glow_spot(img, W / 2, 420, 420, (255, 120, 80), 0.5 * (1 - seg(T, 20.26, 20.9)) + 0.18)
    if T >= 17.96:
        chip(img, "FREITAG · 3:00 UHR", W / 2, 230, 44, age=T - 17.96, angle=-3)
    return img


def sc_order(T):
    st = Shop(T)
    st.staff(DM, dm_pose(T, mouth="smile"), X_DM)
    du_mouth = "o" if T < 22.3 else "smile"
    st.person(DU, dict(blink=blink(T, 1), gaze=(1, 0), mouth=du_mouth), X_DU + 140)
    give = ease_out(seg(T, 23.2, 23.6))
    if T >= 23.2:
        st.top.append(doener_at(lerp(X_DM - 120, CNT_X0 + 70, give), CNT_Y - 30 * math.sin(give * math.pi)))
    cx = lerp(1150, 1330, ease(seg(T, 21.2, 24.3)))
    img, to_s, _ = st.render(cx, 1.12)
    if 21.4 <= T < 22.4:
        burst(img, "GRUMMEL", W / 2 - 120, 900, T - 21.4, size=62, col=(140, 80, 30), bg=(255, 236, 190), dur=1.0,
              angle=-6)
    if T >= 22.5:
        x, y = to_s(CNT_X0 + 70, CNT_Y - 160)
        arrow_label(img, "DER LETZTE DÖNER", x, y, T - 22.5)
    return img


def sc_spit(T):
    img = Image.new("RGBA", (W, H), (226, 232, 240, 255))
    lay = bg_shop().crop((1600, 100, 1600 + W, 100 + H)).copy()
    d = ImageDraw.Draw(lay)
    meat = 1.0 - ease(seg(T, 24.36, 25.3))
    spit(d, 330, 420, 1000, meat, T)
    z = lerp(1.0, 1.1, seg(T, 24.3, 25.6))
    big = lay.resize((int(W * z), int(H * z)), Image.BICUBIC)
    img.alpha_composite(big, (int((W - W * z) / 2), int((H - H * z) / 2)))
    if T >= 25.38:
        pop_text(img, "LEER.", W / 2, 260, T - 25.38, 140, RED, 9, angle=-6)
    return img


def sc_door(T):
    open_k = ease_out(seg(T, 26.3, 26.6))
    st = Shop(T, meat=0.0, door_k=open_k)
    st.staff(DM, dm_pose(T, mouth="o" if T > 26.4 else "smile"), X_DM)
    st.person(DU, dict(blink=False if T > 26.4 else blink(T, 1), gaze=(-1, 0), mouth="o" if T > 26.4 else "smile",
                       brows="raised" if T > 26.4 else "normal"), X_DU + 140)
    st.top.append(doener_at(CNT_X0 + 70, CNT_Y))
    if T >= 26.5:
        walk = ease(seg(T, 27.5, 29.0))
        st.person(MC, dict(blink=blink(T, 2), gaze=(1, 0), mouth="grin", walk=(T * 2) % 1 if 27.5 < T < 29 else 0),
                  lerp(X_DOOR, X_DU - 160, walk), tint=None if T > 26.9 else (0.2, 0.2, 0.3))
    if T < 27.9:
        img, to_s, _ = st.render(lerp(430, 400, seg(T, 25.6, 27.9)), 1.0, fy=520)
    else:
        img, to_s, _ = st.render(lerp(700, 860, ease(seg(T, 27.9, 29.3))), lerp(1.35, 1.6, seg(T, 27.9, 31.5)),
                                 fy=500)
    if 26.32 <= T < 27.3:
        burst(img, "RUMMS!", W / 2, 260, T - 26.32, size=104, dur=0.95, angle=-8)
        if T < 26.6:
            D.speedlines(img, T, 0.5)
    if T >= 28.0:
        C.name_plate(img, "CONOR", "McGREGOR", T - 28.0, y=200, dur=1.3, size=58)
    if T >= 29.32:
        chip(img, "SONNENBRILLE", W / 2 - 120, 1000, 46, age=T - 29.32, angle=-4)
    if T >= 30.5:
        chip(img, "NACHTS.", W / 2 + 170, 1090, 50, fill=RED, fg=WHITE, age=T - 30.5, angle=5)
    return img


def two_shot(T, mc_pose, du_pose, doener=True, bitten=False):
    st = Shop(T, meat=0.0)
    st.staff(DM, dm_pose(T, mouth="flat"), X_DM)
    st.person(DU, du_pose, X_DU + 150)
    st.person(MC, mc_pose, X_MC - 300)
    if doener:
        st.top.append(doener_at(CNT_X0 + 70, CNT_Y, bitten=bitten))
    return st


def sc_dialog(T):
    mc = dict(blink=blink(T, 2), gaze=(1, 0), mouth="grin" if T < 34.3 else "flat")
    du = dict(blink=blink(T, 1), gaze=(-1, 0), mouth="flat" if T < 35.3 else "open", brows="normal")
    st = two_shot(T, mc, du)
    if T < 34.3:
        img, _, _ = st.render(lerp(1010, 990, seg(T, 31.5, 34.3)), 1.3, fy=520)
        if T >= 32.38:
            speech(img, W / 2 - 40, 190, "DER DÖNER\nGEHÖRT MIR.", T - 32.38, size=66, tail=(-1, 1))
        return img
    img, _, _ = st.render(lerp(1090, 1110, seg(T, 34.3, 36.9)), 1.4, fy=520)
    if T >= 35.36:
        speech(img, W / 2 + 40, 190, "ICH HAB SCHON\nBEZAHLT.", T - 35.36, size=60, tail=(1, 1))
    return img


def sc_bite(T):
    grab = ease_out(seg(T, 37.3, 37.8))
    bite = T >= 39.5
    st = two_shot(T, dict(blink=blink(T, 2), gaze=(1, 0), mouth="o" if 39.3 <= T < 39.6 else "grin",
                          ra=(lerp(6, 70, grab), lerp(-8, -60, grab)) if T < 38.6 else (40, -110)),
                  dict(blink=False, gaze=(-1, 0), mouth="o", brows="raised"), doener=False)
    spr = doener_sprite(1.0, bite)

    def dfn(w, hands):
        if T < 37.3:
            paste_rot(w, spr, CNT_X0 + 70, CNT_Y - spr.height / 2 + 6)
        else:
            hx, hy = hands["mc_sh"]["R"]
            if T < 38.6:
                x, y = lerp(CNT_X0 + 70, hx, grab), lerp(CNT_Y - spr.height / 2, hy - 40, grab)
            else:
                x, y = hx, hy - 50
            paste_rot(w, spr, x, y, rot=-10)
    st.front.append(dfn)
    if T < 38.6:
        img, _, _ = st.render(lerp(1040, 1100, seg(T, 36.9, 38.6)), 1.25, fy=520)
    else:
        img, _, _ = st.render(X_MC - 300, lerp(1.9, 2.0, seg(T, 38.6, 40.8)), fy=520)
    if T >= 39.44:
        burst(img, "MAMPF!", W / 2 + 60, 1000, T - 39.44, size=100, col=(220, 120, 30), dur=1.2, angle=7)
    return img


def sc_look(T):
    st = Shop(T, meat=0.0)
    shout = T >= 43.9
    st.staff(DM, dm_pose(T, gaze=(-1, 0), mouth="open" if shout else "flat",
                         brows="angry" if T > 42.5 else "normal",
                         ra=(150, 20) if shout else (6, -8)), X_DM)
    img, to_s, _ = st.render(X_DM - 40, 1.9 if T < 43.8 else 2.15, fy=560)
    if shout:
        speech(img, W / 2, 200, "COUSIN!", T - 43.92, size=110, tail=(1, 1))
    return img


def sc_curtain(T):
    open_k = ease_out(seg(T, 45.9, 46.5))
    st = Shop(T, meat=0.0, cur_k=open_k)
    apron = T >= 50.1
    sp = KH_AP if apron else KH
    tint = (0.08, 0.08, 0.1) if T < 47.0 else None
    if T >= 45.95:
        st.person(sp, dict(blink=blink(T, 6), mouth="flat", brows="angry"), X_CUR, 762, scale=0.8,
                  tint=tint, alpha=seg(T, 45.95, 46.4))
    if T < 47.1:
        z, fy, fyw = lerp(1.15, 1.3, seg(T, 44.9, 47.1)), 560, 480
    elif T < 48.7:
        z, fy, fyw = lerp(2.3, 2.4, seg(T, 47.1, 48.7)), 560, 330
    elif T < 50.0:
        z, fy, fyw = lerp(2.7, 2.8, seg(T, 48.7, 50.0)), 560, 270
    else:
        z, fy, fyw = lerp(1.5, 1.6, seg(T, 50.0, 51.9)), 520, 470
    img, to_s, _ = st.render(X_CUR, z, fy=fy, face_y=fyw)
    if 45.9 <= T < 46.8:
        burst(img, "RATSCH!", W / 2 + 150, 260, T - 45.9, size=70, col=(40, 40, 46), bg=(255, 255, 255), dur=0.85,
              angle=8)
    if 47.74 <= T < 48.7:
        chip(img, "BART", W / 2, 1000, 64, age=T - 47.74, angle=-4)
    if 48.76 <= T < 50.0:
        chip(img, "PAPAKHA", W / 2, 1000, 64, age=T - 48.76, angle=4)
    if T >= 50.14:
        chip(img, "SCHÜRZE", W / 2, 1060, 56, age=T - 50.14, angle=-3)
        if T < 50.45:
            flash(img, 0.4 * (1 - seg(T, 50.14, 50.45)))
    return img


def kh_shop(T, kh_pose, kh_x=X_MC - 520, mc_pose=None, du=True, doener_in_hand=True):
    st = Shop(T, meat=0.0)
    st.staff(DM, dm_pose(T, mouth="smile", gaze=(-1, 0)), X_DM)
    if du:
        st.person(DU, dict(blink=blink(T, 1), gaze=(-1, 0), mouth="o"), X_DU + 220)
    st.person(KH_AP, kh_pose, kh_x)
    if mc_pose is not None:
        st.person(MC, mc_pose, X_MC - 230)
        if doener_in_hand:
            spr = doener_sprite(1.0, True)
            st.front.append(lambda w, h: paste_rot(w, spr, h["mc_sh"]["R"][0], h["mc_sh"]["R"][1] - 50, rot=-10))
    return st


def sc_stare(T):
    on_mc = T >= 53.9
    kp = dict(blink=blink(T, 6), gaze=(1, 0.4) if not on_mc else (1, -0.1), mouth="flat", brows="angry")
    st = kh_shop(T, kp, mc_pose=dict(blink=blink(T, 2), gaze=(-1, 0), mouth="o" if on_mc else "grin",
                                     ra=(40, -110), brows="raised" if on_mc else "normal"))
    if not on_mc:
        img, to_s, _ = st.render(lerp(760, 840, seg(T, 51.9, 53.9)), 1.7, fy=520)
        if T >= 52.92:
            x, y = to_s(X_MC - 140, 640)
            arrow_label(img, "DÖNER", x, y, T - 52.92)
    else:
        img, _, _ = st.render(lerp(800, 780, seg(T, 53.9, 55.0)), 1.9, fy=520)
        sweat(img, W / 2 + 230, 380, T, 1.2)
    return img


def sc_like(T):
    st = Shop(T, meat=0.0)
    up = ease_out(seg(T, 55.2, 55.5))
    st.staff(DM, dm_pose(T, mouth="teeth", la=(lerp(6, 150, up), 15), ra=(lerp(6, 150, up), 15)), X_DM)
    img, _, _ = st.render(X_DM, 1.7, fy=600)
    confetti(img, T, 55.14, gold=True, n=50)
    FM.cta_like(img, T - 57.58, cy=560)
    return img


def sc_faceoff(T):
    point = ease_out(seg(T, 59.9, 60.2))
    kp = dict(blink=blink(T, 6), gaze=(1, 0), mouth="open" if 60.1 <= T < 61.6 else "flat",
              la=(lerp(6, 92, point), lerp(-8, 0, point)))
    mp = dict(blink=blink(T, 2), gaze=(-1, 0), mouth="grin" if T > 62.2 else "flat", brows="angry", ra=(40, -110))
    st = kh_shop(T, kp, kh_x=X_MC - 470, mc_pose=mp)
    if T < 62.1:
        img, _, _ = st.render(lerp(840, 830, seg(T, 58.8, 62.1)), lerp(1.55, 1.65, seg(T, 58.8, 62.1)), fy=520)
        if T >= 60.1:
            speech(img, 290, 190, "BRUDER.\nLEG DEN DÖNER\nZURÜCK.", T - 60.1, size=58, tail=(1, 1))
        return img
    img, _, _ = st.render(X_MC - 230, lerp(2.0, 2.12, seg(T, 62.1, 64.2)), fy=560)
    if T >= 63.24:
        speech(img, W / 2 + 40, 200, "KOMM DOCH.", T - 63.24, size=84, tail=(-1, 1))
    return img


X_LIE = 1200


def lying_mc(x, y, rot=-90, pose=None, sp=None):
    p = pose or dict(blink=False, mouth="o", brows="sad", la=(150, 20), ra=(150, 20))

    def fn(w, hands):
        put(w, sp or MC_SAD_SH, p, x, y, hgt(MC_SAD) * 0.85, rot)
    return fn


def sc_takedown(T):
    tk = 64.25
    if T < tk:
        st = kh_shop(T, dict(blink=False, la=(60, -60), ra=(60, -60), mouth="open"),
                     kh_x=lerp(X_MC - 470, X_MC - 300, seg(T, 64.2, tk)),
                     mc_pose=dict(blink=False, mouth="o", brows="raised", ra=(40, -110)))
        img, _, _ = st.render(860, 1.55, fy=520)
        return img
    st = Shop(T, meat=0.0)
    st.staff(DM, dm_pose(T, mouth="o", brows="raised", gaze=(-1, 0)), X_DM + 120)
    st.person(DU, dict(blink=False, gaze=(1, 0), mouth="o", brows="raised"), X_DU - 260)
    st.top.append(lying_mc(X_LIE, CNT_Y - 40))
    st.person(KH_AP, dict(blink=False, la=(40, -60), ra=(40, -60), mouth="flat", head_dy=-6), X_LIE - 120,
              FEET - 20)
    z = 0.95 if T < 65.9 else lerp(1.0, 1.05, seg(T, 65.9, 66.7))
    img, to_s, _ = st.render(1310, z, fy=560)
    if T < tk + 0.1:
        img = D.impact_frame(img, 1 - (T - tk) / 0.1)
    burst(img, "TAKEDOWN!", W / 2, 260, T - tk, size=104, dur=1.5, angle=-7)
    if T >= 65.92:
        chip(img, "AUF DEN TRESEN", W / 2, 1060, 52, age=T - 65.92, angle=3)
    if T < tk + 0.5:
        r = random.Random(int(T * 30))
        d = ImageDraw.Draw(img)
        for i in range(10):
            x = W / 2 + r.uniform(-300, 300)
            y = 760 + r.uniform(-60, 60)
            rr = r.uniform(20, 50) * (1 + (T - tk) * 2)
            d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=(230, 230, 230, int(200 * (1 - (T - tk) / 0.5))))
    return img


def sc_hold(T):
    st = Shop(T, meat=0.0)
    st.staff(DM, dm_pose(T, mouth="o", gaze=(-1, 0)), X_DM + 120)
    tap = 70.9 <= T < 72.8
    pose = dict(blink=False, mouth="open" if tap else "o", brows="sad",
                la=(150, 20), ra=(lerp(150, 110, abs(math.sin(T * 14))) if tap else 150, 20))
    st.top.append(lying_mc(X_LIE, CNT_Y - 40, pose=pose))
    st.person(KH_AP, dict(blink=blink(T, 6), gaze=(1, 0.5), mouth="flat", la=(80, -10), ra=(80, -10),
                          head_dy=-4), X_LIE - 120, FEET - 20)
    img, to_s, _ = st.render(lerp(1310, 1330, seg(T, 66.7, 72.8)), lerp(1.0, 1.08, seg(T, 66.7, 72.8)), fy=560)
    if 68.3 <= T < 70.0:
        chip(img, "GANZ RUHIG.", W / 2, 1060, 56, age=T - 68.3, angle=-3)
    if T >= 71.06:
        speech(img, W / 2 + 120, 200, "OKAY!\nOKAY!", T - 71.06, size=80, tail=(1, 1))
    if tap and int(T * 7) % 2 == 0:
        burst(img, "TAP", W / 2 - 220, 1040, 0.5, size=56, col=(40, 40, 46), bg=(255, 255, 255), dur=1.0, angle=-6)
    return img


def duerum_wrap(w, x, y, k, T):
    """Fladenbrot-Rolle um den liegenden Conor (Kopf schaut links raus)."""
    if k <= 0:
        return
    d = ImageDraw.Draw(w)
    x0, x1 = x - 10, x + 400
    yt, yb = y - 120, y + 60
    xr = lerp(x0 + 70, x1, k)
    d.rounded_rectangle([x0, yt, xr, yb], radius=70, fill=(236, 198, 132), outline=OUT, width=6)
    r = random.Random(7)
    for i in range(int(30 * k)):
        xx, yy = r.uniform(x0 + 20, max(x0 + 30, xr - 30)), r.uniform(yt + 15, yb - 20)
        d.ellipse([xx, yy, xx + 16, yy + 10], fill=(196, 140, 70))
    for i in range(4):
        xx = lerp(x0, xr, (i + 1) / 5)
        if xx > x0 + 30:
            d.arc([xx - 40, yt, xx + 40, yb], 250, 110, fill=(180, 130, 70), width=5)


def sc_bread(T):
    st = Shop(T, meat=0.0)
    st.staff(DM, dm_pose(T, mouth="teeth", gaze=(-1, 0)), X_DM + 120)
    lift = ease_out(seg(T, 73.4, 74.1))
    roll = ease(seg(T, 75.55, 76.4))
    bread = flatbread_sprite(1.3)
    if T < 75.55:
        st.top.append(lying_mc(X_LIE, CNT_Y - 40, pose=dict(blink=blink(T, 3), mouth="o", brows="sad",
                                                               la=(150, 20), ra=(150, 20))))
        kp = dict(blink=blink(T, 6), gaze=(1, 0), mouth="flat", la=(lerp(6, 160, lift), lerp(-8, 10, lift)),
                  ra=(lerp(6, 160, lift), lerp(-8, 10, lift)))
        st.person(KH_AP, kp, X_LIE - 120)

        def bfn(w, hands):
            if T < 73.4:
                return
            hx = (hands["kh_ap"]["L"][0] + hands["kh_ap"]["R"][0]) / 2
            hy = min(hands["kh_ap"]["L"][1], hands["kh_ap"]["R"][1])
            paste_rot(w, bread, hx + 60, hy + 10, rot=-8 + 10 * math.sin(T * 3))
        st.front.append(bfn)
    else:
        st.top.append(lying_mc(X_LIE, CNT_Y - 40, pose=dict(blink=False, mouth="o", brows="raised",
                                                               la=(150, 20), ra=(150, 20))))
        st.top.append(lambda w, h: duerum_wrap(w, X_LIE, CNT_Y - 40, roll, T))
        st.person(KH_AP, dict(blink=blink(T, 6), gaze=(1, 0.4), mouth="flat", la=(80, -30), ra=(80, -30)),
                  X_LIE - 120)
    img, to_s, _ = st.render(1310, lerp(1.0, 1.08, seg(T, 72.8, 77.2)), fy=600)
    if T >= 74.22 and T < 75.5:
        chip(img, "FLADENBROT", W / 2, 1060, 56, age=T - 74.22, angle=-3)
    if T >= 75.58:
        burst(img, "ROLL!", W / 2, 260, T - 75.58, size=110, dur=1.5, angle=6)
    return img


def sc_duerum(T):
    """Nahaufnahme: Conor steckt im Dürüm (Alufolie unten), Zutaten, extra scharf."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    hot = T >= 79.54
    sunburst(img, T, (180, 40, 30) if hot else (40, 120, 70), (220, 70, 40) if hot else (60, 150, 90), cy=520)
    z = lerp(1.0, 1.08, seg(T, 77.2, 81.2))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    tint = (1.25, 0.78, 0.75) if hot else None
    put(lay, MC_SAD_SH, dict(blink=False, mouth="open" if hot else "o", brows="sad"), W / 2, 1450, 1000, tint=tint)
    d = ImageDraw.Draw(lay)
    # Dürüm-Rolle
    d.rounded_rectangle([W / 2 - 250, 760, W / 2 + 250, H + 80], radius=110, fill=(236, 198, 132), outline=OUT,
                        width=8)
    r = random.Random(3)
    for i in range(40):
        xx, yy = r.uniform(W / 2 - 220, W / 2 + 200), r.uniform(800, H)
        d.ellipse([xx, yy, xx + 22, yy + 14], fill=(196, 140, 70))
    for i in range(3):
        y = 860 + i * 120
        d.arc([W / 2 - 250, y - 60, W / 2 + 250, y + 60], 10, 170, fill=(180, 130, 70), width=6)
    d.polygon([(W / 2 - 262, 1020), (W / 2 + 262, 980), (W / 2 + 262, H + 50), (W / 2 - 262, H + 50)],
              fill=(200, 204, 214), outline=OUT)
    for i in range(6):
        d.line([(W / 2 - 240 + i * 90, 1010), (W / 2 - 200 + i * 90, H)], fill=(230, 232, 240), width=6)
    # Zutaten ploppen raus
    items = [((90, 170, 60), 78.6), ((220, 50, 40), 78.75), ((250, 250, 250), 78.9), ((120, 60, 120), 79.08),
             ((90, 170, 60), 79.2), ((220, 50, 40), 79.3)]
    for j, (col, t0) in enumerate(items):
        if T >= t0:
            k = ease_out(seg(T, t0, t0 + 0.2))
            a = -2.4 + j * 0.45
            cx, cy = W / 2 + math.cos(a) * 250 * k, 790 + math.sin(a) * 60 * k
            d.ellipse([cx - 34, cy - 22, cx + 34, cy + 22], fill=col, outline=OUT, width=4)
    if hot:
        for j in range(4):
            k = ease_out(seg(T, 79.54 + j * 0.12, 79.74 + j * 0.12))
            if k <= 0:
                continue
            cx = W / 2 - 200 + j * 130
            cy = 600 - 40 * k
            d.polygon([(cx - 18, cy - 50), (cx + 18, cy - 50), (cx + 6, cy + 40), (cx, cy + 50)], fill=(220, 30, 30),
                      outline=OUT)
            d.rectangle([cx - 6, cy - 66, cx + 6, cy - 50], fill=(60, 150, 60), outline=OUT, width=2)
    big = lay.resize((int(W * z), int(H * z)), Image.BICUBIC)
    img.alpha_composite(big, (int(W / 2 - W * z / 2), int(H / 2 - H * z / 2)))
    if hot:
        KC.flames(img, T, H + 10, 0, W, 220, 3)
        sweat(img, W / 2, 300, T, 1.6)
    if T >= 77.42:
        pop_text(img, "1x CONOR IM DÜRÜM", W / 2, 140, T - 77.42, 78, WHITE, 7)
    if T >= 79.08:
        pop_text(img, "MIT ALLES", W / 2, 240, T - 79.08, 92, (255, 214, 40), 8, angle=-3)
    if T >= 79.54:
        pop_text(img, "EXTRA SCHARF", W / 2, 345, T - 79.54, 100, (255, 110, 30), 9, angle=3)
    return img


def sc_return(T):
    st = Shop(T, meat=0.0)
    st.staff(DM, dm_pose(T, mouth="teeth", gaze=(-1, 0)), X_DM + 120)
    st.top.append(lying_mc(X_LIE, CNT_Y - 40, pose=dict(blink=blink(T, 3), mouth="o", brows="sad",
                                                           la=(150, 20), ra=(150, 20))))
    st.top.append(lambda w, h: duerum_wrap(w, X_LIE, CNT_Y - 40, 1.0, T))
    give = ease_out(seg(T, 82.3, 82.8))
    st.person(DU, dict(blink=blink(T, 1), gaze=(1, 0), mouth="teeth" if T > 84.9 else "o",
                       brows="raised" if T < 84.9 else "normal", la=(lerp(6, 60, give), lerp(-8, -50, give))),
              X_DU - 160)
    st.person(KH_AP, dict(blink=blink(T, 6), gaze=(-1, 0), mouth="smile" if T > 84.0 else "flat",
                          ra=(lerp(6, 70, give), lerp(-8, -40, give))), X_DU + 150)
    spr = doener_sprite(1.0, True)

    def dfn(w, hands):
        hx, hy = hands["kh_ap"]["R"] if give < 0.6 else hands["du"]["L"]
        paste_rot(w, spr, hx, hy - 50, rot=8)
    st.front.append(dfn)
    img, _, _ = st.render(lerp(1000, 1020, seg(T, 81.2, 85.6)), lerp(1.45, 1.55, seg(T, 81.2, 85.6)), fy=520)
    if T >= 84.06:
        speech(img, W / 2 + 70, 190, "GUTEN APPETIT,\nBRUDER.", T - 84.06, size=60, tail=(1, 1))
    return img


def sc_sauce(T):
    st = Shop(T, meat=0.0)
    beg = T >= 87.9
    st.top.append(lying_mc(X_LIE, CNT_Y - 40, pose=dict(blink=blink(T, 3), mouth="open" if beg else "o",
                                                           brows="sad", la=(150, 20), ra=(150, 20))))
    st.top.append(lambda w, h: duerum_wrap(w, X_LIE, CNT_Y - 40, 1.0, T))
    img, _, _ = st.render(X_LIE + 400, lerp(1.9, 2.0, seg(T, 85.6, 89.6)), fy=330)
    if beg:
        speech(img, W / 2, 200, "KANN ICH\nWENIGSTENS SOSSE?", T - 87.94, size=60, tail=(1, 1))
    sweat(img, W / 2 + 40, 600, T, 1.0)
    return img


def sc_nein(T):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    sunburst(img, T, (30, 40, 70), (50, 66, 110), cy=560)
    z = lerp(1.0, 1.06, seg(T, 89.6, 92.2))
    put(img, KH_AP, dict(blink=blink(T, 6), mouth="open" if 90.9 <= T < 91.5 else "flat", brows="angry"),
        W / 2, 560 + 1450 * z * 0.84, 1450 * z)
    if T >= 90.96:
        pop_text(img, "NEIN.", W / 2, 1040, T - 90.96, 190, RED, 10, angle=-5)
    return img


def sc_end(T):
    st = Shop(T, meat=0.0)
    st.staff(DM, dm_pose(T, mouth="teeth", la=(150, 15)), X_DM)
    st.person(DU, dict(blink=blink(T, 1), gaze=(1, 0), mouth="teeth", la=(60, -50)), X_DU)
    st.person(KH_AP, dict(blink=blink(T, 6), mouth="smile", ra=(150, 15)), X_DU + 260)
    spr = doener_sprite(1.0, True)
    st.front.append(lambda w, h: paste_rot(w, spr, h["du"]["L"][0], h["du"]["L"][1] - 50, rot=8))
    img, _, _ = st.render(1150, 1.15)
    flash(img, 0.55, (0, 0, 0))
    D.cta_end(img, T, 92.25, 93.6)
    if T > TOTAL - 0.4:
        flash(img, seg(T, TOTAL - 0.4, TOTAL), (0, 0, 0))
    return img


SHOTS = [
    (0.0, "roulette", sc_roulette),
    (3.9, "eyes", sc_eyes),
    (4.7, "mc_card", sc_mc_card),
    (6.6, "roulette2", sc_roulette),
    (12.15, "kh_card", sc_kh_card),
    (14.0, "grill_mc", sc_grill_mc),
    (17.9, "outside", sc_outside),
    (21.2, "order", sc_order),
    (24.3, "spit", sc_spit),
    (25.6, "door", sc_door),
    (31.5, "dialog", sc_dialog),
    (36.9, "bite", sc_bite),
    (40.8, "look", sc_look),
    (44.9, "curtain", sc_curtain),
    (51.9, "stare", sc_stare),
    (55.0, "like", sc_like),
    (58.8, "faceoff", sc_faceoff),
    (64.2, "takedown", sc_takedown),
    (66.7, "hold", sc_hold),
    (72.8, "bread", sc_bread),
    (77.2, "duerum", sc_duerum),
    (81.2, "return", sc_return),
    (85.6, "sauce", sc_sauce),
    (89.6, "nein", sc_nein),
    (92.2, "end", sc_end),
]
CUTS = [27.9, 34.3, 38.6, 43.8, 47.1, 48.7, 50.0, 53.9, 62.1]


def shot_at(T):
    cur = SHOTS[0]
    for s in SHOTS:
        if T >= s[0]:
            cur = s
    return cur


RED_WORDS = {"greift", "verteidigt", "mcgregor.", "nein.", "fast.", "khabib", "nurmagomedov.", "gegrillt.",
             "hunger.", "leer.", "tür", "nachts.", "mir.", "bezahlt.", "beißt", "cousin!", "vorhang", "papakha",
             "schürze.", "khabib.", "like", "zurück.", "doch.", "takedown.", "tresen.", "okay!", "fladenbrot",
             "dürüm.", "scharf.", "appetit,", "soße?", "speicher", "video", "klaut."}
FIX = {"Connor": "Conor", "Connor.": "Conor.", "John": "Jon", "Ghanu?": "Ngannou?", "Rabib": "Khabib",
       "Rabib.": "Khabib.", "Papaka": "Papakha", "Döner": "Döner", "laden.": "-laden.", "okay,": "Okay!",
       "okay!": "Okay!"}


def load_words():
    import json
    raw = json.load(open(os.path.join(C.WORK, "words.json")))
    out = []
    i = 0
    while i < len(raw):
        w = dict(raw[i])
        s = FIX.get(w["w"], w["w"])
        if w["w"] == "Döner" and i + 1 < len(raw) and raw[i + 1]["w"] == "laden.":
            out.append({"w": "Dönerladen.", "t0": w["s"], "t1": raw[i + 1]["e"], "red": True})
            i += 2
            continue
        out.append({"w": s, "t0": w["s"], "t1": w["e"], "red": s.lower().strip(",") in RED_WORDS
                    or s.lower() in RED_WORDS})
        i += 1
    return out


def caption_y(name):
    return {"roulette": 548, "roulette2": 548, "eyes": 760, "mc_card": 1040, "kh_card": 1080,
            "grill_mc": 1130, "end": 1090, "outside": 1120, "spit": 1100, "duerum": 1150, "nein": 1100,
            "curtain": 1150}.get(name, 905)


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
    for t, s in ((4.8, 1.2), (5.54, 1.0), (T_JJ, 0.6), (9.3, 0.9), (10.22, 0.6), (11.12, 0.6), (T_KH, 1.1),
                 (12.18, 0.9), (12.64, 0.8), (13.2, 0.5), (14.08, 0.6), (15.24, 0.9), (16.48, 1.2), (20.26, 0.7),
                 (23.6, 0.6), (25.38, 1.0), (26.32, 1.4), (28.0, 0.6), (29.32, 0.6), (30.5, 0.8), (32.38, 0.7),
                 (35.36, 0.7), (37.3, 0.5), (39.44, 1.1), (43.92, 1.5), (45.9, 0.8), (47.74, 0.7), (48.76, 0.8),
                 (50.14, 0.8), (50.68, 1.0), (54.34, 0.8), (57.58, 0.6), (60.1, 0.7), (63.24, 1.0), (64.25, 1.8),
                 (65.92, 0.7), (71.06, 0.8), (74.22, 0.6), (75.58, 1.2), (77.42, 0.8), (79.08, 0.8), (79.54, 1.3),
                 (82.64, 0.5), (84.06, 0.7), (87.94, 0.7), (90.96, 1.6)):
        cam.hit(t, s)
    for t in (4.8, 16.48, 43.92, 64.25, 79.54, 90.96):
        cam.pulse(t, a=0.4, dur=0.5)
    cam.zblur(3.7, 3.9, 0.15)
    cam.zblur(50.4, 50.68, 0.18)
    cam.shake(26.32, 14, 0.5)
    cam.shake(43.92, 16, 0.6)
    cam.shake(64.25, 20, 0.6)
    cam.shake(79.54, 12, 0.8)
    cam.shake(90.96, 16, 0.5)
    for t0, name, fn in SHOTS[1:]:
        if name not in ("end", "eyes", "mc_card"):
            cam.whip(t0, 70)
    for t in CUTS:
        cam.whip(t, 50)
    return cam


def render_frame(args):
    i, dst = args
    if os.path.exists(dst):
        return
    T = i / FPS
    t0, name, fn = shot_at(T)
    img = fn(T)
    if img.mode != "RGBA":
        img = img.convert("RGBA")
    img = CAM.apply(img, T)
    if name not in ("mc_card", "kh_card", "nein"):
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
