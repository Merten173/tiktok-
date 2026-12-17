"""Komponiert alle Frames für „UFC Roulette – Islam Dulatov“ (2,5D-Look, virale Schnitte).

  python compose.py <work> <outframes> [--range a b] [--frames t1,t2,...] [--jobs N]

Baut auf den Bausteinen der Joshua- (C), McGregor- (M), Khabib- (K) und Mayweather-Videos
(FM: Handylichter, Call to Action) auf. Neu: Kamera-Effekte aus fx.py (Punch-Zooms, Wackeln,
RGB-Versatz, Zoom-/Bewegungsunschärfe, Wisch-Übergänge), Laufsteg, Königsallee, Fotostudio,
Krankenhaus, Blut und Punktzettel.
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
sys.path.insert(0, HERE)
import fx  # noqa: E402


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


FM = _load("fmcompose", os.path.join(ROOT, "floyd_mayweather", "compose.py"))
K, M, C, P = FM.K, FM.M, FM.C, FM.P
import fighters as F  # noqa: E402  (aus conor_mcgregor)

W, H, FPS = C.W, C.H, C.FPS
RED, YEL, WHITE, GOLD = C.RED, C.YEL, C.WHITE, C.GOLD
TOTAL = 119.6
Frame, plate, flash, glow_spot = C.Frame, C.plate, C.flash, C.glow_spot
seg, ease, ease_out, lerp, clamp = C.seg, C.ease, C.ease_out, C.lerp, C.clamp
font, text_w, draw_spaced = C.font, C.text_w, C.draw_spaced
stamp, name_plate, round_chip, fact_box = C.stamp, C.name_plate, C.round_chip, C.fact_box
blink, guard, slide_in, shake_at, fall_angle = C.blink, C.guard, C.slide_in, C.shake_at, C.fall_angle
camera_flashes, confetti, fight = C.camera_flashes, C.confetti, C.fight
phone_lights = FM.phone_lights
C.REF = F.REF_UFC
GROUPS = None
CAM = None

# ------------------------------------------------------------------ Figuren
ID_BASE = dict(skin=(226, 184, 150), hair="short", hair_col=(22, 17, 14), beard="stubble", beard_col=(30, 24, 20),
               height=1.85, build=1.0, mouth="flat", brows="angry", name="islam")
ID = {
    "mma": F.mma(**ID_BASE, bottom_col=(20, 20, 24), band_col=(200, 30, 30)),
    "suit": P.spec(**dict(ID_BASE, top="jacket", top_col=(18, 18, 22), sleeve="long", bottom="pants",
                          bottom_col=(18, 18, 22), shoes=(12, 12, 14), mouth="flat", brows="normal")),
    "white": P.spec(**dict(ID_BASE, top="shirt", top_col=(240, 240, 242), sleeve="long", bottom="pants",
                           bottom_col=(20, 20, 24), shoes=(12, 12, 14), mouth="smile", brows="normal")),
    "street": P.spec(**dict(ID_BASE, beard=None, height=1.8, top="hoodie", top_col=(40, 42, 50), bottom="pants",
                            bottom_col=(30, 40, 70), shoes=(240, 240, 240), brows="normal")),
    "patient": P.spec(**dict(ID_BASE, top="tshirt", top_col=(150, 190, 210), sleeve="short", bottom="pants",
                             bottom_col=(150, 190, 210), shoes=(150, 190, 210), brows="sad", mouth="frown")),
}
ID_RED = P.spec(**dict(ID_BASE, top="tracksuit", top_col=(120, 122, 128), top_col2=(150, 152, 158), bottom="pants",
                       bottom_col=(105, 107, 112), shoes=(30, 30, 32), eyes="red"))
KIDS = [P.spec(**dict(ID_BASE, beard=None, height=h, build=0.8, top="tshirt", top_col=c, sleeve="short",
                      bottom="pants", bottom_col=(50, 50, 60), shoes=(30, 30, 34), brows="sad", mouth="frown",
                      name=f"kid{i}"))
        for i, (h, c) in enumerate(((1.25, (40, 90, 170)), (1.4, (150, 40, 40)), (1.1, (40, 120, 60))))]
FATHER = P.spec(skin=(222, 180, 146), hair="sides", hair_col=(40, 36, 32), beard="full", beard_col=(50, 44, 40),
                top="jacket", top_col=(60, 55, 50), sleeve="long", bottom="pants", bottom_col=(40, 40, 46),
                shoes=(30, 30, 34), height=1.8, build=1.1, mouth="frown", brows="sad", name="father")
MOTHER = P.spec(skin=(230, 190, 158), hair="sides", hair_col=(30, 24, 20), hat="cap", hat_col=(110, 30, 50),
                top="shirt", top_col=(110, 30, 50), sleeve="long", bottom="pants", bottom_col=(50, 30, 40),
                shoes=(30, 30, 34), height=1.65, build=0.9, mouth="frown", brows="sad", name="mother")
BROS = [P.spec(**dict(ID_BASE, beard=None, height=h, top="hoodie", top_col=c, bottom="pants",
                      bottom_col=(30, 30, 40), shoes=(240, 240, 240), brows="normal", name=f"bro{i}"))
        for i, (h, c) in enumerate(((1.87, (120, 30, 40)), (1.83, (30, 70, 120))))]
AGENT = P.spec(skin=(240, 205, 180), hair="blond", hair_col=(225, 190, 110), top="jacket", top_col=(210, 40, 90),
               sleeve="long", bottom="pants", bottom_col=(20, 20, 24), shoes=(20, 20, 24), height=1.7, build=0.85,
               mouth="smile", brows="raised", props=("letter_L",), name="agent")
PHOTOG = P.spec(skin=(200, 160, 120), hair="short", hair_col=(30, 30, 30), beard="goatee", top="tshirt",
                top_col=(20, 20, 22), sleeve="short", bottom="pants", bottom_col=(60, 60, 70), shoes=(20, 20, 22),
                height=1.78, mouth="open", brows="raised", name="photog")
OPP19 = F.mma(skin=P.SKIN["tan"], hair="buzz", hair_col=(30, 24, 18), beard="stubble", bottom_col=(30, 70, 200),
              band_col=(240, 240, 240), height=1.83, build=1.05, name="opp19")
VICT = [F.mma(skin=P.SKIN[sk], hair=hs, hair_col=(40, 30, 22), beard=bd, bottom_col=c, band_col=(240, 240, 240),
              height=1.82, build=1.05, name=f"v{i}")
        for i, (sk, hs, bd, c) in enumerate((("light", "short", None, (30, 130, 60)),
                                             ("brown", "buzz", "stubble", (230, 180, 30)),
                                             ("pale", "blond", "stubble", (200, 30, 30))))]
ANTUNES = F.mma(skin=P.SKIN["tan"], hair="buzz", hair_col=(25, 20, 16), beard="goatee", bottom_col=(250, 210, 30),
                band_col=(30, 140, 60), height=1.8, build=1.05, name="antunes")
FUGITT = F.mma(skin=P.SKIN["pale"], hair="buzz", hair_col=(120, 90, 60), beard="full", beard_col=(130, 90, 55),
               bottom_col=(30, 60, 170), band_col=(240, 240, 240), height=1.83, build=1.1, mouth="grin",
               name="fugitt")
CHOKHELI = F.mma(skin=P.SKIN["light"], hair="buzz", hair_col=(25, 20, 16), beard="full", beard_col=(30, 24, 20),
                 bottom_col=(240, 240, 240), band_col=(200, 30, 30), height=1.83, build=1.1, name="chokheli")
NURSE = P.spec(skin=(235, 200, 175), hair="short", hair_col=(70, 50, 30), top="tshirt", top_col=(120, 200, 180),
               sleeve="short", bottom="pants", bottom_col=(120, 200, 180), shoes=(240, 240, 240), height=1.68,
               mouth="frown", brows="sad", name="nurse")

# ------------------------------------------------------------------ Roulette
_order = [0, 3, 6, 1, 8, 2, 10, 4, 12, "ID", 5, 7, 9, 11, 13]
_figs = F.roulette_fighters()
C.CELLS = [("DULATOV", None) if o == "ID" else _figs[o] for o in _order]
C.N = len(C.CELLS)
N = C.N
TARGET = _order.index("ID")
SPIN_END = 4.5
REVEAL = 6.2


def roulette_pos(T):
    return ease_out(seg(T, 0.0, SPIN_END), 3.2) * (N + TARGET)


def header(img, sub, chip=None):
    C.pill(img, W / 2, 178, "UFC ROULETTE · DULATOV", 21)
    if sub:
        C.pill(img, W / 2, 218, sub, 19, dot=True)
    if chip:
        C.pill(img, W / 2, 258, chip, 15, fill=(10, 10, 10), outline=(200, 110, 45))


def german_flag(img, cx, cy, w, wave_t=None):
    h = w * 0.6
    d = ImageDraw.Draw(img)
    for sx in (-1, 1):
        d.line([(cx + sx * w * 0.35, cy - h / 2), (cx + sx * w * 0.2, cy - h / 2 - 60)], fill=(40, 40, 44), width=4)
    for k, col in enumerate(((15, 15, 15), (210, 20, 25), (250, 200, 20))):
        d.rectangle([cx - w / 2, cy - h / 2 + k * h / 3, cx + w / 2, cy - h / 2 + (k + 1) * h / 3], fill=col)
    d.rectangle([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], outline=P.OUT, width=4)


def flag_pop(img, cx, cy, w, age):
    if age < 0:
        return
    k = ease_out(age / 0.2)
    lay = Image.new("RGBA", (int(w * 1.6), int(w * 1.6)), (0, 0, 0, 0))
    german_flag(lay, lay.width / 2, lay.height / 2 + 30, w * (0.5 + 0.5 * k))
    lay = lay.rotate(-6 * (1 - k), resample=Image.BICUBIC)
    img.alpha_composite(lay, (int(cx - lay.width / 2), int(cy - lay.height / 2)))


# ------------------------------------------------------------------ Details
def blood(img, T, t0, x, y, scale, n=18, seed=5):
    """Blutspritzer, die bei t0 aus (x, y) fliegen und als Flecken liegen bleiben."""
    if T < t0:
        return
    age = T - t0
    r = random.Random(seed)
    d = ImageDraw.Draw(img)
    for i in range(n):
        a = r.uniform(-2.6, -0.5)
        v = r.uniform(120, 420) * scale
        q = min(age, 0.45)
        px = x + math.cos(a) * v * q * (1 if r.random() < 0.5 else -1)
        py = y + math.sin(a) * v * q + 700 * q * q * scale
        s = r.uniform(3, 8) * scale
        d.ellipse([px - s, py - s, px + s, py + s * 1.3], fill=(160, 10, 15), outline=(60, 0, 5))


def face_blood(img, where, sp, amt):
    if amt <= 0:
        return
    x, y, ppm = where
    h = sp["height"] * ppm
    d = ImageDraw.Draw(img)
    s = h / 104
    for k, (dx, dy, l) in enumerate(((-4, 92, 10), (3, 90, 14), (6, 95, 7))):
        l2 = l * min(1.0, amt * (1 + k * 0.3))
        d.line([(x + dx * s, y - dy * s), (x + dx * s, y - (dy - l2) * s)], fill=(170, 10, 15), width=max(2, int(2.2 * s)))


def scorecard(img, age, cy=640):
    """Drei Punktzettel, der dritte (für Dulatov) in Rot."""
    if age < 0:
        return
    d = ImageDraw.Draw(img)
    rows = [("RICHTER 1", "30:27", "CHOKHELI", WHITE), ("RICHTER 2", "29:28", "CHOKHELI", WHITE),
            ("RICHTER 3", "29:28", "DULATOV", RED)]
    bw, bh = 560, 86
    for i, (j, s, who, col) in enumerate(rows):
        k = ease_out(seg(age, i * 0.35, i * 0.35 + 0.18))
        if k <= 0:
            continue
        x0 = W / 2 - bw / 2 + (1 - k) * 300
        y0 = cy - 150 + i * (bh + 16)
        d.rounded_rectangle([x0, y0, x0 + bw, y0 + bh], radius=14, fill=(14, 14, 16, 235), outline=col, width=4)
        d.text((x0 + 24, y0 + 24), j, font=font("mont", 26), fill=(190, 190, 195))
        f = font("anton", 60)
        d.text((x0 + 210, y0 + 6), s, font=f, fill=WHITE)
        fw = font("anton", 34)
        tw = d.textlength(who, font=fw)
        d.text((x0 + bw - 22 - tw, y0 + 24), who, font=fw, fill=col)


def ekg(img, T, x0, y0, w, h, flat=False):
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([x0 - 10, y0 - 10, x0 + w + 10, y0 + h + 10], radius=12, fill=(5, 15, 10, 230),
                        outline=(40, 200, 90), width=3)
    pts = []
    for i in range(int(w)):
        ph = ((i / w) * 3 - T * 1.2) % 1.0
        v = 0.0
        if not flat:
            if 0.4 < ph < 0.43:
                v = -0.9
            elif 0.43 < ph < 0.46:
                v = 0.6
            elif 0.46 < ph < 0.5:
                v = -0.15
        pts.append((x0 + i, y0 + h / 2 + v * h / 2))
    d.line(pts, fill=(60, 255, 120), width=4)


def laugh_chips(img, T, t0, t1):
    if not t0 <= T < t1:
        return
    r = random.Random(4)
    for i in range(7):
        ts = t0 + i * 0.25
        if T < ts:
            continue
        x, y = r.uniform(110, W - 110), r.uniform(340, 760)
        M.speech(img, x, y, r.choice(("HAHA", "MODEL?", "LOL", "HAHAHA", "😂" if False else "LOL")), T - ts, size=34,
                 tail=(r.choice((-1, 1)), 1))


def impact_frame(img, k):
    """Manga-artiger Einschlag: Bild invertiert + Speedlines (für 2–3 Frames)."""
    if k <= 0:
        return img
    a = Image.eval(img.convert("RGB"), lambda v: 255 - v).convert("RGBA")
    d = ImageDraw.Draw(a)
    r = random.Random(int(k * 100))
    for _ in range(60):
        ang = r.uniform(0, 2 * math.pi)
        r0 = r.uniform(160, 300)
        d.line([(W / 2 + math.cos(ang) * r0, H / 2 + math.sin(ang) * r0),
                (W / 2 + math.cos(ang) * 1400, H / 2 + math.sin(ang) * 1400)], fill=(0, 0, 0), width=r.randint(2, 7))
    return Image.blend(img.convert("RGBA"), a, k)


def speedlines(img, T, a=0.5, seed=1):
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    r = random.Random(seed + int(T * 15))
    for _ in range(45):
        ang = r.uniform(0, 2 * math.pi)
        r0 = r.uniform(380, 520)
        d.line([(W / 2 + math.cos(ang) * r0, H / 2 + math.sin(ang) * r0),
                (W / 2 + math.cos(ang) * 1300, H / 2 + math.sin(ang) * 1300)], fill=(255, 255, 255, int(160 * a)),
               width=r.randint(2, 6))
    img.alpha_composite(lay)


def cta_end(img, T, t_save, t_share):
    d = ImageDraw.Draw(img)
    for t0, label, fn, cy in ((t_save, "SPEICHERN", FM.icon_save, 560),
                              (t_share, "AN EINEN FREUND SCHICKEN", FM.icon_share, 800)):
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


def _ring_frame(name, T, t0, t1, z0=1.03, z1=1.12, cy=1120, shake=(0, 0)):
    """Wie C.ring_frame, aber mindestens 1,14 Zoom, damit die alten Banner oben nicht ins Bild kommen."""
    return C.Frame(name, zoom=lerp(max(z0, 1.14), max(z1, 1.2), ease(seg(T, t0, t1))), center=(540, cy), shake=shake)


C_ring = _ring_frame

# ------------------------------------------------------------------ Szenen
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


def sc_roulette(T):
    pos = roulette_pos(T)
    img = C.roulette_strip(T, pos)
    d = ImageDraw.Draw(img)
    if T > REVEAL - 0.45:
        k = ease(seg(T, REVEAL - 0.45, REVEAL))
        z = 1 + 1.6 * k
        cy = 610
        big = img.resize((int(W * z), int(H * z)), Image.BICUBIC)
        tx = W / 2 * z - W / 2
        ty = cy * z - lerp(cy, H / 2, k)
        img = big.crop((int(tx), int(ty), int(tx) + W, int(ty) + H))
        d = ImageDraw.Draw(img)
        img = C.glitch(img, 0.6 * k)
        flash(img, 0.2 * k, (255, 0, 0))
    C.beams(img, T)
    M.title(img, 1 - seg(T, REVEAL - 0.5, REVEAL - 0.3))
    if T < REVEAL - 0.5:
        d.rectangle([W / 2 - 3, 300, W / 2 + 3, 905], fill=(255, 200, 30))
        d.ellipse([W / 2 - 9, 290, W / 2 + 9, 308], fill=(255, 200, 30))
    t_on = stamp_time()
    if t_on is not None:
        stamp(img, "AUSGEBROCHEN", W / 2, 1000, T - t_on, size=38)
    return img


def sc_reveal(T):
    fr = Frame("cell", zoom=lerp(1.12, 1.26, ease(seg(T, REVEAL, 11.96))), center=(540, 1010))
    pose = dict(la=(25, -152), ra=(25, -152), bob=math.sin(T * 4) * 0.8, blink=False)
    if T > 8.6:
        k = ease_out(seg(T, 8.6, 8.9))
        pose["ra"] = (lerp(25, 120, k), lerp(-152, -100, k))
        pose["mouth"] = "grin"
    fr.layer("broken")
    if T >= 11.0:
        flag_pop(fr.img, W / 2, 230, 130, T - 11.0)
    fr.add(ID_RED, pose, "out", tint=(1.0, 0.85, 0.85))
    fr.flush()
    img = fr.img
    C.beams(img, T)
    if T > 7.9:
        stamp(img, "ULTRA COOKED", W / 2, 1110, T - 7.98, size=62, angle=-7, dur=1.75)
    d = ImageDraw.Draw(img)
    k = min(1.0, (T - 9.76) / 0.12)
    if k > 0:
        fs_ = 84
        a, b = "ISLAM ", "DULATOV"
        while True:
            f = font("mont", fs_)
            wa, wb = d.textlength(a, font=f), d.textlength(b, font=f)
            if wa + wb < W - 60:
                break
            fs_ -= 3
        sc = 1 + 0.6 * (1 - k)
        x = W / 2 - (wa + wb) / 2
        y = 785
        lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ld = ImageDraw.Draw(lay)
        for s, col, xx in ((a, WHITE, x), (b, RED, x + wa)):
            ld.text((xx, y), s, font=f, fill=col, stroke_width=4, stroke_fill=(15, 0, 0))
        if sc > 1.001:
            lay = lay.resize((int(W * sc), int(H * sc)), Image.BICUBIC)
            cx, cy = W / 2 * sc, (y + 40) * sc
            lay = lay.crop((int(cx - W / 2), int(cy - y - 40), int(cx - W / 2) + W, int(cy - y - 40) + H))
        lay.putalpha(lay.split()[3].point(lambda v: int(v * k)))
        img.alpha_composite(lay)
    if T >= 11.0:
        fs = font("mont", 27)
        s1, s2 = "AUS ", "DEUTSCHLAND"
        w1, w2 = text_w(d, s1, fs, 6), text_w(d, s2, fs, 6)
        x = W / 2 - (w1 + w2) / 2
        draw_spaced(d, (x, 885), s1, fs, WHITE, 6, 2, (10, 0, 0))
        draw_spaced(d, (x + w1, 885), s2, fs, (250, 200, 20), 6, 2, (10, 0, 0))
    if T < REVEAL + 0.25:
        img = C.glitch(img, 1 - seg(T, REVEAL, REVEAL + 0.25))
        flash(img, 0.55 * (1 - seg(T, REVEAL, REVEAL + 0.25)), (255, 30, 30))
    return img


def sc_teaser(T):
    """Laufsteg kippt in den Käfig: „Versace-Model … Albtraum im Käfig“."""
    if T < 15.56:
        k = ease(seg(T, 11.96, 15.56))
        fr = Frame("runway", zoom=lerp(1.0, 1.3, k), center=(540, lerp(1000, 1150, k)))
        where = fr.mix_anchor("far", "mid", k)
        fr.add(ID["suit"], dict(walk=T * 1.4, blink=blink(T), mouth="flat", brows="normal", gaze=(0, 0)), where)
        fr.flush()
        img = fr.img
        camera_flashes(img, T, 600, 1300, 26, 61)
        img = C.gray(img, (1.0, 0.95, 0.9))
        if T >= 14.5:
            round_chip(img, "VERSACE-MODEL", T - 14.5, y=440, dur=1.1, col=WHITE)
        return img
    sh = shake_at(T, [15.7, 16.3, 16.9], 12)
    fr = C_ring("oct_empty", T, 15.56, 18.6, 1.15, 1.3, shake=sh)
    fight(fr, T, ID["mma"], VICT[2], hits_a=[15.7, 16.3, 16.9], tint=(1.0, 0.9, 0.9),
          extra_b=dict(blink=True, mouth="o", brows="sad") if T > 16.0 else None, extra_a=dict(mouth="teeth"))
    img = C.gray(fr.img, (1.05, 0.9, 0.85))
    flash(img, 0.12, (255, 0, 0))
    stamp(img, "???", W / 2, 620, T - 17.66, size=90, angle=-6)
    if T < 15.66:
        flash(img, 1 - seg(T, 15.56, 15.66), (255, 40, 40))
    return img


def sc_chechnya(T):
    pan = ease(seg(T, 18.6, 23.1))
    fr = Frame("dagestan", zoom=lerp(1.05, 1.2, pan), center=(lerp(540, 500, pan), lerp(980, 1080, pan)))
    walk = T >= 20.8
    off = (T - 20.8) * 0.55 if walk else 0.0
    pose = lambda s: dict(walk=T * 1.5 + s if walk else 0.0, blink=blink(T, s), gaze=(-1, 0) if walk else (0, 0))
    fr.add(FATHER, dict(pose(0), la=(25, -30), ra=(30, -20), props=("letter_L",) if False else ()),
           fr.anchor("C", 0.6 - off))
    fr.add(MOTHER, pose(1), fr.anchor("C", 1.15 - off))
    fr.add(KIDS[1], pose(2), fr.anchor("C", 0.0 - off))
    fr.add(KIDS[0], dict(pose(3), brows="angry"), fr.anchor("C", -0.45 - off))
    fr.add(KIDS[2], pose(4), fr.anchor("C", -0.85 - off))
    fr.flush(tint=(0.95, 0.98, 1.05))
    img = fr.img
    K.snowfall(img, T, 150, 60, 1)
    K.snowfall(img, T * 1.3, 40, 80, 2, big=True)
    if T < 20.3:
        stamp(img, "TSCHETSCHENIEN", W / 2, 640, T - 19.3, size=46, angle=-5, dur=1.4)
    if walk:
        round_chip(img, "FLUCHT", T - 20.8, y=440, dur=1.6, col=RED)
    if T >= 22.04:
        flag_pop(img, W / 2, 520, 220, T - 22.04)
    return img


def sc_koe(T):
    fr = Frame("koe", zoom=lerp(1.08, 1.2, ease(seg(T, 23.1, 27.72))), center=(540, 1040))
    fr.add(BROS[0], dict(blink=blink(T, 1), gaze=(1, 0), mouth="smile"), fr.anchor("C", -0.55))
    fr.add(ID["street"], dict(blink=blink(T), gaze=(1, 0) if T > 24.6 else (0, 0),
                              mouth="o" if 25.2 < T < 26.0 else "smile"), fr.anchor("C", 0.05))
    fr.add(BROS[1], dict(blink=blink(T, 2), gaze=(1, 0), mouth="smile"), fr.anchor("C", 0.62))
    if T >= 24.4:
        ax = slide_in(T, 24.4, 1.6, 0.5)
        fr.add(AGENT, dict(walk=T * 1.6 if T < 24.9 else 0.0, gaze=(-1, 0), blink=blink(T, 4), mouth="smile",
                           la=(30, -40), ra=(70, 20) if T > 25.2 else (20, -20)), fr.anchor("R", 0.15 + ax))
    fr.flush()
    img = fr.img
    if T < 24.6:
        stamp(img, "DÜSSELDORF", W / 2, 1060, T - 23.1, size=52, angle=-5, col=YEL, dur=1.3)
    if T >= 25.2:
        M.speech(img, 560, 520, "IHR SEID MODELS!", T - 25.2, size=36, tail=(1, 1), dur=2.4)
    if T >= 26.5:
        stamp(img, "ENTDECKT", W / 2, 1060, T - 26.46, size=52, angle=-6, col=(255, 140, 200))
    return img


def sc_milan(T):
    k = ease(seg(T, 27.72, 30.88))
    fr = Frame("runway", zoom=lerp(1.0, 1.45, k), center=(540, lerp(1050, 1250, k)))
    where = fr.mix_anchor("far", "C", ease(seg(T, 27.72, 30.6)))
    stop = T > 30.0
    sp = dict(walk=T * 1.5, blink=blink(T), mouth="flat", brows="angry", gaze=(0, 0))
    if stop:
        sp.update(walk=0.0, ra=(40, -110))
    fr.add(ID["suit"], sp, where)
    fr.flush()
    img = fr.img
    phone_lights(img, T, 820, 1280, 110, 71)
    camera_flashes(img, T, 700, 1250, 40, 63)
    if T >= 28.74:
        stamp(img, "MAILAND", W / 2, 470, T - 28.74, size=52, angle=-4, col=WHITE, dur=1.0)
    if T >= 29.76:
        stamp(img, "VERSACE", W / 2, 470, T - 29.76, size=72, angle=-6, col=GOLD)
    return img


def sc_choice(T):
    ax, ay, ppm = plate("spot").anc["C"]
    fr = Frame("spot", zoom=lerp(1.2, 1.4, ease(seg(T, 30.88, 34.56))), center=(ax, ay - 0.9 * ppm))
    fight_mode = T >= 33.3
    if not fight_mode:
        fr.add(ID["suit"], dict(blink=blink(T), mouth="smile", brows="normal", gaze=(0.3, 0),
                                la=(20, -20), ra=(150, -150)), "C")
    else:
        p = C.punch_pose(guard(T), "R", C.punch_k(T, [33.7, 34.1, 34.4], 0.16))
        p.update(mouth="teeth", brows="angry", blink=blink(T))
        fr.add(ID["mma"], p, "C")
    fr.flush()
    img = fr.img
    K.dust(img, T, W / 2, 0, 1000, 70)
    if T < 33.3:
        round_chip(img, "NUR GUT AUSSEHEN?", T - 31.84, y=440, dur=1.4, col=WHITE)
    if fight_mode:
        stamp(img, "KÄMPFEN", W / 2, 1060, T - 33.46, size=64, angle=-6)
        speedlines(img, T, 0.6 * (1 - seg(T, 33.3, 34.4)))
    if 33.3 <= T < 33.38:
        flash(img, 0.8, (255, 255, 255))
    return img


def sc_debut(T):
    hits_b = [37.9, 38.3, 38.7]
    down = T > 38.9
    fr = C_ring("oct_blue", T, 34.56, 40.0, 1.03, 1.12, shake=shake_at(T, hits_b, 12))
    fight(fr, T, ID["mma"], OPP19, hits_a=[36.4, 37.1], hits_b=hits_b, tint=(0.95, 0.97, 1.05), ref=True,
          down_a=down, extra_b=dict(mouth="grin") if down else None)
    img = fr.img
    phone_lights(img, T, 240, 600, 120, 81)
    if T < 36.0:
        M.big_year(img, "2019", T - 34.56)
    round_chip(img, "1. PROFIKAMPF", T - 36.0, y=440, dur=1.6, col=WHITE)
    if T >= 37.62:
        round_chip(img, "ANGEBLICH", T - 37.62, y=440, dur=1.0, col=YEL)
    stamp(img, "VERLOREN", W / 2, 1060, T - 38.94, size=64, angle=-6)
    if down:
        img = C.gray(img, (1.0, 0.95, 0.9)) if T > 39.3 else img
    return img


def sc_streak(T):
    hits = [40.9, 41.5, 42.1, 42.7, 43.3]
    idx = sum(1 for h in hits if T >= h - 0.45)
    fr = C_ring("oct_green", T, 40.0, 44.94, 1.03, 1.12, shake=shake_at(T, hits, 11))
    v = VICT[min(idx, len(hits) - 1) % 3]
    h = hits[min(idx, len(hits) - 1)]
    rot_b = fall_angle(T, h, side=-1, max_a=84, dur=0.25) if T >= h - 0.05 else 0
    fight(fr, T, ID["mma"], v, hits_a=[h - 0.12], tint=(0.95, 1.02, 0.95), rot_b=rot_b,
          dx_b=slide_in(T, h - 0.45, 2.4, 0.22) if idx > 0 else 0.0,
          extra_b=dict(blink=True, mouth="o") if T > h else None, extra_a=dict(mouth="teeth"))
    img = fr.img
    phone_lights(img, T, 240, 600, 140, 83)
    camera_flashes(img, T, 120, 520, 12, 41)
    wins = sum(1 for x in hits if T >= x)
    if wins:
        C.counter(img, "SIEGE IN FOLGE", min(12, 1 + int(seg(T, hits[0], hits[-1]) * 11)), T - hits[0])
    if T >= 43.68:
        round_chip(img, "RUNDE 1", T - 43.68, y=650, dur=1.3, col=RED)
    for x in hits:
        if x < T < x + 0.07:
            flash(img, 0.35)
    return img


def sc_dwcs(T):
    h = 48.8
    fr = C_ring("oct_empty", T, 44.94, 50.8, 1.03, 1.12, shake=shake_at(T, [h], 16))
    if T < 50.8:
        rot_b = fall_angle(T, h, side=-1, max_a=86, dur=0.3) if T >= h - 0.05 else 0
        fight(fr, T, ID["mma"], ANTUNES, hits_a=[47.9, h - 0.12], hits_b=[47.3], tint=(1.0, 0.98, 0.95), ref=True,
              rot_b=rot_b, extra_b=dict(blink=True, mouth="o") if T > h else None, extra_a=dict(mouth="teeth"))
    img = fr.img
    if T < 46.6:
        M.big_year(img, "2024", T - 44.94)
    name_plate(img, "DANA WHITE'S", "CONTENDER SERIES", T - 46.68, dur=1.9, size=50)
    stamp(img, "K.O.", W / 2, 1060, T - 48.8, size=90, angle=-6)
    if h < T < h + 0.08:
        flash(img, 0.6)
    return img


def sc_contract(T):
    ax, ay, ppm = plate("oct_empty").anc["C2"]
    fr = Frame("oct_empty", zoom=lerp(1.35, 1.45, seg(T, 50.8, 52.36)), center=(ax, ay - 0.85 * ppm))
    k = ease_out(seg(T, 50.85, 51.1))
    fr.add(ID["mma"], dict(la=(lerp(25, 150, k), 15), ra=(lerp(25, 150, k), 15), mouth="grin", blink=blink(T)), "C2")
    fr.flush()
    img = fr.img
    FM.contract(img, W / 2, 640, -5, T - 50.82)
    stamp(img, "UFC-VERTRAG", W / 2, 1060, T - 51.32, size=60, angle=-6, col=GOLD)
    confetti(img, T, 51.3, gold=True, n=70)
    return img


def sc_like(T):
    ax, ay, ppm = plate("oct_red").anc["C2"]
    fr = Frame("oct_red", zoom=lerp(1.4, 1.5, seg(T, 52.36, 55.64)), center=(ax, ay - 0.85 * ppm))
    fr.add(ID["mma"], dict(la=(30, -20), ra=(150, -160), gaze=(0.3, 0), mouth="smile", brows="raised",
                           blink=blink(T)), "C2")
    fr.flush(tint=(1.02, 0.97, 0.95))
    img = fr.img
    phone_lights(img, T, 200, 900, 220, 87)
    if T < 54.8:
        round_chip(img, "MODEL ODER KÄMPFER?", T - 52.36, y=440, dur=2.4, col=WHITE)
    FM.cta_like(img, T - 54.84, cy=620)
    return img


def sc_intro(T):
    k = ease(seg(T, 55.64, 63.66))
    fr = Frame("oct_red", zoom=lerp(1.15, 1.5, k), center=(540, lerp(1150, 1000, k)))
    fr.add(ID["mma"], dict(guard(T), gaze=(0, 0), blink=blink(T), brows="angry", mouth="flat"), "C2")
    fr.flush(tint=(1.02, 0.97, 0.95))
    img = fr.img
    phone_lights(img, T, 150, 650, 220, 89, burst=seg(T, 61.0, 62.0))
    camera_flashes(img, T, 120, 520, 14, 49)
    if T >= 58.48 and T < 60.28:
        M.big_year(img, "2025", T - 58.48)
    if T >= 60.28:
        stamp(img, "UFC 318", W / 2, 520, T - 60.28, size=80, angle=-5, col=WHITE, dur=1.9)
    if T >= 62.32:
        round_chip(img, "NEW ORLEANS", T - 62.32, y=440, dur=1.4, col=YEL)
    if T < 55.74:
        flash(img, 1 - seg(T, 55.64, 55.74))
    return img


def sc_fugitt(T):
    hook = 71.3
    hits_a = [70.1, hook]
    down = T > 72.84
    sh = shake_at(T, [hook], 22)
    slow = 71.0 < T < 72.8
    fr = C_ring("oct_red", T, 63.66, 77.24, 1.05, 1.16, shake=sh)
    if T < 72.84:
        rot_b = fall_angle(T, hook + 0.05, side=1, max_a=86, dur=0.7) if T > hook else 0
        ex_b = dict(mouth="grin" if T < 68.6 else "flat", brows="raised" if T < 68.6 else "angry")
        if T > hook:
            ex_b = dict(blink=True, mouth="o", brows="sad")
        fight(fr, T, FUGITT, ID["mma"], hits_a=[69.84], hits_b=hits_a, tint=(1.02, 0.97, 0.95), ref=True,
              rot_a=rot_b, extra_a=ex_b, extra_b=dict(mouth="teeth"))
    else:
        fr.add(FUGITT, dict(blink=True, mouth="o", brows="sad", la=(8, -10), ra=(8, -10)), fr.anchor("Lfar", 0.8),
               rot=86, shadow=False)
        k = ease_out(seg(T, 75.4, 75.8))
        fr.add(ID["mma"], dict(la=(lerp(30, 150, k), 15), ra=(lerp(30, 150, k), 15), mouth="teeth", brows="angry",
                               blink=blink(T)), fr.anchor("Rfar", -0.2))
        rp = dict(la=(90 + math.sin(T * 10) * 40, 0), ra=(90 - math.sin(T * 10) * 40, 0), mouth="open") \
            if T > 73.0 else None
        fr.add(C.REF, rp or dict(gaze=(-1, 0.5)), fr.anchor("C2", -0.15), z=0)
        fr.flush(tint=(1.02, 0.97, 0.95))
    img = fr.img
    phone_lights(img, T, 230, 600, 200, 91, burst=1.0 if T > 75.4 else 0.0)
    camera_flashes(img, T, 120, 520, 30 if T > 72.8 else 10, 53)
    name_plate(img, "ADAM", "FUGITT", T - 64.02, dur=1.4)
    round_chip(img, "DAS BIST DU", T - 64.6, y=440, dur=0.9, col=WHITE)
    laugh_chips(img, T, 65.6, 68.5)
    round_chip(img, "RUNDE 1", T - 68.64, y=440, dur=1.0)
    if slow:
        speedlines(img, T, 0.45)
        round_chip(img, "LINKER HAKEN", T - 71.24, y=440, dur=1.4, col=RED)
    if hook <= T < hook + 0.1:
        img = impact_frame(img, 1 - (T - hook) / 0.1)
    if down:
        stamp(img, "K.O.", W / 2, 620, T - 72.84, size=110, angle=-7, dur=0.9)
    if T >= 73.76:
        M.clock(img, "4:06", T - 73.76, y=330, col=RED)
    if T >= 75.84:
        stamp(img, "VORBEI", W / 2, 1060, T - 76.0, size=60, angle=-6, col=GOLD)
        confetti(img, T, 75.84, gold=True, n=70)
    return img


def sc_gq(T):
    fr = Frame("studio", zoom=lerp(1.05, 1.2, ease(seg(T, 77.24, 82.22))), center=(540, 1080))
    poses = [dict(la=(20, -20), ra=(150, -160)), dict(la=(95, -150), ra=(95, -150)), dict(la=(20, -30), ra=(20, -30))]
    pz = poses[int((T - 77.24) / 1.2) % 3]
    fr.add(ID["white"], dict(pz, gaze=(0, 0), blink=blink(T), mouth="flat", brows="angry"), "C")
    fr.flush()
    img = fr.img
    for k in range(10):
        tf = 77.6 + k * 0.45
        if tf <= T < tf + 0.06:
            flash(img, 0.7)
    round_chip(img, "2 TAGE SPÄTER", T - 77.24, y=440, dur=1.6, col=WHITE)
    if T >= 80.26:
        stamp(img, "FOTOSHOOTING", W / 2, 1060, T - 80.26, size=54, angle=-5, col=(255, 140, 200))
    if T >= 81.18:
        round_chip(img, "FÜR GQ", T - 81.18, y=440, dur=1.2, col=GOLD)
    return img


def sc_hospital(T):
    fr = Frame("hospital", zoom=lerp(1.05, 1.22, ease(seg(T, 82.22, 92.68))), center=(520, 1060))
    fr.add(ID["patient"], dict(blink=True if T < 89.0 else blink(T), mouth="frown", brows="sad", la=(8, -10),
                               ra=(8, -10)), fr.anchor("bed", 0.55, 0.0), rot=88, shadow=False, z=999)
    if T >= 88.6:
        fr.add(NURSE, dict(blink=blink(T, 3), gaze=(-1, 0), mouth="frown", la=(40, -60), ra=(40, -60)),
               fr.anchor("C", -1.05 + slide_in(T, 88.6, 1.2, 0.4)))
    fr.flush(tint=(0.9, 0.97, 1.05))
    img = fr.img
    ekg(img, T, 80, 300, 300, 90)
    if T >= 83.42:
        stamp(img, "JULI 2026", W / 2, 520, T - 83.42, size=56, angle=-4, col=WHITE, dur=2.6)
    if T >= 87.66:
        round_chip(img, "ABU DHABI", T - 87.66, y=440, dur=1.0, col=YEL)
    stamp(img, "KRANKENHAUS", W / 2, 1060, T - 88.68, size=52, angle=-5, dur=1.2)
    if T >= 89.92:
        round_chip(img, "INFEKTION", T - 89.92, y=440, dur=1.4, col=RED)
    stamp(img, "ABGESAGT", W / 2, 1060, T - 91.3, size=64, angle=-7)
    k = 1 - seg(T, 82.22, 83.4)
    K.vignette_close(img, k * 0.9)
    if T > 91.3:
        img = C.gray(img, (0.95, 1.0, 1.05))
    return img


def sc_riyadh(T):
    hit1, hit2 = 97.95, 99.9
    sh = shake_at(T, [hit1, hit2], 18)
    fr = C_ring("oct_gold", T, 92.68, 103.94, 1.03, 1.12, shake=sh)
    blood_amt = seg(T, 101.5, 103.0)
    if T < 101.54:
        rot_b = fall_angle(T, hit1, t_up=99.0, side=-1, max_a=80, dur=0.3) if hit1 <= T < 99.2 else 0
        rot_a = fall_angle(T, hit2, t_up=101.0, side=-1, max_a=80, dur=0.3) if hit2 <= T < 101.2 else 0
        fight(fr, T, ID["mma"], CHOKHELI, hits_a=[hit1 - 0.12, 96.8], hits_b=[hit2 - 0.12, 99.3], ref=True,
              tint=(1.03, 0.98, 0.9), rot_a=rot_a, rot_b=rot_b,
              extra_a=dict(blink=True, mouth="o") if hit2 <= T < 101.0 else dict(mouth="teeth"),
              extra_b=dict(blink=True, mouth="o") if hit1 <= T < 99.0 else None)
    else:
        hits = [101.8, 102.3, 102.8, 103.3]
        fight(fr, T, ID["mma"], CHOKHELI, hits_a=hits[::2], hits_b=hits[1::2], ref=True, tint=(1.03, 0.98, 0.9),
              extra_a=dict(brows="angry", mouth="teeth"), extra_b=dict(brows="sad", mouth="flat"))
    img = fr.img
    if T >= 101.54:
        face_blood(img, fr.anchor("Rfar"), CHOKHELI, blood_amt)
        face_blood(img, fr.anchor("Lfar"), ID["mma"], blood_amt * 0.6)
        bx, by, bp = fr.anchor("C2")
        blood(img, T, 102.62, bx + 60, by - 1.5 * bp, bp / 400, 22, 9)
    phone_lights(img, T, 240, 600, 180, 93)
    camera_flashes(img, T, 120, 520, 12, 57)
    if T < 94.9:
        M.big_year(img, "2026", T - 93.08)
    if T >= 94.92:
        round_chip(img, "RIAD", T - 94.92, y=440, dur=0.9, col=YEL)
    name_plate(img, "LEVAN", "CHOKHELI", T - 95.92, dur=1.4)
    if hit1 <= T < hit1 + 0.1:
        img = impact_frame(img, 1 - (T - hit1) / 0.1)
    if hit2 <= T < hit2 + 0.1:
        img = impact_frame(img, 1 - (T - hit2) / 0.1)
    if T >= 101.54:
        n = 1 + min(2, int(seg(T, 101.54, 102.4) * 3))
        round_chip(img, f"RUNDE {n}", 0.3, y=440, dur=5)
    if T >= 103.06:
        stamp(img, "BLUT", W / 2, 1060, T - 103.06, size=60, angle=-6, dur=0.85)
    return img


def sc_verdict(T):
    fr = C_ring("oct_gold", T, 103.94, 109.58, 1.1, 1.2)
    k = ease_out(seg(T, 105.7, 106.0))
    fr.add(ID["mma"], dict(la=(8, -10), ra=(8, -10), mouth="frown", brows="sad", gaze=(0.5, -0.5),
                           blink=blink(T)), fr.anchor("Lfar", 0.1))
    fr.add(CHOKHELI, dict(la=(8, -10), ra=(lerp(45, 160, k), 10), mouth="smile", gaze=(-0.5, 0)),
           fr.anchor("Rfar", -0.25))
    fr.add(C.REF, dict(la=(8, -10), ra=(lerp(45, 150, k), 0), mouth="flat"), fr.anchor("C2", 0.12), z=0)
    fr.flush(tint=(1.03, 0.98, 0.9))
    img = fr.img
    face_blood(img, fr.anchor("Rfar", -0.25), CHOKHELI, 1.0)
    phone_lights(img, T, 240, 600, 160, 95)
    if T < 105.6:
        scorecard(img, T - 104.0, cy=640)
        round_chip(img, "GETEILTE ENTSCHEIDUNG", T - 104.0, y=440, dur=1.6, col=WHITE)
    if T >= 105.7:
        stamp(img, "GEGEN IHN", W / 2, 620, T - 105.7, size=70, angle=-6, dur=1.0)
    if T >= 106.82:
        img = C.gray(img, (1.0, 0.95, 0.9))
        stamp(img, "1. UFC-NIEDERLAGE", W / 2, 1060, T - 107.48, size=50, angle=-6)
    return img


def sc_alone(T):
    ax, ay, ppm = plate("spot").anc["C"]
    fr = Frame("spot", zoom=lerp(1.15, 1.35, ease(seg(T, 109.58, 113.34))), center=(ax, ay - 0.9 * ppm))
    up = T >= 111.34
    if not up:
        fr.add(ID["mma"], dict(sit=True, head_dy=-1.5, gaze=(0, -1), brows="sad", mouth="flat", la=(10, -60),
                               ra=(10, -60), blink=blink(T)), "C")
    else:
        k = ease_out(seg(T, 111.34, 111.7))
        fr.add(ID["mma"], dict(guard(T), gaze=(0, 0), brows="angry", mouth="teeth", blink=blink(T),
                               ra=(lerp(25, 160, k), lerp(-152, 10, k))), "C")
    fr.flush(tint=(1.0, 0.95, 0.85))
    img = fr.img
    K.dust(img, T, W / 2, 0, 1000, 70)
    if not up:
        img = C.gray(img, (1.0, 0.95, 0.88))
        stamp(img, "ANGEZÄHLT", W / 2, 1060, T - 110.6, size=58, angle=-6)
    else:
        stamp(img, "NICHT FERTIG", W / 2, 1060, T - 111.96, size=60, angle=-6, col=GOLD)
        speedlines(img, T, 0.5 * (1 - seg(T, 111.34, 112.6)))
    return img


def sc_end(T):
    pos = N * 2 + TARGET - 6 + ease_out(seg(T, 113.34, 116.2), 2.5) * 6
    img = C.roulette_strip(T, pos)
    C.beams(img, T)
    M.title(img)
    flash(img, 0.45, (0, 0, 0))
    cta_end(img, T, 113.34, 114.72)
    if T < 113.44:
        flash(img, 1 - seg(T, 113.34, 113.44))
    if T > 119.2:
        flash(img, seg(T, 119.2, 119.6), (0, 0, 0))
    return img


SHOTS = [
    (0.0, "roulette", sc_roulette, None),
    (REVEAL, "reveal", sc_reveal, None),
    (11.96, "teaser", sc_teaser, None),
    (18.6, "chechnya", sc_chechnya, ("TSCHETSCHENIEN", "KINDHEIT")),
    (23.1, "koe", sc_koe, ("DÜSSELDORF · KÖNIGSALLEE", None)),
    (27.72, "milan", sc_milan, ("MAILAND", "FASHION WEEK")),
    (30.88, "choice", sc_choice, None),
    (34.56, "debut", sc_debut, ("2019", "PROFIDEBÜT")),
    (40.0, "streak", sc_streak, ("2019–2024", "SIEGESSERIE")),
    (44.94, "dwcs", sc_dwcs, ("LAS VEGAS · 2024", "CONTENDER SERIES")),
    (50.8, "contract", sc_contract, ("LAS VEGAS · 2024", "UFC-VERTRAG")),
    (52.36, "like", sc_like, None),
    (55.64, "intro", sc_intro, ("NEW ORLEANS · 19.07.2025", "UFC 318")),
    (63.66, "fugitt", sc_fugitt, ("NEW ORLEANS · 19.07.2025", "UFC 318")),
    (77.24, "gq", sc_gq, ("2 TAGE SPÄTER", "FOTOSHOOTING")),
    (82.22, "hospital", sc_hospital, ("ABU DHABI · JULI 2026", "KAMPF ABGESAGT")),
    (92.68, "riyadh", sc_riyadh, ("RIAD · 05.12.2026", "UFC SAUDI ARABIA")),
    (103.94, "verdict", sc_verdict, ("RIAD · 05.12.2026", "PUNKTENTSCHEIDUNG")),
    (109.58, "alone", sc_alone, None),
    (113.34, "end", sc_end, None),
]


def shot_at(T):
    cur = SHOTS[0]
    for s in SHOTS:
        if T >= s[0]:
            cur = s
    return cur


def header_for(name, T):
    if name == "hospital" and T < 83.4:
        return None
    for t0, n, fn, hd in SHOTS:
        if n == name:
            return hd
    return None


RED_WORDS = {"ausgebrochen", "du.", "cooked.", "deutschland.", "ende,", "versace-model", "albtraum", "käfig",
             "keiner.", "tschetschenien.", "flieht", "düsseldorf,", "agentin", "versace.", "kämpfen.", "verloren.",
             "zwölf", "siege", "ersten", "k.o.", "ufc-vertrag.", "like", "dran.", "318,", "fugitt.", "lachen",
             "linker", "haken", "liegst.", "vorbei.", "gq.", "dunkel.", "krankenhaus,", "infektion.", "abgesagt.",
             "chokheli.", "boden.", "runter.", "blut,", "ihn,", "niederlage", "angezählt.", "fertig.", "speicher",
             "video.", "freund,", "fresse"}
FIX = {"guckt.": "cooked.", "Dullatov": "Dulatov.", "Deutschland": "Deutschland.", "bleibt": "Bleib",
       "ihr": "dir", "Chechenien,": "Tschetschenien.", "Köhe": "Kö", "Fugit.": "Fugitt.", "Lewand": "Levan",
       "Chocheli.": "Chokheli.", "KO": "K.o.", "Linkerhaken": "Linker Haken", "Islam": "Islam"}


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
    for w in merged:
        s = FIX.get(w["w"], w["w"])
        if s == "Linker Haken":
            out.append({"w": "Linker", "t0": w["s"], "t1": (w["s"] + w["e"]) / 2, "red": True})
            out.append({"w": "Haken", "t0": (w["s"] + w["e"]) / 2, "t1": w["e"], "red": True})
            continue
        red = s.lower() in RED_WORDS or s.lower().rstrip(".,") in ("k.o", "ufc-vertrag")
        out.append({"w": s, "t0": w["s"], "t1": w["e"], "red": red})
    return out


# ------------------------------------------------------------------ Kamera
def build_cam():
    cam = fx.Cam(W, H)
    cam.punch(0.03, 0.22, 0.55)
    cam.shake(0.03, 10, 0.4)
    prev = None
    for i in range(int(SPIN_END * FPS) + 2):
        T = i / FPS
        cell = math.floor(roulette_pos(T) + 0.5)
        if prev is not None and cell != prev and T > 2.4:
            cam.punch(T, 0.025, 0.12)
        prev = cell

    def strip_blur(img, T):
        if T >= SPIN_END:
            return img
        v = (roulette_pos(T + 1 / FPS) - roulette_pos(T)) * 290
        return fx.motion_blur(img, min(55, v * 0.3), region=(300, 960)) if v > 6 else img
    cam.dyn.append(strip_blur)
    st = stamp_time()
    if st:
        cam.hit(st, 0.7)
    cam.zblur(REVEAL - 0.45, REVEAL, 0.35)
    cam.hit(REVEAL, 1.3)
    cam.pulse(REVEAL, a=0.5, dur=0.6)
    words = [w for g in GROUPS for w in g]
    for w in words:
        s = w["w"].lower()
        if s.startswith("bruder"):
            cam.hit(w["t0"], 0.6)
        elif s == "ultra":
            cam.hit(w["t0"], 1.4)
            cam.pulse(w["t0"], a=0.55, dur=0.7)
        elif s.startswith("cooked"):
            cam.hit(w["t0"], 0.9)
        elif s == "islam" and w["t0"] < 12:
            cam.hit(w["t0"], 1.0)
        elif w["red"] and w["t0"] > REVEAL:
            cam.punch(w["t0"], 0.035, 0.18)
    for t0, name, fn, hd in SHOTS:
        if t0 > REVEAL + 0.1 and name not in ("end",):
            cam.whip(t0, 70)
            cam.shake(t0, 8, 0.2)
    # Schläge und Schlüsselmomente
    for t, s in ((15.7, 0.6), (16.3, 0.6), (16.9, 0.8), (22.04, 0.5), (33.3, 1.0), (38.7, 0.8), (40.9, 0.5),
                 (41.5, 0.5), (42.1, 0.5), (42.7, 0.5), (43.3, 0.6), (48.8, 1.4), (51.32, 0.6), (60.28, 0.8),
                 (71.3, 1.8), (72.84, 1.0), (73.76, 0.6), (88.68, 0.8), (91.3, 0.9), (95.92, 0.5), (97.95, 1.4),
                 (99.9, 1.4), (105.7, 1.0), (107.48, 0.7), (111.34, 1.0)):
        cam.hit(t, s)
    for t in (48.8, 71.3, 97.95, 99.9):
        cam.pulse(t, a=0.45, dur=0.5)
    cam.zblur(70.9, 71.3, 0.18)   # Ansaugen vor dem Haken
    cam.punch(82.22, 0.15, 1.0)
    return cam


def render_frame(args):
    i, dst = args
    if os.path.exists(dst):
        return
    T = i / FPS
    t0, name, fn, _ = shot_at(T)
    img = fn(T)
    if img.mode != "RGBA":
        img = img.convert("RGBA")
    if name in ("roulette", "reveal"):
        r = random.Random(i)
        if r.random() < 0.08 or (1.92 <= T < 2.0) or (i in (2, 3)):
            C.lightning(img, i, r.uniform(0.6, 1.0))
            flash(img, 0.12, (255, 60, 60))
    img = CAM.apply(img, T)
    hd = header_for(name, T)
    if hd:
        header(img, *hd)
    if name == "roulette":
        C.captions(img, GROUPS, T, y=1090, size=58)
    elif name == "reveal":
        C.captions(img, GROUPS, T, y=960, size=58)
    elif name in ("end", "like"):
        C.captions(img, GROUPS, T, y=1060, size=60)
    else:
        C.captions(img, GROUPS, T)
    warm = 0.6 if name in ("roulette", "reveal", "teaser") else (0.3 if name in ("chechnya", "hospital") else 1.0)
    out = C.grade(img, i, warm=warm)
    out.save(dst, compress_level=1)


def init(work):
    global GROUPS, CAM
    C.WORK = work
    GROUPS = C.caption_groups(load_words())
    CAM = build_cam()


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
    todo = [(i, os.path.join(dst, f"f{i:05d}.png")) for i in fl]
    with Pool(jobs, initializer=init, initargs=(work,)) as p:
        p.map(render_frame, todo, chunksize=4)
    print(f"{len(todo)} Frames")


if __name__ == "__main__":
    main()
