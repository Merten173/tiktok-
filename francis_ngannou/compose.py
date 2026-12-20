"""Komponiert alle Frames für „UFC Roulette – Francis Ngannou“ (2,5D-Look, virale Schnitte).

  python compose.py <work> <outframes> [--range a b] [--frames t1,t2,...] [--jobs N]

Gleiche Bausteine wie das Makhachev-Video (Dulatov-Effekte D, Mayweather FM, Khabib K, McGregor M,
Joshua C). Neu: Sandmine, Sahara, Boot auf dem Meer mit Versuchszähler, Parkhaus, Schlagkraft-
Messung, Stipe Miocic aus der Du-Sicht, Boxkämpfe gegen Fury und Joshua, PFL- und 2026-Comeback.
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


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


D = _load("idcompose", os.path.join(ROOT, "islam_dulatov", "compose.py"))
fx = D.fx
FM, K, M, C, P = D.FM, D.K, D.M, D.C, D.P
import fighters as F  # noqa: E402

W, H, FPS = C.W, C.H, C.FPS
RED, YEL, WHITE, GOLD = C.RED, C.YEL, C.WHITE, C.GOLD
TOTAL = 96.0
Frame, plate, flash, glow_spot = C.Frame, C.plate, C.flash, C.glow_spot
seg, ease, ease_out, lerp, clamp = C.seg, C.ease, C.ease_out, C.lerp, C.clamp
font, text_w, draw_spaced = C.font, C.text_w, C.draw_spaced
stamp, name_plate, round_chip, fact_box = C.stamp, C.name_plate, C.round_chip, C.fact_box
blink, guard, slide_in, shake_at, fall_angle = C.blink, C.guard, C.slide_in, C.shake_at, C.fall_angle
camera_flashes, confetti, fight = C.camera_flashes, C.confetti, C.fight
phone_lights, C_ring, impact_frame, speedlines = FM.phone_lights, D.C_ring, D.impact_frame, D.speedlines
C.REF = F.REF_UFC
GROUPS = None
CAM = None

# ------------------------------------------------------------------ Figuren
NG_SKIN = (70, 44, 32)
NG_BASE = dict(skin=NG_SKIN, hair="buzz", hair_col=(30, 20, 15), beard="stubble", beard_col=(20, 14, 10),
               height=1.93, build=1.3, mouth="flat", brows="angry", name="ngannou")
NG = F.mma(**NG_BASE, bottom_col=(20, 20, 24), band_col=(200, 30, 30))
NG_PFL = F.mma(**dict(NG_BASE, name="ng_pfl"), bottom_col=(245, 245, 245), band_col=(30, 30, 34))
NG_BOX = P.aj("pro", **dict(NG_BASE, name="ng_box"), bottom_col=(20, 20, 24), gloves=(20, 20, 24),
              boots=(20, 20, 24), shoes=(20, 20, 24), band_col=GOLD)
NG_RED = P.spec(**dict(NG_BASE, name="ng_red", top="tracksuit", top_col=(120, 122, 128), top_col2=(150, 152, 158),
                       bottom="pants", bottom_col=(105, 107, 112), shoes=(30, 30, 32), eyes="red"))
NG_JAIL = P.spec(**dict(NG_BASE, name="ng_jail", top="tracksuit", top_col=(190, 110, 40), top_col2=(210, 130, 60),
                        bottom="pants", bottom_col=(190, 110, 40), shoes=(30, 30, 32), brows="sad"))
NG_KID = P.spec(**dict(NG_BASE, name="ng_kid", beard=None, height=1.32, build=0.78, top="tshirt",
                       top_col=(170, 150, 110), sleeve="short", bottom="shorts", bottom_col=(70, 60, 50),
                       shoes=NG_SKIN, brows="sad", mouth="flat"))
NG_WALK = P.spec(**dict(NG_BASE, name="ng_walk", top="tshirt", top_col=(110, 120, 80), sleeve="short",
                        bottom="pants", bottom_col=(70, 64, 56), shoes=(60, 50, 40), brows="normal"))
NG_HOOD = P.spec(**dict(NG_BASE, name="ng_hood", top="hoodie", top_col=(60, 62, 70), bottom="pants",
                        bottom_col=(40, 44, 60), shoes=(200, 200, 200), brows="sad"))
NG_GYM = P.spec(**dict(NG_BASE, name="ng_gym", top="tank", top_col=(240, 240, 240), bottom="shorts",
                       bottom_col=(30, 30, 35), band_col=(30, 30, 35), gloves=(200, 25, 25), shoes=(30, 30, 32)))
NG_SUIT = P.spec(**dict(NG_BASE, name="ng_suit", top="suit", top_col=(22, 22, 26), bottom="pants",
                        bottom_col=(22, 22, 26), shoes=(15, 15, 15), brows="sad", mouth="frown"))
STIPE = F.mma(skin=P.SKIN["pale"], hair="buzz", hair_col=(70, 52, 38), beard="stubble", beard_col=(80, 58, 40),
              height=1.93, build=1.15, bottom_col=(30, 40, 110), band_col=(240, 240, 240), name="stipe")
FURY = P.fury()
AJ = P.aj("pro")
FERREIRA = F.mma(skin=P.SKIN["brown"], hair="buzz", hair_col=(20, 16, 14), beard="stubble", height=2.03, build=1.1,
                 bottom_col=(30, 90, 200), band_col=(240, 240, 240), name="ferreira")
LINS = F.mma(skin=P.SKIN["tan"], hair="buzz", hair_col=(25, 20, 16), beard="full", beard_col=(30, 24, 20),
             height=1.92, build=1.15, bottom_col=(245, 245, 245), band_col=(30, 120, 60), name="lins")
VICT = [F.mma(skin=P.SKIN[sk], hair=hs, hair_col=(40, 30, 22), beard=bd, bottom_col=c, band_col=(240, 240, 240),
              height=1.9, build=1.15, name=f"v{i}")
        for i, (sk, hs, bd, c) in enumerate((("light", "short", None, (30, 70, 200)),
                                             ("brown", "buzz", "stubble", (200, 30, 30))))]

# ------------------------------------------------------------------ Roulette
_order = [0, 3, 6, 1, 8, 2, 10, 4, 12, "NG", 5, 7, 9, 11]
_figs = F.roulette_fighters()
C.CELLS = [("NGANNOU", None) if o == "NG" else _figs[o] for o in _order]
C.N = len(C.CELLS)
N = C.N
TARGET = _order.index("NG")
SPIN_END = 4.4
REVEAL = 6.1
D.N, D.TARGET, D.SPIN_END, D.REVEAL = N, TARGET, SPIN_END, REVEAL


def roulette_pos(T):
    return ease_out(seg(T, 0.0, SPIN_END), 3.2) * (N + TARGET)


D.roulette_pos = roulette_pos


def header(img, sub, chip=None):
    C.pill(img, W / 2, 178, "UFC ROULETTE · NGANNOU", 21)
    if sub:
        C.pill(img, W / 2, 218, sub, 19, dot=True)
    if chip:
        C.pill(img, W / 2, 258, chip, 15, fill=(10, 10, 10), outline=(200, 110, 45))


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


D.stamp_time = stamp_time


# ------------------------------------------------------------------ Details
def boat(img, x, y, w, T):
    """Kleines Holzboot vor der Figur (x, y = Wasserlinie Mitte)."""
    d = ImageDraw.Draw(img)
    bob = math.sin(T * 3.2) * w * 0.02
    tilt = math.sin(T * 2.1) * w * 0.03
    y += bob
    pts = [(x - w / 2, y - w * 0.14 - tilt), (x + w / 2, y - w * 0.14 + tilt), (x + w * 0.38, y + w * 0.06),
           (x - w * 0.38, y + w * 0.06)]
    d.polygon(pts, fill=(96, 58, 30), outline=P.OUT)
    d.line([pts[0], pts[1]], fill=(150, 98, 52), width=max(3, int(w * 0.025)))
    d.line([(x - w * 0.44, y - w * 0.06), (x + w * 0.44, y - w * 0.06)], fill=(70, 40, 20), width=3)
    for k in range(6):
        xx = x - w * 0.7 + k * w * 0.28 + math.sin(T * 2 + k) * 10
        d.arc([xx - 40, y + w * 0.03, xx + 40, y + w * 0.12], 200, 340, fill=(160, 190, 230), width=3)


def candle(img, x, y, s, T, seed=0):
    d = ImageDraw.Draw(img)
    d.rectangle([x - 7 * s, y - 34 * s, x + 7 * s, y], fill=(240, 232, 210), outline=P.OUT)
    fl = 1 + 0.15 * math.sin(T * 13 + seed * 2.1)
    glow_spot(img, x, y - 44 * s, 70 * s, (255, 190, 90), 0.35)
    d = ImageDraw.Draw(img)
    d.ellipse([x - 5 * s, y - 52 * s * fl, x + 5 * s, y - 36 * s], fill=(255, 210, 90))


def pad(img, x, y, s, hit):
    """Schlagkraft-Messgerät: Polster auf Ständer mit Anzeige."""
    d = ImageDraw.Draw(img)
    d.rectangle([x - 6 * s, y - 210 * s, x + 6 * s, y], fill=(60, 60, 66), outline=P.OUT)
    d.rectangle([x - 50 * s, y - 8 * s, x + 50 * s, y], fill=(60, 60, 66), outline=P.OUT)
    sq = 1 - 0.25 * hit
    d.rounded_rectangle([x - 46 * s * sq, y - 300 * s, x + 30 * s, y - 180 * s], radius=int(14 * s),
                        fill=(200, 30, 30), outline=P.OUT, width=4)
    d.rectangle([x - 20 * s, y - 330 * s, x + 46 * s, y - 302 * s], fill=(20, 20, 24), outline=P.OUT)
    d.rectangle([x - 16 * s, y - 326 * s, x + 42 * s, y - 306 * s], fill=(40, 255, 120) if hit > 0 else (20, 90, 50))


def meter(img, T, t0, t1, y=330):
    if T < t0:
        return
    v = int(seg(T, t0, t1) ** 0.6 * 129161)
    s = f"{v:,}".replace(",", ".")
    C.counter(img, "SCHLAGKRAFT · EINHEITEN", s, T - t0, y0=y)


def year(img, s, T, t0, dur=1.3):
    if t0 <= T < t0 + dur:
        M.big_year(img, s, T - t0)


# ------------------------------------------------------------------ Szenen
def sc_roulette(T):
    return D.sc_roulette(T)


def sc_reveal(T):
    fr = Frame("cell", zoom=lerp(1.12, 1.26, ease(seg(T, REVEAL, 13.9))), center=(540, 1010))
    pose = dict(la=(25, -152), ra=(25, -152), bob=math.sin(T * 4) * 0.8, blink=False)
    if T > 8.6:
        k = ease_out(seg(T, 8.6, 8.9))
        pose["ra"] = (lerp(25, 120, k), lerp(-152, -100, k))
        pose["mouth"] = "teeth"
    fr.layer("broken")
    fr.add(NG_RED, pose, "out", tint=(1.0, 0.85, 0.85))
    fr.flush()
    img = fr.img
    C.beams(img, T)
    if T > 8.6:
        stamp(img, "MAXIMAL FRITTIERT", W / 2, 1110, T - 8.7, size=56, angle=-7, dur=1.8)
    d = ImageDraw.Draw(img)
    k = min(1.0, (T - 10.7) / 0.12)
    if k > 0:
        fs_ = 84
        a, b = "FRANCIS ", "NGANNOU"
        while True:
            f = font("mont", fs_)
            wa, wb = d.textlength(a, font=f), d.textlength(b, font=f)
            if wa + wb < W - 60:
                break
            fs_ -= 3
        x = W / 2 - (wa + wb) / 2
        y = 785
        lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ld = ImageDraw.Draw(lay)
        for s, col, xx in ((a, WHITE, x), (b, RED, x + wa)):
            ld.text((xx, y), s, font=f, fill=col, stroke_width=4, stroke_fill=(15, 0, 0))
        sc = 1 + 0.6 * (1 - k)
        if sc > 1.001:
            lay = lay.resize((int(W * sc), int(H * sc)), Image.BICUBIC)
            cx, cy = W / 2 * sc, (y + 40) * sc
            lay = lay.crop((int(cx - W / 2), int(cy - y - 40), int(cx - W / 2) + W, int(cy - y - 40) + H))
        lay.putalpha(lay.split()[3].point(lambda v: int(v * k)))
        img.alpha_composite(lay)
    if T >= 12.4:
        fs = font("mont", 27)
        s1, s2 = "THE ", "PREDATOR"
        w1, w2 = text_w(d, s1, fs, 6), text_w(d, s2, fs, 6)
        x = W / 2 - (w1 + w2) / 2
        draw_spaced(d, (x, 885), s1, fs, WHITE, 6, 2, (10, 0, 0))
        draw_spaced(d, (x + w1, 885), s2, fs, (255, 190, 60), 6, 2, (10, 0, 0))
    if T < REVEAL + 0.25:
        img = C.glitch(img, 1 - seg(T, REVEAL, REVEAL + 0.25))
        flash(img, 0.55 * (1 - seg(T, REVEAL, REVEAL + 0.25)), (255, 30, 30))
    return img


def sc_teaser(T):
    """Bleib bis zum Ende: Er hängt an den Gitterstäben, Gefängnisse."""
    fr = Frame("cell", zoom=lerp(1.35, 1.6, ease(seg(T, 13.92, 17.74))), center=(540, 1000))
    pose = dict(la=(120, -60), ra=(120, -60), blink=blink(T), mouth="flat", brows="angry", gaze=(0, 0))
    fr.add(NG_RED, pose, "in", tint=(1.1, 1.05, 1.05))
    fr.flush()
    fr.layer("bars")
    img = fr.img
    flash(img, 0.18, (20, 40, 90))
    if T >= 13.92:
        round_chip(img, "BLEIB BIS ZUM ENDE", T - 13.92, y=440, dur=1.4, col=WHITE)
    stamp(img, "GEFÄNGNISSE", W / 2, 1080, T - 16.52, size=64, angle=-6)
    return img


def sc_mine(T):
    t0, t1 = 17.74, 23.74
    pan = ease(seg(T, t0, t1))
    fr = Frame("sandmine", zoom=lerp(1.35, 1.55, pan), center=(lerp(520, 580, pan), lerp(1250, 1300, pan)))
    dig = (T * 1.4) % 1.0
    k = math.sin(dig * math.pi)
    pose = dict(la=(lerp(25, 60, k), -15), ra=(lerp(25, 60, k), -15), head_dy=int(-3 * k), blink=blink(T),
                mouth="frown", brows="sad", gaze=(1, 0.6))
    fr.add(NG_KID, pose, "C")
    hands = fr.flush(tint=(1.05, 0.98, 0.9))
    img = fr.img
    x, y, ppm = fr.anchor("C")
    h = NG_KID["height"] * ppm
    hd = hands.get("ng_kid", {})
    hx, hy = hd.get("R", (x + h * 0.2, y - h * 0.5))
    ex, ey = hx + h * 0.32, y - h * lerp(0.02, 0.18, k)
    sx, sy = hx - (ex - hx) * 0.35, hy - (ey - hy) * 0.35
    d = ImageDraw.Draw(img)
    d.line([(sx, sy), (ex, ey)], fill=P.OUT, width=int(h * 0.04))
    d.line([(sx, sy), (ex, ey)], fill=(150, 100, 50), width=int(h * 0.025))
    d.polygon([(ex - h * 0.06, ey), (ex + h * 0.06, ey), (ex + h * 0.05, ey + h * 0.11), (ex - h * 0.05, ey + h * 0.11)],
              fill=(140, 140, 146), outline=P.OUT)
    if dig > 0.8:
        K.dust(img, T, ex, ey - 120, ey + 40, 14, seed=int(T * 1.4))
    if T < 19.6:
        stamp(img, "KAMERUN", W / 2, 620, T - t0, size=72, angle=-5, col=WHITE, dur=1.8)
    if T >= 19.74:
        round_chip(img, "DORF: BATIÉ", T - 19.74, y=440, dur=1.0, col=WHITE)
    if T >= 20.92:
        round_chip(img, "10 JAHRE ALT", T - 20.92, y=440, dur=1.6, col=YEL)
    stamp(img, "SANDMINE", W / 2, 1080, T - 22.66, size=66, angle=-6, col=GOLD)
    return img


def sc_sahara(T):
    t0, t1 = 23.74, 27.48
    k = seg(T, t0, t1)
    fr = Frame("sahara", zoom=lerp(1.1, 1.22, ease(k)), center=(lerp(560, 520, k), 1120))
    walk = T * 1.5
    fr.add(NG_WALK, dict(walk=walk, blink=blink(T), gaze=(1, 0), mouth="flat", brows="normal"),
           fr.anchor("C", lerp(-0.9, 0.9, k)), scale=0.62)
    fr.flush(tint=(1.08, 0.92, 0.8))
    img = fr.img
    K.dust(img, T, W / 2, 600, 1300, 40, seed=3)
    if T >= 23.9:
        round_chip(img, "26 JAHRE ALT", T - 23.9, y=440, dur=1.2, col=WHITE)
    if T >= 25.96:
        round_chip(img, "ZU FUSS", T - 25.96, y=440, dur=1.0, col=YEL)
    stamp(img, "SAHARA", W / 2, 620, T - 27.0, size=80, angle=-5, col=GOLD, dur=0.6)
    return img


def sc_sea(T):
    t0, t1 = 27.48, 30.66
    fr = Frame("sea", zoom=lerp(1.2, 1.35, ease(seg(T, t0, t1))), center=(540, 1150))
    x, y, ppm = fr.anchor("C")
    bob = math.sin(T * 3.2) * ppm * 0.03
    fr.add(NG_HOOD, dict(sit=True, blink=blink(T), gaze=(1, -0.2), mouth="flat", brows="sad", la=(20, -60),
                         ra=(20, -60)), (x, y - ppm * 0.28 + bob, ppm * 0.7), shadow=False)
    fr.flush(tint=(0.85, 0.9, 1.1))
    img = fr.img
    boat(img, x, y - ppm * 0.1, ppm * 1.15, T)
    n = 1 + min(6, int(seg(T, 28.0, 29.6) * 7))
    if T >= 27.48:
        C.counter(img, "VERSUCHE ÜBERS MEER", n, T - 27.48, y0=330)
    if T >= 29.78:
        stamp(img, "SPANIEN", W / 2, 1080, T - 29.78, size=70, angle=-6, col=WHITE, dur=0.85)
    return img


def sc_jail(T):
    t0, t1 = 30.66, 33.66
    fr = Frame("cell", zoom=lerp(1.5, 1.3, ease(seg(T, t0, t1))), center=(560, 1000))
    fr.add(NG_JAIL, dict(blink=blink(T), mouth="frown", brows="sad", gaze=(0, 0.6), la=(120, -60),
                         ra=(120, -60)), fr.anchor("in", 0.1, 0))
    fr.flush()
    fr.layer("bars")
    img = fr.img
    flash(img, 0.12, (60, 40, 10))
    round_chip(img, "SPANIEN", T - t0, y=440, dur=1.5, col=WHITE)
    if T >= 32.38:
        n = 1 + int(seg(T, 32.38, 33.4) * 59)
        M.clock(img, f"TAG {n}", min(T - 32.38, 0.3), y=330, col=RED)
        stamp(img, "2 MONATE", W / 2, 1080, T - 32.68, size=64, angle=-6)
    return img


def eiffel(img, x, y, s):
    d = ImageDraw.Draw(img)
    c = (30, 30, 40)
    d.polygon([(x - 60 * s, y), (x - 8 * s, y - 260 * s), (x + 8 * s, y - 260 * s), (x + 60 * s, y)], fill=c)
    d.polygon([(x - 30 * s, y), (x, y - 60 * s), (x + 30 * s, y)], fill=(18, 22, 40))
    d.rectangle([x - 40 * s, y - 120 * s, x + 40 * s, y - 108 * s], fill=c)
    d.line([(x, y - 260 * s), (x, y - 300 * s)], fill=c, width=int(4 * s))
    glow_spot(img, x, y - 300 * s, 30 * s, (255, 220, 140), 0.6)


def sc_paris(T):
    t0 = 33.66
    if T < 35.3:
        # Nachthimmel mit Eiffelturm-Silhouette über dem Parkhaus
        fr = Frame("parkhaus", zoom=1.12, center=(540, 900))
        img = fr.img
        sky = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        sd = ImageDraw.Draw(sky)
        for yy in range(H):
            q = yy / H
            sd.line([(0, yy), (W, yy)], fill=(int(lerp(10, 60, q)), int(lerp(14, 40, q)), int(lerp(40, 70, q)), 255))
        img = sky
        eiffel(img, W / 2, 1150, 2.6 * (1 + 0.04 * seg(T, t0, 35.3)))
        d = ImageDraw.Draw(img)
        d.rectangle([0, 1150, W, H], fill=(20, 20, 28))
        for k in range(14):
            r_ = random.Random(k)
            x = r_.uniform(0, W)
            hh = r_.uniform(80, 220)
            d.rectangle([x - 40, 1150 - hh, x + 40, 1150], fill=(28, 28, 40))
            for j in range(3):
                d.rectangle([x - 20, 1150 - hh + 20 + j * 40, x - 6, 1150 - hh + 34 + j * 40], fill=(255, 210, 120))
        stamp(img, "PARIS", W / 2, 620, T - 34.34, size=96, angle=-5, col=WHITE, dur=1.0)
        return img
    lying = T >= 37.64
    fr = Frame("parkhaus", zoom=1.15 if lying else lerp(1.2, 1.4, ease(seg(T, 35.3, 37.6))), center=(560, 1240))
    if lying:
        fr.add(NG_HOOD, dict(blink=True, mouth="flat", brows="sad", la=(10, -20), ra=(10, -20)),
               fr.anchor("C", -0.7, 0.05), rot=-88, shadow=False, scale=0.62)
    else:
        fr.add(NG_HOOD, dict(blink=blink(T), mouth="frown", brows="sad", gaze=(-1, 0.3), la=(15, -30), ra=(15, -30)),
               fr.anchor("C"))
    fr.flush(tint=(0.85, 0.95, 1.05))
    img = fr.img
    if T >= 35.3:
        round_chip(img, "KEIN GELD", T - 35.3, y=440, dur=1.1, col=WHITE)
    if T >= 36.46:
        round_chip(img, "KEINE WOHNUNG", T - 36.46, y=440, dur=1.1, col=YEL)
    if lying:
        stamp(img, "SCHLÄFT IM PARKHAUS", W / 2, 1080, T - 38.42, size=50, angle=-6, col=WHITE)
        d = ImageDraw.Draw(img)
        x, y, ppm = fr.anchor("C", 0.2)
        for i in range(3):
            a = (T * 0.8 + i * 0.33) % 1
            d.text((x + 40 + a * 120, y - 260 - a * 160), "Z", font=font("anton", int(40 + a * 30)),
                   fill=(255, 255, 255, int(255 * (1 - a))), stroke_width=3, stroke_fill=(0, 0, 0))
    return img


def sc_gym(T):
    t0, t1 = 39.44, 41.2
    fr = Frame("gym_ng", zoom=lerp(1.12, 1.22, ease(seg(T, t0, t1))), center=(640, 1100))
    hits = [40.1, 40.4, 40.7, 41.0]
    kp = C.punch_pose(guard(T), "R" if int(T * 3.3) % 2 else "L", C.punch_k(T, hits, 0.14))
    kp.update(gaze=(1, 0), mouth="teeth", brows="angry")
    hit_any = any(h <= T < h + 0.15 for h in hits)
    fr.layer("bag", rot=4 if hit_any else 0, pivot="bagpivot")
    fr.add(NG_GYM, kp, fr.anchor("aj", -0.4))
    fr.flush(tint=(1.0, 0.95, 0.88))
    img = fr.img
    round_chip(img, "ER FINDET EIN GYM", T - t0, y=440, dur=1.6, col=YEL)
    return img


def sc_punch(T):
    t0, t1 = 41.2, 46.44
    hit = 43.68
    fr = Frame("studio", zoom=lerp(1.12, 1.28, ease(seg(T, t0, t1))), center=(560, 1060),
               shake=(14 * math.sin(T * 50), 0) if hit <= T < hit + 0.3 else (0, 0))
    k = C.punch_k(T, [hit, 42.4], 0.22)
    kp = C.punch_pose(guard(T), "R", k)
    kp.update(gaze=(1, 0), mouth="teeth" if T > 42.3 else "flat", brows="angry")
    fr.add(NG, kp, fr.anchor("C", -0.45))
    fr.flush()
    img = fr.img
    x, y, ppm = fr.anchor("C", 0.42)
    pad(img, x, y, ppm / 360, 1.0 if hit <= T < hit + 0.25 else (0.5 if 42.4 <= T < 42.6 else 0))
    if hit <= T < hit + 0.1:
        img = impact_frame(img, 1 - (T - hit) / 0.1)
    round_chip(img, "UFC MISST SEINEN SCHLAG", T - t0, y=440, dur=2.2, col=WHITE)
    meter(img, T, hit, hit + 0.9, y=330)
    if T >= 44.44:
        fact_box(img, "WELTREKORD", "HÄRTESTER SCHLAG\nDER JE GEMESSEN WURDE", T - 44.44, cy=1080)
    return img


def sc_like(T):
    ax, ay, ppm = plate("oct_vegas").anc["C2"]
    fr = Frame("oct_vegas", zoom=lerp(1.4, 1.5, seg(T, 46.44, 49.62)), center=(ax, ay - 0.85 * ppm))
    fr.add(NG, dict(la=(150, 15), ra=(150, 15), props=("beltup",), mouth="teeth", blink=blink(T)), "C2")
    fr.flush()
    img = fr.img
    confetti(img, T, 46.0, gold=True, n=60)
    if T < 48.3:
        round_chip(img, "WER SCHLÄGT HÄRTER?", T - 46.6, y=440, dur=1.6, col=WHITE)
    FM.cta_like(img, T - 48.4, cy=620)
    return img


def sc_stipe_intro(T):
    ax, ay, ppm = plate("oct_vegas").anc["Lfar"]
    k = ease(seg(T, 49.62, 54.6))
    fr = Frame("oct_vegas", zoom=lerp(1.5, 1.32, k), center=(ax + 40, ay - 0.7 * ppm))
    belt = T >= 53.5
    pose = dict(guard(T), gaze=(1, 0), blink=blink(T), brows="angry", mouth="flat")
    if belt:
        kk = ease_out(seg(T, 53.5, 53.8))
        pose.update(la=(lerp(25, 150, kk), 15), ra=(lerp(25, 150, kk), 15), props=("beltup",), mouth="grin")
    fr.add(STIPE, pose, "Lfar")
    fr.flush()
    img = fr.img
    round_chip(img, "DAS BIST DU", T - 50.0, y=440, dur=1.2, col=WHITE)
    name_plate(img, "STIPE", "MIOCIC", T - 52.14, dur=1.3, size=64)
    if belt:
        stamp(img, "CHAMPION", W / 2, 1080, T - 53.56, size=64, angle=-6, col=GOLD)
    if T < 49.72:
        flash(img, 1 - seg(T, 49.62, 49.72))
    return img


def sc_flashback(T):
    fr = C_ring("oct_vegas", T, 54.6, 56.92, 1.14, 1.22)
    if T < 56.0:
        fight(fr, T, STIPE, NG, hits_a=[54.9, 55.5], hits_b=[55.2], ref=True)
    else:
        k = ease_out(seg(T, 56.0, 56.3))
        fr.add(STIPE, dict(la=(8, -10), ra=(lerp(45, 160, k), 10), mouth="smile", gaze=(0.5, 0)),
               fr.anchor("Lfar", -0.15))
        fr.add(NG, dict(la=(8, -10), ra=(8, -10), mouth="frown", brows="sad", gaze=(-0.5, -0.5), blink=blink(T)),
               fr.anchor("Rfar", 0.2))
        fr.add(C.REF, dict(la=(8, -10), ra=(lerp(45, 150, k), 0), mouth="flat"), fr.anchor("C2", 0.12), z=0)
        fr.flush()
    img = C.gray(fr.img, (1.0, 0.97, 0.92))
    if T < 55.8:
        stamp(img, "JANUAR 2018", W / 2, 520, T - 54.6, size=56, angle=-4, col=WHITE, dur=1.2)
    if T >= 56.0:
        round_chip(img, "DU GEWINNST NACH PUNKTEN", T - 56.0, y=440, dur=1.0, col=WHITE)
    return img


def sc_fight(T):
    t0, t1 = 56.92, 68.52
    hook = 62.4
    fall = 64.9
    fr = C_ring("oct_vegas", T, t0, t1, 1.14, 1.3, shake=shake_at(T, [hook, fall], 22))
    slow = 62.0 < T < 62.9
    if T < hook:
        fight(fr, T, NG, STIPE, hits_a=[60.1, 61.2], hits_b=[59.6, 60.7, 61.7], ref=True)
    elif T < 67.0:
        wob = math.sin(T * 9) * 6
        rot_b = fall_angle(T, fall, side=-1, max_a=86, dur=0.45) if T >= fall else wob
        ex_b = dict(blink=True, mouth="o", brows="sad") if T > hook else None
        fight(fr, T, NG, STIPE, hits_a=[hook - 0.12], rot_b=rot_b, extra_a=dict(mouth="teeth"), extra_b=ex_b,
              ref=True, ref_pose=dict(la=(90 + math.sin(T * 10) * 40, 0), ra=(90 - math.sin(T * 10) * 40, 0),
                                      mouth="open") if T > fall + 0.4 else None,
              ref_where=fr.anchor("C2", 0.4) if T > fall + 0.4 else "ref2")
    else:
        k = ease_out(seg(T, 67.06, 67.4))
        fr.add(NG, dict(la=(lerp(25, 155, k), 20), ra=(lerp(25, 155, k), 20), props=("beltup",), mouth="teeth",
                        blink=blink(T)), "C2")
        fr.add(STIPE, dict(sit=True, head_dy=-2, mouth="frown", brows="sad", la=(18, -45), ra=(18, -45)),
               fr.anchor("Rfar", 0.1, C.KNEE), shadow=False)
        fr.flush()
    img = fr.img
    camera_flashes(img, T, 120, 520, 20 if T > 67 else 6, 59)
    year(img, "2021", T, t0)
    if T >= 59.46:
        round_chip(img, "LAS VEGAS · OHNE PUBLIKUM", T - 59.46, y=440, dur=1.1, col=WHITE)
    if T >= 60.62:
        round_chip(img, "RUNDE 2", T - 60.62, y=440, dur=1.4)
    if slow:
        speedlines(img, T, 0.5)
    if hook <= T < hook + 0.1:
        img = impact_frame(img, 1 - (T - hook) / 0.1)
    stamp(img, "LINKER HAKEN", W / 2, 620, T - hook, size=84, angle=-7, dur=1.1)
    if 63.56 <= T < 65.5:
        round_chip(img, "BEINE WEG", T - 63.56, y=440, dur=1.8, col=WHITE)
    if T >= 65.56:
        stamp(img, "K.O.", W / 2, 620, T - 65.56, size=110, angle=-7, dur=1.3)
    if T >= 67.06:
        confetti(img, T, 67.06, gold=True, n=90)
        stamp(img, "NEUER CHAMPION", W / 2, 1080, T - 67.06, size=60, angle=-6, col=GOLD)
    return img


def sc_fury(T):
    t0, t1 = 68.52, 74.42
    kd = 73.1
    fr = C_ring("riad_gold", T, t0, t1, 1.1, 1.22, shake=shake_at(T, [kd], 20))
    rot_b = fall_angle(T, kd, side=-1, max_a=80, dur=0.4) if T >= kd else 0
    fight(fr, T, NG_BOX, FURY, hits_a=[71.6, kd - 0.12], hits_b=[71.1, 72.0], rot_b=rot_b, ref=True,
          extra_b=dict(blink=True, mouth="o") if T > kd else None, tint=(1.03, 0.97, 0.9))
    img = fr.img
    phone_lights(img, T, 230, 600, 200, 131)
    year(img, "2023", T, t0, 1.6)
    if T >= 70.32:
        round_chip(img, "BOXEN · RIAD", T - 70.32, y=440, dur=1.6, col=YEL)
    name_plate(img, "TYSON", "FURY", T - 70.94, dur=1.3)
    if kd <= T < kd + 0.1:
        img = impact_frame(img, 1 - (T - kd) / 0.1)
    stamp(img, "FURY AM BODEN", W / 2, 620, T - kd, size=76, angle=-7)
    return img


def sc_aj(T):
    t0, t1 = 74.42, 78.92
    ko = 77.9
    fr = C_ring("riad_rot", T, t0, t1, 1.1, 1.24, shake=shake_at(T, [ko], 22))
    rot_a = fall_angle(T, ko, side=-1, max_a=84, dur=0.35) if T >= ko - 0.05 else 0
    fight(fr, T, NG_BOX, AJ, hits_a=[76.2], hits_b=[76.8, ko - 0.12], rot_a=rot_a, ref=True,
          extra_a=dict(blink=True, mouth="o", brows="sad") if T > ko else None,
          extra_b=dict(mouth="grin") if T > ko else None)
    img = fr.img
    phone_lights(img, T, 230, 600, 200, 133)
    year(img, "2024", T, t0, 1.7)
    name_plate(img, "ANTHONY", "JOSHUA", T - 76.34, dur=1.3)
    if ko <= T < ko + 0.1:
        img = impact_frame(img, 1 - (T - ko) / 0.1)
    stamp(img, "K.O.", W / 2, 620, T - ko, size=110, angle=-7, dur=1.0)
    return img


def sc_memorial(T):
    t0, t1 = 78.92, 81.8
    fr = Frame("memorial", zoom=lerp(1.0, 1.12, ease(seg(T, t0, t1))))
    fr.add(NG_SUIT, dict(blink=blink(T), gaze=(-0.5, 0.5), mouth="frown", brows="sad", la=(10, -30), ra=(10, -30)),
           fr.anchor("C", -0.45))
    fr.flush(tint=(0.9, 0.95, 1.05))
    img = fr.img
    cx, cy, cp = fr.anchor("chair")
    for i, dx in enumerate((-0.18, 0.0, 0.18)):
        candle(img, cx + dx * cp, cy + 0.02 * cp, cp / 500, T, i)
    K.rain(img, T, 100)
    if T >= 80.6:
        stamp(img, "KOBE", W / 2, 1080, T - 80.6, size=72, angle=-4, col=WHITE, dur=1.2)
    return img


def sc_pfl(T):
    t0, t1 = 81.8, 85.0
    ko = 84.4
    fr = C_ring("oct_riad", T, t0, t1, 1.14, 1.26, shake=shake_at(T, [ko], 20))
    rot_b = fall_angle(T, ko, side=-1, max_a=86, dur=0.3) if T >= ko - 0.05 else 0
    fight(fr, T, NG_PFL, FERREIRA, hits_a=[83.5, ko - 0.12], hits_b=[83.0], rot_b=rot_b, ref=True,
          extra_b=dict(blink=True, mouth="o") if T > ko else None, extra_a=dict(mouth="teeth"))
    img = fr.img
    phone_lights(img, T, 230, 600, 220, 135, burst=1.0 if T > ko else 0.0)
    round_chip(img, "ER KOMMT ZURÜCK", T - t0, y=440, dur=1.4, col=WHITE)
    if T >= 82.7:
        name_plate(img, "RENAN", "FERREIRA", T - 82.7, dur=1.0, size=56)
    if T >= 83.42:
        round_chip(img, "RUNDE 1", T - 83.42, y=440, dur=1.0)
    if ko <= T < ko + 0.1:
        img = impact_frame(img, 1 - (T - ko) / 0.1)
    stamp(img, "K.O.", W / 2, 620, T - ko, size=110, angle=-7, dur=0.6)
    return img


def sc_la(T):
    t0, t1 = 85.0, 89.74
    ko = 88.7
    fr = C_ring("oct_la", T, t0, t1, 1.14, 1.28, shake=shake_at(T, [ko], 22))
    if T < 89.2:
        rot_b = fall_angle(T, ko, side=-1, max_a=86, dur=0.3) if T >= ko - 0.05 else 0
        fight(fr, T, NG, LINS, hits_a=[87.8, ko - 0.12], hits_b=[87.3], rot_b=rot_b, ref=True,
              extra_b=dict(blink=True, mouth="o") if T > ko else None, extra_a=dict(mouth="teeth"))
    else:
        k = ease_out(seg(T, 89.2, 89.45))
        fr.add(NG, dict(la=(lerp(25, 155, k), 20), ra=(lerp(25, 155, k), 20), mouth="teeth", blink=blink(T)),
               fr.anchor("Lfar", 0.1))
        fr.add(LINS, dict(blink=True, mouth="o", brows="sad"), fr.anchor("Rfar", -0.3), rot=86, shadow=False)
        fr.flush()
    img = fr.img
    phone_lights(img, T, 230, 600, 230, 137, burst=1.0 if T > ko else 0.0)
    camera_flashes(img, T, 120, 520, 24 if T > ko else 8, 63)
    year(img, "2026", T, 85.5, 1.2)
    if T >= 86.8:
        name_plate(img, "PHILIPE", "LINS", T - 86.8, dur=0.9, size=58)
    if T >= 87.76:
        round_chip(img, "RUNDE 1", T - 87.76, y=440, dur=1.2)
    if ko <= T < ko + 0.1:
        img = impact_frame(img, 1 - (T - ko) / 0.1)
    stamp(img, "K.O.", W / 2, 620, T - ko, size=110, angle=-7)
    return img


def sc_end(T):
    t0 = 89.74
    pos = N * 2 + TARGET - 6 + ease_out(seg(T, t0, t0 + 2.7), 2.5) * 6
    img = C.roulette_strip(T, pos)
    C.beams(img, T)
    M.title(img)
    flash(img, 0.45, (0, 0, 0))
    D.cta_end(img, T, t0, 91.36)
    if T < t0 + 0.1:
        flash(img, 1 - seg(T, t0, t0 + 0.1))
    if T > TOTAL - 0.4:
        flash(img, seg(T, TOTAL - 0.4, TOTAL), (0, 0, 0))
    return img


SHOTS = [
    (0.0, "roulette", sc_roulette, None),
    (REVEAL, "reveal", sc_reveal, None),
    (13.92, "teaser", sc_teaser, None),
    (17.74, "mine", sc_mine, ("BATIÉ · KAMERUN", "KINDHEIT")),
    (23.74, "sahara", sc_sahara, ("SAHARA", "DIE FLUCHT")),
    (27.48, "sea", sc_sea, ("MITTELMEER", None)),
    (30.66, "jail", sc_jail, ("SPANIEN", "GEFÄNGNIS")),
    (33.66, "paris", sc_paris, ("PARIS", None)),
    (39.44, "gym", sc_gym, ("PARIS", None)),
    (41.2, "punch", sc_punch, ("UFC PERFORMANCE INSTITUTE", None)),
    (46.44, "like", sc_like, None),
    (49.62, "stipe_intro", sc_stipe_intro, ("DU-PERSPEKTIVE", None)),
    (54.6, "flashback", sc_flashback, ("BOSTON · 01/2018", "UFC 220")),
    (56.92, "fight", sc_fight, ("LAS VEGAS · 27.03.2021", "UFC 260")),
    (68.52, "fury", sc_fury, ("RIAD · 28.10.2023", "BOXEN")),
    (74.42, "aj", sc_aj, ("RIAD · 08.03.2024", "BOXEN")),
    (78.92, "memorial", sc_memorial, ("2024", None)),
    (81.8, "pfl", sc_pfl, ("RIAD · 19.10.2024", "PFL")),
    (85.0, "la", sc_la, ("LOS ANGELES · 16.05.2026", None)),
    (89.74, "end", sc_end, None),
]


def shot_at(T):
    cur = SHOTS[0]
    for s in SHOTS:
        if T >= s[0]:
            cur = s
    return cur


def header_for(name):
    for t0, n, fn, hd in SHOTS:
        if n == name:
            return hd
    return None


RED_WORDS = {"ausgebrochen.", "du.", "frittiert.", "ngannou,", "predator.", "gefängnisse.", "kamerun,",
             "sandmine.", "sahara.", "sieben", "spanien.", "gefängnis.", "paris.", "parkhaus,", "gym",
             "härteste", "like", "dran.", "miocic.", "champion.", "besiegt.", "haken.", "weg.", "boden.",
             "fury.", "joshua", "k.o.", "kobe.", "zurück.", "speicher", "video.", "freund,", "ngannou"}
FIX = {"Nganu,": "Ngannou,", "Cameroon,": "Kamerun,", "Batier.": "Batié.", "Miochic.": "Miocic.",
       "Kao.": "K.o.", "Ghanu": "Ngannou", "Gegner…": "Gegner...", "Ende!": "Ende."}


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
        out.append({"w": s, "t0": w["s"], "t1": w["e"], "red": s.lower() in RED_WORDS})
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
    for w in [w for g in GROUPS for w in g]:
        s = w["w"].lower()
        if s.startswith("bruder"):
            cam.hit(w["t0"], 0.6)
        elif s == "maximal":
            cam.hit(w["t0"], 1.4)
            cam.pulse(w["t0"], a=0.55, dur=0.7)
        elif s.startswith("frittiert"):
            cam.hit(w["t0"], 0.9)
        elif s == "francis":
            cam.hit(w["t0"], 1.0)
        elif w["red"] and w["t0"] > REVEAL:
            cam.punch(w["t0"], 0.035, 0.18)
    for t0, name, fn, hd in SHOTS:
        if t0 > REVEAL + 0.1 and name != "end":
            cam.whip(t0, 70)
            cam.shake(t0, 8, 0.2)
    for t, s in ((12.4, 0.6), (16.52, 0.8), (17.74, 0.6), (22.66, 0.7), (27.0, 0.7), (29.78, 0.6), (32.68, 0.7),
                 (34.34, 0.9), (38.42, 0.6), (40.1, 0.4), (40.7, 0.4), (43.68, 2.0), (44.44, 0.8), (50.0, 0.6),
                 (52.14, 0.6), (53.56, 0.8), (62.4, 2.0), (65.56, 1.2), (67.06, 1.0), (70.94, 0.6), (73.1, 1.4),
                 (76.34, 0.6), (77.9, 1.4), (80.6, 0.4), (84.4, 1.4), (85.5, 0.8), (88.7, 1.6)):
        cam.hit(t, s)
    for t in (43.68, 62.4, 88.7):
        cam.pulse(t, a=0.45, dur=0.5)
    cam.zblur(62.0, 62.4, 0.2)
    cam.punch(78.92, 0.12, 0.9)
    return cam


def render_frame(args):
    try:
        _render_frame(args)
    except Exception:
        import traceback
        print("FEHLER bei", args[0] / FPS, traceback.format_exc()[-1200:], flush=True)


def _render_frame(args):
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
    hd = header_for(name)
    if hd:
        header(img, *hd)
    if name == "roulette":
        C.captions(img, GROUPS, T, y=1090, size=58)
    elif name == "reveal":
        C.captions(img, GROUPS, T, y=960, size=58)
    elif name == "sea":
        C.captions(img, GROUPS, T, y=1120)
    elif name in ("end", "like"):
        C.captions(img, GROUPS, T, y=1060, size=60)
    else:
        C.captions(img, GROUPS, T)
    warm = 0.6 if name in ("roulette", "reveal", "teaser") else (0.3 if name in ("sea", "memorial", "paris") else 1.0)
    out = C.grade(img, i, warm=warm)
    out.save(dst, compress_level=1)


def init(work):
    global GROUPS, CAM
    C.WORK = work
    GROUPS = C.caption_groups(load_words())
    CAM = build_cam()


def make_gym(work):
    """Joshua-Gym ohne dessen Vereinsschild: Schild übermalen, Aufschrift MMA FACTORY."""
    pd = os.path.join(work, "plates")
    if os.path.exists(os.path.join(pd, "gym_ng.png")):
        return
    C.WORK = work
    im = Image.open(os.path.join(pd, "gym.png")).convert("RGBA")
    d = ImageDraw.Draw(im)
    col = im.getpixel((240, 600))
    d.rectangle([186, 548, 936, 656], fill=col)
    f = font("mont", 46)
    s = "MMA FACTORY · PARIS"
    tw = d.textlength(s, font=f)
    d.text((561 - tw / 2, 575), s, font=f, fill=(236, 200, 120))
    im.save(os.path.join(pd, "gym_ng.png"))
    for ext in (".json", "_bag.png"):
        src = os.path.join(pd, "gym" + ext)
        if os.path.exists(src):
            open(os.path.join(pd, "gym_ng" + ext), "wb").write(open(src, "rb").read())


def main():
    work, dst = sys.argv[1:3]
    make_gym(work)
    a, b = 0, int(TOTAL * FPS)
    jobs = 4
    args = sys.argv[3:]
    if "--range" in args:
        i = args.index("--range")
        a, b = int(float(args[i + 1]) * FPS), int(float(args[i + 2]) * FPS)
    if "--jobs" in args:
        jobs = int(args[args.index("--jobs") + 1])
    if "--frames" in args:
        fl = [int(round(float(x) * FPS)) for x in args[args.index("--frames") + 1].split(",")]
    else:
        fl = list(range(a, b))
    os.makedirs(dst, exist_ok=True)
    todo = [(i, os.path.join(dst, f"f{i:05d}.png")) for i in fl]
    with Pool(jobs, initializer=init, initargs=(work,)) as p:
        p.map(render_frame, todo, chunksize=4)
    print(f"{len(todo)} Frames")


if __name__ == "__main__":
    main()
