"""UFC-Knast-Roulette Ilia Topuria – 2D-Version mit detaillierten Figuren (knast2d/hdchar.py).

Nutzt Zeitplan, Texteinblendungen, Untertitel und Ton aus compose.py; ersetzt nur die Szenenbilder.
    python compose2d.py <work> <frames> [--frames t1,t2] [--range a b] [--jobs N]
    python compose2d.py <work> --audio
"""
import importlib.util
import math
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "knast2d"))
import cells as CL  # noqa: E402
import hdchar as H  # noqa: E402

spec = importlib.util.spec_from_file_location("it3d", os.path.join(HERE, "compose.py"))
IT = importlib.util.module_from_spec(spec)
sys.modules["it3d"] = IT
spec.loader.exec_module(IT)

W, HH = 1080, 1920
lerp, seg, clamp = IT.lerp, IT.seg, IT.clamp
ease_out, ease_io = IT.ease_out, IT.ease_io
T_MUG = IT.T_MATA


def FONT():
    return os.path.join(IT.C.WORK, "fonts", "Anton.ttf")


def fnt(size):
    return ImageFont.truetype(FONT(), size)


# ------------------------------------------------------------------ Figuren (Parodie-Karikaturen)
def sp(base, **kw):
    s = dict(base)
    s.update(kw)
    return s


TOPU_J = H.TOPURIA
TOPU = sp(H.TOPURIA, outfit="fight", shorts=(170, 20, 30), gloves=(28, 28, 32), glove_band=(200, 30, 40))
TOPU_KID = dict(skin=H.SKIN["olive"], hair="short", hair_col=(30, 24, 22), beard=None, outfit="fight",
                shorts=(200, 30, 40), build=0.85, face_w=0.98, eye_col=(64, 42, 28))
TOPU_TEEN = sp(TOPU_KID, build=0.95, shorts=(170, 20, 30), gloves=(200, 30, 40), glove_band=(245, 245, 245))
KID2 = dict(skin=H.SKIN["light"], hair="short", hair_col=(90, 60, 40), beard=None, outfit="fight",
            shorts=(30, 70, 180), build=0.85, eye_col=(60, 90, 120))
BRO = dict(skin=H.SKIN["olive"], hair="buzz", hair_col=(30, 24, 22), beard="short", beard_col=(34, 26, 22),
           outfit="fight", shorts=(30, 50, 120), gloves=(30, 80, 200), glove_band=(245, 245, 245))
DAD = dict(skin=H.SKIN["olive"], hair="short", hair_col=(40, 32, 28), beard="short", beard_col=(46, 36, 30),
           outfit="casual", cloth=(50, 70, 110), pants=(40, 40, 50))
MOM = dict(skin=H.SKIN["light"], hair="long", hair_col=(54, 36, 28), beard=None, outfit="dress",
           cloth=(190, 40, 60), pants=(40, 40, 50), face_w=0.9, jaw=0.82, female=True, eye_col=(70, 50, 34))
BABY = dict(skin=H.SKIN["olive"], hair="short", hair_col=(40, 30, 26), beard=None, outfit="casual",
            cloth=(250, 250, 250), pants=(250, 250, 250), build=0.8)
VOLK = dict(skin=H.SKIN["pale"], hair="buzz", hair_col=(96, 64, 42), beard="short", beard_col=(120, 76, 46),
            outfit="fight", shorts=(30, 60, 170), gloves=(28, 28, 32), glove_band=(30, 60, 170),
            eye_col=(70, 100, 130), brow_col=(100, 66, 44))
HOLLO = dict(skin=(184, 128, 92), hair="short", hair_col=(24, 18, 16), beard="short", beard_col=(26, 20, 18),
             outfit="fight", shorts=(235, 235, 235), gloves=(28, 28, 32), glove_band=(235, 235, 235))
OLIV = dict(skin=(196, 140, 100), hair="short", hair_col=(26, 20, 16), beard="short", beard_col=(30, 22, 18),
            outfit="fight", shorts=(240, 196, 30), gloves=(28, 28, 32), glove_band=(240, 196, 30),
            tattoo=(40, 50, 60))
DEBUT = dict(skin=H.SKIN["light"], hair="short", hair_col=(110, 76, 50), beard=None, outfit="fight",
             shorts=(30, 130, 70), gloves=(28, 28, 32), glove_band=(30, 130, 70))
REF = dict(skin=H.SKIN["light"], hair="short", hair_col=(120, 116, 112), beard=None, outfit="shirt",
           cloth=(246, 246, 246), pants=(30, 30, 34))

SPECS = {"topu": TOPU, "topuj": TOPU_J, "kid": TOPU_KID, "teen": TOPU_TEEN, "kid2": KID2, "bro": BRO,
         "dad": DAD, "mom": MOM, "baby": BABY, "volk": VOLK, "hollo": HOLLO, "oliv": OLIV, "debut": DEBUT,
         "ref": REF}
SEEDS = {k: i for i, k in enumerate(SPECS)}

GUARD = {"L": (40, 150), "R": (40, 150)}
VICTORY = {"L": (165, 10), "R": (165, 10)}
PUNCH_R = {"L": (40, 150), "R": (90, 0)}       # Schlag nach rechts (Gegner rechts)
PUNCH_L = {"L": (90, 0), "R": (40, 150)}       # Schlag nach links
HOOK_R = {"L": (40, 150), "R": (115, -55)}
PADS = {"L": (75, 60), "R": (75, 60)}
GRAB = {"L": (70, 20), "R": (70, 20)}
WAVE = {"L": (150, 30), "R": (150, -30)}
HOLD = {"L": (25, 100), "R": (25, 100)}

_SPR = {}


def spr(name, h, expr="neutral", arms=None, glow=0.0):
    arms = arms or {}
    key = (name, int(h), expr, tuple(sorted(arms.items())), round(glow, 1))
    if key not in _SPR:
        if len(_SPR) > 260:
            _SPR.clear()
        _SPR[key] = H.fighter(SPECS[name], int(h), expr=expr, glow=glow, font=FONT(), seed=SEEDS[name],
                              arms=arms)
    return _SPR[key]


FOOT = (211 + H.YOFF) / H.H_U


def put(img, name, x, foot, h, expr="neutral", arms=None, rot=0.0, shadow=True, glow=0.0, dy=0.0):
    """Figur mit Fußmitte bei (x, foot). rot in Grad (90 = liegt, Kopf nach rechts)."""
    s = spr(name, h, expr, arms, glow)
    if shadow:
        sw = int(h * 0.36 * (1 + abs(rot) / 90 * 1.2))
        sh = Image.new("RGBA", (sw * 2 + 40, 80), (0, 0, 0, 0))
        ImageDraw.Draw(sh).ellipse([20, 20, 20 + sw * 2, 60], fill=(0, 0, 0, 120))
        sh = sh.filter(ImageFilter.GaussianBlur(10))
        img.alpha_composite(sh, (int(x - sw - 20 + rot / 90 * h * 0.0), int(foot - 40)))
    if rot:
        # um die Fußmitte drehen
        px, py = s.width / 2, s.height * FOOT
        big = Image.new("RGBA", (s.height * 2, s.height * 2), (0, 0, 0, 0))
        big.alpha_composite(s, (int(s.height - px), int(s.height - py)))
        big = big.rotate(-rot, resample=Image.BICUBIC, center=(s.height, s.height))
        # liegende Figur: Körper zur Bildmitte verschieben, Rücken auf dem Boden
        sn = math.sin(math.radians(rot))
        lift = abs(sn) * s.width * 0.16
        xe = lerp(x, 400, abs(sn))
        img.alpha_composite(big, (int(xe - s.height), int(foot - s.height - lift)))
    else:
        img.alpha_composite(s, (int(x - s.width / 2), int(foot + dy - s.height * FOOT)))


# ------------------------------------------------------------------ Kamera / Look
def camera(img, s=1.0, cx=540, cy=960, dx=0.0, dy=0.0):
    if s == 1.0 and dx == 0 and dy == 0:
        return img
    a = np.asarray(img)
    M = np.float32([[s, 0, (1 - s) * cx + dx], [0, s, (1 - s) * cy + dy]])
    return Image.fromarray(cv2.warpAffine(a, M, (W, HH), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT))


def shake(T, hits, amp=26, dur=0.25):
    dx = dy = 0.0
    for t in hits:
        if t <= T < t + dur:
            k = 1 - (T - t) / dur
            dx += math.sin(T * 91) * amp * k
            dy += math.cos(T * 77) * amp * k
    return dx, dy


_VIG = None


def finish(img, T, vig=0.55, grain=6.0, warm=0.0):
    global _VIG
    if _VIG is None:
        yy, xx = np.mgrid[0:HH, 0:W].astype(np.float32)
        r = np.sqrt(((xx - W / 2) / (W * 0.7)) ** 2 + ((yy - HH / 2) / (HH * 0.62)) ** 2)
        _VIG = np.clip(1 - np.clip(r - 0.55, 0, 1) ** 1.6, 0, 1)[..., None]
    a = np.asarray(img.convert("RGB")).astype(np.float32) / 255
    a = a * (1 - vig + vig * _VIG)
    if warm:
        a[..., 0] *= 1 + warm
        a[..., 2] *= 1 - warm
    rng = np.random.default_rng(int(T * 30))
    a += rng.normal(0, grain / 255, (HH // 2, W // 2, 1)).repeat(2, 0).repeat(2, 1).astype(np.float32)
    return np.clip(a, 0, 1)


def impact(img, x, y, T, t0, dur=0.16, size=260):
    if not (t0 <= T < t0 + dur):
        return
    k = (T - t0) / dur
    r = size * (0.6 + 0.6 * k)
    st = Image.new("RGBA", (int(r * 2.4), int(r * 2.4)), (0, 0, 0, 0))
    d = ImageDraw.Draw(st)
    c = r * 1.2
    pts = []
    for i in range(16):
        a = i * math.pi / 8
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((c + math.cos(a) * rr, c + math.sin(a) * rr))
    d.polygon(pts, fill=(255, 230, 90, int(255 * (1 - k))))
    d.polygon([(c + (px - c) * 0.55, c + (py - c) * 0.55) for px, py in pts], fill=(255, 255, 255, int(255 * (1 - k))))
    img.alpha_composite(st, (int(x - c), int(y - c)))


def confetti(img, T, t0, n=160, seed=3):
    if T < t0:
        return
    rng = np.random.default_rng(seed)
    d = ImageDraw.Draw(img)
    cols = [(255, 210, 40), (230, 40, 50), (255, 255, 255), (40, 160, 230), (60, 200, 90)]
    for i in range(n):
        x0 = rng.uniform(0, W)
        v = rng.uniform(250, 520)
        ph = rng.uniform(0, 6.28)
        dt = T - t0 - rng.uniform(0, 1.2)
        if dt < 0:
            continue
        y = -40 + v * dt
        if y > HH:
            continue
        x = x0 + math.sin(dt * 3 + ph) * 40
        a = dt * 6 + ph
        w, h = 18 * abs(math.cos(a)) + 3, 10
        col = cols[i % len(cols)]
        d.polygon([(x - w, y - h), (x + w, y - h * 0.6), (x + w * 0.8, y + h), (x - w * 0.9, y + h * 0.6)], fill=col)


# ------------------------------------------------------------------ Hintergründe
_BG = {}


def cache(key, fn):
    if key not in _BG:
        _BG[key] = fn()
    return _BG[key]


FLOOR_Y = 1170
FEET = 1530


def arena_bg():
    def mk():
        im = Image.new("RGBA", (W, HH), (10, 10, 16, 255))
        d = ImageDraw.Draw(im)
        for y in range(0, FLOOR_Y):
            c = int(lerp(6, 26, y / FLOOR_Y))
            d.line([(0, y), (W, y)], fill=(c, c, c + 8))
        rng = np.random.default_rng(9)
        # Publikum
        for row in range(9):
            y = 470 + row * 62
            for i in range(30):
                x = i * 40 + rng.uniform(-8, 8) + (row % 2) * 20
                c = int(28 + row * 6)
                sh = [(c + 24, c, c), (c, c, c + 24), (c, c + 16, c), (c + 8, c + 8, c + 8)][int(rng.integers(0, 4))]
                d.ellipse([x - 13, y - 30, x + 13, y - 4], fill=(c + 18, c + 10, c + 4))
                d.rounded_rectangle([x - 19, y - 6, x + 19, y + 50], radius=10, fill=sh)
        # Käfig (Pfosten, Netz, obere Polsterung)
        mesh = Image.new("RGBA", (W, HH), (0, 0, 0, 0))
        dm = ImageDraw.Draw(mesh)
        for x in range(-600, W + 600, 34):
            dm.line([(x, 700), (x + 470, FLOOR_Y)], fill=(150, 156, 170, 70), width=3)
            dm.line([(x + 470, 700), (x, FLOOR_Y)], fill=(150, 156, 170, 70), width=3)
        im.alpha_composite(mesh)
        d = ImageDraw.Draw(im)
        d.rectangle([0, 676, W, 712], fill=(20, 20, 26))
        d.rectangle([0, 680, W, 700], fill=(36, 36, 44))
        for x in (40, 400, 680, 1040):
            d.rectangle([x - 14, 680, x + 14, FLOOR_Y], fill=(26, 26, 32))
            d.rectangle([x - 8, 680, x - 2, FLOOR_Y], fill=(60, 62, 72))
        d.rectangle([0, FLOOR_Y - 26, W, FLOOR_Y], fill=(22, 22, 28))
        # Boden (Matte)
        for y in range(FLOOR_Y, HH):
            u = (y - FLOOR_Y) / (HH - FLOOR_Y)
            c = int(lerp(168, 214, u))
            d.line([(0, y), (W, y)], fill=(c, c + 2, c + 8))
        d.ellipse([540 - 360, 1450 - 120, 540 + 360, 1450 + 120], fill=(176, 26, 34), outline=(255, 255, 255), width=8)
        lg = Image.new("RGBA", (700, 300), (0, 0, 0, 0))
        f = fnt(200)
        dl = ImageDraw.Draw(lg)
        dl.text((350 - dl.textlength("MMA", font=f) / 2, 0), "MMA", font=f, fill=(255, 255, 255, 235))
        lg = lg.resize((700, 160))
        im.alpha_composite(lg, (540 - 350, 1450 - 92))
        f2 = fnt(46)
        for x, s in ((150, "FIGHT NIGHT"), (930, "PARODIE")):
            d.text((x - d.textlength(s, font=f2) / 2, 1230), s, font=f2, fill=(140, 144, 156))
        # Fleckige Textur
        a = np.asarray(im).astype(np.float32)
        a[FLOOR_Y:, :, :3] *= rng.uniform(0.95, 1.02, (HH - FLOOR_Y, W, 1))
        return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    return cache("arena", mk)


_PH = np.random.default_rng(5).uniform(0, 1, (90, 3))


def arena(T, spots=(360, 720), tint=None):
    img = arena_bg().copy()
    d = ImageDraw.Draw(img)
    for i, (px, py, ph) in enumerate(_PH):
        on = 0.5 + 0.5 * math.sin(T * (2 + ph * 4) + ph * 20)
        if on > 0.55:
            x, y = px * W, 440 + py * 520
            r = 3 + 3 * on
            d.ellipse([x - r, y - r, x + r, y + r], fill=(235, 240, 255, 255))
    lights(img, spots)
    return img


def lights(img, xs, top=-60, bottom=FEET + 40, col=(255, 240, 210), a=70):
    key = ("cone", tuple(xs), top, bottom, col, a)

    def mk():
        L = Image.new("RGBA", (W, HH), (0, 0, 0, 0))
        dl = ImageDraw.Draw(L)
        for x in xs:
            dl.polygon([(x - 70, top), (x + 70, top), (x + 260, bottom), (x - 260, bottom)], fill=col + (a,))
            dl.ellipse([x - 300, bottom - 70, x + 300, bottom + 50], fill=col + (int(a * 1.3),))
        return L.filter(ImageFilter.GaussianBlur(40))
    L = cache(key, mk)
    base = np.asarray(img).astype(np.float32)
    la = np.asarray(L).astype(np.float32)
    base[..., :3] = np.clip(base[..., :3] + la[..., :3] * (la[..., 3:4] / 255) * 0.9, 0, 255)
    img.paste(Image.fromarray(base.astype(np.uint8)))


# ------------------------------------------------------------------ Knast-Roulette
CELL_NAMES = [("NGANNOU", H.NGANNOU, "27"), ("KHABIB", H.KHABIB, "28"), ("JON JONES", H.JONES, "29"),
              ("CONOR", H.CONOR, "30"), ("TOPURIA", H.TOPURIA, "31")]
TARGET = 4 + 5 * 6
T_STOP = IT.T_NAME - 0.25


def cell_imgs():
    return cache("cells", lambda: [CL.cell_img(s, n, num, FONT(), seed=i) for i, (n, s, num) in enumerate(CELL_NAMES)])


def bars(b):
    q = round(b * 10) / 10
    return cache(("bars", q), lambda: CL.bars_img(q))


def roulette_pos(T):
    u = clamp(T / T_STOP, 0, 1)
    return TARGET * (1 - (1 - u) ** 3), TARGET * 3 * (1 - u) ** 2 / T_STOP


def needle_img():
    def mk():
        im = Image.new("RGBA", (200, 260), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        px, py = 100, 60
        d.polygon([(px - 30, py), (px + 30, py), (px + 6, py + 112), (px, py + 128), (px - 6, py + 112)],
                  fill=(20, 16, 14), outline=None)
        d.polygon([(px - 24, py), (px + 24, py), (px + 4, py + 106), (px, py + 118), (px - 4, py + 106)],
                  fill=(225, 30, 36))
        d.polygon([(px - 24, py), (px - 4, py), (px - 2, py + 106), (px - 4, py + 106)], fill=(255, 110, 100))
        d.ellipse([px - 42, py - 42, px + 42, py + 42], fill=(20, 16, 14))
        d.ellipse([px - 36, py - 36, px + 36, py + 36], fill=(236, 186, 64))
        d.ellipse([px - 26, py - 30, px + 18, py + 10], fill=(255, 230, 150))
        d.ellipse([px - 12, py - 12, px + 12, py + 12], fill=(150, 100, 30))
        return im
    return cache("needle", mk)


def needle(img, T):
    pos, vel = roulette_pos(T)
    frac = (pos + 0.5) % 1
    amp = min(1.0, vel / 1.5)
    ang = -26 * math.exp(-frac * 5) * amp
    if T >= T_STOP:
        k = T - T_STOP
        ang = -10 * math.exp(-k * 6) * math.cos(k * 30)
    n = needle_img().rotate(ang, resample=Image.BICUBIC, center=(100, 60))
    glow = Image.new("RGBA", (W, HH), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([540 - 110, 190, 540 + 110, 360], fill=(255, 60, 40, 60))
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(30)))
    img.alpha_composite(n, (540 - 100, 262 - 60))


def title(img):
    d = ImageDraw.Draw(img)
    for txt, y, col, sz in (("UFC", 22, (255, 255, 255), 86), ("KNAST-ROULETTE", 98, (235, 40, 40), 90)):
        f = fnt(sz)
        w = d.textlength(txt, font=f)
        d.text((540 - w / 2, y), txt, font=f, fill=col, stroke_width=8, stroke_fill=(10, 10, 14))


def sc_knast(T):
    pos, vel = roulette_pos(T)
    bend = ease_out(seg(T, IT.T_NAME, IT.T_NAME + 0.35), 2) * 0.9
    img = cache("wall", CL.wall_bg).convert("RGBA")
    ims = cell_imgs()
    off = pos * CL.CW
    for i in range(int(pos) - 2, int(pos) + 3):
        x = int(540 - CL.CW / 2 + i * CL.CW - off)
        if -CL.CW < x < W:
            layers = [ims[i % 5], bars(bend if i == TARGET else 0)]
            for L in layers:
                if x >= 0:
                    img.alpha_composite(L.crop((0, 0, min(CL.CW, W - x), HH)), (x, 0))
                else:
                    img.alpha_composite(L.crop((-x, 0, CL.CW, HH)), (0, 0))
    blur = int(min(140, vel * CL.CW / 30 * 0.7))
    if blur > 2:
        a = cv2.blur(np.asarray(img), (blur, 1))
        img = Image.fromarray(a)
    # Alarmlicht
    if T < IT.T_NAME:
        p = 0.5 + 0.5 * math.sin(T * 9)
        red = Image.new("RGBA", (W, HH), (255, 20, 20, int(40 * p)))
        img.alpha_composite(red)
    title(img)
    needle(img, T)
    # Schild fällt / Stempel
    if T >= IT.T_NAME + 0.25:
        k = ease_out(seg(T, IT.T_NAME + 0.25, IT.T_NAME + 0.4), 2)
        s = Image.new("RGBA", (760, 200), (0, 0, 0, 0))
        ds = ImageDraw.Draw(s)
        f = fnt(130)
        ds.rounded_rectangle([8, 8, 752, 192], radius=14, outline=(225, 30, 30), width=12)
        w = ds.textlength("AUSGEBROCHEN", font=f)
        ds.text((380 - w / 2, 12), "AUSGEBROCHEN", font=f, fill=(225, 30, 30))
        sc = lerp(1.6, 1.0, k)
        s = s.resize((int(760 * sc), int(200 * sc))).rotate(12, expand=True, resample=Image.BICUBIC)
        IT.paste_c(img, s, 540, 1180, k)
    z = 1.0 + 0.10 * ease_io(seg(T, IT.T_NAME, T_MUG))
    dx, dy = shake(T, [IT.T_NAME], amp=30, dur=0.3)
    img = camera(img, z, 540, 1000, dx, dy)
    return finish(img, T, vig=0.5)


def sc_mug(T):
    k = ease_out(seg(T, T_MUG, T_MUG + 0.6), 2)
    glow = 0.85 * ease_out(seg(T, T_MUG + 0.2, T_MUG + 0.7), 2)
    img = cache(("mug", round(glow, 1)), lambda: CL.mugshot(H.TOPURIA, FONT(), glow=round(glow, 1)))
    img = img.copy()
    d = ImageDraw.Draw(img)
    for txt, y, col in (("ILIA", 1420, (255, 255, 255)), ("TOPURIA", 1550, (235, 40, 40))):
        f = fnt(150)
        w = d.textlength(txt, font=f)
        d.text((540 - w / 2, y), txt, font=f, fill=col, stroke_width=10, stroke_fill=(10, 10, 14))
    z = lerp(1.12, 1.0, k) + 0.03 * seg(T, T_MUG, IT.T_TEASE)
    dx, dy = shake(T, [T_MUG], amp=24, dur=0.25)
    img = camera(img, z, 540, 700, dx, dy)
    return finish(img, T, vig=0.6)


# ------------------------------------------------------------------ Arena-Szenen
def bob(T, ph=0.0, a=8):
    return math.sin(T * 6.5 + ph) * a


def sc_tease(T):
    img = arena(T, spots=(540,))
    ex = "angry" if T >= IT.T_NIE else "smirk"
    put(img, "topu", 540, FEET, 820, ex, GUARD, dy=bob(T))
    z = lerp(1.0, 1.12, ease_io(seg(T, IT.T_TEASE, IT.T_HALLE)))
    return finish(camera(img, z, 540, 1100), T)


def fighters(img, T, a, b, pa, pb, ea="angry", eb="neutral", ra=0.0, rb=0.0, xa=330, xb=750, h=780, dya=0, dyb=0):
    put(img, a, xa, FEET, h, ea, pa, rot=ra, dy=(bob(T) if not ra else 0) + dya)
    put(img, b, xb, FEET, h, eb, pb, rot=rb, dy=(bob(T, 1.7) if not rb else 0) + dyb)


def exchange(T, t0, period=0.9, seed=0):
    """Wechselnde Schläge: liefert (arms_a, arms_b, hit_time_or_None)."""
    ph = ((T - t0) / period + seed * 0.37) % 1
    n = int((T - t0) / period + seed * 0.37)
    who = (n + seed) % 3
    if 0.35 < ph < 0.55:
        if who == 0:
            return PUNCH_R, GUARD, "a"
        if who == 1:
            return GUARD, PUNCH_L, "b"
    return GUARD, GUARD, None


def sc_debut(T):
    img = arena(T)
    t_ko = 31.4
    if T < t_ko:
        pa, pb, who = exchange(T, IT.T_DEBUT, 0.8)
        fighters(img, T, "topu", "debut", pa, pb, "angry", "shout" if who == "a" else "neutral")
        if who == "a":
            impact(img, 650, 900, T, T - ((T - IT.T_DEBUT) % 0.8) + 0.0, dur=0.12)
    else:
        rk = ease_out(seg(T, t_ko, t_ko + 0.4), 2)
        put(img, "debut", 760, FEET, 780, "ko", {}, rot=90 * rk)
        put(img, "topu", lerp(360, 220, ease_io(seg(T, t_ko, t_ko + 0.4))), FEET, 780, "happy",
            VICTORY if T > t_ko + 0.5 else PUNCH_R, dy=bob(T))
        impact(img, 680, 900, T, t_ko, 0.18, 300)
        confetti(img, T, IT.T_WINS)
    dx, dy = shake(T, [t_ko])
    return finish(camera(img, lerp(1.0, 1.08, seg(T, IT.T_DEBUT, IT.T_VOLK)), 540, 1150, dx, dy), T)


def sc_volk(T):
    img = arena(T)
    t_hit = IT.T_VRECHTE + 0.2
    if T < IT.T_VRECHTE:
        pa, pb, who = exchange(T, IT.T_VOLK, 1.0, 1)
        fighters(img, T, "topu", "volk", pa, pb, "angry", "angry")
        z = lerp(1.0, 1.1, seg(T, IT.T_VOLK, IT.T_VR2))
    elif T < IT.T_WM:
        rk = ease_out(seg(T, t_hit, t_hit + 0.45), 2)
        put(img, "volk", 770, FEET, 780, "ko" if T > t_hit else "shock", GUARD if T < t_hit else {}, rot=90 * rk)
        put(img, "topu", lerp(360, 220, ease_io(seg(T, t_hit, t_hit + 0.4))), FEET, 780, "shout",
            PUNCH_R if T < t_hit + 0.6 else GUARD)
        impact(img, 700, 860, T, t_hit, 0.2, 320)
        z = 1.12 + 0.05 * seg(T, t_hit, IT.T_WM)
    else:
        put(img, "volk", 800, FEET, 780, "ko", {}, rot=90)
        put(img, "topu", 230, FEET, 820, "happy", VICTORY, dy=bob(T, 0, 5))
        belt = IT._belt_img(330)
        IT.paste_c(img, belt, 230, 1330 + 6 * math.sin(T * 4))
        confetti(img, T, IT.T_WM)
        z = 1.0
    dx, dy = shake(T, [t_hit], 34, 0.3)
    return finish(camera(img, z, 540, 1150, dx, dy), T)


def sc_like(T):
    img = arena(T, spots=(540,))
    put(img, "topu", 540, FEET, 820, "happy", VICTORY, dy=bob(T, 0, 5))
    IT.paste_c(img, IT._belt_img(380), 540, 700 + 10 * math.sin(T * 4))
    return finish(camera(img, lerp(1.0, 1.06, seg(T, IT.T_LIKE, IT.T_DRAN)), 540, 1100), T)


def sc_du(T):
    img = arena(T)
    eb = "smirk" if T >= IT.T_LEG else "neutral"
    fighters(img, T, "topu", "hollo", GUARD, GUARD, "angry", eb)
    z = lerp(1.0, 1.1, ease_io(seg(T, IT.T_DRAN, IT.T_ABU)))
    return finish(camera(img, z, 540, 1150), T)


def sc_abu(T):
    img = arena(T)
    ea = "shout" if T >= IT.T_SAGT + 0.9 else "smirk"
    fighters(img, T, "topu", "hollo", GUARD, GUARD, ea, "angry", xa=350, xb=730, h=800)
    z = lerp(1.05, 1.15, ease_io(seg(T, IT.T_ABU, IT.T_R1)))
    return finish(camera(img, z, 540, 1150), T)


def sc_fight(T):
    img = arena(T)
    t_r = IT.T_RECHTE + 0.15
    t_h = IT.T_HAKEN + 0.2
    hits = []
    if T < IT.T_R3:
        pa, pb, who = exchange(T, IT.T_R1, 0.85, 2)
        if IT.T_TRIFF <= T < IT.T_TRIFF + 0.5:
            pa, pb, who = GUARD, PUNCH_L, "b"
        fighters(img, T, "topu", "hollo", pa, pb, "angry", "shout" if who == "b" else "angry",
                 dya=0, xa=330 - (25 if who == "b" else 0))
        z = 1.05
    elif T < IT.T_FALL:
        if T < t_r - 0.15:
            pa, eb = GUARD, "angry"
        elif T < IT.T_HAKEN:
            pa, eb = PUNCH_R, "shock"
        else:
            pa, eb = HOOK_R, "ko"
        fighters(img, T, "topu", "hollo", pa, GUARD if T < t_h else {}, "shout", eb, xb=750 + 20 * (T > t_r))
        impact(img, 690, 880, T, t_r, 0.16, 280)
        impact(img, 700, 840, T, t_h, 0.2, 340)
        hits = [t_r, t_h]
        z = 1.1 + 0.06 * seg(T, IT.T_R3, IT.T_FALL)
    else:
        rk = ease_out(seg(T, IT.T_FALL, IT.T_FALL + 0.45), 2)
        put(img, "hollo", 780, FEET, 780, "ko", {}, rot=90 * rk)
        if T >= IT.T_ERST - 0.3:
            put(img, "ref", 700, FEET - 60, 680, "shock", WAVE if int(T * 4) % 2 else VICTORY, shadow=True)
        put(img, "topu", lerp(330, 220, ease_io(seg(T, IT.T_FALL, IT.T_FALL + 0.4))), FEET, 780,
            "angry" if T < IT.T_ERST else "happy",
            GUARD if T < IT.T_ERST else VICTORY, dy=bob(T, 0, 5))
        hits = [IT.T_FALL + 0.4]
        z = 1.0
    dx, dy = shake(T, hits, 34, 0.28)
    return finish(camera(img, z, 540, 1150, dx, dy), T)


def sc_oliv(T):
    img = arena(T)
    t_hit = IT.T_OKO + 0.15
    if T < IT.T_OLIV:
        put(img, "topu", 540, FEET, 820, "angry", GUARD if T < IT.T_KLASSE else VICTORY, dy=bob(T))
        z = lerp(1.0, 1.08, seg(T, IT.T_OLI, IT.T_OLIV))
    elif T < IT.T_ZWEI:
        if T < IT.T_OKO:
            pa, pb, who = exchange(T, IT.T_OLIV, 0.8, 1)
            fighters(img, T, "topu", "oliv", pa, pb, "angry", "angry")
        else:
            rk = ease_out(seg(T, t_hit, t_hit + 0.4), 2)
            put(img, "oliv", 770, FEET, 780, "ko" if T > t_hit else "shock", GUARD if T < t_hit else {}, rot=90 * rk)
            put(img, "topu", lerp(360, 220, ease_io(seg(T, t_hit, t_hit + 0.4))), FEET, 780, "shout", PUNCH_R)
            impact(img, 700, 860, T, t_hit, 0.2, 320)
        z = 1.08
    else:
        put(img, "oliv", 820, FEET, 780, "ko", {}, rot=90)
        put(img, "topu", 250, FEET, 760, "happy", VICTORY, dy=bob(T, 0, 5))
        confetti(img, T, IT.T_ZWEI)
        z = 1.0
    dx, dy = shake(T, [t_hit], 34, 0.3)
    return finish(camera(img, z, 540, 1150, dx, dy), T)


def sc_unbeaten(T):
    img = arena(T, spots=(540,))
    put(img, "topu", 540, FEET, 860, "happy", VICTORY, dy=bob(T, 0, 5))
    IT.paste_c(img, IT._belt_img(300), 210, 1250 + 8 * math.sin(T * 3))
    IT.paste_c(img, IT._belt_img(300), 870, 1250 + 8 * math.sin(T * 3 + 1))
    confetti(img, T, IT.T_UNG - 0.2, n=220)
    return finish(camera(img, lerp(1.0, 1.1, seg(T, IT.T_UNG, IT.T_END)), 540, 1100), T)


def sc_end(T):
    img = arena(T, spots=(540,))
    put(img, "topu", 540, FEET, 860, "smirk", GUARD, dy=bob(T, 0, 6))
    return finish(camera(img, lerp(1.0, 1.06, seg(T, IT.T_END, IT.TOTAL)), 540, 1100), T)


# ------------------------------------------------------------------ Halle / Ringen / Strand
def halle_bg():
    def mk():
        im = Image.new("RGBA", (1500, HH), (0, 0, 0, 255))
        d = ImageDraw.Draw(im)
        for y in range(0, 900):
            c = y / 900
            d.line([(0, y), (1500, y)], fill=(int(lerp(90, 170, c)), int(lerp(140, 200, c)), int(lerp(220, 240, c))))
        st = IT._street_tex().crop((0, 300, 3000, 2300)).resize((1500, 1000), Image.LANCZOS)
        im.alpha_composite(st, (0, 380))
        d.rectangle([0, 1370, 1500, HH], fill=(124, 122, 120))
        for y in range(1370, HH, 70):
            off = ((y - 1370) // 70 % 2) * 60
            for x in range(-120 + off, 1500, 120):
                d.rectangle([x, y, x + 118, y + 68], outline=(100, 98, 96), width=3)
        d.rectangle([0, 1360, 1500, 1386], fill=(160, 158, 156))
        sign = IT._ortsschild().resize((260, 618))
        im.alpha_composite(sign, (90, FEET - 618 + 20))
        return im
    return cache("halle", mk)


def sc_halle(T):
    k = ease_io(seg(T, IT.T_HALLE, IT.T_MATTE))
    bg = halle_bg()
    x0 = int(lerp(0, 420, k))
    img = bg.crop((x0, 0, x0 + W, HH)).copy()
    xs = 700 - x0 * 0.0
    put(img, "dad", 620, FEET, 640, "happy", {}, dy=0)
    put(img, "mom", 880, FEET, 600, "happy", {})
    put(img, "baby", 745, FEET, 290, "happy", {})
    z = lerp(1.0, 1.08, k)
    return finish(camera(img, z, 700, 1200), T, vig=0.45, warm=0.03)


def gym_bg():
    def mk():
        im = Image.new("RGBA", (W, HH), (0, 0, 0, 255))
        wall = IT._gymwall().crop((1500, 0, 4100, 2400)).resize((W, 1000), Image.LANCZOS)
        im.alpha_composite(wall, (0, 300))
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, W, 300], fill=(90, 82, 74))
        d.rectangle([0, 1250, W, HH], fill=(230, 190, 40))
        d.ellipse([540 - 470, 1290, 540 + 470, 1760], fill=(200, 40, 40), outline=(255, 255, 255), width=12)
        d.ellipse([540 - 330, 1370, 540 + 330, 1680], fill=(230, 190, 40), outline=(255, 255, 255), width=8)
        return im
    return cache("gym", mk)


def sc_matte(T):
    img = gym_bg().copy()
    ph = math.sin((T - IT.T_MATTE) * 5)
    put(img, "kid", 400 + 20 * ph, FEET + 60, 700, "shout", GRAB)
    put(img, "kid2", 690 + 20 * ph, FEET + 60, 700, "shock", GRAB)
    z = lerp(1.0, 1.1, ease_io(seg(T, IT.T_MATTE, IT.T_SPAIN)))
    dx, dy = shake(T, [IT.T_MATTE + 1.2, IT.T_MATTE + 2.0], 14, 0.2)
    return finish(camera(img, z, 540, 1300, dx, dy), T, vig=0.45)


def beach_bg():
    def mk():
        im = Image.new("RGBA", (W, HH), (0, 0, 0, 255))
        d = ImageDraw.Draw(im)
        for y in range(0, 1100):
            c = y / 1100
            d.line([(0, y), (W, y)], fill=(int(lerp(60, 255, c)), int(lerp(70, 150, c)), int(lerp(160, 90, c))))
        g = Image.new("RGBA", (W, HH), (0, 0, 0, 0))
        ImageDraw.Draw(g).ellipse([300, 860, 560, 1120], fill=(255, 220, 140, 255))
        im.alpha_composite(g.filter(ImageFilter.GaussianBlur(6)))
        d.rectangle([0, 1040, W, 1250], fill=(40, 90, 140))
        for y in range(1050, 1250, 22):
            d.line([(0, y), (W, y)], fill=(70, 120, 165), width=3)
        d.line([(0, 1052), (W, 1052)], fill=(255, 200, 140), width=6)
        d.rectangle([0, 1250, W, HH], fill=(226, 196, 150))
        rng = np.random.default_rng(3)
        a = np.asarray(im).astype(np.float32)
        a[1250:, :, :3] *= rng.uniform(0.93, 1.03, (HH - 1250, W, 1))
        im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
        palm = IT._palm()
        im.alpha_composite(palm.resize((420, 1050)), (-120, 300))
        im.alpha_composite(palm.resize((360, 900)).transpose(Image.FLIP_LEFT_RIGHT), (820, 420))
        im.alpha_composite(IT._alisign().resize((300, 260)), (40, 1080))
        return im
    return cache("beach", mk)


def sc_spain(T):
    img = beach_bg().copy()
    ph = ((T - IT.T_SPAIN) * 2.6) % 1
    arms = PUNCH_R if ph < 0.4 else GUARD
    put(img, "teen", 380, FEET + 40, 720, "angry", arms, dy=bob(T, 0, 6))
    put(img, "bro", 760, FEET + 40, 760, "happy", PADS, dy=bob(T, 2, 6))
    if ph < 0.4:
        impact(img, 600, 980, T, T - ph / 2.6, 0.1, 140)
    z = lerp(1.0, 1.08, ease_io(seg(T, IT.T_SPAIN, IT.T_DEBUT)))
    return finish(camera(img, z, 540, 1250), T, vig=0.45, warm=0.05)


# ------------------------------------------------------------------ Zusammenbau
SHOTS = [(0.0, "knast"), (T_MUG, "mug"), (IT.T_TEASE, "tease"), (IT.T_HALLE, "halle"), (IT.T_MATTE, "matte"),
         (IT.T_SPAIN, "spain"), (IT.T_DEBUT, "debut"), (IT.T_VOLK, "volk"), (IT.T_LIKE, "like"),
         (IT.T_DRAN, "du"), (IT.T_ABU, "abu"), (IT.T_R1, "fight"), (IT.T_OLI, "oliv"), (IT.T_UNG, "unbeaten"),
         (IT.T_END, "end")]
SCENES = {"knast": sc_knast, "mug": sc_mug, "tease": sc_tease, "halle": sc_halle, "matte": sc_matte,
          "spain": sc_spain, "debut": sc_debut, "volk": sc_volk, "like": sc_like, "du": sc_du, "abu": sc_abu,
          "fight": sc_fight, "oliv": sc_oliv, "unbeaten": sc_unbeaten, "end": sc_end}

_orig_overlays = IT.overlays
_orig_stamp = IT.stamp


def _stamp(img, T, t0, t1, word, cx=540, cy=760, **kw):
    if 700 <= cy <= 1000:
        cy = 1290
    return _orig_stamp(img, T, t0, t1, word, cx=cx, cy=cy, **kw)


def overlays(img, T):
    name = IT.shot_at(T)[1]
    if name == "knast":
        _orig_stamp(img, T, IT.T_AUS, IT.T_GEG - 0.05, "AUSGEBROCHEN", cy=1290, fill=(255, 255, 255), bg=IT.RED,
                    w=860, size=130, rot=-4)
        _orig_stamp(img, T, IT.T_GEG, IT.T_DU - 0.05, "SEIN NÄCHSTER GEGNER:", cy=1290, fill=IT.YEL,
                    bg=(30, 30, 36), w=920, size=96, rot=3)
        _orig_stamp(img, T, IT.T_DU, IT.T_BRU + 0.2, "DU", cy=1290, fill=(255, 255, 255), bg=IT.RED, w=420,
                    size=220, rot=-5)
        _orig_stamp(img, T, IT.T_COOK, IT.T_NAME - 0.05, "ULTRA COOKED", cy=1290, fill=IT.YEL, bg=IT.RED, w=820,
                    size=120, rot=-4)
        return
    if name == "du":
        _orig_stamp(img, T, IT.T_DRAN, IT.T_HOLLO - 0.05, "JETZT BIST DU DRAN", cy=600, fill=IT.YEL,
                    bg=(30, 30, 36), w=900, size=100, rot=-3)
        if T >= IT.T_HOLLO:
            IT.name_plate(img, T, "MAX HOLLOWAY", "DU BIST", IT.T_HOLLO)
        _orig_stamp(img, T, IT.T_LEG, 52.65, "LEGENDE", cy=1290, fill=IT.YEL, bg=(30, 30, 36), w=560, size=130, rot=4)
        if 52.7 <= T < IT.T_NIEKO:
            IT.counter(img, T, 52.8, 53.6, 0, 30, 540, 1250, size=170, fmt="{:.0f}+", col=IT.YEL, label="KÄMPFE")
        _orig_stamp(img, T, IT.T_NIEKO, IT.T_ABU, "NIE K.O.", cy=1290, fill=(255, 255, 255), bg=IT.RED, w=560,
                    size=150, rot=-4)
        return
    if name == "mug":
        _orig_stamp(img, T, T_MUG + 0.3, IT.T_TEASE, "EL MATADOR", cy=250, fill=IT.YEL, bg=(30, 30, 36), w=700,
                    size=120, rot=-3)
        return
    IT.stamp = _stamp
    try:
        _orig_overlays(img, T)
    finally:
        IT.stamp = _orig_stamp


def caption_y(T):
    return 1790 if IT.shot_at(T)[1] == "mug" else 1590


IT.SHOTS = SHOTS
IT.SCENES = SCENES
IT.overlays = overlays
IT.caption_y = caption_y

if __name__ == "__main__":
    IT.main()
