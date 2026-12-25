"""Beispielvideo für den neuen Look (ohne Sprecher/Untertitel): 2D-Figuren im 3D-Papiertheater.

  python demo.py <work> <frames> [--frames t1,t2] [--range a b] [--jobs N]
  python demo.py <work> --audio

Szenen: (1) riesige 3D-Glücksrad-Walze mit Kartenflip, (2) Küche mit Kamera-Kreisfahrt, Parallaxe und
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
    hq = int(clamp(round(hp / 24) * 24, 96, 2600))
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


# ================================================================== 1) Spielautomat mit 3D-Walze
# Ablauf: ganze Maschine im Bild, Hebel wird gezogen, Kamera fährt an die Walze, Stopp bei Opa („NEIN!“),
# ein Feld weiter zu Cousin („FAST!“), Trommelwirbel und Kriechen zu Khabib, Karte fliegt heraus und dreht sich.
_bx = {n: sp for n, sp in P.roulette_boxers()}
REEL = [("OPA HEINZ", KC.OPA), ("DEIN COUSIN", KC.COUSIN), ("KHABIB", BG.KH_MMA), ("HAUSMEISTER", KC.HAUS),
        ("TYSON", _bx["TYSON"]), ("DEINE MAMA", BG.MOM), ("USYK", KC.USYK), ("DEIN LEHRER", BG.TEACH),
        ("POSTBOTE", KC.POST), ("BUS-TYP", BG.TYP), ("ALI", _bx["ALI"]), ("KL. BRUDER", BG.KID)]
NC = len(REEL)
I_OPA, I_COU, I_KH = 0, 1, 2
FA, FWD = 600.0, 820.0
RR = FA / (2 * math.tan(math.pi / NC))
D0 = 1300.0
ZR = D0 + RR
F_REEL = 1372.0
PZ = 1235.0                       # Frontplatte
WIN_X, WIN_Y = 445.0, 640.0       # halbe Fenstergröße
PX0, PX1, PY0, PY1 = -720.0, 720.0, -1560.0, 1120.0
FLOOR_R = PY1
T_PULL0, T_PULL1, T_SPIN0 = 0.45, 0.78, 0.8
T_OPA, T_COU0, T_COU, T_KH0, T_KH = 3.4, 4.35, 4.7, 5.5, 6.45
T_LAND = T_KH
T_POP, T_FLIP0, T_FLIP1 = 6.95, 7.2, 7.95
T_ZOOM, R_END = 9.25, 9.6
Z_HERO = 880.0
HERO_H = 1180.0
CELL_COL = [((70, 40, 110), (150, 70, 170)), ((30, 90, 120), (60, 170, 190)), ((150, 20, 30), (240, 70, 50)),
            ((40, 100, 50), (90, 180, 90)), ((110, 60, 20), (220, 140, 40)), ((120, 40, 80), (230, 110, 160)),
            ((20, 50, 120), (60, 120, 230)), ((60, 80, 40), (140, 170, 80)), ((120, 100, 20), (230, 200, 60)),
            ((80, 20, 100), (170, 70, 200)), ((90, 30, 60), (200, 70, 130)), ((20, 90, 90), (60, 190, 170))]


def grad(im, c0, c1, radial=True):
    w, h = im.size
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    if radial:
        r = np.sqrt(((xx - w / 2) / (w * 0.6)) ** 2 + ((yy - h * 0.42) / (h * 0.6)) ** 2)
        k = np.clip(r, 0, 1)[..., None]
    else:
        k = (yy / h)[..., None]
    a = np.array(c1, np.float32) * (1 - k) + np.array(c0, np.float32) * k
    im.paste(Image.fromarray(a.astype(np.uint8), "RGB"), (0, 0))


def rays(im, cx, cy, n, ang, col, a):
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    R = max(im.size) * 1.5
    for i in range(n):
        t0 = ang + i * 2 * math.pi / n
        t1 = t0 + math.pi / n * 0.8
        d.polygon([(cx, cy), (cx + math.cos(t0) * R, cy + math.sin(t0) * R), (cx + math.cos(t1) * R,
                                                                          cy + math.sin(t1) * R)], fill=col + (a,))
    im.alpha_composite(lay)


def text_c(d, x, y, s, f, fill, stroke=0, sfill=OUT):
    tw = d.textlength(s, font=f)
    d.text((x - tw / 2, y), s, font=f, fill=fill, stroke_width=stroke, stroke_fill=sfill)


def E_shade(spr):
    return E.shade_sprite(spr, (-1, -0.5), (255, 240, 210))


def face_img(i):
    name, sp = REEL[i]
    w, h = int(FWD), int(FA)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 255))
    grad(im, *CELL_COL[i])
    rays(im, w / 2, h * 0.38, 16, i * 0.37, (255, 255, 255), 22)
    spr, (fx, fy), _ = KC.sprite(sp, dict(blink=False, mouth="flat"), 1000)
    spr = E_shade(spr)
    bb = spr.getbbox()
    im.alpha_composite(spr, (int(w / 2 - fx), int(44 - bb[1])))
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    for y in range(380, h):
        ld.line([(0, y), (w, y)], fill=(8, 6, 16, int(200 * clamp((y - 380) / 160, 0, 1))))
    im.alpha_composite(lay)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([70, 482, w - 70, 572], radius=22, fill=(18, 16, 24), outline=(255, 210, 60), width=6)
    text_c(d, w / 2, 488, name, font("anton", 66), (255, 214, 50))
    d.rectangle([0, 0, w - 1, h - 1], outline=(255, 214, 90), width=12)
    d.rectangle([12, 12, w - 13, h - 13], outline=(120, 80, 20), width=4)
    return im


def faces():
    return static("faces", lambda: [pil_tex(face_img(i)) for i in range(NC)])


def slot_tex():
    def mk():
        im = Image.new("RGBA", (int(FWD), int(FA)), (10, 8, 14, 255))
        d = ImageDraw.Draw(im)
        for k in range(30):
            d.rectangle([k * 3, k * 3, FWD - 1 - k * 3, FA - 1 - k * 3], outline=(10 + k, 8 + k // 2, 14 + k))
        d.rectangle([0, 0, FWD - 1, FA - 1], outline=(255, 214, 90), width=12)
        return pil_tex(im)
    return static("slot", mk)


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


def hero_img(T):
    w, h = int(FWD), int(HERO_H)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 255))
    grad(im, (14, 24, 60), (60, 90, 170))
    rays(im, w / 2, h * 0.36, 18, T * 0.25, (255, 255, 255), 26)
    pose = BG.idle(T, 6, mouth="flat", gaze=(0, 0.1), brows="angry", la=(40, -120), ra=(40, -120))
    spr, (fx, fy), _ = KC.sprite(KH, pose, 1420)
    spr = E_shade(spr)
    im.alpha_composite(spr, (int(w / 2 - fx), int(1560 - fy)))
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    for y in range(780, h):
        ld.line([(0, y), (w, y)], fill=(6, 8, 20, int(230 * clamp((y - 780) / 240, 0, 1))))
    im.alpha_composite(lay)
    d = ImageDraw.Draw(im)
    text_c(d, w / 2, 900, "KHABIB", font("anton", 156), (255, 255, 255), 6)
    text_c(d, w / 2, 1078, "NURMAGOMEDOV", font("anton", 70), (255, 70, 60), 4)
    d.rectangle([0, 0, w - 1, h - 1], outline=(255, 214, 90), width=16)
    d.rectangle([16, 16, w - 17, h - 17], outline=(120, 80, 20), width=4)
    return im.transpose(Image.FLIP_LEFT_RIGHT)


def reel_pos(T):
    P0 = 3 * NC + I_OPA
    if T < T_SPIN0:
        return -0.04 * math.sin(seg(T, T_PULL1 - 0.2, T_SPIN0) * math.pi)
    if T < T_OPA:
        k = seg(T, T_SPIN0, T_OPA)
        return P0 * (1 - (1 - k) ** 3)
    if T < T_COU0:
        d = T - T_OPA
        p = P0 - 0.13 * math.exp(-d * 6) * math.sin(d * 18)
        if 3.85 <= T < 4.25:                               # „Nein“-Ruckeln
            p += 0.03 * math.sin((T - 3.85) * 50) * (1 - seg(T, 3.85, 4.25))
        return p
    if T < T_KH0:
        if T < T_COU:
            return P0 + ease_out(seg(T, T_COU0, T_COU), 3)
        d = T - T_COU
        p = P0 + 1 - 0.1 * math.exp(-d * 7) * math.sin(d * 20)
        if 5.0 <= T < 5.35:
            p += 0.025 * math.sin((T - 5.0) * 50) * (1 - seg(T, 5.0, 5.35))
        return p
    if T < T_KH:
        base = P0 + 1
        p = base + 0.42 * ease_out(seg(T, T_KH0, 5.85), 2)
        if 5.85 <= T < 6.15:
            p += 0.02 * math.sin((T - 5.85) * 30)
        return p + 0.58 * seg(T, 6.15, T_KH) ** 2.4
    d = T - T_KH
    return P0 + 2 - 0.14 * math.exp(-d * 5.5) * math.sin(d * 17)


def reel_bg():
    def mk():
        im = Image.new("RGBA", (W, H), (0, 0, 0, 255))
        grad(im, (6, 4, 16), (60, 24, 90))
        rays(im, W / 2, H * 0.35, 24, 0.1, (255, 200, 255), 9)
        im = im.filter(ImageFilter.GaussianBlur(3))
        return E.tex(im)
    return static("reelbg", mk)


def carpet():
    def mk():
        im = Image.new("RGBA", (2400, 2400), (60, 14, 30, 255))
        d = ImageDraw.Draw(im)
        for y in range(0, 2400, 120):
            for x in range(0, 2400, 120):
                o = 60 if (y // 120) % 2 else 0
                d.polygon([(x + o, y + 20), (x + o + 40, y + 60), (x + o, y + 100), (x + o - 40, y + 60)],
                          fill=(150, 100, 40))
                d.ellipse([x + o + 52, y + 52, x + o + 68, y + 68], fill=(110, 30, 50))
        return E.pyramid(E.tex(im.filter(ImageFilter.GaussianBlur(1.0))))
    return static("carpet", mk)


def panel_tex():
    """Frontplatte des Automaten mit Fensterloch, Chromrahmen, Leuchtschild und Knopffeld (1 px = 1 Einheit)."""
    def mk():
        w, h = int(PX1 - PX0), int(PY1 - PY0)
        im = Image.new("RGBA", (w, h), (0, 0, 0, 255))
        a = np.zeros((h, w, 3), np.float32)
        xx = np.linspace(0, 1, w)[None, :]
        base = np.array([150, 20, 36], np.float32)
        shine = 0.75 + 0.35 * np.exp(-((xx - 0.22) / 0.06) ** 2) + 0.2 * np.exp(-((xx - 0.8) / 0.1) ** 2)
        a[...] = base * shine[..., None]
        yy = np.linspace(0, 1, h)[:, None, None]
        a *= 0.8 + 0.25 * (1 - yy)
        im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
        d = ImageDraw.Draw(im)
        ox, oy = -PX0, -PY0
        wx0, wx1, wy0, wy1 = ox - WIN_X, ox + WIN_X, oy - WIN_Y, oy + WIN_Y
        # Chromrahmen ums Fenster
        for k in range(46, 0, -1):
            c = int(120 + 120 * math.sin(k / 46 * math.pi))
            d.rounded_rectangle([wx0 - k, wy0 - k, wx1 + k, wy1 + k], radius=30 + k, outline=(c, c, c + 10),
                                width=2)
        d.rounded_rectangle([wx0 - 50, wy0 - 50, wx1 + 50, wy1 + 50], radius=80, outline=(255, 200, 70), width=6)
        # Leuchtschild
        d.rounded_rectangle([60, 40, w - 60, 700], radius=60, fill=(40, 12, 70), outline=(255, 200, 70), width=12)
        d.rounded_rectangle([90, 70, w - 90, 670], radius=46, outline=(120, 70, 30), width=4)
        text_c(d, w / 2, 110, "WER IST DEIN", font("anton", 130), (255, 255, 255), 5)
        text_c(d, w / 2, 290, "BODYGUARD?", font("anton", 250), (255, 214, 50), 8, (190, 30, 40))
        # Knopffeld unten
        d.rounded_rectangle([120, wy1 + 120, w - 120, h - 60], radius=40, fill=(90, 10, 24), outline=(255, 200, 70),
                            width=6)
        d.ellipse([w / 2 - 110, wy1 + 170, w / 2 + 110, wy1 + 390], fill=(230, 40, 40), outline=OUT, width=8)
        d.ellipse([w / 2 - 70, wy1 + 190, w / 2 + 10, wy1 + 250], fill=(255, 150, 150))
        d.rounded_rectangle([200, wy1 + 210, 380, wy1 + 340], radius=16, fill=(30, 30, 34), outline=(200, 200, 210),
                            width=5)
        d.rectangle([280, wy1 + 230, 300, wy1 + 320], fill=(5, 5, 8))
        for k in range(5):
            d.rectangle([w - 380, wy1 + 200 + k * 36, w - 200, wy1 + 222 + k * 36], fill=(200, 160, 60))
        im2 = np.asarray(im, np.float32) / 255
        # Fenster: Loch mit innerem Schatten
        ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)
        dxw = np.minimum(xs - wx0, wx1 - xs)
        dyw = np.minimum(ys - wy0, wy1 - ys)
        inside = (dxw > 0) & (dyw > 0)
        edge = np.minimum(dxw, dyw)
        al = np.where(inside, 0.75 * np.clip(1 - edge / 90, 0, 1) ** 1.6, 1.0)
        im2[..., :3] = np.where(inside[..., None], 0.02, im2[..., :3])
        im2[..., 3] = al
        im2[..., :3] *= im2[..., 3:4]
        return im2.astype(np.float32)
    return static("panel", mk)


def side_tex():
    def mk():
        a = np.zeros((64, 64, 4), np.float32)
        g = np.linspace(0.45, 0.25, 64)[None, :]
        a[..., 0] = 0.55 * g
        a[..., 1] = 0.06 * g
        a[..., 2] = 0.12 * g
        a[..., 3] = 1
        return a
    return static("side", mk)


def bulb_pos():
    def mk():
        pts = []
        for i in range(30):
            k = i / 30
            # um das Fenster
            per = 2 * (2 * WIN_X + 2 * WIN_Y + 200)
            s = k * per
            L1, L2 = 2 * WIN_X + 100, 2 * WIN_Y + 100
            if s < L1:
                x, y = -WIN_X - 50 + s, -WIN_Y - 75
            elif s < L1 + L2:
                x, y = WIN_X + 75, -WIN_Y - 50 + (s - L1)
            elif s < 2 * L1 + L2:
                x, y = WIN_X + 50 - (s - L1 - L2), WIN_Y + 75
            else:
                x, y = -WIN_X - 75, WIN_Y + 50 - (s - 2 * L1 - L2)
            pts.append((x, y, PZ - 6))
        for i in range(16):
            pts.append((PX0 + 100 + i * (PX1 - PX0 - 200) / 15, PY0 + 22, PZ - 6))
            pts.append((PX0 + 100 + i * (PX1 - PX0 - 200) / 15, PY0 + 718, PZ - 6))
        return np.array(pts, float)
    return static("bulbs", mk)


def bulb_state(T, i, n):
    if T_OPA <= T < T_COU0 or 4.85 <= T < T_KH0:
        col = (1.0, 0.25, 0.2) if T < T_COU0 else (1.0, 0.65, 0.15)
        return col, (int(T * 7) % 2 == 0)
    if T >= T_KH:
        return (1.0, 0.85, 0.4), ((i + int(T * 16)) % 2 == 0)
    if T_KH0 <= T < T_KH:
        return (1.0, 0.85, 0.4), ((i + int(T * 24)) % 4 == 0)
    return (1.0, 0.85, 0.4), ((i + int(T * 12)) % 3 == 0)


def draw_bulbs(buf, cam, T):
    pts = bulb_pos()
    P_, z = cam.proj_many(pts)
    lay = np.zeros((H, W, 4), np.float32)
    g = np.zeros((H // 4, W // 4, 3), np.float32)
    for i, ((x, y), zz) in enumerate(zip(P_, z)):
        if zz < 50 or not (-40 < x < W + 40 and -40 < y < H + 40):
            continue
        col, on = bulb_state(T, i, len(pts))
        r = max(2, int(17 * cam.f / zz))
        c = col if on else (0.3, 0.18, 0.1)
        cv2.circle(lay, (int(x), int(y)), r + 2, (0.08, 0.05, 0.03, 1.0), -1)
        cv2.circle(lay, (int(x), int(y)), r, c + (1.0,), -1)
        if on:
            cv2.circle(lay, (int(x - r * 0.3), int(y - r * 0.3)), max(1, r // 3), (1, 1, 0.95, 1), -1)
            cv2.circle(g, (int(x / 4), int(y / 4)), max(1, int(r * 0.9 / 4)), col, -1)
    E.over(buf, lay)
    buf[..., :3] += cv2.resize(cv2.GaussianBlur(g, (0, 0), 5), (W, H)) * 0.8


def lever(buf, cam, T):
    """Hebel rechts am Automaten: wird gezogen und federt zurück."""
    if T < T_PULL0:
        a = 0.15
    elif T < T_PULL1:
        a = lerp(0.15, 2.0, seg(T, T_PULL0, T_PULL1) ** 2)
    else:
        d = T - T_PULL1
        a = 0.15 + 1.85 * math.exp(-d * 6) * math.cos(d * 9)
    piv = np.array([PX1 + 70, -80.0, PZ + 260])
    tip = piv + np.array([0, -math.cos(a), -math.sin(a)]) * 620
    (p0, z0), (p1, z1) = cam.proj(piv), cam.proj(tip)
    if z0 < 50 or z1 < 50:
        return
    lay = np.zeros((H, W, 4), np.float32)
    bw = cam.f / z0
    cv2.ellipse(lay, (int(p0[0]), int(p0[1])), (int(70 * bw), int(110 * bw)), 0, 0, 360, (0.25, 0.25, 0.28, 1), -1)
    for wdt, c in ((36, (0.35, 0.35, 0.4)), (22, (0.85, 0.85, 0.9)), (8, (1, 1, 1))):
        cv2.line(lay, (int(p0[0]), int(p0[1])), (int(p1[0]), int(p1[1])), c + (1.0,),
                 max(1, int(wdt * (cam.f / z0 + cam.f / z1) / 2)))
    r = int(75 * cam.f / z1)
    cv2.circle(lay, (int(p1[0]), int(p1[1])), r, (0.05, 0.02, 0.02, 1), -1)
    cv2.circle(lay, (int(p1[0]), int(p1[1])), int(r * 0.92), (0.85, 0.1, 0.1, 1), -1)
    cv2.circle(lay, (int(p1[0] - r * 0.3), int(p1[1] - r * 0.35)), max(1, int(r * 0.3)), (1, 0.7, 0.7, 1), -1)
    E.over(buf, cv2.GaussianBlur(lay, (0, 0), 0.8))


def reel_cam(T):
    if T < 1.0:
        k = ease_io(seg(T, 0, 1.0))
        return Cam.orbit((140, -180, PZ), lerp(2350, 2250, k), lerp(0.3, 0.24, k), -0.04, F_REEL)
    if T < 2.8:
        k = ease_io(seg(T, 1.0, 2.8))
        return Cam.orbit((lerp(140, 0, k), lerp(-180, 0, k), PZ), lerp(2250, 1235, k), lerp(0.24, 0.04, k), lerp(-0.04, 0, k),
                         F_REEL)
    if T < T_POP:
        yaw = lerp(0.04, 0.0, seg(T, 2.8, T_KH))
        punch = 0
        for t0, s in ((T_OPA, 0.035), (T_COU, 0.03), (T_KH, 0.06)):
            if T >= t0:
                punch += s * math.exp(-(T - t0) * 6)
        dolly = 40 * ease_io(seg(T, T_KH0, T_KH))
        return Cam.orbit((0, 0, PZ), 1235 - dolly, yaw, 0.0, F_REEL * (1 + punch))
    if T < 8.3:
        return Cam((0, 0, 0), 0, 0, F_REEL)
    if T < T_ZOOM:
        k = seg(T, 8.3, T_ZOOM)
        return Cam((0, 0, lerp(0, 60, k)), 0, 0, F_REEL * lerp(1.0, 1.05, k))
    return Cam((0, 0, 60 + 760 * seg(T, T_ZOOM, R_END) ** 2.6), 0, 0, F_REEL * 1.05)


def face_quad(theta):
    c = np.array([0.0, -RR * math.sin(theta), ZR - RR * math.cos(theta)])
    tan = np.array([0.0, -math.cos(theta), math.sin(theta)])
    X = np.array([1.0, 0, 0])
    return [c + X * -FWD / 2 + tan * FA / 2, c + X * FWD / 2 + tan * FA / 2, c + X * FWD / 2 - tan * FA / 2,
            c + X * -FWD / 2 - tan * FA / 2], c


def stamp_quad(theta, s, w=620, h=300):
    cs, c = face_quad(theta)
    X = np.array([1.0, 0, 0])
    tan = np.array([0.0, -math.cos(theta), math.sin(theta)])
    nrm = np.array([0.0, -math.sin(theta), -math.cos(theta)])
    c = c + nrm * 4 + tan * 40
    return [c - X * w / 2 * s + tan * h / 2 * s, c + X * w / 2 * s + tan * h / 2 * s,
            c + X * w / 2 * s - tan * h / 2 * s, c - X * w / 2 * s - tan * h / 2 * s]


def render_reel(T):
    cam = reel_cam(T)
    buf = reel_bg().copy()
    E.plane(buf, cam, carpet(), (-2400, FLOOR_R, 4200), (2, 0, 0), (0, 0, -2))
    sh = E.shadow_tex()
    E.quad3d(buf, cam, sh, [(PX0 - 300, FLOOR_R - 1, PZ + 1100), (PX1 + 300, FLOOR_R - 1, PZ + 1100),
                            (PX1 + 300, FLOOR_R - 1, PZ - 350), (PX0 - 300, FLOOR_R - 1, PZ - 350)], 0, 0.9)
    p = reel_pos(T)
    popped = T >= T_POP
    mach = E.new_buf()
    # Walze
    lay = E.new_buf()
    order = []
    for i in range(NC):
        th = ((i - p) * 2 * math.pi / NC + math.pi) % (2 * math.pi) - math.pi
        cs, c = face_quad(th)
        nrm = np.array([0.0, -math.sin(th), -math.cos(th)])
        v = cam.C - c
        facing = np.dot(nrm, v) / np.linalg.norm(v)
        if facing <= 0.02:
            continue
        order.append((cam.to_cam(c)[2], i, cs, facing, th))
    for z, i, cs, facing, th in sorted(order, key=lambda x: -x[0]):
        b = 0.1 + 0.9 * facing ** 1.6
        t = slot_tex() if (popped and i == I_KH and abs(th) < 0.3) else faces()[i]
        E.quad3d(lay, cam, t * np.array([b, b, b, 1], np.float32), cs)
        # Stempel NEIN / FAST
        for idx, t0, t1, word, fill, fg, rot in ((I_OPA, T_OPA + 0.35, T_COU0, "NEIN!", (230, 40, 40), (255, 255, 255),
                                                  8),
                                                 (I_COU, T_COU + 0.3, T_KH0, "FAST!", (255, 255, 255), (30, 30, 36),
                                                  -7)):
            if i == idx and t0 <= T < t1 + 0.25:
                s = lerp(2.2, 1.0, ease_out(seg(T, t0, t0 + 0.14), 2))
                op = 1 - seg(T, t1, t1 + 0.25)
                E.quad3d(lay, cam, stamp_tex(word, fill, fg, rot) * np.float32(b), stamp_quad(th, s), 0, op)
    spec = np.exp(-((E._GY[..., None] + 140) / 110) ** 2) * 0.14
    lay[..., :3] += spec * lay[..., 3:4]
    dp = reel_pos(T + 0.5 / FPS) - reel_pos(T - 0.5 / FPS)
    L = abs(dp) * FA * cam.f / D0 * 0.5
    if L > 3:
        lay = E.hblur(lay, min(L, 140), vertical=True)
    E.over(mach, lay)
    # Gehäuse
    for sx in (-1, 1):
        xs = PX0 if sx < 0 else PX1
        if (cam.C[0] - xs) * sx > 0:
            E.quad3d(mach, cam, side_tex(), [(xs, PY0, PZ + 700), (xs, PY0, PZ), (xs, PY1, PZ), (xs, PY1, PZ + 700)]
                     if sx < 0 else [(xs, PY0, PZ), (xs, PY0, PZ + 700), (xs, PY1, PZ + 700), (xs, PY1, PZ)])
    if cam.C[1] < PY0:
        E.quad3d(mach, cam, side_tex(), [(PX0, PY0, PZ + 700), (PX1, PY0, PZ + 700), (PX1, PY0, PZ), (PX0, PY0, PZ)])
    E.quad3d(mach, cam, panel_tex(), [(PX0, PY0, PZ), (PX1, PY0, PZ), (PX1, PY1, PZ), (PX0, PY1, PZ)])
    draw_bulbs(mach, cam, T)
    lever(mach, cam, T)
    # Gewinner-Leuchten
    if T_KH <= T < T_POP + 0.2:
        cs, _ = face_quad(0.0)
        Pp, _ = cam.proj_many(cs)
        g = np.zeros((H, W, 4), np.float32)
        a = 0.6 + 0.4 * math.sin((T - T_KH) * 18)
        cv2.polylines(g, [np.round(Pp * 4).astype(np.int32)], True, (1.0, 0.8, 0.3, 0), 60, shift=2)
        mach[..., :3] += cv2.GaussianBlur(g, (0, 0), 22)[..., :3] * a
    if popped:
        k = seg(T, T_POP, T_POP + 0.5)
        mach = cv2.GaussianBlur(mach, (0, 0), 0.1 + 7 * k)
        mach[..., :3] *= 1 - 0.5 * k
    E.over(buf, mach)
    # Karte fliegt heraus und dreht sich
    if popped:
        kf = ease_io(seg(T, T_FLIP0, T_FLIP1))
        kz = ease_out(seg(T, T_POP, T_FLIP1 + 0.1), 2.5)
        z = lerp(D0, Z_HERO, kz)
        a = math.pi * kf
        hh = lerp(FA, HERO_H, smooth(seg(kf, 0.35, 0.65)))
        c = np.array([0.0, -60 * math.sin(math.pi * kz), z])
        r = np.array([math.cos(a), 0.0, -math.sin(a)])
        n = np.array([math.sin(a), 0.0, math.cos(a)])
        up = np.array([0, -1.0, 0])
        cs = [c - r * FWD / 2 + up * hh / 2, c + r * FWD / 2 + up * hh / 2, c + r * FWD / 2 - up * hh / 2,
              c - r * FWD / 2 - up * hh / 2]
        front = math.cos(a) > 0
        t = faces()[I_KH] if front else E.tex(hero_img(T))
        if abs(math.sin(a)) > 0.03:
            edge = np.zeros((8, 8, 4), np.float32)
            edge[...] = (0.75, 0.55, 0.2, 1.0)
            for j in range(6, 0, -1):
                E.quad3d(buf, cam, edge, [q + n * 14 * j / 6 * (1 if front else -1) for q in cs])
        E.quad3d(buf, cam, t, cs)
        if T < T_FLIP1 + 0.4:
            g = np.zeros((H, W, 4), np.float32)
            Pp, _ = cam.proj_many(cs)
            cv2.fillConvexPoly(g, np.round(Pp * 4).astype(np.int32), (0.6, 0.45, 0.2, 0), shift=2)
            buf[..., :3] += cv2.GaussianBlur(g, (0, 0), 50)[..., :3] * 0.25 * (1 - seg(T, T_FLIP1, T_FLIP1 + 0.4))
    E.confetti3d(buf, cam, static("conf1", lambda: E.make_confetti(150, (0, 0, D0 - 100), 120, 1500, T_KH, 3)), T)
    if T >= T_FLIP1 - 0.05:
        E.confetti3d(buf, cam, static("conf2", lambda: E.make_confetti(90, (0, 100, Z_HERO + 80), 160, 1300,
                                                                        T_FLIP1 - 0.05, 7)), T)
    out = E.finish(buf, int(T * 30), warm=(0.02, 0.0, 0.01), cool=(0.0, -0.01, 0.04), bloom=0.32, thr=0.8)
    for t0, col, amt in ((T_OPA, (1, 0.2, 0.15), 0.25), (T_COU, (1, 0.7, 0.2), 0.18), (T_KH, (1, 1, 1), 0.5)):
        if t0 <= T < t0 + 0.25:
            k = amt * (1 - seg(T, t0, t0 + 0.25))
            out = out + (np.array(col, np.float32) - out) * k
    if T_KH0 <= T < T_KH:                                    # Spannung: Ränder dunkeln ab
        k = math.sin(seg(T, T_KH0, T_KH) * math.pi) * 0.25
        out = out * (1 - k * E._VIG[..., None] * 2.5)
    if T > T_ZOOM:
        k = seg(T, T_ZOOM, R_END)
        out = E.zoom_blur(out, 0.35 * k * k)
        out = out + (1 - out) * k ** 2.2
    return out


def reel_sfx(add, A, KS, tt, sweep, ding):
    prev = None
    for i in range(int((T_KH + 0.4) * FPS)):
        c = math.floor(reel_pos(i / FPS) + 0.5)
        if prev is not None and c != prev:
            add(A.tick(), i / FPS, 0.55)
        prev = c

    def buzzer(d=0.45):
        x = tt(d)
        s = np.sign(np.sin(2 * np.pi * 110 * x)) * 0.25 + np.sign(np.sin(2 * np.pi * 116 * x)) * 0.2
        return s * np.minimum(1, (d - x) * 10)
    add(A.whoosh(0.3), T_PULL0, 0.4)
    add(KS.thud(), T_PULL1, 0.8)
    add(A.tick(), T_PULL1, 0.8)
    add(A.whoosh(0.9), T_SPIN0, 0.5)
    add(KS.thud(), T_OPA, 0.8)
    add(A.stamp_hit(), T_OPA + 0.35, 0.6)
    add(buzzer(), 3.85, 0.6)
    add(KS.thud(), T_COU, 0.7)
    add(A.stamp_hit(), T_COU + 0.3, 0.5)
    add(buzzer(0.3), 5.0, 0.45)
    x = tt(T_KH - T_KH0)
    roll = np.zeros(len(x))
    tk = 0.0
    while tk < T_KH - T_KH0 - 0.05:
        i0 = int(tk * A.SR)
        hit = A.noise(int(0.03 * A.SR)) * np.exp(-np.arange(int(0.03 * A.SR)) / A.SR * 90) * (0.3 + 0.5 * tk)
        roll[i0:i0 + len(hit)] += hit[:len(roll) - i0]
        tk += lerp(0.09, 0.035, tk / (T_KH - T_KH0))
    add(roll, T_KH0, 0.8)
    add(KS.thud(), T_KH, 0.9)
    add(A.boom(45, 1.4), T_KH, 0.8)
    add(ding(), T_KH + 0.02, 0.8)
    add(A.whoosh(0.5), T_POP, 0.5)
    add(sweep(300, 900, 0.7, 0.18), T_FLIP0)
    add(A.boom(55, 1.0), T_FLIP1, 0.7)
    add(ding(), T_FLIP1, 0.5)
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
