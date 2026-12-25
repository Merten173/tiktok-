"""Dein Bodyguard für einen Tag – Folge 2: Islam Dulatov (Look „Papiertheater-3D“ aus look3d/).

  python compose.py <work> <frames> [--frames t1,t2] [--range a b] [--jobs N]
  python compose.py <work> --audio            # Musik + Geräusche -> <work>/music_sfx.wav

<work> braucht fonts/ und words.json (Wort-Zeitstempel der Stimme).
Szenen: Gefängnis-Roulette, Bad (Spiegel-Blick), Bahnhof, Like-Herz, Schulhof (Jacke falten, Schlag, Gebüsch),
Mathe, Flur am Abend, Abspann.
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
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(ROOT, "look3d"))
import demo as D  # noqa: E402
import engine as E  # noqa: E402
from engine import W, H, clamp, lerp, seg, ease_out, ease_io, Cam  # noqa: E402

BG, KC, C, P = D.BG, D.KC, D.C, D.P
OUT = P.OUT
FPS = 30
TOTAL = 83.6
font = C.font
actor, prop, new_scene, static = D.actor, D.prop, D.new_scene, D.static
LT_WARM, LT_DAY = D.LT_WARM, D.LT_DAY

# ------------------------------------------------------------------ Figuren
_DB = dict(skin=(222, 176, 138), hair="quiff", hair_col=(26, 20, 16), beard="trim", beard_col=(30, 22, 18),
           sleeve="long", bottom="pants", bottom_col=(70, 96, 140), shoes=(238, 238, 240), height=1.83, build=1.08,
           mouth="flat", brows="angry")
DUL = dict(P.spec(**_DB, top="jacket", top_col=(30, 28, 30), name="dul"), fade=(70, 58, 50))
DUL_T = dict(P.spec(**dict(_DB, sleeve="short"), top="tshirt", top_col=(244, 244, 246), name="dul_t"),
             fade=(70, 58, 50))
DU, KID, MOM, TEACH, TYP, BULLY, KIDS = BG.DU, BG.KID, BG.MOM, BG.TEACH, BG.TYP, BG.BULLY, BG.KIDS
BIG = dict(BULLY, height=2.0, build=1.18, name="big")
B2 = P.spec(skin=P.SKIN["tan"], hair="buzz", hair_col=(30, 22, 18), hat="cap", top="hoodie", top_col=(120, 40, 40),
            bottom="pants", bottom_col=(40, 40, 50), height=1.75, mouth="grin", brows="angry", name="b2")
B3 = P.spec(skin=P.SKIN["light"], hair="flat", hair_col=(200, 160, 80), top="tracksuit", top_col=(40, 120, 60),
            bottom="pants", bottom_col=(30, 60, 40), height=1.72, mouth="grin", brows="angry", name="b3")

# ------------------------------------------------------------------ Roulette (look3d) für Dulatov einstellen
D.REEL[D.I_KH] = ("DULATOV", DUL)
D.KH = DUL
D.SIGN = ("DULATOV", "THE RIPPER")
D.T_OPA, D.T_COU0, D.T_COU, D.T_KH0, D.T_KH = 4.5, 6.45, 6.8, 7.75, 8.6
D.ST_OPA, D.ST_COU = 1.2, 0.72
D.T_LAND = D.T_KH
D.T_DOOR0, D.T_DOOR1, D.T_WALK0, D.T_WALK1, D.T_SIGN = 9.0, 9.5, 9.4, 10.5, 10.15
D.T_ZOOM, D.R_END = 14.4, 14.75
T_SIREN = 13.2


def sc_roulette(T):
    out = D.render_reel(T)
    if T_SIREN <= T < D.T_ZOOM + 0.1:
        # Blaulicht über den Zellenblock („Krankenwagen“)
        k = min(seg(T, T_SIREN, T_SIREN + 0.15), 1 - seg(T, D.T_ZOOM - 0.1, D.T_ZOOM + 0.1))
        ph = (T - T_SIREN) * 3.2
        lay = np.zeros((H // 8, W // 8, 3), np.float32)
        for j, col in enumerate(((0.15, 0.35, 1.0), (1.0, 0.12, 0.12))):
            on = 0.5 + 0.5 * math.sin((ph + j * 0.5) * 2 * math.pi)
            x = int((0.15 + 0.7 * j) * W / 8)
            cv2.circle(lay, (x, int(H / 8 * 0.35)), int(W / 8 * 0.45), tuple(c * on for c in col), -1)
        lay = cv2.resize(cv2.GaussianBlur(lay, (0, 0), 14), (W, H))
        out = np.clip(out + lay * 0.55 * k, 0, 1)
    return out


# ------------------------------------------------------------------ Hilfen
def tx(im):
    return E.tex(im)


def glint(buf, x, y, k, size=110):
    """Vierzackiger Glanzstern (Haare, Zähne)."""
    if k <= 0:
        return
    g = np.zeros((H, W, 4), np.float32)
    L = size * k
    for ang, l2 in ((0, L), (math.pi / 2, L), (math.pi / 4, L * 0.45), (-math.pi / 4, L * 0.45)):
        p1 = (int(x - math.cos(ang) * l2), int(y - math.sin(ang) * l2))
        p2 = (int(x + math.cos(ang) * l2), int(y + math.sin(ang) * l2))
        cv2.line(g, p1, p2, (1, 1, 1, 1), max(2, int(5 * k)))
    E.over(buf, cv2.GaussianBlur(g, (0, 0), 1.4))
    E.glow(buf, x, y, 150 * k, (255, 250, 230), 0.7)


def box3d(sc, cam, x0, x1, y0, y1, z0, z1, front, top=None, side=None, sig=0.0):
    """Quader: Vorderseite (z0), Oberseite, sichtbare Seitenfläche."""
    sc.add(z0, lambda b: E.quad3d(b, cam, front, [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], sig))
    if top is not None and cam.C[1] < y0:
        sc.add(z0 + 1, lambda b: E.quad3d(b, cam, top, [(x0, y0, z1), (x1, y0, z1), (x1, y0, z0), (x0, y0, z0)], sig))
    if side is not None:
        if cam.C[0] > x1:
            sc.add(z0 + 2, lambda b: E.quad3d(b, cam, side, [(x1, y0, z0), (x1, y0, z1), (x1, y1, z1), (x1, y1, z0)],
                                              sig))
        elif cam.C[0] < x0:
            sc.add(z0 + 2, lambda b: E.quad3d(b, cam, side, [(x0, y0, z1), (x0, y0, z0), (x0, y1, z0), (x0, y1, z1)],
                                              sig))


def solid(col, w=64, h=64, line=None):
    def mk():
        im = Image.new("RGBA", (w, h), col + (255,))
        if line:
            ImageDraw.Draw(im).rectangle([0, 0, w - 1, h - 1], outline=line, width=3)
        return tx(im)
    return static(("solid", col, w, h, line), mk)


def wall_quad(sc, cam, t, x0, x1, y0, y1, z, sig=0.0, key=None):
    sc.add(key if key is not None else z,
           lambda b: E.quad3d(b, cam, t, [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], sig))


def floor_quad(sc, cam, t, x0, x1, z0, z1, y=0.0, sig=0.0):
    sc.planes.append(lambda b: E.quad3d(b, cam, t, [(x0, y, z1), (x1, y, z1), (x1, y, z0), (x0, y, z0)], sig))


def back_view(sp, pose, hq, col=(44, 42, 54), rim=(255, 214, 160)):
    """Figur von hinten als dunkle Silhouette mit warmem Randlicht."""
    im, (fx, fy), _ = BG.actor_sprite(sp, pose, hq, 0, (0, -1), (255, 236, 200), None)
    a = np.asarray(im)[..., 3].astype(np.float32) / 255
    er = cv2.erode(a, np.ones((9, 9), np.uint8))
    edge = np.clip(a - er, 0, 1)
    t = np.zeros(a.shape + (4,), np.float32)
    t[..., 3] = a
    for i in range(3):
        t[..., i] = a * col[i] / 255 + edge * rim[i] / 255 * 0.8
    hair = np.zeros_like(a)
    return t, (fx, fy), hair


def card(sc, cam, t, anchor, foot, scale, zbias=0.0, sig=0.0, opacity=1.0, yaw=None):
    prop(sc, t, anchor, foot, scale=scale, zbias=zbias, extra_sigma=sig, opacity=opacity, yaw=yaw, follow=0.0
         if yaw is not None else 0.55)


# ================================================================== Bad: Blick durch den Spiegel
ZM = 1400.0                    # Spiegelwand
MX0, MX1, MY0, MY1 = -330.0, 330.0, -880.0, -300.0     # Spiegelöffnung
ZR = 3100.0                    # gespiegelte Rückwand (Tür, hinter der Kamera)
X_IS, Z_IS = -150.0, 1000.0    # Islam vor dem Spiegel
Z_IS_R = 2 * ZM - Z_IS         # sein Spiegelbild
X_DU_R, Z_DU_R = 200.0, 2950.0
T_BATH = 14.75


def tiles(w, h, col=(214, 232, 238), line=(170, 196, 206), step=90, seed=0):
    im = Image.new("RGBA", (w, h), col + (255,))
    d = ImageDraw.Draw(im)
    r = np.random.default_rng(seed)
    for y in range(0, h, step):
        for x in range(0, w, step):
            v = int(r.uniform(-6, 6))
            d.rectangle([x + 2, y + 2, x + step - 2, y + step - 2], fill=tuple(max(0, min(255, c + v)) for c in col))
    for y in range(0, h, step):
        d.line([(0, y), (w, y)], fill=line, width=3)
    for x in range(0, w, step):
        d.line([(x, 0), (x, h)], fill=line, width=3)
    return im


def bath_wall():
    def mk():
        w, h = 2400, 1600            # x -1200..1200, y -1600..0
        im = tiles(w, h)
        d = ImageDraw.Draw(im)
        ox, oy = 1200, 1600
        # Rahmen + Glühbirnen (Hollywood-Spiegel)
        d.rounded_rectangle([ox + MX0 - 46, oy + MY0 - 46, ox + MX1 + 46, oy + MY1 + 46], radius=26,
                            fill=(40, 36, 44), outline=OUT, width=6)
        d.rounded_rectangle([ox + MX0 - 30, oy + MY0 - 30, ox + MX1 + 30, oy + MY1 + 30], radius=18,
                            outline=(214, 170, 80), width=8)
        for k in range(7):
            x = ox + MX0 - 10 + k * (MX1 - MX0 + 20) / 6
            d.ellipse([x - 20, oy + MY0 - 66, x + 20, oy + MY0 - 26], fill=(255, 246, 220), outline=OUT, width=3)
        for k in range(1, 4):
            for sx in (-1, 1):
                x = ox + (MX1 + 66 if sx > 0 else MX0 - 66)
                y = oy + MY0 + k * (MY1 - MY0) / 4
                d.ellipse([x - 20, y - 20, x + 20, y + 20], fill=(255, 246, 220), outline=OUT, width=3)
        # Handtuchhalter
        d.rectangle([ox + 520, oy - 900, ox + 840, oy - 880], fill=(190, 196, 204), outline=OUT, width=3)
        d.rectangle([ox + 560, oy - 890, ox + 800, oy - 560], fill=(240, 120, 110), outline=OUT, width=4)
        d.line([(ox + 560, oy - 610), (ox + 800, oy - 610)], fill=(250, 250, 250), width=8)
        a = np.asarray(im).copy()
        a[int(oy + MY0):int(oy + MY1), int(ox + MX0):int(ox + MX1), 3] = 0
        return tx(Image.fromarray(a))
    return static("bwall_b", mk)


def bath_back_r():
    """Gespiegelte Wand hinter der Kamera: Tür zum Flur, Uhr."""
    def mk():
        w, h = 2400, 1600
        im = tiles(w, h, (200, 222, 230), (160, 186, 196), seed=3)
        d = ImageDraw.Draw(im)
        ox, oy = 1200, 1600
        d.rectangle([ox - 60, oy - 820, ox + 460, oy], fill=(60, 44, 40), outline=OUT, width=8)
        BG.wall_grad(d, ox - 40, oy - 800, ox + 440, oy, (120, 96, 80), (90, 70, 60))
        d.rectangle([ox - 76, oy - 836, ox + 476, oy - 806], fill=(250, 246, 240), outline=OUT, width=4)
        for x in (ox - 76, ox + 446):
            d.rectangle([x, oy - 836, x + 30, oy], fill=(250, 246, 240), outline=OUT, width=4)
        return tx(im)
    return static("bback_r", mk)


def counter_front():
    def mk():
        im = Image.new("RGBA", (1200, 290), (250, 250, 248, 255))
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, 1199, 289], outline=OUT, width=6)
        for k in range(3):
            x0 = 30 + k * 390
            d.rounded_rectangle([x0, 40, x0 + 360, 270], radius=14, fill=(236, 238, 240), outline=(170, 176, 184),
                                width=4)
            d.rounded_rectangle([x0 + 150, 70, x0 + 210, 84], radius=6, fill=(190, 160, 90), outline=OUT, width=2)
        d.rectangle([0, 0, 1199, 26], fill=(226, 226, 232), outline=OUT, width=4)
        return tx(im)
    return static("cfront", mk)


def counter_top():
    def mk():
        im = Image.new("RGBA", (1200, 260), (236, 236, 240, 255))
        d = ImageDraw.Draw(im)
        d.ellipse([440, 60, 760, 220], fill=(210, 220, 228), outline=OUT, width=5)
        d.ellipse([590, 130, 610, 150], fill=(120, 130, 140))
        return tx(im)
    return static("ctop", mk)


def faucet_tex():
    def mk():
        im = Image.new("RGBA", (160, 200), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rectangle([66, 60, 94, 200], fill=(200, 206, 214), outline=OUT, width=4)
        d.rounded_rectangle([20, 40, 120, 76], radius=16, fill=(210, 216, 224), outline=OUT, width=4)
        d.ellipse([60, 10, 100, 44], fill=(220, 226, 234), outline=OUT, width=4)
        return tx(im)
    return static("faucet", mk)


def clock_tex(s, red=True):
    def mk():
        im = Image.new("RGBA", (300, 150), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([4, 4, 296, 146], radius=26, fill=(30, 30, 38), outline=OUT, width=6)
        d.rounded_rectangle([22, 22, 278, 128], radius=12, fill=(14, 10, 12))
        f = font("anton", 92)
        tw = d.textlength(s, font=f)
        d.text((150 - tw / 2, 20), s, font=f, fill=(255, 60, 50) if red else (120, 255, 140))
        return tx(im)
    return static(("clock", s), mk)


def bottle_tex(col, cap, label):
    def mk():
        im = Image.new("RGBA", (120, 220), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([14, 50, 106, 218], radius=22, fill=col, outline=OUT, width=5)
        d.rectangle([38, 10, 82, 54], fill=cap, outline=OUT, width=4)
        d.rectangle([24, 100, 96, 160], fill=(250, 250, 250), outline=OUT, width=3)
        f = font("anton", 30)
        tw = d.textlength(label, font=f)
        d.text((60 - tw / 2, 110), label, font=f, fill=(30, 30, 40))
        return tx(im)
    return static(("bottle", label), mk)


def comb_tex():
    def mk():
        im = Image.new("RGBA", (150, 50), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([4, 4, 146, 22], radius=6, fill=(30, 30, 34), outline=OUT, width=3)
        for x in range(12, 140, 10):
            d.line([(x, 22), (x, 44)], fill=(30, 30, 34), width=5)
        return tx(im)
    return static("comb", mk)


def zzz_tex():
    def mk():
        im = Image.new("RGBA", (120, 120), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.text((20, 0), "Z", font=font("anton", 100), fill=(255, 255, 255), stroke_width=6, stroke_fill=OUT)
        return tx(im)
    return static("zzz", mk)


def bath_time(T):
    """Uhrzeit auf dem Wecker: 07:00, ab „Seit einer Stunde“ Zeitraffer bis 08:01."""
    k = seg(T, 20.9, 22.4)
    m = int(round(61 * ease_io(k)))
    return f"0{7 + m // 60}:{m % 60:02d}", k


def bath_cam(T):
    sway = math.sin(T * 0.6) * 10
    if T < 17.3:
        k = ease_io(seg(T, T_BATH, 17.3))
        return Cam((lerp(320, 280, k) + sway, -580, lerp(200, 330, k)), -0.2, 0.0, lerp(1180, 1220, k))
    if T < 22.7:
        k = ease_io(seg(T, 17.3, 22.7))
        return Cam((lerp(280, 250, k) + sway, -580, lerp(330, 440, k)), -0.2, 0.0, lerp(1220, 1280, k))
    k = ease_io(seg(T, 22.7, 26.0))
    return Cam((lerp(250, 170, k) + sway, lerp(-580, -600, k), lerp(440, 700, k)), -0.2, 0.0, lerp(1280, 1380, k))


def sc_bath(T):
    cam = bath_cam(T)
    hh, tl = bath_time(T)
    focus = Z_DU_R if 16.0 <= T < 17.5 else Z_IS_R
    if 17.5 <= T < 17.9:
        focus = lerp(Z_DU_R, Z_IS_R, ease_io(seg(T, 17.5, 17.9)))
    sc = new_scene(cam, (cam.to_cam((0, -450, focus))[2], 6.0, 4.5))
    morning = 1 - 0.5 * tl
    # --- Spiegelwelt (hinter der Spiegelebene)
    wall_quad(sc, cam, bath_back_r(), -1200, 1200, -1600, 0, ZR, sc.coc(ZR), key=ZR + 50)
    side = solid((190, 214, 222))
    for x in (-1200, 1200):
        sc.add(ZR, lambda b, x=x: E.quad3d(b, cam, side, [(x, -1600, ZM), (x, -1600, ZR), (x, 0, ZR), (x, 0, ZM)],
                                           sc.coc(2200)))
    # du in der Tür (gähnend, Zahnbürste), später sitzend eingeschlafen
    if T >= 15.9:
        enter = ease_out(seg(T, 15.9, 16.5), 2)
        sleepy = T >= 21.2
        dp = BG.idle(T, 1, mouth="o" if (16.3 < T < 17.0 or sleepy) else "flat", gaze=(-0.4, 0),
                     brows="sad" if T > 20.5 else "normal", blink=True if T > 21.6 else None,
                     sit=sleepy, ra=(150, -150) if not sleepy else (20, -20), la=(10, -10),
                     walk=(T * 2) % 1 if T < 16.5 else 0)
        if dp["blink"] is None:
            dp["blink"] = BG.blink(T, 1)
        actor(sc, DU, dp, (lerp(-200, X_DU_R, enter), -110 if sleepy else 0, Z_DU_R), k=1.0, light=LT_WARM,
              shadow=0.35, name="du")
        if T > 21.9:
            for j in range(3):
                ph = ((T - 21.9) * 0.7 + j / 3) % 1
                prop(sc, zzz_tex(), (60, 60), (X_DU_R + 120 + ph * 120, -560 - ph * 380, Z_DU_R - 20),
                     scale=0.6 + ph * 0.6, opacity=min(1, ph * 4) * (1 - ph))
    # Islam im Spiegel
    talk = T >= 22.7
    comb = T < 22.6
    speed = 1 + 5 * (1 - abs(2 * tl - 1)) * (0 < tl < 1)
    cph = math.sin(T * 7 * speed)
    rp = (165, -275 + 20 * cph) if comb else (30, -60)
    if T >= 25.75:
        rp = (95, -40)
    ip = BG.idle(T, 6, mouth="smile" if T >= 25.75 else ("open" if talk and (T * 6) % 1 < 0.5 and T < 25.9 else
                                                         "flat"),
                 gaze=(0.6, 0) if 22.7 < T < 25.7 else (0, 0), brows="normal" if T >= 25.75 else "angry",
                 ra=rp, la=(15, -15))
    actor(sc, DUL, ip, (X_IS, 0, Z_IS_R), k=1.0, light=dict(dir=(0, -1), rim=(255, 230, 190)), shadow=0.3,
          name="dulr", thick=0)
    if comb:
        hpos = sc.hands["dulr"]["R"]
        prop(sc, comb_tex(), (20, 22), (hpos[0] - 10, hpos[1] - 10, hpos[2] - 3), scale=0.55, zbias=-2)
    # --- Spiegelwand + Spiegelglas
    wall_quad(sc, cam, bath_wall(), -1200, 1200, -1600, 0, ZM, sc.coc(ZM), key=ZM)
    sc.add(ZM - 1, lambda b: E.quad3d(b, cam, glass_tex(), [(MX0, MY0, ZM - 1), (MX1, MY0, ZM - 1),
                                                             (MX1, MY1, ZM - 1), (MX0, MY1, ZM - 1)], 0))
    # Waschtisch
    box3d(sc, cam, -600, 600, -290, 0, 1150, ZM, counter_front(), counter_top(), solid((220, 220, 226)),
          sc.coc(1150))
    prop(sc, faucet_tex(), (80, 200), (120, -290, 1360), scale=0.5, yaw=0.0, follow=0.0)
    prop(sc, bottle_tex((60, 150, 220), (240, 240, 240), "GEL"), (60, 218), (-430, -290, 1280), scale=0.75)
    prop(sc, bottle_tex((40, 40, 46), (210, 170, 60), "SPRAY"), (60, 218), (-300, -290, 1320), scale=0.85)
    prop(sc, bottle_tex((250, 210, 230), (230, 80, 140), "WAX"), (60, 218), (-200, -290, 1250), scale=0.55)
    prop(sc, clock_tex(hh), (150, 150), (380, -290, 1220), scale=0.85, yaw=-0.2, follow=0.0)
    # Islam von hinten (vorn im Bild)
    bpose = BG.idle(T, 6, ra=rp, la=(15, -15))
    hq = 1200
    t, (fx, fy), _ = back_view(DUL, bpose, hq)
    s_ = BG.hgt(DUL, 1.0) / hq
    prop(sc, t[:, ::-1].copy(), (t.shape[1] - fx, fy), (X_IS, 0, Z_IS), scale=s_, extra_sigma=0)
    E.floor_shadow(sc, X_IS - 120, X_IS + 120, Z_IS, 0, 0.5, 0)
    floor_quad(sc, cam, bath_floor(), -1200, 1200, -200, ZM)
    buf = sc.render()
    # Glühbirnen leuchten
    for k in range(7):
        x = MX0 - 10 + k * (MX1 - MX0 + 20) / 6
        p, z = cam.proj((x, MY0 - 46, ZM - 2))
        E.glow(buf, p[0], p[1], 120 * cam.f / z * 1.4, (255, 226, 170), 0.5)
    for k in range(1, 4):
        for x in (MX1 + 66, MX0 - 66):
            p, z = cam.proj((x, MY0 + k * (MY1 - MY0) / 4, ZM - 2))
            E.glow(buf, p[0], p[1], 100 * cam.f / z * 1.4, (255, 226, 170), 0.4)
    # Haarglanz
    for t0 in (19.75, 25.95):
        if t0 <= T < t0 + 0.6:
            hp, _ = cam.proj((X_IS + 25, -585, Z_IS_R - 20))
            glint(buf, hp[0], hp[1], math.sin(seg(T, t0, t0 + 0.6) * math.pi), 120)
    out = E.finish(buf, int(T * 30), warm=(0.03 * (1 - morning) + 0.01, 0.01, -0.01),
                   cool=(-0.01, 0.0, 0.03 * morning), bloom=0.28, bg=(30, 30, 36))
    if T < T_BATH + 0.35:
        k = 1 - seg(T, T_BATH, T_BATH + 0.35)
        out = out + (1 - out) * k ** 1.5
    if 20.9 <= T < 22.4:
        k = math.sin(seg(T, 20.9, 22.4) * math.pi)
        out = E.zoom_blur(out, 0.06 * k)
    return out


def glass_tex():
    def mk():
        a = np.zeros((400, 600, 4), np.float32)
        for x0, w_, al in ((120, 60, 0.10), (210, 18, 0.12), (420, 40, 0.07)):
            pts = np.array([[x0, 0], [x0 + w_, 0], [x0 + w_ - 180, 400], [x0 - 180, 400]], np.int32)
            cv2.fillConvexPoly(a, pts, (al, al, al, al))
        a = cv2.GaussianBlur(a, (0, 0), 3)
        a[..., 2] += 0.02
        a[..., 3] += 0.02
        return a
    return static("glass", mk)


def bath_floor():
    def mk():
        im = tiles(1200, 800, (120, 130, 150), (90, 100, 120), step=100, seed=5)
        return tx(im)
    return static("bfloor", mk)


# ================================================================== Bahnhof
T_STA = 26.3
Z_Q = 1250.0                   # Warteschlange
X_DOOR = -330.0
Z_TRAIN = 1950.0
X_DU_S = -170.0
X_IS_S0, Z_IS_S0 = 70.0, 1320.0
QUEUE = [KC.POST, KIDS[0], KC.HAUS, KIDS[1], KC.OPA, KIDS[2], KIDS[3], KC.COUSIN]
X_Q = [300.0 + 215 * i for i in range(len(QUEUE))]
X_TYP_END = X_Q[-1] + 240


def train_tex():
    def mk():
        w, h = 3200, 700               # Welt: 6400 x 1400 (Maßstab 2)
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([0, 20, w, 660], radius=40, fill=(238, 240, 244), outline=OUT, width=6)
        d.rectangle([0, 470, w, 520], fill=(210, 40, 50))
        d.rectangle([0, 530, w, 548], fill=(40, 80, 160))
        d.rectangle([0, 600, w, 660], fill=(70, 72, 84), outline=OUT, width=4)
        for car in range(3):
            x0 = car * 1066
            d.line([(x0, 20), (x0, 660)], fill=OUT, width=8)
            for k in range(5):
                wx = x0 + 70 + k * 200
                if k == 2:
                    continue
                d.rounded_rectangle([wx, 150, wx + 150, 330], radius=18, fill=(70, 110, 150), outline=OUT, width=5)
                d.line([(wx + 20, 170), (wx + 60, 310)], fill=(140, 180, 210), width=8)
            dx = x0 + 70 + 2 * 200 - 10
            d.rectangle([dx, 110, dx + 170, 600], fill=(30, 34, 44), outline=OUT, width=6)
        d.text((60, 380), "S 3", font=font("anton", 80), fill=(210, 40, 50))
        return tx(im)
    return static("train", mk)


def door_leaf_tex():
    def mk():
        im = Image.new("RGBA", (85, 490), (220, 224, 230, 255))
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, 84, 489], outline=OUT, width=5)
        d.rounded_rectangle([14, 40, 70, 250], radius=10, fill=(70, 110, 150), outline=OUT, width=4)
        d.ellipse([28, 290, 56, 318], fill=(250, 200, 40), outline=OUT, width=3)
        return tx(im)
    return static("leaf", mk)


def hall_wall():
    def mk():
        w, h = 4400, 1700
        im = Image.new("RGBA", (w, h), (0, 0, 0, 255))
        d = ImageDraw.Draw(im)
        BG.wall_grad(d, 0, 0, w, h, (190, 150, 120), (160, 120, 96))
        for x in range(0, w, 550):
            d.rounded_rectangle([x + 60, 140, x + 490, 1500], radius=200, fill=(150, 200, 240), outline=OUT,
                                width=8)
            for k in range(1, 4):
                d.line([(x + 60 + k * 107, 160), (x + 60 + k * 107, 1500)], fill=(60, 70, 90), width=6)
            for y in range(420, 1500, 270):
                d.line([(x + 60, y), (x + 490, y)], fill=(60, 70, 90), width=6)
            d.rectangle([x - 20, 0, x + 40, h], fill=(120, 80, 64), outline=OUT, width=5)
        d.rectangle([0, 1500, w, h], fill=(110, 76, 60))
        return E.pyramid(tx(im))
    return static("hall", mk)


def platform_floor():
    def mk():
        w, h = 2600, 1000                # Welt 2.5x
        im = Image.new("RGBA", (w, h), (168, 168, 172, 255))
        d = ImageDraw.Draw(im)
        r = np.random.default_rng(8)
        for _ in range(9000):
            x, y = r.uniform(0, w), r.uniform(0, h)
            c = int(r.uniform(150, 186))
            d.ellipse([x, y, x + 3, y + 3], fill=(c, c, c + 4))
        for x in range(0, w, 120):
            d.line([(x, 0), (x, h)], fill=(150, 150, 156), width=2)
        d.rectangle([0, 0, w, 40], fill=(230, 230, 230))
        d.rectangle([0, 70, w, 110], fill=(250, 210, 40))
        for x in range(0, w, 24):
            d.ellipse([x + 4, 80, x + 16, 100], fill=(230, 180, 20))
        return E.pyramid(tx(im))
    return static("pfloor", mk)


def board_tex():
    def mk():
        im = Image.new("RGBA", (900, 300), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rectangle([420, 0, 440, 60], fill=(60, 60, 70))
        d.rounded_rectangle([10, 50, 890, 290], radius=20, fill=(20, 30, 70), outline=OUT, width=8)
        f = font("anton", 64)
        d.text((50, 80), "07:30", font=f, fill=(255, 220, 60))
        d.text((260, 80), "S3  SCHULE", font=f, fill=(255, 255, 255))
        d.text((50, 180), "GLEIS 3", font=font("anton", 54), fill=(255, 220, 60))
        d.text((420, 180), "PÜNKTLICH", font=font("anton", 54), fill=(120, 230, 140))
        return tx(im)
    return static("board", mk)


def train_x(T):
    k = seg(T, T_STA, 28.3)
    return 7000 * (1 - ease_out(k, 2.2))


def typ_state(T):
    """x-Position, Gehphase und Stimmung des Dränglers."""
    if T < 28.6:
        return -1400.0, 0.0
    if T < 29.5:
        k = ease_io(seg(T, 28.6, 29.5))
        return lerp(-1400, X_DOOR - 60, k), (T * 2.4) % 1
    if T < 33.55:
        return X_DOOR - 60, 0.0
    k = seg(T, 33.55, 35.3)
    return lerp(X_DOOR - 60, X_TYP_END, ease_io(k)), ((T * 3.2) % 1 if k < 1 else 0.0)


def station_cam(T):
    if T < 28.6:
        k = ease_io(seg(T, T_STA, 28.6))
        return Cam((lerp(500, 150, k), -560, lerp(0, 150, k)), 0.0, 0.03, 1000)
    if T < 32.4:
        k = ease_io(seg(T, 28.6, 32.4))
        return Cam((lerp(150, -170, k), lerp(-560, -600, k), lerp(150, 380, k)), 0.0, 0.03,
                   lerp(1000, 1080, k))
    if T < 33.5:
        k = ease_out(seg(T, 32.4, 32.75), 3)
        return Cam((lerp(-170, -360, k), lerp(-600, -560, k), 380), 0.0, 0.03, lerp(1080, 1900, k))
    tx_, _ = typ_state(T)
    k = ease_io(seg(T, 33.5, 34.0))
    cx = lerp(-360, tx_ + 120, k)
    k2 = ease_io(seg(T, 35.3, 36.3))
    return Cam((cx, -600, lerp(380, 150, k) + 200 * k2), 0.0, 0.03, lerp(1900, 1080, k) + 150 * k2)


def sc_station(T):
    cam = station_cam(T)
    buf = E.new_buf()
    buf[..., 3] = 1
    E.sky(buf, cam, (90, 150, 220), (200, 226, 246))
    E.plane(buf, cam, hall_wall(), (-2400, -1700 * 1.4, 3100), (1.4, 0, 0), (0, 1.4, 0))
    # Gleisbett
    E.quad3d(buf, cam, solid((50, 46, 44)), [(-3000, 160, 3000), (6000, 160, 3000), (6000, 160, 1700),
                                              (-3000, 160, 1700)])
    # Zug (eigene Ebene mit Bewegungsunschärfe)
    lay = E.new_buf()
    xo = train_x(T)
    x0 = X_DOOR - 2 * (70 + 2 * 200 - 10 + 85) + xo
    E.quad3d(lay, cam, train_tex(), [(x0, -1250, Z_TRAIN), (x0 + 6400, -1250, Z_TRAIN), (x0 + 6400, 150, Z_TRAIN),
                                     (x0, 150, Z_TRAIN)])
    op = ease_io(seg(T, 28.4, 28.9))
    for sgn in (-1, 1):
        dx = X_DOOR + xo + sgn * (85 + 150 * op) - (170 if sgn < 0 else 0)
        dx = X_DOOR + xo + (-170 - 150 * op if sgn < 0 else 0 + 150 * op)
        E.quad3d(lay, cam, door_leaf_tex(), [(dx, -1030, Z_TRAIN - 4), (dx + 170, -1030, Z_TRAIN - 4),
                                             (dx + 170, -50, Z_TRAIN - 4), (dx, -50, Z_TRAIN - 4)])
    v = abs(train_x(T + 1 / FPS) - xo) * cam.f / Z_TRAIN
    if v > 3:
        lay = E.hblur(lay, min(v * 0.8, 300))
    E.over(buf, lay)
    sc = new_scene(cam, (cam.to_cam((0, -400, Z_Q))[2], 5.0, 6.0))
    sc.planes.append(lambda b: E.plane(b, cam, platform_floor(), (-3000, 0, 1700), (2.5, 0, 0), (0, 0, -2.5),
                                       dof=sc.dof))
    prop(sc, board_tex(), (430, 0), (350, -1500, 1000), scale=1.1, yaw=0.0, follow=0.0)
    # Warteschlange
    tx_, twalk = typ_state(T)
    for i, (sp, x) in enumerate(zip(QUEUE, X_Q)):
        look = (-1, 0)
        if T >= 33.55 and abs(tx_ - x) < 260:
            look = (1 if tx_ > x else -1, 0)
        mood = "o" if (T >= 33.55 and abs(tx_ - x) < 300) else ("smile" if i % 3 == 0 else "flat")
        if i == len(QUEUE) - 1 and T >= 35.0:
            mood, look = "grin", (1, 0)
        actor(sc, sp, BG.idle(T, 40 + i, gaze=look, mouth=mood), (x, 0, Z_Q + (i % 2) * 40), k=0.95, light=LT_DAY,
              name=f"q{i}", shadow=0.4)
    # du
    pushed = ease_out(seg(T, 29.3, 29.6), 2) * (1 - 0.0)
    dmood = "o" if 29.3 < T < 30.3 else ("grin" if T > 33.6 else "flat")
    actor(sc, DU, BG.idle(T, 1, gaze=(-1, 0) if T < 31 else (1, 0), mouth=dmood,
                          brows="raised" if 29.3 < T < 30.5 else "normal"),
          (X_DU_S + 40 * pushed, 0, Z_Q), k=1.0, light=LT_DAY, name="du", squash=0.1 * math.sin(seg(T, 29.3, 29.6)
                                                                                                * math.pi))
    # Islam: tritt vor, tippt auf die Schulter
    step = ease_io(seg(T, 29.9, 30.45))
    ix, iz = lerp(X_IS_S0, X_DOOR + 120, step), lerp(Z_IS_S0, Z_Q - 120, step)
    tap = 0.0
    for tt in (30.8, 31.25):
        tap = max(tap, math.sin(seg(T, tt, tt + 0.22) * math.pi))
    la = (lerp(15, 100, step) - 14 * tap, lerp(-15, -10, step))
    if T > 31.9:
        la = (lerp(100, 15, ease_io(seg(T, 31.9, 32.3))), -15)
    actor(sc, DUL, BG.idle(T, 6, gaze=(-1, 0.1), mouth="flat", brows="angry", la=la, ra=(15, -15),
                           walk=(T * 2.2) % 1 if 29.9 < T < 30.45 else 0), (ix, 0, iz), k=1.0, light=LT_DAY,
          name="dul", shadow=0.5)
    # Drängler
    if tx_ > -1300:
        turned = T >= 32.45
        sad = T >= 33.4
        tp = BG.idle(T, 9, gaze=(1, -0.6) if turned and not sad else ((1, 0) if sad else (-1, 0)),
                     mouth="frown" if sad else ("o" if turned else "grin"),
                     brows="sad" if sad else ("raised" if turned else "angry"), walk=twalk)
        sq = 0.0
        if 32.45 <= T < 32.9:
            sq = 0.14 * math.sin(seg(T, 32.45, 32.9) * math.pi)
        for tt in (30.8, 31.25):
            if tt <= T < tt + 0.2:
                sq = -0.05 * math.sin(seg(T, tt, tt + 0.2) * math.pi)
        actor(sc, TYP, tp, (tx_, 0, Z_Q - 20), k=0.97, light=LT_DAY, name="typ", squash=sq, shadow=0.45)
        if 32.6 <= T < 34.5:
            hp = sc.hands["typ"]["R"]
            sw = static("sweat", sweat_tex)
            prop(sc, sw, (20, 0), (tx_ + 70, -560 + 60 * seg(T, 32.6, 33.4), Z_Q - 60), scale=1.0, zbias=-5)
            del hp
    buf = sc.render(buf)
    out = E.finish(buf, int(T * 30), warm=(0.02, 0.01, -0.01), bloom=0.15, bg=(120, 170, 230))
    if T < T_STA + 0.3:
        out = E.hblur(out, 260 * (1 - seg(T, T_STA, T_STA + 0.3)) ** 2)
    if 32.4 <= T < 32.75:
        out = E.zoom_blur(out, 0.2 * (1 - seg(T, 32.4, 32.75)))
    if T > 36.0:
        out = E.hblur(out, 260 * seg(T, 36.0, 36.3) ** 2)
    return out


def sweat_tex():
    im = Image.new("RGBA", (40, 60), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.polygon([(20, 0), (36, 38), (4, 38)], fill=(150, 210, 255))
    d.ellipse([4, 22, 36, 56], fill=(150, 210, 255), outline=OUT, width=3)
    return tx(im)


# ================================================================== Like-Herz über dem Schulhof
T_LIKE, T_YARD = 36.3, 39.75
T_PRESS = 38.86


def heart_tex(back=False):
    def mk():
        n = 512
        im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        pts = []
        for i in range(200):
            t = i / 200 * 2 * math.pi
            x = 16 * math.sin(t) ** 3
            y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
            pts.append((n / 2 + x * 14.5, n / 2 - y * 14.5 - 20))
        d.polygon(pts, fill=(200, 20, 40) if back else (240, 40, 60))
        d.line(pts + [pts[0]], fill=OUT, width=14)
        if not back:
            d.ellipse([140, 130, 230, 190], fill=(255, 150, 160))
            d.ellipse([120, 200, 150, 230], fill=(255, 150, 160))
        return tx(im)
    return static(("heart", back), mk)


def coin(buf, cam, front, backt, c, size, th, depth=40, n=7, edge=(130, 10, 24), scale_y=1.0):
    """Ausgestanzte 3D-Münze (z. B. Herz), um die y-Achse gedreht."""
    c = np.asarray(c, float)
    r = np.array([math.cos(th), 0, -math.sin(th)])
    nn = np.array([math.sin(th), 0, math.cos(th)])
    up = np.array([0, -1.0, 0])
    sil = E.silhouette(front, edge)
    layers = []
    for j in range(n):
        o = lerp(-depth / 2, depth / 2, j / (n - 1))
        t = front if j == 0 else (backt if j == n - 1 else sil)
        cc = c + nn * o
        layers.append((np.linalg.norm(cc - cam.C), t, cc, j))
    for _, t, cc, j in sorted(layers, key=lambda x: -x[0]):
        rr = r if j != n - 1 else -r
        if j == n - 1:
            rr = r
            t = t[:, ::-1]
        hs, vs = size / 2, size / 2 * scale_y
        cs = [cc - rr * hs + up * vs, cc + rr * hs + up * vs, cc + rr * hs - up * vs, cc - rr * hs - up * vs]
        E.quad3d(buf, cam, np.ascontiguousarray(t), cs)


def plus_tex():
    def mk():
        im = Image.new("RGBA", (300, 160), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.text((40, 0), "+1", font=font("anton", 140), fill=(255, 255, 255), stroke_width=8, stroke_fill=OUT)
        return tx(im)
    return static("plus1", mk)


def yard_env(sc, cam):
    sc.planes.append(lambda b: E.sky(b, cam, (60, 130, 220), (205, 230, 248)))
    wall = D.yard_wall()
    sc.planes.append(lambda b: E.plane(b, cam, wall, (-D.YW_W * D.YS / 2, -1560 * D.YS, D.ZW_Y), (D.YS, 0, 0),
                                       (0, D.YS, 0), dof=sc.dof))
    fl = D.yard_floor()
    sc.planes.append(lambda b: E.plane(b, cam, fl, (-D.YF_W * D.YF_S / 2, 0, D.ZW_Y), (D.YF_S, 0, 0),
                                       (0, 0, -D.YF_S), dof=sc.dof))
    for x, z, s_ in ((-1150, 2300, 1.3), (-1700, 600, 1.5), (1500, 900, 1.3), (-600, 2700, 1.1)):
        prop(sc, D.tree_tex(), (260, 900), (x, 0, z), scale=s_, shadow=0.35, sw=300, thick=12, follow=0.4,
             yaw=0.0)


def sc_like(T):
    k = ease_io(seg(T, T_LIKE, T_YARD))
    cam = Cam.orbit((0, -300, 1500), lerp(2600, 2300, k), lerp(-0.5, 0.0, k), lerp(0.55, 0.45, k), 1150)
    sc = new_scene(cam, None)
    yard_env(sc, cam)
    for i, ((x, z), sp) in enumerate(zip(D.CROWD, KIDS)):
        actor(sc, sp, BG.idle(T, 20 + i, walk=(T * 1.5 + i * 0.3) % 1), (x + math.sin(T + i) * 200, 0, z),
              k=0.95, light=LT_DAY, name=f"k{i}", follow=0.4, yaw=0.0)
    buf = sc.render()
    # Herz vor der Kamera
    hc = cam.C + cam.fwd() * 1000 + cam.R.T @ np.array([0, -180, 0])
    pop = ease_out(seg(T, T_LIKE + 0.1, T_LIKE + 0.5), 2.5)
    th = (T - T_LIKE) * 2.6 if T < T_PRESS - 0.35 else lerp((T_PRESS - 0.35 - T_LIKE) * 2.6, 2 * math.pi,
                                                            ease_out(seg(T, T_PRESS - 0.35, T_PRESS), 2))
    if T >= T_PRESS:
        th = 0.0
    sq = 1.0
    if T_PRESS <= T < T_PRESS + 0.35:
        sq = 1 - 0.25 * math.sin(seg(T, T_PRESS, T_PRESS + 0.35) * math.pi)
    size = 560 * pop * (1 + 0.15 * math.exp(-(T - T_PRESS) * 5) * (T >= T_PRESS)) * (1 - seg(T, 39.35, 39.75))
    if size > 5:
        coin(buf, cam, heart_tex(), heart_tex(True), hc, size, th, depth=70, scale_y=sq)
    if T >= T_PRESS:
        E.confetti3d(buf, cam, static("hconf", lambda: E.make_confetti(
            120, tuple(hc), 120, 900, T_PRESS, 21, cols=[(240, 40, 60), (255, 150, 160), (255, 255, 255),
                                                          (255, 210, 40)])), T)
        a = seg(T, T_PRESS, T_PRESS + 0.2) * (1 - seg(T, T_PRESS + 0.8, T_PRESS + 1.1))
        pc = hc + cam.R.T @ np.array([260, -300 - 200 * seg(T, T_PRESS, T_PRESS + 1.1), 0])
        sz = 160
        rr, uu = cam.R.T @ np.array([1.0, 0, 0]), cam.R.T @ np.array([0, 1.0, 0])
        E.quad3d(buf, cam, plus_tex(), [pc - rr * sz - uu * sz * 0.53, pc + rr * sz - uu * sz * 0.53,
                                        pc + rr * sz + uu * sz * 0.53, pc - rr * sz + uu * sz * 0.53], 0, a)
        p_, _ = cam.proj(hc)
        E.glow(buf, p_[0], p_[1], 700, (255, 120, 140), 0.6 * math.exp(-(T - T_PRESS) * 4))
    out = E.finish(buf, int(T * 30), warm=(0.03, 0.015, -0.02), bloom=0.2, bg=(110, 170, 232))
    if T < T_LIKE + 0.3:
        out = E.hblur(out, 260 * (1 - seg(T, T_LIKE, T_LIKE + 0.3)) ** 2)
    if T > 39.45:
        k = seg(T, 39.45, T_YARD)
        out = E.zoom_blur(out, 0.3 * k * k)
    return out


# ================================================================== Schulhof
X_DU_Y, Z_DU_Y = -400.0, 1330.0
X_IS_Y, Z_IS_Y = -150.0, 1380.0
X_BIG, X_B2, X_B3 = 170.0, 390.0, 590.0
Z_BIG, Z_B2, Z_B3 = 1300.0, 1380.0, 1460.0
BUSH = (1150.0, 2050.0)
T_STEP, T_PUNCH, T_FLY, T_LAND = 50.55, 51.62, 52.3, 52.95
T_JACK0, T_JACK1 = 47.45, 47.85
T_FOLD1, T_FOLD2, T_HAND = 49.1, 49.55, 49.95
T_RUN, T_CHEER = 53.9, 55.1
RIP = (57.06, 57.76)
YCROWD = [(-760, 2050), (-430, 2230), (320, 2350), (-1250, 1900), (-1050, 1450), (700, 2550)]


def bush_tex(front):
    def mk():
        im = Image.new("RGBA", (900, 520), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        r = np.random.default_rng(5 if front else 6)
        blobs = [(r.uniform(80, 820), r.uniform(200 if front else 60, 470 if front else 330), r.uniform(70, 130))
                 for _ in range(14 if front else 12)]
        for x, y, rad in blobs:
            d.ellipse([x - rad, y - rad, x + rad, y + rad], fill=(60, 130, 64) if front else (46, 104, 52),
                      outline=OUT, width=6)
        for x, y, rad in blobs:
            d.ellipse([x - rad * 0.5, y - rad * 0.7, x + rad * 0.2, y - rad * 0.2],
                      fill=(90, 160, 90) if front else (66, 124, 70))
        return tx(im)
    return static(("bush", front), mk)


def jacket_tex():
    def mk():
        im = Image.new("RGBA", (340, 330), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.polygon([(70, 20), (270, 20), (330, 250), (280, 260), (262, 110), (262, 320), (78, 320), (78, 110),
                   (60, 260), (10, 250)], fill=(34, 32, 34), outline=OUT)
        d.line([(70, 20), (270, 20), (330, 250), (280, 260), (262, 110), (262, 320), (78, 320), (78, 110),
                (60, 260), (10, 250), (70, 20)], fill=OUT, width=7)
        d.line([(170, 40), (170, 320)], fill=(90, 90, 96), width=5)
        d.polygon([(140, 20), (170, 70), (200, 20)], fill=(240, 240, 240), outline=OUT)
        return tx(im)
    return static("jacket", mk)


def ripper_tex(i):
    def mk():
        im = Image.new("RGBA", (760, 300), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        f = font("anton", 230)
        tw = d.textlength("RIPPER!", font=f)
        d.text((380 - tw / 2 + 10, 22), "RIPPER!", font=f, fill=(0, 0, 0, 120))
        d.text((380 - tw / 2, 10), "RIPPER!", font=f, fill=(255, 214, 50) if i == 0 else (240, 50, 50),
               stroke_width=10, stroke_fill=OUT)
        return tx(im.rotate(5 if i == 0 else -6, resample=Image.BICUBIC))
    return static(("rip", i), mk)


def big_state(T):
    """Position/Drehung des Größten: steht, fliegt im Bogen ins Gebüsch, steckt kopfüber drin."""
    if T < T_PUNCH:
        return (X_BIG, 0.0, Z_BIG), 0.0
    if T < T_FLY:
        k = (T - T_PUNCH) / (T_FLY - T_PUNCH)
        return (X_BIG + 60 * k, -60 * k, Z_BIG + 20 * k), -25 * k
    if T < T_LAND:
        k = seg(T, T_FLY, T_LAND)
        x = lerp(X_BIG + 60, BUSH[0], k)
        z = lerp(Z_BIG + 20, BUSH[1], k)
        y = -60 - 900 * math.sin(k * math.pi) * (1 - 0.3 * k) + lerp(0, -580, k)
        return (x, y, z), -25 - 335 * k
    return (BUSH[0], -700.0, BUSH[1] + 5), 180.0


def yard_time(T):
    if T_PUNCH + 0.04 <= T < T_FLY:
        return T_PUNCH + 0.04 + (T - T_PUNCH - 0.04) * 0.08
    return T


def yard2_cam(T):
    if T < 41.2:
        k = ease_out(seg(T, T_YARD, 41.2), 2.5)
        return Cam.orbit((0, -350, 1350), lerp(2300, 1250, k), lerp(0.0, -0.05, k), lerp(0.45, 0.06, k), 1100)
    if T < 43.5:
        tilt = math.sin(seg(T, 42.45, 43.45) * math.pi)
        return Cam.orbit((lerp(0, -200, tilt), lerp(-350, -120, tilt), 1350), lerp(1250, 900, tilt), -0.05,
                         lerp(0.06, 0.3, tilt), 1100)
    if T < 44.75:
        k = ease_io(seg(T, 43.5, 44.1))
        return Cam.orbit((lerp(0, X_BIG, k), lerp(-350, -520, k), Z_BIG), lerp(1250, 800, k), lerp(-0.05, 0.12, k),
                         0.04, 1100)
    if T < 46.8:
        k = ease_out(seg(T, 44.75, 45.05), 3)
        return Cam.orbit((lerp(X_BIG, X_IS_Y - 40, k), -500, lerp(Z_BIG, Z_IS_Y, k)), lerp(800, 900, k),
                         lerp(0.12, -0.15, k), 0.04, 1100)
    if T < 50.45:
        k = ease_io(seg(T, 46.8, 50.45))
        return Cam.orbit((lerp(X_IS_Y - 40, X_IS_Y - 120, k), lerp(-500, -460, k), Z_IS_Y), lerp(900, 760, k),
                         lerp(-0.15, -0.3, k), 0.04, 1100)
    if T < T_PUNCH:
        k = ease_io(seg(T, 50.45, 51.0))
        return Cam.orbit((lerp(X_IS_Y - 120, 20, k), lerp(-460, -420, k), 1340), lerp(760, 1000, k),
                         lerp(-0.3, 0.25, k), lerp(0.04, -0.12, k), 1100)
    if T < T_FLY:
        k = ease_io(seg(T, T_PUNCH, T_FLY))
        return Cam.orbit((40, -420, 1320), lerp(1000, 850, k), lerp(0.25, 0.75, k), lerp(-0.12, -0.05, k), 1100,
                         roll=0.04 * math.sin(k * math.pi))
    if T < 53.65:
        k = ease_io(seg(T, T_FLY, T_LAND + 0.1))
        return Cam.orbit((lerp(40, BUSH[0] - 50, k), lerp(-420, -330, k), lerp(1320, BUSH[1], k)),
                         lerp(850, 1150, k), lerp(0.75, 0.2, k), lerp(-0.05, 0.08, k), 1100)
    if T < T_CHEER:
        k = ease_io(seg(T, 53.65, 54.0))
        tx_ = lerp(BUSH[0] - 50, 600, k) + 500 * seg(T, 54.0, T_CHEER)
        return Cam.orbit((tx_, -380, 1450), lerp(1150, 1250, k), lerp(0.2, 0.0, k), 0.05, 1100)
    k = ease_io(seg(T, T_CHEER, 58.75))
    k0 = ease_out(seg(T, T_CHEER, T_CHEER + 0.4), 3)
    return Cam.orbit((lerp(600, -180, k0), lerp(-380, -470, k0), lerp(1450, 1380, k0)), lerp(1250, 820, k),
                     lerp(-0.55, 0.45, k), lerp(0.05, -0.1, k0), 1100)


def sc_yard(T):
    cam = yard2_cam(T)
    tau = yard_time(T)
    sc = new_scene(cam, (cam.to_cam((0, -400, Z_FIGHT_FOCUS(T)))[2], 6.0, 7.0))
    yard_env(sc, cam)
    # Gebüsch (hinten + vorn), dazwischen ggf. der Größte
    prop(sc, bush_tex(False), (450, 330), (BUSH[0], 0, BUSH[1] + 40), scale=1.1, yaw=0.0, follow=0.6, shadow=0.4,
         sw=700)
    shake = 0.0
    if T >= T_LAND:
        shake = 18 * math.exp(-(T - T_LAND) * 5) * math.sin((T - T_LAND) * 40)
    prop(sc, bush_tex(True), (450, 520), (BUSH[0] + shake, 0, BUSH[1] - 40), scale=1.1, yaw=0.0, follow=0.6)
    # Publikum
    cheer = T >= T_CHEER
    for i, ((x, z), sp) in enumerate(zip(YCROWD, KIDS)):
        if cheer:
            k = ease_io(seg(T, T_CHEER + i * 0.08, T_CHEER + 0.8 + i * 0.08))
            ang = -2.6 + i * 0.55
            tx_, tz = -180 + math.cos(ang) * 700, 1450 + abs(math.sin(ang)) * 420
            x, z = lerp(x, tx_, k), lerp(z, tz, k)
            jump = -40 * abs(math.sin(T * 7 + i)) * k
            p = BG.idle(T, 20 + i, mouth="open", brows="raised", gaze=(1 if x < -180 else -1, -0.3),
                        la=(165, -20), ra=(150, -30) if i % 2 else (6, -8), walk=(T * 2) % 1 if k < 1 else 0)
            actor(sc, sp, p, (x, jump, z), k=0.95, light=LT_DAY, name=f"kid{i}", follow=0.4, yaw=0.0)
            if i % 2 == 0:
                hp = sc.hands[f"kid{i}"]["R"]
                prop(sc, D.phone_tex(True), (20, 66), (hp[0], hp[1] - 6, hp[2] - 5), scale=1.2, zbias=-2)
        else:
            look = (1 if x < 0 else -1, 0)
            mood = "o" if T > T_PUNCH else ("smile" if i % 2 else "flat")
            actor(sc, sp, BG.idle(T, 20 + i, mouth=mood, gaze=look, brows="raised" if T > T_PUNCH else "normal"),
                  (x, 0, z), k=0.95, light=LT_DAY, name=f"kid{i}", follow=0.4, yaw=0.0)
    # du
    holding = T >= T_HAND + 0.25
    dp = BG.idle(T, 1, gaze=(1, 0), mouth="o" if 42.6 < T < 43.6 or 51.6 < T < 53.5 else
                 ("grin" if T > T_RUN else "flat"), brows="raised" if 42.6 < T < 43.6 else "normal",
                 la=(40, -70) if holding else (6, -8), ra=(40, -70) if holding else (6, -8))
    actor(sc, DU, dp, (X_DU_Y, 0, Z_DU_Y), k=1.0, light=LT_DAY, name="du")
    if 42.7 <= T < 43.4:
        sc.post.append(lambda b: [glint(b, *cam.proj((X_DU_Y + dx, -18, Z_DU_Y - 30))[0],
                                        math.sin(seg(T, 42.7 + j * 0.12, 43.3 + j * 0.12) * math.pi), 80)
                                  for j, dx in enumerate((-40, 40))])
    # Islam
    step = ease_io(seg(T, T_STEP, T_STEP + 0.35))
    ix = lerp(X_IS_Y, X_BIG - 230, step)
    iz = lerp(Z_IS_Y, Z_BIG + 10, step)
    sp_is = DUL if T < (T_JACK0 + T_JACK1) / 2 else DUL_T
    ra, la = (15, -15), (15, -15)
    if T_JACK0 <= T < T_JACK1:
        k = seg(T, T_JACK0, T_JACK1)
        ra, la = (lerp(15, 150, math.sin(k * math.pi)), -40), (lerp(15, 150, math.sin(k * math.pi)), -40)
    held = T_JACK1 <= T < T_HAND + 0.25
    if held:
        ra, la = (40, -75), (40, -75)
        if T >= T_HAND:
            ra = la = (lerp(40, 70, seg(T, T_HAND, T_HAND + 0.25)), lerp(-75, -20, seg(T, T_HAND, T_HAND + 0.25)))
    if T >= T_PUNCH - 0.25:
        wind = seg(T, T_PUNCH - 0.25, T_PUNCH - 0.08)
        hit = seg(tau, T_PUNCH - 0.08, T_PUNCH)
        ra = (lerp(lerp(15, 70, wind), 92, hit), lerp(lerp(-15, -130, wind), 0, hit))
        if T > T_FLY + 0.4:
            back = ease_io(seg(T, T_FLY + 0.4, T_FLY + 0.9))
            ra = (lerp(92, 15, back), lerp(0, -15, back))
    if T >= T_CHEER + 0.5:
        ra = (lerp(15, 165, ease_out(seg(T, T_CHEER + 0.5, T_CHEER + 0.9))), -10)
    imood = "smile" if T >= T_CHEER + 0.5 else ("open" if T_PUNCH - 0.1 < T < T_FLY else "flat")
    ip = BG.idle(T, 6, gaze=(1, 0) if T < 46.8 or T > 50.4 else (0.3, 0.3), mouth=imood, brows="angry",
                 ra=ra, la=la, walk=(T * 2.5) % 1 if T_STEP < T < T_STEP + 0.35 else 0)
    sq = 0.0
    if T_STEP + 0.3 <= T < T_STEP + 0.55:
        sq = 0.07 * math.sin(seg(T, T_STEP + 0.3, T_STEP + 0.55) * math.pi)
    actor(sc, sp_is, ip, (ix, 0, iz), k=1.0, light=LT_DAY, name="dul", squash=sq, shadow=0.55)
    if T_JACK0 + 0.2 <= T < T_JACK1 + 0.1:
        puff_k = seg(T, T_JACK0 + 0.2, T_JACK1 + 0.1)
        prop(sc, D.puff_tex(), (128, 128), (ix, -380, iz - 40), scale=2.5 + 1.5 * puff_k, opacity=1 - puff_k)
    # Jacke: halten, falten, übergeben
    if T >= T_JACK1:
        f1 = ease_out(seg(T, T_FOLD1, T_FOLD1 + 0.15), 2)
        f2 = ease_out(seg(T, T_FOLD2, T_FOLD2 + 0.15), 2)
        jt = jacket_tex()
        if f1 > 0.5:
            jt = jt[:165]
        sy = lerp(1.0, 0.5, f1) / (0.5 if f1 > 0.5 else 1.0)
        sx = lerp(1.0, 0.5, f2)
        if f2 > 0.5:
            jt = jt[:, :170]
            sx = sx / 0.5
        if T < T_HAND + 0.25:
            hl, hr = sc.hands["dul"]["L"], sc.hands["dul"]["R"]
            hm = (hl + hr) / 2
            hand_to = seg(T, T_HAND, T_HAND + 0.25)
            if hand_to > 0:
                hd = (np.array(sc.hands["du"]["L"]) + np.array(sc.hands["du"]["R"])) / 2 if "du" in sc.hands else hm
                hm = hm + (hd - hm) * hand_to
        else:
            hm = (np.array(sc.hands["du"]["L"]) + np.array(sc.hands["du"]["R"])) / 2
        s_j = 0.85
        h_, w_ = jt.shape[:2]
        prop(sc, np.ascontiguousarray(jt), (w_ / 2, h_ * 0.35), (hm[0], hm[1], hm[2] - 8), scale=s_j * 1.0,
             zbias=-6) if False else _jacket_card(sc, cam, jt, hm, s_j * sx, s_j * sy)
    # Größter + zwei Kumpels
    if T < T_RUN + 1.2:
        walk_in = ease_io(seg(T, 41.15, 42.35))
        for j, (sp, x0, z0) in enumerate(((B2, X_B2, Z_B2), (B3, X_B3, Z_B3))):
            run = seg(T, T_RUN + j * 0.12, T_RUN + 1.0 + j * 0.12)
            x = lerp(x0 + 1100, x0, walk_in) + 1700 * run ** 1.5
            laugh = 43.7 < T < 46.6
            p = BG.idle(T, 50 + j, gaze=(-1, 0) if run == 0 else (1, 0),
                        mouth="o" if T > T_PUNCH else ("open" if laugh and (T * 8 + j) % 1 < 0.5 else "grin"),
                        brows="raised" if T > T_PUNCH else "angry",
                        walk=(T * (4.5 if run > 0 else 2.2)) % 1 if (0 < walk_in < 1 or 0 < run < 1) else 0,
                        la=(120, -60) if run > 0 else (6, -8), ra=(120, -60) if run > 0 else (6, -8))
            actor(sc, sp, p, (x, 0, z0), k=0.95, light=LT_DAY, name=f"b{j}", shadow=0.45)
            if 0 < run < 1:
                prop(sc, D.puff_tex(), (128, 200), (x - 160, 0, z0 + 10), scale=1.4, opacity=0.8 * (1 - run))
    bpos, brot = big_state(T)
    if T < T_PUNCH:
        walk_in = ease_io(seg(T, 41.0, 42.25))
        bpos = (lerp(X_BIG + 1100, X_BIG, walk_in), 0.0, Z_BIG)
    laugh = 43.7 < T < 44.65
    point_shoes = 42.5 < T < 43.5
    point_is = 44.75 < T < 46.7
    bla = (60, -20) if point_shoes else ((95, -5) if point_is else (6, -8))
    bsq = 0.06 * math.sin(T * 30) if laugh else 0.0
    if T_PUNCH <= T < T_PUNCH + 0.3:
        bsq = -0.18 * math.sin(seg(T, T_PUNCH, T_PUNCH + 0.3) * math.pi)
    hit = T >= T_PUNCH
    bp = BG.idle(T, 8, gaze=(-1, 0.1) if not hit else (0, 0), blink=False if hit else BG.blink(T, 8),
                 mouth="o" if hit else ("open" if laugh or point_is else "grin"),
                 brows="raised" if hit else "angry", la=bla if not hit else (150, 30),
                 ra=(6, -8) if not hit else (130, -20),
                 walk=(T * 2.2) % 1 if 41.0 < T < 42.25 else 0)
    actor(sc, BIG, bp, bpos, k=1.0, rot=brot, squash=bsq, light=LT_DAY, name="big", shadow=0.5 if T < T_FLY else 0,
          zbias=0 if T < T_LAND else 150)
    if T >= T_LAND:
        age = T - T_LAND
        if age < 1.4:
            r = np.random.default_rng(7)
            pts, cols = [], []
            for j in range(26):
                d_ = r.normal(0, 1, 3)
                d_[1] = -abs(d_[1]) - 0.5
                p0 = np.array([BUSH[0], -260, BUSH[1] - 60]) + d_ * 900 * age * np.array([1, 1.2, 0.6])
                p0[1] += 900 * age * age
                pts.append(p0)
            sc.post.append(lambda b, pts=np.array(pts): E.dots(b, cam, pts, 14, (80, 160, 80), 0.9 * (1 - seg(age, 0.6, 1.4)), 1.0))
    if T_STEP + 0.3 <= T < T_STEP + 1.0:
        k = seg(T, T_STEP + 0.3, T_STEP + 1.0)
        prop(sc, D.puff_tex(), (128, 200), (ix + 60, 0, iz - 20), scale=1.2 + k, opacity=0.8 * (1 - k))
    buf = sc.render()
    # Schlag: Blitz + Ring
    if T_PUNCH <= T < T_FLY + 0.2:
        age = T - T_PUNCH
        hp = sc.hands["dul"]["R"] if "dul" in sc.hands else (X_BIG, -400, Z_BIG)
        p_, z_ = cam.proj(hp)
        if z_ > 50:
            E.glow(buf, p_[0], p_[1], 500, (255, 240, 200), 1.2 * math.exp(-age * 3))
            g = np.zeros((H, W, 3), np.float32)
            for j in range(2):
                rr = int((60 + 900 * ease_out(seg(age, j * 0.1, 0.8 + j * 0.1), 2)))
                cv2.circle(g, (int(p_[0]), int(p_[1])), rr, (1, 1, 1), 10)
            buf[..., :3] += cv2.GaussianBlur(g, (0, 0), 3) * 0.5 * (1 - seg(age, 0.1, 0.8))
    # RIPPER!
    for i, t0 in enumerate(RIP):
        if T >= t0:
            k = ease_out(seg(T, t0, t0 + 0.25), 2.5)
            a = 1 - seg(T, t0 + 1.0 + 0.4 * i, t0 + 1.25 + 0.4 * i) if T < 58.4 else 1 - seg(T, 58.4, 58.75)
            rr = cam.R.T @ np.array([1.0, 0, 0])
            uu = cam.R.T @ np.array([0, 1.0, 0])
            c = cam.C + cam.fwd() * 1100 + rr * (-110 if i == 0 else 110) + uu * (-720 + i * 230)
            ang = (1 - k) * 1.4
            uu2 = uu * math.cos(ang) + cam.fwd() * math.sin(ang)
            sz = 380 * (0.6 + 0.4 * k)
            E.quad3d(buf, cam, ripper_tex(i), [c - rr * sz - uu2 * sz * 0.39, c + rr * sz - uu2 * sz * 0.39,
                                               c + rr * sz + uu2 * sz * 0.39, c - rr * sz + uu2 * sz * 0.39], 0, a)
    if cheer:
        rnd = np.random.default_rng(int(T * 10))
        for i in range(len(KIDS)):
            if f"kid{i}" in sc.hands and i % 2 == 0 and rnd.random() < 0.35:
                hp = sc.hands[f"kid{i}"]["R"]
                p2, zz = cam.proj((hp[0], hp[1] - 40, hp[2] - 8))
                if zz > 50:
                    E.glow(buf, p2[0], p2[1], 240 * cam.f / zz, (255, 255, 255), 1.3)
    bt = T_PUNCH + 0.04 <= T < T_FLY
    out = E.finish(buf, int(T * 30), warm=(0.03, 0.015, -0.02), bloom=0.18, sat=0.7 if bt else 1.0,
                   bg=(110, 170, 232))
    if T < T_YARD + 0.3:
        k = 1 - seg(T, T_YARD, T_YARD + 0.3)
        out = E.zoom_blur(out, 0.3 * k * k)
    if 44.75 <= T < 45.05:
        out = E.hblur(out, 200 * (1 - seg(T, 44.75, 45.05)))
    if T_PUNCH <= T < T_PUNCH + 0.08:
        out = out + (1 - out) * 0.7
    if T_PUNCH <= T < T_PUNCH + 0.5:
        a = 28 * (1 - seg(T, T_PUNCH, T_PUNCH + 0.5))
        out = E.shift(out, math.sin(T * 90) * a, math.cos(T * 77) * a, 0, 1.02)
    if T_FLY <= T < T_LAND:
        out = E.hblur(out, 120 * math.sin(seg(T, T_FLY, T_LAND) * math.pi))
    if T_LAND <= T < T_LAND + 0.4:
        a = 16 * (1 - seg(T, T_LAND, T_LAND + 0.4))
        out = E.shift(out, math.sin(T * 80) * a, math.cos(T * 70) * a, 0, 1.0)
    if 53.65 <= T < 54.0:
        out = E.hblur(out, 180 * math.sin(seg(T, 53.65, 54.0) * math.pi))
    if T > 58.45:
        out = E.hblur(out, 260 * seg(T, 58.45, 58.75) ** 2)
    return out


def Z_FIGHT_FOCUS(T):
    if T_FLY <= T < 53.65:
        return lerp(1300, BUSH[1], ease_io(seg(T, T_FLY, T_LAND)))
    return 1350.0


def _jacket_card(sc, cam, jt, hm, sx, sy):
    h_, w_ = jt.shape[:2]
    r = np.array([math.cos(cam.yaw), 0, -math.sin(cam.yaw)])
    dn = np.array([0, 1.0, 0])
    c = np.array(hm, float) - np.array([0, 0, 8])
    top = c - dn * h_ * sy * 0.8
    cs = [top - r * w_ * sx / 2, top + r * w_ * sx / 2, top + r * w_ * sx / 2 + dn * h_ * sy,
          top - r * w_ * sx / 2 + dn * h_ * sy]
    _, z = cam.proj(c)
    sc.add(z - 6, lambda b: E.quad3d(b, cam, np.ascontiguousarray(jt), cs, sc.coc(z)))


# ================================================================== Mathe
T_CLASS = 58.75
ZC = 1800.0
DESKS = [(-560, 1050), (-200, 1050), (300, 1050), (620, 1050), (-560, 1380), (-200, 1380), (160, 1380), (520, 1380)]
X_DU_C, Z_DU_C = -200.0, 1050.0
X_IS_C, Z_IS_C = 60.0, 1110.0
T_STAND, T_ACH, T_BACK = 62.05, 65.1, 65.3


def class_wall():
    def mk():
        src = BG.bg_class().crop((0, 0, 1500, BG.FLOOR_C))
        im = Image.new("RGBA", (2700, BG.FLOOR_C), (0, 0, 0, 255))
        d = ImageDraw.Draw(im)
        BG.wall_grad(d, 0, 0, 2700, BG.FLOOR_C, (244, 230, 196), (226, 208, 170))
        im.alpha_composite(src, (600, 0))
        d = ImageDraw.Draw(im)
        for x0 in (120, 2200):
            BG.window(d, x0, 260, x0 + 300, 680, sky=((150, 200, 240), (220, 236, 248)), sun=False)
        d.rectangle([2560, 300, 2640, 900], fill=(180, 140, 100), outline=OUT, width=5)
        return E.pyramid(tx(im.filter(ImageFilter.GaussianBlur(0.5))))
    return static("cwall", mk)


def class_floor():
    def mk():
        im = Image.new("RGBA", (2800, 2000), (0, 0, 0, 255))
        BG.floor_planks(ImageDraw.Draw(im), 0, 2800, 0, 2000, (170, 140, 110), (180, 150, 118), (150, 120, 92))
        return E.pyramid(tx(im))
    return static("cfloor2", mk)


def desk_front():
    def mk():
        im = Image.new("RGBA", (300, 230), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, 299, 30], fill=(206, 176, 126), outline=OUT, width=5)
        d.rectangle([14, 30, 286, 150], fill=(170, 136, 96), outline=OUT, width=4)
        for x in (18, 262):
            d.rectangle([x, 150, x + 20, 229], fill=(90, 90, 100), outline=OUT, width=3)
        return tx(im)
    return static("deskf", mk)


def tiny_chair_tex():
    def mk():
        im = Image.new("RGBA", (180, 220), (0, 0, 0, 0))
        BG.tiny_chair(ImageDraw.Draw(im), 90, 120) if False else None
        d = ImageDraw.Draw(im)
        d.rectangle([10, 120, 170, 140], fill=(60, 120, 190), outline=OUT, width=4)
        d.rectangle([10, 0, 30, 140], fill=(60, 120, 190), outline=OUT, width=4)
        for x in (20, 150):
            d.rectangle([x, 140, x + 12, 219], fill=(90, 90, 100), outline=OUT, width=3)
        return tx(im)
    return static("tchair", mk)


def box_tex():
    def mk():
        im = Image.new("RGBA", (260, 170), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rectangle([4, 20, 256, 166], fill=(200, 150, 90), outline=OUT, width=5)
        d.polygon([(4, 20), (40, 0), (220, 0), (256, 20)], fill=(220, 170, 110), outline=OUT)
        d.text((40, 55), "HANDYS", font=font("anton", 56), fill=(150, 30, 30))
        return tx(im)
    return static("hbox", mk)


def teacher_pos(T):
    if T < 60.2:
        return -520.0, 1650.0, 0.0
    if T < 61.0:
        k = ease_io(seg(T, 60.2, 61.0))
        return lerp(-520, -420, k), lerp(1650, 880, k), (T * 2.2) % 1
    if T < T_BACK:
        return -420.0, 880.0, 0.0
    k = ease_io(seg(T, T_BACK, 66.6))
    return lerp(-420, -800, k), lerp(880, 1500, k), (T * 2.6) % 1 if k < 1 else 0.0


def class_cam(T):
    if T < 60.1:
        k = ease_out(seg(T, T_CLASS, 60.1), 2.5)
        return Cam.orbit((0, -420, 1300), lerp(2100, 1500, k), lerp(0.25, 0.0, k), lerp(0.35, 0.1, k), 1100)
    if T < 62.4:
        k = ease_io(seg(T, 60.1, 60.9))
        return Cam.orbit((lerp(0, -260, k), lerp(-420, -430, k), lerp(1300, 1000, k)), lerp(1500, 950, k),
                         lerp(0.0, -0.2, k), lerp(0.1, 0.06, k), 1100)
    if T < 63.9:
        k = ease_io(seg(T, 62.4, 63.9))
        d = lerp(520, 1500, k)
        return Cam.orbit((X_IS_C, -560, Z_IS_C), d, 0.05, 0.0, 1100 * d / 520)
    k = ease_io(seg(T, 63.9, 64.4))
    k2 = seg(T, 64.4, 66.75)
    return Cam.orbit((lerp(X_IS_C, -200, k), lerp(-560, -450, k), lerp(Z_IS_C, 1000, k)), lerp(1500, 1250, k) - 80 * k2,
                     lerp(0.05, 0.22, k) - 0.06 * k2, lerp(0.0, 0.05, k), lerp(3173, 1150, k))


def sc_class(T):
    cam = class_cam(T)
    focus = Z_IS_C if 62.4 <= T < 63.9 else 1100
    sc = new_scene(cam, (cam.to_cam((0, -400, focus))[2], 7.0, 8.0))
    sc.planes.append(lambda b: E.plane(b, cam, class_wall(), (-1350, -BG.FLOOR_C, ZC), (1, 0, 0), (0, 1, 0),
                                       dof=sc.dof))
    sc.planes.append(lambda b: E.plane(b, cam, class_floor(), (-1400, 0, ZC), (1, 0, 0), (0, 0, -1), dof=sc.dof))
    df = desk_front()
    tx_, tz, twalk = teacher_pos(T)
    for i, (x, z) in enumerate(DESKS):
        box3d(sc, cam, x - 150, x + 150, -230, 0, z - 80, z + 80, df, solid((206, 176, 126)), None, sc.coc(z))
        if (x, z) == (X_DU_C, Z_DU_C):
            continue
        sp = KIDS[i % len(KIDS)]
        look = (1 if x < tx_ else -1, 0) if T > 60.2 else (0, -0.2)
        if 62.1 < T:
            look = (1 if x < X_IS_C else -1, -0.2)
        mood = "o" if T > 62.2 else "flat"
        actor(sc, sp, BG.idle(T, 60 + i, sit=True, gaze=look, mouth=mood, la=(30, -60), ra=(30, -60)),
              (x, -105, z + 110), k=0.9, light=LT_DAY, shadow=0, thick=0, name=f"s{i}")
    # du mit Handy
    actor(sc, DU, BG.idle(T, 1, sit=True, gaze=(-1, 0) if T < 62.1 else (1, -0.3),
                          mouth="o" if 61.0 < T < 62.3 else ("grin" if T > T_ACH else "flat"),
                          la=(60, -70), ra=(30, -60)), (X_DU_C, -105, Z_DU_C + 110), k=0.95, light=LT_DAY,
          shadow=0, thick=0, name="du")
    hp = sc.hands["du"]["L"]
    prop(sc, D.phone_tex(True), (20, 66), (hp[0], hp[1] - 4, hp[2] - 6), scale=1.4, zbias=-3)
    # Islam: auf dem Mini-Stuhl, steht auf
    up = ease_out(seg(T, T_STAND, T_STAND + 0.45), 2)
    sit = up < 0.5
    prop(sc, tiny_chair_tex(), (90, 219), (X_IS_C + 10, 0, Z_IS_C + 60), scale=1.0, shadow=0.3, sw=160)
    sq = 0.0
    if T_STAND + 0.2 <= T < T_STAND + 0.55:
        sq = -0.08 * math.sin(seg(T, T_STAND + 0.2, T_STAND + 0.55) * math.pi)
    stare = T >= T_STAND
    actor(sc, DUL_T, BG.idle(T, 6, sit=sit, gaze=(-1, 0.15) if stare else (0.3, 0.2), mouth="flat",
                             brows="angry", la=(15, -15), ra=(15, -15)),
          (X_IS_C, -75 if sit else 0, Z_IS_C), k=1.0, light=LT_DAY, name="dul", squash=sq, shadow=0.5 if not sit else 0)
    # Lehrer
    scared = T >= 62.6
    tp = BG.idle(T, 7, gaze=(1, -0.2) if T > 61 else (1, 0),
                 mouth="teeth" if T > T_ACH else ("o" if scared else "flat"),
                 brows="raised" if scared else "angry", walk=twalk,
                 ra=(70, -10) if 61.0 < T < T_ACH else (6, -8), la=(40, -80))
    tsq = 0.05 * math.sin(T * 40) if 63.0 < T < T_ACH else 0.0
    actor(sc, TEACH, tp, (tx_, 0, tz), k=1.0, light=LT_DAY, name="teach", squash=tsq, shadow=0.5)
    hl = sc.hands["teach"]["L"]
    prop(sc, box_tex(), (130, 120), (hl[0], hl[1] + 30, hl[2] - 10), scale=0.75, zbias=-3)
    if 63.2 <= T < 66.6:
        k = seg(T, 63.2, 64.0)
        prop(sc, static("sweat", sweat_tex), (20, 0), (tx_ + 80, -600 + 60 * k, tz - 40), scale=1.1, zbias=-5)
    buf = sc.render()
    out = E.finish(buf, int(T * 30), warm=(0.03, 0.015, -0.015), bloom=0.16, bg=(220, 200, 170))
    if T < T_CLASS + 0.3:
        out = E.hblur(out, 260 * (1 - seg(T, T_CLASS, T_CLASS + 0.3)) ** 2)
    if T > 66.45:
        out = E.hblur(out, 260 * seg(T, 66.45, 66.75) ** 2)
    return out


# ================================================================== Flur am Abend + Abspann
T_HALL, T_END = 66.75, 77.7
ZH = 1500.0
X_DOOR0, X_DOOR1 = 360.0, 600.0
X_MOM_H, Z_MOM_H = -330.0, 1150.0
X_IS_H, Z_IS_H = 60.0, 1080.0
X_DU_H, Z_DU_H = 400.0, 1000.0
T_MOM_IN, T_POSE, T_TURN = 67.25, 70.2, 72.3


def hall_wall2():
    def mk():
        src = BG.bg_hall().crop((0, 0, 1400, BG.FLOOR_H))
        a = np.asarray(src).copy()
        a[360:BG.FLOOR_H, 1060:1300, 3] = 0
        src = Image.fromarray(a)
        im = Image.new("RGBA", (2400, BG.FLOOR_H), (0, 0, 0, 255))
        d = ImageDraw.Draw(im)
        BG.wall_grad(d, 0, 0, 2400, BG.FLOOR_H, (120, 90, 110), (90, 70, 92))
        for x in range(0, 2400, 60):
            d.line([(x, 0), (x, BG.FLOOR_H)], fill=(110, 82, 102), width=6)
        d.rectangle([0, 820, 2400, 840], fill=(70, 50, 60), outline=OUT, width=3)
        im.paste(src, (300, 0))
        d = ImageDraw.Draw(im)
        d.rectangle([2000, 380, 2160, 980], fill=(110, 80, 60), outline=OUT, width=5)
        return tx(im)
    return static("hwall", mk)


def outside_tex():
    def mk():
        im = Image.new("RGBA", (800, 1100), (0, 0, 0, 255))
        d = ImageDraw.Draw(im)
        BG.wall_grad(d, 0, 0, 800, 800, (40, 40, 100), (230, 120, 110), 4)
        d.rectangle([0, 800, 800, 1100], fill=(60, 56, 70))
        d.rectangle([520, 250, 540, 800], fill=(40, 40, 50))
        d.ellipse([490, 220, 570, 280], fill=(255, 230, 160))
        for x, h in ((40, 300), (200, 380), (640, 260)):
            d.rectangle([x, 800 - h, x + 120, 800], fill=(30, 26, 50))
            for wy in range(800 - h + 30, 780, 60):
                d.rectangle([x + 20, wy, x + 50, wy + 30], fill=(255, 210, 120))
        return tx(im)
    return static("outside", mk)


def door_tex2():
    def mk():
        im = Image.new("RGBA", (240, 860), (150, 90, 50, 255))
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, 239, 859], outline=OUT, width=6)
        for k in range(3):
            d.rectangle([30, 40 + k * 260, 210, 260 + k * 260 - 40], outline=(120, 70, 40), width=6)
        d.ellipse([20, 430, 46, 456], fill=(240, 200, 60), outline=OUT, width=3)
        return tx(im)
    return static("door2", mk)


def hall_floor():
    def mk():
        im = Image.new("RGBA", (2400, 1600), (0, 0, 0, 255))
        d = ImageDraw.Draw(im)
        BG.floor_planks(d, 0, 2400, 0, 1600, (120, 80, 60), (130, 88, 66), (100, 66, 50))
        d.ellipse([700, 300, 1700, 700], fill=(140, 60, 60), outline=OUT, width=6)
        return E.pyramid(tx(im))
    return static("hfloor", mk)


def bag_tex():
    def mk():
        im = Image.new("RGBA", (160, 200), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rectangle([10, 60, 150, 196], fill=(230, 210, 170), outline=OUT, width=5)
        d.ellipse([20, 20, 70, 80], fill=(90, 170, 80), outline=OUT, width=4)
        d.rectangle([90, 10, 120, 70], fill=(250, 240, 220), outline=OUT, width=4)
        return tx(im)
    return static("bag", mk)


def icon_tex(kind):
    def mk():
        n = 400
        im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.ellipse([10, 10, n - 10, n - 10], fill=(255, 255, 255), outline=OUT, width=14)
        if kind == "save":
            d.polygon([(130, 90), (270, 90), (270, 320), (200, 260), (130, 320)], fill=(255, 200, 40))
            d.line([(130, 90), (270, 90), (270, 320), (200, 260), (130, 320), (130, 90)], fill=OUT, width=12)
        else:
            d.polygon([(90, 300), (110, 190), (220, 190), (220, 120), (320, 220), (220, 320), (220, 250), (150, 250)],
                      fill=(240, 60, 80))
            d.line([(90, 300), (110, 190), (220, 190), (220, 120), (320, 220), (220, 320), (220, 250), (150, 250),
                    (90, 300)], fill=OUT, width=12)
        return tx(im)
    return static(("icon", kind), mk)


def heart_small():
    def mk():
        im = Image.new("RGBA", (80, 80), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.ellipse([6, 10, 42, 46], fill=(250, 70, 110), outline=OUT, width=3)
        d.ellipse([38, 10, 74, 46], fill=(250, 70, 110), outline=OUT, width=3)
        d.polygon([(8, 34), (72, 34), (40, 74)], fill=(250, 70, 110))
        d.line([(8, 34), (40, 74), (72, 34)], fill=OUT, width=3)
        return tx(im)
    return static("hsm", mk)


def hall_cam(T):
    if T < 68.3:
        k = ease_io(seg(T, T_HALL, 68.3))
        return Cam.orbit((lerp(250, 100, k), -450, 1250), lerp(1450, 1250, k), lerp(0.3, 0.1, k), 0.04, 1100)
    if T < 69.8:
        k = ease_io(seg(T, 68.3, 68.9))
        return Cam.orbit((lerp(100, X_MOM_H + 60, k), lerp(-450, -470, k), lerp(1250, Z_MOM_H, k)), lerp(1250, 850, k),
                         lerp(0.1, -0.2, k), 0.04, 1100)
    if T < T_TURN:
        k = ease_out(seg(T, 69.8, 70.2), 3)
        k2 = seg(T, 70.2, T_TURN)
        return Cam.orbit((lerp(X_MOM_H + 60, X_IS_H, k), lerp(-470, -430, k), lerp(Z_MOM_H, Z_IS_H, k)),
                         lerp(850, 900, k) - 120 * k2, lerp(-0.2, -0.35, k) + 0.1 * k2, lerp(0.04, -0.1, k), 1100)
    if T < T_END:
        k = ease_io(seg(T, T_TURN, 73.4))
        k2 = seg(T, 73.4, T_END)
        return Cam.orbit((X_IS_H, lerp(-430, -560, k), Z_IS_H), lerp(780, 620, k) - 90 * k2, lerp(-0.25, 0.32, k),
                         lerp(-0.1, 0.02, k), 1100)
    k = ease_io(seg(T, T_END, 80.5))
    return Cam.orbit((lerp(X_IS_H, 120, k), lerp(-560, -470, k), lerp(Z_IS_H, 1100, k)), lerp(530, 1150, k),
                     lerp(0.32, 0.08, k), lerp(0.02, 0.05, k), 1100)


def sc_hall(T):
    cam = hall_cam(T)
    sc = new_scene(cam, (cam.to_cam((0, -400, Z_IS_H))[2], 6.0, 7.0))
    sc.planes.append(lambda b: E.quad3d(b, cam, outside_tex(), [(X_DOOR0 - 300, -1000, ZH + 500),
                                                                (X_DOOR1 + 300, -1000, ZH + 500),
                                                                (X_DOOR1 + 300, 100, ZH + 500),
                                                                (X_DOOR0 - 300, 100, ZH + 500)], 3))
    sc.add(ZH, lambda b: E.quad3d(b, cam, hall_wall2(), [(-1500, -BG.FLOOR_H, ZH), (900, -BG.FLOOR_H, ZH),
                                                         (900, 0, ZH), (-1500, 0, ZH)], sc.coc(ZH)))
    sc.planes.append(lambda b: E.plane(b, cam, hall_floor(), (-1500, 0, ZH), (1, 0, 0), (0, 0, -1), dof=sc.dof))
    # Tür öffnet sich nach innen
    a = ease_io(seg(T, 67.0, 67.5)) * 1.45
    hx = X_DOOR1
    fx_, fz_ = hx - 240 * math.cos(a), ZH - 240 * math.sin(a)
    sc.add(ZH - 120 * math.sin(a), lambda b: E.quad3d(b, cam, door_tex2(), [(fx_, -860, fz_), (hx, -860, ZH),
                                                                             (hx, 0, ZH), (fx_, 0, fz_)]))
    # Mama
    if T >= T_MOM_IN - 0.1:
        k = ease_io(seg(T, T_MOM_IN, 68.3))
        mx, mz = lerp(480, X_MOM_H, k), lerp(ZH + 200, Z_MOM_H, k)
        love = T >= 68.5
        mp = BG.idle(T, 5, gaze=(1, -0.2) if love else (0, 0), mouth="o" if 68.5 < T < 69.6 else
                     ("smile" if love else "flat"), brows="raised" if love else "normal",
                     walk=(T * 2) % 1 if k < 1 else 0, la=(30, -20), ra=(6, -8))
        actor(sc, MOM, mp, (mx, 0, mz), k=1.0, light=LT_WARM, name="mom", shadow=0.45)
        hp = sc.hands["mom"]["L"]
        prop(sc, bag_tex(), (80, 40), (hp[0], hp[1], hp[2] - 6), scale=0.9, zbias=-3)
        if love:
            for j in range(6):
                ph = ((T - 68.5) * 0.55 + j / 6) % 1
                hx2 = mx + math.sin(j * 2.1 + T * 2) * 120
                prop(sc, heart_small(), (40, 40), (hx2, -620 - ph * 420, mz - 30), scale=1.0 + ph,
                     opacity=min(1, ph * 5) * (1 - ph))
    # du
    actor(sc, DU, BG.idle(T, 1, gaze=(-1, 0) if T < 72.3 else (-1, 0.1), mouth="o" if 68.6 < T < 70.0 else
                          ("grin" if T > 71.1 else "flat"), brows="raised" if 68.6 < T < 70.5 else "normal",
                          ra=(150, -150) if 69.0 < T < 70.3 else (6, -8)),
          (X_DU_H, 0, Z_DU_H), k=1.0, light=LT_WARM, name="du")
    # Islam
    pose_k = ease_out(seg(T, T_POSE, T_POSE + 0.3), 2) * (1 - ease_io(seg(T, T_TURN - 0.2, T_TURN + 0.2)))
    talk = 74.16 <= T < 77.5 and (T * 6) % 1 < 0.5
    ra, la = (15, -15), (15, -15)
    if pose_k > 0:
        ra = (lerp(15, 150, pose_k), lerp(-15, -150, pose_k))
        la = (lerp(15, 40, pose_k), lerp(-15, -90, pose_k))
    if 75.35 <= T < 76.3:
        la = (60, -100)
        ra = (lerp(15, 60, seg(T, 75.35, 75.55)), lerp(-15, -110, seg(T, 75.35, 75.55)))
    if 76.5 <= T < 77.7:
        ra = (lerp(15, 100, seg(T, 76.5, 76.7)), lerp(-15, -150, seg(T, 76.5, 76.7)))
    if T >= T_END + 0.4:
        ra = (lerp(15, 160, ease_out(seg(T, T_END + 0.4, T_END + 0.7))), -20 + 25 * math.sin(T * 9))
    ip = BG.idle(T, 6, gaze=(-1, 0) if T < 69.8 else ((0, 0) if T < T_TURN else (0, 0.05)),
                 mouth="open" if talk else ("smile" if (70.9 < T < 72.0 or T > T_END) else "flat"),
                 brows="normal" if (70.9 < T < 72.0 or T > T_END) else "angry", ra=ra, la=la)
    actor(sc, DUL, ip, (X_IS_H, 0, Z_IS_H), k=1.0, light=LT_WARM, name="dul", shadow=0.5,
          yaw=-0.35 * pose_k if pose_k > 0 else None, follow=0.55 if pose_k == 0 else 0.3)
    buf = sc.render()
    # Lampenlicht
    lp, lz = cam.proj((-1500 + 300 + 800, -BG.FLOOR_H + 340, ZH - 5))
    if lz > 50:
        E.glow(buf, lp[0], lp[1], 1000 * cam.f / lz, (255, 200, 120), 0.4)
    # Model-Blitze
    if T_POSE <= T < T_TURN:
        rnd = np.random.default_rng(int(T * 12))
        if rnd.random() < 0.45 or abs(T - 71.0) < 0.05:
            p_, _ = cam.proj((X_IS_H + rnd.uniform(-500, 500), -400 + rnd.uniform(-300, 200), Z_IS_H - 500))
            E.glow(buf, p_[0], p_[1], 600, (255, 255, 255), 1.0)
    for t0 in (71.0, 77.0):
        if t0 <= T < t0 + 0.6:
            hp_, _ = cam.proj((X_IS_H + 25, -585, Z_IS_H - 20))
            glint(buf, hp_[0], hp_[1], math.sin(seg(T, t0, t0 + 0.6) * math.pi), 130)
    # Abspann-Icons
    if T >= T_END:
        rr = cam.R.T @ np.array([1.0, 0, 0])
        uu = cam.R.T @ np.array([0, 1.0, 0])
        for j, (kind, t0) in enumerate((("save", 77.85), ("share", 79.4))):
            if T >= t0:
                k = ease_out(seg(T, t0, t0 + 0.45), 2.5)
                th = (1 - k) * 4 * math.pi + 0.25 * math.sin((T - t0) * 2)
                c = cam.C + cam.fwd() * 1000 + rr * (-190 if j == 0 else 190) + uu * -560
                coin(buf, cam, icon_tex(kind), icon_tex(kind), c, 300 * k, th, depth=40, edge=(150, 150, 160))
    out = E.finish(buf, int(T * 30), warm=(0.05, 0.02, -0.02), bloom=0.25, bg=(60, 40, 50))
    if T < T_HALL + 0.3:
        out = E.hblur(out, 260 * (1 - seg(T, T_HALL, T_HALL + 0.3)) ** 2)
    if T_POSE <= T < T_TURN and abs(T - 71.0) < 0.08:
        out = out + (1 - out) * 0.5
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

    def shutter():
        x = tt(0.09)
        return A.noise(len(x)) * np.exp(-x * 70) * 0.6

    def step(g=1.0):
        x = tt(0.12)
        return (np.sin(2 * np.pi * 90 * x) * 0.6 + KS.lowpass(A.noise(len(x)), 900) * 0.6) * np.exp(-x * 40) * g

    def steps(t0, t1, every, g=0.5):
        t = t0
        while t < t1:
            add(step(), t, g * rng.uniform(0.8, 1.1))
            t += every

    def rustle(d=0.8):
        x = tt(d)
        return KS.lowpass(A.noise(len(x)), 2500) * np.exp(-x * 4) * 0.8

    def chime2():
        return np.concatenate([tone(880, 0.35, 0.35, 3), tone(698, 0.9, 0.35, 3)])

    def siren2(d):
        x = tt(d)
        f = np.where((x * 2.4) % 1 < 0.5, 760, 990)
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.22 * np.minimum(1, x * 4) * np.minimum(1, (d - x) * 4)

    def bell2(d=1.3):
        x = tt(d)
        am = 0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 18 * x))
        return (np.sin(2 * np.pi * 1250 * x) + 0.5 * np.sin(2 * np.pi * 2500 * x)) * am * 0.15 * \
            np.minimum(1, (d - x) * 5)

    def pop():
        x = tt(0.12)
        return np.sin(2 * np.pi * np.cumsum(np.linspace(300, 900, len(x))) / SR) * np.exp(-x * 30) * 0.5

    def wah(f0, d):
        x = tt(d)
        f = f0 * (1 - 0.06 * x / d)
        sq = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.5 + np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.5
        return KS.lowpass(sq, 900) * 0.25 * np.minimum(1, x * 20) * np.minimum(1, (d - x) * 6)

    # --- Roulette
    D.reel_sfx(add, A, KS, tt, sweep, ding)
    add(siren2(D.T_ZOOM - T_SIREN), T_SIREN, 1.0)
    # --- Bad
    for k in range(3):
        add(tone(1000, 0.12, 0.25, 2), 14.95 + k * 0.2)
    steps(15.9, 16.5, 0.28, 0.35)
    t = 17.5
    while t < 22.5:
        add(KS.lowpass(A.noise(int(0.12 * SR)), 3000) * np.exp(-tt(0.12) * 25) * 0.25, t)
        t += 0.45 if not (20.9 < t < 22.4) else 0.12
    add(sparkle(), 19.75, 1.0)
    for k in range(18):
        add(A.tick(), 20.9 + k * 1.5 / 18, 0.45)
    add(sweep(300, 900, 1.5, 0.12), 20.9)
    add(ding(), 25.95, 0.6)
    add(sparkle(), 25.95, 0.9)
    add(A.whoosh(0.35), T_STA - 0.15, 0.7)
    # --- Bahnhof
    x = tt(2.2)
    rumble = KS.lowpass(A.noise(len(x)), 180) * np.minimum(1, x * 2) * np.minimum(1, (2.2 - x) * 3) * 1.6
    add(rumble, T_STA)
    add(sweep(2600, 1900, 0.7, 0.08), 27.6)
    add(chime2(), 28.3, 0.9)
    add(KS.lowpass(A.noise(int(0.5 * SR)), 4000) * np.exp(-tt(0.5) * 5) * 0.25, 28.4)
    steps(28.7, 29.5, 0.2, 0.4)
    add(KS.thud(), 29.35, 0.5)
    for t0 in (30.8, 31.25):
        add(A.tick(), t0, 1.0)
        add(step(0.8), t0, 0.5)
    add(A.whoosh(0.3), 32.4, 0.6)
    add(A.boom(60, 0.8), 32.5, 0.6)
    steps(33.6, 35.3, 0.12, 0.35)
    for k, f in enumerate((392, 370, 349)):
        add(wah(f, 0.3), 35.35 + k * 0.32)
    add(A.whoosh(0.35), 36.15, 0.7)
    # --- Like
    add(pop(), 36.45, 0.8)
    add(A.whoosh(0.6), 36.5, 0.3)
    add(pop(), T_PRESS, 1.0)
    add(ding(), T_PRESS + 0.02, 0.7)
    add(sparkle(), T_PRESS, 1.0)
    add(A.whoosh(0.4), 39.4, 0.8)
    # --- Schulhof
    add(bell2(), 39.85, 1.0)
    steps(41.0, 42.3, 0.22, 0.4)
    add(sparkle(), 42.7, 0.8)
    add(A.whoosh(0.25), 44.75, 0.6)
    add(A.whoosh(0.4), T_JACK0, 0.6)
    for t0 in (T_FOLD1, T_FOLD2):
        add(KS.lowpass(A.noise(int(0.15 * SR)), 2500) * np.exp(-tt(0.15) * 20) * 0.6, t0)
    add(A.whoosh(0.25), T_HAND, 0.4)
    add(KS.thud(), T_STEP + 0.3, 0.9)
    add(A.boom(45, 0.8), T_STEP + 0.3, 0.5)
    add(A.whoosh(0.2), T_PUNCH - 0.25, 0.6)
    add(A.punch(), T_PUNCH, 1.0)
    add(A.boom(32, 1.6), T_PUNCH, 1.0)
    add(KS.thud(), T_PUNCH + 0.02, 0.9)
    add(KS.drone(0.7, 40), T_PUNCH + 0.05, 0.5)
    add(A.whoosh(0.65), T_FLY, 0.9)
    add(rustle(), T_LAND, 1.0)
    add(KS.thud(), T_LAND, 0.8)
    add(sweep(300, 1500, 0.35, 0.18), T_RUN)
    steps(T_RUN, T_RUN + 1.0, 0.09, 0.3)
    for k in range(14):
        add(shutter(), T_CHEER + 0.3 + rng.uniform(0, 3.2), 0.45)
    for t0 in RIP:
        add(A.stamp_hit(), t0, 0.8)
        add(A.boom(50, 0.8), t0, 0.5)
    add(A.whoosh(0.35), 58.5, 0.7)
    # --- Mathe
    add(bell2(0.8), 58.85, 0.6)
    steps(60.2, 61.0, 0.24, 0.4)
    add(sweep(180, 120, 0.4, 0.15), T_STAND)
    add(KS.heartbeat(3, 80, 0.6), 62.4)
    add(KS.drone(1.6, 45), 62.4, 0.5)
    add(sweep(1200, 300, 0.4, 0.1), 63.3)
    steps(T_BACK, 66.5, 0.26, 0.35)
    add(A.whoosh(0.35), 66.5, 0.7)
    # --- Flur + Abspann
    add(sweep(260, 420, 0.5, 0.08), 67.0)
    steps(T_MOM_IN, 68.3, 0.27, 0.4)
    for t0 in (68.6, 68.9, 69.3):
        add(pop(), t0, 0.5)
    for k in range(10):
        add(shutter(), T_POSE + rng.uniform(0, 1.9), 0.55)
    add(shutter(), 71.0, 0.8)
    add(sparkle(), 71.0, 0.9)
    add(A.whoosh(0.3), T_TURN, 0.5)
    add(A.tick(), 75.5, 0.7)
    add(A.tick(), 75.7, 0.7)
    add(ding(), 77.0, 0.5)
    add(sparkle(), 77.0, 0.8)
    for t0 in (77.85, 79.4):
        add(pop(), t0, 0.9)
        add(A.whoosh(0.35), t0, 0.4)
    # --- Musik
    mus = A.music(TOTAL)
    xx = np.arange(n) / SR
    g = np.full(n, 0.42)
    for a, b, gg in ((D.T_KH0, D.T_KH, 0.22), (T_PUNCH, T_FLY, 0.1), (62.4, 63.9, 0.2), (35.3, 36.3, 0.25)):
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
    (T_BATH, "bath", sc_bath),
    (T_STA, "station", sc_station),
    (T_LIKE, "like", sc_like),
    (T_YARD, "yard", sc_yard),
    (T_CLASS, "class", sc_class),
    (T_HALL, "hall", sc_hall),
]
RED_WORDS = {"bodyguard", "nein.", "fast.", "dulatov.", "krankenwagen", "spiegel.", "stunde.", "aussehen.",
             "bahnhof.", "drängelt", "schulter.", "hinten", "like", "passiert,", "schuhe.", "modelfreund?",
             "ordentlich.", "schritt.", "schlag.", "gebüsch.", "rennen", "ripper,", "ripper!", "mathe.",
             "handy", "ruhig.", "model?", "auch.", "sieben.", "spiegel.", "speicher", "braucht."}
FIX = {"Modelfreund?": "Model-Freund?", "schicke": "schick", "brauche": "brauch"}


def load_words():
    raw = json.load(open(os.path.join(C.WORK, "words.json")))
    merged = []
    for w in raw:
        w = dict(w)
        if merged and w["w"].startswith("-"):
            merged[-1]["w"] += " " + w["w"].lstrip("-")
            merged[-1]["e"] = w["e"]
            continue
        merged.append(w)
    out = []
    for w in merged:
        s = FIX.get(w["w"], w["w"])
        if s == "7":
            s = "Sieben"
        out.append({"w": s, "t0": w["s"], "t1": w["e"], "red": s.lower() in RED_WORDS or
                    s.lower().rstrip(".,!?") + "." in RED_WORDS})
    return out


GROUPS = None


def caption_y(name, T):
    return {"roulette": 1560, "bath": 1500}.get(name, 1450)


def shot_at(T):
    cur = SHOTS[0]
    for s in SHOTS:
        if T >= s[0]:
            cur = s
    return cur


def parodie(img):
    d = ImageDraw.Draw(img)
    f = font("anton", 30)
    d.rounded_rectangle([26, H - 120, 26 + d.textlength("PARODIE", font=f) + 28, H - 76], radius=10,
                        fill=(0, 0, 0))
    d.text((40, H - 118), "PARODIE", font=f, fill=(255, 255, 255))


_CUR = [None]


def frame(T):
    BG._SH.clear()
    t0, name, fn = shot_at(T)
    if name != _CUR[0]:
        # Szenenwechsel: Texturen der alten Szene freigeben (Speicher)
        D._ST.clear()
        D._TEXC.clear()
        BG._BGS.clear()
        _CUR[0] = name
    img = E.to_pil(fn(T)).convert("RGBA")
    if GROUPS:
        C.captions(img, GROUPS, T, y=caption_y(name, T), size=64)
    parodie(img)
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
