"""UFC-Knast-Roulette Francis Ngannou – 2D-Version (Parodie). Test der Dopamin-Loop-Methode:
3 Schleifen (Sandmine/Flucht -> UFC-Champion verlässt UFC -> Du = Tyson Fury, Niederschlag, Punktrichter).

Nutzt Figuren, Zelle, Nadel, Arena und Render-Schleife aus ilia_topuria/compose2d.py.
    python compose2d.py <work> <frames> [--frames t1,t2] [--jobs N]
    python compose2d.py <work> --audio
"""
import importlib.util
import math
import os
import sys
import wave

import cv2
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

IT, H, CL = T2.IT, T2.H, T2.CL
W, HH = 1080, 1920
lerp, seg, clamp, ease_out, ease_io = T2.lerp, T2.seg, T2.clamp, T2.ease_out, T2.ease_io
put, camera, shake, finish, impact, confetti = T2.put, T2.camera, T2.shake, T2.finish, T2.impact, T2.confetti
arena, bob, cache, fnt, FEET = T2.arena, T2.bob, T2.cache, T2.fnt, T2.FEET
GUARD, VICTORY, PUNCH_R, PUNCH_L, HOOK_R, GRAB, WAVE, HOLD = (T2.GUARD, T2.VICTORY, T2.PUNCH_R, T2.PUNCH_L,
                                                             T2.HOOK_R, T2.GRAB, T2.WAVE, T2.HOLD)
stamp, paste_c, name_plate, chip = IT.stamp, IT.paste_c, IT.name_plate, IT.chip
RED, YEL, GRN, DARK = IT.RED, IT.YEL, IT.GRN, (30, 30, 36)
TOTAL = 96.6

# ------------------------------------------------------------------ Zeitplan (Wortzeiten der Stimme)
T_AUS, T_GEG, T_DU, T_BRU, T_COOK, T_NAME, T_NG = 2.42, 4.14, 5.78, 6.78, 7.98, 9.52, 10.72
T_CTA, T_FOLG, T_SONST, T_TEASE, T_GESP = 11.76, 13.08, 13.72, 15.80, 17.26
T_KAM, T_SAND, T_GELD, T_TRAUM = 20.76, 21.86, 24.48, 26.64
T_KOMMT, T_ERST = 29.00, 30.24
T_FLUCHT, T_SIEBEN, T_SPAN, T_ZWEI = 32.60, 34.70, 36.10, 37.34
T_PARIS, T_STR, T_GYM = 40.02, 41.42, 42.98
T_UFC, T_HART, T_CHAMP, T_IMMER, T_FALSCH = 46.50, 49.08, 52.36, 55.14, 56.96
T_VERL, T_WARUM, T_TRAUM2 = 58.26, 61.14, 61.94
T_DRAN, T_FURY, T_UNB, T_WM, T_RIAD, T_ERSTER, T_LACH = 64.62, 66.38, 68.20, 69.28, 70.32, 73.22, 76.36
T_R3, T_HAKEN, T_BODEN, T_HALLE = 77.44, 78.28, 79.34, 80.86
T_TROTZ, T_SIEG, T_KNAPP, T_GETEILT, T_END = 82.62, 83.30, 85.68, 86.66, 88.02
T_STOP = T_NAME - 0.25

# ------------------------------------------------------------------ Figuren
sp = T2.sp
NG = INS.NGANNOU
NG_BOX = sp(NG, outfit="fight", shorts=(240, 196, 50), gloves=(200, 30, 40), glove_band=(240, 240, 240), chain=None)
NG_UFC = sp(NG, outfit="fight", shorts=(24, 24, 28), gloves=(28, 28, 32), glove_band=(240, 196, 50))
NG_KID = dict(skin=NG["skin"], hair="buzz", hair_col=(20, 16, 14), beard=None, outfit="tee", cloth=(190, 150, 100),
              pants=(90, 70, 50), shoes=(60, 50, 40), build=0.85, eye_col=(50, 34, 24), eye_size=1.1)
NG_YOUNG = dict(skin=NG["skin"], hair="buzz", hair_col=(20, 16, 14), beard="short", beard_col=(26, 20, 18),
                outfit="hoodie", cloth=(80, 84, 92), pants=(50, 52, 60), shoes=(70, 70, 76), build=1.05,
                eye_col=(50, 34, 24), lips=1.25)
FURY = dict(skin=H.SKIN["pale"], hair="buzz", hair_col=(60, 44, 34), beard="full", beard_col=(70, 50, 38),
            outfit="fight", shorts=(250, 250, 250), gloves=(250, 250, 250), glove_band=(200, 30, 40), build=1.08,
            height=1.08, eye_col=(80, 110, 140), jaw=1.06, face_w=1.0, brow_th=3.0)
OPP = dict(skin=H.SKIN["light"], hair="short", hair_col=(60, 44, 30), beard="short", beard_col=(70, 50, 36),
           outfit="fight", shorts=(30, 80, 170), gloves=(28, 28, 32), glove_band=(30, 80, 170))
for k, v in {"ng": NG_UFC, "ngc": NG, "ngbox": NG_BOX, "ngkid": NG_KID, "ngy": NG_YOUNG, "fury": FURY,
             "opp": OPP}.items():
    T2.SPECS[k] = v
    T2.SEEDS[k] = len(T2.SEEDS) + 1

# Roulette: Lineup aus insassen.py, Ziel ist Zelle 1 (NGANNOU)
T2.CELL_NAMES = INS.LINEUP
T2.TARGET = 0 + 5 * 6
T2.T_STOP = T_STOP
TARGET = T2.TARGET


# ------------------------------------------------------------------ Hook / CTA
def sc_knast(T):
    pos, vel = T2.roulette_pos(T)
    bend = ease_out(seg(T, T_NAME, T_NAME + 0.35), 2) * 0.9
    img = cache("wall", CL.wall_bg).convert("RGBA")
    ims = T2.cell_imgs()
    off = pos * CL.CW
    for i in range(int(pos) - 2, int(pos) + 3):
        x = int(540 - CL.CW / 2 + i * CL.CW - off)
        if -CL.CW < x < W:
            for L in (ims[i % 5], T2.bars(bend if i == TARGET else 0)):
                if x >= 0:
                    img.alpha_composite(L.crop((0, 0, min(CL.CW, W - x), HH)), (x, 0))
                else:
                    img.alpha_composite(L.crop((-x, 0, CL.CW, HH)), (0, 0))
    blur = int(min(140, vel * CL.CW / 30 * 0.7))
    if blur > 2:
        img = Image.fromarray(cv2.blur(np.asarray(img), (blur, 1)))
    p = 0.5 + 0.5 * math.sin(T * (9 if T < T_NAME else 14))
    img.alpha_composite(Image.new("RGBA", (W, HH), (255, 20, 20, int((40 if T < T_NAME else 55) * p))))
    T2.title(img)
    T2.needle(img, T)
    z = 1.0 + 0.16 * ease_io(seg(T, T_NAME, T_NG))
    dx, dy = shake(T, [T_NAME], amp=30, dur=0.3)
    return finish(camera(img, z, 540, 1000, dx, dy), T, vig=0.5)


def sc_mug(T):
    k = ease_out(seg(T, T_NG, T_NG + 0.5), 2)
    glow = 0.85 * ease_out(seg(T, T_NG + 0.1, T_NG + 0.5), 2)
    img = cache(("mugn", round(glow, 1)), lambda: CL.mugshot(NG, T2.FONT(), glow=round(glow, 1), seed=4)).copy()
    d = ImageDraw.Draw(img)
    for txt, y, col in (("FRANCIS", 1420, (255, 255, 255)), ("NGANNOU", 1550, (235, 40, 40))):
        f = fnt(150)
        d.text((540 - d.textlength(txt, font=f) / 2, y), txt, font=f, fill=col, stroke_width=10,
               stroke_fill=(10, 10, 14))
    z = lerp(1.12, 1.0, k)
    dx, dy = shake(T, [T_NG], amp=24, dur=0.25)
    return finish(camera(img, z, 540, 700, dx, dy), T, vig=0.6)


def follow_btn(img, T, t0, cy):
    k = ease_out(seg(T, t0, t0 + 0.25), 2.5)
    if k <= 0:
        return
    im = Image.new("RGBA", (560, 170), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    pressed = T >= t0 + 0.9
    d.rounded_rectangle([0, 0, 559, 169], radius=50, fill=(60, 60, 70) if pressed else (254, 44, 85),
                        outline=(10, 10, 14), width=8)
    t = "GEFOLGT" if pressed else "+ FOLGEN"
    f = fnt(100)
    d.text((280 - d.textlength(t, font=f) / 2, 14), t, font=f, fill=(255, 255, 255))
    s = lerp(1.4, 1.0, k) * (0.92 if t0 + 0.8 <= T < t0 + 0.95 else 1.0)
    im = im.resize((int(560 * s), int(170 * s)))
    paste_c(img, im, 540, cy, k)


def sc_cta(T):
    img = arena(T, spots=(540,))
    put(img, "ngc", 540, FEET, 900, "smirk" if T < T_SONST else "angry", VICTORY if T < T_FOLG else GUARD,
        dy=bob(T, 0, 6))
    return finish(camera(img, lerp(1.0, 1.06, seg(T, T_CTA, T_TEASE)), 540, 1100), T)


def split_img():
    """Zerbrochener Boxhandschuh-Pokal: Symbol für „gespalten“."""
    def mk():
        im = Image.new("RGBA", (520, 300), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([10, 10, 250, 290], radius=30, fill=(200, 30, 40), outline=(10, 10, 14), width=10)
        d.rounded_rectangle([270, 10, 510, 290], radius=30, fill=(40, 90, 200), outline=(10, 10, 14), width=10)
        f = fnt(120)
        d.text((130 - d.textlength("?", font=f) / 2, 70), "?", font=f, fill=(255, 255, 255))
        d.text((390 - d.textlength("?", font=f) / 2, 70), "?", font=f, fill=(255, 255, 255))
        d.line([(260, 0), (246, 80), (274, 150), (250, 220), (262, 300)], fill=(255, 214, 50), width=12)
        return im
    return cache("split", mk)


def sc_tease(T):
    img = arena(T, spots=(540,))
    put(img, "ngbox", 540, FEET, 880, "angry" if T >= T_GESP else "smirk", GUARD, dy=bob(T))
    if T >= T_GESP:
        k = ease_out(seg(T, T_GESP, T_GESP + 0.3), 2)
        paste_c(img, split_img(), 540, 1250, k)
    dx, dy = shake(T, [T_GESP + 0.3], 20, 0.25)
    return finish(camera(img, lerp(1.0, 1.1, ease_io(seg(T, T_TEASE, T_KAM))), 540, 1100, dx, dy), T)


# ------------------------------------------------------------------ Schleife 1: Sandmine, Flucht, Haft, Paris
def mine_bg():
    def mk():
        im = Image.new("RGBA", (W, HH), (0, 0, 0, 255))
        d = ImageDraw.Draw(im)
        for y in range(1000):
            c = y / 1000
            d.line([(0, y), (W, y)], fill=(int(lerp(250, 255, c)), int(lerp(150, 200, c)), int(lerp(70, 120, c))))
        d.ellipse([700, 180, 900, 380], fill=(255, 236, 170))
        d.polygon([(0, 900), (200, 640), (420, 820), (640, 560), (900, 780), (W, 640), (W, 1300), (0, 1300)],
                  fill=(196, 130, 70))
        d.polygon([(0, 1050), (300, 900), (560, 1000), (820, 880), (W, 960), (W, 1300), (0, 1300)],
                  fill=(176, 112, 60))
        d.rectangle([0, 1250, W, HH], fill=(206, 150, 90))
        rng = np.random.default_rng(5)
        for _ in range(900):
            x, y = rng.uniform(0, W), rng.uniform(1250, HH)
            r = rng.uniform(1.5, 4)
            c = (150, 100, 56) if rng.random() < 0.5 else (230, 180, 120)
            d.ellipse([x - r, y - r, x + r, y + r], fill=c)
        # Sandhaufen + Eimer
        d.pieslice([90, 1330, 470, 1700], 180, 360, fill=(190, 130, 70), outline=(110, 70, 40), width=6)
        d.polygon([(760, 1460), (880, 1460), (860, 1600), (780, 1600)], fill=(120, 120, 126), outline=(40, 40, 44))
        d.line([(760, 1460), (820, 1400), (880, 1460)], fill=(40, 40, 44), width=5)
        return im
    return cache("mine", mk)


def shovel(img, x, y, ang):
    d = ImageDraw.Draw(img)
    a = math.radians(ang)
    x2, y2 = x + math.cos(a) * 260, y + math.sin(a) * 260
    d.line([(x, y), (x2, y2)], fill=(110, 76, 44), width=16)
    bx, by = x2 + math.cos(a) * 40, y2 + math.sin(a) * 40
    px, py = -math.sin(a) * 40, math.cos(a) * 40
    d.polygon([(x2 + px, y2 + py), (x2 - px, y2 - py), (bx - px * 0.6, by - py * 0.6), (bx + px * 0.6, by + py * 0.6)],
              fill=(150, 150, 158), outline=(40, 40, 44))


def sc_mine(T):
    img = mine_bg().copy()
    ph = math.sin((T - T_SAND) * 4.5)
    if T < T_TRAUM:
        put(img, "ngkid", 560, FEET + 120, 600, "neutral" if T < T_GELD else "angry", HOLD)
        shovel(img, 600, 1320, 60 + 25 * ph)
        if T >= T_SAND:
            for j in range(6):
                tj = (T * 1.6 + j / 6) % 1
                d = ImageDraw.Draw(img)
                x = 760 + 140 * tj
                y = 1520 - 300 * tj + 360 * tj * tj
                d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=(190, 130, 70))
        z = lerp(1.0, 1.08, seg(T, T_KAM, T_TRAUM))
    else:
        put(img, "ngkid", 540, FEET + 120, 620, "happy", GUARD, dy=bob(T, 0, 6))
        k = ease_out(seg(T, T_TRAUM + 1.0, T_TRAUM + 1.4), 2)
        if k > 0:
            g = cache("gloves", lambda: T2.H.fighter(sp(NG_KID, outfit="fight", shorts=(240, 196, 50),
                                                         gloves=(200, 30, 40), glove_band=(240, 240, 240)),
                                                      620, seed=7, arms=GUARD))
            # Traumblase
            d = ImageDraw.Draw(img)
            d.ellipse([290, 360, 790, 860], fill=(255, 255, 255), outline=(30, 30, 36), width=8)
            for r, (x, y) in ((40, (520, 930)), (24, (530, 1010))):
                d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255), outline=(30, 30, 36), width=6)
            gl = g.crop((0, 0, g.width, int(g.height * 0.55))).resize((int(g.width * 0.62), int(g.height * 0.34)))
            paste_c(img, gl, 540, 640, k)
        z = 1.08
    return finish(camera(img, z, 540, 1250), T, vig=0.45, warm=0.03)


def sc_erst(T):
    img = cache("wall", CL.wall_bg).convert("RGBA").copy()
    cimg = CL.cell_img(NG_YOUNG, "SPANIEN", "2012", T2.FONT(), seed=9) if False else None
    put(img, "ngy", 540, 1560, 900, "neutral" if T < T_ERST else "angry", {})
    img.alpha_composite(CL.bars_img(0).crop((0, 0, CL.CW, HH)).resize((W, HH)))
    img.alpha_composite(Image.new("RGBA", (W, HH), (0, 0, 30, 60)))
    z = lerp(1.0, 1.1, ease_io(seg(T, T_KOMMT, T_FLUCHT)))
    dx, dy = shake(T, [T_ERST + 1.3], 24, 0.25)
    return finish(camera(img, z, 540, 900, dx, dy), T, vig=0.6)


def route_bg():
    def mk():
        im = Image.new("RGBA", (W, HH), (18, 40, 80, 255))
        d = ImageDraw.Draw(im)
        for y in range(0, HH, 60):
            d.line([(0, y), (W, y)], fill=(26, 52, 98), width=2)
        for x in range(0, W, 60):
            d.line([(x, 0), (x, HH)], fill=(26, 52, 98), width=2)
        # Afrika-/Europa-Landflächen stilisiert
        d.polygon([(0, 640), (260, 600), (520, 660), (760, 600), (W, 640), (W, 0), (0, 0)], fill=(70, 110, 80))
        d.polygon([(0, 900), (300, 860), (600, 900), (900, 860), (W, 880), (W, HH), (0, HH)], fill=(170, 140, 90))
        f = fnt(56)
        d.text((60, 520), "EUROPA", font=f, fill=(220, 240, 220))
        d.text((60, 940), "AFRIKA", font=f, fill=(90, 60, 30))
        d.text((700, 740), "MITTELMEER", font=fnt(40), fill=(120, 160, 220))
        return im
    return cache("route", mk)


STOPS = [("KAMERUN", (540, 1330)), ("MAROKKO", (300, 1010)), ("SPANIEN", (540, 470))]


def sc_flucht(T):
    img = route_bg().copy()
    d = ImageDraw.Draw(img)
    legs = [(T_FLUCHT, T_FLUCHT + 1.4), (T_SPAN - 0.1, T_SPAN + 0.6)]
    for i, (t0, t1) in enumerate(legs):
        k = seg(T, t0, t1)
        if k <= 0:
            continue
        (x0, y0), (x1, y1) = STOPS[i][1], STOPS[i + 1][1]
        n = int(30 * k)
        for j in range(n):
            u = j / 30
            if j % 2 == 0:
                d.ellipse([lerp(x0, x1, u) - 9, lerp(y0, y1, u) - 9, lerp(x0, x1, u) + 9, lerp(y0, y1, u) + 9],
                          fill=(255, 214, 50))
    for i, (name, (x, y)) in enumerate(STOPS):
        ts = [T_FLUCHT - 0.2, T_FLUCHT + 1.2, T_SPAN + 0.4][i]
        if T >= ts:
            k = ease_out(seg(T, ts, ts + 0.2), 2)
            r = int(26 * k)
            d.ellipse([x - r, y - r, x + r, y + r], fill=(235, 40, 40), outline=(255, 255, 255), width=6)
            f = fnt(80)
            tw = d.textlength(name, font=f)
            d.rounded_rectangle([x - tw / 2 - 20, y + 36, x + tw / 2 + 20, y + 140], radius=20, fill=(20, 20, 26))
            d.text((x - tw / 2, y + 40), name, font=f, fill=(255, 255, 255))
    # Versuche-Zähler (Meer-Überquerung)
    if T >= T_SIEBEN - 0.6:
        v = 1 + int(6 * ease_out(seg(T, T_SIEBEN - 0.6, T_SIEBEN + 0.5), 1.5))
        d.rounded_rectangle([600, 980, 1020, 1160], radius=30, fill=(20, 20, 26), outline=(255, 214, 50), width=8)
        d.text((620, 990), "VERSUCH", font=fnt(56), fill=(255, 214, 50))
        f = fnt(120)
        d.text((900 - d.textlength(str(v), font=f) / 2, 1010), str(v), font=f, fill=(255, 255, 255))
    if T >= T_SPAN:
        put(img, "ngy", 540, 420, 260, "neutral", {}, shadow=False)
    if T >= T_ZWEI:
        bars = CL.bars_img(0).crop((0, 300, CL.CW, 1500)).resize((300, 500))
        k = ease_out(seg(T, T_ZWEI, T_ZWEI + 0.3), 2)
        img.alpha_composite(bars, (390, int(lerp(-500, -20, k))))
    dx, dy = shake(T, [T_ZWEI + 0.3], 24, 0.25)
    return finish(camera(img, 1.0, 540, 960, dx, dy), T, vig=0.4)


def paris_bg():
    def mk():
        im = Image.new("RGBA", (W, HH), (0, 0, 0, 255))
        d = ImageDraw.Draw(im)
        for y in range(1300):
            c = y / 1300
            d.line([(0, y), (W, y)], fill=(int(lerp(14, 40, c)), int(lerp(18, 40, c)), int(lerp(50, 80, c))))
        rng = np.random.default_rng(8)
        for _ in range(120):
            x, y = rng.uniform(0, W), rng.uniform(0, 700)
            d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(220, 220, 240))
        # Eiffelturm (Silhouette)
        cx = 780
        d.polygon([(cx - 150, 1250), (cx - 30, 600), (cx - 12, 300), (cx, 180), (cx + 12, 300), (cx + 30, 600),
                   (cx + 150, 1250), (cx + 90, 1250), (cx, 1000), (cx - 90, 1250)], fill=(10, 12, 26))
        for yy in (600, 860):
            d.rectangle([cx - 70 - (yy - 600) * 0.15, yy, cx + 70 + (yy - 600) * 0.15, yy + 26], fill=(10, 12, 26))
        # Häuser
        for x0, h in ((-20, 520), (200, 420), (420, 560)):
            d.rectangle([x0, 1300 - h, x0 + 230, 1300], fill=(30, 30, 46))
            for wx in range(x0 + 24, x0 + 200, 60):
                for wy in range(1300 - h + 40, 1260, 90):
                    if rng.random() < 0.55:
                        d.rectangle([wx, wy, wx + 30, wy + 46], fill=(250, 210, 110))
        d.rectangle([0, 1300, W, HH], fill=(60, 60, 70))
        d.rectangle([0, 1300, W, 1340], fill=(90, 90, 100))
        # Laterne
        d.rectangle([120, 900, 136, 1310], fill=(20, 20, 24))
        d.ellipse([92, 860, 164, 930], fill=(255, 220, 140))
        return im
    return cache("paris", mk)


def gym_bg():
    def mk():
        im = T2.gym_bg().copy()
        a = np.asarray(im)
        bb = a[700:900, 200:700, :3].reshape(-1, 3)
        red = (bb[:, 0] > 150) & (bb[:, 1] < 90)
        ys, xs = np.nonzero(red.reshape(200, 500))
        if len(xs):
            x0, x1, y0, y1 = xs.min() + 200 - 6, xs.max() + 200 + 6, ys.min() + 700 - 6, ys.max() + 700 + 6
            col = tuple(int(v) for v in a[y0 - 4, x0 - 4, :3])
            d = ImageDraw.Draw(im)
            d.rectangle([x0, y0, x1, y1], fill=col)
            f = fnt(44)
            d.text(((x0 + x1) / 2 - d.textlength("MMA", font=f) / 2, y0 - 4), "MMA", font=f, fill=(200, 40, 40))
        return im
    return cache("ggym", mk)


def sc_paris(T):
    if T < T_GYM:
        img = paris_bg().copy()
        put(img, "ngy", 380, FEET + 60, 760, "neutral", HOLD)
        d = ImageDraw.Draw(img)
        d.rounded_rectangle([200, 1560, 600, 1640], radius=20, fill=(110, 80, 60), outline=(40, 30, 20), width=6)
        z = lerp(1.0, 1.08, seg(T, T_PARIS, T_GYM))
        return finish(camera(img, z, 540, 1200), T, vig=0.55)
    img = gym_bg().copy()
    k = ease_out(seg(T, T_GYM, T_GYM + 1.4), 2)
    put(img, "ngy", lerp(-150, 520, k), FEET + 60, 780, "smirk" if k > 0.9 else "neutral",
        GUARD if k > 0.9 else {})
    return finish(camera(img, lerp(1.0, 1.06, seg(T, T_GYM, T_UFC)), 540, 1250), T, vig=0.45)


# ------------------------------------------------------------------ Schleife 2: UFC
def sc_ufc(T):
    img = arena(T)
    if T < T_CHAMP:
        th = T_HART + 0.3
        if T < th:
            pa, pb, who = T2.exchange(T, T_UFC + 0.4, 0.8, 3)
            T2.fighters(img, T, "ng", "opp", pa, pb, "angry", "angry")
        else:
            rk = ease_out(seg(T, th + 0.1, th + 0.5), 2)
            put(img, "opp", 780, FEET, 780, "ko", {}, rot=90 * rk)
            put(img, "ng", 330, FEET, 800, "shout", HOOK_R if T < th + 0.6 else VICTORY)
            impact(img, 640, 860, T, th, 0.22, 340)
        z = 1.05
    else:
        put(img, "ng", 540, FEET, 880, "happy", VICTORY, dy=bob(T, 0, 5))
        paste_c(img, IT._belt_img(380), 540, 690 + 10 * math.sin(T * 4))
        confetti(img, T, T_CHAMP, n=200)
        z = lerp(1.0, 1.06, seg(T, T_CHAMP, T_FALSCH))
    dx, dy = shake(T, [T_HART + 0.3], 34, 0.3)
    return finish(camera(img, z, 540, 1100, dx, dy), T)


def sc_falsch(T):
    img = arena(T, spots=(540,))
    k = ease_out(seg(T, T_VERL, T_VERL + 1.6), 2)
    if T < T_WARUM:
        paste_c(img, IT._belt_img(300), 540, 1450)
        put(img, "ngc", lerp(540, 1250, k), FEET, 880, "neutral", {}, dy=bob(T, 0, 6))
    else:
        put(img, "ngbox", 540, FEET, 880, "smirk", GUARD, dy=bob(T, 0, 6))
    dx, dy = shake(T, [T_FALSCH], 26, 0.25)
    return finish(camera(img, 1.04, 540, 1100, dx, dy), T)


# ------------------------------------------------------------------ Schleife 3: Du = Tyson Fury
def sc_du(T):
    img = arena(T)
    T2.fighters(img, T, "ngbox", "fury", GUARD, VICTORY if T >= T_LACH else GUARD, "angry",
                "happy" if T >= T_LACH else "smirk", h=780)
    return finish(camera(img, lerp(1.0, 1.1, ease_io(seg(T, T_DRAN, T_R3))), 540, 1150), T)


def sc_fight(T):
    img = arena(T)
    th = T_HAKEN + 0.25
    z = 1.05
    if T < th:
        pa, pb, who = T2.exchange(T, T_R3, 0.8, 5)
        T2.fighters(img, T, "ngbox", "fury", pa, pb, "angry", "angry")
    else:
        rk = ease_out(seg(T, T_BODEN - 0.2, T_BODEN + 0.3), 2)
        put(img, "fury", 790, FEET, 800, "ko" if T < T_HALLE + 0.6 else "shock", {}, rot=90 * rk)
        put(img, "ngbox", 330, FEET, 800, "shout", HOOK_R if T < th + 0.6 else VICTORY)
        impact(img, 650, 830, T, th, 0.22, 360)
        z = lerp(1.12, 1.06, seg(T, th, T_TROTZ))
        if T >= T_HALLE:
            confetti(img, T, T_HALLE, n=200)
    dx, dy = shake(T, [th, T_BODEN + 0.3, T_HALLE], 36, 0.3)
    return finish(camera(img, z, 540, 1150, dx, dy), T)


def score_card(img, T, t0, x, y, txt, who, col):
    if T < t0:
        return
    k = ease_out(seg(T, t0, t0 + 0.25), 2)
    im = Image.new("RGBA", (320, 260), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([6, 6, 314, 254], radius=26, fill=(250, 248, 240), outline=(10, 10, 14), width=10)
    d.text((160 - d.textlength("RICHTER", font=fnt(46)) / 2, 18), "RICHTER", font=fnt(46), fill=(90, 90, 100))
    f = fnt(96)
    d.text((160 - d.textlength(txt, font=f) / 2, 66), txt, font=f, fill=(10, 10, 14))
    d.rounded_rectangle([30, 184, 290, 240], radius=16, fill=col)
    f2 = fnt(46)
    d.text((160 - d.textlength(who, font=f2) / 2, 186), who, font=f2, fill=(255, 255, 255))
    im = im.resize((int(320 * lerp(1.5, 1.0, k)), int(260 * lerp(1.5, 1.0, k))))
    paste_c(img, im, x, y, k)


def sc_urteil(T):
    img = arena(T)
    put(img, "fury", 760, FEET, 800, "happy" if T >= T_SIEG else "neutral", VICTORY if T >= T_SIEG else {})
    put(img, "ngbox", 320, FEET, 800, "shock" if T >= T_SIEG else "neutral", {})
    put(img, "ref", 540, FEET - 40, 700, "neutral", HOLD)
    blue, red = (40, 90, 200), (200, 30, 40)
    score_card(img, T, T_SIEG, 190, 560, "96-93", "FURY", blue)
    score_card(img, T, T_KNAPP, 540, 560, "95-94", "FURY", blue)
    score_card(img, T, T_GETEILT, 890, 560, "95-94", "NGANNOU", red)
    dx, dy = shake(T, [T_SIEG, T_KNAPP, T_GETEILT], 20, 0.25)
    return finish(camera(img, 1.0, 540, 1100, dx, dy), T)


def sc_end(T):
    img = arena(T, spots=(540,))
    put(img, "ngc", 540, FEET, 900, "smirk", GUARD, dy=bob(T, 0, 6),
        glow=0.8 * ease_out(seg(T, T_END, T_END + 0.6), 2))
    paste_c(img, split_img(), 540, 1250, ease_out(seg(T, T_END, T_END + 0.3), 2))
    return finish(camera(img, lerp(1.0, 1.06, seg(T, T_END, TOTAL)), 540, 1100), T)


# ------------------------------------------------------------------ Texteinblendungen
SHOTS = [(0.0, "knast"), (T_NG, "mug"), (T_CTA, "cta"), (T_TEASE, "tease"), (T_KAM, "mine"), (T_KOMMT, "erst"),
         (T_FLUCHT, "flucht"), (T_PARIS, "paris"), (T_UFC, "ufc"), (T_FALSCH, "falsch"), (T_DRAN, "du"),
         (T_R3, "fight"), (T_TROTZ, "urteil"), (T_END, "end")]
SCENES = {"knast": sc_knast, "mug": sc_mug, "cta": sc_cta, "tease": sc_tease, "mine": sc_mine, "erst": sc_erst,
          "flucht": sc_flucht, "paris": sc_paris, "ufc": sc_ufc, "falsch": sc_falsch, "du": sc_du,
          "fight": sc_fight, "urteil": sc_urteil, "end": sc_end}
CHIPS = {"mine": ("KAMERUN", "MIT 10 JAHREN"), "paris": ("PARIS", "AUF DER STRASSE"), "fight": ("BOXKAMPF", "DU = TYSON FURY")}


def overlays(img, T):
    t0, name = IT.shot_at(T)
    if name in CHIPS:
        chip(img, T, t0 + 0.15, *CHIPS[name])
    if name == "knast":
        stamp(img, T, T_AUS, T_GEG - 0.05, "AUSGEBROCHEN", cy=1290, fill=(255, 255, 255), bg=RED, w=860, size=130,
              rot=-4)
        stamp(img, T, T_GEG, T_DU - 0.05, "SEIN NÄCHSTER GEGNER:", cy=1290, fill=YEL, bg=DARK, w=920, size=96, rot=3)
        stamp(img, T, T_DU, T_COOK - 0.05, "DU", cy=1290, fill=(255, 255, 255), bg=RED, w=420, size=220, rot=-5)
        stamp(img, T, T_COOK, T_NAME - 0.05, "SO WAS VON COOKED", cy=1290, fill=YEL, bg=RED, w=920, size=110,
              rot=-4)
        if T >= T_NAME:
            name_plate(img, T, "FRANCIS NGANNOU", "AUSGEBROCHEN:", T_NAME, y=1100, big=150)
    if name == "mug":
        stamp(img, T, T_NG + 0.3, T_CTA, "THE PREDATOR", cy=250, fill=YEL, bg=DARK, w=760, size=120, rot=-3)
    if name == "cta":
        k = ease_out(seg(T, T_CTA + 0.6, T_CTA + 0.9), 2.5)
        if k > 0:
            s = int(330 * k * (1 + 0.08 * math.sin(T * 9)))
            paste_c(img, IT.DM.heart_img(max(8, s)), 540, 330)
        stamp(img, T, T_CTA, T_FOLG - 0.05, "LIKE DA LASSEN", cy=600, fill=(255, 255, 255), bg=RED, w=760, size=110,
              rot=-3)
        if T >= T_FOLG:
            follow_btn(img, T, T_FOLG, 600)
        stamp(img, T, T_SONST + 0.3, T_TEASE, "SONST BIST DU DER NÄCHSTE", cy=1290, fill=YEL, bg=DARK, w=940,
              size=80, rot=3)
    if name == "tease":
        stamp(img, T, T_TEASE + 0.1, T_GESP - 0.05, "BLEIB BIS ZUM ENDE", cy=560, fill=YEL, bg=DARK, w=860, size=104,
              rot=-3)
        stamp(img, T, T_GESP, T_KAM, "DIE BOXWELT IST GESPALTEN", cy=560, fill=(255, 255, 255), bg=RED, w=960,
              size=90, rot=3)
    if name == "mine":
        stamp(img, T, T_SAND + 0.6, T_GELD - 0.05, "SANDMINE", cy=560, fill=(255, 255, 255), bg=DARK, w=640, size=130,
              rot=-4)
        stamp(img, T, T_GELD, T_TRAUM - 0.05, "KEIN PLAN B", cy=560, fill=YEL, bg=RED, w=700, size=130, rot=3)
        stamp(img, T, T_TRAUM + 1.0, T_KOMMT, "TRAUM: BOXEN", cy=1240, fill=YEL, bg=DARK, w=720, size=120, rot=-3)
    if name == "erst":
        stamp(img, T, T_ERST + 1.3, T_FLUCHT, "NICHT SEIN ERSTER KNAST", cy=1290, fill=(255, 255, 255), bg=RED,
              w=960, size=96, rot=-4)
    if name == "flucht":
        stamp(img, T, T_ZWEI + 0.3, T_PARIS, "2 MONATE HAFT", cy=760, fill=(255, 255, 255), bg=RED, w=720, size=120,
              rot=-4)
    if name == "paris":
        stamp(img, T, T_STR + 0.4, T_GYM - 0.05, "OBDACHLOS", cy=560, fill=(255, 255, 255), bg=RED, w=640, size=130,
              rot=-4)
        stamp(img, T, T_GYM + 1.5, T_UFC, "DAS GYM", cy=560, fill=YEL, bg=DARK, w=560, size=140, rot=3)
    if name == "ufc":
        stamp(img, T, T_UFC + 0.2, T_HART - 0.05, "UFC", cy=560, fill=(255, 255, 255), bg=RED, w=420, size=170,
              rot=-4)
        stamp(img, T, T_HART + 0.3, T_CHAMP - 0.05, "BRUTALE SCHLAGKRAFT", cy=560, fill=YEL, bg=DARK, w=920,
              size=100, rot=3)
        stamp(img, T, T_CHAMP + 1.2, T_IMMER - 0.05, "CHAMPION 2021", cy=1290, fill=YEL, bg=RED, w=800, size=120,
              rot=-3)
        stamp(img, T, T_IMMER, T_FALSCH, "„DER BLEIBT FÜR IMMER“", cy=1290, fill=(255, 255, 255), bg=DARK, w=920,
              size=90, rot=3)
    if name == "falsch":
        stamp(img, T, T_FALSCH, T_VERL - 0.05, "FALSCH!", cy=600, fill=(255, 255, 255), bg=RED, w=640, size=170,
              rot=-5)
        stamp(img, T, T_VERL, T_WARUM - 0.05, "VERLÄSST DIE UFC ALS CHAMPION", cy=600, fill=YEL, bg=DARK, w=980,
              size=80, rot=3)
        stamp(img, T, T_WARUM, T_TRAUM2 - 0.05, "WARUM?", cy=600, fill=(255, 255, 255), bg=RED, w=560, size=170,
              rot=-4)
        stamp(img, T, T_TRAUM2, T_DRAN, "SEIN ALTER TRAUM: BOXEN", cy=600, fill=YEL, bg=DARK, w=960, size=90, rot=3)
    if name == "du":
        stamp(img, T, T_DRAN, T_FURY - 0.05, "JETZT BIST DU DRAN", cy=600, fill=YEL, bg=DARK, w=900, size=100, rot=-3)
        if T >= T_FURY:
            name_plate(img, T, "TYSON FURY", "DU BIST", T_FURY)
        stamp(img, T, T_UNB, T_WM - 0.05, "UNBESIEGT", cy=1290, fill=(255, 255, 255), bg=GRN, w=700, size=130, rot=3)
        stamp(img, T, T_RIAD, T_ERSTER - 0.05, "RIAD, OKTOBER 2023", cy=1290, fill=(255, 255, 255), bg=DARK,
              w=880, size=100, rot=3)
        stamp(img, T, T_WM, T_RIAD - 0.05, "WELTMEISTER", cy=1290, fill=YEL, bg=RED, w=780, size=130, rot=-3)
        stamp(img, T, T_ERSTER + 0.3, T_LACH - 0.05, "SEIN 1. BOXKAMPF", cy=1290, fill=(255, 255, 255), bg=DARK,
              w=840, size=110, rot=3)
        stamp(img, T, T_LACH, T_R3, "ALLE LACHEN", cy=1290, fill=YEL, bg=DARK, w=700, size=130, rot=-3)
    if name == "fight":
        stamp(img, T, T_R3, T_HAKEN, "RUNDE 3", cy=600, fill=(255, 255, 255), bg=RED, w=560, size=130, rot=-4)
        stamp(img, T, T_HAKEN + 0.25, T_BODEN - 0.05, "LINKER HAKEN", cy=600, fill=YEL, bg=RED, w=800, size=120,
              rot=3)
        stamp(img, T, T_BODEN, T_TROTZ, "FURY AM BODEN!", cy=600, fill=(255, 255, 255), bg=RED, w=860, size=130,
              rot=-4)
    if name == "urteil":
        stamp(img, T, T_TROTZ, T_SIEG - 0.05, "UND TROTZDEM…", cy=1050, fill=YEL, bg=DARK, w=760, size=120, rot=-3)
        stamp(img, T, T_GETEILT + 0.4, T_END, "GETEILTE ENTSCHEIDUNG", cy=1300, fill=YEL, bg=RED, w=940, size=100,
              rot=3)
    if name == "end":
        stamp(img, T, T_END, TOTAL + 1, "HAT NGANNOU GEWONNEN?", cy=520, fill=(255, 255, 255), bg=RED, w=960,
              size=100, rot=-4)
        stamp(img, T, T_END + 2.0, TOTAL + 1, "SCHREIB'S IN DIE KOMMENTARE", cy=720, fill=YEL, bg=DARK, w=960,
              size=84, rot=3)
        stamp(img, T, T_END + 3.6, TOTAL + 1, "SCHICK'S DEINEM FREUND", cy=1500, fill=(255, 255, 255), bg=GRN,
              w=900, size=96, rot=-3)


def caption_y(T):
    return 1790 if IT.shot_at(T)[1] == "mug" else 1590


# ------------------------------------------------------------------ Untertitel
RED_WORDS = {"knast", "ausgebrochen", "du.", "cooked.", "francis.", "ngannou!", "like", "folg", "zelle.",
             "gespalten.", "kamerun.", "sandmine.", "boxen.", "knast.", "sieben", "spanien.", "eingesperrt.",
             "paris.", "straße.", "ufc.", "champion.", "falsch.", "warum?", "dran.", "fury.", "unbesiegt.",
             "weltmeister.", "lachen.", "haken", "boden.", "sieg.", "entscheidung.", "gewonnen?", "ngannou."}
FIX = {"Ghanu,": "NGANNOU!", "Ghanu": "Ngannou", "Ghanu.": "Ngannou.", "folgen": "folg", "Hatten": "Hat",
       "Schreibt's": "Schreib's", "schickt": "schick", "Pumptrichter": "Punktrichter", "Linke": "Linker",
       "haken": "Haken", "guckt,": "cooked.", "was,": "was", "du.": "DU!", "Francis.": "FRANCIS…"}


def load_words():
    import json
    raw = json.load(open(os.path.join(IT.C.WORK, "words.json")))
    out = []
    for w in raw:
        s = w["w"]
        if s == "wird" and 8.4 < w["s"] < 8.7:
            continue
        if s == "was" and 8.4 < w["s"] < 8.7:
            s = "von"
        if out and s.startswith("-"):
            out[-1]["w"] += s
            out[-1]["t1"] = w["e"]
            continue
        out.append({"w": s, "t0": w["s"], "t1": w["e"]})
    for o in out:
        o["w"] = FIX.get(o["w"], o["w"])
        o["red"] = o["w"].lower() in RED_WORDS or o["w"] in ("NGANNOU!", "DU!", "FRANCIS…")
    return out


# ------------------------------------------------------------------ Ton
def audio(work):
    sys.path.insert(0, os.path.join(ROOT, "boxer_roulette"))
    import audio as A
    KS = IT.D._load("khsfx", os.path.join(ROOT, "khabib", "sfx.py"), os.path.join(ROOT, "khabib"))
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

    def slam():
        p_, t_ = A.punch(), KS.thud()
        m = max(len(p_), len(t_))
        return np.pad(p_, (0, m - len(p_))) * 0.8 + np.pad(t_, (0, m - len(t_))) * 0.6

    def siren(d):
        x = tt(d)
        f = 700 + 250 * np.sin(2 * np.pi * 0.9 * x)
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.12 * np.minimum(1, x * 4) * np.minimum(1, (d - x) * 2)

    def ding():
        x = tt(1.4)
        return sum(np.sin(2 * np.pi * f * x) * np.exp(-x * 3) * a for f, a in ((1320, 0.4), (1980, 0.25)))

    def bell():
        x = tt(1.6)
        return sum(np.sin(2 * np.pi * f * x) * np.exp(-x * 2.2) * a for f, a in ((880, 0.35), (1760, 0.2)))

    add(siren(T_NAME), 0.0, 1.0)
    add(A.boom(36, 1.6), 0.05, 0.7)
    for t in (T_AUS, T_GEG, T_DU, T_COOK):
        add(slam(), t, 0.6)
    last = None
    t = 0.0
    while t < T_STOP:
        c = int(T2.roulette_pos(t)[0] + 0.5)
        if c != last:
            add(A.tick(), t, 0.55)
            last = c
        t += 1 / 400
    add(ding(), T_NAME, 0.9)
    add(A.boom(40, 1.4), T_NAME, 0.8)
    add(slam(), T_NG, 0.7)
    add(ding(), T_CTA + 0.6, 0.7)
    add(A.stamp_hit(), T_FOLG + 0.8, 0.8)
    add(slam(), T_GESP + 0.3, 0.6)
    for k in range(10):
        add(A.punch(), T_SAND + 0.3 + k * 0.7, 0.18)
    add(slam(), T_GELD, 0.4)
    add(A.boom(34, 1.6), T_ERST + 1.3, 0.6)
    add(slam(), T_ERST + 1.3, 0.6)
    for k in range(7):
        add(A.tick(), T_SIEBEN - 0.6 + k * 0.16, 0.8)
    add(slam(), T_ZWEI + 0.3, 0.8)
    add(slam(), T_STR + 0.4, 0.4)
    add(ding(), T_GYM + 1.5, 0.6)
    t = T_UFC + 0.6
    while t < T_HART + 0.2:
        add(A.punch(), t, 0.35)
        t += 0.6
    add(slam(), T_HART + 0.3, 1.0)
    add(A.boom(44, 1.0), T_HART + 0.3, 0.6)
    add(KS.thud(), T_HART + 0.7, 0.9)
    add(A.boom(40, 1.4), T_CHAMP, 0.6)
    add(slam(), T_FALSCH, 0.8)
    add(slam(), T_WARUM, 0.6)
    for t in (T_UNB, T_WM, T_LACH):
        add(ding(), t, 0.5)
    add(bell(), T_R3 + 0.05, 0.7)
    t = T_R3 + 0.3
    while t < T_HAKEN:
        add(A.punch(), t + 0.07, 0.35)
        t += 0.6
    add(slam(), T_HAKEN + 0.25, 1.0)
    add(A.boom(44, 1.0), T_HAKEN + 0.25, 0.7)
    add(KS.thud(), T_BODEN + 0.3, 1.0)
    add(A.boom(40, 1.4), T_HALLE, 0.7)
    add(KS.heartbeat(3, 80, 0.6), T_TROTZ)
    for t in (T_SIEG, T_KNAPP, T_GETEILT):
        add(A.stamp_hit(), t, 0.8)
    add(slam(), T_END, 0.6)
    mus = A.music(TOTAL)
    xx = np.arange(n) / SR
    g = np.full(n, 0.40)
    g = np.where((xx >= T_KOMMT) & (xx < T_PARIS), 0.26, g)
    g = np.where((xx >= T_TROTZ) & (xx < T_END), 0.2, g)
    g *= np.minimum(1, (TOTAL - xx) / 1.2)
    out = np.tanh((sfx * 0.85 + mus * g) * 0.95) * 0.85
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
IT.overlays = overlays
IT.caption_y = caption_y
IT.load_words = load_words
IT.audio = audio

if __name__ == "__main__":
    IT.main()
