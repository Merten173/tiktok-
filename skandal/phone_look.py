"""Handy-Look für Skandal-Videos: Die Geschichte läuft auf einem Smartphone-Bildschirm ab.

Bausteine: phone_frame(), lock_screen(), notif(), news_card(), chart_card(), balance().
Testbild:  python phone_look.py <fonts-dir> <out.jpg>
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, HH = 1080, 1920
PW, PH = 900, 1780           # Telefon außen
SW, SH = 856, 1736           # Bildschirm
FONTS = None


def font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, {"anton": "Anton.ttf", "mont": "Mont800.ttf"}[name]), size)


def backdrop(T=0.0, col=(120, 20, 40)):
    """Unscharfer, farbiger Hintergrund hinter dem Telefon."""
    yy, xx = np.mgrid[0:HH, 0:W].astype(np.float32)
    a = np.zeros((HH, W, 3), np.float32)
    for cx, cy, r, c in ((240 + 60 * math.sin(T * 0.7), 400, 700, col), (880, 1500 + 80 * math.cos(T * 0.5), 800,
                                                                          (30, 30, 90))):
        d = np.exp(-(((xx - cx) ** 2 + (yy - cy) ** 2) / (r * r)))
        a += d[..., None] * np.array(c, np.float32)
    a += 10
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")


def wallpaper(col_top=(40, 18, 70), col_bot=(150, 20, 50)):
    im = Image.new("RGBA", (SW, SH))
    d = ImageDraw.Draw(im)
    for y in range(SH):
        t = y / SH
        d.line([(0, y), (SW, y)], fill=tuple(int(a + (b - a) * t) for a, b in zip(col_top, col_bot)))
    g = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))
    ImageDraw.Draw(g).ellipse([-200, 900, 700, 1800], fill=(255, 80, 90, 90))
    return Image.alpha_composite(im, g.filter(ImageFilter.GaussianBlur(120)))


def status_bar(scr, dark=False, clock="03:12"):
    d = ImageDraw.Draw(scr)
    c = (20, 20, 24) if dark else (255, 255, 255)
    f = font("mont", 34)
    d.text((70, 30), clock, font=f, fill=c)
    # Insel
    d.rounded_rectangle([SW / 2 - 110, 22, SW / 2 + 110, 82], radius=30, fill=(0, 0, 0))
    # Akku / Netz
    for i in range(4):
        d.rectangle([SW - 230 + i * 14, 62 - i * 8, SW - 222 + i * 14, 66], fill=c)
    d.rounded_rectangle([SW - 150, 38, SW - 84, 68], radius=8, outline=c, width=3)
    d.rounded_rectangle([SW - 145, 43, SW - 110, 63], radius=4, fill=c)


def phone_frame(screen, tilt=0.0, scale=1.0):
    """Setzt einen Bildschirm (SW x SH) in ein Telefon und gibt ein RGBA-Bild PW x PH zurück."""
    ph = Image.new("RGBA", (PW + 60, PH + 60), (0, 0, 0, 0))
    sh = Image.new("RGBA", ph.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([30, 50, PW + 30, PH + 50], radius=120, fill=(0, 0, 0, 170))
    ph.alpha_composite(sh.filter(ImageFilter.GaussianBlur(26)))
    d = ImageDraw.Draw(ph)
    d.rounded_rectangle([30, 30, PW + 30, PH + 30], radius=120, fill=(70, 72, 80))
    d.rounded_rectangle([34, 34, PW + 26, PH + 26], radius=116, fill=(16, 16, 20))
    m = Image.new("L", (SW, SH), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, SW - 1, SH - 1], radius=96, fill=255)
    ph.paste(screen, (52, 52), m)
    # Glanz
    gl = Image.new("RGBA", ph.size, (0, 0, 0, 0))
    ImageDraw.Draw(gl).polygon([(60, 60), (520, 60), (60, 900)], fill=(255, 255, 255, 14))
    ph.alpha_composite(gl)
    if scale != 1.0:
        ph = ph.resize((int(ph.width * scale), int(ph.height * scale)), Image.LANCZOS)
    if tilt:
        ph = ph.rotate(tilt, expand=True, resample=Image.BICUBIC)
    return ph


def app_icon(kind, s=78):
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    bg = {"blut": (40, 150, 210), "boerse": (20, 150, 80), "news": (30, 30, 36), "mail": (40, 110, 230),
          "bank": (110, 60, 200), "alarm": (230, 120, 20)}[kind]
    d.rounded_rectangle([0, 0, s - 1, s - 1], radius=s // 4, fill=bg)
    c = (255, 255, 255)
    k = s / 78
    if kind == "blut":
        d.rounded_rectangle([30 * k, 10 * k, 48 * k, 66 * k], radius=int(9 * k), outline=c, width=int(5 * k))
        d.rectangle([33 * k, 40 * k, 45 * k, 60 * k], fill=c)
        d.line([(24 * k, 12 * k), (54 * k, 12 * k)], fill=c, width=int(5 * k))
    elif kind == "boerse":
        d.line([(14 * k, 58 * k), (32 * k, 40 * k), (44 * k, 50 * k), (64 * k, 22 * k)], fill=c, width=int(7 * k))
    elif kind == "news":
        d.text((18 * k, 8 * k), "N", font=font("anton", int(52 * k)), fill=c)
    elif kind == "mail":
        d.rectangle([14 * k, 22 * k, 64 * k, 56 * k], outline=c, width=int(5 * k))
        d.line([(14 * k, 22 * k), (39 * k, 42 * k), (64 * k, 22 * k)], fill=c, width=int(5 * k))
    elif kind == "bank":
        d.text((22 * k, 6 * k), "$", font=font("anton", int(56 * k)), fill=c)
    else:
        d.text((30 * k, 4 * k), "!", font=font("anton", int(58 * k)), fill=c)
    return im


def wrap(d, text, f, maxw):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) > maxw and cur:
            lines.append(cur)
            cur = w
        else:
            cur = t
    lines.append(cur)
    return lines


def notif(kind, app, title, body, when="jetzt", w=SW - 60, hot=False):
    """Mitteilungs-Karte im Milchglas-Look."""
    fb, ft, fs = font("mont", 32), font("mont", 38), font("mont", 26)
    tmp = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    lines = wrap(tmp, body, fb, w - 170)
    h = 150 + 42 * len(lines)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=40, fill=(255, 245, 245, 230) if hot else (245, 245, 250, 215))
    if hot:
        d.rounded_rectangle([0, 0, w - 1, h - 1], radius=40, outline=(230, 30, 40), width=6)
    im.alpha_composite(app_icon(kind), (28, 30))
    d.text((128, 30), app.upper(), font=fs, fill=(110, 110, 120))
    d.text((w - 30 - d.textlength(when, font=fs), 30), when, font=fs, fill=(110, 110, 120))
    d.text((128, 64), title, font=ft, fill=(230, 30, 40) if hot else (20, 20, 24))
    for i, ln in enumerate(lines):
        d.text((128, 116 + i * 42), ln, font=fb, fill=(40, 40, 48))
    return im


def lock_screen(cards, clock="03:12", date="Dienstag, 14. Oktober"):
    scr = wallpaper()
    d = ImageDraw.Draw(scr)
    f = font("mont", 40)
    d.text((SW / 2 - d.textlength(date, font=f) / 2, 150), date, font=f, fill=(255, 255, 255, 230))
    fc = font("anton", 230)
    d.text((SW / 2 - d.textlength(clock, font=fc) / 2, 190), clock, font=fc, fill=(255, 255, 255))
    status_bar(scr, clock="")
    y = 560
    for c in cards:
        scr.alpha_composite(c, (30, y))
        y += c.height + 20
    return scr


def counter_text(v, unit="$"):
    s = f"{int(v):,}".replace(",", ".")
    return f"{s} {unit}"


def news_card(headline, sub, portrait=None, value=None, value_col=(20, 160, 80)):
    """Nachrichten-App: Schlagzeile + Bild + großer Wert."""
    scr = Image.new("RGBA", (SW, SH), (246, 246, 248))
    status_bar(scr, dark=True, clock="09:41")
    d = ImageDraw.Draw(scr)
    d.text((50, 120), "NACHRICHTEN", font=font("anton", 64), fill=(20, 20, 24))
    d.text((50, 200), "NACHGESTELLT · PARODIE", font=font("mont", 26), fill=(150, 150, 160))
    d.rounded_rectangle([40, 260, SW - 40, 900], radius=36, fill=(30, 30, 40))
    if portrait is not None:
        p = portrait
        k = 620 / p.height
        p = p.resize((int(p.width * k), 620), Image.LANCZOS)
        m = Image.new("L", (SW - 80, 640), 0)
        ImageDraw.Draw(m).rounded_rectangle([0, 0, SW - 81, 639], radius=36, fill=255)
        tile = Image.new("RGBA", (SW - 80, 640), (232, 222, 210))
        tile.alpha_composite(p, ((SW - 80 - p.width) // 2, 20))
        scr.paste(tile, (40, 260), m)
    fh = font("anton", 76)
    y = 930
    for ln in wrap(d, headline, fh, SW - 100):
        d.text((50, y), ln, font=fh, fill=(20, 20, 24))
        y += 88
    fs = font("mont", 34)
    for ln in wrap(d, sub, fs, SW - 100):
        d.text((50, y + 10), ln, font=fs, fill=(90, 90, 100))
        y += 46
    if value is not None:
        fv = font("anton", 104)
        t = counter_text(value)
        while d.textlength(t, font=fv) > SW - 100:
            fv = font("anton", fv.size - 4)
        d.rounded_rectangle([40, y + 40, SW - 40, y + 210], radius=30, fill=(232, 248, 238) if value_col[1] > 100
                            else (252, 232, 232))
        d.text((SW / 2 - d.textlength(t, font=fv) / 2, y + 60), t, font=fv, fill=value_col)
    return scr


def chart_card(points, title="THERANOS", value_txt="0 $", change_txt="-100 %", crash=True, progress=1.0):
    """Börsen-App mit Kursverlauf (points: Werte 0..1)."""
    scr = Image.new("RGBA", (SW, SH), (12, 12, 16))
    status_bar(scr, clock="11:07")
    d = ImageDraw.Draw(scr)
    d.text((50, 130), title, font=font("anton", 80), fill=(255, 255, 255))
    d.text((50, 230), "BEWERTUNG", font=font("mont", 30), fill=(140, 140, 150))
    col = (240, 60, 60) if crash else (40, 210, 110)
    d.text((50, 280), value_txt, font=font("anton", 120), fill=(255, 255, 255))
    d.rounded_rectangle([50, 430, 50 + d.textlength(change_txt, font=font("anton", 56)) + 40, 510], radius=16,
                        fill=col)
    d.text((70, 432), change_txt, font=font("anton", 56), fill=(255, 255, 255))
    x0, x1, y0, y1 = 50, SW - 50, 620, 1250
    for i in range(5):
        y = y0 + i * (y1 - y0) / 4
        d.line([(x0, y), (x1, y)], fill=(40, 40, 50), width=2)
    n = max(2, int(len(points) * progress))
    pts = [(x0 + (x1 - x0) * i / (len(points) - 1), y1 - (y1 - y0) * v) for i, v in enumerate(points[:n])]
    fill = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))
    ImageDraw.Draw(fill).polygon(pts + [(pts[-1][0], y1), (pts[0][0], y1)], fill=col + (60,))
    scr.alpha_composite(fill)
    d.line(pts, fill=col, width=9, joint="curve")
    lx, ly = pts[-1]
    d.ellipse([lx - 16, ly - 16, lx + 16, ly + 16], fill=col, outline=(255, 255, 255), width=5)
    for i, yr in enumerate(("2003", "2010", "2014", "2015", "2018")):
        f = font("mont", 28)
        d.text((x0 + (x1 - x0) * i / 4 - d.textlength(yr, font=f) / 2, y1 + 20), yr, font=f, fill=(120, 120, 130))
    return scr


def blood_drop(s, glow=0.0):
    im = Image.new("RGBA", (s, int(s * 1.35)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    h = im.height
    d.polygon([(s / 2, 0), (s * 0.92, h * 0.6), (s * 0.08, h * 0.6)], fill=(200, 16, 30))
    d.ellipse([s * 0.06, h * 0.34, s * 0.94, h * 0.99], fill=(200, 16, 30))
    d.ellipse([s * 0.24, h * 0.5, s * 0.42, h * 0.72], fill=(255, 120, 120))
    return im


def place(bg, ph, cx=540, cy=960):
    bg.alpha_composite(ph, (int(cx - ph.width / 2), int(cy - ph.height / 2)))
    return bg


def grain(img, amt=6, seed=0):
    a = np.asarray(img.convert("RGB")).astype(np.float32)
    a += np.random.default_rng(seed).normal(0, amt, a.shape[:2])[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def big_word(img, text, cy, col=(255, 255, 255), size=150, rot=-3, bg=(220, 20, 40)):
    f = font("anton", size)
    tmp = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    w = tmp.textlength(text, font=f) + 80
    im = Image.new("RGBA", (int(w), int(size * 1.35)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, im.width - 1, im.height - 1], radius=22, fill=bg)
    d.text((40, 4), text, font=f, fill=col)
    im = im.rotate(rot, expand=True, resample=Image.BICUBIC)
    img.alpha_composite(im, (int(540 - im.width / 2), int(cy - im.height / 2)))


if __name__ == "__main__":
    FONTS = sys.argv[1]
    out = sys.argv[2]
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "knast2d"))
    import hdchar as H
    HOLMES = dict(skin=H.SKIN["pale"], hair="long", hair_col=(214, 176, 110), beard=None, outfit="casual",
                  cloth=(22, 22, 26), pants=(22, 22, 26), face_w=0.9, jaw=0.82, female=True, eye_col=(60, 110, 160))
    portrait = H.fighter(HOLMES, 1500, expr="smirk", font=os.path.join(FONTS, "Anton.ttf"), crop_u=120, ss=2)

    frames = []
    # 1) Sperrbildschirm-Hook
    bg = backdrop(0.0)
    cards = [notif("blut", "Labortest", "Ein kleiner Piks.", "Hunderte Tests mit einer einzigen Maschine."),
             notif("boerse", "Börse", "9.000.000.000 $", "Start-up ist jetzt neun Milliarden Dollar wert.",
                   when="vor 2 Min."),
             notif("alarm", "Eilmeldung", "ALLES GELOGEN?", "Interne Mitarbeiter packen aus.", hot=True,
                   when="vor 1 Min.")]
    scr = lock_screen(cards)
    place(bg, phone_frame(scr, tilt=-3, scale=0.98), 540, 980)
    frames.append(bg)
    # 2) Nachrichten-App mit Figur + Zähler
    bg = backdrop(1.0, (20, 90, 60))
    scr = news_card("JÜNGSTE SELFMADE-MILLIARDÄRIN DER WELT", "Sie bricht Stanford mit 19 ab und gründet Theranos.",
                    portrait, value=9_000_000_000)
    place(bg, phone_frame(scr, tilt=2, scale=0.98), 540, 960)
    frames.append(bg)
    # 3) Börsen-App: Absturz
    bg = backdrop(2.0, (140, 10, 20))
    pts = [0.02, 0.04, 0.05, 0.1, 0.18, 0.3, 0.52, 0.8, 0.95, 0.97, 0.9, 0.55, 0.2, 0.05, 0.0]
    scr = chart_card(pts)
    n = notif("alarm", "Eilmeldung", "VERURTEILT", "Gründerin bekommt über elf Jahre Gefängnis.", hot=True)
    scr.alpha_composite(n, (30, 1380))
    place(bg, phone_frame(scr, tilt=-2, scale=0.98), 540, 960)
    big_word(bg, "NEUN MILLIARDEN. NULL.", 1760, size=96)
    frames.append(bg)

    w, h = 540, 960
    sheet = Image.new("RGB", (w * len(frames), h))
    for i, f in enumerate(frames):
        sheet.paste(grain(f, 4, i).resize((w, h), Image.LANCZOS), (i * w, 0))
    sheet.save(out, quality=92)
    print(out)
