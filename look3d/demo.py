"""Beispielvideo für den neuen Look (ohne Sprecher/Untertitel): 2D-Figuren im 3D-Papiertheater.

  python demo.py <work> <frames> [--frames t1,t2] [--range a b] [--jobs N]
  python demo.py <work> --audio

Szenen: (1) frontales Gefängnis-Roulette: 3x3-Zellenblock mit Lauflicht, (2) Küche mit Kamera-Kreisfahrt, Parallaxe und
Dolly-Zoom, (3) Schulhof mit Bullet-Time-Kreisfahrt, Stoßwelle und Kranfahrt.
"""
import importlib.util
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
sys.path.insert(0, HERE)
import engine as E  # noqa: E402
from engine import W, H, clamp, lerp, seg, smooth, ease_out, ease_io, Cam, Scene  # noqa: E402


def _load(name, path, first=None):
    if first:
        sys.path.insert(0, first)
    sp = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


BG = _load("bgkcompose", os.path.join(ROOT, "bodyguard_khabib", "compose.py"))
KC, C, P = BG.KC, BG.C, BG.P
OUT = P.OUT
BG.shade = E.shade_sprite
FPS = 30
TOTAL = 23.0          # Ende in Szenenzeit (Küche/Schulhof laufen ab 6.6 s Szenenzeit)
SHIFT = 3.0           # Roulette ist 3 s länger als im ersten Entwurf
VIDEO_TOTAL = TOTAL + SHIFT
font = C.font

# ------------------------------------------------------------------ Figuren / Licht
KH, KID, DU, BULLY, KIDS = BG.KH, BG.KID, BG.DU, BG.BULLY, BG.KIDS
LT_WARM = dict(dir=(-1, -0.4), rim=(255, 236, 200))
LT_DAY = dict(dir=(-1, -0.6), rim=(255, 244, 220))
EDGE = (58, 40, 44)

_TEXC = {}


def tex_of(im):
    k = id(im)
    v = _TEXC.get(k)
    if v is None or v[0] is not im:
        if len(_TEXC) > 6:
            _TEXC.clear()
        v = (im, E.tex(im))
        _TEXC[k] = v
    return v[1]


def actor(sc, sp, pose, foot, k=1.0, rot=0.0, yaw=None, follow=0.55, squash=0.0, light=LT_WARM, thick=9.0,
          shadow=0.5, reach=90.0, zbias=0.0, name=None, extra_sigma=0.0):
    cam = sc.cam
    hw = BG.hgt(sp, k)
    foot = np.asarray(foot, np.float64)
    _, z = cam.proj(foot)
    if z < 60:
        return
    hp = cam.f * hw / z
    hq = int(clamp(round(hp / 24) * 24, 96, 1900))
    im, (fx, fy), hands = BG.actor_sprite(sp, pose, hq, rot, light["dir"], light["rim"], None)
    s = hw / hq
    a, r, n = E.card_axes(cam, yaw, follow)
    sx, sy = s * (1 + squash), s / (1 + squash)
    w, h = im.size
    corners, Pf = E.card_corners(foot, r, sx, sy, w, h, fx, fy)
    sc.hands[name or sp["name"]] = {kk: Pf(*v) for kk, v in hands.items()}
    t = tex_of(im)
    side = abs(math.sin(cam.yaw - a))

    def draw(buf):
        sig = sc.coc(z) + extra_sigma
        if thick and side > 0.04:
            sil = E.silhouette(t, EDGE)
            for j in range(4, 0, -1):
                off = n * thick * j / 4
                E.quad3d(buf, cam, sil, [c + off for c in corners], sig)
        E.quad3d(buf, cam, t, corners, sig)
    sc.add(z + zbias, draw)
    if shadow:
        bb = im.getbbox() or (0, 0, w, h)
        if rot:
            xs = [Pf(bb[0], fy)[0], Pf(bb[2], fy)[0]]
            x0, x1 = min(xs), max(xs)
        else:
            ww = (bb[2] - bb[0]) * sx * 0.55
            x0, x1 = foot[0] - ww / 2, foot[0] + ww / 2
        E.floor_shadow(sc, x0, x1, foot[2], 0.0, shadow, reach)


def prop(sc, t, anchor, foot, scale=1.0, yaw=None, follow=0.55, thick=0.0, zbias=0.0, opacity=1.0,
         extra_sigma=0.0, shadow=0.0, sw=None):
    cam = sc.cam
    foot = np.asarray(foot, np.float64)
    _, z = cam.proj(foot)
    if z < 30:
        return
    a, r, n = E.card_axes(cam, yaw, follow)
    h, w = t.shape[:2]
    corners, _ = E.card_corners(foot, r, scale, scale, w, h, anchor[0], anchor[1])
    side = abs(math.sin(cam.yaw - a))

    def draw(buf):
        sig = sc.coc(z) + extra_sigma
        if thick and side > 0.04:
            sil = E.silhouette(t, EDGE)
            for j in range(4, 0, -1):
                E.quad3d(buf, cam, sil, [c + n * thick * j / 4 for c in corners], sig, opacity)
        E.quad3d(buf, cam, t, corners, sig, opacity)
    sc.add(z + zbias, draw)
    if shadow:
        ww = (sw or w * 0.8) * scale
        E.floor_shadow(sc, foot[0] - ww / 2, foot[0] + ww / 2, foot[2], 0.0, shadow, 60)


def new_scene(cam, dof=None):
    sc = Scene(cam, dof)
    sc.hands = {}
    return sc


_ST = {}


def static(key, fn):
    v = _ST.get(key)
    if v is None:
        v = fn()
        _ST[key] = v
    return v


def pil_tex(im):
    return E.tex(im)


# ================================================================== 1) Gefängnis-Roulette (frontal, 3D-Zellenblock)
# Frontale Kamera auf einen Zellenblock mit 3x3 echten 3D-Zellen (Rückwand, Seitenwände, Decke, Gitter, Figur mit
# Idle-Animation), Laufgängen und Geländern. Ein Lauflicht springt von Zelle zu Zelle, stoppt bei Opa („NEIN!“), rückt zu Cousin („FAST!“), kriecht zu Khabib. Dann fährt sein
# Gitter hoch, er tritt heraus und sein Namensschild fällt von oben herunter.
_bx = {n: sp for n, sp in P.roulette_boxers()}
# Lauflicht-Reihenfolge (Schlange durch das 3x3-Raster); Opa, Cousin, Khabib stehen hintereinander.
GRID = [(0, -1), (0, 0), (0, 1), (1, 1), (1, 0), (1, -1), (2, -1), (2, 0), (2, 1)]   # (Etage, Spalte)
REEL = [("HAUSMEISTER", KC.HAUS), ("TYSON", _bx["TYSON"]), ("OPA HEINZ", KC.OPA), ("DEIN COUSIN", KC.COUSIN),
        ("KHABIB", BG.KH_MMA), ("DEINE MAMA", BG.MOM), ("USYK", KC.USYK), ("DEIN LEHRER", BG.TEACH),
        ("KL. BRUDER", BG.KID)]
NC = len(REEL)
I_OPA, I_COU, I_KH = 2, 3, 4
CW, CD, CH = 440.0, 340.0, 560.0       # Zellenbreite, -tiefe, Öffnungshöhe
ZF = 1500.0                            # Vorderkante des Zellentrakts
HDR = 120.0                            # Kopfbalken über der Öffnung (Namensschild)
SLAB = 80.0                            # Laufgang-Dicke
PITCH = CH + HDR + SLAB + 70.0
WALK = 150.0                           # Tiefe des Laufgangs vor den Zellen
F_CELL = 905.0
CAM_Y = -610.0
T_LIGHT1, T_SPIN0 = 0.75, 0.8
T_OPA, T_COU0, T_COU, T_KH0, T_KH = 3.4, 4.35, 4.7, 5.5, 6.45
T_LAND = T_KH
T_DOOR0, T_DOOR1, T_WALK0, T_WALK1, T_SIGN = 6.85, 7.35, 7.25, 8.35, 8.0
T_ZOOM, R_END = 9.25, 9.6
ST_OPA, ST_COU = 0.35, 0.3       # Stempel nach dem Stopp
SIGN = ("KHABIB", "NURMAGOMEDOV")
# Stempel nach Stopp 1 und 2: (Wort, Füllung, Schrift, Drehung)
STAMP1 = ("NEIN!", (230, 40, 40), (255, 255, 255), 8)
STAMP2 = ("FAST!", (255, 255, 255), (30, 30, 36), -7)
Z_OUT = ZF - 170.0
CELL_COL = [((110, 60, 20), (220, 140, 40)), ((90, 30, 60), (200, 70, 130)), ((70, 40, 110), (150, 70, 170)),
            ((30, 90, 120), (60, 170, 190)), ((150, 20, 30), (240, 70, 50)), ((120, 40, 80), (230, 110, 160)),
            ((20, 50, 120), (60, 120, 230)), ((60, 80, 40), (140, 170, 80)), ((20, 90, 90), (60, 190, 170)),
            ((40, 40, 50), (70, 70, 84))]
LT_CELL = dict(dir=(0, -1), rim=(255, 236, 200))


def floor_y(t):
    return (t - 1) * PITCH


def grad(im, c0, c1, radial=True):
    w, h = im.size
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    if radial:
        r = np.sqrt(((xx - w / 2) / (w * 0.6)) ** 2 + ((yy - h * 0.3) / (h * 0.7)) ** 2)
        k = np.clip(r, 0, 1)[..., None]
    else:
        k = (yy / h)[..., None]
    a = np.array(c1, np.float32) * (1 - k) + np.array(c0, np.float32) * k
    im.paste(Image.fromarray(a.astype(np.uint8), "RGB"), (0, 0))


def text_c(d, x, y, s, f, fill, stroke=0, sfill=OUT):
    tw = d.textlength(s, font=f)
    d.text((x - tw / 2, y), s, font=f, fill=fill, stroke_width=stroke, stroke_fill=sfill)


def fit_font(d, s, size, maxw):
    f = font("anton", size)
    while d.textlength(s, font=f) > maxw and size > 20:
        size -= 2
        f = font("anton", size)
    return f


def bricks(d, w, h, col, step=(70, 34), lw=2):
    for y in range(0, h, step[1]):
        off = step[0] // 2 if (y // step[1]) % 2 else 0
        d.line([(0, y), (w, y)], fill=col, width=lw)
        for x in range(-off, w, step[0]):
            d.line([(x, y), (x, y + step[1])], fill=col, width=lw)


def back_tex(i):
    def mk():
        im = Image.new("RGBA", (int(CW), int(CH)), (0, 0, 0, 255))
        c0, c1 = CELL_COL[i]
        grad(im, tuple(int(c * 0.55) for c in c0), tuple(int(c * 0.85) for c in c1))
        d = ImageDraw.Draw(im)
        bricks(d, int(CW), int(CH), tuple(int(c * 0.45) for c in c0))
        for k in range(4):                                   # Strichliste an der Wand
            d.line([(60 + k * 16, 150), (60 + k * 16, 220)], fill=(235, 235, 235), width=5)
        d.line([(50, 200), (124, 170)], fill=(235, 235, 235), width=5)
        return E.tex(im)
    return static(("back", i), mk)


def side_cell_tex(i, shade_k):
    def mk():
        im = Image.new("RGBA", (int(CD), int(CH)), (0, 0, 0, 255))
        c0, c1 = CELL_COL[i]
        grad(im, tuple(int(c * 0.35 * shade_k) for c in c0), tuple(int(c * 0.6 * shade_k) for c in c1), False)
        d = ImageDraw.Draw(im)
        bricks(d, int(CD), int(CH), tuple(int(c * 0.3 * shade_k) for c in c0))
        return E.tex(im)
    return static(("side", i, shade_k), mk)


def slab_tex(col):
    def mk():
        im = Image.new("RGBA", (int(CW), int(CD)), col + (255,))
        d = ImageDraw.Draw(im)
        for y in range(0, int(CD), 60):
            d.line([(0, y), (CW, y)], fill=tuple(int(c * 0.85) for c in col), width=3)
        return E.tex(im)
    return static(("slab", col), mk)


def facade_tex(i):
    """Vorderfront einer Zelle: Pfeiler, Kopfbalken mit Namensschild, Schwelle; Öffnung transparent."""
    def mk():
        w, h = int(CW), int(HDR + CH + 40)
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        steel = (88, 92, 104)
        d.rectangle([0, 0, w, HDR], fill=steel)
        d.rectangle([0, 0, 30, h], fill=steel)
        d.rectangle([w - 30, 0, w, h], fill=steel)
        d.rectangle([0, HDR + CH, w, h], fill=(70, 74, 84))
        for x in (0, w - 30):
            d.rectangle([x, 0, x + 30, h], outline=(40, 42, 50), width=3)
            d.line([(x + 8, 0), (x + 8, h)], fill=(130, 134, 148), width=3)
        for x in (14, w - 16):
            for y in range(int(HDR) + 40, h - 40, 120):
                d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=(150, 154, 166), outline=(40, 42, 50))
        # Warnstreifen auf der Schwelle
        for x in range(-40, w, 40):
            d.polygon([(x, HDR + CH + 40), (x + 20, HDR + CH + 40), (x + 40, HDR + CH), (x + 20, HDR + CH)],
                      fill=(240, 190, 30))
        d.rectangle([0, HDR + CH, w, h], outline=(40, 42, 50), width=3)
        # Namensschild
        d.rounded_rectangle([34, 18, w - 34, HDR - 14], radius=14, fill=(18, 16, 24), outline=(255, 210, 60), width=5)
        name = REEL[i][0] if i < NC else ""
        f = fit_font(d, name, 64, w - 90)
        tw = d.textlength(name, font=f)
        bb = d.textbbox((0, 0), name, font=f)
        d.text((w / 2 - tw / 2, (18 + HDR - 14) / 2 - (bb[3] + bb[1]) / 2), name, font=f, fill=(255, 214, 50))
        d.rectangle([0, 0, w - 1, HDR], outline=(40, 42, 50), width=3)
        return E.tex(im)
    return static(("facade", i), mk)


def bars_tex():
    def mk():
        w, h = int(CW - 60), int(CH)
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        n = 7
        for k in range(n):
            x = 18 + k * (w - 36) / (n - 1)
            d.rectangle([x - 9, 0, x + 9, h], fill=(60, 62, 70), outline=(20, 20, 24), width=2)
            d.line([(x - 3, 0), (x - 3, h)], fill=(170, 174, 188), width=4)
        for y in (80, h - 90):
            d.rectangle([0, y - 12, w, y + 12], fill=(70, 72, 80), outline=(20, 20, 24), width=2)
            d.line([(0, y - 5), (w, y - 5)], fill=(160, 164, 176), width=3)
        return E.tex(im)
    return static("bars", mk)


def stamp_tex(word, fill, fg, rot):
    def mk():
        f = font("anton", 150)
        im = Image.new("RGBA", (620, 300), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        tw = d.textlength(word, font=f)
        d.rounded_rectangle([310 - tw / 2 - 40, 50, 310 + tw / 2 + 40, 250], radius=26, fill=fill, outline=OUT,
                            width=10)
        d.text((310 - tw / 2, 52), word, font=f, fill=fg, stroke_width=4, stroke_fill=OUT)
        return pil_tex(im.rotate(rot, resample=Image.BICUBIC))
    return static(("stamp", word), mk)


def block_wall():
    """Wand über dem Zellenblock mit Leuchtschild."""
    def mk():
        w, h = 4400, 1400
        im = Image.new("RGBA", (w, h), (0, 0, 0, 255))
        grad(im, (24, 26, 34), (60, 64, 78), False)
        d = ImageDraw.Draw(im)
        bricks(d, w, h, (40, 42, 52), (90, 44))
        cx = w / 2
        d.rounded_rectangle([cx - 820, 830, cx + 820, 1330], radius=60, fill=(30, 10, 50), outline=(255, 200, 70),
                            width=14)
        d.rounded_rectangle([cx - 790, 860, cx + 790, 1300], radius=46, outline=(120, 70, 30), width=4)
        text_c(d, cx, 870, "WER IST DEIN", font("anton", 130), (255, 255, 255), 6)
        text_c(d, cx, 1015, "BODYGUARD?", font("anton", 230), (255, 214, 50), 9, (190, 30, 40))
        return E.pyramid(E.tex(im))
    return static("bwall", mk)


def railing_tex():
    def mk():
        w, h = 4400, 200
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        for x in range(0, w, 220):
            d.rectangle([x, 0, x + 14, h], fill=(150, 154, 168), outline=(40, 42, 50), width=2)
        d.rectangle([0, 0, w, 22], fill=(176, 180, 194), outline=(40, 42, 50), width=2)
        return E.tex(im)
    return static("rail", mk)


def slab_front_tex():
    def mk():
        im = Image.new("RGBA", (4400, int(SLAB)), (84, 88, 100, 255))
        d = ImageDraw.Draw(im)
        for x in range(-40, 4400, 50):
            d.polygon([(x, SLAB), (x + 25, SLAB), (x + 50, SLAB - 26), (x + 25, SLAB - 26)], fill=(230, 180, 30))
        d.rectangle([0, 0, 4400, SLAB - 1], outline=(40, 42, 50), width=3)
        return E.tex(im)
    return static("slabf", mk)


def corridor_floor():
    def mk():
        im = Image.new("RGBA", (2400, 1600), (96, 98, 106, 255))
        d = ImageDraw.Draw(im)
        r = np.random.default_rng(4)
        for _ in range(5000):
            x, y = r.uniform(0, 2400), r.uniform(0, 1600)
            c = int(r.uniform(84, 112))
            d.ellipse([x, y, x + 3, y + 3], fill=(c, c, c + 6))
        for y in range(0, 1600, 100):
            d.line([(0, y), (2400, y)], fill=(80, 82, 90), width=3)
        d.rectangle([0, 60, 2400, 84], fill=(240, 190, 30))
        return E.pyramid(E.tex(im))
    return static("cfloor", mk)


def reel_pos(T):
    P0 = 3 * NC + I_OPA
    if T < T_SPIN0:
        return -0.05 * math.sin(seg(T, T_SPIN0 - 0.3, T_SPIN0) * math.pi)
    if T < T_OPA:
        k = seg(T, T_SPIN0, T_OPA)
        return P0 * (1 - (1 - k) ** 3)
    if T < T_COU0:
        d = T - T_OPA
        p = P0 - 0.13 * math.exp(-d * 6) * math.sin(d * 18)
        if T_OPA + 0.45 <= T < T_OPA + 0.85:
            p += 0.03 * math.sin((T - T_OPA - 0.45) * 50) * (1 - seg(T, T_OPA + 0.45, T_OPA + 0.85))
        return p
    if T < T_KH0:
        if T < T_COU:
            return P0 + ease_out(seg(T, T_COU0, T_COU), 3)
        d = T - T_COU
        p = P0 + 1 - 0.1 * math.exp(-d * 7) * math.sin(d * 20)
        if T_COU + 0.3 <= T < T_COU + 0.65:
            p += 0.025 * math.sin((T - T_COU - 0.3) * 50) * (1 - seg(T, T_COU + 0.3, T_COU + 0.65))
        return p
    if T < T_KH:
        p = P0 + 1 + 0.42 * ease_out(seg(T, T_KH0, T_KH0 + 0.35), 2)
        if T_KH0 + 0.35 <= T < T_KH0 + 0.65:
            p += 0.02 * math.sin((T - T_KH0 - 0.35) * 30)
        return p + 0.58 * seg(T, T_KH0 + 0.65, T_KH) ** 2.4
    d = T - T_KH
    return P0 + 2 - 0.14 * math.exp(-d * 5.5) * math.sin(d * 17)


def win_xy():
    """Versatz der Gewinner-Zelle gegenüber der Mitte (x, y)."""
    t, c = GRID[I_KH]
    return cell_x(c), floor_y(t) - floor_y(1)


def reel_cam(T):
    wx, wy = win_xy()
    punch = 0.0
    for t0, sc_ in ((T_OPA, 0.02), (T_COU, 0.018), (T_KH, 0.035)):
        if T >= t0:
            punch += sc_ * math.exp(-(T - t0) * 6)
    sway = math.sin(T * 0.7) * 12
    if T < T_DOOR1:
        push = 80 * ease_io(seg(T, T_KH0, T_KH))
        return Cam((sway, CAM_Y + push * 0.3, push), 0, 0, F_CELL * (1 + punch))
    if T < T_DOOR1 + 1.05:
        k = ease_io(seg(T, T_DOOR1, T_DOOR1 + 1.05))
        return Cam((lerp(sway, wx, k), lerp(CAM_Y + 24, -420 + wy, k), lerp(80, 520, k)), 0, 0, lerp(F_CELL, 1050, k))
    if T < T_ZOOM:
        k = seg(T, T_DOOR1 + 1.05, T_ZOOM)
        return Cam((wx, -420 + wy, lerp(520, 580, k)), 0, 0, 1050)
    return Cam((wx, -420 + wy, 580 + 520 * seg(T, T_ZOOM, R_END) ** 2.6), 0, 0, 1050)


def chase_light(T, j):
    """Lauflicht: Zelle j leuchtet, wenn die Position p über sie läuft, und glimmt kurz nach."""
    if T < T_SPIN0:
        return 0.0
    p = reel_pos(T)
    d = (p - j) % NC
    if d > NC - 1:
        d -= NC
    if d < 0:
        return max(0.0, 1 + d * 1.5)
    tail = 0.25 if T < T_OPA else 0.0
    return max(0.0, 1 - d * 1.5) + tail * math.exp(-d * 1.2)


def cell_light(T, j):
    base = 0.62 * clamp((T - 0.1 - 0.07 * j) / 0.1, 0, 1)
    if T >= T_KH and j != I_KH:
        base *= 1 - 0.45 * seg(T, T_KH, T_KH + 0.4)
    lit = min(1.0, chase_light(T, j))
    if T >= T_KH and j == I_KH:
        lit = 1.0
    flick = 1.0 if (T * 13 + j * 3.1) % 7 > 0.4 else 0.85
    return max(0.06, (base + 0.45 * lit) * flick), lit


def kh_out(T):
    """Khabibs Weg aus der Zelle (z) und Gehphase."""
    k = ease_io(seg(T, T_WALK0, T_WALK1))
    return lerp(ZF + CD * 0.55, Z_OUT, k), ((T * 1.8) % 1 if T_WALK0 < T < T_WALK1 else 0)


def cell_x(col):
    return col * CW


def sign_tex():
    def mk():
        im = Image.new("RGBA", (900, 560), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        for x in (200, 700):
            for k in range(8):
                d.ellipse([x - 12, k * 22, x + 12, k * 22 + 26], outline=(170, 174, 186), width=5)
        d.rounded_rectangle([20, 170, 880, 540], radius=30, fill=(150, 20, 30), outline=(255, 210, 60), width=12)
        d.rounded_rectangle([42, 192, 858, 518], radius=20, outline=(90, 10, 20), width=4)
        text_c(d, 450, 196, SIGN[0], font("anton", 190), (255, 255, 255), 7)
        text_c(d, 450, 410, SIGN[1], font("anton", 82), (255, 214, 50), 4)
        return E.tex(im)
    return static("sign", mk)


def draw_cell(sc, cam, T, j, t, col, b, lit, door=0.0):
    """Eine 3D-Zelle (j = Inhalt, None = leere Deko-Zelle) auf Etage t, Spalte col."""
    x = cell_x(col)
    fy = floor_y(t)
    x0, x1 = x - CW / 2 + 26, x + CW / 2 - 26
    zb = ZF + CD
    ci = j if j is not None else NC
    mul = np.array([b, b, b, 1], np.float32)
    far = ZF + CD + 200 + abs(x) / 100 + abs(fy) / 100

    def interior(buf_):
        E.quad3d(buf_, cam, back_tex(ci) * mul, [(x0, fy - CH, zb), (x1, fy - CH, zb), (x1, fy, zb), (x0, fy, zb)],
                 sc.coc(zb))
        if cam.C[0] > x0:
            E.quad3d(buf_, cam, side_cell_tex(ci, 1.0) * mul, [(x0, fy - CH, ZF), (x0, fy - CH, zb), (x0, fy, zb),
                                                                (x0, fy, ZF)], sc.coc(zb))
        if cam.C[0] < x1:
            E.quad3d(buf_, cam, side_cell_tex(ci, 0.8) * mul, [(x1, fy - CH, zb), (x1, fy - CH, ZF), (x1, fy, ZF),
                                                                (x1, fy, zb)], sc.coc(zb))
        if cam.C[1] > fy - CH:
            E.quad3d(buf_, cam, slab_tex((70, 72, 80)) * mul, [(x0, fy - CH, ZF), (x1, fy - CH, ZF),
                                                               (x1, fy - CH, zb), (x0, fy - CH, zb)], sc.coc(zb))
        if cam.C[1] < fy:
            E.quad3d(buf_, cam, slab_tex((112, 112, 118)) * mul, [(x0, fy, zb), (x1, fy, zb), (x1, fy, ZF),
                                                                  (x0, fy, ZF)], sc.coc(zb))
        if lit > 0.02:                                     # Lampe an der Decke
            p, z = cam.proj((x, fy - CH + 20, ZF + CD * 0.5))
            E.glow(buf_, p[0], p[1], 520 * cam.f / z, (255, 220, 150), 0.5 * lit)
    sc.add(far, interior)
    if j is not None:
        name, sp = REEL[j]
        winner = j == I_KH and T >= T_WALK0
        if winner:
            zf_, walk = kh_out(T)
            pose = BG.idle(T, 6, mouth="flat", gaze=(0, 0.2), brows="angry", walk=walk, la=(40, -120),
                           ra=(40, -120))
            actor(sc, KH, pose, (x, fy, zf_), k=1.05 * lerp(0.78, 1.0, seg(T, T_WALK0, T_WALK1)), yaw=0.0, follow=0.0,
                  light=LT_CELL, shadow=0.5, reach=0, thick=0)
        else:
            mood = {}
            if j == I_OPA and T_OPA + ST_OPA <= T < T_COU0 + 0.3:
                mood = dict(mouth="o", brows="sad")
            if j == I_COU and T_COU + ST_COU <= T < T_KH0 + 0.3:
                mood = dict(mouth="o", brows="raised")
            if lit > 0.5 and not mood:
                mood = dict(mouth="smile" if j != I_KH else "flat")
            pose = BG.idle(T, 30 + j, gaze=(0, 0.1), **mood)
            spr_sp = KH if j == I_KH else sp
            k = (CH - 30) / BG.hgt(spr_sp, 1.0)
            k = min(k, 1.0)
            hop = -18 * abs(math.sin((T - T_KH) * 9)) * math.exp(-(T - T_KH) * 3) if (j == I_KH and T >= T_KH) else 0
            actor(sc, spr_sp, pose, (x, fy + hop, ZF + CD * 0.42), k=k, yaw=0.0, follow=0.0, light=LT_CELL,
                  shadow=0.45 * b, reach=0, thick=0, name=f"c{j}")
    dy = -CH * door
    sc.add(ZF + 4, lambda b_: E.quad3d(
        b_, cam, bars_tex() * np.array([max(b, 0.35)] * 3 + [1], np.float32),
        [(x0, fy - CH + dy, ZF + 4), (x1, fy - CH + dy, ZF + 4), (x1, fy + dy, ZF + 4), (x0, fy + dy, ZF + 4)],
        sc.coc(ZF)))
    fm = np.array([max(b, 0.4)] * 3 + [1], np.float32)
    sc.add(ZF, lambda b_: E.quad3d(b_, cam, facade_tex(ci) * fm, [(x - CW / 2, fy - CH - HDR, ZF),
                                                                   (x + CW / 2, fy - CH - HDR, ZF),
                                                                   (x + CW / 2, fy + 40, ZF), (x - CW / 2, fy + 40, ZF)],
                                    sc.coc(ZF)))
    if j is not None and lit > 0.02:                       # Leuchtrahmen der aktiven Zelle
        def frame_glow(b_):
            cs = [(x - CW / 2 + 6, fy - CH - HDR + 6, ZF - 2), (x + CW / 2 - 6, fy - CH - HDR + 6, ZF - 2),
                  (x + CW / 2 - 6, fy + 34, ZF - 2), (x - CW / 2 + 6, fy + 34, ZF - 2)]
            Pp, _ = cam.proj_many(cs)
            g = np.zeros((H // 2, W // 2, 3), np.float32)
            a = lit * (0.9 if T < T_KH else 0.7 + 0.3 * math.sin((T - T_KH) * 18))
            cv2.polylines(g, [np.round(Pp * 2).astype(np.int32)], True, (1.0 * a, 0.78 * a, 0.3 * a), 9, shift=2)
            b_[..., :3] += cv2.resize(cv2.GaussianBlur(g, (0, 0), 5), (W, H)) + \
                cv2.resize(cv2.GaussianBlur(g, (0, 0), 1.2), (W, H)) * 0.8
        sc.add(ZF - 3, frame_glow)


def walkway(sc, cam, t):
    fy = floor_y(t)
    zf = ZF - WALK
    if cam.C[1] < fy:
        sc.add(ZF + 1, lambda b_: E.quad3d(b_, cam, slab_tex((96, 98, 108)),
                                           [(-2200, fy, ZF), (2200, fy, ZF), (2200, fy, zf), (-2200, fy, zf)]))
    else:
        sc.add(ZF + 1, lambda b_: E.quad3d(b_, cam, slab_tex((40, 42, 50)), [(-2200, fy + SLAB, zf), (2200, fy + SLAB, zf),
                                                                            (2200, fy + SLAB, ZF), (-2200, fy + SLAB, ZF)]))
    sc.add(zf, lambda b_: E.quad3d(b_, cam, slab_front_tex(), [(-2200, fy, zf), (2200, fy, zf), (2200, fy + SLAB, zf),
                                                               (-2200, fy + SLAB, zf)]))
    sc.add(zf + 10, lambda b_: E.quad3d(b_, cam, railing_tex(), [(-2200, fy - 110, zf + 10), (2200, fy - 110, zf + 10),
                                                                 (2200, fy, zf + 10), (-2200, fy, zf + 10)]))


def render_reel(T):
    cam = reel_cam(T)
    focus = kh_out(T)[0] if T > T_DOOR1 else ZF + CD * 0.55
    wx, wy = win_xy()
    dof = (cam.to_cam((wx, -400 + wy, focus))[2], 6.0, 7.0) if T > T_DOOR1 else None
    buf = E.new_buf()
    buf[..., 3] = 1
    buf[..., :3] = np.array([12, 12, 18], np.float32) / 255
    E.plane(buf, cam, block_wall(), (-2200, floor_y(0) - CH - HDR - 1400 + 2, ZF), (1, 0, 0), (0, 1, 0), dof=dof)
    sc = new_scene(cam, dof)
    door = ease_in(seg(T, T_DOOR0, T_DOOR1), 1.6)
    for t in range(0, 4):
        for col in range(-2, 3):
            j = None
            for jj, (tt_, cc) in enumerate(GRID):
                if tt_ == t and cc == col:
                    j = jj
            if j is None:
                b, lit = 0.22, 0.0
            else:
                b, lit = cell_light(T, j)
            draw_cell(sc, cam, T, j, t, col, b, lit, door if j == I_KH else 0.0)
        walkway(sc, cam, t)
    for j, (t, col) in enumerate(GRID):
        for idx, t0, t1, word, fill, fg, rot in ((I_OPA, T_OPA + ST_OPA, T_COU0) + STAMP1,
                                                 (I_COU, T_COU + ST_COU, T_KH0) + STAMP2):
            if j == idx and t0 <= T < t1 + 0.25:
                s = lerp(2.4, 1.0, ease_out(seg(T, t0, t0 + 0.14), 2)) * 0.62
                op = 1 - seg(T, t1, t1 + 0.25)
                x, cy = cell_x(col), floor_y(t) - CH * 0.5
                zz = ZF - WALK - 30
                sc.add(zz, lambda b_, s=s, op=op, x=x, cy=cy, word=word, fill=fill, fg=fg, rot=rot, zz=zz: E.quad3d(
                    b_, cam, stamp_tex(word, fill, fg, rot),
                    [(x - 310 * s, cy - 150 * s, zz), (x + 310 * s, cy - 150 * s, zz),
                     (x + 310 * s, cy + 150 * s, zz), (x - 310 * s, cy + 150 * s, zz)], 0, op))
    sc.render(buf)
    # Namensschild fällt von oben
    if T >= T_SIGN:
        d = T - T_SIGN
        yc = lerp(-2600, -1010, ease_out(seg(d, 0, 0.35), 2)) + 40 * math.exp(-d * 6) * math.sin(d * 20) * (d > 0.35)
        sw = 0.12 * math.exp(-d * 2.5) * math.sin(d * 7)
        cz = Z_OUT - 40
        wdt, hgt_ = 560, 348
        cs = []
        for px, py in ((-wdt / 2, -hgt_ / 2), (wdt / 2, -hgt_ / 2), (wdt / 2, hgt_ / 2), (-wdt / 2, hgt_ / 2)):
            py2 = py + hgt_ / 2
            cs.append((wx + px * math.cos(sw) - py2 * math.sin(sw),
                       wy + yc - hgt_ / 2 + px * math.sin(sw) + py2 * math.cos(sw), cz))
        E.quad3d(buf, cam, sign_tex(), cs)
    E.confetti3d(buf, cam, static("conf1", lambda: E.make_confetti(150, (wx, -350 + wy, ZF - 300), 120, 1300, T_KH, 3)), T)
    if T >= T_SIGN + 0.3:
        E.confetti3d(buf, cam, static("conf2", lambda: E.make_confetti(90, (wx, -900 + wy, Z_OUT - 100), 160, 1100,
                                                                        T_SIGN + 0.3, 7)), T)
    out = E.finish(buf, int(T * 30), warm=(0.03, 0.01, -0.01), cool=(-0.01, 0.0, 0.04), bloom=0.3, thr=0.8)
    for t0, col, amt in ((T_OPA, (1, 0.2, 0.15), 0.18), (T_COU, (1, 0.7, 0.2), 0.14), (T_KH, (1, 1, 1), 0.5)):
        if t0 <= T < t0 + 0.25:
            k = amt * (1 - seg(T, t0, t0 + 0.25))
            out = out + (np.array(col, np.float32) - out) * k
    if T_KH0 <= T < T_KH:
        k = math.sin(seg(T, T_KH0, T_KH) * math.pi) * 0.25
        out = out * (1 - k * E._VIG[..., None] * 2.5)
    if T > T_ZOOM:
        k = seg(T, T_ZOOM, R_END)
        out = E.zoom_blur(out, 0.35 * k * k)
        out = out + (1 - out) * k ** 2.2
    return out


def ease_in(k, p=2.0):
    return k ** p


def reel_sfx(add, A, KS, tt, sweep, ding):
    for k in range(7):                                      # Licht geht Zelle für Zelle an
        add(A.tick(), 0.08 + 0.06 * k, 0.7)
    add(KS.thud(), 0.1, 0.4)
    prev = None
    for i in range(int(T_SPIN0 * FPS), int((T_KH + 0.4) * FPS)):
        c = math.floor(reel_pos(i / FPS) + 0.5)
        if prev is not None and c != prev:
            add(A.tick(), i / FPS, 0.55)
        prev = c

    def buzzer(d=0.45):
        x = tt(d)
        s = np.sign(np.sin(2 * np.pi * 110 * x)) * 0.25 + np.sign(np.sin(2 * np.pi * 116 * x)) * 0.2
        return s * np.minimum(1, (d - x) * 10)

    def clank():
        x = tt(0.6)
        return (np.sin(2 * np.pi * 180 * x) * 0.3 + np.sin(2 * np.pi * 410 * x) * 0.2 + A.noise(len(x)) * 0.2) * \
            np.exp(-x * 9)
    add(A.whoosh(0.9), T_SPIN0, 0.5)
    add(clank(), T_OPA, 0.6)
    add(A.stamp_hit(), T_OPA + ST_OPA, 0.6)
    add(buzzer(), T_OPA + ST_OPA + 0.1, 0.6)
    add(clank(), T_COU, 0.5)
    add(A.stamp_hit(), T_COU + ST_COU, 0.5)
    add(buzzer(0.3), T_COU + ST_COU + 0.1, 0.45)
    x = tt(T_KH - T_KH0)
    roll = np.zeros(len(x))
    tk = 0.0
    while tk < T_KH - T_KH0 - 0.05:
        i0 = int(tk * A.SR)
        hit = A.noise(int(0.03 * A.SR)) * np.exp(-np.arange(int(0.03 * A.SR)) / A.SR * 90) * (0.3 + 0.5 * tk)
        roll[i0:i0 + len(hit)] += hit[:len(roll) - i0]
        tk += lerp(0.09, 0.035, tk / (T_KH - T_KH0))
    add(roll, T_KH0, 0.8)
    add(clank(), T_KH, 0.8)
    add(A.boom(45, 1.4), T_KH, 0.8)
    add(ding(), T_KH + 0.02, 0.8)
    add(sweep(120, 260, T_DOOR1 - T_DOOR0, 0.25), T_DOOR0)
    add(clank(), T_DOOR1, 0.8)
    for k in range(4):
        add(KS.thud(), T_WALK0 + 0.15 + k * 0.28, 0.35)
    add(A.whoosh(0.35), T_SIGN, 0.5)
    add(clank(), T_SIGN + 0.35, 0.7)
    add(A.boom(55, 1.0), T_SIGN + 0.35, 0.6)
    add(sweep(200, 1400, 0.4, 0.25), T_ZOOM - 0.05)
    add(A.whoosh(0.5), T_ZOOM, 0.7)
    add(A.boom(40, 1.2), R_END, 0.6)


# ================================================================== 2) Küche
ZW_K = 1400.0
K_WALL_W, K_WALL_H = 2400, 1300
X_DU, Z_DU = -340.0, 990.0
X_KID0, Z_KID = 175.0, 780.0
X_KH, Z_KH = 430.0, 1020.0
Z_TAB = 900.0
BREAD_PLATE = np.array([-40.0, -300.0, Z_TAB - 6])


def kitchen_wall():
    def mk():
        im = Image.new("RGBA", (K_WALL_W, K_WALL_H), (0, 0, 0, 255))
        d = ImageDraw.Draw(im)
        BG.wall_grad(d, 0, 0, K_WALL_W, K_WALL_H, (232, 206, 172), (214, 186, 150))
        d.rectangle([0, 820, K_WALL_W, 836], fill=(190, 150, 110), outline=OUT, width=3)
        k = BG.bg_kitchen().crop((0, 0, 1100, 1180))
        im.alpha_composite(k, (650, K_WALL_H - 1180))
        d = ImageDraw.Draw(im)
        # Tür links
        d.rectangle([190, 380, 470, K_WALL_H], fill=(200, 150, 100), outline=OUT, width=6)
        d.rectangle([230, 430, 430, 700], outline=(170, 120, 80), width=6)
        d.rectangle([230, 760, 430, 1180], outline=(170, 120, 80), width=6)
        d.ellipse([420, 860, 446, 886], fill=(240, 200, 60), outline=OUT, width=3)
        d.rectangle([520, 300, 610, 420], fill=(250, 250, 250), outline=OUT, width=4)
        d.text((535, 330), "MO", font=font("anton", 40), fill=(220, 60, 60))
        # Kühlschrank rechts
        x0 = 1800
        d.rounded_rectangle([x0, 260, x0 + 330, K_WALL_H], radius=26, fill=(236, 240, 244), outline=OUT, width=6)
        d.line([(x0, 640), (x0 + 330, 640)], fill=OUT, width=5)
        for yy in (420, 800):
            d.rounded_rectangle([x0 + 280, yy, x0 + 300, yy + 120], radius=8, fill=(190, 196, 204), outline=OUT,
                                width=3)
        for i, col in enumerate(((240, 80, 80), (60, 140, 230), (250, 200, 40))):
            d.ellipse([x0 + 40 + i * 60, 320, x0 + 80 + i * 60, 360], fill=col, outline=OUT, width=3)
        d.rectangle([x0 + 60, 420, x0 + 200, 560], fill=(250, 250, 240), outline=OUT, width=3)
        d.line([(x0 + 80, 470), (x0 + 180, 470)], fill=(120, 120, 140), width=4)
        d.line([(x0 + 80, 510), (x0 + 160, 510)], fill=(120, 120, 140), width=4)
        BG.wall_grad(d, 2140, 0, K_WALL_W, K_WALL_H, (222, 196, 162), (204, 176, 140))
        return E.pyramid(E.tex(im.filter(ImageFilter.GaussianBlur(0.6))))
    return static("kwall", mk)


def kitchen_floor():
    def mk():
        im = Image.new("RGBA", (3000, 2800), (0, 0, 0, 255))
        d = ImageDraw.Draw(im)
        BG.floor_planks(d, 0, 3000, 0, 2800)
        d.ellipse([1000, 380, 2000, 760], fill=(110, 140, 190), outline=OUT, width=6)
        d.ellipse([1060, 410, 1940, 730], outline=(250, 240, 220), width=6)
        return E.pyramid(E.tex(im))
    return static("kfloor", mk)


def table_tex():
    def mk():
        im = Image.new("RGBA", (580, 380), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rectangle([20, 92, 560, 130], fill=(196, 140, 92), outline=OUT, width=6)
        for x in (50, 510):
            d.rectangle([x, 130, x + 26, 380], fill=(170, 116, 74), outline=OUT, width=4)
        d.rectangle([60, 130, 520, 150], fill=(150, 100, 64))
        d.ellipse([170, 76, 330, 108], fill=(250, 250, 250), outline=OUT, width=4)
        d.rounded_rectangle([400, 30, 466, 96], radius=10, fill=(220, 60, 60), outline=OUT, width=4)
        d.arc([452, 44, 492, 84], 270, 90, fill=OUT, width=7)
        d.ellipse([60, 64, 120, 96], fill=(240, 160, 50), outline=OUT, width=3)
        return E.tex(im)
    return static("table", mk)


def chair_tex():
    def mk():
        im = Image.new("RGBA", (280, 440), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([0, 0, 38, 440], radius=8, fill=(150, 100, 64), outline=OUT, width=4)
        d.rounded_rectangle([0, 320, 260, 352], radius=8, fill=(170, 116, 74), outline=OUT, width=4)
        for x in (20, 220):
            d.rectangle([x, 352, x + 24, 440], fill=(150, 100, 64), outline=OUT, width=3)
        return E.tex(im)
    return static("chair", mk)


def bread_tex():
    def mk():
        im = Image.new("RGBA", (110, 60), (0, 0, 0, 0))
        BG.bread(ImageDraw.Draw(im), 55, 34, 1.2)
        return E.tex(im)
    return static("bread", mk)


def plant_tex():
    def mk():
        im = Image.new("RGBA", (420, 760), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        for k in range(9):
            a = -2.6 + k * 0.32
            x2, y2 = 210 + math.cos(a) * 230, 470 + math.sin(a) * 330
            d.line([(210, 520), (x2, y2)], fill=(60, 110, 60), width=10)
            d.ellipse([x2 - 60, y2 - 30, x2 + 60, y2 + 30], fill=(70, 150, 80) if k % 2 else (90, 170, 90),
                      outline=OUT, width=4)
        d.polygon([(110, 520), (310, 520), (280, 760), (140, 760)], fill=(200, 100, 70), outline=OUT)
        d.line([(110, 520), (310, 520), (280, 760), (140, 760), (110, 520)], fill=OUT, width=5)
        return E.tex(im)
    return static("plant", mk)


def lamp_tex():
    def mk():
        im = Image.new("RGBA", (260, 700), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.line([(130, 0), (130, 560)], fill=(40, 40, 40), width=5)
        d.polygon([(60, 560), (200, 560), (250, 680), (10, 680)], fill=(60, 120, 120), outline=OUT)
        d.line([(60, 560), (200, 560), (250, 680), (10, 680), (60, 560)], fill=OUT, width=5)
        d.ellipse([95, 660, 165, 700], fill=(255, 240, 190))
        return E.tex(im)
    return static("lamp", mk)


def beam_tex():
    def mk():
        a = np.zeros((256, 128, 4), np.float32)
        k = np.linspace(1, 0.15, 256)[:, None]
        a[..., 3] = 0.2 * k
        a[..., 0] = a[..., 3] * 1.0
        a[..., 1] = a[..., 3] * 0.86
        a[..., 2] = a[..., 3] * 0.62
        return a
    return static("beam", mk)


def kitchen_cam(T):
    if T < 9.4:
        k = ease_io(seg(T, 6.6, 9.4))
        return Cam.orbit((0, -470, 900), lerp(1700, 1320, k), lerp(-0.45, -0.1, k), lerp(0.22, 0.1, k), 1350)
    if T < 10.0:
        k = ease_io(seg(T, 9.4, 10.0))
        return Cam.orbit((lerp(0, 330, k), lerp(-470, -540, k), lerp(900, 1000, k)), lerp(1320, 700, k),
                         lerp(-0.1, 0.12, k), lerp(0.1, 0.02, k), 1350)
    if T < 11.9:
        k = ease_io(seg(T, 10.0, 11.9))
        d = lerp(560, 1950, k)
        return Cam.orbit((X_KH - 10, -575, Z_KH), d, 0.12, 0.0, 1350 * d / 560)
    if T < 13.25:
        k = ease_io(seg(T, 11.9, 13.25))
        return Cam.orbit((90, -460, 900), lerp(1250, 1180, k), lerp(0.16, 0.3, k), 0.12, 1350)
    k = seg(T, 13.25, 13.6)
    return Cam.orbit((90, -460, 900), 1180, 0.3 + 1.6 * k ** 2.2, 0.12, 1350)


def render_kitchen(T):
    cam = kitchen_cam(T)
    focus = Z_KH if 10.0 <= T < 11.9 else 950
    sc = new_scene(cam, (cam.to_cam((0, -400, focus))[2], 9.0, 9.0))
    wall = kitchen_wall()
    sc.planes.append(lambda b: E.plane(b, cam, wall, (-K_WALL_W / 2, -K_WALL_H, ZW_K), (1, 0, 0), (0, 1, 0),
                                       dof=sc.dof))
    fl = kitchen_floor()
    sc.planes.append(lambda b: E.plane(b, cam, fl, (-1500, 0, ZW_K), (1, 0, 0), (0, 0, -1), dof=sc.dof))
    # Lichtkegel aus dem Fenster
    bx0, bx1 = 650 + 120 - K_WALL_W / 2, 650 + 470 - K_WALL_W / 2
    by = -(1180 - 620)
    sc.planes.append(lambda b: E.quad3d(b, cam, beam_tex(), [(bx0, by - 300, ZW_K - 5), (bx1, by - 300, ZW_K - 5),
                                                               (420, 0, 560), (-60, 0, 560)], 18))
    # Möbel
    prop(sc, chair_tex(), (150, 440), (X_DU, 0, Z_DU + 15), shadow=0.35, sw=240)
    prop(sc, table_tex(), (290, 380), (0, 0, Z_TAB), shadow=0.45, sw=520, thick=10)
    prop(sc, plant_tex(), (210, 760), (-640, 0, 430), scale=1.25, extra_sigma=3)
    prop(sc, lamp_tex(), (130, 700), (60, -930, 760), scale=1.0, shadow=0)
    # Figuren
    chew = (T * 4) % 1 < 0.5
    du_gaze = (1, 0) if T > 7.5 else (0.3, 0)
    actor(sc, DU, BG.idle(T, 1, sit=True, mouth="o" if 7.6 < T < 9.0 else ("o" if chew else "flat"),
                          gaze=du_gaze, brows="raised" if 7.6 < T < 9.2 else "normal", ra=(60, -70), la=(20, -40)),
          (X_DU, -105, Z_DU), k=0.95, shadow=0, light=LT_WARM)
    grab = ease_out(seg(T, 7.35, 7.7))
    has = 7.7 <= T < 12.55
    walk1 = ease_io(seg(T, 7.9, 8.8))
    walk2 = ease_io(seg(T, 12.0, 12.4))
    kx = X_KID0 + 45 * walk1 - 45 * walk2
    scared = T >= 10.0
    back = ease_out(seg(T, 12.4, 12.6)) * (1 - ease_io(seg(T, 12.6, 12.9)))
    reach = grab * (1 - ease_io(seg(T, 7.7, 8.0))) + back
    kp = BG.idle(T, 3, mouth="grin" if not scared else ("o" if T < 12.7 else "flat"),
                 brows="raised" if scared else "normal", gaze=(1, 0) if 8.0 < T < 9.5 else (-1, 0),
                 ra=(6, -8), la=(lerp(6, 100, reach), lerp(-8, 10, reach)),
                 walk=(T * 2.2) % 1 if (7.9 < T < 8.8 or 12.0 < T < 12.4) else 0)
    if 12.75 <= T:
        kp["head_dy"] = -6
    sq = 0.12 * math.exp(-max(0, T - 12.75) * 7) * math.sin(max(0, T - 12.75) * 26) if T >= 12.75 else 0
    if 9.9 <= T < 10.2:
        sq = 0.1 * math.sin(seg(T, 9.9, 10.2) * math.pi)
    actor(sc, KID, kp, (kx, 0, Z_KID), k=1.0, squash=sq, name="kid")
    if has:
        hx = sc.hands["kid"]["L"]
        prop(sc, bread_tex(), (55, 34), (hx[0], hx[1] + 6, hx[2] - 4), scale=0.85, zbias=-3)
    else:
        prop(sc, bread_tex(), (55, 34), tuple(BREAD_PLATE), scale=0.85)
    stare = T >= 9.5
    actor(sc, KH, BG.idle(T, 6, mouth="flat", gaze=(-1, 0.2) if stare else (-0.5, 0), brows="angry",
                          la=(40, -120), ra=(40, -120)), (X_KH, 0, Z_KH), k=1.05)
    buf = sc.render()
    # Staub im Licht
    r = np.random.default_rng(4)
    u, v = r.random(70), r.random(70)
    v = (v + T * 0.02) % 1
    top = np.stack([lerp(bx0, bx1, u), np.full(70, by - 300), np.full(70, ZW_K - 20)], 1)
    bot = np.stack([lerp(-60, 420, u), np.zeros(70), np.full(70, 560)], 1)
    pts = top + (bot - top) * v[:, None] + np.stack([np.sin(T * 0.7 + u * 20) * 20, np.cos(T * 0.5 + u * 9) * 14,
                                                      np.zeros(70)], 1)
    E.dots(buf, cam, pts, r.uniform(1.0, 2.4, 70), (255, 246, 220), 0.55 + 0.4 * np.sin(T * 2 + u * 30))
    # Lampenlicht
    lp, lz = cam.proj((60, -930 + 20, 760))
    if lz > 50:
        E.glow(buf, lp[0], lp[1], 900 * cam.f / lz, (255, 200, 120), 0.35)
    # Brillen-Glanz
    if 10.9 <= T < 11.4:
        hp, hz = cam.proj((X_KH - 30, -545, Z_KH - 30))
        k = math.sin(seg(T, 10.9, 11.4) * math.pi)
        g = np.zeros((H, W, 4), np.float32)
        L = 120 * k
        for ang in (0, math.pi / 2, math.pi / 4, -math.pi / 4):
            l2 = L if ang in (0, math.pi / 2) else L * 0.5
            p1 = (int(hp[0] - math.cos(ang) * l2), int(hp[1] - math.sin(ang) * l2))
            p2 = (int(hp[0] + math.cos(ang) * l2), int(hp[1] + math.sin(ang) * l2))
            cv2.line(g, p1, p2, (1, 1, 1, 1), 5)
        E.over(buf, cv2.GaussianBlur(g, (0, 0), 1.5))
        E.glow(buf, hp[0], hp[1], 140 * k, (255, 255, 255), 0.6)
    out = E.finish(buf, int(T * 30), bloom=0.22, bg=(30, 20, 20))
    if T < 6.95:
        k = 1 - seg(T, 6.6, 6.95)
        out = E.zoom_blur(out, 0.3 * k * k)
        out = out + (1 - out) * k ** 1.6
    if T > 13.25:
        out = E.hblur(out, 260 * seg(T, 13.25, 13.6) ** 2)
    return out


# ================================================================== 3) Schulhof
ZW_Y = 3000.0
YS = 1.7
YW_W = 3800
Z_FIGHT = 1250.0
X_KH_Y0, X_BU_Y = -260.0, 170.0
T_LUNGE, T_FREEZE, T_THAW, T_IMPACT = 15.45, 15.75, 18.2, 18.45


def yard_wall():
    def mk():
        src = BG.bg_yard().crop((0, 0, 1800, 960))
        # gemalten Himmel freistellen (Wolken bleiben), der Himmel kommt aus E.sky()
        arr = np.asarray(src).astype(np.int16)
        yy = np.arange(960)[:, None]
        kk = np.clip(yy / 700.0, 0, 1)
        exp = np.array([110, 170, 230])[None, None] * (1 - kk[..., None]) + np.array([200, 228, 245])[None, None] * kk[..., None]
        diff = np.abs(arr[..., :3] - exp).max(axis=2)
        a = np.where((diff < 14) & (yy < 700), 0, 255).astype(np.uint8)
        src.putalpha(Image.fromarray(a).filter(ImageFilter.MinFilter(3)))
        im = Image.new("RGBA", (YW_W, 1560), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        r = np.random.default_rng(2)
        for x in range(0, YW_W, 170):
            hh = int(r.uniform(200, 420))
            col = tuple(int(c) for c in r.choice([(200, 150, 130), (180, 170, 200), (220, 200, 160), (170, 190, 170)]))
            d.rectangle([x, 1560 - hh, x + 160, 1560], fill=col, outline=OUT, width=4)
            d.polygon([(x - 8, 1560 - hh), (x + 80, 1560 - hh - 70), (x + 168, 1560 - hh)], fill=(140, 70, 60),
                      outline=OUT)
            for wy in range(1560 - hh + 30, 1500, 70):
                for wx in (x + 25, x + 95):
                    d.rectangle([wx, wy, wx + 40, wy + 40], fill=(250, 236, 180), outline=OUT, width=2)
        for x in range(0, YW_W, 60):
            d.line([(x, 1440), (x, 1560)], fill=(90, 100, 110), width=5)
        d.line([(0, 1450), (YW_W, 1450)], fill=(90, 100, 110), width=6)
        im.alpha_composite(src, ((YW_W - 1800) // 2, 600))
        return E.pyramid(E.tex(im.filter(ImageFilter.GaussianBlur(0.5))))
    return static("ywall", mk)


YF_S = 2.0
YF_W, YF_H = 2700, 2200


def yard_floor():
    def mk():
        im = Image.new("RGBA", (YF_W, YF_H), (150, 150, 158, 255))
        d = ImageDraw.Draw(im)
        r = np.random.default_rng(1)
        for _ in range(12000):
            x, y = r.uniform(0, YF_W), r.uniform(0, YF_H)
            c = int(r.uniform(132, 168))
            d.ellipse([x, y, x + 3, y + 3], fill=(c, c, c + 6))
        for y in range(0, YF_H, 80):
            d.line([(0, y), (YF_W, y)], fill=(140, 140, 148), width=2)
        cx, cy = YF_W / 2, (ZW_Y - Z_FIGHT) / YF_S
        d.ellipse([cx - 350, cy - 350, cx + 350, cy + 350], outline=(250, 250, 250), width=8)
        d.line([(0, cy), (YF_W, cy)], fill=(250, 250, 250), width=7)
        for x in range(100, YF_W, 260):
            d.rectangle([x, 150, x + 120, 210], outline=(250, 220, 60), width=6)
        return E.pyramid(E.tex(im))
    return static("yfloor", mk)


def tree_tex():
    def mk():
        im = Image.new("RGBA", (520, 900), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rectangle([236, 420, 284, 900], fill=(120, 80, 50), outline=OUT, width=5)
        for k, (dx, dy, r) in enumerate(((0, 250, 200), (-130, 360, 150), (130, 360, 150), (0, 120, 140))):
            d.ellipse([260 + dx - r, dy - r, 260 + dx + r, dy + r], fill=(70, 140, 74) if k % 2 else (84, 156, 84),
                      outline=OUT, width=5)
        return E.tex(im)
    return static("tree", mk)


def ring_tex():
    def mk():
        a = np.zeros((512, 512), np.float32)
        cv2.circle(a, (256, 256), 230, 1.0, 22)
        a = cv2.GaussianBlur(a, (0, 0), 6)
        t = np.zeros((512, 512, 4), np.float32)
        t[..., 3] = a
        t[..., 0] = t[..., 1] = t[..., 2] = a
        return t
    return static("ring", mk)


def puff_tex():
    def mk():
        a = np.zeros((256, 256), np.float32)
        cv2.circle(a, (128, 128), 90, 1.0, -1)
        a = cv2.GaussianBlur(a, (0, 0), 22)
        t = np.zeros((256, 256, 4), np.float32)
        t[..., 3] = a * 0.85
        t[..., 0] = a * 0.85 * 0.86
        t[..., 1] = a * 0.85 * 0.84
        t[..., 2] = a * 0.85 * 0.82
        return t
    return static("puff", mk)


def phone_tex(lit):
    def mk():
        im = Image.new("RGBA", (40, 70), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([2, 2, 38, 68], radius=7, fill=(30, 30, 36), outline=OUT, width=3)
        if lit:
            d.rounded_rectangle([7, 8, 33, 62], radius=4, fill=(170, 220, 255))
        return E.tex(im)
    return static(("phone", lit), mk)


def action_time(T):
    """Zeitlupe: während der Bullet-Time läuft die Handlung fast nicht weiter."""
    if T < T_FREEZE:
        return T
    if T < T_THAW:
        return T_FREEZE + (T - T_FREEZE) * 0.03
    return T_FREEZE + (T_THAW - T_FREEZE) * 0.03 + (T - T_THAW)


def yard_cam(T):
    if T < 14.0:
        k = ease_out(seg(T, 13.6, 14.0), 3)
        return Cam.orbit((-40, -430, Z_FIGHT), 1500, lerp(-1.55, -0.6, k), -0.06, 1300)
    if T < T_FREEZE:
        k = ease_io(seg(T, 14.0, T_FREEZE))
        return Cam.orbit((-40, -430, Z_FIGHT), lerp(1500, 1180, k), lerp(-0.6, -0.25, k), lerp(-0.06, -0.02, k),
                         1300)
    if T < T_THAW:
        k = ease_io(seg(T, T_FREEZE, T_THAW))
        return Cam.orbit((-20, -440, Z_FIGHT), lerp(1180, 1000, math.sin(k * math.pi) * 0.5 + k * 0.5),
                         lerp(-0.25, 0.95, k), lerp(-0.02, 0.06, k), 1300, roll=0.04 * math.sin(k * math.pi))
    if T < 21.5:
        k = ease_io(seg(T, T_IMPACT, 21.5))
        return Cam.orbit((lerp(-20, 170, k), lerp(-440, -170, k), Z_FIGHT), lerp(1050, 1150, k), lerp(0.95, 0.5, k),
                         lerp(0.06, 0.62, k), 1300)
    k = ease_io(seg(T, 21.5, TOTAL))
    return Cam.orbit((lerp(170, 200, k), lerp(-170, -260, k), Z_FIGHT), lerp(1150, 820, k), 0.5,
                     lerp(0.62, 0.5, k), 1300)


CROWD = [(-760, 2050), (-430, 2230), (520, 2200), (820, 2000), (-1050, 1650), (1080, 1600)]


def render_yard(T):
    cam = yard_cam(T)
    tau = action_time(T)
    sc = new_scene(cam, (cam.to_cam((0, -400, Z_FIGHT))[2], 7.0, 8.0))
    sc.planes.append(lambda b: E.sky(b, cam, (60, 130, 220), (205, 230, 248)))
    wall = yard_wall()
    sc.planes.append(lambda b: E.plane(b, cam, wall, (-YW_W * YS / 2, -1560 * YS, ZW_Y), (YS, 0, 0), (0, YS, 0),
                                       dof=sc.dof))
    fl = yard_floor()
    sc.planes.append(lambda b: E.plane(b, cam, fl, (-YF_W * YF_S / 2, 0, ZW_Y), (YF_S, 0, 0), (0, 0, -YF_S), dof=sc.dof))
    for x, z, s in ((-1150, 2300, 1.3), (1250, 2100, 1.2), (-1700, 600, 1.5), (1500, 900, 1.3)):
        prop(sc, tree_tex(), (260, 900), (x, 0, z), scale=s, shadow=0.35, sw=300, thick=12, follow=0.4,
             yaw=0.0)
    filming = T >= 18.9
    for i, ((x, z), sp) in enumerate(zip(CROWD, KIDS)):
        up = filming and T >= 18.9 + i * 0.12
        p = BG.idle(T, 20 + i, mouth="o", brows="raised", gaze=(1 if x < 0 else -1, 0))
        if up:
            p.update(la=(150, -20), ra=(6, -8))
        actor(sc, sp, p, (x, 0, z), k=0.95, light=LT_DAY, name=f"kid{i}", follow=0.4, yaw=0.0)
        if up:
            hp = sc.hands[f"kid{i}"]["L"]
            prop(sc, phone_tex(True), (20, 66), (hp[0], hp[1] - 6, hp[2] - 5), scale=1.2, zbias=-2)
    # Kampf
    stance = dict(la=(60, -60), ra=(80, -10))
    pre = tau < T_LUNGE
    impact_done = T >= T_IMPACT
    if not impact_done:
        if pre:
            crouch = 0.08 * math.sin(seg(tau, 15.0, T_LUNGE) * math.pi) if tau > 15.0 else 0
            kx, ky, krot, ksq = X_KH_Y0, 0.0, 0.0, -crouch
            kpose = BG.idle(T, 6, mouth="flat", gaze=(1, 0), brows="angry", **stance)
        else:
            k = seg(tau, T_LUNGE, T_FREEZE + 0.03 * (T_THAW - T_FREEZE))
            k2 = seg(T, T_THAW, T_IMPACT)
            kx = lerp(X_KH_Y0, -400, ease_out(k, 2)) + lerp(0, 240, k2)
            ky = -60 * math.sin(min(1, k) * math.pi * 0.5) * (1 - k2)
            krot = lerp(0, -66, ease_out(k, 2)) + lerp(0, -20, k2)
            ksq = -0.12 * (1 - k2)
            kpose = BG.idle(T, 6, blink=False, mouth="open", gaze=(1, 0.1), brows="angry", la=(70, -20), ra=(90, 0))
        bk = seg(tau, T_LUNGE + 0.2, 99) if not pre else 0
        k2 = seg(T, T_THAW, T_IMPACT)
        brot = lerp(0, -18, min(1, bk * 6)) + lerp(0, -72, ease_io(k2))
        bx = X_BU_Y + 40 * min(1, bk * 6) + lerp(0, -320, k2)
        by = lerp(-50 * min(1, bk * 6), -60, k2)
        bpose = BG.idle(T, 8, mouth="grin" if pre else "o", brows="angry" if pre else "raised", gaze=(-1, 0.1),
                        la=(80, 0) if pre else (150, 30), ra=(6, -8) if pre else (130, -20), blink=False if not pre
                        else BG.blink(T, 8))
        actor(sc, BULLY, bpose, (bx, by, Z_FIGHT + 10), rot=brot, light=LT_DAY, follow=0.5, yaw=-0.25,
              shadow=0.5)
        actor(sc, KH, kpose, (kx, ky, Z_FIGHT - 10), k=1.05, rot=krot, squash=ksq, light=LT_DAY, follow=0.5,
              yaw=-0.25, shadow=0.55)
        if not pre:
            # eingefrorene Staubkörner und Schweißtropfen
            r = np.random.default_rng(11)
            n = 60
            base = np.stack([r.normal(30, 230, n), r.uniform(-700, -40, n), Z_FIGHT + r.normal(0, 260, n)], 1)
            drift = np.stack([r.normal(0, 1, n), r.normal(-0.5, 1, n), r.normal(0, 1, n)], 1) * 120
            pts = base + drift * (tau - T_LUNGE)
            sc.post.append(lambda b, pts=pts: E.dots(b, cam, pts, r.uniform(2, 5, n), (230, 230, 240), 0.8, 1.0))
            drops = np.array([[-40 + i * 30, -620 - i * 25, Z_FIGHT - 30] for i in range(4)], float)
            drops += np.array([[1, -1, 0]]) * 300 * (tau - T_LUNGE)
            sc.post.append(lambda b, d_=drops: E.dots(b, cam, d_, 9, (150, 210, 255), 0.9, 1.0))
    else:
        tap = 19.9 <= T < 20.7
        lp = dict(blink=False, mouth="open" if tap else "o", brows="sad", la=(150, 20),
                  ra=(lerp(150, 105, abs(math.sin(T * 14))) if tap else 150, 20))
        actor(sc, BULLY, lp, (X_BU_Y - 280, -60, Z_FIGHT + 10), rot=-90, light=LT_DAY, follow=0.5, yaw=-0.25,
              shadow=0.55)
        sq = 0.18 * math.exp(-(T - T_IMPACT) * 8) * math.cos((T - T_IMPACT) * 30)
        actor(sc, KH, BG.idle(T, 6, sit=True, mouth="flat", gaze=(1, 0.5), la=(70, -40), ra=(70, -40), head_dy=-4),
              (X_BU_Y + 50, -50, Z_FIGHT - 10), k=1.05, light=LT_DAY, follow=0.5, yaw=-0.25, shadow=0, squash=-sq)
        age = T - T_IMPACT
        if age < 1.2:
            rr = 80 + 1300 * ease_out(seg(age, 0, 1.0), 2.2)
            c = (150, 0, Z_FIGHT)
            cs = [(c[0] - rr, -2, c[2] + rr), (c[0] + rr, -2, c[2] + rr), (c[0] + rr, -2, c[2] - rr),
                  (c[0] - rr, -2, c[2] - rr)]
            sc.shadows.append(lambda b, cs=cs: E.quad3d(b, cam, ring_tex(), cs, 1.5, 0.9 * (1 - seg(age, 0.2, 1.2))))
            r = np.random.default_rng(3)
            for j in range(10):
                ang = j / 10 * 2 * math.pi + r.uniform(-0.2, 0.2)
                dist = 120 + 520 * ease_out(seg(age, 0, 1.2), 2)
                px = 150 + math.cos(ang) * dist
                pz = Z_FIGHT + math.sin(ang) * dist * 0.7
                s = (0.9 + 1.6 * seg(age, 0, 1.2)) * r.uniform(0.7, 1.2)
                prop(sc, puff_tex(), (128, 200), (px, 0, pz), scale=s, opacity=1 - seg(age, 0.3, 1.2))
    buf = sc.render()
    # Handy-Blitze
    if filming:
        rnd = np.random.default_rng(int(T * 10))
        for i, (x, z) in enumerate(CROWD):
            if f"kid{i}" in sc.hands and rnd.random() < 0.3:
                hp = sc.hands[f"kid{i}"]["L"]
                p2, zz = cam.proj((hp[0], hp[1] - 40, hp[2] - 8))
                if zz > 50:
                    E.glow(buf, p2[0], p2[1], 260 * cam.f / zz, (255, 255, 255), 1.4)
    bt = T_FREEZE <= T < T_THAW
    out = E.finish(buf, int(T * 30), warm=(0.03, 0.015, -0.02), bloom=0.18, sat=0.75 if bt else 1.0,
                   bg=(110, 170, 232))
    if bt:
        k = min(seg(T, T_FREEZE, T_FREEZE + 0.15), 1 - seg(T, T_THAW - 0.15, T_THAW))
        out = out * (1 - 0.15 * k) + np.array([0.02, 0.03, 0.08], np.float32) * k
        # Bullet-Time-Ringe
        g = np.zeros((H, W, 3), np.float32)
        for j in range(3):
            ph = ((T - T_FREEZE) * 0.6 + j / 3) % 1
            cv2.circle(g, (W // 2, H // 2 - 100), int(200 + ph * 900), (1, 1, 1), 6)
            g *= 1
        out = np.clip(out + cv2.GaussianBlur(g, (0, 0), 3) * 0.12 * k, 0, 1)
    if T < 14.0:
        out = E.hblur(out, 260 * (1 - seg(T, 13.6, 14.0)) ** 2)
    if T_LUNGE <= T < T_FREEZE:
        out = E.hblur(out, 40 * seg(T, T_LUNGE, T_FREEZE))
    if T_IMPACT <= T < T_IMPACT + 0.08:
        out = out + (1 - out) * 0.75
    elif T_IMPACT + 0.08 <= T < T_IMPACT + 0.3:
        out = out + (1 - out) * 0.6 * (1 - seg(T, T_IMPACT + 0.08, T_IMPACT + 0.3))
    if T_IMPACT <= T < T_IMPACT + 0.6:
        a = 30 * (1 - seg(T, T_IMPACT, T_IMPACT + 0.6))
        out = E.shift(out, math.sin(T * 90) * a, math.cos(T * 77) * a, math.sin(T * 50) * a * 0.03, 1.02)
    if T > TOTAL - 0.6:
        out = out * (1 - seg(T, TOTAL - 0.6, TOTAL - 0.05))
    return out


# ================================================================== Rahmen
def parodie(img):
    d = ImageDraw.Draw(img)
    f = font("anton", 30)
    d.rounded_rectangle([26, H - 120, 26 + d.textlength("PARODIE", font=f) + 28, H - 76], radius=10,
                        fill=(0, 0, 0))
    d.text((40, H - 118), "PARODIE", font=f, fill=(255, 255, 255))


def frame(T):
    BG._SH.clear()
    if T < R_END:
        a = render_reel(T)
    elif T - SHIFT < 13.6:
        a = render_kitchen(T - SHIFT)
    else:
        a = render_yard(T - SHIFT)
    img = E.to_pil(a)
    parodie(img)
    return img


def _init(work):
    C.WORK = work


def _job(args):
    i, dst = args
    if os.path.exists(dst):
        return
    try:
        frame(i / FPS).save(dst, compress_level=1)
    except Exception:
        import traceback
        print("FEHLER", i / FPS, traceback.format_exc()[-2000:], flush=True)


# ================================================================== Ton
def audio(work):
    sys.path.insert(0, os.path.join(ROOT, "boxer_roulette"))
    import audio as A
    KS = _load("khsfx", os.path.join(ROOT, "khabib", "sfx.py"), os.path.join(ROOT, "khabib"))
    SR = A.SR
    n = int(VIDEO_TOTAL * SR)
    sfx = np.zeros(n)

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
    def shutter():
        x = tt(0.09)
        return A.noise(len(x)) * np.exp(-x * 70) * 0.6

    reel_sfx(add, A, KS, tt, sweep, ding)

    def add_s(sig, t, g=1.0):
        add(sig, t + SHIFT, g)
    # Küche
    add_s(A.whoosh(0.3), 7.4, 0.45)
    add_s(KS.heartbeat(3, 85, 0.6), 10.0)
    add_s(KS.drone(2.0, 45), 10.0, 0.5)
    add_s(sweep(2000, 3000, 0.3, 0.12), 10.95)
    add_s(A.whoosh(0.3), 12.4, 0.4)
    add_s(A.whoosh(0.5), 13.2, 0.8)
    # Schulhof
    add_s(A.boom(40, 1.0), 13.6, 0.5)
    add_s(KS.drone(2.0, 50), 13.8, 0.4)
    add_s(A.whoosh(0.3), T_LUNGE, 0.8)
    add_s(sweep(500, 60, 0.6, 0.5), T_FREEZE)
    add_s(KS.heartbeat(3, 55, 0.7), T_FREEZE + 0.2)
    add_s(KS.drone(2.4, 38), T_FREEZE, 0.6)
    add_s(sweep(60, 500, 0.3, 0.45), T_THAW - 0.25)
    add_s(A.punch(), T_IMPACT, 1.0)
    add_s(A.boom(32, 1.8), T_IMPACT, 1.0)
    add_s(KS.thud(), T_IMPACT + 0.02, 0.9)
    for k in range(6):
        add_s(A.tick(), 19.9 + k * 0.14, 0.6)
    r = np.random.default_rng(5)
    for k in range(16):
        add_s(shutter(), 18.9 + r.uniform(0, 3.2), 0.45)
    mus = A.music(VIDEO_TOTAL)
    x = np.arange(n) / SR
    g = np.full(n, 0.45)
    for a, b, gg in ((T_KH0, T_KH, 0.25), (10.0 + SHIFT, 11.9 + SHIFT, 0.18), (T_FREEZE + SHIFT, T_THAW + SHIFT, 0.08)):
        g = np.where((x >= a) & (x < b), gg, g)
    g *= np.minimum(1, (VIDEO_TOTAL - x) / 0.8)
    out = np.tanh((sfx * 0.85 + mus * g) * 0.95) * 0.85
    data = (np.stack([out, out], 1) * 32767).astype(np.int16)
    with wave.open(os.path.join(work, "demo_audio.wav"), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())
    print("demo_audio.wav")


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
        fl = list(range(int(VIDEO_TOTAL * FPS)))
    os.makedirs(dst, exist_ok=True)
    todo = [(i, os.path.join(dst, f"f{i:05d}.png")) for i in fl]
    with Pool(jobs, initializer=_init, initargs=(work,)) as p:
        p.map(_job, todo, chunksize=2)
    print(len(todo), "Frames")


if __name__ == "__main__":
    main()
