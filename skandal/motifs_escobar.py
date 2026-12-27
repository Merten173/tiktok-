"""Gezeichnete Motive für die Folge „Pablo Escobar“ (Rot/Schwarz-Stil wie motifs.py)."""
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
DK = (70, 10, 10)
_ct = MC._ctext


def _bill(d, x, y, w=220, h=110, ang=0.0, col=(120, 150, 110), dirt=0.0):
    pts = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
    ca, sa = math.cos(ang), math.sin(ang)
    P = [(x + u * ca - v * sa, y + u * sa + v * ca) for u, v in pts]
    d.polygon(P, fill=col + (255,), outline=INK + (255,))
    d.line(P + [P[0]], fill=INK + (255,), width=5)
    d.ellipse([x - 26, y - 26, x + 26, y + 26], outline=INK + (255,), width=5)
    if dirt > 0:
        rng = np.random.default_rng(int(x * 7 + y))
        for _ in range(int(6 * dirt)):
            u, v = rng.uniform(-w / 2.4, w / 2.4), rng.uniform(-h / 2.6, h / 2.6)
            r = rng.uniform(8, 22)
            d.ellipse([x + u - r, y + v - r, x + u + r, y + v + r], fill=(60, 110, 50, 230))


def _stack(d, lt):
    for i in range(16):
        k = _ease((lt - i * 0.03) / 0.3)
        if k <= 0:
            continue
        col, row = i % 4, i // 4
        x = 270 + col * 180 + (row % 2) * 40
        y = 900 - row * 120 - (1 - k) * 400
        d.rectangle([x - 90, y - 55, x + 90, y + 55], fill=(110, 140, 100, 255), outline=INK + (255,), width=6)
        d.rectangle([x - 18, y - 55, x + 18, y + 55], fill=PAPER + (255,), outline=INK + (255,), width=4)


# ---------------- Geldberg
def cash(lt, mold=False):
    lay, d = _lay()
    _stack(d, lt)
    if mold:
        rng = np.random.default_rng(5)
        k = _ease((lt - 0.2) / 1.0)
        for _ in range(int(60 * k)):
            x, y = rng.uniform(200, 900), rng.uniform(480, 960)
            r = rng.uniform(10, 34)
            d.ellipse([x - r, y - r, x + r, y + r], fill=(70, 130, 60, 210))
    return lay


def _rat(d, x, y, s=1.0, flip=1, ph=0.0):
    body = [x - 80 * s * flip, y - 40 * s, x + 80 * s * flip, y + 40 * s]
    body = [min(body[0], body[2]), body[1], max(body[0], body[2]), body[3]]
    d.ellipse(body, fill=(60, 50, 50, 255), outline=INK + (255,), width=5)
    hx = x + 95 * s * flip
    d.polygon([(hx - 30 * s * flip, y - 30 * s), (hx + 45 * s * flip, y + 5 * s + 6 * math.sin(ph * 20)),
               (hx - 30 * s * flip, y + 32 * s)], fill=(60, 50, 50, 255), outline=INK + (255,))
    d.ellipse([hx - 40 * s, y - 52 * s, hx - 6 * s, y - 18 * s], fill=(200, 120, 120, 255), outline=INK + (255,), width=4)
    d.ellipse([hx + 4 * s * flip - 6, y - 10 * s - 6, hx + 4 * s * flip + 6, y - 10 * s + 6], fill=RD + (255,))
    tx = x - 80 * s * flip
    d.line([(tx, y), (tx - 60 * s * flip, y + 30 * s), (tx - 110 * s * flip, y + 10 * s)], fill=(200, 120, 120, 255),
           width=8)


# ---------------- Ratten im Geld
def rats(lt):
    lay, d = _lay()
    _stack(d, 10)
    for j, (x0, y0, fl) in enumerate(((-150, 1010, 1), (1230, 930, -1), (-200, 760, 1))):
        k = _ease((lt - j * 0.25) / 0.6)
        x = x0 + (480 if fl > 0 else -480) * k
        _rat(d, x, y0, 1.1, fl, lt + j)
    # Fraßspuren
    rng = np.random.default_rng(2)
    for _ in range(int(14 * _ease((lt - 0.6) / 0.8))):
        x, y = rng.uniform(260, 820), rng.uniform(520, 940)
        d.pieslice([x - 30, y - 30, x + 30, y + 30], 0, 200, fill=(20, 0, 0, 255))
    return lay


# ---------------- Forbes-Liste
def forbes(lt):
    lay, d = _lay()
    d.rectangle([110, TOP, 970, BOT], fill=PAPER + (255,), outline=INK + (255,), width=10)
    _ct(d, 540, TOP + 30, "MILLIARDÄRE 1987", 74, INK + (255,))
    d.line([(150, TOP + 130), (930, TOP + 130)], fill=INK + (255,), width=6)
    f = K.font(44)
    for i in range(10):
        y = TOP + 160 + i * 68
        if i == 4:
            continue
        d.text((160, y), f"{i + 1}.", font=f, fill=(120, 60, 55, 255))
        d.rectangle([260, y + 14, 260 + 300 + (i * 53) % 240, y + 40], fill=(170, 140, 132, 255))
    k = _ease((lt - 0.2) / 0.5)
    y = TOP + 160 + 4 * 68
    x = 140 + (1 - k) * 900
    d.rectangle([x, y - 6, x + 800, y + 60], fill=RD + (255,))
    d.text((x + 20, y), "?", font=f, fill=INK + (255,))
    d.text((x + 120, y), "PABLO ESCOBAR", font=f, fill=INK + (255,))
    d.text((x + 640, y), "$$$", font=f, fill=INK + (255,))
    _ct(d, 540, BOT - 90, "Forbes-Liste (Illustration)", 40, INK + (200,))
    return lay


# ---------------- Schmuggel: Flugzeug / Boot nach Norden
def smuggle(lt, what="plane"):
    lay, d = _lay()
    d.rectangle([60, TOP, 1020, BOT], fill=(40, 0, 0, 120), outline=INK + (255,), width=6)
    col = [(180, 980), (300, 1100), (520, 1100), (560, 960), (420, 860), (300, 880)]
    usa = [(300, 260), (980, 260), (1000, 520), (700, 560), (520, 520), (300, 480)]
    d.polygon(col, fill=(110, 20, 20, 255), outline=INK + (255,))
    d.polygon(usa, fill=(70, 10, 10, 255), outline=INK + (255,))
    d.text((210, 1000), "KOLUMBIEN", font=K.font(46), fill=INK + (255,))
    d.text((620, 300), "USA", font=K.font(70), fill=INK + (255,))
    k = _ease((lt - 0.1) / 1.2)
    a, b = (380, 940), (700, 470)
    x, y = a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k
    for j in range(int(20 * k)):
        f = j / 20
        d.ellipse([a[0] + (b[0] - a[0]) * f - 6, a[1] + (b[1] - a[1]) * f - 6,
                   a[0] + (b[0] - a[0]) * f + 6, a[1] + (b[1] - a[1]) * f + 6], fill=RD + (255,))
    if what == "plane":
        ang = math.atan2(b[1] - a[1], b[0] - a[0])
        pl = [(36, 0), (-24, -10), (-30, -34), (-36, -34), (-28, -8), (-40, -6), (-46, -18), (-50, -18),
              (-46, 0), (-50, 18), (-46, 18), (-40, 6), (-28, 8), (-36, 34), (-30, 34), (-24, 10)]
        ca, sa = math.cos(ang), math.sin(ang)
        d.polygon([(x + (u * ca - v * sa) * 2.2, y + (u * sa + v * ca) * 2.2) for u, v in pl],
                  fill=(255, 255, 255, 255), outline=INK + (255,))
    elif what == "boat":
        d.polygon([(x - 90, y), (x + 90, y), (x + 60, y + 50), (x - 60, y + 50)], fill=(255, 255, 255, 255),
                  outline=INK + (255,))
        d.rectangle([x - 30, y - 50, x + 30, y], fill=(255, 255, 255, 255), outline=INK + (255,), width=4)
        for j in range(3):
            d.arc([x - 140 - j * 40, y + 30, x - 60 - j * 40, y + 80], 200, 340, fill=INK + (255,), width=5)
    else:
        for j in range(int(8 * k)):
            px, py = 320 + (j % 4) * 140, 700 + (j // 4) * 140
            d.rectangle([px, py, px + 110, py + 110], fill=(200, 170, 130, 255), outline=INK + (255,), width=5)
            _ct(d, px + 55, py + 22, "?", 60, RD + (255,))
    return lay


# ---------------- Grabsteine
def tombs(lt, tag=False):
    lay, d = _lay()
    d.rectangle([60, 1000, 1020, 1030], fill=INK + (255,))
    for j, x in enumerate((230, 540, 850)):
        k = _ease((lt - j * 0.15) / 0.4)
        if k <= 0:
            continue
        y = 1000 + (1 - k) * 300
        d.rounded_rectangle([x - 120, y - 380, x + 120, y], radius=110, fill=(150, 140, 140, 255),
                            outline=INK + (255,), width=8)
        d.line([(x, y - 320), (x, y - 180)], fill=INK + (255,), width=12)
        d.line([(x - 50, y - 270), (x + 50, y - 270)], fill=INK + (255,), width=12)
        if tag:
            d.polygon([(x + 40, y - 120), (x + 160, y - 160), (x + 180, y - 100), (x + 60, y - 60)],
                      fill=PAPER + (255,), outline=INK + (255,))
            d.text((x + 70, y - 140), "$", font=K.font(56), fill=RD + (255,))
    return lay


# ---------------- Zoo-Silhouetten
def zoo(lt):
    lay, d = _lay()
    d.rectangle([60, 1000, 1020, 1030], fill=INK + (255,))
    k = _ease(lt / 0.5)
    y = 1000 + (1 - k) * 200
    # Giraffe
    d.ellipse([150, y - 330, 360, y - 210], fill=INK + (255,))
    for xx in (165, 205, 300, 335):
        d.rectangle([xx, y - 240, xx + 18, y], fill=INK + (255,))
    d.polygon([(300, y - 300), (350, y - 300), (420, y - 640), (385, y - 650)], fill=INK + (255,))
    d.polygon([(375, y - 640), (430, y - 670), (470, y - 630), (420, y - 615)], fill=INK + (255,))
    d.line([(395, y - 660), (390, y - 700)], fill=INK + (255,), width=8)
    d.line([(412, y - 664), (412, y - 704)], fill=INK + (255,), width=8)
    # Elefant
    d.ellipse([480, y - 360, 760, y - 120], fill=INK + (255,))
    for xx in (510, 570, 660, 710):
        d.rectangle([xx, y - 170, xx + 40, y], fill=INK + (255,))
    d.ellipse([700, y - 400, 840, y - 260], fill=INK + (255,))
    d.line([(820, y - 300), (860, y - 150), (840, y - 80)], fill=INK + (255,), width=34)
    d.ellipse([650, y - 380, 740, y - 250], fill=(90, 15, 15, 255))
    # Nilpferd
    d.ellipse([800, y - 170, 1010, y - 20], fill=INK + (255,))
    d.ellipse([760, y - 160, 860, y - 70], fill=INK + (255,))
    for xx in (830, 960):
        d.rectangle([xx, y - 50, xx + 30, y], fill=INK + (255,))
    return lay


# ---------------- Plata o plomo: Münze und Patrone
def plata(lt, hl=None):
    lay, d = _lay()
    cx1, cx2, cy = 280, 800, 640
    k = _ease(lt / 0.4)
    r = 160 * k
    a1 = 255 if hl in (None, "plata") else 90
    a2 = 255 if hl in (None, "plomo") else 90
    d.ellipse([cx1 - r, cy - r, cx1 + r, cy + r], fill=(200, 200, 210, a1), outline=INK + (255,), width=10)
    if k > 0.5:
        _ct(d, cx1, cy - 80, "$", 150, INK + (a1,))
    bh = 100 + 280 * k
    d.rounded_rectangle([cx2 - 70, cy - bh / 2 + 80, cx2 + 70, cy + bh / 2], radius=10, fill=(200, 150, 60, a2),
                        outline=INK + (255,), width=8)
    d.pieslice([cx2 - 70, cy - bh / 2 - 40, cx2 + 70, cy - bh / 2 + 200], 180, 360, fill=(150, 90, 60, a2),
               outline=INK + (255,), width=8)
    _ct(d, cx1, cy + 230, "PLATA", 70, INK + (a1,))
    _ct(d, cx2, cy + 230, "PLOMO", 70, INK + (a2,))
    _ct(d, 540, cy - 60, "ODER", 60, (240, 235, 230, 220))
    return lay


# ---------------- Flugzeug + Explosion
def planebomb(lt):
    lay, d = _lay()
    x = 540 - 300 + 300 * min(lt / 0.5, 1)
    y = 600
    pl = [(250, 0), (150, -40), (-200, -40), (-260, -120), (-300, -120), (-270, -30), (-320, 0), (-270, 30),
          (150, 40)]
    boom = _ease((lt - 0.5) / 0.3)
    if boom < 1:
        d.polygon([(x + u, y + v) for u, v in pl], fill=(240, 240, 240, 255), outline=INK + (255,))
        d.polygon([(x - 40, y), (x + 60, y), (x - 20, y + 180), (x - 100, y + 180)], fill=(220, 220, 220, 255),
                  outline=INK + (255,))
        for j in range(6):
            d.ellipse([x + 60 - j * 50, y - 20, x + 84 - j * 50, y + 4], fill=INK + (255,))
    if boom > 0:
        rng = np.random.default_rng(4)
        R = 80 + 380 * boom
        pts = []
        for j in range(24):
            a = j / 24 * 2 * math.pi
            rr = R * (0.65 + 0.35 * rng.random()) * (1.0 if j % 2 else 0.6)
            pts.append((x + math.cos(a) * rr, y + math.sin(a) * rr))
        d.polygon(pts, fill=(255, 200, 60, 255), outline=INK + (255,))
        pts2 = [(x + (px - x) * 0.55, y + (py - y) * 0.55) for px, py in pts]
        d.polygon(pts2, fill=RD + (255,))
    return lay


# ---------------- Fußballplatz
def pitch(lt):
    lay, d = _lay()
    k = _ease(lt / 0.4)
    w, h = 820 * k, 620 * k
    cx, cy = 540, 660
    d.rectangle([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], fill=(110, 20, 20, 255), outline=(240, 235, 230, 255),
                width=8)
    if k > 0.6:
        d.line([(cx, cy - h / 2), (cx, cy + h / 2)], fill=(240, 235, 230, 255), width=8)
        d.ellipse([cx - 90, cy - 90, cx + 90, cy + 90], outline=(240, 235, 230, 255), width=8)
        d.rectangle([cx - w / 2, cy - 130, cx - w / 2 + 120, cy + 130], outline=(240, 235, 230, 255), width=8)
        d.rectangle([cx + w / 2 - 120, cy - 130, cx + w / 2, cy + 130], outline=(240, 235, 230, 255), width=8)
        bx = cx - 200 + 400 * ((lt * 0.8) % 1)
        d.ellipse([bx - 26, cy + 120 - 26, bx + 26, cy + 120 + 26], fill=(255, 255, 255, 255), outline=INK + (255,),
                  width=5)
    return lay


# ---------------- Brennende Scheine
def fire(lt):
    lay, d = _lay()
    rng = np.random.default_rng(9)
    for j in range(10):
        _bill(d, 300 + (j % 5) * 120, 960 - (j // 5) * 60, ang=rng.uniform(-0.4, 0.4), dirt=0)
    for j in range(26):
        ph = (lt * 1.6 + j / 26) % 1
        x = 270 + (j * 37) % 540 + 30 * math.sin(lt * 5 + j)
        y = 930 - ph * 520
        r = (1 - ph) * 90 + 20
        col = (255, 220, 80) if j % 3 == 0 else ((255, 120, 40) if j % 3 == 1 else RD)
        d.ellipse([x - r * 0.6, y - r, x + r * 0.6, y + r * 0.4], fill=col + (int(230 * (1 - ph) + 25),))
    return lay


# ---------------- Telefon wird geortet
def phone(lt):
    lay, d = _lay()
    cx, cy = 540, 680
    d.rounded_rectangle([cx - 140, cy - 260, cx + 140, cy + 260], radius=40, fill=INK + (255,))
    d.rounded_rectangle([cx - 115, cy - 210, cx + 115, cy + 200], radius=14, fill=(110, 20, 20, 255))
    _ct(d, cx, cy - 80, "ANRUF", 60, (240, 235, 230, 255))
    for j in range(3):
        ph = (lt * 1.2 + j / 3) % 1
        r = 180 + ph * 300
        d.arc([cx - r, cy - r, cx + r, cy + r], 200, 340, fill=RD + (int(255 * (1 - ph)),), width=12)
        d.arc([cx - r, cy - r, cx + r, cy + r], 20, 160, fill=RD + (int(255 * (1 - ph)),), width=12)
    k = _ease((lt - 0.6) / 0.5)
    if k > 0:
        r = 330 - 130 * k
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(240, 235, 230, 255), width=8)
        d.line([(cx - r - 60, cy), (cx + r + 60, cy)], fill=(240, 235, 230, 255), width=6)
        d.line([(cx, cy - r - 60), (cx, cy + r + 60)], fill=(240, 235, 230, 255), width=6)
    return lay


# ---------------- Über die Dächer
def roofs(lt):
    lay, d = _lay()
    for j, (x0, w, h) in enumerate(((0, 300, 420), (300, 260, 360), (560, 280, 450), (840, 260, 380))):
        top = 1100 - h
        d.rectangle([x0, top, x0 + w, 1110], fill=(60, 8, 8, 255), outline=INK + (255,), width=6)
        d.polygon([(x0 - 10, top), (x0 + w / 2, top - 90), (x0 + w + 10, top)], fill=(110, 20, 20, 255),
                  outline=INK + (255,))
        for r in range(2):
            for c in range(2):
                d.rectangle([x0 + 50 + c * 110, top + 60 + r * 120, x0 + 110 + c * 110, top + 140 + r * 120],
                            fill=(255, 200, 90, 200))
    k = (lt * 0.55) % 1
    x = 80 + 900 * k
    y = 700 - 40 * abs(math.sin(lt * 9))
    d.ellipse([x - 26, y - 150, x + 26, y - 98], fill=INK + (255,))
    d.line([(x, y - 98), (x - 10, y - 20)], fill=INK + (255,), width=26)
    sw = math.sin(lt * 14) * 40
    d.line([(x - 10, y - 20), (x - 10 + sw, y + 50)], fill=INK + (255,), width=20)
    d.line([(x - 10, y - 20), (x - 10 - sw, y + 50)], fill=INK + (255,), width=20)
    d.line([(x, y - 80), (x + sw, y - 30)], fill=INK + (255,), width=16)
    for j in range(3):
        bx = 1080 - ((lt * 1.5 + j / 3) % 1) * 1000
        d.line([(bx, 300 + j * 50), (bx - 60, 300 + j * 50)], fill=(240, 235, 230, 160), width=6)
    return lay


# ---------------- Steckbrief (nach motifs_chapo.wanted2)
def wanted_e(lt):
    name, top = "ESCOBAR", "ENTKOMMEN"
    lay, d = _lay()
    k = _ease(lt / 0.4)
    pg = Image.new("RGBA", (700, 900), PAPER + (255,))
    pd = ImageDraw.Draw(pg)
    pd.rectangle([0, 0, 699, 899], outline=INK + (255,), width=10)
    f = K.font(120)
    pd.text((350 - pd.textlength(top, font=f) / 2, 40), top, font=f, fill=INK + (255,))
    pd.rectangle([120, 210, 580, 690], fill=(120, 20, 20, 255), outline=INK + (255,), width=8)
    pd.ellipse([250, 280, 450, 510], fill=INK + (255,))
    pd.pieslice([160, 500, 540, 860], 180, 360, fill=INK + (255,))
    pd.rectangle([120, 680, 580, 690], fill=INK + (255,))
    f3 = K.font(84)
    pd.text((350 - pd.textlength(name, font=f3) / 2, 715), name, font=f3, fill=INK + (255,))
    f4 = K.font(40)
    t4 = "KOLUMBIEN 1992"
    pd.text((350 - pd.textlength(t4, font=f4) / 2, 825), t4, font=f4, fill=INK + (200,))
    pg = pg.rotate(-4 + 6 * (1 - k), expand=True, resample=Image.BICUBIC)
    a = np.asarray(pg).copy()
    a[..., 3] = (a[..., 3] * k).astype(np.uint8)
    pg = Image.fromarray(a)
    lay.alpha_composite(pg, (int(540 - pg.width / 2), int(670 - pg.height / 2 - (1 - k) * 200)))
    return lay



M.ART.update({"wanted_e": wanted_e, "cash": cash, "rats": rats, "forbes": forbes, "smuggle": smuggle, "tombs": tombs, "zoo": zoo,
              "plata": plata, "planebomb": planebomb, "pitch": pitch, "fire": fire, "phone": phone, "roofs": roofs})
