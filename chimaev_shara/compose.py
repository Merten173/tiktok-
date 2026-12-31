"""„Einer beschützt dich, einer ist hinter dir her“ – Shara Bullet (Bodyguard) vs. Khamzat Chimaev. Parodie.
3D-Look wie Topuria/Chimaev (look3d, Papiertheater).

  python compose.py <work> <frames> [--frames t1,t2] [--jobs N]
  python compose.py <work> --audio

Die Stimme (75 s) bekommt Spannungspausen an den Szenenwechseln und einen Endscreen (-> ~82 s),
damit das Video bei 1,3x noch über einer Minute liegt. Alle Zeiten unten sind Stimm-Zeiten, nt() rechnet um.
"""
import math
import os
import subprocess
import sys
import wave
from multiprocessing import Pool

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")

def _load(name, path):
    import importlib.util
    sys.path.insert(0, os.path.dirname(path))
    sp = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(sp)
    sys.modules[name] = m
    sp.loader.exec_module(m)
    return m


K = _load("kzcompose", os.path.join(ROOT, "khamzat_chimaev", "compose.py"))

TP3, DM, E, C, P = K.TP3, K.DM, K.E, K.C, K.P
from engine import W, H, clamp, lerp, seg, ease_out, ease_io, Cam  # noqa: E402

FPS = 30
OUT, YEL, GRN, RED, DARK = K.OUT, K.YEL, K.GRN, K.RED, K.DARK
font, stamp, counter, paste_c, fit_font = K.font, K.stamp, K.counter, K.paste_c, K.fit_font
fighter, actor, prop, new_scene, static, tx, floor_quad = (TP3.fighter, TP3.actor, TP3.prop, TP3.new_scene,
                                                         TP3.static, TP3.tx, TP3.floor_quad)
grade, lens, sc_octa, oct_cam, ZO = TP3.grade, TP3.lens, TP3.sc_octa, TP3.oct_cam, TP3.ZO

# ------------------------------------------------------------------ Pausen
VOICE_LEN = 75.08
PADS = [(13.40, 1.2), (21.55, 1.0), (36.45, 1.2), (53.20, 1.2), (61.45, 1.0)]
TAIL = 1.4
TOTAL = round(VOICE_LEN + sum(d for _, d in PADS) + TAIL, 2)


def nt(t):
    return t + sum(d for at, d in PADS if t >= at)


# ------------------------------------------------------------------ Figuren (Parodie)
KZ = K.KZ
SHARA = P.spec(skin=(226, 188, 156), hair="short", hair_col=(70, 46, 30), beard="trim", beard_col=(70, 46, 30),
               top="bare", bottom="fightshorts", bottom_col=(245, 245, 245), band_col=(210, 170, 40),
               height=1.85, build=0.92, mouth="flat", eyes="grey_r", name="shara")
DU = P.spec(skin=(232, 194, 164), hair="short", hair_col=(96, 64, 40), top="hoodie", top_col=(50, 110, 200),
            bottom="pants", bottom_col=(40, 42, 56), shoes=(240, 240, 240), height=1.68, mouth="smile", name="du")

# ------------------------------------------------------------------ Zeiten (Stimme)
V = dict(EINER=0.0, ANDERE=1.54, BODY=3.80, SHARA=5.52, UND=7.34, KZ=9.0, BRU=10.74, TAG=11.66,
         LIKE=13.86, BLEIB=16.98, ABEND=18.58, UHR7=22.04, ECKE=24.36, SPRINT=26.04, DREHT=27.66, PLOTZ=29.34,
         BREMST=31.34, SCHAUT=32.56, GEHT=33.52, S10=35.10, MITTAG=36.96, DOENER=38.54, SCHLANGE=39.42,
         HANDY=41.46, HAT=43.86, HEBT=45.44, TRAEGT=46.42, HOLT=48.48, WEG=50.06, S11=51.68, ABENDS=53.58,
         KLING=55.74, TUER=56.68, BEREIT=58.54, AUF=59.78, DA=62.10, NEUER=63.72, FUER=65.32, NICHT=66.12,
         WISSEN=67.52, KLASSE=68.88, WEN=71.44, KOMM=73.66)
T = {k: nt(v) for k, v in V.items()}

SHOTS = [(0.0, "intro"), (T["BODY"], "shara"), (T["UND"], "kz"), (T["BRU"], "tag"), (T["LIKE"], "cta"),
         (T["UHR7"], "schule"), (T["MITTAG"] - 0.6, "doener"), (T["ABENDS"] - 0.6, "home"), (T["WEN"], "end")]


def shot_at(t):
    cur = SHOTS[0]
    for s in SHOTS:
        if t >= s[0]:
            cur = s
    return cur


def walkp(t, speed=1.6, **kw):
    d = dict(walk=(t * speed) % 1 + 1e-3, gaze=(1, 0))
    d.update(kw)
    return d


# ================================================================== Kulissen
def _street_day():
    w, h = 8000, 2600
    im = Image.new("RGBA", (w, h), (150, 190, 230, 255))
    d = ImageDraw.Draw(im)
    for y in range(0, 1000, 8):
        c = int(lerp(130, 215, y / 1000))
        d.rectangle([0, y, w, y + 8], fill=(c - 30, c, 245))
    rng = np.random.default_rng(9)
    cols = [(220, 200, 170), (200, 130, 100), (230, 220, 210), (190, 170, 140)]
    x = 0
    while x < w:
        bw = int(rng.uniform(600, 900))
        top = int(rng.uniform(450, 800))
        if 3300 < x + bw / 2 < 4700:            # Schule in der Mitte
            bw, top = 1500, 380
            d.rectangle([x, top, x + bw, 2300], fill=(236, 214, 160, 255), outline=OUT, width=8)
            d.rectangle([x + 450, top + 90, x + 1050, top + 300], fill=(30, 90, 160, 255), outline=OUT, width=6)
            f = font("anton", 150)
            d.text((x + 750 - d.textlength("SCHULE", font=f) / 2, top + 100), "SCHULE", font=f,
                   fill=(255, 255, 255, 255))
            for wx in range(x + 80, x + bw - 140, 180):
                for wy in range(top + 400, 1950, 300):
                    d.rectangle([wx, wy, wx + 110, wy + 170], fill=(90, 120, 160, 255), outline=(250, 250, 250, 255),
                                width=6)
            d.rectangle([x + 620, 1900, x + 880, 2300], fill=(120, 70, 40, 255), outline=OUT, width=6)
        else:
            col = cols[int(rng.integers(0, len(cols)))]
            d.rectangle([x, top, x + bw, 2300], fill=col + (255,), outline=OUT, width=6)
            for wx in range(x + 70, x + bw - 110, 170):
                for wy in range(top + 90, 2050, 270):
                    d.rectangle([wx, wy, wx + 95, wy + 150], fill=(70, 90, 120, 255), outline=(250, 250, 250, 255),
                                width=6)
        x += bw + 12
    d.rectangle([0, 2300, w, h], fill=(110, 110, 116, 255))
    return im


def _corner():
    im = Image.new("RGBA", (700, 2500), (180, 90, 70, 255))
    d = ImageDraw.Draw(im)
    for y in range(0, 2500, 70):
        off = 0 if (y // 70) % 2 else 60
        for x in range(-off, 700, 120):
            d.rectangle([x, y, x + 116, y + 66], fill=(176, 84, 62, 255), outline=(130, 60, 46, 255), width=4)
    d.rectangle([0, 0, 699, 2499], outline=OUT, width=10)
    d.rectangle([0, 0, 40, 2500], fill=(140, 64, 50, 255))
    return im


def _shop():
    w, h = 8000, 3000
    im = Image.new("RGBA", (w, h), (236, 226, 206, 255))
    d = ImageDraw.Draw(im)
    for y in range(1500, h, 90):
        for x in range(0, w, 90):
            d.rectangle([x, y, x + 88, y + 88], fill=(250, 250, 248, 255), outline=(200, 200, 200, 255), width=3)
    # Menütafel
    d.rounded_rectangle([2700, 250, 5300, 1100], radius=30, fill=(30, 30, 36, 255), outline=OUT, width=10)
    f, f2 = font("anton", 200), font("anton", 110)
    d.text((4000 - d.textlength("DÖNER", font=f) / 2, 300), "DÖNER", font=f, fill=(255, 210, 60, 255))
    for i, (n, pr) in enumerate((("DÖNER", "7,50"), ("DÜRÜM", "8,00"), ("AYRAN", "2,00"))):
        d.text((2900 + i * 820, 650), n, font=f2, fill=(255, 255, 255, 255))
        d.text((2950 + i * 820, 800), pr, font=f2, fill=(255, 120, 80, 255))
    # Spieß
    d.rectangle([1500, 600, 1540, 1700], fill=(150, 150, 160, 255))
    d.polygon([(1330, 700), (1710, 700), (1640, 1550), (1400, 1550)], fill=(170, 100, 50, 255), outline=OUT)
    for y in range(760, 1500, 60):
        d.line([(1380, y), (1660, y + 10)], fill=(130, 70, 34, 255), width=10)
    # Theke
    d.rectangle([0, 1650, w, 2200], fill=(160, 40, 40, 255), outline=OUT, width=8)
    d.rectangle([0, 1640, w, 1700], fill=(200, 200, 205, 255))
    d.rectangle([0, 2200, w, h], fill=(190, 186, 180, 255))
    return im


def _tiles():
    im = Image.new("RGBA", (512, 512), (200, 196, 190, 255))
    d = ImageDraw.Draw(im)
    for y in range(0, 512, 128):
        for x in range(0, 512, 128):
            d.rectangle([x, y, x + 126, y + 126], outline=(160, 156, 150, 255), width=4)
    return im


DOOR_X0, DOOR_W, DOOR_H, ROOM_Z = 450, 760, 2100, 3000


def _room():
    w, h = 8000, 3000
    im = Image.new("RGBA", (w, h), (70, 74, 110, 255))
    d = ImageDraw.Draw(im)
    for x in range(0, w, 160):
        d.rectangle([x, 0, x + 80, h], fill=(76, 80, 118, 255))
    # Fenster mit Mond
    d.rectangle([1200, 600, 2400, 1600], fill=(20, 26, 60, 255), outline=OUT, width=14)
    d.ellipse([1900, 750, 2150, 1000], fill=(250, 240, 200, 255))
    d.line([(1800, 600), (1800, 1600)], fill=OUT, width=12)
    d.line([(1200, 1100), (2400, 1100)], fill=OUT, width=12)
    # Bild
    d.rectangle([2900, 900, 3500, 1300], fill=(230, 200, 120, 255), outline=OUT, width=10)
    # Türöffnung (dunkler Flur)
    x0 = DOOR_X0 + 4000
    d.rectangle([x0 - 40, h - DOOR_H - 40, x0 + DOOR_W + 40, h], fill=(230, 226, 214, 255), outline=OUT, width=8)
    d.rectangle([x0, h - DOOR_H, x0 + DOOR_W, h], fill=(26, 24, 30, 255))
    d.rectangle([0, h - 120, w, h], fill=(220, 216, 204, 255))
    return im


def _door():
    im = Image.new("RGBA", (380, 1050), (150, 96, 56, 255))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 379, 1049], outline=OUT, width=10)
    for y0 in (80, 560):
        d.rectangle([50, y0, 330, y0 + 400], outline=(120, 74, 40, 255), width=10)
    d.ellipse([300, 520, 340, 560], fill=(230, 200, 80, 255), outline=OUT, width=4)
    return im


def _sofa():
    im = Image.new("RGBA", (1400, 700), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 100, 1400, 600], radius=60, fill=(170, 60, 60, 255), outline=OUT, width=10)
    d.rounded_rectangle([120, 300, 1280, 560], radius=40, fill=(190, 76, 72, 255), outline=OUT, width=8)
    for x in (80, 1260):
        d.rectangle([x, 600, x + 60, 700], fill=(60, 40, 30, 255))
    return im


def _wood():
    return TP3._wood()


# ================================================================== Szenen
def sc_intro(t):
    k = ease_io(seg(t, 0, T["BODY"]))
    cam = Cam.orbit((0, -800, 2200), lerp(2600, 1500, k), lerp(-0.2, 0.15, k), 0.06, 1150)
    sc = new_scene(cam, (cam.to_cam((0, -800, 2200))[2], 5.0, 6.0))
    sc.planes.append(lambda b: E.plane(b, cam, static("streetday", lambda: E.pyramid(tx(_street_day()))),
                                       (-9000, -2600, 3600), (2.25, 0, 0), (0, 1, 0), dof=sc.dof))
    pv = static("pave_pyr", lambda: E.pyramid(tx(TP3._pave())))
    sc.planes.append(lambda b: E.plane(b, cam, pv, (-8000, 0, -2000), (32, 0, 0), (0, 0, 32), dof=sc.dof))
    look = (-1, 0) if t < T["ANDERE"] else (1, 0)
    fighter(sc, DU, t, 0, 2200, 11, dict(mouth="o" if t >= T["ANDERE"] else "smile", brows="raised", gaze=look))
    buf = sc.render()
    return grade(buf, t, warm=(-0.03, -0.01, 0.04), cool=(-0.03, 0.0, 0.08), sat=0.7, vig=0.75) * 0.75


def sc_shara(t):
    cam = oct_cam(t, T["BODY"], target=(0, -950, ZO), d0=2300, d1=1500, yaw0=-0.4, yaw1=0.15, p0=0.05, p1=0.04,
                  dur=3.6)
    b = math.sin(t * 5)
    pose = dict(ra=(110 + 10 * b, -120), la=(100 - 10 * b, -110), mouth="grin", brows="normal", gaze=(0, 0))
    buf = sc_octa(t, SHARA, None, cam, pose, None, xa=0, lights=[(0, ZO, (230, 240, 255), 1.3)])
    return grade(buf, t, warm=(0.0, 0.02, 0.03))


def sc_kz(t):
    cam = oct_cam(t, T["UND"], target=(0, -950, ZO), d0=2300, d1=1400, yaw0=0.4, yaw1=-0.15, p0=0.05, p1=0.04,
                  dur=3.4)
    pose = dict(ra=(110, -120), la=(100, -110), mouth="teeth", brows="angry", gaze=(0, 0))
    buf = sc_octa(t, KZ, None, cam, pose, None, xa=0, lights=[(0, ZO, (255, 120, 90), 1.4)])
    return grade(buf, t, warm=(0.08, -0.01, -0.03))


def street_scene(t, cam, cast, corner=True, dark=False):
    sc = new_scene(cam, (cam.to_cam((0, -800, 2200))[2], 5.0, 6.0))
    sc.planes.append(lambda b: E.plane(b, cam, static("streetday", lambda: E.pyramid(tx(_street_day()))),
                                       (-9000, -2600, 3600), (2.25, 0, 0), (0, 1, 0), dof=sc.dof))
    pv = static("pave_pyr", lambda: E.pyramid(tx(TP3._pave())))
    sc.planes.append(lambda b: E.plane(b, cam, pv, (-8000, 0, -2000), (32, 0, 0), (0, 0, 32), dof=sc.dof))
    if corner:
        prop(sc, static("corner", lambda: tx(_corner())), (0, 2500), (700, 0, 1950), scale=1.0, yaw=0.0,
             follow=0.0, shadow=0.0)
    for c in cast:
        c(sc)
    buf = sc.render()
    if dark:
        return grade(buf, t, warm=(-0.03, -0.01, 0.04), cool=(-0.03, 0.0, 0.08), sat=0.7, vig=0.75) * 0.8
    return lens(grade(buf, t, warm=(0.05, 0.02, -0.02), cool=(0.0, 0.0, 0.03), bloom=0.3, vig=0.45), [], ca=0.6)


def sc_tag(t):
    k = ease_io(seg(t, T["BRU"], T["LIKE"]))
    cam = Cam.orbit((80, -820, 2200), lerp(2300, 2000, k), 0.0, 0.06, 1150)
    cast = [lambda sc: fighter(sc, DU, t, 0, 2200, 11, dict(mouth="o", brows="sad", gaze=(0, 0.2))),
            lambda sc: fighter(sc, SHARA, t, -540, 2200, 12, dict(mouth="grin", gaze=(1, 0), ra=(120, -130),
                                                                  la=(110, -120))),
            lambda sc: fighter(sc, KZ, t, 820, 2300, 13, dict(mouth="teeth", brows="angry", gaze=(-1, 0)))]
    return street_scene(t, cam, cast, corner=False, dark=True)


def sc_cta(t):
    k = ease_io(seg(t, T["LIKE"], T["UHR7"]))
    cam = Cam.orbit((0, -900, 2200), lerp(1700, 1400, k), lerp(-0.2, 0.2, k), 0.05, 1150)
    cast = [lambda sc: fighter(sc, DU, t, 180, 2200, 11, dict(mouth="smile", gaze=(-1, 0))),
            lambda sc: fighter(sc, SHARA, t, -260, 2200, 12, dict(mouth="grin", gaze=(1, 0), la=(30, -20),
                                                                  ra=(150, -170)))]
    return street_scene(t, cam, cast, corner=False)


def sc_schule(t):
    # Kamera: Totale, beim Bremsen näher
    k1 = ease_io(seg(t, T["SPRINT"], T["PLOTZ"]))
    k2 = ease_io(seg(t, T["BREMST"] - 0.3, T["BREMST"] + 0.6)) * (1 - ease_io(seg(t, T["GEHT"] + 0.4, T["S10"])))
    cam = Cam.orbit((lerp(-150, 50, k1), -850, 2200), lerp(1950, 1500, k2), lerp(-0.12, 0.06, k1), 0.05, 1150)
    # DU läuft zur Schule und bleibt bei der Ecke stehen
    xd = lerp(-1400, -470, ease_io(seg(t, T["UHR7"], T["ECKE"] + 0.6)))
    du_walk = t < T["ECKE"] + 0.6
    du_pose = walkp(t) if du_walk else dict(mouth="o" if t >= T["SPRINT"] else "smile",
                                            brows="raised" if t >= T["SPRINT"] else "normal", gaze=(1, 0))
    # Chimaev: wartet hinter der Ecke, sprintet, bremst, schaut, geht
    if t < T["ECKE"]:
        xk = 1000
    elif t < T["SPRINT"]:
        xk = lerp(1000, 640, ease_out(seg(t, T["ECKE"] + 0.4, T["ECKE"] + 1.0)))
    elif t < T["BREMST"]:
        xk = lerp(640, 230, ease_io(seg(t, T["SPRINT"] + 0.4, T["BREMST"])))
    elif t < T["GEHT"]:
        xk = 230
    else:
        xk = lerp(230, 1600, ease_io(seg(t, T["GEHT"] + 0.3, T["S10"] + 0.8)))
    if T["SPRINT"] + 0.3 <= t < T["BREMST"]:
        kz_pose, kz_rot = walkp(t, 3.2, mouth="teeth", brows="angry", gaze=(-1, 0), ra=(60, -40), la=(60, -40)), -8
    elif T["BREMST"] <= t < T["GEHT"]:
        b = ease_out(seg(t, T["BREMST"], T["BREMST"] + 0.25))
        kz_pose = dict(mouth="o" if t < T["SCHAUT"] else "flat", brows="raised" if t < T["SCHAUT"] else "angry",
                       gaze=(-1, 0), ra=(40, -20), la=(40, -20))
        kz_rot = 10 * b * (1 - seg(t, T["BREMST"] + 0.3, T["BREMST"] + 0.8))
    elif t >= T["GEHT"]:
        kz_pose, kz_rot = walkp(t, 1.4, mouth="flat", brows="sad", gaze=(1, 0)), 0
    else:
        kz_pose, kz_rot = dict(mouth="teeth", brows="angry", gaze=(-1, 0)), 0
    # Shara: folgt dir, dreht sich und steht plötzlich dazwischen
    spin = seg(t, T["DREHT"], T["PLOTZ"] - 0.2)
    if t < T["DREHT"]:
        xs = xd - 420
        sh_pose = walkp(t) if du_walk else dict(mouth="smile", gaze=(1, 0))
    else:
        xs = lerp(-860, -130, ease_io(seg(t, T["DREHT"] + 0.4, T["PLOTZ"] - 0.2)))
        sh_pose = dict(ra=(110, -120), la=(100, -110), mouth="grin" if t >= T["SCHAUT"] else "flat", brows="angry",
                       gaze=(1, 0))
    yaw = 2 * math.pi * ease_io(spin) if 0 < spin < 1 else 0.0
    cast = [lambda sc: fighter(sc, DU, t, xd, 2250, 11, du_pose),
            lambda sc: fighter(sc, KZ, t, xk, 2200, 13, kz_pose, rot=kz_rot),
            lambda sc: fighter(sc, SHARA, t, xs, 2150, 12, sh_pose, yaw=yaw)]
    out = street_scene(t, cam, cast)
    if 0 < spin < 1:                              # Bewegungsunschärfe beim Drehen
        out = E.zoom_blur(out, 0.04 * math.sin(spin * math.pi)) if hasattr(E, "zoom_blur") else out
    return out


def shop_scene(t, cam, cast):
    sc = new_scene(cam, (cam.to_cam((0, -800, 2200))[2], 5.0, 6.0))
    sc.planes.append(lambda b: E.plane(b, cam, static("shop", lambda: E.pyramid(tx(_shop()))),
                                       (-4000, -3000, 3000), (1, 0, 0), (0, 1, 0), dof=sc.dof))
    floor_quad(sc, cam, static("shoptiles", lambda: tx(_tiles())), -3500, 3500, 1500, 3000)
    for c in cast:
        c(sc)
    buf = sc.render()
    return lens(grade(buf, t, warm=(0.06, 0.03, -0.02), cool=(0.0, 0.0, 0.02), bloom=0.32, vig=0.5), [], ca=0.6)


def sc_doener(t):
    k = ease_io(seg(t, T["MITTAG"], T["HAT"]))
    kc = ease_io(seg(t, T["HAT"], T["HEBT"] + 0.3)) * (1 - ease_io(seg(t, T["HOLT"], T["WEG"])))
    cam = Cam.orbit((lerp(-60, 60, kc), -850, 2200), lerp(lerp(1750, 1550, k), 1400, kc), lerp(0.15, -0.1, k), 0.05,
                    1150)
    has = t >= T["DOENER"]
    # DU an der Theke, Döner in der Hand
    xd, lift = -120, 0.0
    du_pose = dict(mouth="grin", gaze=(1, 0), ra=(70, -60), props=("doener_R",) if has else ())
    if t < T["DOENER"]:
        du_pose = dict(mouth="smile", gaze=(0, -0.2))
    xk = 480
    kz_pose = dict(mouth="flat", brows="normal", gaze=(-1, 0))
    if t >= T["SCHLANGE"]:
        kz_pose = dict(mouth="grin", brows="angry", gaze=(-1, 0))
    if t >= T["HAT"]:
        xk = lerp(480, 140, ease_out(seg(t, T["HAT"], T["HAT"] + 0.5)))
        kz_pose = dict(mouth="teeth", brows="angry", gaze=(-1, 0), ra=(100, -40), la=(100, -40))
        du_pose = dict(du_pose, mouth="o", brows="raised", gaze=(1, 0))
    if t >= T["HEBT"]:
        up = ease_out(seg(t, T["HEBT"], T["HEBT"] + 0.4))
        lift = 480 * up
        xd = lerp(-120, xk - 90, up)
        kz_pose = dict(mouth="grin", brows="angry", gaze=(-1, 0), ra=(170, -170), la=(170, -170))
        du_pose = dict(mouth="o", brows="raised", gaze=(0, 0.3), ra=(150, -150), la=(150, -150),
                       props=("doener_R",), walk=(t * 2.4) % 1 + 1e-3)
    if t >= T["TRAEGT"]:
        go = ease_io(seg(t, T["TRAEGT"], T["HOLT"] - 0.2))
        xk = lerp(140, 2600, go)
        xd = xk - 90
        kz_pose = dict(kz_pose, walk=(t * 1.8) % 1 + 1e-3)
    back = t >= T["HOLT"] + 0.5
    if back:                                       # Shara bringt dich zurück, ohne Döner
        kb = ease_io(seg(t, T["HOLT"] + 0.5, T["WEG"] - 0.1))
        xd, lift = lerp(2400, -120, kb), 0.0
        du_pose = (walkp(t, gaze=(-1, 0)) if kb < 1 else dict(mouth="sad", brows="sad", gaze=(0, 0.3)))
        if t >= T["WEG"]:
            du_pose = dict(mouth="sad", brows="sad", gaze=(0, 0.4), ra=(40, -20), la=(40, -20))
    # Shara: Handy
    xs = -500
    sh_pose = dict(mouth="smile", gaze=(1, 0))
    if T["HANDY"] <= t < T["HOLT"]:
        sh_pose = dict(mouth="smile", gaze=(0.3, 0.6), ra=(120, -20), props=("phone_R",))
    if T["HOLT"] <= t < T["HOLT"] + 0.5:
        sh_pose = dict(mouth="o", brows="angry", gaze=(1, 0))
        xs = lerp(-500, 2600, seg(t, T["HOLT"], T["HOLT"] + 0.5))
    if back:
        kb = ease_io(seg(t, T["HOLT"] + 0.5, T["WEG"] - 0.1))
        xs = lerp(2800, -500, kb)
        sh_pose = walkp(t, gaze=(-1, 0), mouth="flat", brows="angry") if kb < 1 else dict(mouth="flat", gaze=(1, 0))
    cast = [lambda sc: fighter(sc, SHARA, t, xs, 2150, 12, sh_pose)]
    if not (T["HOLT"] - 0.2 <= t < T["HOLT"] + 0.5):
        if lift > 0:
            cast.append(lambda sc: actor(sc, DU, TP3.BG.idle(t, 11, **du_pose), (xd, -lift, 2190),
                                         light=TP3.LT_WARM, name="du", shadow=0.3, yaw=0.0, follow=0.85,
                                         rot=-80 * min(1, lift / 480)))
        else:
            cast.append(lambda sc: fighter(sc, DU, t, xd, 2250, 11, du_pose))
    if t < T["HOLT"]:
        cast.append(lambda sc: fighter(sc, KZ, t, xk, 2260, 13, kz_pose))
    return shop_scene(t, cam, cast)


def _door_draw(sc, cam, ang):
    hx, z = DOOR_X0, ROOM_Z - 10
    c, s = math.cos(ang), math.sin(ang)
    corners = [(hx, -DOOR_H, z), (hx + DOOR_W * c, -DOOR_H, z - DOOR_W * s), (hx + DOOR_W * c, 0, z - DOOR_W * s),
               (hx, 0, z)]
    tex = static("door", lambda: tx(_door()))
    _, zc = cam.proj((hx + DOOR_W * c / 2, -1000, z - DOOR_W * s / 2))
    sc.add(zc, lambda b: E.quad3d(b, cam, tex, corners, 0))


def sc_home(t):
    k = ease_io(seg(t, T["ABENDS"], T["AUF"]))
    kd = ease_io(seg(t, T["AUF"], T["DA"]))
    cam = Cam.orbit((lerp(-50, 180, kd), -900, 2300), lerp(lerp(2100, 1900, k), 1850, kd), lerp(-0.15, 0.1, k),
                    0.05, 1150)
    sc = new_scene(cam, (cam.to_cam((0, -800, 2300))[2], 5.0, 6.0))
    sc.planes.append(lambda b: E.plane(b, cam, static("room", lambda: E.pyramid(tx(_room()))),
                                       (-4000, -3000, ROOM_Z), (1, 0, 0), (0, 1, 0), dof=sc.dof))
    floor_quad(sc, cam, static("woodf", lambda: tx(_wood())), -3500, 3500, 1500, ROOM_Z)
    prop(sc, static("sofa", lambda: tx(_sofa())), (700, 700), (-1500, 0, 2750), scale=1.0, yaw=0.0, follow=0.0,
         shadow=0.3)
    ang = 1.52 * ease_io(seg(t, T["AUF"] + 0.1, T["DA"] - 0.1))
    _door_draw(sc, cam, ang)
    # DU
    du_pose = dict(mouth="smile", gaze=(1, 0))
    if t >= T["KLING"]:
        du_pose = dict(mouth="o", brows="raised", gaze=(1, 0))
    if t >= T["NEUER"]:
        du_pose = dict(mouth="grin", gaze=(1, 0))
    if t >= T["NICHT"]:
        du_pose = dict(mouth="o", brows="raised", gaze=(1, 0))
    fighter(sc, DU, t, -560, 2350, 11, du_pose)
    # Shara geht vor die Tür
    xs = lerp(-1100, 220, ease_io(seg(t, T["TUER"], T["BEREIT"])))
    if t < T["TUER"]:
        sh_pose = dict(mouth="flat", gaze=(1, 0))
    elif t < T["BEREIT"]:
        sh_pose = walkp(t, mouth="flat", brows="angry")
    elif t < T["DA"]:
        sh_pose = dict(ra=(110, -120), la=(100, -110), mouth="flat", brows="angry", gaze=(1, 0))
    else:
        sh_pose = dict(mouth="o", brows="raised", gaze=(1, 0), ra=(30, -20), la=(30, -20))
    fighter(sc, SHARA, t, xs, 2300, 12, sh_pose)
    if t >= T["DA"] - 0.05:
        kz_pose = dict(mouth="grin", brows="normal", gaze=(-1, 0), ra=(80, -40), props=("doener_R",)
                       if t >= T["NEUER"] - 0.3 else ())
        if t >= T["NICHT"]:
            kz_pose = dict(kz_pose, mouth="smile", brows="raised")
        fighter(sc, KZ, t, DOOR_X0 + DOOR_W / 2 + 30, ROOM_Z - 140, 13, kz_pose)
    buf = sc.render()
    lamp, _ = cam.proj((-1500, -1900, 2700))
    E.glow(buf, lamp[0], lamp[1], 300, (255, 200, 130), 0.5)
    if t >= T["AUF"] + 0.2:                        # Licht aus dem Flur
        p, _ = cam.proj((DOOR_X0 + DOOR_W / 2, -1100, ROOM_Z))
        E.glow(buf, p[0], p[1], 420, (255, 230, 180), 0.6 * seg(t, T["AUF"] + 0.2, T["DA"]))
    return grade(buf, t, warm=(0.04, 0.0, -0.01), cool=(-0.03, 0.0, 0.08), sat=0.9, vig=0.65)


def sc_end(t):
    k = ease_io(seg(t, T["WEN"], TOTAL))
    cam = Cam.orbit((0, -900, 2300), lerp(2000, 1750, k), lerp(-0.12, 0.12, k), 0.05, 1150)
    sc = new_scene(cam, (cam.to_cam((0, -800, 2300))[2], 5.0, 6.0))
    sc.planes.append(lambda b: E.plane(b, cam, static("room", lambda: E.pyramid(tx(_room()))),
                                       (-4000, -3000, ROOM_Z), (1, 0, 0), (0, 1, 0), dof=sc.dof))
    floor_quad(sc, cam, static("woodf", lambda: tx(_wood())), -3500, 3500, 1500, ROOM_Z)
    prop(sc, static("sofa", lambda: tx(_sofa())), (700, 700), (-1500, 0, 2750), scale=1.0, yaw=0.0, follow=0.0,
         shadow=0.3)
    _door_draw(sc, cam, 1.52)
    fighter(sc, SHARA, t, -520, 2300, 12, dict(mouth="grin", gaze=(1, 0)))
    fighter(sc, DU, t, 0, 2300, 11, dict(mouth="grin", gaze=(1, 0), props=("doener_R",), ra=(80, -60)))
    fighter(sc, KZ, t, 520, 2300, 13, dict(mouth="grin", gaze=(-1, 0), ra=(150, -160), la=(30, -20)))
    buf = sc.render()
    lamp, _ = cam.proj((-1500, -1900, 2700))
    E.glow(buf, lamp[0], lamp[1], 300, (255, 200, 130), 0.5)
    return grade(buf, t, warm=(0.05, 0.01, -0.01), cool=(-0.02, 0.0, 0.06), vig=0.6)


SCENES = {n: globals()["sc_" + n] for _, n in SHOTS}


# ================================================================== Overlays
def scoreboard(img, t):
    if t < T["S10"]:
        return
    a = 1 if t >= T["S11"] else 0
    k = ease_out(seg(t, T["S10"], T["S10"] + 0.3), 2.5)
    pop = 1 + 0.18 * math.exp(-max(0, t - (T["S11"] if a else T["S10"])) * 6)
    im = Image.new("RGBA", (760, 170), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, 760, 170], radius=26, fill=(24, 24, 30, 235), outline=YEL, width=6)
    f, fb = font("anton", 56), font("anton", 110)
    d.text((30, 52), "SHARA", font=f, fill=(255, 255, 255))
    d.text((730 - d.textlength("CHIMAEV", font=f), 52), "CHIMAEV", font=f, fill=(255, 255, 255))
    sc = f"1 : {a}"
    d.text((380 - d.textlength(sc, font=fb) / 2, 10), sc, font=fb, fill=YEL)
    im = im.resize((int(760 * pop), int(170 * pop)), Image.BILINEAR)
    paste_c(img, im, 540, 140, k)


def overlays(img, t):
    name = shot_at(t)[1]
    if name == "intro":
        stamp(img, t, 0.15, T["ANDERE"] - 0.05, "EINER BESCHÜTZT DICH", cy=620, fill=(255, 255, 255), bg=GRN, w=900,
              size=96, rot=-3)
        stamp(img, t, T["ANDERE"], T["BODY"], "DER ANDERE IST HINTER DIR HER", cy=620, fill=YEL, bg=RED, w=980,
              size=76, rot=3)
    elif name == "shara":
        stamp(img, t, T["BODY"], T["SHARA"] - 0.05, "DEIN BODYGUARD:", cy=620, fill=(255, 255, 255), bg=GRN, w=800,
              size=104, rot=-3)
        if t >= T["SHARA"]:
            TP3.name_plate(img, t, "SHARA BULLET", "DEIN BODYGUARD", T["SHARA"])
    elif name == "kz":
        stamp(img, t, T["UND"], T["KZ"] - 0.05, "UND HINTER DIR HER IST...", cy=620, fill=YEL, bg=DARK, w=900,
              size=90, rot=3)
        if t >= T["KZ"]:
            TP3.name_plate(img, t, "KHAMZAT CHIMAEV", "IST HINTER DIR HER", T["KZ"])
    elif name == "tag":
        stamp(img, t, T["TAG"], T["LIKE"], "ÜBERLEBE 1 TAG", cy=560, fill=YEL, bg=RED, w=820, size=120, rot=-4)
    elif name == "cta":
        k = ease_out(seg(t, T["LIKE"] + 0.2, T["LIKE"] + 0.5), 2.5)
        if t < T["BLEIB"]:
            s = int(380 * k * (1 + 0.08 * math.sin(t * 9)))
            paste_c(img, DM.heart_img(max(8, s)), 540, 560)
            stamp(img, t, T["LIKE"] + 0.4, T["BLEIB"], "LIKE = SHARA BESCHÜTZT DICH", cy=820, fill=(255, 255, 255),
                  bg=RED, w=960, size=62, rot=-3)
        stamp(img, t, T["BLEIB"], T["ABEND"] - 0.05, "BLEIB BIS ZUM ENDE", cy=620, fill=YEL, bg=DARK, w=860, size=104,
              rot=3)
        stamp(img, t, T["ABEND"], T["UHR7"], "AM ABEND PASSIERT ES...", cy=620, fill=(255, 255, 255), bg=RED, w=900,
              size=92, rot=-3)
    elif name == "schule":
        TP3.chip(img, t, T["UHR7"], "07:00 UHR", "WEG ZUR SCHULE")
        stamp(img, t, T["ECKE"] + 0.3, T["SPRINT"], "HINTER DER ECKE...", cy=620, fill=YEL, bg=DARK, w=820, size=100,
              rot=3)
        stamp(img, t, T["SPRINT"], T["DREHT"], "ER SPRINTET LOS", cy=620, fill=(255, 255, 255), bg=RED, w=780,
              size=104, rot=-4)
        stamp(img, t, T["PLOTZ"], T["BREMST"], "PLÖTZLICH DAZWISCHEN", cy=620, fill=(255, 255, 255), bg=GRN, w=900,
              size=92, rot=3)
        stamp(img, t, T["BREMST"], T["SCHAUT"], "VOLLBREMSUNG", cy=620, fill=YEL, bg=RED, w=760, size=110, rot=-4)
        stamp(img, t, T["GEHT"] + 0.4, T["S10"], "...UND GEHT", cy=620, fill=(255, 255, 255), bg=DARK, w=600, size=110,
              rot=3)
    elif name == "doener":
        TP3.chip(img, t, T["MITTAG"], "12:30 UHR", "MITTAGSPAUSE")
        stamp(img, t, T["SCHLANGE"] + 0.4, T["HANDY"], "CHIMAEV IN DER SCHLANGE", cy=620, fill=YEL, bg=DARK, w=940,
              size=84, rot=-3)
        stamp(img, t, T["HANDY"] + 0.3, T["HAT"], "SHARA AM HANDY", cy=620, fill=(255, 255, 255), bg=DARK, w=760,
              size=100, rot=3)
        stamp(img, t, T["HAT"] + 0.6, T["HOLT"], "ER HAT DICH", cy=620, fill=(255, 255, 255), bg=RED, w=640, size=120,
              rot=-4)
        stamp(img, t, T["HOLT"] + 0.6, T["WEG"], "SHARA HOLT DICH ZURÜCK", cy=620, fill=(255, 255, 255), bg=GRN,
              w=940, size=86, rot=3)
        stamp(img, t, T["WEG"] + 0.3, T["S11"] + 1.0, "DÖNER WEG", cy=620, fill=YEL, bg=RED, w=640, size=130, rot=-5)
    elif name == "home":
        TP3.chip(img, t, T["ABENDS"], "21:00 UHR", "ZUHAUSE")
        stamp(img, t, T["KLING"] + 0.1, T["TUER"], "DING DONG", cy=620, fill=YEL, bg=DARK, w=640, size=120, rot=-4)
        stamp(img, t, T["BEREIT"], T["AUF"], "SHARA IST BEREIT", cy=620, fill=(255, 255, 255), bg=GRN, w=820, size=100,
              rot=3)
        stamp(img, t, T["NEUER"] + 0.1, T["NICHT"], "MIT EINEM NEUEN DÖNER", cy=620, fill=YEL, bg=RED, w=920, size=88,
              rot=-3)
        stamp(img, t, T["NICHT"], T["WISSEN"], "ER WOLLTE DICH NICHT HOLEN", cy=620, fill=(255, 255, 255), bg=DARK,
              w=960, size=78, rot=3)
        stamp(img, t, T["KLASSE"], T["WEN"], "WER IST DER STÄRKSTE IN DEINER KLASSE?", cy=620, fill=YEL, bg=RED,
              w=980, size=62, rot=-3)
    elif name == "end":
        stamp(img, t, T["WEN"], TOTAL + 1, "WEN SOLL CHIMAEV ALS NÄCHSTES BESUCHEN?", cy=560, fill=YEL, bg=RED, w=980,
              size=62, rot=-3)
        stamp(img, t, T["KOMM"], TOTAL + 1, "SCHREIB'S IN DIE KOMMENTARE", cy=760, fill=(255, 255, 255), bg=DARK,
              w=940, size=80, rot=3)
    if name in ("schule", "doener", "home") or t >= T["S10"]:
        scoreboard(img, t)


# ================================================================== Untertitel
FIX = {"Kamsa": "Khamzat", "7": "Sieben"}
RED_WORDS = {"beschützt", "her.", "shara", "bullet!", "khamzat", "chimaev!", "überleben.", "like", "ende,",
             "rechnet.", "chimaev.", "los.", "euch.", "bremst.", "geht.", "shara.", "döner.", "schlange.", "handy",
             "dich.", "laden.", "zurück,", "weg.", "klingelt.", "tür.", "bereit.", "auf.", "dich?", "holen.",
             "stärkste", "besuchen?", "kommentare!"}


def load_words():
    import json
    raw = json.load(open(os.path.join(C.WORK, "words.json")))
    out = []
    for w in raw:
        s = FIX.get(w["w"], w["w"])
        out.append({"w": s, "t0": nt(w["s"]), "t1": nt(w["e"]), "red": s.lower() in RED_WORDS})
    return out


GROUPS = None


def frame(t):
    for m in (TP3.BG, K.RT.BG):
        m._SH.clear()
    name = shot_at(t)[1]
    img = E.to_pil(SCENES[name](t)).convert("RGBA")
    for t0, n in SHOTS[1:]:
        if t0 <= t < t0 + 0.07:
            img.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, 120)))
    overlays(img, t)
    if GROUPS:
        C.W = img.width
        C.captions(img, GROUPS, t, y=1560, size=100)
    DM.DC.parodie(img)
    return img.convert("RGB")


def _init(work):
    global GROUPS
    K.set_work(work)
    GROUPS = C.caption_groups(load_words())


def _job(args):
    i, dst = args
    if os.path.exists(dst):
        return
    try:
        frame(i / FPS).save(dst, compress_level=1)
    except Exception:
        import traceback
        print("FEHLER", i / FPS, traceback.format_exc()[-2500:], flush=True)


# ================================================================== Ton
def audio(work):
    sys.path.insert(0, os.path.join(ROOT, "boxer_roulette"))
    import audio as A
    KS = K.RT.R._load("khsfx", os.path.join(ROOT, "khabib", "sfx.py"), os.path.join(ROOT, "khabib"))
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

    def ding():
        x = tt(1.4)
        return sum(np.sin(2 * np.pi * f * x) * np.exp(-x * 3) * a for f, a in ((1320, 0.4), (1980, 0.25)))

    def bellring():
        x = tt(1.6)
        a = np.sin(2 * np.pi * 660 * x) * np.exp(-x * 4) * (x < 0.6)
        b = np.sin(2 * np.pi * 523 * x) * np.exp(-np.maximum(0, x - 0.6) * 3) * (x >= 0.6)
        return (a + b) * 0.6

    def creak(d):
        x = tt(d)
        f = 180 + 60 * np.sin(x * 9) + 40 * np.sin(x * 23)
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.25 * np.minimum(1, x * 4) * np.minimum(1, (d - x) * 4)

    add(A.boom(40, 1.4), 0.05, 0.6)
    for t in (0.15, T["ANDERE"], T["BODY"], T["UND"]):
        add(A.stamp_hit(), t, 0.6)
    add(A.boom(44, 1.2), T["SHARA"], 0.7)
    add(A.boom(36, 1.6), T["KZ"], 0.9)
    add(A.stamp_hit(), T["TAG"], 0.7)
    for k in range(8):
        add(A.tick(), nt(13.40) + k * 0.15, 0.5)
    add(ding(), T["LIKE"] + 0.2, 0.6)
    add(A.stamp_hit(), T["BLEIB"], 0.6)
    add(KS.drone(2.4, 45), T["ABEND"], 0.5)
    add(A.whoosh(0.5), T["UHR7"] - 0.3, 0.6)
    add(KS.heartbeat(3, 80, 0.5), T["ECKE"])
    add(A.whoosh(0.6), T["SPRINT"] + 0.3, 0.7)
    for k in range(8):
        add(KS.thud(), T["SPRINT"] + 0.4 + k * 0.28, 0.25)
    add(A.whoosh(0.8), T["DREHT"], 0.8)
    add(A.boom(48, 0.9), T["PLOTZ"] - 0.2, 0.7)
    add(A.whoosh(0.4), T["BREMST"], 0.6)
    add(A.stamp_hit(), T["BREMST"] + 0.05, 0.6)
    add(ding(), T["S10"], 0.8)
    add(A.whoosh(0.5), T["MITTAG"] - 0.6, 0.6)
    add(A.stamp_hit(), T["SCHLANGE"] + 0.4, 0.5)
    for k in range(4):
        add(A.tick(), T["HANDY"] + 0.3 + k * 0.3, 0.4)
    add(A.boom(46, 1.0), T["HAT"], 0.7)
    add(A.whoosh(0.5), T["HEBT"], 0.6)
    add(A.whoosh(0.7), T["TRAEGT"] + 0.3, 0.6)
    add(A.whoosh(0.5), T["HOLT"] + 0.3, 0.6)
    add(A.stamp_hit(), T["WEG"] + 0.3, 0.8)
    add(ding(), T["S11"], 0.8)
    add(A.whoosh(0.6), T["ABENDS"] - 0.6, 0.6)
    add(bellring(), T["KLING"], 0.9)
    add(KS.heartbeat(5, 70, 0.6), T["BEREIT"])
    add(creak(2.0), T["AUF"] + 0.1, 1.0)
    add(KS.drone(3.0, 40), T["AUF"], 0.6)
    add(A.boom(40, 1.4), T["DA"], 0.6)
    add(ding(), T["NEUER"] + 0.1, 0.6)
    add(A.stamp_hit(), T["KLASSE"], 0.6)
    add(A.whoosh(0.5), T["WEN"], 0.6)
    add(A.stamp_hit(), T["KOMM"], 0.6)
    mus = A.music(TOTAL)[:n]
    x = np.arange(n) / SR
    g = np.full(n, 0.42)
    for a, b, gg in ((T["ECKE"], T["SPRINT"], 0.22), (T["AUF"], T["DA"], 0.12)):
        g = np.where((x >= a) & (x < b), gg, g)
    g *= np.minimum(1, (TOTAL - x) / 1.2)
    out = np.tanh((sfx * 0.85 + mus * g) * 0.95) * 0.85
    data = (np.stack([out, out], 1) * 32767).astype(np.int16)
    with wave.open(os.path.join(work, "music_sfx.wav"), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())
    # Stimme mit Pausen
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(HERE, "voice.mp3"), "-ac", "1", "-ar", "44100",
                          "-f", "s16le", "-"], capture_output=True, check=True).stdout
    v = np.frombuffer(raw, np.int16)
    parts, last = [], 0
    for at, d in PADS:
        i = int(at * 44100)
        parts += [v[last:i], np.zeros(int(d * 44100), np.int16)]
        last = i
    parts += [v[last:], np.zeros(int(TAIL * 44100) + 4410, np.int16)]
    vc = np.concatenate(parts)
    with wave.open(os.path.join(work, "voice_pad.wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(44100)
        w.writeframes(vc.tobytes())
    print("music_sfx.wav, voice_pad.wav", TOTAL, len(vc) / 44100)


def main():
    work = sys.argv[1]
    K.set_work(work)
    if "--audio" in sys.argv:
        audio(work)
        return
    dst = sys.argv[2]
    args = sys.argv[3:]
    jobs = int(args[args.index("--jobs") + 1]) if "--jobs" in args else 3
    if "--frames" in args:
        fl = [int(round(float(x) * FPS)) for x in args[args.index("--frames") + 1].split(",")]
    else:
        fl = list(range(int(TOTAL * FPS)))
    os.makedirs(dst, exist_ok=True)
    todo = [(i, os.path.join(dst, f"f{i:05d}.png")) for i in fl]
    with Pool(jobs, initializer=_init, initargs=(work,), maxtasksperchild=150) as p:
        p.map(_job, todo, chunksize=1)
    print(len(todo), "Frames, Länge", TOTAL)


if __name__ == "__main__":
    main()
