"""Gezeichnete Motive für die Folge „OneCoin – die Kryptoqueen“ (Rot/Schwarz-Stil wie motifs.py).
Keine Gewalt: Münzen, Pakete, Pyramide, Bühne, Datenbank, Flug, Belohnung, Fragezeichen."""
import math

import numpy as np
from PIL import Image, ImageDraw

import motifs as M
import motifs_chapo as MC
import slides as K

W, H, INK, PAPER = M.W, M.H, M.INK, M.PAPER
TOP, BOT = M.TOP, M.BOT
_ease, _lay = M._ease, M._lay
RD = (255, 50, 40)
WH = (240, 235, 230)
GOLD = (255, 190, 60)
_ct = MC._ctext


def _coin(d, x, y, r, label="ONE", col=GOLD, a=255, font=None):
    d.ellipse([x - r, y - r, x + r, y + r], fill=col + (a,), outline=INK + (a,), width=max(4, int(r / 14)))
    d.ellipse([x - r * 0.78, y - r * 0.78, x + r * 0.78, y + r * 0.78], outline=INK + (a,), width=max(3, int(r / 22)))
    f = K.font(int(r * (0.62 if len(label) > 2 else 0.9)))
    tw = d.textlength(label, font=f)
    d.text((x - tw / 2, y - r * 0.5), label, font=f, fill=INK + (a,))


# ---------------- Große Münze (dreht sich)
def coin(lt, crossed=False, label="ONE"):
    lay, d = _lay()
    k = _ease(lt / 0.4)
    sx = abs(math.cos(lt * 2.2)) * 0.85 + 0.15 if not crossed else 1.0
    im = Image.new("RGBA", (760, 760), (0, 0, 0, 0))
    _coin(ImageDraw.Draw(im), 380, 380, 340, label)
    im = im.resize((max(8, int(760 * sx * k)), max(8, int(760 * k))), Image.BICUBIC)
    lay.alpha_composite(im, (int(540 - im.width / 2), int(660 - im.height / 2)))
    if crossed:
        kk = _ease((lt - 0.3) / 0.3)
        if kk > 0:
            d.line([(220, 360), (220 + 640 * kk, 360 + 600 * kk)], fill=RD + (255,), width=46)
    return lay


# ---------------- Bitcoin vs. OneCoin
def versus(lt, fade_b=False):
    lay, d = _lay()
    k1 = _ease(lt / 0.35)
    k2 = _ease((lt - 0.3) / 0.35)
    ab = int(255 * (1 - 0.75 * _ease((lt - 0.4) / 0.8))) if fade_b else 255
    _coin(d, 300, 640 - 60 * (1 - k1), 210, "₿" if False else "B", col=(200, 120, 40), a=int(ab * k1))
    _coin(d, 780, 640 - 60 * (1 - k2), 210 + (40 if fade_b else 0), "ONE", a=int(255 * k2))
    _ct(d, 540, 560, ">" if not fade_b else "", 160, WH + (int(255 * k2),))
    return lay


# ---------------- Lernpakete (Stufen mit Preisen)
def packages(lt):
    lay, d = _lay()
    tiers = [("100 €", 140), ("1.000 €", 230), ("10.000 €", 320), ("100.000 €", 420)]
    for i, (p, h) in enumerate(tiers):
        k = _ease((lt - i * 0.22) / 0.35)
        if k <= 0:
            continue
        x = 140 + i * 210
        y1 = 1000
        y0 = y1 - h * k
        d.rectangle([x, y0, x + 180, y1], fill=(110 + i * 25, 15, 15, 255), outline=INK + (255,), width=8)
        d.line([(x + 90, y0), (x + 90, y1)], fill=GOLD + (255,), width=10)
        d.line([(x, y0 + 40), (x + 180, y0 + 40)], fill=GOLD + (255,), width=10)
        f = K.font(46 if i < 3 else 40)
        tw = d.textlength(p, font=f)
        d.text((x + 90 - tw / 2, y0 - 70), p, font=f, fill=WH + (255,))
    for j in range(5):
        ph = (lt * 1.3 + j * 0.2) % 1
        _coin(d, 200 + j * 170, 330 + ph * 120, 46, "1", a=int(255 * (1 - ph)))
    return lay


# ---------------- Pyramide aus Köpfen, Geld fließt nach oben
def pyramid(lt):
    lay, d = _lay()
    rows = [1, 2, 3, 4, 5]
    for r, n in enumerate(rows):
        k = _ease((lt - r * 0.18) / 0.3)
        if k <= 0:
            continue
        y = 340 + r * 150
        for i in range(n):
            x = 540 + (i - (n - 1) / 2) * 175
            col = GOLD if r == 0 else (150 - r * 12, 20, 20)
            d.ellipse([x - 38, y - 70 * k, x + 38, y + 6 - 70 * k + 70 * k - 70 * (1 - k)], fill=col + (255,),
                      outline=INK + (255,), width=5)
            d.pieslice([x - 62, y + 10, x + 62, y + 130], 180, 360, fill=col + (255,), outline=INK + (255,), width=5)
    for j in range(6):
        ph = (lt * 0.9 + j / 6) % 1
        x = 540 + math.sin(j * 2.1) * 260 * (1 - ph)
        y = 1050 - ph * 720
        _ct(d, x, y, "€", 64, GOLD + (int(255 * (1 - ph) * _ease(lt / 0.5)),))
    return lay


# ---------------- Bühne: Scheinwerfer, Silhouette im Ballkleid
def stage(lt, promise=False):
    lay, d = _lay()
    for j, x in enumerate((180, 540, 900)):
        sw = math.sin(lt * 1.2 + j) * 60
        d.polygon([(x, TOP), (x - 40, TOP), (420 + sw, 1000), (660 + sw, 1000)], fill=(255, 230, 200, 40))
    d.rectangle([60, 1000, 1020, 1090], fill=(90, 10, 10, 255), outline=INK + (255,), width=8)
    k = _ease(lt / 0.4)
    cx = 540
    # Kleid
    d.polygon([(cx - 50, 700), (cx + 50, 700), (cx + 190, 1000), (cx - 190, 1000)], fill=(170, 20, 30, int(255 * k)),
              outline=INK + (255,))
    d.rectangle([cx - 45, 560, cx + 45, 710], fill=(170, 20, 30, int(255 * k)))
    d.ellipse([cx - 52, 440, cx + 52, 560], fill=INK + (int(255 * k),))
    d.ellipse([cx - 70, 420, cx + 70, 520], fill=INK + (int(255 * k),))  # Haare
    d.line([(cx + 45, 600), (cx + 130, 500)], fill=INK + (int(255 * k),), width=20)  # Arm hoch
    d.ellipse([cx + 118, 480, cx + 146, 508], fill=INK + (int(255 * k),))
    if promise:
        kk = _ease((lt - 0.2) / 0.4)
        _ct(d, 540, 250, "BITCOIN?", 110, WH + (int(255 * kk),))
        if kk > 0.5:
            d.line([(270, 320), (810, 320)], fill=RD + (255,), width=18)
    for j in range(8):  # Blitzlichter im Publikum
        ph = (lt * 2.5 + j * 0.31) % 1.0
        if ph < 0.1:
            x = 100 + j * 125
            d.ellipse([x - 14, 1060, x + 14, 1088], fill=(255, 255, 255, 230))
    return lay


# ---------------- Weltkugel mit Punkten (170 Länder)
def globe(lt):
    lay, d = _lay()
    cx, cy, r = 540, 660, 400
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(60, 8, 8, 255), outline=INK + (255,), width=10)
    rot = lt * 0.4
    for lat in (-60, -30, 0, 30, 60):
        ry = r * math.cos(math.radians(lat))
        y = cy - r * math.sin(math.radians(lat))
        d.ellipse([cx - ry, y - 6, cx + ry, y + 6], outline=INK + (120,), width=3)
    for lon in range(0, 180, 30):
        w = abs(math.cos(math.radians(lon) + rot)) * r
        d.ellipse([cx - w, cy - r, cx + w, cy + r], outline=INK + (120,), width=3)
    rng = np.random.default_rng(3)
    n = int(170 * _ease(lt / 1.5))
    for i in range(n):
        a = rng.uniform(0, 2 * math.pi)
        rr = r * math.sqrt(rng.uniform(0, 0.9))
        x, y = cx + rr * math.cos(a), cy + rr * math.sin(a)
        d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=GOLD + (255,))
    return lay


# ---------------- Sparschwein wird leer
def piggy(lt):
    lay, d = _lay()
    cx, cy = 540, 700
    d.ellipse([cx - 300, cy - 200, cx + 300, cy + 200], fill=(170, 30, 40, 255), outline=INK + (255,), width=10)
    d.ellipse([cx + 230, cy - 60, cx + 350, cy + 60], fill=(190, 40, 50, 255), outline=INK + (255,), width=8)
    d.ellipse([cx + 290, cy - 20, cx + 305, cy - 5], fill=INK + (255,))
    d.ellipse([cx + 315, cy - 20, cx + 330, cy - 5], fill=INK + (255,))
    d.polygon([(cx + 120, cy - 190), (cx + 170, cy - 290), (cx + 210, cy - 170)], fill=(170, 30, 40, 255),
              outline=INK + (255,))
    for x in (cx - 200, cx - 80, cx + 80, cx + 200):
        d.rectangle([x - 30, cy + 170, x + 30, cy + 270], fill=(150, 25, 35, 255), outline=INK + (255,), width=6)
    d.rectangle([cx - 80, cy - 205, cx + 80, cy - 185], fill=INK + (255,))
    ph = _ease(lt / 1.6)
    for j in range(6):
        k = _ease((lt - j * 0.15) / 0.6)
        if 0 < k < 1:
            _coin(d, cx + (j - 2.5) * 60, cy - 200 - 380 * k, 50, "€", a=int(255 * (1 - k)))
    _ct(d, 540, 280, "0 €" if ph > 0.95 else "", 120, RD + (255,))
    return lay


# ---------------- Datenbank statt Blockchain
def database(lt, payout=False):
    lay, d = _lay()
    x0, y0, x1 = 110, 330, 970
    d.rectangle([x0, y0, x1, 1050], fill=(30, 4, 4, 255), outline=INK + (255,), width=8)
    f = K.font(48)
    d.rectangle([x0, y0, x1, y0 + 90], fill=(110, 15, 15, 255))
    d.text((x0 + 30, y0 + 18), "KONTO", font=f, fill=WH + (255,))
    d.text((x0 + 520, y0 + 18), "COINS", font=f, fill=WH + (255,))
    rng = np.random.default_rng(int(lt * 6))
    for i in range(6):
        y = y0 + 120 + i * 100
        d.text((x0 + 30, y), f"#{10421 + i * 37}", font=f, fill=WH + (200,))
        v = 1000 + int((lt * 900 + i * 731) % 90000) if not payout else 15000 + i * 4200
        d.text((x0 + 520, y), f"{v:,}".replace(",", "."), font=f, fill=GOLD + (255,))
        d.line([(x0 + 10, y + 80), (x1 - 10, y + 80)], fill=INK + (120,), width=2)
    if not payout:
        kk = _ease((lt - 0.5) / 0.3)
        if kk > 0:
            st = Image.new("RGBA", (820, 170), (0, 0, 0, 0))
            sd = ImageDraw.Draw(st)
            sd.rectangle([6, 6, 814, 164], outline=RD + (255,), width=14)
            _ct(sd, 410, 28, "KEINE BLOCKCHAIN", 100, RD + (255,))
            st = st.rotate(8, expand=True, resample=Image.BICUBIC)
            s = 1.3 - 0.3 * kk
            st = st.resize((int(st.width * s), int(st.height * s)), Image.BICUBIC)
            lay.alpha_composite(st, (int(540 - st.width / 2), int(690 - st.height / 2)))
    else:
        kk = _ease((lt - 0.3) / 0.3)
        d.rounded_rectangle([250, 900, 830, 1020], radius=30, fill=(110, 15, 15, 255), outline=INK + (255,), width=8)
        _ct(d, 540, 918, "AUSZAHLEN", 74, WH + (255,))
        if kk > 0 and (lt * 4) % 1 < 0.6:
            d.rounded_rectangle([200, 560, 880, 760], radius=24, fill=(20, 0, 0, 240), outline=RD + (255,), width=10)
            _ct(d, 540, 600, "FEHLER", 120, RD + (255,))
    return lay


# ---------------- Flug Sofia -> Athen
def flight_sa(lt):
    lay, d = _lay()
    d.rectangle([60, TOP, 1020, BOT], fill=(40, 0, 0, 120), outline=INK + (255,), width=6)
    bg = [(120, 300), (980, 300), (990, 480), (820, 560), (700, 520), (560, 640), (640, 760), (560, 820),
          (660, 900), (600, 1060), (420, 1050), (360, 880), (300, 700), (160, 560)]
    d.polygon(bg, fill=(70, 10, 10, 255), outline=INK + (255,))
    pts = {"SOFIA": (560, 400), "ATHEN": (600, 980)}
    for n, (x, y) in pts.items():
        d.ellipse([x - 18, y - 18, x + 18, y + 18], fill=INK + (255,))
        d.text((x + 34, y - 34), n, font=K.font(60), fill=INK + (255,))
    a, b = pts["SOFIA"], pts["ATHEN"]
    k = _ease((lt - 0.15) / 1.4)
    n = 40
    pp = []
    for j in range(int(n * k) + 1):
        f = j / n
        pp.append((a[0] + (b[0] - a[0]) * f - math.sin(f * math.pi) * 150, a[1] + (b[1] - a[1]) * f))
    for j in range(0, len(pp) - 1, 2):
        d.line([pp[j], pp[j + 1]], fill=RD + (255,), width=10)
    if len(pp) > 1:
        px, py = pp[-1]
        ang = math.atan2(pp[-1][1] - pp[-2][1], pp[-1][0] - pp[-2][0])
        pl = [(36, 0), (-24, -10), (-30, -34), (-36, -34), (-28, -8), (-40, -6), (-46, -18), (-50, -18),
              (-46, 0), (-50, 18), (-46, 18), (-40, 6), (-28, 8), (-36, 34), (-30, 34), (-24, 10)]
        ca, sa = math.cos(ang), math.sin(ang)
        d.polygon([(px + (u * ca - v * sa) * 1.6, py + (u * sa + v * ca) * 1.6) for u, v in pl],
                  fill=(255, 255, 255, 255), outline=INK + (255,))
    return lay


# ---------------- Verschwunden: leerer Sitz / Fragezeichen über Karte
def question(lt, pins=True):
    lay, d = _lay()
    rng = np.random.default_rng(11)
    if pins:
        d.rectangle([60, TOP, 1020, BOT], fill=(40, 0, 0, 120), outline=INK + (255,), width=6)
        for i in range(9):
            k = _ease((lt - i * 0.12) / 0.3)
            if k <= 0:
                continue
            x, y = rng.uniform(150, 930), rng.uniform(320, 1040)
            _ct(d, x, y - 60 - 40 * (1 - k), "?", 110, (RD if i % 2 else WH) + (int(255 * k),))
    k = _ease(lt / 0.4)
    _ct(d, 540, 420, "?", int(520 * (0.8 + 0.2 * k) * (1 + 0.04 * math.sin(lt * 5))), RD + (int(255 * k),))
    return lay


# ---------------- Belohnung: Geldsack
def reward(lt):
    lay, d = _lay()
    k = _ease(lt / 0.4)
    cx, cy = 540, 740
    d.ellipse([cx - 280, cy - 230, cx + 280, cy + 300], fill=(120, 18, 18, 255), outline=INK + (255,), width=10)
    d.polygon([(cx - 90, cy - 230), (cx + 90, cy - 230), (cx + 150, cy - 360), (cx - 150, cy - 360)],
              fill=(120, 18, 18, 255), outline=INK + (255,))
    d.rectangle([cx - 110, cy - 250, cx + 110, cy - 215], fill=GOLD + (255,), outline=INK + (255,), width=5)
    _ct(d, cx, cy - 120, "$", 300, GOLD + (int(255 * k),))
    for j in range(7):
        ph = (lt * 1.1 + j / 7) % 1
        _coin(d, 160 + j * 125, 300 + ph * 140, 40, "$", a=int(220 * (1 - ph)))
    return lay


M.ART.update({"coin": coin, "versus": versus, "packages": packages, "pyramid": pyramid, "stage": stage,
              "globe": globe, "piggy": piggy, "database": database, "flight_sa": flight_sa, "question": question,
              "reward": reward})


# ---------------- Schwarzwald: Tannen, Fachwerkhäuser
def forest(lt):
    lay, d = _lay()
    for row, (y, sc, col) in enumerate(((620, 0.8, (60, 6, 6)), (820, 1.0, (90, 10, 10)), (1040, 1.25, (120, 14, 14)))):
        for i in range(8):
            x = 40 + i * 150 + (row % 2) * 70 + math.sin(lt * 0.8 + i) * 4
            k = _ease((lt - row * 0.15 - i * 0.03) / 0.3)
            h = 300 * sc * k
            for j in range(3):
                w = (110 - j * 28) * sc
                yy = y - j * h / 3.2
                d.polygon([(x - w, yy), (x + w, yy), (x, yy - h / 2)], fill=col + (255,), outline=INK + (255,))
    for i, x in enumerate((330, 600)):
        k = _ease((lt - 0.4 - i * 0.15) / 0.3)
        if k <= 0:
            continue
        y = 900
        d.rectangle([x, y - 170 * k, x + 200, y], fill=PAPER + (255,), outline=INK + (255,), width=6)
        d.polygon([(x - 20, y - 170 * k), (x + 220, y - 170 * k), (x + 100, y - 290 * k)], fill=(150, 20, 20, 255),
                  outline=INK + (255,))
        for xx in (x + 60, x + 140):
            d.line([(xx, y - 170 * k), (xx, y)], fill=INK + (255,), width=6)
        d.line([(x, y - 85 * k), (x + 200, y - 85 * k)], fill=INK + (255,), width=6)
    return lay


# ---------------- Arena mit Leuchtschrift
def arena(lt, word="WEMBLEY"):
    lay = stage(lt)
    d = ImageDraw.Draw(lay)
    k = _ease(lt / 0.3)
    d.rectangle([180, 250, 900, 380], fill=(20, 0, 0, 230), outline=GOLD + (int(255 * k),), width=8)
    on = (lt * 3) % 1 < 0.85
    _ct(d, 540, 262, word, 96, (GOLD if on else (120, 80, 20)) + (int(255 * k),))
    return lay


# ---------------- Abflugtafel
def board(lt):
    lay, d = _lay()
    d.rectangle([70, 300, 1010, 1040], fill=(16, 2, 2, 255), outline=INK + (255,), width=10)
    f = K.font(56)
    d.text((110, 330), "ABFLUG  SOFIA", font=f, fill=GOLD + (255,))
    rows = [("ATHEN", "25.10.", "AN BORD"), ("WIEN", "25.10.", "PLANMÄSSIG"), ("FRANKFURT", "25.10.", "PLANMÄSSIG"),
            ("LONDON", "25.10.", "VERSPÄTET"), ("ROM", "25.10.", "PLANMÄSSIG")]
    for i, (c, dt, st) in enumerate(rows):
        y = 450 + i * 110
        a = 255 if i == 0 or (lt * 2) % 1 < 0.9 else 160
        col = RD if i == 0 else WH
        if i == 0 and (lt * 2.5) % 1 > 0.7:
            col = WH
        d.text((110, y), c, font=f, fill=col + (a,))
        d.text((520, y), dt, font=f, fill=WH + (200,))
        d.text((720, y), st, font=K.font(44), fill=col + (a,))
        d.line([(90, y + 90), (990, y + 90)], fill=(60, 10, 10, 255), width=3)
    return lay


M.ART.update({"forest": forest, "arena": arena, "board": board})
