"""UFC-Knast-Roulette Khabib Nurmagomedov – 2D-Version (Parodie), Schwerpunkt: Kampf gegen Conor.

Nutzt Figuren, Zelle, Nadel, Arena und Render-Schleife aus ilia_topuria/compose2d.py.
    python compose2d.py <work> <frames> [--frames t1,t2] [--range a b] [--jobs N]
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
_s = importlib.util.spec_from_file_location("it2d", os.path.join(ROOT, "ilia_topuria", "compose2d.py"))
T2 = importlib.util.module_from_spec(_s)
sys.modules["it2d"] = T2
_s.loader.exec_module(T2)
IT, H, CL = T2.IT, T2.H, T2.CL

W, HH = 1080, 1920
lerp, seg, clamp, ease_out, ease_io = T2.lerp, T2.seg, T2.clamp, T2.ease_out, T2.ease_io
put, camera, shake, finish, impact, confetti = T2.put, T2.camera, T2.shake, T2.finish, T2.impact, T2.confetti
arena, bob, cache, fnt, FEET = T2.arena, T2.bob, T2.cache, T2.fnt, T2.FEET
GUARD, VICTORY, PUNCH_R, PUNCH_L, HOOK_R, GRAB, WAVE = (T2.GUARD, T2.VICTORY, T2.PUNCH_R, T2.PUNCH_L, T2.HOOK_R,
                                                       T2.GRAB, T2.WAVE)
stamp, paste_c, name_plate, chip, counter = IT.stamp, IT.paste_c, IT.name_plate, IT.chip, IT.counter
RED, YEL, GRN, DARK = IT.RED, IT.YEL, IT.GRN, (30, 30, 36)
TOTAL = 93.0

# ------------------------------------------------------------------ Zeitplan (Wortzeiten der Stimme)
T_AUS, T_GEG, T_DU, T_BRU, T_COOK, T_NAME, T_ADLER = 2.70, 4.16, 5.88, 6.80, 8.00, 9.54, 11.88
T_TEASE, T_NIE = 13.72, 16.38
T_DORF, T_BAER, T_CHAMP, T_LIKE = 18.40, 20.52, 23.56, 26.16
T_DRAN, T_CONOR, T_STAR = 30.34, 32.70, 34.82
T_PK, T_WHISKY, T_TROPF, T_STARE = 37.12, 40.02, 41.70, 43.54
T_DATE, T_VEGAS, T_MEIST = 45.26, 47.64, 48.84
T_R1, T_PACKT, T_KAEFIG, T_BODEN1 = 51.90, 53.12, 54.24, 55.98
T_R2, T_HAKEN, T_FALL2, T_SAGT, T_REDEN = 58.00, 59.18, 60.36, 61.56, 62.76
T_R3, T_ZURUECK, T_HALLE = 64.26, 65.30, 66.48
T_R4, T_RUECKEN, T_WUERG, T_TAP, T_EXPL = 68.54, 69.58, 71.28, 72.26, 73.58
T_DANACH, T_POI, T_GAE, T_AUF, T_MUTTER = 75.38, 76.48, 77.66, 78.90, 80.16
T_REC, T_SIEGE, T_NULL, T_END = 81.78, 83.36, 84.68, 86.50
T_STOP = T_NAME - 0.25

# ------------------------------------------------------------------ Figuren (Parodie-Karikaturen)
sp = T2.sp
KHAB_FIGHT = sp(H.KHABIB, hat=None, hair="buzz", outfit="fight", shorts=(24, 24, 28), gloves=(28, 28, 32),
                glove_band=(240, 240, 240))
KHAB_CAS = sp(H.KHABIB, outfit="casual", cloth=(34, 34, 40), pants=(30, 30, 36))
KHAB_KID = dict(skin=H.SKIN["light"], hair="short", hair_col=(44, 32, 26), beard=None, outfit="fight",
                shorts=(30, 60, 160), build=0.85, ears="cauli", eye_col=(80, 60, 40))
CONOR_FIGHT = sp(H.CONOR, outfit="fight", shorts=(30, 130, 70), gloves=(28, 28, 32), glove_band=(30, 130, 70),
                 tattoo=(40, 50, 60))
CONOR_SUIT = sp(H.CONOR, outfit="casual", cloth=(40, 60, 110), pants=(36, 50, 90))
POIRIER = dict(skin=H.SKIN["light"], hair="short", hair_col=(40, 30, 24), beard="short", beard_col=(46, 34, 26),
               outfit="fight", shorts=(250, 250, 250), gloves=(28, 28, 32), glove_band=(200, 30, 40))
GAETHJE = dict(skin=H.SKIN["light"], hair="buzz", hair_col=(70, 50, 36), beard=None, outfit="fight",
               shorts=(200, 30, 40), gloves=(28, 28, 32), glove_band=(200, 30, 40), jaw=1.1, nose="wide")
for k, v in {"khab": KHAB_FIGHT, "khabc": KHAB_CAS, "khkid": KHAB_KID, "conor": CONOR_FIGHT,
             "conors": CONOR_SUIT, "poi": POIRIER, "gae": GAETHJE}.items():
    T2.SPECS[k] = v
    T2.SEEDS[k] = len(T2.SEEDS) + 1

# Roulette: Ziel ist Zelle 2 (KHABIB)
T2.TARGET = 1 + 5 * 6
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
    if T < T_NAME:
        p = 0.5 + 0.5 * math.sin(T * 9)
        img.alpha_composite(Image.new("RGBA", (W, HH), (255, 20, 20, int(40 * p))))
    else:
        # Rotlicht-Blitze beim Namen
        p = 0.5 + 0.5 * math.sin((T - T_NAME) * 14)
        img.alpha_composite(Image.new("RGBA", (W, HH), (255, 30, 20, int(55 * p))))
    T2.title(img)
    T2.needle(img, T)
    z = 1.0 + 0.16 * ease_io(seg(T, T_NAME, T_ADLER))
    dx, dy = shake(T, [T_NAME, 10.12, 10.76], amp=30, dur=0.3)
    return finish(camera(img, z, 540, 1000, dx, dy), T, vig=0.5)


def sc_mug(T):
    k = ease_out(seg(T, T_ADLER, T_ADLER + 0.6), 2)
    glow = 0.85 * ease_out(seg(T, T_ADLER + 0.2, T_ADLER + 0.7), 2)
    img = cache(("mugk", round(glow, 1)), lambda: CL.mugshot(H.KHABIB, T2.FONT(), glow=round(glow, 1), seed=1))
    img = img.copy()
    d = ImageDraw.Draw(img)
    for txt, y, col in (("KHABIB", 1420, (255, 255, 255)), ("NURMAGOMEDOV", 1550, (235, 40, 40))):
        f = fnt(150)
        while d.textlength(txt, font=f) > 1000:
            f = fnt(f.size - 6)
        d.text((540 - d.textlength(txt, font=f) / 2, y), txt, font=f, fill=col, stroke_width=10,
               stroke_fill=(10, 10, 14))
    z = lerp(1.12, 1.0, k) + 0.03 * seg(T, T_ADLER, T_TEASE)
    dx, dy = shake(T, [T_ADLER], amp=24, dur=0.25)
    return finish(camera(img, z, 540, 700, dx, dy), T, vig=0.6)


def sc_tease(T):
    img = arena(T, spots=(540,))
    put(img, "khab", 540, FEET, 820, "angry" if T >= T_NIE else "smirk", GUARD, dy=bob(T))
    return finish(camera(img, lerp(1.0, 1.12, ease_io(seg(T, T_TEASE, T_DORF))), 540, 1100), T)


# ------------------------------------------------------------------ Dagestan / Bär
def mountains_bg():
    def mk():
        im = Image.new("RGBA", (W, HH), (0, 0, 0, 255))
        d = ImageDraw.Draw(im)
        for y in range(1300):
            c = y / 1300
            d.line([(0, y), (W, y)], fill=(int(lerp(70, 200, c)), int(lerp(130, 220, c)), int(lerp(210, 240, c))))
        rng = np.random.default_rng(11)
        layers = [((150, 160, 186), 560, 380), ((110, 124, 150), 760, 300), ((78, 104, 84), 980, 200)]
        for col, base, amp in layers:
            pts = [(0, HH)]
            x = -60
            peaks = []
            while x < W + 120:
                y = base - rng.uniform(0.3, 1.0) * amp
                pts.append((x, y))
                peaks.append((x, y))
                x += rng.uniform(140, 260)
                pts.append((x, base + rng.uniform(-40, 40)))
                x += rng.uniform(100, 200)
            pts.append((W + 200, HH))
            d.polygon(pts, fill=col)
            if base < 900:
                for px, py in peaks:
                    s = (base - py) * 0.32
                    d.polygon([(px, py), (px - s * 0.9, py + s), (px - s * 0.3, py + s * 0.8), (px, py + s * 1.05),
                               (px + s * 0.4, py + s * 0.8), (px + s * 0.9, py + s)], fill=(246, 248, 252))
        # Steinhäuser am Hang
        for i, (hx, hy, hw) in enumerate(((120, 1060, 170), (330, 1010, 140), (820, 1040, 190), (980, 990, 120))):
            d.rectangle([hx, hy, hx + hw, hy + hw * 0.7], fill=(176, 156, 128), outline=(90, 76, 60), width=4)
            d.rectangle([hx - 10, hy - 16, hx + hw + 10, hy], fill=(110, 84, 60), outline=(70, 52, 40), width=3)
            d.rectangle([hx + hw * 0.2, hy + hw * 0.22, hx + hw * 0.42, hy + hw * 0.45], fill=(60, 60, 70))
            d.rectangle([hx + hw * 0.58, hy + hw * 0.3, hx + hw * 0.8, hy + hw * 0.7], fill=(90, 60, 40))
        d.rectangle([0, 1250, W, HH], fill=(96, 150, 70))
        a = np.asarray(im).astype(np.float32)
        a[1250:, :, :3] *= rng.uniform(0.9, 1.06, (HH - 1250, W, 1))
        im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
        d = ImageDraw.Draw(im)
        for _ in range(900):
            x, y = rng.uniform(0, W), rng.uniform(1260, HH)
            d.line([(x, y), (x + rng.uniform(-6, 6), y - rng.uniform(10, 26))], fill=(60, 116, 50), width=3)
        return im
    return cache("mount", mk)


def bear_img(h, arms_up=0.0, mouth=0.0):
    key = ("bear", int(h), round(arms_up, 1), round(mouth, 1))

    def mk():
        S = 2
        u = h * S / 230.0
        Wd = int(170 * u)
        im = Image.new("RGBA", (Wd, int(240 * u)), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        cx = Wd / 2
        fur, dkf, light, OUTC = (124, 78, 44), (92, 56, 30), (176, 128, 86), (30, 22, 18)
        ow = max(2, int(4 * u))

        def ell(x0, y0, x1, y1, col):
            d.ellipse([x0 * u, y0 * u, x1 * u, y1 * u], fill=col, outline=OUTC, width=ow)
        # Beine
        ell(cx / u - 52, 170, cx / u - 8, 232, dkf)
        ell(cx / u + 8, 170, cx / u + 52, 232, dkf)
        # Körper
        ell(cx / u - 66, 82, cx / u + 66, 210, fur)
        d.ellipse([(cx / u - 38) * u, 112 * u, (cx / u + 38) * u, 200 * u], fill=light)
        # Arme
        for sx in (-1, 1):
            ay = lerp(150, 40, arms_up)
            x0 = cx / u + sx * 56
            pts = [(x0 * u, 100 * u), ((x0 + sx * 34) * u, ay * u)]
            d.line(pts, fill=OUTC, width=int(38 * u))
            d.line(pts, fill=fur, width=int(30 * u))
            ell(x0 + sx * 34 - 20, ay - 18, x0 + sx * 34 + 20, ay + 18, dkf)
            for c in (-10, 0, 10):
                d.line([((x0 + sx * 34 + c) * u, (ay - 18) * u), ((x0 + sx * 34 + c * 1.3) * u, (ay - 28) * u)],
                       fill=(240, 236, 220), width=max(2, int(4 * u)))
        # Kopf
        ell(cx / u - 58, 8, cx / u - 26, 40, fur)
        ell(cx / u + 26, 8, cx / u + 58, 40, fur)
        d.ellipse([(cx / u - 50) * u, 16 * u, (cx / u - 34) * u, 32 * u], fill=dkf)
        d.ellipse([(cx / u + 34) * u, 16 * u, (cx / u + 50) * u, 32 * u], fill=dkf)
        ell(cx / u - 52, 14, cx / u + 52, 104, fur)
        ell(cx / u - 26, 56, cx / u + 26, 98, light)
        ell(cx / u - 10, 58, cx / u + 10, 72, (30, 22, 20))
        for sx in (-1, 1):
            ex = cx / u + sx * 22
            ell(ex - 8, 38, ex + 8, 54, (255, 255, 255))
            d.ellipse([(ex - 4) * u, 42 * u, (ex + 4) * u, 52 * u], fill=(20, 16, 14))
            d.line([((ex - 12) * u, (30 + 3 * sx * 0) * u), ((ex + 10) * u, 34 * u)] if sx < 0 else
                   [((ex - 10) * u, 34 * u), ((ex + 12) * u, 30 * u)], fill=OUTC, width=max(2, int(4 * u)))
        mo = 4 + 12 * mouth
        d.ellipse([(cx / u - 12) * u, 78 * u, (cx / u + 12) * u, (78 + mo) * u], fill=(120, 30, 40), outline=OUTC,
                  width=ow)
        return im.resize((Wd // S, int(240 * u) // S), Image.LANCZOS)
    return cache(key, mk)


def put_bear(img, x, foot, h, arms_up=0.0, mouth=0.0, rot=0.0):
    b = bear_img(h, arms_up, mouth)
    sh = Image.new("RGBA", (int(b.width * 1.2), 70), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse([10, 15, sh.width - 10, 55], fill=(0, 0, 0, 110))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)), (int(x - sh.width / 2), int(foot - 40)))
    if rot:
        b = b.rotate(rot, expand=True, resample=Image.BICUBIC)
    img.alpha_composite(b, (int(x - b.width / 2), int(foot - b.height * (232 / 240))))


def sc_dorf(T):
    k = ease_io(seg(T, T_DORF, T_CHAMP))
    img = mountains_bg().copy()
    if T < T_BAER:
        put(img, "khkid", 540, FEET + 120, 560, "happy", VICTORY if int(T * 2) % 2 else GUARD, dy=bob(T, 0, 6))
        z = lerp(1.0, 1.06, seg(T, T_DORF, T_BAER))
    else:
        ph = math.sin((T - T_BAER) * 6)
        held = T >= 22.5
        put_bear(img, 690 + 18 * ph, FEET + 120, 620, arms_up=0.3 if held else 0.8 + 0.2 * ph,
                 mouth=0.2 if held else 0.8, rot=-6 if held else 4 * ph)
        put(img, "khkid", 430 - 14 * ph, FEET + 120, 520, "shout", GRAB)
        if held:
            impact(img, 560, 1150, T, 22.5, 0.2, 260)
        z = lerp(1.08, 1.16, seg(T, T_BAER, T_CHAMP))
    dx, dy = shake(T, [22.5], 20, 0.25)
    return finish(camera(img, z, 540, 1300, dx, dy), T, vig=0.4, warm=0.03)


def sc_champ(T):
    img = arena(T, spots=(540,))
    put(img, "khab", 540, FEET, 840, "happy", VICTORY, dy=bob(T, 0, 5))
    paste_c(img, IT._belt_img(380), 540, 700 + 10 * math.sin(T * 4))
    confetti(img, T, 25.4)
    return finish(camera(img, lerp(1.0, 1.06, seg(T, T_CHAMP, T_DRAN)), 540, 1100), T)


def sc_like(T):
    img = arena(T, spots=(540,))
    put(img, "khab", 540, FEET, 840, "smirk", GUARD, dy=bob(T, 0, 6))
    return finish(camera(img, lerp(1.0, 1.06, seg(T, T_LIKE, T_DRAN)), 540, 1100), T)


def sc_du(T):
    img = arena(T)
    T2.fighters(img, T, "khab", "conor", GUARD, GUARD if T < T_STAR else VICTORY, "angry",
                "smirk" if T >= T_STAR else "neutral")
    return finish(camera(img, lerp(1.0, 1.1, ease_io(seg(T, T_DRAN, T_PK))), 540, 1150), T)


# ------------------------------------------------------------------ Pressekonferenz
def press_bg():
    def mk():
        im = Image.new("RGBA", (W, HH), (14, 18, 34, 255))
        d = ImageDraw.Draw(im)
        f = fnt(70)
        for row, y in enumerate(range(260, 1300, 150)):
            for i, x in enumerate(range(-200 + (row % 2) * 160, W + 200, 320)):
                d.text((x, y), "FIGHT NIGHT", font=f, fill=(30, 38, 66))
        for y in range(1300):
            c = abs(y - 650) / 650
            d.line([(0, y), (W, y)], fill=(0, 0, 0, 0))
        g = Image.new("RGBA", (W, HH), (0, 0, 0, 0))
        ImageDraw.Draw(g).ellipse([140, 300, 940, 1300], fill=(80, 100, 170, 70))
        im.alpha_composite(g.filter(ImageFilter.GaussianBlur(120)))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([170, 120, 910, 230], radius=18, fill=(180, 22, 32))
        f2 = fnt(84)
        t = "PRESSEKONFERENZ"
        d.text((540 - d.textlength(t, font=f2) / 2, 120), t, font=f2, fill=(255, 255, 255))
        return im
    return cache("press", mk)


def table_img():
    def mk():
        im = Image.new("RGBA", (W, 760), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rectangle([0, 40, W, 760], fill=(16, 16, 22))
        d.rectangle([0, 20, W, 60], fill=(60, 60, 72))
        d.rectangle([0, 56, W, 66], fill=(30, 30, 40))
        f = fnt(110)
        t = "PARODIE"
        d.text((540 - d.textlength(t, font=f) / 2, 160), t, font=f, fill=(44, 44, 56))
        for x in (300, 780):
            d.line([(x, 20), (x + 40, -150)], fill=(30, 30, 34), width=10)
            d.ellipse([x + 18, -190, x + 70, -130], fill=(40, 40, 46), outline=(10, 10, 12), width=4)
            d.rectangle([x - 40, 4, x + 40, 24], fill=(30, 30, 34))
        return im
    return cache("table", mk)


def bottle_img():
    def mk():
        im = Image.new("RGBA", (120, 300), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([10, 100, 110, 296], radius=16, fill=(190, 110, 30), outline=(40, 24, 10), width=5)
        d.rectangle([42, 30, 78, 104], fill=(190, 110, 30), outline=(40, 24, 10), width=5)
        d.rectangle([38, 6, 82, 36], fill=(30, 30, 30), outline=(10, 10, 10), width=4)
        d.rectangle([18, 170, 102, 250], fill=(240, 228, 196), outline=(60, 40, 20), width=3)
        d.rectangle([24, 112, 40, 280], fill=(240, 180, 90))
        return im
    return cache("bottle", mk)


TABLE_Y = 1240


def sc_press(T):
    img = press_bg().copy()
    stare = T >= T_STARE
    put(img, "khabc", 300, TABLE_Y + 330, 900, "angry" if T >= T_TROPF else "neutral", {}, shadow=False,
        glow=0.8 * ease_out(seg(T, T_STARE, T_STARE + 0.5), 2))
    put(img, "conors", 780, TABLE_Y + 330, 920, "happy" if T < T_TROPF else ("smirk" if not stare else "shock"),
        WAVE if T < T_WHISKY and int(T * 3) % 2 else {}, shadow=False)
    img.alpha_composite(table_img(), (0, TABLE_Y))
    if T >= T_WHISKY:
        k = ease_out(seg(T, T_WHISKY, T_WHISKY + 0.8), 2)
        bx = lerp(880, 480, k)
        b = bottle_img()
        img.alpha_composite(b, (int(bx - 60), TABLE_Y + 30 - 300))
        if T >= T_TROPF:
            kk = ease_out(seg(T, T_TROPF, T_TROPF + 0.2), 2)
            d = ImageDraw.Draw(img)
            r = 120 * kk
            cy = TABLE_Y - 130
            for a, b2 in (((-1, -1), (1, 1)), ((-1, 1), (1, -1))):
                d.line([(bx + a[0] * r, cy + a[1] * r), (bx + b2[0] * r, cy + b2[1] * r)], fill=(230, 30, 30),
                       width=26)
    if stare:
        k = ease_io(seg(T, T_STARE, T_STARE + 1.0))
        z, cx, cy = lerp(1.0, 1.9, k), lerp(540, 300, k), lerp(1100, 720, k)
    else:
        z, cx, cy = lerp(1.0, 1.05, seg(T, T_PK, T_STARE)), 540, 1100
    return finish(camera(img, z, cx, cy), T, vig=0.5)


# ------------------------------------------------------------------ Las Vegas, Kampf
def sc_vegas(T):
    img = arena(T)
    T2.fighters(img, T, "khab", "conor", GUARD, GUARD, "angry", "smirk", xa=300, xb=780)
    if T >= T_VEGAS - 0.6:
        put(img, "ref", 540, FEET - 40, 700, "neutral", T2.HOLD)
    return finish(camera(img, lerp(1.0, 1.1, ease_io(seg(T, T_DATE, T_R1))), 540, 1150), T)


def neck_bar(img, x, foot, h, col):
    """Arm um den Hals (Würgegriff) über eine stehende Figur legen."""
    y = foot - h * 0.655
    ar = Image.new("RGBA", (int(h * 0.42), int(h * 0.09)), (0, 0, 0, 0))
    d = ImageDraw.Draw(ar)
    d.rounded_rectangle([0, 0, ar.width - 1, ar.height - 1], radius=ar.height // 2, fill=(24, 22, 30))
    d.rounded_rectangle([6, 6, ar.width - 7, ar.height - 7], radius=ar.height // 2 - 6, fill=col)
    img.alpha_composite(ar.rotate(-6, expand=True, resample=Image.BICUBIC), (int(x - ar.width / 2), int(y)))


def sc_fight(T):
    img = arena(T)
    hits = []
    if T < T_R2:
        if T < T_PACKT:
            pa, pb, who = T2.exchange(T, T_R1, 0.85, 2)
            T2.fighters(img, T, "khab", "conor", pa, pb, "angry", "angry")
            z = 1.04
        elif T < T_BODEN1 + 0.3:
            k = ease_io(seg(T, T_PACKT, T_KAEFIG + 0.6))
            T2.fighters(img, T, "khab", "conor", GRAB, GUARD, "shout", "shock", xa=lerp(360, 600, k),
                        xb=lerp(760, 880, k), dya=0)
            hits = [T_PACKT + 0.1, T_KAEFIG + 0.6]
            z = 1.1
        else:
            rk = ease_out(seg(T, T_BODEN1 + 0.3, T_BODEN1 + 0.7), 2)
            put(img, "conor", 820, FEET, 780, "shock", {}, rot=90 * rk)
            put(img, "khab", lerp(600, 560, rk), FEET + 60 * rk, 760, "angry", GRAB, rot=30 * rk)
            hits = [T_BODEN1 + 0.7]
            z = 1.12
    elif T < T_R3:
        t_h = T_HAKEN + 0.25
        if T < t_h:
            pa, pb, who = T2.exchange(T, T_R2, 0.8, 1)
            T2.fighters(img, T, "khab", "conor", pa, pb, "angry", "angry")
            z = 1.05
        elif T < T_FALL2 + 0.3:
            T2.fighters(img, T, "khab", "conor", HOOK_R, {}, "shout", "ko", xb=770)
            impact(img, 700, 840, T, t_h, 0.22, 340)
            hits = [t_h]
            z = 1.12
        else:
            rk = ease_out(seg(T, T_FALL2 + 0.3, T_FALL2 + 0.7), 2)
            put(img, "conor", 800, FEET, 780, "shock", {}, rot=90 * rk)
            put(img, "khab", 560, FEET + 40 * rk, 760, "shout" if T >= T_REDEN else "angry", GRAB, rot=22 * rk)
            hits = [T_FALL2 + 0.7]
            z = lerp(1.1, 1.3, ease_io(seg(T, T_SAGT, T_REDEN + 0.4)))
    elif T < T_R4:
        if T < T_ZURUECK:
            pa, pb, who = T2.exchange(T, T_R3, 0.9, 0)
        else:
            ph = ((T - T_ZURUECK) * 1.5) % 1
            pa, pb, who = (GUARD, PUNCH_L, "b") if ph < 0.4 else (GUARD, GUARD, None)
            if who == "b":
                impact(img, 390, 860, T, T - ph / 1.5, 0.12, 200)
        T2.fighters(img, T, "khab", "conor", pa, pb, "angry", "shout" if who == "b" else "angry",
                    xa=330 - (30 if who == "b" else 0))
        z = 1.05
    else:
        if T < T_RUECKEN:
            pa, pb, who = T2.exchange(T, T_R4, 0.8, 2)
            T2.fighters(img, T, "khab", "conor", pa, pb, "angry", "angry")
            z = 1.05
        elif T < T_EXPL:
            k = ease_out(seg(T, T_RUECKEN, T_RUECKEN + 0.4), 2)
            put(img, "khab", lerp(330, 500, k), FEET - lerp(0, 110, k), 760, "angry", GRAB, shadow=False)
            tap = T >= T_TAP
            arms = (WAVE if int(T * 6) % 2 else GUARD) if tap else GUARD
            put(img, "conor", 560, FEET, 760, "shock" if T >= T_WUERG else "angry", arms)
            if T >= T_RUECKEN + 0.3:
                neck_bar(img, 560, FEET, 760, H.SKIN["light"])
            if tap:
                impact(img, 760, 1100, T, T - ((T - T_TAP) % (1 / 3)), 0.12, 150)
            hits = [T_RUECKEN + 0.4]
            z = lerp(1.05, 1.22, ease_io(seg(T, T_RUECKEN, T_TAP)))
        else:
            put(img, "conor", 800, FEET, 780, "ko", {}, rot=90)
            put(img, "khab", 300, FEET, 800, "shout", VICTORY, dy=bob(T, 0, 10))
            confetti(img, T, T_EXPL, n=240)
            fl = 0.5 + 0.5 * math.sin((T - T_EXPL) * 18)
            img.alpha_composite(Image.new("RGBA", (W, HH), (255, 240, 200, int(40 * fl))))
            hits = [T_EXPL]
            z = 1.0
    dx, dy = shake(T, hits, 34, 0.3)
    return finish(camera(img, z, 540, 1150, dx, dy), T)


def sc_danach(T):
    img = arena(T)
    opp, t0 = ("poi", T_DANACH) if T < T_GAE else ("gae", T_GAE)
    t_win = t0 + 0.55
    if T < t_win:
        pa, pb, who = T2.exchange(T, t0, 0.5, 1)
        T2.fighters(img, T, "khab", opp, pa, pb, "angry", "angry")
    else:
        rk = ease_out(seg(T, t_win, t_win + 0.35), 2)
        put(img, opp, 790, FEET, 780, "ko", {}, rot=90 * rk)
        put(img, "khab", 300, FEET, 800, "happy", VICTORY, dy=bob(T, 0, 5))
    dx, dy = shake(T, [t_win], 26, 0.25)
    return finish(camera(img, 1.04, 540, 1150, dx, dy), T)


def gloves_img():
    def mk():
        im = Image.new("RGBA", (420, 200), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        for x in (20, 220):
            d.rounded_rectangle([x, 30, x + 180, 170], radius=60, fill=(28, 28, 32), outline=(8, 8, 10), width=6)
            d.rounded_rectangle([x + 20, 50, x + 90, 90], radius=20, fill=(70, 70, 80))
            d.rectangle([x + 120, 40, x + 160, 160], fill=(240, 240, 240), outline=(8, 8, 10), width=4)
        return im
    return cache("gloves", mk)


def sc_auf(T):
    img = arena(T, spots=(540,))
    dim = Image.new("RGBA", (W, HH), (0, 0, 20, 110))
    img.alpha_composite(dim)
    T2.lights(img, (540,), a=90)
    put(img, "khab", 540, FEET - 40, 840, "neutral", T2.HOLD)
    k = ease_out(seg(T, T_AUF + 0.4, T_AUF + 1.2), 2)
    if k > 0:
        g = gloves_img()
        img.alpha_composite(g, (540 - 210, int(lerp(1100, FEET - 120, k))))
    return finish(camera(img, lerp(1.0, 1.12, ease_io(seg(T, T_AUF, T_REC))), 540, 1200), T, vig=0.7)


def sc_rec(T):
    img = arena(T, spots=(540,))
    put(img, "khab", 540, FEET, 860, "happy", VICTORY, dy=bob(T, 0, 5))
    paste_c(img, IT._belt_img(300), 210, 1250 + 8 * math.sin(T * 3))
    paste_c(img, IT._belt_img(300), 870, 1250 + 8 * math.sin(T * 3 + 1))
    confetti(img, T, T_NULL, n=220)
    return finish(camera(img, lerp(1.0, 1.08, seg(T, T_REC, T_END)), 540, 1100), T)


def sc_end(T):
    img = arena(T, spots=(540,))
    put(img, "khab", 540, FEET, 860, "smirk", GUARD, dy=bob(T, 0, 6),
        glow=0.8 * ease_out(seg(T, T_END, T_END + 0.6), 2))
    return finish(camera(img, lerp(1.0, 1.06, seg(T, T_END, TOTAL)), 540, 1100), T)


# ------------------------------------------------------------------ Texteinblendungen
SHOTS = [(0.0, "knast"), (T_ADLER, "mug"), (T_TEASE, "tease"), (T_DORF, "dorf"), (T_CHAMP, "champ"),
         (T_LIKE, "like"), (T_DRAN, "du"), (T_PK, "press"), (T_DATE, "vegas"), (T_R1, "fight"),
         (T_DANACH, "danach"), (T_AUF, "auf"), (T_REC, "rec"), (T_END, "end")]
SCENES = {"knast": sc_knast, "mug": sc_mug, "tease": sc_tease, "dorf": sc_dorf, "champ": sc_champ,
          "like": sc_like, "du": sc_du, "press": sc_press, "vegas": sc_vegas, "fight": sc_fight,
          "danach": sc_danach, "auf": sc_auf, "rec": sc_rec, "end": sc_end}
CHIPS = {"dorf": ("DAGESTAN", "BERGDORF"), "champ": ("UFC-CHAMPION", "2018"), "vegas": ("LAS VEGAS", "6.10.2018"),
         "fight": ("UFC 229", "DU = CONOR")}


def overlays(img, T):
    name = IT.shot_at(T)[1]
    t0 = IT.shot_at(T)[0]
    if name in CHIPS:
        chip(img, T, t0 + 0.15, *CHIPS[name])
    if name == "knast":
        stamp(img, T, T_AUS, T_GEG - 0.05, "AUSGEBROCHEN", cy=1290, fill=(255, 255, 255), bg=RED, w=860, size=130,
              rot=-4)
        stamp(img, T, T_GEG, T_DU - 0.05, "SEIN NÄCHSTER GEGNER:", cy=1290, fill=YEL, bg=DARK, w=920, size=96,
              rot=3)
        stamp(img, T, T_DU, T_COOK - 0.05, "DU", cy=1290, fill=(255, 255, 255), bg=RED, w=420, size=220, rot=-5)
        stamp(img, T, T_COOK, T_NAME - 0.05, "MAXIMAL COOKED", cy=1290, fill=YEL, bg=RED, w=900, size=110, rot=-4)
        if T >= T_NAME:
            name_plate(img, T, "KHABIB" if T < 10.12 else "KHABIB NURMAGOMEDOV", "AUSGEBROCHEN:", T_NAME, y=1100,
                       big=150)
    if name == "mug":
        stamp(img, T, T_ADLER + 0.2, T_TEASE, "DER ADLER", cy=250, fill=YEL, bg=DARK, w=700, size=130, rot=-3)
    if name == "tease":
        stamp(img, T, T_TEASE + 0.1, T_NIE - 0.1, "BLEIB BIS ZUM ENDE", cy=560, fill=YEL, bg=DARK, w=860, size=104,
              rot=-3)
        stamp(img, T, T_NIE, T_DORF, "NIE BESIEGT", cy=560, fill=(255, 255, 255), bg=RED, w=760, size=130, rot=3)
    if name == "dorf":
        stamp(img, T, T_BAER + 0.5, T_CHAMP, "MIT 9 JAHREN", cy=620, fill=(255, 255, 255), bg=RED, w=680, size=120,
              rot=-4)
        stamp(img, T, 22.5, T_CHAMP, "GEGEN EINEN BÄREN", cy=820, fill=YEL, bg=DARK, w=880, size=96, rot=3)
    if name == "champ":
        stamp(img, T, 25.6, T_LIKE, "CHAMPION", cy=1290, fill=YEL, bg=RED, w=700, size=140, rot=-4)
    if name == "like":
        k = ease_out(seg(T, 29.0, 29.3), 2.5)
        if k > 0:
            s = int(380 * k * (1 + 0.08 * math.sin(T * 9)))
            paste_c(img, IT.DM.heart_img(max(8, s)), 540, 640)
            stamp(img, T, 29.1, T_DRAN, "LIKE DA LASSEN", cy=900, fill=(255, 255, 255), bg=RED, w=760, size=110,
                  rot=-3)
        else:
            stamp(img, T, 27.5, 29.0, "UNAUFHALTBAR?", cy=600, fill=YEL, bg=DARK, w=800, size=110, rot=-3)
    if name == "du":
        stamp(img, T, T_DRAN, T_CONOR - 0.05, "JETZT BIST DU DRAN", cy=600, fill=YEL, bg=DARK, w=900, size=100,
              rot=-3)
        if T >= T_CONOR:
            name_plate(img, T, "CONOR McGREGOR", "DU BIST", T_CONOR)
        stamp(img, T, T_STAR, T_PK, "DER GRÖSSTE STAR", cy=1290, fill=(255, 255, 255), bg=RED, w=880, size=110,
              rot=3)
    if name == "press":
        stamp(img, T, 38.2, T_WHISKY - 0.05, "ER MACHT SICH LUSTIG", cy=560, fill=YEL, bg=DARK, w=920, size=90,
              rot=-3)
        stamp(img, T, T_WHISKY, T_TROPF - 0.05, "WHISKEY?", cy=560, fill=(255, 255, 255), bg=(150, 90, 20), w=640,
              size=130, rot=3)
        stamp(img, T, T_TROPF, T_STARE - 0.05, "KEINEN TROPFEN", cy=560, fill=(255, 255, 255), bg=RED, w=860,
              size=120, rot=-4)
        stamp(img, T, T_STARE + 0.4, T_DATE, "DIESER BLICK", cy=1500, fill=YEL, bg=DARK, w=760, size=120, rot=3)
    if name == "vegas":
        stamp(img, T, T_MEIST, T_R1, "MEISTVERKAUFTER", cy=540, fill=YEL, bg=RED, w=880, size=110, rot=-3)
        stamp(img, T, T_MEIST + 0.6, T_R1, "UFC-KAMPF ALLER ZEITEN", cy=890, fill=(255, 255, 255), bg=DARK, w=940,
              size=84, rot=3)
    if name == "fight":
        for t, txt, rot in ((T_R1, "RUNDE 1", -4), (T_R2, "RUNDE 2", 4), (T_R3, "RUNDE 3", -4), (T_R4, "RUNDE 4", 4)):
            stamp(img, T, t, t + 1.0, txt, cy=600, fill=(255, 255, 255), bg=RED, w=560, size=130, rot=rot)
        stamp(img, T, T_KAEFIG, T_BODEN1 - 0.05, "GEGEN DEN KÄFIG", cy=600, fill=YEL, bg=DARK, w=860, size=100,
              rot=-3)
        stamp(img, T, T_BODEN1 + 0.3, T_R2, "TAKEDOWN", cy=600, fill=(255, 255, 255), bg=RED, w=700, size=130, rot=3)
        stamp(img, T, T_HAKEN, T_SAGT - 0.05, "RECHTER HAKEN", cy=600, fill=YEL, bg=RED, w=800, size=120, rot=-4)
        stamp(img, T, T_REDEN - 0.1, T_R3, "„JETZT REDEN WIR“", cy=600, fill=(255, 255, 255), bg=DARK, w=900,
              size=100, rot=3)
        stamp(img, T, T_ZURUECK, T_R4, "CONOR KÄMPFT ZURÜCK", cy=600, fill=YEL, bg=DARK, w=920, size=90, rot=-3)
        stamp(img, T, T_WUERG, T_TAP - 0.05, "WÜRGEGRIFF", cy=600, fill=(255, 255, 255), bg=RED, w=760, size=130,
              rot=-4)
        stamp(img, T, T_TAP, T_EXPL - 0.05, "TAP!", cy=600, fill=YEL, bg=RED, w=480, size=200, rot=5)
        stamp(img, T, T_EXPL, T_DANACH, "SIEG", cy=600, fill=YEL, bg=RED, w=520, size=200, rot=-5)
    if name == "danach":
        stamp(img, T, T_POI, T_GAE - 0.05, "POIRIER BESIEGT", cy=600, fill=(255, 255, 255), bg=GRN, w=900, size=110,
              rot=-3)
        stamp(img, T, T_GAE, T_AUF, "GAETHJE BESIEGT", cy=600, fill=(255, 255, 255), bg=GRN, w=900, size=110, rot=3)
    if name == "auf":
        stamp(img, T, T_AUF + 0.3, T_MUTTER - 0.05, "ER HÖRT AUF", cy=560, fill=(255, 255, 255), bg=DARK, w=760,
              size=120, rot=-3)
        stamp(img, T, T_MUTTER, T_REC, "FÜR SEINE MUTTER", cy=560, fill=YEL, bg=RED, w=860, size=110, rot=3)
    if name == "rec":
        counter(img, T, T_REC, T_REC + 0.9, 0, 29, 540, 420, size=190, fmt="{:.0f}", col=YEL, label="KÄMPFE")
        if T >= T_SIEGE:
            counter(img, T, T_SIEGE, T_SIEGE + 0.7, 0, 29, 250, 640, size=150, fmt="{:.0f}", col=(90, 230, 110),
                    label="SIEGE")
        if T >= T_NULL:
            counter(img, T, T_NULL, T_NULL + 0.1, 0, 0, 830, 640, size=150, fmt="{:.0f}", col=(255, 80, 70),
                    label="NIEDERLAGEN")
    if name == "end":
        stamp(img, T, T_END, TOTAL + 1, "SPEICHERN", cy=560, fill=(255, 255, 255), bg=GRN, w=620, size=120, rot=-4)
        stamp(img, T, 88.12, TOTAL + 1, "AN DEINEN FREUND SCHICKEN", cy=760, fill=YEL, bg=DARK, w=940, size=84,
              rot=3)


def caption_y(T):
    return 1790 if IT.shot_at(T)[1] == "mug" else 1590


# ------------------------------------------------------------------ Untertitel
RED_WORDS = {"knast", "ausgebrochen", "du.", "maximal", "cooked.", "khabib", "nurmagomedov,", "adler", "dagestan.",
             "nie", "besiegt.", "bären.", "champion.", "like", "dran.", "conor", "mcgregor,", "star", "whisky",
             "tropfen.", "vegas.", "runde", "käfig.", "boden.", "haken.", "reden", "wir.", "zurück.", "rücken.",
             "würgegriff.", "ab.", "explodiert.", "poirier", "gaethje.", "mutter.", "null", "niederlagen.",
             "speicher", "freund,"}
FIX = {"guckt.": "cooked.", "Habib": "Khabib", "Connor": "Conor", "Gagey.": "Gaethje.", "Noma-Gomedov,":
       "Nurmagomedov,"}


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
    # Roulette-Ticks: jedes Mal, wenn eine Zelle an der Nadel vorbeiläuft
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
    add(slam(), 10.12, 0.6)
    add(slam(), 10.76, 0.6)
    add(slam(), T_ADLER, 0.5)
    add(slam(), T_NIE, 0.5)
    add(KS.growl(), T_BAER + 1.0, 0.8)
    add(slam(), 22.5, 0.6)
    for t in (25.6, T_STAR, T_TROPF, T_MEIST):
        add(ding(), t, 0.6)
    add(A.whoosh(0.5), T_WHISKY, 0.6)
    add(A.boom(38, 1.6), T_STARE, 0.7)
    add(KS.heartbeat(4, 70, 0.6), T_STARE + 0.3)
    for t0 in (T_R1, T_R2, T_R3, T_R4):
        add(bell(), t0 + 0.05, 0.7)
    for t0, t1 in ((T_R1 + 0.3, T_PACKT), (T_R2 + 0.3, T_HAKEN), (T_R3 + 0.3, T_R4 - 0.3), (T_R4 + 0.3, T_RUECKEN),
                   (T_DANACH + 0.1, T_DANACH + 0.55), (T_GAE + 0.1, T_GAE + 0.55)):
        t = t0
        while t < t1:
            add(A.punch(), t + 0.07, 0.35)
            t += 0.75
    for t in (T_PACKT + 0.1, T_KAEFIG + 0.6, T_BODEN1 + 0.7, T_FALL2 + 0.7, T_RUECKEN + 0.4):
        add(KS.thud(), t, 0.9)
    add(slam(), T_HAKEN + 0.25, 1.0)
    add(A.boom(44, 1.0), T_HAKEN + 0.25, 0.5)
    for i in range(3):
        add(A.punch(), T_TAP + i / 3, 0.5)
    add(A.crowd(4.0, 1.0), T_EXPL, 0.9)
    add(A.boom(40, 1.4), T_EXPL, 0.7)
    for t in (T_DANACH + 0.55, T_GAE + 0.55):
        add(slam(), t, 0.7)
    for t in (T_REC, T_SIEGE, T_NULL):
        add(ding(), t, 0.6)
    add(slam(), T_END, 0.5)
    mus = A.music(TOTAL)
    xx = np.arange(n) / SR
    g = np.full(n, 0.40)
    g = np.where((xx >= T_STARE) & (xx < T_DATE), 0.18, g)
    g = np.where((xx >= T_AUF) & (xx < T_REC), 0.2, g)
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
