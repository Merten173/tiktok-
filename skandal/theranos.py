"""Skandal im Handy-Look: Theranos (Parodie/nachgestellt). Bausteine aus phone_look.py.

  theranos.py <work> <frames> [--frames t1,t2] [--jobs N]
  theranos.py <work> --audio          (schreibt <work>/beat.wav)
<work>/fonts braucht Anton.ttf und Mont800.ttf, <work>/words.json die Wortzeiten.
"""
import json
import math
import os
import sys
import wave
from multiprocessing import Pool

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "knast2d"))
import phone_look as P  # noqa: E402
from phone_look import SW, SH, W, HH, font, notif, wrap  # noqa: E402

FPS = 30
TOTAL = 95.6
WORK = None
RED, YEL, WHITE, DARK = (225, 30, 40), (255, 210, 40), (255, 255, 255), (24, 24, 30)


def clamp(x, a, b):
    return max(a, min(b, x))


def seg(t, a, b):
    return clamp((t - a) / (b - a), 0.0, 1.0) if b > a else float(t >= a)


def ease_out(x, p=3):
    return 1 - (1 - x) ** p


def ease_io(x):
    return x * x * (3 - 2 * x)


def lerp(a, b, t):
    return a + (b - a) * t


# ------------------------------------------------------------------ Zeitplan (Wortzeiten)
T_N2, T_N3, T_TEASE = 2.12, 4.24, 6.54
T_EH, T_STAN, T_FIRMA, T_THER = 10.54, 13.34, 15.08, 16.66
T_VERSP, T_MASCH, T_TESTS = 17.56, 18.60, 20.04
T_PULLI, T_STIMME, T_JOBS = 22.66, 25.12, 26.68
T_RAT, T_2014, T_9MRD, T_JUENG = 29.00, 32.36, 34.36, 36.30
T_LIKE, T_DRAN, T_TYLER, T_JOB = 39.54, 42.88, 45.04, 46.26
T_LABOR, T_FUNK, T_HEIM, T_ERG, T_FALSCH = 48.12, 50.28, 51.50, 54.62, 55.74
T_WARN, T_NICHTS, T_OPA, T_SITZT, T_GLAUBT = 56.34, 58.08, 59.14, 60.48, 62.00
T_KUEND, T_REPORTER, T_ANW, T_SCHWEIG, T_NICHT = 63.12, 64.50, 66.28, 67.98, 69.20
T_2015, T_ZEIT, T_ZUS, T_NULL9, T_NULL = 70.76, 72.12, 74.00, 75.52, 76.92
T_2022, T_VERURT, T_BETRUG, T_JAHRE = 77.68, 79.30, 80.80, 82.34
T_TYL2, T_RECHT, T_END, T_SCHICK = 83.92, 88.00, 89.92, 91.36

HITS = [T_N3, T_FUNK + 0.3, T_FALSCH, T_GLAUBT, T_SCHWEIG, T_ZUS, T_NULL, T_VERURT, T_RECHT]

# ------------------------------------------------------------------ Figuren
_CACHE = {}


def cache(key, fn):
    if key not in _CACHE:
        _CACHE[key] = fn()
    return _CACHE[key]


def holmes(expr="smirk", h=1500):
    import hdchar as H
    spec = dict(skin=H.SKIN["pale"], hair="long", hair_col=(214, 176, 110), beard=None, outfit="casual",
                cloth=(22, 22, 26), pants=(22, 22, 26), face_w=0.9, jaw=0.82, female=True, eye_col=(60, 110, 160))
    return cache(("holmes", expr, h), lambda: H.fighter(spec, h, expr=expr, font=os.path.join(P.FONTS, "Anton.ttf"),
                                                        crop_u=120, ss=2, seed=4))


def person(kind, expr="neutral", h=900):
    import hdchar as H
    specs = {
        "tyler": dict(skin=H.SKIN["light"], hair="short", hair_col=(120, 84, 50), beard=None, outfit="casual",
                      cloth=(40, 90, 160), pants=(40, 40, 50), eye_col=(70, 110, 150), build=0.92),
        "opa": dict(skin=H.SKIN["pale"], hair="bald", hair_col=(200, 200, 200), beard=None, outfit="shirt",
                    cloth=(60, 60, 70), pants=(40, 40, 50), brow_col=(190, 190, 190)),
        "rat": dict(skin=H.SKIN["light"], hair="short", hair_col=(180, 180, 184), beard=None, outfit="shirt",
                    cloth=(50, 54, 66), pants=(40, 40, 50), brow_col=(170, 170, 170)),
    }
    return cache(("p", kind, expr, h), lambda: H.fighter(specs[kind], h, expr=expr,
                                                          font=os.path.join(P.FONTS, "Anton.ttf"),
                                                          crop_u=120, ss=2, seed=7))


def avatar(img, s, bg=(230, 222, 210)):
    """Rundes Profilbild aus einer Figur (Kopf/Schultern)."""
    k = s * 1.15 / img.width
    p = img.resize((int(img.width * k), int(img.height * k)), Image.LANCZOS)
    tile = Image.new("RGBA", (s, s), bg + (255,))
    tile.alpha_composite(p, ((s - p.width) // 2, int(s * 0.06)))
    m = Image.new("L", (s, s), 0)
    ImageDraw.Draw(m).ellipse([0, 0, s - 1, s - 1], fill=255)
    out = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    out.paste(tile, (0, 0), m)
    return out


# ------------------------------------------------------------------ Bildschirm-Bausteine
def pop(T, t0, dur=0.25):
    return ease_out(seg(T, t0, t0 + dur), 3)


def put_card(scr, card, x, y, k, slide=60):
    if k <= 0:
        return
    c = card
    if k < 1:
        a = np.asarray(c).copy()
        a[..., 3] = (a[..., 3] * k).astype(np.uint8)
        c = Image.fromarray(a)
    scr.alpha_composite(c, (int(x), int(y - slide * (1 - k))))


def check(d, x, y, s, col):
    d.line([(x, y + s * 0.5), (x + s * 0.38, y + s * 0.88), (x + s, y)], fill=col, width=max(4, int(s / 6)))


def cross(d, x, y, s, col):
    w = max(4, int(s / 6))
    d.line([(x, y), (x + s, y + s)], fill=col, width=w)
    d.line([(x + s, y), (x, y + s)], fill=col, width=w)


def app_header(scr, title, sub=None, dark=False, clock="09:41"):
    P.status_bar(scr, dark=not dark, clock=clock)
    d = ImageDraw.Draw(scr)
    d.text((50, 120), title, font=font("anton", 64), fill=(255, 255, 255) if dark else (20, 20, 24))
    if sub:
        d.text((50, 200), sub, font=font("mont", 26), fill=(150, 150, 160))


def lock(T, cards):
    scr = P.wallpaper()
    d = ImageDraw.Draw(scr)
    f = font("mont", 40)
    date = "Dienstag, 14. Oktober"
    d.text((SW / 2 - d.textlength(date, font=f) / 2, 150), date, font=f, fill=(255, 255, 255))
    fc = font("anton", 230)
    clk = "03:12"
    d.text((SW / 2 - d.textlength(clk, font=fc) / 2, 190), clk, font=fc, fill=(255, 255, 255))
    P.status_bar(scr, clock="")
    y = 560
    for t0, c in cards:
        k = pop(T, t0)
        put_card(scr, c, 30, y, k, 80)
        if k > 0:
            y += c.height + 20
    return scr


def chat(T, name, av, msgs, typing=None, status="online"):
    """msgs: [(t0, 'me'|'them', text, read)]."""
    scr = Image.new("RGBA", (SW, SH), (236, 229, 221))
    d = ImageDraw.Draw(scr)
    d.rectangle([0, 0, SW, 250], fill=(248, 248, 250))
    P.status_bar(scr, dark=True, clock="22:47")
    scr.alpha_composite(av, (60, 120))
    d.text((180, 122), name, font=font("mont", 44), fill=(20, 20, 24))
    d.text((180, 180), status, font=font("mont", 28), fill=(120, 120, 130))
    d.text((40, 270), "NACHGESTELLT", font=font("mont", 22), fill=(170, 160, 150))
    y = 330
    fb = font("mont", 54)
    for t0, who, text, read in msgs:
        k = pop(T, t0, 0.2)
        if k <= 0:
            continue
        lines = wrap(d, text, fb, 620)
        bw = max(d.textlength(ln, font=fb) for ln in lines) + 70
        bh = 70 * len(lines) + 76
        me = who == "me"
        x = SW - 40 - bw if me else 40
        b = Image.new("RGBA", (int(bw), int(bh)), (0, 0, 0, 0))
        db = ImageDraw.Draw(b)
        db.rounded_rectangle([0, 0, bw - 1, bh - 1], radius=34, fill=(210, 248, 196) if me else (255, 255, 255))
        for i, ln in enumerate(lines):
            db.text((34, 22 + i * 70), ln, font=fb, fill=(20, 20, 24))
        tm = "22:4%d" % (int(t0) % 10)
        db.text((bw - 30 - db.textlength(tm, font=font("mont", 22)) - (40 if me else 0), bh - 34), tm,
                font=font("mont", 22), fill=(120, 130, 120))
        if me:
            col = (40, 150, 240) if read and T >= read else (140, 150, 140)
            check(db, bw - 64, bh - 32, 18, col)
            check(db, bw - 52, bh - 32, 18, col)
        put_card(scr, b, x, y, k, 40)
        y += bh + 24
    if typing and typing[0] <= T < typing[1]:
        b = Image.new("RGBA", (160, 90), (0, 0, 0, 0))
        db = ImageDraw.Draw(b)
        db.rounded_rectangle([0, 0, 159, 89], radius=34, fill=(255, 255, 255))
        for i in range(3):
            a = 0.5 + 0.5 * math.sin(T * 10 - i)
            c = int(120 + 100 * (1 - a))
            db.ellipse([30 + i * 38, 32, 54 + i * 38, 56], fill=(c, c, c))
        scr.alpha_composite(b, (40, y))
    # Eingabezeile
    d.rectangle([0, SH - 170, SW, SH], fill=(246, 246, 246))
    d.rounded_rectangle([40, SH - 150, SW - 150, SH - 70], radius=40, fill=(255, 255, 255))
    d.ellipse([SW - 130, SH - 150, SW - 50, SH - 70], fill=(30, 160, 90))
    return scr


def mail(T, sender, subject, body, t0, stamp_txt=None, t_stamp=None, reply=None, t_reply=None, col=(40, 110, 230)):
    scr = Image.new("RGBA", (SW, SH), (250, 250, 252))
    app_header(scr, "POSTEINGANG", "NACHGESTELLT · PARODIE")
    d = ImageDraw.Draw(scr)
    k = pop(T, t0, 0.3)
    card = Image.new("RGBA", (SW - 60, 1060), (0, 0, 0, 0))
    dc = ImageDraw.Draw(card)
    dc.rounded_rectangle([0, 0, card.width - 1, card.height - 1], radius=36, fill=(255, 255, 255),
                         outline=(220, 220, 228), width=3)
    dc.ellipse([40, 40, 140, 140], fill=col)
    dc.text((90 - dc.textlength(sender[0], font=font("anton", 64)) / 2, 46), sender[0], font=font("anton", 64),
            fill=WHITE)
    dc.text((170, 48), sender, font=font("mont", 38), fill=(20, 20, 24))
    dc.text((170, 100), "an: dich", font=font("mont", 28), fill=(130, 130, 140))
    fh = font("anton", 92)
    y = 190
    for ln in wrap(dc, subject, fh, card.width - 80):
        dc.text((40, y), ln, font=fh, fill=(20, 20, 24))
        y += 104
    fb = font("mont", 48)
    y += 20
    for para in body.split("\n"):
        for ln in wrap(dc, para, fb, card.width - 80):
            dc.text((40, y), ln, font=fb, fill=(60, 60, 70))
            y += 64
        y += 22
    put_card(scr, card, 30, 280, k, 80)
    if reply and T >= t_reply:
        kk = pop(T, t_reply, 0.2)
        b = Image.new("RGBA", (SW - 60, 200), (0, 0, 0, 0))
        db = ImageDraw.Draw(b)
        db.rounded_rectangle([0, 0, b.width - 1, 199], radius=36, fill=(220, 236, 255), outline=col, width=5)
        db.text((40, 26), "DEINE ANTWORT:", font=font("mont", 28), fill=col)
        db.text((40, 76), reply, font=font("anton", 80), fill=(20, 20, 24))
        put_card(scr, b, 30, 1380, kk, 60)
    if stamp_txt and t_stamp is not None and T >= t_stamp:
        rubber(scr, stamp_txt, SW / 2, 1180, T, t_stamp)
    return scr


def rubber(scr, txt, cx, cy, T, t0, col=(220, 30, 40), rot=-12, size=110):
    k = ease_out(seg(T, t0, t0 + 0.15), 2)
    f = font("anton", size)
    d0 = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    w = int(d0.textlength(txt, font=f) + 70)
    im = Image.new("RGBA", (w, int(size * 1.4)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([5, 5, w - 6, im.height - 6], radius=16, outline=col + (230,), width=12)
    d.text((35, 4), txt, font=f, fill=col + (230,))
    s = lerp(1.8, 1.0, k)
    im = im.resize((int(im.width * s), int(im.height * s))).rotate(rot, expand=True, resample=Image.BICUBIC)
    a = np.asarray(im).copy()
    a[..., 3] = (a[..., 3] * k).astype(np.uint8)
    im = Image.fromarray(a)
    scr.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))


def profile(T):
    scr = Image.new("RGBA", (SW, SH), (250, 250, 252))
    app_header(scr, "PROFIL", "NACHGESTELLT · PARODIE")
    d = ImageDraw.Draw(scr)
    d.rounded_rectangle([30, 250, SW - 30, 700], radius=36, fill=(30, 30, 40))
    av = cache("hav", lambda: avatar(holmes("smirk"), 330))
    scr.alpha_composite(av, (SW // 2 - 165, 300))
    k = pop(T, T_EH)
    nm = "ELIZABETH HOLMES"
    f = font("anton", 84)
    if k > 0:
        d.text((SW / 2 - d.textlength(nm, font=f) / 2, 720), nm, font=f, fill=(20, 20, 24))
    rows = [(11.94, "ALTER", "19 JAHRE", None), (T_STAN, "STANFORD", "ABGEBROCHEN", "x"),
            (T_FIRMA, "GRÜNDET", "EINE FIRMA", "ok"), (T_THER, "NAME", "THERANOS", "ok")]
    y = 860
    for t0, a, b, ic in rows:
        kk = pop(T, t0)
        if kk <= 0:
            continue
        card = Image.new("RGBA", (SW - 60, 150), (0, 0, 0, 0))
        dc = ImageDraw.Draw(card)
        hot = b == "THERANOS"
        dc.rounded_rectangle([0, 0, card.width - 1, 149], radius=30, fill=(255, 236, 236) if hot else (240, 240, 246))
        dc.text((40, 22), a, font=font("mont", 28), fill=(130, 130, 140))
        dc.text((40, 58), b, font=font("anton", 70), fill=RED if hot else (20, 20, 24))
        if ic == "x":
            cross(dc, card.width - 110, 45, 60, RED)
        elif ic == "ok":
            check(dc, card.width - 110, 45, 60, (30, 170, 90))
        put_card(scr, card, 30, y, kk, 50)
        y += 170
    return scr


def machine_img():
    def mk():
        im = Image.new("RGBA", (520, 560), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([20, 40, 500, 540], radius=40, fill=(245, 245, 248), outline=(40, 40, 50), width=8)
        d.rounded_rectangle([20, 40, 500, 140], radius=40, fill=(30, 30, 40))
        d.rectangle([20, 100, 500, 140], fill=(30, 30, 40))
        d.rounded_rectangle([80, 190, 440, 380], radius=20, fill=(30, 40, 60), outline=(40, 40, 50), width=6)
        d.rounded_rectangle([170, 420, 350, 500], radius=16, fill=(200, 200, 210), outline=(40, 40, 50), width=5)
        d.text((260 - d.textlength("BLACKBOX", font=font("anton", 54)) / 2, 50), "BLACKBOX",
               font=font("anton", 54), fill=WHITE)
        return im
    return cache("machine", mk)


def promo(T):
    scr = Image.new("RGBA", (SW, SH), (14, 30, 54))
    app_header(scr, "DIE ZUKUNFT?", "WERBUNG · NACHGESTELLT", dark=True)
    d = ImageDraw.Draw(scr)
    k = pop(T, T_MASCH, 0.35)
    if k > 0:
        m = machine_img()
        s = lerp(0.6, 1.0, k)
        mm = m.resize((int(m.width * s), int(m.height * s)))
        scr.alpha_composite(mm, (SW // 2 - mm.width // 2, 330))
        # Bildschirm der Maschine
        if T >= T_TESTS:
            n = int(240 * ease_out(seg(T, T_TESTS, T_TESTS + 1.6), 2))
            f = font("anton", 110)
            t = str(n)
            d.text((SW / 2 - d.textlength(t, font=f) / 2, 330 + 175), t, font=f, fill=(90, 230, 140))
    if T >= T_TESTS:
        kk = pop(T, T_TESTS)
        card = Image.new("RGBA", (SW - 60, 300), (0, 0, 0, 0))
        dc = ImageDraw.Draw(card)
        dc.rounded_rectangle([0, 0, card.width - 1, 299], radius=36, fill=(30, 60, 100))
        t1 = "HUNDERTE TESTS"
        t2 = "AUF EINMAL"
        dc.text((card.width / 2 - dc.textlength(t1, font=font("anton", 100)) / 2, 30), t1, font=font("anton", 100),
                fill=WHITE)
        dc.text((card.width / 2 - dc.textlength(t2, font=font("anton", 80)) / 2, 160), t2, font=font("anton", 80),
                fill=YEL)
        put_card(scr, card, 30, 1000, kk, 60)
    if T >= T_VERSP:
        kk = pop(T, T_VERSP)
        tx = "SCHNELL · KLEIN · ÜBERALL"
        f = font("mont", 36)
        if kk > 0:
            d.text((SW / 2 - d.textlength(tx, font=f) / 2, 1380), tx, font=f, fill=(180, 200, 230))
    return scr


def waveform(dc, x, y, w, h, T, active=True, col=(30, 30, 40)):
    n = 34
    for i in range(n):
        a = 0.25 + 0.75 * abs(math.sin(i * 1.7 + (T * 8 if active else 0)) * math.sin(i * 0.43 + 1))
        bx = x + i * w / n
        dc.rounded_rectangle([bx, y + h / 2 - a * h / 2, bx + w / n * 0.55, y + h / 2 + a * h / 2], radius=4,
                             fill=col)


def star(T):
    scr = P.news_card("DIE NÄCHSTE STEVE JOBS?", "Schwarzer Rollkragenpulli. Tiefe Stimme. Großes Versprechen.",
                      holmes("smirk"))
    if T >= T_STIMME:
        kk = pop(T, T_STIMME)
        b = Image.new("RGBA", (SW - 60, 200), (0, 0, 0, 0))
        dc = ImageDraw.Draw(b)
        dc.rounded_rectangle([0, 0, b.width - 1, 199], radius=40, fill=(30, 30, 40))
        dc.ellipse([30, 50, 130, 150], fill=(30, 170, 90))
        dc.polygon([(68, 72), (68, 128), (112, 100)], fill=WHITE)
        waveform(dc, 170, 50, 480, 100, T, T < T_JOBS, col=(200, 200, 210))
        dc.text((b.width - 120, 80), "0:07", font=font("mont", 30), fill=(170, 170, 180))
        dc.text((170, 152), "SPRACHNACHRICHT · SEHR TIEF", font=font("mont", 22), fill=(150, 150, 160))
        put_card(scr, b, 30, 1460, kk, 60)
    return scr


def board(T):
    scr = Image.new("RGBA", (SW, SH), (250, 250, 252))
    app_header(scr, "AUFSICHTSRAT", "THERANOS · NACHGESTELLT")
    d = ImageDraw.Draw(scr)
    av = cache("rav", lambda: avatar(person("rat", "neutral"), 220, (210, 216, 230)))
    labels = ["EX-MINISTER", "EX-MINISTER", "EX-GENERAL", "EX-SENATOR"]
    for i, lab in enumerate(labels):
        k = pop(T, T_RAT + 0.4 + i * 0.35)
        if k <= 0:
            continue
        x = 60 + (i % 2) * 400
        y = 300 + (i // 2) * 420
        card = Image.new("RGBA", (360, 380), (0, 0, 0, 0))
        dc = ImageDraw.Draw(card)
        dc.rounded_rectangle([0, 0, 359, 379], radius=30, fill=(240, 240, 246))
        card.alpha_composite(av, (70, 30))
        dc.text((180 - dc.textlength(lab, font=font("anton", 54)) / 2, 280), lab, font=font("anton", 54),
                fill=(20, 20, 24))
        put_card(scr, card, x, y, k, 50)
    k = pop(T, T_RAT + 1.9)
    if k > 0:
        tx = "MÄCHTIGE NAMEN."
        d.text((SW / 2 - d.textlength(tx, font=font("anton", 90)) / 2, 1180), tx, font=font("anton", 90), fill=RED)
    return scr


CHART = [0.02, 0.03, 0.05, 0.08, 0.12, 0.2, 0.32, 0.52, 0.8, 0.97, 0.95, 0.6, 0.22, 0.05, 0.0]


def money(v):
    if v >= 1e9:
        return "%s MRD. $" % ("%.1f" % (v / 1e9)).replace(".", ",").replace(",0", "")
    if v >= 1e6:
        return "%d MIO. $" % (v / 1e6)
    return "%d $" % v


def chart_up(T):
    p = lerp(0.15, 9 / 14, ease_io(seg(T, T_2014, T_9MRD + 0.6)))
    v = 9e9 * ease_out(seg(T, T_2014 + 0.3, T_9MRD + 0.4), 3)
    scr = P.chart_card(CHART, value_txt=money(max(v, 1e7)), change_txt="+ 9.000.000.000 $", crash=False, progress=p)
    if T >= T_JUENG:
        n = notif("news", "Nachrichten", "MILLIARDÄRIN MIT 30", "Jüngste Selfmade-Milliardärin der Welt.", when="jetzt")
        put_card(scr, n, 30, 1380, pop(T, T_JUENG), 60)
    return scr


def chart_down(T):
    p = lerp(9 / 14, 1.0, ease_io(seg(T, T_ZUS, T_NULL)))
    v = 9e9 * (1 - ease_io(seg(T, T_ZUS + 0.2, T_NULL)))
    crash = T >= T_ZUS
    scr = P.chart_card(CHART, value_txt=money(v), change_txt="-100 %" if T >= T_NULL else "STÜRZT AB",
                       crash=crash, progress=p)
    return scr


def like_scr(T):
    scr = Image.new("RGBA", (SW, SH), (14, 14, 18))
    P.status_bar(scr)
    d = ImageDraw.Draw(scr)
    av = cache("hav2", lambda: avatar(holmes("smirk"), 520, (60, 60, 80)))
    scr.alpha_composite(av, (SW // 2 - 260, 360))
    tx = "IRGENDWAS STIMMT HIER NICHT …"
    f = font("anton", 58)
    d.text((SW / 2 - d.textlength(tx, font=f) / 2, 960), tx, font=f, fill=WHITE)
    k = ease_out(seg(T, 41.6, 41.9), 2.5)
    if k > 0:
        import importlib.util
        s = int(360 * k * (1 + 0.08 * math.sin(T * 9)))
        h = heart(max(8, s))
        scr.alpha_composite(h, (SW // 2 - h.width // 2, 1180))
    return scr


def heart(s):
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    pts = []
    for i in range(100):
        t = i / 100 * 2 * math.pi
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((s / 2 + x * s / 36, s / 2 - y * s / 36))
    d.polygon(pts, fill=(250, 40, 80))
    return im


def tyler_scr(T):
    if T < T_LABOR:
        return mail(T, "Theranos HR", "Willkommen im Team, Tyler!", "Dein Traumjob startet am Montag.\n"
                    "Labor · 3. Stock", T_DRAN + 0.3, col=(30, 170, 90))
    # Labor-App
    scr = Image.new("RGBA", (SW, SH), (18, 20, 26))
    app_header(scr, "LABOR-MONITOR", "INTERN · NACHGESTELLT", dark=True, clock="07:58")
    d = ImageDraw.Draw(scr)
    m = machine_img().resize((300, 323))
    scr.alpha_composite(m, (40, 280))
    st, col = ("FEHLER", RED) if T >= T_FUNK else ("LÄUFT …", (90, 230, 140))
    d.text((380, 320), "TESTMASCHINE", font=font("mont", 30), fill=(150, 150, 160))
    d.text((380, 360), st, font=font("anton", 100), fill=col)
    if T >= T_FUNK and int(T * 4) % 2:
        d.rounded_rectangle([370, 350, SW - 40, 490], radius=20, outline=RED, width=6)
    if T >= T_HEIM:
        n = notif("alarm", "Intern", "HEIMLICH UMGELEITET", "Viele Proben laufen über ganz normale Geräte.",
                  when="jetzt", hot=True)
        put_card(scr, n, 30, 660, pop(T, T_HEIM), 60)
    if T >= T_ERG:
        rows = [("WERT A", "4,1", True), ("WERT B", "12,8", False), ("WERT C", "0,3", False), ("WERT D", "7,7", True)]
        y = 1000
        d.text((50, 950), "ERGEBNISSE", font=font("mont", 30), fill=(150, 150, 160))
        for i, (a, b, ok) in enumerate(rows):
            kk = pop(T, T_ERG + 0.2 + i * 0.25)
            if kk <= 0:
                continue
            card = Image.new("RGBA", (SW - 60, 120), (0, 0, 0, 0))
            dc = ImageDraw.Draw(card)
            bad = not ok and T >= T_FALSCH
            dc.rounded_rectangle([0, 0, card.width - 1, 119], radius=24, fill=(60, 20, 26) if bad else (34, 36, 46))
            dc.text((36, 30), a, font=font("anton", 56), fill=(220, 220, 230))
            dc.text((330, 30), b, font=font("anton", 56), fill=(220, 220, 230))
            if T >= T_FALSCH:
                if ok:
                    check(dc, card.width - 100, 34, 50, (60, 200, 110))
                else:
                    cross(dc, card.width - 100, 34, 50, RED)
                    dc.text((card.width - 330, 30), "FALSCH", font=font("anton", 56), fill=RED)
            put_card(scr, card, 30, y, kk, 40)
            y += 140
    return scr


def chef_scr(T):
    av = cache("hav3", lambda: avatar(holmes("neutral"), 96, (60, 60, 80)))
    msgs = [(T_WARN + 0.3, "me", "Die Tests sind falsch. Patienten bekommen falsche Ergebnisse!", T_WARN + 1.2),
            (T_NICHTS + 0.2, "me", "Hallo??", None)]
    scr = chat(T, "Chefin", av, msgs, status="zuletzt online: gerade eben")
    if T >= T_NICHTS:
        rubber(scr, "KEINE ANTWORT", SW / 2, 1250, T, T_NICHTS + 0.3, rot=-8, size=100)
    return scr


def opa_scr(T):
    av = cache("oav", lambda: avatar(person("opa", "neutral"), 96, (220, 214, 200)))
    msgs = [(T_OPA + 0.3, "me", "Opa, du sitzt doch im Aufsichtsrat. Die Firma lügt!", T_OPA + 1.0),
            (T_GLAUBT, "them", "Ich glaube dir nicht.", None)]
    return chat(T, "Opa", av, msgs, typing=(T_SITZT, T_GLAUBT))


def kuend_scr(T):
    if T < T_REPORTER:
        return mail(T, "Du", "Kündigung", "Hiermit kündige ich.\nIch mache da nicht mehr mit.", T_KUEND,
                    stamp_txt="GEKÜNDIGT", t_stamp=T_KUEND + 0.7, col=(90, 90, 110))
    # Anruf
    scr = Image.new("RGBA", (SW, SH), (20, 26, 34))
    P.status_bar(scr)
    d = ImageDraw.Draw(scr)
    f = font("mont", 36)
    tx = "eingehender Anruf …"
    d.text((SW / 2 - d.textlength(tx, font=f) / 2, 260), tx, font=f, fill=(170, 180, 190))
    nm = "REPORTER"
    d.text((SW / 2 - d.textlength(nm, font=font("anton", 120)) / 2, 330), nm, font=font("anton", 120), fill=WHITE)
    pulse = 1 + 0.08 * math.sin(T * 8)
    r = 150 * pulse
    d.ellipse([SW / 2 - r, 760 - r, SW / 2 + r, 760 + r], outline=(80, 200, 120), width=6)
    d.ellipse([SW / 2 - 110, 650, SW / 2 + 110, 870], fill=(70, 80, 96))
    d.text((SW / 2 - 40, 680), "?", font=font("anton", 150), fill=WHITE)
    for x, c in ((SW / 2 - 220, (230, 50, 50)), (SW / 2 + 220, (40, 190, 90))):
        d.ellipse([x - 80, 1360, x + 80, 1520], fill=c)
    d.text((SW / 2 + 220 - 70, 1540), "ANNEHMEN", font=font("mont", 26), fill=WHITE)
    return scr


def anw_scr(T):
    return mail(T, "Anwälte von Theranos", "Sie haben zu schweigen.",
                "Sprechen Sie mit niemandem über die Firma.\nSonst hat das Folgen.", T_ANW,
                stamp_txt="SCHWEIGEN!", t_stamp=T_SCHWEIG, reply="NEIN.", t_reply=T_NICHT, col=(30, 30, 40))


def zeitung_scr(T):
    if T >= T_ZUS:
        return chart_down(T)
    scr = Image.new("RGBA", (SW, SH), (244, 240, 230))
    P.status_bar(scr, dark=True, clock="06:00")
    d = ImageDraw.Draw(scr)
    d.text((50, 110), "DIE ZEITUNG", font=font("anton", 80), fill=(20, 20, 24))
    d.text((50, 205), "OKTOBER 2015 · NACHGESTELLT", font=font("mont", 26), fill=(120, 110, 100))
    d.line([(40, 250), (SW - 40, 250)], fill=(20, 20, 24), width=4)
    k = pop(T, T_ZEIT, 0.3)
    if k > 0:
        fh = font("anton", 118)
        y = 290
        for ln in ["ENTHÜLLT:", "DIE WAHRHEIT", "ÜBER THERANOS"]:
            d.text((50, y), ln, font=fh, fill=RED if ln == "ENTHÜLLT:" else (20, 20, 24))
            y += 132
        fb = font("mont", 36)
        y += 20
        for ln in wrap(d, "Ehemalige Mitarbeiter packen aus: Die Wunder-Maschine kann viel weniger als versprochen.",
                       fb, SW - 100):
            d.text((50, y), ln, font=fb, fill=(60, 60, 60))
            y += 50
        m = machine_img().resize((360, 388))
        scr.alpha_composite(m, (SW // 2 - 180, y + 40))
        if T >= T_ZEIT + 0.6:
            cross(d, SW // 2 - 150, y + 90, 300, RED)
    return scr


def urteil_scr(T):
    scr = Image.new("RGBA", (SW, SH), (14, 14, 18))
    P.status_bar(scr, clock="10:30")
    d = ImageDraw.Draw(scr)
    av = cache("hav4", lambda: avatar(holmes("shock"), 420, (60, 60, 80)))
    scr.alpha_composite(av, (SW // 2 - 210, 230))
    # Gitter über dem Bild ab dem Urteil
    if T >= T_JAHRE:
        k = ease_out(seg(T, T_JAHRE, T_JAHRE + 0.3), 2)
        for i in range(7):
            x = SW // 2 - 210 + 30 + i * 60
            d.rectangle([x, 230 - 420 * (1 - k), x + 16, 230 + 420 * k], fill=(120, 124, 134))
    cards = [(T_2022, notif("alarm", "Eilmeldung", "2022: URTEIL", "Gründerin vor Gericht.", hot=True)),
             (T_VERURT, notif("news", "Nachrichten", "VERURTEILT", "Betrug an Investoren.", when="jetzt")),
             (T_JAHRE, notif("alarm", "Eilmeldung", "ÜBER 11 JAHRE", "Gefängnis.", hot=True))]
    y = 720
    for t0, c in cards:
        k = pop(T, t0)
        put_card(scr, c, 30, y, k, 60)
        if k > 0:
            y += c.height + 20
    return scr


def recht_scr(T):
    av = cache("tav", lambda: avatar(person("tyler", "happy"), 96, (210, 225, 240)))
    msgs = [(T_TYL2 + 0.6, "them", "Du hattest die ganze Zeit recht.", None)]
    scr = chat(T, "Tyler", av, msgs)
    if T >= T_RECHT:
        rubber(scr, "ER HATTE RECHT", SW / 2, 900, T, T_RECHT, col=(30, 160, 80), rot=-6, size=110)
    p = person("tyler", "happy")
    k = pop(T, T_TYL2 + 0.3, 0.4)
    if k > 0:
        s = 700 / p.width
        pp = p.resize((700, int(p.height * s)))
        scr.alpha_composite(pp.crop((0, 0, 700, min(pp.height, 700))), (SW // 2 - 350, int(SH - 700 * k)))
    return scr


def end_scr(T):
    scr = Image.new("RGBA", (SW, SH), (14, 14, 18))
    P.status_bar(scr)
    d = ImageDraw.Draw(scr)
    k = pop(T, T_END)
    tx = "GESPEICHERT"
    if k > 0:
        d.rounded_rectangle([SW / 2 - 140, 340, SW / 2 + 140, 620], radius=40, fill=(255, 200, 40))
        d.polygon([(SW / 2 - 70, 400), (SW / 2 + 70, 400), (SW / 2 + 70, 570), (SW / 2, 520), (SW / 2 - 70, 570)],
                  fill=(20, 20, 24))
        d.text((SW / 2 - d.textlength(tx, font=font("anton", 90)) / 2, 660), tx, font=font("anton", 90), fill=WHITE)
    if T >= T_SCHICK:
        kk = pop(T, T_SCHICK)
        card = Image.new("RGBA", (SW - 60, 520), (0, 0, 0, 0))
        dc = ImageDraw.Draw(card)
        dc.rounded_rectangle([0, 0, card.width - 1, 519], radius=40, fill=(40, 40, 50))
        dc.text((40, 30), "TEILEN MIT …", font=font("mont", 34), fill=(180, 180, 190))
        for i, (nm, c) in enumerate((("Freund", (40, 150, 240)), ("Bruder", (230, 80, 60)), ("Gruppe", (60, 180, 90)))):
            x = 60 + i * 260
            dc.ellipse([x, 110, x + 170, 280], fill=c)
            dc.text((x + 85 - dc.textlength(nm[0], font=font("anton", 90)) / 2, 128), nm[0], font=font("anton", 90),
                    fill=WHITE)
            dc.text((x + 85 - dc.textlength(nm, font=font("mont", 32)) / 2, 300), nm, font=font("mont", 32),
                    fill=WHITE)
        dc.text((40, 400), "Für den Freund, der jedem Start-up alles glaubt.", font=font("mont", 30),
                fill=(255, 210, 40))
        put_card(scr, card, 30, 900, kk, 80)
        if T >= T_SCHICK + 1.3:
            dd = ImageDraw.Draw(scr)
            x = 30 + 60 + 85
            r = 30 + 20 * ((T * 2) % 1)
            dd.ellipse([x - r, 900 + 195 - r, x + r, 900 + 195 + r], outline=WHITE, width=6)
    return scr


# ------------------------------------------------------------------ Szenen
def hook_cards():
    return cache("hook", lambda: [
        (0.15, notif("blut", "Labortest", "Ein kleiner Piks.", "Hunderte Tests mit einer einzigen Maschine.")),
        (T_N2, notif("boerse", "Börse", "9.000.000.000 $", "Start-up ist jetzt neun Milliarden Dollar wert.",
                     when="vor 2 Min.")),
        (T_N3, notif("alarm", "Eilmeldung", "ALLES GELOGEN?", "Interne Mitarbeiter packen aus.", hot=True,
                     when="vor 1 Min."))])


SCENES = [
    (0.0, "hook", lambda T: lock(T, hook_cards()), (120, 20, 40)),
    (T_EH, "profil", profile, (40, 40, 110)),
    (T_VERSP, "promo", promo, (20, 60, 120)),
    (T_PULLI, "star", star, (60, 60, 70)),
    (T_RAT, "rat", board, (40, 50, 90)),
    (T_2014, "up", chart_up, (20, 110, 60)),
    (T_LIKE, "like", like_scr, (150, 20, 60)),
    (T_DRAN, "tyler", tyler_scr, (30, 80, 140)),
    (T_WARN, "chef", chef_scr, (110, 30, 40)),
    (T_OPA, "opa", opa_scr, (90, 70, 40)),
    (T_KUEND, "kuend", kuend_scr, (40, 60, 90)),
    (T_ANW, "anw", anw_scr, (30, 30, 40)),
    (T_2015, "zeitung", zeitung_scr, (140, 10, 20)),
    (T_2022, "urteil", urteil_scr, (120, 10, 20)),
    (T_TYL2, "recht", recht_scr, (20, 110, 60)),
    (T_END, "end", end_scr, (40, 40, 60)),
]

# große Einblendungen über/unter dem Telefon: (t0, t1, text, cy, bg, fg)
BIG = [
    (T_TEASE + 0.1, T_EH - 0.1, "BLEIB BIS ZUM ENDE", 190, DARK, YEL),
    (T_STAN, T_FIRMA, "MIT 19", 190, RED, WHITE),
    (T_JOBS, T_RAT, "„DIE NEUE STEVE JOBS“", 190, DARK, YEL),
    (T_9MRD, T_LIKE, "9 MILLIARDEN $", 190, (20, 140, 70), WHITE),
    (T_DRAN, T_TYLER, "JETZT BIST DU DRAN", 190, DARK, YEL),
    (T_TYLER, T_LABOR, "DU BIST TYLER", 190, RED, WHITE),
    (T_FALSCH, T_WARN, "FALSCHE ERGEBNISSE", 190, RED, WHITE),
    (T_KUEND, T_REPORTER, "DU KÜNDIGST", 190, DARK, WHITE),
    (T_2015, T_ZUS, "2015", 190, DARK, YEL),
    (T_NULL9, T_2022, "NEUN MILLIARDEN. NULL.", 190, RED, WHITE),
]


def scene_at(T):
    cur = SCENES[0]
    for s in SCENES:
        if T >= s[0]:
            cur = s
    return cur


_SHELL = {}


def shell():
    if "s" not in _SHELL:
        empty = Image.new("RGBA", (SW, SH), (0, 0, 0, 255))
        _SHELL["s"] = P.phone_frame(empty)
        m = Image.new("L", (SW, SH), 0)
        ImageDraw.Draw(m).rounded_rectangle([0, 0, SW - 1, SH - 1], radius=96, fill=255)
        _SHELL["m"] = m
    return _SHELL["s"], _SHELL["m"]


def backdrop(col):
    return cache(("bd", col), lambda: P.backdrop(0.0, col))


def big(img, T, t0, t1, text, cy, bg, fg):
    if not (t0 <= T < t1):
        return
    k = ease_out(seg(T, t0, t0 + 0.14), 2)
    f = font("anton", 104)
    d0 = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    while d0.textlength(text, font=f) > 900:
        f = font("anton", f.size - 4)
    w = d0.textlength(text, font=f) + 80
    im = Image.new("RGBA", (int(w), int(f.size * 1.35)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, im.width - 1, im.height - 1], radius=22, fill=bg, outline=(10, 10, 14), width=6)
    d.text((40, 2), text, font=f, fill=fg)
    s = lerp(1.5, 1.0, k)
    im = im.resize((int(im.width * s), int(im.height * s))).rotate(-3 if int(t0) % 2 else 3, expand=True,
                                                                     resample=Image.BICUBIC)
    img.alpha_composite(im, (int(540 - im.width / 2), int(cy - im.height / 2)))


def captions(img, T):
    d = ImageDraw.Draw(img)
    active = None
    for g in GROUPS:
        if g[0]["t0"] <= T < g[-1]["t1"] + 0.25:
            active = g
    if not active:
        return
    shown = [w for w in active if w["t0"] <= T]
    if not shown:
        return
    size = 96
    full = [w["w"].upper() for w in active]
    while size > 40:
        f = font("anton", size)
        sp = d.textlength(" ", font=f)
        if sum(d.textlength(p, font=f) for p in full) + sp * (len(full) - 1) <= W - 80:
            break
        size -= 4
    f = font("anton", size)
    sp = d.textlength(" ", font=f)
    tot = sum(d.textlength(w["w"].upper(), font=f) for w in shown) + sp * (len(shown) - 1)
    x = W / 2 - tot / 2
    y = 1730
    for w in shown:
        p = w["w"].upper()
        age = T - w["t0"]
        sc = 1.0 + 0.12 * max(0.0, 1 - age / 0.12)
        fs = font("anton", int(size * sc))
        pw, pw0 = d.textlength(p, font=fs), d.textlength(p, font=f)
        d.text((x - (pw - pw0) / 2, y - (size * sc - size) / 2), p, font=fs, fill=RED if w["red"] else WHITE,
               stroke_width=7, stroke_fill=(8, 8, 10))
        x += pw0 + sp


def frame(T):
    t0, name, fn, col = scene_at(T)
    scr = fn(T)
    img = backdrop(col).copy()
    sh, m = shell()
    ph = sh.copy()
    ph.paste(scr, (52, 52), m)
    # Bewegung: Einfliegen beim Szenenwechsel, leichtes Schweben, Wackeln bei Treffern
    k = ease_out(seg(T, t0, t0 + 0.3), 3) if t0 > 0 else 1.0
    scale = 0.86 * lerp(0.92, 1.0, k) + 0.006 * math.sin(T * 1.3)
    tilt = 2.0 * math.sin(T * 0.6 + t0) + (1 - k) * 6
    dx = dy = 0.0
    for h in HITS:
        if h <= T < h + 0.3:
            q = 1 - (T - h) / 0.3
            dx += math.sin(T * 91) * 26 * q
            dy += math.cos(T * 77) * 20 * q
            tilt += math.sin(T * 60) * 3 * q
    pw = ph.resize((int(ph.width * scale), int(ph.height * scale)), Image.BILINEAR)
    if abs(tilt) > 0.05:
        pw = pw.rotate(tilt, expand=True, resample=Image.BICUBIC)
    img.alpha_composite(pw, (int(540 - pw.width / 2 + dx), int(915 - pw.height / 2 + dy + (1 - k) * 120)))
    # Rotblitz bei Treffern
    for h in HITS:
        if h <= T < h + 0.12:
            img.alpha_composite(Image.new("RGBA", (W, HH), (255, 30, 30, 70)))
    if T - t0 < 0.07 and t0 > 0:
        img.alpha_composite(Image.new("RGBA", (W, HH), (255, 255, 255, 110)))
    for b in BIG:
        big(img, T, *b)
    captions(img, T)
    d = ImageDraw.Draw(img)
    d.text((24, 1880), "NACHGESTELLT · PARODIE", font=font("mont", 22), fill=(220, 220, 230))
    return P.grain(img, 4, int(T * 30))


# ------------------------------------------------------------------ Untertitel
RED_WORDS = {"gelogen!", "milliarden", "theranos.", "holmes,", "stanford", "19", "schwarze", "jobs.",
             "aufsichtsrat.", "2014.", "wert.", "like", "dran.", "tyler.", "nicht.", "falsch.", "chefin.", "opa.",
             "reporter.", "anwälte.", "schweigen.", "2015.", "zusammen.", "null.", "verurteilt.", "gefängnis.",
             "recht.", "speicher", "freund,", "dollar!", "piks", "maschine."}
FIX = {"Peaks": "Piks", "versprechen?": "Versprechen:", "Selfmade-Milliardären": "Selfmade-Milliardärin",
       "ernst,": "ahnst,", "lasst": "lass", "Detrug": "Betrug", "Labor-Tests": "Labortests",
       "Rollkragen-Pullover,": "Rollkragenpullover,", "Startup": "Start-up"}
FIX_T = {9.58: "dir", 62.00: "Er"}
GROUPS = []


def load_words(work):
    raw = json.load(open(os.path.join(work, "words.json")))
    out = []
    for w in raw:
        s = w["w"]
        if out and s.startswith("-"):
            out[-1]["w"] += s
            out[-1]["t1"] = w["e"]
            continue
        s = FIX_T.get(round(w["s"], 2), s)
        out.append({"w": s, "t0": w["s"], "t1": w["e"]})
    for o in out:
        o["w"] = FIX.get(o["w"], o["w"])
        o["red"] = o["w"].lower() in RED_WORDS
    groups, cur = [], []
    for w in out:
        if cur and (len(cur) >= 3 or sum(len(x["w"]) + 1 for x in cur) + len(w["w"]) > 17):
            groups.append(cur)
            cur = []
        cur.append(w)
        if w["w"][-1] in ".!?:":
            groups.append(cur)
            cur = []
    if cur:
        groups.append(cur)
    return groups


def _init(work):
    global GROUPS
    P.FONTS = os.path.join(work, "fonts")
    GROUPS = load_words(work)


def _job(args):
    i, dst = args
    if os.path.exists(dst):
        return
    try:
        frame(i / FPS).convert("RGB").save(dst, compress_level=1)
    except Exception:
        import traceback
        print("FEHLER", i / FPS, traceback.format_exc()[-2500:], flush=True)


# ------------------------------------------------------------------ Ton
def audio(work):
    sys.path.insert(0, os.path.join(ROOT, "boxer_roulette"))
    import audio as A
    SR = A.SR
    n = int(TOTAL * SR)
    out = np.zeros(n)

    def tt(d):
        return np.arange(int(d * SR)) / SR

    def add(sig, t, g=1.0):
        i = int(t * SR)
        m = min(len(sig), n - i)
        if m > 0 and i >= 0:
            out[i:i + m] += sig[:m] * g

    def ping():
        x = tt(0.5)
        return sum(np.sin(2 * np.pi * f * x) * np.exp(-x * 9) * a for f, a in ((1568, 0.35), (2349, 0.2)))

    def pop_snd():
        x = tt(0.12)
        return np.sin(2 * np.pi * (900 - 2500 * x) * x) * np.exp(-x * 40) * 0.5

    def ring(d):
        x = tt(d)
        on = (np.floor(x * 2.5) % 2 == 0)
        return (np.sin(2 * np.pi * 440 * x) + np.sin(2 * np.pi * 480 * x)) * 0.08 * on

    # Grundton: tiefer Drone + Puls (Kick alle 0,5 s), leiser in ruhigen Stellen
    x = tt(TOTAL)
    drone = sum(np.sin(2 * np.pi * 55 * m * x + m) / m for m in (1, 2, 3)) * 0.05
    drone *= 0.7 + 0.3 * np.sin(2 * np.pi * 0.07 * x)
    out += drone
    kt = tt(0.3)
    kick = np.sin(2 * np.pi * (48 * kt + 70 * (1 - np.exp(-kt * 30)) / 30)) * np.exp(-kt * 12)
    t = 0.0
    while t < TOTAL - 1.5:
        g = 0.18 if (T_DRAN <= t < T_2015 or t < T_EH) else 0.12
        if T_2015 <= t < T_2022:
            g = 0.22
        add(kick, t, g)
        if int(t * 2) % 2:
            add(A.hat(), t, 0.05)
        t += 0.5
    for t0, name, fn, col in SCENES[1:]:
        add(A.whoosh(0.4), t0 - 0.15, 0.35)
    for t in (0.15, T_N2, 11.94, T_STAN, T_FIRMA, T_THER, T_TESTS, T_STIMME, T_JUENG, T_HEIM, T_WARN + 0.3,
              T_NICHTS + 0.2, T_OPA + 0.3, T_GLAUBT, T_TYL2 + 0.6, T_2022, T_VERURT, T_SCHICK):
        add(ping(), t, 0.7)
    for i in range(4):
        add(pop_snd(), T_RAT + 0.4 + i * 0.35, 0.6)
    for i in range(4):
        add(pop_snd(), T_ERG + 0.2 + i * 0.25, 0.6)
    t = T_2014 + 0.3
    while t < T_9MRD + 0.4:
        add(A.tick(), t, 0.4)
        t += 0.07
    for h in HITS:
        add(A.boom(40, 1.2), h, 0.6)
        add(A.stamp_hit(), h, 0.5)
    add(ring(T_ANW - T_REPORTER), T_REPORTER, 1.0)
    add(A.stamp_hit(), T_KUEND + 0.7, 0.6)
    add(A.glitch_snd(0.4), T_ZUS, 0.6)
    add(A.sine_sweep(600, 60, 1.6) * np.exp(-tt(1.6) * 1.2) * 0.3, T_ZUS + 0.2, 1.0)
    add(A.boom(36, 1.8), T_NULL9, 0.6)
    add(A.bell(), T_RECHT, 0.5)
    for t in (T_FUNK + 0.3, T_FUNK + 0.8, T_FUNK + 1.3):
        add(ping() * 0.5, t, 0.4)
        add(pop_snd(), t, 0.4)
    out *= np.minimum(1, (TOTAL - np.arange(n) / SR) / 1.2)
    out = np.tanh(out * 1.2) * 0.85
    data = (np.stack([out, out], 1) * 32767).astype(np.int16)
    with wave.open(os.path.join(work, "beat.wav"), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())
    print("beat.wav", TOTAL)


def main():
    work = sys.argv[1]
    if "--audio" in sys.argv:
        audio(work)
        return
    dst = sys.argv[2]
    args = sys.argv[3:]
    jobs = int(args[args.index("--jobs") + 1]) if "--jobs" in args else 2
    if "--frames" in args:
        fl = [int(round(float(x) * FPS)) for x in args[args.index("--frames") + 1].split(",")]
    else:
        fl = list(range(int(TOTAL * FPS)))
    os.makedirs(dst, exist_ok=True)
    todo = [(i, os.path.join(dst, f"f{i:05d}.png")) for i in fl]
    with Pool(jobs, initializer=_init, initargs=(work,)) as p:
        p.map(_job, todo, chunksize=4)
    print(len(todo), "Frames")


if __name__ == "__main__":
    main()
