"""Zusätzliche gezeichnete Motive für die Folge „El Chapo“ (gleicher Rot/Schwarz-Stil wie motifs.py)."""
import math

import numpy as np
from PIL import Image, ImageDraw

import motifs as M
import slides as K

W, H, INK, PAPER = M.W, M.H, M.INK, M.PAPER
TOP, BOT = M.TOP, M.BOT
_ease, _lay = M._ease, M._lay
RD = (255, 50, 40)


def _ctext(d, x, y, s, size, fill):
    f = K.font(size)
    d.text((x - d.textlength(s, font=f) / 2, y), s, font=f, fill=fill)


# ---------------- Orangen (Kindheit)
def oranges(lt):
    lay, d = _lay()
    d.polygon([(170, 760), (910, 760), (850, 1060), (230, 1060)], fill=INK + (255,))
    for j in range(3):
        d.line([(200 + j * 6, 840 + j * 75), (880 - j * 6, 840 + j * 75)], fill=(90, 20, 20, 255), width=8)
    rng = np.random.default_rng(3)
    pts = [(260 + (i % 6) * 112 + (i // 6) * 50, 700 - (i // 6) * 92) for i in range(15)]
    for i, (x, y) in enumerate(pts):
        k = _ease((lt - i * 0.05) / 0.35)
        if k <= 0:
            continue
        yy = y - (1 - k) * 500
        r = 62
        d.ellipse([x - r, yy - r, x + r, yy + r], fill=RD + (255,), outline=INK + (255,), width=6)
        d.ellipse([x - 26, yy - 40, x - 6, yy - 20], fill=(255, 150, 130, 200))
        d.line([(x, yy - r), (x + 10, yy - r - 22)], fill=INK + (255,), width=6)
        rng.random()
    return lay


# ---------------- Grenztunnel im Querschnitt (Kokain rollt rüber)
def border(lt):
    lay, d = _lay()
    gy = 520
    d.rectangle([60, TOP, 1020, gy], fill=(40, 0, 0, 110))
    d.rectangle([60, gy, 1020, BOT], fill=(25, 0, 0, 235), outline=INK + (255,), width=6)
    _ctext(d, 290, TOP + 40, "MEXIKO", 70, INK + (255,))
    _ctext(d, 790, TOP + 40, "USA", 70, INK + (255,))
    for x in range(520, 561, 20):
        d.rectangle([x, gy - 230, x + 8, gy], fill=INK + (255,))
    d.rectangle([510, gy - 240, 570, gy - 225], fill=INK + (255,))
    for i in range(10):
        xx = 80 + i * 100
        d.line([(xx, gy + 40 + (i % 3) * 30), (xx + 50, gy + 60 + (i % 3) * 30)], fill=(110, 30, 25, 255), width=4)
    k = _ease(lt / 1.0)
    ty0, ty1 = 820, 900
    x0, x1 = 170, 170 + (910 - 170) * k
    d.rectangle([150, gy, 190, ty1], fill=(70, 10, 10, 255))
    d.rectangle([x0, ty0, x1, ty1], fill=(70, 10, 10, 255), outline=INK + (255,), width=4)
    if k >= 1:
        d.rectangle([890, gy, 930, ty1], fill=(70, 10, 10, 255))
    d.line([(x0, ty1 - 12), (x1, ty1 - 12)], fill=INK + (255,), width=5)
    for xx in np.arange(x0 + 20, x1, 90):
        d.ellipse([xx - 9, ty0 + 14, xx + 9, ty0 + 32], fill=(255, 230, 120, 255))
    if k > 0.3:
        for j in range(4):
            px = 190 + ((lt * 260 + j * 190) % max(1, (x1 - 230)))
            d.rectangle([px, ty1 - 60, px + 70, ty1 - 16], fill=(240, 230, 220, 255), outline=INK + (255,), width=4)
            d.ellipse([px + 6, ty1 - 18, px + 22, ty1 - 2], fill=INK + (255,))
            d.ellipse([px + 48, ty1 - 18, px + 64, ty1 - 2], fill=INK + (255,))
    for j in range(5):
        xx = 600 + j * 70
        d.line([(xx, gy + 10), (xx + 30, gy + 40)], fill=(180, 40, 40, 160), width=3)
    return lay


# ---------------- Forbes-artige Milliardärsliste (ohne Logo)
def richlist(lt):
    lay, d = _lay()
    d.rectangle([110, TOP, 970, BOT], fill=PAPER + (255,), outline=INK + (255,), width=10)
    _ctext(d, 540, TOP + 30, "MILLIARDÄRE 2009", 74, INK + (255,))
    d.line([(150, TOP + 130), (930, TOP + 130)], fill=INK + (255,), width=6)
    f = K.font(44)
    for i in range(10):
        y = TOP + 160 + i * 68
        if i == 6:
            continue
        d.text((160, y), f"{695 + i}.", font=f, fill=(120, 60, 55, 255))
        d.rectangle([290, y + 14, 290 + 300 + (i * 53) % 240, y + 40], fill=(170, 140, 132, 255))
        d.text((790, y), "1,0", font=f, fill=(120, 60, 55, 255))
    k = _ease((lt - 0.2) / 0.5)
    y = TOP + 160 + 6 * 68
    x = 140 + (1 - k) * 900
    d.rectangle([x, y - 6, x + 800, y + 60], fill=RD + (255,))
    d.text((x + 20, y), "701.", font=f, fill=INK + (255,))
    d.text((x + 150, y), "JOAQUÍN GUZMÁN", font=f, fill=INK + (255,))
    d.text((x + 650, y), "1,0", font=f, fill=INK + (255,))
    _ctext(d, 540, BOT - 90, "Vermögen in Mrd. US-Dollar", 40, INK + (200,))
    return lay


# ---------------- Wäschewagen
def cart(lt):
    lay, d = _lay()
    shake = math.sin(lt * 40) * 6 * max(0.0, 1 - lt / 1.2)
    x0, y0 = 250 + shake, 470
    d.rectangle([x0, y0, x0 + 580, y0 + 430], fill=(120, 110, 105, 255), outline=INK + (255,), width=10)
    for j in range(5):
        d.line([(x0 + 20, y0 + 60 + j * 75), (x0 + 560, y0 + 60 + j * 75)], fill=(90, 80, 78, 255), width=6)
    for j in range(7):
        cx = x0 + 60 + j * 78
        d.ellipse([cx - 60, y0 - 70 + (j % 2) * 20, cx + 60, y0 + 40], fill=(235, 225, 220, 255),
                  outline=(150, 140, 135, 255), width=4)
    for wx in (x0 + 60, x0 + 520):
        d.ellipse([wx - 45, y0 + 430, wx + 45, y0 + 520], fill=INK + (255,))
    k = _ease((lt - 0.5) / 0.4)
    if k > 0:
        f = K.font(220)
        s = "?"
        d.text((x0 + 290 - d.textlength(s, font=f) / 2, y0 + 80), s, font=f, fill=RD + (int(255 * k),))
    return lay


# ---------------- Überwachungsmonitor: Zelle mit Dusche, Figur verschwindet
def cctv(lt, gone=False):
    lay, d = _lay()
    d.rectangle([60, TOP + 40, 1020, BOT - 40], fill=(18, 18, 18, 255), outline=INK + (255,), width=12)
    sx0, sy0, sx1, sy1 = 90, TOP + 70, 990, BOT - 70
    d.rectangle([sx0, sy0, sx1, sy1], fill=(70, 75, 72, 255))
    d.polygon([(sx0, sy1), (sx1, sy1), (sx1 - 150, sy1 - 230), (sx0 + 150, sy1 - 230)], fill=(95, 98, 95, 255))
    d.rectangle([sx0 + 80, sy1 - 360, sx0 + 330, sy1 - 260], fill=(110, 110, 105, 255), outline=(40, 40, 40, 255),
                width=4)
    d.rectangle([sx1 - 330, sy0 + 120, sx1 - 120, sy1 - 230], fill=(85, 92, 95, 255), outline=(40, 40, 40, 255),
                width=6)
    d.rectangle([sx1 - 250, sy0 + 330, sx1 - 160, sy1 - 230], fill=(40, 42, 44, 255))
    d.line([(sx1 - 225, sy0 + 150), (sx1 - 225, sy0 + 190)], fill=(30, 30, 30, 255), width=6)
    d.ellipse([sx1 - 245, sy0 + 185, sx1 - 205, sy0 + 205], fill=(30, 30, 30, 255))
    if not gone:
        k = _ease(lt / 1.6)
        px = sx0 + 330 + (sx1 - 205 - (sx0 + 330)) * k
        py = sy1 - 200 - 40 * k
        sc = 1 - 0.25 * k
        d.ellipse([px - 30 * sc, py - 260 * sc, px + 30 * sc, py - 200 * sc], fill=(20, 20, 20, 255))
        d.rounded_rectangle([px - 45 * sc, py - 200 * sc, px + 45 * sc, py - 60 * sc], radius=12,
                            fill=(20, 20, 20, 255))
        d.rectangle([px - 40 * sc, py - 60 * sc, px + 40 * sc, py], fill=(20, 20, 20, 255))
    a = np.asarray(lay).copy()
    rng = np.random.default_rng(int(lt * 30))
    reg = a[sy0:sy1, sx0:sx1, :3].astype(np.int16)
    reg += rng.integers(-14, 15, reg.shape[:2])[..., None]
    reg[::4] = (reg[::4] * 0.8).astype(np.int16)
    a[sy0:sy1, sx0:sx1, :3] = np.clip(reg, 0, 255).astype(np.uint8)
    lay = Image.fromarray(a)
    d = ImageDraw.Draw(lay)
    d.text((sx0 + 20, sy0 + 14), "CAM 02  ZELLE 20", font=K.font(40), fill=(240, 240, 240, 255))
    sec = 20 * 3600 + 52 * 60 + int(lt) + (0 if not gone else 25 * 60)
    ts = "11.07.2015  %02d:%02d:%02d" % (sec // 3600, (sec // 60) % 60, sec % 60)
    d.text((sx0 + 20, sy1 - 60), ts, font=K.font(40), fill=(240, 240, 240, 255))
    if int(lt * 2) % 2 == 0:
        d.ellipse([sx1 - 70, sy0 + 20, sx1 - 36, sy0 + 54], fill=RD + (255,))
    d.text((sx1 - 160, sy0 + 14), "REC", font=K.font(40), fill=(240, 240, 240, 255))
    return lay


# ---------------- Fluchttunnel aus der Dusche (Querschnitt)
def escape(lt):
    lay, d = _lay()
    gy = TOP + 230
    d.rectangle([60, TOP, 1020, gy], fill=(50, 50, 52, 200), outline=INK + (255,), width=6)
    d.rectangle([110, TOP + 50, 260, gy], fill=(85, 92, 95, 255), outline=INK + (255,), width=5)
    _ctext(d, 185, TOP + 8, "DUSCHE", 34, (240, 240, 240, 255))
    _ctext(d, 650, TOP + 70, "GEFÄNGNIS ALTIPLANO", 46, (240, 240, 240, 255))
    d.rectangle([60, gy, 1020, BOT], fill=(25, 0, 0, 235), outline=INK + (255,), width=6)
    shaft_k = _ease(lt / 0.5)
    sb = gy + (300) * shaft_k
    d.rectangle([165, gy, 205, sb], fill=(80, 12, 12, 255))
    k = _ease((lt - 0.4) / 1.6)
    ty = gy + 300
    x1 = 185 + (990 - 185) * k
    if shaft_k >= 1:
        d.rectangle([165, ty - 50, x1, ty + 20], fill=(80, 12, 12, 255), outline=INK + (255,), width=4)
        d.line([(185, ty + 8), (x1, ty + 8)], fill=INK + (255,), width=4)
        for xx in np.arange(200, x1, 80):
            d.ellipse([xx - 7, ty - 44, xx + 7, ty - 30], fill=(255, 230, 120, 255))
        d.line([(185, ty - 46), (x1, ty - 46)], fill=(200, 200, 200, 255), width=6)
        bx = x1 - 70
        if bx > 190:
            d.ellipse([bx - 10, ty - 14, bx + 14, ty + 10], fill=INK + (255,))
            d.ellipse([bx + 46, ty - 14, bx + 70, ty + 10], fill=INK + (255,))
            d.polygon([(bx, ty - 10), (bx + 60, ty - 10), (bx + 48, ty - 34), (bx + 14, ty - 34)],
                      fill=(230, 230, 230, 255))
    ak = _ease((lt - 1.6) / 0.6)
    if ak > 0:
        y = ty + 110
        d.line([(185, y), (185 + (990 - 185) * ak, y)], fill=(240, 240, 240, 255), width=6)
        d.line([(185, y - 20), (185, y + 20)], fill=(240, 240, 240, 255), width=6)
        if ak >= 1:
            d.line([(990, y - 20), (990, y + 20)], fill=(240, 240, 240, 255), width=6)
        _ctext(d, 587, y + 30, "1,5 KM", 90, (240, 240, 240, int(255 * ak)))
    if k >= 1:
        d.rectangle([950, gy - 80, 1000, gy], fill=(70, 60, 50, 255))
    return lay


# ---------------- Flug: Mexiko -> New York
def flight(lt):
    lay, d = _lay()
    d.rectangle([60, TOP, 1020, BOT], fill=(40, 0, 0, 120), outline=INK + (255,), width=6)
    # grob: USA + Mexiko als Umriss-Polygone (stilisiert)
    usa = [(140, 300), (900, 300), (960, 380), (930, 520), (880, 560), (820, 660), (720, 650), (620, 700),
           (520, 690), (430, 640), (330, 620), (200, 560), (150, 450)]
    mex = [(330, 620), (430, 640), (520, 690), (560, 760), (600, 860), (650, 900), (700, 960), (620, 1000),
           (540, 940), (470, 860), (400, 760), (350, 700)]
    d.polygon(usa, fill=(70, 10, 10, 255), outline=INK + (255,))
    d.polygon(mex, fill=(110, 20, 20, 255), outline=INK + (255,))
    pts = {"MEXIKO-STADT": (560, 930), "NEW YORK": (900, 420)}
    for n, (x, y) in pts.items():
        d.ellipse([x - 16, y - 16, x + 16, y + 16], fill=INK + (255,))
        d.text((x - 300 if n == "MEXIKO-STADT" else x - 260, y + 22), n, font=K.font(48), fill=INK + (255,))
    a, b = pts["MEXIKO-STADT"], pts["NEW YORK"]
    k = _ease((lt - 0.15) / 1.4)
    n = 40
    pp = []
    for j in range(int(n * k) + 1):
        f = j / n
        pp.append((a[0] + (b[0] - a[0]) * f + math.sin(f * math.pi) * 120, a[1] + (b[1] - a[1]) * f))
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


# ---------------- 23 von 24 Stunden
def hours(lt):
    lay, d = _lay()
    cx, cy, r0, r1 = 540, 660, 250, 400
    k = _ease(lt / 1.2)
    for i in range(24):
        a0 = -90 + i * 15 + 1.5
        a1 = a0 + 12
        on = i < round(23 * k)
        col = RD + (255,) if on else ((240, 240, 240, 255) if i == 23 and k >= 1 else INK + (120,))
        d.pieslice([cx - r1, cy - r1, cx + r1, cy + r1], a0, a1, fill=col)
    d.ellipse([cx - r0, cy - r0, cx + r0, cy + r0], fill=(20, 0, 0, 255))
    _ctext(d, cx, cy - 130, str(round(23 * k)), 190, (240, 235, 230, 255))
    _ctext(d, cx, cy + 90, "VON 24", 56, (240, 235, 230, 220))
    return lay


# ---------------- Gesucht mit Namen
def wanted2(lt, name="EL CHAPO", top="ENTKOMMEN"):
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
    t4 = "MEXIKO + USA"
    pd.text((350 - pd.textlength(t4, font=f4) / 2, 825), t4, font=f4, fill=INK + (200,))
    pg = pg.rotate(-4 + 6 * (1 - k), expand=True, resample=Image.BICUBIC)
    a = np.asarray(pg).copy()
    a[..., 3] = (a[..., 3] * k).astype(np.uint8)
    pg = Image.fromarray(a)
    lay.alpha_composite(pg, (int(540 - pg.width / 2), int(670 - pg.height / 2 - (1 - k) * 200)))
    return lay


# ---------------- Kamera + Mikro (Interview)
def interview(lt):
    lay, d = _lay()
    k = _ease(lt / 0.4)
    ox = (1 - k) * -400
    d.rounded_rectangle([200 + ox, 460, 640 + ox, 760], radius=30, fill=INK + (255,))
    d.ellipse([560 + ox, 520, 760 + ox, 700], fill=INK + (255,))
    d.ellipse([600 + ox, 555, 720 + ox, 665], fill=(110, 20, 20, 255))
    d.ellipse([250 + ox, 340, 390 + ox, 470], outline=INK + (255,), width=20)
    d.ellipse([410 + ox, 340, 550 + ox, 470], outline=INK + (255,), width=20)
    d.rectangle([380 + ox, 760, 420 + ox, 980], fill=INK + (255,))
    d.line([(400 + ox, 980), (280 + ox, 1060)], fill=INK + (255,), width=18)
    d.line([(400 + ox, 980), (520 + ox, 1060)], fill=INK + (255,), width=18)
    if int(lt * 2) % 2 == 0:
        d.ellipse([230 + ox, 490, 270 + ox, 530], fill=RD + (255,))
    mk = _ease((lt - 0.2) / 0.4)
    mx = 850 + (1 - mk) * 400
    d.rounded_rectangle([mx - 50, 430, mx + 50, 600], radius=50, fill=INK + (255,))
    for j in range(5):
        d.line([(mx - 40, 460 + j * 25), (mx + 40, 460 + j * 25)], fill=(110, 20, 20, 255), width=5)
    d.rectangle([mx - 14, 600, mx + 14, 900], fill=INK + (255,))
    return lay


M.ART.update({"oranges": oranges, "border": border, "richlist": richlist, "cart": cart, "cctv": cctv,
              "escape": escape, "flight": flight, "hours": hours, "wanted2": wanted2, "interview": interview})
