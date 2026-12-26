"""Gezeichnete Bildmotive im Rot/Schwarz-Stil (für Folien ohne Foto).

Jede Funktion bekommt lt (Sekunden seit Folienstart) und liefert eine RGBA-Ebene 1080x1920,
gezeichnet im oberen Bereich (y ~ 200..1120), damit der Text darunter Platz hat.
Zahlen sind gerundete reale Werte (Wirecard-Aktie, Xetra-Schlusskurse ca.).
"""
import math

import numpy as np
from PIL import Image, ImageDraw

import slides as K

W, H = K.W, K.H
INK = K.INK
PAPER = (236, 214, 206)
RED = (225, 30, 30)
TOP, BOT = 220, 1110


def _ease(x):
    x = min(max(x, 0.0), 1.0)
    return 1 - (1 - x) ** 3


def _lay():
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    return lay, ImageDraw.Draw(lay)


# ---------------- Aktienkurs
# (Jahr als Dezimalzahl, Kurs in Euro) – gerundet
KURS = [(2015.0, 33), (2015.5, 42), (2016.0, 45), (2016.5, 40), (2017.0, 48), (2017.5, 80), (2018.0, 95),
        (2018.4, 140), (2018.68, 191), (2018.9, 130), (2019.08, 98), (2019.3, 120), (2019.6, 140), (2019.95, 108),
        (2020.2, 95), (2020.45, 104), (2020.462, 40), (2020.465, 25), (2020.48, 2)]


def chart(lt, upto=2018.68, mark=None, crash=False):
    """Kurslinie wird bis 'upto' gezeichnet; mark=(jahr, text) markiert einen Punkt."""
    lay, d = _lay()
    x0, x1, y0, y1 = 90, 990, TOP + 60, BOT - 60
    t0, t1 = 2015.0, 2020.5
    pmax = 200

    def P(t, p):
        return x0 + (t - t0) / (t1 - t0) * (x1 - x0), y1 - p / pmax * (y1 - y0)
    # Raster
    for p in (50, 100, 150, 200):
        yy = P(t0, p)[1]
        d.line([(x0, yy), (x1, yy)], fill=INK + (70,), width=2)
        d.text((x0 - 4, yy - 34), f"{p} €", font=K.font(30), fill=INK + (150,))
    for yr in range(2015, 2021):
        xx = P(yr, 0)[0]
        d.line([(xx, y1), (xx, y1 + 14)], fill=INK + (200,), width=4)
        d.text((xx - 34, y1 + 18), str(yr), font=K.font(32), fill=INK + (200,))
    d.line([(x0, y1), (x1, y1)], fill=INK + (255,), width=6)
    # Linie (zeichnet sich)
    start = KURS[0][0] if not crash else 2019.9
    prog = _ease(lt / (1.1 if not crash else 0.9))
    tend = start + (upto - start) * prog if crash else KURS[0][0] + (upto - KURS[0][0]) * prog
    pts = []
    for i, (t, p) in enumerate(KURS):
        if t <= tend:
            pts.append(P(t, p))
        else:
            if i > 0 and KURS[i - 1][0] < tend:
                ta, pa = KURS[i - 1]
                f = (tend - ta) / (t - ta)
                pts.append(P(tend, pa + (p - pa) * f))
            break
    if len(pts) > 1:
        # Fläche
        poly = pts + [(pts[-1][0], y1), (pts[0][0], y1)]
        d.polygon(poly, fill=INK + (60,))
        d.line(pts, fill=INK + (255,), width=12, joint="curve")
        ex, ey = pts[-1]
        r = 18 + 6 * math.sin(lt * 8)
        d.ellipse([ex - r, ey - r, ex + r, ey + r], fill=INK + (255,))
    if mark and prog > 0.95:
        t, txt = mark
        mx, my = P(t, dict(KURS).get(t, 0))
        a = int(255 * _ease((lt - 1.0) / 0.3))
        f = K.font(64)
        tw = d.textlength(txt, font=f)
        bx = min(max(mx - tw / 2 - 20, 30), W - tw - 70)
        by = my - 130 if my > TOP + 200 else my + 40
        d.rectangle([bx, by, bx + tw + 40, by + 86], fill=INK + (a,))
        d.text((bx + 20, by + 4), txt, font=f, fill=(255, 60, 50, a))
    d.text((x0, TOP - 10), "WIRECARD-AKTIE (CA.)", font=K.font(40), fill=INK + (220,))
    return lay


# ---------------- DAX-Tafel
DAX = ["ADIDAS", "ALLIANZ", "BASF", "BAYER", "BEIERSDORF", "BMW", "COMMERZBANK", "CONTINENTAL", "COVESTRO",
       "DAIMLER", "DT. BANK", "DT. BÖRSE", "DT. POST", "DT. TELEKOM", "E.ON", "FRESENIUS", "HEIDELBERGCEMENT",
       "HENKEL", "INFINEON", "LINDE", "LUFTHANSA", "MERCK", "MÜNCHENER RÜCK", "RWE", "SAP", "SIEMENS",
       "THYSSENKRUPP", "VW", "VONOVIA"]


def dax_board(lt, out=False):
    lay, d = _lay()
    d.rectangle([60, TOP, 1020, BOT], fill=(12, 0, 0, 235), outline=INK + (255,), width=8)
    d.text((100, TOP + 20), "DAX 30", font=K.font(84), fill=(255, 60, 50, 255))
    names = [n for n in DAX if n != "COMMERZBANK"][:20]
    f = K.font(46)
    for i, n in enumerate(names):
        c, r = divmod(i, 10)
        d.text((110 + c * 450, TOP + 135 + r * 54), n, font=f, fill=(150, 30, 26, 255))
    hy = TOP + 135 + 10 * 54 + 40
    d.line([(80, hy - 20), (1000, hy - 20)], fill=(150, 30, 26, 255), width=3)
    if not out:
        k = _ease(lt / 0.5)
        txt = "WIRECARD"
        f2 = K.font(84)
        tw = d.textlength(txt, font=f2)
        x = 540 - tw / 2 + (1 - k) * 700
        d.rectangle([x - 20, hy - 6, x + tw + 20, hy + 96], fill=(255, 40, 40, 255))
        d.text((x, hy - 4), txt, font=f2, fill=INK + (255,))
    else:
        txt = "COMMERZBANK"
        f2 = K.font(84)
        tw = d.textlength(txt, font=f2)
        k = _ease((lt - 0.3) / 0.35)
        x = 540 - tw / 2 - k * 40
        y = hy - 4 + k * 0
        d.text((x, y), txt, font=f2, fill=(255, 60, 50, int(255 * (1 - 0.5 * k))))
        if k > 0:
            d.line([(x - 20, y + 56), (x - 20 + (tw + 40) * k, y + 50)], fill=(255, 255, 255, 255), width=14)
    return lay


# ---------------- Zeitung (ohne echten Titelkopf)
def paper(lt):
    lay, d = _lay()
    pg = Image.new("RGBA", (780, 900), PAPER + (255,))
    pd = ImageDraw.Draw(pg)
    pd.rectangle([0, 0, 779, 899], outline=INK + (255,), width=6)
    pd.rectangle([40, 40, 740, 120], fill=INK + (255,))
    pd.text((60, 46), "WIRTSCHAFT", font=K.font(62), fill=PAPER + (255,))
    pd.text((40, 150), "UNSTIMMIGKEITEN", font=K.font(96), fill=INK + (255,))
    pd.text((40, 250), "IN DEN BÜCHERN?", font=K.font(96), fill=INK + (255,))
    pd.rectangle([40, 380, 360, 620], fill=(120, 20, 20, 255))
    for y in range(380, 860, 34):
        x0 = 390 if y < 640 else 40
        pd.line([(x0, y), (740, y)], fill=INK + (120,), width=10)
    k = _ease(lt / 0.45)
    ang = (1 - k) * 25 - 6
    sc = 0.6 + 0.4 * k
    pg = pg.resize((int(780 * sc), int(900 * sc)), Image.BICUBIC).rotate(ang, expand=True, resample=Image.BICUBIC)
    lay.alpha_composite(pg, (int(540 - pg.width / 2), int(660 - pg.height / 2)))
    # Lupe
    if lt > 0.6:
        a = _ease((lt - 0.6) / 0.3)
        cx, cy = 700 + 30 * math.sin(lt * 2), 560 + 20 * math.cos(lt * 2.3)
        d = ImageDraw.Draw(lay)
        d.ellipse([cx - 120, cy - 120, cx + 120, cy + 120], outline=INK + (int(255 * a),), width=22)
        d.line([(cx + 85, cy + 85), (cx + 210, cy + 210)], fill=INK + (int(255 * a),), width=40)
    return lay


# ---------------- Prüfbericht mit Stempel
def stamp_doc(lt):
    lay, d = _lay()
    pg = Image.new("RGBA", (720, 940), PAPER + (255,))
    pd = ImageDraw.Draw(pg)
    pd.rectangle([0, 0, 719, 939], outline=INK + (255,), width=6)
    pd.text((50, 50), "JAHRESABSCHLUSS 2019", font=K.font(58), fill=INK + (255,))
    pd.text((50, 130), "BESTÄTIGUNGSVERMERK", font=K.font(44), fill=INK + (200,))
    for y in range(230, 880, 40):
        pd.line([(50, y), (670 - (y * 37) % 160, y)], fill=INK + (110,), width=10)
    lay.alpha_composite(pg.rotate(-3, expand=True, resample=Image.BICUBIC), (170, TOP - 10))
    k = (lt - 0.45) / 0.18
    if k > 0:
        kk = min(k, 1.0)
        sc = 2.2 - 1.2 * kk
        st = Image.new("RGBA", (760, 240), (0, 0, 0, 0))
        sd = ImageDraw.Draw(st)
        sd.rounded_rectangle([8, 8, 752, 232], radius=20, outline=(230, 20, 20, 255), width=16)
        f = K.font(150)
        tw = sd.textlength("VERWEIGERT", font=f)
        sd.text((380 - tw / 2, 18), "VERWEIGERT", font=f, fill=(230, 20, 20, 255))
        st = st.resize((int(760 * sc), int(240 * sc)), Image.BICUBIC).rotate(14, expand=True, resample=Image.BICUBIC)
        a = np.asarray(st).copy()
        a[..., 3] = (a[..., 3] * min(1.0, kk * 1.5)).astype(np.uint8)
        st = Image.fromarray(a)
        lay.alpha_composite(st, (int(540 - st.width / 2), int(680 - st.height / 2)))
    return lay


# ---------------- Treuhandkonto zählt auf 0
def account(lt):
    lay, d = _lay()
    d.rounded_rectangle([70, TOP + 40, 1010, BOT - 40], radius=40, fill=(12, 0, 0, 235), outline=INK + (255,),
                        width=8)
    d.text((120, TOP + 80), "TREUHANDKONTO · ASIEN", font=K.font(54), fill=(255, 60, 50, 255))
    d.line([(120, TOP + 170), (960, TOP + 170)], fill=(150, 30, 26, 255), width=4)
    d.text((120, TOP + 200), "KONTOSTAND", font=K.font(44), fill=(150, 30, 26, 255))
    k = _ease((lt - 0.6) / 1.4)
    v = 1_900_000_000 * (1 - k)
    s = f"{v:,.0f} €".replace(",", ".")
    f = K.font(108 if len(s) > 12 else 160)
    tw = d.textlength(s, font=f)
    col = (255, 60, 50, 255) if k < 1 else (255, 255, 255, 255)
    d.text((540 - tw / 2, TOP + 330), s, font=f, fill=col)
    if k >= 1:
        f3 = K.font(70)
        t3 = "KONTO NICHT GEFUNDEN"
        tw = d.textlength(t3, font=f3)
        blink = (lt * 3) % 1 < 0.7
        if blink:
            d.rectangle([540 - tw / 2 - 20, TOP + 600, 540 + tw / 2 + 20, TOP + 700], fill=(255, 40, 40, 255))
            d.text((540 - tw / 2, TOP + 606), t3, font=f3, fill=INK + (255,))
    return lay


# ---------------- Karte: München -> Minsk -> Moskau
CITY = {"MÜNCHEN": (11.6, 48.1), "MINSK": (27.6, 53.9), "MOSKAU": (37.6, 55.8), "BERLIN": (13.4, 52.5),
        "WIEN": (16.4, 48.2), "WARSCHAU": (21.0, 52.2), "KIEW": (30.5, 50.4)}


def _mp(lon, lat):
    return 90 + (lon - 8) / (40 - 8) * 900, BOT - 80 - (lat - 45) / (58 - 45) * (BOT - TOP - 160)


def route(lt, legs=1):
    lay, d = _lay()
    d.rectangle([60, TOP, 1020, BOT], fill=(40, 0, 0, 120), outline=INK + (255,), width=6)
    for lon in range(10, 41, 5):
        x, _ = _mp(lon, 45)
        d.line([(x, TOP), (x, BOT)], fill=INK + (60,), width=2)
    for lat in range(46, 58, 2):
        _, y = _mp(8, lat)
        d.line([(60, y), (1020, y)], fill=INK + (60,), width=2)
    for n, (lo, la) in CITY.items():
        x, y = _mp(lo, la)
        main = n in ("MÜNCHEN", "MINSK", "MOSKAU")
        r = 16 if main else 9
        d.ellipse([x - r, y - r, x + r, y + r], fill=INK + (255 if main else 140,))
        d.text((x + 22, y - 30), n, font=K.font(50 if main else 34), fill=INK + (255 if main else 140,))
    stops = ["MÜNCHEN", "MINSK", "MOSKAU"][:legs + 1]
    for i in range(len(stops) - 1):
        a, b = _mp(*CITY[stops[i]]), _mp(*CITY[stops[i + 1]])
        t0 = 0.2 if i == 0 or legs == 1 else 0.0
        if legs == 2 and i == 0:
            k = 1.0
        else:
            k = _ease((lt - t0) / 1.3)
        n = 40
        pts = []
        for j in range(int(n * k) + 1):
            f = j / n
            x = a[0] + (b[0] - a[0]) * f
            y = a[1] + (b[1] - a[1]) * f - math.sin(f * math.pi) * 120
            pts.append((x, y))
        for j in range(0, len(pts) - 1, 2):
            d.line([pts[j], pts[j + 1]], fill=(255, 50, 40, 255), width=10)
        if 0 < k < 1 or (i == len(stops) - 2):
            px, py = pts[-1]
            if len(pts) > 1:
                ang = math.atan2(pts[-1][1] - pts[-2][1], pts[-1][0] - pts[-2][0])
            else:
                ang = 0
            pl = [(36, 0), (-24, -10), (-30, -34), (-36, -34), (-28, -8), (-40, -6), (-46, -18), (-50, -18),
                  (-46, 0), (-50, 18), (-46, 18), (-40, 6), (-28, 8), (-36, 34), (-30, 34), (-24, 10)]
            ca, sa = math.cos(ang), math.sin(ang)
            poly = [(px + (u * ca - v * sa) * 1.5, py + (u * sa + v * ca) * 1.5) for u, v in pl]
            d.polygon(poly, fill=(255, 255, 255, 255), outline=INK + (255,))
    return lay


# ---------------- Gesucht-Plakat (Silhouette, kein Foto)
def wanted(lt):
    lay, d = _lay()
    k = _ease(lt / 0.4)
    pg = Image.new("RGBA", (700, 900), PAPER + (255,))
    pd = ImageDraw.Draw(pg)
    pd.rectangle([0, 0, 699, 899], outline=INK + (255,), width=10)
    f = K.font(150)
    tw = pd.textlength("GESUCHT", font=f)
    pd.text((350 - tw / 2, 20), "GESUCHT", font=f, fill=INK + (255,))
    pd.rectangle([120, 210, 580, 690], fill=(120, 20, 20, 255), outline=INK + (255,), width=8)
    pd.ellipse([250, 280, 450, 510], fill=INK + (255,))
    pd.pieslice([160, 500, 540, 860], 180, 360, fill=INK + (255,))
    pd.rectangle([120, 680, 580, 690], fill=INK + (255,))
    f2 = K.font(170)
    tw = pd.textlength("?", font=f2)
    pd.text((350 - tw / 2, 290), "?", font=f2, fill=(220, 40, 40, 255))
    f3 = K.font(76)
    tw = pd.textlength("JAN MARSALEK", font=f3)
    pd.text((350 - tw / 2, 715), "JAN MARSALEK", font=f3, fill=INK + (255,))
    f4 = K.font(40)
    t4 = "INTERNATIONAL GESUCHT"
    tw = pd.textlength(t4, font=f4)
    pd.text((350 - tw / 2, 820), t4, font=f4, fill=INK + (200,))
    pg = pg.rotate(-4 + 6 * (1 - k), expand=True, resample=Image.BICUBIC)
    sc = 0.95 + 0.05 * k
    pg = pg.resize((int(pg.width * sc), int(pg.height * sc)), Image.BICUBIC)
    a = np.asarray(pg).copy()
    a[..., 3] = (a[..., 3] * k).astype(np.uint8)
    pg = Image.fromarray(a)
    lay.alpha_composite(pg, (int(540 - pg.width / 2), int(670 - pg.height / 2 - (1 - k) * 200)))
    return lay


# ---------------- Handschellen
def cuffs(lt):
    lay, d = _lay()
    k = _ease(lt / 0.35)
    cx, cy = 540, 640
    sw = 1 - k
    for sgn in (-1, 1):
        x = cx + sgn * (190 + 260 * sw)
        r = 170
        d.ellipse([x - r, cy - r, x + r, cy + r], outline=INK + (255,), width=46)
        d.ellipse([x - r + 30, cy - r + 30, x + r - 30, cy + r - 30], outline=(150, 20, 20, 255), width=8)
        d.rectangle([x - sgn * 150 - 40, cy - 60, x - sgn * 150 + 40, cy + 60], fill=INK + (255,))
    for j in range(5):
        xx = cx - 90 + j * 45 - 0 * sw
        d.ellipse([xx - 26, cy - 20, xx + 26, cy + 20], outline=INK + (255,), width=14)
    if lt > 0.33:
        a = int(255 * max(0.0, 1 - (lt - 0.33) / 0.4))
        for j in range(10):
            ang = j / 10 * 2 * math.pi
            d.line([(cx + math.cos(ang) * 120, cy + math.sin(ang) * 120),
                    (cx + math.cos(ang) * 230, cy + math.sin(ang) * 230)], fill=(255, 255, 255, a), width=10)
    return lay


# ---------------- Gitter fahren zu
def bars(lt):
    lay, d = _lay()
    k = _ease(lt / 0.45)
    y1 = TOP - 200 + (BOT + 60 - TOP + 200) * k
    for x in range(80, 1040, 110):
        if y1 > -10:
            d.rectangle([x, -10, x + 40, y1], fill=INK + (255,))
            d.rectangle([x + 8, -10, x + 16, y1], fill=(90, 20, 20, 255))
    if y1 > 0:
        d.rectangle([40, y1 - 60, 1040, y1], fill=INK + (255,))
    d.rectangle([40, TOP + 120, 1040, TOP + 170], fill=INK + (255,)) if y1 > TOP + 170 else None
    return lay


# ---------------- Richterhammer
def gavel(lt):
    lay, d = _lay()
    hit = 0.55
    if lt < hit * 0.6:
        ang = 40 * _ease(lt / (hit * 0.6))
    elif lt < hit:
        ang = 40 * (1 - ((lt - hit * 0.6) / (hit * 0.4)) ** 2)
    else:
        ang = 5 * math.exp(-(lt - hit) * 8) * abs(math.sin((lt - hit) * 30))
    g = Image.new("RGBA", (1000, 1000), (0, 0, 0, 0))
    gd = ImageDraw.Draw(g)
    gd.rounded_rectangle([300, 428, 860, 482], radius=24, fill=INK + (255,))
    gd.rounded_rectangle([210, 270, 390, 630], radius=40, fill=INK + (255,))
    gd.rectangle([210, 310, 390, 330], fill=(120, 20, 20, 255))
    gd.rectangle([210, 570, 390, 590], fill=(120, 20, 20, 255))
    g = g.rotate(-ang, center=(860, 455), resample=Image.BICUBIC)
    ox, oy = 100, 250
    d.rounded_rectangle([190, 880, 610, 960], radius=24, fill=INK + (255,))
    d.rectangle([240, 960, 560, 1010], fill=(60, 0, 0, 255))
    lay.alpha_composite(g, (ox, oy))
    d = ImageDraw.Draw(lay)
    if lt >= hit:
        a = int(255 * max(0.0, 1 - (lt - hit) / 0.5))
        for j in range(7):
            ang2 = math.pi + j / 6 * math.pi
            d.line([(400 + math.cos(ang2) * 260, 880 + math.sin(ang2) * 90),
                    (400 + math.cos(ang2) * 420, 880 + math.sin(ang2) * 170)], fill=(255, 255, 255, a), width=10)
    return lay


ART = {"chart": chart, "dax": dax_board, "paper": paper, "stamp": stamp_doc, "account": account, "route": route,
       "wanted": wanted, "cuffs": cuffs, "bars": bars, "gavel": gavel}


def draw(name, lt, **kw):
    return ART[name](lt, **kw)
