"""Texturen (PIL) für „The Lost & Found“: Kistenschild, Zettel in Handschrift, Handy mit Sprung, Uhr, Schilder."""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter, ImageFont


def F(fonts, name, sz):
    return ImageFont.truetype(os.path.join(fonts, name), sz)


def _center(d, cx, cy, txt, f, fill, stroke=0, sfill=None):
    l, t, r, b = d.textbbox((0, 0), txt, font=f, stroke_width=stroke)
    d.text((cx - (r - l) / 2 - l, cy - (b - t) / 2 - t), txt, font=f, fill=fill, stroke_width=stroke,
           stroke_fill=sfill)


def lf_sign(fonts, path):
    """Pappschild „LOST & FOUND“, mit Marker beschriftet."""
    W, H = 1200, 400
    im = Image.new("RGB", (W, H), (214, 178, 120))
    d = ImageDraw.Draw(im)
    r = random.Random(4)
    for i in range(60):
        y = r.uniform(0, H)
        d.line([(0, y), (W, y + r.uniform(-8, 8))], fill=(200, 162, 104), width=2)
    _center(d, W / 2, H / 2 - 10, "LOST & FOUND", F(fonts, "Caveat.ttf", 230), (30, 30, 40))
    d.line([(150, 330), (1050, 318)], fill=(200, 40, 40), width=10)
    im.save(path)


def note(fonts, path):
    """Zettel mit Linien, „Don't take the bus.“ in Handschrift."""
    W, H = 900, 700
    im = Image.new("RGB", (W, H), (250, 248, 238))
    d = ImageDraw.Draw(im)
    for y in range(110, H, 70):
        d.line([(0, y), (W, y)], fill=(150, 190, 235), width=3)
    d.line([(110, 0), (110, H)], fill=(235, 120, 130), width=4)
    f = F(fonts, "Caveat.ttf", 150)
    d.text((150, 150), "Don't take", font=f, fill=(25, 35, 110))
    d.text((150, 330), "the bus.", font=f, fill=(25, 35, 110))
    d.line([(160, 520), (640, 505)], fill=(25, 35, 110), width=8)
    im = im.filter(ImageFilter.GaussianBlur(0.6))
    im.save(path)


def phone(fonts, path, cracked=True):
    W, H = 400, 800
    im = Image.new("RGB", (W, H), (12, 14, 20))
    d = ImageDraw.Draw(im)
    for y in range(H):
        k = y / H
        d.line([(20, y), (W - 20, y)], fill=(int(40 + 60 * k), int(70 + 40 * k), int(170 - 40 * k)))
    d.rectangle([0, 0, W - 1, H - 1], outline=(10, 10, 12), width=20)
    _center(d, W / 2, 170, "12:41", F(fonts, "Mont800.ttf", 90), (255, 255, 255))
    for i in range(4):
        for j in range(4):
            x, y = 60 + j * 80, 320 + i * 95
            d.rounded_rectangle([x, y, x + 56, y + 56], radius=14,
                                fill=[(240, 90, 80), (90, 200, 120), (250, 200, 60), (90, 150, 250)][(i + j) % 4])
    if cracked:
        r = random.Random(7)
        cx, cy = 290, 250
        for k in range(14):
            a = r.uniform(0, 2 * math.pi)
            x, y = cx, cy
            pts = [(x, y)]
            for s in range(6):
                a += r.uniform(-0.5, 0.5)
                ln = r.uniform(40, 120)
                x, y = x + math.cos(a) * ln, y + math.sin(a) * ln
                pts.append((x, y))
            d.line(pts, fill=(235, 240, 255), width=4)
        d.ellipse([cx - 22, cy - 22, cx + 22, cy + 22], outline=(235, 240, 255), width=4)
    im.save(path)


def clock_face(fonts, path):
    S = 600
    im = Image.new("RGB", (S, S), (250, 250, 248))
    d = ImageDraw.Draw(im)
    d.ellipse([10, 10, S - 10, S - 10], outline=(20, 20, 24), width=26)
    f = F(fonts, "Mont800.ttf", 70)
    for h in range(1, 13):
        a = math.radians(h * 30 - 90)
        _center(d, S / 2 + math.cos(a) * 210, S / 2 + math.sin(a) * 210, str(h), f, (20, 20, 24))
    for m in range(60):
        a = math.radians(m * 6)
        r0 = 268 if m % 5 else 250
        d.line([(S / 2 + math.sin(a) * r0, S / 2 - math.cos(a) * r0),
                (S / 2 + math.sin(a) * 280, S / 2 - math.cos(a) * 280)], fill=(20, 20, 24), width=5 if m % 5 else 9)
    im.save(path)


def school_sign(fonts, path):
    W, H = 1600, 360
    im = Image.new("RGB", (W, H), (25, 60, 130))
    d = ImageDraw.Draw(im)
    d.rectangle([12, 12, W - 13, H - 13], outline=(240, 200, 60), width=14)
    _center(d, W / 2, 140, "OAKWOOD", F(fonts, "Mont800.ttf", 170), (255, 255, 255))
    _center(d, W / 2, 285, "MIDDLE SCHOOL", F(fonts, "Mont800.ttf", 80), (240, 200, 60))
    im.save(path)


def gym_sign(fonts, path):
    W, H = 800, 300
    im = Image.new("RGB", (W, H), (200, 40, 40))
    d = ImageDraw.Draw(im)
    d.rectangle([10, 10, W - 11, H - 11], outline=(255, 255, 255), width=12)
    _center(d, W / 2, H / 2, "GYM", F(fonts, "Mont800.ttf", 190), (255, 255, 255))
    im.save(path)


def bus_side(fonts, path):
    W, H = 1600, 200
    im = Image.new("RGB", (W, H), (250, 190, 20))
    d = ImageDraw.Draw(im)
    _center(d, W / 2, H / 2, "SCHOOL BUS", F(fonts, "Mont800.ttf", 140), (20, 20, 24))
    im.save(path)


def build_all(fonts, texdir):
    os.makedirs(texdir, exist_ok=True)
    out = {}
    for name, fn in (("lf_sign", lf_sign), ("note", note), ("phone", phone), ("clock", clock_face),
                     ("school", school_sign), ("gym", gym_sign), ("bus", bus_side)):
        p = os.path.join(texdir, name + ".png")
        if not os.path.exists(p):
            fn(fonts, p)
        out[name] = p
    return out
