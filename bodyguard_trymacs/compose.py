"""Dein Bodyguard für einen Tag – Folge 4: Trymacs (Parodie, Look „Papiertheater-3D“ aus look3d/).

  python compose.py <work> <frames> [--frames t1,t2] [--range a b] [--jobs N]
  python compose.py <work> --audio            # Musik + Geräusche -> <work>/music_sfx.wav

<work> braucht fonts/ und words.json (Wort-Zeitstempel der Stimme).
Szenen: Gefängnis-Roulette (Khabib „FAST!“, Kabayel „12 EIER“, Trymacs), Küche (WLAN weg, Telekom ruft an),
Bus (Sammelkarte statt Fahrkarte), Like-Herz, Schulhof (Bodycheck, Foto, „Ich ruf deinen Vater an“),
Turnhalle (Sandsack hält, Hand nicht), Flur am Abend (Pizza für alle, neue Frisur), Abspann.
Wiederverwendet Szenen-Texturen aus bodyguard_kabayel/ und bodyguard_dulatov/.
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
TOTAL = 86.7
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


KB = _load("kbcompose", os.path.join(ROOT, "bodyguard_kabayel", "compose.py"))
# Das Laden von Kabayel setzt die Roulette-Konstanten – danach hier wieder auf Trymacs stellen.
KABV = dict(KB.KAB, name="kabv")
D.REEL[:] = [("OPA HEINZ", KC.OPA), ("TYSON", D._bx["TYSON"]), ("DEINE MAMA", BG.MOM), ("USYK", KC.USYK),
             ("KHABIB", BG.KH_MMA), ("KABAYEL", KABV), ("TRYMACS", KAB), ("DEIN LEHRER", BG.TEACH),
             ("HAUSMEISTER", KC.HAUS)]
D.I_OPA, D.I_COU, D.I_KH = 4, 5, 6
D.KH = KAB
D.SIGN = ("TRYMACS", "STREAMER")
D.STAMP1 = ("FAST!", (255, 255, 255), (30, 30, 36), -7)
D.STAMP2 = ("12 EIER", (255, 214, 50), (30, 30, 36), 8)
D.T_OPA, D.T_COU0, D.T_COU, D.T_KH0, D.T_KH = 4.7, 6.25, 6.7, 10.0, 10.75
D.ST_OPA, D.ST_COU = 0.85, 2.4
D.T_LAND = D.T_KH
D.T_DOOR0, D.T_DOOR1, D.T_WALK0, D.T_WALK1, D.T_SIGN = 11.15, 11.65, 11.55, 12.65, 11.75
D.T_ZOOM, D.R_END = 16.0, 16.55

TRYG = dict(KAB, gloves=(200, 30, 40), glove_cuff=(240, 240, 240), name="tryg")
TRYN = dict(KAB, hair="long", hair_col=(196, 150, 70), beard=None, beard_col=None, name="tryn")
DRIVER = P.spec(skin=P.SKIN["tan"] if hasattr(P, "SKIN") else (200, 160, 120), hair="short", hair_col=(60, 50, 44),
                beard="mustache", beard_col=(60, 50, 44), top="jacket", top_col=(40, 70, 130), bottom="pants",
                bottom_col=(40, 44, 56), height=1.78, build=1.15, belly=True, mouth="flat", name="drv")


def sign_overlay(buf, cam, t, a=1.0, dx=0.0, dy=-560.0, sz=220.0, ratio=0.5):
    rr = cam.R.T @ np.array([1.0, 0, 0])
    uu = cam.R.T @ np.array([0, 1.0, 0])
    c = cam.C + cam.fwd() * 1000 + rr * dx + uu * dy
    E.quad3d(buf, cam, t, [c - rr * sz - uu * sz * ratio, c + rr * sz - uu * sz * ratio,
                           c + rr * sz + uu * sz * ratio, c - rr * sz + uu * sz * ratio], 0, a)


def label_tex(key, text, fill=(255, 214, 50), size=150, w=520, h=230, bg=None):
    def mk():
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        if bg:
            d.rounded_rectangle([6, 6, w - 6, h - 6], radius=30, fill=bg, outline=OUT, width=8)
        f = font("anton", size)
        tw = d.textlength(text, font=f)
        d.text((w / 2 - tw / 2, h / 2 - size * 0.62), text, font=f, fill=fill, stroke_width=9, stroke_fill=OUT)
        return tx(im)
    return static(("lbl", key), mk)


# ================================================================== Morgen: WLAN weg, Telekom ruft an
T_KIT = 16.55
ZK = 2000.0
X_KB_K, X_DU_K, Z_SEAT = -230.0, 230.0, 1700.0
T_WLAN, T_GRAB, T_CLOCK, T_RING, T_OK = 18.05, 19.3, 21.0, 22.3, 24.3


def router_tex(ok):
    def mk():
        im = Image.new("RGBA", (300, 230), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        for x in (60, 240):
            d.rounded_rectangle([x - 10, 0, x + 10, 120], radius=8, fill=(40, 40, 46), outline=OUT, width=4)
        d.rounded_rectangle([10, 110, 290, 220], radius=24, fill=(245, 245, 248), outline=OUT, width=7)
        col = (60, 220, 90) if ok else (240, 40, 40)
        for k in range(5):
            d.ellipse([40 + k * 50, 150, 70 + k * 50, 180], fill=col if k < 4 else (200, 200, 205), outline=OUT,
                      width=3)
        return tx(im)
    return static(("router", ok), mk)


def wifi_tex(ok):
    def mk():
        im = Image.new("RGBA", (360, 300), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        col = (60, 220, 90) if ok else (230, 230, 236)
        for k, r in enumerate((150, 105, 60)):
            d.arc([180 - r, 200 - r, 180 + r, 200 + r], 225, 315, fill=OUT, width=44)
            d.arc([180 - r, 200 - r, 180 + r, 200 + r], 225, 315, fill=col, width=28)
        d.ellipse([160, 180, 200, 220], fill=col, outline=OUT, width=6)
        if not ok:
            d.line([(60, 40), (300, 270)], fill=OUT, width=50)
            d.line([(60, 40), (300, 270)], fill=(240, 40, 40), width=32)
        return tx(im)
    return static(("wifi", ok), mk)


def call_tex(who, col):
    def mk():
        im = Image.new("RGBA", (360, 600), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([6, 6, 354, 594], radius=50, fill=(24, 24, 28), outline=OUT, width=8)
        d.rounded_rectangle([26, 40, 334, 556], radius=30, fill=col)
        d.ellipse([130, 90, 230, 190], fill=(255, 255, 255), outline=OUT, width=5)
        f = fit_font(d, who, 64, 290)
        tw = d.textlength(who, font=f)
        d.text((180 - tw / 2, 220), who, font=f, fill=(255, 255, 255), stroke_width=5, stroke_fill=OUT)
        f2 = font("mont", 34)
        s = "ruft an ..."
        d.text((180 - d.textlength(s, font=f2) / 2, 310), s, font=f2, fill=(255, 255, 255))
        d.ellipse([60, 430, 150, 520], fill=(230, 50, 50), outline=OUT, width=5)
        d.ellipse([210, 430, 300, 520], fill=(60, 200, 90), outline=OUT, width=5)
        return tx(im)
    return static(("call", who), mk)


def fit_font(d, s, size, maxw):
    f = font("anton", size)
    while d.textlength(s, font=f) > maxw and size > 20:
        size -= 4
        f = font("anton", size)
    return f


def clock2_tex():
    def mk():
        im = Image.new("RGBA", (520, 260), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.ellipse([10, 20, 230, 240], fill=(255, 255, 255), outline=OUT, width=9)
        d.text((250, 40), "+2 MIN", font=font("anton", 120), fill=(255, 214, 50), stroke_width=8, stroke_fill=OUT)
        return tx(im)
    return static("clk2", mk)


def kitchen_cam(T):
    sway = math.sin(T * 0.6) * 0.02
    if T < T_WLAN - 0.2:
        k = ease_io(seg(T, T_KIT, T_WLAN - 0.2))
        return Cam.orbit((0, -420, 1600), lerp(2000, 1500, k), lerp(0.25, 0.05, k) + sway, lerp(0.2, 0.1, k), 1100)
    if T < T_GRAB - 0.2:
        k = ease_out(seg(T, T_WLAN - 0.2, T_WLAN + 0.1), 3)
        return Cam.orbit((0, -330, 1560), lerp(1500, 760, k), 0.0 + sway, 0.18, 1100)
    if T < T_RING - 0.2:
        k = ease_io(seg(T, T_GRAB - 0.2, T_GRAB + 0.2))
        k2 = seg(T, T_GRAB, T_RING)
        return Cam.orbit((X_KB_K, -560, Z_SEAT), lerp(900, 720, k) + 200 * k2, lerp(0.0, 0.18, k), 0.06, 1100)
    if T < T_OK - 0.2:
        k = ease_out(seg(T, T_RING - 0.2, T_RING + 0.1), 3)
        return Cam.orbit((X_KB_K - 60, -640, Z_SEAT - 40), lerp(1100, 560, k) - 60 * seg(T, T_RING, T_OK),
                         0.2, 0.03, 1100)
    k = ease_io(seg(T, T_OK - 0.2, T_OK + 0.4))
    k2 = seg(T, T_OK, 25.4)
    return Cam.orbit((0, -450, 1600), lerp(560, 1350, k) + 120 * k2, lerp(0.2, -0.05, k) + sway, 0.08, 1100)


def sc_kitchen(T):
    cam = kitchen_cam(T)
    sc = new_scene(cam, (cam.to_cam((0, -420, 1600))[2], 6.0, 7.0))
    sc.planes.append(lambda b: E.plane(b, cam, KB.kitchen_wall(), (-1400, -1500, ZK), (1, 0, 0), (0, 1, 0),
                                       dof=sc.dof))
    sc.planes.append(lambda b: E.plane(b, cam, KB.kitchen_floor(), (-1400, 0, ZK), (1, 0, 0), (0, 0, -1),
                                       dof=sc.dof))
    box3d(sc, cam, -400, 400, -300, 0, 1450, 1620, KB.table_front(), KB.table_top(), solid((180, 130, 90)),
          sc.coc(1450))
    ok = T >= T_OK
    blink_r = (not ok) and T >= T_WLAN and (T * 3) % 1 < 0.5
    prop(sc, router_tex(ok or not blink_r), (150, 220), (0, -300, 1540), scale=0.8, yaw=0.0, follow=0.0)
    on_phone = T >= T_GRAB
    ring = T_RING <= T < T_OK
    kra = (30, -60)
    if on_phone:
        r = ease_out(seg(T, T_GRAB, T_GRAB + 0.3), 2)
        kra = (lerp(30, 150, r), lerp(-60, -150, r))
        if T >= T_RING:
            kra = (lerp(150, 95, seg(T, T_RING, T_RING + 0.2)), lerp(-150, -70, seg(T, T_RING, T_RING + 0.2)))
    talk = (20.2 < T < 20.9) and (T * 6) % 1 < 0.5
    smug = T >= T_OK
    actor(sc, KAB, BG.idle(T, 6, sit=True, gaze=(0, 0.1) if not ring else (0, 0.3),
                           mouth="open" if talk else ("grin" if smug else ("o" if ring else "flat")),
                           brows="raised" if ring else "normal", ra=kra, la=(30, -60)),
          (X_KB_K, -110, Z_SEAT), k=1.0, light=LT_WARM, shadow=0, thick=0, name="kab")
    hp = sc.hands["kab"]["R"]
    shake = math.sin(T * 60) * 8 if ring else 0.0
    prop(sc, D.phone_tex(ring or on_phone), (20, 35), (hp[0] + shake, hp[1] - 10, hp[2] - 10), scale=1.4, zbias=-8)
    sad = T_WLAN <= T < T_OK
    actor(sc, DU, BG.idle(T, 1, sit=True, gaze=(-1, 0.1) if T > T_GRAB else (0, 0.3),
                          mouth="frown" if sad else ("grin" if ok else "flat"),
                          brows="sad" if sad else ("raised" if ok else "normal"),
                          la=(30, -60), ra=(60, -120)), (X_DU_K, -110, Z_SEAT), k=1.0, light=LT_WARM, shadow=0,
          thick=0, name="du")
    dh = sc.hands["du"]["R"]
    prop(sc, D.phone_tex(True), (20, 35), (dh[0], dh[1] - 10, dh[2] - 10), scale=1.2, zbias=-8)
    buf = sc.render()
    lp, lz = cam.proj((-1400 + 1900, -960, ZK - 5))
    if lz > 50:
        E.glow(buf, lp[0], lp[1], 900 * cam.f / lz, (255, 210, 150), 0.35)
    rp, rz = cam.proj((0, -420, 1540))
    if rz > 50 and T >= T_WLAN:
        E.glow(buf, rp[0], rp[1], 260, (60, 230, 90) if ok else (255, 40, 40),
               0.5 if (ok or blink_r) else 0.15)
    # WLAN-Symbol
    if T_WLAN <= T < T_GRAB - 0.1 or T_OK <= T < 25.2:
        t0 = T_WLAN if T < T_OK else T_OK
        k = ease_out(seg(T, t0, t0 + 0.25), 2.5)
        sign_overlay(buf, cam, wifi_tex(T >= T_OK), 1.0, 0, -600, 200 * k, 0.83)
    if T_CLOCK <= T < T_RING:
        k = ease_out(seg(T, T_CLOCK, T_CLOCK + 0.25), 2.5)
        sign_overlay(buf, cam, clock2_tex(), 1 - seg(T, T_RING - 0.2, T_RING), 120, -600, 230 * k, 0.5)
    if T_RING <= T < T_OK:
        k = ease_out(seg(T, T_RING, T_RING + 0.25), 2.5)
        sign_overlay(buf, cam, call_tex("TELEKOM", (226, 0, 116)), 1.0, 260 + math.sin(T * 50) * 6, -420, 170 * k,
                     1.67)
    out = E.finish(buf, int(T * 30), warm=(0.05, 0.02, -0.02), bloom=0.25, bg=(240, 220, 180))
    if T < T_KIT + 0.35:
        k = 1 - seg(T, T_KIT, T_KIT + 0.35)
        out = out + (1 - out) * k ** 1.5
    if T_OK <= T < T_OK + 0.08:
        out = out + (1 - out) * 0.4
    if T > T_BUS - 0.3:
        out = E.hblur(out, 260 * seg(T, T_BUS - 0.3, T_BUS) ** 2)
    return out


# ================================================================== Bus: Pokémon-Karte statt Fahrkarte
T_BUS = 25.4
ZB = 1900.0
Z_BENCH = 1720.0
X_SEATS = [-820.0, -620.0, -420.0, -220.0, -20.0, 180.0, 380.0]
SEATED = [KC.OPA, KIDS[0], KC.POST, KIDS[1], KC.HAUS, KIDS[2], KIDS[3]]
X_BDOOR0, X_BDOOR1 = 560.0, 880.0
T_DOOR_O, T_ENTER0, T_ENTER1 = 26.5, 28.4, 29.1
T_WALK0, T_WALK1, T_CARD, T_EURO, T_JEANS, T_FREE = 29.6, 30.4, 31.2, 32.4, 34.45, 36.45
X_DU_B, Z_DU_B = 320.0, 1380.0
X_DRV, Z_DRV = 1230.0, 1560.0


def bus_speed(T):
    if T < 26.0:
        return 900.0 * (1 - seg(T, 25.4, 26.0) * 0.0) * (1 - seg(T, 25.6, 26.3))
    if T < 36.9:
        return 0.0 if T > 26.3 else 900.0 * (1 - seg(T, 25.6, 26.3))
    return 900.0 * ease_io(seg(T, 36.9, 37.7))


def city_x(T):
    x, t = 0.0, T_BUS
    while t < T:
        x += bus_speed(t) / FPS
        t += 1 / FPS
    return x


def card_tex():
    def mk():
        im = Image.new("RGBA", (200, 280), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([4, 4, 196, 276], radius=16, fill=(255, 214, 50), outline=OUT, width=6)
        d.rounded_rectangle([18, 18, 182, 262], radius=10, fill=(255, 120, 40))
        d.rectangle([30, 50, 170, 150], fill=(255, 236, 160), outline=OUT, width=4)
        d.polygon([(100, 62), (130, 140), (70, 140)], fill=(240, 60, 30), outline=OUT)
        for k in range(3):
            d.rectangle([34, 170 + k * 26, 166, 184 + k * 26], fill=(255, 236, 200))
        # Glanz
        d.polygon([(20, 20), (80, 20), (20, 100)], fill=(255, 255, 255, 120))
        return tx(im)
    return static("pkcard", mk)


def seat_tex():
    def mk():
        im = Image.new("RGBA", (360, 420), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([0, 160, 300, 400], radius=20, fill=(70, 74, 84), outline=OUT, width=6)
        d.ellipse([170, 40, 350, 200], outline=OUT, width=26)
        d.ellipse([170, 40, 350, 200], outline=(40, 40, 46), width=14)
        d.rectangle([250, 190, 270, 300], fill=(40, 40, 46), outline=OUT, width=4)
        return tx(im)
    return static("drvseat", mk)


def bus_cam(T):
    shake = math.sin(T * 23) * 0.004 * (bus_speed(T) / 900)
    if T < 27.1:
        k = ease_io(seg(T, T_BUS, 27.1))
        return Cam.orbit((lerp(-200, 300, k), -520, 1500), lerp(1900, 1300, k), lerp(-0.2, 0.0, k), 0.08 + shake,
                         1050)
    if T < T_ENTER0 - 0.1:
        k = ease_out(seg(T, 27.1, 27.4), 3)
        return Cam.orbit((X_DU_B, -600, Z_DU_B), lerp(1300, 700, k), 0.1, 0.04, 1050)
    if T < T_CARD - 0.15:
        k = ease_io(seg(T, T_ENTER0 - 0.1, T_ENTER0 + 0.4))
        k2 = ease_io(seg(T, T_WALK0, T_WALK1))
        return Cam.orbit((lerp(X_DU_B, 700, k) + 250 * k2, -560, 1450), lerp(700, 1150, k) - 100 * k2,
                         lerp(0.1, 0.25, k) - 0.15 * k2, 0.05, 1050)
    if T < T_JEANS - 0.15:
        k = ease_out(seg(T, T_CARD - 0.15, T_CARD + 0.15), 3)
        return Cam.orbit((1000, -700, 1420), lerp(1000, 640, k) - 60 * seg(T, T_CARD, T_JEANS), lerp(0.1, -0.15, k),
                         0.05, 1050)
    if T < T_FREE - 0.15:
        k = ease_out(seg(T, T_JEANS - 0.15, T_JEANS + 0.15), 3)
        return Cam.orbit((X_DRV - 40, -620, Z_DRV), lerp(700, 560, k), lerp(-0.15, -0.45, k), 0.04, 1050)
    k = ease_io(seg(T, T_FREE - 0.15, T_FREE + 0.4))
    return Cam.orbit((lerp(X_DRV, 700, k), -520, 1500), lerp(560, 1500, k), lerp(-0.45, -0.1, k), 0.06 + shake, 1050)


def sc_bus(T):
    cam = bus_cam(T)
    sc = new_scene(cam, (cam.to_cam((700, -400, 1500))[2], 5.0, 6.0))
    cx = city_x(T)
    ct = KB.city_tex()
    sc.planes.append(lambda b: E.plane(b, cam, ct, (-2600 - (cx % 2600), -1300, ZB + 700),
                                       (1.0, 0, 0), (0, 1.0, 0), dof=sc.dof))
    sc.add(ZB, lambda b: E.quad3d(b, cam, KB.bus_wall(), [(-1400, -1600, ZB), (1400, -1600, ZB), (1400, 0, ZB),
                                                          (-1400, 0, ZB)], sc.coc(ZB)))
    sc.planes.append(lambda b: E.plane(b, cam, KB.bus_floor(), (-1400, 0, ZB), (1, 0, 0), (0, 0, -1), dof=sc.dof))
    op = ease_io(seg(T, T_DOOR_O, T_DOOR_O + 0.4)) * (1 - ease_io(seg(T, 36.5, 36.9)))
    lw = (X_BDOOR1 - X_BDOOR0) / 2
    for sgn in (-1, 1):
        x0 = (X_BDOOR0 if sgn < 0 else X_BDOOR0 + lw) + sgn * lw * 0.95 * op
        sc.add(ZB + 5, lambda b, x0=x0: E.quad3d(b, cam, DC.door_leaf_tex(), [(x0, -1320, ZB + 5),
                                                                              (x0 + lw, -1320, ZB + 5),
                                                                              (x0 + lw, 0, ZB + 5), (x0, 0, ZB + 5)],
                                                 sc.coc(ZB)))
    box3d(sc, cam, -900, 540, -230, 0, Z_BENCH - 60, ZB - 20, KB.bench_front(), solid((40, 70, 150)), None,
          sc.coc(Z_BENCH))
    for x in (-960.0, 500.0, -300.0):
        prop(sc, KB.pole_tex(), (20, 1600), (x, 0, 1450), scale=1.0, yaw=0.0, follow=0.0)
    wow = T > T_CARD
    for i, (sp, x) in enumerate(zip(SEATED, X_SEATS)):
        look = (1, 0.1) if wow else (0, 0.1)
        actor(sc, sp, BG.idle(T, 40 + i, sit=True, gaze=look, mouth="o" if wow else "flat",
                              brows="raised" if wow else "normal", la=(30, -60), ra=(30, -60)),
              (x, -105, Z_BENCH), k=0.95, light=LT_DAY, name=f"p{i}", shadow=0, thick=0, zbias=-450)
    # Fahrer
    prop(sc, seat_tex(), (150, 400), (X_DRV + 60, 0, Z_DRV + 30), scale=1.0, yaw=0.0, follow=0.0)
    free = T >= T_FREE
    dra = (30, -60)
    if free:
        dra = (lerp(30, 150, ease_out(seg(T, T_FREE, T_FREE + 0.25))), -20)
    actor(sc, DRIVER, BG.idle(T, 77, sit=True, gaze=(-1, 0) if T > T_WALK1 else (-0.4, 0.1),
                              mouth="o" if T_CARD < T < T_FREE else ("grin" if free else "flat"),
                              brows="raised" if T_CARD < T < T_FREE + 0.5 else "normal", ra=dra, la=(30, -60),
                              blink=False if T_JEANS < T < T_FREE else BG.blink(T, 77)),
          (X_DRV, -105, Z_DRV), k=1.0, light=LT_DAY, name="drv", shadow=0, thick=0, zbias=-40)
    # du
    pat = 27.25 < T < 28.3
    dp = BG.idle(T, 1, gaze=(1, 0) if T > T_ENTER0 else (0, 0.2),
                 mouth="o" if pat else ("grin" if free else "flat"), brows="sad" if pat else "normal",
                 la=(20, -100) if pat and (T * 4) % 1 < 0.5 else (6, -8),
                 ra=(20, -100) if pat and (T * 4) % 1 >= 0.5 else (6, -8))
    actor(sc, DU, dp, (X_DU_B, 0, Z_DU_B), k=1.0, light=LT_DAY, name="du", shadow=0.4)
    # Trymacs steigt ein, geht zum Fahrer
    if T >= T_ENTER0 - 0.1:
        k = ease_io(seg(T, T_ENTER0, T_ENTER1))
        k2 = ease_io(seg(T, T_WALK0, T_WALK1))
        ax = lerp(lerp((X_BDOOR0 + X_BDOOR1) / 2, 640, k), X_DRV - 290, k2)
        az = lerp(lerp(ZB + 300, 1450, k), Z_DRV - 60, k2)
        shrug = 28.6 < T < 29.5
        card = T >= T_CARD
        ra = (15, -15)
        if shrug:
            ra = (60, -120)
        if card:
            r = ease_out(seg(T, T_CARD - 0.2, T_CARD + 0.15), 2)
            ra = (lerp(15, 70, r), lerp(-15, -100, r))
        la = (60, -120) if shrug else (15, -15)
        ap = BG.idle(T, 6, gaze=(1, 0) if T > T_WALK1 else (-0.5, 0.1),
                     mouth="grin" if card else ("o" if shrug else "flat"), brows="raised" if shrug else "normal",
                     walk=(T * 2.0) % 1 if (0 < k < 1 or 0 < k2 < 1) else 0, la=la, ra=ra)
        actor(sc, KAB, ap, (ax, 0, az), k=1.0, light=LT_DAY, name="kab", shadow=0.5)
        if T >= T_CARD - 0.2:
            hp = sc.hands["kab"]["R"]
            pk = ease_out(seg(T, T_CARD - 0.2, T_CARD + 0.15), 2)
            prop(sc, card_tex(), (100, 280), (hp[0] - 30, hp[1] + 40, hp[2] - 14), scale=0.5 + 0.2 * pk,
                 zbias=-10, yaw=0.0, follow=0.0)
    buf = sc.render()
    if T >= T_CARD:
        hp = sc.hands.get("kab", {}).get("R")
        if hp is not None:
            p_, z_ = cam.proj((hp[0] - 30, hp[1] - 40, hp[2] - 14))
            if z_ > 50:
                E.glow(buf, p_[0], p_[1], 260, (255, 230, 140), 0.55 + 0.15 * math.sin(T * 9))
                if T < T_CARD + 0.8:
                    glint(buf, p_[0], p_[1], math.sin(seg(T, T_CARD, T_CARD + 0.8) * math.pi), 200)
    if T_EURO <= T < T_FREE:
        k = ease_out(seg(T, T_EURO, T_EURO + 0.25), 2.5)
        sign_overlay(buf, cam, label_tex("euro", "40.000 €", w=640), 1.0, 0, -330, 260 * k, 0.36)
    if T_JEANS <= T < T_FREE:
        k = ease_out(seg(T, T_JEANS, T_JEANS + 0.25), 2.5)
        sign_overlay(buf, cam, label_tex("jeans", "AUS DER JEANS", fill=(120, 190, 255), size=110, w=720),
                     1.0, 0, -200, 230 * k, 0.32)
    if T >= T_FREE:
        k = ease_out(seg(T, T_FREE, T_FREE + 0.25), 2.5)
        sign_overlay(buf, cam, D.stamp_tex("GRATIS", (60, 200, 90), (255, 255, 255), -8), 1.0,
                     0, -560, 260 * k, 0.45)
    out = E.finish(buf, int(T * 30), warm=(0.02, 0.01, -0.01), bloom=0.15, bg=(200, 206, 214))
    if T < T_BUS + 0.3:
        out = E.hblur(out, 260 * (1 - seg(T, T_BUS, T_BUS + 0.3)) ** 2)
    if T_CARD <= T < T_CARD + 0.25:
        out = E.zoom_blur(out, 0.12 * (1 - seg(T, T_CARD, T_CARD + 0.25)))
    if T > T_LIKE - 0.3:
        out = E.hblur(out, 260 * seg(T, T_LIKE - 0.3, T_LIKE) ** 2)
    return out


# ================================================================== Like-Herz
T_LIKE, T_YARD = 37.65, 41.0
T_PRESS = 40.25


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


# ================================================================== Schulhof: Bodycheck + „Ich ruf deinen Vater an“
X_DU_Y, Z_DU_Y = -380.0, 1330.0
X_KB_Y0, Z_KB_Y = -760.0, 1420.0
X_KB_Y1 = -170.0
Z_BIG = 1330.0
T_RUN0, T_RUN1 = 42.45, 44.0
T_STEP0, T_STEP1 = 44.6, 45.3
T_BALL = 46.0
T_CHECK = 47.38
T_LIE = 48.3
T_SELFIE, T_FLASH = 50.0, 50.64
T_B2_IN, T_LAUGH, T_TALK = 50.9, 51.5, 52.7
T_PHONE, T_NEIN, T_VATER = 55.65, 57.42, 57.68
YC2 = [(-760, 2050), (-430, 2230), (420, 2350), (-1250, 1900), (900, 2100), (700, 2550)]


def big_state(T):
    """(x, y, rot, sit) des Großen."""
    if T < T_RUN0:
        return 1300.0, 0.0, 0.0
    if T < T_CHECK:
        k = ease_io(seg(T, T_RUN0, T_RUN1))
        return lerp(1300.0, 60.0, k), 0.0, 0.0
    k = seg(T, T_CHECK, T_LIE)
    x = lerp(60.0, 300.0, ease_out(k, 2))
    y = -260 * math.sin(k * math.pi) * (1 - k)
    rot = lerp(0, -88, ease_out(k, 2))
    return x, y, rot


def foto_tex():
    def mk():
        im = Image.new("RGBA", (300, 200), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([6, 40, 294, 194], radius=26, fill=(40, 40, 48), outline=OUT, width=7)
        d.rounded_rectangle([100, 10, 200, 50], radius=10, fill=(40, 40, 48), outline=OUT, width=6)
        d.ellipse([95, 65, 205, 175], fill=(140, 200, 255), outline=OUT, width=8)
        d.ellipse([125, 95, 155, 120], fill=(255, 255, 255))
        return tx(im)
    return static("foto", mk)


def yard_cam(T):
    if T < 42.3:
        k = ease_out(seg(T, T_YARD, 42.3), 2.5)
        return Cam.orbit((-200, -350, 1350), lerp(2300, 1500, k), lerp(0.0, -0.1, k), lerp(0.45, 0.08, k), 1100)
    if T < T_STEP0:
        k = ease_io(seg(T, 42.3, T_RUN1))
        return Cam.orbit((lerp(-200, 100, k), -420, 1340), lerp(1500, 1700, k), lerp(-0.1, 0.05, k), 0.06, 1100)
    if T < T_CHECK - 0.25:
        k = ease_out(seg(T, T_STEP0, T_STEP0 + 0.4), 3)
        return Cam.orbit((lerp(100, -60, k), lerp(-420, -560, k), lerp(1340, Z_KB_Y, k)),
                         lerp(1700, 1050, k) - 100 * seg(T, 45.0, T_CHECK), lerp(0.05, 0.35, k), 0.03, 1100)
    if T < T_SELFIE - 0.2:
        k = ease_io(seg(T, T_CHECK - 0.25, T_CHECK + 0.5))
        return Cam.orbit((lerp(-60, 550, k), lerp(-560, -300, k), 1360), lerp(1050, 1550, k), lerp(0.35, 0.1, k),
                         lerp(0.03, 0.12, k), 1100)
    if T < T_B2_IN:
        k = ease_out(seg(T, T_SELFIE - 0.2, T_SELFIE + 0.2), 3)
        return Cam.orbit((lerp(550, 820, k), lerp(-300, -200, k), Z_BIG), lerp(1550, 850, k), lerp(0.1, 0.2, k),
                         lerp(0.12, 0.3, k), 1100)
    if T < T_PHONE - 0.2:
        k = ease_io(seg(T, T_B2_IN, T_B2_IN + 0.6))
        return Cam.orbit((lerp(820, 300, k), lerp(-200, -560, k), lerp(Z_BIG, 1450, k)), lerp(850, 800, k),
                         lerp(0.2, 0.3, k), lerp(0.3, 0.04, k), 1100)
    if T < T_VATER - 0.1:
        k = ease_out(seg(T, T_PHONE - 0.2, T_PHONE + 0.2), 3)
        return Cam.orbit((lerp(300, X_KB_Y1, k), lerp(-560, -600, k), lerp(1450, Z_KB_Y, k)),
                         lerp(800, 620, k) - 50 * seg(T, T_PHONE, T_VATER), lerp(0.3, -0.25, k), 0.03, 1100)
    k = ease_io(seg(T, T_VATER - 0.1, T_VATER + 0.5))
    k2 = seg(T, T_VATER + 0.5, T_GYM)
    return Cam.orbit((lerp(X_KB_Y1, 150, k), lerp(-600, -520, k), lerp(Z_KB_Y, 1450, k)),
                     lerp(620, 1100, k) + 100 * k2, lerp(-0.25, 0.15, k), 0.05, 1100)


def sc_yard(T):
    cam = yard_cam(T)
    sc = new_scene(cam, (cam.to_cam((0, -400, 1350))[2], 6.0, 7.0))
    DC.yard_env(sc, cam)
    hit = T >= T_CHECK
    for i, ((x, z), sp) in enumerate(zip(YC2, KIDS)):
        look = (1 if x < 300 else -1, 0)
        mood = "o" if hit else "flat"
        jump = -25 * abs(math.sin(T * 7 + i)) if T_CHECK + 0.3 < T < T_CHECK + 1.8 else 0
        actor(sc, sp, BG.idle(T, 20 + i, mouth=mood, gaze=look, brows="raised" if hit else "normal"),
              (x, jump, z), k=0.95, light=LT_DAY, name=f"kid{i}", follow=0.4, yaw=0.0)
    # du
    scared = T_RUN0 < T < T_CHECK
    actor(sc, DU, BG.idle(T, 1, gaze=(1, 0), mouth="o" if scared else ("grin" if T > T_VATER + 0.8 else "flat"),
                          brows="raised" if scared else "normal",
                          la=(40, -100) if scared else (6, -8), ra=(40, -100) if scared else (6, -8)),
          (X_DU_Y, 0, Z_DU_Y), k=1.0, light=LT_DAY, name="du")
    # Trymacs: tritt vor, Bodycheck, später Handy
    step = ease_io(seg(T, T_STEP0, T_STEP1))
    lunge = 0.0
    if T_CHECK - 0.2 <= T < T_CHECK + 0.6:
        lunge = math.sin(seg(T, T_CHECK - 0.2, T_CHECK + 0.6) * math.pi)
    ax = lerp(X_KB_Y0, X_KB_Y1, step) + 140 * lunge
    az = lerp(Z_KB_Y, Z_BIG + 10, step)
    ra, la = (15, -15), (15, -15)
    if lunge > 0:
        ra = (lerp(15, 70, lunge), lerp(-15, -80, lunge))
        la = (lerp(15, 70, lunge), lerp(-15, -80, lunge))
    phone = T >= T_PHONE
    if phone:
        r = ease_out(seg(T, T_PHONE, T_PHONE + 0.3), 2)
        ra = (lerp(15, 150, r), lerp(-15, -150, r))
    talk = T_VATER <= T < 59.1 and (T * 6) % 1 < 0.5
    nein = T_NEIN <= T < T_NEIN + 0.25
    ap = BG.idle(T, 6, gaze=(1, 0.05), mouth="open" if (talk or nein) else ("grin" if T > 59.1 else "flat"),
                 brows="angry" if 46.6 < T < T_CHECK + 0.4 else "normal", ra=ra, la=la,
                 walk=(T * 2.2) % 1 if 0 < step < 1 else 0)
    actor(sc, KAB, ap, (ax, 0, az), k=1.0, light=LT_DAY, name="kab", shadow=0.55, rot=-8 * lunge,
          squash=0.05 * lunge)
    if phone:
        hp = sc.hands["kab"]["R"]
        prop(sc, D.phone_tex(True), (20, 35), (hp[0], hp[1] - 10, hp[2] - 10), scale=1.4, zbias=-8)
    # Der Große: rennt an, fliegt, liegt, will ein Foto
    bx, by, brot = big_state(T)
    lying = T >= T_LIE
    selfie = T >= T_SELFIE
    bp = BG.idle(T, 8, gaze=(-1, 0.1) if not hit else (0, -0.3),
                 mouth="o" if (hit and not selfie) else ("grin" if selfie else "teeth"),
                 brows="angry" if not hit else ("raised" if not selfie else "normal"),
                 la=(60, -40) if not hit else (20, -40),
                 ra=(60, -40) if not hit else ((160, -20) if selfie else (20, -40)),
                 walk=(T * 3.2) % 1 if T_RUN0 < T < T_RUN1 else 0, blink=False if hit and not selfie else
                 BG.blink(T, 8))
    actor(sc, BIG, bp, (bx, by - (60 if lying else 0), Z_BIG), k=1.0, rot=brot, light=LT_DAY, name="big",
          shadow=0.5 if not lying else 0.3, thick=9.0 if not lying else 0)
    if selfie:
        bh = sc.hands["big"]["R"]
        prop(sc, foto_tex(), (150, 100), (bh[0], bh[1] - 40, bh[2] - 10), scale=0.8, zbias=-8)
    # Kumpel (B2): kommt dazu, lacht, wird kreidebleich
    if T >= T_B2_IN - 0.1:
        walk2 = ease_io(seg(T, T_B2_IN, T_B2_IN + 0.8))
        x2 = lerp(1300, 380, walk2)
        back = ease_io(seg(T, 58.8, 59.6))
        x2 += 300 * back
        laugh = T_LAUGH < T < 52.1
        talk2 = T_TALK <= T < 54.3 and (T * 6) % 1 < 0.5
        fear = T >= T_VATER + 0.2
        p2 = BG.idle(T, 51, gaze=(-1, 0), mouth="open" if (talk2 or (laugh and (T * 7) % 1 < 0.5)) else
                     ("o" if fear else "grin"), brows="sad" if fear else ("angry" if T < T_PHONE else "raised"),
                     walk=(T * 2.4) % 1 if (0 < walk2 < 1 or 0 < back < 1) else 0,
                     la=(60, -60) if laugh else (6, -8))
        bsq = 0.06 * math.sin(T * 30) if laugh else 0.0
        actor(sc, B2, p2, (x2, 0, 1450), k=0.95, light=LT_DAY, name="b2", shadow=0.45, squash=bsq)
        if fear:
            prop(sc, static("sweat", sweat_tex), (20, 0), (x2 + 60, -470 + 40 * seg(T, T_VATER, T_VATER + 0.8), 1440),
                 scale=1.0, zbias=-5)
    buf = sc.render()
    # Bodycheck: Druckwelle
    if T_CHECK <= T < T_CHECK + 1.0:
        age = T - T_CHECK
        p_, z_ = cam.proj((bx - 120, -600, Z_BIG))
        if z_ > 50:
            E.glow(buf, p_[0], p_[1], 220, (255, 250, 220), 0.7 * math.exp(-age * 5))
            g = np.zeros((H, W, 3), np.float32)
            for j in range(3):
                rr = int(30 + 1100 * ease_out(seg(age, j * 0.08, 0.7 + j * 0.08), 2))
                cv2.circle(g, (int(p_[0]), int(p_[1])), rr, (1, 1, 1), 8)
            buf[..., :3] += cv2.GaussianBlur(g, (0, 0), 3) * 0.3 * (1 - seg(age, 0.1, 0.9))
    if T_FLASH <= T < T_FLASH + 0.4:
        buf[..., :3] += (1 - seg(T, T_FLASH, T_FLASH + 0.3)) * 0.35
    # Fußball-Symbol bei „Vom Fußballplatz“
    if T_BALL <= T < T_CHECK - 0.1:
        k = ease_out(seg(T, T_BALL, T_BALL + 0.25), 2.5)
        sign_overlay(buf, cam, KB.ball_tex((245, 245, 245)), 1.0, 0, -600, 110 * k, 1.0)
    if T >= T_VATER:
        k = ease_out(seg(T, T_VATER, T_VATER + 0.25), 2.5)
        sign_overlay(buf, cam, call_tex("DEIN VATER", (40, 150, 80)), 1.0, -260, -400, 160 * k, 1.67)
    out = E.finish(buf, int(T * 30), warm=(0.03, 0.015, -0.02), bloom=0.18, bg=(110, 170, 232))
    if T < T_YARD + 0.3:
        k = 1 - seg(T, T_YARD, T_YARD + 0.3)
        out = E.zoom_blur(out, 0.3 * k * k)
    if T_CHECK <= T < T_CHECK + 0.06:
        out = out + (1 - out) * 0.35
    if T_CHECK <= T < T_CHECK + 0.6:
        a = 24 * (1 - seg(T, T_CHECK, T_CHECK + 0.6))
        out = E.shift(out, math.sin(T * 90) * a, math.cos(T * 77) * a, 0, 1.02)
    if T > T_GYM - 0.3:
        out = E.hblur(out, 260 * seg(T, T_GYM - 0.3, T_GYM) ** 2)
    return out


# ================================================================== Turnhalle: Boxen, Sandsack hält, Hand nicht
T_GYM = 59.85
ZG = 2300.0
T_GLOVE, T_WIND, T_PUNCH, T_CRACK, T_8W = 62.6, 63.7, 64.3, 66.5, 68.35
X_KB_G, Z_KB_G = -160.0, 1300.0
X_BAG, Z_BAG = 230.0, 1360.0
GYM_KIDS = [(-760, 1600), (-560, 1720), (-980, 1800), (620, 1650), (860, 1780), (1060, 1620)]


def bag_tex():
    def mk():
        im = Image.new("RGBA", (300, 1300), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.line([(150, 0), (150, 300)], fill=(60, 60, 66), width=10)
        for x in (90, 210):
            d.line([(150, 300), (x, 380)], fill=(60, 60, 66), width=8)
        d.rounded_rectangle([40, 370, 260, 1290], radius=60, fill=(170, 40, 40), outline=OUT, width=9)
        d.rectangle([40, 470, 260, 500], fill=(30, 30, 34))
        d.rectangle([40, 1150, 260, 1180], fill=(30, 30, 34))
        d.rounded_rectangle([64, 540, 100, 1100], radius=18, fill=(210, 80, 80))
        return tx(im)
    return static("sandbag", mk)


def gloves_tex():
    def mk():
        im = Image.new("RGBA", (260, 160), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        for x in (10, 130):
            d.rounded_rectangle([x, 10, x + 120, 140], radius=50, fill=(200, 30, 40), outline=OUT, width=7)
            d.rectangle([x + 10, 110, x + 110, 150], fill=(240, 240, 240), outline=OUT, width=5)
        return tx(im)
    return static("gloves2", mk)


def pad_tex():
    def mk():
        im = Image.new("RGBA", (620, 300), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([20, 60, 600, 240], radius=80, fill=(40, 40, 48), outline=OUT, width=9)
        d.rectangle([90, 125, 190, 175], fill=(230, 230, 236))
        d.rectangle([115, 100, 165, 200], fill=(230, 230, 236))
        for cx, cy, c in ((450, 115, (240, 70, 70)), (510, 150, (70, 200, 90)), (390, 150, (70, 130, 240)),
                          (450, 185, (250, 200, 40))):
            d.ellipse([cx - 22, cy - 22, cx + 22, cy + 22], fill=c, outline=OUT, width=4)
        d.line([(60, 30), (580, 270)], fill=OUT, width=44)
        d.line([(60, 30), (580, 270)], fill=(240, 40, 40), width=28)
        return tx(im)
    return static("pad", mk)


def wochen_tex():
    def mk():
        im = Image.new("RGBA", (760, 500), (0, 0, 0, 0))
        pd = Image.fromarray((np.clip(pad_tex(), 0, 1) * 255).astype(np.uint8)).resize((520, 252))
        im.alpha_composite(pd, (120, 0))
        d = ImageDraw.Draw(im)
        f = font("anton", 150)
        s = "8 WOCHEN"
        d.text((380 - d.textlength(s, font=f) / 2, 260), s, font=f, fill=(255, 80, 60), stroke_width=10,
               stroke_fill=OUT)
        return tx(im)
    return static("wochen", mk)


def gym_cam(T):
    if T < 61.0:
        k = ease_out(seg(T, T_GYM, 61.0), 2.5)
        return Cam.orbit((0, -450, 1500), lerp(2300, 1700, k), lerp(-0.3, 0.0, k), lerp(0.3, 0.1, k), 1100)
    if T < T_WIND - 0.2:
        k = ease_io(seg(T, 61.0, 61.6))
        return Cam.orbit((lerp(0, X_KB_G, k), lerp(-450, -560, k), lerp(1500, Z_KB_G, k)), lerp(1700, 720, k),
                         lerp(0.0, -0.3, k), 0.05, 1100)
    if T < T_PUNCH + 0.9:
        k = ease_io(seg(T, T_WIND - 0.2, T_WIND + 0.3))
        return Cam.orbit(((X_KB_G + X_BAG) / 2, -650, 1330), lerp(720, 950, k) - 120 * seg(T, T_PUNCH, T_PUNCH + 0.4),
                         lerp(-0.3, 0.45, k), 0.03, 1100)
    if T < T_CRACK - 0.2:
        k = ease_io(seg(T, T_PUNCH + 0.9, T_PUNCH + 1.5))
        return Cam.orbit((X_BAG, -800, Z_BAG), lerp(830, 1200, k), lerp(0.45, 0.1, k), 0.05, 1100)
    if T < T_8W - 0.2:
        k = ease_out(seg(T, T_CRACK - 0.2, T_CRACK + 0.1), 3)
        return Cam.orbit((X_KB_G + 60, -560, Z_KB_G), lerp(1200, 560, k), lerp(0.1, -0.25, k), 0.03, 1100)
    k = ease_io(seg(T, T_8W - 0.2, T_8W + 0.4))
    k2 = seg(T, T_8W, T_HALL)
    return Cam.orbit((0, -450, 1450), lerp(560, 1500, k) + 100 * k2, lerp(-0.25, 0.05, k), 0.08, 1100)


def sc_gym(T):
    cam = gym_cam(T)
    sc = new_scene(cam, (cam.to_cam((0, -400, 1400))[2], 6.0, 7.0))
    sc.planes.append(lambda b: E.plane(b, cam, KB.gym_wall(False), (-1600, -1700, ZG), (1, 0, 0), (0, 1, 0),
                                       dof=sc.dof))
    sc.planes.append(lambda b: E.plane(b, cam, KB.gym_floor(), (-1600, 0, ZG), (1, 0, 0), (0, 0, -1), dof=sc.dof))
    hurt = T >= T_CRACK
    for i, ((x, z), sp) in enumerate(zip(GYM_KIDS, KIDS + KIDS)):
        look = (1 if x < X_KB_G else -1, 0)
        mood = "o" if T > T_PUNCH else ("smile" if i % 2 else "flat")
        if hurt:
            mood = "frown"
        actor(sc, sp, BG.idle(T, 70 + i, gaze=look, mouth=mood, brows="raised" if T > T_PUNCH else "normal"),
              (x, 0, z), k=0.92, light=LT_DAY, name=f"g{i}", shadow=0.4)
    actor(sc, DU, BG.idle(T, 1, gaze=(1, 0), mouth="o" if T > T_PUNCH else "flat",
                          brows="raised" if T > T_PUNCH else "normal"), (-480, 0, 1180), k=1.0, light=LT_DAY,
          name="du")
    tp = BG.idle(T, 7, gaze=(1, 0), mouth="open" if (60.0 <= T < 61.2 and (T * 6) % 1 < 0.5) else
                 ("o" if T > T_PUNCH else "flat"), brows="raised" if T > T_PUNCH else "normal",
                 ra=(6, -8), la=(40, -90))
    actor(sc, TEACH, tp, (-760, 0, 1350), k=1.0, light=LT_DAY, name="teach", shadow=0.5)
    th = sc.hands["teach"]["L"]
    prop(sc, KB.whistle_tex(), (45, 30), (th[0], th[1] - 10, th[2] - 8), scale=0.8, zbias=-5)
    # Sandsack: kleiner Schwung
    sw = 0.0
    if T >= T_PUNCH:
        sw = 4.0 * math.sin((T - T_PUNCH) * 7) * math.exp(-(T - T_PUNCH) * 1.5)
    prop(sc, bag_tex(), (150, 1300), (X_BAG + 30 * sw, 0, Z_BAG), scale=1.0, yaw=0.0, follow=0.0)
    gloved = T >= T_GLOVE
    sp = TRYG if gloved else KAB
    wind = ease_io(seg(T, T_WIND, T_PUNCH - 0.08))
    fire = seg(T, T_PUNCH - 0.08, T_PUNCH + 0.03)
    ra = (lerp(lerp(15, 60, wind), 95, fire), lerp(lerp(-15, -120, wind), -5, fire))
    if T > T_PUNCH + 0.4:
        bk = ease_io(seg(T, T_PUNCH + 0.4, T_PUNCH + 0.8))
        ra = (lerp(95, 40, bk), lerp(-5, -90, bk))
    la = (40, -90) if gloved else (15, -15)
    if T < T_GLOVE:
        ra = (40, -90)
        la = (40, -90)
    if hurt:
        shake = math.sin(T * 40) * 25 * (1 - seg(T, T_CRACK + 0.8, T_CRACK + 1.6))
        ra = (60 + shake, -110)
    ap = BG.idle(T, 6, gaze=(1, 0) if not hurt else (0.6, 0.3),
                 mouth="flat" if T < T_PUNCH else ("smile" if not hurt else "o"),
                 brows="angry" if T_WIND < T < T_PUNCH + 0.3 else ("sad" if hurt else "normal"), ra=ra, la=la)
    sq = 0.07 * math.sin(seg(T, T_PUNCH - 0.05, T_PUNCH + 0.25) * math.pi) if T_PUNCH - 0.05 <= T < T_PUNCH + 0.25 \
        else 0.0
    actor(sc, sp, ap, (X_KB_G, 0, Z_KB_G), k=1.0, light=LT_DAY, name="kab", shadow=0.55, squash=sq)
    if 61.9 <= T < T_GLOVE:
        hp = sc.hands["kab"]["R"]
        prop(sc, gloves_tex(), (130, 150), (hp[0] + 20, hp[1], hp[2] - 10), scale=0.6, zbias=-8)
    buf = sc.render()
    hp = sc.hands["kab"]["R"]
    if T_PUNCH <= T < T_PUNCH + 0.7:
        p_, z_ = cam.proj((X_BAG - 90, -800, Z_BAG - 20))
        if z_ > 50:
            E.glow(buf, p_[0], p_[1], 300 * cam.f / z_, (255, 240, 200), 0.45 * math.exp(-(T - T_PUNCH) * 6))
    if T_CRACK <= T < T_CRACK + 1.2:
        p_, z_ = cam.proj(hp)
        if z_ > 50:
            age = T - T_CRACK
            E.glow(buf, p_[0], p_[1], 200, (255, 80, 60), 0.8 * math.exp(-age * 3))
            g = np.zeros((H, W, 3), np.float32)
            for j in range(10):
                a = j / 10 * 2 * math.pi
                r0, r1 = 50 + 300 * age, 120 + 420 * age
                cv2.line(g, (int(p_[0] + math.cos(a) * r0), int(p_[1] + math.sin(a) * r0)),
                         (int(p_[0] + math.cos(a) * r1), int(p_[1] + math.sin(a) * r1)), (1, 0.9, 0.3), 10)
            buf[..., :3] += g * 0.6 * (1 - seg(age, 0.2, 1.2))
    if T >= T_8W:
        k = ease_out(seg(T, T_8W, T_8W + 0.3), 2.5)
        sign_overlay(buf, cam, wochen_tex(), 1.0, 0, -560, 300 * k, 0.66)
    out = E.finish(buf, int(T * 30), warm=(0.03, 0.015, -0.015), bloom=0.2, bg=(220, 210, 190))
    if T < T_GYM + 0.3:
        out = E.hblur(out, 260 * (1 - seg(T, T_GYM, T_GYM + 0.3)) ** 2)
    if T_PUNCH <= T < T_PUNCH + 0.05:
        out = out + (1 - out) * 0.25
    if T_PUNCH <= T < T_PUNCH + 0.5:
        a = 22 * (1 - seg(T, T_PUNCH, T_PUNCH + 0.5))
        out = E.shift(out, math.sin(T * 90) * a, math.cos(T * 77) * a, 0, 1.02)
    if T_CRACK <= T < T_CRACK + 0.25:
        out = E.zoom_blur(out, 0.15 * (1 - seg(T, T_CRACK, T_CRACK + 0.25)))
    if T > T_HALL - 0.3:
        out = E.hblur(out, 260 * seg(T, T_HALL - 0.3, T_HALL) ** 2)
    return out


# ================================================================== Flur am Abend: Pizza, neue Frisur, Abspann
T_HALL, T_END = 70.55, 81.7
ZH = DC.ZH
X_DOOR0, X_DOOR1 = DC.X_DOOR0, DC.X_DOOR1
X_MOM_H, Z_MOM_H = -330.0, 1150.0
X_KB_H, Z_KB_H = 60.0, 1080.0
X_DU_H, Z_DU_H = -620.0, 1060.0
T_MOM_IN, T_RUHIG, T_PIZZA, T_ALLE, T_OUT0, T_OUT1, T_NEU = 70.75, 75.1, 75.95, 77.38, 78.2, 79.1, 80.5


def pizza_tex(n):
    def mk():
        im = Image.new("RGBA", (420, 120 + n * 46), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        for k in range(n):
            y = im.height - 80 - k * 46
            x = 20 + int(10 * math.sin(k * 1.9))
            d.rectangle([x, y, x + 360, y + 60], fill=(236, 214, 170), outline=OUT, width=6)
            d.rectangle([x + 20, y + 18, x + 340, y + 26], fill=(220, 60, 40))
        return tx(im)
    return static(("pizza", n), mk)


def q_tex():
    def mk():
        im = Image.new("RGBA", (200, 220), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.text((40, -10), "?", font=font("anton", 210), fill=(255, 255, 255), stroke_width=10, stroke_fill=OUT)
        return tx(im)
    return static("qmark", mk)


def hall_cam(T):
    if T < 71.9:
        k = ease_io(seg(T, T_HALL, 71.9))
        return Cam.orbit((lerp(250, 0, k), -450, 1250), lerp(1500, 1300, k), lerp(0.3, 0.1, k), 0.04, 1100)
    if T < T_RUHIG - 0.3:
        k = ease_io(seg(T, 71.9, 72.4))
        return Cam.orbit((lerp(0, X_MOM_H + 60, k), lerp(-450, -470, k), lerp(1250, Z_MOM_H, k)),
                         lerp(1300, 850, k), lerp(0.1, -0.2, k), 0.04, 1100)
    if T < T_ALLE - 0.2:
        k = ease_out(seg(T, T_RUHIG - 0.3, T_RUHIG), 3)
        return Cam.orbit((lerp(X_MOM_H + 60, X_KB_H, k), lerp(-470, -540, k), lerp(Z_MOM_H, Z_KB_H, k)),
                         lerp(850, 700, k) - 80 * seg(T, T_RUHIG, T_ALLE), lerp(-0.2, 0.05, k), 0.03, 1100)
    if T < T_NEU - 0.2:
        k = ease_io(seg(T, T_ALLE - 0.2, T_ALLE + 0.4))
        k2 = ease_io(seg(T, T_OUT0, T_OUT1))
        return Cam.orbit((lerp(X_KB_H, 0, k), -480, lerp(Z_KB_H, 1250, k)), lerp(700, 1500, k) + 150 * k2,
                         lerp(0.05, 0.1, k) - 0.1 * k2, 0.05, 1100)
    if T < T_END:
        k = ease_out(seg(T, T_NEU - 0.2, T_NEU + 0.1), 3)
        return Cam.orbit(((X_DOOR0 + X_DOOR1) / 2 - 60, -560, ZH - 260), lerp(1250, 600, k),
                         lerp(-0.1, -0.15, k), 0.03, 1100)
    k = ease_io(seg(T, T_END, 83.5))
    return Cam.orbit((lerp((X_DOOR0 + X_DOOR1) / 2 - 60, 0, k), lerp(-560, -470, k), lerp(ZH - 260, 1150, k)),
                     lerp(600, 1350, k), lerp(-0.15, 0.08, k), 0.05, 1100)


def sc_hall(T):
    cam = hall_cam(T)
    sc = new_scene(cam, (cam.to_cam((0, -400, Z_KB_H))[2], 6.0, 7.0))
    sc.planes.append(lambda b: E.quad3d(b, cam, DC.outside_tex(), [(X_DOOR0 - 300, -1000, ZH + 500),
                                                                   (X_DOOR1 + 300, -1000, ZH + 500),
                                                                   (X_DOOR1 + 300, 100, ZH + 500),
                                                                   (X_DOOR0 - 300, 100, ZH + 500)], 3))
    zw = cam.to_cam(((X_DOOR0 + X_DOOR1) / 2, -400, ZH))[2]
    sc.add(zw, lambda b: E.quad3d(b, cam, DC.hall_wall2(), [(-1500, -BG.FLOOR_H, ZH), (900, -BG.FLOOR_H, ZH),
                                                            (900, 0, ZH), (-1500, 0, ZH)], sc.coc(ZH)))
    sc.planes.append(lambda b: E.plane(b, cam, DC.hall_floor(), (-1500, 0, ZH), (1, 0, 0), (0, 0, -1), dof=sc.dof))
    a = ease_io(seg(T, 70.6, 71.1)) * 1.45 * (1 - ease_io(seg(T, 71.6, 72.0))) - \
        ease_io(seg(T, T_OUT0, T_OUT0 + 0.4)) * 1.45
    hx = X_DOOR1
    fx_, fz_ = hx - 240 * math.cos(a), ZH - 240 * math.sin(a)
    sc.add(zw - 120 * math.sin(a), lambda b: E.quad3d(b, cam, DC.door_tex2(), [(fx_, -860, fz_), (hx, -860, ZH),
                                                                                (hx, 0, ZH), (fx_, 0, fz_)]))
    # Mama
    if T >= T_MOM_IN - 0.1:
        k = ease_io(seg(T, T_MOM_IN, 71.9))
        mx, mz = lerp(480, X_MOM_H, k), lerp(ZH + 200, Z_MOM_H, k)
        talk = (72.2 <= T < 73.3) and (T * 6) % 1 < 0.5
        conf = T >= T_OUT1 + 0.2
        mp = BG.idle(T, 5, gaze=(1, -0.2) if T > 71.9 else (0, 0),
                     mouth="open" if talk else ("o" if conf else "smile"), brows="raised" if conf else "normal",
                     walk=(T * 2) % 1 if k < 1 else 0, la=(30, -20), ra=(6, -8))
        actor(sc, MOM, mp, (mx, 0, mz), k=1.0, light=LT_WARM, name="mom", shadow=0.45)
        hp = sc.hands["mom"]["L"]
        prop(sc, DC.bag_tex(), (80, 40), (hp[0], hp[1], hp[2] - 6), scale=0.9, zbias=-3)
    actor(sc, DU, BG.idle(T, 1, gaze=(1, 0), mouth="grin" if T_ALLE < T < T_OUT1 else
                          ("o" if T > T_OUT1 + 0.2 else "flat"), brows="raised" if T > T_OUT1 + 0.2 else "normal"),
          (X_DU_H, 0, Z_DU_H), k=1.0, light=LT_WARM, name="du")
    # Trymacs
    out_k = ease_io(seg(T, T_OUT0, T_OUT1))
    kx = lerp(X_KB_H, (X_DOOR0 + X_DOOR1) / 2, out_k)
    kz = lerp(Z_KB_H, ZH - 60, out_k)
    new = T >= T_OUT1 + 0.1
    talk = (T_RUHIG - 0.05 <= T < T_RUHIG + 0.5 or 75.9 <= T < 76.8) and (T * 6) % 1 < 0.5
    ra = (15, -15)
    if T_PIZZA - 0.1 <= T < 77.3:
        ra = (150, -150)
    if T >= T_END + 0.4:
        ra = (lerp(15, 160, ease_out(seg(T, T_END + 0.4, T_END + 0.7))), -20 + 25 * math.sin(T * 9))
    ip = BG.idle(T, 6, gaze=(-1, 0) if T < T_RUHIG - 0.3 else ((0, 0) if not new else (-1, 0.05)),
                 mouth="open" if talk else ("grin" if new else "smile" if T > T_ALLE else "flat"),
                 brows="normal", ra=ra, la=(15, -15), walk=(T * 2) % 1 if 0 < out_k < 1 else 0)
    actor(sc, TRYN if new else KAB, ip, (kx, 0, kz), k=1.0, light=LT_WARM, name="kab", shadow=0.5)
    if T_PIZZA - 0.1 <= T < 77.3:
        hp = sc.hands["kab"]["R"]
        prop(sc, D.phone_tex(True), (20, 35), (hp[0], hp[1] - 10, hp[2] - 10), scale=1.4, zbias=-8)
    if T >= T_ALLE:
        k = ease_out(seg(T, T_ALLE, T_ALLE + 0.3), 2.5)
        n = min(12, 3 + int((T - T_ALLE) * 14))
        prop(sc, pizza_tex(n), (210, 120 + n * 46), (lerp(-1500, -930, k), 0, 1000), scale=0.8, yaw=0.0, follow=0.0)
    buf = sc.render()
    lp, lz = cam.proj((-1500 + 300 + 800, -BG.FLOOR_H + 340, ZH - 5))
    if lz > 50:
        E.glow(buf, lp[0], lp[1], 1000 * cam.f / lz, (255, 200, 120), 0.4)
    if T_ALLE <= T < T_OUT0:
        k = ease_out(seg(T, T_ALLE, T_ALLE + 0.25), 2.5)
        sign_overlay(buf, cam, label_tex("pizza", "PIZZA FÜR ALLE", size=110, w=760), 1 - seg(T, T_OUT0 - 0.3, T_OUT0),
                     0, -600, 260 * k, 0.3)
    if T_OUT1 + 0.2 <= T < T_END:
        for j, (x, t0) in enumerate(((-260, T_OUT1 + 0.25), (-120, T_OUT1 + 0.45))):
            k = ease_out(seg(T, t0, t0 + 0.25), 2.5)
            sign_overlay(buf, cam, q_tex(), 1.0, x + 20 * math.sin(T * 3 + j), -380, 110 * k, 1.1)
    if T_NEU <= T < T_END:
        k = ease_out(seg(T, T_NEU, T_NEU + 0.25), 2.5)
        sign_overlay(buf, cam, label_tex("frisur", "NEUE FRISUR", size=120, w=700), 1.0, 0, -600, 250 * k, 0.33)
    rr = cam.R.T @ np.array([1.0, 0, 0])
    uu = cam.R.T @ np.array([0, 1.0, 0])
    if T >= T_END:
        for j, (kind, t0) in enumerate((("save", T_END + 0.05), ("share", 83.35))):
            if T >= t0:
                k = ease_out(seg(T, t0, t0 + 0.45), 2.5)
                th = (1 - k) * 4 * math.pi + 0.25 * math.sin((T - t0) * 2)
                c = cam.C + cam.fwd() * 1000 + rr * (-190 if j == 0 else 190) + uu * -560
                coin(buf, cam, DC.icon_tex(kind), DC.icon_tex(kind), c, 300 * k, th, depth=40, edge=(150, 150, 160))
    out = E.finish(buf, int(T * 30), warm=(0.05, 0.02, -0.02), bloom=0.25, bg=(60, 40, 50))
    if T < T_HALL + 0.3:
        out = E.hblur(out, 260 * (1 - seg(T, T_HALL, T_HALL + 0.3)) ** 2)
    if T_NEU <= T < T_NEU + 0.25:
        out = E.zoom_blur(out, 0.15 * (1 - seg(T, T_NEU, T_NEU + 0.25)))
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
    add(A.whoosh(0.3), T_KIT, 0.4)
    for k in range(3):
        add(tone(330 - k * 60, 0.25, 0.3, 4), T_WLAN + k * 0.18)
    add(A.whoosh(0.25), T_GRAB, 0.4)
    for k in range(6):
        add(tone(1400, 0.07, 0.12, 20), 19.6 + k * 0.15)
    add(A.tick(), T_CLOCK, 0.6)
    add(A.whoosh(0.3), T_CLOCK, 0.4)
    for k in range(4):
        add(tone(880, 0.35, 0.22, 3) + 0, T_RING + k * 0.5)
        add(tone(1100, 0.35, 0.15, 3), T_RING + k * 0.5 + 0.12)
    add(ding(), T_OK, 0.6)
    add(sparkle(), T_OK, 0.9)
    add(A.whoosh(0.35), T_BUS - 0.25, 0.7)
    # --- Bus
    x = tt(T_LIKE - T_BUS)
    env = np.array([bus_speed(T_BUS + i / SR) / 900 for i in range(0, len(x), 441)])
    env = np.repeat(env, 441)[:len(x)]
    add(KS.lowpass(A.noise(len(x)), 160) * (0.35 + 0.9 * env) * 1.2, T_BUS)
    add(KS.lowpass(A.noise(int(0.45 * SR)), 3000) * np.exp(-tt(0.45) * 6) * 0.35, T_DOOR_O)
    steps(T_ENTER0, T_ENTER1, 0.3, 0.5)
    add(KS.thud(), T_ENTER1, 0.6)
    add(A.whoosh(0.2), 28.6, 0.3)
    steps(T_WALK0, T_WALK1, 0.3, 0.45)
    add(A.whoosh(0.4), T_CARD - 0.15, 0.6)
    add(sparkle(), T_CARD, 1.0)
    add(sweep(400, 1600, 0.5, 0.12), T_CARD)
    for k in range(5):
        add(tone(1800 + k * 300, 0.1, 0.1, 14), T_EURO + k * 0.07)
    add(pop(), T_EURO, 0.8)
    add(pop(), T_JEANS, 0.7)
    add(ding(), T_FREE, 0.6)
    add(KS.lowpass(A.noise(int(0.45 * SR)), 3000) * np.exp(-tt(0.45) * 6) * 0.3, 36.5)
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
    steps(T_RUN0, T_RUN1, 0.17, 0.55)
    add(KS.heartbeat(2, 80, 0.5), 42.6)
    steps(T_STEP0, T_STEP1, 0.3, 0.5)
    add(A.whoosh(0.2), T_BALL, 0.4)
    add(A.whoosh(0.3), T_CHECK - 0.25, 0.8)
    add(A.punch(), T_CHECK, 1.0)
    add(A.boom(36, 1.6), T_CHECK, 0.9)
    add(KS.thud(), T_LIE, 0.7)
    add(KS.drone(0.8, 40), T_CHECK + 0.05, 0.3)
    add(KS.lowpass(A.noise(int(0.12 * SR)), 5000) * np.exp(-tt(0.12) * 30) * 0.6, T_FLASH)
    add(tone(2400, 0.1, 0.15, 20), T_FLASH + 0.02)
    steps(T_B2_IN, T_B2_IN + 0.8, 0.27, 0.4)
    add(pop(), T_PHONE, 0.6)
    add(A.whoosh(0.25), T_PHONE, 0.3)
    add(KS.drone(1.0, 55), T_VATER, 0.35)
    for k in range(2):
        add(tone(440, 0.8, 0.12, 1.5), T_VATER + 0.4 + k * 1.0)
    add(A.whoosh(0.35), T_GYM - 0.25, 0.7)
    # --- Turnhalle
    add(whistle(0.6), T_GYM + 0.3, 1.0)
    add(A.whoosh(0.3), 61.9, 0.4)
    add(KS.thud(), T_GLOVE, 0.4)
    add(A.whoosh(0.4), T_WIND, 0.5)
    add(sweep(300, 900, T_PUNCH - T_WIND, 0.08), T_WIND)
    add(A.punch(), T_PUNCH, 1.0)
    add(A.boom(34, 1.4), T_PUNCH, 0.8)
    add(KS.thud(), T_PUNCH + 0.02, 0.6)
    add(tone(90, 0.6, 0.2, 5), 65.3)
    add(crumble(0.35) * 0.6, T_CRACK)
    add(tone(2200, 0.5, 0.15, 6), T_CRACK)
    add(sweep(900, 250, 0.9, 0.18), T_CRACK + 0.05)
    for k, f in enumerate((392, 370, 349, 330)):
        add(wah(f, 0.3), T_8W + 0.2 + k * 0.3, 0.9)
    add(A.whoosh(0.35), T_HALL - 0.25, 0.7)
    # --- Flur + Abspann
    add(sweep(260, 420, 0.5, 0.08), 70.6)
    steps(T_MOM_IN, 71.9, 0.27, 0.4)
    add(A.whoosh(0.25), T_RUHIG - 0.3, 0.4)
    add(pop(), T_PIZZA, 0.6)
    for k in range(9):
        add(KS.thud(), T_ALLE + 0.07 + k * 0.07, 0.25)
    add(ding(), T_ALLE + 0.1, 0.5)
    steps(T_OUT0, T_OUT1, 0.3, 0.45)
    add(A.whoosh(0.3), T_NEU, 0.6)
    add(sparkle(), T_NEU, 0.9)
    for t0 in (T_END + 0.05, 83.35):
        add(pop(), t0, 0.9)
        add(A.whoosh(0.35), t0, 0.4)
    # --- Musik
    mus = A.music(TOTAL)
    xx = np.arange(n) / SR
    g = np.full(n, 0.42)
    for a, b, gg in ((D.T_KH0, D.T_KH, 0.22), (T_CHECK - 0.4, T_CHECK + 0.8, 0.15), (T_WIND, T_PUNCH + 0.6, 0.18),
                     (T_VATER, T_GYM, 0.25), (T_CRACK, T_CRACK + 1.0, 0.2)):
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
RED_WORDS = {"bodyguard", "fast.", "zwölf", "eier.", "trymacs.", "pizzabote.", "kampfgewicht.", "wlan", "weg.",
             "telekom", "persönlich.", "bus.", "fahrkarte.", "pokémon-karte", "40.000", "twitch-streamer.", "euro.", "jeanshose.",
             "gratis.", "like", "passiert,", "bodycheck.", "foto.", "papa", "vater", "boxen.", "schlag.",
             "hand", "zocken.", "ruhig.", "pizza.", "alle.", "keiner.", "frisur.", "speicher", "braucht."}
FIX = {"Glücksrat": "Glücksrad", "Habib?": "Khabib?", "Trimax": "Trymacs", "Trimax.": "Trymacs.",
       "Trimax,": "Trymacs,", "rufe": "ruf", "Ist": "Isst", "Mutter.": "Mutter:", "lacht.": "lacht:",
       "sagt,": "sagt:", "Handy.": "Handy:"}


def load_words():
    raw = json.load(open(os.path.join(C.WORK, "words.json")))
    merged = []
    for w in raw:
        w = dict(w)
        if merged and (w["w"].startswith("-") or w["w"].startswith(".000")):
            merged[-1]["w"] += w["w"]
            merged[-1]["e"] = w["e"]
            continue
        merged.append(w)
    out = []
    for w in merged:
        s = FIX.get(w["w"], w["w"])
        if s == "7":
            s = "Sieben"
        if s == "2":
            s = "Zwei"
        if s == "8":
            s = "Acht"
        out.append({"w": s, "t0": w["s"], "t1": w["e"], "red": s.lower() in RED_WORDS or
                    s.lower().rstrip(".,!?:") + "." in RED_WORDS})
    return out


GROUPS = None


def caption_y(name, T):
    return {"roulette": 1500}.get(name, 1380)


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
        C.W = img.width   # Untertitel auf volle Bildbreite zentrieren
        C.captions(img, GROUPS, T, y=caption_y(name, T), size=104)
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
