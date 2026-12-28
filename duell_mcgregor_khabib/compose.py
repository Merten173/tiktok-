"""Conor McGregor vs. Khabib Nurmagomedov – 5 Challenges, das Rad entscheidet (Parodie, Look „Papiertheater-3D“).

  python compose.py <work> <frames> [--frames t1,t2] [--range a b] [--jobs N]
  python compose.py <work> --audio

Gleiche Arena, Anzeigetafel und Rad wie duell_mcgregor_pimblett/ (wird als Bibliothek geladen).
Runden: Berglauf, Dosenwerfen, Traktorreifen, Pressekonferenz, Armdrücken. Khabib gewinnt 3:2.
"""
import importlib.util
import json
import math
import os
import sys
import wave
from multiprocessing import Pool

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m
    spec.loader.exec_module(m)
    return m


DM = _load("duellpaddy", os.path.join(ROOT, "duell_mcgregor_pimblett", "compose.py"))
D, E, TP, DC, BG, C, P = DM.D, DM.E, DM.TP, DM.DC, DM.BG, DM.C, DM.P
from engine import W, H, clamp, lerp, seg, ease_out, ease_io, Cam  # noqa: E402

OUT, YEL, GRN = P.OUT, DM.YEL, DM.GRN
KRED = (150, 30, 40)          # Khabib (Dagestan-Rot, dunkler)
FPS = 30
TOTAL = 92.4
font = C.font
actor, prop, new_scene, static = D.actor, D.prop, D.new_scene, D.static
LT_WARM = D.LT_WARM
tx, floor_quad, fit_font = DC.tx, DC.floor_quad, DM.fit_font
paste_c, stamp, counter = DM.paste_c, DM.stamp, DM.counter

CONOR = DM.CONOR
KHABIB = P.spec(skin=(214, 168, 130), hair="buzz", hair_col=(28, 22, 18), hat="papakha", beard="full",
                beard_col=(34, 26, 20), top="bare", bottom="fightshorts", bottom_col=(20, 20, 24), shoes=None,
                height=1.78, build=1.12, mouth="flat", brows="normal", name="khduell")
PUB = [P.spec(skin=P.SKIN[sk], hair=hs, hair_col=hc, top="shirt", top_col=tc, sleeve="long", bottom="pants",
              bottom_col=(40, 40, 50), height=1.7, build=0.95, mouth="smile", brows="raised", name=f"pub{i}")
       for i, (sk, hs, hc, tc) in enumerate((("light", "short", (90, 60, 40), (60, 90, 160)),
                                            ("tan", "long", (50, 30, 20), (200, 80, 90)),
                                            ("brown", "buzz", (24, 18, 14), (80, 150, 90)),
                                            ("pale", "sides", (150, 120, 90), (220, 200, 120))))]
XC, XK, ZF, ZW = DM.XC, DM.XP, DM.ZF, DM.ZW
KB = DM.KB

# ------------------------------------------------------------------ Zeitplan
T_RIV, T_CH5, T_NUR = 3.30, 5.66, 7.22
WHEELS = [(8.90, 13.40, 0), (26.50, 28.40, 1), (37.60, 39.20, 2), (54.60, 56.30, 3), (70.10, 71.90, 4)]
SEGS = [("BERGLAUF", "run"), ("DOSENWERFEN", "cans"), ("REIFEN", "tire"), ("PRESSE", "press"),
        ("ARMDRÜCKEN", "arm")]
SCORE = [(0.0, 0, 0), (25.34, 0, 1), (36.82, 1, 1), (48.42, 1, 2), (66.82, 2, 2), (82.06, 2, 3)]
T_RUN, T_STOP, T_KWEIT, T_DAG = 16.90, 19.78, 20.52, 24.36
T_KTHROW, T_KSIEBEN, T_CTHROW, T_ZEHN = 31.82, 32.50, 34.34, 35.56
T_CTIRE, T_KTIRE, T_KISSEN, T_15 = 42.44, 44.26, 46.08, 46.90
T_CTA, T_LIKE, T_COMM, T_R4 = 49.60, 51.22, 53.46, 54.60
T_MIC, T_LACHT, T_KSAGT, T_OKAY = 59.56, 60.76, 64.10, 65.90
T_ALLES, T_ROT, T_RUHIG, T_RUCK, T_TISCH, T_REV, T_STANDORT, T_WER = \
    67.98, 74.24, 75.76, 79.60, 80.62, 83.82, 86.24, 87.92

DM.WHEELS, DM.SEGS, DM.SCORE = WHEELS, SEGS, SCORE
DM.T_FREEZE = 999.0


def score_at(T):
    c, k = 0, 0
    for t0, a, b in SCORE:
        if T >= t0:
            c, k = a, b
    return c, k


def round_at(T):
    if T < WHEELS[0][1] + 0.2:
        return -1
    if T_CTA <= T < T_R4:
        return 5
    r = 0
    for t0, t1, s in WHEELS:
        if T >= t1 + 0.2:
            r = s
    return r


def scoreboard(img, T):
    c, k = score_at(T)
    last = max(t0 for t0, *_ in SCORE if T >= t0)
    bump = math.exp(-(T - last) * 5) if last > 0 else 0.0
    im = Image.new("RGBA", (W, 260), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([40, 40, W - 40, 230], radius=36, fill=(18, 18, 24, 235), outline=YEL, width=8)
    d.rounded_rectangle([60, 60, 400, 210], radius=26, fill=GRN)
    d.rounded_rectangle([W - 400, 60, W - 60, 210], radius=26, fill=KRED)
    f = font("anton", 92)
    for s, cx in (("CONOR", 230), ("KHABIB", W - 230)):
        ff = fit_font(d, s, 92, 300)
        d.text((cx - d.textlength(s, font=ff) / 2, 72), s, font=ff, fill=(255, 255, 255), stroke_width=4,
               stroke_fill=OUT)
    sc = f"{c} : {k}"
    f2 = font("anton", int(130 * (1 + 0.35 * bump)))
    d.text((W / 2 - d.textlength(sc, font=f2) / 2, 135 - f2.size * 0.62), sc, font=f2, fill=YEL, stroke_width=5,
           stroke_fill=OUT)
    k_ = ease_out(seg(T, 0.0, 0.35), 2)
    img.alpha_composite(im, (0, int(-260 * (1 - k_))))


# ------------------------------------------------------------------ Texturen
def hill_tex():
    def mk():
        w, h = 2600, 1300
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.polygon([(0, h), (900, 200), (1300, 420), (1800, 80), (w, h)], fill=(60, 80, 70, 255), outline=OUT)
        d.polygon([(1640, 260), (1800, 80), (1960, 260), (1880, 230), (1800, 280), (1720, 230)],
                  fill=(240, 240, 245, 255))
        d.polygon([(780, 340), (900, 200), (1020, 340), (940, 320), (900, 360), (860, 320)], fill=(240, 240, 245, 255))
        d.line([(300, h), (1200, 500), (1500, 560), (1800, 90)], fill=(200, 180, 120, 255), width=26)
        return tx(im)
    return static("hill", mk)


def cans_tex(down):
    """Dosenpyramide 10 Dosen, 'down' Stück schon gefallen."""
    def mk():
        w, h = 560, 520
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rectangle([0, 440, w, 520], fill=(120, 80, 50), outline=OUT, width=6)
        k = 0
        for row, n in enumerate((4, 3, 2, 1)):
            for i in range(n):
                x = 70 + i * 120 + row * 60
                y = 440 - (row + 1) * 105
                if k >= 10 - down:
                    k += 1
                    continue
                d.rounded_rectangle([x, y, x + 100, y + 100], radius=10, fill=(200, 40, 50), outline=OUT, width=5)
                d.rectangle([x, y + 38, x + 100, y + 60], fill=(240, 240, 240))
                k += 1
        return tx(im)
    return static(("cans", down), mk)


def tire_tex(up):
    def mk():
        if up:
            im = Image.new("RGBA", (460, 460), (0, 0, 0, 0))
            d = ImageDraw.Draw(im)
            d.ellipse([10, 10, 450, 450], fill=(74, 74, 82), outline=OUT, width=8)
            for a in range(0, 360, 20):
                r1, r2 = 215, 190
                ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
                d.line([(230 + ca * r2, 230 + sa * r2), (230 + ca * r1, 230 + sa * r1)], fill=(120, 120, 128), width=14)
            d.ellipse([130, 130, 330, 330], fill=(0, 0, 0, 0), outline=OUT, width=8)
        else:
            im = Image.new("RGBA", (520, 220), (0, 0, 0, 0))
            d = ImageDraw.Draw(im)
            d.ellipse([10, 10, 510, 210], fill=(74, 74, 82), outline=OUT, width=8)
            d.ellipse([150, 70, 370, 150], fill=(16, 16, 18), outline=OUT, width=6)
        return tx(im)
    return static(("tire", up), mk)


def podium_tex():
    def mk():
        im = Image.new("RGBA", (420, 760), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.line([(210, 20), (210, 250)], fill=(60, 60, 70), width=12)
        d.rounded_rectangle([180, 0, 240, 70], radius=24, fill=(40, 40, 46), outline=OUT, width=5)
        d.polygon([(40, 250), (380, 250), (350, 760), (70, 760)], fill=(30, 30, 40), outline=OUT)
        d.line([(40, 250), (380, 250), (350, 760), (70, 760), (40, 250)], fill=OUT, width=8)
        f = font("anton", 72)
        d.text((210 - d.textlength("PRESSE", font=f) / 2, 380), "PRESSE", font=f, fill=YEL)
        return tx(im)
    return static("podium", mk)


def table_tex():
    def mk():
        im = Image.new("RGBA", (700, 560), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rectangle([20, 40, 680, 130], fill=(150, 100, 60), outline=OUT, width=8)
        for x in (80, 580):
            d.rectangle([x, 130, x + 40, 560], fill=(110, 70, 40), outline=OUT, width=6)
        d.ellipse([90, 50, 150, 100], fill=(200, 40, 50), outline=OUT, width=4)
        d.ellipse([550, 50, 610, 100], fill=(200, 40, 50), outline=OUT, width=4)
        return tx(im)
    return static("table", mk)


def pin_img():
    def mk():
        im = Image.new("RGBA", (300, 400), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.pieslice([20, 20, 280, 280], 180, 360, fill=(220, 40, 50), outline=OUT, width=10)
        d.polygon([(22, 150), (278, 150), (150, 390)], fill=(220, 40, 50), outline=OUT)
        d.line([(22, 150), (150, 390), (278, 150)], fill=OUT, width=10)
        d.ellipse([20, 20, 280, 280], fill=(220, 40, 50), outline=OUT, width=10)
        d.ellipse([95, 95, 205, 205], fill=(255, 255, 255), outline=OUT, width=8)
        return im
    return static("pin", mk)


def laugh_meter(img, T):
    k = clamp((T - T_MIC) / (63.2 - T_MIC), 0, 1) if T >= T_MIC else 0.0
    im = Image.new("RGBA", (700, 170), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([10, 60, 690, 150], radius=40, fill=(20, 20, 26), outline=OUT, width=8)
    d.rounded_rectangle([22, 72, 22 + 656 * k, 138], radius=30, fill=GRN if k < 1 else YEL)
    f = font("anton", 54)
    d.text((20, 0), "LACH-O-METER", font=f, fill=(255, 255, 255), stroke_width=4, stroke_fill=OUT)
    paste_c(img, im, 540, 470)


# ------------------------------------------------------------------ Kamera
def cam_at(T):
    sway = math.sin(T * 0.6) * 0.02
    r = round_at(T)
    if T < 1.3:
        k = ease_out(seg(T, 0.0, 1.2), 2)
        return Cam.orbit((0, -1050, ZF), lerp(700, 1350, k), lerp(0.25, 0.0, k) + sway, lerp(0.0, 0.05, k), 1100)
    if r == -1:
        return Cam.orbit((0, -1050, ZF), 1350 + 300 * seg(T, T_NUR, 12.0), sway, 0.05, 1100)
    if r == 0:
        k = ease_io(seg(T, T_STOP - 0.3, T_STOP + 0.2))
        k2 = ease_io(seg(T, T_KWEIT - 0.2, T_KWEIT + 0.4))
        return Cam.orbit((lerp(0, XC, k) * (1 - k2) + XK * 0.6 * k2, -900, ZF), lerp(1900, 1200, k) + 400 * k2,
                         sway, 0.06, 1100)
    if r == 1:
        k = ease_io(seg(T, T_CTHROW - 0.4, T_CTHROW))
        return Cam.orbit((lerp(200, -200, k), -950, ZF + 200), 1500, lerp(-0.2, 0.2, k) + sway, 0.06, 1100)
    if r == 2:
        k = ease_io(seg(T, T_KTIRE - 0.4, T_KTIRE))
        return Cam.orbit((lerp(XC * 0.6, XK * 0.6, k), -900, ZF), 1450, lerp(0.15, -0.15, k) + sway, 0.08, 1100)
    if r == 5:
        return Cam.orbit((0, -900, ZF), 1700 - 120 * seg(T, T_CTA, T_R4), sway, 0.06, 1100)
    if r == 3:
        k = ease_io(seg(T, T_KSAGT - 0.4, T_KSAGT))
        k2 = ease_io(seg(T, T_OKAY - 0.2, T_OKAY + 0.1))
        return Cam.orbit((lerp(-120, XK * 0.7, k), -1050, ZF), lerp(1500, 1350, k) - 120 * k2, lerp(0.0, -0.15, k) + sway,
                         0.05, 1100)
    k = ease_io(seg(T, 72.4, T_ROT))
    k2 = ease_io(seg(T, T_RUHIG - 0.3, T_RUHIG))
    k3 = ease_io(seg(T, T_RUCK - 0.2, T_RUCK + 0.2))
    k4 = ease_io(seg(T, T_REV - 0.3, T_REV + 0.3))
    x = lerp(lerp(lerp(0, -250, k), 250, k2), 0, k3)
    dist = lerp(lerp(1500, 1050, k), 1400, k3)
    return Cam.orbit((x, -850, ZF), dist + 200 * k4, lerp(0, 0.2, k) * (1 - k2) + sway, 0.1, 1100)


def talk(T, a, b):
    return a <= T < b and (T * 6) % 1 < 0.5


# ------------------------------------------------------------------ Szene
def scene(T):
    r = round_at(T)
    cam = cam_at(T)
    sc = new_scene(cam, (cam.to_cam((0, -800, ZF))[2], 6.0, 7.0))
    sc.planes.append(lambda b: E.plane(b, cam, DM.arena_wall(), (-2400, -2000, ZW), (1, 0, 0), (0, 1, 0),
                                       dof=sc.dof))
    floor_quad(sc, cam, DM.arena_floor(), -5000, 5000, -300, ZW)
    cpos, kpos = [XC, 0.0, ZF], [XK, 0.0, ZF]
    crot = krot = 0.0
    cp = dict(mouth="smile", brows="normal", gaze=(1, 0))
    kp = dict(mouth="flat", brows="normal", gaze=(-1, 0))
    extra = []
    if r == -1:
        cp.update(ra=(40, -110), la=(40, -110), mouth="teeth" if T > T_RIV else "smile", brows="angry")
        kp.update(ra=(15, -15), la=(15, -15), mouth="flat")
    elif r == 0:
        prop(sc, hill_tex(), (1300, 1300), (0, 0, ZW - 300), scale=1.4, yaw=0.0, follow=0.0)
        crun = T_RUN <= T < T_STOP
        krun = T >= T_RUN
        cp.update(walk=(T * 3.2) % 1 if crun else 0.0, mouth="open" if T >= T_STOP else "teeth",
                  brows="sad" if T >= T_STOP else "angry", la=(60, -100) if crun else (40, -20),
                  ra=(60, -100) if crun else (40, -20), gaze=(0.3, 0.3) if T >= T_STOP else (1, 0))
        kp.update(walk=(T * 2.4) % 1 if krun else 0.0, la=(50, -90) if krun else (15, -15),
                  ra=(50, -90) if krun else (15, -15), mouth="flat")
        cpos[1] = -18 * abs(math.sin(T * 10)) if crun else 0.0
        kpos[1] = -14 * abs(math.sin(T * 7.5)) if krun else 0.0
        cpos[2] += 500 * clamp((T - T_RUN) / (T_STOP - T_RUN), 0, 1)
        kpos[2] += 900 * clamp((T - T_RUN) / (T_DAG + 0.6 - T_RUN), 0, 1)
        kpos[0] -= 150 * clamp((T - T_RUN) / (T_DAG + 0.6 - T_RUN), 0, 1)
        if T >= T_STOP:
            cpos[1] = 30 * math.sin(T * 6)     # schnauft
    elif r == 1:
        kd = int(7 * clamp((T - T_KTHROW) / (T_KSIEBEN + 0.3 - T_KTHROW), 0, 1)) if T >= T_KTHROW else 0
        cd = int(10 * clamp((T - T_CTHROW) / (T_ZEHN - T_CTHROW), 0, 1)) if T >= T_CTHROW else 0
        down = cd if T >= T_CTHROW - 0.6 else kd
        prop(sc, cans_tex(down), (280, 520), (0, -560, ZF + 500), scale=1.5, yaw=0.0, follow=0.0, shadow=0.3, sw=600)
        prop(sc, tx(_stand()), (200, 600), (0, 0, ZF + 500), scale=0.95,
             yaw=0.0, follow=0.0)
        kth = T_KTHROW <= T < T_KSIEBEN + 0.4 and ((T - T_KTHROW) * 6) % 1 < 0.5
        cth = T_CTHROW <= T < T_ZEHN + 0.2 and ((T - T_CTHROW) * 8) % 1 < 0.5
        kp.update(ra=(150, -20) if kth else (60, -100), mouth="flat", gaze=(-0.2, -0.3))
        cp.update(la=(150, -20) if cth else (60, -100), mouth="grin" if T > T_ZEHN else "teeth", gaze=(0.2, -0.3))
        for t0, t1, who in ((T_KTHROW, T_KSIEBEN + 0.4, "k"), (T_CTHROW, T_ZEHN + 0.2, "c")):
            if t0 <= T < t1:
                ph = ((T - t0) * (6 if who == "k" else 8)) % 1
                x0 = XK if who == "k" else XC
                bx = lerp(x0, (ph - 0.5) * 300, ph)
                by = -1500 - 600 * math.sin(ph * math.pi)
                bz = lerp(ZF, ZF + 500, ph)
                prop(sc, KB.ball_tex((240, 240, 240)), (60, 60), (bx, by, bz), scale=1.4, zbias=-10)
    elif r == 2:
        cn = int(2 * clamp((T - T_CTIRE) / 1.2, 0, 1)) if T >= T_CTIRE else 0
        kn = int(15 * clamp((T - T_KTIRE) / (T_15 + 0.3 - T_KTIRE), 0, 1)) if T >= T_KTIRE else 0
        for x, n, who in ((XC, cn, "c"), (XK, kn, "k")):
            up = (n % 2 == 1)
            prop(sc, tire_tex(up), (230 if up else 260, 460 if up else 200), (x, 0, ZF - 300), scale=0.95, yaw=0.0,
                 follow=0.0, shadow=0.4, sw=700)
        cw = T_CTIRE <= T < T_CTIRE + 1.4
        kw = T_KTIRE <= T < T_15 + 0.4
        cp.update(ra=(170, -10) if cw and (T * 2) % 1 < 0.5 else (90, -60), la=(170, -10) if cw and (T * 2) % 1 < 0.5
                  else (90, -60), mouth="teeth" if cw else ("open" if T > T_CTIRE + 1.4 else "flat"),
                  brows="sad" if T > T_CTIRE + 1.4 else "angry")
        kp.update(ra=(170, -10) if kw and (T * 5) % 1 < 0.5 else (90, -60), la=(170, -10) if kw and (T * 5) % 1 < 0.5
                  else (90, -60), mouth="flat")
        if cw:
            cpos[1] = 15 * math.sin(T * 30)
    elif r == 5:
        kp.update(ra=(160, -20), la=(160, -20), mouth="open" if talk(T, 49.7, 51.5) else "flat")
        cp.update(ra=(150, -150), mouth="open" if talk(T, 52.0, 54.2) else "smile", gaze=(0.3, 0.3))
    elif r == 3:
        prop(sc, podium_tex(), (210, 760), (-120, 0, ZF - 150), scale=0.78, yaw=0.0, follow=0.0, shadow=0.4, sw=500)
        cpos = [-120, 0.0, ZF + 60]
        cp.update(ra=(lerp(60, 150, 0.5 + 0.5 * math.sin(T * 5)), -60) if T > T_MIC else (15, -15),
                  la=(40, -30), mouth="open" if talk(T, T_MIC, 63.3) else "grin", brows="raised" if T > T_MIC else
                  "normal", gaze=(0, 0.2))
        kp.update(mouth="open" if 65.9 <= T < 66.4 else "flat", brows="normal", gaze=(-1, 0), ra=(15, -15),
                  la=(15, -15))
        # Publikum (Rücken zur Kamera nicht möglich -> kleine Köpfe vorne)
        for i in range(7):
            x = -900 + i * 300
            laugh = T_LACHT <= T < T_KSAGT
            actor(sc, PUB[i % len(PUB)], BG.idle(T, 70 + i, mouth="open" if laugh and (T * 7 + i) % 1 < 0.5
                  else "smile", gaze=(0, -0.2)), (x, 0, ZF - 700), k=0.8,
                  light=LT_WARM, name=f"pub{i}", shadow=0.3)
    elif r == 4:
        prop(sc, table_tex(), (350, 560), (0, 0, ZF - 40), scale=0.85, yaw=0.0, follow=0.0, shadow=0.45, sw=760)
        cpos, kpos = [-270, 0.0, ZF + 20], [270, 0.0, ZF + 20]
        ruck = ease_out(seg(T, T_RUCK, T_RUCK + 0.25), 3)
        push = T >= 72.4
        shake = math.sin(T * 40) * 6 if push and T < T_RUCK else 0.0
        cp.update(ra=(lerp(80, 110, ruck), lerp(-70, -10, ruck)) if push else (15, -15),
                  mouth="teeth" if push and T < T_RUCK else ("o" if T >= T_RUCK else "smile"),
                  brows="angry" if push and T < T_RUCK else ("sad" if T >= T_RUCK else "normal"), gaze=(1, 0))
        kp.update(la=(lerp(80, 60, ruck), lerp(-70, -95, ruck)) if push else (15, -15), mouth="flat", gaze=(-1, 0))
        cpos[0] += shake
        crot = lerp(0, 12, ruck)
        if T >= T_REV:
            cp.update(ra=(150, -40), la=(150, -40), mouth="open" if talk(T, T_REV, 85.4) else "teeth", brows="angry")
            crot = 0.0
        if T >= T_STANDORT:
            kp.update(mouth="open" if talk(T, T_STANDORT, 87.5) else "flat", la=(15, -15), ra=(60, -100))
        if push and T < T_RUCK:
            extra.append(("redface", None))
        fx = lerp(0, -200, ruck) + shake * 0.5
        prop(sc, fist_tex(), (90, 90), (fx, -490 + 60 * ruck, ZF - 60), scale=1.3, yaw=0.0, follow=0.0, zbias=-20)
    actor(sc, CONOR, BG.idle(T, 31, **cp), tuple(cpos), k=1.0, rot=crot, light=LT_WARM, name="conor", shadow=0.5)
    actor(sc, KHABIB, BG.idle(T, 33, **kp), tuple(kpos), k=1.0, rot=krot, light=LT_WARM, name="khabib", shadow=0.5)
    buf = sc.render()
    for e in extra:
        if e[0] == "redface":
            hp, hz = cam.proj((cpos[0], -1600, cpos[2]))
            if hz > 50:
                a = clamp((T - T_ROT) / 1.0, 0, 1) * 0.6
                E.glow(buf, hp[0], hp[1], 160 * cam.f / hz, (255, 30, 30), a)
    for x in (XC, XK):
        lp, lz = cam.proj((x, -2200, ZF))
        if lz > 50:
            E.glow(buf, lp[0], lp[1], 700 * cam.f / lz, (255, 230, 180), 0.25)
    return E.finish(buf, int(T * 30), warm=(0.03, 0.01, -0.01), cool=(-0.01, 0.0, 0.03), bloom=0.3, thr=0.78)


def fist_tex():
    def mk():
        im = Image.new("RGBA", (180, 180), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.ellipse([10, 30, 110, 150], fill=(238, 204, 180), outline=OUT, width=7)
        d.ellipse([70, 30, 170, 150], fill=(214, 168, 130), outline=OUT, width=7)
        for y in (60, 90, 120):
            d.line([(60, y), (95, y)], fill=OUT, width=5)
        return tx(im)
    return static("fist", mk)


def _stand():
    def mk():
        im = Image.new("RGBA", (400, 600), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rectangle([60, 0, 340, 40], fill=(120, 80, 50), outline=OUT, width=6)
        for x in (90, 290):
            d.rectangle([x, 40, x + 30, 600], fill=(100, 66, 40), outline=OUT, width=5)
        return im
    return static("stand_img", mk)


# ------------------------------------------------------------------ Overlays
def overlays(img, T):
    r = round_at(T)
    if r == -1 and T < WHEELS[0][0]:
        k = ease_out(seg(T, 0.1, 0.4), 2)
        vs = static("vs", DM._vs_img)
        s = lerp(2.5, 1.0, k) * (1 + 0.05 * math.sin(T * 8))
        paste_c(img, vs.resize((int(vs.width * s), int(vs.height * s)), Image.BILINEAR), 540, 760, min(1, k * 2))
        stamp(img, T, T_RIV, T_CH5, "DIE RIVALITÄT GEHT WEITER", cy=1060, fill=(255, 255, 255), bg=KRED, w=900,
              size=96, rot=-3)
        stamp(img, T, T_CH5, WHEELS[0][0], "5 CHALLENGES", cy=1060, fill=YEL, bg=(30, 30, 36), w=820, size=140, rot=-4)
        stamp(img, T, T_NUR, WHEELS[0][0], "NUR EINER GEWINNT", cy=1260, fill=(255, 255, 255), bg=KRED, w=860,
              size=120, rot=3)
    if r == 0 and T >= T_RUN:
        cm = 100 * clamp((T - T_RUN) / (T_STOP - T_RUN), 0, 1)
        km = 2000 * clamp((T - T_RUN) / (T_DAG + 0.6 - T_RUN), 0, 1)
        counter(img, T, -1, 0, cm, cm, 280, 560, size=140, fmt="{:.0f} m", col=YEL if cm < 100 else (255, 140, 120),
                label="CONOR")
        counter(img, T, -1, 0, km / 1000, km / 1000, 800, 560, size=140, fmt="{:.1f} km", col=YEL, label="KHABIB")
        stamp(img, T, T_STOP, T_KWEIT + 0.6, "PAUSE...", cx=300, cy=880, fill=(255, 255, 255), bg=GRN, w=480,
              size=110, rot=-5)
        stamp(img, T, T_DAG, 25.3, "DAGESTAN-TRAINING", cx=560, cy=880, fill=YEL, bg=(30, 30, 36), w=820, size=100,
              rot=3)
    if r == 1 and T >= T_KTHROW - 0.3:
        kd = int(7 * clamp((T - T_KTHROW) / (T_KSIEBEN + 0.3 - T_KTHROW), 0, 1))
        counter(img, T, -1, 0, kd, kd, 800, 560, size=130, fmt="{:.0f}/10", col=YEL if T < T_CTHROW else
                (200, 200, 200), label="KHABIB")
        if T >= T_CTHROW:
            cd = int(10 * clamp((T - T_CTHROW) / (T_ZEHN - T_CTHROW), 0, 1))
            counter(img, T, -1, 0, cd, cd, 280, 560, size=170, fmt="{:.0f}/10", col=YEL, label="CONOR")
        stamp(img, T, T_ZEHN, 37.3, "PERFEKT!", cx=300, cy=880, fill=(255, 255, 255), bg=GRN, w=520, size=130, rot=-5)
    if r == 2 and T >= T_CTIRE - 0.3:
        cn = int(2 * clamp((T - T_CTIRE) / 1.2, 0, 1))
        kn = int(15 * clamp((T - T_KTIRE) / (T_15 + 0.3 - T_KTIRE), 0, 1)) if T >= T_KTIRE else 0
        counter(img, T, -1, 0, cn, cn, 280, 560, size=150, fmt="{:.0f}x", col=YEL, label="CONOR")
        counter(img, T, -1, 0, kn, kn, 800, 560, size=170 if kn > 2 else 150, fmt="{:.0f}x", col=YEL, label="KHABIB")
        stamp(img, T, T_KISSEN, 48.4, "WIE EIN KISSEN", cx=600, cy=740, fill=YEL, bg=(30, 30, 36), w=700, size=110,
              rot=4)
        paste_c(img, _kg_img(), 540, 900, 1.0 if T < T_KISSEN else 0.0)
    if r == 5:
        k = ease_out(seg(T, T_LIKE - 0.2, T_LIKE + 0.1), 2.5)
        if k > 0:
            s = int(330 * k * (1 + 0.08 * math.sin(T * 9)))
            paste_c(img, DM.heart_img(max(8, s)), 800, 620)
            stamp(img, T, T_LIKE, T_R4, "LIKE = KHABIB", cx=810, cy=870, fill=(255, 255, 255), bg=KRED, w=460,
                  size=90, rot=4)
        k2 = ease_out(seg(T, T_COMM - 0.2, T_COMM + 0.1), 2.5)
        if k2 > 0:
            bub = static("bubble", DM._bubble_img)
            paste_c(img, bub.resize((int(bub.width * k2), int(bub.height * k2)), Image.BILINEAR), 290, 620)
            stamp(img, T, T_COMM, T_R4, "KOMMENTAR = CONOR", cx=270, cy=870, fill=(255, 255, 255), bg=GRN, w=480,
                  size=80, rot=-4)
    if r == 3 and T >= WHEELS[3][1] + 0.4:
        if T < T_KSAGT:
            laugh_meter(img, T)
        if T_LACHT <= T < T_KSAGT:
            for j in range(3):
                ph = (T * 1.3 + j / 3) % 1
                stamp(img, T, T_LACHT, T_KSAGT, "HAHA", cx=160 + j * 380, cy=780 - ph * 120, fill=YEL,
                      bg=(30, 30, 36), w=300, size=90, rot=(-8 + j * 8))
        stamp(img, T, T_OKAY, 67.6, "„OKAY.“", cx=700, cy=1130, fill=(255, 255, 255), bg=KRED, w=520, size=150, rot=4)
    if T_ALLES <= T < WHEELS[4][0]:
        stamp(img, T, T_ALLES, WHEELS[4][0], "2 : 2", cy=760, fill=YEL, bg=(30, 30, 36), w=560, size=200, rot=-3)
    if r == 4 and T >= WHEELS[4][1] + 0.4:
        stamp(img, T, T_RUHIG, T_RUCK, "GANZ RUHIG", cx=700, cy=600, fill=(255, 255, 255), bg=(30, 30, 36), w=560,
              size=110, rot=4)
        stamp(img, T, T_RUCK, T_REV - 0.1, "KHABIB GEWINNT", cy=640, fill=YEL, bg=KRED, w=860, size=130, rot=-3)
        stamp(img, T, T_REV, T_STANDORT, "REVANCHE!", cx=330, cy=640, fill=(255, 255, 255), bg=GRN, w=560, size=130,
              rot=-5)
        if T >= T_STANDORT:
            k = ease_out(seg(T, T_STANDORT, T_STANDORT + 0.4), 2.5)
            pin = pin_img()
            sz = max(8, int(220 * k))
            paste_c(img, pin.resize((sz, int(sz * 4 / 3)), Image.BILINEAR), 840, 560 - 20 * math.sin(T * 4))
            stamp(img, T, T_STANDORT, T_WER - 0.1, "SCHICK MIR DEN STANDORT", cy=800, fill=YEL, bg=(30, 30, 36),
                  w=920, size=96, rot=-3)
        if T >= T_WER:
            a = ease_out(seg(T, T_WER, T_WER + 0.3), 2)
            img.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(110 * a))))
            stamp(img, T, T_WER, TOTAL + 1, "WER ALS NÄCHSTES?", cy=760, fill=YEL, bg=(30, 30, 36), w=900, size=140,
                  rot=-4)
            stamp(img, T, T_WER + 0.5, TOTAL + 1, "SCHREIB'S IN DIE KOMMENTARE", cy=990, fill=(255, 255, 255), bg=KRED,
                  w=920, size=84, rot=3)


def _kg_img():
    def mk():
        im = Image.new("RGBA", (420, 140), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([6, 6, 414, 134], radius=30, fill=(30, 30, 36), outline=YEL, width=8)
        f = font("anton", 96)
        d.text((210 - d.textlength("300 KG", font=f) / 2, 8), "300 KG", font=f, fill=YEL)
        return im
    return static("kg", mk)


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

    def clank():
        x = tt(0.25)
        return (np.sin(2 * np.pi * 1800 * x) + 0.6 * np.sin(2 * np.pi * 2700 * x)) * np.exp(-x * 18) * 0.2

    def bell():
        x = tt(1.6)
        return sum(np.sin(2 * np.pi * f * x) * np.exp(-x * 2.2) * a for f, a in ((880, 0.35), (1760, 0.2),
                                                                              (2637, 0.1)))

    def laugh(d):
        x = tt(d)
        am = 0.5 + 0.5 * np.sin(2 * np.pi * 5 * x)
        return KS.lowpass(A.noise(len(x)), 1800) * am * 0.18 * np.minimum(1, x * 3) * np.minimum(1, (d - x) * 2)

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
    for t in (T_RIV, T_CH5, T_NUR):
        add(slam(), t, 0.5)
    # Berglauf: Schritte
    t = T_RUN
    while t < T_DAG + 0.6:
        add(KS.thud(), t, 0.25 if t < T_STOP else 0.18)
        t += 0.21 if t < T_STOP else 0.28
    for j in range(4):
        add(KS.lowpass(A.noise(int(0.4 * SR)), 1200) * np.exp(-tt(0.4) * 4) * 0.25, T_STOP + j * 0.6)
    # Dosen
    for t0, t1, rate in ((T_KTHROW, T_KSIEBEN + 0.4, 6), (T_CTHROW, T_ZEHN + 0.2, 8)):
        t = t0
        while t < t1:
            add(A.whoosh(0.15), t, 0.3)
            add(clank(), t + 0.12, 1.0)
            t += 1 / rate
    # Reifen
    for t0, cnt, dur in ((T_CTIRE, 2, 1.2), (T_KTIRE, 15, T_15 + 0.3 - T_KTIRE)):
        for j in range(cnt):
            add(KS.thud(), t0 + (j + 1) * dur / cnt, 0.8)
    # CTA
    add(pop(), T_LIKE, 1.0)
    add(sparkle(), T_LIKE, 0.8)
    add(pop(), T_COMM, 1.0)
    # Presse
    add(laugh(T_KSAGT - T_LACHT), T_LACHT, 1.0)
    add(slam(), T_OKAY, 0.5)
    # Armdrücken
    add(KS.heartbeat(6, 90, 0.6), T_ALLES)
    add(slam(), T_RUCK + 0.15, 1.0)
    add(A.boom(40, 1.4), T_RUCK + 0.15, 0.6)
    add(slam(), T_REV, 0.5)
    add(pop(), T_STANDORT, 0.8)
    add(slam(), T_WER, 0.6)
    for t0, *_ in SCORE[1:]:
        add(ding(), t0, 0.6)
        add(sparkle(), t0, 0.6)
    mus = A.music(TOTAL)
    xx = np.arange(n) / SR
    g = np.full(n, 0.42)
    for a, b, gg in ((T_ALLES, T_RUCK, 0.3), (T_LACHT, T_KSAGT, 0.3)):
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
RED_WORDS = {"conor", "khabib", "nurmagomedov.", "rivalität", "challenges.", "gewinnt.", "rad", "berglauf.",
             "dagestan.", "dosenwerfen.", "10.", "traktorreifen", "kissen.", "15-mal.", "like", "kommentare.",
             "pressekonferenz.", "lacht.", "okay.", "armdrücken.", "rot.", "ruck.", "revanche.", "standort."}
FIX = {"Dosen": "Dosen-", "Arm": "Arm-", "Conor's": "Conors", "sagt,": "sagt:"}


def load_words():
    raw = json.load(open(os.path.join(C.WORK, "words.json")))
    merged = []
    for w in raw:
        w = dict(w)
        if merged and (w["w"].startswith("-") or w["w"].startswith(",")):
            if w["w"] == "-1":
                w["w"] = "zu 1"
                merged.append(w)
                continue
            merged[-1]["w"] += w["w"]
            merged[-1]["e"] = w["e"]
            continue
        merged.append(w)
    out = []
    for i, w in enumerate(merged):
        s = FIX.get(w["w"], w["w"])
        if s == "Dosen-" and i + 1 < len(merged):
            s = "Dosen"
            merged[i + 1]["w"] = "werfen." if merged[i + 1]["w"] == "werfen." else merged[i + 1]["w"]
        if s == "Arm-":
            s = "Arm"
        if s == "zu 1":
            out[-1]["w"] += " zu 1"
            out[-1]["t1"] = w["e"]
            continue
        out.append({"w": s, "t0": w["s"], "t1": w["e"],
                    "red": s.lower() in RED_WORDS or s.lower().rstrip(".,!?:") in RED_WORDS})
    return out


GROUPS = None


def caption_y(T):
    if DM.wheel_now(T) or T >= T_WER:
        return 1720
    return 1400


def frame(T):
    BG._SH.clear()
    img = E.to_pil(scene(T)).convert("RGBA")
    overlays(img, T)
    DM.wheel_overlay(img, T)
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
