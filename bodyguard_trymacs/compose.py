"""Dein Bodyguard für einen Tag – Folge 3: Agit Kabayel (Look „Papiertheater-3D“ aus look3d/).

  python compose.py <work> <frames> [--frames t1,t2] [--range a b] [--jobs N]
  python compose.py <work> --audio            # Musik + Geräusche -> <work>/music_sfx.wav

<work> braucht fonts/ und words.json (Wort-Zeitstempel der Stimme).
Szenen: Gefängnis-Roulette (Kabayel unten links, Topuria „FAST!“, EliasN97 „LIVE“), Küche (12 Eier, 1 Toast),
Bus (alle stehen auf), Like-Herz, Schulhof (Bauch-Tipp, sitzt bis zur 6. Stunde), Turnhalle (Völkerball durch die
Wand), Flur am Abend, Abspann.
Wiederverwendet Hilfen und Texturen aus bodyguard_dulatov/compose.py.
"""
import importlib.util
import json
import math
import os
import sys
import wave
from multiprocessing import Pool

import cv2
import numpy as np
from PIL import Image, ImageDraw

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


DC = _load("dulcompose", os.path.join(ROOT, "bodyguard_dulatov", "compose.py"))
BG, KC, C, P = D.BG, D.KC, D.C, D.P
OUT = P.OUT
FPS = 30
TOTAL = 84.1
font = C.font
actor, prop, new_scene, static = D.actor, D.prop, D.new_scene, D.static
LT_WARM, LT_DAY = D.LT_WARM, D.LT_DAY
tx, glint, box3d, solid, wall_quad, floor_quad, coin = DC.tx, DC.glint, DC.box3d, DC.solid, DC.wall_quad, \
    DC.floor_quad, DC.coin
sweat_tex = DC.sweat_tex

# ------------------------------------------------------------------ Figuren
# Trymacs (Parodie): groß, kräftig, blonde Haare, blonder Vollbart, schwarzer Hoodie
_KB = dict(skin=(236, 198, 170), hair="blond", hair_col=(222, 186, 112), beard="full", beard_col=(196, 152, 86),
           sleeve="long", bottom="pants", bottom_col=(52, 60, 78), shoes=(240, 240, 244), height=1.93, build=1.42,
           belly=True, mouth="smile", brows="normal")
KAB = P.spec(**_KB, top="hoodie", top_col=(28, 28, 32), name="kab")
TOP = P.spec(skin=(214, 166, 126), hair="sides", hair_col=(28, 22, 18), beard="trim", beard_col=(30, 24, 20),
             top="bare", bottom="fightshorts", bottom_col=(30, 30, 34), height=1.70, build=1.02, mouth="grin",
             name="topu")
ELI = P.spec(skin=(232, 196, 166), hair="short", hair_col=(96, 66, 44), top="hoodie", top_col=(70, 70, 84),
             bottom="pants", bottom_col=(50, 56, 70), shoes=(240, 240, 244), height=1.80, mouth="smile", name="eli")
DU, KID, MOM, TEACH, TYP, BULLY, KIDS = BG.DU, BG.KID, BG.MOM, BG.TEACH, BG.TYP, BG.BULLY, BG.KIDS
BIG, B2 = DC.BIG, DC.B2

# ------------------------------------------------------------------ Roulette: Kabayel unten links
D.REEL[:] = [("OPA HEINZ", KC.OPA), ("TYSON", D._bx["TYSON"]), ("DEINE MAMA", BG.MOM), ("USYK", KC.USYK),
             ("TOPURIA", TOP), ("ELIASN97", ELI), ("TRYMACS", KAB), ("DEIN LEHRER", BG.TEACH),
             ("HAUSMEISTER", KC.HAUS)]
D.I_OPA, D.I_COU, D.I_KH = 4, 5, 6
D.KH = KAB
D.SIGN = ("TRYMACS", "STREAMER")
D.STAMP1 = ("FAST!", (255, 255, 255), (30, 30, 36), -7)
D.STAMP2 = ("LIVE", (230, 40, 40), (255, 255, 255), 8)
D.T_OPA, D.T_COU0, D.T_COU, D.T_KH0, D.T_KH = 4.95, 6.75, 7.1, 10.0, 10.9
D.ST_OPA, D.ST_COU = 1.07, 2.3
D.T_LAND = D.T_KH
D.T_DOOR0, D.T_DOOR1, D.T_WALK0, D.T_WALK1, D.T_SIGN = 11.3, 11.8, 11.7, 12.8, 12.3
D.T_ZOOM, D.R_END = 15.55, 15.95


def live_tex():
    def mk():
        im = Image.new("RGBA", (260, 110), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([4, 4, 256, 106], radius=20, fill=(230, 30, 40), outline=OUT, width=6)
        d.ellipse([24, 38, 58, 72], fill=(255, 255, 255))
        d.text((72, 8), "LIVE", font=font("anton", 84), fill=(255, 255, 255))
        return tx(im)
    return static("live", mk)


def sc_roulette(T):
    out = D.render_reel(T)
    return out


# ================================================================== Küche: 12 Eier, 1 Toast
T_KIT = 15.95
ZK = 2000.0
X_STOVE = -640.0
T_EGG0, T_EGG1 = 18.9, 19.95
T_TABLE = 20.0
T_TOAST = 21.35
X_KB_K, X_DU_K, Z_SEAT = -190.0, 230.0, 1700.0


def kitchen_wall():
    def mk():
        w, h = 2800, 1500                     # x -1400..1400, y -1500..0
        im = Image.new("RGBA", (w, h), (0, 0, 0, 255))
        d = ImageDraw.Draw(im)
        BG.wall_grad(d, 0, 0, w, h, (250, 236, 200), (236, 214, 176))
        # Fliesenspiegel
        ti = DC.tiles(w, 360, (226, 240, 236), (180, 204, 198), step=60, seed=2)
        im.paste(ti, (0, 940))
        d = ImageDraw.Draw(im)
        # Oberschränke
        for x in range(60, 1300, 300):
            d.rounded_rectangle([x, 300, x + 280, 760], radius=10, fill=(120, 170, 150), outline=OUT, width=6)
            d.rectangle([x + 120, 680, x + 160, 700], fill=(220, 200, 120), outline=OUT, width=3)
        # Fenster mit Morgensonne
        BG.window(d, 1650, 260, 2150, 820, sky=((255, 200, 140), (255, 236, 200)), sun=True)
        # Uhr
        d.ellipse([2360, 260, 2560, 460], fill=(255, 255, 255), outline=OUT, width=8)
        d.line([(2460, 360), (2460, 290)], fill=OUT, width=8)
        d.line([(2460, 360), (2510, 360)], fill=OUT, width=6)
        d.rectangle([0, 1300, w, h], fill=(170, 120, 90))
        return E.pyramid(tx(im))
    return static("kwall", mk)


def kitchen_floor():
    def mk():
        im = Image.new("RGBA", (2800, 2000), (0, 0, 0, 255))
        d = ImageDraw.Draw(im)
        for y in range(0, 2000, 140):
            for x in range(0, 2800, 140):
                c = (236, 232, 222) if ((x + y) // 140) % 2 else (70, 80, 96)
                d.rectangle([x, y, x + 140, y + 140], fill=c)
        return E.pyramid(tx(im))
    return static("kfloor", mk)


def stove_front():
    def mk():
        im = Image.new("RGBA", (420, 300), (236, 236, 240, 255))
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, 419, 299], outline=OUT, width=6)
        d.rectangle([0, 0, 419, 50], fill=(60, 60, 70), outline=OUT, width=5)
        for k in range(4):
            d.ellipse([40 + k * 95, 12, 70 + k * 95, 42], fill=(230, 230, 236), outline=OUT, width=3)
        d.rounded_rectangle([40, 80, 380, 270], radius=14, fill=(40, 40, 48), outline=OUT, width=5)
        d.rectangle([60, 100, 360, 120], fill=(200, 200, 210))
        return tx(im)
    return static("stovef", mk)


def stove_top():
    def mk():
        im = Image.new("RGBA", (420, 200), (40, 40, 46, 255))
        d = ImageDraw.Draw(im)
        for cx, cy in ((110, 60), (310, 60), (110, 150), (310, 150)):
            d.ellipse([cx - 60, cy - 36, cx + 60, cy + 36], outline=(220, 70, 40), width=8)
        return tx(im)
    return static("stovet", mk)


def table_front():
    def mk():
        im = Image.new("RGBA", (800, 300), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, 799, 40], fill=(200, 150, 100), outline=OUT, width=6)
        d.rectangle([20, 40, 780, 90], fill=(170, 120, 80), outline=OUT, width=4)
        for x in (30, 740):
            d.rectangle([x, 90, x + 30, 299], fill=(150, 100, 64), outline=OUT, width=4)
        # Tischdecke-Kante
        for x in range(0, 800, 50):
            d.rectangle([x, 0, x + 25, 22], fill=(230, 70, 70))
        return tx(im)
    return static("tablef", mk)


def table_top():
    def mk():
        im = Image.new("RGBA", (800, 300), (250, 246, 240, 255))
        d = ImageDraw.Draw(im)
        for x in range(0, 800, 50):
            for y in range(0, 300, 50):
                if (x // 50 + y // 50) % 2 == 0:
                    d.rectangle([x, y, x + 50, y + 50], fill=(230, 70, 70))
        return tx(im)
    return static("tablet", mk)


def egg_tex():
    def mk():
        im = Image.new("RGBA", (180, 120), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.polygon([(10, 60), (40, 18), (100, 8), (160, 30), (172, 74), (120, 110), (50, 106)],
                  fill=(255, 255, 250), outline=OUT)
        d.line([(10, 60), (40, 18), (100, 8), (160, 30), (172, 74), (120, 110), (50, 106), (10, 60)], fill=OUT,
               width=5)
        d.ellipse([64, 34, 118, 84], fill=(255, 190, 30), outline=OUT, width=4)
        d.ellipse([78, 44, 92, 56], fill=(255, 236, 150))
        return tx(im)
    return static("egg", mk)


def plate_tex(n):
    """Teller mit n Spiegeleiern (Turm)."""
    def mk():
        im = Image.new("RGBA", (420, 520), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        eg = Image.fromarray((np.clip(egg_tex(), 0, 1) * 255).astype(np.uint8))
        for k in range(n):
            x = 120 + int(18 * math.sin(k * 1.7))
            y = 400 - k * 30
            im.alpha_composite(eg, (x, y - 60))
        d.ellipse([10, 430, 410, 510], fill=(250, 250, 252), outline=OUT, width=6)
        d.ellipse([80, 446, 340, 494], outline=(200, 200, 210), width=4)
        return tx(im)
    return static(("plate", n), mk)


def toast_tex():
    def mk():
        im = Image.new("RGBA", (200, 140), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.ellipse([10, 96, 190, 136], fill=(250, 250, 252), outline=OUT, width=5)
        d.rounded_rectangle([70, 70, 130, 112], radius=10, fill=(214, 160, 90), outline=OUT, width=4)
        d.rounded_rectangle([78, 78, 122, 106], radius=6, fill=(244, 214, 160))
        return tx(im)
    return static("toast", mk)


def pan_tex():
    def mk():
        im = Image.new("RGBA", (300, 80), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.ellipse([0, 10, 180, 70], fill=(50, 50, 56), outline=OUT, width=5)
        d.rectangle([170, 30, 296, 48], fill=(40, 40, 44), outline=OUT, width=4)
        return tx(im)
    return static("pan", mk)


def belt_tex():
    def mk():
        im = Image.new("RGBA", (420, 200), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([0, 60, 420, 140], radius=30, fill=(30, 120, 60), outline=OUT, width=6)
        d.ellipse([110, 10, 310, 190], fill=(250, 200, 50), outline=OUT, width=7)
        d.ellipse([150, 50, 270, 150], fill=(255, 230, 120), outline=(180, 130, 30), width=5)
        d.text((176, 70), "WM", font=font("anton", 52), fill=(150, 100, 20))
        return tx(im)
    return static("belt", mk)


def counter_tex(n):
    def mk():
        im = Image.new("RGBA", (300, 150), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        s = f"x{n}"
        f = font("anton", 130)
        tw = d.textlength(s, font=f)
        d.text((150 - tw / 2, 0), s, font=f, fill=(255, 214, 50), stroke_width=8, stroke_fill=OUT)
        return tx(im)
    return static(("cnt", n), mk)


def n_eggs(T):
    if T < T_EGG0:
        return 0
    return min(12, 1 + int((T - T_EGG0) / ((T_EGG1 - T_EGG0) / 11)))


def kitchen_cam(T):
    sway = math.sin(T * 0.6) * 0.02
    if T < T_TABLE:
        k = ease_io(seg(T, T_KIT, 17.6))
        k2 = ease_io(seg(T, 18.7, 19.2))
        return Cam.orbit((lerp(-150, X_STOVE + 150, k), lerp(-500, -480, k), lerp(1600, 1800, k)),
                         lerp(2000, 1250, k) - 80 * k2, lerp(0.15, -0.25, k) + sway, lerp(0.18, 0.08, k), 1100)
    if T < T_TOAST - 0.3:
        k = ease_out(seg(T, T_TABLE, T_TABLE + 0.3), 3)
        return Cam.orbit((lerp(X_STOVE, X_KB_K, k), -420, 1500), lerp(1200, 760, k) - 40 * seg(T, 20.3, 21.0),
                         lerp(-0.3, 0.12, k), 0.12, 1100)
    if T < 22.4:
        k = ease_io(seg(T, T_TOAST - 0.3, T_TOAST + 0.1))
        return Cam.orbit((lerp(X_KB_K, X_DU_K, k), -400, 1500), lerp(720, 640, k), lerp(0.12, -0.12, k), 0.14,
                         1100)
    k = ease_io(seg(T, 22.4, 23.0))
    k2 = seg(T, 23.0, 26.0)
    return Cam.orbit((lerp(X_DU_K, 20, k), lerp(-400, -460, k), 1550), lerp(640, 1150, k) - 150 * k2,
                     lerp(-0.12, 0.05, k) - 0.06 * k2 + sway, 0.1, 1100)


def sc_kitchen(T):
    cam = kitchen_cam(T)
    sc = new_scene(cam, (cam.to_cam((0, -400, 1650 if T >= T_TABLE else 1850))[2], 6.0, 7.0))
    sc.planes.append(lambda b: E.plane(b, cam, kitchen_wall(), (-1400, -1500, ZK), (1, 0, 0), (0, 1, 0),
                                       dof=sc.dof))
    sc.planes.append(lambda b: E.plane(b, cam, kitchen_floor(), (-1400, 0, ZK), (1, 0, 0), (0, 0, -1), dof=sc.dof))
    # Herd an der Rückwand
    box3d(sc, cam, X_STOVE - 210, X_STOVE + 210, -300, 0, ZK - 200, ZK, stove_front(), stove_top(),
          solid((210, 210, 216)), sc.coc(ZK - 200))
    # Tisch
    box3d(sc, cam, -400, 400, -300, 0, 1450, 1620, table_front(), table_top(), solid((180, 130, 90)), sc.coc(1450))
    ne = n_eggs(T)
    at_table = T >= T_TABLE
    if not at_table:
        # Agit am Herd
        wob = math.sin(T * 9) * 10 if 17.4 < T < T_EGG1 else 0
        flip = 0.0
        if T_EGG0 <= T < T_EGG1:
            flip = abs(math.sin((T - T_EGG0) * math.pi / ((T_EGG1 - T_EGG0) / 11)))
        ra = (lerp(60, 95, flip), lerp(-60, -40, flip))
        actor(sc, KAB, BG.idle(T, 6, gaze=(-0.3, 0.2), mouth="smile" if T > 17.6 else "flat", ra=ra, la=(15, -15)),
              (X_STOVE + 40, 0, ZK - 280), k=1.0, light=LT_WARM, name="kab", shadow=0.5)
        hp = sc.hands["kab"]["R"]
        prop(sc, pan_tex(), (230, 40), (hp[0] + wob, hp[1], hp[2] - 10), scale=0.9, zbias=-6)
        # fliegende Eier: Pfanne -> Teller
        if T_EGG0 <= T < T_EGG1 + 0.3:
            per = (T_EGG1 - T_EGG0) / 11
            for j in range(12):
                t0 = T_EGG0 + j * per
                k = seg(T, t0, t0 + 0.35)
                if 0 < k < 1:
                    p0 = np.array([hp[0] - 60, hp[1] - 30, hp[2] - 20])
                    p1 = np.array([X_KB_K, -320, 1500])
                    p = p0 + (p1 - p0) * k
                    p[1] -= 500 * math.sin(k * math.pi)
                    prop(sc, egg_tex(), (90, 60), tuple(p), scale=0.8, zbias=-8)
        prop(sc, plate_tex(ne), (210, 500), (X_KB_K, -300, 1500), scale=0.8, yaw=0.0, follow=0.0)
        actor(sc, DU, BG.idle(T, 1, sit=True, gaze=(-1, 0), mouth="o" if T > T_EGG0 else "flat",
                              la=(30, -60), ra=(30, -60)), (X_DU_K, -110, Z_SEAT), k=1.0, light=LT_WARM, shadow=0,
              thick=0, name="du")
    else:
        talk = 22.55 <= T < 25.7 and (T * 6) % 1 < 0.5
        chew = 20.0 <= T < 22.4 and (T * 4) % 1 < 0.5
        point = 24.0 <= T < 25.6
        la = (30, -60)
        ra = (lerp(30, 100, seg(T, 24.0, 24.2)), lerp(-60, -150, seg(T, 24.0, 24.2))) if point else (30, -60)
        actor(sc, KAB, BG.idle(T, 6, sit=True, gaze=(0, 0.2) if not (21.4 < T < 22.4) else (1, 0),
                               mouth="open" if (talk or chew) else ("smile" if T > 25.6 else "flat"),
                               brows="raised" if 22.5 < T < 23.4 else "normal", la=la, ra=ra),
              (X_KB_K, -110, Z_SEAT), k=1.0, light=LT_WARM, shadow=0, thick=0, name="kab")
        sad = T > T_TOAST
        actor(sc, DU, BG.idle(T, 1, sit=True, gaze=(-1, 0.1) if T < T_TOAST else (0, 0.4),
                              mouth="frown" if sad else "o", brows="sad" if sad else "raised",
                              la=(30, -60), ra=(30, -60)), (X_DU_K, -110, Z_SEAT), k=1.0, light=LT_WARM, shadow=0,
              thick=0, name="du")
        pop = 1 + 0.12 * math.exp(-(T - T_TABLE) * 6)
        prop(sc, plate_tex(12), (210, 500), (X_KB_K, -300, 1500), scale=0.8 * pop, yaw=0.0, follow=0.0)
        if T >= T_TOAST:
            k = ease_out(seg(T, T_TOAST, T_TOAST + 0.3), 2)
            prop(sc, toast_tex(), (100, 130), (lerp(X_DU_K + 500, X_DU_K, k), -300, 1500), scale=0.7, yaw=0.0,
                 follow=0.0)
        # Gürtel über der Stuhllehne
        prop(sc, belt_tex(), (210, 100), (X_KB_K - 330, -420, Z_SEAT + 30), scale=0.6, yaw=0.0, follow=0.0)
    buf = sc.render()
    # Fenster-Morgenlicht
    lp, lz = cam.proj((-1400 + 1900, -960, ZK - 5))
    if lz > 50:
        E.glow(buf, lp[0], lp[1], 900 * cam.f / lz, (255, 210, 150), 0.35)
    if T_EGG0 <= T < T_TABLE:
        # Zähler „x12“
        ne_ = n_eggs(T)
        if ne_ > 0:
            rr = cam.R.T @ np.array([1.0, 0, 0])
            uu = cam.R.T @ np.array([0, 1.0, 0])
            c = cam.C + cam.fwd() * 1000 + rr * 240 + uu * -520
            per = (T_EGG1 - T_EGG0) / 11
            ph = ((T - T_EGG0) % per) / per
            sz = 120 * (1 + 0.25 * math.exp(-ph * 6))
            E.quad3d(buf, cam, counter_tex(ne_), [c - rr * sz - uu * sz * 0.5, c + rr * sz - uu * sz * 0.5,
                                                   c + rr * sz + uu * sz * 0.5, c - rr * sz + uu * sz * 0.5])
    if 24.05 <= T < 24.7:
        bp, bz = cam.proj((X_KB_K - 330, -470, Z_SEAT + 20))
        if bz > 50:
            glint(buf, bp[0], bp[1], math.sin(seg(T, 24.05, 24.7) * math.pi), 120)
    out = E.finish(buf, int(T * 30), warm=(0.05, 0.02, -0.02), bloom=0.25, bg=(240, 220, 180))
    if T < T_KIT + 0.35:
        k = 1 - seg(T, T_KIT, T_KIT + 0.35)
        out = out + (1 - out) * k ** 1.5
    if T_TABLE - 0.15 <= T < T_TABLE + 0.2:
        out = E.hblur(out, 240 * math.sin(seg(T, T_TABLE - 0.15, T_TABLE + 0.2) * math.pi))
    if T > T_BUS - 0.3:
        out = E.hblur(out, 260 * seg(T, T_BUS - 0.3, T_BUS) ** 2)
    return out


# ================================================================== Bus: alle stehen auf
T_BUS = 26.1
ZB = 1900.0
Z_BENCH = 1720.0
X_SEATS = [-820.0, -620.0, -420.0, -220.0, -20.0, 180.0, 380.0]
SEATED = [KC.OPA, KIDS[0], KC.POST, KIDS[1], KC.HAUS, KIDS[2], KIDS[3]]
X_BDOOR0, X_BDOOR1 = 560.0, 880.0
T_DOOR_O, T_ENTER0, T_ENTER1 = 29.9, 30.3, 31.1
T_LOOK0, T_LOOK1, T_UP = 31.7, 32.6, 33.34
X_DU_B = -700.0


def bus_wall():
    def mk():
        w, h = 2800, 1600                     # x -1400..1400, y -1600..0
        im = Image.new("RGBA", (w, h), (0, 0, 0, 255))
        d = ImageDraw.Draw(im)
        BG.wall_grad(d, 0, 0, w, h, (226, 230, 236), (200, 206, 214))
        d.rectangle([0, 1000, w, h], fill=(60, 110, 170))
        for x in range(0, w, 30):
            d.line([(x, 1000), (x, h)], fill=(50, 96, 150), width=2)
        a = None
        wins = []
        for x in range(90, 1900, 340):
            wins.append((x, 380, x + 300, 860))
        for x0, y0, x1, y1 in wins:
            d.rounded_rectangle([x0 - 14, y0 - 14, x1 + 14, y1 + 14], radius=30, fill=(80, 84, 96), outline=OUT,
                                width=6)
        dx0, dx1 = int(X_BDOOR0 + 1400), int(X_BDOOR1 + 1400)
        d.rectangle([dx0 - 20, 260, dx1 + 20, h], fill=(80, 84, 96), outline=OUT, width=6)
        # Haltestangen-Schild
        d.rounded_rectangle([2300, 300, 2700, 420], radius=16, fill=(250, 200, 40), outline=OUT, width=5)
        d.text((2330, 312), "LINIE 7", font=font("anton", 80), fill=(30, 30, 36))
        a = np.asarray(im).copy()
        for x0, y0, x1, y1 in wins:
            a[y0:y1, x0:x1, 3] = 0
        a[280:h, dx0:dx1, 3] = 0
        return tx(Image.fromarray(a))
    return static("buswall", mk)


def city_tex():
    def mk():
        w, h = 5200, 1400
        im = Image.new("RGBA", (w, h), (0, 0, 0, 255))
        d = ImageDraw.Draw(im)
        BG.wall_grad(d, 0, 0, w, 900, (110, 170, 240), (210, 232, 250))
        r = np.random.default_rng(3)
        x = 0
        while x < w:
            bw, bh = int(r.uniform(260, 520)), int(r.uniform(400, 900))
            col = tuple(int(c) for c in r.choice([(214, 120, 90), (230, 200, 150), (150, 170, 200), (200, 150, 170),
                                                  (180, 200, 150)]))
            d.rectangle([x, 1100 - bh, x + bw, 1100], fill=col, outline=OUT, width=6)
            for wy in range(1100 - bh + 50, 1050, 110):
                for wx in range(x + 40, x + bw - 60, 100):
                    d.rectangle([wx, wy, wx + 50, wy + 60], fill=(250, 240, 200), outline=OUT, width=3)
            x += bw + int(r.uniform(20, 120))
        d.rectangle([0, 1100, w, h], fill=(120, 120, 126))
        for xx in range(0, w, 300):
            d.rectangle([xx, 1230, xx + 160, 1250], fill=(240, 240, 240))
        return E.pyramid(tx(im))
    return static("city", mk)


def bus_floor():
    def mk():
        im = Image.new("RGBA", (2800, 1600), (90, 92, 100, 255))
        d = ImageDraw.Draw(im)
        for y in range(0, 1600, 40):
            d.line([(0, y), (2800, y)], fill=(74, 76, 84), width=6)
        d.rectangle([0, 1440, 2800, 1480], fill=(250, 200, 40))
        return E.pyramid(tx(im))
    return static("bfloor2", mk)


def bench_front():
    def mk():
        im = Image.new("RGBA", (1800, 240), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        for k in range(7):
            x0 = k * 200 + 40
            d.rounded_rectangle([x0, 0, x0 + 190, 70], radius=14, fill=(40, 70, 150), outline=OUT, width=5)
            for j in range(0, 190, 24):
                d.line([(x0 + j, 8), (x0 + j + 12, 62)], fill=(230, 80, 80), width=4)
        d.rectangle([40, 70, 1440, 230], fill=(70, 74, 84), outline=OUT, width=5)
        return tx(im)
    return static("benchf", mk)


def pole_tex():
    def mk():
        im = Image.new("RGBA", (40, 1600), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rectangle([8, 0, 32, 1599], fill=(250, 200, 40), outline=OUT, width=4)
        d.line([(15, 0), (15, 1599)], fill=(255, 240, 160), width=4)
        return tx(im)
    return static("pole", mk)


def bus_speed(T):
    """Geschwindigkeit der Stadt hinter den Fenstern (px/s)."""
    if T < 29.0:
        return 900.0
    if T < 29.8:
        return 900.0 * (1 - seg(T, 29.0, 29.8))
    if T < 34.4:
        return 0.0
    return 900.0 * ease_io(seg(T, 34.4, 35.4))


def city_x(T):
    # Integral der Geschwindigkeit
    x = 0.0
    t = T_BUS
    while t < T:
        x += bus_speed(t) / FPS
        t += 1 / FPS
    return x


def bus_cam(T):
    tilt = 0.0
    if T_ENTER1 - 0.1 <= T < T_ENTER1 + 0.9:
        tilt = 0.06 * math.sin(seg(T, T_ENTER1 - 0.1, T_ENTER1 + 0.9) * math.pi) * \
            math.exp(-seg(T, T_ENTER1 - 0.1, T_ENTER1 + 0.9) * 1.5)
    shake = math.sin(T * 23) * 0.004 * (bus_speed(T) / 900)
    if T < 29.6:
        k = ease_io(seg(T, T_BUS, 29.6))
        return Cam.orbit((lerp(-300, -100, k), -520, 1500), lerp(1900, 1600, k), lerp(-0.25, 0.05, k), 0.08 + shake,
                         1050, roll=tilt)
    if T < T_UP - 0.1:
        k = ease_io(seg(T, 29.6, 30.6))
        k2 = ease_io(seg(T, 31.5, 32.0))
        return Cam.orbit((lerp(-100, 560, k) - 200 * k2, lerp(-520, -560, k), lerp(1500, 1450, k)),
                         lerp(1600, 980, k) + 200 * k2, lerp(0.05, 0.15, k), 0.06 + shake, 1050, roll=tilt)
    k = ease_out(seg(T, T_UP - 0.1, T_UP + 0.3), 3)
    k2 = seg(T, T_UP + 0.3, 35.1)
    return Cam.orbit((lerp(360, -100, k), -560, 1500), lerp(1180, 1900, k) + 120 * k2, lerp(0.15, -0.05, k),
                     0.06 + shake, 1050)


def sc_bus(T):
    cam = bus_cam(T)
    sc = new_scene(cam, (cam.to_cam((0, -400, 1500))[2], 5.0, 6.0))
    cx = city_x(T)
    ct = city_tex()
    sc.planes.append(lambda b: E.plane(b, cam, ct, (-2600 - (cx % 2600) * 1.0, -1400 * 1.0 + 100, ZB + 700),
                                       (1.0, 0, 0), (0, 1.0, 0), dof=sc.dof))
    sc.add(ZB, lambda b: E.quad3d(b, cam, bus_wall(), [(-1400, -1600, ZB), (1400, -1600, ZB), (1400, 0, ZB),
                                                       (-1400, 0, ZB)], sc.coc(ZB)))
    sc.planes.append(lambda b: E.plane(b, cam, bus_floor(), (-1400, 0, ZB), (1, 0, 0), (0, 0, -1), dof=sc.dof))
    # Tür (zwei Flügel schieben auf)
    op = ease_io(seg(T, T_DOOR_O, T_DOOR_O + 0.4)) * (1 - ease_io(seg(T, 34.0, 34.4)))
    lw = (X_BDOOR1 - X_BDOOR0) / 2
    for sgn in (-1, 1):
        x0 = (X_BDOOR0 if sgn < 0 else X_BDOOR0 + lw) + sgn * lw * 0.95 * op
        sc.add(ZB + 5, lambda b, x0=x0: E.quad3d(b, cam, DC.door_leaf_tex(), [(x0, -1320, ZB + 5), (x0 + lw, -1320,
                                                                                                    ZB + 5),
                                                                              (x0 + lw, 0, ZB + 5), (x0, 0, ZB + 5)],
                                                 sc.coc(ZB)))
    box3d(sc, cam, -900, 540, -230, 0, Z_BENCH - 60, ZB - 20, bench_front(), solid((40, 70, 150)), None,
          sc.coc(Z_BENCH))
    for x in (-960.0, 500.0, -300.0):
        prop(sc, pole_tex(), (20, 1600), (x, 0, 1450), scale=1.0, yaw=0.0, follow=0.0)
    up = ease_out(seg(T, T_UP, T_UP + 0.25), 2.5)
    for i, (sp, x) in enumerate(zip(SEATED, X_SEATS)):
        stand = up > 0.5
        look = (0, 0.1)
        if T_ENTER0 < T < T_UP:
            look = (1, 0)
        if T >= T_LOOK0 and T < T_UP:
            look = (1, 0.2)
        mood = "o" if T > T_ENTER1 else ("smile" if i % 3 == 0 else "flat")
        if T > T_LOOK0:
            mood = "o"
        jump = -60 * math.sin(seg(T, T_UP, T_UP + 0.35) * math.pi)
        p = BG.idle(T, 40 + i, sit=not stand, gaze=look, mouth=mood, brows="raised" if T > T_ENTER1 else "normal",
                    la=(30, -60) if not stand else (6, -8), ra=(30, -60) if not stand else (6, -8))
        z = Z_BENCH if not stand else Z_BENCH - 120 + 60 * (i % 2)
        actor(sc, sp, p, (x, (-105 if not stand else 0) + jump * (1 if stand else 0), z), k=0.95, light=LT_DAY,
              name=f"p{i}", shadow=0 if not stand else 0.35, thick=0, zbias=-450)
        if stand and T > T_UP + 0.5 and i < 4:
            pass
    # du: steht an der Stange, setzt sich später
    sit_du = T >= 34.3
    dk = ease_io(seg(T, 33.9, 34.3))
    dx = lerp(X_DU_B, X_SEATS[1], dk)
    dp = BG.idle(T, 1, sit=sit_du, gaze=(1, 0) if T < 34.3 else (0, 0), mouth="o" if 30.4 < T < 32.6 else
                 ("grin" if T > 33.5 else "flat"), brows="raised" if 30.4 < T < 33.0 else "normal",
                 ra=(150, -150) if not sit_du else (30, -60), la=(6, -8) if not sit_du else (30, -60),
                 walk=(T * 2.5) % 1 if 33.9 < T < 34.3 else 0)
    actor(sc, DU, dp, (dx, -105 if sit_du else 0, Z_BENCH if sit_du else 1400), k=1.0, light=LT_DAY, name="du",
          shadow=0 if sit_du else 0.4, thick=0 if sit_du else 9.0, zbias=-450 if sit_du else 0)
    # Agit steigt ein
    if T >= T_ENTER0 - 0.1:
        k = ease_io(seg(T, T_ENTER0, T_ENTER1))
        ax, az = lerp((X_BDOOR0 + X_BDOOR1) / 2, 560, k), lerp(ZB + 300, 1450, k)
        look = (0, 0.1)
        if T_LOOK0 <= T < T_LOOK1:
            ph = seg(T, T_LOOK0, T_LOOK1)
            look = (-1 if ph < 0.5 else 1, 0)
        sq = 0.0
        if T_ENTER1 - 0.1 <= T < T_ENTER1 + 0.3:
            sq = 0.06 * math.sin(seg(T, T_ENTER1 - 0.1, T_ENTER1 + 0.3) * math.pi)
        ap = BG.idle(T, 6, gaze=look, mouth="flat" if T < T_UP + 0.4 else "smile", brows="normal",
                     walk=(T * 2.0) % 1 if 0 < k < 1 else 0, la=(15, -15), ra=(15, -15))
        actor(sc, KAB, ap, (ax, 0, az), k=1.0, light=LT_DAY, name="kab", shadow=0.5, squash=sq)
    buf = sc.render()
    out = E.finish(buf, int(T * 30), warm=(0.02, 0.01, -0.01), bloom=0.15, bg=(200, 206, 214))
    if T < T_BUS + 0.3:
        out = E.hblur(out, 260 * (1 - seg(T, T_BUS, T_BUS + 0.3)) ** 2)
    if T_UP <= T < T_UP + 0.3:
        out = E.zoom_blur(out, 0.12 * (1 - seg(T, T_UP, T_UP + 0.3)))
    if T > T_LIKE - 0.3:
        out = E.hblur(out, 260 * seg(T, T_LIKE - 0.3, T_LIKE) ** 2)
    return out


# ================================================================== Like-Herz über dem Schulhof
T_LIKE, T_YARD = 35.1, 38.55
T_PRESS = 37.58


def sc_like(T):
    k = ease_io(seg(T, T_LIKE, T_YARD))
    cam = Cam.orbit((0, -300, 1500), lerp(2600, 2300, k), lerp(-0.5, 0.0, k), lerp(0.55, 0.45, k), 1150)
    sc = new_scene(cam, None)
    DC.yard_env(sc, cam)
    for i, ((x, z), sp) in enumerate(zip(D.CROWD, KIDS)):
        actor(sc, sp, BG.idle(T, 20 + i, walk=(T * 1.5 + i * 0.3) % 1), (x + math.sin(T + i) * 200, 0, z),
              k=0.95, light=LT_DAY, name=f"k{i}", follow=0.4, yaw=0.0)
    buf = sc.render()
    hc = cam.C + cam.fwd() * 1000 + cam.R.T @ np.array([0, -180, 0])
    pop = ease_out(seg(T, T_LIKE + 0.1, T_LIKE + 0.5), 2.5)
    th = (T - T_LIKE) * 2.6 if T < T_PRESS - 0.35 else lerp((T_PRESS - 0.35 - T_LIKE) * 2.6, 2 * math.pi,
                                                            ease_out(seg(T, T_PRESS - 0.35, T_PRESS), 2))
    if T >= T_PRESS:
        th = 0.0
    sq = 1.0
    if T_PRESS <= T < T_PRESS + 0.35:
        sq = 1 - 0.25 * math.sin(seg(T, T_PRESS, T_PRESS + 0.35) * math.pi)
    size = 560 * pop * (1 + 0.15 * math.exp(-(T - T_PRESS) * 5) * (T >= T_PRESS)) * \
        (1 - seg(T, T_YARD - 0.4, T_YARD))
    if size > 5:
        coin(buf, cam, DC.heart_tex(), DC.heart_tex(True), hc, size, th, depth=70, scale_y=sq)
    if T >= T_PRESS:
        E.confetti3d(buf, cam, static("hconf", lambda: E.make_confetti(
            120, tuple(hc), 120, 900, T_PRESS, 21, cols=[(240, 40, 60), (255, 150, 160), (255, 255, 255),
                                                          (255, 210, 40)])), T)
        a = seg(T, T_PRESS, T_PRESS + 0.2) * (1 - seg(T, T_PRESS + 0.8, T_PRESS + 1.1))
        pc = hc + cam.R.T @ np.array([260, -300 - 200 * seg(T, T_PRESS, T_PRESS + 1.1), 0])
        sz = 160
        rr, uu = cam.R.T @ np.array([1.0, 0, 0]), cam.R.T @ np.array([0, 1.0, 0])
        E.quad3d(buf, cam, DC.plus_tex(), [pc - rr * sz - uu * sz * 0.53, pc + rr * sz - uu * sz * 0.53,
                                           pc + rr * sz + uu * sz * 0.53, pc - rr * sz + uu * sz * 0.53], 0, a)
        p_, _ = cam.proj(hc)
        E.glow(buf, p_[0], p_[1], 700, (255, 120, 140), 0.6 * math.exp(-(T - T_PRESS) * 4))
    out = E.finish(buf, int(T * 30), warm=(0.03, 0.015, -0.02), bloom=0.2, bg=(110, 170, 232))
    if T < T_LIKE + 0.3:
        out = E.hblur(out, 260 * (1 - seg(T, T_LIKE, T_LIKE + 0.3)) ** 2)
    if T > T_YARD - 0.3:
        k = seg(T, T_YARD - 0.3, T_YARD)
        out = E.zoom_blur(out, 0.3 * k * k)
    return out


# ================================================================== Schulhof: Ball weg, Bauch-Tipp
X_DU_Y, Z_DU_Y = -380.0, 1330.0
X_KB_Y, Z_KB_Y = -680.0, 1420.0
X_BIG, Z_BIG = 60.0, 1300.0
X_B2, Z_B2 = 330.0, 1400.0
T_GRAB = 41.75
T_TAP0, T_TAP = 48.55, 49.18
T_SIT0, T_SIT1 = 50.0, 50.8
T_LAPSE0, T_LAPSE1 = 51.5, 53.9
T_BALLBACK, T_BROT = 55.6, 57.2
YC2 = [(-760, 2050), (-430, 2230), (420, 2350), (-1250, 1900), (900, 2100), (700, 2550)]


def ball_tex(col=(240, 120, 40)):
    def mk():
        im = Image.new("RGBA", (120, 120), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.ellipse([6, 6, 114, 114], fill=col, outline=OUT, width=6)
        d.arc([6, 6, 114, 114], 200, 340, fill=OUT, width=4)
        d.line([(60, 6), (60, 114)], fill=OUT, width=4)
        d.arc([-40, 6, 70, 114], 300, 60, fill=OUT, width=4)
        d.arc([50, 6, 160, 114], 120, 240, fill=OUT, width=4)
        d.ellipse([28, 24, 50, 40], fill=(255, 255, 255, 140))
        return tx(im)
    return static(("ball", col), mk)


def brot_tex():
    def mk():
        im = Image.new("RGBA", (160, 110), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([6, 40, 154, 104], radius=20, fill=(214, 160, 90), outline=OUT, width=5)
        d.rectangle([12, 30, 148, 48], fill=(90, 180, 80), outline=OUT, width=3)
        d.rounded_rectangle([6, 6, 154, 40], radius=20, fill=(224, 172, 100), outline=OUT, width=5)
        return tx(im)
    return static("brot", mk)


def ybench_tex():
    def mk():
        im = Image.new("RGBA", (520, 260), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rectangle([10, 20, 510, 60], fill=(170, 120, 70), outline=OUT, width=6)
        d.rectangle([10, 70, 510, 110], fill=(170, 120, 70), outline=OUT, width=6)
        d.rectangle([0, 140, 520, 170], fill=(190, 140, 84), outline=OUT, width=6)
        for x in (40, 450):
            d.rectangle([x, 20, x + 30, 258], fill=(70, 74, 84), outline=OUT, width=4)
        return tx(im)
    return static("ybench", mk)


def stunde_tex(n):
    def mk():
        im = Image.new("RGBA", (520, 200), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([6, 6, 514, 194], radius=30, fill=(30, 30, 40), outline=OUT, width=8)
        d.rounded_rectangle([24, 24, 496, 176], radius=18, fill=(14, 12, 16))
        s = f"{n}. STUNDE"
        f = font("anton", 110)
        tw = d.textlength(s, font=f)
        d.text((260 - tw / 2, 30), s, font=f, fill=(255, 214, 50) if n < 6 else (255, 80, 60))
        return tx(im)
    return static(("std", n), mk)


def lapse_stunde(T):
    k = seg(T, T_LAPSE0 + 0.3, T_LAPSE1 - 0.2)
    return 3 + min(3, int(k * 3.999))


def yard_cam(T):
    if T < 40.0:
        k = ease_out(seg(T, T_YARD, 40.0), 2.5)
        return Cam.orbit((-200, -350, 1350), lerp(2300, 1350, k), lerp(0.0, -0.1, k), lerp(0.45, 0.08, k), 1100)
    if T < 45.6:
        k = ease_io(seg(T, 41.0, 42.0))
        k2 = ease_io(seg(T, 42.5, 43.0))
        return Cam.orbit((lerp(-200, -150, k) + 150 * k2, -420, 1340), lerp(1350, 1150, k) - 250 * k2,
                         lerp(-0.1, 0.0, k) + 0.15 * k2, 0.05, 1100)
    if T < T_TAP0:
        k = ease_out(seg(T, 45.6, 46.0), 3)
        return Cam.orbit((lerp(0, X_KB_Y + 80, k), lerp(-420, -560, k), lerp(1340, Z_KB_Y, k)),
                         lerp(900, 700, k) - 60 * seg(T, 46.0, T_TAP0), lerp(0.15, -0.35, k), 0.03, 1100)
    if T < T_SIT1 + 0.6:
        k = ease_io(seg(T, T_TAP0, T_TAP0 + 0.4))
        k2 = ease_io(seg(T, T_TAP + 0.3, T_SIT1))
        return Cam.orbit((lerp(X_KB_Y + 80, (X_KB_Y + X_BIG) / 2 + 60, k), lerp(-560, -420, k) + 100 * k2,
                          lerp(Z_KB_Y, 1330, k)), lerp(640, 720, k) + 150 * k2, lerp(-0.35, 0.35, k), 0.04, 1100)
    if T < T_LAPSE1 + 0.2:
        k = ease_io(seg(T, T_SIT1 + 0.6, T_LAPSE0 + 0.4))
        return Cam.orbit((lerp(-100, X_BIG, k), lerp(-320, -250, k), 1330), lerp(870, 1250, k), lerp(0.35, 0.05, k),
                         lerp(0.04, 0.12, k), 1100)
    k = ease_io(seg(T, T_LAPSE1 + 0.2, 54.8))
    k2 = seg(T, 54.8, 58.7)
    return Cam.orbit((lerp(X_BIG, -250, k), lerp(-250, -420, k), 1350), lerp(1250, 1000, k) - 120 * k2,
                     lerp(0.05, -0.2, k) + 0.1 * k2, lerp(0.12, 0.05, k), 1100)


def sc_yard(T):
    cam = yard_cam(T)
    lapse = T_LAPSE0 <= T < T_LAPSE1
    sc = new_scene(cam, (cam.to_cam((0, -400, 1350))[2], 6.0, 7.0))
    DC.yard_env(sc, cam)
    # Publikum (im Zeitraffer laufen alle schnell vorbei)
    for i, ((x, z), sp) in enumerate(zip(YC2, KIDS)):
        if lapse:
            ph = ((T - T_LAPSE0) * 1.6 + i * 0.37) % 1
            xx = lerp(-1700, 1700, ph) * (1 if i % 2 else -1)
            actor(sc, sp, BG.idle(T, 20 + i, walk=(T * 6 + i) % 1), (xx, 0, z - 300), k=0.95, light=LT_DAY,
                  name=f"kid{i}", follow=0.4, yaw=0.0, extra_sigma=2.0)
        else:
            look = (1 if x < X_BIG else -1, 0)
            mood = "o" if T > T_TAP else "flat"
            actor(sc, sp, BG.idle(T, 20 + i, mouth=mood, gaze=look, brows="raised" if T > T_TAP else "normal"),
                  (x, 0, z), k=0.95, light=LT_DAY, name=f"kid{i}", follow=0.4, yaw=0.0)
    # du mit Ball
    has_ball = T < T_GRAB or T >= T_BALLBACK + 0.3
    dp = BG.idle(T, 1, gaze=(1, 0), mouth="o" if T_GRAB < T < 45.0 else ("grin" if T > 54.5 else "flat"),
                 brows="raised" if T_GRAB < T < 45.0 else "normal",
                 la=(40, -70) if has_ball else (6, -8), ra=(40, -70) if has_ball else (6, -8))
    if T >= T_BROT + 0.3:
        dp["ra"] = (60, -90)
    actor(sc, DU, dp, (X_DU_Y, 0, Z_DU_Y), k=1.0, light=LT_DAY, name="du")
    hd = (np.array(sc.hands["du"]["L"]) + np.array(sc.hands["du"]["R"])) / 2
    # Agit
    tap = 0.0
    if T_TAP0 <= T < T_TAP + 0.5:
        tap = ease_io(seg(T, T_TAP0, T_TAP)) * (1 - ease_io(seg(T, T_TAP + 0.15, T_TAP + 0.5)))
    step = ease_io(seg(T, 47.2, 47.9))
    ax = lerp(X_KB_Y, X_BIG - 270, step)
    az = lerp(Z_KB_Y, Z_BIG + 20, step)
    ra = (lerp(15, 88, tap), lerp(-15, -5, tap))
    ap = BG.idle(T, 6, gaze=(1, 0.05), mouth="flat" if T < 54.0 else "smile", brows="normal",
                 ra=ra, la=(15, -15), walk=(T * 2.2) % 1 if 47.2 < T < 47.9 else 0)
    actor(sc, KAB, ap, (ax, 0, az), k=1.0, light=LT_DAY, name="kab", shadow=0.55)
    # Der Große: nimmt den Ball, lacht, sitzt
    walk_in = ease_io(seg(T, 40.1, 41.3))
    bx = lerp(X_BIG + 1100, X_BIG, walk_in)
    sit = T >= T_SIT0 + 0.4
    sinking = seg(T, T_SIT0, T_SIT1)
    laugh = 42.6 < T < 45.1
    hit = T >= T_TAP
    bla = (60, -60) if (T_GRAB - 0.3 < T < 45.2) else (6, -8)
    if T_GRAB - 0.3 < T < T_GRAB:
        bla = (lerp(6, 90, seg(T, T_GRAB - 0.3, T_GRAB)), -10)
    bp = BG.idle(T, 8, sit=sit, gaze=(-1, 0.1) if not hit else (0, 0.3),
                 mouth="o" if hit else ("open" if laugh and (T * 7) % 1 < 0.5 else "grin"),
                 brows="sad" if T > T_SIT0 else ("raised" if hit else "angry"),
                 la=bla if not hit else (20, -40), ra=(6, -8) if not hit else (20, -40),
                 walk=(T * 2.2) % 1 if 40.1 < T < 41.3 else 0, blink=False if hit else BG.blink(T, 8))
    bsq = 0.06 * math.sin(T * 30) if laugh else 0.0
    if T_TAP <= T < T_TAP + 0.25:
        bsq = -0.12 * math.sin(seg(T, T_TAP, T_TAP + 0.25) * math.pi)
    by = 0.0
    if sit:
        by = -100.0
    prop(sc, ybench_tex(), (260, 258), (X_BIG, 0, Z_BIG + 70), scale=0.95, shadow=0.3, sw=480)
    if T_SIT0 <= T < T_SIT1:
        bsq = -0.1 * sinking
    actor(sc, BIG, bp, (bx, by, Z_BIG), k=1.0, squash=bsq, light=LT_DAY, name="big", shadow=0.5 if not sit else 0.3)
    if not has_ball:
        if T < T_BALLBACK:
            if T < T_TAP:
                bh = sc.hands["big"]["L"]
                prop(sc, ball_tex(), (60, 60), (bh[0], bh[1] - 40, bh[2] - 10), scale=1.1, zbias=-6)
            elif T < T_SIT0:
                # Ball fällt runter, rollt weg
                k = seg(T, T_TAP, T_TAP + 0.5)
                prop(sc, ball_tex(), (60, 120), (bx + 120 + 400 * k, -300 * (1 - k) ** 2 * (1 - k), Z_BIG - 40),
                     scale=1.1)
            else:
                prop(sc, ball_tex(), (60, 120), (bx + 520, 0, Z_BIG - 40), scale=1.1)
    if sit:
        # Schweißtropfen
        prop(sc, static("sweat", sweat_tex), (20, 0), (bx + 70, -480 + 40 * seg(T, T_SIT1, T_SIT1 + 0.6),
                                                       Z_BIG - 40), scale=1.0, zbias=-5)
    # der andere (B2): kommt mit, gibt Ball + Pausenbrot zurück
    if T >= 40.0:
        walk2 = ease_io(seg(T, 40.2, 41.4))
        give = ease_io(seg(T, 54.6, 55.4))
        x2 = lerp(X_B2 + 1100, X_B2, walk2)
        x2 = lerp(x2, X_DU_Y + 260, give)
        z2 = lerp(Z_B2, Z_DU_Y + 20, give)
        p2 = BG.idle(T, 51, gaze=(-1, 0), mouth="grin" if T < T_TAP else ("o" if T < 54.0 else "teeth"),
                     brows="angry" if T < T_TAP else "sad",
                     walk=(T * 2.4) % 1 if (0 < walk2 < 1 or 0 < give < 1) else 0,
                     la=(70, -40) if T_BALLBACK - 0.4 < T < T_BALLBACK + 0.4 or T_BROT - 0.4 < T < T_BROT + 0.4
                     else (6, -8))
        actor(sc, B2, p2, (x2, 0, z2), k=0.95, light=LT_DAY, name="b2", shadow=0.45)
        h2 = sc.hands["b2"]["L"]
        if T_SIT1 < T < T_BALLBACK:
            if T < 54.0:
                pass
            else:
                prop(sc, ball_tex(), (60, 60), (h2[0], h2[1] - 30, h2[2] - 10), scale=1.1, zbias=-6)
        if T_BALLBACK - 0.1 <= T < T_BROT:
            pass
        if 56.4 <= T < T_BROT:
            prop(sc, brot_tex(), (80, 55), (h2[0], h2[1] - 20, h2[2] - 10), scale=0.9, zbias=-6)
    if has_ball:
        prop(sc, ball_tex(), (60, 60), (hd[0], hd[1] - 30, hd[2] - 12), scale=1.1, zbias=-6)
    if T >= T_BROT:
        hr = sc.hands["du"]["R"]
        prop(sc, brot_tex(), (80, 55), (hr[0] + 10, hr[1] - 20, hr[2] - 14), scale=0.9, zbias=-7)
    buf = sc.render()
    # Bauch-Tipp: kleiner Kontakt, riesige Druckwelle
    if T_TAP <= T < T_TAP + 1.0:
        age = T - T_TAP
        hp = sc.hands["kab"]["R"]
        p_, z_ = cam.proj(hp)
        if z_ > 50:
            E.glow(buf, p_[0], p_[1], 160, (255, 250, 220), 0.6 * math.exp(-age * 5))
            g = np.zeros((H, W, 3), np.float32)
            for j in range(3):
                rr = int(30 + 1100 * ease_out(seg(age, j * 0.08, 0.7 + j * 0.08), 2))
                cv2.circle(g, (int(p_[0]), int(p_[1])), rr, (1, 1, 1), 8)
            buf[..., :3] += cv2.GaussianBlur(g, (0, 0), 3) * 0.3 * (1 - seg(age, 0.1, 0.9))
    # Stundenanzeige im Zeitraffer
    if T_LAPSE0 + 0.2 <= T < T_LAPSE1 + 0.5:
        n = lapse_stunde(T)
        a = seg(T, T_LAPSE0 + 0.2, T_LAPSE0 + 0.4) * (1 - seg(T, T_LAPSE1 + 0.2, T_LAPSE1 + 0.5))
        rr = cam.R.T @ np.array([1.0, 0, 0])
        uu = cam.R.T @ np.array([0, 1.0, 0])
        c = cam.C + cam.fwd() * 1000 + uu * -620
        per = (T_LAPSE1 - T_LAPSE0 - 0.5) / 4
        ph = ((T - T_LAPSE0 - 0.3) % per) / per
        sz = 210 * (1 + 0.2 * math.exp(-ph * 8))
        E.quad3d(buf, cam, stunde_tex(n), [c - rr * sz - uu * sz * 0.385, c + rr * sz - uu * sz * 0.385,
                                            c + rr * sz + uu * sz * 0.385, c - rr * sz + uu * sz * 0.385], 0, a)
    sat = 1.0
    if lapse:
        sat = 0.85
    out = E.finish(buf, int(T * 30), warm=(0.03, 0.015, -0.02), bloom=0.18, sat=sat, bg=(110, 170, 232))
    if lapse:
        # Licht wandert: Tag -> Nachmittag
        k = seg(T, T_LAPSE0, T_LAPSE1)
        tint = np.array([1.0, 0.85, 0.7], np.float32)
        out = out * (1 - 0.25 * math.sin(k * math.pi)) + out * tint * 0.25 * math.sin(k * math.pi)
        flick = 0.04 * math.sin(T * 40)
        out = np.clip(out * (1 + flick), 0, 1)
    if T < T_YARD + 0.3:
        k = 1 - seg(T, T_YARD, T_YARD + 0.3)
        out = E.zoom_blur(out, 0.3 * k * k)
    if 45.6 <= T < 45.9:
        out = E.hblur(out, 200 * (1 - seg(T, 45.6, 45.9)))
    if T_TAP <= T < T_TAP + 0.06:
        out = out + (1 - out) * 0.3
    if T_TAP <= T < T_TAP + 0.6:
        a = 20 * (1 - seg(T, T_TAP, T_TAP + 0.6))
        out = E.shift(out, math.sin(T * 90) * a, math.cos(T * 77) * a, 0, 1.02)
    if T_LAPSE0 <= T < T_LAPSE0 + 0.25:
        out = E.hblur(out, 200 * math.sin(seg(T, T_LAPSE0, T_LAPSE0 + 0.25) * math.pi))
    if T > T_GYM - 0.3:
        out = E.hblur(out, 260 * seg(T, T_GYM - 0.3, T_GYM) ** 2)
    return out


# ================================================================== Turnhalle: Völkerball durch die Wand
T_GYM = 58.7
ZG = 2300.0
T_THROW0, T_THROW, T_HIT = 62.5, 63.0, 63.35
HOLE = (420.0, -760.0)              # Loch in der Wand (x, y)
X_KB_G, Z_KB_G = -120.0, 1250.0


def gym_wall(hole):
    def mk():
        w, h = 3200, 1700                     # x -1600..1600, y -1700..0
        im = Image.new("RGBA", (w, h), (0, 0, 0, 255))
        d = ImageDraw.Draw(im)
        BG.wall_grad(d, 0, 0, w, h, (236, 228, 214), (214, 204, 188))
        for y in range(0, 1100, 70):
            d.line([(0, y), (w, y)], fill=(222, 212, 196), width=3)
        d.rectangle([0, 1100, w, h], fill=(200, 160, 110))
        for x in range(0, w, 40):
            d.line([(x, 1100), (x, h)], fill=(180, 140, 94), width=3)
        for x in range(100, w, 500):
            d.rectangle([x, 120, x + 360, 330], fill=(150, 200, 240), outline=OUT, width=6)
            for k in range(1, 4):
                d.line([(x + k * 90, 120), (x + k * 90, 330)], fill=(60, 70, 90), width=5)
        # Matten + Sprossenwand
        for k, col in enumerate(((60, 110, 190), (60, 110, 190), (230, 80, 70))):
            d.rounded_rectangle([200 + k * 230, 1200, 400 + k * 230, 1690], radius=20, fill=col, outline=OUT, width=6)
        sx = 2500
        for k in range(6):
            d.rectangle([sx + k * 90, 500, sx + k * 90 + 16, 1690], fill=(190, 140, 80), outline=OUT, width=3)
        for y in range(540, 1690, 70):
            d.line([(sx, y), (sx + 466, y)], fill=(170, 120, 70), width=10)
        # Basketballkorb
        d.rectangle([1380, 380, 1820, 660], fill=(250, 250, 250), outline=OUT, width=8)
        d.rectangle([1520, 500, 1680, 620], outline=(230, 80, 50), width=6)
        if hole:
            cx, cy = int(HOLE[0] + 1600), int(HOLE[1] + 1700)
            r = np.random.default_rng(9)
            pts = []
            for i in range(26):
                a = i / 26 * 2 * math.pi
                rad = 230 * r.uniform(0.75, 1.15)
                pts.append((cx + math.cos(a) * rad, cy + math.sin(a) * rad))
            d.polygon(pts, fill=(255, 0, 255))
            d.line(pts + [pts[0]], fill=(90, 70, 60), width=26)
            for i in range(10):
                a = r.uniform(0, 2 * math.pi)
                p0 = (cx + math.cos(a) * 240, cy + math.sin(a) * 240)
                p1 = (cx + math.cos(a) * r.uniform(320, 420), cy + math.sin(a) * r.uniform(320, 420))
                d.line([p0, p1], fill=(110, 90, 80), width=6)
            a = np.asarray(im).copy()
            m = (a[..., 0] == 255) & (a[..., 1] == 0) & (a[..., 2] == 255)
            a[m, 3] = 0
            im = Image.fromarray(a)
        return E.pyramid(tx(im))
    return static(("gwall", hole), mk)


def gym_floor():
    def mk():
        im = Image.new("RGBA", (3200, 2400), (0, 0, 0, 255))
        d = ImageDraw.Draw(im)
        BG.floor_planks(d, 0, 3200, 0, 2400, (214, 170, 110), (222, 178, 118), (190, 146, 92))
        d.line([(0, 1200), (3200, 1200)], fill=(240, 240, 240), width=14)
        d.ellipse([1300, 900, 1900, 1500], outline=(230, 70, 60), width=14)
        d.rectangle([200, 200, 3000, 2200], outline=(60, 110, 190), width=14)
        return E.pyramid(tx(im))
    return static("gfloor", mk)


def outside_day():
    def mk():
        im = Image.new("RGBA", (1600, 1200), (0, 0, 0, 255))
        d = ImageDraw.Draw(im)
        BG.wall_grad(d, 0, 0, 1600, 900, (90, 160, 236), (210, 232, 250))
        d.ellipse([1000, 140, 1200, 340], fill=(255, 240, 160))
        for x in range(0, 1600, 220):
            d.ellipse([x - 40, 640, x + 220, 960], fill=(70, 150, 80), outline=OUT, width=6)
        d.rectangle([0, 900, 1600, 1200], fill=(110, 180, 90))
        return tx(im)
    return static("outday", mk)


def whistle_tex():
    def mk():
        im = Image.new("RGBA", (90, 60), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.ellipse([30, 14, 86, 56], fill=(230, 230, 236), outline=OUT, width=4)
        d.rectangle([4, 20, 46, 40], fill=(230, 230, 236), outline=OUT, width=4)
        return tx(im)
    return static("whistle", mk)


GYM_KIDS = [(-760, 1500), (-560, 1620), (-980, 1700), (520, 1500), (760, 1650), (960, 1520)]


def ball_pos(T, hand):
    """Ball: in der Hand -> fliegt zur Wand -> weg."""
    if T < T_THROW:
        return np.array(hand) + np.array([0, -30, -10])
    k = seg(T, T_THROW, T_HIT)
    p0 = np.array(hand)
    p1 = np.array([HOLE[0], HOLE[1], ZG])
    return p0 + (p1 - p0) * k


def gym_cam(T):
    if T < 60.0:
        k = ease_out(seg(T, T_GYM, 60.0), 2.5)
        return Cam.orbit((0, -450, 1500), lerp(2300, 1700, k), lerp(-0.3, 0.0, k), lerp(0.3, 0.1, k), 1100)
    if T < 61.6:
        k = ease_io(seg(T, 60.0, 60.5))
        return Cam.orbit((lerp(0, -500, k), -500, lerp(1500, 1300, k)), lerp(1700, 900, k), lerp(0.0, -0.25, k),
                         0.05, 1100)
    if T < T_THROW:
        k = ease_io(seg(T, 61.6, 62.2))
        k2 = seg(T, 62.2, T_THROW)
        return Cam.orbit((lerp(-500, X_KB_G, k), lerp(-500, -560, k), lerp(1300, Z_KB_G, k)),
                         lerp(900, 700, k) - 60 * k2, lerp(-0.25, -0.45, k), 0.02, 1100)
    if T < T_HIT + 0.9:
        # folgt dem Ball zur Wand
        k = ease_io(seg(T, T_THROW, T_HIT + 0.2))
        return Cam.orbit((lerp(X_KB_G, HOLE[0], k), lerp(-560, HOLE[1] + 100, k), lerp(Z_KB_G, ZG - 200, k)),
                         lerp(700, 1400, k), lerp(-0.45, -0.1, k), lerp(0.02, 0.05, k), 1100)
    k = ease_io(seg(T, T_HIT + 0.9, 64.9))
    k2 = seg(T, 64.9, 66.95)
    return Cam.orbit((lerp(HOLE[0], 150, k), lerp(HOLE[1] + 100, -560, k), lerp(ZG - 200, 1700, k)),
                     lerp(1400, 1900, k) + 150 * k2, lerp(-0.1, 0.25, k), lerp(0.05, 0.05, k), 1100)


def sc_gym(T):
    cam = gym_cam(T)
    sc = new_scene(cam, (cam.to_cam((0, -400, 1400 if T < T_THROW else ZG - 200))[2], 6.0, 7.0))
    hole = T >= T_HIT
    if hole:
        sc.planes.append(lambda b: E.quad3d(b, cam, outside_day(), [(HOLE[0] - 900, -1500, ZG + 600),
                                                                    (HOLE[0] + 900, -1500, ZG + 600),
                                                                    (HOLE[0] + 900, 300, ZG + 600),
                                                                    (HOLE[0] - 900, 300, ZG + 600)], 2))
    gw = gym_wall(hole)
    sc.planes.append(lambda b: E.plane(b, cam, gw, (-1600, -1700, ZG), (1, 0, 0), (0, 1, 0), dof=sc.dof))
    sc.planes.append(lambda b: E.plane(b, cam, gym_floor(), (-1600, 0, ZG), (1, 0, 0), (0, 0, -1), dof=sc.dof))
    # Kinder an den Seiten
    for i, ((x, z), sp) in enumerate(zip(GYM_KIDS, KIDS + KIDS)):
        look = (1 if x < X_KB_G else -1, 0)
        if T > T_THROW:
            look = (0.4, -0.6)
        mood = "o" if T > T_THROW else ("smile" if i % 2 else "flat")
        jump = -30 * abs(math.sin(T * 6 + i)) if T > 64.5 else 0
        actor(sc, sp, BG.idle(T, 70 + i, gaze=look, mouth=mood, brows="raised" if T > T_THROW else "normal"),
              (x, jump, z), k=0.92, light=LT_DAY, name=f"g{i}", shadow=0.4)
    # du
    actor(sc, DU, BG.idle(T, 1, gaze=(1, -0.2) if T > T_THROW else (1, 0),
                          mouth="o" if T > T_THROW else "flat", brows="raised" if T > T_THROW else "normal"),
          (-400, 0, 1150), k=1.0, light=LT_DAY, name="du")
    # Lehrer mit Pfeife
    tp = BG.idle(T, 7, gaze=(1, 0) if T < T_THROW else (0.5, -0.5),
                 mouth="open" if (59.96 <= T < 61.5 and (T * 6) % 1 < 0.5) else ("o" if T > T_THROW else "flat"),
                 brows="raised" if T > T_THROW else "normal", ra=(70, -60) if T < 61.6 else (6, -8),
                 la=(40, -90) if T < T_HIT else (6, -8))
    actor(sc, TEACH, tp, (-700, 0, 1300), k=1.0, light=LT_DAY, name="teach", shadow=0.5)
    th = sc.hands["teach"]["L"]
    if T < T_HIT:
        prop(sc, whistle_tex(), (45, 30), (th[0], th[1] - 10, th[2] - 8), scale=0.8, zbias=-5)
    else:
        k = seg(T, T_HIT, T_HIT + 0.4)
        prop(sc, whistle_tex(), (45, 60), (th[0], lerp(th[1], 0, k), th[2] - 8), scale=0.8, zbias=-5)
    trh = sc.hands["teach"]["R"]
    if T < 61.6:
        prop(sc, ball_tex((220, 40, 50)), (60, 60), (trh[0], trh[1] - 30, trh[2] - 10), scale=1.1, zbias=-6)
    # Agit wirft
    wind = ease_io(seg(T, T_THROW0, T_THROW - 0.08))
    fire = seg(T, T_THROW - 0.08, T_THROW + 0.05)
    ra = (lerp(lerp(15, 150, wind), 80, fire), lerp(lerp(-15, -130, wind), 0, fire))
    if T < 61.6:
        ra = (15, -15)
    elif T < T_THROW0:
        ra = (lerp(15, 60, seg(T, 61.6, 61.9)), -60)
    if T > T_THROW + 0.5:
        back = ease_io(seg(T, T_THROW + 0.5, T_THROW + 0.9))
        ra = (lerp(80, 15, back), lerp(0, -15, back))
    ap = BG.idle(T, 6, gaze=(0.3, -0.2), mouth="flat" if T < 64.6 else "smile", brows="normal", ra=ra, la=(15, -15))
    sq = 0.0
    if T_THROW - 0.05 <= T < T_THROW + 0.25:
        sq = 0.07 * math.sin(seg(T, T_THROW - 0.05, T_THROW + 0.25) * math.pi)
    actor(sc, KAB, ap, (X_KB_G, 0, Z_KB_G), k=1.0, light=LT_DAY, name="kab", shadow=0.55, squash=sq,
          yaw=0.0 if T_THROW0 < T < T_THROW + 0.8 else None)
    kh = sc.hands["kab"]["R"]
    if 61.6 <= T < T_HIT:
        bp = ball_pos(T, kh)
        prop(sc, ball_tex((220, 40, 50)), (60, 60), tuple(bp), scale=1.1, zbias=-8)
    buf = sc.render()
    # Speedlines + Einschlag
    if T_THROW <= T < T_HIT:
        bp = ball_pos(T, kh)
        p_, z_ = cam.proj(bp)
        if z_ > 50:
            E.glow(buf, p_[0], p_[1], 300, (255, 200, 160), 0.7)
    if T_HIT <= T < T_HIT + 1.6:
        age = T - T_HIT
        p_, z_ = cam.proj((HOLE[0], HOLE[1], ZG - 10))
        if z_ > 50:
            E.glow(buf, p_[0], p_[1], 900 * cam.f / z_, (255, 240, 200), 1.4 * math.exp(-age * 4))
            r = np.random.default_rng(5)
            pts = []
            for j in range(40):
                dd = r.normal(0, 1, 3)
                dd[2] = -abs(dd[2]) - 0.3
                p0 = np.array([HOLE[0], HOLE[1], ZG - 20]) + dd * np.array([700, 600, 500]) * age
                p0[1] += 1400 * age * age
                pts.append(p0)
            E.dots(buf, cam, np.array(pts), 18, (150, 130, 120), 0.9 * (1 - seg(age, 0.8, 1.6)), 1.0)
    # Licht strahlt durchs neue Fenster
    if T >= T_HIT + 0.3:
        p_, z_ = cam.proj((HOLE[0], HOLE[1], ZG + 50))
        if z_ > 50:
            E.glow(buf, p_[0], p_[1], 700 * cam.f / z_, (255, 240, 190), 0.6)
    out = E.finish(buf, int(T * 30), warm=(0.03, 0.015, -0.015), bloom=0.2, bg=(220, 210, 190))
    if T < T_GYM + 0.3:
        out = E.hblur(out, 260 * (1 - seg(T, T_GYM, T_GYM + 0.3)) ** 2)
    if T_THROW <= T < T_HIT:
        out = E.zoom_blur(out, 0.25)
    if T_HIT <= T < T_HIT + 0.08:
        out = out + (1 - out) * 0.75
    if T_HIT <= T < T_HIT + 0.6:
        a = 30 * (1 - seg(T, T_HIT, T_HIT + 0.6))
        out = E.shift(out, math.sin(T * 90) * a, math.cos(T * 77) * a, 0, 1.02)
    if T > T_HALL - 0.3:
        out = E.hblur(out, 260 * seg(T, T_HALL - 0.3, T_HALL) ** 2)
    return out


# ================================================================== Flur am Abend + Abspann
T_HALL, T_END = 66.95, 79.3
ZH = DC.ZH
X_DOOR0, X_DOOR1 = DC.X_DOOR0, DC.X_DOOR1
X_MOM_H, Z_MOM_H = -330.0, 1150.0
X_KB_H, Z_KB_H = 60.0, 1080.0
X_DU_H, Z_DU_H = 420.0, 1000.0
T_MOM_IN, T_RUHIG, T_ZU, T_TURN = 67.2, 70.5, 72.15, 73.55
T_EGGS = 77.96


def egg14_tex():
    def mk():
        im = Image.new("RGBA", (420, 220), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        eg = Image.fromarray((np.clip(egg_tex(), 0, 1) * 255).astype(np.uint8)).resize((200, 133))
        im.alpha_composite(eg, (0, 40))
        d.text((200, 10), "x14", font=font("anton", 150), fill=(255, 214, 50), stroke_width=9, stroke_fill=OUT)
        return tx(im)
    return static("egg14", mk)


def hall_cam(T):
    if T < 68.2:
        k = ease_io(seg(T, T_HALL, 68.2))
        return Cam.orbit((lerp(250, 100, k), -450, 1250), lerp(1450, 1250, k), lerp(0.3, 0.1, k), 0.04, 1100)
    if T < T_RUHIG - 0.3:
        k = ease_io(seg(T, 68.2, 68.8))
        return Cam.orbit((lerp(100, X_MOM_H + 60, k), lerp(-450, -470, k), lerp(1250, Z_MOM_H, k)),
                         lerp(1250, 850, k), lerp(0.1, -0.2, k), 0.04, 1100)
    if T < T_TURN:
        k = ease_out(seg(T, T_RUHIG - 0.3, T_RUHIG), 3)
        k2 = seg(T, T_RUHIG, T_ZU)
        kz = ease_out(seg(T, T_ZU, T_ZU + 0.25), 3)
        return Cam.orbit((lerp(X_MOM_H + 60, X_KB_H, k), lerp(-470, -540, k) - 40 * kz, lerp(Z_MOM_H, Z_KB_H, k)),
                         lerp(850, 820, k) - 90 * k2 - 260 * kz, lerp(-0.2, -0.1, k), lerp(0.04, 0.0, k), 1100)
    if T < T_END:
        k = ease_io(seg(T, T_TURN, 74.5))
        k2 = seg(T, 74.5, T_END)
        return Cam.orbit((X_KB_H, lerp(-580, -560, k), Z_KB_H), lerp(470, 640, k) - 90 * k2, lerp(-0.1, 0.32, k),
                         lerp(0.0, 0.02, k), 1100)
    k = ease_io(seg(T, T_END, 82.0))
    return Cam.orbit((lerp(X_KB_H, 140, k), lerp(-560, -470, k), lerp(Z_KB_H, 1100, k)), lerp(550, 1250, k),
                     lerp(0.32, 0.08, k), lerp(0.02, 0.05, k), 1100)


def sc_hall(T):
    cam = hall_cam(T)
    sc = new_scene(cam, (cam.to_cam((0, -400, Z_KB_H))[2], 6.0, 7.0))
    sc.planes.append(lambda b: E.quad3d(b, cam, DC.outside_tex(), [(X_DOOR0 - 300, -1000, ZH + 500),
                                                                   (X_DOOR1 + 300, -1000, ZH + 500),
                                                                   (X_DOOR1 + 300, 100, ZH + 500),
                                                                   (X_DOOR0 - 300, 100, ZH + 500)], 3))
    sc.add(ZH, lambda b: E.quad3d(b, cam, DC.hall_wall2(), [(-1500, -BG.FLOOR_H, ZH), (900, -BG.FLOOR_H, ZH),
                                                            (900, 0, ZH), (-1500, 0, ZH)], sc.coc(ZH)))
    sc.planes.append(lambda b: E.plane(b, cam, DC.hall_floor(), (-1500, 0, ZH), (1, 0, 0), (0, 0, -1), dof=sc.dof))
    a = ease_io(seg(T, 67.0, 67.5)) * 1.45
    hx = X_DOOR1
    fx_, fz_ = hx - 240 * math.cos(a), ZH - 240 * math.sin(a)
    sc.add(ZH - 120 * math.sin(a), lambda b: E.quad3d(b, cam, DC.door_tex2(), [(fx_, -860, fz_), (hx, -860, ZH),
                                                                                (hx, 0, ZH), (fx_, 0, fz_)]))
    # Mama
    if T >= T_MOM_IN - 0.1:
        k = ease_io(seg(T, T_MOM_IN, 68.2))
        mx, mz = lerp(480, X_MOM_H, k), lerp(ZH + 200, Z_MOM_H, k)
        talk = 67.4 <= T < 69.6 and (T * 6) % 1 < 0.5
        mp = BG.idle(T, 5, gaze=(1, -0.2) if T > 68.2 else (0, 0),
                     mouth="open" if talk else ("o" if T > T_ZU else "smile"),
                     brows="raised" if T > T_ZU else "normal", walk=(T * 2) % 1 if k < 1 else 0, la=(30, -20),
                     ra=(6, -8))
        actor(sc, MOM, mp, (mx, 0, mz), k=1.0, light=LT_WARM, name="mom", shadow=0.45)
        hp = sc.hands["mom"]["L"]
        prop(sc, DC.bag_tex(), (80, 40), (hp[0], hp[1], hp[2] - 6), scale=0.9, zbias=-3)
    # du (mit Ball unterm Arm)
    actor(sc, DU, BG.idle(T, 1, gaze=(-1, 0) if T < T_TURN else (-1, 0.1),
                          mouth="grin" if T > 69.8 else "flat", brows="raised" if T_ZU < T < 73.3 else "normal",
                          la=(40, -70)), (X_DU_H, 0, Z_DU_H), k=1.0, light=LT_WARM, name="du")
    dh = sc.hands["du"]["L"]
    prop(sc, ball_tex(), (60, 60), (dh[0], dh[1] - 30, dh[2] - 10), scale=1.0, zbias=-6)
    # Agit
    talk = (70.45 <= T < 71.2 or 72.1 <= T < 73.1 or 75.5 <= T < 78.6) and (T * 6) % 1 < 0.5
    ra, la = (15, -15), (15, -15)
    if T_ZU <= T < 73.2:
        la = (lerp(15, 50, seg(T, T_ZU, T_ZU + 0.2)), -70)          # Kinn reiben
    if 77.2 <= T < 78.9:
        ra = (lerp(15, 95, seg(T, 77.2, 77.4)), lerp(-15, -100, seg(T, 77.2, 77.4)))
    if T >= T_END + 0.4:
        ra = (lerp(15, 160, ease_out(seg(T, T_END + 0.4, T_END + 0.7))), -20 + 25 * math.sin(T * 9))
    ip = BG.idle(T, 6, gaze=(-1, 0) if T < T_RUHIG - 0.3 else ((0, 0) if T < T_TURN else (0, 0.05)),
                 mouth="open" if talk else ("smile" if T > T_END or 78.6 < T else "flat"),
                 brows="raised" if T_ZU <= T < 73.3 else "normal", ra=ra, la=la)
    actor(sc, KAB, ip, (X_KB_H, 0, Z_KB_H), k=1.0, light=LT_WARM, name="kab", shadow=0.5)
    buf = sc.render()
    lp, lz = cam.proj((-1500 + 300 + 800, -BG.FLOOR_H + 340, ZH - 5))
    if lz > 50:
        E.glow(buf, lp[0], lp[1], 1000 * cam.f / lz, (255, 200, 120), 0.4)
    rr = cam.R.T @ np.array([1.0, 0, 0])
    uu = cam.R.T @ np.array([0, 1.0, 0])
    # „x14“ Eier
    if T_EGGS - 0.1 <= T < T_END:
        k = ease_out(seg(T, T_EGGS - 0.1, T_EGGS + 0.25), 2.5)
        a = 1 - seg(T, T_END - 0.3, T_END)
        c = cam.C + cam.fwd() * 1000 + rr * 150 + uu * -560
        sz = 230 * k
        E.quad3d(buf, cam, egg14_tex(), [c - rr * sz - uu * sz * 0.52, c + rr * sz - uu * sz * 0.52,
                                         c + rr * sz + uu * sz * 0.52, c - rr * sz + uu * sz * 0.52], 0, a)
    if T >= T_END:
        for j, (kind, t0) in enumerate((("save", 79.36), ("share", 80.8))):
            if T >= t0:
                k = ease_out(seg(T, t0, t0 + 0.45), 2.5)
                th = (1 - k) * 4 * math.pi + 0.25 * math.sin((T - t0) * 2)
                c = cam.C + cam.fwd() * 1000 + rr * (-190 if j == 0 else 190) + uu * -560
                coin(buf, cam, DC.icon_tex(kind), DC.icon_tex(kind), c, 300 * k, th, depth=40, edge=(150, 150, 160))
    out = E.finish(buf, int(T * 30), warm=(0.05, 0.02, -0.02), bloom=0.25, bg=(60, 40, 50))
    if T < T_HALL + 0.3:
        out = E.hblur(out, 260 * (1 - seg(T, T_HALL, T_HALL + 0.3)) ** 2)
    if T_ZU <= T < T_ZU + 0.25:
        out = E.zoom_blur(out, 0.15 * (1 - seg(T, T_ZU, T_ZU + 0.25)))
    if T > TOTAL - 0.9:
        out = out * (1 - seg(T, TOTAL - 0.9, TOTAL - 0.1))
    return out


# ================================================================== Ton (Musik + Geräusche, ohne Stimme)
def audio(work):
    sys.path.insert(0, os.path.join(ROOT, "boxer_roulette"))
    import audio as A
    KS = D._load("khsfx", os.path.join(ROOT, "khabib", "sfx.py"), os.path.join(ROOT, "khabib"))
    SR = A.SR
    n = int(TOTAL * SR)
    sfx = np.zeros(n)
    rng = np.random.default_rng(3)

    def tt(d):
        return np.arange(int(d * SR)) / SR

    def add(sig, t, g=1.0):
        i = int(t * SR)
        m = min(len(sig), n - i)
        if m > 0 and i >= 0:
            sfx[i:i + m] += sig[:m] * g

    def sweep(f0, f1, d, g=0.5):
        x = tt(d)
        ph = 2 * np.pi * np.cumsum(np.linspace(f0, f1, len(x))) / SR
        return np.sin(ph) * g * np.minimum(1, x * 8) * np.minimum(1, (d - x) * 4)

    def ding():
        x = tt(1.4)
        return sum(np.sin(2 * np.pi * f * x) * np.exp(-x * 3) * a for f, a in ((1320, 0.4), (1980, 0.25),
                                                                             (2640, 0.12)))

    def sparkle():
        x = tt(0.9)
        return sum(np.sin(2 * np.pi * f * x) * np.exp(-x * 5) * 0.18 for f in (2093, 2637, 3136, 4186))

    def tone(f, d, g=0.3, dec=6):
        x = tt(d)
        return np.sin(2 * np.pi * f * x) * np.exp(-x * dec) * g * np.minimum(1, x * 200)

    def step(g=1.0):
        x = tt(0.12)
        return (np.sin(2 * np.pi * 90 * x) * 0.6 + KS.lowpass(A.noise(len(x)), 900) * 0.6) * np.exp(-x * 40) * g

    def steps(t0, t1, every, g=0.5):
        t = t0
        while t < t1:
            add(step(), t, g * rng.uniform(0.8, 1.1))
            t += every

    def pop():
        x = tt(0.12)
        return np.sin(2 * np.pi * np.cumsum(np.linspace(300, 900, len(x))) / SR) * np.exp(-x * 30) * 0.5

    def wah(f0, d):
        x = tt(d)
        f = f0 * (1 - 0.06 * x / d)
        sq = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.5 + np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.5
        return KS.lowpass(sq, 900) * 0.25 * np.minimum(1, x * 20) * np.minimum(1, (d - x) * 6)

    def bell2(d=1.3):
        x = tt(d)
        am = 0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 18 * x))
        return (np.sin(2 * np.pi * 1250 * x) + 0.5 * np.sin(2 * np.pi * 2500 * x)) * am * 0.15 * \
            np.minimum(1, (d - x) * 5)

    def sizzle(d):
        x = tt(d)
        return KS.lowpass(A.noise(len(x)), 6000) * 0.12 * (0.7 + 0.3 * np.sin(x * 37)) * np.minimum(1, x * 5) * \
            np.minimum(1, (d - x) * 5)

    def whistle(d=0.5):
        x = tt(d)
        f = 2900 + 120 * np.sign(np.sin(2 * np.pi * 30 * x))
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.18 * np.minimum(1, x * 30) * np.minimum(1, (d - x) * 10)

    def crumble(d=1.4):
        x = tt(d)
        out = KS.lowpass(A.noise(len(x)), 1800) * np.exp(-x * 2.5) * 0.9
        for _ in range(14):
            i0 = int(rng.uniform(0.05, d - 0.1) * SR)
            hit = A.noise(int(0.04 * SR)) * np.exp(-np.arange(int(0.04 * SR)) / SR * 70) * rng.uniform(0.2, 0.5)
            out[i0:i0 + len(hit)] += hit[:len(out) - i0]
        return out

    # --- Roulette
    D.reel_sfx(add, A, KS, tt, sweep, ding)
    # --- Küche
    for k in range(3):
        add(tone(1000, 0.12, 0.25, 2), T_KIT + 0.2 + k * 0.2)
    add(sizzle(T_TABLE - 17.4), 17.4, 1.0)
    per = (T_EGG1 - T_EGG0) / 11
    for j in range(12):
        add(pop(), T_EGG0 + j * per, 0.55)
        add(tone(600 + j * 60, 0.15, 0.12, 12), T_EGG0 + j * per + 0.3)
    add(A.whoosh(0.3), T_TABLE - 0.15, 0.6)
    add(A.whoosh(0.3), T_TOAST, 0.4)
    add(tone(300, 0.2, 0.2, 10), T_TOAST + 0.3)
    for k, f in enumerate((392, 370, 349)):
        add(wah(f, 0.28), 21.85 + k * 0.28, 0.9)
    add(ding(), 24.1, 0.5)
    add(sparkle(), 24.1, 0.9)
    add(A.whoosh(0.35), T_BUS - 0.25, 0.7)
    # --- Bus
    x = tt(35.4 - T_BUS)
    env = np.array([bus_speed(T_BUS + i / SR) / 900 for i in range(0, len(x), 441)])
    env = np.repeat(env, 441)[:len(x)]
    rumble = KS.lowpass(A.noise(len(x)), 160) * (0.4 + 0.9 * env) * 1.2
    add(rumble, T_BUS)
    add(sweep(500, 200, 0.8, 0.1), 29.0)
    add(KS.lowpass(A.noise(int(0.45 * SR)), 3000) * np.exp(-tt(0.45) * 6) * 0.35, T_DOOR_O)
    steps(T_ENTER0, T_ENTER1, 0.3, 0.5)
    add(KS.thud(), T_ENTER1, 0.9)
    add(A.boom(45, 0.9), T_ENTER1, 0.5)
    add(sweep(300, 180, 0.6, 0.1), T_ENTER1)
    add(A.whoosh(0.2), T_LOOK0, 0.3)
    add(A.whoosh(0.2), T_LOOK0 + 0.45, 0.3)
    for k in range(7):
        add(step(0.7), T_UP + k * 0.015, 0.4)
    add(pop(), T_UP, 0.9)
    add(A.whoosh(0.35), T_UP, 0.5)
    add(ding(), 34.35, 0.4)
    add(A.whoosh(0.35), T_LIKE - 0.25, 0.7)
    # --- Like
    add(pop(), T_LIKE + 0.15, 0.8)
    add(A.whoosh(0.6), T_LIKE + 0.2, 0.3)
    add(pop(), T_PRESS, 1.0)
    add(ding(), T_PRESS + 0.02, 0.7)
    add(sparkle(), T_PRESS, 1.0)
    add(A.whoosh(0.4), T_YARD - 0.3, 0.8)
    # --- Schulhof
    add(bell2(), T_YARD + 0.1, 1.0)
    steps(40.1, 41.4, 0.22, 0.4)
    add(A.whoosh(0.25), T_GRAB - 0.2, 0.6)
    add(KS.thud(), T_GRAB, 0.4)
    add(A.whoosh(0.25), 45.6, 0.6)
    steps(47.2, 47.9, 0.3, 0.5)
    add(KS.heartbeat(2, 70, 0.5), 46.0)
    add(A.tick(), T_TAP, 1.0)
    add(A.boom(38, 1.6), T_TAP + 0.02, 0.9)
    add(KS.drone(0.8, 40), T_TAP + 0.05, 0.4)
    add(sweep(400, 120, 0.8, 0.12), T_SIT0)
    add(KS.thud(), T_SIT1, 0.6)
    for k in range(int((T_LAPSE1 - T_LAPSE0) / 0.12)):
        add(A.tick(), T_LAPSE0 + k * 0.12, 0.3)
    add(sweep(300, 1200, T_LAPSE1 - T_LAPSE0, 0.08), T_LAPSE0)
    for k in range(4):
        add(bell2(0.25), T_LAPSE0 + 0.3 + k * (T_LAPSE1 - T_LAPSE0 - 0.5) / 4, 0.5)
    steps(54.6, 55.4, 0.2, 0.4)
    add(pop(), T_BALLBACK, 0.6)
    add(pop(), T_BROT, 0.6)
    add(ding(), T_BROT + 0.1, 0.4)
    add(A.whoosh(0.35), T_GYM - 0.25, 0.7)
    # --- Turnhalle
    add(whistle(0.6), T_GYM + 0.3, 1.0)
    add(whistle(0.3), 61.5, 0.8)
    add(A.whoosh(0.3), T_THROW0, 0.4)
    add(A.whoosh(0.5), T_THROW - 0.05, 1.0)
    add(sweep(1800, 600, T_HIT - T_THROW, 0.2), T_THROW)
    add(A.punch(), T_HIT, 1.0)
    add(A.boom(30, 1.8), T_HIT, 1.0)
    add(crumble(), T_HIT + 0.05, 0.9)
    add(KS.drone(1.0, 42), T_HIT + 0.1, 0.4)
    add(KS.thud(), T_HIT + 0.4, 0.4)
    add(A.whoosh(0.35), T_HALL - 0.25, 0.7)
    # --- Flur + Abspann
    add(sweep(260, 420, 0.5, 0.08), 67.0)
    steps(T_MOM_IN, 68.2, 0.27, 0.4)
    add(A.whoosh(0.25), T_RUHIG - 0.3, 0.4)
    add(A.whoosh(0.2), T_ZU, 0.5)
    add(KS.drone(0.8, 55), T_ZU, 0.3)
    add(A.whoosh(0.3), T_TURN, 0.5)
    add(pop(), T_EGGS, 0.9)
    add(ding(), T_EGGS + 0.05, 0.5)
    for t0 in (79.36, 80.8):
        add(pop(), t0, 0.9)
        add(A.whoosh(0.35), t0, 0.4)
    # --- Musik
    mus = A.music(TOTAL)
    xx = np.arange(n) / SR
    g = np.full(n, 0.42)
    for a, b, gg in ((D.T_KH0, D.T_KH, 0.22), (T_TAP - 0.6, T_TAP + 0.8, 0.12), (T_THROW0, T_HIT + 0.6, 0.18),
                     (21.8, 22.7, 0.25)):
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


# ================================================================== Rahmen, Untertitel
SHOTS = [
    (0.0, "roulette", sc_roulette),
    (T_KIT, "kitchen", sc_kitchen),
    (T_BUS, "bus", sc_bus),
    (T_LIKE, "like", sc_like),
    (T_YARD, "yard", sc_yard),
    (T_GYM, "gym", sc_gym),
    (T_HALL, "hall", sc_hall),
]
RED_WORDS = {"bodyguard", "fast.", "kabayel.", "schmeling.", "zwölf", "eier.", "toast.", "zuerst.", "bus.",
             "auf.", "like", "passiert,", "ball", "papa", "nichts.", "bauch.", "sitzen.", "stunde.", "pausenbrot",
             "völkerball.", "fenster", "ruhig.", "vierzehn", "speicher", "braucht."}
FIX = {"Glücksrat": "Glücksrad", "Ilya": "Ilia", "Caballel.": "Kabayel.", "Mutter.": "Mutter:",
       "lacht.": "lacht:", "sagt,": "sagt:"}


def load_words():
    raw = json.load(open(os.path.join(C.WORK, "words.json")))
    merged = []
    for w in raw:
        w = dict(w)
        if merged and (w["w"].startswith("N97") or (merged[-1]["w"] == "Völker" and w["w"].startswith("ball"))):
            merged[-1]["w"] += w["w"]
            merged[-1]["e"] = w["e"]
            continue
        merged.append(w)
    out = []
    for w in merged:
        s = FIX.get(w["w"], w["w"])
        if s == "7":
            s = "Sieben"
        if s == "14":
            s = "vierzehn"
        out.append({"w": s, "t0": w["s"], "t1": w["e"], "red": s.lower() in RED_WORDS or
                    s.lower().rstrip(".,!?:") + "." in RED_WORDS})
    return out


GROUPS = None


def caption_y(name, T):
    return {"roulette": 1560}.get(name, 1450)


def shot_at(T):
    cur = SHOTS[0]
    for s in SHOTS:
        if T >= s[0]:
            cur = s
    return cur


_CUR = [None]


def frame(T):
    BG._SH.clear()
    t0, name, fn = shot_at(T)
    if name != _CUR[0]:
        D._ST.clear()
        D._TEXC.clear()
        BG._BGS.clear()
        _CUR[0] = name
    img = E.to_pil(fn(T)).convert("RGBA")
    if GROUPS:
        C.captions(img, GROUPS, T, y=caption_y(name, T), size=64)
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
    jobs = int(args[args.index("--jobs") + 1]) if "--jobs" in args else 4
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
