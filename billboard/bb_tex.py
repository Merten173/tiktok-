"""Texturen (PIL) für die Billboard-Geschichte: Werbetafel-Zustände, Zettelwand, Metallplatte."""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter, ImageFont

FIRST = ["JAMES", "LUCY", "OMAR", "MIA", "TOM", "SARA", "LEO", "NINA", "MAX", "EMMA", "JACK", "ZOE", "SAM",
         "LILY", "NOAH", "AVA", "ELI", "RUBY", "FINN", "IVY", "OWEN", "ROSE", "KAI", "JUNE", "HUGO", "ANNA"]
LAST = ["REED", "COLE", "HART", "GRAY", "MOSS", "WEST", "FORD", "LANE", "PARK", "SHAW", "KING", "BELL",
        "FOX", "WOOD", "STONE", "HILL", "BROOK", "MILLS", "PRICE", "WARD", "BAKER", "HAYES", "COOK", "FROST"]

WINNER = "DANIEL REED"
ADDRESS = "27 MAPLE STREET"


def F(fonts, name, sz):
    return ImageFont.truetype(os.path.join(fonts, name), sz)


def _center(d, y, txt, f, fill, W, stroke=0, sfill=None):
    l, t, r, b = d.textbbox((0, 0), txt, font=f, stroke_width=stroke)
    d.text(((W - (r - l)) / 2 - l, y - t), txt, font=f, fill=fill, stroke_width=stroke, stroke_fill=sfill)


def winner(fonts, path, name=WINNER):
    W, H = 1600, 800
    im = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(im)
    for y in range(H):
        k = y / H
        d.line([(0, y), (W, y)], fill=(int(30 + 60 * k), int(70 - 30 * k), int(200 - 40 * k)))
    r = random.Random(3)
    for i in range(18):                                   # Strahlen
        a = i / 18 * 2 * math.pi
        pts = [(W / 2, H * 0.62), (W / 2 + math.cos(a) * 1400, H * 0.62 + math.sin(a) * 1400),
               (W / 2 + math.cos(a + 0.12) * 1400, H * 0.62 + math.sin(a + 0.12) * 1400)]
        d.polygon(pts, fill=(70, 110, 235) if i % 2 else (50, 80, 215))
    for i in range(40):                                   # Glitzer
        x, y, s = r.uniform(0, W), r.uniform(0, H), r.uniform(6, 16)
        d.polygon([(x, y - s), (x + s * 0.3, y), (x, y + s), (x - s * 0.3, y)], fill=(255, 240, 150))
        d.polygon([(x - s, y), (x, y + s * 0.3), (x + s, y), (x, y - s * 0.3)], fill=(255, 240, 150))
    d.rounded_rectangle([60, 40, W - 60, 190], 40, fill=(255, 205, 0), outline=(20, 20, 40), width=8)
    _center(d, 62, "TODAY'S MILLIONAIRE", F(fonts, "Anton.ttf", 112), (20, 20, 40), W)
    _center(d, 250, name, F(fonts, "Anton.ttf", 230), (255, 255, 255), W, 12, (20, 20, 50))
    _center(d, 540, "$1,000,000", F(fonts, "Anton.ttf", 200), (80, 255, 120), W, 12, (10, 60, 20))
    d.rectangle([0, 0, W - 1, H - 1], outline=(255, 255, 255), width=14)
    im.save(path)
    return im


def glitch(src, path, seed):
    r = random.Random(seed)
    W, H = src.size
    im = src.copy()
    for i in range(26):
        y0 = r.randint(0, H - 40)
        h = r.randint(8, 70)
        dx = r.randint(-180, 180)
        band = src.crop((0, y0, W, y0 + h))
        im.paste(band, (dx, y0))
    rr, g, b = im.split()
    rr = rr.transform(im.size, Image.AFFINE, (1, 0, 14, 0, 1, 0))
    b = b.transform(im.size, Image.AFFINE, (1, 0, -14, 0, 1, 0))
    im = Image.merge("RGB", (rr, g, b))
    d = ImageDraw.Draw(im)
    for i in range(0, H, 6):
        d.line([(0, i), (W, i)], fill=(0, 0, 0), width=2)
    im.save(path)


def blank(path):
    im = Image.new("RGB", (1600, 800), (8, 8, 10))
    d = ImageDraw.Draw(im)
    r = random.Random(5)
    for i in range(1600 * 4):
        x, y = r.randint(0, 1599), r.randint(0, 799)
        v = r.randint(20, 90)
        d.point((x, y), fill=(v, v, v))
    im.save(path)


def countdown(fonts, path, secs_left, address):
    W, H = 1600, 800
    im = Image.new("RGB", (W, H), (6, 4, 6))
    d = ImageDraw.Draw(im)
    for x in range(0, W, 8):                               # LED-Raster
        d.line([(x, 0), (x, H)], fill=(14, 8, 10))
    h, rem = divmod(secs_left, 3600)
    m, s = divmod(rem, 60)
    _center(d, 50, "NEXT WINNER IN", F(fonts, "Anton.ttf", 110), (255, 255, 255), W)
    txt = f"{h:02d}:{m:02d}:{s:02d}"
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    gd = ImageDraw.Draw(glow)
    _center(gd, 190, txt, F(fonts, "Anton.ttf", 330), (255, 30, 20), W)
    im = Image.composite(Image.new("RGB", (W, H), (255, 30, 20)), im,
                         glow.convert("L").filter(ImageFilter.GaussianBlur(18)).point(lambda v: int(v * 0.8)))
    d = ImageDraw.Draw(im)
    _center(d, 190, txt, F(fonts, "Anton.ttf", 330), (255, 60, 40), W)
    if address:
        d.rounded_rectangle([170, 610, W - 170, 760], 30, fill=(255, 255, 255))
        _center(d, 628, address, F(fonts, "Anton.ttf", 110), (10, 10, 10), W)
    d.rectangle([0, 0, W - 1, H - 1], outline=(70, 70, 70), width=14)
    im.save(path)


def notes(fonts, path):
    W, H = 4096, 1024
    im = Image.new("RGB", (W, H), (178, 92, 70))
    d = ImageDraw.Draw(im)
    for y in range(0, H, 64):                              # Ziegel darunter
        off = 0 if (y // 64) % 2 else 64
        for x in range(-off, W, 128):
            d.rectangle([x + 3, y + 3, x + 125, y + 61], fill=(190, 98, 74))
    r = random.Random(9)
    cols = [(255, 250, 200), (255, 255, 255), (255, 210, 225), (200, 235, 255), (210, 255, 200), (255, 230, 160)]
    fs = [F(fonts, "Mont800.ttf", s) for s in (26, 30, 34)]
    for i in range(1400):
        w, h = r.randint(90, 150), r.randint(60, 100)
        x, y = r.randint(-40, W), r.randint(-20, H)
        lay = Image.new("RGBA", (w + 20, h + 20), (0, 0, 0, 0))
        ld = ImageDraw.Draw(lay)
        ld.rectangle([10, 10, 10 + w, 10 + h], fill=cols[i % 6] + (255,), outline=(150, 140, 120, 255), width=2)
        ld.rectangle([10 + w // 2 - 14, 4, 10 + w // 2 + 14, 16], fill=(230, 230, 210, 220))   # Klebestreifen
        nm = r.choice(FIRST)
        f = r.choice(fs)
        ld.text((18, 18 + r.randint(0, 10)), nm, font=f, fill=(r.randint(10, 60), 20, r.randint(40, 160), 255))
        ld.line([(18, h - 2), (8 + w - 10, h - 4)], fill=(80, 80, 90, 200), width=2)
        lay = lay.rotate(r.uniform(-14, 14), resample=Image.BICUBIC, expand=True)
        im.paste(lay, (x, y), lay)
    im.save(path)


def plate(fonts, path):
    """Metallplatte mit eingravierten Gewinnern seit 1962. Mrs. Parker steht unten rechts."""
    W, H = 2048, 1536
    r = random.Random(4)
    im = Image.new("RGB", (W, H), (150, 152, 156))
    d = ImageDraw.Draw(im)
    for y in range(H):                                     # gebürstet
        v = 140 + int(18 * r.random())
        d.line([(0, y), (W, y)], fill=(v, v + 2, v + 6))
    for x, y in ((40, 40), (W - 40, 40), (40, H - 40), (W - 40, H - 40)):
        d.ellipse([x - 18, y - 18, x + 18, y + 18], fill=(95, 95, 100), outline=(60, 60, 64), width=4)
    hf = F(fonts, "Anton.ttf", 120)
    _center(d, 50, "WINNERS", hf, (55, 55, 60), W)
    f = F(fonts, "Mont800.ttf", 34)
    year = 1962
    cols = 4
    rows = 28
    for c in range(cols):
        for k in range(rows):
            x = 90 + c * 485
            y = 230 + k * 44
            if c == cols - 1 and k == rows - 2:
                nm, yr = "MRS. PARKER", 2026
            elif c == cols - 1 and k == rows - 1:
                nm, yr = "", None
            else:
                nm, yr = f"{r.choice(FIRST)[0]}. {r.choice(LAST)}", year
                year += 1 if r.random() < 0.65 else 0
                year = min(year, 2026)
            if not nm:
                continue
            line = f"{yr}  {nm}"
            d.text((x + 2, y + 2), line, font=f, fill=(205, 205, 210))
            d.text((x, y), line, font=f, fill=(48, 48, 54))
    im.save(path)
    # Position von Mrs. Parker (Bruchteile der Bildgröße) für die Kamera
    return ((90 + 3 * 485 + 180) / W, (230 + 26 * 44 + 18) / H)


def build_all(fonts, out):
    os.makedirs(out, exist_ok=True)
    p = {}
    w = winner(fonts, os.path.join(out, "bill_winner.png"))
    p["winner"] = os.path.join(out, "bill_winner.png")
    winner(fonts, os.path.join(out, "bill_winner_old.png"), "LUCY HART")
    p["winner_old"] = os.path.join(out, "bill_winner_old.png")
    for k in range(3):
        glitch(w, os.path.join(out, f"bill_glitch{k}.png"), k)
        p[f"glitch{k}"] = os.path.join(out, f"bill_glitch{k}.png")
    blank(os.path.join(out, "bill_blank.png"))
    p["blank"] = os.path.join(out, "bill_blank.png")
    for k in range(18):
        for a in (0, 1):
            fn = os.path.join(out, f"bill_count{k:02d}_{a}.png")
            countdown(fonts, fn, 23 * 3600 - k, ADDRESS if a else None)
            p[f"count{k}_{a}"] = fn
    notes(fonts, os.path.join(out, "notes.png"))
    p["notes"] = os.path.join(out, "notes.png")
    p["parker_uv"] = plate(fonts, os.path.join(out, "plate.png"))
    p["plate"] = os.path.join(out, "plate.png")
    return p


if __name__ == "__main__":
    import sys
    print(build_all(sys.argv[1], sys.argv[2]))
