"""Flache 2D-Cartoonfiguren (Vektor-Look) als PNG mit Alpha, für Billboards in 3D.

Stil: Volltonfarben, dicke dunkle Kontur, großer runder Kopf, rechteckiger
Körper, Arme als abgerundete Balken. Arme/Kopf als eigene Teile, damit man
sie in Blender wie eine Scherenschnitt-Puppe bewegen kann.
"""
from PIL import Image, ImageDraw

OUT = (22, 26, 48)        # Konturfarbe (dunkles Marineblau)
LW = 7                    # Konturstärke in px (bei Skalierung 1)
S = 4                     # Supersampling


def _c(v):
    return tuple(int(x * S) for x in v)


class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)

    def rrect(self, box, r, fill, lw=LW):
        self.d.rounded_rectangle(_c(box), radius=r * S, fill=fill, outline=OUT, width=lw * S)

    def ellipse(self, box, fill, lw=LW):
        self.d.ellipse(_c(box), fill=fill, outline=OUT if lw else None, width=lw * S)

    def poly(self, pts, fill, lw=LW):
        self.d.polygon([_c(p) for p in pts], fill=fill)
        if lw:
            self.d.line([_c(p) for p in pts + [pts[0]]], fill=OUT, width=lw * S, joint="curve")

    def line(self, pts, w, fill=OUT):
        self.d.line([_c(p) for p in pts], fill=fill, width=int(w * S), joint="curve")

    def arc(self, box, a0, a1, w, fill=OUT):
        self.d.arc(_c(box), a0, a1, fill=fill, width=int(w * S))

    def save(self, path):
        self.im.resize((self.w, self.h), Image.LANCZOS).save(path)


def darker(c, f=0.75):
    return tuple(int(x * f) for x in c[:3]) + ((c[3],) if len(c) == 4 else ())


def head(path, skin, hair=None, hair_style="short", mustache=False, glasses=False,
         brows="normal", mouth="smile", eye_col=(255, 255, 255), pupil=(25, 25, 35), bald_sides=False):
    """Kopf 300x320 px, Hals unten mittig."""
    c = Canvas(300, 320)
    # Ohren
    c.ellipse((22, 140, 62, 200), skin)
    c.ellipse((238, 140, 278, 200), skin)
    # Kopf
    c.ellipse((40, 40, 260, 280), skin)
    # Haare
    if hair_style == "short" and hair:
        c.d.chord(_c((38, 30, 262, 230)), 180, 360, fill=hair, outline=OUT, width=LW * S)
        c.poly([(46, 128), (254, 128), (250, 104), (50, 104)], hair, lw=0)
    elif hair_style == "sides" and hair:
        c.ellipse((34, 120, 70, 190), hair)
        c.ellipse((230, 120, 266, 190), hair)
    # Augen
    for cx in (110, 190):
        c.ellipse((cx - 34, 120, cx + 34, 196), eye_col, lw=5)
        c.ellipse((cx - 13, 150, cx + 15, 182), pupil, lw=0)
        c.ellipse((cx - 3, 154, cx + 7, 164), (255, 255, 255), lw=0)
    # Brauen
    by = {"normal": 0, "angry": 8, "sad": -4, "raised": -10}[brows]
    tilt = {"normal": 0, "angry": 12, "sad": -10, "raised": 0}[brows]
    c.line([(80, 104 + by - tilt), (138, 104 + by + tilt * 0.3)], 9)
    c.line([(162, 104 + by + tilt * 0.3), (220, 104 + by - tilt)], 9)
    # Nase
    c.arc((136, 178, 164, 212), 20, 160, 5)
    # Brille
    if glasses:
        for cx in (110, 190):
            c.d.ellipse(_c((cx - 40, 116, cx + 40, 200)), outline=OUT, width=6 * S)
        c.line([(150, 150), (150, 150)], 6)
        c.line([(140, 152), (160, 152)], 6)
    # Schnurrbart
    if mustache:
        c.d.chord(_c((112, 202, 188, 236)), 180, 360, fill=OUT)
    # Mund
    if mouth == "smile":
        c.arc((116, 196, 184, 246), 20, 160, 7)
    elif mouth == "frown":
        c.arc((122, 228, 178, 262), 200, 340, 7)
    elif mouth == "flat":
        c.line([(126, 236), (174, 236)], 7)
    elif mouth == "grin":
        c.d.chord(_c((108, 206, 192, 260)), 0, 180, fill=(255, 255, 255), outline=OUT, width=6 * S)
    c.save(path)


def body(path, top, bottom, skin, shoes=(30, 30, 40), vest=None, tank=False, trunks=False,
         gloves=None, build=1.0):
    """Körper 260x420 px (ohne Arme): Torso, Hose/Shorts, Beine, Schuhe."""
    c = Canvas(260, 420)
    w = int(78 * build)
    # Beine
    leg = skin if trunks else bottom
    for x in (130 - 46, 130 + 10):
        c.rrect((x, 250, x + 36, 392), 12, leg)
        c.rrect((x - 10, 378, x + 44, 410), 14, shoes)
    # Hose / Shorts
    if trunks:
        c.rrect((130 - w + 6, 232, 130 + w - 6, 300), 14, bottom)
        c.line([(130 - w + 10, 240), (130 + w - 10, 240)], 8, (240, 240, 240))
    else:
        c.rrect((130 - w + 10, 230, 130 + w - 10, 290), 10, bottom)
    # Torso
    c.rrect((130 - w, 20, 130 + w, 250), 26, skin if (tank and not top) else top)
    if vest:
        c.poly([(130 - w + 4, 30), (118, 30), (104, 246), (130 - w + 4, 246)], vest)
        c.poly([(130 + w - 4, 30), (142, 30), (156, 246), (130 + w - 4, 246)], vest)
    if top and not tank:
        # Kragen
        c.poly([(100, 22), (130, 60), (160, 22)], darker(top, 0.92), lw=5)
    c.save(path)


def arm(path, sleeve, skin, glove=None, length=200):
    """Arm 70xlength px, Schulter oben (Pivot oben mittig)."""
    c = Canvas(70, length + 40)
    c.rrect((12, 4, 58, length - 20), 22, sleeve)
    if glove:
        c.ellipse((0, length - 56, 70, length + 30), glove)
        c.rrect((14, length - 70, 56, length - 44), 8, (240, 240, 240))
    else:
        c.ellipse((10, length - 40, 60, length + 10), skin)
    c.save(path)
