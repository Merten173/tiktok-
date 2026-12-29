"""UFC-Knast-Roulette Charles Oliveira – 2D-Version (Parodie). Du-Sicht: Michael Chandler, Mai 2021.

Insassen in Alltagskleidung (insassen.py), CTA direkt nach dem Hook.
Nutzt Figuren, Zelle, Nadel, Arena und Render-Schleife aus ilia_topuria/compose2d.py (über khabib_knast).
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
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, HERE)
_s = importlib.util.spec_from_file_location("kk2d", os.path.join(ROOT, "khabib_knast", "compose2d.py"))
KK = importlib.util.module_from_spec(_s)
sys.modules["kk2d"] = KK
_s.loader.exec_module(KK)
import insassen as INS  # noqa: E402

T2, IT, H, CL = KK.T2, KK.IT, KK.H, KK.CL
W, HH = 1080, 1920
lerp, seg, clamp, ease_out, ease_io = T2.lerp, T2.seg, T2.clamp, T2.ease_out, T2.ease_io
put, camera, shake, finish, impact, confetti = T2.put, T2.camera, T2.shake, T2.finish, T2.impact, T2.confetti
arena, bob, cache, fnt, FEET = T2.arena, T2.bob, T2.cache, T2.fnt, T2.FEET
GUARD, VICTORY, PUNCH_R, PUNCH_L, HOOK_R, GRAB, WAVE, HOLD = (T2.GUARD, T2.VICTORY, T2.PUNCH_R, T2.PUNCH_L,
                                                             T2.HOOK_R, T2.GRAB, T2.WAVE, T2.HOLD)
stamp, paste_c, name_plate, chip, counter = IT.stamp, IT.paste_c, IT.name_plate, IT.chip, IT.counter
RED, YEL, GRN, DARK = IT.RED, IT.YEL, IT.GRN, (30, 30, 36)
TOTAL = 90.6

# ------------------------------------------------------------------ Zeitplan (Wortzeiten)
T_AUS, T_GEG, T_DU, T_BRU, T_COOK, T_NAME, T_BRONX = 2.50, 3.90, 5.42, 6.40, 7.54, 9.14, 10.98
T_CTA, T_FOLG, T_SONST, T_TEASE, T_REKORD = 12.26, 13.66, 14.48, 16.56, 19.10
T_FAVELA, T_KRANK, T_AERZTE, T_NIE = 21.86, 24.16, 26.50, 28.88
T_MATTE, T_JJ = 29.32, 32.30
T_UFC, T_GEW, T_VERL, T_AB, T_WEITER = 35.78, 36.46, 37.80, 38.76, 40.24
T_WUERG, T_HEBEL, T_AUFG = 42.00, 42.98, 43.72
T_HEUTE, T_GESCH = 45.64, 49.24
T_DRAN, T_CHAND, T_KRAFT = 50.20, 52.32, 54.44
T_MAI, T_HOU, T_TITEL = 55.52, 57.82, 58.80
T_R1, T_TRIFF, T_WACKEL, T_WARS = 60.56, 61.54, 62.66, 63.42
T_R2, T_ZURUECK, T_HAKEN, T_FALL, T_REF = 65.44, 66.40, 67.88, 68.62, 69.38
T_WM, T_JUNGE = 71.28, 76.06
T_DANACH, T_POI, T_GAE, T_END = 79.44, 80.54, 82.00, 83.16
T_STOP = T_NAME - 0.25

# ------------------------------------------------------------------ Figuren
sp = T2.sp
OLI = INS.OLIVEIRA
OLI_FIGHT = sp(OLI, outfit="fight", hat=None, chain=None, shorts=(30, 30, 34), gloves=(28, 28, 32),
               glove_band=(240, 196, 50))
OLI_KID = dict(skin=OLI["skin"], hair="short", hair_col=(22, 18, 14), beard=None, outfit="tee", cloth=(240, 200, 40),
               pants=(40, 80, 150), shoes=(240, 240, 240), build=0.82, eye_col=(60, 42, 28), eye_size=1.1)
OLI_KIDFIGHT = sp(OLI_KID, outfit="fight", shorts=(30, 70, 160))
CHANDLER = dict(skin=H.SKIN["light"], hair="short", hair_col=(110, 78, 50), beard="short", beard_col=(120, 84, 56),
                outfit="fight", shorts=(240, 240, 240), gloves=(28, 28, 32), glove_band=(200, 30, 40), build=1.1,
                eye_col=(70, 110, 150), jaw=1.1, face_w=1.02, brow_th=3.1)
DOC = dict(skin=H.SKIN["pale"], hair="short", hair_col=(150, 146, 140), beard=None, outfit="shirt",
           cloth=(246, 246, 248), pants=(70, 80, 100), shoes=(40, 40, 44))
OPP1 = dict(skin=H.SKIN["light"], hair="buzz", hair_col=(60, 44, 30), beard=None, outfit="fight",
            shorts=(30, 80, 170), gloves=(28, 28, 32), glove_band=(30, 80, 170))
OPP2 = dict(skin=H.SKIN["olive"], hair="short", hair_col=(30, 24, 20), beard="short", beard_col=(30, 24, 20),
            outfit="fight", shorts=(200, 30, 40), gloves=(28, 28, 32), glove_band=(200, 30, 40))
for k, v in {"oli": OLI_FIGHT, "olic": OLI, "olkid": OLI_KID, "olkidf": OLI_KIDFIGHT, "chand": CHANDLER,
             "doc": DOC, "opp1": OPP1, "opp2": OPP2}.items():
    T2.SPECS[k] = v
    T2.SEEDS[k] = len(T2.SEEDS) + 1

# Roulette: Insassen aus insassen.py, Ziel Zelle 5 (OLIVEIRA)
T2.CELL_NAMES = INS.LINEUP
T2._BG.pop("cells", None)
T2.TARGET = 4 + 5 * 6
T2.T_STOP = T_STOP
TARGET = T2.TARGET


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
    z = 1.0 + 0.16 * ease_io(seg(T, T_NAME, T_BRONX))
    dx, dy = shake(T, [T_NAME, 9.54], amp=30, dur=0.3)
    return finish(camera(img, z, 540, 1000, dx, dy), T, vig=0.5)


def sc_mug(T):
    k = ease_out(seg(T, T_BRONX, T_BRONX + 0.5), 2)
    glow = 0.85 * ease_out(seg(T, T_BRONX + 0.1, T_BRONX + 0.5), 2)
    img = cache(("mugo", round(glow, 1)), lambda: CL.mugshot(OLI, T2.FONT(), glow=round(glow, 1), seed=4)).copy()
    d = ImageDraw.Draw(img)
    for txt, y, col in (("CHARLES", 1420, (255, 255, 255)), ("OLIVEIRA", 1550, (235, 40, 40))):
        f = fnt(150)
        d.text((540 - d.textlength(txt, font=f) / 2, y), txt, font=f, fill=col, stroke_width=10,
               stroke_fill=(10, 10, 14))
    z = lerp(1.12, 1.0, k)
    dx, dy = shake(T, [T_BRONX], amp=24, dur=0.25)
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
    t = "GEFOLGT ✓" if False else ("GEFOLGT" if pressed else "+ FOLGEN")
    f = fnt(100)
    d.text((280 - d.textlength(t, font=f) / 2, 14), t, font=f, fill=(255, 255, 255))
    s = lerp(1.4, 1.0, k) * (0.92 if t0 + 0.8 <= T < t0 + 0.95 else 1.0)
    im = im.resize((int(560 * s), int(170 * s)))
    paste_c(img, im, 540, cy, k)


def sc_cta(T):
    img = arena(T, spots=(540,))
    put(img, "olic", 540, FEET, 860, "smirk" if T < T_SONST else "angry", VICTORY if T < T_FOLG else GUARD,
        dy=bob(T, 0, 6))
    return finish(camera(img, lerp(1.0, 1.06, seg(T, T_CTA, T_TEASE)), 540, 1100), T)


def sc_tease(T):
    img = arena(T, spots=(540,))
    put(img, "oli", 540, FEET, 840, "angry" if T >= T_REKORD else "smirk", GUARD, dy=bob(T))
    return finish(camera(img, lerp(1.0, 1.12, ease_io(seg(T, T_TEASE, T_FAVELA))), 540, 1100), T)


# ------------------------------------------------------------------ Favela / Matte
def favela_bg():
    def mk():
        im = Image.new("RGBA", (W, HH), (0, 0, 0, 255))
        d = ImageDraw.Draw(im)
        for y in range(1100):
            c = y / 1100
            d.line([(0, y), (W, y)], fill=(int(lerp(80, 255, c)), int(lerp(150, 190, c)), int(lerp(230, 150, c))))
        d.polygon([(0, 700), (300, 520), (620, 600), (900, 480), (W, 560), (W, 1300), (0, 1300)], fill=(70, 120, 70))
        rng = np.random.default_rng(21)
        cols = [(230, 120, 90), (240, 200, 90), (120, 170, 220), (200, 90, 110), (150, 200, 140), (240, 240, 230),
                (230, 160, 60), (170, 130, 200)]
        for row in range(9):
            y = 560 + row * 80
            x = -40 + rng.uniform(0, 60)
            while x < W:
                w = rng.uniform(90, 160)
                h = rng.uniform(80, 130)
                c = cols[int(rng.integers(0, len(cols)))]
                d.rectangle([x, y - h, x + w, y + 10], fill=c, outline=(60, 50, 50), width=4)
                for wx in range(int(x + 14), int(x + w - 30), 46):
                    d.rectangle([wx, y - h + 22, wx + 26, y - h + 52], fill=(50, 60, 80))
                d.line([(x - 4, y - h), (x + w + 4, y - h)], fill=(90, 80, 76), width=8)
                x += w + rng.uniform(2, 18)
        for i in range(6):
            x0 = rng.uniform(0, W)
            d.line([(x0, 500), (x0 + 300, 640)], fill=(30, 30, 30), width=3)
        d.rectangle([0, 1300, W, HH], fill=(176, 160, 140))
        a = np.asarray(im).astype(np.float32)
        a[1300:, :, :3] *= rng.uniform(0.9, 1.05, (HH - 1300, W, 1))
        return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    return cache("favela", mk)


def sc_favela(T):
    img = favela_bg().copy()
    if T < T_KRANK:
        put(img, "olkid", 540, FEET + 100, 560, "happy", WAVE if int(T * 2.5) % 2 else {}, dy=bob(T, 0, 6))
        z = lerp(1.0, 1.05, seg(T, T_FAVELA, T_KRANK))
    else:
        dim = Image.new("RGBA", (W, HH), (20, 20, 50, int(110 * ease_out(seg(T, T_KRANK, T_KRANK + 0.5)))))
        img.alpha_composite(dim)
        put(img, "olkid", 420, FEET + 100, 540, "neutral" if T < T_AERZTE else "shock", {})
        if T >= T_AERZTE - 0.2:
            k = ease_out(seg(T, T_AERZTE - 0.2, T_AERZTE + 0.2), 2)
            put(img, "doc", lerp(1200, 720, k), FEET + 100, 820, "neutral", T2.HOLD)
            if k > 0.9:
                d = ImageDraw.Draw(img)
                cxp, cyp = 940, 1000
                d.rounded_rectangle([cxp - 50, cyp - 50, cxp + 50, cyp + 50], radius=14, fill=(255, 255, 255),
                                    outline=(30, 30, 36), width=6)
                d.rectangle([cxp - 12, cyp - 34, cxp + 12, cyp + 34], fill=(220, 30, 40))
                d.rectangle([cxp - 34, cyp - 12, cxp + 34, cyp + 12], fill=(220, 30, 40))
        z = lerp(1.05, 1.14, seg(T, T_KRANK, T_MATTE))
    return finish(camera(img, z, 540, 1250), T, vig=0.45, warm=0.03)


def matte_bg():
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
            t = "JIU-JITSU"
            d.text(((x0 + x1) / 2 - d.textlength(t, font=f) / 2, y0 - 4), t, font=f, fill=(30, 60, 170))
        return im
    return cache("matte", mk)


def sc_matte(T):
    img = matte_bg().copy()
    ph = math.sin((T - T_MATTE) * 5)
    if T < T_JJ:
        put(img, "olkidf", 540, FEET + 60, 680, "angry", GUARD, dy=bob(T, 0, 6))
    else:
        put(img, "olkidf", 420 + 20 * ph, FEET + 60, 680, "shout", GRAB)
        put(img, "kid2", 700 + 20 * ph, FEET + 60, 660, "shock", GRAB)
    z = lerp(1.0, 1.1, ease_io(seg(T, T_MATTE, T_UFC)))
    dx, dy = shake(T, [T_JJ + 0.6, T_JJ + 1.6], 14, 0.2)
    return finish(camera(img, z, 540, 1300, dx, dy), T, vig=0.45)


# ------------------------------------------------------------------ UFC-Laufbahn
def sc_ufc(T):
    img = arena(T)
    if T < T_VERL:
        put(img, "opp1", 790, FEET, 780, "ko", {}, rot=90 * ease_out(seg(T, T_GEW, T_GEW + 0.4), 2))
        put(img, "oli", 300, FEET, 800, "happy" if T > T_GEW else "angry", VICTORY if T > T_GEW else GUARD,
            dy=bob(T))
    else:
        put(img, "opp2", 750, FEET, 800, "happy", VICTORY, dy=bob(T, 1))
        put(img, "oli", 330, FEET, 780, "neutral" if T < T_WEITER else "angry", {} if T < T_WEITER else GUARD)
        if T < T_WEITER:
            img.alpha_composite(Image.new("RGBA", (W, HH), (10, 10, 40, 90)))
    dx, dy = shake(T, [T_GEW + 0.3, T_VERL], 22, 0.25)
    return finish(camera(img, 1.04, 540, 1150, dx, dy), T)


def sc_sub(T):
    img = arena(T)
    opp = ["opp1", "opp2", "opp1"][min(2, int((T - T_WUERG) / 0.9))]
    k = ease_out(seg(T, T_WUERG, T_WUERG + 0.3), 2)
    put(img, "oli", 500, FEET - 110, 760, "angry", GRAB, shadow=False)
    put(img, opp, 560, FEET, 760, "shock", WAVE if int(T * 6) % 2 else GUARD)
    KK.neck_bar(img, 560, FEET, 760, OLI["skin"])
    impact(img, 760, 1100, T, T - ((T - T_WUERG) % 0.33), 0.12, 150)
    dx, dy = shake(T, [T_WUERG, T_HEBEL, T_AUFG], 26, 0.25)
    return finish(camera(img, 1.12, 540, 1150, dx, dy), T)


def sc_rekord(T):
    img = arena(T, spots=(540,))
    put(img, "oli", 540, FEET, 860, "happy", VICTORY, dy=bob(T, 0, 5))
    confetti(img, T, T_GESCH)
    return finish(camera(img, lerp(1.0, 1.08, seg(T, T_HEUTE, T_DRAN)), 540, 1100), T)


def sc_du(T):
    img = arena(T)
    T2.fighters(img, T, "oli", "chand", GUARD, GUARD if T < T_KRAFT else VICTORY, "angry",
                "shout" if T >= T_KRAFT else "neutral")
    return finish(camera(img, lerp(1.0, 1.1, ease_io(seg(T, T_DRAN, T_MAI))), 540, 1150), T)


def sc_houston(T):
    img = arena(T)
    T2.fighters(img, T, "oli", "chand", GUARD, GUARD, "angry", "angry", xa=300, xb=780)
    if T >= T_TITEL - 0.3:
        paste_c(img, IT._belt_img(360), 540, 760 + 10 * math.sin(T * 4))
    put(img, "ref", 540, FEET - 40, 700, "neutral", HOLD)
    return finish(camera(img, lerp(1.0, 1.1, ease_io(seg(T, T_MAI, T_R1))), 540, 1150), T)


def sc_fight(T):
    img = arena(T)
    hits = []
    z = 1.05
    if T < T_R2:
        if T < T_TRIFF:
            pa, pb, who = T2.exchange(T, T_R1, 0.8, 1)
            T2.fighters(img, T, "oli", "chand", pa, pb, "angry", "angry")
        else:
            th = T_TRIFF + 0.15
            wob = math.sin((T - th) * 9) * 10 * clamp(1 - (T - th) / 3, 0, 1) if T > th else 0
            put(img, "chand", 740, FEET, 780, "shout", PUNCH_L if T < th + 0.5 else GUARD, dy=bob(T, 1.7))
            put(img, "oli", 330 - 20 * (T > th), FEET, 780, "shock" if T > th else "angry", GUARD, rot=-wob)
            impact(img, 400, 860, T, th, 0.2, 320)
            hits = [th]
            z = lerp(1.08, 1.18, seg(T, T_WACKEL, T_R2))
    elif T < T_WM:
        t_h = T_HAKEN + 0.15
        if T < T_ZURUECK:
            pa, pb, who = T2.exchange(T, T_R2, 0.8, 2)
            T2.fighters(img, T, "oli", "chand", pa, pb, "angry", "angry")
        elif T < t_h:
            T2.fighters(img, T, "oli", "chand", PUNCH_R if int(T * 3) % 2 else GUARD, GUARD, "shout", "shock")
        elif T < T_FALL + 0.2:
            T2.fighters(img, T, "oli", "chand", HOOK_R, {}, "shout", "ko", xb=770)
            impact(img, 700, 840, T, t_h, 0.22, 340)
            hits = [t_h]
            z = 1.12
        else:
            rk = ease_out(seg(T, T_FALL + 0.2, T_FALL + 0.6), 2)
            put(img, "chand", 800, FEET, 780, "ko", {}, rot=90 * rk)
            put(img, "oli", lerp(330, 240, rk), FEET, 780, "shout", PUNCH_R if int(T * 5) % 2 else GUARD)
            if T >= T_REF:
                kr = ease_out(seg(T, T_REF, T_REF + 0.3), 2)
                put(img, "ref", lerp(1200, 560, kr), FEET - 40, 700, "shout", WAVE)
            hits = [T_FALL + 0.6, T_REF + 0.3]
            z = 1.08
    dx, dy = shake(T, hits, 34, 0.3)
    return finish(camera(img, z, 540, 1150, dx, dy), T)


def sc_wm(T):
    img = arena(T, spots=(540,))
    if T < T_JUNGE:
        put(img, "oli", 540, FEET, 860, "happy", VICTORY, dy=bob(T, 0, 5))
        paste_c(img, IT._belt_img(380), 540, 700 + 10 * math.sin(T * 4))
        confetti(img, T, T_WM + 1.4, n=220)
        z = lerp(1.0, 1.06, seg(T, T_WM, T_JUNGE))
    else:
        put(img, "oli", 700, FEET, 860, "happy", VICTORY, dy=bob(T, 0, 5))
        paste_c(img, IT._belt_img(320), 700, 720 + 10 * math.sin(T * 4))
        k = ease_out(seg(T, T_JUNGE, T_JUNGE + 0.5), 2)
        put(img, "olkid", lerp(-200, 300, k), FEET + 20, 520, "happy", WAVE)
        z = 1.0
    return finish(camera(img, z, 540, 1100), T)


def sc_danach(T):
    img = arena(T)
    opp, t0 = ("opp1", T_DANACH) if T < T_GAE else ("opp2", T_GAE)
    if T < t0 + 0.4:
        pa, pb, who = T2.exchange(T, t0, 0.5, 1)
        T2.fighters(img, T, "oli", opp, pa, pb, "angry", "angry")
    else:
        put(img, "oli", 500, FEET - 110, 760, "angry", GRAB, shadow=False)
        put(img, opp, 560, FEET, 760, "shock", WAVE if int(T * 6) % 2 else GUARD)
        KK.neck_bar(img, 560, FEET, 760, OLI["skin"])
    dx, dy = shake(T, [t0 + 0.4], 26, 0.25)
    return finish(camera(img, 1.08, 540, 1150, dx, dy), T)


def sc_end(T):
    img = arena(T, spots=(540,))
    put(img, "olic", 540, FEET, 860, "smirk", GUARD, dy=bob(T, 0, 6),
        glow=0.8 * ease_out(seg(T, T_END, T_END + 0.6), 2))
    return finish(camera(img, lerp(1.0, 1.06, seg(T, T_END, TOTAL)), 540, 1100), T)


# ------------------------------------------------------------------ Texteinblendungen
SHOTS = [(0.0, "knast"), (T_BRONX, "mug"), (T_CTA, "cta"), (T_TEASE, "tease"), (T_FAVELA, "favela"),
         (T_MATTE, "matte"), (T_UFC, "ufc"), (T_WUERG, "sub"), (T_HEUTE, "rekord"), (T_DRAN, "du"),
         (T_MAI, "houston"), (T_R1, "fight"), (T_WM, "wm"), (T_DANACH, "danach"), (T_END, "end")]
SCENES = {"knast": sc_knast, "mug": sc_mug, "cta": sc_cta, "tease": sc_tease, "favela": sc_favela,
          "matte": sc_matte, "ufc": sc_ufc, "sub": sc_sub, "rekord": sc_rekord, "du": sc_du, "houston": sc_houston,
          "fight": sc_fight, "wm": sc_wm, "danach": sc_danach, "end": sc_end}
CHIPS = {"favela": ("BRASILIEN", "ARMENVIERTEL"), "matte": ("MIT 12", "JIU-JITSU"), "houston": ("HOUSTON", "MAI 2021"),
         "fight": ("TITELKAMPF", "DU = CHANDLER")}


def overlays(img, T):
    name, t0 = IT.shot_at(T)[1], IT.shot_at(T)[0]
    if name in CHIPS:
        chip(img, T, t0 + 0.15, *CHIPS[name])
    if name == "knast":
        stamp(img, T, T_AUS, T_GEG - 0.05, "AUSGEBROCHEN", cy=1290, fill=(255, 255, 255), bg=RED, w=860, size=130,
              rot=-4)
        stamp(img, T, T_GEG, T_DU - 0.05, "SEIN NÄCHSTER GEGNER:", cy=1290, fill=YEL, bg=DARK, w=920, size=96,
              rot=3)
        stamp(img, T, T_DU, T_COOK - 0.05, "DU", cy=1290, fill=(255, 255, 255), bg=RED, w=420, size=220, rot=-5)
        stamp(img, T, T_COOK, T_NAME - 0.05, "KOMPLETT COOKED", cy=1290, fill=YEL, bg=RED, w=900, size=110, rot=-4)
        if T >= T_NAME:
            name_plate(img, T, "CHARLES OLIVEIRA", "AUSGEBROCHEN:", T_NAME, y=1100, big=150)
    if name == "mug":
        stamp(img, T, T_BRONX, T_CTA, "DO BRONX", cy=250, fill=YEL, bg=DARK, w=700, size=130, rot=-3)
    if name == "cta":
        k = ease_out(seg(T, T_CTA + 0.6, T_CTA + 0.9), 2.5)
        if k > 0:
            s = int(360 * k * (1 + 0.08 * math.sin(T * 9)))
            paste_c(img, IT.DM.heart_img(max(8, s)), 540, 330)
        stamp(img, T, T_CTA, T_FOLG - 0.05, "LIKE DA LASSEN", cy=600, fill=(255, 255, 255), bg=RED, w=760, size=110,
              rot=-3)
        if T >= T_FOLG:
            follow_btn(img, T, T_FOLG, 600)
        stamp(img, T, T_SONST + 0.3, T_TEASE, "SONST BIST DU DER NÄCHSTE", cy=1290, fill=YEL, bg=DARK, w=940, size=80,
              rot=3)
    if name == "tease":
        stamp(img, T, T_TEASE + 0.1, T_REKORD - 0.1, "BLEIB BIS ZUM ENDE", cy=560, fill=YEL, bg=DARK, w=860,
              size=104, rot=-3)
        stamp(img, T, T_REKORD, T_FAVELA, "EWIGER REKORD", cy=560, fill=(255, 255, 255), bg=RED, w=800, size=120,
              rot=3)
    if name == "favela":
        stamp(img, T, T_KRANK + 0.6, T_AERZTE - 0.05, "SCHWER KRANK", cy=560, fill=(255, 255, 255), bg=RED, w=720,
              size=120, rot=-4)
        stamp(img, T, T_AERZTE + 0.5, T_MATTE, "„SPORT? VIELLEICHT NIE.“", cy=560, fill=YEL, bg=DARK, w=920, size=86,
              rot=3)
    if name == "matte":
        stamp(img, T, T_JJ + 0.3, T_UFC, "JIU-JITSU", cy=620, fill=YEL, bg=DARK, w=620, size=140, rot=-4)
    if name == "ufc":
        stamp(img, T, T_GEW, T_VERL - 0.05, "SIEG", cy=600, fill=(255, 255, 255), bg=GRN, w=480, size=150, rot=-4)
        stamp(img, T, T_VERL, T_AB - 0.05, "NIEDERLAGE", cy=600, fill=(255, 255, 255), bg=RED, w=720, size=130,
              rot=3)
        stamp(img, T, T_AB, T_WEITER - 0.05, "ABGESCHRIEBEN", cy=600, fill=YEL, bg=DARK, w=860, size=120, rot=-3)
        stamp(img, T, T_WEITER + 0.3, T_WUERG, "ER MACHT WEITER", cy=600, fill=(255, 255, 255), bg=RED, w=860,
              size=110, rot=3)
    if name == "sub":
        stamp(img, T, T_WUERG, T_HEBEL - 0.05, "WÜRGEGRIFF", cy=600, fill=(255, 255, 255), bg=RED, w=760, size=130,
              rot=-4)
        stamp(img, T, T_HEBEL, T_AUFG - 0.05, "HEBEL", cy=600, fill=YEL, bg=DARK, w=560, size=150, rot=3)
        stamp(img, T, T_AUFG, T_HEUTE, "AUFGABE!", cy=600, fill=YEL, bg=RED, w=640, size=150, rot=-5)
    if name == "rekord":
        stamp(img, T, T_HEUTE + 0.6, T_DRAN, "REKORD", cy=480, fill=YEL, bg=RED, w=640, size=150, rot=-4)
        stamp(img, T, 46.5, T_DRAN, "MEISTE AUFGABESIEGE", cy=680, fill=(255, 255, 255), bg=DARK, w=920, size=90,
              rot=3)
        stamp(img, T, T_GESCH, T_DRAN, "DER UFC-GESCHICHTE", cy=1290, fill=YEL, bg=DARK, w=900, size=90, rot=-3)
    if name == "du":
        stamp(img, T, T_DRAN, T_CHAND - 0.05, "JETZT BIST DU DRAN", cy=600, fill=YEL, bg=DARK, w=900, size=100,
              rot=-3)
        if T >= T_CHAND:
            name_plate(img, T, "MICHAEL CHANDLER", "DU BIST", T_CHAND)
        stamp(img, T, T_KRAFT, T_MAI, "KRAFTPAKET", cy=1290, fill=(255, 255, 255), bg=RED, w=760, size=120, rot=3)
    if name == "houston":
        stamp(img, T, T_TITEL, T_R1, "ES GEHT UM DEN TITEL", cy=1290, fill=YEL, bg=RED, w=920, size=96, rot=-3)
    if name == "fight":
        stamp(img, T, T_R1, T_R1 + 1.0, "RUNDE 1", cy=600, fill=(255, 255, 255), bg=RED, w=560, size=130, rot=-4)
        stamp(img, T, T_WACKEL, T_WARS - 0.05, "ER WACKELT", cy=600, fill=YEL, bg=DARK, w=720, size=120, rot=3)
        stamp(img, T, T_WARS, T_R2, "DAS WAR'S?", cy=600, fill=(255, 255, 255), bg=RED, w=680, size=130, rot=-4)
        stamp(img, T, T_R2, T_R2 + 0.9, "RUNDE 2", cy=600, fill=(255, 255, 255), bg=RED, w=560, size=130, rot=4)
        stamp(img, T, T_ZURUECK, T_HAKEN - 0.05, "COMEBACK", cy=600, fill=YEL, bg=DARK, w=680, size=130, rot=-3)
        stamp(img, T, T_HAKEN, T_REF - 0.05, "LINKER HAKEN", cy=600, fill=YEL, bg=RED, w=800, size=120, rot=-4)
        stamp(img, T, T_REF, T_WM, "VORBEI!", cy=600, fill=(255, 255, 255), bg=RED, w=600, size=150, rot=4)
    if name == "wm":
        stamp(img, T, 74.6, T_JUNGE, "WELTMEISTER", cy=1290, fill=YEL, bg=RED, w=820, size=130, rot=-3)
        stamp(img, T, T_JUNGE + 0.3, T_DANACH, "DER JUNGE VON DAMALS", cy=560, fill=(255, 255, 255), bg=DARK,
              w=920, size=90, rot=3)
    if name == "danach":
        stamp(img, T, T_POI, T_GAE - 0.05, "POIRIER BESIEGT", cy=600, fill=(255, 255, 255), bg=GRN, w=900, size=110,
              rot=-3)
        stamp(img, T, T_GAE, T_END, "GAETHJE BESIEGT", cy=600, fill=(255, 255, 255), bg=GRN, w=900, size=110, rot=3)
    if name == "end":
        stamp(img, T, T_END, TOTAL + 1, "SPEICHERN", cy=560, fill=(255, 255, 255), bg=GRN, w=620, size=120, rot=-4)
        stamp(img, T, 85.1, TOTAL + 1, "AN DEINEN FREUND SCHICKEN", cy=760, fill=YEL, bg=DARK, w=940, size=84,
              rot=3)


def caption_y(T):
    return 1790 if IT.shot_at(T)[1] == "mug" else 1590


# ------------------------------------------------------------------ Untertitel
RED_WORDS = {"knast", "ausgebrochen!", "du!", "komplett", "cooked!", "charles", "oliveira!", "bronx!", "like",
             "folg", "zelle.", "rekord,", "brasilien.", "krank.", "nie.", "matte.", "jiu-jitsu", "verliert.",
             "ab,", "würgegriff,", "hebel,", "aufgabe,", "aufgabesiege", "dran!", "chandler,", "kraftpaket!",
             "houston.", "titel.", "hart,", "wackelt.", "zurück.", "haken,", "fällst.", "dazwischen!",
             "weltmeister.", "poirier", "gaethje.", "speicher", "freund,", "oliveira."}
FIX = {"guckt!": "cooked!", "Du": "Du", "Jujitsu": "Jiu-Jitsu", "wirkt": "würgt", "Gagey.": "Gaethje.",
       "1,": "1.", "2,": "2."}
FIX_T = {10.98: "Do", 76.78: "dem"}


def load_words():
    import json
    raw = json.load(open(os.path.join(IT.C.WORK, "words.json")))
    out = []
    for w in raw:
        s = w["w"]
        if out and s.startswith("-"):
            out[-1]["w"] += s
            out[-1]["t1"] = w["e"]
            continue
        s = FIX_T.get(round(w["s"], 2), s)
        out.append({"w": s, "t0": w["s"], "t1": w["e"]})
    for o in out:
        o["w"] = FIX.get(o["w"], o["w"])
        o["red"] = o["w"].lower() in RED_WORDS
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
    add(slam(), 9.54, 0.6)
    add(slam(), T_BRONX, 0.6)
    add(ding(), T_CTA + 0.6, 0.7)
    add(A.stamp_hit(), T_FOLG + 0.8, 0.8)
    add(slam(), T_REKORD, 0.5)
    add(A.boom(34, 1.6), T_KRANK, 0.4)
    add(slam(), T_JJ + 0.6, 0.5)
    add(slam(), T_JJ + 1.6, 0.5)
    for t in (T_GEW + 0.3, T_VERL, T_AB):
        add(slam(), t, 0.6)
    for t in (T_WUERG, T_HEBEL, T_AUFG):
        add(slam(), t, 0.8)
    for t in (T_HEUTE + 0.6, T_KRAFT, T_TITEL):
        add(ding(), t, 0.6)
    for t0 in (T_R1, T_R2):
        add(bell(), t0 + 0.05, 0.7)
    for t0, t1 in ((T_R1 + 0.3, T_TRIFF), (T_R2 + 0.3, T_HAKEN), (T_DANACH + 0.1, T_DANACH + 0.4),
                   (T_GAE + 0.1, T_GAE + 0.4)):
        t = t0
        while t < t1:
            add(A.punch(), t + 0.07, 0.35)
            t += 0.6
    add(slam(), T_TRIFF + 0.15, 1.0)
    add(A.boom(44, 1.0), T_TRIFF + 0.15, 0.5)
    add(KS.heartbeat(4, 80, 0.6), T_WACKEL)
    add(slam(), T_HAKEN + 0.15, 1.0)
    add(A.boom(44, 1.0), T_HAKEN + 0.15, 0.6)
    add(KS.thud(), T_FALL + 0.6, 1.0)
    add(A.boom(40, 1.4), T_WM, 0.6)
    for t in (T_POI, T_GAE + 0.4):
        add(slam(), t, 0.6)
    add(slam(), T_END, 0.5)
    mus = A.music(TOTAL)
    xx = np.arange(n) / SR
    g = np.full(n, 0.40)
    g = np.where((xx >= T_KRANK) & (xx < T_MATTE), 0.2, g)
    g = np.where((xx >= T_WACKEL) & (xx < T_R2), 0.2, g)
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
