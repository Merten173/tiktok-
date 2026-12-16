"""Komponiert alle Frames: 3D-Platte + 2D-Figuren + Effekte + Texte (2,5D-Look).

  python compose.py <work> <outframes> [--range a b] [--jobs N]

<work> enthält plates/ (aus plates.py), words.json (Wort-Zeitstempel der Stimme)
und fonts/ (Anton.ttf, Mont800.ttf).
"""
import json
import math
import os
import random
import sys
from multiprocessing import Pool

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import puppet as P  # noqa: E402

FPS = 30
W, H = 720, 1280
RED = (232, 30, 36)
YEL = (255, 200, 40)
WHITE = (255, 255, 255)
GOLD = (255, 196, 46)
WORK = ""
TOTAL = 123.4


# ------------------------------------------------------------------ Helfer
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def seg(T, a, b):
    return clamp((T - a) / (b - a)) if b > a else float(T >= a)


def ease(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def ease_out(x, p=3):
    x = clamp(x)
    return 1 - (1 - x) ** p


def lerp(a, b, t):
    if isinstance(a, (tuple, list)):
        return tuple(lerp(x, y, t) for x, y in zip(a, b))
    return a + (b - a) * t


_fonts = {}


def font(name, size):
    key = (name, int(size))
    if key not in _fonts:
        _fonts[key] = ImageFont.truetype(os.path.join(WORK, "fonts", {"anton": "Anton.ttf", "mont": "Mont800.ttf"}[name]),
                                         int(size))
    return _fonts[key]


def text_w(d, s, f, spacing=0):
    return d.textlength(s, font=f) + spacing * max(0, len(s) - 1)


def draw_spaced(d, xy, s, f, fill, spacing=0, stroke=0, stroke_fill=(0, 0, 0)):
    x, y = xy
    for ch in s:
        d.text((x, y), ch, font=f, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill)
        x += d.textlength(ch, font=f) + spacing


# ------------------------------------------------------------------ Platten
_plates = {}


class Plate:
    def __init__(self, name):
        d = os.path.join(WORK, "plates")
        self.img = Image.open(os.path.join(d, name + ".png")).convert("RGB")
        self.anc = json.load(open(os.path.join(d, name + ".json")))
        self.layers = {}
        for f in os.listdir(d):
            if f.startswith(name + "_") and f.endswith(".png"):
                self.layers[f[len(name) + 1:-4]] = Image.open(os.path.join(d, f)).convert("RGBA")


def plate(name):
    if name not in _plates:
        _plates[name] = Plate(name)
    return _plates[name]


class Frame:
    """Kamera-Ausschnitt einer Platte (2D-Zoom/Schwenk) + Zeichenfläche."""

    def __init__(self, name, zoom=1.0, center=None, shake=(0, 0), img=None):
        self.p = plate(name)
        pw, ph = self.p.img.size
        w, h = pw / zoom, ph / zoom
        cx, cy = center if center else (pw / 2, ph / 2)
        cx += shake[0]
        cy += shake[1]
        self.x0 = clamp(cx - w / 2, 0, pw - w)
        self.y0 = clamp(cy - h / 2, 0, ph - h)
        self.s = W / w
        src = img if img is not None else self.p.img
        self.img = src.transform((W, H), Image.AFFINE, (1 / self.s, 0, self.x0, 0, 1 / self.s, self.y0),
                                 resample=Image.BICUBIC).convert("RGBA")
        self.chars = []

    def pt(self, px, py):
        return ((px - self.x0) * self.s, (py - self.y0) * self.s)

    def anchor(self, name, dx=0.0, dz=0.0):
        x, y, ppm = self.p.anc[name]
        return (*self.pt(x + dx * ppm, y - dz * ppm), ppm * self.s)

    def mix_anchor(self, a, b, k, dx=0.0):
        A, B = self.anchor(a, dx), self.anchor(b, dx)
        return lerp(A, B, k)

    def layer(self, lname, rot=0.0, pivot=None):
        im = self.p.layers[lname]
        if rot and pivot:
            px, py = self.p.anc[pivot][:2]
            im = im.rotate(rot, resample=Image.BICUBIC, center=(px, py))
        lay = im.transform((W, H), Image.AFFINE, (1 / self.s, 0, self.x0, 0, 1 / self.s, self.y0),
                           resample=Image.BICUBIC)
        self.img.alpha_composite(lay)

    def add(self, sp, pose, where, rot=0.0, alpha=1.0, shadow=True, tint=None, z=None, scale=1.0):
        """Figur vormerken (wird nach Tiefe sortiert gezeichnet)."""
        x, y, ppm = where if isinstance(where, tuple) else self.anchor(where)
        self.chars.append((z if z is not None else ppm, sp, pose, (x, y, ppm), rot, alpha, shadow, tint, scale))

    def flush(self, tint=None):
        hands = {}
        for z, sp, pose, (x, y, ppm), rot, alpha, shadow, t2, scale in sorted(self.chars, key=lambda c: c[0]):
            hands[sp["name"]] = put_char(self.img, sp, pose, x, y, ppm, rot, alpha, shadow, t2 or tint, scale)
        self.chars = []
        return hands


def put_char(img, sp, pose, x, y, ppm, rot=0.0, alpha=1.0, shadow=True, tint=None, scale=1.0):
    h = sp["height"] * ppm * scale
    if h < 4:
        return {}
    im, (fx, fy), hands = P.draw(sp, pose, h, tint)
    if alpha < 1:
        a = im.split()[3].point(lambda v: int(v * alpha))
        im.putalpha(a)
    if shadow:
        lying = abs(math.sin(math.radians(rot)))
        sw = h * (0.27 + 0.4 * lying)
        sh = h * 0.045
        pad = int(sh * 3)
        sm = Image.new("RGBA", (int(2 * sw + 2 * pad), int(2 * sh + 2 * pad)), (0, 0, 0, 0))
        ImageDraw.Draw(sm).ellipse([pad, pad, pad + 2 * sw, pad + 2 * sh], fill=(0, 0, 0, int(120 * alpha)))
        sm = sm.filter(ImageFilter.GaussianBlur(max(1, sh * 0.6)))
        cx = x - (h * 0.45 * lying * (1 if rot > 0 else -1))
        img.alpha_composite(sm, (int(cx - sw - pad), int(y - sh - pad)))
    if rot:
        Rr = int(max(im.size) * 1.1)
        can = Image.new("RGBA", (2 * Rr, 2 * Rr), (0, 0, 0, 0))
        can.paste(im, (int(Rr - fx), int(Rr - fy)))
        can = can.rotate(rot, resample=Image.BICUBIC, center=(Rr, Rr))
        lift = abs(math.sin(math.radians(rot))) * 0.12 * h
        img.alpha_composite(can, (int(x - Rr), int(y - Rr - lift)))
        out = {}
        a = math.radians(rot)
        for k, (hx, hy) in hands.items():
            dx, dy = hx - fx, hy - fy
            out[k] = (x + dx * math.cos(a) + dy * math.sin(a), y - lift - dx * math.sin(a) + dy * math.cos(a))
        return out
    img.alpha_composite(im, (int(round(x - fx)), int(round(y - fy))))
    return {k: (x + hx - fx, y + hy - fy) for k, (hx, hy) in hands.items()}


# ------------------------------------------------------------------ Effekte
def flash(img, amount, color=(255, 255, 255)):
    if amount > 0:
        img.alpha_composite(Image.new("RGBA", img.size, color + (int(255 * clamp(amount)),)))


def glow_spot(img, x, y, r, color, alpha):
    if alpha <= 0:
        return
    pad = int(r)
    g = Image.new("RGBA", (2 * pad, 2 * pad), (0, 0, 0, 0))
    ImageDraw.Draw(g).ellipse([pad * 0.5, pad * 0.5, pad * 1.5, pad * 1.5], fill=color + (int(255 * clamp(alpha)),))
    g = g.filter(ImageFilter.GaussianBlur(r * 0.25))
    add_light(img, g, (int(x - pad), int(y - pad)))


def add_light(img, layer, pos):
    """Additives Licht (für Glühen/Blitze)."""
    base = np.asarray(img).astype(np.int16)
    x, y = pos
    L = np.asarray(layer).astype(np.int16)
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(img.width, x + layer.width), min(img.height, y + layer.height)
    if x1 <= x0 or y1 <= y0:
        return
    sub = L[y0 - y:y1 - y, x0 - x:x1 - x]
    a = sub[..., 3:4] / 255.0
    base[y0:y1, x0:x1, :3] = np.clip(base[y0:y1, x0:x1, :3] + sub[..., :3] * a, 0, 255)
    img.paste(Image.fromarray(base.astype(np.uint8)), (0, 0))


def beams(img, T, strength=1.0):
    """Rote Rundumleuchte: rotierende Lichtkegel von oben."""
    lay = Image.new("RGBA", (W // 2, H // 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    cx, cy = W / 4, 30
    for k in range(2):
        a = T * 3.2 + k * math.pi
        for spread, al in ((0.22, 70), (0.1, 90)):
            pts = [(cx, cy)]
            for s in (-spread, spread):
                pts.append((cx + math.cos(a + s) * 900, cy + abs(math.sin(a + s)) * 700 + 40))
            d.polygon(pts, fill=(255, 20, 20, int(al * strength * (0.5 + 0.5 * abs(math.sin(a))))))
    lay = lay.filter(ImageFilter.GaussianBlur(14)).resize((W, H), Image.BILINEAR)
    add_light(img, lay, (0, 0))
    glow_spot(img, W / 2, 62, 60, (255, 40, 30), 0.9)
    d2 = ImageDraw.Draw(img)
    d2.ellipse([W / 2 - 13, 50, W / 2 + 13, 74], fill=(255, 70, 60), outline=(60, 0, 0), width=2)
    d2.rectangle([W / 2 - 18, 70, W / 2 + 18, 80], fill=(30, 30, 34))


def lightning(img, seed, strength):
    r = random.Random(seed)
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for _ in range(r.randint(1, 2)):
        x = r.uniform(80, W - 80)
        y = 0
        pts = [(x, y)]
        while y < r.uniform(500, 900):
            x += r.uniform(-45, 45)
            y += r.uniform(25, 60)
            pts.append((x, y))
            if r.random() < 0.18:
                bx, by = x, y
                br = [(bx, by)]
                for _ in range(r.randint(3, 6)):
                    bx += r.uniform(-50, 50)
                    by += r.uniform(20, 45)
                    br.append((bx, by))
                d.line(br, fill=(255, 200, 210, int(200 * strength)), width=2)
        d.line(pts, fill=(255, 230, 235, int(255 * strength)), width=4)
    glow = layer.filter(ImageFilter.GaussianBlur(10))
    tint = Image.new("RGBA", img.size, (255, 40, 40, 0))
    tint.putalpha(glow.split()[3])
    img.alpha_composite(tint)
    img.alpha_composite(glow)
    img.alpha_composite(layer)


def glitch(img, amount):
    if amount <= 0:
        return img
    r, g, b, a = img.split()
    from PIL import ImageChops
    o = int(12 * amount)
    r = ImageChops.offset(r, -o, 0)
    b = ImageChops.offset(b, o, 0)
    return Image.merge("RGBA", (r, g, b, a))


def confetti(img, T, t0, gold=False, n=70):
    if T < t0:
        return
    age = T - t0
    d = ImageDraw.Draw(img)
    r = random.Random(int(t0 * 100))
    cols = [(255, 205, 40), (255, 235, 140), (230, 170, 20), (255, 255, 255)] if gold else \
        [(230, 30, 40), (255, 255, 255), (40, 90, 220), (255, 200, 40)]
    for i in range(n):
        x0 = r.uniform(-40, W + 40)
        v = r.uniform(180, 380)
        y = -30 + v * age - r.uniform(0, 400)
        if y < -20 or y > H + 20:
            continue
        x = x0 + math.sin(age * r.uniform(2, 5) + i) * 30
        a = age * r.uniform(4, 9) + i
        s = r.uniform(6, 11)
        c = cols[i % len(cols)]
        dx, dy = math.cos(a) * s, abs(math.sin(a)) * s * 0.5 + 1.5
        d.polygon([(x - dx, y - dy), (x + dx, y - dy), (x + dx, y + dy), (x - dx, y + dy)], fill=c)


def camera_flashes(img, T, y0=200, y1=700, rate=14, seed=0):
    fr = int(T * FPS)
    for k in range(3):
        r = random.Random((fr - k) * 977 + seed)
        for _ in range(rate // 3):
            x, y = r.uniform(0, W), r.uniform(y0, y1)
            a = (1 - k / 3) * r.uniform(0.4, 1.0)
            if r.random() < 0.5:
                glow_spot(img, x, y, r.uniform(10, 22), (255, 255, 250), a)


def iris(base, top, cx, cy, r):
    """Kreisblende: top innerhalb des Kreises über base."""
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
    out = base.copy()
    out.paste(top, (0, 0), m)
    ImageDraw.Draw(out).ellipse([cx - r, cy - r, cx + r, cy + r], outline=(230, 40, 40), width=5)
    return out


def magnifier(img, content, cx, cy, r, label=None, line_to=None):
    m = Image.new("L", content.size, 0)
    ImageDraw.Draw(m).ellipse([0, 0, content.width - 1, content.height - 1], fill=255)
    content = content.resize((2 * r, 2 * r), Image.LANCZOS)
    m = m.resize((2 * r, 2 * r), Image.LANCZOS)
    d = ImageDraw.Draw(img)
    if line_to:
        d.line([line_to, (cx, cy)], fill=(255, 255, 255), width=4)
        d.ellipse([line_to[0] - 8, line_to[1] - 8, line_to[0] + 8, line_to[1] + 8], outline=(255, 255, 255), width=4)
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse([cx - r + 6, cy - r + 10, cx + r + 6, cy + r + 10], fill=(0, 0, 0, 140))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)))
    img.paste(content, (int(cx - r), int(cy - r)), m)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(255, 255, 255), width=7)
    if label:
        f = font("mont", 22)
        tw = text_w(d, label, f, 2)
        d.rounded_rectangle([cx - tw / 2 - 14, cy + r - 6, cx + tw / 2 + 14, cy + r + 30], radius=8, fill=(200, 25, 30))
        draw_spaced(d, (cx - tw / 2, cy + r - 2), label, f, WHITE, 2)


def belt_sprite(w):
    k = w / 40.0
    im = Image.new("RGBA", (int(48 * k), int(22 * k)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = (24 * k, 11 * k)
    d.rounded_rectangle([1 * k, 6 * k, 47 * k, 16 * k], radius=4 * k, fill=(30, 30, 32), outline=P.OUT, width=max(1, int(1.2 * k)))
    d.ellipse([c[0] - 10 * k, c[1] - 9 * k, c[0] + 10 * k, c[1] + 9 * k], fill=P.GOLD, outline=P.OUT, width=max(1, int(1.2 * k)))
    d.ellipse([c[0] - 5 * k, c[1] - 4 * k, c[0] + 5 * k, c[1] + 4 * k], fill=(200, 40, 40))
    for sx in (-1, 1):
        d.ellipse([c[0] + sx * 15 * k - 3 * k, c[1] - 3 * k, c[0] + sx * 15 * k + 3 * k, c[1] + 3 * k], fill=P.GOLD)
    return im


def fly_belt(img, a, b, k, w=90, spin=0.0, arc=120):
    if k <= 0:
        return
    x = lerp(a[0], b[0], k)
    y = lerp(a[1], b[1], k) - math.sin(k * math.pi) * arc
    s = belt_sprite(w).rotate(spin * k * 360, expand=True, resample=Image.BICUBIC)
    img.alpha_composite(s, (int(x - s.width / 2), int(y - s.height / 2)))


# ------------------------------------------------------------------ UI-Elemente
def pill(img, cx, cy, s, size, fill=(24, 14, 10), outline=(214, 120, 50), fg=WHITE, spacing=1.5, dot=False):
    d = ImageDraw.Draw(img)
    f = font("mont", size)
    tw = text_w(d, s, f, spacing)
    pad_x, pad_y = size * 0.9, size * 0.42
    w = tw + 2 * pad_x + (size * 0.8 if dot else 0)
    h = size + 2 * pad_y
    box = [cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2]
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([b + 3 for b in box], radius=h / 2.6, fill=(0, 0, 0, 120))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(4)))
    d.rounded_rectangle(box, radius=h / 2.6, fill=fill + (235,), outline=outline, width=2)
    x = box[0] + pad_x
    if dot:
        r = size * 0.16
        d.ellipse([x - r, cy - r, x + r, cy + r], fill=(235, 130, 40))
        x += size * 0.8
    draw_spaced(d, (x, cy - size * 0.62), s, f, fg, spacing)


def header(img, sub, chip=None):
    pill(img, W / 2, 178, "BOXER ROULETTE · JOSHUA", 21)
    if sub:
        pill(img, W / 2, 218, sub, 19, dot=True)
    if chip:
        pill(img, W / 2, 258, chip, 15, fill=(10, 10, 10), outline=(200, 110, 45))


def title(img, alpha=1.0):
    if alpha <= 0:
        return
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    f = font("mont", 56)
    a, b = "Boxer ", "ROULETTE"
    wa, wb = d.textlength(a, font=f), d.textlength(b, font=f)
    x = W / 2 - (wa + wb) / 2
    for s, col, xx in ((a, WHITE, x), (b, RED, x + wa)):
        d.text((xx, 96), s, font=f, fill=col, stroke_width=3, stroke_fill=(20, 0, 0))
    if alpha < 1:
        lay.putalpha(lay.split()[3].point(lambda v: int(v * alpha)))
    img.alpha_composite(lay)


def stamp(img, s, cx, cy, age, size=40, angle=6, col=RED, dur=None):
    if age < 0 or (dur and age > dur):
        return
    k = min(1.0, age / 0.1)
    scale = 1.6 - 0.6 * k
    f = font("mont", int(size))
    tmp = Image.new("RGBA", (W, 240), (0, 0, 0, 0))
    d = ImageDraw.Draw(tmp)
    tw = text_w(d, s, f, 2)
    bw, bh = tw + 50, size + 34
    x0, y0 = (W - bw) / 2, (240 - bh) / 2
    d.rounded_rectangle([x0, y0, x0 + bw, y0 + bh], radius=8, fill=(20, 0, 0, 200) if col == RED else (20, 14, 0, 210),
                        outline=col, width=5)
    draw_spaced(d, (x0 + 25, y0 + 9), s, f, col, 2)
    tmp = tmp.rotate(angle, resample=Image.BICUBIC, expand=False)
    tmp = tmp.resize((int(W * scale), int(240 * scale)), Image.BICUBIC)
    if k < 1:
        tmp.putalpha(tmp.split()[3].point(lambda v: int(v * k)))
    img.alpha_composite(tmp, (int(cx - tmp.width / 2), int(cy - tmp.height / 2)))


def name_plate(img, first, last, age, y=330, dur=1.8, size=62):
    if age < 0 or age > dur:
        return
    k = ease_out(age / 0.18)
    out = clamp((dur - age) / 0.2)
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    f = font("anton", size)
    s1, s2 = first + " ", last
    w1, w2 = d.textlength(s1, font=f), d.textlength(s2, font=f)
    while w1 + w2 > W - 60:
        size -= 4
        f = font("anton", size)
        w1, w2 = d.textlength(s1, font=f), d.textlength(s2, font=f)
    x = W / 2 - (w1 + w2) / 2 + (1 - k) * 120
    d.text((x, y), s1, font=f, fill=WHITE, stroke_width=5, stroke_fill=(10, 10, 10))
    d.text((x + w1, y), s2, font=f, fill=RED, stroke_width=5, stroke_fill=(10, 10, 10))
    lay.putalpha(lay.split()[3].point(lambda v: int(v * min(k, out))))
    img.alpha_composite(lay)


def round_chip(img, s, age, y=440, dur=1.6, col=YEL):
    if age < 0 or age > dur:
        return
    k = ease_out(age / 0.15)
    sc = 1.3 - 0.3 * k
    f = font("anton", int(46 * sc))
    d = ImageDraw.Draw(img)
    tw = d.textlength(s, font=f)
    bx = [W / 2 - tw / 2 - 26, y - 6, W / 2 + tw / 2 + 26, y + 46 * sc + 18]
    d.rounded_rectangle(bx, radius=10, fill=(12, 12, 12), outline=col, width=4)
    d.text((W / 2 - tw / 2, y), s, font=f, fill=col)


def counter(img, label, value, age, y0=330, col=RED):
    if age < 0:
        return
    d = ImageDraw.Draw(img)
    f = font("anton", 58)
    fl = font("mont", 17)
    s = f"{value}"
    bw = 260
    x0 = W / 2 - bw / 2
    d.rounded_rectangle([x0, y0, x0 + bw, y0 + 86], radius=12, fill=(14, 14, 14, 240))
    d.ellipse([x0 + 18, y0 + 18, x0 + 62, y0 + 66], fill=col)
    d.rectangle([x0 + 26, y0 + 60, x0 + 54, y0 + 74], fill=(240, 240, 240))
    tw = d.textlength(s, font=f)
    d.text((x0 + bw - 24 - tw, y0 + 6), s, font=f, fill=WHITE)
    lw = text_w(d, label, fl, 2)
    lx = W / 2 - (lw + 24) / 2
    d.rounded_rectangle([lx, y0 + 94, lx + lw + 24, y0 + 124], radius=5, fill=(14, 14, 14, 230))
    draw_spaced(d, (lx + 12, y0 + 98), label, fl, WHITE, 2)


def fact_box(img, head, body, age, cy=770):
    if age < 0:
        return
    k = min(1.0, age / 0.18)
    sc = 0.6 + 0.4 * (1 - (1 - k) ** 3) + 0.06 * math.sin(min(1, age / 0.3) * math.pi)
    layer = Image.new("RGBA", (W, 330), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    fb = font("anton", 44)
    lines = body.split("\n")
    bw = max(text_w(d, ln, fb) for ln in lines) + 70
    bh = 58 * len(lines) + 46
    x0, y0 = (W - bw) / 2, 70
    stripe = Image.new("RGBA", (int(bw + 24), int(bh + 24)), (255, 200, 30, 255))
    sd = ImageDraw.Draw(stripe)
    for s in range(-int(bh), int(bw + bh), 28):
        sd.polygon([(s, 0), (s + 14, 0), (s + 14 - bh - 24, bh + 24), (s - bh - 24, bh + 24)], fill=(15, 15, 15, 255))
    m = Image.new("L", stripe.size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, stripe.width - 1, stripe.height - 1], radius=10, fill=255)
    layer.paste(stripe, (int(x0 - 12), int(y0 - 12)), m)
    d.rounded_rectangle([x0, y0, x0 + bw, y0 + bh], radius=6, fill=(12, 12, 12, 255))
    y = y0 + 22
    for ln in lines:
        lw = text_w(d, ln, fb)
        x = W / 2 - lw / 2
        for word in ln.split(" "):
            col = YEL if any(c.isdigit() for c in word) else WHITE
            d.text((x, y), word, font=fb, fill=col)
            x += d.textlength(word + " ", font=fb)
        y += 58
    fh = font("mont", 17)
    hw = text_w(d, head, fh, 2) + 30
    d.rounded_rectangle([W / 2 - hw / 2, y0 - 44, W / 2 + hw / 2, y0 - 12], radius=6, fill=(12, 12, 12, 255),
                        outline=(255, 200, 30), width=2)
    draw_spaced(d, (W / 2 - hw / 2 + 15, y0 - 39), head, fh, YEL, 2)
    layer = layer.resize((int(W * sc), int(330 * sc)), Image.BICUBIC)
    img.alpha_composite(layer, (int(W / 2 - layer.width / 2), int(cy - layer.height / 2)))


def scoreboard(img, a, b, age, y=330):
    if age < 0:
        return
    k = ease_out(age / 0.2)
    d = ImageDraw.Draw(img)
    f = font("anton", int(70 * (0.7 + 0.3 * k)))
    w = 300
    x0 = W / 2 - w / 2
    d.rounded_rectangle([x0 - 4, y - 4, x0 + w + 4, y + 104], radius=14, fill=(10, 10, 10))
    d.rounded_rectangle([x0, y, x0 + w / 2, y + 100], radius=12, fill=(200, 25, 30))
    d.rounded_rectangle([x0 + w / 2, y, x0 + w, y + 100], radius=12, fill=(30, 70, 200))
    for s, cx in ((str(a), x0 + w / 4), (str(b), x0 + 3 * w / 4)):
        tw = d.textlength(s, font=f)
        d.text((cx - tw / 2, y + 50 - f.size * 0.62), s, font=f, fill=WHITE)
    d.text((W / 2 - 8, y + 18), ":", font=font("anton", 50), fill=WHITE)


def newspaper(img, cx, cy, ang, masthead, headline, age, scale=1.0):
    if age < 0:
        return
    k = ease_out(age / 0.18)
    s = (1.6 - 0.6 * k) * scale
    pw, ph = 470, 330
    pg = Image.new("RGBA", (pw, ph), (236, 232, 220, 255))
    d = ImageDraw.Draw(pg)
    d.rectangle([0, 0, pw - 1, ph - 1], outline=(60, 60, 60), width=3)
    fm = font("mont", 30)
    tw = d.textlength(masthead, font=fm)
    d.text(((pw - tw) / 2, 14), masthead, font=fm, fill=(20, 20, 20))
    d.line([(20, 58), (pw - 20, 58)], fill=(20, 20, 20), width=3)
    fh = font("anton", 64)
    while d.textlength(headline, font=fh) > pw - 40:
        fh = font("anton", fh.size - 4)
    tw = d.textlength(headline, font=fh)
    d.text(((pw - tw) / 2, 70), headline, font=fh, fill=(190, 20, 25))
    for i in range(6):
        y = 170 + i * 24
        d.line([(24, y), (pw / 2 - 14, y)], fill=(120, 120, 120), width=6)
    d.rectangle([pw / 2 + 6, 165, pw - 24, ph - 24], fill=(90, 90, 95))
    pg = pg.resize((int(pw * s), int(ph * s)), Image.BICUBIC).rotate(ang, expand=True, resample=Image.BICUBIC)
    sh = Image.new("RGBA", pg.size, (0, 0, 0, 0))
    sh.paste((0, 0, 0, 130), mask=pg.split()[3])
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)), (int(cx - pg.width / 2 + 10), int(cy - pg.height / 2 + 16)))
    img.alpha_composite(pg, (int(cx - pg.width / 2), int(cy - pg.height / 2)))


def england_flag(img, cx, cy, w):
    h = w * 0.6
    d = ImageDraw.Draw(img)
    box = [cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2]
    for sx in (-1, 1):
        d.line([(cx + sx * w * 0.35, cy - h / 2), (cx + sx * w * 0.2, cy - h / 2 - 60)], fill=(40, 40, 44), width=4)
    d.rectangle(box, fill=(245, 245, 245), outline=P.OUT, width=4)
    t = h * 0.2
    d.rectangle([cx - t / 2, box[1] + 2, cx + t / 2, box[3] - 2], fill=(205, 20, 40))
    d.rectangle([box[0] + 2, cy - t / 2, box[2] - 2, cy + t / 2], fill=(205, 20, 40))


# ------------------------------------------------------------------ Untertitel
RED_WORDS = {"ausgebrochen.", "leben.", "maurer", "boxclub.", "naturtalent.", "zelle.", "fußfessel.", "polizei",
             "gras", "sperrt", "chance.", "gold", "goldmedaille.", "knockout", "weltmeister.", "klitschko", "boden.",
             "gewonnen.", "ruiz", "gürtel.", "zurück.", "usyk.", "ring.", "dubois", "liegen.", "ab.", "fury", "sieg",
             "unten.", "aufgestanden.", "nächstes?", "zelle", "wembley."}
FIX = {"Usig.": "Usyk.", "fliegen.": "liegen.", "Vladimir": "Wladimir", "Gegner?": "Gegner:", "nächstes?": "Nächstes?",
       "Finale": "Finale.", "Gold": "Gold.", "dich": "dich", "AJ": "AJ."}


def load_words():
    raw = json.load(open(os.path.join(WORK, "words.json")))
    out = []
    i = 0
    while i < len(raw):
        w = dict(raw[i])
        nxt = raw[i + 1] if i + 1 < len(raw) else None
        if nxt and (nxt["w"].startswith(",") or nxt["w"].startswith(".")):
            w["w"] = w["w"] + nxt["w"]
            w["e"] = nxt["e"]
            i += 1
        elif nxt and w["w"] == "2" and nxt["w"] == "Mal":
            w["w"] = "Zweimal"
            w["e"] = nxt["e"]
            i += 1
        elif nxt and w["w"] == "Saudi" and nxt["w"].startswith("Arabien"):
            w["w"] = "Saudi-" + nxt["w"]
            w["e"] = nxt["e"]
            i += 1
        w["w"] = FIX.get(w["w"], w["w"])
        out.append({"w": w["w"], "t0": w["s"], "t1": w["e"], "red": w["w"].lower() in RED_WORDS})
        i += 1
    # Erstes "Ab" ist nicht rot, "ab." am Ende schon
    for w in out:
        if w["w"] == "Ab":
            w["red"] = False
    return out


def caption_groups(words):
    groups, cur = [], []
    for j, w in enumerate(words):
        gap = (w["t0"] - words[j - 1]["t1"]) if j else 0
        if cur and (len(cur) >= 3 or sum(len(x["w"]) + 1 for x in cur) + len(w["w"]) > 17 or gap > 0.28):
            groups.append(cur)
            cur = []
        cur.append(w)
        if w["w"][-1] in ".!?:,":
            groups.append(cur)
            cur = []
    if cur:
        groups.append(cur)
    return groups


def captions(img, groups, T, y=905, size=66, skip=()):
    active = None
    for g in groups:
        if g[0]["t0"] <= T < g[-1]["t1"] + 0.25:
            active = g
    if not active or any(w["t0"] in skip for w in active):
        return
    shown = [w for w in active if w["t0"] <= T]
    if not shown:
        return
    d = ImageDraw.Draw(img)
    full = [w["w"].upper() for w in active]
    while size > 30:
        f = font("anton", size)
        sp = d.textlength(" ", font=f)
        if sum(d.textlength(p, font=f) for p in full) + sp * (len(full) - 1) <= W - 70:
            break
        size -= 2
    f = font("anton", size)
    sp = d.textlength(" ", font=f)
    parts = [(w["w"].upper(), w) for w in shown]
    total = sum(d.textlength(p, font=f) for p, _ in parts) + sp * (len(parts) - 1)
    x = W / 2 - total / 2
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    for p, w in parts:
        age = T - w["t0"]
        sc = 1.0 + 0.1 * max(0.0, 1 - age / 0.12)
        col = RED if w["red"] else WHITE
        if sc > 1.001:
            fs = font("anton", int(size * sc))
            pw, pw0 = d.textlength(p, font=fs), d.textlength(p, font=f)
            ld.text((x - (pw - pw0) / 2, y - (size * sc - size) / 2), p, font=fs, fill=col,
                    stroke_width=6, stroke_fill=(10, 10, 10))
        else:
            ld.text((x, y), p, font=f, fill=col, stroke_width=6, stroke_fill=(10, 10, 10))
        x += d.textlength(p, font=f) + sp
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sh.paste((0, 0, 0, 150), mask=layer.split()[3])
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6)), (3, 5))
    img.alpha_composite(layer)


# ------------------------------------------------------------------ Posen
def guard(t, ph=0.0, amp=1.0):
    b = math.sin(t * 5.0 + ph) * 1.2 * amp
    return dict(la=(25, -152), ra=(25, -152), bob=b)


def punch_pose(base, side, k):
    """k: 0..1 Schlagkurve (Ausholen -> gestreckt)."""
    p = dict(base)
    key = "ra" if side == "R" else "la"
    a0, e0 = p[key]
    p[key] = (lerp(a0, 88, k), lerp(e0, 0, k))
    return p


def punch_k(T, hits, dur=0.22):
    best = 0.0
    for h in hits:
        x = (T - h) / dur
        if 0 <= x <= 1:
            best = max(best, math.sin(x * math.pi))
    return best


def blink(T, seed=0):
    return ((T + seed * 0.37) % 3.1) < 0.1


def fall_angle(T, t_fall, t_up=None, side=1, dur=0.3, max_a=88):
    """side=+1: fällt nach links (CCW), -1: nach rechts."""
    a = ease_out(seg(T, t_fall, t_fall + dur), 2) * max_a
    if t_up is not None:
        a *= 1 - ease(seg(T, t_up, t_up + 0.45))
    return side * a


def slide_in(T, t0, dist=2.5, dur=0.35):
    return (1 - ease_out(seg(T, t0, t0 + dur))) * dist


def shake_at(T, hits, amp=14):
    s = 0.0
    for h in hits:
        x = T - h
        if 0 <= x < 0.35:
            s += amp * math.exp(-x * 12) * math.sin(x * 90)
    return (s, s * 0.4)


# ------------------------------------------------------------------ Szenen
AJ = {o: P.aj(o) for o in ("prison", "hoodie", "gym", "street", "amateur", "podium", "pro")}
AJ_RED = P.aj("prison", eyes="red", mouth="grin", brows="angry")
AJ_TAG = P.aj("street", extras=("tag",))
AJ_PRISON_TAG = P.aj("prison", extras=("tag",))
COUSIN, COACH, COP, REF = P.cousin(), P.coach(), P.cop(), P.referee()
CAM, LEO, KLI, RUIZ, USYK, DUB, FURY = P.cammarelle(), P.leo(), P.klitschko(), P.ruiz(), P.usyk(), P.dubois(), P.fury()
CAM_TRACK = P.spec(**dict(CAM, top="tracksuit", top_col=(30, 70, 200), top_col2=(240, 240, 240), bottom="pants",
                          bottom_col=(30, 70, 200), headguard=None, gloves=None, boots=None, shoes=(240, 240, 240)))
BRONZE = P.spec(skin=P.SKIN["tan"], hair="short", hair_col=(25, 20, 16), top="tracksuit", top_col=(200, 40, 40),
                top_col2=(250, 210, 30), bottom="pants", bottom_col=(200, 40, 40), shoes=(240, 240, 240), height=1.9,
                build=1.1, beard="stubble", mouth="smile", name="bronze")
BOXERS = P.roulette_boxers()

CELLS = []
_order = [0, 3, 6, 1, 8, 2, 10, 4, 12, "AJ", 5, 7, 9, 11, 13]
for o in _order:
    CELLS.append(("JOSHUA", None) if o == "AJ" else BOXERS[o])
TARGET = _order.index("AJ")
PITCH = 315
N = len(CELLS)
SPIN_END = 4.3


def roulette_pos(T):
    """Position im Zellenband (in Zellen); hält auf JOSHUA nach einer Runde."""
    total = N + TARGET
    return ease_out(seg(T, 0.0, SPIN_END), 3.2) * total


_cell_small = {}


def cell_small():
    if not _cell_small:
        pl = plate("cell")
        s = PITCH / pl.img.width
        size = (PITCH, int(pl.img.height * s))
        _cell_small["bg"] = pl.img.resize(size, Image.LANCZOS).convert("RGBA")
        _cell_small["bars"] = pl.layers["bars"].resize(size, Image.LANCZOS)
        _cell_small["broken"] = pl.layers["broken"].resize(size, Image.LANCZOS)
        _cell_small["s"] = s
    return _cell_small


def roulette_strip(T, pos, y_top=330, darken=1.0):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    d = ImageDraw.Draw(img)
    for yy in range(0, H, 8):
        v = int(28 * (1 - abs(yy - 600) / 900))
        d.rectangle([0, yy, W, yy + 8], fill=(max(0, v), 0, 0))
    cs = cell_small()
    pl = plate("cell")
    ax, ay, ppm = pl.anc["in"]
    s = cs["s"]
    f = font("mont", 17)
    for k in range(-3, 4):
        idx = math.floor(pos) + k
        x = W / 2 + (idx - pos) * PITCH - PITCH / 2
        if x > W or x + PITCH < 0:
            continue
        name, sp = CELLS[idx % N]
        img.alpha_composite(cs["bg"], (int(x), y_top))
        if sp:
            pose = dict(la=(8, -10), ra=(8, -10), blink=blink(T, idx), gaze=(0, 0))
            put_char(img, sp, pose, x + ax * s, y_top + ay * s, ppm * s, shadow=True, tint=(1.0, 0.72, 0.72), scale=1.3)
            img.alpha_composite(cs["bars"], (int(x), y_top))
        else:
            img.alpha_composite(cs["broken"], (int(x), y_top))
        tw = text_w(d, name, f, 1.5)
        cx = x + PITCH / 2
        d.rounded_rectangle([cx - tw / 2 - 12, y_top - 40, cx + tw / 2 + 12, y_top - 8], radius=6,
                            fill=(14, 14, 16), outline=(90, 90, 95), width=2)
        draw_spaced(d, (cx - tw / 2, y_top - 36), name, f, WHITE, 1.5)
    return img


def sc_roulette(T, out):
    pos = roulette_pos(T)
    img = roulette_strip(T, pos)
    d = ImageDraw.Draw(img)
    # Zoom in die Zelle am Ende
    if T > 5.15:
        k = ease(seg(T, 5.15, 5.55))
        z = 1 + 1.4 * k
        cy = 610
        big = img.resize((int(W * z), int(H * z)), Image.BICUBIC)
        tx = W / 2 * z - W / 2
        ty = cy * z - lerp(cy, H / 2, k)
        img = big.crop((int(tx), int(ty), int(tx) + W, int(ty) + H))
        d = ImageDraw.Draw(img)
    beams(img, T)
    title(img, 1 - seg(T, 5.1, 5.3))
    if T < 5.1:
        d.rectangle([W / 2 - 3, 300, W / 2 + 3, 905], fill=(255, 200, 30))
        d.ellipse([W / 2 - 9, 290, W / 2 + 9, 308], fill=(255, 200, 30))
    # Stempel, wenn die leere Zelle in der Mitte ist
    near = round(pos)
    if near % N == TARGET and abs(pos - near) < 0.3:
        j = T
        while j > 0 and abs(roulette_pos(j - 1 / FPS) - near) < 0.3:
            j -= 1 / FPS
        stamp(img, "AUSGEBROCHEN", W / 2, 1000, T - j, size=38)
    return img


def sc_reveal(T, out):
    fr = Frame("cell", zoom=lerp(1.12, 1.22, ease(seg(T, 5.55, 8.95))), center=(540, 1010))
    pose = dict(la=(25, -152), ra=(25, -152), bob=math.sin(T * 4) * 0.8, blink=False)
    if T > 8.3:
        k = ease_out(seg(T, 8.3, 8.6))
        pose["ra"] = (lerp(25, 135, k), lerp(-152, 15, k))
        pose["mouth"] = "grin"
        pose["props"] = ("trowel_R",)
    fr.layer("broken")
    england_flag(fr.img, W / 2, 245, 130)
    fr.add(AJ_RED, pose, "out", tint=(1.0, 0.85, 0.85))
    fr.flush()
    img = fr.img
    beams(img, T)
    # Name
    d = ImageDraw.Draw(img)
    k = min(1.0, (T - 6.0) / 0.15)
    if k > 0:
        fs_ = 72
        a, b = "ANTHONY ", "JOSHUA"
        while True:
            f = font("mont", fs_)
            wa, wb = d.textlength(a, font=f), d.textlength(b, font=f)
            if wa + wb < W - 50:
                break
            fs_ -= 3
        x = W / 2 - (wa + wb) / 2
        y = 780 - 20 * (1 - k)
        lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ld = ImageDraw.Draw(lay)
        for s, col, xx in ((a, WHITE, x), (b, RED, x + wa)):
            ld.text((xx, y), s, font=f, fill=col, stroke_width=4, stroke_fill=(15, 0, 0))
        lay.putalpha(lay.split()[3].point(lambda v: int(v * k)))
        img.alpha_composite(lay)
    if T >= 6.95:
        fs = font("mont", 27)
        s1, s2 = "AUS ", "ENGLAND"
        w1, w2 = text_w(d, s1, fs, 6), text_w(d, s2, fs, 6)
        x = W / 2 - (w1 + w2) / 2
        draw_spaced(d, (x, 880), s1, fs, WHITE, 6, 2, (10, 0, 0))
        draw_spaced(d, (x + w1, 880), s2, fs, YEL, 6, 2, (10, 0, 0))
    if T < 5.75:
        img = glitch(img, 1 - seg(T, 5.55, 5.75))
    return img


def sc_watford(T, out):
    walk = seg(T, 13.2, 14.8)
    cx = 540 + 300 * ease(walk)
    fr = Frame("watford", zoom=1.12, center=(cx, 1060))
    dx_aj = 2.4 * ease(walk)
    cin = slide_in(T, 12.15, 2.0, 0.6)
    drag = T > 13.1
    aj_pose = dict(blink=blink(T), gaze=(0.6, 0) if T > 12.2 else (0, 0), walk=(T * 1.8) if drag else 0.0,
                   mouth="o" if 13.1 < T < 14.0 else "flat")
    co_pose = dict(blink=blink(T, 2), walk=(T * 1.8 + 0.5) if (T > 12.15 and (T < 12.8 or drag)) else 0.0,
                   gaze=(-0.7, 0))
    if T > 12.9:
        aj_pose["ra"] = (72, 0)
        co_pose["la"] = (78, 0)
        co_pose["ra"] = (40, 10)
    fr.add(AJ["hoodie"], aj_pose, fr.anchor("C", -0.15 + dx_aj))
    if T > 12.1:
        fr.add(COUSIN, co_pose, fr.anchor("R", 0.15 + cin + dx_aj))
    fr.flush(tint=(1.03, 0.95, 0.88))
    return fr.img


def sc_gym(T, out):
    fr = Frame("gym", zoom=lerp(1.05, 1.2, ease(seg(T, 14.8, 18.85))), center=(640, 960))
    hits = [16.75, 17.2, 17.62, 18.05, 18.45]
    ang = 0.0
    for h in hits:
        if T >= h:
            x = T - h
            ang += 9 * math.exp(-x * 2.2) * math.sin(x * 7)
    fr.layer("bag", rot=ang, pivot="bagpivot")
    if T < 16.6:
        aj_pose = dict(la=(18, -70), ra=(18, -70), mouth="o", brows="sad", gaze=(0.8, 0), blink=blink(T))
    else:
        aj_pose = punch_pose(guard(T), "R", punch_k(T, [h - 0.08 for h in hits], 0.2))
        aj_pose.update(mouth="teeth", brows="angry", gaze=(1, 0))
    co = dict(blink=blink(T, 3), gaze=(1, 0))
    if T > 17.5:
        co.update(mouth="o", brows="raised")
    fr.add(AJ["gym"], aj_pose, "aj")
    fr.add(COACH, co, "coach")
    fr.flush(tint=(1.0, 0.9, 0.8))
    return fr.img


def sc_cell(T, out, bw=False):
    t0 = 18.85
    fr = Frame("cell2009", zoom=lerp(1.0, 1.18, ease(seg(T, t0, 22.95))), center=(470, 1060))
    pose = dict(sit=True, head_dy=-1.5, gaze=(0, -1), brows="sad", mouth="frown", la=(10, -40), ra=(10, -40),
                blink=blink(T))
    fr.add(AJ["prison"], pose, "seat")
    fr.flush(tint=(0.9, 0.95, 1.0))
    return fr.img


def sc_gate(T, out):
    k = ease(seg(T, 23.0, 24.4))
    fr = Frame("gate", zoom=lerp(1.0, 1.1, k), center=(540, 1000))
    where = fr.mix_anchor("gate", "C", k)
    pose = dict(walk=T * 1.6 if T < 24.4 else 0.0, blink=blink(T), gaze=(0, 0), mouth="flat",
                tag_led=(int(T * 4) % 2 == 0))
    fr.add(AJ_TAG, pose, where)
    hands = fr.flush(tint=(0.95, 0.97, 1.0))
    img = fr.img
    if T > 24.6:
        a = ease_out(seg(T, 24.6, 24.85))
        x, y, ppm = where
        h = AJ_TAG["height"] * ppm
        big, (bfx, bfy), _ = P.draw(AJ_TAG, pose, h * 5)
        kk = h * 5 / P.TOP
        ank = (bfx + 6.0 * 1.12 * kk, bfy - 9 * kk)
        r = int(16 * kk)
        crop = big.crop((int(ank[0] - r), int(ank[1] - r), int(ank[0] + r), int(ank[1] + r)))
        bg = Image.new("RGBA", crop.size, (70, 70, 75, 255))
        bg.alpha_composite(crop)
        R = int(150 * a)
        if R > 10:
            lt = (x + 6.0 * 1.12 * h / P.TOP, y - 9 * h / P.TOP)
            magnifier(img, bg, 520, 560, R, "FUSSFESSEL" if a > 0.9 else None, line_to=lt)
    return img


def sc_night(T, out):
    push = ease(seg(T, 31.3, 32.6))
    fr0 = plate("night")
    ax, ay, _ = fr0.anc["aj"]
    cx = lerp(540, ax, push)
    cy = lerp(1050, ay - 560, push)
    fr = Frame("night", zoom=lerp(1.05, 1.55, push), center=(cx, cy))
    on = (int(T * 6) % 2 == 0)
    bx, by = fr.pt(*fr.p.anc["blue"][:2])
    glow_spot(fr.img, bx, by, 220 * fr.s, (40, 90, 255), 0.55 if on else 0.15)
    glow_spot(fr.img, bx + 60 * fr.s, by, 200 * fr.s, (40, 90, 255), 0.15 if on else 0.5)
    aj = dict(blink=blink(T), gaze=(0.8, 0))
    if T > 27.2:
        aj.update(mouth="o", brows="raised")
    if T > 31.3:
        aj.update(mouth="flat", brows="angry", gaze=(0, 0))
    cop = dict(gaze=(-0.8, 0), blink=blink(T, 5))
    if T > 27.3:
        k = ease_out(seg(T, 27.3, 27.6))
        cop["la"] = (lerp(6, 125, k), lerp(-8, 25, k))
        cop["props"] = ("weed_L",)
    fr.add(AJ["street"], aj, "aj")
    fr.add(COP, cop, "cop")
    fr.flush(tint=(0.78, 0.84, 1.05))
    img = fr.img
    if on:
        flash(img, 0.04, (60, 100, 255))
    stamp(img, "GESPERRT", W / 2, 1060, T - 30.22, size=44, angle=-6, dur=1.0)
    return img


def dizzy(img, x, y, r, T):
    d = ImageDraw.Draw(img)
    for k in range(3):
        a = T * 6 + k * 2 * math.pi / 3
        sx, sy = x + math.cos(a) * r, y + math.sin(a) * r * 0.35
        s = r * 0.28
        d.polygon([(sx, sy - s), (sx + s * 0.3, sy - s * 0.3), (sx + s, sy), (sx + s * 0.3, sy + s * 0.3), (sx, sy + s),
                   (sx - s * 0.3, sy + s * 0.3), (sx - s, sy), (sx - s * 0.3, sy - s * 0.3)], fill=(255, 225, 60),
                  outline=P.OUT)


KNEE = 0.36


def fight(fr, T, A, B, where_a="Lfar", where_b="Rfar", hits_a=(), hits_b=(), tint=None, extra_a=None, extra_b=None,
          rot_a=0.0, rot_b=0.0, dx_a=0.0, dx_b=0.0, ref=None, ref_pose=None, ref_where="ref2", down_a=False,
          down_b=False):
    dx_a += 0.45 * abs(math.sin(math.radians(rot_a)))
    dx_b -= 0.45 * abs(math.sin(math.radians(rot_b)))
    pa = punch_pose(guard(T, 0.0), "R", punch_k(T, hits_a))
    pb = punch_pose(guard(T, 1.7), "L", punch_k(T, hits_b))
    pa.update(gaze=(1, 0), blink=blink(T))
    pb.update(gaze=(-1, 0), blink=blink(T, 4))
    if extra_a:
        pa.update(extra_a)
    if extra_b:
        pb.update(extra_b)
    down = dict(sit=True, head_dy=-2.0, blink=True, mouth="o", la=(18, -45), ra=(18, -45), bob=0, brows="sad",
                props=())
    if down_a:
        pa.update(down)
    if down_b:
        pb.update(down)
    sway = math.sin(T * 2.2) * 0.06
    wa = fr.anchor(where_a, dx_a + sway + (0.3 if down_a else 0), KNEE if down_a else 0) if isinstance(where_a, str) else where_a
    wb = fr.anchor(where_b, dx_b - sway, KNEE if down_b else 0) if isinstance(where_b, str) else where_b
    fr.add(A, pa, wa, rot=rot_a, shadow=not down_a)
    fr.add(B, pb, wb, rot=rot_b, shadow=not down_b)
    if ref:
        fr.add(REF, ref_pose or dict(blink=blink(T, 7), gaze=(0, 0)), fr.anchor(ref_where) if isinstance(ref_where, str) else ref_where)
    hands = fr.flush(tint=tint)
    for dn, w, sp in ((down_a, wa, A), (down_b, wb, B)):
        if dn:
            h = sp["height"] * w[2]
            dizzy(fr.img, w[0], w[1] - h * 0.78, h * 0.2, T)
    return hands


def ring_frame(name, T, t0, t1, z0=1.03, z1=1.12, cy=1120, shake=(0, 0)):
    return Frame(name, zoom=lerp(z0, z1, ease(seg(T, t0, t1))), center=(540, cy), shake=shake)


def sc_olympic(T, out):
    sh = shake_at(T, [36.0])
    fr = ring_frame("olympic", T, 33.35, 42.45, 1.03, 1.06, shake=sh)
    hits_a = [34.2, 35.3, 36.0, 37.1]
    hits_b = [34.7, 35.75, 36.7]
    tint = (1.0, 0.96, 1.02)
    if T < 39.8:
        ex = dict(gaze=(0.3, -1)) if T > 38.4 else None
        fight(fr, T, AJ["amateur"], CAM, hits_a=hits_a, hits_b=hits_b, tint=tint, extra_a=ex,
              extra_b=dict(gaze=(-0.3, -1)) if ex else None, ref=True)
    else:
        win = T > 40.8
        k = ease_out(seg(T, 40.8, 41.05))
        a = dict(ra=(lerp(45, 160, k), lerp(0, 10, k)), la=(8, -10), gaze=(0.5, 0), blink=blink(T),
                 mouth="grin" if win else "flat")
        b = dict(la=(45, 0), ra=(8, -10), gaze=(-0.5, 0), mouth="frown" if win else "flat",
                 brows="sad" if win else "normal")
        r = dict(la=(lerp(45, 150, k), 0), ra=(45, 0), gaze=(0, 0), mouth="open" if win else "flat")
        fr.add(AJ["amateur"], a, fr.anchor("Lfar", 0.1))
        fr.add(CAM, b, fr.anchor("Rfar", -0.1))
        fr.add(REF, r, fr.anchor("C2", 0, 0), z=0)
        fr.flush(tint=tint)
    img = fr.img
    if T > 40.82:
        confetti(img, T, 40.82, gold=True)
    return img


def sc_podium(T, out):
    push = ease(seg(T, 45.3, 46.6))
    pl = plate("podium")
    px, py, ppm = pl.anc["p1"]
    cy = lerp(1050, py - 1.35 * ppm, push)
    fr = Frame("podium", zoom=lerp(1.0, 1.9, push), center=(lerp(540, px, push), cy))
    joy = T > 45.4
    k = ease_out(seg(T, 45.4, 45.7))
    a = dict(la=(lerp(6, 140, k), lerp(-8, 20, k)), ra=(lerp(6, 140, k), lerp(-8, 20, k)), mouth="grin",
             blink=blink(T), props=("medal",))
    fr.add(AJ["podium"], a, "p1")
    fr.add(CAM_TRACK, dict(mouth="flat", blink=blink(T, 2)), "p2")
    fr.add(BRONZE, dict(blink=blink(T, 5)), "p3")
    fr.flush(tint=(1.0, 0.95, 1.0))
    img = fr.img
    if T > 42.55 and T < 45.35:
        a = ease_out(seg(T, 42.55, 42.8)) * (1 - seg(T, 45.1, 45.35))
        pose = dict(tag_led=(int(T * 4) % 2 == 0))
        big, (bfx, bfy), _ = P.draw(AJ_PRISON_TAG, pose, 900)
        kk = 900 / P.TOP
        ank = (bfx + 6.0 * 1.12 * kk, bfy - 9 * kk)
        r = int(17 * kk)
        crop = big.crop((int(ank[0] - r), int(ank[1] - r), int(ank[0] + r), int(ank[1] + r)))
        bg = Image.new("RGBA", crop.size, (60, 58, 55, 255))
        bg.alpha_composite(crop)
        g = np.asarray(bg).astype(np.float32)
        lum = g[..., :3].mean(axis=2, keepdims=True)
        g[..., :3] = lum * np.array([1.05, 0.95, 0.8])
        bg = Image.fromarray(np.clip(g, 0, 255).astype(np.uint8))
        R = int(150 * a)
        if R > 10:
            magnifier(img, bg, 200, 560, R, "2009" if a > 0.9 else None)
    if joy:
        cx, cy2 = W / 2, H / 2
        d = ImageDraw.Draw(img)
        r = random.Random(int(T * 30))
        for i in range(10):
            ang = r.uniform(0, 2 * math.pi)
            dist = r.uniform(60, 220)
            x, y = cx + math.cos(ang) * dist, cy2 + 60 + math.sin(ang) * dist
            s = r.uniform(6, 14)
            d.polygon([(x, y - s), (x + s * 0.3, y - s * 0.3), (x + s, y), (x + s * 0.3, y + s * 0.3), (x, y + s),
                       (x - s * 0.3, y + s * 0.3), (x - s, y), (x - s * 0.3, y - s * 0.3)], fill=(255, 240, 160))
        confetti(img, T, 45.4, gold=True, n=50)
    return img


def sc_debut(T, out):
    if T < 51.7:
        sh = shake_at(T, [50.72])
        fr = ring_frame("debut", T, 47.55, 51.7, 1.03, 1.06, shake=sh)
        rot_b = fall_angle(T, 50.75, side=-1)
        extra_b = dict(blink=True, mouth="o") if T > 50.75 else None
        fight(fr, T, AJ["pro"], LEO, hits_a=[48.4, 49.5, 50.62], hits_b=[48.9, 49.9], tint=(1.0, 0.92, 0.85),
              rot_b=rot_b, extra_b=extra_b, ref=True)
        img = fr.img
        if 50.72 < T < 50.85:
            flash(img, 0.6 * (1 - seg(T, 50.72, 50.85)))
        stamp(img, "K.O.", W / 2, 1060, T - 50.85, size=60, angle=-6, dur=0.85)
        return img
    fr = ring_frame("debut", T, 51.7, 55.2, 1.03, 1.06)
    k = ease_out(seg(T, 54.0, 54.3))
    up = T > 54.0
    a = dict(la=(lerp(25, 155, k), lerp(-152, 20, k)), ra=(lerp(25, 155, k), lerp(-152, 20, k)),
             props=("beltup",) if up else (), mouth="grin" if up else "flat", blink=blink(T), bob=0)
    if not up:
        a.update(guard(T))
        a["props"] = ()
    fr.add(AJ["pro"], a, fr.anchor("C2"))
    fr.flush(tint=(1.0, 0.92, 0.85))
    img = fr.img
    if T < 51.85:
        flash(img, 1 - seg(T, 51.7, 51.85))
    if up:
        confetti(img, T, 54.1, gold=True)
        fact_box(img, "REKORD", "WELTMEISTER NACH\nNUR 16 PROFIKÄMPFEN", T - 54.4, cy=760)
    return img


def sc_wembley(T, out):
    if T < 58.6:
        k = ease(seg(T, 55.2, 58.6))
        fr = Frame("wembley", zoom=lerp(1.2, 1.0, k), center=(540, lerp(820, 1120, k)))
        a = dict(la=(140, 20), ra=(140, 20), mouth="grin", blink=blink(T))
        fr.add(AJ["pro"], a, fr.anchor("C2"))
        fr.flush(tint=(1.0, 0.95, 0.88))
        img = fr.img
        camera_flashes(img, T, 120, 650, 18)
        return img
    sh = shake_at(T, [62.15, 65.0, 65.35])
    fr = ring_frame("wembley", T, 58.6, 68.65, 1.03, 1.08, shake=sh)
    rot_a = 0.0
    down_a = 62.15 < T < 63.6
    rot_b = fall_angle(T, 65.05, side=-1, max_a=70) if T < 65.5 else -70 + 10 * math.sin(T * 3)
    dx_b = slide_in(T, 59.3, 2.6, 0.5)
    ex_a = None
    if T > 67.1:
        k = ease_out(seg(T, 67.1, 67.4))
        ex_a = dict(la=(lerp(25, 145, k), lerp(-152, 20, k)), ra=(lerp(25, 145, k), lerp(-152, 20, k)), mouth="grin",
                    bob=0)
    hits_a = [64.85, 65.0, 65.3]
    hits_b = [61.6, 62.05]
    ref_w = fr.anchor("ref2")
    rp = None
    if T > 65.9:
        k = ease_out(seg(T, 65.9, 66.2))
        ref_w = lerp(fr.anchor("ref2"), fr.anchor("C2", 0.35), k)
        sw = math.sin(T * 10) * 40
        rp = dict(la=(90 + sw, 0), ra=(90 - sw, 0), mouth="open")
    fight(fr, T, AJ["pro"], KLI, hits_a=hits_a, hits_b=hits_b, tint=(1.0, 0.95, 0.88), rot_a=rot_a, rot_b=rot_b,
          dx_b=dx_b, extra_a=ex_a, extra_b=dict(blink=True) if T > 65.05 else None, ref=T > 60.5,
          ref_pose=rp, ref_where=ref_w, down_a=down_a)
    img = fr.img
    camera_flashes(img, T, 120, 520, 10)
    if 62.15 < T < 62.35:
        flash(img, 0.35, (255, 40, 40))
    if T > 67.18:
        confetti(img, T, 67.18)
        camera_flashes(img, T, 120, 700, 30, 3)
    name_plate(img, "WLADIMIR", "KLITSCHKO", T - 60.0, dur=1.15)
    round_chip(img, "RUNDE 6", T - 61.16, dur=1.3)
    round_chip(img, "RUNDE 11", T - 64.76, dur=1.3)
    return img


def sc_newyork(T, out):
    sh = shake_at(T, [74.8, 75.2, 75.6, 76.0], 10)
    fr = ring_frame("msg", T, 68.65, 78.15, 1.03, 1.06, shake=sh)
    hits_b = [74.72, 75.12, 75.52, 75.92]
    rot_a = 0.0
    down_a = any(h + 0.06 < T < h + 0.3 for h in hits_b) or T > 76.5
    ex_a = dict(blink=blink(T))
    if T < 74.6:
        ex_a.update(la=(8, -10), ra=(8, -10), bob=0, props=("belt_L", "belt_R") if T < 76.6 else ())
        if T > 73.0:
            ex_a["mouth"] = "grin"
    else:
        ex_a.update(mouth="o", brows="sad")
    dx_b = slide_in(T, 70.6, 3.0, 0.45) + max(0, math.sin((T - 70.6) * 9)) * 0.05 * (T < 72)
    ex_b = dict(mouth="smile")
    belts_arrived = T > 77.3
    if belts_arrived:
        ex_b.update(la=(150, 15), ra=(150, 15), mouth="grin", props=("beltup",), bob=0)
    if T < 74.6:
        ex_b.update(la=(8, -10), ra=(8, -10)) if not belts_arrived else None
    hands = fight(fr, T, AJ["pro"], RUIZ, hits_b=hits_b if T > 74.5 else (), tint=(0.95, 0.95, 1.05), rot_a=rot_a,
                  dx_b=dx_b, extra_a=ex_a, extra_b=ex_b, down_a=down_a)
    img = fr.img
    if 76.6 < T < 77.3:
        k = seg(T, 76.6, 77.3)
        a = fr.anchor("Lfar")
        b = fr.anchor("Rfar")
        fly_belt(img, (a[0], a[1] - 300), (b[0], b[1] - 520), ease(k), 110, spin=1.0, arc=160)
        fly_belt(img, (a[0] + 20, a[1] - 260), (b[0] + 10, b[1] - 500), ease(seg(T, 76.75, 77.3)), 110, spin=-1.0,
                 arc=200)
    name_plate(img, "ANDY", "RUIZ JR.", T - 70.62, dur=1.6)
    round_chip(img, "ERSATZGEGNER", T - 71.6, y=440, dur=1.3, col=(255, 255, 255))
    for i, h in enumerate(hits_b):
        if T >= h and T < 76.5:
            counter(img, "NIEDERSCHLÄGE", i + 1, T - h)
    if T > 77.4:
        stamp(img, "TITEL WEG", W / 2, 1060, T - 77.4, size=44, angle=-5)
    for h in hits_b:
        if h < T < h + 0.08:
            flash(img, 0.25, (255, 40, 40))
    return img


def sc_saudi(T, out):
    fr = ring_frame("saudi", T, 78.15, 83.25, 1.03, 1.06)
    hits_a = [78.9, 79.4, 79.95, 80.5, 81.0]
    push = sum(0.12 * math.exp(-(T - h) * 6) for h in hits_a if T > h)
    win = T > 81.6
    ex_a = None
    if win:
        k = ease_out(seg(T, 82.2, 82.5))
        ex_a = dict(la=(lerp(25, 155, k), lerp(-152, 20, k)), ra=(lerp(25, 155, k), lerp(-152, 20, k)),
                    props=("beltup",) if T > 82.2 else (), mouth="grin", bob=0)
    fight(fr, T, AJ["pro"], RUIZ, hits_a=hits_a if not win else (), tint=(1.05, 0.95, 0.82), extra_a=ex_a,
          dx_b=push + (0.3 * ease(seg(T, 81.6, 82.0)) if win else 0),
          extra_b=dict(mouth="frown", brows="sad") if win else None)
    img = fr.img
    if 81.6 < T < 82.25:
        a = fr.anchor("Rfar")
        b = fr.anchor("Lfar")
        fly_belt(img, (a[0], a[1] - 420), (b[0], b[1] - 640), ease(seg(T, 81.6, 82.2)), 110, spin=1.0, arc=150)
    if T > 82.25:
        confetti(img, T, 82.25, gold=True)
    return img


def sc_usyk(T, out):
    sh = shake_at(T, [84.65, 85.35], 10)
    fr = ring_frame("usyk", T, 83.25, 90.05, 1.03, 1.06, shake=sh)
    dx_b = slide_in(T, 83.35, 2.8, 0.45)
    hits_b = [84.55, 84.75, 85.25, 85.45]
    rot_a = 12 * sum(math.exp(-(T - h) * 5) for h in hits_b if T > h)
    ex_a = dict(blink=blink(T))
    ex_b = dict()
    snatch = T > 87.95
    if T > 86.8:
        ex_b.update(la=(150, 15), ra=(150, 15), props=("beltup",) if not snatch else (), mouth="smile", bob=0)
        ex_a.update(brows="angry", mouth="teeth")
    if snatch:
        k = ease_out(seg(T, 87.95, 88.3))
        k2 = ease(seg(T, 88.4, 88.7))
        ex_b.update(la=(lerp(150, 10, k), 0), ra=(lerp(150, 10, k), 0), mouth="o", brows="raised", gaze=(1, -0.5))
        ex_a.update(la=(lerp(25, 150, k) - 60 * k2, lerp(-152, 10, k)), ra=(lerp(25, 160, k) - 70 * k2, lerp(-152, 0, k)),
                    props=("beltup",) if 88.15 < T < 88.55 else (), bob=0)
    fight(fr, T, AJ["pro"], USYK, hits_b=hits_b, tint=(0.95, 0.97, 1.05), rot_a=rot_a, dx_b=dx_b, extra_a=ex_a,
          extra_b=ex_b)
    img = fr.img
    if T > 88.5:
        a = fr.anchor("Lfar")
        k = seg(T, 88.5, 89.5)
        fly_belt(img, (a[0] + 40, a[1] - 560), (W + 200, 260), ease_out(k, 2), 120, spin=2.0, arc=80)
        fly_belt(img, (a[0] + 60, a[1] - 540), (W + 260, 520), ease_out(seg(T, 88.6, 89.6), 2), 120, spin=-2.5, arc=60)
    name_plate(img, "OLEKSANDR", "USYK", T - 83.34, dur=1.1)
    for i, h in enumerate((85.12, 85.96)):
        if h <= T < 86.85:
            counter(img, "NIEDERLAGEN", i + 1, T - h, col=(40, 90, 220))
    return img


def sc_dubois(T, out, bw=False):
    if T < 94.4:
        k = ease(seg(T, 90.05, 94.4))
        fr = Frame("wembley", zoom=lerp(1.2, 1.0, k), center=(540, lerp(820, 1120, k)))
        fr.add(AJ["pro"], dict(guard(T), gaze=(0, 0), blink=blink(T)), fr.anchor("C2"))
        fr.flush(tint=(1.0, 0.9, 0.85))
        img = fr.img
        camera_flashes(img, T, 120, 650, 18, 9)
        return img
    sh = shake_at(T, [96.05])
    fr = ring_frame("wembley", T, 94.4, 97.85, 1.03, 1.08, shake=sh)
    rot_a = fall_angle(T, 96.05, side=1)
    dx_b = slide_in(T, 94.5, 2.6, 0.45) + 0.35 * ease(seg(T, 96.2, 96.8))
    rp, rw = None, fr.anchor("ref2")
    if T > 96.5:
        k = ease_out(seg(T, 96.5, 96.8))
        rw = lerp(fr.anchor("ref2"), fr.anchor("C2", -0.2), k)
        cnt = (T - 96.8) * 2.5
        rp = dict(la=(8, -10), ra=(lerp(40, 120, abs(math.sin(cnt * math.pi))), -20), mouth="open", gaze=(-1, 0.5))
    fight(fr, T, AJ["pro"], DUB, hits_b=[95.9], tint=(1.0, 0.88, 0.85), rot_a=rot_a, dx_b=dx_b,
          dx_a=1.05 * abs(math.sin(math.radians(rot_a))),
          extra_a=dict(blink=True, mouth="o") if T > 96.05 else None, ref=T > 95.0, ref_pose=rp, ref_where=rw)
    img = fr.img
    if 96.05 < T < 96.25:
        flash(img, 0.4, (255, 40, 40))
    name_plate(img, "DANIEL", "DUBOIS", T - 94.5, dur=1.4)
    round_chip(img, "RUNDE 5", T - 96.6, dur=1.3)
    stamp(img, "AUSGEZÄHLT", W / 2, 1060, T - 97.16, size=42, angle=-5)
    return img


def sc_press(T, out):
    fr = Frame("desk", zoom=lerp(1.0, 1.1, seg(T, 97.85, 99.45)))
    img = fr.img
    newspaper(img, 330, 520, 8, "THE DAILY POST", "AJ IST FERTIG", T - 97.95)
    newspaper(img, 400, 760, -6, "MORNING STAR", "DAS ENDE?", T - 98.35)
    newspaper(img, 340, 990, 4, "SPORT TODAY", "KARRIERE VORBEI", T - 98.75)
    return img


def sc_cardiff(T, out):
    if T < 103.5:
        k = ease(seg(T, 99.45, 103.5))
        fr = Frame("cardiff", zoom=lerp(1.2, 1.0, k), center=(540, lerp(820, 1120, k)))
        fr.add(AJ["pro"], dict(guard(T), gaze=(0, 0), blink=blink(T), brows="angry"), fr.anchor("C2"))
        fr.flush(tint=(1.0, 0.92, 0.88))
        img = fr.img
        camera_flashes(img, T, 120, 650, 18, 11)
        return img
    fr = ring_frame("cardiff", T, 103.5, 112.6, 1.03, 1.08)
    dx_b = slide_in(T, 103.7, 2.8, 0.5)
    if T < 107.0:
        hits_a = [105.8, 106.3, 106.75]
        hits_b = [106.05, 106.55]
        fight(fr, T, AJ["pro"], FURY, hits_a=hits_a, hits_b=hits_b, tint=(1.0, 0.93, 0.9), dx_b=dx_b, ref=True,
              extra_b=dict(mouth="grin") if T < 105.7 else None)
    else:
        win = T > 109.34
        k = ease_out(seg(T, 109.34, 109.6))
        champ = T > 111.5
        a = dict(ra=(lerp(45, 160, k), lerp(0, 10, k)), la=(8, -10), gaze=(0.5, 0), blink=blink(T),
                 mouth="grin" if win else "flat")
        if champ:
            k2 = ease_out(seg(T, 111.5, 111.8))
            a = dict(la=(lerp(8, 155, k2), lerp(-10, 20, k2)), ra=(lerp(160, 155, k2), lerp(10, 20, k2)),
                     props=("beltup",), mouth="grin", blink=False)
        b = dict(la=(45, 0) if not champ else (8, -10), ra=(8, -10), gaze=(-0.5, 0), mouth="frown" if win else "flat")
        r = dict(la=(lerp(45, 150, k), 0) if not champ else (8, -10), ra=(45, 0) if not champ else (8, -10),
                 mouth="open" if win else "flat")
        fr.add(AJ["pro"], a, fr.anchor("Lfar", 0.1))
        fr.add(FURY, b, fr.anchor("Rfar", -0.1))
        if not champ:
            fr.add(REF, r, fr.anchor("C2"), z=0)
        fr.flush(tint=(1.0, 0.93, 0.9))
    img = fr.img
    camera_flashes(img, T, 120, 480, 8, 13)
    name_plate(img, "TYSON", "FURY", T - 104.96, dur=0.75)
    if 105.7 <= T < 107.0:
        n = 1 + int(seg(T, 105.7, 106.9) * 11)
        round_chip(img, f"RUNDE {n}", 0.2, dur=5)
    if 107.6 < T < 109.3:
        fact_box(img, "PUNKTRICHTER", "114:114\n116:112 · 116:112", T - 107.6, cy=640)
    if T > 109.34:
        confetti(img, T, 109.34)
        camera_flashes(img, T, 120, 700, 30, 17)
    stamp(img, "SIEG", W / 2, 1060, T - 109.4, size=56, angle=-6, dur=1.2)
    if T > 112.04:
        stamp(img, "3x WELTMEISTER", W / 2, 1060, T - 112.04, size=48, angle=-5, col=GOLD)
    if 109.34 < T < 109.5:
        flash(img, 0.6 * (1 - seg(T, 109.34, 109.5)))
    return img


def gray(img, warm=(1.08, 1.0, 0.85)):
    a = np.asarray(img).astype(np.float32)
    lum = a[..., :3].mean(axis=2, keepdims=True)
    a[..., :3] = lum * np.array(warm)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def sc_outro(T, out):
    if T < 115.45:
        fr = Frame("spot", zoom=lerp(1.05, 1.25, ease(seg(T, 112.6, 115.45))), center=(540, 1150))
        fr.add(AJ["pro"], dict(sit=True, head_dy=-1.5, gaze=(0, -1), brows="sad", mouth="flat", la=(10, -60),
                               ra=(10, -60), blink=blink(T)), fr.anchor("C"))
        fr.flush(tint=(1.0, 0.95, 0.85))
        return fr.img
    if T < 116.45:
        img = sc_cell(T - 115.45 + 19.5, out)
        img = gray(img)
        if T < 115.55:
            flash(img, 1 - seg(T, 115.45, 115.55))
        return img
    if T < 118.55:
        fr = Frame("wembley", zoom=1.03, center=(540, 1150))
        fr.add(AJ["pro"], dict(blink=True, mouth="o", la=(8, -10), ra=(8, -10)), fr.anchor("Lfar", 1.5), rot=88)
        fr.add(DUB, dict(la=(25, -152), ra=(25, -152), gaze=(-1, 0.5)), fr.anchor("Rfar", 0.4))
        fr.flush()
        img = gray(fr.img)
        if T < 116.55:
            flash(img, 1 - seg(T, 116.45, 116.55))
        return img
    if T < 120.9:
        fr = Frame("spot", zoom=lerp(1.15, 1.3, ease(seg(T, 118.55, 120.9))), center=(540, 1150))
        rot = 88 * (1 - ease(seg(T, 118.75, 119.6)))
        k = ease_out(seg(T, 119.75, 120.05))
        pose = dict(la=(8, -10), ra=(lerp(8, 160, k), lerp(-10, 0, k)), mouth="teeth" if T > 119.75 else "flat",
                    brows="angry", blink=blink(T))
        fr.add(AJ["pro"], pose, fr.anchor("C"), rot=rot)
        fr.flush(tint=(1.0, 0.95, 0.85))
        img = fr.img
        if T < 118.65:
            flash(img, 1 - seg(T, 118.55, 118.65))
        if T > 119.75:
            glow_spot(img, W / 2, 500, 380, (255, 220, 150), 0.25 * (1 - seg(T, 119.75, 120.6)))
        return img
    # "AJ. Wer kommt als Nächstes?" -> zurück ins Roulette
    pos = N * 2 + TARGET + ease_out(seg(T, 121.2, 123.4), 2) * 7.3
    img = roulette_strip(T, pos)
    beams(img, T)
    title(img)
    d = ImageDraw.Draw(img)
    d.rectangle([W / 2 - 3, 300, W / 2 + 3, 905], fill=(255, 200, 30))
    if T < 121.25:
        f = font("anton", 220)
        tw = d.textlength("AJ", font=f)
        d.text((W / 2 - tw / 2, 420), "AJ", font=f, fill=RED, stroke_width=8, stroke_fill=(10, 0, 0))
    if T < 121.0:
        flash(img, 1 - seg(T, 120.9, 121.0))
    if T > 123.1:
        flash(img, seg(T, 123.1, 123.4), (0, 0, 0))
    return img


SHOTS = [
    (0.0, "roulette", sc_roulette, None),
    (5.55, "reveal", sc_reveal, None),
    (8.95, "watford", sc_watford, ("WATFORD · 2007", "ENGLAND")),
    (14.8, "gym", sc_gym, ("FINCHLEY ABC · 2007", "BOXCLUB")),
    (18.85, "cell", sc_cell, ("ENGLAND · 2009", "U-HAFT")),
    (22.95, "gate", sc_gate, ("ENGLAND · 2009", None)),
    (25.8, "night", sc_night, ("ENGLAND · 2011", None)),
    (33.35, "olympic", sc_olympic, ("LONDON · 12.08.2012", "OLYMPIA-FINALE")),
    (42.45, "podium", sc_podium, ("LONDON · 12.08.2012", "GOLD")),
    (47.55, "debut", sc_debut, ("LONDON · 05.10.2013", "PROFI-DEBÜT")),
    (55.2, "wembley", sc_wembley, ("WEMBLEY · 29.04.2017", "WM-KAMPF")),
    (68.65, "newyork", sc_newyork, ("NEW YORK · 01.06.2019", "MADISON SQUARE GARDEN")),
    (78.15, "saudi", sc_saudi, ("DIRIYAH · 07.12.2019", "RÜCKKAMPF")),
    (83.25, "usyk", sc_usyk, ("LONDON · 25.09.2021", None)),
    (90.05, "dubois", sc_dubois, ("WEMBLEY · 21.09.2024", None)),
    (97.85, "press", sc_press, ("ENGLAND · 2024", None)),
    (99.45, "cardiff", sc_cardiff, ("CARDIFF · 11.12.2026", "BATTLE OF BRITAIN")),
    (112.6, "outro", sc_outro, None),
]


def shot_at(T):
    cur = SHOTS[0]
    for s in SHOTS:
        if T >= s[0]:
            cur = s
    return cur


def header_for(name, T):
    for t0, n, fn, hd in SHOTS:
        if n == name:
            if name == "debut" and T >= 51.7:
                return ("LONDON · 09.04.2016", "IBF-WM")
            if name == "usyk" and T >= 86.86:
                return ("DSCHIDDA · 20.08.2022", "RÜCKKAMPF")
            return hd
    return None


def grade(img, seed, warm=1.0):
    a = np.asarray(img.convert("RGB")).astype(np.float32) / 255
    small = Image.fromarray((np.clip((a - 0.72) / 0.28, 0, 1) * 255).astype(np.uint8)).resize((W // 4, H // 4))
    g = np.asarray(small.filter(ImageFilter.GaussianBlur(6)).resize((W, H), Image.BILINEAR)).astype(np.float32) / 255
    a = a + 0.22 * g
    a = a * np.array([1.0 + 0.05 * warm, 1.0 + 0.015 * warm, 1.0 - 0.07 * warm])
    a = np.clip(a, 0, 1)
    a = a + 0.10 * (a - a ** 2) * (1 - 2 * a) * -1
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
    a = a * (1 - 0.5 * np.clip(r - 0.55, 0, 1) ** 1.5)[..., None]
    rng = np.random.default_rng(seed)
    a = a + rng.normal(0, 0.013, (H, W, 1)).astype(np.float32)
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))


GROUPS = None


def render_frame(args):
    i, dst = args
    if os.path.exists(dst):
        return
    T = i / FPS
    t0, name, fn, _ = shot_at(T)
    img = fn(T, None)
    # Schnitt-Akzent: kurzer Zoom-Punch am Shotanfang
    age = T - t0
    if 0 <= age < 0.12 and name not in ("roulette",):
        z = 1 + 0.06 * (1 - age / 0.12)
        im2 = img.resize((int(W * z), int(H * z)), Image.BICUBIC)
        img = im2.crop((int((im2.width - W) / 2), int((im2.height - H) / 2), int((im2.width - W) / 2) + W,
                        int((im2.height - H) / 2) + H))
    # Blitze im Roulette/Reveal
    if name in ("roulette", "reveal") or (name == "outro" and T > 120.9):
        r = random.Random(i)
        if r.random() < 0.08 or (1.92 <= T < 2.0) or (i in (2, 3)):
            lightning(img, i, r.uniform(0.6, 1.0))
            flash(img, 0.12, (255, 60, 60))
    hd = header_for(name, T)
    if hd:
        header(img, *hd)
    # Untertitel
    if name == "roulette" or (name == "outro" and T > 120.9):
        captions(img, GROUPS, T, y=1090, size=58)
    elif name == "reveal":
        if T >= 7.9:
            captions(img, GROUPS, T, y=960, size=58)
    else:
        captions(img, GROUPS, T)
    out = grade(img, i, warm=0.6 if name in ("roulette", "reveal") else 1.0)
    out.save(dst, compress_level=1)


def init(work):
    global WORK, GROUPS
    WORK = work
    GROUPS = caption_groups(load_words())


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
