"""Komponiert alle Frames für „Dein Bodyguard für einen Tag – Folge 1: Khabib“.

  python compose.py <work> <outframes> [--range a b] [--frames t1,t2,...] [--jobs N]

Neuer Look (abgenommen im Look-Test, siehe looktest/): weiche Bodenschatten, schmales Randlicht von
der Lichtquelle, leicht weicher Hintergrund, Lichtkegel mit Staub, Bloom und warme bzw. kühle
Farbkorrektur je Ort, Idle-Animationen (Atmen, Blinzeln, Blickwechsel). Orte: Kinderzimmer, Küche,
Bus, Schulhof, Klassenzimmer, Flur am Abend. Bausteine (Roulette, Karte, Untertitel, Sprechblasen,
Kamera) aus den Roulette-Videos.
"""
import importlib.util
import math
import os
import random
import sys
from multiprocessing import Pool

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


KC = _load("kassecompose", os.path.join(ROOT, "kasse_mcgregor_khabib", "compose.py"))
D, fx, FM, C, P, F, M = KC.D, KC.fx, KC.FM, KC.C, KC.P, KC.F, KC.M
W, H, FPS = C.W, C.H, C.FPS
RED, YEL, WHITE, OUT = C.RED, C.YEL, C.WHITE, P.OUT
TOTAL = 96.9
flash, glow_spot, confetti = C.flash, C.glow_spot, C.confetti
seg, ease, ease_out, lerp, clamp = C.seg, C.ease, C.ease_out, C.lerp, C.clamp
font, speech = C.font, M.speech
blink, pop_text, burst, chip = KC.blink, KC.pop_text, KC.burst, KC.chip
sweat, paste_rot, arrow_label, sunburst = KC.sweat, KC.paste_rot, KC.arrow_label, KC.sunburst
GROUPS = None
CAM = None
PH = 640


def hgt(sp, k=1.0):
    return PH * sp["height"] / 1.8 * k


# ------------------------------------------------------------------ Figuren
KH = dict(KC.KH, extras=tuple(KC.KH.get("extras", ())) + ("shades",), name="kh")
KH_EAT = dict(KH, mouth="o", name="kh_eat")
DU = dict(KC.DU, name="du")
KID = P.spec(skin=P.SKIN["tan"], hair="short", hair_col=(60, 40, 26), top="tshirt", top_col=(250, 200, 40),
             sleeve="short", bottom="shorts", bottom_col=(60, 90, 160), shoes=(240, 240, 240), height=1.22, build=0.8,
             mouth="grin", brows="normal", name="kid")
TYP = P.spec(skin=P.SKIN["light"], hair="flat", hair_col=(170, 120, 60), hat="cap", top="tracksuit",
             top_col=(120, 40, 130), top_col2=(240, 240, 240), bottom="pants", bottom_col=(120, 40, 130),
             shoes=(240, 240, 240), height=1.78, build=0.95, mouth="grin", brows="normal", name="typ")
BULLY = P.spec(skin=P.SKIN["light"], hair="short", hair_col=(30, 24, 20), hat="cap", top="jacket",
               top_col=(200, 40, 44), top_col2=(30, 30, 34), bottom="pants", bottom_col=(40, 46, 60),
               shoes=(240, 240, 240), height=1.95, build=1.05, mouth="grin", brows="angry", name="bully")
TEACH = P.spec(skin=P.SKIN["pale"], hair="sides", hair_col=(120, 100, 80), beard="mustache", beard_col=(120, 100, 80),
               top="shirt", top_col=(170, 200, 230), sleeve="long", bottom="pants", bottom_col=(110, 90, 70),
               extras=("glasses",), height=1.76, build=1.0, belly=True, mouth="flat", brows="normal", name="teach")
MOM = P.spec(skin=P.SKIN["tan"], hair="long", hair_col=(70, 40, 26), top="shirt", top_col=(230, 120, 140),
             sleeve="long", bottom="pants", bottom_col=(50, 60, 90), extras=("apron",), height=1.66, build=0.9,
             mouth="smile", brows="normal", name="mom")
MOM["apron_col"] = (250, 240, 220)
KIDS = [P.spec(skin=P.SKIN[sk], hair=hs, hair_col=hc, top="hoodie" if i % 2 else "tshirt", top_col=tc,
               sleeve="short", bottom="pants", bottom_col=bc, shoes=(240, 240, 240), height=hh, build=0.85,
               mouth="o", brows="raised", name=f"k{i}")
        for i, (sk, hs, hc, tc, bc, hh) in enumerate((
            ("light", "short", (200, 150, 70), (40, 120, 200), (40, 40, 50), 1.62),
            ("brown", "afro", (24, 18, 14), (250, 160, 40), (60, 60, 70), 1.68),
            ("tan", "long", (50, 30, 20), (120, 200, 120), (40, 50, 80), 1.58),
            ("pale", "short", (120, 70, 40), (230, 70, 90), (30, 30, 40), 1.7),
            ("tan", "ponytail", (30, 20, 16), (150, 110, 220), (50, 40, 60), 1.6),
            ("light", "buzz", (60, 40, 30), (60, 60, 64), (40, 40, 50), 1.72)))]

# Roulette
_bx = {n: sp for n, sp in P.roulette_boxers()}
KH_MMA = F.mma(skin=(214, 168, 130), hair="buzz", hair_col=(28, 22, 18), beard="full", beard_col=(34, 26, 20),
               height=1.78, build=1.12, mouth="flat", brows="angry", name="kh_mma", bottom_col=(20, 20, 24),
               band_col=(200, 30, 30))
CELLS = [("OPA HEINZ", KC.OPA, "HAT EINEN STOCK"), ("DEIN COUSIN", KC.COUSIN, "FILMT NUR"),
         ("KHABIB", KH_MMA, "SMASH"), ("HAUSMEISTER", KC.HAUS, "HAT SCHLÜSSEL"),
         ("TYSON", _bx["TYSON"], "BEISST"), ("USYK", KC.USYK, "LÄCHELT NUR"),
         ("POSTBOTE", KC.POST, "KLINGELT 1x"), ("ALI", _bx["ALI"], "TANZT")]
NC = len(CELLS)
I_OPA, I_COU, I_KH = 0, 1, 2
STRIP_Y = 520
T_OPA, T_COU0, T_COU, T_KH0, T_KH = 5.05, 6.85, 7.2, 8.55, 9.05


def wheel_pos(T):
    p_opa = 3 * NC + I_OPA
    if T < T_OPA:
        return ease_out(seg(T, 0.0, T_OPA), 3.0) * p_opa
    if T < T_COU0:
        return p_opa
    if T < T_COU:
        return lerp(p_opa, p_opa + 1, ease(seg(T, T_COU0, T_COU)))
    if T < T_KH0:
        return p_opa + 1
    return lerp(p_opa + 1, p_opa + 2, ease_out(seg(T, T_KH0, T_KH), 2.4))


def sc_roulette(T):
    img = Image.new("RGBA", (W, H), (10, 12, 20, 255))
    C.pill(img, W / 2, 230, "DEIN BODYGUARD FÜR EINEN TAG · FOLGE 1", 22)
    KC.title_row(img, 400, "WER IST ", "DEIN", " BODYGUARD?", (255, 200, 40), 0.0)
    landed = None
    if T_OPA <= T < T_COU0:
        landed = I_OPA
    elif T_COU <= T < T_KH0:
        landed = I_COU
    elif T >= T_KH:
        landed = I_KH
    KC.strip(img, CELLS, wheel_pos(T), STRIP_Y, 0.0, landed, 1.0)
    cy = STRIP_Y + KC.CH / 2
    if 5.9 <= T < 6.75:
        burst(img, "NEIN!", W / 2, cy, T - 5.9, size=100, dur=0.85)
    if 7.9 <= T < 8.5:
        burst(img, "FAST!", W / 2, cy, T - 7.9, size=92, col=(40, 40, 46), bg=(255, 255, 255), dur=0.6)
    if T >= T_KH:
        confetti(img, T, T_KH, gold=True, n=60)
    return img


def sc_card(T):
    img = KC.card(T, 9.05, KH, dict(blink=False, mouth="flat"), (30, 40, 70), (50, 66, 110), "KHABIB",
                  "NURMAGOMEDOV", 9.12, 9.35)
    if T >= 10.0:
        chip(img, "DEIN BODYGUARD", W / 2, 1010, 50, age=T - 10.0, angle=-4)
    return img


# ------------------------------------------------------------------ Look-Bausteine
_SH = {}


def actor_sprite(sp, pose, h, rot, ldir, rim_col, tint=None):
    """Figur mit Randlicht und Abdunklung nach unten, ggf. gedreht. -> (Bild, Fußpunkt, Hände relativ)."""
    key = (sp["name"], repr(sorted(pose.items())), int(h), rot, ldir, rim_col, tint)
    v = _SH.get(key)
    if v is not None:
        return v
    if len(_SH) > 300:
        _SH.clear()
    im, (fx_, fy_), hands = KC.sprite(sp, pose, h, tint)
    pad = 12
    can = Image.new("RGBA", (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0))
    can.alpha_composite(im, (pad, pad))
    fx_, fy_ = fx_ + pad, fy_ + pad
    hands = {k: (x + pad, y + pad) for k, (x, y) in hands.items()}
    if rot:
        R = int(max(can.size) * 1.1)
        big = Image.new("RGBA", (2 * R, 2 * R), (0, 0, 0, 0))
        big.paste(can, (int(R - fx_), int(R - fy_)))
        big = big.rotate(rot, resample=Image.BICUBIC, center=(R, R))
        a = math.radians(rot)
        hands = {k: (R + (hx - fx_) * math.cos(a) + (hy - fy_) * math.sin(a),
                     R - (hx - fx_) * math.sin(a) + (hy - fy_) * math.cos(a)) for k, (hx, hy) in hands.items()}
        bb = big.getbbox() or (0, 0, 1, 1)
        bb = (max(0, bb[0] - pad), max(0, bb[1] - pad), min(big.width, bb[2] + pad), min(big.height, bb[3] + pad))
        can = big.crop(bb)
        fx_, fy_ = R - bb[0], R - bb[1]
        hands = {k: (x - bb[0], y - bb[1]) for k, (x, y) in hands.items()}
    can = shade(can, ldir, rim_col)
    v = (can, (fx_, fy_), hands)
    _SH[key] = v
    return v


def shade(lay, ldir, rim_col):
    a = lay.split()[3]
    dx, dy = int(ldir[0] * 7), int(ldir[1] * 7)
    inner = a.filter(ImageFilter.MinFilter(7))
    rim = ImageChops.multiply(ImageChops.subtract(inner, ImageChops.offset(inner, -dx, -dy)), inner)
    rim = ImageChops.multiply(rim.filter(ImageFilter.GaussianBlur(1.2)), inner)
    out = lay.copy()
    bb = a.getbbox()
    if bb:
        g = Image.new("L", lay.size, 0)
        gd = ImageDraw.Draw(g)
        y0, y1 = bb[1], bb[3]
        for y in range(y0, y1, 4):
            k = (y - y0) / max(1, y1 - y0)
            gd.rectangle([0, y, lay.width, y + 4], fill=int(70 * max(0, k - 0.45) / 0.55))
        dark = Image.new("RGBA", lay.size, (40, 24, 40, 0))
        dark.putalpha(ImageChops.multiply(g, a))
        out.alpha_composite(dark)
    rl = Image.new("RGBA", lay.size, rim_col + (0,))
    rl.putalpha(rim.point(lambda v: int(v * 0.55)))
    out.alpha_composite(rl)
    return out


def soft_shadow(img, x0, x1, y, strength=0.45, reach=150, col=(50, 26, 34)):
    """Bodenschatten von x0..x1 auf Höhe y (weich, vom Licht weg gezogen) + Kontaktschatten."""
    w = x1 - x0
    pad = 60 + abs(reach)
    bx0, by0 = int(min(x0, x0 + reach) - pad), int(y - 60)
    bw, bh = int(w + abs(reach) + 2 * pad), 140
    sh = Image.new("L", (bw, bh), 0)
    d = ImageDraw.Draw(sh)
    ox, oy = -bx0, -by0
    rx0, rx1 = (x0, x1 + reach) if reach >= 0 else (x0 + reach, x1)
    d.ellipse([rx0 + ox, y - 16 + oy, rx1 + ox, y + 24 + oy], fill=int(200 * strength))
    d.ellipse([x0 + w * 0.08 + ox, y - 9 + oy, x1 - w * 0.08 + ox, y + 11 + oy], fill=min(255, int(330 * strength)))
    sh = sh.filter(ImageFilter.GaussianBlur(9))
    c = Image.new("RGBA", (bw, bh), col + (0,))
    c.putalpha(sh)
    img.alpha_composite(c, (bx0, by0)) if bx0 >= 0 and by0 >= 0 else _comp_clip(img, c, bx0, by0)


def _comp_clip(img, lay, x, y):
    cx0, cy0 = max(0, -x), max(0, -y)
    if cx0 >= lay.width or cy0 >= lay.height:
        return
    img.alpha_composite(lay.crop((cx0, cy0, lay.width, lay.height)), (max(0, x), max(0, y)))


def paste_sprite(img, spr, x, y):
    _comp_clip(img, spr, int(round(x)), int(round(y)))


class Stage:
    """Ein Ort: Hintergrund (gecacht, leicht weich), Figuren mit Licht, Requisiten, Kamera, Farblook."""

    def __init__(self, T, bg, light):
        self.T = T
        self.w = bg.copy()
        self.light = light
        self.items = []
        self.hands = {}

    def actor(self, sp, pose, x, y, k=1.0, rot=0.0, shadow=True, tint=None, sh_strength=None):
        self.items.append(("a", sp, pose, x, y, hgt(sp, k), rot, shadow, tint, sh_strength))

    def fn(self, f):
        self.items.append(("f", f))

    def build(self):
        L = self.light
        sh_layer = Image.new("RGBA", self.w.size, (0, 0, 0, 0))
        fg = Image.new("RGBA", self.w.size, (0, 0, 0, 0))
        for it in self.items:
            if it[0] == "f":
                it[1](fg, self.hands)
                continue
            _, sp, pose, x, y, h, rot, shadow, tint, shs = it
            spr, (fx_, fy_), hands = actor_sprite(sp, pose, h, rot, L["dir"], L["rim"], tint)
            paste_sprite(fg, spr, x - fx_, y - fy_)
            self.hands[sp["name"]] = {k: (x - fx_ + hx, y - fy_ + hy) for k, (hx, hy) in hands.items()}
            if shadow:
                bb = spr.getbbox() or (0, 0, 1, 1)
                if rot:
                    x0, x1 = x - fx_ + bb[0], x - fx_ + bb[2]
                    gy = y + (shadow if isinstance(shadow, (int, float)) and shadow is not True else 40)
                else:
                    ww = (bb[2] - bb[0]) * 0.62
                    x0, x1 = x - ww / 2, x + ww / 2
                    gy = y
                soft_shadow(sh_layer, x0, x1, gy, shs if shs is not None else L.get("shadow", 0.45),
                            L.get("reach", 150))
        self.w.alpha_composite(sh_layer)
        if L.get("beam"):
            beam(self.w, L["beam"], L.get("beam_col", (255, 214, 150)), L.get("beam_a", 46))
        self.w.alpha_composite(fg)
        return self.hands

    def view(self, cx, cy, z):
        ww, wh = W / z, H / z
        x0 = clamp(cx - ww / 2, 0, self.w.width - ww)
        y0 = clamp(cy - wh / 2, 0, self.w.height - wh)
        img = self.w.transform((W, H), Image.AFFINE, (1 / z, 0, x0, 0, 1 / z, y0), resample=Image.BICUBIC)
        return img, (lambda x, y: ((x - x0) * z, (y - y0) * z))


_BEAM = {}


def beam(img, poly, col, a):
    key = (tuple(poly), img.size, col, a)
    lay = _BEAM.get(key)
    if lay is None:
        m = Image.new("L", img.size, 0)
        ImageDraw.Draw(m).polygon(poly, fill=a)
        m = m.filter(ImageFilter.GaussianBlur(40))
        lay = Image.new("RGBA", img.size, col + (0,))
        lay.putalpha(m)
        _BEAM[key] = lay
    img.alpha_composite(lay)


def dust(img, T, to_s, poly, n=46, seed=0):
    """Staub im Lichtkegel (poly in Weltkoordinaten: oben links, oben rechts, unten rechts, unten links)."""
    d = ImageDraw.Draw(img)
    (ax, ay), (bx, by_), (cx_, cy_), (dx_, dy_) = poly
    for i in range(n):
        r = random.Random(i + seed * 100)
        u, v = r.random(), r.random()
        v = (v + T * 0.012 * r.uniform(0.5, 1.5)) % 1.0
        top = (lerp(ax, bx, u), lerp(ay, by_, u))
        bot = (lerp(dx_, cx_, u), lerp(dy_, cy_, u))
        x = lerp(top[0], bot[0], v) + math.sin(T * 0.6 + i) * 14
        y = lerp(top[1], bot[1], v) + math.cos(T * 0.4 + i * 1.7) * 10
        sx, sy = to_s(x, y)
        s = r.uniform(1.2, 3.0)
        a = int(140 * (0.5 + 0.5 * math.sin(T * 2 + i)))
        d.ellipse([sx - s, sy - s, sx + s, sy + s], fill=(255, 246, 220, a))


_VIG = None


def grade(img, seed, warm=(0.035, 0.012, -0.03), cool=(-0.01, 0.0, 0.025), bloom=0.18, lift=0.0):
    global _VIG
    a = np.asarray(img.convert("RGB")).astype(np.float32) / 255
    bright = np.clip((a - 0.82) * 4, 0, 1)
    small = Image.fromarray((bright * 255).astype(np.uint8)).resize((W // 4, H // 4), Image.BILINEAR)
    bl = np.asarray(small.filter(ImageFilter.GaussianBlur(5)).resize((W, H), Image.BILINEAR)) / 255
    a = 1 - (1 - a) * (1 - bl * bloom)
    lum = a.mean(axis=2, keepdims=True)
    a = a + np.array(warm) * lum + np.array(cool) * (1 - lum) + lift
    a = np.clip(a, 0, 1)
    a = a + 0.16 * (a - 0.5) * (1 - np.abs(a - 0.5) * 2)
    if _VIG is None:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
        _VIG = (1 - 0.38 * np.clip(r - 0.6, 0, 1) ** 1.4)[..., None]
    a = a * _VIG
    rng = np.random.default_rng(seed)
    a = a + rng.normal(0, 0.008, (H, W, 1)).astype(np.float32)
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).convert("RGBA")


def idle(T, seed, **kw):
    """Atmen, Blinzeln, gelegentlicher Blickwechsel."""
    r = random.Random(seed)
    ph = r.uniform(0, 6)
    br = math.sin(T * 2.4 + ph)
    p = dict(blink=blink(T, seed), bob=0.5 + 0.5 * br, head_dy=0.3 * br)
    p.update(kw)
    return p


_BGS = {}


def cached_bg(key, fn):
    v = _BGS.get(key)
    if v is None:
        v = fn().filter(ImageFilter.GaussianBlur(0.9))
        _BGS[key] = v
    return v


def wall_grad(d, x0, y0, x1, y1, c0, c1, step=6):
    for y in range(y0, y1, step):
        k = (y - y0) / max(1, y1 - y0)
        d.rectangle([x0, y, x1, y + step], fill=tuple(int(lerp(a, b, k)) for a, b in zip(c0, c1)))


def floor_planks(d, x0, x1, y0, y1, c0=(176, 122, 80), c1=(186, 132, 88), lw=(150, 100, 64)):
    for y in range(y0, y1, 46):
        for x in range(x0 - 260, x1, 260):
            xx = x + (130 if (y // 46) % 2 else 0)
            c = c0 if ((xx // 260) + y // 46) % 2 else c1
            d.rectangle([xx, y, xx + 258, y + 44], fill=c)
            d.line([(xx, y), (xx + 258, y)], fill=lw, width=2)


def window(d, x0, y0, x1, y1, sky=((255, 196, 140), (255, 232, 200)), sun=True, frame=(250, 246, 240)):
    wall_grad(d, x0, y0, x1, y1, sky[0], sky[1], 3)
    if sun:
        d.ellipse([x1 - 170, y1 - 200, x1 - 50, y1 - 80], fill=(255, 246, 210))
    for i, (xx, hh, col) in enumerate(((x0, 120, (176, 120, 110)), (x0 + 100, 160, (150, 110, 120)),
                                       (x0 + 210, 100, (170, 130, 120)))):
        if xx + 110 > x1:
            break
        d.rectangle([xx, y1 - hh, xx + 110, y1], fill=col)
        d.polygon([(xx - 6, y1 - hh), (xx + 55, y1 - hh - 50), (xx + 116, y1 - hh)], fill=(130, 70, 60))
        for k in range(2):
            d.rectangle([xx + 20 + k * 45, y1 - hh + 30, xx + 45 + k * 45, y1 - hh + 60], fill=(255, 230, 150))
    d.rectangle([x0, y0, x1, y1], outline=frame, width=22)
    d.line([((x0 + x1) / 2, y0), ((x0 + x1) / 2, y1)], fill=frame, width=14)
    d.rectangle([x0 - 14, y0 - 14, x1 + 14, y1 + 14], outline=OUT, width=4)
    d.rectangle([x0 - 30, y1 + 8, x1 + 30, y1 + 30], fill=frame, outline=OUT, width=3)


def curtains(d, x0, x1, y0, y1, T, col=(250, 240, 220), line=(226, 212, 190)):
    for side, x in ((-1, x0 - 40), (1, x1 + 40)):
        sway = math.sin(T * 1.6 + side) * 6
        pts = [(x - 40, y0), (x + 40, y0), (x + 40 + sway, y1), (x - 40 + sway * 0.6, y1)]
        d.polygon(pts, fill=col)
        d.line(pts + [pts[0]], fill=OUT, width=3)
        for k in range(3):
            xx = x - 25 + k * 25
            d.line([(xx, y0 + 10), (xx + sway * 0.8, y1 - 10)], fill=line, width=4)
    d.rectangle([x0 - 100, y0 - 10, x1 + 100, y0 + 6], fill=(150, 110, 80), outline=OUT, width=3)


def phone(d, x, y, s=1.0, lit=True, rot=0):
    w, h = 26 * s, 46 * s
    d.rounded_rectangle([x - w / 2, y - h / 2, x + w / 2, y + h / 2], radius=int(5 * s), fill=(30, 30, 36),
                        outline=OUT, width=3)
    if lit:
        d.rounded_rectangle([x - w / 2 + 4, y - h / 2 + 5, x + w / 2 - 4, y + h / 2 - 5], radius=int(3 * s),
                            fill=(150, 210, 255))


# ------------------------------------------------------------------ Teaser: Schule
LT_DAY = dict(dir=(-1, -0.6), rim=(255, 240, 210), shadow=0.5, reach=170)


def bg_yard():
    WWy, WHy = 1800, 1600
    im = Image.new("RGBA", (WWy, WHy), (150, 200, 240, 255))
    d = ImageDraw.Draw(im)
    wall_grad(d, 0, 0, WWy, 700, (110, 170, 230), (200, 228, 245))
    for cx, cy, s in ((300, 160, 1.0), (1200, 120, 1.3), (1600, 230, 0.8)):
        for k in range(4):
            d.ellipse([cx + k * 50 * s - 60 * s, cy - 30 * s - (k % 2) * 20 * s, cx + k * 50 * s + 60 * s,
                       cy + 30 * s], fill=(250, 252, 255))
    # Schulgebäude
    d.rectangle([180, 260, 1620, 960], fill=(196, 110, 84), outline=OUT, width=6)
    for y in range(270, 960, 24):
        for x in range(180 + (12 if (y // 24) % 2 else 0), 1620, 48):
            d.rectangle([x, y, x + 46, y + 22], outline=(176, 96, 74), width=2)
    for row in range(3):
        for col in range(9):
            x = 240 + col * 150
            y = 320 + row * 200
            if 4 <= col <= 4 and row == 2:
                continue
            d.rectangle([x, y, x + 100, y + 130], fill=(170, 210, 235), outline=OUT, width=4)
            d.line([(x + 50, y), (x + 50, y + 130)], fill=(250, 250, 250), width=6)
            d.line([(x + 15, y + 15), (x + 40, y + 115)], fill=(215, 236, 248), width=5)
    d.rectangle([800, 720, 1000, 960], fill=(80, 90, 110), outline=OUT, width=6)
    d.line([(900, 720), (900, 960)], fill=OUT, width=4)
    d.rounded_rectangle([640, 180, 1160, 260], radius=12, fill=(30, 60, 120), outline=OUT, width=5)
    f = font("anton", 58)
    tw = d.textlength("GESAMTSCHULE", font=f)
    d.text((900 - tw / 2, 186), "GESAMTSCHULE", font=f, fill=WHITE)
    d.polygon([(150, 270), (900, 120), (1650, 270)], fill=(120, 60, 50), outline=OUT)
    d.line([(150, 270), (900, 120), (1650, 270), (150, 270)], fill=OUT, width=5)
    # Bäume
    for x in (80, 1720):
        d.rectangle([x - 18, 700, x + 18, 1000], fill=(120, 80, 50), outline=OUT, width=4)
        for k, (dx, dy, r) in enumerate(((0, 560, 150), (-90, 640, 110), (90, 640, 110))):
            d.ellipse([x + dx - r, dy - r, x + dx + r, dy + r], fill=(80, 150, 80) if k else (70, 140, 74),
                      outline=OUT, width=4)
    # Zaun + Schulhof
    d.rectangle([0, 960, WWy, WHy], fill=(150, 150, 158))
    for y in range(960, WHy, 70):
        d.line([(0, y), (WWy, y)], fill=(140, 140, 148), width=2)
    for x in range(0, WWy, 90):
        d.line([(x, 960), (x - 200, WHy)], fill=(140, 140, 148), width=2)
    d.line([(0, 960), (WWy, 960)], fill=OUT, width=5)
    d.ellipse([500, 1180, 1300, 1460], outline=(250, 250, 250), width=8)
    for x in range(120, WWy, 380):
        d.rectangle([x, 1050, x + 160, 1110], outline=(250, 220, 60), width=6)
    # Basketballkorb
    d.rectangle([1500, 600, 1520, 1000], fill=(90, 90, 100), outline=OUT, width=3)
    d.rectangle([1420, 560, 1600, 680], fill=(250, 250, 250), outline=OUT, width=5)
    d.ellipse([1460, 670, 1560, 690], outline=(230, 100, 40), width=6)
    return im


def sc_teaser(T):
    bg = cached_bg("yard", bg_yard)
    st = Stage(T, bg, LT_DAY)
    st.build()
    z = lerp(0.62, 0.72, seg(T, 10.75, 14.3))
    img, _ = st.view(900, 760, z)
    # riesiger Schatten von Khabib schiebt sich ins Bild
    k = ease(seg(T, 11.2, 13.6))
    sil, (fx_, fy_), _ = KC.sprite(KH, dict(blink=False), 1500)
    m = sil.split()[3].point(lambda v: int(v * 0.55))
    dark = Image.new("RGBA", sil.size, (20, 16, 30, 0))
    dark.putalpha(m)
    dark = dark.filter(ImageFilter.GaussianBlur(6))
    paste_sprite(img, dark, lerp(-700, -330, k), 1280 - fy_ + 300)
    img = grade(img, int(T * 30), warm=(0.0, -0.01, -0.02), cool=(-0.03, -0.02, 0.04), lift=-0.05)
    if T >= 10.8:
        pop_text(img, "BRUDER...", W / 2, 210, T - 10.8, 90, WHITE, 8)
    if T >= 11.7:
        pop_text(img, "DEINE SCHULE WEISS", W / 2, 330, T - 11.7, 62, (255, 214, 40), 7)
    if T >= 12.55:
        pop_text(img, "NOCH NICHTS", W / 2, 450, T - 12.55, 90, RED, 8, angle=-4)
    return img


# ------------------------------------------------------------------ Kinderzimmer
LT_BED = dict(dir=(-1, -0.4), rim=(255, 236, 200), shadow=0.45, reach=150,
              beam=[(80, 300), (330, 300), (900, 1500), (300, 1500)], beam_a=50)
BED_Y = 1000          # Matratzenoberkante
FLOOR_B = 1210
X_KH_B = 300
X_STAND = 470


def bg_bedroom():
    im = Image.new("RGBA", (1400, 1600), (0, 0, 0, 255))
    d = ImageDraw.Draw(im)
    wall_grad(d, 0, 0, 1400, FLOOR_B, (176, 206, 226), (150, 182, 206))
    d.rectangle([0, 760, 1400, 776], fill=(240, 240, 244), outline=OUT, width=3)
    window(d, 80, 300, 330, 640, sky=((255, 190, 130), (255, 228, 190)))
    curtains(d, 80, 330, 270, 700, 0.0, col=(250, 220, 140), line=(230, 196, 110))
    # Poster
    d.rectangle([820, 240, 1060, 560], fill=(30, 30, 40), outline=OUT, width=5)
    d.ellipse([880, 300, 1000, 420], fill=(220, 60, 50), outline=OUT, width=4)
    f = font("anton", 54)
    d.text((862, 450), "CHAMP", font=f, fill=(255, 214, 40))
    d.rectangle([1120, 300, 1300, 460], fill=(250, 250, 250), outline=OUT, width=4)
    for k in range(4):
        d.line([(1140, 330 + k * 30), (1280 - k * 20, 330 + k * 30)], fill=(150, 150, 170), width=5)
    # Regal
    d.rectangle([520, 380, 760, 400], fill=(170, 116, 74), outline=OUT, width=3)
    for k, col in enumerate(((220, 70, 70), (70, 120, 220), (250, 200, 40), (90, 170, 90))):
        d.rectangle([540 + k * 34, 310, 568 + k * 34, 380], fill=col, outline=OUT, width=2)
    d.ellipse([700, 320, 750, 380], fill=(250, 214, 40), outline=OUT, width=3)
    floor_planks(d, 0, 1400, FLOOR_B, 1600, (150, 110, 84), (160, 118, 90), (126, 90, 66))
    d.ellipse([560, 1260, 1300, 1420], fill=(90, 120, 170), outline=OUT, width=4)
    d.line([(0, FLOOR_B), (1400, FLOOR_B)], fill=OUT, width=5)
    # Bett
    d.rectangle([600, BED_Y + 40, 1290, FLOOR_B], fill=(130, 90, 60), outline=OUT, width=5)
    d.rectangle([590, 780, 630, FLOOR_B], fill=(130, 90, 60), outline=OUT, width=5)
    d.rounded_rectangle([610, BED_Y - 10, 1280, BED_Y + 50], radius=16, fill=(250, 250, 250), outline=OUT, width=4)
    d.rounded_rectangle([640, BED_Y - 70, 800, BED_Y + 4], radius=26, fill=(250, 250, 255), outline=OUT, width=4)
    # Nachttisch
    d.rectangle([X_STAND - 80, 930, X_STAND + 80, FLOOR_B], fill=(170, 116, 74), outline=OUT, width=5)
    d.rectangle([X_STAND - 60, 1000, X_STAND + 60, 1060], fill=(150, 100, 64), outline=OUT, width=3)
    return im


def alarm_clock(T, ring):
    def fn(w, hands):
        lay = Image.new("RGBA", (200, 200), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        d.ellipse([40, 50, 160, 170], fill=(220, 60, 60), outline=OUT, width=5)
        d.ellipse([58, 68, 142, 152], fill=(250, 250, 250), outline=OUT, width=3)
        d.line([(100, 110), (100, 80)], fill=OUT, width=5)
        d.line([(100, 110), (122, 110)], fill=OUT, width=5)
        for sx in (-1, 1):
            d.ellipse([100 + sx * 50 - 22, 26, 100 + sx * 50 + 22, 66], fill=(240, 200, 40), outline=OUT, width=4)
            d.line([(100 + sx * 40, 160), (100 + sx * 55, 185)], fill=OUT, width=6)
        rot = math.sin(T * 60) * 12 if ring else 0
        lay = lay.rotate(rot, resample=Image.BICUBIC, center=(100, 120)).resize((110, 110), Image.BICUBIC)
        paste_sprite(w, lay, X_STAND - 55, 930 - 102)
        if ring:
            d = ImageDraw.Draw(w)
            for k in range(3):
                a = (T * 4 + k / 3) % 1
                r = 30 + 60 * a
                d.arc([X_STAND - r, 870 - r, X_STAND + r, 870 + r], 200, 340,
                      fill=(255, 255, 255, int(255 * (1 - a))), width=5)
    return fn


def blanket(f_k=1.0):
    def fn(w, hands):
        d = ImageDraw.Draw(w)
        x0 = lerp(980, 760, f_k)
        d.rounded_rectangle([x0, BED_Y - 64, 1270, BED_Y + 36], radius=34, fill=(240, 150, 70), outline=OUT, width=5)
        for k in range(int((1270 - x0) // 70)):
            xx = x0 + 40 + k * 70
            d.ellipse([xx - 14, BED_Y - 30, xx + 14, BED_Y - 2], fill=(250, 200, 110))
    return fn


def sc_bedroom(T):
    st = Stage(T, cached_bg("bed", bg_bedroom), LT_BED)
    up = T >= 21.95
    wake = T >= 16.2
    st.fn(alarm_clock(T, 15.8 <= T < 17.0))
    if not up:
        pose = idle(T, 1, blink=not wake or blink(T, 1), mouth="o" if wake else "flat",
                    brows="raised" if wake else "normal", la=(6, -8), ra=(6, -8), gaze=(0, -1))
        st.actor(DU, pose, 1230, BED_Y - 52, k=0.92, rot=90, shadow=False)
        st.fn(blanket(1.0))
    else:
        k = ease_out(seg(T, 21.95, 22.3))
        st.actor(DU, idle(T, 1, sit=True, mouth="o", brows="raised", blink=False, gaze=(-1, 0),
                          la=(lerp(170, 60, k), -30), ra=(60, -30)), 760, BED_Y + 10, k=0.92, shadow=False)
        st.fn(blanket(0.6))
    point = ease_out(seg(T, 21.5, 21.8))
    st.actor(KH, idle(T, 6, mouth="open" if 21.5 <= T < 22.3 else "flat", gaze=(1, 0.2),
                      la=(40, -120) if T < 21.5 else (lerp(40, 6, point), lerp(-120, -8, point)),
                      ra=(40, -120) if T < 21.5 else (lerp(40, 100, point), lerp(-120, 0, point))),
             X_KH_B, FLOOR_B, tint=None if T >= 17.0 else (0.15, 0.15, 0.22))
    st.build()
    if T < 17.0:
        z, cx, cy = lerp(1.7, 1.85, seg(T, 14.3, 17.0)), 690, 920
    elif T < 20.6:
        z, cx, cy = lerp(1.65, 1.95, seg(T, 17.0, 20.6)), X_KH_B + 20, 660
    else:
        z, cx, cy = lerp(1.0, 1.06, seg(T, 20.6, 22.8)), 570, 860
    img, to_s = st.view(cx, cy, z)
    dust(img, T, to_s, LT_BED["beam"])
    img = grade(img, int(T * 30))
    if T >= 14.4 and T < 17.0:
        chip(img, "7:00 UHR", W / 2, 230, 56, age=T - 14.4, angle=-3)
    if 16.0 <= T < 17.0:
        burst(img, "RRRING!", W / 2 + 120, 400, T - 16.0, size=80, dur=1.0, angle=8)
    if 17.0 <= T < 17.5:
        flash(img, 0.35 * (1 - seg(T, 17.0, 17.5)))
    if 19.5 <= T < 20.6:
        x, y = W / 2 - 70, 560
        d = ImageDraw.Draw(img)
        k = math.sin(seg(T, 19.5, 19.9) * math.pi)
        for a in range(4):
            ang = a * math.pi / 2 + 0.4
            d.line([(x, y), (x + math.cos(ang) * 50 * k, y + math.sin(ang) * 50 * k)], fill=(255, 255, 255), width=6)
        chip(img, "SONNENBRILLE", W / 2, 230, 54, age=T - 19.5, angle=-4)
    if T >= 21.55:
        speech(img, W / 2 - 130, 250, "AUFSTEHEN,\nBRUDER.", T - 21.55, size=70, tail=(-1, 1))
    return img


# ------------------------------------------------------------------ Küche
LT_KIT = dict(dir=(-1, -0.4), rim=(255, 236, 200), shadow=0.45, reach=150,
              beam=[(130, 210), (460, 210), (900, 1400), (260, 1400)], beam_a=46)
FLOOR_K = 1180
X_TAB0, X_TAB1, TAB_Y = 120, 600, 1010


def bg_kitchen():
    im = Image.new("RGBA", (1100, 1500), (236, 212, 180, 255))
    d = ImageDraw.Draw(im)
    wall_grad(d, 0, 0, 1100, FLOOR_K, (232, 206, 172), (214, 186, 150))
    d.rectangle([0, 700, 1100, 716], fill=(190, 150, 110), outline=OUT, width=3)
    for y in range(430, 640, 42):
        for x in range(560, 1100, 42):
            d.rectangle([x, y, x + 42, y + 42], fill=(222, 236, 238), outline=(196, 210, 214), width=2)
    window(d, 120, 200, 470, 620)
    curtains(d, 120, 470, 170, 680, 0.0)
    d.rounded_rectangle([400, 570, 450, 628], radius=6, fill=(200, 100, 70), outline=OUT, width=3)
    for k in range(5):
        a = -1.2 + k * 0.6
        d.ellipse([425 + math.cos(a) * 40 - 18, 550 + math.sin(a) * 30 - 10, 425 + math.cos(a) * 40 + 18,
                   550 + math.sin(a) * 30 + 10], fill=(80, 150, 80), outline=OUT, width=2)
    d.rectangle([560, 640, 1100, FLOOR_K], fill=(110, 150, 150), outline=OUT, width=5)
    d.rectangle([550, 628, 1100, 652], fill=(240, 236, 228), outline=OUT, width=4)
    for x in range(580, 1100, 170):
        d.rounded_rectangle([x, 690, x + 150, 1150], radius=8, fill=(124, 166, 166), outline=OUT, width=3)
        d.rounded_rectangle([x + 60, 720, x + 90, 732], radius=4, fill=(220, 220, 220), outline=OUT, width=2)
    for x in range(560, 1100, 180):
        d.rounded_rectangle([x, 120, x + 170, 380], radius=8, fill=(124, 166, 166), outline=OUT, width=4)
        d.rounded_rectangle([x + 70, 340, x + 100, 352], radius=4, fill=(220, 220, 220), outline=OUT, width=2)
    d.rounded_rectangle([880, 520, 990, 630], radius=10, fill=(50, 50, 56), outline=OUT, width=4)
    d.rectangle([905, 560, 965, 600], fill=(30, 30, 34))
    d.ellipse([600, 30, 700, 130], fill=(250, 250, 250), outline=OUT, width=5)
    d.line([(650, 80), (680, 60)], fill=OUT, width=4)
    d.line([(650, 80), (640, 58)], fill=OUT, width=5)
    floor_planks(d, 0, 1100, FLOOR_K, 1500)
    d.line([(0, FLOOR_K), (1100, FLOOR_K)], fill=OUT, width=5)
    return im


def chair_fn(w, hands):
    d = ImageDraw.Draw(w)
    d.rounded_rectangle([150, 760, 186, 1290], radius=8, fill=(150, 100, 64), outline=OUT, width=4)
    d.rounded_rectangle([150, 1070, 400, 1100], radius=8, fill=(170, 116, 74), outline=OUT, width=4)
    for x in (170, 370):
        d.rectangle([x, 1100, x + 22, 1290], fill=(150, 100, 64), outline=OUT, width=3)


def table_fn(bread_on_plate=True):
    def fn(w, hands):
        d = ImageDraw.Draw(w)
        d.rectangle([X_TAB0, TAB_Y, X_TAB1, TAB_Y + 30], fill=(196, 140, 92), outline=OUT, width=5)
        for x in (150, 550):
            d.rectangle([x, TAB_Y + 30, x + 26, 1300], fill=(170, 116, 74), outline=OUT, width=4)
        d.ellipse([200, 990, 330, 1022], fill=(250, 250, 250), outline=OUT, width=3)
        if bread_on_plate:
            bread(d, 265, 991)
        d.rounded_rectangle([420, 950, 480, 1012], radius=10, fill=(220, 60, 60), outline=OUT, width=4)
        d.arc([465, 965, 500, 1000], 270, 90, fill=OUT, width=6)
    return fn


def bread(d, x, y, s=1.0):
    d.rounded_rectangle([x - 40 * s, y - 13 * s, x + 40 * s, y + 13 * s], radius=int(10 * s), fill=(214, 160, 90),
                        outline=OUT, width=3)
    d.rounded_rectangle([x - 33 * s, y - 17 * s, x + 33 * s, y - 5 * s], radius=int(6 * s), fill=(110, 60, 30))


def steam(img, T, x, y, z=1.0):
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for k in range(3):
        ph = (T * 0.7 + k / 3) % 1.0
        yy = y - ph * 120 * z
        xx = x + math.sin(ph * 6 + k) * 12 * z
        r = (10 + ph * 16) * z
        d.ellipse([xx - r, yy - r, xx + r, yy + r], fill=(255, 255, 255, int(110 * (1 - ph))))
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(5)))


X_KH_K, X_KID = 760, 520


def sc_kitchen(T):
    st = Stage(T, cached_bg("kit", bg_kitchen), LT_KIT)
    grab = ease_out(seg(T, 23.5, 23.9))
    back = ease_out(seg(T, 28.6, 29.1))
    has_bread = 23.9 <= T < 29.0
    kid_x = X_KID + 60 * ease(seg(T, 23.9, 24.6)) - 60 * ease(seg(T, 28.2, 28.7))
    scared = T >= 26.3
    st.fn(chair_fn)
    st.actor(DU, idle(T, 1, sit=True, gaze=(1, 0) if T > 23.4 else (0, 0),
                      mouth="o" if 23.6 < T < 26.3 else ("smile" if T > 29.5 else ("o" if (T * 4) % 1 < 0.5 else "flat")),
                      brows="raised" if 23.6 < T < 26.3 else "normal", ra=(60, -70), la=(20, -40)), 300, 1075,
             k=0.95, shadow=False)
    st.fn(table_fn(not has_bread))
    reach = grab if T < 24.3 else (1 - ease(seg(T, 24.3, 24.6)))
    reach = max(reach, back if T >= 28.6 else 0)
    if T >= 28.6:
        reach = back if T < 29.2 else 1 - ease(seg(T, 29.2, 29.5))
    kp = idle(T, 3, mouth="grin" if not scared else ("o" if T < 30.1 else "open"),
              brows="raised" if scared else "normal", gaze=(-1, 0) if not scared else (1, -0.2),
              ra=(6, -8), la=(lerp(6, 100, reach), lerp(-8, 10, reach)))
    if T >= 30.1:
        kp["head_dy"] = -4
    st.actor(KID, kp, kid_x, FLOOR_K + 20, k=1.0)
    stare = T >= 26.3
    st.actor(KH, idle(T, 6, mouth="flat", gaze=(-1, 0.2) if stare else (-1, 0), brows="angry",
                      la=(40, -120), ra=(40, -120)), X_KH_K, FLOOR_K + 40, k=1.05)

    def bfn(w, hands):
        if has_bread:
            hx, hy = hands["kid"]["L"]
            bread(ImageDraw.Draw(w), hx, hy - 6, 0.9)
    st.fn(bfn)
    st.build()
    if T < 26.3:
        img, to_s = st.view(lerp(520, 500, seg(T, 22.8, 26.3)), 860, lerp(1.15, 1.25, seg(T, 22.8, 26.3)))
    elif T < 27.6:
        img, to_s = st.view(X_KH_K - 10, 560, lerp(2.3, 2.5, seg(T, 26.3, 27.6)))
    else:
        img, to_s = st.view(470, 900, lerp(1.4, 1.5, seg(T, 27.6, 31.4)))
    dust(img, T, to_s, LT_KIT["beam"], seed=2)
    sx, sy = to_s(450, 940)
    steam(img, T, sx, sy)
    img = grade(img, int(T * 30))
    if 22.9 <= T < 24.6:
        chip(img, "KLEINER BRUDER", W / 2, 230, 52, age=T - 22.9, angle=-3)
    if 23.9 <= T < 25.0:
        burst(img, "ZACK!", W / 2 + 140, 420, T - 23.9, size=70, dur=0.9, angle=6)
    if 26.3 <= T < 27.6:
        d = ImageDraw.Draw(img)
        k = math.sin(seg(T, 26.5, 26.9) * math.pi)
        x, y = W / 2 - 90, 560
        for a in range(4):
            ang = a * math.pi / 2 + 0.4
            d.line([(x, y), (x + math.cos(ang) * 50 * k, y + math.sin(ang) * 50 * k)], fill=(255, 255, 255), width=6)
    if T >= 27.6 and T < 29.0:
        sweat(img, W / 2 + 60, 420, T, 1.3)
    if T >= 30.15:
        speech(img, W / 2 + 120, 250, "TSCHULDIGUNG...", T - 30.15, size=54, tail=(1, 1))
    return img


# ------------------------------------------------------------------ Bus
LT_BUS = dict(dir=(-0.2, -1), rim=(230, 245, 255), shadow=0.4, reach=60)
BUS_W = 2000
FLOOR_U = 1220
SEAT_Y = 1040
X_SEAT, X_BACK = 760, 1700


def bg_bus():
    im = Image.new("RGBA", (BUS_W, 1600), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, BUS_W, 1600], fill=(214, 220, 224))
    wall_grad(d, 0, 0, BUS_W, 300, (190, 196, 204), (214, 220, 224))
    d.rectangle([0, 0, BUS_W, 110], fill=(160, 166, 176), outline=OUT, width=4)
    for x in range(100, BUS_W, 300):
        d.rounded_rectangle([x, 90, x + 160, 104], radius=6, fill=(250, 250, 240), outline=OUT, width=2)
    # Fensterband (Löcher)
    for x in range(40, BUS_W, 330):
        d.rounded_rectangle([x, 300, x + 290, 690], radius=30, fill=(0, 0, 0, 0), outline=OUT, width=8)
    d.rectangle([0, 690, BUS_W, 760], fill=(90, 150, 200), outline=OUT, width=4)
    d.rectangle([0, 760, BUS_W, FLOOR_U], fill=(200, 206, 212))
    d.rectangle([0, FLOOR_U, BUS_W, 1600], fill=(70, 74, 84))
    for x in range(0, BUS_W, 40):
        d.line([(x, FLOOR_U), (x - 30, 1600)], fill=(62, 66, 76), width=3)
    d.line([(0, FLOOR_U), (BUS_W, FLOOR_U)], fill=OUT, width=5)
    # Haltestangen
    for x in range(260, BUS_W, 520):
        d.rectangle([x - 9, 110, x + 9, FLOOR_U], fill=(250, 200, 40), outline=OUT, width=3)
        d.ellipse([x - 20, 380, x + 20, 420], fill=(220, 60, 60), outline=OUT, width=3)
    d.rectangle([0, 200, BUS_W, 214], fill=(170, 176, 186), outline=OUT, width=2)
    for x in range(120, BUS_W, 200):
        d.line([(x, 214), (x, 260)], fill=(90, 90, 100), width=4)
        d.ellipse([x - 18, 256, x + 18, 290], outline=(90, 90, 100), width=6)
    # Linienanzeige
    d.rounded_rectangle([780, 130, 1220, 190], radius=8, fill=(20, 20, 24), outline=OUT, width=4)
    f = font("anton", 38)
    d.text((800, 138), "LINIE 7 · SCHULZENTRUM", font=f, fill=(255, 150, 30))
    return im


def outside(img_w, T, x_off=0):
    """Vorbeiziehende Stadt hinter den Busfenstern (zwei Ebenen)."""
    lay = Image.new("RGBA", (BUS_W, 420), (170, 210, 240, 255))
    d = ImageDraw.Draw(lay)
    wall_grad(d, 0, 0, BUS_W, 420, (140, 196, 240), (220, 236, 248), 4)
    sp1, sp2 = 240, 620
    for layer, sp, base, hmin, hmax, cols in ((0, sp1, 400, 160, 300, ((170, 180, 200), (186, 176, 190))),
                                              (1, sp2, 420, 80, 200, ((210, 120, 100), (230, 190, 120),
                                                                      (120, 170, 140), (160, 140, 200)))):
        r = random.Random(layer)
        blocks = [(r.uniform(140, 260), r.uniform(hmin, hmax), r.choice(cols)) for _ in range(40)]
        total = sum(b[0] + 20 for b in blocks)
        x = -(T * sp) % total - total
        while x < BUS_W:
            for bw, bh, col in blocks:
                if x > BUS_W:
                    break
                if x + bw > 0:
                    d.rectangle([x, base - bh, x + bw, base], fill=col, outline=OUT if layer else None,
                                width=3 if layer else 0)
                    if layer:
                        for wy in range(int(base - bh + 20), base - 30, 44):
                            for wx in range(int(x + 16), int(x + bw - 30), 44):
                                d.rectangle([wx, wy, wx + 22, wy + 26], fill=(250, 240, 200))
                x += bw + 20
    # Bäume ganz vorne, schnell
    for k in range(12):
        x = (k * 360 - T * 1100) % (BUS_W + 400) - 200
        d.ellipse([x - 90, 240, x + 90, 420], fill=(80, 150, 80), outline=OUT, width=3)
    img_w.alpha_composite(lay.filter(ImageFilter.GaussianBlur(1.2)), (0, 290))


def seat(d, x, y=SEAT_Y, col=(40, 90, 160)):
    d.rounded_rectangle([x - 120, y - 260, x - 80, y + 20], radius=14, fill=col, outline=OUT, width=5)
    d.rounded_rectangle([x - 120, y - 10, x + 110, y + 34], radius=14, fill=col, outline=OUT, width=5)
    for k in range(6):
        d.ellipse([x - 100 + k * 34, y, x - 90 + k * 34, y + 10], fill=(250, 200, 40))
    d.rectangle([x - 20, y + 34, x + 10, FLOOR_U], fill=(90, 90, 100), outline=OUT, width=3)


def bus_world(T):
    base = Image.new("RGBA", (BUS_W, 1600), (0, 0, 0, 255))
    outside(base, T)
    base.alpha_composite(cached_bg("bus", bg_bus))
    d = ImageDraw.Draw(base)
    for x in (X_SEAT - 520, X_SEAT, X_SEAT + 520, X_BACK):
        if x != X_SEAT and x != X_BACK:
            seat(d, x)
    # wandernde Lichtstreifen auf dem Boden
    lay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    for k in range(8):
        x = (k * 330 - T * 240) % (BUS_W + 600) - 300
        ld.polygon([(x, FLOOR_U), (x + 200, FLOOR_U), (x + 120, 1600), (x - 120, 1600)], fill=(255, 250, 230, 40))
    base.alpha_composite(lay.filter(ImageFilter.GaussianBlur(10)))
    return base


def seat_fn(x):
    def fn(w, hands):
        seat(ImageDraw.Draw(w), x)
    return fn


X_DU_U, X_KH_U = 460, 1020


def sc_bus(T):
    st = Stage(T, bus_world(T), LT_BUS)
    lift = T >= 40.35
    carry = ease(seg(T, 43.0, 44.4))
    drop = T >= 44.4
    st.fn(seat_fn(X_SEAT))
    st.fn(seat_fn(X_BACK))
    st.actor(DU, idle(T, 1, gaze=(1, 0), mouth="o" if 35.0 < T < 40.3 else ("teeth" if T > 41.7 else "flat"),
                      brows="raised" if T > 40.3 else "normal", ra=(150, 10), la=(6, -8)), X_DU_U, FLOOR_U)
    typ_pose = idle(T, 4, mouth="grin" if T < 40.35 else "o", brows="normal" if T < 38.8 else
                    ("angry" if T < 40.35 else "raised"), gaze=(1, 0) if T < 37.0 else (1, -0.3))
    kh_x = lerp(X_KH_U, X_BACK + 200, carry) if not drop else X_BACK + 200
    up = ease_out(seg(T, 40.35, 40.8))
    walk = (T * 2) % 1 if 43.0 < T < 44.4 else 0
    if not lift:
        st.actor(TYP, dict(typ_pose, sit=True, la=(30, -60), ra=(30, -60)), X_SEAT, SEAT_Y, shadow=False)
        st.actor(KH, idle(T, 6, mouth="open" if 35.4 <= T < 37.2 else "flat", gaze=(-1, 0.3), brows="angry",
                          la=(40, -120), ra=(40, -120)), kh_x, FLOOR_U + 20, k=1.05)
    elif not drop:
        hk = hgt(KH, 1.05)
        st.actor(KH, idle(T, 6, mouth="flat", gaze=(-1, -0.4), walk=walk, la=(lerp(40, 168, up), lerp(-120, 8, up)),
                          ra=(lerp(40, 168, up), lerp(-120, 8, up))), kh_x, FLOOR_U + 20, k=1.05)
        flail = math.sin(T * 16)
        ht = hgt(TYP)
        ty = FLOOR_U + 20 - hk * lerp(0.55, 1.06, up)
        st.actor(TYP, dict(typ_pose, blink=False, la=(120 + 30 * flail, 20), ra=(120 - 30 * flail, 20)),
                 kh_x - ht * 0.47, ty, rot=-90, shadow=False)
    else:
        st.actor(TYP, dict(typ_pose, sit=True, mouth="o", brows="sad", la=(6, -8), ra=(6, -8)), X_BACK, SEAT_Y,
                 shadow=False)
        st.actor(KH, idle(T, 6, mouth="flat", gaze=(-1, 0)), kh_x, FLOOR_U + 20, k=1.05)
    st.build()
    sway = math.sin(T * 1.7) * 6
    if T < 35.0:
        img, to_s = st.view(lerp(700, 760, seg(T, 31.4, 35.0)), 830 + sway, 1.0)
    elif T < 37.6:
        img, to_s = st.view(X_KH_U - 160, 760 + sway, 1.45)
    elif T < 40.3:
        img, to_s = st.view(X_SEAT + 40, 880 + sway, 1.6)
    elif T < 43.0:
        img, to_s = st.view(X_KH_U - 60, 640 + sway, lerp(1.0, 1.08, seg(T, 40.3, 43.0)))
    else:
        img, to_s = st.view(lerp(X_KH_U - 60, X_BACK + 60, ease(seg(T, 43.0, 44.6))), 760 + sway, 1.0)
    img = grade(img, int(T * 30), warm=(0.01, 0.005, -0.01), cool=(-0.01, 0.005, 0.03), bloom=0.12)
    if T >= 31.6 and T < 34.4:
        chip(img, "7:30 · BUS", W / 2, 230, 56, age=T - 31.6, angle=-3)
    if 34.4 <= T < 35.0:
        x, y = to_s(X_SEAT, 760)
        arrow_label(img, "DEIN PLATZ", x, y, T - 34.4)
    if 35.4 <= T < 37.6:
        speech(img, W / 2 + 60, 230, "BRUDER.\nSTEH AUF.", T - 35.4, size=72, tail=(1, 1))
    if 38.9 <= T < 40.3:
        speech(img, W / 2 - 40, 230, "UND WENN\nNICHT?", T - 38.9, size=72, tail=(-1, 1))
    if 40.4 <= T < 41.6:
        burst(img, "HOPP!", W / 2, 260, T - 40.4, size=96, dur=1.2, angle=-6)
    if 41.7 <= T < 43.0:
        chip(img, "GANZ RUHIG", W / 2, 230, 58, age=T - 41.7, angle=3)
    if T >= 44.4:
        burst(img, "PLUMPS", W / 2, 300, T - 44.4, size=84, col=(40, 40, 46), bg=(255, 255, 255), dur=0.9, angle=6)
    return img


def sc_like(T):
    st = Stage(T, bus_world(T), LT_BUS)
    st.fn(seat_fn(X_SEAT))
    st.actor(DU, idle(T, 1, sit=True, mouth="teeth", gaze=(1, 0), la=(150, 15), ra=(150, 15)), X_SEAT, SEAT_Y,
             shadow=False)
    st.actor(KH, idle(T, 6, mouth="smile", gaze=(-1, 0.2), la=(40, -120), ra=(40, -120)), X_SEAT + 260,
             FLOOR_U + 20, k=1.05)
    st.build()
    img, _ = st.view(X_SEAT + 130, 820 + math.sin(T * 1.7) * 6, 1.25)
    img = grade(img, int(T * 30), warm=(0.01, 0.005, -0.01), cool=(-0.01, 0.005, 0.03), bloom=0.12)
    confetti(img, T, 45.4, gold=True, n=50)
    FM.cta_like(img, T - 47.8, cy=560)
    return img


# ------------------------------------------------------------------ Schulhof
FLOOR_Y = 1250
X_DU_Y, X_BUL, X_KH_Y = 760, 1000, 860
X_LIE = 820


def crowd(st, T, filming):
    pos = ((220, 1080), (400, 1050), (1500, 1060), (1660, 1085), (1330, 1035), (90, 1040))
    for i, (sp, (x, y)) in enumerate(zip(KIDS, pos)):
        up = filming and T >= 67.45 + i * 0.08
        side = 1 if x < 900 else -1
        p = idle(T, 20 + i, mouth="o", brows="raised", gaze=(side, 0))
        if up:
            p.update(la=(150, -20), ra=(6, -8))
        st.actor(sp, p, x, y, k=0.82)

        def pf(w, hands, n=sp["name"], up=up):
            if up:
                hx, hy = hands[n]["L"]
                phone(ImageDraw.Draw(w), hx, hy - 24, 1.1, True)
        st.fn(pf)


def sc_yard(T):
    st = Stage(T, cached_bg("yard", bg_yard), LT_DAY)
    tk = 57.2
    filming = T >= 67.45
    if T >= 58.2 and (T < 60.0 or T >= 67.4):
        crowd(st, T, filming)
    if T < tk:
        walk_b = ease(seg(T, 49.2, 51.8))
        bx = lerp(X_BUL + 500, X_BUL, walk_b)
        grab = ease_out(seg(T, 52.2, 52.6))
        bp = idle(T, 8, mouth="grin", brows="angry", gaze=(-1, 0.2), walk=(T * 2) % 1 if 49.2 < T < 51.8 else 0,
                  la=(lerp(6, 80, grab), lerp(-8, 0, grab)))
        step = ease(seg(T, 55.1, 55.7))
        du_x = X_DU_Y - 120 * step
        st.actor(DU, idle(T, 1, mouth="o" if T > 51.9 else "smile", brows="raised" if T > 51.9 else "normal",
                          gaze=(1, 0), la=(40, -110), ra=(6, -8)), du_x, FLOOR_Y)
        st.fn(lambda w, h: phone(ImageDraw.Draw(w), h["du"]["L"][0], h["du"]["L"][1] - 20, 1.1, True))
        if T >= 55.0:
            kx = lerp(X_DU_Y - 500, X_KH_Y, step)
            st.actor(KH, idle(T, 6, mouth="flat", gaze=(1, 0), brows="angry", walk=(T * 2) % 1 if step < 1 else 0,
                              la=(40, -120), ra=(40, -120)), kx, FLOOR_Y + 20, k=1.05)
        st.actor(BULLY, bp, bx, FLOOR_Y + 10)
        st.build()
        if T < 53.0:
            img, to_s = st.view(lerp(1000, 900, ease(seg(T, 49.0, 52.0))), 880, 1.15)
        elif T < 55.0:
            img, to_s = st.view(X_BUL - 40, 650, 1.75)
        else:
            img, to_s = st.view(X_KH_Y + 40, 780, lerp(1.2, 1.3, seg(T, 55.0, tk)))
    else:
        # Takedown: Bully liegt (Kopf rechts), Khabib oben
        tap = 66.45 <= T < 67.45
        lp = dict(blink=False, mouth="open" if tap else "o", brows="sad", la=(150, 20),
                  ra=(lerp(150, 110, abs(math.sin(T * 14))) if tap else 150, 20))
        st.actor(DU, idle(T, 1, mouth="o", brows="raised", gaze=(1, 0.3), la=(40, -110)), 560, FLOOR_Y - 20)
        st.fn(lambda w, h: phone(ImageDraw.Draw(w), h["du"]["L"][0], h["du"]["L"][1] - 20, 1.1, True))
        st.actor(BULLY, lp, X_LIE, FLOOR_Y - 60, rot=-90, shadow=60)
        st.actor(KH, idle(T, 6, sit=True, mouth="open" if 63.9 <= T < 65.2 else "flat", gaze=(1, 0.5),
                          la=(70, -40), ra=(70, -40), head_dy=-4), X_LIE + 330, FLOOR_Y - 50, k=1.05, shadow=False)
        st.build()
        if T < 58.2:
            img, to_s = st.view(X_LIE + 300, 1000, 1.3)
        elif T < 60.0:
            img, to_s = st.view(900, 980, lerp(0.85, 0.9, seg(T, 58.2, 60.0)))
        elif T < 63.0:
            img, to_s = st.view(X_LIE + 380, 1000, lerp(1.45, 1.55, seg(T, 60.0, 63.0)))
        elif T < 67.4:
            img, to_s = st.view(X_LIE + 470, 1040, lerp(1.7, 1.8, seg(T, 63.0, 67.4)))
        else:
            img, to_s = st.view(900, 980, lerp(0.9, 0.95, seg(T, 67.4, 69.2)))
    img = grade(img, int(T * 30), warm=(0.03, 0.015, -0.02), bloom=0.15)
    if 49.3 <= T < 51.0:
        chip(img, "GROSSE PAUSE", W / 2, 230, 58, age=T - 49.3, angle=-3)
    if 50.8 <= T < 53.0:
        chip(img, "DER GRÖSSTE AUS DER 10.", W / 2, 320, 44, fill=RED, fg=WHITE, age=T - 50.8, angle=3)
    if 53.9 <= T < 55.0:
        speech(img, W / 2 + 40, 230, "GIB HER,\nKLEINER.", T - 53.9, size=74, tail=(1, 1))
    if T >= tk:
        if T < tk + 0.1:
            img = D.impact_frame(img, 1 - (T - tk) / 0.1)
        if T < 58.2:
            burst(img, "TAKEDOWN!", W / 2, 260, T - tk, size=104, dur=1.0, angle=-7)
            r = random.Random(int(T * 30))
            d = ImageDraw.Draw(img)
            for i in range(12):
                x = W / 2 + r.uniform(-320, 320)
                y = 980 + r.uniform(-60, 80)
                rr = r.uniform(20, 55) * (1 + (T - tk) * 2)
                d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=(210, 205, 200, int(200 * (1 - (T - tk)))))
    if 58.3 <= T < 60.0:
        chip(img, "MITTEN AUF DEM SCHULHOF", W / 2, 230, 46, age=T - 58.3, angle=-3)
    if 60.3 <= T < 61.3:
        chip(img, "KHABIB OBEN", W / 2, 230, 56, age=T - 60.3, angle=3)
    if 61.3 <= T < 63.0:
        chip(img, "GANZ RUHIG. WIE IMMER.", W / 2, 230, 48, age=T - 61.3, angle=-3)
    if 63.95 <= T < 66.4:
        speech(img, W / 2 - 40, 230, "BRUDER.\nGIB AUF.", T - 63.95, size=80, tail=(1, 1))
    if 66.45 <= T < 67.45 and int(T * 7) % 2 == 0:
        burst(img, "TAP TAP", W / 2 + 140, 560, 0.5, size=66, col=(40, 40, 46), bg=(255, 255, 255), dur=1.0,
              angle=-6)
    if filming:
        r = random.Random(int(T * 12))
        for k in range(2):
            if r.random() < 0.5:
                x, y = r.uniform(60, W - 60), r.uniform(700, 1000)
                glow_spot(img, x, y, 70, (255, 255, 255), 0.8)
        chip(img, "DIE GANZE SCHULE FILMT", W / 2, 230, 46, fill=RED, fg=WHITE, age=T - 67.5, angle=3)
    return img


# ------------------------------------------------------------------ Klassenzimmer
LT_CLS = dict(dir=(-1, -0.4), rim=(255, 240, 214), shadow=0.4, reach=130,
              beam=[(60, 260), (300, 260), (800, 1500), (260, 1500)], beam_a=40)
FLOOR_C = 1200
X_TEACH, X_DU_C, X_KH_C = 600, 980, 1250


def bg_class():
    im = Image.new("RGBA", (1500, 1600), (0, 0, 0, 255))
    d = ImageDraw.Draw(im)
    wall_grad(d, 0, 0, 1500, FLOOR_C, (244, 230, 196), (226, 208, 170))
    window(d, 60, 260, 300, 640, sky=((150, 200, 240), (220, 236, 248)), sun=False)
    # Tafel
    d.rectangle([380, 220, 1240, 650], fill=(40, 80, 60), outline=(130, 90, 60), width=18)
    d.rectangle([362, 202, 1258, 668], outline=OUT, width=4)
    f = font("anton", 70)
    d.text((440, 250), "MATHE", font=f, fill=(250, 250, 240))
    f2 = font("anton", 52)
    d.text((440, 360), "x² + 2x - 8 = 0", font=f2, fill=(235, 240, 230))
    d.text((440, 440), "x = ?", font=f2, fill=(235, 240, 230))
    d.text((900, 520), "∑ π", font=f2, fill=(235, 240, 230))
    d.rectangle([420, 650, 1200, 668], fill=(130, 90, 60), outline=OUT, width=3)
    d.ellipse([1300, 120, 1400, 220], fill=(250, 250, 250), outline=OUT, width=5)
    d.line([(1350, 170), (1350, 135)], fill=OUT, width=4)
    d.line([(1350, 170), (1375, 170)], fill=OUT, width=4)
    for k, col in enumerate(((220, 80, 80), (80, 140, 220), (240, 200, 60))):
        d.rectangle([1300 + k * 50, 320, 1340 + k * 50, 520], fill=col, outline=OUT, width=3)
    floor_planks(d, 0, 1500, FLOOR_C, 1600, (170, 140, 110), (180, 150, 118), (150, 120, 92))
    d.line([(0, FLOOR_C), (1500, FLOOR_C)], fill=OUT, width=5)
    # Lehrerpult
    d.rectangle([340, 930, 760, 1200], fill=(150, 104, 70), outline=OUT, width=5)
    d.rectangle([320, 910, 780, 940], fill=(170, 120, 80), outline=OUT, width=4)
    return im


def desk(d, x, y=1080, w=220):
    d.rectangle([x - w / 2, y, x + w / 2, y + 26], fill=(200, 170, 120), outline=OUT, width=4)
    for xx in (x - w / 2 + 14, x + w / 2 - 30):
        d.rectangle([xx, y + 26, xx + 16, 1320], fill=(90, 90, 100), outline=OUT, width=3)


def tiny_chair(d, x, y):
    d.rectangle([x - 70, y, x + 70, y + 20], fill=(60, 120, 190), outline=OUT, width=4)
    d.rectangle([x - 70, y - 140, x - 52, y + 20], fill=(60, 120, 190), outline=OUT, width=4)
    for xx in (x - 60, x + 50):
        d.rectangle([xx, y + 20, xx + 12, 1320], fill=(90, 90, 100), outline=OUT, width=3)


def sc_class(T):
    st = Stage(T, cached_bg("cls", bg_class), LT_CLS)
    test = T >= 71.7
    stand = ease_out(seg(T, 73.4, 73.8))
    okay = T >= 77.9
    tp = idle(T, 9, mouth="open" if (71.7 <= T < 72.9 or 77.9 <= T < 79.9) else ("o" if T > 73.5 else "smile"),
              brows="raised" if 73.5 < T < 77.9 else "normal", gaze=(1, 0),
              la=(60, -60) if test else (6, -8), ra=(60, -60) if test else (6, -8))
    st.actor(TEACH, tp, X_TEACH, FLOOR_C + 10)

    def papers(w, hands):
        if not test or okay and T > 79.0:
            return
        hx = (hands["teach"]["L"][0] + hands["teach"]["R"][0]) / 2
        hy = (hands["teach"]["L"][1] + hands["teach"]["R"][1]) / 2
        d = ImageDraw.Draw(w)
        for k in range(5):
            d.rectangle([hx - 60 + k * 2, hy - 30 - k * 6, hx + 60 + k * 2, hy + 10 - k * 6], fill=(250, 250, 250),
                        outline=OUT, width=2)
    st.fn(papers)
    st.fn(lambda w, h: tiny_chair(ImageDraw.Draw(w), X_DU_C, 1100))
    st.actor(DU, idle(T, 1, sit=True, mouth="o" if 71.9 < T < 78.0 else ("teeth" if T > 79.5 else "flat"),
                      brows="raised" if 71.9 < T < 78 else "normal", gaze=(-1, 0), la=(30, -60), ra=(30, -60)),
             X_DU_C, 1100, k=0.95, shadow=False)
    st.fn(lambda w, h: desk(ImageDraw.Draw(w), X_DU_C - 40))
    if stand < 0.5:
        st.fn(lambda w, h: tiny_chair(ImageDraw.Draw(w), X_KH_C, 1100))
        st.actor(KH, idle(T, 6, sit=True, mouth="flat", gaze=(-1, 0.2), la=(30, -60), ra=(30, -60)), X_KH_C, 1100,
                 k=1.05, shadow=False)
        st.fn(lambda w, h: desk(ImageDraw.Draw(w), X_KH_C - 40))
    else:
        st.fn(lambda w, h: desk(ImageDraw.Draw(w), X_KH_C - 40))
        st.actor(KH, idle(T, 6, mouth="flat", gaze=(-1, 0.1), brows="angry", la=(40, -120), ra=(40, -120)),
                 X_KH_C + 120, FLOOR_C + 40, k=1.05)
        tc = 1.0 - ease_out(seg(T, 73.6, 73.9))
        st.fn(lambda w, h: tiny_chair(ImageDraw.Draw(w), X_KH_C + 160 + 60 * (1 - tc), 1100 + 60 * (1 - tc)))
    st.build()
    if T < 73.4:
        img, to_s = st.view(lerp(950, 970, seg(T, 69.2, 73.4)), 860, lerp(0.8, 0.82, seg(T, 69.2, 73.4)))
    elif T < 75.5:
        img, to_s = st.view(X_KH_C + 100, 600, lerp(1.9, 2.3, ease(seg(T, 73.4, 75.5))))
    elif T < 76.6:
        img, to_s = st.view(X_KH_C + 120, 560, 2.5)
    else:
        img, to_s = st.view(X_TEACH + 40, 640, lerp(1.9, 2.0, seg(T, 76.6, 80.4)))
    dust(img, T, to_s, LT_CLS["beam"], seed=3)
    img = grade(img, int(T * 30), bloom=0.15)
    if T >= 69.4 and T < 71.6:
        pop_text(img, "MATHE.", W / 2, 240, T - 69.4, 120, WHITE, 9, angle=-4)
    if 71.75 <= T < 73.4:
        speech(img, W / 2 - 100, 220, "ÜBERRASCHUNGS-\nTEST!", T - 71.75, size=62, tail=(-1, 1))
    if 73.45 <= T < 74.4:
        burst(img, "ZACK", W / 2 + 120, 300, T - 73.45, size=74, col=(40, 40, 46), bg=(255, 255, 255), dur=0.9)
    if 75.5 <= T < 76.6:
        speech(img, W / 2, 230, "...", T - 75.5, size=110, tail=(1, 1))
    if 76.6 <= T:
        sweat(img, W / 2 + 100, 420, T, 1.4)
    if 77.95 <= T < 80.4:
        speech(img, W / 2 + 60, 220, "OKAY...\nDER TEST IST\nMORGEN.", T - 77.95, size=58, tail=(-1, 1))
    if T >= 79.7:
        confetti(img, T, 79.7, gold=False, n=40)
    return img


# ------------------------------------------------------------------ Flur am Abend
LT_HALL = dict(dir=(1, -0.6), rim=(255, 200, 130), shadow=0.5, reach=-140)
FLOOR_H = 1220
X_MOM, X_DU_H, X_KH_H, X_DOOR_H = 380, 640, 1000, 1180


def bg_hall():
    im = Image.new("RGBA", (1400, 1600), (0, 0, 0, 255))
    d = ImageDraw.Draw(im)
    wall_grad(d, 0, 0, 1400, FLOOR_H, (120, 90, 110), (90, 70, 92))
    for x in range(0, 1400, 60):
        d.line([(x, 0), (x, FLOOR_H)], fill=(110, 82, 102), width=6)
    d.rectangle([0, 820, 1400, 840], fill=(70, 50, 60), outline=OUT, width=3)
    # Bilder
    for x, y, w, h, col in ((140, 330, 180, 140, (200, 160, 90)), (380, 300, 120, 170, (120, 150, 200)),
                            (560, 360, 160, 110, (170, 120, 160))):
        d.rectangle([x, y, x + w, y + h], fill=col, outline=(200, 170, 110), width=10)
        d.rectangle([x - 6, y - 6, x + w + 6, y + h + 6], outline=OUT, width=3)
        d.ellipse([x + w * 0.3, y + h * 0.25, x + w * 0.6, y + h * 0.65], fill=(240, 220, 190))
    # Wandlampe
    d.rectangle([790, 360, 810, 420], fill=(60, 50, 40), outline=OUT, width=3)
    d.polygon([(750, 300), (850, 300), (870, 380), (730, 380)], fill=(255, 220, 150), outline=OUT)
    # Fenster am Ende: Abendhimmel
    wall_grad(d, 870, 250, 1010, 520, (40, 50, 110), (200, 110, 120), 3)
    d.ellipse([950, 280, 980, 310], fill=(250, 250, 230))
    d.rectangle([870, 250, 1010, 520], outline=(240, 230, 220), width=12)
    d.rectangle([862, 242, 1018, 528], outline=OUT, width=3)
    # Haustür
    d.rectangle([X_DOOR_H - 120, 360, X_DOOR_H + 120, FLOOR_H], fill=(150, 90, 50), outline=OUT, width=6)
    for k in range(3):
        d.rectangle([X_DOOR_H - 90, 400 + k * 260, X_DOOR_H + 90, 620 + k * 260 - 40], outline=(120, 70, 40), width=6)
    d.ellipse([X_DOOR_H + 70, 790, X_DOOR_H + 96, 816], fill=(240, 200, 60), outline=OUT, width=3)
    # Garderobe
    d.rectangle([1300, 420, 1316, FLOOR_H], fill=(90, 60, 40), outline=OUT, width=3)
    for k, col in enumerate(((60, 90, 140), (180, 60, 60))):
        d.ellipse([1270 + k * 20, 440 + k * 40, 1350 + k * 20, 660 + k * 40], fill=col, outline=OUT, width=3)
    floor_planks(d, 0, 1400, FLOOR_H, 1600, (120, 80, 60), (130, 88, 66), (100, 66, 50))
    d.ellipse([200, 1300, 1100, 1480], fill=(140, 60, 60), outline=OUT, width=4)
    d.line([(0, FLOOR_H), (1400, FLOOR_H)], fill=OUT, width=5)
    return im


def plate(d, x, y, full=1.0):
    d.ellipse([x - 56, y - 14, x + 56, y + 14], fill=(250, 250, 250), outline=OUT, width=3)
    if full > 0.05:
        r = 40 * full
        d.ellipse([x - r, y - 14 - r * 0.4, x + r, y + 4], fill=(230, 160, 60), outline=OUT, width=2)
        d.ellipse([x - r * 0.5, y - 20 - r * 0.3, x + r * 0.1, y - 4], fill=(120, 170, 80))
        d.ellipse([x, y - 18 - r * 0.3, x + r * 0.6, y - 2], fill=(180, 70, 50))


def lamp_glow(img, to_s, z):
    x, y = to_s(800, 340)
    glow_spot(img, x, y, 320 * z, (255, 190, 110), 0.55)


def sc_hall(T, end=False):
    st = Stage(T, cached_bg("hall", bg_hall), LT_HALL)
    take = ease_out(seg(T, 85.8, 86.2))
    eating = 86.2 <= T < 87.8
    leave = ease(seg(T, 88.2, 89.0)) if not end else 1.0
    mom_ask = 82.25 <= T < 83.7
    st.actor(MOM, idle(T, 11, mouth="open" if mom_ask else ("o" if T > 85.8 else "smile"),
                       brows="raised" if T > 82.2 else "normal", gaze=(1, 0),
                       la=(60, -60) if take < 0.5 else (6, -8), ra=(60, -60) if take < 0.5 else (6, -8)),
             X_MOM, FLOOR_H + 10)
    st.actor(DU, idle(T, 1, mouth="o" if T < 88.8 or end else "teeth", gaze=(1, 0) if T > 83 else (-1, 0),
                      brows="raised" if 85.8 < T < 88 else "normal"), X_DU_H, FLOOR_H)
    kx = lerp(X_KH_H, X_DOOR_H - 30, leave)
    kh_sp = KH
    kp = idle(T, 6, mouth="open" if (83.8 <= T < 85.6 or 88.8 <= T < 90.9) else
              ("o" if eating and (T * 5) % 1 < 0.5 else "flat"), gaze=(-1, 0.1),
              la=(40, -120) if take < 0.5 else (70, -70), ra=(40, -120) if take < 0.5 else (6, -8))
    if end:
        kp = idle(T, 6, mouth="smile", gaze=(-1, 0), la=(6, -8), ra=(160, 10))
    st.actor(kh_sp, kp, kx, FLOOR_H + 30, k=1.05)

    def pfn(w, hands):
        if end:
            return
        d = ImageDraw.Draw(w)
        if take < 0.5:
            hx = (hands["mom"]["L"][0] + hands["mom"]["R"][0]) / 2
            hy = (hands["mom"]["L"][1] + hands["mom"]["R"][1]) / 2
            if T >= 80.6:
                plate(d, hx, hy - 8)
        else:
            hx, hy = hands["kh"]["L"]
            plate(d, hx, hy - 8, 1 - seg(T, 86.2, 87.6))
    st.fn(pfn)
    st.build()
    if end:
        img, to_s = st.view(800, 800, 1.0)
    elif T < 82.2:
        img, to_s = st.view(lerp(700, 720, seg(T, 80.4, 82.2)), 860, lerp(0.84, 0.86, seg(T, 80.4, 82.2)))
    elif T < 83.75:
        img, to_s = st.view(X_MOM + 60, 640, 1.8)
    elif T < 85.7:
        img, to_s = st.view(X_KH_H - 20, 580, lerp(1.8, 1.9, seg(T, 83.75, 85.7)))
    elif T < 87.8:
        img, to_s = st.view(820, 760, 1.25)
    else:
        img, to_s = st.view(lerp(X_KH_H - 40, X_DOOR_H - 60, leave), 600, lerp(1.7, 1.8, seg(T, 87.8, 91.2)))
    lamp_glow(img, to_s, 1.0)
    img = grade(img, int(T * 30), warm=(0.05, 0.015, -0.04), cool=(-0.03, -0.01, 0.05), bloom=0.22)
    if end:
        return img
    if 80.6 <= T < 82.2:
        chip(img, "ABENDS", W / 2, 230, 60, age=T - 80.6, angle=-3)
    if mom_ask:
        speech(img, W / 2 + 40, 220, "WER IST DER MANN\nIM FLUR?", T - 82.25, size=58, tail=(-1, 1))
    if 83.8 <= T < 85.7:
        speech(img, W / 2, 220, "ICH BIN\nBODYGUARD.", T - 83.8, size=76, tail=(1, 1))
    if 86.25 <= T < 87.8:
        burst(img, "MAMPF!", W / 2 + 120, 420, T - 86.25, size=92, col=(220, 120, 30), dur=1.5, angle=7)
        chip(img, "DEIN ABENDESSEN", W / 2, 250, 50, fill=RED, fg=WHITE, age=T - 86.3, angle=-3)
    if 88.85 <= T < 90.2:
        speech(img, W / 2 - 40, 220, "MORGEN WIEDER,\nBRUDER.", T - 88.85, size=62, tail=(1, 1))
    if T >= 90.2:
        speech(img, W / 2 - 40, 220, "SCHICK MIR\nSTANDORT.", T - 90.2, size=70, tail=(1, 1))
        k = ease_out(seg(T, 90.4, 90.7))
        if k > 0:
            d = ImageDraw.Draw(img)
            cx, cy, r = W / 2 + 260, 400, 46 * k
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(230, 50, 50), outline=OUT, width=5)
            d.polygon([(cx - r * 0.8, cy + r * 0.5), (cx + r * 0.8, cy + r * 0.5), (cx, cy + r * 2)], fill=(230, 50, 50),
                      outline=OUT)
            d.ellipse([cx - r * 0.4, cy - r * 0.4, cx + r * 0.4, cy + r * 0.4], fill=WHITE)
    return img


def sc_end(T):
    img = sc_hall(T, end=True)
    flash(img, 0.55, (0, 0, 0))
    D.cta_end(img, T, 91.4, 92.9)
    if T > TOTAL - 0.4:
        flash(img, seg(T, TOTAL - 0.4, TOTAL), (0, 0, 0))
    return img


SHOTS = [
    (0.0, "roulette", sc_roulette),
    (9.05, "card", sc_card),
    (10.75, "teaser", sc_teaser),
    (14.3, "bedroom", sc_bedroom),
    (22.8, "kitchen", sc_kitchen),
    (31.4, "bus", sc_bus),
    (45.3, "like", sc_like),
    (49.0, "yard", sc_yard),
    (69.2, "class", sc_class),
    (80.4, "hall", sc_hall),
    (91.2, "end", sc_end),
]
CUTS = [17.0, 20.6, 26.3, 27.6, 35.0, 37.6, 40.3, 53.0, 55.0, 58.2, 60.0, 63.0, 67.4, 73.4, 75.5, 76.6, 82.2,
        83.75, 85.7, 87.8]


def shot_at(T):
    cur = SHOTS[0]
    for s in SHOTS:
        if T >= s[0]:
            cur = s
    return cur


RED_WORDS = {"bodyguard", "nein.", "fast.", "nurmagomedov.", "passiert.", "klingelt.", "sonnenbrille.", "bruder.",
             "nutellabrot.", "zurück", "sich.", "bus.", "platz.", "auf.", "nicht,", "hoch.", "ab.", "like",
             "handy.", "kleiner.", "takedown.", "schulhof.", "oben.", "filmt.", "mathe.", "überraschungstest.",
             "nichts.", "morgen.", "flur?", "bodyguard.", "abendessen.", "standort.", "speicher", "braucht."}
FIX = {"Glücksrat": "Glücksrad", "Habib": "Khabib", "Normagomedov.": "Nurmagomedov."}


def load_words():
    import json
    raw = json.load(open(os.path.join(C.WORK, "words.json")))
    merged = []
    for w in raw:
        w = dict(w)
        if merged and w["w"].startswith("-"):
            merged[-1]["w"] += w["w"].lstrip("-").lower()
            merged[-1]["e"] = w["e"]
            continue
        if merged and w["w"] == "down." and merged[-1]["w"] == "Take":
            merged[-1]["w"] = "Takedown."
            merged[-1]["e"] = w["e"]
            continue
        merged.append(w)
    out = []
    for w in merged:
        s = FIX.get(w["w"], w["w"])
        if s == "Nutellabrot.":
            s = "Nutellabrot."
        if 86.0 < w["s"] < 86.5 and s == "ist":
            s = "isst"
        if 86.4 < w["s"] < 86.8 and s == "ein":
            s = "dein"
        out.append({"w": s, "t0": w["s"], "t1": w["e"], "red": s.lower() in RED_WORDS})
    return out


def caption_y(name, T):
    if name == "roulette":
        return 1060
    if name == "card":
        return 1130
    if name == "teaser":
        return 1080
    return 1000


# ------------------------------------------------------------------ Kamera
def build_cam():
    cam = fx.Cam(W, H)
    cam.punch(0.03, 0.08, 0.5)
    prev = None
    for i in range(int(T_KH * FPS) + 2):
        T = i / FPS
        cell = math.floor(wheel_pos(T) + 0.5)
        if prev is not None and cell != prev and T > 0.5:
            cam.punch(T, 0.02, 0.1)
        prev = cell
    for t, s in ((T_OPA, 0.6), (5.9, 0.9), (T_COU, 0.6), (7.9, 0.6), (T_KH, 1.1), (9.12, 1.0), (9.35, 0.8),
                 (10.0, 0.5), (10.8, 0.6), (11.7, 0.8), (12.55, 1.2), (16.0, 0.7), (17.0, 0.9), (19.5, 0.6),
                 (21.55, 0.8), (21.95, 0.6), (23.9, 0.7), (26.3, 1.0), (30.15, 0.5), (34.4, 0.4), (35.4, 0.7),
                 (38.9, 0.7), (40.4, 1.2), (41.7, 0.5), (44.4, 0.9), (47.8, 0.6), (49.3, 0.5), (50.8, 0.5),
                 (53.9, 0.8), (55.1, 0.7), (57.2, 1.8), (58.3, 0.6), (60.3, 0.5), (61.3, 0.5), (63.95, 0.8),
                 (66.45, 0.8), (67.5, 0.6), (69.4, 0.8), (71.75, 0.9), (73.45, 1.0), (75.5, 0.6), (77.95, 0.8),
                 (79.7, 0.7), (82.25, 0.7), (83.8, 0.8), (86.25, 0.9), (88.85, 0.6), (90.2, 0.8)):
        cam.hit(t, s)
    for t in (T_KH, 12.55, 26.3, 40.4, 57.2, 73.45):
        cam.pulse(t, a=0.35, dur=0.5)
    cam.shake(16.0, 8, 1.0)
    cam.shake(40.4, 10, 0.5)
    cam.shake(57.2, 20, 0.6)
    cam.shake(73.45, 10, 0.4)
    for t0, name, fn in SHOTS[1:]:
        if name not in ("end", "like"):
            cam.whip(t0, 70)
    for t in CUTS:
        cam.whip(t, 50)
    return cam


def render_frame(args):
    try:
        _render_frame(args)
    except Exception:
        import traceback
        print("FEHLER bei", args[0] / FPS, traceback.format_exc()[-1500:], flush=True)


def _render_frame(args):
    i, dst = args
    if os.path.exists(dst):
        return
    T = i / FPS
    t0, name, fn = shot_at(T)
    img = fn(T)
    if img.mode != "RGBA":
        img = img.convert("RGBA")
    img = CAM.apply(img, T)
    if name != "card":
        C.captions(img, GROUPS, T, y=caption_y(name, T), size=62)
    KC.parody(img)
    if name in ("roulette", "card"):
        KC.grade(img, i).save(dst, compress_level=1)
    else:
        img.convert("RGB").save(dst, compress_level=1)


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
