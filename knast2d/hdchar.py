"""Detaillierte 2D-Figuren (frontal) mit Schattierung, Bart-/Haartextur, Stoppeln, Falten.

Einheiten: Figur ist 140u breit und 215u hoch (Kopf ca. 1/3 der Höhe). draw() gibt ein RGBA-Bild
in Zielhöhe zurück. Alle Formen werden als Masken mit Supersampling gezeichnet, geglättet,
mit dunkler Kontur versehen und mit einer Schattenseite (Cel-Shading) gefüllt.
"""
import math

import cv2
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

OUT = (24, 22, 30)
W_U, H_U = 140.0, 230.0
YOFF = 15.0
SS = 3

SKIN = {"pale": (242, 204, 176), "light": (230, 182, 146), "olive": (206, 154, 112),
        "tan": (186, 128, 88), "brown": (124, 78, 50), "dark": (88, 54, 36)}


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def dk(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c[:3])


def dilate(m, n):
    n = max(1, int(n))
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * n + 1, 2 * n + 1))
    return Image.fromarray(cv2.dilate(np.asarray(m), k))


class Cv:
    def __init__(self, px_h, crop_u=None, ss=SS):
        self.ss = ss
        self.k = px_h / H_U * ss
        self.w, self.h = int(W_U * self.k), int((crop_u + YOFF if crop_u else H_U) * self.k)
        self.im = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        self.lw = max(2, int(1.7 * self.k))

    def P(self, x, y):
        return (x * self.k, (y + YOFF) * self.k)

    def mask(self, items, smooth=0.0):
        m = Image.new("L", (self.w, self.h), 0)
        d = ImageDraw.Draw(m)
        for it in items:
            kind = it[0]
            if kind == "poly":
                d.polygon([self.P(*p) for p in it[1]], fill=255)
            elif kind == "ell":
                cx, cy, rx, ry = it[1:5]
                d.ellipse([*self.P(cx - rx, cy - ry), *self.P(cx + rx, cy + ry)], fill=255)
            elif kind == "rr":
                x0, y0, x1, y1, r = it[1:6]
                d.rounded_rectangle([*self.P(x0, y0), *self.P(x1, y1)], radius=r * self.k, fill=255)
            elif kind == "line":
                pts, w = it[1], it[2]
                d.line([self.P(*p) for p in pts], fill=255, width=int(w * self.k), joint="curve")
                for p in pts:
                    q = self.P(*p)
                    r = w * self.k / 2
                    d.ellipse([q[0] - r, q[1] - r, q[0] + r, q[1] + r], fill=255)
            elif kind == "sub":
                sm = self.mask(it[1])
                m = ImageChops.subtract(m, sm)
                d = ImageDraw.Draw(m)
        if smooth:
            m = m.filter(ImageFilter.GaussianBlur(smooth * self.k)).point(lambda v: 255 if v > 127 else 0)
        return m

    def fill(self, m, col, a=255):
        layer = Image.new("RGBA", (self.w, self.h), tuple(col[:3]) + (a,))
        self.im.paste(layer, (0, 0), m if a == 255 else m.point(lambda v: v * a // 255))

    def put(self, m, col, outline=True, shade=0.78, sdir=(-1, -1), sdist=5.0, hl=None, lw=None):
        if outline:
            self.fill(dilate(m, lw or self.lw), OUT)
        self.fill(m, col)
        st = getattr(self, "stripes", None)
        if st and col == self.stripe_base:
            if getattr(self, "_stm", None) is None:
                ys = (np.arange(self.h) / self.k) % 11 < 5
                self._stm = Image.fromarray(np.repeat((ys * 255).astype(np.uint8)[:, None], self.w, 1), "L")
            self.fill(ImageChops.multiply(m, self._stm), st)
        if shade:
            dx, dy = int(sdir[0] * sdist * self.k), int(sdir[1] * sdist * self.k)
            sh = ImageChops.subtract(m, ImageChops.offset(m, -dx, -dy))
            sh = sh.filter(ImageFilter.GaussianBlur(0.4 * self.k))
            self.fill(ImageChops.multiply(sh, m), dk(col, shade))
        if hl:
            dx, dy = int(2.5 * self.k), int(2.5 * self.k)
            h2 = ImageChops.subtract(m, ImageChops.offset(m, dx, dy)).filter(ImageFilter.GaussianBlur(0.8 * self.k))
            self.fill(ImageChops.multiply(h2, m).point(lambda v: v * 0.55), hl)

    def line(self, pts, w, col=OUT):
        d = ImageDraw.Draw(self.im)
        d.line([self.P(*p) for p in pts], fill=col, width=max(1, int(w * self.k)), joint="curve")

    def ell(self, cx, cy, rx, ry, col, outline=None, ow=1.0):
        d = ImageDraw.Draw(self.im)
        d.ellipse([*self.P(cx - rx, cy - ry), *self.P(cx + rx, cy + ry)], fill=col,
                  outline=outline, width=int(ow * self.k) if outline else 0)

    def arc(self, cx, cy, rx, ry, a0, a1, w, col=OUT):
        d = ImageDraw.Draw(self.im)
        d.arc([*self.P(cx - rx, cy - ry), *self.P(cx + rx, cy + ry)], a0, a1, fill=col, width=max(1, int(w * self.k)))

    def texture(self, m, cols, n, length, width, seed, angle=(80, 100), dots=False):
        """Haarstriche/Punkte innerhalb Maske m."""
        rng = np.random.default_rng(seed)
        layer = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        bb = m.getbbox()
        if not bb:
            return
        for _ in range(n):
            x = rng.uniform(bb[0], bb[2])
            y = rng.uniform(bb[1], bb[3])
            c = cols[int(rng.integers(0, len(cols)))]
            if dots:
                r = width * self.k * rng.uniform(0.5, 1.0)
                d.ellipse([x - r, y - r, x + r, y + r], fill=c + (255,))
            else:
                a = math.radians(rng.uniform(*angle))
                L = length * self.k * rng.uniform(0.6, 1.2)
                d.line([(x, y), (x + math.cos(a) * L, y + math.sin(a) * L)], fill=c + (255,),
                       width=max(1, int(width * self.k)))
        self.im.paste(layer, (0, 0), ImageChops.multiply(layer.getchannel("A"), m))

    def text(self, xy, s, size, col, font):
        d = ImageDraw.Draw(self.im)
        f = ImageFont.truetype(font, int(size * self.k))
        w = d.textlength(s, font=f)
        d.text((xy[0] * self.k - w / 2, (xy[1] + YOFF) * self.k), s, font=f, fill=col)

    def done(self):
        return self.im.resize((self.w // self.ss, self.h // self.ss), Image.LANCZOS)


FONT = None


# ------------------------------------------------------------------ Figur
def fighter(spec, px_h, expr="neutral", glow=0.0, font=None, seed=1, crop_u=None, ss=SS, arms=None):
    arms = arms or {}
    s = dict(skin=SKIN["light"], hair="buzz", hair_col=(34, 26, 22), beard="full", beard_col=(34, 26, 22),
             outfit="jumpsuit", cloth=(232, 112, 34), number="", build=1.0, ears="normal", hat=None,
             brow_col=None, tattoo=None, eye_col=(70, 46, 30), jaw=1.0, face_w=1.0, nose="normal",
             shorts=(200, 30, 30), gloves=None, glove_band=(240, 240, 240), pants=(50, 60, 90), female=False)
    s.update(spec)
    c = Cv(px_h, crop_u, ss)
    c.stripes, c.stripe_base = s.get("stripes"), tuple(s["cloth"])
    skin = s["skin"]
    sk_sh = dk(skin, 0.8)
    b = s["build"]
    cx = 70.0

    # ---------------- Beine + Stiefel
    if s["outfit"] == "jumpsuit":
        legs = c.mask([("poly", [(cx - 24 * b, 138), (cx - 1, 138), (cx - 3, 200), (cx - 22 * b, 200)]),
                       ("poly", [(cx + 1, 138), (cx + 24 * b, 138), (cx + 22 * b, 200), (cx + 3, 200)])], 0.6)
        c.put(legs, s["cloth"], sdir=(-1, 0), sdist=4)
        c.line([(cx - 14 * b, 172), (cx - 8 * b, 170)], 0.8, dk(s["cloth"], 0.7))
        c.line([(cx + 9 * b, 168), (cx + 15 * b, 171)], 0.8, dk(s["cloth"], 0.7))
    elif s["outfit"] in ("casual", "shirt", "dress"):
        legs = c.mask([("poly", [(cx - 23 * b, 138), (cx - 1, 138), (cx - 3, 200), (cx - 21 * b, 200)]),
                       ("poly", [(cx + 1, 138), (cx + 23 * b, 138), (cx + 21 * b, 200), (cx + 3, 200)])], 0.6)
        c.put(legs, s["pants"], sdir=(-1, 0), sdist=4)
        c.line([(cx - 12 * b, 172), (cx - 7 * b, 170)], 0.7, dk(s["pants"], 0.7))
    else:
        legs = c.mask([("poly", [(cx - 21 * b, 150), (cx - 3, 150), (cx - 5, 198), (cx - 19 * b, 198)]),
                       ("poly", [(cx + 3, 150), (cx + 21 * b, 150), (cx + 19 * b, 198), (cx + 5, 198)])], 0.6)
        c.put(legs, skin, sdir=(-1, 0), sdist=4)
    boots = c.mask([("rr", cx - 24 * b, 196, cx - 1, 211, 4), ("rr", cx + 1, 196, cx + 24 * b, 211, 4)])
    if s["outfit"] == "fight":
        c.put(boots, skin, shade=0.8, sdir=(0, -1), sdist=3)
    else:
        c.put(boots, (34, 32, 38), shade=0.6, hl=(120, 120, 130))

    # ---------------- Arme: Oberarm hinter dem Torso, Unterarm + Hand davor
    arm_w = 15 * b
    acol = s["cloth"] if s["outfit"] in ("jumpsuit", "casual", "shirt", "dress") else skin
    poses = {-1: arms.get("L", (8, -4)), 1: arms.get("R", (8, -4))}
    joints = {}
    for sx in (-1, 1):
        a, e = poses[sx]
        sh = (cx + sx * 31 * b, 86)
        ar, er = math.radians(a), math.radians(a + e)
        el = (sh[0] + sx * math.sin(ar) * 32, sh[1] + math.cos(ar) * 32)
        ha = (el[0] + sx * math.sin(er) * 29, el[1] + math.cos(er) * 29)
        joints[sx] = (sh, el, ha, er)
        am = c.mask([("line", [sh, el], arm_w)], 0.3)
        c.put(am, acol, sdir=(-sx, 0), sdist=4.5)
        if s["tattoo"] and acol == skin:
            tm = c.mask([("line", [(sh[0], sh[1] + 6), el], arm_w * 0.6)], 0.3)
            c.texture(tm, [s["tattoo"]], 60, 3.0, 0.7, seed + sx, angle=(0, 360))

    def forearms():
        for sx in (-1, 1):
            sh, el, ha, er = joints[sx]
            fm = c.mask([("line", [el, ha], arm_w * 0.95)], 0.3)
            c.put(fm, acol, sdir=(-sx, 0), sdist=4.5)
            if s["outfit"] == "jumpsuit":
                c.line([(el[0] - 5, el[1] - 1), (el[0] + 5, el[1] + 2)], 0.8, dk(acol, 0.7))
            if s["tattoo"] and acol == skin:
                tm = c.mask([("line", [el, ha], arm_w * 0.55)], 0.3)
                c.texture(tm, [s["tattoo"]], 50, 3.0, 0.7, seed + sx + 5, angle=(0, 360))
            hx, hy_ = ha[0] + sx * math.sin(er) * 4, ha[1] + math.cos(er) * 4
            if s["gloves"]:
                dx, dy = sx * math.sin(er), math.cos(er)
                band = c.mask([("line", [(ha[0] - dx * 3, ha[1] - dy * 3), (ha[0] + dx * 1, ha[1] + dy * 1)], arm_w * 1.1)], 0.2)
                c.put(band, s["glove_band"], shade=0.85, sdir=(-sx, 0), sdist=2)
                gx, gy = ha[0] + dx * 9, ha[1] + dy * 9
                g = c.mask([("ell", gx, gy, 12.5 * b, 12.5), ("ell", gx - sx * 6 * b, gy + dy * 2, 6.5, 6.5)], 0.4)
                c.put(g, s["gloves"], sdir=(-sx, -1), sdist=4, hl=(255, 255, 255))
            else:
                hand = c.mask([("ell", hx, hy_, 7.5 * b, 8.5)], 0.3)
                c.put(hand, skin, sdir=(-sx, -1), sdist=2.5)

    # ---------------- lange Haare hinten (hinter Torso und Kopf)
    if s["hair"] == "long":
        fw0 = 27 * s["face_w"]
        lh = c.mask([("ell", cx, 38, fw0 + 6, 31), ("rr", cx - fw0 - 7, 36, cx - fw0 + 12, 98, 9),
                     ("rr", cx + fw0 - 12, 36, cx + fw0 + 7, 98, 9)], 1.4)
        c.put(lh, s["hair_col"], shade=0.75, sdir=(-1, -1), sdist=4)
        c.texture(lh, [dk(s["hair_col"], 0.6), mix(s["hair_col"], (255, 255, 255), 0.2)], 300, 10, 0.5, seed + 21,
                  angle=(84, 96))

    # ---------------- Torso
    torso_pts = [(cx - 33 * b, 84), (cx - 22 * b, 76), (cx + 22 * b, 76), (cx + 33 * b, 84),
                 (cx + 27 * b, 142), (cx - 27 * b, 142)]
    if s["outfit"] == "jumpsuit":
        tm = c.mask([("poly", torso_pts)], 1.2)
        c.put(tm, s["cloth"], sdir=(-1, -0.3), sdist=5)
        # Kragen, Reißverschluss, Taschen, Nähte
        col2 = dk(s["cloth"], 0.72)
        coll = c.mask([("poly", [(cx - 14, 75), (cx, 92), (cx + 14, 75), (cx + 19, 78), (cx, 100), (cx - 19, 78)])], 0.3)
        c.put(coll, dk(s["cloth"], 0.92), shade=0, lw=1)
        neck = c.mask([("poly", [(cx - 11, 72), (cx + 11, 72), (cx, 90)])], 0.3)
        c.put(neck, skin, shade=0.75, sdir=(0, -1), sdist=4, outline=False)
        c.line([(cx, 98), (cx, 140)], 0.9, col2)
        for sx in (-1, 1):
            pk = c.mask([("rr", cx + sx * 15 - 7, 99, cx + sx * 15 + 7, 113, 1.5)])
            c.put(pk, dk(s["cloth"], 0.95), shade=0, lw=1)
            c.line([(cx + sx * 15 - 7, 103), (cx + sx * 15 + 7, 103)], 0.7, col2)
            c.line([(cx + sx * 29 * b, 86), (cx + sx * 25 * b, 128)], 0.6, col2)
        c.line([(cx - 27 * b, 136), (cx + 27 * b, 136)], 0.8, col2)
        if s["number"]:
            pt = c.mask([("rr", cx + 4, 116, cx + 24, 126, 1)])
            c.put(pt, (238, 236, 228), shade=0, lw=1)
            if font:
                c.text((cx + 14, 116.6), s["number"], 7.6, (20, 20, 24), font)
    elif s["outfit"] in ("casual", "shirt", "dress"):
        tp = torso_pts if s["outfit"] != "dress" else torso_pts[:4] + [(cx + 31 * b, 160), (cx - 31 * b, 160)]
        tm = c.mask([("poly", tp)], 1.2)
        c.put(tm, s["cloth"], sdir=(-1, -0.3), sdist=5)
        col2 = dk(s["cloth"], 0.75)
        neck = c.mask([("ell", cx, 76, 10, 6)], 0.3)
        c.put(neck, skin, shade=0.75, sdir=(0, -1), sdist=3, lw=1)
        if s["outfit"] == "shirt":
            coll = c.mask([("poly", [(cx - 11, 74), (cx, 84), (cx - 5, 89), (cx - 13, 80)]),
                           ("poly", [(cx + 11, 74), (cx, 84), (cx + 5, 89), (cx + 13, 80)])], 0.2)
            c.put(coll, (250, 250, 250), shade=0, lw=1)
            for yy in (96, 108, 120, 132):
                c.ell(cx, yy, 1.1, 1.1, col2)
            bt = c.mask([("poly", [(cx - 9, 80), (cx, 84), (cx - 9, 88)]), ("poly", [(cx + 9, 80), (cx, 84), (cx + 9, 88)])])
            c.put(bt, (20, 20, 24), shade=0, lw=1)
            c.line([(cx, 86), (cx, 140)], 0.6, col2)
        c.line([(cx - 25 * b, 128), (cx - 18 * b, 132)], 0.7, col2)
        c.line([(cx + 18 * b, 130), (cx + 25 * b, 126)], 0.7, col2)
        if s["outfit"] == "casual" and s["number"]:
            c.ell(cx, 104, 9, 9, dk(s["cloth"], 0.8))
    else:
        tm = c.mask([("poly", torso_pts)], 1.2)
        c.put(tm, skin, sdir=(-1, -0.3), sdist=5)
        mc = dk(skin, 0.72)
        c.arc(cx - 12 * b, 92, 12 * b, 9, 20, 160, 0.9, mc)
        c.arc(cx + 12 * b, 92, 12 * b, 9, 20, 160, 0.9, mc)
        c.line([(cx, 86), (cx, 132)], 0.8, mc)
        for yy in (112, 121, 130):
            c.line([(cx - 8, yy), (cx - 2, yy + 1)], 0.7, mc)
            c.line([(cx + 2, yy + 1), (cx + 8, yy)], 0.7, mc)
        if s["tattoo"]:
            tt = c.mask([("ell", cx + 14 * b, 92, 9, 7)])
            c.texture(tt, [s["tattoo"]], 70, 2.5, 0.6, seed, angle=(0, 360))
        sm = c.mask([("rr", cx - 28 * b, 138, cx + 28 * b, 160, 3)], 0.3)
        c.put(sm, s["shorts"], sdir=(-1, 0), sdist=4)
        c.put(c.mask([("rr", cx - 28 * b, 138, cx + 28 * b, 144, 2)]), (240, 240, 240), shade=0, lw=1)

    forearms()

    # ---------------- Kopf
    fw = 27 * s["face_w"]

    jaw = s["jaw"]
    hy = 40.0
    ear_y = hy + 6
    for sx in (-1, 1):
        if s["ears"] == "cauli":
            em = c.mask([("ell", cx + sx * (fw + 1), ear_y, 6.0, 8.5), ("ell", cx + sx * (fw + 3), ear_y - 3, 4, 4)], 0.4)
        else:
            em = c.mask([("ell", cx + sx * (fw + 0.5), ear_y, 5.0, 8.0)], 0.3)
        c.put(em, skin, sdir=(sx, 0), sdist=2)
        c.arc(cx + sx * (fw + 0.5), ear_y, 2.6, 4.5, 90 - sx * 80, 270 - sx * 80, 0.8, dk(skin, 0.65))
    head = c.mask([("ell", cx, hy - 2, fw, 30),
                   ("poly", [(cx - fw, hy), (cx + fw, hy), (cx + fw * 0.86 * jaw, hy + 22), (cx + 10 * jaw, hy + 31),
                             (cx - 10 * jaw, hy + 31), (cx - fw * 0.86 * jaw, hy + 22)])], 2.2)
    c.put(head, skin, sdir=(-1, -0.4), sdist=5.5)
    # Stoppeln / Bart
    bcol = s["beard_col"]
    if s["beard"]:
        if s["beard"] == "full":
            bm = c.mask([("poly", [(cx - fw - 0.5, hy + 2), (cx - fw + 3, hy + 2), (cx - fw + 6, hy + 13),
                                   (cx - 9, hy + 16), (cx, hy + 17), (cx + 9, hy + 16), (cx + fw - 6, hy + 13),
                                   (cx + fw - 3, hy + 2), (cx + fw + 0.5, hy + 2), (cx + fw * 0.9 * jaw, hy + 24),
                                   (cx + 11, hy + 34), (cx, hy + 35.5), (cx - 11, hy + 34), (cx - fw * 0.9 * jaw, hy + 24)]),
                         ("sub", [("ell", cx, hy + 23.5, 7.5, 3.4)])], 0.9)
            bm = ImageChops.multiply(bm, dilate(head, 1.5 * c.k))
        elif s["beard"] == "short":
            bm = c.mask([("poly", [(cx - fw + 2, hy + 8), (cx - 8, hy + 17), (cx + 8, hy + 17), (cx + fw - 2, hy + 8),
                                   (cx + fw * 0.86 * jaw, hy + 23), (cx + 10, hy + 32), (cx - 10, hy + 32),
                                   (cx - fw * 0.86 * jaw, hy + 23)]),
                         ("sub", [("ell", cx, hy + 23.5, 7.5, 3.2)])], 0.8)
            bm = ImageChops.multiply(bm, head)
        elif s["beard"] == "goatee":
            bm = c.mask([("ell", cx, hy + 28, 7.5, 6), ("poly", [(cx - 9, hy + 21), (cx + 9, hy + 21), (cx + 6, hy + 25), (cx - 6, hy + 25)]),
                         ("sub", [("ell", cx, hy + 23.5, 6.5, 2.6)])], 0.6)
            bm = ImageChops.multiply(bm, head)
        else:
            bm = None
        if bm is not None:
            c.put(bm, bcol, outline=False, shade=0.75, sdir=(-1, -0.6), sdist=3)
            c.texture(bm, [dk(bcol, 0.65), mix(bcol, (255, 255, 255), 0.18)], 420, 2.6, 0.45, seed + 3, angle=(70, 110))
            # weicher Rand oben (Wangenstoppeln)
    st = c.mask([("ell", cx - 15, hy + 14, 8, 6), ("ell", cx + 15, hy + 14, 8, 6)])
    if s["female"]:
        bl = c.mask([("ell", cx - 16, hy + 13, 5.5, 3.2), ("ell", cx + 16, hy + 13, 5.5, 3.2)], 1.2)
        c.fill(bl, mix(skin, (235, 110, 120), 0.35))
    else:
        c.texture(ImageChops.multiply(st, head), [dk(skin, 0.7)], 90, 0, 0.35, seed + 9, dots=True)
    # Mund
    my = hy + 23.5
    if expr == "angry":
        mm = c.mask([("rr", cx - 7.5, my - 2.8, cx + 7.5, my + 3.2, 2.5)])
        c.put(mm, (60, 20, 22), shade=0, lw=1)
        tm = c.mask([("rr", cx - 6.3, my - 1.8, cx + 6.3, my + 1.0, 1)])
        c.fill(tm, (246, 242, 232))
        for i in range(-2, 3):
            c.line([(cx + i * 2.4, my - 1.8), (cx + i * 2.4, my + 1)], 0.35, (150, 140, 130))
    elif expr in ("happy", "shout"):
        mm = c.mask([("ell", cx, my + 0.5, 7.5, 4.6 if expr == "happy" else 5.8), ("sub", [("rr", cx - 9, my - 9, cx + 9, my - 0.2 if expr == "happy" else my - 5, 1)])])
        c.put(mm, (90, 24, 28), shade=0, lw=1)
        c.fill(ImageChops.multiply(mm, c.mask([("rr", cx - 8, my - 1, cx + 8, my + 1.4, 0)])), (246, 242, 232))
        c.fill(ImageChops.multiply(mm, c.mask([("ell", cx, my + 5.5, 4.5, 2.4)])), (220, 90, 100))
        if s["female"]:
            c.line([(cx - 8, my - 0.4), (cx - 3, my - 1.6), (cx, my - 0.9), (cx + 3, my - 1.6), (cx + 8, my - 0.4)], 1.3, (200, 70, 90))
            c.arc(cx, my + 0.5, 7.9, 5.0, 15, 165, 1.3, (200, 70, 90))
    elif expr in ("shock", "ko"):
        mm = c.mask([("ell", cx, my + 1, 3.4, 3.8 if expr == "shock" else 1.8)])
        c.put(mm, (90, 24, 28), shade=0, lw=1)
    elif expr == "smirk":
        lm = c.mask([("ell", cx, my + 1.4, 5.5, 2.0)])
        c.fill(lm, dk(skin, 0.78))
        c.line([(cx - 6, my), (cx, my + 0.6), (cx + 6, my - 1.6)], 1.1, (70, 30, 30))
    else:
        lm = c.mask([("ell", cx, my + 1.4, 5.5, 2.0)])
        c.fill(lm, dk(skin, 0.78))
        c.line([(cx - 6, my), (cx - 2, my + 0.5), (cx + 2, my + 0.5), (cx + 6, my)], 1.1, (70, 30, 30))
    # Schnurrbart (über Mund)
    if s["beard"] in ("full", "short", "goatee"):
        mu = c.mask([("poly", [(cx - 10, my - 1.4), (cx - 4, my - 5.5), (cx, my - 4.6), (cx + 4, my - 5.5), (cx + 10, my - 1.4),
                               (cx + 6, my - 2.4), (cx, my - 2.4), (cx - 6, my - 2.4)])], 0.5)
        c.put(mu, bcol, outline=False, shade=0)
        c.texture(mu, [dk(bcol, 0.6)], 80, 2.0, 0.4, seed + 4, angle=(60, 120))
    # Nase
    ny = hy + 16
    nw = (5.0 if s["nose"] == "normal" else 6.5) * (0.8 if s["female"] else 1.0)
    nm = c.mask([("poly", [(cx - 1.5, hy + 3), (cx + 1.5, hy + 3), (cx + nw, ny), (cx + nw * 0.6, ny + 2.6),
                           (cx - nw * 0.6, ny + 2.6), (cx - nw, ny)])], 0.9)
    c.fill(ImageChops.subtract(nm, ImageChops.offset(nm, int(-2 * c.k), 0)), dk(skin, 0.8))
    c.arc(cx, ny, nw * 0.9, 2.6, 10, 170, 0.9, dk(skin, 0.55))
    c.ell(cx - 2.6, ny + 1.0, 1.1, 0.7, dk(skin, 0.45))
    c.ell(cx + 2.6, ny + 1.0, 1.1, 0.7, dk(skin, 0.45))
    c.line([(cx + 2.0, hy + 4), (cx + nw - 0.5, ny - 1)], 0.6, dk(skin, 0.7))
    # Augen
    ey = hy + 4
    for sx in (-1, 1):
        ex = cx + sx * 10.5
        if expr == "ko":
            c.line([(ex - 4, ey - 3.5), (ex + 4, ey + 3.5)], 1.6)
            c.line([(ex - 4, ey + 3.5), (ex + 4, ey - 3.5)], 1.6)
            continue
        c.ell(ex, ey + 4, 6.2, 1.6, dk(skin, 0.86))  # Augenring
        c.ell(ex, ey, 5.6, 4.4, (250, 248, 242), outline=OUT, ow=0.9)
        ic = s["eye_col"]
        if glow:
            ic = mix(ic, (255, 60, 20), glow)
        c.ell(ex + sx * -0.6, ey + 0.4, 2.9, 3.1, ic)
        c.ell(ex + sx * -0.6, ey + 0.4, 1.4, 1.5, (18, 14, 14) if not glow else (255, 230, 160))
        c.ell(ex + sx * -0.6 + 1.0, ey - 0.8, 0.8, 0.8, (255, 255, 255))
        # Oberlid
        lid = 25 if expr not in ("angry", "shout") else 0
        c.arc(ex, ey + 0.2, 5.8, 4.6, 190 + lid * (sx < 0), 350 - lid * (sx > 0), 1.4)
        if s["female"]:
            for j in range(3):
                a0 = math.radians(200 + j * 12) if sx < 0 else math.radians(340 - j * 12)
                px0, py0 = ex + math.cos(a0) * 5.8, ey + math.sin(a0) * 4.6
                c.line([(px0, py0), (px0 + math.cos(a0) * 2.2, py0 + math.sin(a0) * 2.2 - 0.6)], 0.7)
        if expr == "angry":
            lm = c.mask([("poly", [(ex - 6.5, ey - 5.5), (ex + 6.5, ey - 5.5),
                                   (ex + 6.5, ey - 0.5 - sx * 2.6), (ex - 6.5, ey - 0.5 + sx * 2.6)])])
            c.fill(ImageChops.multiply(lm, c.mask([("ell", ex, ey, 6.1, 4.9)])), dk(skin, 0.9))
            c.line([(ex - 6, ey - 0.5 + sx * 2.6), (ex + 6, ey - 0.5 - sx * 2.6)], 1.2)
    # Augenbrauen
    bc = s["brow_col"] or s["hair_col"]
    for sx in (-1, 1):
        x_in, x_out = cx + sx * 4, cx + sx * 17
        if expr in ("angry", "shout"):
            yi, yo = ey - 4.5, ey - 10
        elif expr in ("shock", "happy", "ko"):
            yi, yo = ey - 11, ey - 10
        else:
            yi, yo = ey - 8, ey - 8.5
        th = 1.6 if s["female"] else 3.4
        if s["female"]:
            xm = (x_in + x_out) / 2
            bm2 = c.mask([("line", [(x_in, yi + 1.5), (xm, yi - 1.2), (x_out, yo + 1.2)], th)], 0.2)
        else:
            bm2 = c.mask([("poly", [(x_in, yi), (x_out, yo - 1), (x_out + sx * 1, yo + 1.6), (x_in, yi + th)])], 0.4)
        c.put(bm2, bc, outline=False, shade=0)
        c.texture(bm2, [dk(bc, 0.6)], 40, 1.6, 0.35, seed + 7 + sx, angle=(-20, 20))
    if expr == "angry":
        c.line([(cx - 2, ey - 8), (cx - 1, ey - 4)], 0.6, dk(skin, 0.65))
        c.line([(cx + 2, ey - 8), (cx + 1, ey - 4)], 0.6, dk(skin, 0.65))
    # Haare / Hut
    hc = s["hair_col"]
    top = hy - 32
    if s["hair"] == "buzz":
        hm = c.mask([("ell", cx, hy - 3, fw + 0.8, 30.5), ("sub", [("poly", [(cx - fw - 2, hy + 40), (cx + fw + 2, hy + 40),
                                                                            (cx + fw + 2, hy - 4), (cx + fw - 4, hy - 7),
                                                                            (cx + 12, hy - 15.5), (cx, hy - 16.5),
                                                                            (cx - 12, hy - 15.5), (cx - fw + 4, hy - 7),
                                                                            (cx - fw - 2, hy - 4)])])], 1.0)
        c.put(hm, hc, outline=False, shade=0.8, sdir=(-1, -1), sdist=3)
        c.texture(hm, [mix(hc, skin, 0.18), dk(hc, 0.7)], 900, 0, 0.22, seed + 11, dots=True)
        fade = c.mask([("rr", cx - fw - 2, hy - 8, cx - fw + 5, hy + 4, 2), ("rr", cx + fw - 5, hy - 8, cx + fw + 2, hy + 4, 2)], 0.8)
        c.texture(ImageChops.multiply(fade, head), [mix(hc, skin, 0.45)], 160, 0, 0.3, seed + 12, dots=True)
    elif s["hair"] == "slick":
        hm = c.mask([("ell", cx, hy - 8, fw + 1, 26), ("ell", cx - 3, top + 1, fw - 4, 8),
                     ("sub", [("poly", [(cx - fw - 3, hy + 40), (cx + fw + 3, hy + 40), (cx + fw + 3, hy - 6),
                                        (cx + fw - 5, hy - 10), (cx + 10, hy - 17), (cx - 10, hy - 17),
                                        (cx - fw + 5, hy - 10), (cx - fw - 3, hy - 6)])])], 1.2)
        c.put(hm, hc, outline=True, shade=0.75, sdir=(-1, -1), sdist=3, lw=int(c.lw * 0.7))
        c.texture(hm, [dk(hc, 0.6), mix(hc, (255, 255, 255), 0.25)], 220, 7, 0.5, seed + 13, angle=(170, 200))
        side = c.mask([("rr", cx - fw - 1.5, hy - 6, cx - fw + 4, hy + 6, 2), ("rr", cx + fw - 4, hy - 6, cx + fw + 1.5, hy + 6, 2)])
        c.texture(ImageChops.multiply(side, head), [mix(hc, skin, 0.4)], 120, 0, 0.3, seed + 14, dots=True)
    elif s["hair"] == "bald":
        c.ell(cx - 9, hy - 20, 7, 3.5, mix(skin, (255, 255, 255), 0.35))
    elif s["hair"] == "long":
        hm = c.mask([("ell", cx, hy - 5, fw + 1.5, 28.5), ("sub", [("poly", [(cx - fw - 3, hy + 40), (cx + fw + 3, hy + 40),
                                                                             (cx + fw + 3, hy + 2), (cx + fw - 3, hy - 4),
                                                                             (cx + 4, hy - 15), (cx - 8, hy - 11),
                                                                             (cx - fw + 2, hy - 2), (cx - fw - 3, hy + 4)])])], 1.0)
        c.put(hm, hc, outline=True, shade=0.75, sdir=(-1, -1), sdist=3, lw=int(c.lw * 0.7))
        c.texture(hm, [dk(hc, 0.6), mix(hc, (255, 255, 255), 0.15)], 140, 9, 0.4, seed + 22, angle=(105, 125))
    elif s["hair"] == "short":
        hm = c.mask([("ell", cx, hy - 5, fw + 1.5, 28.5), ("sub", [("poly", [(cx - fw - 3, hy + 40), (cx + fw + 3, hy + 40),
                                                                             (cx + fw + 3, hy - 3), (cx + fw - 4, hy - 8),
                                                                             (cx + 8, hy - 14), (cx - 8, hy - 14),
                                                                             (cx - fw + 4, hy - 8), (cx - fw - 3, hy - 3)])])], 1.0)
        c.put(hm, hc, outline=True, shade=0.75, sdir=(-1, -1), sdist=3, lw=int(c.lw * 0.7))
        c.texture(hm, [dk(hc, 0.55), mix(hc, (255, 255, 255), 0.2)], 500, 0, 0.45, seed + 15, dots=True)
    if s["hat"] == "papakha":
        pm = c.mask([("rr", cx - fw - 2, top - 12, cx + fw + 2, hy - 13, 9)], 0.8)
        c.put(pm, (126, 120, 112), shade=0.72, sdir=(-1, -1), sdist=4)
        rng = np.random.default_rng(seed + 16)
        for _ in range(170):
            x = rng.uniform(cx - fw + 1, cx + fw - 1)
            y = rng.uniform(top - 10, hy - 15)
            r = rng.uniform(1.4, 2.4)
            c.arc(x, y, r, r * 0.8, rng.uniform(0, 180), rng.uniform(220, 360), 0.55,
                  (88, 84, 78) if rng.random() < 0.6 else (176, 170, 160))
    return c.done()


# ------------------------------------------------------------------ Kämpfer-Specs (Parodie-Karikaturen)
TOPURIA = dict(skin=SKIN["olive"], hair="buzz", hair_col=(30, 24, 22), beard="full", beard_col=(32, 25, 22),
               ears="cauli", jaw=1.06, face_w=1.02, eye_col=(64, 42, 28), number="1997")
KHABIB = dict(skin=SKIN["light"], hair="short", hair_col=(44, 32, 26), beard="full", beard_col=(60, 42, 32),
              hat="papakha", ears="cauli", eye_col=(80, 60, 40), number="2908")
CONOR = dict(skin=SKIN["pale"], hair="slick", hair_col=(70, 46, 32), beard="full", beard_col=(176, 96, 52),
             brow_col=(96, 60, 40), eye_col=(70, 110, 140), number="1407")
NGANNOU = dict(skin=SKIN["dark"], hair="bald", beard="short", beard_col=(26, 20, 18), build=1.15, jaw=1.1,
               face_w=1.08, nose="wide", eye_col=(40, 26, 20), number="0509", brow_col=(26, 20, 18))
JONES = dict(skin=SKIN["brown"], hair="short", hair_col=(24, 18, 16), beard="goatee", beard_col=(24, 18, 16),
             nose="wide", eye_col=(40, 26, 20), number="0719")
