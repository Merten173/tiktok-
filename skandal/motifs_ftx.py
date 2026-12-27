"""Gezeichnete Motive für die Folge „FTX“ (gleicher Rot/Schwarz-Stil wie motifs.py)."""
import math

import numpy as np
from PIL import Image, ImageDraw

import motifs as M
import motifs_chapo as MC
import slides as K

W, H, INK, PAPER = M.W, M.H, M.INK, M.PAPER
TOP, BOT = M.TOP, M.BOT
_ease, _lay = M._ease, M._lay
RD = MC.RD
WH = (240, 235, 230)
_ctext = MC._ctext


def _logo(d, x, y, s, col=WH + (255,)):
    """Stilisiertes F aus drei Balken (wie Treppchen)."""
    d.rectangle([x + 0.35 * s, y, x + s, y + 0.22 * s], fill=col)
    d.rectangle([x, y + 0.3 * s, x + 0.3 * s, y + 0.52 * s], fill=col)
    d.rectangle([x + 0.35 * s, y + 0.3 * s, x + 0.78 * s, y + 0.52 * s], fill=col)
    d.rectangle([x + 0.35 * s, y + 0.6 * s, x + 0.6 * s, y + 0.82 * s], fill=col)


# ---------------- Fernseher mit Werbespot im Stadion
def superbowl(lt):
    lay, d = _lay()
    for j in range(9):  # Stadion-Ränge
        y = 900 + j * 26
        d.arc([-200 - j * 40, y - 300, 1280 + j * 40, y + 300], 200, 340, fill=(60 + j * 6, 5, 5, 255), width=14)
    k = _ease(lt / 0.4)
    x0, y0, x1, y1 = 150, 330, 930, 800
    d.rounded_rectangle([x0 - 20, y0 - 20, x1 + 20, y1 + 20], radius=26, fill=INK + (255,))
    flick = 0.85 + 0.15 * math.sin(lt * 30)
    d.rectangle([x0, y0, x1, y1], fill=(int(30 * flick), 0, 0, 255))
    if k > 0:
        a = int(255 * k)
        _logo(d, 250, 450, 220, WH + (a,))
        f = K.font(200)
        d.text((520, 430), "FTX", font=f, fill=WH + (a,))
    d.rectangle([520, 800, 560, 880], fill=INK + (255,))
    for j in range(6):  # Blitzlichter
        ph = (lt * 3 + j * 0.37) % 1.0
        if ph < 0.12:
            x = 120 + j * 160
            d.ellipse([x - 14, 940 - 14, x + 14, 940 + 14], fill=(255, 255, 255, 230))
    return lay


# ---------------- Sitzsack mit schlafender Figur
def beanbag(lt):
    lay, d = _lay()
    d.ellipse([200, 640, 880, 1060], fill=(110, 20, 20, 255), outline=INK + (255,), width=10)
    d.ellipse([260, 600, 820, 900], fill=(140, 28, 28, 255), outline=INK + (255,), width=8)
    # Figur
    d.ellipse([360, 560, 520, 720], fill=INK + (255,))
    for j in range(7):  # Locken
        a = j / 7 * math.pi + math.pi
        x = 440 + math.cos(a) * 90
        y = 640 + math.sin(a) * 90
        d.ellipse([x - 40, y - 40, x + 40, y + 40], fill=INK + (255,))
    d.rounded_rectangle([460, 680, 800, 820], radius=60, fill=INK + (255,))
    # Zzz
    for j in range(3):
        ph = (lt * 0.8 + j / 3) % 1.0
        f = K.font(70 + 30 * j)
        d.text((560 + ph * 140 + j * 30, 520 - ph * 240 - j * 60), "Z", font=f,
               fill=WH + (int(255 * math.sin(ph * math.pi)),))
    # Monitore im Hintergrund
    for j in range(3):
        x = 140 + j * 290
        d.rectangle([x, 260, x + 240, 420], fill=INK + (255,))
        d.rectangle([x + 14, 274, x + 226, 406], fill=(60, 0, 0, 255))
        pts = [(x + 20 + i * 20, 380 - 60 * abs(math.sin(i * 0.9 + j + lt * 2))) for i in range(11)]
        d.line(pts, fill=RD + (255,), width=5)
    return lay


# ---------------- Einfaches Auto
def toyota(lt):
    lay, d = _lay()
    k = _ease(lt / 0.6)
    ox = (1 - k) * -900
    y = 820
    d.rounded_rectangle([170 + ox, y - 170, 910 + ox, y], radius=40, fill=(150, 28, 28, 255), outline=INK + (255,), width=10)
    d.polygon([(330 + ox, y - 170), (420 + ox, y - 320), (690 + ox, y - 320), (790 + ox, y - 170)],
              fill=(150, 28, 28, 255), outline=INK + (255,))
    d.polygon([(370 + ox, y - 180), (440 + ox, y - 295), (540 + ox, y - 295), (540 + ox, y - 180)], fill=(40, 0, 0, 255))
    d.polygon([(560 + ox, y - 180), (560 + ox, y - 295), (675 + ox, y - 295), (750 + ox, y - 180)], fill=(40, 0, 0, 255))
    for wx in (330, 750):
        d.ellipse([wx - 85 + ox, y - 85, wx + 85 + ox, y + 85], fill=INK + (255,))
        d.ellipse([wx - 35 + ox, y - 35, wx + 35 + ox, y + 35], fill=(120, 110, 105, 255))
    d.rectangle([60, y + 85, 1020, y + 100], fill=INK + (255,))
    if k >= 1:
        for j in range(4):
            xx = 120 - j * 40 - (lt * 300 % 40)
            d.line([(xx, y - 120 + j * 30), (xx - 60, y - 120 + j * 30)], fill=INK + (160,), width=8)
    return lay


# ---------------- Zwei Firmen: FTX und Alameda, Geld fließt heimlich rüber
def twofirms(lt, flow=False):
    lay, d = _lay()
    boxes = [(110, 330, 470, 700, "FTX"), (610, 330, 970, 700, "ALAMEDA")]
    for i, (x0, y0, x1, y1, name) in enumerate(boxes):
        k = _ease((lt - i * 0.35) / 0.4)
        if k <= 0:
            continue
        dy = (1 - k) * 200
        d.rectangle([x0, y0 + dy, x1, y1 + dy], fill=INK + (255,))
        for r in range(4):
            for c in range(3):
                d.rectangle([x0 + 40 + c * 100, y0 + 60 + r * 70 + dy, x0 + 100 + c * 100, y0 + 100 + r * 70 + dy],
                            fill=(120, 20, 20, 255))
        _ctext(d, (x0 + x1) / 2, y1 + 30 + dy, name, 70, INK + (255,))
    if flow:
        for j in range(8):
            ph = (lt * 0.9 + j / 8) % 1.0
            x = 470 + ph * 140
            y = 520 - math.sin(ph * math.pi) * 140
            d.ellipse([x - 26, y - 26, x + 26, y + 26], fill=(255, 210, 90, 255), outline=INK + (255,), width=5)
            d.text((x - 12, y - 24), "$", font=K.font(40), fill=INK + (255,))
        d.line([(480, 900), (600, 900)], fill=RD + (255,), width=14)
        d.polygon([(600, 870), (650, 900), (600, 930)], fill=RD + (255,))
        _ctext(d, 540, 950, "KUNDENGELD", 52, INK + (255,))
    return lay


# ---------------- Wetten, Villa, Wahlurne
def spend(lt):
    lay, d = _lay()
    items = []
    k1 = _ease(lt / 0.35)
    if k1 > 0:  # Würfel
        s = 200
        x, y = 230, 560 - (1 - k1) * 300
        d.rounded_rectangle([x - s / 2, y - s / 2, x + s / 2, y + s / 2], radius=30, fill=WH + (255,), outline=INK + (255,), width=10)
        for px, py in ((-50, -50), (50, 50), (0, 0), (50, -50), (-50, 50)):
            d.ellipse([x + px - 18, y + py - 18, x + px + 18, y + py + 18], fill=INK + (255,))
    k2 = _ease((lt - 0.9) / 0.35)
    if k2 > 0:  # Villa mit Palme
        x, y = 540, 640 - (1 - k2) * 300
        d.rectangle([x - 120, y - 60, x + 120, y + 100], fill=WH + (255,), outline=INK + (255,), width=8)
        d.polygon([(x - 150, y - 60), (x, y - 170), (x + 150, y - 60)], fill=(150, 28, 28, 255), outline=INK + (255,))
        d.rectangle([x - 30, y + 20, x + 30, y + 100], fill=INK + (255,))
        d.line([(x + 170, y + 100), (x + 185, y - 120)], fill=INK + (255,), width=14)
        for a in range(5):
            ang = -math.pi / 2 + (a - 2) * 0.6
            d.line([(x + 185, y - 120), (x + 185 + math.cos(ang) * 90, y - 120 + math.sin(ang) * 60 + 40)],
                   fill=INK + (255,), width=14)
    k3 = _ease((lt - 1.9) / 0.35)
    if k3 > 0:  # Wahlurne
        x, y = 850, 600 - (1 - k3) * 300
        d.rectangle([x - 110, y - 40, x + 110, y + 160], fill=WH + (255,), outline=INK + (255,), width=8)
        d.rectangle([x - 60, y - 52, x + 60, y - 36], fill=INK + (255,))
        d.rectangle([x - 40, y - 160 + 70 * k3, x + 40, y - 50], fill=(255, 210, 90, 255), outline=INK + (255,), width=5)
        d.text((x - 14, y - 150 + 70 * k3), "$", font=K.font(50), fill=INK + (255,))
    return lay


# ---------------- Zeitungsbericht
def news(lt):
    lay, d = _lay()
    k = _ease(lt / 0.45)
    pg = Image.new("RGBA", (760, 820), PAPER + (255,))
    pd = ImageDraw.Draw(pg)
    pd.rectangle([0, 0, 759, 819], outline=INK + (255,), width=10)
    f = K.font(64)
    pd.text((380 - pd.textlength("KRYPTO-NEWS", font=f) / 2, 30), "KRYPTO-NEWS", font=f, fill=INK + (255,))
    pd.line([(40, 120), (720, 120)], fill=INK + (255,), width=6)
    f2 = K.font(92)
    for j, s in enumerate(["ALAMEDA:", "DIE ZAHLEN", "STIMMEN NICHT"]):
        pd.text((380 - pd.textlength(s, font=f2) / 2, 150 + j * 110), s, font=f2, fill=(150, 20, 20, 255) if j == 0 else INK + (255,))
    for j in range(6):
        pd.rectangle([60, 520 + j * 45, 700 - (j % 3) * 70, 540 + j * 45], fill=(170, 140, 132, 255))
    f3 = K.font(40)
    pd.text((60, 770), "2. NOVEMBER 2022", font=f3, fill=INK + (220,))
    pg = pg.rotate(-3 + 8 * (1 - k), expand=True, resample=Image.BICUBIC)
    a = np.asarray(pg).copy()
    a[..., 3] = (a[..., 3] * k).astype(np.uint8)
    lay.alpha_composite(Image.fromarray(a), (int(540 - pg.width / 2), int(670 - pg.height / 2 + (1 - k) * 220)))
    return lay


# ---------------- Ansturm: Schlange vor dem Schalter, Geld fliegt raus
def bankrun(lt):
    lay, d = _lay()
    d.rectangle([700, 300, 1000, 900], fill=INK + (255,))
    _logo(d, 770, 360, 160, (200, 30, 30, 255))
    d.rectangle([740, 600, 960, 900], fill=(60, 0, 0, 255))
    n = 9
    for j in range(n):
        x = 640 - j * 70 + math.sin(lt * 9 + j) * 6
        y = 820 + (j % 2) * 20
        d.ellipse([x - 28, y - 190, x + 28, y - 134], fill=INK + (255,))
        d.rounded_rectangle([x - 36, y - 130, x + 36, y], radius=20, fill=INK + (255,))
        d.line([(x + 30, y - 110), (x + 70, y - 160 - 15 * abs(math.sin(lt * 8 + j)))], fill=INK + (255,), width=12)
    for j in range(6):
        ph = (lt * 1.2 + j / 6) % 1.0
        x = 760 - ph * 500
        y = 560 - math.sin(ph * math.pi) * 300
        d.rectangle([x - 40, y - 22, x + 40, y + 22], fill=(255, 210, 90, 255), outline=INK + (255,), width=4)
    return lay


# ---------------- Leerer Tresor
def vault(lt):
    lay, d = _lay()
    cx, cy = 540, 660
    d.rounded_rectangle([170, 300, 910, 1040], radius=40, fill=INK + (255,))
    d.rectangle([230, 360, 850, 980], fill=(40, 0, 0, 255))
    for j in range(3):
        d.line([(240, 520 + j * 160), (840, 520 + j * 160)], fill=(80, 10, 10, 255), width=10)
    k = _ease(lt / 0.7)
    # Tür schwingt auf (perspektivisch schmaler)
    w = 620 * (1 - k) + 70 * k
    d.polygon([(230, 360), (230 + w, 360 + 40 * k), (230 + w, 980 - 40 * k), (230, 980)],
              fill=(120, 110, 105, 255), outline=INK + (255,))
    if w > 200:
        wx = 230 + w * 0.5
        d.ellipse([wx - 110 * w / 620, cy - 110, wx + 110 * w / 620, cy + 110], outline=INK + (255,), width=14)
    if k >= 1:
        a = int(255 * min(1.0, (lt - 0.7) / 0.3))
        _ctext(d, 570, 560, "0 $", 220, RD + (a,))
    return lay


# ---------------- Flug Bahamas -> New York
def flight_bs(lt):
    lay, d = _lay()
    d.rectangle([60, TOP, 1020, BOT], fill=(40, 0, 0, 120), outline=INK + (255,), width=6)
    usa = [(140, 300), (900, 300), (960, 380), (930, 520), (860, 600), (800, 700), (760, 860), (720, 880),
           (690, 760), (600, 720), (480, 740), (350, 700), (200, 600), (150, 450)]
    d.polygon(usa, fill=(70, 10, 10, 255), outline=INK + (255,))
    for (x, y, r) in ((830, 930, 26), (870, 970, 18), (800, 990, 14), (900, 1010, 12)):
        d.ellipse([x - r, y - r, x + r, y + r], fill=(110, 20, 20, 255), outline=INK + (255,))
    pts = {"BAHAMAS": (840, 960), "NEW YORK": (880, 420)}
    for n, (x, y) in pts.items():
        d.ellipse([x - 16, y - 16, x + 16, y + 16], fill=INK + (255,))
        d.text((x - 330, y - 20) if n == "BAHAMAS" else (x - 290, y + 22), n, font=K.font(52), fill=INK + (255,))
    a, b = pts["BAHAMAS"], pts["NEW YORK"]
    k = _ease((lt - 0.15) / 1.4)
    n = 40
    pp = []
    for j in range(int(n * k) + 1):
        f = j / n
        pp.append((a[0] + (b[0] - a[0]) * f + math.sin(f * math.pi) * 110, a[1] + (b[1] - a[1]) * f))
    for j in range(0, len(pp) - 1, 2):
        d.line([pp[j], pp[j + 1]], fill=RD + (255,), width=10)
    if len(pp) > 1:
        px, py = pp[-1]
        ang = math.atan2(pp[-1][1] - pp[-2][1], pp[-1][0] - pp[-2][0])
        pl = [(36, 0), (-24, -10), (-30, -34), (-36, -34), (-28, -8), (-40, -6), (-46, -18), (-50, -18),
              (-46, 0), (-50, 18), (-46, 18), (-40, 6), (-28, 8), (-36, 34), (-30, 34), (-24, 10)]
        ca, sa = math.cos(ang), math.sin(ang)
        d.polygon([(px + (u * ca - v * sa) * 1.5, py + (u * sa + v * ca) * 1.5) for u, v in pl],
                  fill=(255, 255, 255, 255), outline=INK + (255,))
    return lay


# ---------------- Geschworenenbank: 12 Köpfe, alle zeigen „schuldig“
def jury(lt):
    lay, d = _lay()
    d.rectangle([90, 760, 990, 1010], fill=INK + (255,))
    d.rectangle([90, 760, 990, 790], fill=(120, 20, 20, 255))
    for j in range(12):
        r, c = divmod(j, 6)
        x = 190 + c * 140 + r * 70
        y = 540 + r * 150
        d.ellipse([x - 42, y - 42, x + 42, y + 42], fill=INK + (255,))
        d.rounded_rectangle([x - 55, y + 46, x + 55, y + 180], radius=30, fill=INK + (255,))
        k = _ease((lt - 0.25 - j * 0.07) / 0.25)
        if k > 0:
            d.ellipse([x - 26, y - 140 - 40 * k, x + 26, y - 88 - 40 * k], fill=RD + (int(255 * k),))
    return lay


# ---------------- FTX-Schriftzug (gezeichnet), Kurs schießt hoch
def ftxlogo(lt):
    lay, d = _lay()
    k = _ease(lt / 0.5)
    d.rounded_rectangle([90, 330, 990, 760], radius=40, fill=INK + (255,))
    _logo(d, 160, 400, 290, WH + (int(255 * k),))
    f = K.font(260)
    d.text((500, 380 + (1 - k) * 60), "FTX", font=f, fill=WH + (int(255 * k),))
    pts = []
    for i in range(30):
        x = 110 + i * 29
        if x > 110 + 870 * _ease(lt / 1.6):
            break
        pts.append((x, 1040 - i * 7 - 40 * abs(math.sin(i * 1.3))))
    if len(pts) > 1:
        d.line(pts, fill=WH + (255,), width=8)
    return lay


M.ART.update({"ftxlogo": ftxlogo, "superbowl": superbowl, "beanbag": beanbag, "toyota": toyota, "twofirms": twofirms, "spend": spend,
              "news": news, "bankrun": bankrun, "vault": vault, "flight_bs": flight_bs, "jury": jury})
