"""Conor McGregor vs. Paddy Pimblett – 5 Challenges, das Rad entscheidet (Parodie, Look „Papiertheater-3D“).

  python compose.py <work> <frames> [--frames t1,t2] [--range a b] [--jobs N]
  python compose.py <work> --audio            # Musik + Geräusche -> <work>/music_sfx.wav

<work> braucht fonts/ und words.json. Eine Arena für alle Runden; oben immer die Anzeigetafel.
Runden: Boxautomat, Liegestütze, Reaktionstest, Eisbad, Ringen (Standbild, offenes Ende).
Nutzt Helfer aus bodyguard_topuria/ (und darüber trymacs/kabayel/dulatov).
"""
import importlib.util
import json
import math
import os
import sys
import wave
from multiprocessing import Pool

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(ROOT, "look3d"))
import demo as D  # noqa: E402
import engine as E  # noqa: E402
from engine import W, H, clamp, lerp, seg, ease_out, ease_io, Cam  # noqa: E402


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m
    spec.loader.exec_module(m)
    return m


TP = _load("topucompose", os.path.join(ROOT, "bodyguard_topuria", "compose.py"))
TR, DC, KB = TP.TR, TP.DC, TP.KB
BG, C, P = TP.BG, TP.C, TP.P
OUT = P.OUT
FPS = 30
TOTAL = 89.4
font = C.font
actor, prop, new_scene, static = D.actor, D.prop, D.new_scene, D.static
LT_WARM = D.LT_WARM
tx, solid, floor_quad = DC.tx, DC.solid, DC.floor_quad
fit_font = TR.fit_font

YEL = (255, 214, 50)
GRN = (40, 170, 90)        # Conor (Irland)
RED = (210, 30, 40)        # Paddy (Liverpool)

# ------------------------------------------------------------------ Figuren (Parodie)
CONOR = P.spec(skin=(238, 204, 180), hair="short", hair_col=(120, 70, 40), beard="full", beard_col=(160, 84, 44),
               top="bare", bottom="fightshorts", bottom_col=(30, 130, 70), height=1.75, build=1.0,
               mouth="smile", name="conor6")
PADDY = P.spec(skin=(240, 206, 184), hair="quiff", hair_col=(196, 150, 84), beard="mustache",
               beard_col=(150, 104, 60), top="bare", bottom="fightshorts", bottom_col=(200, 30, 40), height=1.78,
               build=1.05, mouth="grin", name="paddy6")
REF = P.spec(skin=(200, 150, 110), hair="buzz", hair_col=(30, 24, 20), top="shirt", top_col=(245, 245, 245),
             bottom="pants", bottom_col=(30, 30, 34), height=1.80, mouth="flat", name="ref6")

XC, XP, ZF = -430.0, 430.0, 1500.0          # Standplätze Conor / Paddy
ZW = 3200.0                                 # Rückwand

# ------------------------------------------------------------------ Zeitplan (Stimme)
T_CH5, T_NUR, T_RAD = 2.48, 3.78, 5.20
WHEELS = [  # (Start, Stopp, Segment)
    (5.40, 8.70, 0),
    (23.40, 25.10, 1),
    (44.50, 45.90, 2),
    (56.60, 57.70, 3),
    (74.10, 75.60, 4),
]
SEGS = [("BOXAUTOMAT", "box"), ("LIEGESTÜTZE", "push"), ("REAKTION", "react"), ("EISBAD", "ice"), ("RINGEN", "mat")]
SCORE = [(0.0, 0, 0), (22.28, 1, 0), (37.32, 1, 1), (54.74, 2, 1), (70.72, 2, 2)]
# Runde 1
T_PAD1, T_920, T_STARK, T_CON1, T_999, T_REKORD, T_RAUCH = 11.68, 12.94, 14.50, 16.64, 17.84, 19.44, 20.62
# Runde 2
T_PUSH0, T_SLOW, T_PWEIT, T_91, T_CTA = 25.30, 30.16, 32.46, 35.98, 38.60
# CTA
T_LIKE, T_COMM, T_R3 = 40.32, 42.68, 44.50
# Runde 3
T_LIGHT, T_HIT, T_018 = 47.74, 50.04, 52.72
# Runde 4
T_ICE, T_2GRAD, T_ZITT, T_SOMMER, T_4MIN, T_RAUS = 57.70, 58.62, 61.88, 64.32, 68.54, 69.76
# Runde 5
T_ALLES, T_MAT, T_SHOOT, T_KONTER, T_FALL, T_LAST, T_FREEZE, T_WER, T_TEIL2 = \
    71.96, 75.60, 79.36, 80.84, 82.22, 83.66, 84.56, 85.30, 87.70


def score_at(T):
    c, p = 0, 0
    for t0, a, b in SCORE:
        if T >= t0:
            c, p = a, b
    return c, p


def wheel_now(T):
    for t0, t1, s in WHEELS:
        if t0 <= T < t1 + 0.55:
            return t0, t1, s
    return None


def round_at(T):
    """Welche Runde ist im Bild (Index in SEGS), -1 = Intro, 5 = CTA."""
    if T < WHEELS[0][1] + 0.2:
        return -1
    if T_CTA <= T < T_R3:
        return 5
    r = 0
    for i, (t0, t1, s) in enumerate(WHEELS):
        if T >= t1 + 0.2:
            r = s
    return r


# ------------------------------------------------------------------ Texturen
def arena_wall():
    def mk():
        w, h = 4200, 2000
        im = Image.new("RGBA", (w, h), (10, 10, 16, 255))
        d = ImageDraw.Draw(im)
        for i in range(0, w, 70):
            d.line([(i, 0), (i - 400, h)], fill=(26, 26, 36, 255), width=4)
            d.line([(i, 0), (i + 400, h)], fill=(26, 26, 36, 255), width=4)
        # Zuschauer-Lichter
        rng = np.random.default_rng(4)
        for _ in range(900):
            x, y = rng.uniform(0, w), rng.uniform(200, 1100)
            r = rng.uniform(2, 6)
            c = int(rng.uniform(120, 255))
            d.ellipse([x - r, y - r, x + r, y + r], fill=(c, c, int(c * 0.85), 255))
        d.rectangle([0, 1250, w, 1330], fill=(40, 40, 50, 255))
        f = font("anton", 150)
        for j, s in enumerate(("CHALLENGE", "DUELL", "CHALLENGE", "DUELL")):
            d.text((150 + j * 1050, 1400), s, font=f, fill=(40, 40, 56, 255))
        return E.pyramid(tx(im))
    return static("awall", mk)


def arena_floor():
    def mk():
        im = Image.new("RGBA", (512, 512), (24, 24, 30, 255))
        d = ImageDraw.Draw(im)
        for i in range(0, 512, 128):
            d.line([(i, 0), (i, 512)], fill=(34, 34, 42, 255), width=3)
            d.line([(0, i), (512, i)], fill=(34, 34, 42, 255), width=3)
        return tx(im)
    return static("afloor", mk)


def mat_tex():
    def mk():
        im = Image.new("RGBA", (1024, 1024), (180, 30, 36, 255))
        d = ImageDraw.Draw(im)
        d.ellipse([112, 112, 912, 912], fill=(230, 214, 60, 255), outline=(255, 255, 255, 255), width=18)
        d.ellipse([300, 300, 724, 724], fill=(180, 30, 36, 255), outline=(255, 255, 255, 255), width=14)
        d.rectangle([0, 0, 1023, 1023], outline=(20, 20, 26, 255), width=30)
        return tx(im)
    return static("mat", mk)


def machine_tex(n, smoke=False):
    """Box-Automat mit Anzeige n."""
    def mk():
        w, h = 420, 1150
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([40, 120, 380, 1140], radius=30, fill=(200, 30, 40), outline=OUT, width=10)
        d.rounded_rectangle([70, 150, 350, 330], radius=16, fill=(20, 20, 24), outline=OUT, width=8)
        s = "%03d" % n
        f = font("anton", 140)
        d.text((210 - d.textlength(s, font=f) / 2, 160), s, font=f, fill=(255, 80, 60) if n < 999 else YEL)
        d.rectangle([90, 360, 330, 420], fill=YEL, outline=OUT, width=6)
        f2 = font("anton", 46)
        d.text((210 - d.textlength("PUNCH", font=f2) / 2, 364), "PUNCH", font=f2, fill=OUT)
        # Arm + Pad
        d.rectangle([190, 430, 230, 600], fill=(60, 60, 70), outline=OUT, width=5)
        d.ellipse([110, 560, 310, 760], fill=(40, 40, 46), outline=OUT, width=10)
        d.ellipse([150, 600, 270, 720], fill=(200, 30, 40), outline=OUT, width=6)
        d.rectangle([80, 900, 340, 1100], fill=(150, 20, 28), outline=OUT, width=6)
        for j in range(5):
            d.ellipse([60 + j * 60, 60, 100 + j * 60, 100], fill=YEL if (j + n) % 2 else (255, 140, 40),
                      outline=OUT, width=4)
        return tx(im)
    return static(("mach", n, smoke), mk)


def board_tex(lit, hit=-1):
    """Reaktionswand: 2x3 Pads."""
    def mk():
        w, h = 760, 900
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([20, 20, 740, 680], radius=30, fill=(30, 30, 38), outline=OUT, width=10)
        for i in range(6):
            cx, cy = 150 + (i % 3) * 230, 200 + (i // 3) * 260
            on = i in lit
            col = (90, 230, 255) if on else (60, 60, 74)
            if i == hit:
                col = (90, 240, 110)
            d.ellipse([cx - 90, cy - 90, cx + 90, cy + 90], fill=col, outline=OUT, width=8)
        d.rectangle([340, 680, 420, 900], fill=(60, 60, 70), outline=OUT, width=6)
        d.rectangle([220, 860, 540, 900], fill=(60, 60, 70), outline=OUT, width=6)
        return tx(im)
    return static(("board", tuple(lit), hit), mk)


def barrel_tex():
    def mk():
        w, h = 620, 620
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([20, 60, 600, 610], radius=40, fill=(60, 120, 190), outline=OUT, width=10)
        for y in (180, 460):
            d.rectangle([20, y, 600, y + 30], fill=(40, 80, 140), outline=OUT, width=5)
        d.ellipse([10, 20, 610, 130], fill=(190, 235, 255), outline=OUT, width=10)
        rng = np.random.default_rng(3)
        for _ in range(9):
            x = rng.uniform(80, 520)
            y = rng.uniform(30, 80)
            d.rounded_rectangle([x - 40, y - 26, x + 40, y + 26], radius=10, fill=(230, 250, 255), outline=OUT,
                                width=4)
        return tx(im)
    return static("barrel", mk)


def heart_img(s):
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    pts = []
    for i in range(80):
        t = i / 80 * 2 * math.pi
        x = 16 * math.sin(t) ** 3
        y = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))
        pts.append((s / 2 + x * s / 36, s / 2 + y * s / 36))
    d.polygon(pts, fill=(255, 40, 70), outline=OUT)
    d.line(pts + [pts[0]], fill=OUT, width=max(3, s // 40))
    return im


# ------------------------------------------------------------------ 2D-Overlays (PIL)
def paste_c(img, im, cx, cy, a=1.0):
    if a < 1:
        im = im.copy()
        al = np.asarray(im)[..., 3].astype(np.float32) * a
        im.putalpha(Image.fromarray(al.astype(np.uint8)))
    img.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))


def stamp_img(word, fill, bg, w=760, size=140, rot=-5):
    key = ("pst", word, fill, bg, w, size, rot)

    def mk():
        im = Image.new("RGBA", (w, 250), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([8, 8, w - 8, 242], radius=30, fill=bg, outline=fill, width=12)
        f = fit_font(d, word, size, w - 80)
        d.text((w / 2 - d.textlength(word, font=f) / 2, 125 - f.size * 0.62), word, font=f, fill=fill)
        return im.rotate(rot, expand=True, resample=Image.BICUBIC)
    return static(key, mk)


def stamp(img, T, t0, t1, word, cx=540, cy=760, fill=(255, 255, 255), bg=(30, 30, 36), w=760, size=140, rot=-5):
    if not (t0 <= T < t1 + 0.2):
        return
    k = ease_out(seg(T, t0, t0 + 0.14), 2)
    s = lerp(2.0, 1.0, k)
    a = 1 - seg(T, t1, t1 + 0.2)
    im = stamp_img(word, fill, bg, w, size, rot)
    im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.BILINEAR)
    paste_c(img, im, cx, cy, a * min(1, k * 3))


def scoreboard(img, T):
    c, p = score_at(T)
    last = max(t0 for t0, *_ in SCORE if T >= t0)
    bump = math.exp(-(T - last) * 5) if last > 0 else 0.0
    im = Image.new("RGBA", (W, 260), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([40, 40, W - 40, 230], radius=36, fill=(18, 18, 24, 235), outline=YEL, width=8)
    d.rounded_rectangle([60, 60, 400, 210], radius=26, fill=GRN)
    d.rounded_rectangle([W - 400, 60, W - 60, 210], radius=26, fill=RED)
    f = font("anton", 92)
    for s, cx in (("CONOR", 230), ("PADDY", W - 230)):
        d.text((cx - d.textlength(s, font=f) / 2, 72), s, font=f, fill=(255, 255, 255), stroke_width=4,
               stroke_fill=OUT)
    sc = f"{c} : {p}"
    f2 = font("anton", int(130 * (1 + 0.35 * bump)))
    d.text((W / 2 - d.textlength(sc, font=f2) / 2, 135 - f2.size * 0.62), sc, font=f2, fill=YEL, stroke_width=5,
           stroke_fill=OUT)
    k = ease_out(seg(T, 0.0, 0.35), 2)
    img.alpha_composite(im, (0, int(-260 * (1 - k))))


def wheel_img(rot, done):
    key = ("wheel_base", tuple(done))

    def mk():
        n = 900
        im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        cols = [(200, 30, 40), (30, 30, 36), (40, 140, 80), (30, 30, 36), (60, 110, 200)]
        for i, (lab, _) in enumerate(SEGS):
            a0 = -90 + i * 72 - 36
            col = cols[i] if i not in done else (70, 70, 74)
            d.pieslice([20, 20, n - 20, n - 20], a0, a0 + 72, fill=col, outline=YEL, width=8)
        d.ellipse([20, 20, n - 20, n - 20], outline=YEL, width=18)
        for i, (lab, _) in enumerate(SEGS):
            tl = Image.new("RGBA", (420, 110), (0, 0, 0, 0))
            td = ImageDraw.Draw(tl)
            f = fit_font(td, lab, 80, 360)
            td.text((210 - td.textlength(lab, font=f) / 2, 55 - f.size * 0.62), lab, font=f,
                    fill=(255, 255, 255) if i not in done else (150, 150, 150), stroke_width=4, stroke_fill=OUT)
            a = math.radians(-90 + i * 72)
            r = 270
            cx, cy = n / 2 + math.cos(a) * r, n / 2 + math.sin(a) * r
            tl2 = tl.rotate(-(i * 72), expand=True, resample=Image.BICUBIC)
            im.alpha_composite(tl2, (int(cx - tl2.width / 2), int(cy - tl2.height / 2)))
        d.ellipse([n / 2 - 80, n / 2 - 80, n / 2 + 80, n / 2 + 80], fill=YEL, outline=OUT, width=10)
        return im
    base = static(key, mk)
    return base.rotate(-math.degrees(rot), resample=Image.BICUBIC)


def wheel_overlay(img, T):
    w = wheel_now(T)
    if w is None:
        return False
    t0, t1, s = w
    done = [WHEELS[j][2] for j in range(len(WHEELS)) if WHEELS[j][1] < t0]
    k_in = ease_out(seg(T, t0, t0 + 0.25), 2)
    k_out = 1 - seg(T, t1 + 0.3, t1 + 0.55)
    turns = 3 if s == 0 else 2
    target = -s * 2 * math.pi / 5 - turns * 2 * math.pi
    u = seg(T, t0, t1)
    ang = target * (1 - (1 - u) ** 3)
    if T >= t1:
        ang = target + 0.03 * math.sin((T - t1) * 25) * math.exp(-(T - t1) * 6)
    dim = Image.new("RGBA", (W, H), (0, 0, 0, int(150 * k_in * k_out)))
    img.alpha_composite(dim)
    wim = wheel_img(ang, done)
    sc = 0.95 * lerp(0.6, 1.0, k_in) * lerp(0.7, 1.0, k_out)
    if T >= t1:
        sc *= 1 + 0.06 * math.exp(-(T - t1) * 8)
    wim = wim.resize((int(wim.width * sc), int(wim.height * sc)), Image.BILINEAR)
    sp = abs(target) * 3 * (1 - u) ** 2 / max(0.1, t1 - t0) if T < t1 else 0.0
    if sp > 8:
        wim = wim.filter(ImageFilter.GaussianBlur(min(6, sp / 6)))
    paste_c(img, wim, 540, 960, k_out)
    # Zeiger
    d = ImageDraw.Draw(img)
    py = 960 - 450 * sc - 10
    d.polygon([(540 - 50, py - 70), (540 + 50, py - 70), (540, py + 40)], fill=YEL + (int(255 * k_out),), outline=OUT)
    if T >= t1:
        stamp(img, T, t1, t1 + 0.55, SEGS[s][0], cy=1560, fill=YEL, bg=(30, 30, 36), w=820, size=130, rot=-3)
    return True


def counter(img, T, t0, t1, v0, v1, cx, cy, size=170, fmt="{:.0f}", col=YEL, curve=1.0, label=None, a=1.0):
    if T < t0:
        v = v0
    else:
        u = seg(T, t0, t1) ** curve
        v = lerp(v0, v1, u)
    s = fmt.format(v).replace(".", ",")
    im = Image.new("RGBA", (560, 300), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    f = font("anton", size)
    d.text((280 - d.textlength(s, font=f) / 2, 20), s, font=f, fill=col, stroke_width=8, stroke_fill=OUT)
    if label:
        f2 = font("anton", 54)
        d.text((280 - d.textlength(label, font=f2) / 2, 30 + size * 1.05), label, font=f2, fill=(255, 255, 255),
               stroke_width=4, stroke_fill=OUT)
    paste_c(img, im, cx, cy, a)


# ------------------------------------------------------------------ Kamera
def cam_at(T):
    sway = math.sin(T * 0.6) * 0.02
    r = round_at(T)
    if T < T_RAD:
        k = ease_out(seg(T, 0.0, 1.2), 2)
        return Cam.orbit((0, -1050, ZF), lerp(700, 1350, k), lerp(0.25, 0.0, k) + sway, lerp(0.0, 0.05, k), 1100)
    if r == -1:
        return Cam.orbit((0, -1050, ZF), 1350 + 300 * seg(T, T_RAD, 9.0), sway, 0.05, 1100)
    if r == 0:     # Boxautomat zwischen beiden
        if T < T_CON1 - 0.3:
            k = ease_io(seg(T, T_PAD1 - 0.6, T_PAD1))
            return Cam.orbit((lerp(0, 220, k), -950, ZF + 150), lerp(1900, 1300, k), lerp(0.0, -0.35, k) + sway,
                             0.06, 1100)
        k = ease_io(seg(T, T_CON1 - 0.3, T_CON1 + 0.1))
        k2 = ease_io(seg(T, T_RAUCH - 0.3, T_RAUCH + 0.4))
        return Cam.orbit((lerp(220, -220, k) * (1 - k2), -950, ZF + 150), lerp(1300, 1250, k) + 600 * k2,
                         lerp(-0.35, 0.35, k) * (1 - k2) + sway, 0.06, 1100)
    if r == 1:     # Liegestütze (Seitenblick von schräg oben)
        k = ease_io(seg(T, T_PUSH0 - 0.2, T_PUSH0 + 0.6))
        return Cam.orbit((0, lerp(-850, -250, k), ZF), lerp(1900, 1250, k) - 100 * seg(T, T_PUSH0, T_CTA), sway,
                         lerp(0.1, 0.35, k), 1100)
    if r == 5:     # CTA
        return Cam.orbit((0, -900, ZF), 1700 - 120 * seg(T, T_CTA, T_R3), sway, 0.06, 1100)
    if r == 2:     # Reaktionswand
        k = ease_io(seg(T, T_HIT - 0.5, T_HIT))
        return Cam.orbit((lerp(0, -200, k), -950, ZF + 200), lerp(1900, 1300, k), lerp(0.0, 0.25, k) + sway, 0.06,
                         1100)
    if r == 3:     # Eisbad
        k = ease_io(seg(T, T_ZITT - 0.4, T_ZITT))
        k2 = ease_io(seg(T, T_SOMMER - 0.3, T_SOMMER + 0.1))
        k3 = ease_io(seg(T, T_4MIN - 0.3, T_4MIN + 0.2))
        x = lerp(lerp(0, XC, k), XP, k2)
        x = lerp(x, 0, k3)
        dist = lerp(lerp(1900, 1100, k), 1100, k2)
        dist = lerp(dist, 1900, k3)
        return Cam.orbit((x, -850, ZF), dist, sway, 0.1, 1100)
    # Ringen
    if T < T_FREEZE:
        k = ease_io(seg(T, T_SHOOT - 0.5, T_FALL))
        return Cam.orbit((0, lerp(-850, -450, k), ZF), lerp(1900, 1650, k) - 150 * seg(T, T_FALL, T_FREEZE),
                         sway + 0.15 * k, lerp(0.08, 0.3, k), 1100)
    return cam_at(T_FREEZE - 0.01)


# ------------------------------------------------------------------ Szene
def talk(T, a, b):
    return a <= T < b and (T * 6) % 1 < 0.5


def scene(T):
    r = round_at(T)
    if r == 4 and T >= T_FREEZE:
        T = T_FREEZE
    cam = cam_at(T)
    sc = new_scene(cam, (cam.to_cam((0, -800, ZF))[2], 6.0, 7.0))
    sc.planes.append(lambda b: E.plane(b, cam, arena_wall(), (-2400, -2000, ZW), (1, 0, 0), (0, 1, 0), dof=sc.dof))
    floor_quad(sc, cam, arena_floor(), -5000, 5000, -300, ZW)
    if r == 4:
        floor_quad(sc, cam, mat_tex(), -1100, 1100, ZF - 900, ZF + 900, y=-2)
    cpos = [XC, 0.0, ZF]
    ppos = [XP, 0.0, ZF]
    crot = prot = 0.0
    cp = dict(mouth="smile", brows="normal", gaze=(1, 0))
    pp = dict(mouth="grin", brows="normal", gaze=(-1, 0))
    csq = psq = 0.0
    cthick = pthick = 9.0
    extra = []
    if r == -1:
        cp.update(ra=(40, -110), la=(40, -110), mouth="teeth" if T > T_CH5 else "smile", brows="angry")
        pp.update(ra=(40, -110), la=(40, -110), mouth="open" if talk(T, 1.1, 1.6) else "grin")
    elif r == 0:
        mx = 0.0
        hit_p = T_PAD1 + 0.3 <= T < T_PAD1 + 0.6
        hit_c = T_CON1 + 0.4 <= T < T_CON1 + 0.75
        ppos = [lerp(XP, 230, ease_io(seg(T, T_PAD1 - 0.6, T_PAD1))) if T < T_CON1 - 0.6 else
                lerp(230, XP, ease_io(seg(T, T_CON1 - 0.6, T_CON1 - 0.2))), 0.0, ZF]
        cpos = [lerp(XC, -230, ease_io(seg(T, T_CON1 - 0.4, T_CON1))) if T < T_RAUCH else
                lerp(-230, XC, ease_io(seg(T, T_RAUCH + 0.6, T_RAUCH + 1.0))), 0.0, ZF]
        pp.update(ra=(95, -10) if hit_p else ((60, -100) if T_PAD1 - 0.3 <= T < T_PAD1 + 0.3 else (15, -15)),
                  mouth="teeth" if hit_p else ("grin" if T > T_STARK else "flat"), gaze=(-1, 0))
        cp.update(la=(95, -10) if hit_c else ((60, -100) if T_CON1 - 0.2 <= T < T_CON1 + 0.4 else (15, -15)),
                  mouth="teeth" if hit_c else ("grin" if T > T_REKORD else "smile"), gaze=(1, 0))
        if hit_p:
            ppos[0] -= 40
        if hit_c:
            cpos[0] += 40
        n = 0
        if T >= T_PAD1 + 0.35:
            n = int(920 * ease_out(seg(T, T_PAD1 + 0.35, T_920 + 0.4), 2))
        if T >= T_CON1 + 0.5:
            n = int(999 * ease_out(seg(T, T_CON1 + 0.5, T_999 + 0.3), 2))
        if T_PAD1 - 0.6 > T:
            n = 0
        smoke = T >= T_RAUCH
        sh = math.sin(T * 60) * 6 * (1 if (hit_p or hit_c) else 0)
        prop(sc, machine_tex(n, smoke), (210, 1140), (mx + sh, 0, ZF + 380), scale=1.15, shadow=0.45, sw=520,
             yaw=0.0, follow=0.0, thick=12)
        extra.append(("smoke", (mx, -1700, ZF + 220)) if smoke else None)
    elif r == 1:
        # Liegestütze: Körper fast waagerecht, auf und ab
        def bob(rate, t0):
            if T < t0:
                return 0.0
            return 0.5 + 0.5 * math.cos((T - t0) * rate * 2 * math.pi)
        c_rate = 2.2 if T < T_SLOW else 0.8
        p_rate = 1.4
        cb = bob(c_rate, T_PUSH0) if T < T_CTA - 1.0 else 1.0
        pb = bob(p_rate, T_PUSH0)
        crot = lerp(-74, -82, cb) if T >= T_PUSH0 - 0.2 else 0.0
        prot = lerp(74, 82, pb) if T >= T_PUSH0 - 0.2 else 0.0
        cpos = [XC - 250, lerp(-130, -40, cb) if T >= T_PUSH0 - 0.2 else 0.0, ZF]
        ppos = [XP + 250, lerp(-130, -40, pb) if T >= T_PUSH0 - 0.2 else 0.0, ZF]
        cp.update(ra=(170, -10), la=(170, -10), mouth="open" if T > T_SLOW else "teeth",
                  brows="sad" if T > T_SLOW else "angry", gaze=(0, 1))
        pp.update(ra=(170, -10), la=(170, -10), mouth="grin", gaze=(0, 1))
        cthick = pthick = 0.0
    elif r == 5:
        cp.update(ra=(150, -150), mouth="open" if talk(T, 41.1, 43.9) else "smile", gaze=(0.3, 0.3))
        pp.update(ra=(160, -20), la=(160, -20), mouth="open" if talk(T, 38.7, 40.9) else "grin")
    elif r == 2:
        hit = T_HIT <= T < T_HIT + 0.35
        cpos = [lerp(XC, -260, ease_io(seg(T, T_LIGHT - 0.6, T_LIGHT))), 0.0, ZF]
        ppos = [lerp(XP, 280, ease_io(seg(T, T_LIGHT - 0.6, T_LIGHT))), 0.0, ZF]
        cp.update(ra=(95, -10) if hit else (60, -100), la=(60, -100), mouth="teeth" if hit else
                  ("grin" if T > T_018 else "flat"), gaze=(1, -0.2))
        late = T_HIT + 0.6 <= T < T_HIT + 0.95
        pp.update(la=(95, -10) if late else (60, -100), ra=(60, -100), mouth="o" if T > T_HIT else "flat",
                  brows="raised" if T > T_HIT else "normal", gaze=(-1, -0.2))
        lit = (2,) if T_LIGHT <= T < T_HIT + 0.05 else ()
        prop(sc, board_tex(lit, 2 if T >= T_HIT + 0.05 else -1), (380, 900), (0, 0, ZF + 200), scale=1.5,
             shadow=0.45, sw=700, yaw=0.0, follow=0.0, thick=12)
        if T_LIGHT <= T < T_HIT + 0.3:
            extra.append(("glow", (130, -1200, ZF + 190)))
    elif r == 3:
        shiver = math.sin(T * 70) * 8 * seg(T, T_ZITT - 0.3, T_ZITT + 0.3) if T < T_RAUS else 0.0
        out = ease_out(seg(T, T_RAUS, T_RAUS + 0.5), 2)
        jump = -700 * math.sin(out * math.pi) if T < T_RAUS + 0.5 else 0.0
        cpos = [XC + shiver + lerp(0, -650, out), lerp(-380, 0, out) + jump, ZF]
        ppos = [XP, -380.0, ZF]
        cp.update(ra=(30, -150), la=(30, -150), mouth="o" if T > T_ZITT else "flat",
                  brows="sad" if T > T_ZITT else "normal", gaze=(0.3, 0))
        if T >= T_RAUS:
            cp.update(ra=(160, -30), la=(160, -30), mouth="o", brows="raised")
        pp.update(ra=(150, -150), la=(150, -150), mouth="open" if talk(T, T_SOMMER, 67.3) else "grin", gaze=(-0.4, 0))
        for x in (XC, XP):
            prop(sc, barrel_tex(), (310, 610), (x, 0, ZF - 60), scale=1.1, shadow=0.45, sw=760, yaw=0.0, follow=0.0)
    elif r == 4:
        fall = ease_out(seg(T, T_FALL, T_FALL + 0.45), 2)
        shoot = ease_io(seg(T, T_SHOOT, T_SHOOT + 0.5))
        kont = ease_io(seg(T, T_KONTER, T_KONTER + 0.4))
        ppos = [lerp(XP, 130, shoot), 0.0, ZF]
        cpos = [lerp(XC, -150, kont), 0.0, ZF]
        pp.update(ra=(120, -40), la=(120, -40), mouth="teeth" if T > T_SHOOT else "flat", brows="angry")
        cp.update(ra=(120, -40), la=(120, -40), mouth="teeth" if T > T_KONTER else "flat", brows="angry")
        if T > T_SHOOT:
            prot = lerp(0, 25, shoot)
        if T > T_KONTER:
            crot = lerp(0, -20, kont)
        if fall > 0:
            prot = lerp(prot, 80, fall)
            crot = lerp(crot, -80, fall)
            ppos[1] = lerp(0, -60, fall)
            cpos[1] = lerp(0, -60, fall)
            ppos[0] = lerp(ppos[0], 420, fall)
            cpos[0] = lerp(cpos[0], -420, fall)
            pthick = cthick = 0.0
        # Ringrichter
        actor(sc, REF, BG.idle(T, 9, gaze=(0, 0.3), mouth="o" if T > T_FALL else "flat",
                               ra=(160, -20) if T > T_LAST else (15, -15)), (0, 0, ZF + 500), k=0.95,
              light=LT_WARM, name="ref", shadow=0.4)
    actor(sc, CONOR, BG.idle(T, 31, **cp), tuple(cpos), k=1.0, rot=crot, light=LT_WARM, name="conor",
          shadow=0.5 if cpos[1] > -100 else 0.25, thick=cthick, squash=csq)
    actor(sc, PADDY, BG.idle(T, 32, **pp), tuple(ppos), k=1.0, rot=prot, light=LT_WARM, name="paddy",
          shadow=0.5 if ppos[1] > -100 else 0.25, thick=pthick, squash=psq)
    if r == 3:  # Eiswürfel vor den Tonnen (Vordergrund)
        pass
    buf = sc.render()
    for e in extra:
        if e is None:
            continue
        kind, p = e
        pp_, z_ = cam.proj(p)
        if z_ < 50:
            continue
        if kind == "glow":
            E.glow(buf, pp_[0], pp_[1], 260 * cam.f / z_, (90, 230, 255), 0.7)
        if kind == "smoke":
            for j in range(6):
                ph = (T * 0.6 + j / 6) % 1
                E.glow(buf, pp_[0] + 60 * math.sin(j * 2 + T), pp_[1] - 500 * ph * cam.f / z_,
                       (120 + 200 * ph) * cam.f / z_, (200, 200, 200), 0.35 * (1 - ph))
    # Spots
    for x in (XC, XP):
        lp, lz = cam.proj((x, -2200, ZF))
        if lz > 50:
            E.glow(buf, lp[0], lp[1], 700 * cam.f / lz, (255, 230, 180), 0.25)
    out = E.finish(buf, int(T * 30), warm=(0.03, 0.01, -0.01), cool=(-0.01, 0.0, 0.03), bloom=0.3, thr=0.78)
    return out


# ------------------------------------------------------------------ Overlays je Runde
def overlays(img, T):
    r = round_at(T)
    if r == -1 and T < WHEELS[0][0]:
        k = ease_out(seg(T, 0.1, 0.4), 2)
        vs = static("vs", lambda: Image.open(os.devnull) if False else _vs_img())
        s = lerp(2.5, 1.0, k) * (1 + 0.05 * math.sin(T * 8))
        im = vs.resize((int(vs.width * s), int(vs.height * s)), Image.BILINEAR)
        paste_c(img, im, 540, 760, min(1, k * 2))
        stamp(img, T, T_CH5, T_RAD, "5 CHALLENGES", cy=1060, fill=YEL, bg=(30, 30, 36), w=820, size=140, rot=-4)
        stamp(img, T, T_NUR, T_RAD, "NUR EINER GEWINNT", cy=1260, fill=(255, 255, 255), bg=RED, w=860, size=120,
              rot=3)
    if r == 0 and T >= WHEELS[0][1] + 0.5:
        if T >= T_PAD1 + 0.35:
            fin = T >= T_CON1 + 0.5
            if not fin:
                counter(img, T, T_PAD1 + 0.35, T_920 + 0.4, 0, 920, 790, 560, label="PADDY", col=(255, 255, 255))
            else:
                counter(img, T, -1, 0, 920, 920, 820, 560, size=110, label="PADDY", col=(200, 200, 200))
                counter(img, T, T_CON1 + 0.5, T_999 + 0.3, 0, 999, 300, 560, size=190, label="CONOR", col=YEL)
        stamp(img, T, T_STARK, T_CON1 - 0.3, "STARK!", cx=760, cy=900, fill=YEL, bg=(30, 30, 36), w=520, rot=5)
        stamp(img, T, T_REKORD, 22.0, "REKORD!", cx=360, cy=900, fill=(255, 255, 255), bg=RED, w=600, size=150,
              rot=-6)
    if r == 1 and T >= T_PUSH0 - 0.2:
        # Stoppuhr (60 s im Zeitraffer) + Zähler
        if T < T_CTA:
            sec = clamp((T - T_PUSH0) / (T_91 - T_PUSH0) * 60, 0, 60)
            counter(img, T, -1, 0, sec, sec, 540, 470, size=120, fmt="0:{:02.0f}", col=(255, 255, 255))
            cn = 30 * clamp((T - T_PUSH0) / (T_SLOW - T_PUSH0), 0, 1) + 34 * clamp((T - T_SLOW) / (T_91 - T_SLOW), 0, 1)
            pn = 91 * clamp((T - T_PUSH0) / (T_91 - T_PUSH0), 0, 1) ** 1.05
            counter(img, T, -1, 0, int(cn), int(cn), 270, 760, size=170, label="CONOR", col=YEL if T < T_SLOW else
                    (255, 140, 120))
            counter(img, T, -1, 0, int(pn), int(pn), 810, 760, size=170, label="PADDY", col=YEL)
        stamp(img, T, T_SLOW, T_PWEIT, "ZU SCHNELL", cx=290, cy=1080, fill=(255, 255, 255), bg=RED, w=560, size=110,
              rot=-5)
    if r == 5:
        k = ease_out(seg(T, T_LIKE - 0.2, T_LIKE + 0.1), 2.5)
        if k > 0:
            s = int(330 * k * (1 + 0.08 * math.sin(T * 9)))
            paste_c(img, heart_img(max(8, s)), 800, 620)
            stamp(img, T, T_LIKE, T_R3, "LIKE = PADDY", cx=810, cy=870, fill=(255, 255, 255), bg=RED, w=440, size=90,
                  rot=4)
        k2 = ease_out(seg(T, T_COMM - 0.2, T_COMM + 0.1), 2.5)
        if k2 > 0:
            bub = static("bubble", _bubble_img)
            b2 = bub.resize((int(bub.width * k2), int(bub.height * k2)), Image.BILINEAR)
            paste_c(img, b2, 290, 620)
            stamp(img, T, T_COMM, T_R3, "KOMMENTAR = CONOR", cx=270, cy=870, fill=(255, 255, 255), bg=GRN, w=480,
                  size=80, rot=-4)
    if r == 2 and T >= WHEELS[2][1] + 0.5:
        if T >= T_HIT:
            counter(img, T, -1, 0, 0.18, 0.18, 330, 560, size=180, fmt="{:.2f} s", col=YEL, label="CONOR")
        if T >= T_HIT + 0.9:
            counter(img, T, -1, 0, 0.71, 0.71, 800, 560, size=110, fmt="{:.2f} s", col=(200, 200, 200), label="PADDY")
        stamp(img, T, T_LIGHT, T_HIT, "JETZT!", cx=540, cy=560, fill=(30, 30, 36), bg=(90, 230, 255), w=480, rot=-4)
    if r == 3 and T >= WHEELS[3][1] + 0.5:
        if T >= T_2GRAD:
            counter(img, T, T_2GRAD, T_2GRAD + 0.6, 20, 2, 880, 520, size=140, fmt="{:.0f}°C", col=(150, 220, 255))
        if T >= T_ZITT - 0.5:
            mm = 1 + 3 * clamp((T - T_ZITT) / (T_4MIN - T_ZITT), 0, 1)
            sec = (mm % 1) * 60
            counter(img, T, -1, 0, 0, 0, 260, 520, size=130, fmt="%d:%02d" % (int(mm), int(sec)) if T < T_4MIN else
                    "4:00", col=(255, 255, 255))
        stamp(img, T, T_SOMMER + 0.6, T_4MIN - 0.2, "WIE SOMMER IN LIVERPOOL", cx=540, cy=1120, fill=YEL,
              bg=(30, 30, 36), w=900, size=96, rot=-3)
        stamp(img, T, T_RAUS, T_ALLES, "RAUS!", cx=360, cy=800, fill=(255, 255, 255), bg=GRN, w=460, rot=-6)
    if T_ALLES <= T < WHEELS[4][0]:
        stamp(img, T, T_ALLES, WHEELS[4][0], "2 : 2", cy=760, fill=YEL, bg=(30, 30, 36), w=560, size=200, rot=-3)
    if r == 4 and T >= WHEELS[4][1] + 0.5:
        if T_LAST <= T < T_FREEZE + 0.3:
            counter(img, T, -1, 0, 0, 0, 540, 520, size=150, fmt="0:01", col=(255, 80, 60))
    if T >= T_FREEZE:
        a = ease_out(seg(T, T_FREEZE, T_FREEZE + 0.3), 2)
        dim = Image.new("RGBA", (W, H), (0, 0, 0, int(120 * a)))
        img.alpha_composite(dim)
        d = ImageDraw.Draw(img)
        d.rectangle([0, 0, W - 1, H - 1], outline=(255, 40, 40, int(255 * a)), width=24)
        stamp(img, T, T_WER, TOTAL + 1, "WER GEWINNT?", cy=760, fill=YEL, bg=(30, 30, 36), w=900, size=170, rot=-4)
        stamp(img, T, T_TEIL2, TOTAL + 1, "TEIL 2 KOMMT", cy=1000, fill=(255, 255, 255), bg=RED, w=640, size=110,
              rot=3)


def _vs_img():
    im = Image.new("RGBA", (700, 420), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    f = font("anton", 330)
    d.text((350 - d.textlength("VS", font=f) / 2, -20), "VS", font=f, fill=YEL, stroke_width=14, stroke_fill=OUT)
    return im


def _bubble_img():
    im = Image.new("RGBA", (440, 340), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([10, 10, 430, 260], radius=60, fill=(255, 255, 255), outline=OUT, width=10)
    d.polygon([(120, 250), (90, 330), (200, 255)], fill=(255, 255, 255), outline=OUT)
    d.line([(120, 252), (90, 330), (200, 257)], fill=OUT, width=10)
    f = font("anton", 110)
    d.text((220 - d.textlength("CONOR", font=f) / 2, 60), "CONOR", font=f, fill=GRN, stroke_width=4, stroke_fill=OUT)
    return im


# ------------------------------------------------------------------ Ton
def audio(work):
    sys.path.insert(0, os.path.join(ROOT, "boxer_roulette"))
    import audio as A
    KS = D._load("khsfx", os.path.join(ROOT, "khabib", "sfx.py"), os.path.join(ROOT, "khabib"))
    SR = A.SR
    n = int(TOTAL * SR)
    sfx = np.zeros(n)

    def tt(d):
        return np.arange(int(d * SR)) / SR

    def add(sig, t, g=1.0):
        i = int(t * SR)
        m = min(len(sig), n - i)
        if m > 0 and i >= 0:
            sfx[i:i + m] += sig[:m] * g

    def tone(f, d, g=0.3, dec=6):
        x = tt(d)
        return np.sin(2 * np.pi * f * x) * np.exp(-x * dec) * g * np.minimum(1, x * 200)

    def ding():
        x = tt(1.4)
        return sum(np.sin(2 * np.pi * f * x) * np.exp(-x * 3) * a for f, a in ((1320, 0.4), (1980, 0.25),
                                                                             (2640, 0.12)))

    def sparkle():
        x = tt(0.9)
        return sum(np.sin(2 * np.pi * f * x) * np.exp(-x * 5) * 0.18 for f in (2093, 2637, 3136, 4186))

    def slam():
        p_, t_ = A.punch(), KS.thud()
        m = max(len(p_), len(t_))
        return np.pad(p_, (0, m - len(p_))) * 0.8 + np.pad(t_, (0, m - len(t_))) * 0.6

    def pop():
        x = tt(0.12)
        return np.sin(2 * np.pi * np.cumsum(np.linspace(300, 900, len(x))) / SR) * np.exp(-x * 30) * 0.5

    def buzzer(d=0.6):
        x = tt(d)
        return np.sign(np.sin(2 * np.pi * 220 * x)) * 0.12 * np.minimum(1, (d - x) * 10)

    def bell():
        x = tt(1.6)
        return sum(np.sin(2 * np.pi * f * x) * np.exp(-x * 2.2) * a for f, a in ((880, 0.35), (1760, 0.2),
                                                                              (2637, 0.1)))

    def counting(t0, t1, every, f0=900):
        t = t0
        while t < t1:
            add(tone(f0, 0.05, 0.12, 40), t)
            t += every

    # Rad
    for t0, t1, s in WHEELS:
        turns = 3 if s == 0 else 2
        target = s / 5 + turns
        last = 0
        t = t0
        while t < t1:
            u = (t - t0) / (t1 - t0)
            pos = target * (1 - (1 - u) ** 3) * 5
            if int(pos) != last:
                add(A.tick(), t, 0.5)
                last = int(pos)
            t += 1 / 600
        add(ding(), t1, 0.7)
        add(slam(), t1 + 0.05, 0.5)
    add(bell(), 0.05, 0.8)
    add(A.boom(36, 1.6), 0.1, 0.7)
    add(slam(), T_CH5, 0.6)
    add(slam(), T_NUR, 0.6)
    # Runde 1
    for t in (T_PAD1 + 0.3, T_CON1 + 0.4):
        add(A.punch(), t, 1.0)
        add(KS.thud(), t, 0.7)
    counting(T_PAD1 + 0.35, T_920 + 0.4, 0.05)
    counting(T_CON1 + 0.5, T_999 + 0.3, 0.04, 1100)
    add(sparkle(), T_999 + 0.3, 1.0)
    add(slam(), T_STARK, 0.4)
    add(slam(), T_REKORD, 0.7)
    add(KS.lowpass(A.noise(int(1.5 * SR)), 2500) * np.exp(-tt(1.5) * 2) * 0.2, T_RAUCH)
    # Runde 2
    t = T_PUSH0
    while t < T_91:
        add(tone(700, 0.04, 0.06, 40), t)
        t += 0.36
    add(buzzer(), T_91, 0.8)
    add(slam(), T_SLOW, 0.4)
    # CTA
    add(pop(), T_LIKE, 1.0)
    add(sparkle(), T_LIKE, 0.8)
    add(pop(), T_COMM, 1.0)
    # Runde 3
    add(tone(1500, 0.25, 0.25, 6), T_LIGHT)
    add(A.punch(), T_HIT, 1.0)
    add(ding(), T_HIT + 0.05, 0.6)
    add(buzzer(0.4), T_HIT + 0.6, 0.6)
    # Runde 4
    add(KS.lowpass(A.noise(int(0.8 * SR)), 3000) * np.exp(-tt(0.8) * 4) * 0.35, T_ICE + 0.2)
    for j in range(6):
        add(tone(300 + j * 15, 0.08, 0.08, 30), T_ZITT + j * 0.12)
    add(A.whoosh(0.4), T_RAUS, 0.8)
    add(KS.lowpass(A.noise(int(0.6 * SR)), 3500) * np.exp(-tt(0.6) * 5) * 0.4, T_RAUS)
    # Score-Wechsel
    for t0, *_ in SCORE[1:]:
        add(ding(), t0, 0.6)
        add(sparkle(), t0, 0.6)
    # Runde 5
    add(KS.heartbeat(6, 90, 0.6), T_ALLES)
    add(A.whoosh(0.4), T_SHOOT, 0.6)
    add(A.whoosh(0.4), T_KONTER, 0.6)
    add(slam(), T_FALL + 0.4, 1.0)
    add(A.boom(40, 1.4), T_FREEZE, 0.8)
    add(slam(), T_WER, 0.6)
    add(slam(), T_TEIL2, 0.6)
    # Musik
    mus = A.music(TOTAL)
    xx = np.arange(n) / SR
    g = np.full(n, 0.42)
    for a, b, gg in ((T_ALLES, T_FREEZE, 0.3), (T_FREEZE, TOTAL, 0.18)):
        g = np.where((xx >= a) & (xx < b), gg, g)
    g *= np.minimum(1, (TOTAL - xx) / 1.2)
    out = np.tanh((sfx * 0.85 + mus * g) * 0.95) * 0.85
    data = (np.stack([out, out], 1) * 32767).astype(np.int16)
    with wave.open(os.path.join(work, "music_sfx.wav"), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())
    print("music_sfx.wav")


# ------------------------------------------------------------------ Untertitel + Rahmen
RED_WORDS = {"conor", "paddy", "pimblett.", "challenges.", "gewinnt.", "rad", "boxautomat.", "920", "999.",
             "rekord!", "liegestütze.", "schnell.", "91,", "like", "kommentare.", "reaktionstest.", "0,18",
             "eisbad.", "grad.", "liverpool.", "raus.", "ringen.", "gleichzeitig.", "teil", "2"}
FIX = {"Connor": "Conor", "Connor.": "Conor.", "Connor,": "Conor,", "Patty": "Paddy", "Pimlet.": "Pimblett.",
       "-0": "zu 0", "gewinnt,": "gewinnt?", "drauf": "drauf-"}


def load_words():
    raw = json.load(open(os.path.join(C.WORK, "words.json")))
    merged = []
    for w in raw:
        w = dict(w)
        if merged and w["w"].startswith(","):
            merged[-1]["w"] += w["w"]
            merged[-1]["e"] = w["e"]
            continue
        merged.append(w)
    out = []
    for i, w in enumerate(merged):
        s = FIX.get(w["w"], w["w"])
        if s == "drauf-":
            s = "drauf"
        if s == "zu 0":
            out[-1]["w"] = "1 zu 0"
            out[-1]["t1"] = w["e"]
            continue
        out.append({"w": s, "t0": w["s"], "t1": w["e"],
                    "red": s.lower() in RED_WORDS or s.lower().rstrip(".,!?:") in RED_WORDS})
    return out


GROUPS = None


def caption_y(T):
    if wheel_now(T) or T >= T_FREEZE:
        return 1720
    return 1400


def frame(T):
    BG._SH.clear()
    out = scene(T)
    img = E.to_pil(out).convert("RGBA")
    overlays(img, T)
    wheel_overlay(img, T)
    scoreboard(img, T)
    if GROUPS:
        C.W = img.width
        C.captions(img, GROUPS, T, y=caption_y(T), size=100)
    DC.parodie(img)
    return img.convert("RGB")


def _init(work):
    global GROUPS
    C.WORK = work
    GROUPS = C.caption_groups(load_words())


def _job(args):
    i, dst = args
    if os.path.exists(dst):
        return
    try:
        frame(i / FPS).save(dst, compress_level=1)
    except Exception:
        import traceback
        print("FEHLER", i / FPS, traceback.format_exc()[-2000:], flush=True)


def main():
    work = sys.argv[1]
    C.WORK = work
    if "--audio" in sys.argv:
        audio(work)
        return
    dst = sys.argv[2]
    args = sys.argv[3:]
    jobs = int(args[args.index("--jobs") + 1]) if "--jobs" in args else 2
    if "--frames" in args:
        fl = [int(round(float(x) * FPS)) for x in args[args.index("--frames") + 1].split(",")]
    elif "--range" in args:
        i = args.index("--range")
        fl = list(range(int(float(args[i + 1]) * FPS), int(float(args[i + 2]) * FPS)))
    else:
        fl = list(range(int(TOTAL * FPS)))
    os.makedirs(dst, exist_ok=True)
    todo = [(i, os.path.join(dst, f"f{i:05d}.png")) for i in fl]
    with Pool(jobs, initializer=_init, initargs=(work,)) as p:
        p.map(_job, todo, chunksize=1)
    print(len(todo), "Frames")


if __name__ == "__main__":
    main()
