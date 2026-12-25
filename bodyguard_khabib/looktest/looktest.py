"""Look-Test für „Dein Bodyguard für einen Tag“: Küche am Morgen, Khabib als Bodyguard.

  python looktest.py <out_dir> [--still]

Vergleich: altes flaches Bild vs. neuer Look (Licht, Schatten, Randlicht, Tiefe, Partikel,
Idle-Animationen: Atmen, Blinzeln, Blickwechsel, Dampf, Staub, Kamerafahrt mit Parallaxe).
"""
import importlib.util
import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = "/home/user/tiktok-"


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


KC = _load("kassecompose", os.path.join(ROOT, "kasse_mcgregor_khabib", "compose.py"))
C, P = KC.C, KC.P
C.WORK = "/tmp/claude-0/s/901690682482/scratchpad/gcm"
W, H, FPS = 720, 1280, 30
OUT = P.OUT
font = C.font
KH = dict(KC.KH, extras=tuple(KC.KH.get("extras", ())) + ("shades",), name="kh_sh")
DU = dict(KC.DU, name="du")
LIGHT = (255, 214, 150)


def lerp(a, b, k):
    return a + (b - a) * k


# ------------------------------------------------------------------ Küche (Welt 1100 x 1500)
WW, WH = 1100, 1500
FLOOR = 1180


def room(t, flat=False):
    im = Image.new("RGBA", (WW, WH), (238, 214, 186, 255))
    d = ImageDraw.Draw(im)
    # Wand: warmer Putz mit Leiste
    d.rectangle([0, 0, WW, FLOOR], fill=(236, 212, 180))
    for y in range(0, FLOOR, 6):
        k = y / FLOOR
        d.line([(0, y), (WW, y)], fill=(int(lerp(232, 214, k)), int(lerp(206, 186, k)), int(lerp(172, 150, k))))
    d.rectangle([0, 700, WW, 716], fill=(190, 150, 110), outline=OUT, width=3)
    # Fliesenspiegel hinter der Küchenzeile
    for y in range(430, 640, 42):
        for x in range(560, WW, 42):
            d.rectangle([x, y, x + 42, y + 42], fill=(222, 236, 238), outline=(196, 210, 214), width=2)
    # Fenster mit Morgenhimmel
    wx0, wy0, wx1, wy1 = 120, 200, 470, 620
    for y in range(wy0, wy1):
        k = (y - wy0) / (wy1 - wy0)
        d.line([(wx0, y), (wx1, y)], fill=(int(lerp(255, 255, k)), int(lerp(196, 232, k)), int(lerp(140, 200, k))))
    d.ellipse([300, 420, 420, 540], fill=(255, 246, 210))
    # Dächer draußen
    for i, (x, hh, col) in enumerate(((120, 120, (176, 120, 110)), (220, 160, (150, 110, 120)),
                                      (330, 100, (170, 130, 120)))):
        d.rectangle([x, wy1 - hh, x + 110, wy1], fill=col)
        d.polygon([(x - 6, wy1 - hh), (x + 55, wy1 - hh - 50), (x + 116, wy1 - hh)], fill=(130, 70, 60))
        for k in range(2):
            d.rectangle([x + 20 + k * 45, wy1 - hh + 30, x + 45 + k * 45, wy1 - hh + 60], fill=(255, 230, 150))
    d.rectangle([wx0, wy0, wx1, wy1], outline=(250, 246, 240), width=22)
    d.line([((wx0 + wx1) / 2, wy0), ((wx0 + wx1) / 2, wy1)], fill=(250, 246, 240), width=14)
    d.rectangle([wx0 - 14, wy0 - 14, wx1 + 14, wy1 + 14], outline=OUT, width=4)
    d.rectangle([wx0 - 30, wy1 + 8, wx1 + 30, wy1 + 30], fill=(250, 246, 240), outline=OUT, width=3)
    # Pflanze auf der Fensterbank (wippt leicht)
    sw = 0 if flat else math.sin(t * 1.3) * 3
    d.rounded_rectangle([400, wy1 - 50, 450, wy1 + 8], radius=6, fill=(200, 100, 70), outline=OUT, width=3)
    for k in range(5):
        a = -1.2 + k * 0.6
        d.ellipse([425 + math.cos(a) * 40 + sw - 18, wy1 - 70 + math.sin(a) * 30 - 10,
                   425 + math.cos(a) * 40 + sw + 18, wy1 - 70 + math.sin(a) * 30 + 10], fill=(80, 150, 80),
                  outline=OUT, width=2)
    # Gardinen
    for side, x in ((-1, wx0 - 40), (1, wx1 + 40)):
        sway = 0 if flat else math.sin(t * 1.6 + side) * 6
        pts = [(x - 40, 170), (x + 40, 170), (x + 40 + sway, 680), (x - 40 + sway * 0.6, 680)]
        d.polygon(pts, fill=(250, 240, 220), outline=OUT)
        d.line(pts + [pts[0]], fill=OUT, width=3)
        for k in range(3):
            xx = x - 25 + k * 25
            d.line([(xx, 180), (xx + sway * 0.8, 670)], fill=(226, 212, 190), width=4)
    d.rectangle([wx0 - 100, 160, wx1 + 100, 176], fill=(150, 110, 80), outline=OUT, width=3)
    # Küchenzeile rechts
    d.rectangle([560, 640, WW, FLOOR], fill=(110, 150, 150), outline=OUT, width=5)
    d.rectangle([550, 628, WW, 652], fill=(240, 236, 228), outline=OUT, width=4)
    for x in range(580, WW, 170):
        d.rounded_rectangle([x, 690, x + 150, 1150], radius=8, fill=(124, 166, 166), outline=OUT, width=3)
        d.rounded_rectangle([x + 60, 720, x + 90, 732], radius=4, fill=(220, 220, 220), outline=OUT, width=2)
    # Hängeschränke
    for x in range(560, WW, 180):
        d.rounded_rectangle([x, 120, x + 170, 380], radius=8, fill=(124, 166, 166), outline=OUT, width=4)
        d.rounded_rectangle([x + 70, 340, x + 100, 352], radius=4, fill=(220, 220, 220), outline=OUT, width=2)
    # Kaffeemaschine + Uhr
    d.rounded_rectangle([880, 520, 990, 630], radius=10, fill=(50, 50, 56), outline=OUT, width=4)
    d.rectangle([905, 560, 965, 600], fill=(30, 30, 34))
    d.ellipse([600, 30, 700, 130], fill=(250, 250, 250), outline=OUT, width=5)
    a = t * 0.5 * (0 if flat else 1) - math.pi / 2 + 1.2
    d.line([(650, 80), (650 + 36 * math.cos(a), 80 + 36 * math.sin(a))], fill=OUT, width=4)
    d.line([(650, 80), (650 + 22 * math.cos(-1.9), 80 + 22 * math.sin(-1.9))], fill=OUT, width=5)
    # Boden: Holzdielen
    for y in range(FLOOR, WH, 46):
        for x in range(-200, WW, 260):
            xx = x + (130 if (y // 46) % 2 else 0)
            c = (176, 122, 80) if ((xx // 260) + y // 46) % 2 else (186, 132, 88)
            d.rectangle([xx, y, xx + 258, y + 44], fill=c)
            d.line([(xx, y), (xx + 258, y)], fill=(150, 100, 64), width=2)
    d.line([(0, FLOOR), (WW, FLOOR)], fill=OUT, width=5)
    return im


def chair():
    im = Image.new("RGBA", (WW, WH), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([150, 760, 186, 1290], radius=8, fill=(150, 100, 64), outline=OUT, width=4)
    d.rounded_rectangle([150, 1070, 400, 1100], radius=8, fill=(170, 116, 74), outline=OUT, width=4)
    for x in (170, 370):
        d.rectangle([x, 1100, x + 22, 1290], fill=(150, 100, 64), outline=OUT, width=3)
    return im


def table(flat=False):
    im = Image.new("RGBA", (WW, WH), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([120, 1010, 600, 1040], fill=(196, 140, 92), outline=OUT, width=5)
    for x in (150, 550):
        d.rectangle([x, 1040, x + 26, 1300], fill=(170, 116, 74), outline=OUT, width=4)
    # Teller, Brot, Tasse
    d.ellipse([200, 990, 330, 1022], fill=(250, 250, 250), outline=OUT, width=3)
    d.rounded_rectangle([225, 978, 305, 1004], radius=10, fill=(214, 160, 90), outline=OUT, width=3)
    d.rounded_rectangle([232, 974, 298, 986], radius=6, fill=(110, 60, 30))
    d.rounded_rectangle([420, 950, 480, 1012], radius=10, fill=(220, 60, 60), outline=OUT, width=4)
    d.arc([465, 965, 500, 1000], 270, 90, fill=OUT, width=6)
    return im


# ------------------------------------------------------------------ Look-Bausteine
def char_layer(sp, pose, x, y, h):
    lay = Image.new("RGBA", (WW, WH), (0, 0, 0, 0))
    hands = KC.put(lay, sp, pose, x, y, h)
    return lay, hands


def shade_char(lay, light_dir=(-1, -0.4)):
    """Randlicht von der Fensterseite + leichte Abdunklung nach unten (Ambient Occlusion)."""
    a = lay.split()[3]
    dx, dy = int(light_dir[0] * 7), int(light_dir[1] * 7)
    sh = ImageChops.offset(a, -dx, -dy)
    inner = a.filter(ImageFilter.MinFilter(7))
    rim = ImageChops.multiply(ImageChops.subtract(inner, ImageChops.offset(inner, -dx, -dy)), inner)
    rim = rim.filter(ImageFilter.GaussianBlur(1.2))
    rim = ImageChops.multiply(rim, inner)
    rim_l = Image.new("RGBA", lay.size, (255, 236, 200, 0))
    rim_l.putalpha(rim.point(lambda v: int(v * 0.55)))
    out = lay.copy()
    # vertikaler Verlauf: unten etwas dunkler
    bbox = a.getbbox()
    if bbox:
        g = Image.new("L", lay.size, 0)
        gd = ImageDraw.Draw(g)
        y0, y1 = bbox[1], bbox[3]
        for y in range(y0, y1, 4):
            k = (y - y0) / max(1, y1 - y0)
            gd.rectangle([0, y, lay.width, y + 4], fill=int(70 * max(0, k - 0.45) / 0.55))
        dark = Image.new("RGBA", lay.size, (40, 24, 40, 0))
        dark.putalpha(ImageChops.multiply(g, a))
        out.alpha_composite(dark)
    out.alpha_composite(rim_l)
    return out


def drop_shadow(world, lay, y_floor, strength=0.45):
    """Weicher Bodenschatten (vom Fenster weg nach rechts gezogen) + dunkler Kontaktschatten."""
    a = lay.split()[3]
    bbox = a.getbbox()
    if not bbox:
        return
    w = bbox[2] - bbox[0]
    cx = (bbox[0] + bbox[2]) / 2
    sh = Image.new("L", world.size, 0)
    d = ImageDraw.Draw(sh)
    d.ellipse([cx - w * 0.35, y_floor - 16, cx + w * 0.35 + 170, y_floor + 26], fill=int(200 * strength))
    d.ellipse([cx - w * 0.32, y_floor - 9, cx + w * 0.32, y_floor + 11], fill=int(330 * strength))
    sh = sh.filter(ImageFilter.GaussianBlur(9))
    col = Image.new("RGBA", world.size, (60, 30, 40, 0))
    col.putalpha(sh)
    world.alpha_composite(col)


def light_beam(img, t):
    lay = Image.new("L", img.size, 0)
    d = ImageDraw.Draw(lay)
    d.polygon([(130, 210), (460, 210), (900, 1400), (260, 1400)], fill=46)
    lay = lay.filter(ImageFilter.GaussianBlur(40))
    col = Image.new("RGBA", img.size, LIGHT + (0,))
    col.putalpha(lay)
    img.alpha_composite(col)


def dust(img, t, n=46):
    d = ImageDraw.Draw(img)
    for i in range(n):
        r = random.Random(i)
        bx, by = r.uniform(180, 850), r.uniform(250, 1350)
        x = bx + math.sin(t * 0.6 + i) * 18 + t * 6
        y = by + math.cos(t * 0.4 + i * 1.7) * 14 - t * 9
        # nur im Lichtkegel
        k = (y - 210) / 1190
        xl, xr = lerp(130, 260, k), lerp(460, 900, k)
        if not (xl < x < xr):
            continue
        s = r.uniform(1.2, 3.2)
        a = int(150 * (0.5 + 0.5 * math.sin(t * 2 + i)))
        d.ellipse([x - s, y - s, x + s, y + s], fill=(255, 246, 220, a))


def steam(img, t, x, y):
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for k in range(3):
        ph = (t * 0.7 + k / 3) % 1.0
        yy = y - ph * 120
        xx = x + math.sin(ph * 6 + k) * 12
        r = 10 + ph * 16
        d.ellipse([xx - r, yy - r, xx + r, yy + r], fill=(255, 255, 255, int(120 * (1 - ph))))
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(5)))


def grade(img, seed):
    a = np.asarray(img.convert("RGB")).astype(np.float32) / 255
    # Bloom
    bright = np.clip((a - 0.82) * 4, 0, 1)
    bl = np.asarray(Image.fromarray((bright * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(18))) / 255
    a = 1 - (1 - a) * (1 - bl * 0.18)
    # warme Lichter, kühlere Schatten
    lum = a.mean(axis=2, keepdims=True)
    a = a + (np.array([0.035, 0.012, -0.03]) * lum + np.array([-0.01, 0.0, 0.025]) * (1 - lum))
    # Kontrast-S-Kurve
    a = np.clip(a, 0, 1)
    a = a + 0.16 * (a - 0.5) * (1 - np.abs(a - 0.5) * 2)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
    a = a * (1 - 0.38 * np.clip(r - 0.6, 0, 1) ** 1.4)[..., None]
    rng = np.random.default_rng(seed)
    a = a + rng.normal(0, 0.008, (H, W, 1)).astype(np.float32)
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))


# ------------------------------------------------------------------ Szene
def poses(t):
    blink_kh = (t % 3.7) < 0.12
    blink_du = ((t + 1.3) % 2.9) < 0.12
    breath = math.sin(t * 2.4)
    gz = (1, 0) if (t % 4) < 2.2 else (1, 0.35)
    kh = dict(blink=blink_kh, gaze=gz, mouth="flat", brows="angry", bob=0.6 + 0.6 * breath,
              la=(40, -120), ra=(40, -120), head_dy=0.4 * breath)
    chew = (t * 4) % 1 < 0.5
    du = dict(sit=True, blink=blink_du, gaze=(1, -0.2) if (t % 3) < 1.8 else (0, 0),
              mouth="o" if chew else "flat", bob=0.4 * math.sin(t * 2.4 + 1),
              ra=(60 + 8 * math.sin(t * 4), -70), la=(20, -40))
    return kh, du


def scene(t, flat=False):
    world = room(t, flat)
    kh_p, du_p = poses(0.0 if flat else t)
    hk = 640 * 1.78 / 1.8 * 1.05
    hd = 640 * 1.78 / 1.8 * 0.95
    du_lay, _ = char_layer(DU, du_p, 300, 1075, hd)
    kh_lay, _ = char_layer(KH, kh_p, 690, FLOOR + 40, hk)
    if flat:
        world.alpha_composite(kh_lay)
        world.alpha_composite(chair())
        world.alpha_composite(du_lay)
        world.alpha_composite(table())
        return world, None
    bg = world.filter(ImageFilter.GaussianBlur(0.9))   # Tiefe: Hintergrund leicht weich
    light_beam(bg, t)
    drop_shadow(bg, kh_lay, FLOOR + 40)
    drop_shadow(bg, table(), 1300, 0.35)
    fg = Image.new("RGBA", world.size, (0, 0, 0, 0))
    fg.alpha_composite(shade_char(kh_lay))
    fg.alpha_composite(shade_char(chair(), (-1, -1)))
    fg.alpha_composite(shade_char(du_lay))
    tb = table()
    fg.alpha_composite(shade_char(tb, (-1, -1)))
    return bg, fg


def render(t, flat=False):
    bg, fg = scene(t, flat)
    if flat:
        img = bg.crop((160, 160, 160 + W, 160 + H))
        return KC.grade(img, 1)
    # Kamerafahrt: langsamer Push-in, Hintergrund mit Parallaxe
    z = 1.0 + 0.05 * (t / 4)
    pan = 14 * math.sin(t * 0.5)
    out = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    for lay, par in ((bg, 0.6), (fg, 1.0)):
        zz = 1 + (z - 1) * par
        cx, cy = 160 + W / 2 + pan * par, 160 + H / 2
        ww, hh = W / zz, H / zz
        v = lay.transform((W, H), Image.AFFINE, (1 / zz, 0, cx - ww / 2, 0, 1 / zz, cy - hh / 2),
                          resample=Image.BICUBIC)
        out.alpha_composite(v)
    dust(out, t)
    steam(out, t, 450 - 160 + pan * 0.4, 930 - 160)
    return grade(out, int(t * 30))


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    if "--still" in sys.argv:
        a = render(0.0, flat=True)
        b = render(1.0)
        both = Image.new("RGB", (W * 2 + 20, H), (255, 255, 255))
        both.paste(a, (0, 0))
        both.paste(b, (W + 20, 0))
        both.save(os.path.join(out, "vergleich.jpg"), quality=90)
        return
    for i in range(int(4 * FPS)):
        render(i / FPS).save(os.path.join(out, f"f{i:05d}.png"))


if __name__ == "__main__":
    main()
