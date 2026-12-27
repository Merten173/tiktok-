"""Dein Bodyguard für einen Tag – Folge 5: Ilia Topuria (Parodie, Look „Papiertheater-3D“ aus look3d/).

  python compose.py <work> <frames> [--frames t1,t2] [--range a b] [--jobs N]
  python compose.py <work> --audio            # Musik + Geräusche -> <work>/music_sfx.wav

<work> braucht fonts/ und words.json (Wort-Zeitstempel der Stimme).
Szenen: neues Roulette als 3D-Drehbühne (Conor „KEINE ZEIT“, Khabib „FAST!“, Topuria), Schlafzimmer (Wecker,
„Runde 3“), Bushaltestelle (rotes Tuch, Bus kommt zurück), Like-Herz, Schulhof (Countdown, Bananenschale),
Turnhalle (Völkerball 12/12, Note 1 und Gürtel), Flur am Abend (Conor ruft an und legt auf), Abspann.
Nutzt Helfer und Texturen aus bodyguard_trymacs/, bodyguard_kabayel/ und bodyguard_dulatov/.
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


TR = _load("trycompose", os.path.join(ROOT, "bodyguard_trymacs", "compose.py"))
DC, KB = TR.DC, TR.KB
BG, KC, C, P = D.BG, D.KC, D.C, D.P
OUT = P.OUT
FPS = 30
TOTAL = 92.6
font = C.font
actor, prop, new_scene, static = D.actor, D.prop, D.new_scene, D.static
LT_WARM, LT_DAY = D.LT_WARM, D.LT_DAY
tx, box3d, solid, wall_quad, floor_quad, coin = DC.tx, DC.box3d, DC.solid, DC.wall_quad, DC.floor_quad, DC.coin
sign_overlay, label_tex, call_tex = TR.sign_overlay, TR.label_tex, TR.call_tex
DU, MOM, TEACH, BULLY, KIDS = BG.DU, BG.MOM, BG.TEACH, BG.BULLY, BG.KIDS

# ------------------------------------------------------------------ Figuren (Parodie)
TOPU = P.spec(skin=(226, 184, 150), hair="short", hair_col=(26, 20, 16), beard="trim", beard_col=(30, 22, 18),
              top="bare", bottom="fightshorts", bottom_col=(170, 24, 30), height=1.70, build=1.05, mouth="grin",
              name="topu5")
TOPU_C = P.spec(skin=(226, 184, 150), hair="short", hair_col=(26, 20, 16), beard="trim", beard_col=(30, 22, 18),
                top="tshirt", top_col=(24, 24, 28), sleeve="short", bottom="pants", bottom_col=(40, 44, 56),
                shoes=(240, 240, 244), height=1.70, build=1.05, mouth="grin", name="topu5c")
CONOR = P.spec(skin=(238, 204, 180), hair="short", hair_col=(120, 70, 40), beard="full", beard_col=(160, 84, 44),
               top="jacket", top_col=(36, 52, 96), bottom="pants", bottom_col=(36, 52, 96), height=1.75,
               mouth="smile", name="conor5")
BDRV = TR.DRIVER


def stamp(buf, cam, key, word, t, t0, t1, fill=(255, 255, 255), bg=(30, 30, 36), dx=0.0, dy=-420.0, w=640,
          size=130, rot=-6):
    """Stempel-Label mit Aufprall."""
    if not (t0 <= t < t1 + 0.25):
        return
    k = ease_out(seg(t, t0, t0 + 0.14), 2)
    s = lerp(2.2, 1.0, k)
    a = 1 - seg(t, t1, t1 + 0.25)

    def mk():
        im = Image.new("RGBA", (w, 230), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([8, 8, w - 8, 222], radius=28, fill=bg, outline=fill, width=12)
        f = TR.fit_font(d, word, size, w - 70)
        tw = d.textlength(word, font=f)
        d.text((w / 2 - tw / 2, 115 - f.size * 0.62), word, font=f, fill=fill)
        return tx(im.rotate(rot, expand=True, resample=Image.BICUBIC))
    t_ = static(("stamp", key), mk)
    sign_overlay(buf, cam, t_, a, dx, dy, w / 2.6 * s, 0.45)


# ================================================================== 1) Roulette: 3D-Drehbühne
FIG = [("TOPURIA", TOPU), ("OPA HEINZ", KC.OPA), ("KHABIB", BG.KH_MMA), ("CONOR", CONOR), ("DEINE MAMA", BG.MOM)]
NF = len(FIG)
ZC, RR = 1900.0, 560.0
T_CONOR, T_ZEIT, T_KH0, T_KH, T_FAST, T_TP0, T_TP = 4.84, 5.74, 7.0, 7.8, 8.76, 8.95, 9.74
T_MATA, T_HALLE, T_UFC, R_END = 11.14, 12.48, 14.46, 17.6
P_CON, P_KH, P_TP = 18.0, 22.0, 25.0


def wheel_p(T):
    """Position der Drehbühne in Plätzen (vorne steht FIG[round(p) % NF])."""
    if T < 0.25:
        return 0.0
    if T < T_CONOR:
        k = seg(T, 0.25, T_CONOR)
        return P_CON * (1 - (1 - k) ** 2.6)
    if T < T_KH0:
        return P_CON + 0.05 * math.sin((T - T_CONOR) * 18) * math.exp(-(T - T_CONOR) * 5)
    if T < T_KH:
        return lerp(P_CON, P_KH, ease_io(seg(T, T_KH0, T_KH)))
    if T < T_TP0:
        return P_KH + 0.05 * math.sin((T - T_KH) * 18) * math.exp(-(T - T_KH) * 5)
    if T < T_TP:
        k = seg(T, T_TP0, T_TP)
        return lerp(P_KH, P_TP, 1 - (1 - k) ** 3)
    return P_TP + 0.04 * math.sin((T - T_TP) * 20) * math.exp(-(T - T_TP) * 6)


def wheel_speed(T):
    return abs(wheel_p(T + 0.02) - wheel_p(T - 0.02)) / 0.04


def disc_tex():
    def mk():
        n = 1024
        im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.ellipse([4, 4, n - 4, n - 4], fill=(40, 34, 48, 255), outline=(255, 200, 60, 255), width=18)
        d.ellipse([60, 60, n - 60, n - 60], outline=(90, 70, 40, 255), width=6)
        for k in range(NF):
            a = k / NF * 2 * math.pi
            d.line([(n / 2, n / 2), (n / 2 + math.cos(a) * (n / 2 - 70), n / 2 + math.sin(a) * (n / 2 - 70))],
                   fill=(70, 56, 40, 255), width=8)
        for k in range(30):
            a = k / 30 * 2 * math.pi
            x, y = n / 2 + math.cos(a) * (n / 2 - 30), n / 2 + math.sin(a) * (n / 2 - 30)
            d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=(255, 230, 140, 255))
        return tx(im)
    return static("disc", mk)


def stage_floor():
    def mk():
        im = Image.new("RGBA", (512, 512), (16, 14, 22, 255))
        d = ImageDraw.Draw(im)
        for i in range(0, 512, 64):
            d.line([(i, 0), (i, 512)], fill=(26, 24, 34, 255), width=2)
            d.line([(0, i), (512, i)], fill=(26, 24, 34, 255), width=2)
        return tx(im)
    return static("stfl", mk)


def plate_img(name, sub):
    def mk():
        im = Image.new("RGBA", (W, 420), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([90, 40, W - 90, 380], radius=40, fill=(150, 20, 30, 255), outline=(255, 210, 60),
                            width=12)
        top = sub or "WER IST DEIN BODYGUARD?"
        f = TR.fit_font(d, top, 72, W - 260)
        d.text((W / 2 - d.textlength(top, font=f) / 2, 62), top, font=f, fill=(255, 255, 255))
        f2 = TR.fit_font(d, name, 170, W - 280)
        d.text((W / 2 - d.textlength(name, font=f2) / 2, 150 + (170 - f2.size) * 0.5), name, font=f2,
               fill=(255, 214, 50), stroke_width=8, stroke_fill=OUT)
        return np.asarray(im).astype(np.float32) / 255
    return static(("plate", name, sub), mk)


_YY, _XX = np.mgrid[0:H, 0:W].astype(np.float32)


def roulette_cam(T):
    sway = math.sin(T * 0.7) * 0.015
    if T < T_TP + 0.3:
        k = ease_out(seg(T, 0.0, 0.8), 2)
        return Cam((0, lerp(-900, -740, k), lerp(-200, 250, k)), sway, lerp(0.22, 0.15, k), 1500)
    if T < T_HALLE - 0.2:
        k = ease_io(seg(T, T_TP + 0.3, T_TP + 1.2))
        return Cam((0, lerp(-740, -660, k), lerp(250, 760, k) + 40 * seg(T, T_TP + 1.2, T_HALLE)), sway,
                   lerp(0.15, 0.08, k), 1500)
    k = ease_io(seg(T, T_HALLE - 0.2, T_HALLE + 0.4))
    return Cam((0, lerp(-660, -640, k), lerp(800, 520, k) - 40 * seg(T, T_HALLE, R_END)), sway, lerp(0.08, 0.04, k),
               1500)


def sc_roulette(T):
    cam = roulette_cam(T)
    buf = E.new_buf()
    buf[..., 3] = 1
    buf[..., :3] = np.array([8, 8, 14], np.float32) / 255
    sc = new_scene(cam, None)
    floor_quad(sc, cam, stage_floor(), -4000, 4000, -400, 6000)
    p = wheel_p(T)
    rot = -p / NF * 2 * math.pi
    sp_ = wheel_speed(T)
    disc_rot = rot

    def draw_disc(b):
        t = disc_tex()
        cs = []
        for u, v in ((-1, 1), (1, 1), (1, -1), (-1, -1)):
            rx = (u * math.cos(disc_rot) - v * math.sin(disc_rot)) * (RR + 260)
            rz = (u * math.sin(disc_rot) + v * math.cos(disc_rot)) * (RR + 260)
            cs.append((rx, -2, ZC + rz))
        E.quad3d(b, cam, t, cs, 0)
    sc.planes.append(draw_disc)
    front = int(round(p)) % NF
    landed = T >= T_TP
    for i, (n, sp) in enumerate(FIG):
        a = rot + i / NF * 2 * math.pi
        x, z = RR * math.sin(a), ZC - RR * math.cos(a)
        mood = "flat"
        pose = dict()
        if i == 0 and landed:
            pose = dict(mouth="grin", ra=(lerp(15, 160, ease_out(seg(T, T_TP + 0.2, T_TP + 0.6))), -30),
                        la=(lerp(15, 160, ease_out(seg(T, T_TP + 0.2, T_TP + 0.6))), -30))
            if T > T_HALLE - 0.3:
                pose = dict(mouth="smile", ra=(15, -15), la=(15, -15))
        if n == "CONOR" and T_CONOR <= T < T_KH0:
            pose = dict(mouth="smile", ra=(150, -150))   # Handy am Ohr
        if n == "KHABIB" and T_KH <= T < T_TP0 + 0.4:
            pose = dict(mouth="flat", brows="raised")
        actor(sc, sp, BG.idle(T, 30 + i, **pose), (x, 0, z), light=LT_WARM, shadow=0.45, name=f"f{i}",
              follow=0.0, yaw=0.0)
        if n == "CONOR" and T_CONOR <= T < T_KH0:
            hp = sc.hands[f"f{i}"]["R"]
            prop(sc, D.phone_tex(True), (20, 35), (hp[0], hp[1] - 10, hp[2] - 10), scale=1.4, zbias=-8)
    sc.render(buf)
    # Spotlight auf die vordere Position
    pf, zf = cam.proj((0, -500, ZC - RR))
    fx, fy = pf[0], pf[1] + 120
    r = np.hypot((_XX - fx) / 430, (_YY - fy) / 780)
    lit = 0.26 + 0.74 * np.clip(1.25 - r, 0, 1)
    buf[..., :3] *= lit[..., None]
    beam = np.clip(1 - np.abs(_XX - fx) / (120 + (_YY / H) * 420), 0, 1) ** 1.5 * np.clip(_YY / 1500, 0, 1) * 0.16
    buf[..., :3] += beam[..., None] * np.array([1.0, 0.92, 0.75], np.float32)
    if landed:
        E.confetti3d(buf, cam, static("rconf", lambda: E.make_confetti(160, (0, -900, ZC - RR), 160, 1400, T_TP, 3)),
                     T)
    # Gürtel bei „zwei Gewichtsklassen“
    if T >= T_UFC + 1.2:
        for j, dx in enumerate((-240, 240)):
            k = ease_out(seg(T, T_UFC + 1.2 + j * 0.25, T_UFC + 1.5 + j * 0.25), 2.5)
            if k > 0:
                sign_overlay(buf, cam, KB.belt_tex(), 1.0, dx, -80 + 20 * math.sin(T * 3 + j), 170 * k, 0.48)
    out = E.finish(buf, int(T * 30), warm=(0.03, 0.01, -0.01), cool=(-0.01, 0.0, 0.04), bloom=0.32, thr=0.78)
    if sp_ > 2.0:
        out = E.hblur(out, int(min(60, (sp_ - 2.0) * 6)))
    # Namensschild oben
    if T < T_TP:
        name = FIG[front][0]
        sub = ""
    else:
        name = "TOPURIA"
        sub = "EL MATADOR" if T >= T_MATA else ""
    pl = plate_img(name, sub)
    if sp_ > 2.0:
        pl = E.hblur(pl, int(min(40, (sp_ - 2.0) * 4)), vertical=True)
    bump = 1.0
    if landed:
        bump = 1 + 0.12 * math.exp(-(T - T_TP) * 6)
    ph = pl.shape[0]
    if bump != 1.0:
        im = Image.fromarray((pl * 255).astype(np.uint8)).resize((int(W * bump), int(ph * bump)), Image.BILINEAR)
        ox = (im.width - W) // 2
        oy = (im.height - ph) // 2
        pl = np.asarray(im.crop((ox, oy, ox + W, oy + ph))).astype(np.float32) / 255
    al = pl[..., 3:4]
    out[90:90 + ph] = out[90:90 + ph] * (1 - al) + pl[..., :3] * al
    # Stempel
    ocam = Cam((0, 0, 0), 0, 0, 1500)
    ob = np.dstack([out, np.ones((H, W, 1), np.float32)])
    stamp(ob, ocam, "zeit", "KEINE ZEIT", T, T_ZEIT, T_KH0 - 0.1, fill=(255, 255, 255), bg=(200, 30, 40), dy=60,
          w=700, rot=-7)
    stamp(ob, ocam, "fast", "FAST!", T, T_FAST, T_TP0 + 0.2, fill=(255, 214, 50), bg=(30, 30, 36), dy=60, rot=6)
    stamp(ob, ocam, "halle", "GEBOREN IN HALLE", T, T_HALLE, T_UFC - 0.25, fill=(255, 214, 50), bg=(30, 30, 36),
          dy=460, w=820, size=110, rot=-4)
    stamp(ob, ocam, "ufc", "2 GEWICHTSKLASSEN", T, T_UFC, R_END, fill=(255, 255, 255), bg=(200, 30, 40), dy=460,
          w=860, size=104, rot=4)
    out = ob[..., :3]
    for t0, amt in ((T_CONOR, 0.15), (T_KH, 0.12), (T_TP, 0.55)):
        if t0 <= T < t0 + 0.25:
            out = out + (1 - out) * amt * (1 - seg(T, t0, t0 + 0.25))
    if T > R_END - 0.5:
        k = seg(T, R_END - 0.5, R_END)
        out = E.zoom_blur(out, 0.35 * k * k)
        out = out + (1 - out) * k ** 2.2
    return out


# ================================================================== 2) Schlafzimmer: Wecker, „Runde 3“
T_BED, T_RING1, T_SAGT, T_R3, T_SN1, T_SN2, T_RING3, T_UP, T_ANG, T_BUS = \
    17.6, 19.12, 20.32, 21.6, 23.48, 24.5, 25.86, 26.98, 27.98, 29.1
ZR = 2100.0
BED = (-520.0, 300.0, 1500.0, 1850.0)          # x0, x1, z0, z1
BED_Y = -330.0
X_TP_B, Z_TP_B = 470.0, 1450.0
X_NS = -700.0                                   # Nachttisch


def bedroom_wall():
    def mk():
        w, h = 3200, 1700
        im = Image.new("RGBA", (w, h), (0, 0, 0, 255))
        d = ImageDraw.Draw(im)
        BG.wall_grad(d, 0, 0, w, h, (150, 176, 214), (120, 146, 190))
        for x in range(0, w, 120):
            d.line([(x, 0), (x, h)], fill=(140, 166, 206), width=10)
        # Fenster (früh am Morgen)
        d.rectangle([1900, 260, 2500, 860], fill=(255, 214, 160), outline=OUT, width=10)
        d.line([(2200, 260), (2200, 860)], fill=OUT, width=10)
        d.line([(1900, 560), (2500, 560)], fill=OUT, width=10)
        d.rectangle([1860, 230, 1950, 900], fill=(200, 60, 60), outline=OUT, width=5)
        d.rectangle([2450, 230, 2540, 900], fill=(200, 60, 60), outline=OUT, width=5)
        # Poster (Oktagon)
        d.rectangle([700, 300, 1150, 900], fill=(30, 30, 36), outline=OUT, width=8)
        pts = [(925 + math.cos(a / 8 * 2 * math.pi + math.pi / 8) * 170,
                600 + math.sin(a / 8 * 2 * math.pi + math.pi / 8) * 170) for a in range(8)]
        d.polygon(pts, outline=(220, 40, 40), width=12)
        d.rectangle([0, 1560, w, h], fill=(240, 240, 240))
        return E.pyramid(tx(im))
    return static("bwall", mk)


def bed_front():
    def mk():
        im = Image.new("RGBA", (820, 330), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([0, 0, 820, 330], radius=20, fill=(140, 96, 60), outline=OUT, width=8)
        d.rectangle([20, 20, 800, 120], fill=(70, 120, 200), outline=OUT, width=6)
        return tx(im)
    return static("bedf", mk)


def bed_top():
    def mk():
        im = Image.new("RGBA", (820, 350), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, 820, 350], fill=(70, 120, 200), outline=OUT, width=6)
        for x in range(40, 820, 80):
            d.line([(x, 0), (x, 350)], fill=(90, 140, 220), width=10)
        d.rounded_rectangle([20, 30, 230, 320], radius=40, fill=(245, 245, 250), outline=OUT, width=6)
        return tx(im)
    return static("bedt", mk)


def blanket_tex():
    def mk():
        im = Image.new("RGBA", (560, 220), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([0, 10, 560, 210], radius=80, fill=(80, 130, 210), outline=OUT, width=8)
        for x in range(60, 560, 90):
            d.line([(x, 20), (x, 200)], fill=(100, 150, 230), width=12)
        return tx(im)
    return static("blanket", mk)


def ring_tex(n):
    def mk():
        im = Image.new("RGBA", (260, 260), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        for k, r in enumerate((60, 95, 130)):
            d.arc([130 - r, 130 - r, 130 + r, 130 + r], 200, 250, fill=(255, 255, 255), width=12)
            d.arc([130 - r, 130 - r, 130 + r, 130 + r], 290, 340, fill=(255, 255, 255), width=12)
        return tx(im)
    return static("ring", mk)


def alarm_tex():
    def mk():
        im = Image.new("RGBA", (220, 230), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.ellipse([14, 0, 84, 70], fill=(230, 50, 50), outline=OUT, width=6)
        d.ellipse([136, 0, 206, 70], fill=(230, 50, 50), outline=OUT, width=6)
        d.ellipse([10, 30, 210, 222], fill=(230, 50, 50), outline=OUT, width=8)
        d.ellipse([38, 58, 182, 198], fill=(255, 255, 255), outline=OUT, width=5)
        d.line([(110, 128), (110, 78)], fill=OUT, width=8)
        d.line([(110, 128), (145, 140)], fill=OUT, width=8)
        return tx(im)
    return static("alarm", mk)


def ns_front():
    def mk():
        im = Image.new("RGBA", (260, 360), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, 260, 360], fill=(170, 120, 74), outline=OUT, width=7)
        d.rectangle([24, 40, 236, 150], outline=OUT, width=5)
        d.rectangle([24, 190, 236, 320], outline=OUT, width=5)
        return tx(im)
    return static("nsf", mk)


def ringing(T):
    for a, b in ((T_RING1, T_SN1), (T_SN1 + 0.4, T_SN2), (T_RING3, T_UP)):
        if a <= T < b:
            return True
    return False


def bed_cam(T):
    sway = math.sin(T * 0.6) * 0.02
    if T < T_SAGT - 0.2:
        k = ease_io(seg(T, T_BED, T_SAGT - 0.2))
        return Cam.orbit((-200, -420, 1650), lerp(1900, 1500, k), lerp(-0.35, -0.15, k) + sway, lerp(0.35, 0.22, k),
                         1100)
    if T < T_SN1 - 0.2:
        k = ease_out(seg(T, T_SAGT - 0.2, T_SAGT + 0.1), 3)
        return Cam.orbit((X_TP_B, -620, Z_TP_B), lerp(1500, 760, k) - 60 * seg(T, T_SAGT, T_SN1), lerp(-0.15, 0.3, k),
                         0.04, 1100)
    if T < T_UP - 0.2:
        k = ease_out(seg(T, T_SN1 - 0.2, T_SN1 + 0.1), 3)
        return Cam.orbit((lerp(X_TP_B, -450, k), lerp(-620, -420, k), lerp(Z_TP_B, 1620, k)),
                         lerp(760, 900, k) - 80 * seg(T, T_SN1, T_UP), lerp(0.3, -0.2, k), lerp(0.04, 0.3, k), 1100)
    k = ease_io(seg(T, T_UP - 0.2, T_UP + 0.5))
    k2 = seg(T, T_UP + 0.5, T_BUS)
    return Cam.orbit((lerp(-450, 0, k), lerp(-420, -480, k), lerp(1620, 1500, k)), lerp(900, 1500, k) + 120 * k2,
                     lerp(-0.2, 0.05, k) + sway, lerp(0.3, 0.08, k), 1100)


def sc_bed(T):
    cam = bed_cam(T)
    sc = new_scene(cam, (cam.to_cam((0, -400, 1600))[2], 6.0, 7.0))
    sc.planes.append(lambda b: E.plane(b, cam, bedroom_wall(), (-1600, -1700, ZR), (1, 0, 0), (0, 1, 0),
                                       dof=sc.dof))
    sc.planes.append(lambda b: E.plane(b, cam, KB.kitchen_floor(), (-1400, 0, ZR), (1, 0, 0), (0, 0, -1),
                                       dof=sc.dof))
    x0, x1, z0, z1 = BED
    box3d(sc, cam, x0, x1, BED_Y, 0, z0, z1, bed_front(), bed_top(), solid((120, 80, 50)), sc.coc(z0))
    # Nachttisch + Wecker
    box3d(sc, cam, X_NS - 120, X_NS + 120, -330, 0, 1560, 1760, ns_front(), solid((190, 140, 90)),
          solid((150, 100, 60)), sc.coc(1560))
    ring = ringing(T)
    shake = math.sin(T * 70) * 10 if ring else 0.0
    hit = 0.0
    for ts in (T_SN1, T_SN2):
        if ts <= T < ts + 0.3:
            hit = math.sin(seg(T, ts, ts + 0.3) * math.pi)
    prop(sc, alarm_tex(), (110, 222), (X_NS + shake, -330, 1640), scale=0.75 * (1 - 0.25 * hit), yaw=0.0,
         follow=0.0)
    # du: liegt im Bett, steht bei „Du stehst auf“ auf
    up = ease_io(seg(T, T_UP, T_UP + 0.6))
    arm = (lerp(15, 120, hit), lerp(-15, -40, hit))
    dp = BG.idle(T, 1, gaze=(1, -0.2) if up > 0.5 else (-1, 0), mouth="frown" if ring else ("grin" if up > 0.8 else "flat"),
                 brows="sad" if ring else "normal", blink=up < 0.3 and not ring, ra=(15, -15), la=arm)
    dx = lerp(-260, 420, up) if up < 1 else 420
    actor(sc, DU, dp, (lerp(230, -60, up), lerp(BED_Y + 40, 0, up), lerp(1640, 1330, up)), k=1.0,
          rot=lerp(88, 0, up), light=LT_WARM, name="du", shadow=0.0 if up < 0.5 else 0.45, thick=0 if up < 0.5 else 9)
    if up < 0.4:
        prop(sc, blanket_tex(), (280, 200), (-70, BED_Y + 30, 1560), scale=1.0, yaw=0.0, follow=0.0, zbias=-30)
    # Topuria
    talk = (T_SAGT + 0.3 <= T < 22.9 or T_ANG - 0.1 <= T < 28.9) and (T * 6) % 1 < 0.5
    show3 = T_R3 <= T < T_SN1
    tp = BG.idle(T, 6, gaze=(-1, 0.1), mouth="open" if talk else ("grin" if T > T_ANG else "smile"),
                 ra=(150, -160) if show3 else (15, -15), la=(15, -15))
    actor(sc, TOPU_C, tp, (X_TP_B, 0, Z_TP_B), k=1.0, light=LT_WARM, name="tp", shadow=0.5)
    buf = sc.render()
    lp, lz = cam.proj((600, -1150, ZR - 5))
    if lz > 50:
        E.glow(buf, lp[0], lp[1], 900 * cam.f / lz, (255, 200, 140), 0.4)
    if ring:
        p_, z_ = cam.proj((X_NS, -420, 1640))
        if z_ > 50:
            sz = 160 * cam.f / z_ * (1 + 0.1 * math.sin(T * 40))
            cs = [(p_[0] - sz, p_[1] - sz), (p_[0] + sz, p_[1] - sz), (p_[0] + sz, p_[1] + sz), (p_[0] - sz, p_[1] + sz)]
            E.warp(buf, ring_tex(0), np.array(cs, np.float32), 0.0, 0.9)
    if T < T_UP and not ring:
        for j in range(3):
            ph = (T * 0.7 + j / 3) % 1
            p_, z_ = cam.proj((-250 + 120 * ph, -600 - 400 * ph, 1600))
            if z_ > 50:
                sz = (30 + 40 * j) * cam.f / z_
                cs = [(p_[0] - sz, p_[1] - sz), (p_[0] + sz, p_[1] - sz), (p_[0] + sz, p_[1] + sz),
                      (p_[0] - sz, p_[1] + sz)]
                E.warp(buf, DC.zzz_tex(), np.array(cs, np.float32), 0.0, math.sin(ph * math.pi))
    stamp(buf, cam, "r3", "RUNDE 3", T, T_R3, T_SN1 - 0.1, fill=(255, 214, 50), bg=(30, 30, 36), dx=-200, dy=-560,
          w=560, rot=-6)
    stamp(buf, cam, "sn1", "SNOOZE", T, T_SN1, T_SN2 - 0.05, fill=(255, 255, 255), bg=(60, 90, 180), dx=0,
          dy=-560, rot=5)
    stamp(buf, cam, "sn2", "SNOOZE", T, T_SN2, T_RING3 - 0.1, fill=(255, 255, 255), bg=(60, 90, 180), dx=40,
          dy=-520, rot=-5)
    stamp(buf, cam, "w3", "WECKER 3", T, T_RING3, T_UP, fill=(255, 255, 255), bg=(200, 30, 40), dx=0, dy=-560,
          rot=4)
    stamp(buf, cam, "ang", "WIE ANGESAGT", T, T_ANG, T_BUS, fill=(255, 214, 50), bg=(30, 30, 36), dx=0, dy=-600,
          w=760, size=120, rot=-4)
    out = E.finish(buf, int(T * 30), warm=(0.05, 0.02, -0.02), bloom=0.25, bg=(240, 220, 180))
    if T < T_BED + 0.35:
        k = 1 - seg(T, T_BED, T_BED + 0.35)
        out = out + (1 - out) * k ** 1.5
    if T_UP <= T < T_UP + 0.08 or T_ANG <= T < T_ANG + 0.06:
        out = out + (1 - out) * 0.3
    if T > T_BUS - 0.3:
        out = E.hblur(out, 260 * seg(T, T_BUS - 0.3, T_BUS) ** 2)
    return out


# ================================================================== 3) Bushaltestelle: rotes Tuch
T_GONE0, T_GONE1, T_TUCH, T_SCHW, T_BREMS, T_BACK1, T_HALT, T_LIKE = 30.8, 32.6, 33.6, 35.0, 36.22, 38.38, 38.6, 40.0
Z_ROAD = 2050.0
X_DU_S, X_TP_S, Z_STOP = -380.0, 120.0, 1350.0


def bus_tex(flip):
    def mk():
        w, h = 1500, 640
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([0, 40, w, 560], radius=60, fill=(250, 200, 40), outline=OUT, width=10)
        d.rectangle([0, 420, w, 470], fill=(40, 40, 48))
        for k in range(6):
            x = 150 + k * 210
            d.rounded_rectangle([x, 110, x + 170, 300], radius=16, fill=(150, 210, 245), outline=OUT, width=6)
        d.rounded_rectangle([30, 110, 120, 400], radius=12, fill=(150, 210, 245), outline=OUT, width=6)
        d.rectangle([1390, 70, 1490, 120], fill=(40, 40, 48))
        d.text((1300, 60), "7", font=font("anton", 70), fill=(255, 255, 255))
        for x in (300, 1200):
            d.ellipse([x - 90, 460, x + 90, 640], fill=(30, 30, 34), outline=OUT, width=8)
            d.ellipse([x - 40, 510, x + 40, 590], fill=(150, 150, 160))
        a = im.transpose(Image.FLIP_LEFT_RIGHT) if flip else im
        return tx(a)
    return static(("bus", flip), mk)


def cloth_tex(ph):
    def mk():
        im = Image.new("RGBA", (420, 300), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        pts = []
        for i in range(21):
            x = 20 + i * 19
            pts.append((x, 40 + 20 * math.sin(i * 0.5 + ph)))
        for i in range(20, -1, -1):
            x = 20 + i * 19
            pts.append((x, 260 + 26 * math.sin(i * 0.45 + ph + 1)))
        d.polygon(pts, fill=(210, 20, 30), outline=OUT)
        d.line(pts + [pts[0]], fill=OUT, width=6)
        d.rectangle([0, 20, 30, 60], fill=(250, 214, 60), outline=OUT, width=4)
        return tx(im)
    return static(("cloth", ph), mk)


def stop_sign_tex():
    def mk():
        im = Image.new("RGBA", (200, 900), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rectangle([90, 120, 110, 900], fill=(120, 120, 130), outline=OUT, width=4)
        d.ellipse([10, 0, 190, 180], fill=(250, 214, 60), outline=OUT, width=8)
        d.ellipse([40, 30, 160, 150], fill=(30, 140, 70))
        d.text((74, 34), "H", font=font("anton", 96), fill=(250, 214, 60))
        return tx(im)
    return static("hstop", mk)


def bus_x(T):
    if T < T_GONE0:
        return -150.0, False
    if T < T_BREMS:
        k = seg(T, T_GONE0, T_GONE1)
        return -150.0 + 4200 * k ** 2, False
    k = ease_out(seg(T, T_BREMS, T_BACK1), 2.4)
    return lerp(4200, 150, k), True


def stop_cam(T):
    sway = math.sin(T * 0.6) * 0.02
    if T < T_TUCH - 0.2:
        k = ease_io(seg(T, T_BUS, T_GONE1))
        return Cam.orbit((lerp(0, 400, k), -450, 1500), lerp(2000, 2200, k), lerp(0.2, -0.15, k) + sway, 0.08, 1100)
    if T < T_BREMS - 0.2:
        k = ease_out(seg(T, T_TUCH - 0.2, T_TUCH + 0.1), 3)
        return Cam.orbit((X_TP_S + 80, -640, Z_STOP), lerp(2200, 850, k) - 80 * seg(T, T_TUCH, T_BREMS),
                         lerp(-0.15, -0.35, k), 0.03, 1100)
    k = ease_io(seg(T, T_BREMS - 0.2, T_BREMS + 0.5))
    k2 = seg(T, T_BREMS + 0.5, T_LIKE)
    return Cam.orbit((lerp(X_TP_S, 300, k), lerp(-640, -450, k), lerp(Z_STOP, 1600, k)),
                     lerp(850, 2100, k) + 100 * k2, lerp(-0.35, 0.3, k) + sway, lerp(0.03, 0.1, k), 1100)


def sc_stop(T):
    cam = stop_cam(T)
    sc = new_scene(cam, (cam.to_cam((0, -400, Z_STOP))[2], 6.0, 7.0))
    DC.yard_env(sc, cam)
    floor_quad(sc, cam, solid((70, 70, 80)), -6000, 6000, Z_ROAD - 380, Z_ROAD + 380, y=-1)
    floor_quad(sc, cam, solid((240, 240, 240)), -6000, 6000, Z_ROAD - 8, Z_ROAD + 8, y=-2)
    prop(sc, stop_sign_tex(), (100, 900), (-800, 0, 1550), scale=1.0, shadow=0.3, sw=120, yaw=0.0, follow=0.3)
    bx, flip = bus_x(T)
    halt = 0.0
    if T >= T_BACK1:
        halt = 0.05 * math.sin((T - T_BACK1) * 16) * math.exp(-(T - T_BACK1) * 4)
    prop(sc, bus_tex(flip), (750, 640), (bx, 0, Z_ROAD), scale=1.25, shadow=0.45, sw=1400, yaw=0.0, follow=0.0,
         thick=14)
    # du
    gone = T_GONE0 + 0.3 <= T < T_BACK1
    actor(sc, DU, BG.idle(T, 1, gaze=(1, 0) if not gone else (1, -0.1), mouth="frown" if gone else "grin",
                          brows="sad" if gone else "normal", la=(60, -100) if T_GONE0 < T < 32.2 else (6, -8)),
          (X_DU_S, 0, Z_STOP), k=1.0, light=LT_DAY, name="du")
    # Topuria mit rotem Tuch
    holds = T >= T_TUCH
    swing = 0.0
    if T_SCHW <= T < T_SCHW + 0.9:
        swing = math.sin(seg(T, T_SCHW, T_SCHW + 0.9) * math.pi)
    ra = (15, -15)
    if holds:
        r = ease_out(seg(T, T_TUCH, T_TUCH + 0.3), 2)
        ra = (lerp(15, 95, r) + 40 * swing, lerp(-15, -10, r) - 30 * swing)
    talk = False
    tp = BG.idle(T, 6, gaze=(1, -0.05), mouth="grin" if T > T_BACK1 else ("flat" if not holds else "smile"),
                 brows="normal", ra=ra, la=(15, -15))
    actor(sc, TOPU_C, tp, (X_TP_S, 0, Z_STOP), k=1.0, light=LT_DAY, name="tp", shadow=0.5)
    if holds:
        hp = sc.hands["tp"]["R"]
        ph = round((T * 6 + 4 * swing) % (2 * math.pi), 1)
        prop(sc, cloth_tex(ph), (10, 40), (hp[0], hp[1] - 10, hp[2] - 12), scale=0.95, zbias=-10, yaw=0.0,
             follow=0.0)
    buf = sc.render()
    if T_GONE0 < T < T_GONE1:
        p_, z_ = cam.proj((bx - 900, -250, Z_ROAD))
        if z_ > 50:
            E.glow(buf, p_[0], p_[1], 220, (200, 200, 200), 0.3 * seg(T, T_GONE0, T_GONE0 + 0.5))
    stamp(buf, cam, "weg", "WEG!", T, T_GONE1 - 0.3, T_TUCH - 0.1, fill=(255, 255, 255), bg=(200, 30, 40), dx=0,
          dy=-560, w=420, rot=-6)
    stamp(buf, cam, "ole", "OLÉ!", T, T_SCHW + 0.1, T_BREMS, fill=(255, 214, 50), bg=(200, 30, 40), dx=120,
          dy=-540, w=560, size=170, rot=6)
    stamp(buf, cam, "halt", "BITTE EINSTEIGEN", T, T_BACK1, T_LIKE, fill=(255, 214, 50), bg=(30, 30, 36), dx=0,
          dy=-620, w=840, size=110, rot=-3)
    out = E.finish(buf, int(T * 30), warm=(0.03, 0.015, -0.02), bloom=0.18, bg=(110, 170, 232))
    if T < T_BUS + 0.3:
        out = E.hblur(out, 260 * (1 - seg(T, T_BUS, T_BUS + 0.3)) ** 2)
    if T_BACK1 <= T < T_BACK1 + 0.4:
        a = 14 * (1 - seg(T, T_BACK1, T_BACK1 + 0.4))
        out = E.shift(out, math.sin(T * 80) * a, math.cos(T * 70) * a, 0, 1.0)
    if T > T_LIKE - 0.3:
        out = E.hblur(out, 260 * seg(T, T_LIKE - 0.3, T_LIKE) ** 2)
    return out


# ================================================================== 4) Like-Herz
T_PRESS, T_YARD = 42.56, 43.5


def sc_like(T):
    TR.T_LIKE, TR.T_PRESS, TR.T_YARD = T_LIKE, T_PRESS, T_YARD
    return TR.sc_like(T)


# ================================================================== 5) Schulhof: Countdown + Bananenschale
T_TYP0, T_TYP1, T_GRAB, T_WATCH, T_ICH, T_ZEHN, T_LACHT, T_NEUN, T_SLIP, T_LIE, T_GESAGT, T_GYM = \
    45.0, 46.1, 46.5, 48.0, 49.32, 50.78, 53.06, 54.22, 55.3, 55.95, 59.18, 61.0
X_DU_Y, Z_DU_Y = -380.0, 1330.0
X_TP_Y, Z_TP_Y = -760.0, 1420.0
X_TY, Z_TY = 60.0, 1340.0
X_BAN = 260.0
YC = [(-760, 2050), (-430, 2230), (420, 2350), (-1250, 1900), (900, 2100), (700, 2550)]


def banana_tex():
    def mk():
        im = Image.new("RGBA", (220, 120), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.pieslice([10, -60, 210, 120], 20, 160, fill=(250, 220, 60), outline=OUT, width=6)
        d.polygon([(40, 60), (10, 110), (60, 80)], fill=(250, 220, 60), outline=OUT)
        d.polygon([(180, 60), (215, 112), (160, 82)], fill=(250, 220, 60), outline=OUT)
        d.ellipse([100, 40, 120, 60], fill=(120, 90, 30))
        return tx(im)
    return static("banana", mk)


def timer_tex(n):
    def mk():
        im = Image.new("RGBA", (360, 360), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.ellipse([10, 10, 350, 350], fill=(30, 30, 36), outline=(255, 214, 50), width=16)
        s = str(n)
        f = font("anton", 200)
        d.text((180 - d.textlength(s, font=f) / 2, 40), s, font=f, fill=(255, 214, 50) if n > 0 else (255, 70, 60))
        return tx(im)
    return static(("timer", n), mk)


def count_n(T):
    """Countdown: 10..2 im Sekundentakt, dann Zeitsprung („9 Sekunden später“) auf 1, 0 beim Ausrutschen."""
    if T < T_ZEHN:
        return None
    if T < T_NEUN:
        return max(2, 10 - int(T - T_ZEHN))
    if T < T_SLIP:
        return max(1, 7 - int((T - T_NEUN) * 6))
    return 0


def typ_state(T):
    """(x, y, rot) des Typen."""
    if T < T_TYP0:
        return 1400.0, 0.0, 0.0
    if T < T_SLIP:
        k = ease_io(seg(T, T_TYP0, T_TYP1))
        x = lerp(1400.0, X_TY, k)
        x += 200 * ease_io(seg(T, 54.6, T_SLIP))      # lacht und tritt zurück – auf die Schale
        return x, 0.0, 0.0
    k = seg(T, T_SLIP, T_LIE)
    x = X_TY + 200 + 120 * k
    y = -420 * math.sin(k * math.pi) * (1 - 0.3 * k)
    rot = lerp(0, -100, ease_out(k, 2)) if k < 1 else -90
    return x, y, rot


def yard_cam(T):
    if T < T_TYP1:
        k = ease_out(seg(T, T_YARD, T_TYP1), 2.5)
        return Cam.orbit((-200, -350, 1350), lerp(2300, 1500, k), lerp(0.0, -0.1, k), lerp(0.45, 0.08, k), 1100)
    if T < T_WATCH - 0.2:
        k = ease_io(seg(T, T_TYP1, T_GRAB + 0.4))
        return Cam.orbit((lerp(-200, -100, k), -450, 1340), lerp(1500, 1100, k), lerp(-0.1, 0.2, k), 0.06, 1100)
    if T < T_LACHT - 0.2:
        k = ease_out(seg(T, T_WATCH - 0.2, T_WATCH + 0.1), 3)
        return Cam.orbit((X_TP_Y + 60, -640, Z_TP_Y), lerp(1100, 680, k) - 60 * seg(T, T_WATCH, T_LACHT),
                         lerp(0.2, -0.3, k), 0.03, 1100)
    if T < T_SLIP - 0.3:
        k = ease_out(seg(T, T_LACHT - 0.2, T_LACHT + 0.1), 3)
        return Cam.orbit((X_TY + 100, -600, Z_TY), lerp(680, 800, k), lerp(-0.3, 0.3, k), 0.04, 1100)
    if T < T_GESAGT - 0.2:
        k = ease_io(seg(T, T_SLIP - 0.3, T_SLIP + 0.2))
        return Cam.orbit((lerp(X_TY + 100, 330, k), lerp(-600, -250, k), Z_TY), lerp(800, 1250, k),
                         lerp(0.3, 0.15, k), lerp(0.04, 0.15, k), 1100)
    k = ease_out(seg(T, T_GESAGT - 0.2, T_GESAGT + 0.1), 3)
    k2 = seg(T, T_GESAGT, T_GYM)
    return Cam.orbit((lerp(330, X_TP_Y + 60, k), lerp(-250, -620, k), lerp(Z_TY, Z_TP_Y, k)),
                     lerp(1250, 700, k) + 60 * k2, lerp(0.15, -0.3, k), lerp(0.15, 0.03, k), 1100)


def sc_yard(T):
    cam = yard_cam(T)
    sc = new_scene(cam, (cam.to_cam((0, -400, 1350))[2], 6.0, 7.0))
    DC.yard_env(sc, cam)
    fell = T >= T_LIE
    for i, ((x, z), sp) in enumerate(zip(YC, KIDS + KIDS)):
        look = (1 if x < 300 else -1, 0)
        mood = "grin" if fell else "flat"
        jump = -25 * abs(math.sin(T * 7 + i)) if T_LIE < T < T_LIE + 1.8 else 0
        actor(sc, sp, BG.idle(T, 20 + i, mouth=mood, gaze=look), (x, jump, z), k=0.95, light=LT_DAY,
              name=f"kid{i}", follow=0.4, yaw=0.0)
    # Bananenschale
    prop(sc, banana_tex(), (110, 110), (X_BAN, 0, Z_TY + 40), scale=0.75, yaw=None, follow=0.0, zbias=-5)
    # du mit Pausenbrot
    grabbed = T_GRAB <= T < T_LIE + 0.4
    actor(sc, DU, BG.idle(T, 1, gaze=(1, 0), mouth="o" if grabbed else ("grin" if T > T_LIE + 0.5 else "flat"),
                          brows="raised" if grabbed else "normal", ra=(60, -100), la=(6, -8)),
          (X_DU_Y, 0, Z_DU_Y), k=1.0, light=LT_DAY, name="du")
    dh = sc.hands["du"]["R"]
    prop(sc, KB.brot_tex(), (80, 60), (dh[0], dh[1] - 20, dh[2] - 10), scale=0.9, zbias=-8)
    # Topuria: Blick auf die Uhr, Ansage
    watch = T_WATCH <= T < T_LACHT
    talk = (T_ICH <= T < 52.9 or 57.8 <= T < 58.6 or T_GESAGT <= T < 60.3) and (T * 6) % 1 < 0.5
    la = (100, -140) if watch else (15, -15)
    tp = BG.idle(T, 6, gaze=(1, 0.05) if not watch else (0.3, 0.5), mouth="open" if talk else
                 ("grin" if T > T_LIE else "flat"), brows="normal", ra=(15, -15), la=la)
    actor(sc, TOPU_C, tp, (X_TP_Y, 0, Z_TP_Y), k=1.0, light=LT_DAY, name="tp", shadow=0.55)
    # der Typ
    bx, by, brot = typ_state(T)
    laugh = T_LACHT <= T < 54.4
    lying = T >= T_LIE
    pp = BG.idle(T, 8, gaze=(-1, 0.1) if not lying else (0, -0.3),
                 mouth="open" if (laugh and (T * 7) % 1 < 0.5) else ("o" if T >= T_SLIP else
                                                                      ("teeth" if T < T_LACHT else "grin")),
                 brows="angry" if T < T_LACHT else ("raised" if T >= T_SLIP else "normal"),
                 la=(60, -60) if laugh else ((70, -40) if T_GRAB <= T < T_WATCH else (6, -8)),
                 ra=(160, -20) if T >= T_SLIP else (6, -8),
                 walk=(T * 2.6) % 1 if (T_TYP0 < T < T_TYP1 or 54.6 < T < T_SLIP) else 0,
                 blink=False if T >= T_SLIP else BG.blink(T, 8))
    bsq = 0.06 * math.sin(T * 30) if laugh else 0.0
    actor(sc, BULLY, pp, (bx, by - (60 if lying else 0), Z_TY), k=1.0, rot=brot, light=LT_DAY, name="typ",
          shadow=0.5 if not lying else 0.3, thick=9.0 if not lying else 0, squash=bsq)
    buf = sc.render()
    if T_LIE <= T < T_LIE + 1.0:
        age = T - T_LIE
        p_, z_ = cam.proj((bx, -100, Z_TY))
        if z_ > 50:
            g = np.zeros((H, W, 3), np.float32)
            for j in range(3):
                rr = int(30 + 900 * ease_out(seg(age, j * 0.08, 0.7 + j * 0.08), 2))
                cv2.ellipse(g, (int(p_[0]), int(p_[1])), (rr, rr // 3), 0, 0, 360, (1, 1, 1), 8)
            buf[..., :3] += cv2.GaussianBlur(g, (0, 0), 3) * 0.3 * (1 - seg(age, 0.1, 0.9))
    n = count_n(T)
    if n is not None and T < T_LIE + 0.8:
        k = ease_out(seg(T, T_ZEHN, T_ZEHN + 0.25), 2.5)
        pulse = 1 + 0.08 * math.exp(-((T - T_ZEHN) % 1) * 8)
        sign_overlay(buf, cam, timer_tex(n), 1.0, 300, -560, 130 * k * pulse, 1.0)
    stamp(buf, cam, "9s", "9 SEK. SPÄTER", T, T_NEUN, T_SLIP - 0.05, fill=(255, 255, 255), bg=(60, 90, 180), dx=-120,
          dy=-560, w=700, size=110, rot=-4)
    stamp(buf, cam, "gesagt", "ICH HAB'S DIR GESAGT", T, T_GESAGT, T_GYM, fill=(255, 214, 50), bg=(30, 30, 36),
          dx=0, dy=-600, w=880, size=100, rot=-3)
    out = E.finish(buf, int(T * 30), warm=(0.03, 0.015, -0.02), bloom=0.18, bg=(110, 170, 232))
    if T < T_YARD + 0.3:
        k = 1 - seg(T, T_YARD, T_YARD + 0.3)
        out = E.zoom_blur(out, 0.3 * k * k)
    if T_NEUN <= T < T_NEUN + 0.3:
        out = E.hblur(out, 200 * (1 - seg(T, T_NEUN, T_NEUN + 0.3)))
    if T_LIE <= T < T_LIE + 0.06:
        out = out + (1 - out) * 0.3
    if T_LIE <= T < T_LIE + 0.5:
        a = 20 * (1 - seg(T, T_LIE, T_LIE + 0.5))
        out = E.shift(out, math.sin(T * 90) * a, math.cos(T * 77) * a, 0, 1.02)
    if T > T_GYM - 0.3:
        out = E.hblur(out, 260 * seg(T, T_GYM - 0.3, T_GYM) ** 2)
    return out


# ================================================================== 6) Turnhalle: Völkerball 12/12
T_ALLEIN, T_SAGT_V, T_THR0, T_THR1, T_EINS, T_GURT, T_HALL = 63.06, 65.8, 68.86, 71.0, 72.76, 73.68, 75.0
ZG = KB.ZG
X_TP_G, Z_TP_G = -150.0, 1250.0
TARGETS = [(-1000 + (i % 6) * 400 + (i // 6) * 200, 1900 + (i // 6) * 250) for i in range(12)]
TH = [T_THR0 + i * (T_THR1 - T_THR0) / 11 for i in range(12)]
FLY = 0.28


def num_tex(n):
    def mk():
        im = Image.new("RGBA", (160, 160), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.ellipse([6, 6, 154, 154], fill=(255, 214, 50), outline=OUT, width=8)
        s = str(n)
        f = font("anton", 96)
        d.text((80 - d.textlength(s, font=f) / 2, 12), s, font=f, fill=(30, 30, 36))
        return tx(im)
    return static(("num", n), mk)


def score_tex(n):
    def mk():
        im = Image.new("RGBA", (520, 220), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([6, 6, 514, 214], radius=30, fill=(30, 30, 36), outline=(255, 214, 50), width=10)
        s = f"{n}/12"
        f = font("anton", 150)
        d.text((260 - d.textlength(s, font=f) / 2, 14), s, font=f, fill=(255, 214, 50) if n < 12 else (90, 230, 110))
        return tx(im)
    return static(("score", n), mk)


def note_tex():
    def mk():
        im = Image.new("RGBA", (420, 300), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rectangle([10, 10, 410, 290], fill=(250, 250, 245), outline=OUT, width=8)
        d.text((40, 30), "NOTE", font=font("anton", 70), fill=(30, 30, 36))
        d.text((250, 0), "1", font=font("anton", 260), fill=(210, 30, 40))
        return tx(im)
    return static("note1", mk)


def gym_cam(T):
    if T < T_ALLEIN - 0.2:
        k = ease_out(seg(T, T_GYM, T_ALLEIN - 0.2), 2.5)
        return Cam.orbit((0, -450, 1600), lerp(2300, 1700, k), lerp(-0.3, 0.0, k), lerp(0.3, 0.12, k), 1100)
    if T < T_SAGT_V - 0.2:
        k = ease_io(seg(T, T_ALLEIN - 0.2, T_ALLEIN + 0.4))
        return Cam.orbit((lerp(0, X_TP_G, k), -480, lerp(1600, 1300, k)), lerp(1700, 1100, k), lerp(0.0, 0.5, k),
                         lerp(0.12, 0.08, k), 1100)
    if T < T_THR0 - 0.2:
        k = ease_io(seg(T, T_SAGT_V - 0.2, T_SAGT_V + 0.4))
        return Cam.orbit((lerp(X_TP_G, 0, k), lerp(-480, -500, k), lerp(1300, 1700, k)), lerp(1100, 1300, k),
                         lerp(0.5, 0.0, k), lerp(0.08, 0.28, k), 1100)
    if T < T_EINS - 0.2:
        k = ease_io(seg(T, T_THR0 - 0.2, T_THR0 + 0.3))
        return Cam.orbit((0, -500, 1700), lerp(1300, 1600, k) + 100 * seg(T, T_THR0, T_EINS), lerp(0.0, -0.08, k),
                         lerp(0.28, 0.2, k), 1100)
    k = ease_out(seg(T, T_EINS - 0.2, T_EINS + 0.1), 3)
    k2 = seg(T, T_EINS, T_HALL)
    return Cam.orbit((lerp(0, X_TP_G - 150, k), lerp(-500, -560, k), lerp(1700, Z_TP_G, k)),
                     lerp(1700, 950, k) - 80 * k2, lerp(-0.08, 0.15, k), lerp(0.2, 0.04, k), 1100)


def sc_gym(T):
    cam = gym_cam(T)
    sc = new_scene(cam, (cam.to_cam((0, -400, 1500))[2], 6.0, 7.0))
    gw = KB.gym_wall(False)
    sc.planes.append(lambda b: E.plane(b, cam, gw, (-1600, -1700, ZG), (1, 0, 0), (0, 1, 0), dof=sc.dof))
    sc.planes.append(lambda b: E.plane(b, cam, KB.gym_floor(), (-1600, 0, ZG), (1, 0, 0), (0, 0, -1), dof=sc.dof))
    kids = KIDS * 3
    for i, (x, z) in enumerate(TARGETS):
        hit = T >= TH[i] + FLY
        k = seg(T, TH[i] + FLY, TH[i] + FLY + 0.35)
        rot = lerp(0, 88 if i % 2 else -88, ease_out(k, 2)) if hit else 0.0
        y = -160 * math.sin(k * math.pi) if hit else 0.0
        mood = "o" if (T > T_THR0 and not hit) else ("frown" if hit else "flat")
        actor(sc, kids[i], BG.idle(T, 90 + i, gaze=(0, 0.1), mouth=mood, brows="raised" if T > T_THR0 else "normal",
                                   blink=False if hit else BG.blink(T, 90 + i)),
              (x, y - (40 if k >= 1 else 0), z), k=0.92, rot=rot, light=LT_DAY, name=f"t{i}",
              shadow=0.35 if not hit else 0.2, thick=9.0 if not hit else 0)
    # Lehrer am Rand
    tp_ = BG.idle(T, 7, gaze=(1, 0), mouth="open" if (T_EINS - 1.4 <= T < T_GURT + 0.6 and (T * 6) % 1 < 0.5)
                  else ("o" if T_THR0 < T < T_EINS - 1.4 else "smile"),
                  brows="raised" if T_THR0 < T < T_EINS else "normal",
                  ra=(150, -120) if T >= T_EINS else (6, -8), la=(40, -90))
    actor(sc, TEACH, tp_, (-900, 0, 1350), k=1.0, light=LT_DAY, name="teach", shadow=0.5)
    # du
    actor(sc, DU, BG.idle(T, 1, gaze=(1, -0.1), mouth="grin" if T > T_THR1 else "o" if T > T_THR0 else "flat"),
          (-550, 0, 1150), k=1.0, light=LT_DAY, name="du")
    # Topuria wirft
    cur = None
    for i, t0 in enumerate(TH):
        if t0 - 0.12 <= T < t0 + 0.08:
            cur = i
    ra = (60, -80) if T_SAGT_V <= T < T_THR0 else (15, -15)
    if T_THR0 - 0.3 <= T < T_THR1 + 0.3:
        ph = min(((T - T_THR0 + 0.12) % ((T_THR1 - T_THR0) / 11)) / ((T_THR1 - T_THR0) / 11), 1)
        ra = (lerp(140, 70, ph), lerp(-130, 0, ph))
    if T >= T_GURT:
        ra = (lerp(15, 160, ease_out(seg(T, T_GURT, T_GURT + 0.4))), -30)
    talk = (T_SAGT_V <= T < 68.4) and (T * 6) % 1 < 0.5
    gp = BG.idle(T, 6, gaze=(0.2, -0.2), mouth="open" if talk else ("grin" if T > T_THR1 else "flat"), ra=ra,
                 la=(160, -30) if T >= T_GURT else (15, -15))
    actor(sc, TOPU, gp, (X_TP_G, 0, Z_TP_G), k=1.0, light=LT_DAY, name="tp", shadow=0.55,
          yaw=0.0 if T_THR0 - 0.3 < T < T_THR1 + 0.3 else None)
    hp = sc.hands["tp"]["R"]
    # fliegende Bälle
    for i, t0 in enumerate(TH):
        if t0 <= T < t0 + FLY:
            k = seg(T, t0, t0 + FLY)
            x, z = TARGETS[i]
            p0 = np.array(hp)
            p1 = np.array([x, -700, z])
            bp = p0 + (p1 - p0) * k + np.array([0, -200 * math.sin(k * math.pi), 0])
            prop(sc, KB.ball_tex((220, 40, 50)), (60, 60), tuple(bp), scale=1.1, zbias=-8)
    if T_SAGT_V - 0.5 <= T < T_THR0 + 0.2 or (T < TH[0]):
        if T > T_ALLEIN:
            prop(sc, KB.ball_tex((220, 40, 50)), (60, 60), (hp[0], hp[1] - 30, hp[2] - 10), scale=1.1, zbias=-8)
    if T >= T_GURT:
        lp = sc.hands["tp"]["L"]
        prop(sc, KB.belt_tex(), (210, 100), (lp[0] + 150, lp[1] - 20, lp[2] - 10), scale=1.0, zbias=-10, yaw=0.0,
             follow=0.0)
    buf = sc.render()
    # Nummern über den Köpfen bei „Er sagt vorher, wen er trifft“
    for i, (x, z) in enumerate(TARGETS):
        t0 = T_SAGT_V + 0.15 + i * 0.17
        if t0 <= T < TH[i] + FLY + 0.1:
            k = ease_out(seg(T, t0, t0 + 0.2), 2.5)
            p_, z_ = cam.proj((x, -1150, z))
            if z_ > 50:
                sz = 70 * cam.f / z_ * k * 1.6
                cs = [(p_[0] - sz, p_[1] - sz), (p_[0] + sz, p_[1] - sz), (p_[0] + sz, p_[1] + sz),
                      (p_[0] - sz, p_[1] + sz)]
                E.warp(buf, num_tex(i + 1), np.array(cs, np.float32), 0.0, 1.0)
        if TH[i] + FLY <= T < TH[i] + FLY + 0.5:
            p_, z_ = cam.proj((x, -700, z))
            if z_ > 50:
                E.glow(buf, p_[0], p_[1], 200, (255, 240, 200), 0.8 * (1 - seg(T, TH[i] + FLY, TH[i] + FLY + 0.5)))
    if T_THR0 <= T < T_EINS:
        n = sum(1 for t0 in TH if T >= t0 + FLY)
        k = ease_out(seg(T, T_THR0, T_THR0 + 0.25), 2.5)
        sign_overlay(buf, cam, score_tex(n), 1.0, 0, -600, 200 * k, 0.42)
    if T_EINS <= T < T_HALL:
        k = ease_out(seg(T, T_EINS, T_EINS + 0.25), 2.5)
        sign_overlay(buf, cam, note_tex(), 1.0, -230, -560, 170 * k, 0.71)
    stamp(buf, cam, "allein", "1 GEGEN ALLE", T, T_ALLEIN, T_SAGT_V - 0.1, fill=(255, 214, 50), bg=(30, 30, 36),
          dx=0, dy=-600, w=700, size=120, rot=-4)
    out = E.finish(buf, int(T * 30), warm=(0.03, 0.015, -0.015), bloom=0.2, bg=(220, 210, 190))
    if T < T_GYM + 0.3:
        out = E.hblur(out, 260 * (1 - seg(T, T_GYM, T_GYM + 0.3)) ** 2)
    for t0 in TH:
        if t0 + FLY <= T < t0 + FLY + 0.15:
            a = 10 * (1 - seg(T, t0 + FLY, t0 + FLY + 0.15))
            out = E.shift(out, math.sin(T * 90) * a, math.cos(T * 77) * a, 0, 1.0)
    if T_GURT <= T < T_GURT + 0.08:
        out = out + (1 - out) * 0.3
    if T > T_HALL - 0.3:
        out = E.hblur(out, 260 * seg(T, T_HALL - 0.3, T_HALL) ** 2)
    return out


# ================================================================== 7) Flur am Abend: Conor ruft an + Abspann
T_MOM_IN, T_WIE, T_RING, T_RAN, T_AUF, T_END = 75.2, 78.38, 81.14, 83.94, 85.34, 86.34
ZH = DC.ZH
X_DOOR0, X_DOOR1 = DC.X_DOOR0, DC.X_DOOR1
X_MOM_H, Z_MOM_H = -330.0, 1150.0
X_TP_H, Z_TP_H = 60.0, 1080.0
X_DU_H, Z_DU_H = -620.0, 1060.0


def ended_tex():
    def mk():
        im = Image.new("RGBA", (360, 600), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([6, 6, 354, 594], radius=50, fill=(24, 24, 28), outline=OUT, width=8)
        d.rounded_rectangle([26, 40, 334, 556], radius=30, fill=(90, 90, 100))
        f = TR.fit_font(d, "CONOR", 80, 290)
        d.text((180 - d.textlength("CONOR", font=f) / 2, 150), "CONOR", font=f, fill=(255, 255, 255))
        f2 = font("mont", 40)
        for j, s in enumerate(("Anruf", "beendet")):
            d.text((180 - d.textlength(s, font=f2) / 2, 290 + j * 50), s, font=f2, fill=(255, 120, 110))
        return tx(im)
    return static("ended", mk)


def hall_cam(T):
    if T < 76.4:
        k = ease_io(seg(T, T_HALL, 76.4))
        return Cam.orbit((lerp(250, 0, k), -450, 1250), lerp(1500, 1300, k), lerp(0.3, 0.1, k), 0.04, 1100)
    if T < T_WIE - 0.3:
        k = ease_io(seg(T, 76.4, 76.9))
        return Cam.orbit((lerp(0, X_MOM_H + 60, k), lerp(-450, -470, k), lerp(1250, Z_MOM_H, k)),
                         lerp(1300, 850, k), lerp(0.1, -0.2, k), 0.04, 1100)
    if T < T_RING - 0.2:
        k = ease_out(seg(T, T_WIE - 0.3, T_WIE), 3)
        return Cam.orbit((lerp(X_MOM_H + 60, X_TP_H, k), lerp(-470, -540, k), lerp(Z_MOM_H, Z_TP_H, k)),
                         lerp(850, 700, k) - 80 * seg(T, T_WIE, T_RING), lerp(-0.2, 0.05, k), 0.03, 1100)
    if T < T_END:
        k = ease_io(seg(T, T_RING - 0.2, T_RING + 0.4))
        return Cam.orbit((X_TP_H, lerp(-540, -620, k), Z_TP_H), lerp(700, 620, k) - 60 * seg(T, T_RING, T_END),
                         lerp(0.05, 0.3, k), 0.03, 1100)
    k = ease_io(seg(T, T_END, T_END + 1.6))
    return Cam.orbit((lerp(X_TP_H, 0, k), lerp(-620, -470, k), lerp(Z_TP_H, 1150, k)), lerp(620, 1350, k),
                     lerp(0.3, 0.08, k), 0.05, 1100)


def sc_hall(T):
    cam = hall_cam(T)
    sc = new_scene(cam, (cam.to_cam((0, -400, Z_TP_H))[2], 6.0, 7.0))
    sc.planes.append(lambda b: E.quad3d(b, cam, DC.outside_tex(), [(X_DOOR0 - 300, -1000, ZH + 500),
                                                                   (X_DOOR1 + 300, -1000, ZH + 500),
                                                                   (X_DOOR1 + 300, 100, ZH + 500),
                                                                   (X_DOOR0 - 300, 100, ZH + 500)], 3))
    zw = cam.to_cam(((X_DOOR0 + X_DOOR1) / 2, -400, ZH))[2]
    sc.add(zw, lambda b: E.quad3d(b, cam, DC.hall_wall2(), [(-1500, -BG.FLOOR_H, ZH), (900, -BG.FLOOR_H, ZH),
                                                            (900, 0, ZH), (-1500, 0, ZH)], sc.coc(ZH)))
    sc.planes.append(lambda b: E.plane(b, cam, DC.hall_floor(), (-1500, 0, ZH), (1, 0, 0), (0, 0, -1), dof=sc.dof))
    a = ease_io(seg(T, 75.1, 75.6)) * 1.45 * (1 - ease_io(seg(T, 76.1, 76.5)))
    hx = X_DOOR1
    fx_, fz_ = hx - 240 * math.cos(a), ZH - 240 * math.sin(a)
    sc.add(zw - 120 * math.sin(a), lambda b: E.quad3d(b, cam, DC.door_tex2(), [(fx_, -860, fz_), (hx, -860, ZH),
                                                                                (hx, 0, ZH), (fx_, 0, fz_)]))
    if T >= T_MOM_IN - 0.1:
        k = ease_io(seg(T, T_MOM_IN, 76.4))
        mx, mz = lerp(480, X_MOM_H, k), lerp(ZH + 200, Z_MOM_H, k)
        talk = (75.4 <= T < 78.0) and (T * 6) % 1 < 0.5
        mp = BG.idle(T, 5, gaze=(1, -0.2) if T > 76.4 else (0, 0),
                     mouth="open" if talk else ("o" if T > T_AUF else "smile"), brows="raised" if T > T_AUF else "normal",
                     walk=(T * 2) % 1 if k < 1 else 0, la=(30, -20), ra=(6, -8))
        actor(sc, MOM, mp, (mx, 0, mz), k=1.0, light=LT_WARM, name="mom", shadow=0.45)
        hp = sc.hands["mom"]["L"]
        prop(sc, DC.bag_tex(), (80, 40), (hp[0], hp[1], hp[2] - 6), scale=0.9, zbias=-3)
    actor(sc, DU, BG.idle(T, 1, gaze=(1, 0), mouth="grin" if T > T_AUF + 0.3 else ("o" if T > T_RING else "flat"),
                          brows="raised" if T_RING < T < T_AUF + 0.3 else "normal"),
          (X_DU_H, 0, Z_DU_H), k=1.0, light=LT_WARM, name="du")
    phone_up = T >= T_RAN
    ra = (15, -15)
    if T_RING <= T < T_RAN:
        ra = (60, -90)
    if phone_up:
        r = ease_out(seg(T, T_RAN, T_RAN + 0.3), 2)
        ra = (lerp(60, 150, r), lerp(-90, -150, r))
        if T >= T_AUF + 0.6:
            r2 = ease_io(seg(T, T_AUF + 0.6, T_AUF + 1.0))
            ra = (lerp(150, 60, r2), lerp(-150, -90, r2))
    talk = (T_WIE <= T < 80.6) and (T * 6) % 1 < 0.5
    ip = BG.idle(T, 6, gaze=(-1, 0) if T < T_WIE - 0.3 else (0, 0.1), brows="raised" if T_AUF <= T < T_AUF + 1.2
                 else "normal", mouth="open" if talk else ("o" if T_AUF <= T < T_AUF + 0.8 else
                                                           ("grin" if T > T_AUF + 0.8 else "smile")),
                 ra=ra, la=(15, -15))
    actor(sc, TOPU_C, ip, (X_TP_H, 0, Z_TP_H), k=1.0, light=LT_WARM, name="tp", shadow=0.5)
    if T >= T_RING:
        hp = sc.hands["tp"]["R"]
        shake = math.sin(T * 60) * 8 if T < T_RAN else 0.0
        prop(sc, D.phone_tex(True), (20, 35), (hp[0] + shake, hp[1] - 10, hp[2] - 10), scale=1.4, zbias=-8)
    buf = sc.render()
    lp, lz = cam.proj((-1500 + 300 + 800, -BG.FLOOR_H + 340, ZH - 5))
    if lz > 50:
        E.glow(buf, lp[0], lp[1], 1000 * cam.f / lz, (255, 200, 120), 0.4)
    stamp(buf, cam, "wie", "WIE VORHERGESAGT", T, T_WIE + 1.3, T_RING - 0.1, fill=(255, 214, 50), bg=(30, 30, 36),
          dx=0, dy=-600, w=820, size=110, rot=-4)
    if T_RING <= T < T_AUF:
        k = ease_out(seg(T, T_RING, T_RING + 0.25), 2.5)
        sign_overlay(buf, cam, call_tex("CONOR MCGREGOR", (40, 140, 70)), 1.0, 260 + math.sin(T * 50) * 6 *
                     (T < T_RAN), -420, 170 * k, 1.67)
    if T_AUF <= T < T_END + 0.3:
        sign_overlay(buf, cam, ended_tex(), 1 - seg(T, T_END, T_END + 0.3), 260, -420, 170, 1.67)
    stamp(buf, cam, "aufg", "AUFGELEGT", T, T_AUF + 0.15, T_END, fill=(255, 255, 255), bg=(200, 30, 40), dx=-120,
          dy=-640, w=640, rot=-6)
    rr = cam.R.T @ np.array([1.0, 0, 0])
    uu = cam.R.T @ np.array([0, 1.0, 0])
    if T >= T_END:
        for j, (kind, t0) in enumerate((("save", T_END + 0.05), ("share", 88.44))):
            if T >= t0:
                k = ease_out(seg(T, t0, t0 + 0.45), 2.5)
                th = (1 - k) * 4 * math.pi + 0.25 * math.sin((T - t0) * 2)
                c = cam.C + cam.fwd() * 1000 + rr * (-190 if j == 0 else 190) + uu * -560
                coin(buf, cam, DC.icon_tex(kind), DC.icon_tex(kind), c, 300 * k, th, depth=40, edge=(150, 150, 160))
    out = E.finish(buf, int(T * 30), warm=(0.05, 0.02, -0.02), bloom=0.25, bg=(60, 40, 50))
    if T < T_HALL + 0.3:
        out = E.hblur(out, 260 * (1 - seg(T, T_HALL, T_HALL + 0.3)) ** 2)
    if T_AUF <= T < T_AUF + 0.25:
        out = E.zoom_blur(out, 0.15 * (1 - seg(T, T_AUF, T_AUF + 0.25)))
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

    def whistle(d=0.5):
        x = tt(d)
        f = 2900 + 120 * np.sign(np.sin(2 * np.pi * 30 * x))
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.18 * np.minimum(1, x * 30) * np.minimum(1, (d - x) * 10)

    def alarm(d):
        x = tt(d)
        am = 0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 8 * x))
        return (np.sign(np.sin(2 * np.pi * 1900 * x)) * 0.5 + np.sin(2 * np.pi * 950 * x) * 0.5) * am * 0.09 * \
            np.minimum(1, (d - x) * 10)

    def ring(d):
        x = tt(d)
        am = (np.sin(2 * np.pi * 0.9 * x) > 0).astype(float)
        return (np.sin(2 * np.pi * 880 * x) + 0.6 * np.sin(2 * np.pi * 1100 * x)) * am * 0.12

    def slam():
        p_, t_ = A.punch(), KS.thud()
        m = max(len(p_), len(t_))
        return np.pad(p_, (0, m - len(p_))) * 0.8 + np.pad(t_, (0, m - len(t_))) * 0.6

    # --- Roulette: Ticks beim Durchlaufen der Plätze
    last = 0
    t = 0.0
    while t < T_TP + 0.1:
        pp = int(math.floor(wheel_p(t) + 0.5))
        if pp != last:
            add(A.tick(), t, 0.5)
            last = pp
        t += 1 / 600
    add(sweep(200, 700, 4.5, 0.06), 0.3)
    for t0 in (T_CONOR, T_KH):
        add(tone(520, 0.3, 0.3, 6), t0)
    add(slam(), T_ZEIT, 0.8)
    add(slam(), T_FAST, 0.8)
    add(KS.heartbeat(2, 80, 0.5), T_TP0)
    add(A.boom(36, 1.6), T_TP, 0.9)
    add(ding(), T_TP + 0.05, 0.8)
    add(sparkle(), T_TP, 1.0)
    add(A.whoosh(0.3), T_MATA, 0.4)
    add(slam(), T_HALLE, 0.7)
    add(slam(), T_UFC, 0.7)
    for j in range(2):
        add(sparkle(), T_UFC + 1.2 + j * 0.25, 0.6)
    add(A.whoosh(0.5), R_END - 0.45, 0.8)
    # --- Schlafzimmer
    for a, b in ((T_RING1, T_SN1), (T_SN1 + 0.4, T_SN2), (T_RING3, T_UP)):
        add(alarm(b - a), a, 1.0)
    for ts in (T_SN1, T_SN2):
        add(KS.thud(), ts, 0.6)
    add(slam(), T_R3, 0.6)
    add(A.whoosh(0.3), T_UP, 0.5)
    add(ding(), T_ANG, 0.6)
    add(A.whoosh(0.35), T_BUS - 0.25, 0.7)
    # --- Bushaltestelle
    x = tt(T_LIKE - T_BUS)
    env = np.zeros(len(x))
    for i in range(len(x)):
        pass
    bxs = np.array([bus_x(T_BUS + i / 100)[0] for i in range(int((T_LIKE - T_BUS) * 100))])
    dist = np.abs(bxs) / 4200
    vol = np.repeat(np.clip(1 - dist, 0, 1), SR // 100)[:len(x)]
    env[:len(vol)] = vol
    add(KS.lowpass(A.noise(len(x)), 160) * (0.15 + 0.9 * env) * 1.1, T_BUS)
    add(sweep(160, 90, 1.6, 0.15), T_GONE0)
    add(A.whoosh(0.4), T_TUCH, 0.5)
    add(A.whoosh(0.5), T_SCHW, 0.7)
    add(slam(), T_SCHW + 0.1, 0.5)
    add(KS.lowpass(A.noise(int(0.9 * SR)), 4000) * np.exp(-tt(0.9) * 2) * 0.25, T_BREMS)
    add(sweep(1200, 900, 0.7, 0.1), T_BACK1 - 0.6)
    add(KS.lowpass(A.noise(int(0.45 * SR)), 3000) * np.exp(-tt(0.45) * 6) * 0.35, T_BACK1 + 0.1)
    add(ding(), T_BACK1, 0.6)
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
    steps(T_TYP0, T_TYP1, 0.27, 0.5)
    add(A.whoosh(0.25), T_GRAB, 0.4)
    add(A.whoosh(0.25), T_WATCH, 0.3)
    for j in range(int(T_NEUN - T_ZEHN) + 1):
        add(A.tick(), T_ZEHN + j, 0.8)
    for j in range(6):
        add(A.tick(), T_NEUN + j * 0.17, 0.6)
    add(sweep(300, 1800, 0.3, 0.1), T_NEUN)
    add(sweep(900, 2200, 0.35, 0.15), T_SLIP)
    add(A.whoosh(0.3), T_SLIP, 0.6)
    add(slam(), T_LIE, 1.0)
    add(A.boom(40, 1.2), T_LIE, 0.6)
    add(ding(), T_GESAGT, 0.5)
    add(A.whoosh(0.35), T_GYM - 0.25, 0.7)
    # --- Turnhalle
    add(whistle(0.6), T_GYM + 0.3, 1.0)
    add(slam(), T_ALLEIN, 0.5)
    for i in range(12):
        add(pop(), T_SAGT_V + 0.15 + i * 0.17, 0.35)
        add(A.whoosh(0.2), TH[i], 0.4)
        add(KS.thud(), TH[i] + FLY, 0.7)
        add(tone(700 + i * 60, 0.12, 0.15, 12), TH[i] + FLY)
    add(ding(), T_THR1 + FLY, 0.7)
    add(sparkle(), T_EINS, 0.7)
    add(sparkle(), T_GURT, 0.9)
    add(ding(), T_GURT, 0.5)
    add(A.whoosh(0.35), T_HALL - 0.25, 0.7)
    # --- Flur + Abspann
    add(sweep(260, 420, 0.5, 0.08), 75.1)
    steps(T_MOM_IN, 76.4, 0.27, 0.4)
    add(ding(), T_WIE + 1.3, 0.4)
    add(ring(T_RAN - T_RING), T_RING, 1.0)
    add(pop(), T_RAN, 0.6)
    add(tone(480, 0.25, 0.25, 4), T_AUF)
    add(tone(380, 0.35, 0.25, 4), T_AUF + 0.25)
    add(slam(), T_AUF + 0.15, 0.6)
    for k, f in enumerate((392, 370, 349, 330)):
        add(wah(f, 0.25), T_AUF + 0.4 + k * 0.25, 0.7)
    for t0 in (T_END + 0.05, 88.44):
        add(pop(), t0, 0.9)
        add(A.whoosh(0.35), t0, 0.4)
    # --- Musik
    mus = A.music(TOTAL)
    xx = np.arange(n) / SR
    g = np.full(n, 0.42)
    for a, b, gg in ((T_TP0, T_TP, 0.22), (T_RING1, T_UP, 0.25), (T_SLIP, T_LIE + 0.6, 0.18),
                     (T_RING, T_END, 0.22)):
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
    (T_BED, "bed", sc_bed),
    (T_BUS, "stop", sc_stop),
    (T_LIKE, "like", sc_like),
    (T_YARD, "yard", sc_yard),
    (T_GYM, "gym", sc_gym),
    (T_HALL, "hall", sc_hall),
]
RED_WORDS = {"bodyguard", "zeit.", "fast.", "topuria.", "matador,", "halle", "saale.", "gewichtsklassen.",
             "wecker", "drei", "snooze,", "snooze.", "angesagt.", "weg.", "rotes", "tuch", "bus", "dir.", "like",
             "passiert,", "pausenbrot.", "uhr.", "zehn", "boden.", "lacht.", "neun", "bananenschale", "gesagt.",
             "völkerball.", "klasse.", "zwölf", "treffer.", "eins", "gürtel.", "vorhergesagt.", "mcgregor.",
             "auf.", "speicher", "braucht."}
FIX = {"Glücksrat": "Glücksrad", "Habib?": "Khabib?", "Connor": "Conor", "Elia": "Ilia", "Topuria?": "Topuria:",
       "hat": "Hat", "Mutter,": "Mutter:", "Schule?": "Schule?", "sagt,": "sagt:", "gesagt?": "gesagt.",
       "vorher": "vorher-", "seine": "seiner", "Folgt": "Folg"}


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
    nums = {"7": "Sieben", "3": "drei", "10": "zehn", "9": "Neun", "1": "Eins", "2": "zwei"}
    out = []
    for i, w in enumerate(merged):
        s = FIX.get(w["w"], w["w"])
        if s == "vorher-" and i + 1 < len(merged) and merged[i + 1]["w"].startswith("gesagt"):
            s = "vorher"
        s = nums.get(s, s)
        out.append({"w": s, "t0": w["s"], "t1": w["e"], "red": s.lower() in RED_WORDS or
                    s.lower().rstrip(".,!?:") + "." in RED_WORDS})
    return out


GROUPS = None


def caption_y(name, T):
    return {"roulette": 650}.get(name, 1380)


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
