"""Komponiert alle Frames für „Boxer Roulette – Floyd Mayweather“ (2,5D-Look).

  python compose.py <work> <outframes> [--range a b] [--frames t1,t2,...] [--jobs N]

Baut auf den Bausteinen der Joshua- (C), McGregor- (M) und Khabib-Videos (K) auf.
Neu: flackernde Handylichter im Publikum, Call-to-Action-Einblendungen (Like, Speichern,
Teilen), Olympia-Bronze, Kampfplakate und Verträge für 2026.
"""
import importlib.util
import json
import math
import os
import random
import sys
from multiprocessing import Pool

from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")


def _load(name, path, extra_path=None):
    if extra_path:
        sys.path.insert(0, extra_path)
    sp = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


K = _load("khcompose", os.path.join(ROOT, "khabib", "compose.py"))
M, C, P = K.M, K.C, K.P
import fighters as F  # noqa: E402  (aus conor_mcgregor, über K geladen)

W, H, FPS = C.W, C.H, C.FPS
RED, YEL, WHITE, GOLD = C.RED, C.YEL, C.WHITE, C.GOLD
TOTAL = 109.3
Frame, plate, flash, glow_spot = C.Frame, C.plate, C.flash, C.glow_spot
seg, ease, ease_out, lerp, clamp = C.seg, C.ease, C.ease_out, C.lerp, C.clamp
font, text_w, draw_spaced = C.font, C.text_w, C.draw_spaced
stamp, name_plate, round_chip, fact_box = C.stamp, C.name_plate, C.round_chip, C.fact_box
blink, guard, slide_in, shake_at, fall_angle = C.blink, C.guard, C.slide_in, C.shake_at, C.fall_angle
camera_flashes, confetti, fight = C.camera_flashes, C.confetti, C.fight
C.REF = P.referee()
GROUPS = None

# ------------------------------------------------------------------ Figuren
FM_BASE = dict(skin=(112, 72, 46), hair="buzz", hair_col=(16, 12, 10), beard=None, height=1.73, build=0.95,
               mouth="grin", brows="angry", name="floyd")
FM = {
    "pro": P.spec(**dict(FM_BASE, top="bare", bottom="trunks", bottom_col=(20, 20, 24), band_col=P.GOLD,
                         gloves=(20, 20, 24), glove_cuff=P.GOLD, boots=(20, 20, 24), shoes=(20, 20, 24))),
    "amateur": P.spec(**dict(FM_BASE, top="vest", top_col=(30, 60, 170), top_col2=(240, 240, 240), bottom="trunks",
                             bottom_col=(30, 60, 170), band_col=(220, 30, 40), headguard=(220, 30, 40),
                             gloves=(220, 30, 40), boots=(240, 240, 240), shoes=(240, 240, 240), mouth="flat")),
    "kid": P.spec(**dict(FM_BASE, height=1.3, build=0.8, top="tshirt", top_col=(230, 230, 235), sleeve="short",
                         bottom="pants", bottom_col=(40, 60, 110), shoes=(240, 240, 240), mouth="flat",
                         brows="normal", gloves=(200, 25, 25), name="kid")),
    "street": P.spec(**dict(FM_BASE, top="jacket", top_col=(25, 25, 28), sleeve="long", bottom="pants",
                            bottom_col=(25, 25, 28), shoes=(240, 240, 240))),
    "prison": P.spec(**dict(FM_BASE, top="tracksuit", top_col=(230, 110, 30), top_col2=(240, 150, 60),
                            bottom="pants", bottom_col=(230, 110, 30), shoes=(240, 240, 240), mouth="flat",
                            brows="sad")),
}
FM_RED = P.spec(**dict(FM_BASE, top="tracksuit", top_col=(120, 122, 128), top_col2=(150, 152, 158), bottom="pants",
                       bottom_col=(105, 107, 112), shoes=(30, 30, 32), eyes="red"))
FATHER = P.spec(skin=(105, 66, 42), hair="buzz", hair_col=(20, 16, 12), beard="goatee", beard_col=(30, 24, 20),
                top="tank", top_col=(240, 240, 240), bottom="shorts", bottom_col=(30, 30, 34), band_col=(30, 30, 34),
                gloves=(200, 25, 25), shoes=(30, 30, 32), height=1.75, build=1.05, mouth="flat", brows="angry",
                name="father")
MOTHER = P.spec(skin=(118, 76, 50), hair="afro", hair_col=(25, 18, 14), top="shirt", top_col=(190, 90, 140),
                sleeve="short", bottom="pants", bottom_col=(50, 50, 70), shoes=(40, 40, 44), height=1.62, build=0.85,
                mouth="frown", brows="sad", name="mother")
UNCLE = P.spec(skin=(100, 62, 40), hair="buzz", hair_col=(120, 120, 120), beard="goatee", beard_col=(150, 150, 150),
               top="tracksuit", top_col=(170, 30, 35), top_col2=(240, 240, 240), bottom="pants",
               bottom_col=(170, 30, 35), shoes=(240, 240, 240), height=1.72, build=1.05, mouth="teeth", name="uncle")
OPP96 = P.spec(skin=P.SKIN["light"], hair="short", hair_col=(40, 30, 22), top="vest", top_col=(220, 30, 40),
               top_col2=(240, 240, 240), bottom="trunks", bottom_col=(220, 30, 40), headguard=(220, 30, 40),
               gloves=(220, 30, 40), boots=(30, 30, 34), height=1.70, mouth="flat", name="opp96")
DLH = P.spec(skin=(214, 160, 118), hair="short", hair_col=(22, 18, 15), bottom_col=(245, 245, 245),
             band_col=(30, 120, 60), gloves=(200, 25, 25), boots=(245, 245, 245), shoes=(245, 245, 245), height=1.79,
             build=1.0, mouth="flat", name="dlh")
PAC = P.spec(skin=(196, 146, 102), hair="short", hair_col=(18, 14, 12), bottom_col=(20, 20, 24), band_col=(220, 30, 40),
             gloves=(220, 30, 40), boots=(20, 20, 24), shoes=(20, 20, 24), height=1.66, build=0.92, mouth="flat",
             name="pac")
MC_BOX = F.MC["boxing"]
VICT = [P.spec(skin=P.SKIN[s], hair="short", hair_col=(30, 24, 18), bottom_col=c, band_col=(240, 240, 240), gloves=c,
               boots=c, height=1.75, build=1.0, mouth="flat", name=f"v{i}")
        for i, (s, c) in enumerate((("tan", (30, 70, 200)), ("light", (30, 130, 60)), ("brown", (200, 30, 30))))]

# ------------------------------------------------------------------ Roulette
_boxers = P.roulette_boxers()
_boxers[13] = ("JOSHUA", P.aj("pro"))
_order = [0, 3, 6, 1, 8, 2, 10, 4, 12, "FM", 5, 7, 9, 11, 13]
C.CELLS = [("MAYWEATHER", None) if o == "FM" else _boxers[o] for o in _order]
C.N = len(C.CELLS)
N = C.N
TARGET = _order.index("FM")
SPIN_END = 4.3
REVEAL = 5.9


def roulette_pos(T):
    return ease_out(seg(T, 0.0, SPIN_END), 3.2) * (N + TARGET)


def header(img, sub, chip=None):
    C.pill(img, W / 2, 178, "BOXER ROULETTE · MAYWEATHER", 21)
    if sub:
        C.pill(img, W / 2, 218, sub, 19, dot=True)
    if chip:
        C.pill(img, W / 2, 258, chip, 15, fill=(10, 10, 10), outline=(200, 110, 45))


def us_flag(img, cx, cy, w):
    h = w * 0.6
    d = ImageDraw.Draw(img)
    for sx in (-1, 1):
        d.line([(cx + sx * w * 0.35, cy - h / 2), (cx + sx * w * 0.2, cy - h / 2 - 60)], fill=(40, 40, 44), width=4)
    x0, y0 = cx - w / 2, cy - h / 2
    for k in range(7):
        d.rectangle([x0, y0 + k * h / 7, x0 + w, y0 + (k + 0.5) * h / 7 + h / 28], fill=(200, 30, 40))
        d.rectangle([x0, y0 + (k + 0.5) * h / 7, x0 + w, y0 + (k + 1) * h / 7], fill=(245, 245, 245))
    d.rectangle([x0, y0, x0 + w * 0.42, y0 + h * 0.54], fill=(30, 50, 130))
    for i in range(4):
        for j in range(3):
            sx, sy = x0 + 8 + i * w * 0.1, y0 + 8 + j * h * 0.16
            d.ellipse([sx - 2, sy - 2, sx + 2, sy + 2], fill=WHITE)
    d.rectangle([x0, y0, x0 + w, y0 + h], outline=P.OUT, width=4)


# ------------------------------------------------------------------ Details
def phone_lights(img, T, y0=260, y1=640, n=170, seed=3, burst=0.0):
    """Flackernde Handylichter (Taschenlampen) im Publikum."""
    r = random.Random(seed)
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    cnt = int(n * (1 + 1.5 * burst))
    for i in range(cnt):
        x, y = r.uniform(-10, W + 10), r.uniform(y0, y1)
        ph = r.uniform(0, 6.28)
        sp = r.uniform(1.0, 3.5)
        on = 0.5 + 0.5 * math.sin(T * sp + ph)
        if i >= n and r.random() > burst:
            continue
        s = r.uniform(1.6, 3.2) * (0.6 + 0.6 * (y - y0) / max(1, y1 - y0))
        c = (255, 250, 235) if r.random() < 0.8 else (190, 215, 255)
        a = int(255 * (0.35 + 0.65 * on))
        d.ellipse([x - s, y - s, x + s, y + s], fill=c + (a,))
    glow = lay.filter(ImageFilter.GaussianBlur(5))
    C.add_light(img, glow, (0, 0))
    img.alpha_composite(lay)


def sweat(img, x, y, scale, T):
    d = ImageDraw.Draw(img)
    for k in range(3):
        q = ((T * 1.3) + k / 3) % 1.0
        tx = x + (k - 1) * 9 * scale
        ty = y + q * 16 * scale
        s = 1.5 * scale
        d.ellipse([tx - s, ty - s * 1.4, tx + s, ty + s * 1.4], fill=(170, 215, 255), outline=(40, 70, 120))


def medal_icon(img, cx, cy, r, age, col=(205, 127, 50), label="BRONZE"):
    if age < 0:
        return
    k = ease_out(age / 0.18)
    rr = r * (1.4 - 0.4 * k)
    d = ImageDraw.Draw(img)
    d.polygon([(cx - rr * 0.6, cy - rr * 2.2), (cx - rr * 0.1, cy - rr * 0.8), (cx + rr * 0.1, cy - rr * 0.8),
               (cx + rr * 0.6, cy - rr * 2.2)], fill=(30, 60, 170), outline=P.OUT)
    d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=col, outline=P.OUT, width=6)
    d.ellipse([cx - rr * 0.65, cy - rr * 0.65, cx + rr * 0.65, cy + rr * 0.65], outline=(150, 85, 30), width=4)
    f = font("anton", int(rr * 0.6))
    tw = d.textlength("3", font=f)
    d.text((cx - tw / 2, cy - rr * 0.42), "3", font=f, fill=(120, 65, 20))
    f2 = font("anton", 46)
    tw = d.textlength(label, font=f2)
    d.rounded_rectangle([cx - tw / 2 - 20, cy + rr + 14, cx + tw / 2 + 20, cy + rr + 76], radius=10, fill=(14, 14, 14),
                        outline=col, width=4)
    d.text((cx - tw / 2, cy + rr + 16), label, font=f2, fill=col)


def poster(img, cx, cy, ang, a_name, b_name, age, stamp_s=None, stamp_age=-1, scale=1.0):
    if age < 0:
        return
    k = ease_out(age / 0.18)
    s = (1.5 - 0.5 * k) * scale
    pw, ph = 380, 500
    pg = Image.new("RGBA", (pw, ph), (18, 14, 10, 255))
    d = ImageDraw.Draw(pg)
    for y in range(ph):
        v = int(30 + 40 * y / ph)
        d.line([(0, y), (pw, y)], fill=(v, int(v * 0.6), 10))
    d.rectangle([0, 0, pw - 1, ph - 1], outline=GOLD, width=6)
    f = font("anton", 64)
    for i, (nm, col) in enumerate(((a_name, WHITE), ("VS", GOLD), (b_name, RED))):
        ff = f if nm != "VS" else font("anton", 80)
        while d.textlength(nm, font=ff) > pw - 40:
            ff = font("anton", ff.size - 4)
        tw = d.textlength(nm, font=ff)
        d.text(((pw - tw) / 2, 60 + i * 120), nm, font=ff, fill=col, stroke_width=3, stroke_fill=(0, 0, 0))
    f3 = font("mont", 24)
    tw = d.textlength("2026", font=f3)
    d.text(((pw - tw) / 2, ph - 60), "2026", font=f3, fill=GOLD)
    if stamp_s and stamp_age >= 0:
        sk = ease_out(stamp_age / 0.1)
        st = Image.new("RGBA", (pw, 160), (0, 0, 0, 0))
        sd = ImageDraw.Draw(st)
        fs = font("anton", 66)
        tw = sd.textlength(stamp_s, font=fs)
        sd.rounded_rectangle([(pw - tw) / 2 - 18, 30, (pw + tw) / 2 + 18, 130], radius=8, outline=RED, width=7)
        sd.text(((pw - tw) / 2, 36), stamp_s, font=fs, fill=RED)
        st = st.rotate(-14, resample=Image.BICUBIC)
        st.putalpha(st.split()[3].point(lambda v: int(v * sk)))
        pg.alpha_composite(st, (0, ph // 2 - 60))
    pg = pg.resize((int(pw * s), int(ph * s)), Image.BICUBIC).rotate(ang, expand=True, resample=Image.BICUBIC)
    sh = Image.new("RGBA", pg.size, (0, 0, 0, 0))
    sh.paste((0, 0, 0, 140), mask=pg.split()[3])
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)), (int(cx - pg.width / 2 + 10), int(cy - pg.height / 2 + 16)))
    img.alpha_composite(pg, (int(cx - pg.width / 2), int(cy - pg.height / 2)))


def contract(img, cx, cy, ang, age, torn=-1.0):
    if age < 0:
        return
    k = ease_out(age / 0.18)
    pw, ph = 340, 440
    pg = Image.new("RGBA", (pw, ph), (245, 242, 232, 255))
    d = ImageDraw.Draw(pg)
    d.rectangle([0, 0, pw - 1, ph - 1], outline=(80, 80, 80), width=3)
    f = font("anton", 46)
    tw = d.textlength("VERTRAG", font=f)
    d.text(((pw - tw) / 2, 20), "VERTRAG", font=f, fill=(20, 20, 30))
    for i in range(11):
        y = 100 + i * 26
        d.line([(28, y), (pw - 28 - (i % 3) * 30, y)], fill=(140, 140, 150), width=5)
    d.line([(40, ph - 50), (170, ph - 50)], fill=(20, 20, 30), width=2)
    d.text((50, ph - 82), "Money", font=font("mont", 26), fill=(30, 50, 150))
    pg = pg.resize((int(pw * (1.5 - 0.5 * k)), int(ph * (1.5 - 0.5 * k))), Image.BICUBIC)
    if torn > 0:
        q = ease_out(torn)
        left = pg.crop((0, 0, pg.width // 2, pg.height)).rotate(8 * q, expand=True, resample=Image.BICUBIC)
        right = pg.crop((pg.width // 2, 0, pg.width, pg.height)).rotate(-8 * q, expand=True, resample=Image.BICUBIC)
        img.alpha_composite(left, (int(cx - left.width - 40 * q), int(cy - left.height / 2 + 20 * q)))
        img.alpha_composite(right, (int(cx + 40 * q), int(cy - right.height / 2 + 30 * q)))
        return
    pg = pg.rotate(ang, expand=True, resample=Image.BICUBIC)
    img.alpha_composite(pg, (int(cx - pg.width / 2), int(cy - pg.height / 2)))


# ------------------------------------------------------------------ Call to Action
def heart(d, cx, cy, r, fill, outline=None, width=0):
    pts = []
    for i in range(60):
        t = i / 60 * 2 * math.pi
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((cx + x * r / 16, cy - y * r / 16))
    d.polygon(pts, fill=fill, outline=outline, width=width)


def cta_like(img, age, cy=640):
    if age < 0 or age > 2.4:
        return
    k = ease_out(age / 0.2)
    pulse = 1 + 0.08 * math.sin(age * 12) * (age > 0.3)
    out = clamp((2.4 - age) / 0.3)
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    r = 120 * (0.4 + 0.6 * k) * pulse
    heart(d, W / 2 + 6, cy + 10, r, (0, 0, 0, 120))
    heart(d, W / 2, cy, r, (254, 44, 85), outline=(255, 255, 255), width=8)
    f = font("anton", 58)
    s = "LIKE DA LASSEN"
    tw = d.textlength(s, font=f)
    d.rounded_rectangle([W / 2 - tw / 2 - 28, cy + 150, W / 2 + tw / 2 + 28, cy + 236], radius=18, fill=(14, 14, 16))
    d.text((W / 2 - tw / 2, cy + 156), s, font=f, fill=WHITE)
    # kleine Herzen steigen auf
    rr = random.Random(9)
    for i in range(14):
        q = (age * 0.9 + i / 14) % 1.0
        x = W / 2 + rr.uniform(-220, 220) + math.sin(age * 3 + i) * 20
        y = cy + 120 - q * 520
        heart(d, x, y, rr.uniform(14, 26) * (1 - q * 0.4), (254, 44, 85, int(230 * (1 - q))))
    # tippender Finger
    if age > 0.35:
        tq = ((age - 0.35) * 2.2) % 1.0
        fx, fy = W / 2 + 130, cy + 90 - 26 * math.sin(tq * math.pi)
        d.rounded_rectangle([fx - 16, fy, fx + 16, fy + 70], radius=16, fill=(240, 200, 170), outline=P.OUT, width=4)
        d.ellipse([fx - 30, fy + 40, fx + 30, fy + 110], fill=(240, 200, 170), outline=P.OUT, width=4)
    lay.putalpha(lay.split()[3].point(lambda v: int(v * out)))
    img.alpha_composite(lay)


def icon_save(d, cx, cy, s, on):
    col = (255, 196, 46) if on else WHITE
    d.polygon([(cx - 30 * s, cy - 40 * s), (cx + 30 * s, cy - 40 * s), (cx + 30 * s, cy + 42 * s), (cx, cy + 18 * s),
               (cx - 30 * s, cy + 42 * s)], fill=col, outline=P.OUT, width=int(5 * s))


def icon_share(d, cx, cy, s, on):
    col = (255, 196, 46) if on else WHITE
    pts = [(cx - 40 * s, cy + 30 * s), (cx - 34 * s, cy - 8 * s), (cx + 6 * s, cy - 14 * s), (cx + 6 * s, cy - 40 * s),
           (cx + 46 * s, cy), (cx + 6 * s, cy + 38 * s), (cx + 6 * s, cy + 12 * s), (cx - 22 * s, cy + 12 * s)]
    d.polygon(pts, fill=col, outline=P.OUT, width=int(5 * s))


def cta_end(img, T):
    """Speichern (ab 103.42) und Teilen (ab 105.02)."""
    d = ImageDraw.Draw(img)
    for t0, label, fn, cy in ((103.42, "SPEICHERN", icon_save, 560), (105.02, "AN EINEN FREUND SCHICKEN", icon_share, 800)):
        age = T - t0
        if age < 0:
            continue
        k = ease_out(age / 0.18)
        s = 1.6 * (0.5 + 0.5 * k) * (1 + 0.06 * math.sin(age * 10) * (age > 0.3))
        on = age > 0.45
        bw = 560
        d.rounded_rectangle([W / 2 - bw / 2, cy - 90, W / 2 + bw / 2, cy + 90], radius=28, fill=(14, 14, 16, 235),
                            outline=(255, 196, 46) if on else (90, 90, 95), width=5)
        fn(d, W / 2 - bw / 2 + 95, cy, s * 0.85, on)
        f = font("anton", 46)
        while d.textlength(label, font=f) > bw - 200:
            f = font("anton", f.size - 2)
        d.text((W / 2 - bw / 2 + 175, cy - f.size * 0.62), label, font=f, fill=WHITE)
        if on and age < 0.6:
            glow_spot(img, W / 2 - bw / 2 + 95, cy, 160, (255, 196, 46), 0.5 * (1 - seg(age, 0.45, 0.6)))


# ------------------------------------------------------------------ Szenen
def sc_roulette(T):
    pos = roulette_pos(T)
    img = C.roulette_strip(T, pos)
    d = ImageDraw.Draw(img)
    if T > REVEAL - 0.4:
        k = ease(seg(T, REVEAL - 0.4, REVEAL))
        z = 1 + 1.4 * k
        cy = 610
        big = img.resize((int(W * z), int(H * z)), Image.BICUBIC)
        tx = W / 2 * z - W / 2
        ty = cy * z - lerp(cy, H / 2, k)
        img = big.crop((int(tx), int(ty), int(tx) + W, int(ty) + H))
        d = ImageDraw.Draw(img)
        img = C.glitch(img, 0.6 * k)
        flash(img, 0.18 * k, (255, 0, 0))
    C.beams(img, T)
    C.title(img, 1 - seg(T, REVEAL - 0.45, REVEAL - 0.25))
    if T < REVEAL - 0.45:
        d.rectangle([W / 2 - 3, 300, W / 2 + 3, 905], fill=(255, 200, 30))
        d.ellipse([W / 2 - 9, 290, W / 2 + 9, 308], fill=(255, 200, 30))
    t_on = stamp_time()
    if t_on is not None:
        stamp(img, "AUSGEBROCHEN", W / 2, 1000, T - t_on, size=38)
    return img


_stamp_t = []


def stamp_time():
    if not _stamp_t:
        _stamp_t.append(None)
        for i in range(int(REVEAL * FPS)):
            pos = roulette_pos(i / FPS)
            near = round(pos)
            if near % N == TARGET and abs(pos - near) < 0.3:
                _stamp_t[0] = i / FPS
                break
    return _stamp_t[0]


def sc_reveal(T):
    fr = Frame("cell", zoom=lerp(1.12, 1.22, ease(seg(T, REVEAL, 12.0))), center=(540, 1010))
    pose = dict(la=(25, -152), ra=(25, -152), bob=math.sin(T * 4) * 0.8, blink=False)
    if T > 8.3:
        k = ease_out(seg(T, 8.3, 8.6))
        pose["ra"] = (lerp(25, 135, k), lerp(-152, 15, k))
        pose["mouth"] = "grin"
    fr.layer("broken")
    us_flag(fr.img, W / 2, 245, 130)
    fr.add(FM_RED, pose, "out", tint=(1.0, 0.85, 0.85))
    hands = fr.flush()
    img = fr.img
    C.beams(img, T)
    if T > 8.3 and "floyd" in hands:
        hx, hy = hands["floyd"]["R"]
        M.money(img, T, 8.4, n=40)
    if T > 7.2:
        stamp(img, "ULTRA COOKED", W / 2, 1110, T - 7.26, size=62, angle=-7, dur=1.65)
    d = ImageDraw.Draw(img)
    k = min(1.0, (T - 9.02) / 0.15)
    if k > 0:
        fs_ = 72
        a, b = "FLOYD ", "MAYWEATHER"
        while True:
            f = font("mont", fs_)
            wa, wb = d.textlength(a, font=f), d.textlength(b, font=f)
            if wa + wb < W - 50:
                break
            fs_ -= 3
        x = W / 2 - (wa + wb) / 2
        y = 790 - 20 * (1 - k)
        lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ld = ImageDraw.Draw(lay)
        for s, col, xx in ((a, WHITE, x), (b, RED, x + wa)):
            ld.text((xx, y), s, font=f, fill=col, stroke_width=4, stroke_fill=(15, 0, 0))
        lay.putalpha(lay.split()[3].point(lambda v: int(v * k)))
        img.alpha_composite(lay)
    if T >= 10.1:
        fs = font("mont", 27)
        s1, s2 = "AUS DEN ", "USA"
        w1, w2 = text_w(d, s1, fs, 6), text_w(d, s2, fs, 6)
        x = W / 2 - (w1 + w2) / 2
        draw_spaced(d, (x, 880), s1, fs, WHITE, 6, 2, (10, 0, 0))
        draw_spaced(d, (x + w1, 880), s2, fs, (90, 140, 255), 6, 2, (10, 0, 0))
    if T < REVEAL + 0.25:
        img = C.glitch(img, 1 - seg(T, REVEAL, REVEAL + 0.25))
        flash(img, 0.5 * (1 - seg(T, REVEAL, REVEAL + 0.25)), (255, 30, 30))
    return img


def sc_teaser(T):
    fr = Frame("desk", zoom=lerp(1.0, 1.15, seg(T, 12.0, 17.4)))
    img = fr.img
    poster(img, 250, 480, 7, "MAYWEATHER", "PACQUIAO", T - 12.2, "VERSCHOBEN", T - 13.0, 0.8)
    poster(img, 480, 760, -6, "MAYWEATHER", "TYSON", T - 12.6, "GEPLATZT", T - 13.4, 0.8)
    if T >= 13.78:
        M.big_year(img, "2026", T - 13.78)
    img = C.gray(img, (1.0, 0.92, 0.85))
    r = random.Random(int(T * FPS))
    if r.random() < 0.07:
        img = C.glitch(img, r.uniform(0.2, 0.6))
    stamp(img, "???", W / 2, 620, T - 16.06, size=90, angle=-6)
    if T < 12.1:
        flash(img, 1 - seg(T, 12.0, 12.1))
    return img


def bars_over(img, x, y, w, h):
    d = ImageDraw.Draw(img)
    for k in range(7):
        bx = x - w / 2 + k * w / 6
        d.line([(bx, y - h), (bx, y)], fill=P.OUT, width=12)
        d.line([(bx, y - h), (bx, y)], fill=(90, 92, 100), width=7)
    for yy in (y - h, y - h * 0.45):
        d.line([(x - w / 2 - 6, yy), (x + w / 2 + 6, yy)], fill=P.OUT, width=14)
        d.line([(x - w / 2 - 6, yy), (x + w / 2 + 6, yy)], fill=(90, 92, 100), width=9)


def sc_grandrapids(T):
    fr = Frame("watford", zoom=lerp(1.12, 1.22, ease(seg(T, 17.4, 25.9))), center=(540, 1060))
    kid = dict(blink=blink(T), gaze=(-0.6, 0) if T < 23.6 else (0.6, 0), mouth="flat", brows="sad" if T > 22.6 else "normal")
    fr.add(FM["kid"], kid, "C")
    fa_where = None
    if T >= 19.3:
        fa = dict(guard(T), blink=blink(T, 2), gaze=(1, 0))
        fa_where = fr.anchor("C", -0.85 - slide_in(T, 19.3, 1.5, 0.4))
        fr.add(FATHER, fa, fa_where)
    if T >= 23.7:
        fr.add(MOTHER, dict(blink=blink(T, 5), gaze=(-1, -0.3), la=(20, -30), ra=(20, -30)),
               fr.anchor("R", 0.05 + slide_in(T, 23.7, 1.4, 0.4)))
    fr.flush(tint=(1.0, 0.95, 0.9))
    img = fr.img
    if 20.9 < T < 23.7:
        on = int(T * 6) % 2 == 0
        glow_spot(img, 60, 560, 380, (40, 90, 255) if on else (255, 30, 30), 0.45)
        glow_spot(img, W - 60, 560, 380, (255, 30, 30) if on else (40, 90, 255), 0.45)
    if T >= 22.6 and fa_where and T < 23.7:
        x, y, ppm = fa_where
        bars_over(img, x, y, 1.0 * ppm, 2.1 * ppm)
        stamp(img, "GEFÄNGNIS", W / 2, 1060, T - 22.74, size=46, angle=-6, dur=1.0)
    if T >= 23.7 and fa_where:
        x, y, ppm = fa_where
        bars_over(img, x, y, 1.0 * ppm, 2.1 * ppm)
    if T >= 24.62:
        img = C.gray(img, (1.0, 0.95, 0.9)) if T < 25.9 else img
    return img


def sc_gym(T):
    fr = Frame("gym_gr", zoom=lerp(1.05, 1.18, ease(seg(T, 25.9, 27.88))), center=(620, 1000))
    hits = [26.3, 26.6, 26.9, 27.2, 27.5]
    kp = C.punch_pose(guard(T), "R" if int(T * 3.3) % 2 else "L", C.punch_k(T, hits, 0.18))
    kp.update(gaze=(-1, 0), mouth="teeth", brows="angry")
    fr.add(dict(FM["kid"], gloves=(200, 25, 25)), kp, "kid")
    fr.add(UNCLE, dict(la=(95, 10), ra=(95, 10), gaze=(1, 0), blink=blink(T, 3), mouth="teeth"), "uncle")
    fr.flush(tint=(1.0, 0.92, 0.82))
    img = fr.img
    name_plate(img, "ONKEL", "ROGER", T - 26.18, dur=1.4)
    return img


def sc_atlanta(T):
    sh = shake_at(T, [31.8])
    fr = C.ring_frame("atlanta", T, 27.88, 36.9, 1.03, 1.08, shake=sh)
    verdict = T > 32.04
    if not verdict:
        fight(fr, T, FM["amateur"], OPP96, hits_a=[29.4, 30.3, 31.2, 31.8], hits_b=[29.8, 30.9], tint=(1.0, 0.97, 1.02),
              ref=True)
    else:
        k = ease_out(seg(T, 32.1, 32.4))
        a = dict(la=(8, -10), ra=(8, -10), gaze=(0.5, 0), mouth="open" if T < 35.6 else "frown",
                 brows="raised" if T < 33.5 else "sad", blink=blink(T))
        b = dict(la=(8, -10), ra=(lerp(45, 160, k), 10), gaze=(-0.5, 0), mouth="smile")
        r = dict(la=(8, -10), ra=(lerp(45, 150, k), 0), mouth="flat")
        fr.add(FM["amateur"], a, fr.anchor("Lfar", 0.1))
        fr.add(OPP96, b, fr.anchor("Rfar", -0.25))
        fr.add(C.REF, r, fr.anchor("C2", 0.12), z=0)
        fr.flush(tint=(1.0, 0.97, 1.02))
    img = fr.img
    phone_lights(img, T, 280, 600, 60, 11)
    camera_flashes(img, T, 120, 520, 8, 43)
    if T < 30.1:
        M.big_year(img, "1996", T - 27.88)
    round_chip(img, "HALBFINALE", T - 31.16, dur=0.85)
    if verdict and T < 35.6:
        stamp(img, "UMSTRITTEN", W / 2, 1060, T - 34.42, size=46, angle=-6, col=YEL)
    if T >= 35.68:
        medal_icon(img, W / 2, 560, 110, T - 35.68)
    return img


def sc_streak(T):
    hits = [37.38, 38.06, 38.7]
    idx = sum(1 for h in hits if T >= h - 0.45)
    fr = C.ring_frame("vegas", T, 36.9, 43.5, 1.03, 1.1, shake=shake_at(T, hits, 9))
    if T < 39.2:
        v = VICT[min(idx, 2)]
        h = hits[min(idx, 2)]
        rot_b = fall_angle(T, h, side=-1, max_a=84, dur=0.3) if T >= h - 0.05 else 0
        fight(fr, T, FM["pro"], v, hits_a=[h - 0.15], tint=(1.03, 0.97, 0.9), rot_b=rot_b,
              dx_b=slide_in(T, h - 0.45, 2.4, 0.25) if idx > 0 else 0.0, extra_b=dict(blink=True, mouth="o") if T > h else None)
    else:
        ax, ay, ppm = plate("vegas").anc["C2"]
        fr = Frame("vegas", zoom=lerp(1.35, 1.45, seg(T, 39.2, 43.5)), center=(ax, ay - 0.85 * ppm))
        money_pose = T > 41.3
        k = ease_out(seg(T, 41.3, 41.6))
        pose = dict(la=(40, -100), ra=(lerp(40, 120, k), lerp(-100, 30, k)) if money_pose else (40, -100), mouth="grin",
                    brows="raised" if not money_pose else "angry", blink=blink(T), gaze=(0.4, 0))
        fr.add(FM["pro"], pose, "C2")
        fr.flush(tint=(1.03, 0.97, 0.9))
    img = fr.img
    phone_lights(img, T, 260, 620, 150, 13)
    wins = sum(1 for h in hits if T >= h)
    if T < 39.2 and wins:
        C.counter(img, "SIEGE", 10 + wins * 9, T - hits[0])
    stamp(img, "PRETTY BOY", W / 2, 640, T - 40.1, size=60, angle=-6, col=(255, 140, 200), dur=1.15)
    if T >= 41.34:
        stamp(img, "MONEY", W / 2, 640, T - 42.26, size=80, angle=-6, col=GOLD)
        M.money(img, T, 41.4, n=70)
    for h in hits:
        if h < T < h + 0.08:
            flash(img, 0.3)
    return img


def sc_legends(T):
    dlh = T < 45.4
    fr = C.ring_frame("vegas", T, 43.5, 50.4, 1.03, 1.08, shake=shake_at(T, [44.9, 46.9], 10))
    if dlh:
        fight(fr, T, FM["pro"], DLH, hits_a=[44.5, 44.9], hits_b=[44.2], tint=(1.03, 0.97, 0.9),
              dx_b=slide_in(T, 43.55, 2.4, 0.35), extra_b=dict(mouth="o", brows="sad") if T > 44.9 else None, ref=True)
    else:
        fight(fr, T, FM["pro"], PAC, hits_a=[46.6, 46.9], hits_b=[46.2], tint=(1.03, 0.97, 0.9),
              dx_b=slide_in(T, 45.45, 2.4, 0.35), extra_b=dict(mouth="o", brows="sad") if T > 46.9 else None,
              ref=True, extra_a=dict(mouth="grin") if T > 47.3 else None)
    img = fr.img
    phone_lights(img, T, 260, 600, 170, 17, burst=seg(T, 47.3, 47.8))
    camera_flashes(img, T, 120, 520, 12, 45)
    name_plate(img, "OSCAR", "DE LA HOYA", T - 44.06, dur=1.3)
    name_plate(img, "MANNY", "PACQUIAO", T - 46.0, dur=1.2)
    if T >= 47.32:
        M.money(img, T, 47.32, n=90)
        fact_box(img, "LAS VEGAS · 2015", "REKORD-\nEINNAHMEN", T - 47.66, cy=640)
    if 44.9 < T < 45.0 or 46.9 < T < 47.0:
        flash(img, 0.3)
    return img


def sc_like(T):
    ax, ay, ppm = plate("vegas").anc["C2"]
    fr = Frame("vegas", zoom=lerp(1.4, 1.5, seg(T, 50.4, 53.34)), center=(ax, ay - 0.85 * ppm))
    k = ease_out(seg(T, 50.5, 50.8))
    fr.add(FM["pro"], dict(la=(lerp(25, 150, k), 15), ra=(lerp(25, 150, k), 15), props=("beltup",), mouth="grin",
                           blink=(T % 1.6) < 0.18), "C2")
    fr.flush(tint=(1.03, 0.97, 0.9))
    img = fr.img
    phone_lights(img, T, 200, 900, 200, 19)
    confetti(img, T, 50.5, gold=True, n=70)
    cta_like(img, T - 51.0, cy=620)
    return img


def sc_jail(T):
    if T < 59.7:
        fr = Frame("cell2009", zoom=lerp(1.0, 1.18, ease(seg(T, 53.34, 59.7))), center=(470, 1060))
        pose = dict(sit=True, head_dy=-1.5, gaze=(0, -1), brows="sad", mouth="frown", la=(10, -40), ra=(10, -40),
                    blink=blink(T))
        fr.add(FM["prison"], pose, "seat")
        fr.flush(tint=(0.9, 0.95, 1.0))
        img = fr.img
        if T >= 54.26:
            M.big_year(img, "2012", T - 54.26)
        stamp(img, "GEFÄNGNIS", W / 2, 1060, T - 55.98, size=48, angle=-6, dur=1.6)
        if T >= 58.44:
            n = 1 + int(seg(T, 58.44, 59.4) * 59)
            round_chip(img, f"TAG {n}", 0.3, y=440, dur=5, col=WHITE)
        return img
    k = ease(seg(T, 59.7, 61.6))
    fr = Frame("gate", zoom=lerp(1.0, 1.1, k), center=(540, 1000))
    where = fr.mix_anchor("gate", "C", k)
    fr.add(FM["street"], dict(walk=T * 1.6 if T < 61.6 else 0.0, blink=blink(T), mouth="grin", gaze=(0, 0)), where)
    fr.flush(tint=(0.95, 0.97, 1.0))
    img = fr.img
    if T > 60.8:
        M.money(img, T, 60.8, n=50)
    return img


def sc_mcgregor(T):
    if T < 66.0:
        k = ease(seg(T, 62.5, 65.8))
        fr = Frame("tmobile", zoom=lerp(1.25, 1.0, k), center=(540, lerp(800, 1120, k)))
        fr.add(FM["pro"], dict(guard(T), gaze=(0, 0), blink=blink(T), brows="angry", mouth="grin"), fr.anchor("C2"))
        fr.flush(tint=(1.0, 0.95, 0.9))
        img = fr.img
        phone_lights(img, T, 120, 700, 220, 21)
        if T >= 64.6:
            M.big_year(img, "2017", T - 64.6)
        if T < 62.6:
            flash(img, 1 - seg(T, 62.5, 62.6))
        return img
    tired = T > 76.46
    stop = T > 79.32
    hits_a = [74.4, 74.9, 75.5] if T < 76.4 else []
    hits_b = [78.6, 78.85, 79.1] if T < 79.4 else []
    sh = shake_at(T, hits_b, 10)
    fr = C.ring_frame("tmobile", T, 66.0, 83.9, 1.03, 1.1, shake=sh)
    ex_a = dict(mouth="grin" if not tired else "open", brows="angry" if not tired else "sad")
    if tired:
        ex_a.update(la=(lerp(25, 15, seg(T, 76.5, 77.3)), lerp(-152, -60, seg(T, 76.5, 77.3))),
                    ra=(lerp(25, 15, seg(T, 76.5, 77.3)), lerp(-152, -60, seg(T, 76.5, 77.3))),
                    bob=math.sin(T * 2) * 2 - 2, head_dy=-1.5)
    if stop:
        ex_a.update(blink=True, la=(10, -30), ra=(10, -30))
    ex_b = dict(mouth="smile")
    if T > 80.56:
        k = ease_out(seg(T, 80.56, 80.86))
        ex_b = dict(la=(lerp(25, 155, k), 20), ra=(lerp(25, 155, k), 20), mouth="grin", bob=0)
    rp = None
    rw = "ref2"
    if stop:
        k = ease_out(seg(T, 79.32, 79.6))
        rw = lerp(fr.anchor("ref2"), fr.anchor("C2", -0.15), k)
        sw = math.sin(T * 10) * 40
        rp = dict(la=(90 + sw, 0), ra=(90 - sw, 0), mouth="open")
    fight(fr, T, MC_BOX, FM["pro"], hits_a=hits_a, hits_b=hits_b, tint=(1.0, 0.95, 0.9),
          dx_a=-slide_in(T, 66.05, 2.6, 0.45), extra_a=ex_a, extra_b=ex_b, ref=True, ref_pose=rp, ref_where=rw)
    img = fr.img
    watch = 72.28 < T < 74.2
    phone_lights(img, T, 230, 600, 190, 23, burst=1.0 if watch else 0.0)
    camera_flashes(img, T, 120, 520, 30 if watch else 8, 47)
    if tired:
        x, y, ppm = fr.anchor("Lfar")
        sweat(img, x, y - MC_BOX["height"] * ppm * 0.95, MC_BOX["height"] * ppm / 104, T)
    name_plate(img, "CONOR", "McGREGOR", T - 66.68, dur=1.2)
    round_chip(img, "DAS BIST DU", T - 67.3, y=440, dur=0.75, col=WHITE)
    round_chip(img, "UFC-CHAMPION", T - 68.08, y=440, dur=1.4, col=WHITE)
    round_chip(img, "PROFI-BOXKÄMPFE: 0", T - 69.82, y=440, dur=2.2, col=RED)
    round_chip(img, "RUNDE 1-3: GUT FÜR DICH", T - 74.22, y=440, dur=2.0, col=WHITE)
    round_chip(img, "RUNDE 10", T - 78.18, y=440, dur=1.1)
    stamp(img, "ABBRUCH", W / 2, 1060, T - 80.0, size=50, angle=-6, dur=0.55)
    if T >= 80.56:
        M.clock(img, "50:0", T - 80.56, y=330, col=GOLD)
        confetti(img, T, 80.56, gold=True, n=80)
    stamp(img, "UNBESIEGT", W / 2, 1060, T - 82.64, size=56, angle=-6, col=GOLD)
    for h in hits_a + hits_b:
        if h < T < h + 0.08:
            flash(img, 0.25)
    return img


def sc_payday(T):
    ax, ay, ppm = plate("tmobile").anc["Rfar"]
    fr = Frame("tmobile", zoom=lerp(1.4, 1.55, seg(T, 83.9, 88.3)), center=(ax, ay - 0.85 * ppm))
    k = ease_out(seg(T, 84.2, 84.5))
    fr.add(FM["pro"], dict(la=(lerp(25, 150, k), 15), ra=(lerp(25, 150, k), 15), mouth="grin", blink=blink(T)),
           fr.anchor("Rfar"))
    fr.flush(tint=(1.0, 0.95, 0.9))
    img = fr.img
    phone_lights(img, T, 150, 900, 220, 25)
    M.money(img, T, 84.2, n=110)
    fact_box(img, "GAGE (LAUT BERICHTEN)", "ÜBER 200 MIO. $", T - 85.74, cy=640)
    return img


def sc_2026(T):
    fr = Frame("desk", zoom=lerp(1.0, 1.12, seg(T, 88.3, 98.5)))
    img = fr.img
    if T < 90.6:
        M.big_year(img, "2026", T - 88.3)
    poster(img, 250, 560, 7, "MAYWEATHER", "PACQUIAO", T - 90.62, "VERSCHOBEN", T - 94.0, 0.85)
    poster(img, 480, 720, -6, "MAYWEATHER", "TYSON", T - 91.74, "GEPLATZT", T - 95.06, 0.85)
    if T >= 95.98:
        contract(img, 360, 1010, 4, T - 95.98, torn=seg(T, 96.6, 97.1) if T > 96.6 else -1)
    stamp(img, "KLAGEN", W / 2, 1060, T - 97.58, size=60, angle=-6)
    return img


def sc_alone(T):
    fr = Frame("spot", zoom=lerp(1.05, 1.25, ease(seg(T, 98.5, 103.4))), center=(540, 1150))
    fr.add(FM["street"], dict(sit=True, head_dy=-1.5, gaze=(0, -1), brows="sad", mouth="flat", la=(10, -60),
                              ra=(10, -60), blink=blink(T)), fr.anchor("C"))
    fr.flush(tint=(1.0, 0.95, 0.85))
    img = fr.img
    M.clock(img, "50:0", T - 98.54, y=330, col=GOLD)
    if T > 100.48:
        img = C.gray(img, (1.0, 0.95, 0.88)) if T > 101.5 else img
        stamp(img, "?", W / 2, 620, T - 102.4, size=100, angle=-6)
    if T < 98.6:
        flash(img, 1 - seg(T, 98.5, 98.6))
    return img


def sc_end(T):
    pos = N * 2 + TARGET - 6 + ease_out(seg(T, 103.4, 106.2), 2.5) * 6
    img = C.roulette_strip(T, pos)
    C.beams(img, T)
    C.title(img)
    flash(img, 0.45, (0, 0, 0))
    cta_end(img, T)
    if T < 103.5:
        flash(img, 1 - seg(T, 103.4, 103.5))
    if T > 108.95:
        flash(img, seg(T, 108.95, 109.3), (0, 0, 0))
    return img


SHOTS = [
    (0.0, "roulette", sc_roulette, None),
    (REVEAL, "reveal", sc_reveal, None),
    (12.0, "teaser", sc_teaser, None),
    (17.4, "grandrapids", sc_grandrapids, ("GRAND RAPIDS · MICHIGAN", "KINDHEIT")),
    (25.9, "gym", sc_gym, ("GRAND RAPIDS · MICHIGAN", "BOXKELLER")),
    (27.88, "atlanta", sc_atlanta, ("ATLANTA · 1996", "OLYMPIA")),
    (36.9, "streak", sc_streak, ("LAS VEGAS", "PROFI")),
    (43.5, "legends", sc_legends, ("LAS VEGAS · 05.05.2007", "MGM GRAND")),
    (50.4, "like", sc_like, None),
    (53.34, "jail", sc_jail, ("LAS VEGAS · 2012", None)),
    (62.5, "mcgregor", sc_mcgregor, ("LAS VEGAS · 26.08.2017", "T-MOBILE ARENA")),
    (83.9, "payday", sc_payday, ("LAS VEGAS · 26.08.2017", "50:0")),
    (88.3, "y2026", sc_2026, ("2026", "COMEBACK?")),
    (98.5, "alone", sc_alone, None),
    (103.4, "end", sc_end, None),
]


def shot_at(T):
    cur = SHOTS[0]
    for s in SHOTS:
        if T >= s[0]:
            cur = s
    return cur


def header_for(name, T):
    if name == "legends" and T >= 45.4:
        return ("LAS VEGAS · 02.05.2015", "MGM GRAND")
    for t0, n, fn, hd in SHOTS:
        if n == name:
            return hd
    return None


RED_WORDS = {"ausgebrochen", "du.", "cooked.", "usa.", "ende.", "2026", "keiner.", "drogen", "gefängnis.",
             "drogenabhängig.", "boxen", "olympia.", "urteil,", "bronze.", "nie", "money.", "pacquiao.", "geld",
             "like", "häuslicher", "gewalt.", "dran.", "2017.", "mcgregor.", "nie", "müde.", "10.", "ab.", "50", "null",
             "niederlagen.", "200", "millionen.", "zurück.", "tyson.", "platzen.", "klagen.", "nicht.", "speicher",
             "video.", "freund,", "chance."}
FIX = {"guckt.": "cooked.", "Bleibt": "Bleib", "ihr": "dir", "dielt": "dealt", "ihn": "ihm", "Branche.": "Bronze.",
       "Heuer.": "Hoya.", "Connor": "Conor", "größte": "Größte", "Profibox-Kampf.": "Profi-Boxkampf.",
       "UFC": "UFC-", "2": "Zwei"}


def load_words():
    raw = json.load(open(os.path.join(C.WORK, "words.json")))
    merged = []
    for w in raw:
        w = dict(w)
        if merged and w["w"].startswith("-"):
            merged[-1]["w"] += w["w"]
            merged[-1]["e"] = w["e"]
            continue
        merged.append(w)
    out = []
    for j, w in enumerate(merged):
        s = w["w"]
        if s == "ihn" and not (26 < w["s"] < 27.2):
            pass
        elif s == "UFC":
            s = "UFC-Champion."
            merged[j + 1]["skip"] = True
        elif "skip" in w:
            continue
        else:
            s = FIX.get(s, s)
        if s == "ihr" and w["s"] > 20:
            s = "ihr"
        out.append({"w": s, "t0": w["s"], "t1": w["e"], "red": s.lower() in RED_WORDS})
    for w in out:
        if w["w"] == "2026" and w["t0"] > 80:
            w["red"] = True
        if w["w"] == "UFC-Champion.":
            w["t1"] = 69.1
    return out


def render_frame(args):
    i, dst = args
    if os.path.exists(dst):
        return
    T = i / FPS
    t0, name, fn, _ = shot_at(T)
    img = fn(T)
    age = T - t0
    if 0 <= age < 0.12 and name not in ("roulette",):
        z = 1 + 0.06 * (1 - age / 0.12)
        im2 = img.resize((int(W * z), int(H * z)), Image.BICUBIC)
        img = im2.crop((int((im2.width - W) / 2), int((im2.height - H) / 2), int((im2.width - W) / 2) + W,
                        int((im2.height - H) / 2) + H))
    if img.mode != "RGBA":
        img = img.convert("RGBA")
    if name in ("roulette", "reveal"):
        r = random.Random(i)
        if r.random() < 0.08 or (1.92 <= T < 2.0) or (i in (2, 3)):
            C.lightning(img, i, r.uniform(0.6, 1.0))
            flash(img, 0.12, (255, 60, 60))
    hd = header_for(name, T)
    if hd:
        header(img, *hd)
    if name == "roulette":
        C.captions(img, GROUPS, T, y=1090, size=58)
    elif name == "reveal":
        C.captions(img, GROUPS, T, y=960, size=58)
    elif name == "end":
        C.captions(img, GROUPS, T, y=1060, size=60)
    elif name == "like":
        C.captions(img, GROUPS, T, y=1060)
    else:
        C.captions(img, GROUPS, T)
    warm = 0.6 if name in ("roulette", "reveal", "teaser") else 1.0
    out = C.grade(img, i, warm=warm)
    out.save(dst, compress_level=1)


def init(work):
    global GROUPS
    C.WORK = work
    GROUPS = C.caption_groups(load_words())


def main():
    work, dst = sys.argv[1:3]
    a, b = 0, int(TOTAL * FPS)
    jobs = 4
    args = sys.argv[3:]
    if "--range" in args:
        i = args.index("--range")
        a, b = int(float(args[i + 1]) * FPS), int(float(args[i + 2]) * FPS)
    if "--jobs" in args:
        jobs = int(args[args.index("--jobs") + 1])
    if "--frames" in args:
        fl = [int(float(x) * FPS) for x in args[args.index("--frames") + 1].split(",")]
    else:
        fl = list(range(a, b))
    os.makedirs(dst, exist_ok=True)
    init(work)
    todo = [(i, os.path.join(dst, f"f{i:05d}.png")) for i in fl]
    with Pool(jobs, initializer=init, initargs=(work,)) as p:
        p.map(render_frame, todo, chunksize=4)
    print(f"{len(todo)} Frames")


if __name__ == "__main__":
    main()
