"""Flache 2D-Cartoonfiguren (Scherenschnitt-Look), prozedural gezeichnet.

Jede Figur wird pro Frame direkt in Zielgröße gezeichnet (scharf), mit dicker
dunkler Kontur, Volltonfarben, großem Kopf. Pose: Arme mit Schulter- und
Ellbogenwinkel, Blick, Blinzeln, Mund, Brauen, Sitzen, Gehen, Requisiten.

Einheiten: u, Füße bei y=0, Kopfoberkante bei y=TOP (=104u).
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = (22, 26, 48)
TOP = 104.0
SS = 2  # Supersampling

SKIN = {
    "dark": (96, 58, 38),
    "brown": (128, 80, 50),
    "tan": (196, 140, 98),
    "light": (236, 196, 160),
    "pale": (244, 210, 182),
}
GOLD = (236, 180, 40)


def shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c[:3])


class Pen:
    def __init__(self, k, ox, oy, size):
        self.k = k * SS
        self.ox, self.oy = ox * SS, oy * SS
        self.im = Image.new("RGBA", (size[0] * SS, size[1] * SS), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)
        self.lw = max(2, int(round(1.25 * self.k)))

    def P(self, x, y):
        return (self.ox + x * self.k, self.oy - y * self.k)

    def box(self, x0, y0, x1, y1):
        a, b = self.P(x0, y1), self.P(x1, y0)
        return [min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])]

    def rrect(self, x0, y0, x1, y1, r, fill, outline=True):
        self.d.rounded_rectangle(self.box(x0, y0, x1, y1), radius=r * self.k, fill=fill,
                                 outline=OUT if outline else None, width=self.lw if outline else 0)

    def ell(self, cx, cy, rx, ry, fill, outline=True, lw=None):
        self.d.ellipse(self.box(cx - rx, cy - ry, cx + rx, cy + ry), fill=fill,
                       outline=OUT if outline else None, width=(lw or self.lw) if outline else 0)

    def chord(self, cx, cy, rx, ry, a0, a1, fill, outline=True):
        self.d.chord(self.box(cx - rx, cy - ry, cx + rx, cy + ry), a0, a1, fill=fill,
                     outline=OUT if outline else None, width=self.lw if outline else 0)

    def line(self, pts, w, fill=OUT):
        self.d.line([self.P(*p) for p in pts], fill=fill, width=max(1, int(w * self.k)), joint="curve")

    def arc(self, cx, cy, rx, ry, a0, a1, w, fill=OUT):
        self.d.arc(self.box(cx - rx, cy - ry, cx + rx, cy + ry), a0, a1, fill=fill, width=max(1, int(w * self.k)))

    def poly(self, pts, fill, outline=True):
        q = [self.P(*p) for p in pts]
        self.d.polygon(q, fill=fill)
        if outline:
            self.d.line(q + [q[0]], fill=OUT, width=self.lw, joint="curve")

    def limb_outline(self, pts, w):
        """Kontur eines runden Balkens (vor dem Füllen aller Teile zeichnen)."""
        ww = w + 2 * self.lw / self.k
        self.line(pts, ww)
        for p in (pts[0], pts[-1]):
            self.ell(p[0], p[1], ww / 2, ww / 2, OUT, outline=False)
        for p in pts[1:-1]:
            self.ell(p[0], p[1], ww / 2, ww / 2, OUT, outline=False)

    def limb_fill(self, pts, w, col):
        self.line(pts, w, col)
        for p in pts:
            self.ell(p[0], p[1], w / 2, w / 2, col, outline=False)

    def done(self):
        return self.im.resize((self.im.width // SS, self.im.height // SS), Image.LANCZOS)


# ------------------------------------------------------------------ Figur
DEFAULT = dict(skin=SKIN["light"], hair="short", hair_col=(40, 30, 25), beard=None, beard_col=None,
               top="bare", top_col=(200, 200, 200), top_col2=None, sleeve="none",
               bottom="trunks", bottom_col=(30, 30, 30), band_col=(240, 240, 240), shoes=(30, 30, 40),
               boots=None, gloves=None, glove_cuff=(240, 240, 240), headguard=None, hat=None,
               height=1.85, build=1.0, belly=False, eyes="normal", brows="normal", mouth="smile",
               bowtie=False, extras=(), name="x", glove_kind="box", tattoo_col=(40, 70, 60))


def spec(**kw):
    s = dict(DEFAULT)
    s.update(kw)
    return s


def arm_points(s, side, a, e, shoulder):
    sx = 1 if side == "R" else -1
    lu, lf = 15.0, 14.0
    a, e = math.radians(a), math.radians(a + e)
    d1 = (sx * math.sin(a), -math.cos(a))
    d2 = (sx * math.sin(e), -math.cos(e))
    S = shoulder
    E = (S[0] + d1[0] * lu, S[1] + d1[1] * lu)
    F = (E[0] + d2[0] * lf, E[1] + d2[1] * lf)
    return S, E, F


def draw(s, pose, px_height, tint=None):
    """-> (RGBA-Bild, (fx, fy) Fußpunkt bzw. Sitzpunkt im Bild, hands{L,R} in px)."""
    p = dict(la=(6, -8), ra=(6, -8), gaze=(0, 0), blink=False, mouth=None, brows=None, sit=False,
             walk=0.0, bob=0.0, head_dy=0.0, props=(), tag_led=False, eyes=None)
    p.update(pose)
    k = px_height / TOP  # px pro u (für eine Figur dieser Größe)
    bw = s["build"]
    margin = 60
    size = (int(140 * k * max(1, bw)) + 2, int(170 * k) + 2)
    ox, oy = size[0] / 2, size[1] - margin * 0.3 * k - 2
    pen = Pen(k, ox, oy, size)
    T = 30.0 * bw                       # Torsobreite
    sit = p["sit"]
    up = -34.0 if sit else 0.0          # Oberkörper-Versatz beim Sitzen
    bob = p["bob"]
    up += bob
    hip = 34 + up
    skin = s["skin"]

    # ---------------- Beine
    legw = 8.5 * bw
    lx = 6.0 * bw
    leg_col = skin if s["bottom"] in ("trunks", "shorts", "fightshorts", "towel") else s["bottom_col"]
    for i, sx in enumerate((-1, 1)):
        lift = max(0.0, math.sin(p["walk"] * 2 * math.pi + i * math.pi)) * 3.0 if p["walk"] else 0.0
        if sit:
            y0, y1 = -30 + lift, 2
        else:
            y0, y1 = 3 + lift, hip + 2
        pen.rrect(sx * lx - legw / 2, y0, sx * lx + legw / 2, y1, 3.2, leg_col)
        if s["boots"] and s["bottom"] in ("trunks", "shorts"):
            pen.rrect(sx * lx - legw / 2 - 0.4, y0, sx * lx + legw / 2 + 0.4, y0 + 12, 2.5, s["boots"])
        if "tag" in s["extras"] and sx == 1:
            pen.rrect(sx * lx - legw / 2 - 0.8, y0 + 5, sx * lx + legw / 2 + 0.8, y0 + 9, 1.2, (25, 25, 28))
            pen.rrect(sx * lx + 0.5, y0 + 4, sx * lx + legw / 2 + 3, y0 + 10, 1.0, (40, 40, 45))
            pen.ell(sx * lx + 2.6, y0 + 7, 0.9, 0.9, (255, 40, 30) if p["tag_led"] else (90, 20, 20), outline=False)
        # Schuh
        pen.ell(sx * (lx + 1.5), y0 - 0.5, legw / 2 + 2.8, 3.2, s["shoes"])

    # ---------------- Hose / Hosenbund
    if s["bottom"] == "fightshorts":
        y_lo = hip - 16
        pen.rrect(-T / 2 - 2.5, y_lo, T / 2 + 2.5, hip + 14, 4.0, s["bottom_col"])
        pen.rrect(-T / 2 - 2.5, hip + 10, T / 2 + 2.5, hip + 14, 2.0, s["band_col"])
        for sx in (-1, 1):
            pen.line([(sx * (T / 2 + 0.5), y_lo + 1.5), (sx * (T / 2 + 0.5), hip + 9.5)], 2.2, s["band_col"])
        pen.line([(0, y_lo + 0.5), (0, y_lo + 6)], 1.0)
    elif s["bottom"] in ("trunks", "shorts"):
        y_lo = hip - (8 if s["bottom"] == "trunks" else 6)
        pen.rrect(-T / 2 - 1.5, y_lo, T / 2 + 1.5, hip + 15, 4.0, s["bottom_col"])
        pen.rrect(-T / 2 - 1.5, hip + 10, T / 2 + 1.5, hip + 15, 2.0, s["band_col"])
        if s["bottom"] == "trunks":
            for sx in (-1, 1):
                pen.line([(sx * (T / 2 - 0.5), y_lo + 1.5), (sx * (T / 2 - 0.5), hip + 9.5)], 1.6, s["band_col"])
    elif s["bottom"] == "towel":
        tc_ = s["bottom_col"]
        pen.rrect(-T / 2 - 3, hip - 22, T / 2 + 3, hip + 15, 3.0, tc_)
        for yy in (hip - 17, hip - 14):
            pen.line([(-T / 2 - 2, yy), (T / 2 + 2, yy)], 1.0, shade(tc_, 0.8))
        pen.line([(T / 2 - 6, hip + 14), (T / 2 - 9, hip - 21)], 0.9, shade(tc_, 0.75))
        pen.poly([(T / 2 - 9, hip + 15), (T / 2 - 3, hip + 15), (T / 2 - 5, hip + 7)], shade(tc_, 0.9))
    else:
        pen.rrect(-T / 2 + 1, hip - 2, T / 2 - 1, hip + 14, 3.0, s["bottom_col"])

    # ---------------- Torso
    t0, t1 = hip + 11, 74 + up
    top = s["top"]
    tcol = skin if top == "bare" else s["top_col"]
    if s["belly"]:
        pen.ell(0, hip + 20, T / 2 + 3, 15, tcol)
    pen.rrect(-T / 2, t0, T / 2, t1, 8, tcol)
    if s["belly"]:
        pen.ell(0, hip + 20, T / 2 + 3, 15, tcol, outline=False)
        pen.arc(0, hip + 20, T / 2 + 3, 15, 20, 160, 1.25)
    if top == "bare":
        pen.arc(-T / 4 + 0.5, t1 - 11, T / 4 - 1.5, 4.5, 20, 160, 0.9)
        pen.arc(T / 4 - 0.5, t1 - 11, T / 4 - 1.5, 4.5, 20, 160, 0.9)
        pen.line([(0, t1 - 9), (0, t0 + 8)], 0.7)
        if "abs" in s["extras"]:
            for yy in (t0 + 7, t0 + 12, t0 + 17):
                for sx in (-1, 1):
                    pen.arc(sx * 4.2, yy, 3.6, 2.2, 200, 340, 0.8)
            for sx in (-1, 1):
                pen.arc(sx * (T / 2 - 1), t0 + 8, 5, 9, 60 if sx < 0 else 0, 180 if sx < 0 else 120, 0.7)
        if "chest_ink" in s["extras"]:
            tc = s["tattoo_col"]
            for sx in (-1, 1):
                # Flügel über der Brust
                pen.arc(sx * 7.5, t1 - 10, 6.5, 4.0, 20 if sx < 0 else 0, 180 if sx < 0 else 160, 1.3, tc)
                pen.arc(sx * 7.5, t1 - 12, 5.0, 3.0, 20 if sx < 0 else 0, 180 if sx < 0 else 160, 1.1, tc)
                pen.line([(sx * 3.0, t1 - 7.5), (sx * 12.0, t1 - 7.0)], 0.7, tc)
            pen.line([(-4.5, t0 + 3.5), (4.5, t0 + 3.5)], 0.9, tc)
            pen.line([(-3.5, t0 + 2.0), (3.5, t0 + 2.0)], 0.6, tc)
        if "tattoo" in s["extras"]:
            tc = s["tattoo_col"]
            pen.ell(-1, t1 - 19, 7.5, 6.0, tc, outline=False)
            pen.ell(-5.5, t1 - 14.5, 3.0, 2.6, tc, outline=False)
            pen.ell(3.5, t1 - 14.5, 3.0, 2.6, tc, outline=False)
            pen.ell(-1, t1 - 20, 3.2, 2.4, shade(skin, 0.85), outline=False)
    elif top in ("tank", "vest"):
        pen.chord(0, t1 + 1, 7, 8, 0, 180, skin)
        if top == "vest" and s["top_col2"]:
            pen.line([(-T / 2 + 1, t0 + 8), (T / 2 - 1, t0 + 8)], 2.0, s["top_col2"])
    elif top == "hoodie":
        pen.rrect(-11, t1 - 4, 11, t1 + 3, 4, shade(tcol, 0.8))
        pen.rrect(-T / 2 + 5, t0 + 2, T / 2 - 5, t0 + 11, 3, shade(tcol, 0.9))
        pen.line([(-3, t1 - 2), (-3.5, t1 - 10)], 0.8, (240, 240, 240))
        pen.line([(3, t1 - 2), (3.5, t1 - 10)], 0.8, (240, 240, 240))
    elif top in ("tshirt", "shirt", "jumpsuit", "tracksuit"):
        pen.poly([(-6, t1 - 0.5), (0, t1 - 7), (6, t1 - 0.5)], shade(tcol, 0.9))
        if top == "tracksuit":
            pen.line([(0, t1 - 7), (0, t0 + 1)], 1.0, s["top_col2"] or (240, 240, 240))
            for sx in (-1, 1):
                pen.line([(sx * (T / 2 - 2.5), t1 - 4), (sx * (T / 2 - 2.5), t0 + 2)], 1.4, s["top_col2"] or (240, 240, 240))
    elif top == "uniform":
        pen.rrect(-T / 2 + 1.5, t0 + 1, T / 2 - 1.5, t1 - 2, 6, (225, 235, 40))
        for yy in (t0 + 6, t0 + 11):
            pen.line([(-T / 2 + 2, yy), (T / 2 - 2, yy)], 1.4, (200, 205, 210))
        pen.rrect(-6, t1 - 12, 6, t1 - 8, 1, (25, 40, 90), outline=False)
    elif top == "jacket":
        pen.poly([(-3, t1), (0, t1 - 8), (3, t1)], (230, 230, 230), outline=False)
        pen.line([(0, t1 - 8), (0, t0 + 1)], 1.0)
    if "apron" in s["extras"] or "apron" in p["props"]:
        ac = s.get("apron_col") or (40, 110, 60)
        pen.rrect(-T / 2 + 4, t0 - 10, T / 2 - 4, t1 - 9, 3, ac)
        pen.rrect(-6, t1 - 11, 6, t1 - 6, 1, ac)
        for sx in (-1, 1):
            pen.line([(sx * 5, t1 - 6), (sx * 8, t1 + 1)], 1.0, shade(ac, 0.7))
    if "badge" in s["extras"]:
        pen.rrect(T / 2 - 11, t1 - 12, T / 2 - 4, t1 - 8, 0.8, (250, 250, 250))
        pen.line([(T / 2 - 10, t1 - 10), (T / 2 - 5, t1 - 10)], 0.6, (200, 40, 40))
    if s["bowtie"]:
        pen.poly([(0, t1 - 3), (-4, t1 - 1), (-4, t1 - 5)], OUT, outline=False)
        pen.poly([(0, t1 - 3), (4, t1 - 1), (4, t1 - 5)], OUT, outline=False)
    if "medal" in s["extras"] or "medal" in p["props"]:
        pen.line([(-6, t1 - 1), (0, t1 - 13), (6, t1 - 1)], 2.2, (40, 80, 200))
        pen.ell(0, t1 - 15, 3.6, 3.6, GOLD)
        pen.ell(0, t1 - 15, 1.6, 1.6, shade(GOLD, 1.15), outline=False)
    for side in ("L", "R"):
        if f"belt_{side}" in p["props"]:
            sx = -1 if side == "L" else 1
            a, b = (sx * T / 2 * 0.9, t1 - 1), (-sx * T / 2 * 0.6, t0 + 1)
            pen.line([a, b], 6.0, OUT)
            pen.line([a, b], 4.2, (30, 30, 32))
            m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            pen.ell(m[0], m[1], 6.0, 4.6, GOLD)
            pen.ell(m[0], m[1], 3.0, 2.2, (200, 40, 40), outline=False)

    # ---------------- Hals + Kopf
    hy = 88 + up + p["head_dy"]
    pen.rrect(-4.5, t1 - 4, 4.5, hy - 10, 2, skin)
    if s["hair"] == "afro":
        pen.ell(0, hy + 4, 19, 17, s["hair_col"])
    if s["hair"] == "long":
        pen.rrect(-18, hy - 19, 18, hy + 12, 9, s["hair_col"])
    if s["hair"] == "ponytail":
        pen.ell(15, hy - 2, 6, 13, s["hair_col"])
    hood = s["hat"] == "hood"
    if hood:
        pen.ell(0, hy + 1.5, 19.5, 20.5, s.get("hat_col") or s["top_col"])
    for sx in (-1, 1):
        if hood:
            break
        pen.ell(sx * 15.2, hy - 1, 2.8, 3.8, skin)
        if "earring" in s["extras"]:
            pen.ell(sx * 15.4, hy - 4.2, 1.1, 1.1, (245, 245, 255))
    pen.ell(0, hy, 15.5, 16, skin)
    if s["headguard"]:
        g = s["headguard"]
        pen.ell(0, hy + 0.6, 17.2, 17.6, g)
        pen.rrect(-10.8, hy - 13.5, 10.8, hy + 7.5, 7.5, skin)
    hc = s["hair_col"]
    hs = s["hair"]
    if not s["headguard"] and not s["hat"]:
        if hs == "buzz":
            pen.chord(0, hy, 15.7, 16.2, 205, 335, hc)
        elif hs == "short":
            pen.chord(0, hy, 16.2, 16.7, 195, 345, hc)
        elif hs == "flat":
            pen.chord(0, hy, 16.2, 16.7, 195, 345, hc)
            pen.rrect(-12.5, hy + 9, 12.5, hy + 19, 3, hc)
        elif hs == "blond":
            pen.chord(0, hy, 16.4, 16.9, 192, 348, hc)
            pen.poly([(-12, hy + 9), (-4, hy + 13), (-8, hy + 8)], hc, outline=False)
        elif hs == "sides":
            for sx in (-1, 1):
                pen.ell(sx * 13.5, hy + 1, 3.5, 6, hc)
        elif hs == "forelock":
            pen.chord(0, hy, 15.7, 16.2, 240, 300, hc)
        elif hs == "long":
            pen.chord(0, hy, 16.4, 16.9, 190, 350, hc)
            pen.poly([(-14, hy + 6), (-2, hy + 12), (-10, hy + 4)], hc, outline=False)
        elif hs == "quiff":
            fade = s.get("fade") or hc
            pen.chord(0, hy, 15.9, 16.4, 196, 344, fade, outline=False)
            pts = []
            for i in range(15):
                ang = math.radians(20 + i * 140 / 14)
                pts.append((-math.cos(ang) * 14.6, hy + 3.5 + math.sin(ang) * 17.5))
            pts[5] = (pts[5][0], pts[5][1] + 1.2)
            pts[6] = (pts[6][0] + 0.5, pts[6][1] + 2.2)
            pts[7] = (pts[7][0], pts[7][1] + 1.0)
            low = [(13.6, hy + 9.5), (6, hy + 11.5), (-2, hy + 12.2), (-9, hy + 11.2), (-13.6, hy + 9)]
            pen.poly(pts + low, hc)
            for (x0, y0, x1, y1) in ((-8, 13.5, -2, 19), (-3, 13.5, 3, 20.5), (3, 13, 8, 19)):
                pen.line([(x0, hy + y0), (x1, hy + y1)], 0.7, shade(hc, 1.7))
        elif hs == "swept":
            pen.chord(0, hy, 16.9, 17.4, 188, 352, hc)
            for sx in (-1, 1):
                pen.ell(sx * 15.4, hy + 4, 2.4, 4.6, hc, outline=False)
            fr = [(-15.4, hy + 4), (-7, hy + 9.5), (3, hy + 11.5), (11.5, hy + 9), (15.4, hy + 4.5)]
            for i in range(9):
                ang = math.radians(15 + i * 150 / 8)
                fr.append((math.cos(ang) * 16.5, hy + math.sin(ang) * 16.9))
            pen.poly(fr, hc, outline=False)
            pen.line(fr[:5], 0.9)
            pen.line([(-6, hy + 13.5), (8, hy + 11.5)], 0.7, shade(hc, 1.4))
        elif hs == "bun":
            pen.chord(0, hy, 16.2, 16.7, 195, 345, hc)
            pen.ell(0, hy + 19.5, 6.2, 5.2, hc)
        elif hs == "ponytail":
            pen.chord(0, hy, 16.3, 16.8, 192, 348, hc)
            pen.rrect(-15.5, hy + 8, 15.5, hy + 11, 1.2, s.get("band2") or (230, 40, 80))
    # Bart
    bc = s["beard_col"] or hc
    if s["beard"] == "stubble":
        pen.chord(0, hy - 0.5, 15.3, 15.5, 15, 165, shade(skin, 0.72), outline=False)
        pen.ell(0, hy - 8.2, 5.5, 2.6, skin, outline=False)
    elif s["beard"] == "full":
        pen.chord(0, hy - 1.0, 16.4, 17.0, 5, 175, bc, outline=False)
        pen.arc(0, hy - 1.0, 16.4, 17.0, 5, 175, 1.25)
        pen.ell(0, hy - 8.0, 6.2, 3.2, skin, outline=False)
    elif s["beard"] == "trim":
        pen.chord(0, hy - 2.5, 15.6, 15.0, 8, 172, bc, outline=False)
        pen.ell(0, hy - 8.4, 5.8, 3.0, skin, outline=False)
        pen.ell(0, hy - 5.2, 5.2, 1.5, bc, outline=False)
    elif s["beard"] == "mustache":
        pen.ell(0, hy - 5.6, 5.4, 1.9, bc, outline=False)
    elif s["beard"] == "thin":
        # dünner Schnurrbart mit herabhängenden Enden + schmaler Kinnbart
        pen.line([(-5.2, hy - 6.4), (-1.0, hy - 5.6), (1.0, hy - 5.6), (5.2, hy - 6.4)], 0.95, bc)
        pen.line([(-5.2, hy - 6.4), (-5.6, hy - 9.6)], 0.8, bc)
        pen.line([(5.2, hy - 6.4), (5.6, hy - 9.6)], 0.8, bc)
        pen.rrect(-1.1, hy - 14.6, 1.1, hy - 11.2, 0.8, bc)
    elif s["beard"] == "goatee":
        pen.ell(0, hy - 13.4, 3.0, 2.4, bc, outline=False)
        pen.line([(-5.5, hy - 6.2), (5.5, hy - 6.2)], 1.6, bc)
    # Augen
    eyes = p["eyes"] or s["eyes"]
    gx, gy = p["gaze"]
    for sx in (-1, 1):
        ex = sx * 6.2
        ey = hy + 1.5
        if p["blink"]:
            pen.line([(ex - 3.6, ey - 0.5), (ex + 3.6, ey - 0.5)], 1.2)
            continue
        white = (235, 30, 20) if eyes == "red" else (252, 252, 252)
        pen.ell(ex, ey, 4.4, 4.9, white, lw=max(2, int(0.9 * pen.k)))
        pc = (60, 0, 0) if eyes == "red" else (25, 25, 35)
        grey = (eyes == "grey_l" and sx < 0) or (eyes == "grey_r" and sx > 0)   # ein trübes, graues Auge
        if grey:
            pen.ell(ex + gx * 1.6, ey - 0.6 + gy * 1.6, 2.6, 2.8, (168, 172, 180), outline=False)
            pen.ell(ex + gx * 1.6, ey - 0.6 + gy * 1.6, 1.3, 1.4, (205, 208, 214), outline=False)
            continue
        pen.ell(ex + gx * 1.6, ey - 0.6 + gy * 1.6, 2.0, 2.2, pc, outline=False)
        pen.ell(ex + gx * 1.6 + 0.6, ey + 0.5 + gy * 1.6, 0.7, 0.7, (255, 255, 255), outline=False)
    if "glasses" in s["extras"]:
        for sx in (-1, 1):
            pen.arc(sx * 6.2, hy + 1.5, 5.6, 5.6, 0, 360, 1.0)
        pen.line([(-0.8, hy + 2.2), (0.8, hy + 2.2)], 1.0)
    if "shades" in s["extras"] or "shades" in p["props"]:
        for sx in (-1, 1):
            pen.rrect(sx * 6.2 - 5.4, hy - 2.6, sx * 6.2 + 5.4, hy + 5.2, 2.2, (20, 22, 30))
            pen.line([(sx * 6.2 - 2.8, hy + 3.4), (sx * 6.2 - 0.6, hy + 4.4)], 0.9, (150, 160, 190))
        pen.line([(-0.9, hy + 3.2), (0.9, hy + 3.2)], 1.2)
    # Brauen
    brows = p["brows"] or s["brows"]
    by = {"normal": 0, "angry": -0.6, "sad": 0.4, "raised": 1.8}[brows]
    tilt = {"normal": 0, "angry": 2.0, "sad": -1.6, "raised": 0}[brows]
    bcol = OUT if s["hair"] not in ("blond",) else shade(hc, 0.6)
    for sx in (-1, 1):
        pen.line([(sx * 10.0, hy + 7.8 + by + tilt * 0.4), (sx * 2.8, hy + 7.8 + by - tilt)], 1.6, bcol)
    # Nase
    pen.arc(0, hy - 2.2, 2.2, 1.8, 20, 160, 0.9)
    # Mund
    mouth = p["mouth"] or s["mouth"]
    my = hy - 8.2
    mcol = OUT if s["beard"] != "full" else (60, 20, 20)
    if mouth == "smile":
        pen.arc(0, my + 1.5, 4.5, 3.0, 20, 160, 1.1, mcol)
    elif mouth == "frown":
        pen.arc(0, my - 1.8, 4.0, 2.6, 200, 340, 1.1, mcol)
    elif mouth == "flat":
        pen.line([(-3.4, my), (3.4, my)], 1.1, mcol)
    elif mouth == "grin":
        pen.chord(0, my + 1.8, 5.6, 4.2, 0, 180, (255, 255, 255))
    elif mouth == "teeth":
        pen.rrect(-4.8, my - 1.8, 4.8, my + 1.8, 1.0, (255, 255, 255))
        pen.line([(-4.4, my), (4.4, my)], 0.6)
    elif mouth == "open":
        pen.ell(0, my - 0.5, 3.4, 2.6, (90, 20, 25))
    elif mouth == "o":
        pen.ell(0, my - 0.5, 1.8, 2.0, (90, 20, 25))
    # Zigarette im Mundwinkel (Prop)
    if "cig" in p["props"]:
        pen.line([(2.5, my - 0.2), (11.0, my - 2.2)], 1.7, (246, 244, 236))
        pen.line([(9.2, my - 1.8), (11.0, my - 2.2)], 1.7, (225, 160, 90))
        pen.ell(11.6, my - 2.3, 0.9, 0.9, (255, 110, 30), outline=False)
    # Hut
    if s["hat"] == "police":
        pen.ell(0, hy + 14, 13.5, 14, (25, 30, 55))
        pen.rrect(-15.5, hy + 8, 15.5, hy + 11.5, 1.5, (20, 24, 45))
        pen.ell(0, hy + 16, 3, 3.6, (210, 210, 215))
        pen.ell(0, hy + 27.5, 2.2, 1.6, (210, 210, 215))
    elif s["hat"] == "papakha":
        hcol = s.get("hat_col") or (150, 145, 140)
        pen.rrect(-15.5, hy + 7, 15.5, hy + 25, 6, hcol)
        for k in range(9):
            x = -13 + k * 3.25
            pen.ell(x, hy + 24.5, 2.4, 2.0, shade(hcol, 1.08 if k % 2 else 0.92), outline=False)
            pen.ell(x + 1.5, hy + 15, 1.6, 1.4, shade(hcol, 0.85), outline=False)
        pen.line([(-15, hy + 8), (15, hy + 8)], 1.2)
    elif s["hat"] == "hood":
        hcol = s.get("hat_col") or s["top_col"]
        pen.chord(0, hy + 1.5, 19.5, 20.5, 205, 335, hcol)
        pen.arc(0, hy + 0.5, 15.8, 16.4, 200, 340, 0.9, shade(hcol, 0.7))
    elif s["hat"] == "cap":
        pen.chord(0, hy, 16.4, 17.0, 190, 350, s["top_col2"] or (200, 30, 30))
        pen.rrect(-17, hy + 6.2, 4, hy + 8.4, 1.2, s["top_col2"] or (200, 30, 30))

    # ---------------- Arme
    sh_y = 70 + up
    shoulders = {"L": (-(T / 2 - 3.2), sh_y), "R": (T / 2 - 3.2, sh_y)}
    aw = 7.0 * min(1.25, bw)
    arms = {side: arm_points(s, side, *p["la" if side == "L" else "ra"], shoulders[side]) for side in ("L", "R")}
    sleeve_col = s["top_col"] if s["top"] not in ("bare", "tank", "vest") else skin
    for side in ("L", "R"):
        pen.limb_outline(arms[side], aw)
    for side in ("L", "R"):
        S, E, F = arms[side]
        pen.limb_fill([S, E, F], aw, skin)
        if s["sleeve"] == "long" or s["top"] in ("hoodie", "uniform", "jumpsuit", "tracksuit", "jacket"):
            pen.limb_fill([S, E, F], aw, sleeve_col if s["top"] != "uniform" else (25, 30, 55))
        elif s["sleeve"] == "short" or s["top"] in ("tshirt", "shirt"):
            m = (S[0] + (E[0] - S[0]) * 0.6, S[1] + (E[1] - S[1]) * 0.6)
            pen.limb_fill([S, m], aw + 1.0, sleeve_col)
        if f"sleeve_{side}" in s["extras"] and s["top"] in ("bare", "tank", "vest"):
            tc = s["tattoo_col"]
            w_ = (F[0] - (F[0] - E[0]) * 0.2, F[1] - (F[1] - E[1]) * 0.2)
            pen.limb_fill([S, E, w_], aw - 0.6, tc)
            for q in (0.25, 0.55, 0.85):
                for (a_, b_) in ((S, E), (E, w_)):
                    px_ = a_[0] + (b_[0] - a_[0]) * q
                    py_ = a_[1] + (b_[1] - a_[1]) * q
                    pen.ell(px_ + 0.8, py_, 1.1, 0.9, shade(skin, 0.9), outline=False)
    hands = {}
    for side in ("L", "R"):
        S, E, F = arms[side]
        if s["gloves"] and s["glove_kind"] == "mma":
            dx, dy = F[0] - E[0], F[1] - E[1]
            n = math.hypot(dx, dy) or 1
            pen.ell(F[0] - dx / n * 1.6, F[1] - dy / n * 1.6, 3.9, 3.9, s["glove_cuff"])
            pen.ell(F[0] + dx / n * 0.6, F[1] + dy / n * 0.6, 4.3, 4.3, s["gloves"])
            pen.ell(F[0] + dx / n * 3.4, F[1] + dy / n * 3.4, 2.2, 2.2, skin)
        elif s["gloves"]:
            dx, dy = F[0] - E[0], F[1] - E[1]
            n = math.hypot(dx, dy) or 1
            c = (F[0] - dx / n * 2.5, F[1] - dy / n * 2.5)
            pen.ell(c[0], c[1], 3.6 * 1.15, 3.6 * 1.15, s["glove_cuff"])
            pen.ell(F[0] + dx / n * 1.5, F[1] + dy / n * 1.5, 5.6, 5.6, s["gloves"])
            pen.ell(F[0] + dx / n * 1.5 - 1.6, F[1] + dy / n * 1.5 + 1.8, 1.6, 1.2,
                    shade(s["gloves"], 1.35), outline=False)
        else:
            pen.ell(F[0], F[1], 3.3, 3.3, skin)
        hands[side] = F
    # Requisiten in der Hand
    for side in ("L", "R"):
        F = hands[side]
        if f"trowel_{side}" in p["props"]:
            pen.rrect(F[0] - 0.8, F[1], F[0] + 0.8, F[1] + 6, 0.5, (120, 70, 30))
            pen.poly([(F[0] - 5, F[1] + 6), (F[0] + 5, F[1] + 6), (F[0], F[1] + 16)], (190, 195, 200))
        if f"wrench_{side}" in p["props"]:
            pen.rrect(F[0] - 1.1, F[1] - 1, F[0] + 1.1, F[1] + 15, 0.8, (170, 175, 185))
            pen.chord(F[0], F[1] + 16.5, 3.6, 3.6, 120, 420, (170, 175, 185))
            pen.rrect(F[0] - 1.3, F[1] + 15.5, F[0] + 1.3, F[1] + 20.5, 0.5, (40, 40, 50), outline=False)
        if f"letter_{side}" in p["props"]:
            pen.rrect(F[0] - 6, F[1] - 1, F[0] + 6, F[1] + 14, 0.8, (245, 242, 230))
            for yy in (3, 6, 9):
                pen.line([(F[0] - 4, F[1] + yy), (F[0] + 4, F[1] + yy)], 0.8, (120, 120, 130))
            pen.rrect(F[0] - 4.5, F[1] + 10.5, F[0] + 1, F[1] + 12.5, 0.3, (200, 30, 30), outline=False)
        if f"weed_{side}" in p["props"]:
            pen.rrect(F[0] - 4.5, F[1] + 1, F[0] + 4.5, F[1] + 11, 2, (230, 235, 240))
            pen.ell(F[0], F[1] + 4.5, 3.2, 2.6, (70, 140, 40), outline=False)
        if f"phone_{side}" in p["props"]:
            pen.rrect(F[0] - 3.2, F[1] - 8, F[0] + 3.2, F[1] + 3, 1.2, (30, 30, 36))
            pen.rrect(F[0] - 2.2, F[1] - 7, F[0] + 2.2, F[1] + 1.6, 0.6, (120, 190, 255), outline=False)
        if f"doener_{side}" in p["props"]:
            pen.poly([(F[0] - 6.5, F[1] - 9), (F[0] + 6.5, F[1] - 9), (F[0], F[1] + 9)], (245, 240, 225))
            pen.ell(F[0], F[1] - 9, 6.5, 2.6, (150, 90, 50), outline=False)
            pen.ell(F[0] - 2.5, F[1] - 10, 2.2, 1.4, (90, 170, 60), outline=False)
            pen.ell(F[0] + 2.8, F[1] - 10.2, 1.6, 1.2, (210, 50, 40), outline=False)
        if f"beltup_{side}" in p["props"]:
            pass
    if "beltup" in p["props"]:
        a, b = hands["L"], hands["R"]
        m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + 1)
        pen.line([a, m, b], 6.2, OUT)
        pen.line([a, m, b], 4.4, (30, 30, 32))
        pen.ell(m[0], m[1], 8.5, 6.4, GOLD)
        pen.ell(m[0], m[1], 4.6, 3.2, (200, 40, 40))
        pen.ell(m[0], m[1], 1.6, 1.6, (255, 230, 120), outline=False)
    im = pen.done()
    # leichte Volumen-Schattierung (links heller, rechts dunkler)
    a = np.asarray(im).astype(np.float32)
    w = a.shape[1]
    g = np.linspace(1.04, 0.86, w)[None, :, None]
    a[..., :3] *= g
    if tint:
        a[..., :3] *= np.array(tint, dtype=np.float32)[None, None, :]
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    if eyes == "red" and not p["blink"]:
        glow = Image.new("RGBA", im.size, (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow)
        for sx in (-1, 1):
            cx, cy = ox + sx * 6.2 * k, oy - (hy + 1.5) * k
            r = 7 * k
            gd.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 30, 20, 150))
        im = Image.alpha_composite(glow.filter(ImageFilter.GaussianBlur(5 * k)), im)
    hands_px = {sd: (ox + v[0] * k, oy - v[1] * k) for sd, v in hands.items()}
    return im, (ox, oy), hands_px


# ------------------------------------------------------------------ Figuren-Presets
def aj(outfit="pro", **kw):
    base = dict(skin=(88, 54, 36), hair="buzz", hair_col=(18, 14, 12), beard="stubble", height=1.98,
                build=1.12, mouth="flat", name="aj")
    o = {
        "prison": dict(top="tracksuit", top_col=(120, 122, 128), top_col2=(150, 152, 158), bottom="pants",
                       bottom_col=(105, 107, 112), shoes=(30, 30, 32)),
        "hoodie": dict(top="hoodie", top_col=(70, 72, 80), bottom="pants", bottom_col=(40, 60, 110),
                       shoes=(235, 235, 235), height=1.95, build=1.0, beard=None),
        "gym": dict(top="tank", top_col=(240, 240, 240), bottom="shorts", bottom_col=(30, 30, 35),
                    band_col=(30, 30, 35), gloves=(200, 25, 25), shoes=(30, 30, 32), height=1.95, build=1.0,
                    beard=None),
        "street": dict(top="jacket", top_col=(30, 30, 34), bottom="pants", bottom_col=(40, 55, 95),
                       shoes=(240, 240, 240)),
        "amateur": dict(top="vest", top_col=(200, 25, 30), top_col2=(240, 240, 240), bottom="trunks",
                        bottom_col=(200, 25, 30), band_col=(240, 240, 240), headguard=(200, 25, 30),
                        gloves=(200, 25, 30), boots=(240, 240, 240), shoes=(240, 240, 240), beard=None),
        "podium": dict(top="tracksuit", top_col=(25, 35, 90), top_col2=(220, 30, 40), bottom="pants",
                       bottom_col=(25, 35, 90), shoes=(240, 240, 240), beard=None),
        "pro": dict(top="bare", bottom="trunks", bottom_col=(245, 245, 245), band_col=GOLD,
                    gloves=(245, 245, 245), glove_cuff=GOLD, boots=(245, 245, 245), shoes=(245, 245, 245)),
    }[outfit]
    base.update(o)
    base.update(kw)
    return spec(**base)


def cousin():
    return spec(skin=(78, 48, 32), hair="buzz", hair_col=(15, 12, 10), top="hoodie", top_col=(170, 30, 35),
                hat="cap", top_col2=(25, 25, 30), bottom="pants", bottom_col=(35, 35, 45), shoes=(240, 240, 240),
                height=1.82, mouth="grin", name="cousin")


def coach():
    return spec(skin=(110, 70, 45), hair="sides", hair_col=(200, 200, 200), top="tracksuit",
                top_col=(30, 60, 140), top_col2=(240, 240, 240), bottom="pants", bottom_col=(30, 60, 140),
                height=1.74, build=1.15, belly=True, mouth="smile", beard="goatee", beard_col=(210, 210, 210),
                name="coach")


def cop():
    return spec(skin=SKIN["light"], hair="short", hair_col=(90, 60, 40), hat="police", top="uniform",
                top_col=(25, 30, 55), bottom="pants", bottom_col=(25, 28, 40), height=1.85, build=1.08,
                mouth="flat", brows="angry", name="cop")


def referee():
    return spec(skin=SKIN["light"], hair="short", hair_col=(120, 120, 125), top="shirt", top_col=(245, 245, 245),
                sleeve="short", bottom="pants", bottom_col=(25, 25, 28), bowtie=True, height=1.8,
                mouth="flat", name="ref")


def cammarelle():
    return spec(skin=SKIN["light"], hair="short", hair_col=(40, 30, 25), top="vest", top_col=(30, 70, 200),
                top_col2=(240, 240, 240), bottom="trunks", bottom_col=(30, 70, 200), headguard=(30, 70, 200),
                gloves=(30, 70, 200), boots=(30, 30, 35), height=1.89, build=1.1, mouth="flat", name="cam")


def leo():
    return spec(skin=SKIN["light"], hair="short", hair_col=(30, 22, 18), bottom_col=(20, 20, 22),
                band_col=(200, 30, 30), gloves=(200, 30, 30), boots=(20, 20, 22), height=1.88, build=1.08,
                beard="stubble", mouth="flat", name="leo")


def klitschko():
    return spec(skin=SKIN["pale"], hair="blond", hair_col=(222, 182, 100), bottom_col=(25, 25, 30),
                band_col=(40, 90, 200), gloves=(40, 90, 200), boots=(25, 25, 30), height=1.98, build=1.12,
                mouth="flat", brows="normal", name="klitschko")


def ruiz():
    return spec(skin=(200, 145, 100), hair="short", hair_col=(20, 16, 14), beard="goatee", bottom_col=(30, 130, 60),
                band_col=(230, 230, 230), gloves=(200, 30, 30), boots=(30, 130, 60), height=1.88, build=1.32,
                belly=True, mouth="smile", name="ruiz")


def usyk():
    return spec(skin=SKIN["light"], hair="forelock", hair_col=(70, 55, 40), beard="stubble",
                bottom_col=(30, 80, 190), band_col=(250, 210, 30), gloves=(250, 210, 30), boots=(30, 80, 190),
                height=1.91, build=1.05, mouth="flat", name="usyk")


def dubois():
    return spec(skin=(80, 50, 34), hair="buzz", hair_col=(15, 12, 10), bottom_col=(200, 30, 35),
                band_col=(240, 240, 240), gloves=(200, 30, 35), boots=(200, 30, 35), height=1.96, build=1.15,
                beard="stubble", mouth="flat", brows="angry", name="dubois")


def fury():
    return spec(skin=SKIN["pale"], hair="short", hair_col=(60, 42, 30), beard="full", beard_col=(70, 48, 34),
                bottom_col=(20, 20, 24), band_col=(200, 200, 205), gloves=(20, 20, 24), glove_cuff=(200, 200, 205),
                boots=(20, 20, 24), height=2.06, build=1.25, mouth="grin", name="fury")


def roulette_boxers():
    """Generische Boxer für die Roulette-Zellen (Name, Spec)."""
    L = []
    pal = [(200, 30, 30), (30, 70, 200), (245, 245, 245), (20, 20, 22), (230, 180, 30), (30, 130, 60)]
    rows = [
        ("TYSON", "dark", "buzz", None, 1.78, 1.2),
        ("ALI", "brown", "short", None, 1.91, 1.05),
        ("FURY", "pale", "short", "full", 2.06, 1.25),
        ("USYK", "light", "forelock", "stubble", 1.91, 1.05),
        ("FOREMAN", "dark", "buzz", None, 1.92, 1.25),
        ("HOLYFIELD", "dark", "short", None, 1.89, 1.15),
        ("KLITSCHKO", "pale", "blond", None, 1.98, 1.12),
        ("LEWIS", "dark", "flat", "stubble", 1.96, 1.15),
        ("WILDER", "brown", "short", "stubble", 2.01, 0.95),
        ("CANELO", "light", "short", "stubble", 1.73, 1.1),
        ("FRAZIER", "dark", "short", None, 1.82, 1.15),
        ("LISTON", "dark", "short", None, 1.85, 1.2),
        ("RUIZ", "tan", "short", "goatee", 1.88, 1.32),
        ("MAYWEATHER", "brown", "buzz", None, 1.73, 0.95),
    ]
    for i, (n, sk, hs, bd, h, b) in enumerate(rows):
        c = pal[i % len(pal)]
        g = pal[(i + 2) % len(pal)]
        L.append((n, spec(skin=SKIN[sk], hair=hs, hair_col=(222, 182, 100) if hs == "blond" else (25, 20, 16),
                          beard=bd, bottom_col=c, band_col=(240, 240, 240) if c != (245, 245, 245) else (20, 20, 22),
                          gloves=g, boots=c, height=h, build=b, belly=(n == "RUIZ"), mouth="flat",
                          brows="angry", eyes="normal", name=n)))
    return L
