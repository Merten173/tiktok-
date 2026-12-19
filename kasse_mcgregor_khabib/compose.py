"""Komponiert alle Frames für „Wer verprügelt dich? Wer beschützt dich?“ – McGregor an der Kasse.

  python compose.py <work> <outframes> [--range a b] [--frames t1,t2,...] [--jobs N]

Flacher 2D-Comic-Look, komplett in PIL gezeichnet (keine Blender-Platten):
Doppel-Roulette (oben Gegner, unten Beschützer), Sunburst-Karten mit großen Namen,
Grill-Gag „komplett gegrillt“, Supermarkt mit laufendem Kassenband, Kasse-3-Durchsage,
Khabib aus der Personaltür, Takedown aufs Band, Scanner „1x CONOR 0,42 €“.
Kamera-Effekte (Zoom-Punches, Wackler, Wischer) kommen aus islam_dulatov/fx.py.
"""
import importlib.util
import json
import math
import os
import random
import sys
from multiprocessing import Pool

from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


D = _load("idcompose", os.path.join(ROOT, "islam_dulatov", "compose.py"))
fx = D.fx
FM, K, M, C, P = D.FM, D.K, D.M, D.C, D.P
F = _load("mcfighters", os.path.join(ROOT, "conor_mcgregor", "fighters.py"))

W, H, FPS = C.W, C.H, C.FPS
RED, YEL, WHITE = C.RED, C.YEL, C.WHITE
OUT = P.OUT
TOTAL = 113.6
flash, glow_spot = C.flash, C.glow_spot
seg, ease, ease_out, lerp, clamp = C.seg, C.ease, C.ease_out, C.lerp, C.clamp
font, stamp, round_chip, confetti = C.font, C.stamp, C.round_chip, C.confetti
speech = M.speech
GROUPS = None
CAM = None

# ------------------------------------------------------------------ Figuren
MC = dict(F.MC["suit"], name="mc")
MC_SAD = dict(MC, mouth="frown", brows="sad", name="mc_sad")
SAB = P.spec(skin=P.SKIN["light"], hair="long", hair_col=(186, 86, 40), top="shirt", top_col=(236, 236, 242),
             sleeve="short", bottom="pants", bottom_col=(40, 50, 70), extras=("apron", "badge", "glasses"),
             height=1.66, build=0.9, mouth="smile", brows="normal", name="sab")
SAB["apron_col"] = (214, 40, 44)
KH_BASE = dict(skin=(214, 168, 130), hair="buzz", hair_col=(28, 22, 18), beard="full", beard_col=(34, 26, 20),
               hat="papakha", top="tshirt", top_col=(32, 32, 36), sleeve="short", bottom="pants",
               bottom_col=(32, 32, 36), shoes=(20, 20, 22), height=1.78, build=1.12, mouth="flat", brows="angry")
KH = P.spec(**KH_BASE, name="kh")
KH_AP = P.spec(**KH_BASE, extras=("apron",), name="kh_ap")
KH_AP["apron_col"] = (214, 40, 44)
DU = P.spec(skin=P.SKIN["tan"], hair="short", hair_col=(40, 28, 20), top="hoodie", top_col=(90, 96, 110),
            sleeve="long", bottom="pants", bottom_col=(40, 60, 100), shoes=(240, 240, 240), height=1.78, build=0.95,
            mouth="flat", brows="normal", name="du")
_r = random.Random(5)
_tops = [(200, 60, 60), (60, 130, 200), (230, 180, 40), (60, 150, 90), (150, 80, 160), (230, 120, 40),
         (90, 90, 100), (240, 240, 240)]
CROWD = []
for i in range(22):
    CROWD.append(P.spec(skin=P.SKIN[_r.choice(("dark", "brown", "tan", "light", "pale"))],
                        hair=_r.choice(("short", "buzz", "long", "flat", "sides", "afro")),
                        hair_col=_r.choice(((30, 24, 18), (90, 60, 30), (200, 170, 110), (140, 140, 140))),
                        beard=_r.choice((None, None, "stubble", "mustache")),
                        top=_r.choice(("tshirt", "hoodie", "shirt", "jacket")), top_col=_r.choice(_tops),
                        sleeve="long", bottom="pants", bottom_col=_r.choice(((40, 50, 80), (60, 60, 64), (90, 70, 50))),
                        height=_r.uniform(1.6, 1.9), build=_r.uniform(0.85, 1.15), mouth=_r.choice(("flat", "frown")),
                        extras=("glasses",) if _r.random() < 0.2 else (), name=f"crowd{i}"))

# Roulette-Zellen
_bx = {n: sp for n, sp in P.roulette_boxers()}
USYK = dict(C.USYK, name="usyk")
TOP_CELLS = [("USYK", USYK, "LÄCHELT NUR"), ("TYSON", _bx["TYSON"], "BEISST"),
             ("FURY", _bx["FURY"], "SINGT DANACH"), ("ALI", _bx["ALI"], "TANZT"),
             ("McGREGOR", dict(F.MC["mma"], name="mc_mma"), "REDET NOCH"),
             ("WILDER", _bx["WILDER"], "HAUT ZU"), ("MAYWEATHER", _bx["MAYWEATHER"], "ZÄHLT GELD"),
             ("CANELO", _bx["CANELO"], "KOMMT ROT"), ("KLITSCHKO", _bx["KLITSCHKO"], "DOKTOR")]
OPA = P.spec(skin=P.SKIN["pale"], hair="sides", hair_col=(200, 200, 200), beard="mustache", beard_col=(210, 210, 210),
             top="shirt", top_col=(150, 120, 90), sleeve="long", bottom="pants", bottom_col=(90, 80, 70),
             extras=("glasses",), height=1.7, build=0.9, name="opa")
POST = P.spec(skin=P.SKIN["brown"], hair="short", hat="cap", top="tshirt", top_col=(250, 200, 30), sleeve="short",
              bottom="shorts", bottom_col=(40, 40, 44), height=1.8, name="post")
COUSIN = P.spec(skin=P.SKIN["tan"], hair="flat", top="tracksuit", top_col=(30, 30, 34), top_col2=(240, 240, 240),
                bottom="pants", bottom_col=(30, 30, 34), shoes=(240, 240, 240), height=1.75, mouth="grin",
                name="cousin")
HAUS = P.spec(skin=P.SKIN["light"], hair="buzz", top="jumpsuit", top_col=(60, 90, 140), bottom="pants",
              bottom_col=(60, 90, 140), beard="full", beard_col=(120, 90, 60), belly=True, height=1.78, build=1.15,
              name="haus")
LOTSE = P.spec(skin=P.SKIN["dark"], hair="afro", top="vest", top_col=(250, 120, 30), bottom="pants",
               bottom_col=(40, 50, 70), height=1.4, build=0.8, mouth="teeth", name="lotse")
BOT_CELLS = [("OPA HEINZ", OPA, "HAT EINEN STOCK"), ("TYSON", _bx["TYSON"], "BEISST"),
             ("POSTBOTE", POST, "KLINGELT NIE"), ("USYK", USYK, "LÄCHELT NUR"),
             ("DEIN COUSIN", COUSIN, "FILMT NUR"), ("SABINE", SAB, "KASSE 1"),
             ("HAUSMEISTER", HAUS, "HAT SCHLÜSSEL"), ("SCHÜLERLOTSE", LOTSE, "ZWÖLF JAHRE")]
NT, NB = len(TOP_CELLS), len(BOT_CELLS)
I_MC, I_TY, I_US, I_SA = 4, 1, 3, 5
CW, CH = 200, 400
TOP_Y, BOT_Y = 95, 695
TOP_LAND = 3.3
POS_T = 2 * NT + I_MC
POS_TY = NB + I_TY
POS_US = NB + I_US
POS_SA = NB + I_SA


def top_pos(T):
    return ease_out(seg(T, 0.0, TOP_LAND), 3.0) * POS_T


def bot_pos(T):
    if T < 6.5:
        return 0.35 * T - 0.2
    if T < 7.76:
        a = 0.35 * 6.5 - 0.2
        return lerp(a, POS_TY, ease_out(seg(T, 6.5, 7.76), 3.0))
    if T < 8.66:
        return POS_TY
    if T < 9.34:
        return lerp(POS_TY, POS_US, ease(seg(T, 8.66, 9.34)))
    if T < 10.3:
        return POS_US
    return lerp(POS_US, POS_SA, ease_out(seg(T, 10.3, 11.1), 2.4))


# ------------------------------------------------------------------ Bausteine
_SPR = {}


def sprite(sp, pose, h, tint=None):
    key = (sp["name"], repr(sorted(pose.items())), int(h), tint)
    v = _SPR.get(key)
    if v is None:
        if len(_SPR) > 400:
            _SPR.clear()
        v = P.draw(sp, pose, h, tint)
        _SPR[key] = v
    return v


def put(img, sp, pose, x, y, h, rot=0.0, alpha=1.0, tint=None, shadow=False):
    """Figur mit Fußpunkt (x, y) und Höhe h px. -> Hände in Bildkoordinaten."""
    im, (fx_, fy_), hands = sprite(sp, pose, h, tint)
    if alpha < 1:
        im = im.copy()
        im.putalpha(im.split()[3].point(lambda v: int(v * alpha)))
    if shadow:
        d = ImageDraw.Draw(img)
        d.ellipse([x - h * 0.2, y - h * 0.025, x + h * 0.2, y + h * 0.025], fill=(0, 0, 0, 70))
    if rot:
        R = int(max(im.size) * 1.1)
        can = Image.new("RGBA", (2 * R, 2 * R), (0, 0, 0, 0))
        can.paste(im, (int(R - fx_), int(R - fy_)))
        can = can.rotate(rot, resample=Image.BICUBIC, center=(R, R))
        img.alpha_composite(can, (int(x - R), int(y - R)))
        a = math.radians(rot)
        return {k: (x + (hx - fx_) * math.cos(a) + (hy - fy_) * math.sin(a),
                    y - (hx - fx_) * math.sin(a) + (hy - fy_) * math.cos(a)) for k, (hx, hy) in hands.items()}
    img.alpha_composite(im, (int(round(x - fx_)), int(round(y - fy_))))
    return {k: (x + hx - fx_, y + hy - fy_) for k, (hx, hy) in hands.items()}


def blink(T, seed=0):
    return C.blink(T, seed)


def text_c(img, s, cx, y, size, fill=WHITE, stroke=6, fnt="anton", scol=(10, 10, 14)):
    d = ImageDraw.Draw(img)
    f = font(fnt, size)
    while d.textlength(s, font=f) > W - 50 and size > 20:
        size -= 3
        f = font(fnt, size)
    tw = d.textlength(s, font=f)
    d.text((cx - tw / 2, y), s, font=f, fill=fill, stroke_width=stroke, stroke_fill=scol)
    return tw


def pop_text(img, s, cx, cy, age, size, fill=WHITE, stroke=7, angle=0.0, dur=None, fnt="anton"):
    """Großer Comic-Text, springt mit Überschwinger rein."""
    if age < 0 or (dur and age > dur):
        return
    k = clamp(age / 0.16)
    sc = 1.7 - 0.7 * ease_out(k) + 0.08 * math.sin(clamp(age / 0.4) * math.pi) * (age > 0.16)
    f = font(fnt, int(size * sc))
    tmp = Image.new("RGBA", (W + 200, int(size * 2.6)), (0, 0, 0, 0))
    d = ImageDraw.Draw(tmp)
    tw = d.textlength(s, font=f)
    if tw > W - 30:
        f = font(fnt, int(size * sc * (W - 30) / tw))
        tw = d.textlength(s, font=f)
    d.text((tmp.width / 2 - tw / 2, tmp.height / 2 - f.size * 0.62), s, font=f, fill=fill, stroke_width=stroke,
           stroke_fill=(10, 10, 14))
    if angle:
        tmp = tmp.rotate(angle, resample=Image.BICUBIC)
    if k < 1:
        tmp.putalpha(tmp.split()[3].point(lambda v: int(v * min(1, k * 2))))
    if dur:
        out = clamp((dur - age) / 0.15)
        if out < 1:
            tmp.putalpha(tmp.split()[3].point(lambda v: int(v * out)))
    img.alpha_composite(tmp, (int(cx - tmp.width / 2), int(cy - tmp.height / 2)))


def burst(img, s, cx, cy, age, size=90, col=(235, 30, 40), bg=(255, 214, 40), angle=-8, dur=1.0, spikes=14):
    """Comic-Wort (ZACK!, KLONK!) auf gezackter Explosion."""
    if age < 0 or age > dur:
        return
    k = ease_out(clamp(age / 0.14))
    out = clamp((dur - age) / 0.15)
    d = ImageDraw.Draw(img)
    f = font("anton", int(size * (0.6 + 0.4 * k)))
    tw = d.textlength(s, font=f)
    rx, ry = (tw * 0.62 + 40) * (0.6 + 0.4 * k), (f.size * 0.95 + 20) * (0.6 + 0.4 * k)
    pts, pts2 = [], []
    r = random.Random(hash(s) % 1000)
    for i in range(spikes * 2):
        a = i / (spikes * 2) * 2 * math.pi + math.radians(angle)
        q = 1.0 if i % 2 == 0 else r.uniform(0.62, 0.75)
        pts.append((cx + math.cos(a) * rx * q * 1.12, cy + math.sin(a) * ry * q * 1.12))
        pts2.append((cx + math.cos(a) * rx * q * 0.96, cy + math.sin(a) * ry * q * 0.96))
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    ld.polygon(pts, fill=(10, 10, 14))
    ld.polygon(pts2, fill=bg)
    tmp = Image.new("RGBA", (int(tw + 60), int(f.size * 1.6)), (0, 0, 0, 0))
    ImageDraw.Draw(tmp).text((30, f.size * 0.12), s, font=f, fill=col, stroke_width=6, stroke_fill=(10, 10, 14))
    tmp = tmp.rotate(angle, resample=Image.BICUBIC, expand=True)
    lay.alpha_composite(tmp, (int(cx - tmp.width / 2), int(cy - tmp.height / 2)))
    if out < 1:
        lay.putalpha(lay.split()[3].point(lambda v: int(v * out)))
    img.alpha_composite(lay)


def sunburst(img, T, c1, c2, cx=W / 2, cy=560, n=18, spin=0.12):
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, H], fill=c1)
    R = 1800
    off = T * spin
    for i in range(n):
        a0 = (i / n) * 2 * math.pi + off
        a1 = a0 + math.pi / n
        d.polygon([(cx, cy), (cx + math.cos(a0) * R, cy + math.sin(a0) * R),
                   (cx + math.cos(a1) * R, cy + math.sin(a1) * R)], fill=c2)
    g = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(g).ellipse([cx - 330, cy - 330, cx + 330, cy + 330], fill=c2 + (120,))
    img.alpha_composite(g.filter(ImageFilter.GaussianBlur(90)))


def chip(img, s, cx, cy, size=34, fill=(255, 214, 40), fg=(15, 15, 20), age=1.0, angle=0):
    if age < 0:
        return
    k = ease_out(clamp(age / 0.15))
    f = font("anton", int(size * (0.7 + 0.3 * k)))
    d = ImageDraw.Draw(img)
    tw = d.textlength(s, font=f)
    tmp = Image.new("RGBA", (int(tw + 60), int(f.size * 1.7)), (0, 0, 0, 0))
    td = ImageDraw.Draw(tmp)
    td.rounded_rectangle([4, 4, tmp.width - 4, tmp.height - 4], radius=10, fill=fill, outline=(10, 10, 14), width=4)
    td.text((30, f.size * 0.2), s, font=f, fill=fg)
    if angle:
        tmp = tmp.rotate(angle, resample=Image.BICUBIC, expand=True)
    img.alpha_composite(tmp, (int(cx - tmp.width / 2), int(cy - tmp.height / 2)))


def sweat(img, x, y, T, s=1.0):
    d = ImageDraw.Draw(img)
    for i, (dx, ph) in enumerate(((-34, 0.0), (36, 0.45))):
        a = ((T * 1.6 + ph) % 1.0)
        yy = y + a * 50 * s
        xx = x + dx * s
        r = 9 * s
        d.polygon([(xx, yy - r * 1.8), (xx - r, yy), (xx + r, yy)], fill=(120, 200, 255), outline=OUT)
        d.ellipse([xx - r, yy - r, xx + r, yy + r], fill=(120, 200, 255), outline=OUT, width=2)


def qmark(img, x, y, age, s="?!"):
    if age < 0:
        return
    k = ease_out(clamp(age / 0.15))
    f = font("anton", int(70 * (0.5 + 0.5 * k)))
    d = ImageDraw.Draw(img)
    tw = d.textlength(s, font=f)
    d.text((x - tw / 2, y - f.size), s, font=f, fill=(255, 214, 40), stroke_width=5, stroke_fill=OUT)


# ------------------------------------------------------------------ Requisiten
def milk_sprite(s):
    w, h = int(70 * s), int(130 * s)
    im = Image.new("RGBA", (w + 8, h + 8), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    lw = max(2, int(4 * s))
    d.polygon([(4, 30 * s), (w / 2 + 4, 6), (w + 4, 30 * s), (w + 4, h + 4), (4, h + 4)], fill=(250, 250, 250),
              outline=OUT, width=lw)
    d.rectangle([4, 60 * s, w + 4, 95 * s], fill=(40, 110, 220), outline=OUT, width=lw)
    f = font("anton", int(22 * s))
    tw = d.textlength("MILCH", font=f)
    d.text((w / 2 + 4 - tw / 2, 63 * s), "MILCH", font=f, fill=WHITE)
    d.line([(4, 30 * s), (w + 4, 30 * s)], fill=OUT, width=lw)
    return im


def whiskey_sprite(s):
    w, h = int(90 * s), int(250 * s)
    im = Image.new("RGBA", (w + 10, h + 10), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    lw = max(2, int(4 * s))
    nk = 26 * s
    d.rectangle([w / 2 + 5 - nk / 2, 5, w / 2 + 5 + nk / 2, 80 * s], fill=(170, 90, 30), outline=OUT, width=lw)
    d.rectangle([w / 2 + 5 - nk / 2 - 2, 5, w / 2 + 5 + nk / 2 + 2, 26 * s], fill=(30, 30, 34), outline=OUT, width=lw)
    d.rounded_rectangle([5, 80 * s, w + 5, h + 5], radius=int(14 * s), fill=(196, 110, 34), outline=OUT, width=lw)
    d.rectangle([12 * s, 130 * s, w - 2 * s, 200 * s], fill=(245, 236, 210), outline=OUT, width=max(1, lw - 1))
    f = font("anton", int(20 * s))
    for j, t in enumerate(("IRISH", "WHISKEY")):
        tw = d.textlength(t, font=f)
        d.text((w / 2 + 5 - tw / 2, 136 * s + j * 28 * s), t, font=f, fill=(30, 30, 34))
    d.line([(20 * s, 95 * s), (20 * s, 120 * s)], fill=(250, 210, 150), width=max(2, int(5 * s)))
    return im


def voucher_sprite(s):
    w, h = int(300 * s), int(150 * s)
    im = Image.new("RGBA", (w + 10, h + 10), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([5, 5, w + 5, h + 5], radius=int(14 * s), fill=(60, 170, 90), outline=OUT, width=4)
    d.rounded_rectangle([15 * s, 15 * s, w - 5 * s, h - 5 * s], radius=int(10 * s), outline=(255, 255, 255), width=3)
    f1, f2 = font("anton", int(40 * s)), font("anton", int(22 * s))
    for t, f, y in (("GUTSCHEIN", f1, 26 * s), ("1x WHISKEY VON CONOR", f2, 92 * s)):
        tw = d.textlength(t, font=f)
        d.text((w / 2 + 5 - tw / 2, y), t, font=f, fill=WHITE, stroke_width=2, stroke_fill=OUT)
    return im


def paste_rot(img, spr, cx, cy, rot=0.0, alpha=1.0):
    if rot:
        spr = spr.rotate(rot, resample=Image.BICUBIC, expand=True)
    if alpha < 1:
        spr = spr.copy()
        spr.putalpha(spr.split()[3].point(lambda v: int(v * alpha)))
    img.alpha_composite(spr, (int(cx - spr.width / 2), int(cy - spr.height / 2)))


def mic(d, x, y, s=1.0):
    d.rounded_rectangle([x - 9 * s, y - 4 * s, x + 9 * s, y + 46 * s], radius=int(6 * s), fill=(40, 40, 44),
                        outline=OUT, width=3)
    d.ellipse([x - 17 * s, y - 34 * s, x + 17 * s, y], fill=(160, 160, 170), outline=OUT, width=3)
    for k in range(3):
        d.line([(x - 12 * s, y - 24 * s + k * 8 * s), (x + 12 * s, y - 24 * s + k * 8 * s)], fill=(90, 90, 96),
               width=2)


def scanner(d, x, y, s=1.0, on=False, tx=None, ty=None):
    if on and tx is not None:
        d.polygon([(x + 24 * s, y - 20 * s), (tx, ty - 26), (tx, ty + 26)], fill=(255, 40, 40, 90))
        d.line([(tx, ty - 30), (tx, ty + 30)], fill=(255, 60, 60), width=4)
    d.polygon([(x - 20 * s, y - 34 * s), (x + 30 * s, y - 34 * s), (x + 30 * s, y - 8 * s), (x, y - 8 * s),
               (x - 6 * s, y + 30 * s), (x - 24 * s, y + 30 * s), (x - 20 * s, y - 8 * s)], fill=(40, 40, 46),
              outline=OUT, width=3)
    d.rectangle([x + 24 * s, y - 32 * s, x + 30 * s, y - 10 * s], fill=(255, 60, 60) if on else (120, 30, 30))


def paper_bag(d, cx, by, w, h):
    d.polygon([(cx - w / 2, by - h), (cx + w / 2, by - h), (cx + w / 2 - 6, by), (cx - w / 2 + 6, by)],
              fill=(196, 150, 96), outline=OUT, width=4)
    zz = [(cx - w / 2 + i * w / 10, by - h + (8 if i % 2 else 0)) for i in range(11)]
    d.line(zz, fill=(150, 110, 66), width=3)
    d.line([(cx - w * 0.3, by - h * 0.55), (cx + w * 0.3, by - h * 0.55)], fill=(160, 120, 76), width=3)


def cart(d, x, by, s=1.0):
    d.line([(x - 120 * s, by - 150 * s), (x - 140 * s, by - 190 * s)], fill=OUT, width=int(6 * s))
    d.polygon([(x - 120 * s, by - 150 * s), (x + 110 * s, by - 150 * s), (x + 90 * s, by - 50 * s),
               (x - 100 * s, by - 50 * s)], fill=(200, 205, 215), outline=OUT, width=int(5 * s))
    for k in range(1, 6):
        xx = x - 120 * s + k * 38 * s
        d.line([(xx, by - 150 * s), (xx - 3 * s, by - 50 * s)], fill=(120, 125, 135), width=int(3 * s))
    d.line([(x - 100 * s, by - 50 * s), (x - 100 * s, by - 20 * s), (x + 90 * s, by - 20 * s)], fill=OUT,
           width=int(5 * s))
    for xx in (x - 85 * s, x + 75 * s):
        d.ellipse([xx - 14 * s, by - 26 * s, xx + 14 * s, by + 2 * s], fill=(40, 40, 44), outline=OUT, width=3)
    r = random.Random(3)
    for k in range(7):
        xx = x - 100 * s + r.uniform(0, 180) * s
        hh = r.uniform(40, 80) * s
        d.rectangle([xx, by - 150 * s - hh, xx + 30 * s, by - 150 * s], fill=r.choice(_tops), outline=OUT, width=3)


# ------------------------------------------------------------------ Supermarkt (Welt 2000 x 1280)
WW = 2200
FEET = 1190
BELT_Y = 870
PH = 640  # Figurenhöhe für 1,8 m
FACE_Y = 640  # Gesichtshöhe in der Welt (ungefähr)
X_DU, X_MC, X_SAB = 1000, 1300, 1640
X_SCAN0, X_SCAN1 = 1450, 1530
X_BAG = 2020
_BG = {}


def hgt(sp):
    return PH * sp["height"] / 1.8


def shelves(d, x0, x1, y0, rows, seed, row_h=135):
    r = random.Random(seed)
    for k in range(rows):
        yb = y0 + (k + 1) * row_h
        x = x0 + 6
        while x < x1 - 30:
            w = r.uniform(26, 50)
            h = r.uniform(50, row_h - 25)
            col = r.choice(_tops + [(250, 250, 250), (220, 60, 60), (240, 200, 60)])
            if r.random() < 0.3:
                d.rounded_rectangle([x, yb - h, x + w, yb], radius=10, fill=col, outline=OUT, width=3)
            else:
                d.rectangle([x, yb - h, x + w, yb], fill=col, outline=OUT, width=3)
                d.rectangle([x + 4, yb - h * 0.6, x + w - 4, yb - h * 0.35], fill=(250, 250, 250))
            x += w + r.uniform(2, 8)
        d.rectangle([x0, yb, x1, yb + 14], fill=(150, 156, 166), outline=OUT, width=3)


def bg_store():
    if "store" in _BG:
        return _BG["store"]
    im = Image.new("RGBA", (WW, H), (236, 228, 206, 255))
    d = ImageDraw.Draw(im)
    for y in range(700, H, 60):
        for x in range(0, WW, 60):
            c = (214, 214, 220) if ((x + y) // 60) % 2 else (228, 228, 234)
            d.rectangle([x, y, x + 60, y + 60], fill=c)
    d.line([(0, 700), (WW, 700)], fill=OUT, width=4)
    d.rectangle([0, 0, WW, 110], fill=(40, 140, 80))
    d.rectangle([0, 110, WW, 124], fill=(250, 200, 40))
    for x in range(30, WW, 150):
        d.rounded_rectangle([x, 20, x + 110, 34], radius=6, fill=(255, 252, 230), outline=OUT, width=2)
    shelves(d, 0, WW, 230, 3, 1, row_h=150)
    for x, lab in ((420, "KASSE 3"), (X_SAB, "KASSE 1")):
        d.line([(x, 110), (x, 150)], fill=OUT, width=4)
        d.rounded_rectangle([x - 80, 150, x + 80, 215], radius=12, fill=(255, 255, 255), outline=OUT, width=4)
        f = font("anton", 40)
        tw = d.textlength(lab, font=f)
        d.text((x - tw / 2, 156), lab, font=f, fill=(40, 140, 80))
    _BG["store"] = im
    return im


def fg_counter():
    if "counter" in _BG:
        return _BG["counter"]
    im = Image.new("RGBA", (WW, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([-5, BELT_Y + 40, WW + 5, 1230], fill=(60, 100, 160), outline=OUT, width=5)
    d.rectangle([-5, BELT_Y + 40, WW + 5, BELT_Y + 66], fill=(200, 205, 215), outline=OUT, width=4)
    d.rectangle([-5, 1196, WW + 5, 1230], fill=(40, 70, 120), outline=OUT, width=4)
    for x in range(60, WW, 300):
        d.rounded_rectangle([x, 990, x + 200, 1110], radius=12, fill=(70, 115, 180), outline=(40, 70, 120), width=4)
    d.rectangle([-5, BELT_Y, X_SCAN0, BELT_Y + 40], fill=(50, 50, 56), outline=OUT, width=4)
    d.rectangle([X_SCAN0, BELT_Y - 4, X_SCAN1, BELT_Y + 40], fill=(150, 210, 240), outline=OUT, width=4)
    d.rectangle([X_SCAN1, BELT_Y, WW + 5, BELT_Y + 40], fill=(200, 205, 215), outline=OUT, width=4)
    # Kasse mit Display
    d.rectangle([1879, 720, 1891, BELT_Y], fill=(90, 90, 96), outline=OUT, width=2)
    d.rounded_rectangle([1800, 640, 1970, 724], radius=10, fill=(30, 32, 36), outline=OUT, width=4)
    d.rounded_rectangle([1810, BELT_Y - 80, 1960, BELT_Y], radius=8, fill=(70, 72, 80), outline=OUT, width=4)
    _BG["counter"] = im
    return im


def belt_stripes(img, T, speed, x0=0, x1=X_SCAN0):
    d = ImageDraw.Draw(img)
    off = (T * speed) % 50
    x = x0 - 50 + off
    while x < x1:
        if x > x0 + 4:
            d.line([(x, BELT_Y + 6), (x, BELT_Y + 34)], fill=(84, 84, 92), width=4)
        x += 50


def display(img, lines):
    d = ImageDraw.Draw(img)
    f = font("anton", 30)
    for j, s in enumerate(lines[-2:]):
        d.text((1816, 642 + j * 38), s, font=f, fill=(90, 255, 120))


def view(world, cx, cy, z):
    """Weltausschnitt um (cx, cy) mit Zoom z -> Bild W x H (subpixelgenau)."""
    ww, wh = W / z, H / z
    x0 = clamp(cx - ww / 2, 0, world.width - ww)
    y0 = clamp(cy - wh / 2, 0, world.height - wh)
    img = world.transform((W, H), Image.AFFINE, (1 / z, 0, x0, 0, 1 / z, y0), resample=Image.BICUBIC)
    return img, (lambda x, y: ((x - x0) * z, (y - y0) * z))


class Store:
    """Kassen-Szene: Figuren hinter dem Band, Kasse, Sabine."""

    def __init__(self, T):
        self.T = T
        self.w = bg_store().copy()
        self.back = []
        self.belt = []
        self.front = []
        self.disp = ["KASSE 1"]
        self.speed = 0.0

    def person(self, sp, pose, x, y=FEET, scale=1.0, rot=0.0, tint=None):
        self.back.append((sp, pose, x, y, hgt(sp) * scale, rot, tint))

    def render(self, cx, z, fy=470):
        """Kamera auf x=cx, Zoom z; Gesichter landen auf Bildhöhe fy."""
        w = self.w
        hands = {}
        for sp, pose, x, y, h, rot, tint in self.back:
            hands[sp["name"]] = put(w, sp, pose, x, y, h, rot, tint=tint)
        w.alpha_composite(fg_counter())
        belt_stripes(w, self.T, self.speed)
        display(w, self.disp)
        for fn in self.belt:
            fn(w, hands)
        for fn in self.front:
            fn(w, hands)
        cy = FACE_Y - fy / z + H / (2 * z)
        img, to_s = view(w, cx, cy, z)
        return img, to_s, hands


def queue_people(st, n=4, x0=X_DU, dx=-230, skip=0):
    for i in range(n):
        sp = CROWD[i + skip]
        st.person(sp, dict(blink=blink(st.T, i + 3), gaze=(1, 0)), x0 + dx * (i + 1))


def milk_on_belt(x, rot=0.0, y=BELT_Y + 6, s=1.0):
    spr = milk_sprite(s)

    def fn(w, hands):
        paste_rot(w, spr, x, y - spr.height / 2 + 4, rot)
    return fn


# ------------------------------------------------------------------ Roulette
_CELL = {}


def cell_img(name, sp, trait, special=False):
    key = (name, special)
    if key in _CELL:
        return _CELL[key]
    im = Image.new("RGBA", (CW, CH), (22, 26, 44, 255))
    d = ImageDraw.Draw(im)
    for y in range(CH):
        c = int(22 + 18 * y / CH)
        d.line([(0, y), (CW, y)], fill=(c, c + 4, c + 24))
    ring = (220, 40, 50) if not special else (255, 200, 40)
    d.ellipse([20, 330, CW - 20, 372], outline=ring, width=5)
    g = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(g).ellipse([20, 320, CW - 20, 380], fill=ring + (110,))
    im.alpha_composite(g.filter(ImageFilter.GaussianBlur(10)))
    h = 270 * sp["height"] / 1.9
    put(im, sp, dict(la=(14, -10), ra=(14, -10)), CW / 2, 352, h)
    for x in range(8, CW, 24):
        d.line([(x, 40), (x, CH - 40)], fill=(120, 126, 140), width=4)
        d.line([(x + 1, 40), (x + 1, CH - 40)], fill=(170, 176, 190), width=1)
    d.rectangle([0, 34, CW, 44], fill=(120, 126, 140))
    d.rectangle([0, CH - 44, CW, CH - 34], fill=(120, 126, 140))
    f = font("anton", 22)
    tw = d.textlength(name, font=f)
    d.rectangle([CW / 2 - tw / 2 - 8, 4, CW / 2 + tw / 2 + 8, 32], fill=(12, 12, 16))
    d.text((CW / 2 - tw / 2, 4), name, font=f, fill=WHITE)
    f2 = font("anton", 19)
    tw = d.textlength(trait, font=f2)
    d.rectangle([CW / 2 - tw / 2 - 8, CH - 32, CW / 2 + tw / 2 + 8, CH - 4], fill=(250, 200, 30), outline=OUT, width=2)
    d.text((CW / 2 - tw / 2, CH - 31), trait, font=f2, fill=(15, 15, 20))
    d.rectangle([0, 0, CW - 1, CH - 1], outline=(10, 10, 14), width=3)
    _CELL[key] = im
    return im


def hazard(d, y0, y1):
    d.rectangle([0, y0, W, y1], fill=(250, 200, 30))
    for x in range(-40, W + 40, 34):
        d.polygon([(x, y1), (x + 17, y0), (x + 34, y0), (x + 17, y1)], fill=(20, 20, 22))


def strip(img, cells, pos, y0, dim=0.0, landed=None, lit=0.0):
    n = len(cells)
    base = math.floor(pos)
    lay = Image.new("RGBA", (W, CH), (14, 16, 26, 255))
    for k in range(-3, 4):
        i = base + k
        x = W / 2 + (i - pos) * CW - CW / 2
        name, sp, trait = cells[i % n]
        lay.alpha_composite(cell_img(name, sp, trait, special=(landed == i % n)), (int(round(x)), 0))
    d = ImageDraw.Draw(lay)
    d.rectangle([W / 2 - 3, 40, W / 2 + 3, CH - 40], fill=(255, 210, 40))
    d.polygon([(W / 2 - 16, CH - 36), (W / 2 + 16, CH - 36), (W / 2, CH - 60)], fill=(255, 210, 40), outline=OUT)
    if landed is not None:
        g = Image.new("RGBA", lay.size, (0, 0, 0, 0))
        ImageDraw.Draw(g).rectangle([W / 2 - CW / 2, 0, W / 2 + CW / 2, CH], outline=(255, 214, 40), width=10)
        lay.alpha_composite(g.filter(ImageFilter.GaussianBlur(4)))
        lay.alpha_composite(g)
    if dim > 0:
        lay.alpha_composite(Image.new("RGBA", lay.size, (0, 0, 0, int(170 * dim))))
    img.alpha_composite(lay, (0, y0))
    d = ImageDraw.Draw(img)
    hazard(d, y0 - 12, y0)
    hazard(d, y0 + CH, y0 + CH + 12)
    if lit > 0:
        g = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(g).rectangle([4, y0 - 14, W - 4, y0 + CH + 14], outline=(255, 214, 40), width=8)
        g.putalpha(g.split()[3].point(lambda v: int(v * lit)))
        img.alpha_composite(g.filter(ImageFilter.GaussianBlur(6)))


def title_row(img, y, a, b, c, col, dim=0.0):
    d = ImageDraw.Draw(img)
    f = font("anton", 50)
    parts = [(a, WHITE), (b, col), (c, WHITE)]
    tw = sum(d.textlength(s, font=f) for s, _ in parts)
    x = W / 2 - tw / 2
    for s, cc in parts:
        if dim:
            cc = tuple(int(v * (1 - 0.6 * dim)) for v in cc)
        d.text((x, y), s, font=f, fill=cc, stroke_width=5, stroke_fill=(10, 10, 14))
        x += d.textlength(s, font=f)


def roulette(T):
    img = Image.new("RGBA", (W, H), (10, 12, 20, 255))
    top_dim = 0.0
    bot_dim = 0.0
    lit_t = lit_b = 0.0
    if T < 1.84:
        bot_dim, lit_t = 0.55, 1.0
    elif T < 3.62:
        lit_b = 1.0
    else:
        top_dim = 0.35 if T > 6.6 else 0.0
        lit_b = 1.0 if T > 6.52 else 0.0
    landed_t = I_MC if T > TOP_LAND else None
    landed_b = None
    bp = bot_pos(T)
    if T >= 11.1:
        landed_b = I_SA
    title_row(img, 22, "WER ", "VERPRÜGELT", " DICH?", (235, 40, 45), top_dim)
    strip(img, TOP_CELLS, top_pos(T), TOP_Y, top_dim, landed_t, lit_t)
    title_row(img, 622, "WER ", "BESCHÜTZT", " DICH?", (255, 200, 40), bot_dim)
    strip(img, BOT_CELLS, bp, BOT_Y, bot_dim, landed_b, lit_b)
    cyb = BOT_Y + CH / 2
    if 8.46 <= T < 9.2:
        burst(img, "NEIN!", W / 2, cyb, T - 8.46, size=96, dur=0.75)
    if 10.06 <= T < 10.6:
        burst(img, "FAST!", W / 2, cyb, T - 10.06, size=90, col=(40, 40, 46), bg=(255, 255, 255), dur=0.55)
    if 7.76 <= T < 8.46:
        chip(img, "TYSON?", W / 2, BOT_Y + 70, 40, age=T - 7.76, angle=-5)
    if 9.34 <= T < 10.06:
        chip(img, "USYK?", W / 2, BOT_Y + 70, 40, age=T - 9.34, angle=5)
    if T >= 11.1:
        confetti(img, T, 11.1, gold=True, n=60)
    if TOP_LAND <= T < 3.62:
        flash(img, 0.5 * (1 - seg(T, TOP_LAND, TOP_LAND + 0.2)))
    return img


def sc_roulette(T):
    return roulette(T)


def sc_eyes(T):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    k = seg(T, 3.7, 4.1)
    for sx in (-1, 1):
        glow_spot(img, W / 2 + sx * 70, 560, 150, (90, 255, 140), 0.7 * k)
        d = ImageDraw.Draw(img)
        if k > 0:
            r = 22 * (0.6 + 0.4 * k)
            d.ellipse([W / 2 + sx * 70 - r, 560 - r * 0.6, W / 2 + sx * 70 + r, 560 + r * 0.6],
                      fill=(220, 255, 230))
    return img


# ------------------------------------------------------------------ Karten
def card(T, t0, sp, pose, c1, c2, l1, l2, t1, t2, col2=RED, z0=1.0, z1=1.1, head_y=660, big=1450):
    img = Image.new("RGBA", (W, H), c1 + (255,))
    sunburst(img, T, c1, c2, cy=head_y)
    z = lerp(z0, z1, ease(seg(T, t0, t0 + 2.5)))
    h = big * z
    # Kopfmitte liegt bei ~0.86 der Figurenhöhe über dem Fuß
    put(img, sp, pose, W / 2, head_y + h * 0.84, h)
    if T >= t1:
        pop_text(img, l1, W / 2, 175, T - t1, 110, WHITE, 8)
    if l2 and T >= t2:
        pop_text(img, l2, W / 2, 290, T - t2, 104, col2, 8)
    return img


def sc_mc_card(T):
    pose = dict(blink=blink(T, 2), mouth="grin")
    return card(T, 4.4, MC, pose, (30, 110, 60), (44, 140, 76), "CONOR", "McGREGOR", 4.52, 4.95)


def sc_sab_card(T):
    pose = dict(blink=blink(T, 4), mouth="smile")
    img = card(T, 11.9, SAB, pose, (190, 40, 50), (220, 60, 66), "SABINE", "KASSIERERIN", 11.95, 12.02,
               col2=(255, 214, 40))
    if T >= 13.06:
        chip(img, "SEIT 31 JAHREN AN KASSE 1", W / 2, 1010, 40, age=T - 13.06, angle=-3)
    return img


def sc_kh_card(T):
    pose = dict(blink=blink(T, 6), mouth="flat")
    img = card(T, 66.8, KH_AP, pose, (30, 40, 70), (50, 66, 110), "KHABIB", "NURMAGOMEDOV", 66.92, 67.25)
    if T >= 67.9:
        chip(img, "KASSE 3", W / 2, 1010, 46, age=T - 67.9, angle=-4)
    return img


# ------------------------------------------------------------------ Grill
def flames(img, T, y, x0, x1, h=160, seed=0):
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    r = random.Random(seed)
    n = int((x1 - x0) / 55)
    for i in range(n):
        x = x0 + (i + 0.5) * (x1 - x0) / n
        ph = r.uniform(0, 6)
        hh = h * (0.7 + 0.3 * math.sin(T * 9 + ph))
        for col, s in (((235, 60, 20), 1.0), ((255, 160, 30), 0.68), ((255, 236, 120), 0.36)):
            wob = math.sin(T * 13 + ph) * 10 * s
            d.polygon([(x - 34 * s, y), (x + wob, y - hh * s), (x + 34 * s, y)], fill=col)
    img.alpha_composite(lay)


def grill(T, t0, sp, l1, t1, l2, t2, l3, t3):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    d = ImageDraw.Draw(img)
    for y in range(H):
        k = y / H
        d.line([(0, y), (W, y)], fill=(int(40 + 160 * k), int(10 + 50 * k), int(20 + 10 * k)))
    gy = 960
    flames(img, T, gy + 10, 70, W - 70, 150, 1)
    hop = abs(math.sin((T - t0) * 9)) * 18
    pose = dict(sit=True, la=(150, 20), ra=(150, 20), mouth="o", brows="sad",
                blink=False)
    put(img, sp, pose, W / 2, gy + 40 - hop, 640)
    flames(img, T + 0.3, gy + 40, 90, W - 90, 90, 2)
    d = ImageDraw.Draw(img)
    for x in range(80, W - 60, 46):
        d.line([(x, gy), (x, gy + 22)], fill=(40, 40, 44), width=5)
    d.rectangle([60, gy - 4, W - 60, gy + 8], fill=(50, 50, 56), outline=OUT, width=3)
    d.chord([60, gy - 60, W - 60, gy + 330], 0, 180, fill=(30, 30, 34), outline=OUT, width=6)
    d.line([(200, gy + 250), (150, H)], fill=(30, 30, 34), width=14)
    d.line([(W - 200, gy + 250), (W - 150, H)], fill=(30, 30, 34), width=14)
    sweat(img, W / 2, 560 - hop, T, 1.4)
    # Grillgabel
    k = ease_out(seg(T, t0 + 0.2, t0 + 0.6))
    fxp = lerp(W + 200, W - 150, k) + math.sin(T * 6) * 8
    d.line([(fxp, 700), (fxp + 300, 540)], fill=(120, 80, 40), width=18)
    d.line([(fxp, 700), (fxp - 70, 737)], fill=(170, 170, 180), width=8)
    for o in (-14, 14):
        d.line([(fxp - 70, 737 + o * 0.3), (fxp - 150, 760 + o)], fill=(170, 170, 180), width=6)
    for i in range(5):
        a = ((T * 0.6 + i * 0.2) % 1.0)
        x = 140 + i * 110 + math.sin(T * 2 + i) * 20
        y = gy - 80 - a * 500
        r = 30 + a * 40
        sm = Image.new("RGBA", (int(4 * r), int(4 * r)), (0, 0, 0, 0))
        ImageDraw.Draw(sm).ellipse([r, r, 3 * r, 3 * r], fill=(230, 230, 230, int(90 * (1 - a))))
        img.alpha_composite(sm.filter(ImageFilter.GaussianBlur(r * 0.4)), (int(x - 2 * r), int(y - 2 * r)))
    if T >= t1:
        pop_text(img, l1, W / 2, 150, T - t1, 80, WHITE, 7)
    if T >= t2:
        pop_text(img, l2, W / 2, 250, T - t2, 104, (255, 214, 40), 8, angle=-3)
    if T >= t3:
        pop_text(img, l3, W / 2, 360, T - t3, 116, (255, 110, 30), 9, angle=3)
    return img


def sc_grill_du(T):
    return grill(T, 15.6, DU, "DU BIST", 15.62, "KOMPLETT", 16.9, "GEGRILLT", 17.54)


def sc_grill_mc(T):
    return grill(T, 68.7, MC_SAD, "JETZT IST McGREGOR", 68.72, "KOMPLETT", 70.0, "GEGRILLT", 70.6)


# ------------------------------------------------------------------ Außen
def sc_outside(T):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    d = ImageDraw.Draw(img)
    for y in range(H):
        k = y / 700
        d.line([(0, y), (W, y)], fill=(int(lerp(40, 230, min(1, k))), int(lerp(30, 110, min(1, k))),
                                       int(lerp(90, 120, min(1, k)))))
    z = lerp(1.0, 1.08, seg(T, 18.85, 21.75))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    ld.rectangle([-20, 470, W + 20, 1000], fill=(226, 220, 204), outline=OUT, width=5)
    ld.rectangle([-20, 450, W + 20, 490], fill=(40, 140, 80), outline=OUT, width=5)
    ld.rounded_rectangle([110, 370, W - 110, 470], radius=18, fill=(40, 140, 80), outline=OUT, width=6)
    f = font("anton", 72)
    s = "SUPERMARKT"
    tw = ld.textlength(s, font=f)
    on = T >= 20.58
    ld.text((W / 2 - tw / 2, 378), s, font=f, fill=(255, 236, 120) if on else (150, 160, 140), stroke_width=3,
            stroke_fill=OUT)
    for x in (40, 400):
        ld.rectangle([x, 560, x + 280, 900], fill=(255, 236, 170), outline=OUT, width=5)
        shelves(ld, x + 10, x + 270, 560, 2, x, row_h=150)
    ld.rectangle([290, 640, 430, 1000], fill=(160, 210, 230), outline=OUT, width=5)
    ld.line([(360, 640), (360, 1000)], fill=OUT, width=4)
    ld.rectangle([-20, 1000, W + 20, H + 20], fill=(70, 70, 76))
    for x in range(-20, W, 140):
        ld.line([(x + 30, 1060), (x + 100, 1060)], fill=(240, 240, 240), width=6)
    cart(ld, 590, 1110, 0.8)
    big = lay.resize((int(W * z), int(H * z)), Image.BICUBIC)
    img.alpha_composite(big, (int(W / 2 - W * z / 2), int(H / 2 - H * z / 2)))
    if on:
        glow_spot(img, W / 2, 420, 420, (255, 220, 120), 0.5 * (1 - seg(T, 20.58, 21.2)) + 0.15)
    for i in range(12):
        r = random.Random(i)
        x, y = r.uniform(20, W - 20), r.uniform(60, 330)
        a = 0.5 + 0.5 * math.sin(T * 3 + i)
        d2 = ImageDraw.Draw(img)
        d2.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(255, 255, 220, int(200 * a)))
    if T >= 18.88:
        chip(img, "SAMSTAG · 19:00 UHR", W / 2, 230, 44, age=T - 18.88, angle=-3)
    return img


# ------------------------------------------------------------------ Laden-Szenen
def arrow_label(img, s, x, y, age, fill=(255, 255, 255)):
    if age < 0:
        return
    d = ImageDraw.Draw(img)
    bob = math.sin(age * 8) * 6
    d.polygon([(x - 16, y - 40 + bob), (x + 16, y - 40 + bob), (x, y - 12 + bob)], fill=(255, 214, 40), outline=OUT)
    chip(img, s, x, y - 80 + bob, 38, fill=fill, age=age)


def sc_queue_intro(T):
    st = Store(T)
    queue_people(st, 4)
    st.person(DU, dict(blink=blink(T, 1), gaze=(1, 0)), X_DU)
    st.person(SAB, dict(blink=blink(T, 4), gaze=(-1, 0)), X_SAB)
    st.belt.append(milk_on_belt(1150))
    if T < 23.8:
        cx = lerp(500, 1000, ease(seg(T, 21.75, 23.5)))
        z = 1.15
    else:
        k = ease_out(seg(T, 23.8, 24.1))
        cx, z = lerp(1000, 1080, k), lerp(1.15, 1.45, k)
    img, to_s, hands = st.render(cx, z)
    if T < 23.8:
        x, y = to_s(X_DU, FEET - hgt(DU))
        arrow_label(img, "DU", x, y - 10, T - 22.2)
    else:
        x, y = to_s(1150, BELT_Y - 170)
        arrow_label(img, "1x MILCH", x, y, T - 23.8)
    return img


def sc_cutin(T):
    st = Store(T)
    queue_people(st, 3)
    st.person(SAB, dict(blink=blink(T, 4), gaze=(-1, 0)), X_SAB)
    k = ease_out(seg(T, 24.9, 25.4))
    xmc = lerp(2300, X_MC, k)
    du_x = lerp(X_DU, X_DU - 40, ease(seg(T, 25.04, 25.4)))
    st.person(DU, dict(blink=False, gaze=(1, 0), mouth="o" if T > 25.2 else "flat",
                       brows="raised" if T > 25.2 else "normal"), du_x)
    st.person(MC, dict(blink=blink(T, 2), gaze=(-1, 0), mouth="grin"), xmc)
    st.belt.append(milk_on_belt(1110))
    z = lerp(1.2, 1.32, ease(seg(T, 25.4, 28.8)))
    img, to_s, _ = st.render(lerp(1300, 1160, k), z)
    x, y = to_s(du_x, FEET - hgt(DU))
    qmark(img, x, y - 10, T - 25.3)
    if 25.0 <= T < 25.5:
        D.speedlines(img, T, 0.5)
    if T >= 27.4:
        C.name_plate(img, "CONOR", "McGREGOR", T - 27.4, y=200, dur=1.6, size=58)
    return img


def two_shot(T, mc_pose, sab_pose, du_pose=None, n_queue=3):
    st = Store(T)
    queue_people(st, n_queue)
    st.person(DU, du_pose or dict(blink=blink(T, 1), gaze=(1, 0), mouth="flat"), X_DU)
    st.person(MC, mc_pose, X_MC)
    st.person(SAB, sab_pose, X_SAB)
    return st


def sc_dialog(T):
    sab = dict(blink=blink(T, 4), gaze=(-1, 0), mouth="smile")
    mcp = dict(blink=blink(T, 2), gaze=(1, 0), mouth="grin")
    if T < 36.8:
        st = two_shot(T, mcp, dict(sab, mouth="flat" if T > 35.1 else "smile"))
        st.belt.append(milk_on_belt(1110))
        st.belt.append(lambda w, h: paste_rot(w, whiskey_sprite(0.7), 1260, BELT_Y - 80))
        img, to_s, _ = st.render(lerp(1460, 1480, seg(T, 34.1, 36.8)), 1.15)
        speech(img, W / 2 + 60, 200, "GUTSCHEINE\nNEHMEN WIR NICHT.", T - 35.16, size=44, tail=(1, 1))
        return img
    if T < 39.5:
        laugh = 36.82 <= T < 38.1
        bob = round(math.sin(T * 22) * 2) if laugh else 0
        st = two_shot(T, dict(mcp, mouth="teeth" if laugh else "grin", head_dy=bob), dict(sab, mouth="flat"))
        img, to_s, _ = st.render(X_MC, lerp(2.0, 2.12, seg(T, 36.8, 39.5)), fy=560)
        if laugh:
            burst(img, "HAHA!", 170, 260, T - 36.9, size=80, col=(40, 140, 80), bg=(255, 255, 255), dur=1.2,
                  angle=-12)
        speech(img, W / 2, 200, "WEISST DU,\nWER ICH BIN?", T - 38.18, size=56, tail=(-1, 1))
        return img
    st = two_shot(T, dict(mcp, mouth="o" if T > 41.3 else "grin"), dict(sab, mouth="smile"))
    img, to_s, _ = st.render(X_SAB, lerp(2.0, 2.12, seg(T, 39.5, 43.25)), fy=560)
    if T < 41.32:
        speech(img, W / 2, 210, "JA.", T - 39.56, size=80, tail=(1, 1))
    else:
        speech(img, W / 2, 210, "DER NÄCHSTE\nNACH DEM HERRN\nMIT DER MILCH.", T - 41.32, size=48, tail=(-1, 1))
    return img


def sc_shove(T):
    ts = 45.28
    k = ease_out(seg(T, ts - 0.1, ts + 0.12))
    turned = T >= 43.5
    mc_pose = dict(blink=False, gaze=(-1, 0) if turned else (1, 0), mouth="grin", brows="angry",
                   la=(lerp(6, 95, k), lerp(-8, -10, k)))
    du_pose = dict(blink=False, gaze=(1, 0), mouth="o" if T > ts else "flat", brows="sad" if T > ts else "normal")
    st = two_shot(T, mc_pose, dict(blink=blink(T, 4), gaze=(-1, 0), mouth="o" if T > ts else "flat"), du_pose)
    if T < ts:
        st.belt.append(milk_on_belt(1110))
    else:
        u = T - ts
        mx = 1110 - 340 * min(u, 0.6) / 0.6
        my = BELT_Y - 70 - 300 * u + 1500 * u * u
        if my < 1300:
            st.front.append(lambda w, h: paste_rot(w, milk_sprite(1.0), mx, my, rot=u * 700))
    z = lerp(1.3, 1.4, seg(T, 43.25, 47.2))
    img, to_s, _ = st.render(1150, z)
    if T >= ts:
        burst(img, "SCHUBS!", 220, 250, T - ts, size=88, dur=1.0, angle=-8)
    if T >= 45.85:
        d = ImageDraw.Draw(img)
        x, y = W / 2 - 60, 1225
        kk = ease_out(seg(T, 45.85, 46.05))
        r = random.Random(4)
        for i in range(9):
            a = r.uniform(math.pi, math.pi * 2)
            rr = r.uniform(40, 110) * kk
            d.ellipse([x + math.cos(a) * rr - 16, y + math.sin(a) * rr * 0.8 - 12, x + math.cos(a) * rr + 16,
                       y + math.sin(a) * rr * 0.8 + 12], fill=(250, 250, 250), outline=OUT, width=2)
        burst(img, "PLATSCH!", W / 2 + 120, 1130, T - 45.85, size=64, col=(40, 110, 220), bg=(255, 255, 255),
              dur=1.2, angle=6)
    return img


def sc_flee(T):
    st = two_shot(T, dict(blink=blink(T, 2), gaze=(-1, 0), mouth="grin"), dict(blink=blink(T, 4), mouth="flat"),
                  dict(blink=False, gaze=(-1, 0), mouth="o", brows="sad"))
    img, to_s, _ = st.render(X_DU, 2.1, fy=560)
    sweat(img, W / 2, 330, T, 1.6)
    D.speedlines(img, T, 0.45)
    return img


QW = 3800
Q_X0, Q_DX, Q_FEET, Q_H = 300, 165, 1180, 500


def queue_world(T, n=20, mc=False, cart_t=None):
    """Lange Schlange von der Seite (Welt 3800 x 1280)."""
    im = Image.new("RGBA", (QW, H), (236, 228, 206, 255))
    base = bg_store()
    for x in range(0, QW, WW):
        im.alpha_composite(base, (x, 0))
    order = [(CROWD[i % len(CROWD)], Q_X0 + i * Q_DX) for i in range(n)]
    if mc:
        order.append((MC_SAD, Q_X0 + n * Q_DX + 40))
    for i, (sp, x) in enumerate(order):
        pose = dict(blink=blink(T, i), gaze=(-1, 0), mouth="frown")
        if sp is MC_SAD:
            pose = dict(blink=blink(T, 9), gaze=(-1, 0), mouth="frown", brows="sad")
        put(im, sp, pose, x, Q_FEET, Q_H * sp["height"] / 1.8, shadow=True)
    if cart_t is not None and T >= cart_t - 0.4:
        k = ease_out(seg(T, cart_t - 0.4, cart_t))
        cart(ImageDraw.Draw(im), lerp(QW + 300, Q_X0 + n * Q_DX + 150, k), 1200, 1.3)
    return im


def sc_trapped(T):
    k = ease(seg(T, 48.3, 50.7))
    im = queue_world(T, 20, cart_t=50.9)
    cx = lerp(600, Q_X0 + 20 * Q_DX, k)
    img, to_s = view(im, cx, 700, 1.15)
    n = int(clamp(seg(T, 48.3, 49.7)) * 20)
    if T >= 48.28:
        chip(img, f"{n} LEUTE HINTER DIR", W / 2, 250, 48, fill=RED, fg=WHITE, age=T - 48.28, angle=-3)
    if T >= 50.9:
        burst(img, "KLIRR!", W / 2 + 120, 860, T - 50.9, size=64, dur=1.0, angle=-5)
    return img


def sc_mic(T):
    tm = 54.66
    k = ease_out(seg(T, tm - 0.15, tm + 0.2))
    calm = T < 54.5
    pose = dict(blink=calm, gaze=(-1, 0), mouth="smile" if calm else "open",
                ra=(lerp(6, 98, k), lerp(-8, 132, k)))
    st = Store(T)
    st.person(MC, dict(blink=blink(T, 2), gaze=(1, 0), mouth="grin"), X_MC)
    st.person(SAB, pose, X_SAB)
    z = lerp(1.9, 2.15, seg(T, 52.0, 57.4))
    img, to_s, hands = st.render(X_SAB, z, fy=600)
    if T >= tm - 0.15:
        hx, hy = to_s(*hands["sab"]["R"])
        mic(ImageDraw.Draw(img), hx, hy - 10, 1.6)
    if calm and T >= 52.4:
        for j in range(2):
            a = ((T * 0.8 + j * 0.5) % 1.0)
            r = 230 + a * 120
            dd = ImageDraw.Draw(img)
            dd.ellipse([W / 2 - r, 600 - r, W / 2 + r, 600 + r], outline=(120, 200, 255, int(160 * (1 - a))),
                       width=5)
    for tt in (55.68, 56.84):
        if T >= tt:
            age = T - tt
            if tt == 56.84 or age < 1.16:
                for j in range(3):
                    a = ((age * 1.4 + j * 0.33) % 1.0)
                    r = 60 + a * 320
                    ImageDraw.Draw(img).arc([W / 2 - r, 250 - r * 0.6, W / 2 + r, 250 + r * 0.6], 200, 340,
                                            fill=(255, 214, 40), width=6)
    if 55.68 <= T < 56.84:
        pop_text(img, "KASSE 3, BITTE!", W / 2, 230, T - 55.68, 92, (255, 214, 40), 8, angle=-4)
    if T >= 56.84:
        pop_text(img, "KASSE 3!", W / 2, 240, T - 56.84, 124, RED, 9, angle=4)
    return img


def sc_silence(T):
    if T < 59.56:
        st = Store(T)
        queue_people(st, 3)
        st.person(DU, dict(blink=False, gaze=(-1, 0), mouth="o"), X_DU)
        st.person(MC, dict(blink=False, gaze=(-1, 0), mouth="flat", brows="raised"), X_MC)
        st.person(SAB, dict(blink=blink(T, 4), mouth="flat"), X_SAB)
        img, to_s, _ = st.render(1250, lerp(1.15, 1.22, seg(T, 57.4, 59.56)))
        flash(img, 0.35, (0, 0, 20))
        if T >= 57.44:
            pop_text(img, "STILLE ...", W / 2, 220, T - 57.44, 90, WHITE, 7)
        return img
    return aisle(T, 0.0, z=lerp(1.0, 1.1, seg(T, 59.56, 61.1)))


def aisle(T, open_k, kh=None, kh_alpha=0.0, kh_tint=None, z=1.0, cy=640):
    im = Image.new("RGBA", (W, H), (226, 220, 204, 255))
    d = ImageDraw.Draw(im)
    for y in range(760, H, 70):
        for x in range(0, W, 70):
            c = (204, 204, 212) if ((x + y) // 70) % 2 else (220, 220, 228)
            d.rectangle([x, y, x + 70, y + 70], fill=c)
    d.line([(0, 760), (W, 760)], fill=OUT, width=4)
    for x0, x1 in ((0, 190), (W - 190, W)):
        d.rectangle([x0, 150, x1, 1000], fill=(150, 156, 166), outline=OUT, width=4)
        for row in range(5):
            yb = 300 + row * 160
            for cx in range(x0 + 25, x1 - 10, 40):
                r = random.Random(cx * 7 + row)
                col = r.choice(((200, 60, 50), (60, 120, 200), (230, 180, 40), (60, 150, 90)))
                d.rounded_rectangle([cx - 16, yb - 74, cx + 16, yb], radius=6, fill=(190, 190, 196), outline=OUT,
                                    width=2)
                d.rectangle([cx - 16, yb - 56, cx + 16, yb - 22], fill=col)
            d.rectangle([x0, yb, x1, yb + 12], fill=(110, 114, 124), outline=OUT, width=2)
    d.line([(W / 2, 0), (W / 2, 70)], fill=OUT, width=4)
    d.rounded_rectangle([W / 2 - 170, 70, W / 2 + 170, 145], radius=14, fill=(40, 140, 80), outline=OUT, width=5)
    f = font("anton", 54)
    tw = d.textlength("KONSERVEN", font=f)
    d.text((W / 2 - tw / 2, 72), "KONSERVEN", font=f, fill=WHITE)
    dx0, dx1, dy0, dy1 = 230, 490, 250, 780
    d.rectangle([dx0 - 14, dy0 - 14, dx1 + 14, dy1], fill=(90, 96, 106), outline=OUT, width=5)
    d.rectangle([dx0, dy0, dx1, dy1], fill=(20, 20, 26) if open_k < 0.05 else (255, 240, 200))
    if open_k > 0.05:
        g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(g).polygon([(dx0, dy1), (dx1, dy1), (dx1 + 280, H), (dx0 - 280, H)],
                                  fill=(255, 240, 200, int(130 * open_k)))
        im.alpha_composite(g.filter(ImageFilter.GaussianBlur(20)))
    if kh is not None:
        put(im, kh[0], kh[1], (dx0 + dx1) / 2, dy1 + 6, 560, alpha=kh_alpha, tint=kh_tint)
    d = ImageDraw.Draw(im)
    dw = (dx1 - dx0) * (1 - 0.85 * open_k)
    poly = [(dx0, dy0), (dx0 + dw, dy0 + 30 * open_k), (dx0 + dw, dy1 - 30 * open_k), (dx0, dy1)]
    d.polygon(poly, fill=(200, 206, 216))
    d.line(poly + [poly[0]], fill=OUT, width=5)
    if dw > 120:
        f2 = font("anton", int(34 * dw / (dx1 - dx0)) + 4)
        for j, s in enumerate(("NUR", "PERSONAL")):
            tw = d.textlength(s, font=f2)
            d.text((dx0 + dw / 2 - tw / 2, 380 + j * 44), s, font=f2, fill=(200, 40, 40))
        d.ellipse([dx0 + dw - 40, 520, dx0 + dw - 20, 540], fill=(90, 90, 96), outline=OUT, width=2)
    if z != 1.0:
        big = im.resize((int(W * z), int(H * z)), Image.BICUBIC)
        dcx = (dx0 + dx1) / 2
        x0 = int(clamp(dcx * z - W / 2 + (W / 2 - dcx) * 0.0, 0, W * z - W))
        y0 = int(clamp(cy * z - H / 2, 0, H * z - H))
        im = big.crop((x0, y0, x0 + W, y0 + H))
    return im


def sc_door(T):
    ko = ease_out(seg(T, 61.22, 61.6))
    lit = seg(T, 62.0, 62.3)
    apron = T >= 65.4
    sp = KH_AP if apron else KH
    pose = dict(blink=blink(T, 6), mouth="flat", brows="angry")
    if 64.98 <= T < 65.8:
        kk = math.sin(seg(T, 64.98, 65.8) * math.pi)
        pose["la"] = (lerp(6, 40, kk), lerp(-8, -120, kk))
        pose["ra"] = (lerp(6, 40, kk), lerp(-8, -120, kk))
    tint = (0.08, 0.08, 0.1) if T < 62.2 else None
    alpha = seg(T, 61.3, 61.6)
    if T < 62.22:
        z, cy = lerp(1.05, 1.2, seg(T, 61.1, 62.22)), 560
    elif T < 63.6:
        z, cy = lerp(1.9, 2.0, seg(T, 62.22, 63.6)), 470
    elif T < 64.9:
        z, cy = lerp(2.3, 2.4, seg(T, 63.6, 64.9)), 330
    else:
        z, cy = lerp(1.35, 1.45, seg(T, 64.9, 66.85)), 600
    img = aisle(T, ko, (sp, pose), alpha, tint, z, cy)
    if 61.22 <= T < 62.0:
        burst(img, "KNARZ", W / 2 + 160, 280, T - 61.22, size=64, col=(40, 40, 46), bg=(255, 255, 255), dur=0.8,
              angle=8)
    if 63.82 <= T < 64.9:
        chip(img, "PAPAKHA", W / 2, 1000, 60, age=T - 63.82, angle=-4)
    if 65.4 <= T < 65.7:
        flash(img, 0.4 * (1 - seg(T, 65.4, 65.7)))
    return img


def sc_like(T):
    st = Store(T)
    st.person(MC, dict(blink=blink(T, 2), gaze=(1, 0), mouth="o"), X_MC)
    up = ease_out(seg(T, 71.65, 71.95))
    st.person(SAB, dict(blink=blink(T, 4), mouth="teeth", la=(lerp(6, 150, up), 15), ra=(lerp(6, 150, up), 15)),
              X_SAB)
    img, to_s, _ = st.render(X_SAB, 1.7, fy=600)
    confetti(img, T, 71.6, gold=True, n=50)
    FM.cta_like(img, T - 72.95, cy=560)
    return img


def faceoff_store(T, kh_pose, mc_pose, kh_x=X_MC - 260, mc_x=X_MC, du_x=X_DU - 300, mc=True):
    st = Store(T)
    queue_people(st, 2, x0=du_x)
    st.person(DU, dict(blink=blink(T, 1), gaze=(1, 0), mouth="o"), du_x)
    st.person(SAB, dict(blink=blink(T, 4), gaze=(-1, 0), mouth="smile"), X_SAB)
    st.person(KH_AP, kh_pose, kh_x)
    if mc:
        st.person(MC, mc_pose, mc_x)
    return st


def sc_faceoff(T):
    point = ease_out(seg(T, 76.1, 76.35))
    kh_pose = dict(blink=blink(T, 6), gaze=(1, 0), mouth="open" if 76.18 <= T < 76.8 else "flat",
                   la=(lerp(6, 92, point), lerp(-8, 0, point)))
    mc_pose = dict(blink=blink(T, 2), gaze=(-1, 0), mouth="grin", brows="angry")
    st = faceoff_store(T, kh_pose, mc_pose)
    if T < 77.0:
        img, to_s, _ = st.render(lerp(1170, 1160, seg(T, 74.15, 77.0)), lerp(1.5, 1.6, seg(T, 74.15, 77.0)))
        if T >= 76.18:
            speech(img, 260, 190, "SCHLANGE.", T - 76.18, size=74, tail=(1, 1))
        return img
    img, to_s, _ = st.render(X_MC, lerp(2.0, 2.12, seg(T, 77.0, 79.45)), fy=560)
    if T >= 78.38:
        speech(img, W / 2 + 40, 200, "NIEMALS.", T - 78.38, size=80, tail=(-1, 1))
    return img


def lying_mc(x, y, rot=-90, pose=None):
    p = pose or dict(blink=False, mouth="o", brows="sad", la=(150, 20), ra=(150, 20))

    def fn(w, hands):
        put(w, MC_SAD, p, x, y, hgt(MC_SAD) * 0.85, rot)
    return fn


X_LIE = 700


def sc_takedown(T):
    tk = 79.5
    if T < tk:
        st = faceoff_store(T, dict(blink=False, la=(60, -60), ra=(60, -60), mouth="open"),
                           dict(blink=False, mouth="o", brows="raised"), kh_x=lerp(X_MC - 260, X_MC - 120,
                                                                                    seg(T, 79.45, tk)))
        img, _, _ = st.render(1170, 1.6)
        return img
    st = Store(T)
    queue_people(st, 2, x0=X_DU - 300)
    st.person(DU, dict(blink=False, gaze=(1, 0), mouth="o", brows="raised"), X_DU - 300)
    st.person(SAB, dict(blink=False, mouth="o", brows="raised"), X_SAB)
    st.person(KH_AP, dict(blink=False, la=(40, -60), ra=(40, -60), mouth="flat", head_dy=-6), X_MC - 120,
              FEET - 30)
    st.belt.append(lying_mc(X_LIE, BELT_Y - 38))
    z = 1.3 if T < 80.36 else lerp(1.5, 1.6, seg(T, 80.36, 82.1))
    img, to_s, _ = st.render(1020, z)
    if T < tk + 0.1:
        img = D.impact_frame(img, 1 - (T - tk) / 0.1)
    burst(img, "TAKEDOWN!", W / 2, 260, T - tk, size=104, dur=1.6, angle=-7)
    if T < tk + 0.5:
        r = random.Random(int(T * 30))
        d = ImageDraw.Draw(img)
        for i in range(10):
            x = W / 2 + r.uniform(-300, 300)
            y = 760 + r.uniform(-60, 60)
            rr = r.uniform(20, 50) * (1 + (T - tk) * 2)
            d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=(230, 230, 230, int(200 * (1 - (T - tk) / 0.5))))
    return img


BELT_V = 142.0


def mc_belt_x(T):
    if T < 82.12:
        return X_LIE
    return min(1480, X_LIE + (T - 82.12) * BELT_V)


def sc_belt(T):
    st = Store(T)
    st.speed = BELT_V if T >= 82.12 else 0
    queue_people(st, 2, x0=X_DU - 300)
    st.person(DU, dict(blink=blink(T, 1), gaze=(1, 0), mouth="o"), X_DU - 300)
    st.person(SAB, dict(blink=blink(T, 4), gaze=(-1, 0), mouth="flat"), X_SAB)
    st.person(KH_AP, dict(blink=blink(T, 6), gaze=(1, 0), mouth="flat"), X_MC - 160)
    x = mc_belt_x(T)
    fall = ease_out(seg(T, 87.6, 87.9))
    if T < 87.6:
        st.belt.append(lying_mc(x, BELT_Y - 38))
    else:
        fx_ = lerp(1480, X_BAG - 10, fall)
        fy_ = lerp(BELT_Y - 38, 600, fall) - 180 * math.sin(fall * math.pi)
        st.belt.append(lying_mc(fx_, fy_, rot=-90 - 90 * fall))
    st.front.append(lambda w, h: paper_bag(ImageDraw.Draw(w), X_BAG, 1110, 300, 480))
    beeps = (83.32, 83.96, 84.70)
    for b in beeps:
        if b <= T < b + 0.25:
            st.front.append(lambda w, h: ImageDraw.Draw(w).line([((X_SCAN0 + X_SCAN1) / 2, BELT_Y - 220),
                                                                  ((X_SCAN0 + X_SCAN1) / 2, BELT_Y)],
                                                                 fill=(255, 40, 40), width=12))
    cx = clamp(x + 420, 1000, 1890)
    img, to_s, _ = st.render(cx, 1.25)
    for j, b in enumerate(beeps):
        if T >= b:
            pop_text(img, "PIEP!", 150 + j * 210, 230 + (j % 2) * 100, T - b, 84, RED, 7, angle=-8 + j * 8,
                     dur=1.4)
    if T >= 87.7:
        burst(img, "PLUMPS!", W / 2, 260, T - 87.7, size=96, dur=1.1, angle=6)
    return img


def sc_scan(T):
    img = Image.new("RGBA", (W, H), (236, 228, 206, 255))
    d = ImageDraw.Draw(img)
    shelves(d, 0, W, 60, 3, 9, row_h=150)
    z = lerp(1.0, 1.08, seg(T, 88.75, 93.65))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    put(lay, MC_SAD, dict(sit=True, blink=False, mouth="o", brows="sad", la=(150, 30), ra=(150, 30)),
        W / 2 + 90, 880, 760)
    ld = ImageDraw.Draw(lay)
    paper_bag(ld, W / 2 + 90, 1180, 470, 470)
    ld.rectangle([0, 1180, W, H], fill=(60, 100, 160), outline=OUT, width=5)
    if T >= 92.70:
        k = ease_out(seg(T, 92.70, 92.85))
        r = 95 * (1.6 - 0.6 * k)
        cx, cy = W / 2 + 175, 470
        pts = []
        for i in range(24):
            a = i / 24 * 2 * math.pi
            q = r if i % 2 == 0 else r * 0.84
            pts.append((cx + math.cos(a) * q, cy + math.sin(a) * q))
        ld.polygon(pts, fill=(255, 220, 40), outline=OUT)
        f = font("anton", int(30 * r / 95))
        for j, s in enumerate(("-99%", "REDUZIERT")):
            tw = ld.textlength(s, font=f)
            ld.text((cx - tw / 2, cy - f.size * 1.1 + j * f.size * 1.05), s, font=f, fill=RED)
    big = lay.resize((int(W * z), int(H * z)), Image.BICUBIC)
    img.alpha_composite(big, (int(W / 2 - W * z / 2), int(H / 2 - H * z / 2)))
    d = ImageDraw.Draw(img)
    on = (int(T * 8) % 2 == 0) and 88.82 <= T < 90.6
    d.line([(-20, 920), (120, 800)], fill=SAB["top_col"], width=60)
    d.ellipse([100, 770, 160, 830], fill=SAB["skin"], outline=OUT, width=3)
    scanner(d, 150, 780, 2.0, on=on, tx=W / 2 + 80, ty=560)
    if T >= 90.44:
        k = ease_out(seg(T, 90.44, 90.6))
        bx0, by0 = 40, 150
        d.rounded_rectangle([bx0, by0, bx0 + 340 * k, by0 + 170], radius=14, fill=(20, 22, 26), outline=OUT, width=5)
        if k >= 1:
            f = font("anton", 54)
            d.text((bx0 + 24, by0 + 10), "1x CONOR", font=f, fill=(90, 255, 120))
            if T >= 91.38:
                d.text((bx0 + 24, by0 + 84), "0,42 €", font=f, fill=(90, 255, 120))
    return img


def sc_milk(T):
    st = Store(T)
    queue_people(st, 2)
    st.person(DU, dict(blink=blink(T, 1), gaze=(1, 0), mouth="teeth" if T > 97.5 else "o",
                       brows="raised" if T < 97.5 else "normal"), X_DU)
    st.person(SAB, dict(blink=blink(T, 4), gaze=(-1, 0), mouth="smile"), X_SAB)
    pick = seg(T, 93.7, 94.4)
    place = ease_out(seg(T, 95.4, 95.8))
    if T < 95.4:
        ra = (lerp(6, 30, math.sin(pick * math.pi)), lerp(-8, -20, pick))
    else:
        ra = (lerp(30, 70, place), lerp(-20, -40, place))
    kh_pose = dict(blink=blink(T, 6), gaze=(-1, 0), mouth="smile" if T > 97.2 else "flat", la=ra,
                   head_dy=round(-8 * math.sin(pick * math.pi)))
    st.person(KH_AP, kh_pose, X_MC)
    milk = milk_sprite(1.0)

    def draw_milk(w, hands):
        if T >= 95.8:
            paste_rot(w, milk, 1130, BELT_Y - milk.height / 2 + 4)
        elif T >= 94.05:
            hx, hy = hands["kh_ap"]["L"]
            paste_rot(w, milk, hx, hy - 40)
    st.front.append(draw_milk)
    z = lerp(1.35, 1.45, seg(T, 93.65, 99.0))
    img, to_s, _ = st.render(1150, z)
    if T >= 97.2:
        speech(img, W / 2 + 60, 190, "BRUDER.\nDU BIST DRAN.", T - 97.2, size=58, tail=(1, 1))
    if 95.5 <= T < 96.5:
        burst(img, "KLACK", W / 2 - 20, 900, T - 95.5, size=56, col=(40, 110, 220), bg=(255, 255, 255), dur=0.8, angle=-6)
    return img


def sc_back(T):
    im = queue_world(T, 20, mc=True)
    k = ease(seg(T, 99.0, 101.4))
    xl = Q_X0 + 20 * Q_DX + 40
    cx = lerp(600, xl - 120, k)
    img, to_s = view(im, cx, 700, 1.15 + 0.3 * ease(seg(T, 101.4, 103.3)))
    if T >= 101.62:
        chip(img, "VOR IHM: 20 LEUTE", W / 2, 250, 50, fill=RED, fg=WHITE, age=T - 101.62, angle=-3)
    if T >= 100.3:
        x, y = to_s(xl, Q_FEET - Q_H * MC_SAD["height"] / 1.8)
        arrow_label(img, "PLATZ 21", x, y - 10, T - 100.3, fill=(255, 214, 40))
    return img


def sc_last(T):
    xl = Q_X0 + 20 * Q_DX + 40
    if T < 105.5:
        im = queue_world(T, 20, mc=True)
        img, to_s = view(im, xl - 40, 820, lerp(2.0, 2.12, seg(T, 103.3, 105.5)))
        speech(img, W / 2, 200, "WEISST DU,\nWER ICH BIN?", T - 104.22, size=58, tail=(1, 1))
        return img
    st = Store(T)
    st.person(KH_AP, dict(blink=blink(T, 6), gaze=(1, 0), mouth="flat"), X_MC)
    st.person(SAB, dict(blink=blink(T, 4), gaze=(-1, 0), mouth="smile", ra=(98, 132)), X_SAB)
    img, to_s, hands = st.render(X_SAB, lerp(1.9, 2.05, seg(T, 105.5, 108.35)), fy=600)
    hx, hy = to_s(*hands["sab"]["R"])
    mic(ImageDraw.Draw(img), hx, hy - 10, 1.6)
    if T < 107.48:
        speech(img, W / 2 - 60, 220, "JA.", T - 105.52, size=90, tail=(1, 1))
    else:
        pop_text(img, "DER LETZTE.", W / 2, 240, T - 107.48, 120, RED, 9, angle=-4)
    return img


def sc_end(T):
    st = Store(T)
    queue_people(st, 2)
    st.person(DU, dict(blink=blink(T, 1), gaze=(1, 0), mouth="teeth"), X_DU)
    st.person(KH_AP, dict(blink=blink(T, 6), mouth="smile", la=(150, 15)), X_MC)
    st.person(SAB, dict(blink=blink(T, 4), mouth="teeth", ra=(150, 15)), X_SAB)
    st.belt.append(milk_on_belt(1130))
    img, _, _ = st.render(1300, 1.15)
    flash(img, 0.55, (0, 0, 0))
    D.cta_end(img, T, 108.38, 109.92)
    if T > 113.2:
        flash(img, seg(T, 113.2, 113.6), (0, 0, 0))
    return img


def sc_band(T):
    """Nahaufnahme Kassenband: Whiskey knallt aufs Band, dann der Gutschein."""
    img = Image.new("RGBA", (W, H), (236, 228, 206, 255))
    d = ImageDraw.Draw(img)
    shelves(d, 0, W, 40, 3, 7, row_h=150)
    d.rectangle([0, 760, W, 900], fill=(50, 50, 56), outline=OUT, width=5)
    off = (T * 60) % 80
    for x in range(-80, W + 80, 80):
        d.line([(x + off, 770), (x + off, 890)], fill=(80, 80, 88), width=5)
    d.rectangle([0, 900, W, H], fill=(60, 100, 160), outline=OUT, width=5)
    d.rectangle([0, 900, W, 940], fill=(200, 205, 215), outline=OUT, width=4)
    milk = milk_sprite(1.9)
    paste_rot(img, milk, 140, 800 - milk.height / 2)
    tb = 28.9
    k = ease_out(seg(T, tb - 0.25, tb), 2)
    wh = whiskey_sprite(1.75)
    y = lerp(-400, 800 - wh.height / 2, k)
    if T > tb - 0.25:
        paste_rot(img, wh, 440, y, rot=(1 - k) * 12)
    if T >= tb:
        burst(img, "KLONK!", 470, 230, T - tb, size=100, dur=1.1, angle=-10)
    tv = 31.52
    if T >= tv - 0.2:
        k2 = ease_out(seg(T, tv - 0.2, tv + 0.1))
        paste_rot(img, voucher_sprite(1.4), lerp(W + 300, W / 2, k2), 1140, rot=lerp(25, -5, k2))
    z = lerp(1.0, 1.1, ease(seg(T, 29.2, 34.1)))
    big = img.resize((int(W * z), int(H * z)), Image.BICUBIC)
    img = big.crop((int((W * z - W) * 0.45), int((H * z - H) * 0.6), int((W * z - W) * 0.45) + W,
                    int((H * z - H) * 0.6) + H))
    if T >= 33.16:
        chip(img, "FÜR SEINEN EIGENEN WHISKEY", W / 2, 250, 38, age=T - 33.16, angle=-2)
    return img


SHOTS = [
    (0.0, "roulette", sc_roulette),
    (3.62, "eyes", sc_eyes),
    (4.45, "mc_card", sc_mc_card),
    (6.5, "roulette2", sc_roulette),
    (11.9, "sab_card", sc_sab_card),
    (15.6, "grill_du", sc_grill_du),
    (18.85, "outside", sc_outside),
    (21.75, "queue", sc_queue_intro),
    (24.5, "cutin", sc_cutin),
    (28.8, "band", sc_band),
    (34.1, "dialog", sc_dialog),
    (43.25, "shove", sc_shove),
    (47.2, "flee", sc_flee),
    (48.2, "trapped", sc_trapped),
    (52.0, "mic", sc_mic),
    (57.4, "silence", sc_silence),
    (61.1, "door", sc_door),
    (66.85, "kh_card", sc_kh_card),
    (68.7, "grill_mc", sc_grill_mc),
    (71.6, "like", sc_like),
    (74.15, "faceoff", sc_faceoff),
    (79.45, "takedown", sc_takedown),
    (82.1, "belt", sc_belt),
    (88.75, "scan", sc_scan),
    (93.65, "milk", sc_milk),
    (99.0, "back", sc_back),
    (103.3, "last", sc_last),
    (108.35, "end", sc_end),
]
CUTS = [36.8, 39.5, 59.56, 62.22, 63.6, 64.9, 105.5]


def shot_at(T):
    cur = SHOTS[0]
    for s in SHOTS:
        if T >= s[0]:
            cur = s
    return cur


RED_WORDS = {"verprügelt", "beschützt", "mcgregor.", "sabine.", "gegrillt.", "milch.", "mcgregor.", "whiskey",
             "gutschein.", "nicht.", "bin?", "milch.", "schubst", "einkaufswagen.", "drei,", "drei.", "still",
             "khabib", "nurmagomedov.", "like", "schlange.", "niemals.", "takedown.", "kassenband.", "piep.",
             "tüten.", "cent.", "reduziert.", "dran.", "letzte.", "piep,", "piep.", "conor.", "3,", "3.", "speicher", "video.", "freund,", "vordrängelt."}
FIX = {"Connor": "Conor", "Connor.": "Conor.", "Ussig?": "Usyk?", "Rabib": "Khabib", "Papakar.": "Papakha.",
       "schuppst": "schubst", "Beep,": "Piep,", "beep,": "piep,", "beep.": "piep.", "scant": "scannt",
       "nächste": "Nächste", "letzte.": "Letzte.", "3": "3,"}


def load_words():
    raw = json.load(open(os.path.join(C.WORK, "words.json")))
    out = []
    i = 0
    while i < len(raw):
        w = dict(raw[i])
        s = FIX.get(w["w"], w["w"])
        if w["w"] == "Take" and i + 1 < len(raw) and raw[i + 1]["w"].lower().startswith("down"):
            out.append({"w": "Takedown.", "t0": w["s"], "t1": raw[i + 1]["e"], "red": True})
            i += 2
            continue
        out.append({"w": s, "t0": w["s"], "t1": w["e"], "red": s.lower().strip(",") in RED_WORDS
                    or s.lower() in RED_WORDS})
        i += 1
    return out


def caption_y(name):
    return {"roulette": 548, "roulette2": 548, "eyes": 760, "mc_card": 1040, "sab_card": 1080, "kh_card": 1080,
            "grill_du": 1130, "grill_mc": 1130, "end": 1090, "scan": 1050, "band": 945, "outside": 1120,
            "trapped": 380, "back": 380, "door": 1110}.get(name, 905)


# ------------------------------------------------------------------ Kamera
def build_cam():
    cam = fx.Cam(W, H)
    cam.punch(0.03, 0.08, 0.5)
    prev = None
    for i in range(int(TOP_LAND * FPS) + 2):
        T = i / FPS
        cell = math.floor(top_pos(T) + 0.5)
        if prev is not None and cell != prev and T > 1.6:
            cam.punch(T, 0.02, 0.1)
        prev = cell
    cam.hit(TOP_LAND, 0.7)
    for t, s in ((4.52, 1.2), (4.95, 1.0), (7.76, 0.6), (8.46, 0.9), (9.34, 0.6), (10.06, 0.6), (11.1, 1.1),
                 (11.95, 0.9), (13.06, 0.5), (15.62, 0.6), (16.9, 1.2), (17.54, 1.0), (20.58, 0.7), (23.8, 0.7),
                 (25.04, 0.9), (27.4, 0.6), (28.9, 1.4), (31.52, 0.7), (35.16, 0.5), (38.18, 0.8), (39.56, 0.6),
                 (41.32, 0.6), (45.28, 1.2), (45.8, 0.6), (47.26, 0.6), (50.9, 0.8), (54.66, 0.5), (55.68, 1.2),
                 (56.84, 1.5), (61.22, 0.8), (62.22, 0.8), (63.82, 0.8), (65.4, 0.7), (66.92, 1.2), (67.25, 0.9),
                 (70.0, 1.1), (70.6, 1.0), (72.95, 0.6), (76.18, 1.0), (78.38, 1.0), (79.5, 1.8), (80.36, 0.7),
                 (83.32, 0.5), (83.96, 0.5), (84.70, 0.5), (87.7, 1.1), (90.44, 0.6), (91.38, 0.6), (92.70, 1.2),
                 (95.5, 0.5), (97.2, 0.8), (101.62, 0.6), (104.22, 0.7), (105.52, 0.7), (107.48, 1.4)):
        cam.hit(t, s)
    for t in (4.52, 16.9, 56.84, 70.0, 79.5, 107.48):
        cam.pulse(t, a=0.4, dur=0.5)
    cam.zblur(3.4, 3.62, 0.15)
    cam.zblur(66.6, 66.92, 0.18)
    cam.shake(55.68, 10, 0.5)
    cam.shake(56.84, 16, 0.6)
    cam.shake(79.5, 20, 0.6)
    cam.shake(28.9, 14, 0.4)
    for t0, name, fn in SHOTS[1:]:
        if name not in ("end", "eyes", "mc_card"):
            cam.whip(t0, 70)
    for t in CUTS:
        cam.whip(t, 50)
    return cam


def parody(img):
    d = ImageDraw.Draw(img)
    f = font("anton", 20)
    d.rounded_rectangle([18, 1150, 118, 1180], radius=8, fill=(0, 0, 0, 150))
    d.text((30, 1152), "PARODIE", font=f, fill=(255, 255, 255, 200))


def grade(img, seed):
    """Flacher Look: nur leichtes Korn und eine sanfte Vignette."""
    import numpy as np
    a = np.asarray(img.convert("RGB")).astype(np.float32) / 255
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
    a = a * (1 - 0.32 * np.clip(r - 0.75, 0, 1) ** 1.5)[..., None]
    a = np.clip(a * 1.02 + 0.01, 0, 1)
    rng = np.random.default_rng(seed)
    a = a + rng.normal(0, 0.008, (H, W, 1)).astype(np.float32)
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))


def render_frame(args):
    i, dst = args
    if os.path.exists(dst):
        return
    T = i / FPS
    t0, name, fn = shot_at(T)
    img = fn(T)
    if img.mode != "RGBA":
        img = img.convert("RGBA")
    img = CAM.apply(img, T)
    if name not in ("mc_card", "kh_card"):
        C.captions(img, GROUPS, T, y=caption_y(name), size=58 if name.startswith("roulette") else 62)
    parody(img)
    grade(img, i).save(dst, compress_level=1)


def init(work):
    global GROUPS, CAM
    C.WORK = work
    GROUPS = C.caption_groups(load_words())
    CAM = build_cam()


def main():
    work, dst = sys.argv[1:3]
    C.WORK = work
    a, b = 0, int(TOTAL * FPS)
    jobs = 4
    args = sys.argv[3:]
    if "--range" in args:
        i = args.index("--range")
        a, b = int(float(args[i + 1]) * FPS), int(float(args[i + 2]) * FPS)
    if "--jobs" in args:
        jobs = int(args[args.index("--jobs") + 1])
    if "--frames" in args:
        fl = [int(round(float(x) * FPS)) for x in args[args.index("--frames") + 1].split(",")]
    else:
        fl = list(range(a, b))
    os.makedirs(dst, exist_ok=True)
    todo = [(i, os.path.join(dst, f"f{i:05d}.png")) for i in fl]
    with Pool(jobs, initializer=init, initargs=(work,)) as p:
        p.map(render_frame, todo, chunksize=4)
    print(f"{len(todo)} Frames")


if __name__ == "__main__":
    main()
