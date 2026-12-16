"""Komponiert alle Frames für „UFC Roulette – Khabib Nurmagomedov“ (2,5D-Look).

  python compose.py <work> <outframes> [--range a b] [--frames t1,t2,...] [--jobs N]

Baut auf den Bausteinen der Joshua- (C) und McGregor-Videos (M) auf und ergänzt
Schnee, Regen, Staub im Scheinwerferlicht, Tränen, einen Bären und Khabibs Papacha.
"""
import importlib.util
import json
import math
import os
import random
import sys
from multiprocessing import Pool

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
MCDIR = os.path.join(HERE, "..", "conor_mcgregor")
sys.path.insert(0, MCDIR)
_spec = importlib.util.spec_from_file_location("mccompose", os.path.join(MCDIR, "compose.py"))
M = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M)
C, P = M.C, M.P
import fighters as F  # noqa: E402  (McGregor-Figuren + mma())

W, H, FPS = C.W, C.H, C.FPS
RED, YEL, WHITE, GOLD = C.RED, C.YEL, C.WHITE, C.GOLD
TOTAL = 95.4
Frame, plate, flash, glow_spot = C.Frame, C.plate, C.flash, C.glow_spot
seg, ease, ease_out, lerp, clamp = C.seg, C.ease, C.ease_out, C.lerp, C.clamp
font, text_w, draw_spaced = C.font, C.text_w, C.draw_spaced
stamp, name_plate, round_chip, fact_box = C.stamp, C.name_plate, C.round_chip, C.fact_box
blink, guard, slide_in, shake_at, fall_angle = C.blink, C.guard, C.slide_in, C.shake_at, C.fall_angle
camera_flashes, confetti, fight = C.camera_flashes, C.confetti, C.fight
C.REF = F.REF_UFC
GROUPS = None

# ------------------------------------------------------------------ Figuren
KH_BASE = dict(skin=(214, 168, 130), hair="buzz", hair_col=(28, 22, 18), beard="full", beard_col=(34, 26, 20),
               height=1.78, build=1.12, mouth="flat", brows="angry", name="khabib")
KH = F.mma(**KH_BASE, bottom_col=(24, 24, 28), band_col=(200, 30, 30))
KH_HAT = F.mma(**dict(KH_BASE, hat="papakha"), bottom_col=(24, 24, 28), band_col=(200, 30, 30))
KH_BARE = F.mma(**KH_BASE, bottom_col=(24, 24, 28), band_col=(200, 30, 30), gloves=None)
KH_SUIT = P.spec(**dict(KH_BASE, top="jacket", top_col=(30, 32, 40), sleeve="long", bottom="pants",
                        bottom_col=(30, 32, 40), shoes=(20, 20, 22), hat="papakha"))
KH_RED = P.spec(**dict(KH_BASE, hat="papakha", top="tracksuit", top_col=(120, 122, 128), top_col2=(150, 152, 158),
                       bottom="pants", bottom_col=(105, 107, 112), shoes=(30, 30, 32), eyes="red"))
KID = P.spec(**dict(KH_BASE, beard=None, height=1.32, build=0.82, top="tshirt", top_col=(40, 90, 170), sleeve="short",
                    bottom="pants", bottom_col=(50, 50, 60), shoes=(30, 30, 34), brows="normal", mouth="teeth",
                    name="kid"))
FATHER = P.spec(skin=(210, 165, 128), hair="sides", hair_col=(60, 56, 52), beard="mustache", beard_col=(50, 44, 40),
                top="tracksuit", top_col=(30, 50, 120), top_col2=(240, 240, 240), bottom="pants",
                bottom_col=(30, 50, 120), shoes=(30, 30, 34), height=1.72, build=1.2, belly=True, mouth="flat",
                hat="papakha", name="father")
MC = F.MC
POIRIER = F.POIRIER
GAETHJE = F.mma(skin=P.SKIN["light"], hair="buzz", hair_col=(110, 80, 55), beard="stubble", beard_col=(120, 85, 55),
                bottom_col=(245, 245, 245), band_col=(30, 30, 34), height=1.80, build=1.1, brows="angry", name="gaethje")
VICTIMS = [F.mma(skin=P.SKIN[sk], hair=hs, hair_col=(40, 30, 22), beard=bd, bottom_col=c, band_col=(240, 240, 240),
                 height=1.8, build=1.05, name=f"v{i}")
           for i, (sk, hs, bd, c) in enumerate((("light", "short", None, (30, 70, 200)),
                                                ("tan", "buzz", "stubble", (200, 30, 30)),
                                                ("brown", "short", None, (30, 130, 60)),
                                                ("pale", "blond", "stubble", (230, 180, 30))))]

# ------------------------------------------------------------------ Roulette
_order = [0, 3, 6, 1, 8, 2, 10, 4, 12, "KH", 5, 7, 9, 11, 13]
_figs = F.roulette_fighters()
_figs[0] = ("McGREGOR", F.mma(**dict(F.MC_BASE, brows="angry"), bottom_col=(24, 24, 28), band_col=F.GREEN,
                              extras=("tattoo",)))
C.CELLS = [("KHABIB", None) if o == "KH" else _figs[o] for o in _order]
C.N = len(C.CELLS)
N = C.N
TARGET = _order.index("KH")
SPIN_END = 4.6
REVEAL = 6.3


def roulette_pos(T):
    return ease_out(seg(T, 0.0, SPIN_END), 3.2) * (N + TARGET)


def header(img, sub, chip=None):
    C.pill(img, W / 2, 178, "UFC ROULETTE · KHABIB", 21)
    if sub:
        C.pill(img, W / 2, 218, sub, 19, dot=True)
    if chip:
        C.pill(img, W / 2, 258, chip, 15, fill=(10, 10, 10), outline=(200, 110, 45))


def dagestan_flag(img, cx, cy, w):
    h = w * 0.6
    d = ImageDraw.Draw(img)
    for sx in (-1, 1):
        d.line([(cx + sx * w * 0.35, cy - h / 2), (cx + sx * w * 0.2, cy - h / 2 - 60)], fill=(40, 40, 44), width=4)
    for k, c in enumerate(((30, 150, 70), (40, 90, 200), (210, 30, 40))):
        d.rectangle([cx - w / 2, cy - h / 2 + k * h / 3, cx + w / 2, cy - h / 2 + (k + 1) * h / 3], fill=c)
    d.rectangle([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], outline=P.OUT, width=4)


# ------------------------------------------------------------------ Partikel & Details
def snowfall(img, T, n=140, wind=40, seed=1, big=False):
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    r = random.Random(seed)
    for i in range(n):
        x0, y0 = r.uniform(0, W), r.uniform(0, H)
        v = r.uniform(60, 160)
        s = r.uniform(1.5, 4.5) * (1.6 if big else 1.0)
        x = (x0 + wind * T + math.sin(T * r.uniform(0.8, 2) + i) * 18) % W
        y = (y0 + v * T) % H
        d.ellipse([x - s, y - s, x + s, y + s], fill=(250, 252, 255, int(r.uniform(140, 230))))
    near = lay.filter(ImageFilter.GaussianBlur(0.6))
    img.alpha_composite(near)


def rain(img, T, n=170, seed=4):
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    r = random.Random(seed)
    for i in range(n):
        x0, y0 = r.uniform(0, W + 100), r.uniform(0, H)
        v = r.uniform(900, 1400)
        y = (y0 + v * T) % (H + 60) - 30
        x = x0 - (y - y0) * 0.12
        d.line([(x, y), (x - 4, y + 26)], fill=(190, 205, 230, 110), width=2)
    img.alpha_composite(lay)


def dust(img, T, cx=W / 2, top=0, bottom=900, n=60, seed=7):
    """Staub im Scheinwerferkegel."""
    r = random.Random(seed)
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for i in range(n):
        x = cx + r.uniform(-260, 260) + math.sin(T * r.uniform(0.2, 0.6) + i) * 30
        y = top + ((r.uniform(0, 1) * (bottom - top) - T * r.uniform(5, 20)) % (bottom - top))
        s = r.uniform(1, 2.6)
        d.ellipse([x - s, y - s, x + s, y + s], fill=(255, 235, 200, int(r.uniform(60, 160))))
    img.alpha_composite(lay)


def tears(img, x, y, scale, T, t0):
    if T < t0:
        return
    d = ImageDraw.Draw(img)
    for k, sx in enumerate((-1, 1)):
        for j in range(3):
            q = ((T - t0) * 0.9 + j / 3 + k * 0.17) % 1.0
            tx = x + sx * 6.2 * scale
            ty = y + q * 14 * scale
            s = 1.6 * scale * (1 - q * 0.3)
            d.ellipse([tx - s, ty - s * 1.3, tx + s, ty + s * 1.3], fill=(150, 200, 255), outline=(40, 70, 120))


def bear(img, x, y, h, T, lean=0.0, roar=False):
    """Flacher Cartoon-Bär (aufrecht stehend), Fußpunkt (x, y), Höhe h px."""
    k = h / 100.0
    im = Image.new("RGBA", (int(110 * k * 2), int(120 * k * 2)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    S = 2

    def e(cx, cy, rx, ry, col, ol=True):
        d.ellipse([(55 + cx - rx) * k * S, (110 - cy - ry) * k * S, (55 + cx + rx) * k * S, (110 - cy + ry) * k * S],
                  fill=col, outline=P.OUT if ol else None, width=int(2.4 * k * S) if ol else 0)
    fur, dark, light = (120, 72, 38), (90, 52, 26), (190, 140, 90)
    for sx in (-1, 1):
        e(sx * 14, 10, 10, 11, dark)
    e(0, 40, 30, 34, fur)
    e(0, 34, 18, 20, light, ol=False)
    for sx in (-1, 1):
        e(sx * 28, 58 + math.sin(T * 6 + sx) * 3, 9, 16, fur)
        e(sx * 32, 72 + math.sin(T * 6 + sx) * 3, 8, 7, dark)
    for sx in (-1, 1):
        e(sx * 14, 96, 7, 7, fur)
        e(sx * 14, 96, 3.5, 3.5, dark, ol=False)
    e(0, 82, 20, 17, fur)
    e(0, 76, 10, 7.5, light)
    e(0, 80, 3.6, 2.6, P.OUT, ol=False)
    for sx in (-1, 1):
        e(sx * 7.5, 87, 2.6, 2.9, (255, 255, 255))
        e(sx * 7.5, 86.5, 1.3, 1.5, P.OUT, ol=False)
    if roar:
        e(0, 71, 5.5, 4, (110, 20, 25))
    im = im.resize((int(110 * k), int(120 * k)), Image.LANCZOS).rotate(lean, resample=Image.BICUBIC, expand=True)
    img.alpha_composite(im, (int(x - im.width / 2), int(y - im.height + 10 * k)))


def glove_sprite(w, col=(24, 24, 28)):
    k = w / 40
    im = Image.new("RGBA", (int(44 * k), int(30 * k)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([2 * k, 6 * k, 30 * k, 26 * k], radius=9 * k, fill=col, outline=P.OUT, width=max(2, int(2 * k)))
    d.rectangle([26 * k, 9 * k, 40 * k, 23 * k], fill=col, outline=P.OUT, width=max(2, int(2 * k)))
    d.line([(6 * k, 12 * k), (24 * k, 12 * k)], fill=(70, 70, 76), width=max(1, int(1.5 * k)))
    return im


def papakha_sprite(w):
    k = w / 40
    im = Image.new("RGBA", (int(46 * k), int(30 * k)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    hc = (150, 145, 140)
    d.rounded_rectangle([3 * k, 6 * k, 43 * k, 28 * k], radius=7 * k, fill=hc, outline=P.OUT, width=max(2, int(2 * k)))
    for j in range(9):
        x = 6 * k + j * 4.3 * k
        d.ellipse([x - 3 * k, 3 * k, x + 3 * k, 9 * k], fill=(165, 160, 155) if j % 2 else (135, 130, 125))
        d.ellipse([x - 1.6 * k, 14 * k, x + 1.6 * k, 17 * k], fill=(120, 116, 112))
    return im


def triangle_glow(img, x, y, r, a):
    if a <= 0:
        return
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    pts = [(x + r * math.cos(math.radians(-90 + 120 * k)), y + r * math.sin(math.radians(-90 + 120 * k))) for k in range(3)]
    d.polygon(pts, outline=(255, 60, 40, int(255 * a)), width=8)
    C.add_light(img, lay.filter(ImageFilter.GaussianBlur(10)), (0, 0))
    img.alpha_composite(lay)


def vignette_close(img, k):
    """Bewusstlos: Ränder schließen sich, Bild wird dunkel und unscharf."""
    if k <= 0:
        return img
    im = img.filter(ImageFilter.GaussianBlur(6 * k))
    m = Image.new("L", img.size, 0)
    r = lerp(900, 40, k)
    ImageDraw.Draw(m).ellipse([W / 2 - r, H * 0.42 - r * 1.3, W / 2 + r, H * 0.42 + r * 1.3], fill=255)
    m = m.filter(ImageFilter.GaussianBlur(80))
    black = Image.new("RGBA", img.size, (0, 0, 0, 255))
    return Image.composite(im, black, m)


def ghost(img, sp, pose, where, alpha):
    """Halbtransparente graue Figur (Erinnerung)."""
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    C.put_char(lay, sp, pose, *where, shadow=False)
    lay = C.gray(lay.convert("RGBA"), (1.0, 0.95, 0.85)).convert("RGBA")
    a = lay.split()[3].point(lambda v: int(v * alpha))
    lay.putalpha(a)
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(1.2)))


# ------------------------------------------------------------------ Szenen
def sc_roulette(T):
    pos = roulette_pos(T)
    img = C.roulette_strip(T, pos)
    d = ImageDraw.Draw(img)
    if T > REVEAL - 0.4:
        k = ease(seg(T, REVEAL - 0.4, REVEAL))
        z = 1 + 1.4 * k
        cy = 610
        big = img.resize((int(W * z), int(H * z)), Image.BICUBIC)
        tx = W / 2 * z - W / 2
        ty = cy * z - lerp(cy, H / 2, k)
        img = big.crop((int(tx), int(ty), int(tx) + W, int(ty) + H))
        d = ImageDraw.Draw(img)
        # Schreck-Effekt beim Heranzoomen: Rotblitz + Zittern
        img = C.glitch(img, 0.6 * k)
        flash(img, 0.18 * k, (255, 0, 0))
    C.beams(img, T)
    M.title(img, 1 - seg(T, REVEAL - 0.45, REVEAL - 0.25))
    if T < REVEAL - 0.45:
        d.rectangle([W / 2 - 3, 300, W / 2 + 3, 905], fill=(255, 200, 30))
        d.ellipse([W / 2 - 9, 290, W / 2 + 9, 308], fill=(255, 200, 30))
    t_on = stamp_time()
    if t_on is not None:
        stamp(img, "AUSGEBROCHEN", W / 2, 1000, T - t_on, size=38)
    return img


_stamp_t = []


def stamp_time():
    if not _stamp_t:
        _stamp_t.append(None)
        for i in range(int(REVEAL * FPS)):
            pos = roulette_pos(i / FPS)
            near = round(pos)
            if near % N == TARGET and abs(pos - near) < 0.3:
                _stamp_t[0] = i / FPS
                break
    return _stamp_t[0]


def sc_reveal(T):
    fr = Frame("cell", zoom=lerp(1.12, 1.22, ease(seg(T, REVEAL, 12.4))), center=(540, 1010))
    pose = dict(la=(25, -152), ra=(25, -152), bob=math.sin(T * 4) * 0.8, blink=False)
    if T > 8.4:
        k = ease_out(seg(T, 8.4, 8.7))
        pose["ra"] = (lerp(25, 95, k), lerp(-152, -10, k))
        pose["mouth"] = "teeth"
    fr.layer("broken")
    dagestan_flag(fr.img, W / 2, 245, 130)
    fr.add(KH_RED, pose, "out", tint=(1.0, 0.85, 0.85))
    fr.flush()
    img = fr.img
    C.beams(img, T)
    if T > 7.7:
        stamp(img, "ULTRA COOKED", W / 2, 1110, T - 7.74, size=62, angle=-7, dur=1.6)
    d = ImageDraw.Draw(img)
    k = min(1.0, (T - 9.36) / 0.15)
    if k > 0:
        fs_ = 72
        a, b = "KHABIB ", "NURMAGOMEDOV"
        while True:
            f = font("mont", fs_)
            wa, wb = d.textlength(a, font=f), d.textlength(b, font=f)
            if wa + wb < W - 50:
                break
            fs_ -= 3
        x = W / 2 - (wa + wb) / 2
        y = 790 - 20 * (1 - k)
        lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ld = ImageDraw.Draw(lay)
        for s, col, xx in ((a, WHITE, x), (b, RED, x + wa)):
            ld.text((xx, y), s, font=f, fill=col, stroke_width=4, stroke_fill=(15, 0, 0))
        lay.putalpha(lay.split()[3].point(lambda v: int(v * k)))
        img.alpha_composite(lay)
    if T >= 10.84:
        fs = font("mont", 27)
        s1, s2 = "AUS ", "DAGESTAN"
        w1, w2 = text_w(d, s1, fs, 6), text_w(d, s2, fs, 6)
        x = W / 2 - (w1 + w2) / 2
        draw_spaced(d, (x, 880), s1, fs, WHITE, 6, 2, (10, 0, 0))
        draw_spaced(d, (x + w1, 880), s2, fs, (80, 150, 255), 6, 2, (10, 0, 0))
    if T < REVEAL + 0.25:
        img = C.glitch(img, 1 - seg(T, REVEAL, REVEAL + 0.25))
        flash(img, 0.5 * (1 - seg(T, REVEAL, REVEAL + 0.25)), (255, 30, 30))
    return img


def sc_teaser(T):
    fr = Frame("oct_empty", zoom=lerp(1.3, 1.45, seg(T, 12.4, 17.9)), center=(540, 1120))
    where = fr.anchor("C2", 0.0, C.KNEE)
    pose = dict(sit=True, head_dy=-2.5, gaze=(0, -1), brows="sad", mouth="frown", la=(150, -150), ra=(150, -150),
                blink=True)
    fr.add(KH_BARE, pose, where, shadow=False)
    fr.flush()
    img = fr.img
    x, y, ppm = where
    hh = KH_BARE["height"] * ppm
    for k, sx in enumerate((-1, 1)):
        g = glove_sprite(hh * 0.16)
        img.alpha_composite(g, (int(x + sx * hh * 0.32 - g.width / 2), int(y + hh * 0.02)))
    tears(img, x, y - hh * 0.62, hh / 104 * 1.1, T, 12.4)
    dust(img, T, x, 0, y)
    img = C.gray(img, (1.0, 0.93, 0.85))
    r = random.Random(int(T * FPS))
    if r.random() < 0.2:
        img = C.glitch(img, r.uniform(0.3, 1.0))
    stamp(img, "???", W / 2, 620, T - 15.32, size=90, angle=-6)
    if T < 12.5:
        flash(img, 1 - seg(T, 12.4, 12.5))
    return img


def sc_dagestan(T):
    pan = ease(seg(T, 17.9, 25.3))
    fr = Frame("dagestan", zoom=lerp(1.0, 1.18, pan), center=(lerp(540, 520, pan), lerp(960, 1080, pan)))
    if T >= 20.0:
        kx, ky, kp = fr.anchor("L", 0.15)
        push = math.sin(T * 7) * 0.04
        kid = dict(la=(95, -40), ra=(95, -40), gaze=(1, 0), brows="angry", mouth="teeth", blink=blink(T), bob=push * 20)
        fr.add(KID, kid, (kx + push * kp, ky, kp))
    if T >= 22.8:
        fx = slide_in(T, 22.8, 1.6, 0.6)
        fp = dict(blink=blink(T, 3), gaze=(1, 0), mouth="flat" if T < 24.6 else "open",
                  la=(30, -40), ra=(95, -5) if T > 24.5 else (30, -40))
        fr.add(FATHER, fp, fr.anchor("L", -0.62 - fx))
    fr.flush(tint=(0.97, 0.99, 1.05))
    img = fr.img
    if T >= 20.0:
        bx, by, bp = fr.anchor("R", -0.35)
        q = ease_out(seg(T, 20.0, 20.5))
        bear(img, bx + (1 - q) * 300, by, 1.75 * bp, T, lean=8 + math.sin(T * 7) * 4, roar=(T % 1.2) < 0.5)
        if T < 22.8:
            stamp(img, "9 JAHRE ALT", W / 2, 1060, T - 20.54, size=40, angle=-5, dur=1.8)
    snowfall(img, T, 150, 50, 1)
    snowfall(img, T * 1.3, 40, 70, 2, big=True)
    if T >= 24.64:
        n = 1 + int(seg(T, 24.64, 25.3) * 364)
        round_chip(img, f"TAG {n}", 0.3, y=440, dur=5, col=WHITE)
    return img


def sc_streak(T):
    hits = [26.4, 27.74, 28.78]
    idx = sum(1 for h in hits if T >= h - 0.6)
    fr = C.ring_frame("oct_blue", T, 25.3, 33.0, 1.03, 1.1, shake=shake_at(T, hits, 10))
    if T < 29.8:
        v = VICTIMS[min(idx, len(VICTIMS) - 1)]
        h = hits[min(idx, len(hits) - 1)]
        rot_b = fall_angle(T, h, side=-1, max_a=84, dur=0.3) if T >= h - 0.05 else 0
        fight(fr, T, KH, v, hits_a=[h - 0.15], tint=(0.95, 0.97, 1.05), rot_b=rot_b,
              dx_b=slide_in(T, h - 0.6, 2.4, 0.3) if idx > 0 else 0.0,
              extra_b=dict(blink=True, mouth="o") if T > h else None,
              extra_a=dict(mouth="flat", brows="angry"))
    else:
        v = VICTIMS[3]
        fr.add(v, dict(blink=True, mouth="o", brows="sad", la=(8, -10), ra=(100 + 40 * math.sin(T * 20), 0)),
               fr.anchor("C2", -0.75), rot=-88, shadow=False)
        fr.add(KH, dict(sit=True, head_dy=-1, la=(28, 0), ra=(28, 0), mouth="teeth", gaze=(-0.6, -1), blink=blink(T, 2),
                        bob=math.sin(T * 9) * 0.8), fr.anchor("C2", 0.25, C.KNEE * 0.6))
        fr.flush(tint=(0.95, 0.97, 1.05))
    img = fr.img
    camera_flashes(img, T, 120, 520, 10, 31)
    wins = sum(1 for h in hits if T >= h)
    if wins:
        C.counter(img, "SIEGE IN FOLGE", 10 + wins * 3 if T < 29.8 else 22, T - hits[0])
    for h in hits:
        if h < T < h + 0.1:
            flash(img, 0.35)
    if T >= 31.5:
        round_chip(img, "KEINE CHANCE", T - 31.5, y=650, dur=1.5, col=RED)
    return img


def sc_champ(T):
    ax, ay, ppm = plate("oct_red").anc["C2"]
    fr = Frame("oct_red", zoom=lerp(1.35, 1.45, seg(T, 33.0, 35.3)), center=(ax, ay - 0.85 * ppm))
    k = ease_out(seg(T, 33.3, 33.6))
    fr.add(KH, dict(la=(lerp(25, 155, k), 20), ra=(lerp(25, 155, k), 20), props=("beltup",), mouth="smile",
                    brows="normal", blink=blink(T)), "C2")
    fr.flush(tint=(1.02, 0.97, 0.95))
    img = fr.img
    camera_flashes(img, T, 120, 900, 26, 33)
    confetti(img, T, 33.3, gold=True, n=90)
    stamp(img, "CHAMPION", W / 2, 1060, T - 34.4, size=54, angle=-6, col=GOLD)
    if T < 33.1:
        flash(img, 1 - seg(T, 33.0, 33.1))
    return img


def insult_chips(img, T):
    for k, (t, s) in enumerate(((38.36, "SEIN VATER"), (39.34, "SEINE RELIGION"), (40.5, "SEIN LAND"))):
        if T >= t:
            age = T - t
            q = ease_out(age / 0.15)
            d = ImageDraw.Draw(img)
            f = font("anton", int(44 * (1.3 - 0.3 * q)))
            tw = d.textlength(s, font=f)
            y = 330 + k * 82
            x0 = W / 2 - tw / 2 - 30 + (1 - q) * 80
            d.rounded_rectangle([x0, y, x0 + tw + 60, y + 66], radius=10, fill=(200, 20, 25), outline=(20, 0, 0), width=4)
            d.text((x0 + 30, y + 4), s, font=f, fill=WHITE)
            d.line([(x0 + 14, y + 34), (x0 + tw + 46, y + 34)], fill=(20, 0, 0), width=0)


def sc_presser(T):
    fr = Frame("presser", zoom=lerp(1.05, 1.18, ease(seg(T, 35.3, 41.2))), center=(540, 1080))
    talk = int(T * 7) % 2 == 0
    mc = dict(blink=blink(T), gaze=(1, 0), mouth="open" if talk and T > 37.7 else "grin")
    if T > 37.7:
        mc["ra"] = (95, -5)
    kh = dict(blink=blink(T, 3), gaze=(-1, 0), mouth="flat", brows="angry")
    fr.add(MC["suit"], mc, "L")
    fr.add(KH_SUIT, kh, "R")
    fr.flush(tint=(1.0, 0.97, 0.95))
    img = fr.img
    camera_flashes(img, T, 500, 1250, 12 if T < 37.7 else 30, 35)
    name_plate(img, "CONOR", "McGREGOR", T - 36.42, dur=1.2)
    insult_chips(img, T)
    if T > 40.5:
        x, y, ppm = fr.anchor("R")
        glow_spot(img, x, y - 1.6 * ppm, 160, (255, 30, 20), 0.35 + 0.15 * math.sin(T * 12))
    return img


def sc_bus(T):
    hit = 42.9
    sh = shake_at(T, [hit], 18)
    fr = Frame("bus", zoom=lerp(1.08, 1.15, seg(T, 41.2, 44.2)), center=(540, 1000), shake=sh)
    k = ease_out(seg(T, 41.45, 41.85))
    q2 = seg(T, 41.9, 42.15)
    pose = dict(blink=blink(T), gaze=(1, 0.3), mouth="teeth", brows="angry",
                la=(lerp(150, 70, q2), 10), ra=(lerp(150, 70, q2), 10))
    if T < 41.45:
        pose.update(la=(lerp(20, 150, k), 10), ra=(lerp(20, 150, k), 10))
    # Khabib hinter der Scheibe
    wx, wy, ppm = fr.anchor("win")
    win = Image.new("RGBA", fr.img.size, (0, 0, 0, 0))
    C.put_char(win, KH_SUIT, dict(gaze=(-1, 0.2), blink=blink(T, 5), brows="angry" if T > hit else "normal",
                                  mouth="o" if T > hit else "flat"),
               wx + 0.1 * ppm, wy + 1.15 * ppm, ppm * 0.95, shadow=False, tint=(0.7, 0.75, 0.85))
    m = Image.new("L", fr.img.size, 0)
    ImageDraw.Draw(m).rectangle([wx - 0.8 * ppm, wy - 0.45 * ppm, wx + 0.8 * ppm, wy + 0.45 * ppm], fill=255)
    fr.img.paste(win, (0, 0), Image.composite(win.split()[3], Image.new("L", win.size, 0), m))
    fr.add(MC["street"], pose, "mc")
    hands = fr.flush(tint=(0.9, 0.97, 1.0))
    img = fr.img
    hx, hy = hands.get("mc", {}).get("R", (wx, wy))
    if T < 41.95:
        s = M.dolly_sprite(ppm / 180)
        img.alpha_composite(s, (int(hx - s.width / 2), int(hy - s.height)))
    elif T < hit:
        q = seg(T, 41.95, hit)
        s = M.dolly_sprite(ppm / 180).rotate(-q * 300, expand=True, resample=Image.BICUBIC)
        x = lerp(hx, wx, q)
        y = lerp(hy - 60, wy, q) - math.sin(q * math.pi) * 160
        img.alpha_composite(s, (int(x - s.width / 2), int(y - s.height / 2)))
    else:
        M.crack(img, wx, wy, 0.75 * ppm)
        if T < hit + 0.15:
            flash(img, 0.5 * (1 - seg(T, hit, hit + 0.15)))
        r = random.Random(5)
        age = T - hit
        for i in range(30):
            vx, vy = r.uniform(-260, 260), r.uniform(-320, 60)
            x = wx + vx * age
            y = wy + vy * age + 900 * age * age
            if y < H:
                ImageDraw.Draw(img).polygon([(x, y), (x + 8, y + 3), (x + 3, y + 9)], fill=(200, 220, 240))
    return img


def sc_ufc229(T):
    sh = shake_at(T, [45.2, 51.64], 14)
    fr = C.ring_frame("oct_green", T, 44.2, 51.6, 1.03, 1.08, shake=sh)
    td = 45.14
    if T < td:
        fight(fr, T, KH, MC["mma"], hits_a=[44.6], hits_b=[44.85], tint=(0.95, 1.02, 0.95), ref=True)
    elif T < 49.5:
        tap = 47.9 < T < 48.9
        mcp = dict(blink=blink(T), mouth="o", brows="sad", gaze=(0, 1), la=(8, -10),
                   ra=((100 + 50 * math.sin(T * 30)) if tap else 40, 0))
        fr.add(MC["mma"], mcp, fr.anchor("C2", 0.75), rot=88, shadow=False)
        khp = dict(sit=True, head_dy=-1, la=(28, 0), ra=(28, 0), mouth="teeth", brows="angry", gaze=(0.6, -1),
                   blink=blink(T, 2), bob=math.sin(T * 9) * 0.8)
        fr.add(KH, khp, fr.anchor("C2", -0.25, C.KNEE * 0.6))
        fr.add(C.REF, dict(gaze=(1, 0.5), la=(90, 0) if T > 48.3 else (8, -10), mouth="open" if T > 48.3 else "flat"),
               "ref2", z=-1)
        fr.flush(tint=(0.95, 1.02, 0.95))
    else:
        q = seg(T, 49.5, 50.6)
        a = fr.anchor("C2", -0.2)
        b = fr.anchor("Lfar", -1.4, 0.9)
        x = lerp(a[0], b[0], ease(q))
        y = lerp(a[1], b[1], ease(q)) - math.sin(q * math.pi) * 140
        fr.add(MC["mma"], dict(sit=True, head_dy=-2, mouth="o", brows="sad", la=(18, -45), ra=(18, -45)),
               fr.anchor("Rfar", -0.3, C.KNEE), shadow=False)
        fr.add(KH, dict(la=(150, 20), ra=(150, 20), mouth="teeth", brows="angry", gaze=(-1, -0.5)),
               (x, y, a[2]), rot=25 * q, shadow=q < 0.1)
        fr.flush(tint=(0.95, 1.02, 0.95))
    img = fr.img
    camera_flashes(img, T, 120, 520, 10, 37)
    if 45.7 <= T < 47.4:
        n = 1 + min(3, int(seg(T, 45.76, 46.7) * 4))
        round_chip(img, f"RUNDE {n}", 0.2, dur=5)
    stamp(img, "AUFGEGEBEN", W / 2, 1060, T - 48.5, size=44, angle=-6, dur=0.95)
    if T > 49.5:
        r = random.Random(int(T * FPS))
        d = ImageDraw.Draw(img)
        for _ in range(25):
            x, y = r.uniform(0, W), r.uniform(400, 1000)
            d.line([(x, y), (x + r.uniform(-30, 30), y + r.uniform(-30, 30))], fill=(255, 200, 80), width=3)
    if T > 51.6:
        C.beams(img, T, 1.3)
        if int(T * 10) % 3 == 0:
            flash(img, 0.12, (255, 40, 40))
        stamp(img, "CHAOS", W / 2, 620, T - 51.64, size=70, angle=-8)
    return img


def sc_poirier(T):
    fr = C.ring_frame("oct_red", T, 52.5, 57.9, 1.03, 1.1)
    if T < 53.6:
        fight(fr, T, KH, POIRIER, hits_a=[52.9, 53.3], hits_b=[53.1], tint=(1.03, 0.95, 0.93), ref=True,
              dx_b=slide_in(T, 52.55, 2.2, 0.35))
    else:
        tap = 54.0 < T < 55.0
        pp = dict(sit=True, head_dy=-2.0, mouth="o", brows="sad", gaze=(0, 0), la=(20, -40),
                  ra=((60 + 50 * math.sin(T * 30)) if tap else 30, -20), blink=blink(T))
        wa = fr.anchor("C2", 0.2, C.KNEE)
        wb = fr.anchor("C2", -0.05)
        wb = (wb[0], wb[1] - 0.25 * wb[2], wb[2] * 0.99)
        fr.add(KH, dict(la=(120, -95), ra=(120, -95), gaze=(0.4, -0.8), mouth="teeth", brows="angry",
                        blink=blink(T, 4)), wb, z=0)
        fr.add(POIRIER, pp, wa, shadow=False)
        fr.flush(tint=(1.03, 0.95, 0.93))
    img = fr.img
    camera_flashes(img, T, 120, 520, 10, 39)
    name_plate(img, "DUSTIN", "POIRIER", T - 53.66, dur=1.0)
    if T >= 54.98:
        M.clock(img, "28:0", T - 54.98, y=330, col=GOLD)
    stamp(img, "UNGESCHLAGEN", W / 2, 1060, T - 56.6, size=46, angle=-6, col=GOLD)
    return img


def sc_memorial(T):
    fr = Frame("memorial", zoom=lerp(1.0, 1.15, ease(seg(T, 57.9, 62.2))), center=(540, 1000))
    img = fr.img
    x, y, ppm = fr.anchor("chair")
    a = 1.0 - seg(T, 58.44, 59.6)
    if a > 0:
        ghost(img, FATHER, dict(sit=True, gaze=(0, 0), mouth="smile", brows="normal", la=(10, -40), ra=(10, -40)),
              (x, y, ppm), a)
    if T > 59.4:
        ps = papakha_sprite(0.36 * ppm)
        img.alpha_composite(ps, (int(x - ps.width / 2), int(y - ps.height * 0.62)))
    # Kerze
    cx, cy = x + 0.75 * ppm, y + 0.45 * ppm
    d = ImageDraw.Draw(img)
    d.rectangle([cx - 8, cy - 46, cx + 8, cy], fill=(240, 235, 220), outline=P.OUT, width=2)
    fl = 1 + 0.15 * math.sin(T * 17) + 0.1 * math.sin(T * 29)
    d.ellipse([cx - 5, cy - 64 * fl, cx + 5, cy - 46], fill=(255, 200, 90))
    glow_spot(img, cx, cy - 55, 120, (255, 170, 80), 0.45)
    rain(img, T)
    img = C.gray(img, (1.0, 0.97, 0.92))
    if T < 58.0:
        flash(img, 1 - seg(T, 57.9, 58.0), (0, 0, 0))
    if T >= 58.44:
        C.fact_box(img, "ABDULMANAP NURMAGOMEDOV", "2020", T - 58.44, cy=640) if T < 59.9 else None
    return img


def sc_final(T):
    if T < 66.2:
        k = ease(seg(T, 62.2, 65.6))
        fr = Frame("oct_empty", zoom=lerp(1.25, 1.0, k), center=(540, lerp(800, 1120, k)))
        hat = T < 64.0
        fr.add(KH_HAT if hat else KH, dict(guard(T) if not hat else dict(), gaze=(0, 0), blink=blink(T), brows="angry"),
               fr.anchor("C2"))
        fr.flush(tint=(1.0, 0.95, 0.88))
        img = fr.img
        dust(img, T, W / 2, 0, 900, 70)
        if T >= 64.72:
            M.big_year(img, "2020", T - 64.72)
            round_chip(img, "OKTOBER", T - 64.22, y=640, dur=1.4, col=WHITE)
        if T < 62.3:
            flash(img, 1 - seg(T, 62.2, 62.3))
        return img
    tri = 71.64
    out = 75.1
    sh = shake_at(T, [68.3, 68.75, 69.25], 12)
    z = lerp(1.03, 1.12, seg(T, 66.2, 71.6))
    if T > tri:
        z = lerp(1.12, 1.45, ease(seg(T, tri, out)))
    gx, gy, gp = plate("oct_empty").anc["C2"]
    cy = lerp(1120, gy - 0.8 * gp, ease(seg(T, tri, tri + 1.2))) if T > tri else 1120
    fr = Frame("oct_empty", zoom=z, center=(540 if T < tri else lerp(540, gx, seg(T, tri, tri + 1.2)), cy), shake=sh)
    if T < tri:
        fight(fr, T, KH, GAETHJE, hits_a=[70.1], hits_b=[68.3, 68.75, 69.25], tint=(1.0, 0.95, 0.88),
              dx_b=slide_in(T, 66.25, 2.6, 0.45), ref=True,
              extra_b=dict(mouth="teeth", brows="angry"))
        img = fr.img
    elif T < 76.3:
        # Dreieckswürger in Zeitlupe
        st = (T - tri) * 0.35
        gp_ = dict(sit=True, head_dy=-2.5, mouth="o", brows="sad", gaze=(0, -0.5), la=(30, -40), ra=(40, -30),
                   blink=T > 74.9, bob=math.sin(st * 6) * 0.5)
        fr.add(KH, dict(blink=blink(T), mouth="teeth", brows="angry", la=(150, -120), ra=(150, -120), gaze=(1, -1)),
               fr.anchor("C2", -0.85), rot=-80, shadow=False)
        wa = fr.anchor("C2", 0.0, C.KNEE)
        fr.add(GAETHJE, gp_, wa, shadow=False)
        fr.flush(tint=(1.0, 0.95, 0.88))
        img = fr.img
        x, y, ppm = wa
        h = GAETHJE["height"] * ppm
        triangle_glow(img, x, y - h * 0.62, h * 0.32, seg(T, tri + 0.3, 73.88) * (0.7 + 0.3 * math.sin(T * 8)))
        img = vignette_close(img, seg(T, 74.84, 76.0))
    else:
        k = ease(seg(T, 76.3, 77.4))
        fr = Frame("oct_empty", zoom=lerp(1.45, 1.3, k), center=(gx, gy - 0.8 * gp))
        kneel = T > 77.18
        hands_face = T < 79.44 or T > 81.5
        pose = dict(sit=kneel, head_dy=-2.5 if kneel else 0, gaze=(0, -1), brows="sad", mouth="frown", blink=True,
                    la=(150, -150) if hands_face else (25, -25), ra=(150, -150) if hands_face else (25, -25))
        sp = KH if T < 79.44 else KH_BARE
        where = fr.anchor("C2", 0.0, C.KNEE if kneel else 0)
        fr.add(GAETHJE, dict(blink=True, mouth="o", la=(8, -10), ra=(8, -10)), fr.anchor("C2", 1.4), rot=-88,
               shadow=False, alpha=0.9)
        if T > 83.5:
            ghost(fr.img, FATHER, dict(gaze=(-0.4, 0), mouth="smile", brows="normal", la=(8, -10), ra=(8, -10)),
                  fr.anchor("ref2", 0.55), 0.5 * seg(T, 83.5, 84.4))
        fr.add(sp, pose, where, shadow=not kneel)
        fr.flush(tint=(1.0, 0.95, 0.88))
        img = fr.img
        x, y, ppm = where
        h = KH["height"] * ppm
        if T >= 79.6:
            q = ease_out(seg(T, 79.6, 80.8))
            for sx in (-1, 1):
                g = glove_sprite(h * 0.16)
                gy0 = lerp(y - h * 0.4, y + h * 0.02, q)
                img.alpha_composite(g, (int(x + sx * h * 0.32 - g.width / 2), int(gy0)))
        tears(img, x, y - h * (0.62 if kneel else 0.82), h / 104 * 1.1, T, 77.6)
        glow_spot(img, x, y - h * 0.4, 420, (255, 230, 180), 0.12)
        dust(img, T, x, 0, y, 90)
        if 81.54 <= T < 83.4:
            round_chip(img, "VERSPRECHEN AN DIE MUTTER", T - 81.54, y=440, dur=1.9, col=WHITE)
        if T < 76.45:
            img = vignette_close(img, 1 - seg(T, 76.3, 76.45))
    if T < tri:
        camera_flashes(img, T, 120, 520, 4, 41)
        name_plate(img, "JUSTIN", "GAETHJE", T - 66.84, dur=1.2)
        round_chip(img, "DAS BIST DU", T - 67.4, y=440, dur=0.7, col=WHITE)
        round_chip(img, "RUNDE 2", T - 70.48, y=440, dur=1.1)
        for h_ in (68.3, 68.75, 69.25):
            if h_ < T < h_ + 0.08:
                flash(img, 0.3, (255, 220, 150))
    elif T < 76.3:
        stamp(img, "DREIECKSWÜRGER", W / 2, 1060, T - 73.88, size=44, angle=-6, dur=1.0)
    return img


def sc_end(T):
    if T < 89.9:
        k = ease(seg(T, 86.0, 89.9))
        gx, gy, gp = plate("oct_empty").anc["C2"]
        fr = Frame("oct_empty", zoom=lerp(1.3, 1.15, k), center=(gx, gy - 0.8 * gp))
        fr.add(KH_BARE, dict(la=(150, 15), ra=(150, 15), mouth="smile", brows="normal", gaze=(0, -0.3), blink=blink(T)),
               "C2")
        fr.flush(tint=(1.0, 0.95, 0.88))
        img = fr.img
        dust(img, T, W / 2, 0, 900, 90)
        confetti(img, T, 86.22, gold=True, n=90)
        M.clock(img, "29:0", T - 86.22, y=330, col=GOLD)
        stamp(img, "UNBESIEGT", W / 2, 1060, T - 87.92, size=56, angle=-6, col=GOLD)
        if T < 86.3:
            flash(img, 0.7 * (1 - seg(T, 86.2, 86.3)), (255, 230, 160))
        return img
    pos = N * 2 + TARGET - 6 + ease_out(seg(T, 89.9, 92.6), 2.5) * 6
    img = C.roulette_strip(T, pos)
    C.beams(img, T)
    M.title(img)
    d = ImageDraw.Draw(img)
    d.rectangle([W / 2 - 3, 300, W / 2 + 3, 905], fill=(255, 200, 30))
    if T > 91.48:
        stamp(img, "DU?", W / 2, 1000, T - 91.48, size=70, angle=-6)
    if T > 93.8:
        M.comment_icon(img, T - 93.8)
    if T < 90.0:
        flash(img, 1 - seg(T, 89.9, 90.0))
    if T > 95.05:
        flash(img, seg(T, 95.05, 95.4), (0, 0, 0))
    return img


SHOTS = [
    (0.0, "roulette", sc_roulette, None),
    (REVEAL, "reveal", sc_reveal, None),
    (12.4, "teaser", sc_teaser, None),
    (17.9, "dagestan", sc_dagestan, ("DAGESTAN · 1997", "KINDHEIT")),
    (25.3, "streak", sc_streak, ("UFC · 2012–2017", "SIEGESSERIE")),
    (33.0, "champ", sc_champ, ("NEW YORK · 07.04.2018", "UFC 223")),
    (35.3, "presser", sc_presser, ("NEW YORK · 2018", "PRESSEKONFERENZ")),
    (41.2, "bus", sc_bus, ("NEW YORK · 05.04.2018", "BROOKLYN")),
    (44.2, "ufc229", sc_ufc229, ("LAS VEGAS · 06.10.2018", "UFC 229")),
    (52.5, "poirier", sc_poirier, ("ABU DHABI · 07.09.2019", "UFC 242")),
    (57.9, "memorial", sc_memorial, ("DAGESTAN · 03.07.2020", None)),
    (62.2, "final", sc_final, ("ABU DHABI · 24.10.2020", "UFC 254")),
    (86.0, "end", sc_end, None),
]


def shot_at(T):
    cur = SHOTS[0]
    for s in SHOTS:
        if T >= s[0]:
            cur = s
    return cur


def header_for(name, T):
    if name == "final" and 74.84 < T < 76.45:
        return None
    for t0, n, fn, hd in SHOTS:
        if n == name:
            return hd
    return None


RED_WORDS = {"ausgebrochen", "du.", "cooked.", "dagestan.", "ende,", "weinen.", "bergen.", "bären.", "tag.", "ufc",
             "hoch.", "champion.", "mcgregor.", "vater,", "religion,", "land.", "busfenster.", "boden.", "ab.",
             "chaos.", "poirier.", "28", "niederlage.", "stirbt", "vater.", "dran.", "2020.", "gaethje.", "härter",
             "dreieckswürger.", "bewusstlos.", "weint.", "boden.", "mutter", "wieder.", "29", "null.", "besiegt.",
             "kommentare."}
FIX = {"guckt.": "cooked.", "Rabib": "Khabib", "Rabib?": "Khabib?", "Bleibt": "Bleib", "Connor": "Conor",
       "Gagey.": "Gaethje.", "ehrlich.": "ehrlich:", "Null.": "null."}


def load_words():
    raw = json.load(open(os.path.join(C.WORK, "words.json")))
    merged = []
    for w in raw:
        w = dict(w)
        if merged and w["w"].startswith("-"):
            merged[-1]["w"] += w["w"]
            merged[-1]["e"] = w["e"]
            continue
        merged.append(w)
    out = []
    for w in merged:
        s = FIX.get(w["w"], w["w"])
        if w["w"] == "Rabib" and w["s"] < 12:
            s = "Khabib"
        out.append({"w": s, "t0": w["s"], "t1": w["e"], "red": s.lower() in RED_WORDS})
    for w in out:
        if w["w"] == "UFC" and w["t0"] > 20:
            w["red"] = False
        if w["w"].startswith("Vater") and w["t0"] < 30:
            w["red"] = False
    return out


def render_frame(args):
    i, dst = args
    if os.path.exists(dst):
        return
    T = i / FPS
    t0, name, fn, _ = shot_at(T)
    img = fn(T)
    age = T - t0
    if 0 <= age < 0.12 and name not in ("roulette",):
        z = 1 + 0.06 * (1 - age / 0.12)
        im2 = img.resize((int(W * z), int(H * z)), Image.BICUBIC)
        img = im2.crop((int((im2.width - W) / 2), int((im2.height - H) / 2), int((im2.width - W) / 2) + W,
                        int((im2.height - H) / 2) + H))
    if img.mode != "RGBA":
        img = img.convert("RGBA")
    if name in ("roulette", "reveal") or (name == "end" and T > 89.9):
        r = random.Random(i)
        if r.random() < 0.08 or (1.92 <= T < 2.0) or (i in (2, 3)):
            C.lightning(img, i, r.uniform(0.6, 1.0))
            flash(img, 0.12, (255, 60, 60))
    hd = header_for(name, T)
    if hd:
        header(img, *hd)
    if name == "roulette" or (name == "end" and T > 89.9):
        C.captions(img, GROUPS, T, y=1090, size=58)
    elif name == "reveal":
        C.captions(img, GROUPS, T, y=960, size=58)
    else:
        C.captions(img, GROUPS, T)
    warm = 0.6 if name in ("roulette", "reveal", "teaser") else (0.3 if name in ("dagestan", "memorial") else 1.0)
    out = C.grade(img, i, warm=warm)
    out.save(dst, compress_level=1)


def init(work):
    global GROUPS
    C.WORK = work
    GROUPS = C.caption_groups(load_words())


def main():
    work, dst = sys.argv[1:3]
    a, b = 0, int(TOTAL * FPS)
    jobs = 4
    args = sys.argv[3:]
    if "--range" in args:
        i = args.index("--range")
        a, b = int(float(args[i + 1]) * FPS), int(float(args[i + 2]) * FPS)
    if "--jobs" in args:
        jobs = int(args[args.index("--jobs") + 1])
    if "--frames" in args:
        fl = [int(float(x) * FPS) for x in args[args.index("--frames") + 1].split(",")]
    else:
        fl = list(range(a, b))
    os.makedirs(dst, exist_ok=True)
    init(work)
    todo = [(i, os.path.join(dst, f"f{i:05d}.png")) for i in fl]
    with Pool(jobs, initializer=init, initargs=(work,)) as p:
        p.map(render_frame, todo, chunksize=4)
    print(f"{len(todo)} Frames")


if __name__ == "__main__":
    main()
