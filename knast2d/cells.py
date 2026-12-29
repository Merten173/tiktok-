"""Knast-Roulette in 2D: Zellenreihe läuft seitlich durch, bremst, stoppt beim Kämpfer; Gitter biegt sich auf.
Dazu Polizeifoto-Nahaufnahme mit Messlatte. 1080x1920.
"""
import math

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import hdchar as H

W, HH = 1080, 1920
CW = 560            # Zellenabstand
CELL_W = 470
CY0, CY1 = 560, 1560
OUT = (16, 16, 22)


def font(path, size):
    return ImageFont.truetype(path, size)


def wall_bg(seed=3):
    rng = np.random.default_rng(seed)
    im = Image.new("RGB", (W, HH), (30, 33, 40))
    d = ImageDraw.Draw(im)
    bh, bw = 70, 160
    for r in range(HH // bh + 1):
        off = (r % 2) * bw // 2
        for c in range(-1, W // bw + 2):
            x = c * bw + off
            g = int(rng.integers(-6, 7))
            d.rectangle([x + 3, r * bh + 3, x + bw - 3, r * bh + bh - 3], fill=(36 + g, 39 + g, 47 + g))
            d.line([x + 6, r * bh + 6, x + bw - 8, r * bh + 6], fill=(48 + g, 51 + g, 60 + g), width=2)
    # Deckenträger
    d.rectangle([0, 0, W, 90], fill=(22, 24, 30))
    d.rectangle([0, 90, W, 108], fill=(44, 47, 56))
    for x in range(20, W, 60):
        d.ellipse([x - 5, 96, x + 5, 104], fill=(70, 74, 84))
    # Boden
    d.rectangle([0, 1600, W, HH], fill=(20, 22, 28))
    for x in range(-600, W + 600, 90):
        d.line([(x, 1600), (540 + (x - 540) * 2.4, HH)], fill=(34, 37, 46), width=2)
    for i, y in enumerate([1600, 1630, 1670, 1720, 1785, 1865]):
        d.line([(0, y), (W, y)], fill=(34, 37, 46), width=2)
    return im


def cell_img(spec, name, num, fnt_anton, seed=0, glow=0.0):
    """Eine Zelle (ohne Gitter) als RGBA, Breite CW, Höhe HH."""
    im = Image.new("RGBA", (CW, HH), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x0, x1 = (CW - CELL_W) // 2, (CW + CELL_W) // 2
    # Rahmen
    d.rectangle([x0 - 26, CY0 - 30, x1 + 26, CY1 + 26], fill=(46, 50, 60))
    d.rectangle([x0 - 26, CY0 - 30, x1 + 26, CY0 - 22], fill=(70, 75, 88))
    for y in range(CY0 - 10, CY1 + 20, 70):
        for xx in (x0 - 14, x1 + 14):
            d.ellipse([xx - 5, y - 5, xx + 5, y + 5], fill=(84, 90, 104))
            d.ellipse([xx - 3, y - 4, xx + 2, y + 1], fill=(120, 126, 140))
    # Innenraum mit Licht
    inner = np.zeros((CY1 - CY0, CELL_W, 3), np.float32)
    yy, xx = np.mgrid[0:CY1 - CY0, 0:CELL_W].astype(np.float32)
    cone = np.clip(1 - np.abs(xx - CELL_W / 2) / (60 + yy * 0.22), 0, 1) ** 1.4
    base = np.array([24, 26, 32], np.float32)
    inner[:] = base
    inner += cone[..., None] * np.array([70, 68, 60], np.float32) * (1 - yy[..., None] / (CY1 - CY0) * 0.4)
    # Messlatte
    ii = Image.fromarray(np.clip(inner, 0, 255).astype(np.uint8))
    di = ImageDraw.Draw(ii)
    fs = font(fnt_anton, 26)
    for k, h in enumerate(range(210, 130, -10)):
        y = 120 + k * 52
        di.line([(CELL_W - 70, y), (CELL_W - 10, y)], fill=(80, 84, 96), width=3)
        di.text((CELL_W - 64, y + 4), str(h), font=fs, fill=(90, 94, 106))
    im.paste(ii, (x0, CY0))
    # Lampe
    d.rectangle([CW // 2 - 40, CY0, CW // 2 + 40, CY0 + 14], fill=(70, 74, 84))
    d.ellipse([CW // 2 - 26, CY0 + 6, CW // 2 + 26, CY0 + 22], fill=(255, 244, 210))
    # Bodenring
    ring = Image.new("RGBA", (CW, HH), (0, 0, 0, 0))
    dr = ImageDraw.Draw(ring)
    dr.ellipse([CW // 2 - 150, CY1 - 90, CW // 2 + 150, CY1 - 20], outline=(255, 40, 40, 255), width=10)
    ring = ring.filter(ImageFilter.GaussianBlur(6))
    im.alpha_composite(ring)
    dr = ImageDraw.Draw(im)
    dr.ellipse([CW // 2 - 150, CY1 - 90, CW // 2 + 150, CY1 - 20], outline=(255, 90, 80, 255), width=4)
    # Figur
    fig = H.fighter(spec, int(900 * spec.get("height", 1.0)), font=fnt_anton, seed=seed, glow=glow)
    sh = Image.new("RGBA", (CW, HH), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse([CW // 2 - 120, CY1 - 72, CW // 2 + 120, CY1 - 38], fill=(0, 0, 0, 150))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)))
    fx = CW // 2 - fig.width // 2
    fy = CY1 - 50 - int(fig.height * (H.H_U - 4) / H.H_U)
    im.alpha_composite(fig, (fx, fy))
    # Namensschild an Ketten
    pw, ph = 380, 96
    px, py = CW // 2 - pw // 2, CY0 - 122
    for cxp in (px + 50, px + pw - 50):
        for k in range(5):
            dr.ellipse([cxp - 7, py - 80 + k * 16, cxp + 7, py - 66 + k * 16], outline=(110, 114, 124), width=3)
    plate(im, px, py, pw, ph, name, fnt_anton)
    # Zellennummer
    dr.rectangle([CW // 2 - 80, CY0 - 22, CW // 2 + 80, CY0 + 2], fill=(28, 30, 36))
    f2 = font(fnt_anton, 22)
    t = f"ZELLE {num}"
    dr.text((CW // 2 - dr.textlength(t, font=f2) / 2, CY0 - 22), t, font=f2, fill=(200, 204, 214))
    return im


def plate(im, px, py, pw, ph, name, fnt, ang=0.0):
    p = Image.new("RGBA", (pw + 20, ph + 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(p)
    d.rounded_rectangle([10, 10, pw + 10, ph + 10], radius=8, fill=(232, 228, 214), outline=(40, 40, 46), width=5)
    rng = np.random.default_rng(len(name))
    for _ in range(60):
        x, y = rng.uniform(16, pw), rng.uniform(16, ph)
        r = rng.uniform(1, 4)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(170, 150, 120, 120))
    for x, y in ((24, 24), (pw - 4, 24), (24, ph - 4), (pw - 4, ph - 4)):
        d.ellipse([x - 6, y - 6, x + 6, y + 6], fill=(120, 120, 128))
    size = 70
    f = font(fnt, size)
    while d.textlength(name, font=f) > pw - 60:
        size -= 4
        f = font(fnt, size)
    tw = d.textlength(name, font=f)
    d.text((10 + pw / 2 - tw / 2, 10 + ph / 2 - size * 0.62), name, font=f, fill=(24, 24, 28))
    if ang:
        p = p.rotate(ang, resample=Image.BICUBIC, expand=True)
    im.alpha_composite(p, (int(px - 10 - (p.width - pw - 20) / 2), int(py - 10 - (p.height - ph - 20) / 2)))


def bars_img(bend=0.0, seed=0):
    """Gitterstäbe vor einer Zelle (RGBA, CW x HH). bend 0..1 biegt die mittleren Stäbe auseinander."""
    im = Image.new("RGBA", (CW, HH), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x0, x1 = (CW - CELL_W) // 2, (CW + CELL_W) // 2
    n = 7
    for i in range(n):
        bx = x0 + 30 + i * (CELL_W - 60) / (n - 1)
        rel = (bx - CW / 2) / (CELL_W / 2)
        pts = []
        for k in range(41):
            y = CY0 + (CY1 - CY0) * k / 40
            u = (y - CY0) / (CY1 - CY0)
            push = bend * math.sin(math.pi * min(1, u * 1.05)) ** 1.5 * (1 if rel > 0 else -1) * (1 - abs(rel) * 0.35)
            pts.append((bx + push * 170 * (1 if abs(rel) > 0.01 else 0), y))
        d.line(pts, fill=(34, 36, 44), width=26, joint="curve")
        d.line(pts, fill=(92, 98, 112), width=18, joint="curve")
        d.line([(p[0] - 4, p[1]) for p in pts], fill=(170, 176, 190), width=4, joint="curve")
    for y in (CY0 + 110, CY1 - 150):
        if bend < 0.2:
            d.rectangle([x0, y - 12, x1, y + 12], fill=(34, 36, 44))
            d.rectangle([x0 + 3, y - 8, x1 - 3, y + 8], fill=(92, 98, 112))
            d.line([(x0 + 3, y - 5), (x1 - 3, y - 5)], fill=(160, 166, 180), width=3)
    return im


def mugshot(spec, fnt, glow=0.0, zoom=1.0, seed=0, expr="angry"):
    bg = Image.new("RGB", (W, HH), (34, 36, 44))
    d = ImageDraw.Draw(bg)
    f = font(fnt, 46)
    for k, h in enumerate(range(200, 110, -10)):
        y = 140 + k * 150
        d.line([(0, y), (W, y)], fill=(70, 74, 86), width=5)
        d.text((14, y + 8), str(h), font=f, fill=(96, 100, 112))
        d.text((W - 80, y + 8), str(h), font=f, fill=(96, 100, 112))
        for x in range(0, W, 40):
            d.line([(x, y), (x, y + 14)], fill=(70, 74, 86), width=3)
    fig = H.fighter(spec, int(3600 * zoom), expr=expr, glow=glow, font=fnt, seed=seed, crop_u=128, ss=2)
    img = bg.convert("RGBA")
    img.alpha_composite(fig, (W // 2 - fig.width // 2, int(120 - (1 - zoom) * 200)))
    if glow:
        k = 3600 * zoom / H.H_U
        ey = 120 - (1 - zoom) * 200 + (H.YOFF + 44) * k
        gl = Image.new("RGBA", (W, HH), (0, 0, 0, 0))
        dg = ImageDraw.Draw(gl)
        for sx in (-1, 1):
            ex = W // 2 + sx * 10.5 * k
            r = 9 * k
            dg.ellipse([ex - r, ey - r, ex + r, ey + r], fill=(255, 60, 20, int(150 * glow)))
        img.alpha_composite(gl.filter(ImageFilter.GaussianBlur(40)))
    return img
