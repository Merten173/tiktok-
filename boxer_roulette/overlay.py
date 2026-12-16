"""2D-Overlays (Titel, Badges, Untertitel, Stempel, Blitze) auf die Renderframes.

python overlay.py <workdir> <renderframes> <outframes>
Frames werden von 576x1024 auf 720x1280 skaliert und dann beschriftet.
"""
import math
import os
import random
import sys
from multiprocessing import Pool

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

W, H = 720, 1280
RED = (232, 30, 36)
YEL = (255, 200, 40)
WHITE = (255, 255, 255)

HEADER = {
    "street": ("BROOKLYN · 1978", "USA"),
    "fight": ("BROOKLYN · 1979", None),
    "tryon": ("TRYON SCHOOL · 1979", "JUGENDHEIM"),
    "catskill": ("CATSKILL · 1980", "NEW YORK"),
    "porch": ("CATSKILL · 1980", None),
    "debut": ("ALBANY · 06.03.1985", "PROFI-DEBÜT"),
    "memorial": ("CATSKILL · 04.11.1985", None),
    "vegas": ("LAS VEGAS · 22.11.1986", "WM-KAMPF"),
    "tokyo": ("TOKIO · 11.02.1990", None),
    "prison": ("INDIANA · 1992", None),
    "holyfield": ("LAS VEGAS · 28.06.1997", "RÜCKKAMPF"),
    "arena": ("ARLINGTON · 15.11.2024", None),
}
# Faktenboxen: shot -> (Kopf, Zeile, Startwort)
FACTS = {
    "vegas": ("REKORD", "JÜNGSTER WELTMEISTER:\n20 JAHRE, 4 MONATE", "jüngste"),
    "tokyo": ("WETTQUOTE", "DOUGLAS ALS AUSSENSEITER:\n42 ZU 1", "Dann"),
    "arena": ("ALTER", "58 JAHRE ALT.\nDER GEGNER: 27", "achtundfünfzig"),
}
STAMPS = {"holyfield": ("DISQUALIFIZIERT", "Disqualifiziert")}

_fonts = {}


def font(name, size):
    key = (name, size)
    if key not in _fonts:
        _fonts[key] = ImageFont.truetype(FONTS[name], size)
    return _fonts[key]


FONTS = {}


# ------------------------------------------------------------------ Helfer
def text_w(d, s, f, spacing=0):
    return d.textlength(s, font=f) + spacing * max(0, len(s) - 1)


def draw_spaced(d, xy, s, f, fill, spacing=0, stroke=0, stroke_fill=(0, 0, 0)):
    x, y = xy
    for ch in s:
        d.text((x, y), ch, font=f, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill)
        x += d.textlength(ch, font=f) + spacing


def pill(img, cx, cy, s, size, fill=(24, 14, 10), outline=(214, 120, 50), fg=WHITE,
         spacing=1.5, dot=False, accent=None):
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


def header(img, shot):
    if shot not in HEADER:
        return
    sub, chip = HEADER[shot]
    pill(img, W / 2, 178, "BOXER ROULETTE · TYSON", 21)
    pill(img, W / 2, 218, sub, 19, dot=True)
    if chip:
        pill(img, W / 2, 258, chip, 15, fill=(10, 10, 10), outline=(200, 110, 45))


def caption_groups(words, maxw=3, maxchars=17):
    groups, cur = [], []
    for w in words:
        if cur and (len(cur) >= maxw or sum(len(x["w"]) + 1 for x in cur) + len(w["w"]) > maxchars):
            groups.append(cur)
            cur = []
        cur.append(w)
        if w["w"][-1] in ".!?:":
            groups.append(cur)
            cur = []
    if cur:
        groups.append(cur)
    return groups


def captions(img, words, t, y=905, size=66):
    groups = caption_groups(words)
    active = None
    for g in groups:
        if g[0]["t0"] <= t < g[-1]["t1"] + 0.25:
            active = g
    if not active:
        return
    shown = [w for w in active if w["t0"] <= t]
    if not shown:
        return
    d = ImageDraw.Draw(img)
    parts = [(w["w"].upper(), w) for w in shown]
    # Schriftgröße so wählen, dass die ganze Gruppe ins Bild passt
    full = [w["w"].upper() for w in active]
    while size > 30:
        f = font("anton", size)
        sp = d.textlength(" ", font=f)
        if sum(d.textlength(p, font=f) for p in full) + sp * (len(full) - 1) <= W - 70:
            break
        size -= 2
    f = font("anton", size)
    sp = d.textlength(" ", font=f)
    total = sum(d.textlength(p, font=f) for p, _ in parts) + sp * (len(parts) - 1)
    x = W / 2 - total / 2
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    for p, w in parts:
        age = t - w["t0"]
        sc = 1.0 + 0.1 * max(0.0, 1 - age / 0.12)
        col = RED if w["red"] else WHITE
        if sc > 1.001:
            fs = font("anton", int(size * sc))
            pw = d.textlength(p, font=fs)
            pw0 = d.textlength(p, font=f)
            ld.text((x - (pw - pw0) / 2, y - (size * sc - size) / 2), p, font=fs, fill=col,
                    stroke_width=6, stroke_fill=(10, 10, 10))
        else:
            ld.text((x, y), p, font=f, fill=col, stroke_width=6, stroke_fill=(10, 10, 10))
        x += d.textlength(p, font=f) + sp
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sh.paste((0, 0, 0, 150), mask=layer.split()[3])
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6)), (3, 5))
    img.alpha_composite(layer)


def stamp(img, s, cx, cy, t_age, size=40, angle=6):
    if t_age < 0:
        return
    k = min(1.0, t_age / 0.1)
    scale = 1.6 - 0.6 * k
    f = font("mont", int(size))
    tmp = Image.new("RGBA", (W, 220), (0, 0, 0, 0))
    d = ImageDraw.Draw(tmp)
    tw = text_w(d, s, f, 2)
    bw, bh = tw + 50, size + 34
    x0, y0 = (W - bw) / 2, (220 - bh) / 2
    d.rounded_rectangle([x0, y0, x0 + bw, y0 + bh], radius=8, fill=(20, 0, 0, 200), outline=RED, width=5)
    draw_spaced(d, (x0 + 25, y0 + 9), s, f, RED, 2)
    tmp = tmp.rotate(angle, resample=Image.BICUBIC, expand=False)
    tmp = tmp.resize((int(W * scale), int(220 * scale)), Image.BICUBIC)
    if k < 1:
        a = tmp.split()[3].point(lambda v: int(v * k))
        tmp.putalpha(a)
    img.alpha_composite(tmp, (int(cx - tmp.width / 2), int(cy - tmp.height / 2)))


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


def flash(img, amount, color=(255, 255, 255)):
    if amount <= 0:
        return
    img.alpha_composite(Image.new("RGBA", img.size, color + (int(255 * min(1, amount)),)))


def glitch(img, amount):
    if amount <= 0:
        return img
    r, g, b, a = img.split()
    o = int(10 * amount)
    r = ImageChops.offset(r, -o, 0)
    b = ImageChops.offset(b, o, 0)
    return Image.merge("RGBA", (r, g, b, a))


def fact_box(img, head, body, age):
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
    # Warnstreifen-Rahmen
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
        # Zahlen gelb
        x = W / 2 - lw / 2
        for word in ln.split(" "):
            col = YEL if any(c.isdigit() for c in word) else WHITE
            d.text((x, y), word, font=fb, fill=col)
            x += d.textlength(word + " ", font=fb)
        y += 58
    # Kopf-Chip
    fh = font("mont", 17)
    hw = text_w(d, head, fh, 2) + 30
    d.rounded_rectangle([W / 2 - hw / 2, y0 - 44, W / 2 + hw / 2, y0 - 12], radius=6, fill=(12, 12, 12, 255),
                        outline=(255, 200, 30), width=2)
    draw_spaced(d, (W / 2 - hw / 2 + 15, y0 - 39), head, fh, YEL, 2)
    layer = layer.resize((int(W * sc), int(330 * sc)), Image.BICUBIC)
    img.alpha_composite(layer, (int(W / 2 - layer.width / 2), int(770 - layer.height / 2)))


def counter(img, label, value, age):
    if age < 0:
        return
    d = ImageDraw.Draw(img)
    f = font("anton", 58)
    fl = font("mont", 17)
    s = f"{value}"
    bw = 260
    x0, y0 = W / 2 - bw / 2, 300
    d.rounded_rectangle([x0, y0, x0 + bw, y0 + 86], radius=12, fill=(14, 14, 14, 240))
    # Boxhandschuh-Icon (stilisiert)
    d.ellipse([x0 + 18, y0 + 18, x0 + 62, y0 + 66], fill=RED)
    d.rectangle([x0 + 26, y0 + 60, x0 + 54, y0 + 74], fill=(240, 240, 240))
    tw = d.textlength(s, font=f)
    d.text((x0 + bw - 24 - tw, y0 + 6), s, font=f, fill=WHITE)
    lw = text_w(d, label, fl, 2)
    lx = W / 2 - (lw + 24) / 2
    d.rounded_rectangle([lx, y0 + 94, lx + lw + 24, y0 + 124], radius=5, fill=(14, 14, 14, 230))
    draw_spaced(d, (lx + 12, y0 + 98), label, fl, WHITE, 2)


# ------------------------------------------------------------------ Shots
def roulette_overlay(img, i, t):
    d = ImageDraw.Draw(img)
    # Titel (blendet beim Zoom aus)
    alpha = int(255 * max(0.0, min(1.0, 1 - (i - C.ROLL - 4) / 10)))
    f = font("mont", 56)
    a, b = "Boxer ", "ROULETTE"
    wa, wb = d.textlength(a, font=f), d.textlength(b, font=f)
    x = W / 2 - (wa + wb) / 2
    if alpha > 0:
        lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ld = ImageDraw.Draw(lay)
        for s, col, xx in ((a, WHITE, x), (b, RED, x + wa)):
            ld.text((xx, 96), s, font=f, fill=col, stroke_width=3, stroke_fill=(20, 0, 0))
        lay.putalpha(lay.split()[3].point(lambda v: v * alpha // 255))
        img.alpha_composite(lay)
    # Zeigerlinie
    if i <= C.ROLL + 6:
        d.rectangle([W / 2 - 3, 300, W / 2 + 3, 905], fill=(255, 200, 30))
        d.ellipse([W / 2 - 9, 290, W / 2 + 9, 308], fill=(255, 200, 30))
    # Stempel bei ausgebrochenen Zellen
    x = C.roulette_x(min(i, C.ROLL))
    near = round(x / C.PITCH)
    if abs(x - near * C.PITCH) < C.PITCH * 0.3 and C.CELLS[near][1]:
        # Beginn dieses Durchgangs finden
        j = i
        while j > 0 and abs(C.roulette_x(min(j - 1, C.ROLL)) - near * C.PITCH) < C.PITCH * 0.3:
            j -= 1
        stamp(img, "AUSGEBROCHEN", W / 2, 1000, (i - j) / C.FPS, size=38)


def reveal_overlay(img, i, t, info):
    d = ImageDraw.Draw(img)
    f = font("mont", 78)
    a, b = "MIKE ", "TYSON"
    wa, wb = d.textlength(a, font=f), d.textlength(b, font=f)
    k = min(1.0, t / 0.15)
    x = W / 2 - (wa + wb) / 2
    y = 780 - 20 * (1 - k)
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    for s, col, xx in ((a, WHITE, x), (b, RED, x + wa)):
        ld.text((xx, y), s, font=f, fill=col, stroke_width=4, stroke_fill=(15, 0, 0))
    lay.putalpha(lay.split()[3].point(lambda v: int(v * k)))
    img.alpha_composite(lay)
    t_aus = C.word_time(info, "Aus", 1.0)
    if t >= t_aus:
        fs = font("mont", 27)
        s1, s2 = "AUS ", "BROOKLYN"
        w1, w2 = text_w(d, s1, fs, 6), text_w(d, s2, fs, 6)
        x = W / 2 - (w1 + w2) / 2
        draw_spaced(d, (x, 880), s1, fs, WHITE, 6, 2, (10, 0, 0))
        draw_spaced(d, (x + w1, 880), s2, fs, YEL, 6, 2, (10, 0, 0))


def process(args):
    g, shot, i, info, src, dst = args
    if os.path.exists(dst):
        return
    t = i / C.FPS
    img = Image.open(src).convert("RGB").resize((W, H), Image.LANCZOS).convert("RGBA")
    tg = info["f0"] / C.FPS
    words = [dict(w, t0=w["t0"] - tg, t1=w["t1"] - tg) for w in info["words"]]
    r = random.Random(g)
    if shot in ("roulette", "reveal", "outro"):
        if r.random() < (0.09 if shot != "outro" else 0.05) or (shot == "roulette" and i in (2, 3)):
            lightning(img, g, r.uniform(0.6, 1.0))
            flash(img, 0.12, (255, 60, 60))
    if shot == "roulette":
        roulette_overlay(img, i, t)
        n = info["f1"] - info["f0"]
        flash(img, max(0, (i - (n - 4)) / 4) * 0.9)
    elif shot == "reveal":
        reveal_overlay(img, i, t, info)
        cw = [w for w in words if w["t0"] >= C.word_time(info, "Du", 2.0) - 0.01]
        captions(img, cw, t, y=960, size=58)
    elif shot == "outro":
        d = ImageDraw.Draw(img)
        f = font("mont", 56)
        a, b = "Boxer ", "ROULETTE"
        wa, wb = d.textlength(a, font=f), d.textlength(b, font=f)
        x = W / 2 - (wa + wb) / 2
        for s, col, xx in ((a, WHITE, x), (b, RED, x + wa)):
            d.text((xx, 96), s, font=f, fill=col, stroke_width=3, stroke_fill=(20, 0, 0))
        captions(img, words, t)
    else:
        header(img, shot)
        captions(img, words, t)
        if shot in FACTS:
            head, body, word = FACTS[shot]
            fact_box(img, head, body, t - C.word_time(info, word, 1.0))
        if shot == "debut":
            t0 = C.word_time(info, "Fünfzehn", 2.0)
            v = int(min(15, max(0, (t - t0) / 1.2 * 15)))
            counter(img, "K.O.-SIEGE 1985", v, t - t0 + 0.4)
        if shot in STAMPS:
            s, word = STAMPS[shot]
            stamp(img, s, W / 2, 560, t - C.word_time(info, word, 4.0), size=40, angle=-5)
    # Glitch am Shotanfang von Reveal / bei Stempeln
    if shot == "reveal" and i < 6:
        img = glitch(img, 1 - i / 6)
    if shot == "roulette" and i > (info["f1"] - info["f0"]) - 3:
        img = glitch(img, 0.8)
    img.convert("RGB").save(dst, compress_level=1)


def main():
    work, src, dst = sys.argv[1:4]
    fonts = os.environ.get("FONTS_DIR", os.path.join(work, "fonts"))
    FONTS.update({"anton": os.path.join(fonts, "Anton.ttf"), "mont": os.path.join(fonts, "Mont800.ttf")})
    os.makedirs(dst, exist_ok=True)
    tl = C.load_timeline(work)
    jobs = []
    for info in tl["shots"]:
        for i in range(info["f1"] - info["f0"]):
            g = info["f0"] + i
            s = os.path.join(src, f"f{g:05d}.png")
            if os.path.exists(s):
                jobs.append((g, info["shot"], i, info, s, os.path.join(dst, f"f{g:05d}.png")))
    with Pool(int(os.environ.get("JOBS", "4")), initializer=FONTS.update,
              initargs=(dict(FONTS),)) as p:
        p.map(process, jobs, chunksize=8)
    print(f"{len(jobs)} Frames beschriftet")


if __name__ == "__main__":
    main()
