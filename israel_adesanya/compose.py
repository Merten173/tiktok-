"""Komponiert alle Frames für „UFC Roulette – Israel Adesanya“ (2,5D-Look, virale Schnitte).

  python compose.py <work> <outframes> [--range a b] [--frames t1,t2,...] [--jobs N]

Gleiche Bausteine wie das Ngannou-Video. Neu: Lagos, Schule in Rotorua, Tanz, Kickboxen gegen Pereira,
Melbourne gegen Whittaker, Alex Pereira aus der Du-Sicht, Miami mit Pfeil-und-Bogen-Jubel.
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
TOTAL = 86.0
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
IA_SKIN = P.SKIN["dark"]
IA_BASE = dict(skin=IA_SKIN, hair="short", hair_col=(16, 12, 10), beard="goatee", beard_col=(18, 14, 12),
               height=1.93, build=0.95, mouth="flat", brows="angry", name="ia")
IA = F.mma(**IA_BASE, bottom_col=(20, 20, 24), band_col=GOLD)
IA_RED = P.spec(**dict(IA_BASE, name="ia_red", top="tracksuit", top_col=(120, 122, 128), top_col2=(150, 152, 158),
                       bottom="pants", bottom_col=(105, 107, 112), shoes=(30, 30, 32), eyes="red"))
IA_KID = P.spec(**dict(IA_BASE, name="ia_kid", beard=None, height=1.3, build=0.75, top="tshirt",
                       top_col=(40, 140, 80), sleeve="short", bottom="shorts", bottom_col=(60, 60, 70),
                       shoes=(230, 230, 230), brows="normal", mouth="smile"))
IA_TEEN = P.spec(**dict(IA_BASE, name="ia_teen", beard=None, height=1.6, build=0.72, top="tshirt",
                        top_col=(30, 40, 90), sleeve="short", bottom="pants", bottom_col=(50, 50, 58),
                        shoes=(30, 30, 32), brows="sad", mouth="frown"))
IA_DANCE = P.spec(**dict(IA_BASE, name="ia_dance", beard=None, height=1.8, build=0.8, top="tank",
                         top_col=(240, 240, 240), bottom="pants", bottom_col=(30, 30, 36), shoes=(240, 240, 240),
                         brows="normal", mouth="grin"))
IA_KB = P.aj("pro", **dict(IA_BASE, name="ia_kb", beard=None, height=1.85, build=0.9), bottom_col=(20, 20, 24),
             band_col=GOLD, gloves=(200, 30, 30), boots=IA_SKIN, shoes=IA_SKIN)
PER_BASE = dict(skin=P.SKIN["tan"], hair="buzz", hair_col=(22, 16, 12), beard=None, height=1.93, build=1.02,
                mouth="flat", brows="angry", name="pereira")
PER = F.mma(**PER_BASE, bottom_col=(30, 110, 60), band_col=(250, 210, 40))
PER_KB = P.aj("pro", **dict(PER_BASE, name="per_kb"), bottom_col=(30, 110, 60), band_col=(250, 210, 40),
              gloves=(30, 30, 34), boots=P.SKIN["tan"], shoes=P.SKIN["tan"])
WHIT = F.mma(skin=P.SKIN["light"], hair="short", hair_col=(40, 30, 22), beard="stubble", beard_col=(50, 36, 26),
             height=1.83, build=1.1, bottom_col=(30, 60, 160), band_col=(240, 240, 240), name="whittaker")
BULLY = [P.spec(skin=P.SKIN[sk], hair="short", hair_col=hc, height=1.68, build=0.85, top="tshirt", top_col=tc,
                sleeve="short", bottom="pants", bottom_col=(40, 44, 60), shoes=(240, 240, 240), mouth="grin",
                brows="angry", name=f"bully{i}")
         for i, (sk, hc, tc) in enumerate((("light", (150, 100, 50), (180, 40, 40)),
                                           ("tan", (30, 24, 18), (230, 160, 40))))]
KB_VICT = P.aj("pro", skin=P.SKIN["light"], hair="buzz", hair_col=(60, 45, 30), beard=None, height=1.85, build=0.95,
               bottom_col=(30, 60, 170), gloves=(30, 60, 170), boots=P.SKIN["light"], shoes=P.SKIN["light"],
               name="kbv")
LOSS = [F.mma(skin=P.SKIN[sk], hair=hs, hair_col=(40, 30, 22), beard=bd, bottom_col=c, band_col=(240, 240, 240),
              height=1.88, build=1.1, name=f"l{i}")
        for i, (sk, hs, bd, c) in enumerate((("light", "short", None, (30, 70, 200)),
                                             ("brown", "buzz", "stubble", (200, 30, 30))))]

# ------------------------------------------------------------------ Roulette
_order = [0, 3, 6, 1, 8, "IA", 5, 7, 9, 11, 13, 4, 10, 12]
_figs = F.roulette_fighters()
C.CELLS = [("ADESANYA", None) if o == "IA" else _figs[o] for o in _order]
C.N = len(C.CELLS)
N = C.N
TARGET = _order.index("IA")
SPIN_END = 4.4
REVEAL = 6.1
D.N, D.TARGET, D.SPIN_END, D.REVEAL = N, TARGET, SPIN_END, REVEAL


def roulette_pos(T):
    return ease_out(seg(T, 0.0, SPIN_END), 3.2) * (N + TARGET)


D.roulette_pos = roulette_pos


def header(img, sub, chip=None):
    C.pill(img, W / 2, 178, "UFC ROULETTE · ADESANYA", 21)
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
def plane(img, x, y, s):
    d = ImageDraw.Draw(img)
    c, o = (240, 240, 246), P.OUT
    d.ellipse([x - 90 * s, y - 14 * s, x + 90 * s, y + 14 * s], fill=c, outline=o, width=3)
    d.polygon([(x - 10 * s, y), (x + 30 * s, y), (x - 30 * s, y + 70 * s), (x - 52 * s, y + 70 * s)], fill=c, outline=o)
    d.polygon([(x - 10 * s, y), (x + 30 * s, y), (x - 30 * s, y - 60 * s), (x - 50 * s, y - 60 * s)], fill=c, outline=o)
    d.polygon([(x - 80 * s, y - 4 * s), (x - 92 * s, y - 44 * s), (x - 70 * s, y - 44 * s), (x - 58 * s, y)],
              fill=(200, 30, 30), outline=o)
    for k in range(5):
        d.ellipse([x + (10 + k * 14) * s, y - 6 * s, x + (18 + k * 14) * s, y + 2 * s], fill=(60, 90, 140))


def bow(img, hands, name, h):
    """Pfeil und Bogen zwischen beiden Händen (L = Bogenhand, R = Zughand)."""
    hd = hands.get(name, {})
    if "L" not in hd or "R" not in hd:
        return
    (lx, ly), (rx, ry) = hd["L"], hd["R"]
    dx, dy = lx - rx, ly - ry
    ln = math.hypot(dx, dy) or 1
    ux, uy = dx / ln, dy / ln
    nx, ny = -uy, ux
    r = h * 0.22
    d = ImageDraw.Draw(img)
    pts = []
    for k in range(13):
        a = math.radians(-70 + k * 140 / 12)
        pts.append((lx + nx * r * math.sin(a) + ux * r * 0.35 * math.cos(a),
                    ly + ny * r * math.sin(a) + uy * r * 0.35 * math.cos(a)))
    d.line(pts, fill=P.OUT, width=int(h * 0.03))
    d.line(pts, fill=(150, 95, 45), width=int(h * 0.018))
    d.line([pts[0], (rx, ry), pts[-1]], fill=(235, 235, 235), width=2)
    tip = (lx + ux * h * 0.12, ly + uy * h * 0.12)
    d.line([(rx, ry), tip], fill=P.OUT, width=int(h * 0.016))
    d.line([(rx, ry), tip], fill=(230, 200, 120), width=int(h * 0.008))
    d.polygon([(tip[0] + ux * 14, tip[1] + uy * 14), (tip[0] + nx * 8, tip[1] + ny * 8),
               (tip[0] - nx * 8, tip[1] - ny * 8)], fill=(200, 200, 210), outline=P.OUT)


def year(img, s, T, t0, dur=1.3):
    if t0 <= T < t0 + dur:
        M.big_year(img, s, T - t0)


def disco(img, T):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    for k, col in enumerate(((255, 40, 160), (40, 200, 255), (255, 220, 40), (120, 255, 80))):
        a = math.sin(T * (2.1 + k * 0.5) + k * 1.7) * 0.5
        x0 = W * (0.15 + k * 0.23)
        x1 = x0 + math.sin(a) * 1400
        ld.polygon([(x0 - 8, 0), (x0 + 8, 0), (x1 + 160, H), (x1 - 160, H)], fill=col + (46,))
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(10)))


# ------------------------------------------------------------------ Szenen
def sc_roulette(T):
    return D.sc_roulette(T)


def sc_reveal(T):
    fr = Frame("cell", zoom=lerp(1.12, 1.26, ease(seg(T, REVEAL, 13.74))), center=(540, 1010))
    pose = dict(la=(25, -152), ra=(25, -152), bob=math.sin(T * 4) * 0.8, blink=False)
    if T > 8.6:
        k = ease_out(seg(T, 8.6, 8.9))
        pose["ra"] = (lerp(25, 120, k), lerp(-152, -100, k))
        pose["mouth"] = "teeth"
    fr.layer("broken")
    fr.add(IA_RED, pose, "out", tint=(1.0, 0.85, 0.85))
    fr.flush()
    img = fr.img
    C.beams(img, T)
    if T > 8.6:
        stamp(img, "DURCHGEBRATEN", W / 2, 1110, T - 8.62, size=66, angle=-7, dur=1.4)
    d = ImageDraw.Draw(img)
    k = min(1.0, (T - 9.98) / 0.12)
    if k > 0:
        fs_ = 84
        a, b = "ISRAEL ", "ADESANYA"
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
    if T >= 11.74:
        fs = font("mont", 27)
        s1, s2 = "THE LAST ", "STYLEBENDER"
        w1, w2 = text_w(d, s1, fs, 6), text_w(d, s2, fs, 6)
        x = W / 2 - (w1 + w2) / 2
        draw_spaced(d, (x, 885), s1, fs, WHITE, 6, 2, (10, 0, 0))
        draw_spaced(d, (x + w1, 885), s2, fs, (255, 190, 60), 6, 2, (10, 0, 0))
    if T < REVEAL + 0.25:
        img = C.glitch(img, 1 - seg(T, REVEAL, REVEAL + 0.25))
        flash(img, 0.55 * (1 - seg(T, REVEAL, REVEAL + 0.25)), (255, 30, 30))
    return img


def sc_teaser(T):
    fr = Frame("cell", zoom=lerp(1.35, 1.6, ease(seg(T, 13.74, 17.76))), center=(540, 1000))
    pose = dict(la=(120, -60), ra=(120, -60), blink=blink(T), mouth="flat", brows="angry", gaze=(0, 0))
    fr.add(IA_RED, pose, "in", tint=(1.1, 1.05, 1.05))
    fr.flush()
    fr.layer("bars")
    img = fr.img
    flash(img, 0.18, (20, 40, 90))
    round_chip(img, "BLEIB BIS ZUM ENDE", T - 13.74, y=440, dur=1.4, col=WHITE)
    stamp(img, "VERGISST NICHTS", W / 2, 1080, T - 15.96, size=60, angle=-6)
    return img


def sc_lagos(T):
    t0, t1 = 17.76, 22.46
    k = seg(T, t0, t1)
    fr = Frame("lagos", zoom=lerp(1.2, 1.32, ease(k)), center=(lerp(520, 560, k), 1180))
    hop = abs(math.sin(T * 5)) * 0.06
    fr.add(IA_KID, dict(la=(lerp(20, 150, hop * 10), 10), ra=(20, -20), blink=blink(T), gaze=(0.5, 0),
                        mouth="grin", head_dy=-hop * 10), fr.anchor("C", 0.1, hop))
    fr.flush(tint=(1.06, 1.0, 0.92))
    img = fr.img
    if T < 19.5:
        stamp(img, "LAGOS", W / 2, 620, T - t0, size=96, angle=-5, col=WHITE, dur=1.6)
    if T >= 18.34:
        round_chip(img, "NIGERIA", T - 18.34, y=440, dur=1.2, col=(40, 200, 90))
    if T >= 19.52:
        round_chip(img, "MIT DER FAMILIE", T - 19.52, y=440, dur=1.6, col=WHITE)
    if T >= 20.6:
        q = seg(T, 20.6, 22.4)
        plane(img, lerp(-200, W + 200, q), lerp(760, 470, q), 1.3)
    if T >= 21.46:
        stamp(img, "NACH NEUSEELAND", W / 2, 1080, T - 21.46, size=54, angle=-6, col=YEL)
    return img


def sc_school(T):
    t0, t1 = 22.46, 25.44
    gemobbt = T >= 24.34
    fr = Frame("school", zoom=lerp(1.08, 1.2, ease(seg(T, t0, t1))), center=(540, 1180))
    fr.add(IA_TEEN, dict(blink=blink(T), gaze=(0, 0.6) if gemobbt else (-0.5, 0), la=(10, -40), ra=(10, -40),
                         brows="sad", mouth="frown" if gemobbt else "flat"), fr.anchor("C"))
    if T >= 23.3:
        k = ease_out(seg(T, 23.3, 23.7))
        lau = math.sin(T * 14) * 3
        for i, (sp, side) in enumerate(zip(BULLY, (-1, 1))):
            fr.add(sp, dict(la=(lerp(10, 62, k), 10) if side > 0 else (25, -100),
                            ra=(lerp(10, 62, k), 10) if side < 0 else (25, -100),
                            mouth="grin", gaze=(-side, 0), blink=blink(T, i * 3), head_dy=lau),
                   fr.anchor("C", side * lerp(1.6, 0.95, k), 0.15), scale=0.92)
    fr.flush(tint=(0.98, 1.0, 1.04))
    img = fr.img
    round_chip(img, "ROTORUA · NEUSEELAND", T - t0, y=440, dur=1.0, col=WHITE)
    if T >= 23.5:
        round_chip(img, "DER NEUE", T - 23.5, y=440, dur=0.9, col=YEL)
    if gemobbt:
        stamp(img, "GEMOBBT", W / 2, 1100, T - 24.56, size=96, angle=-6)
    return img


def sc_dance(T):
    t0, t1 = 25.44, 26.48
    fr = Frame("studio", zoom=lerp(1.2, 1.3, ease(seg(T, t0, t1))), center=(540, 900))
    b = int(T * 4) % 4
    arms = [((150, 30), (40, 60)), ((40, 60), (150, 30)), ((120, -60), (120, -60)), ((170, 0), (170, 0))][b]
    fr.add(IA_DANCE, dict(la=arms[0], ra=arms[1], mouth="grin", blink=blink(T), bob=math.sin(T * 16) * 1.5,
                          head_dy=math.sin(T * 16) * 2, gaze=(0, 0)), fr.anchor("C"))
    fr.flush(tint=(0.9, 0.85, 1.05))
    img = fr.img
    flash(img, 0.45, (10, 0, 30))
    disco(img, T)
    round_chip(img, "ER TANZT", T - t0, y=330, dur=1.0, col=(255, 60, 170))
    return img


def sc_kick(T):
    t0, t1 = 26.48, 30.54
    ko = 29.1
    fr = C_ring("wbc", T, t0, t1, 1.12, 1.25, shake=shake_at(T, [ko], 16))
    rot_b = fall_angle(T, ko, side=-1, max_a=84, dur=0.35) if T >= ko - 0.05 else 0
    fight(fr, T, IA_KB, KB_VICT, hits_a=[27.9, 28.5, ko - 0.12], hits_b=[28.2], rot_b=rot_b, ref=False,
          extra_b=dict(blink=True, mouth="o") if T > ko else None, extra_a=dict(mouth="teeth"))
    img = fr.img
    phone_lights(img, T, 230, 600, 150, 141)
    round_chip(img, "MIT 18", T - t0, y=440, dur=1.2, col=WHITE)
    if T >= 27.74:
        stamp(img, "KICKBOXEN", W / 2, 620, T - 27.74, size=80, angle=-6, col=YEL, dur=0.8)
    if T >= 28.48:
        n = int(seg(T, 28.48, 29.6) ** 0.7 * 75)
        C.counter(img, "SIEGE", n, T - 28.48, y0=330)
    if ko <= T < ko + 0.1:
        img = impact_frame(img, 1 - (T - ko) / 0.1)
    return img


def sc_pereira_kb(T):
    t0, t1 = 30.54, 35.88
    ko = 33.3
    fr = C_ring("monaco", T, t0, t1, 1.1, 1.3, shake=shake_at(T, [ko], 22))
    if T < 34.2:
        rot_a = fall_angle(T, ko, side=-1, max_a=84, dur=0.35) if T >= ko - 0.05 else 0
        fight(fr, T, IA_KB, PER_KB, hits_a=[31.4], hits_b=[31.9, 32.6, ko - 0.12], rot_a=rot_a, ref=False,
              extra_a=dict(blink=True, mouth="o", brows="sad") if T > ko else None,
              extra_b=dict(mouth="teeth"))
    else:
        k = ease_out(seg(T, 34.2, 34.5))
        fr.add(PER_KB, dict(la=(lerp(25, 155, k), 20), ra=(lerp(25, 155, k), 20), mouth="flat", blink=blink(T),
                            gaze=(0, 0)), fr.anchor("C2", 0.1))
        fr.add(IA_KB, dict(blink=True, mouth="o", brows="sad", la=(10, -10), ra=(10, -10)),
               fr.anchor("Lfar", 0.2), rot=-86, shadow=False)
        fr.flush()
    img = C.gray(fr.img, (1.0, 0.97, 0.92))
    if T >= 30.54:
        round_chip(img, "EIN MANN", T - 30.54, y=440, dur=1.3, col=WHITE)
    if T >= 31.98:
        C.counter(img, "NIEDERLAGEN GEGEN IHN", 2 if T >= 32.3 else 1, T - 31.98, y0=330)
    if ko <= T < ko + 0.1:
        img = impact_frame(img, 1 - (T - ko) / 0.1)
    if T >= 33.42:
        stamp(img, "K.O.", W / 2, 620, T - 33.42, size=110, angle=-7, dur=0.8)
    if T >= 34.28:
        name_plate(img, "ALEX", "PEREIRA", T - 34.28, dur=1.6, size=64)
    return img


def sc_melbourne(T):
    t0, t1 = 35.88, 44.7
    ko = 42.3
    fr = C_ring("oct_melbourne", T, t0, t1, 1.1, 1.3, shake=shake_at(T, [ko], 22))
    if T < 43.3:
        rot_b = fall_angle(T, ko, side=-1, max_a=86, dur=0.35) if T >= ko - 0.05 else 0
        fight(fr, T, IA, WHIT, hits_a=[40.6, 41.5, ko - 0.12], hits_b=[39.9, 41.0], rot_b=rot_b, ref=True,
              extra_b=dict(blink=True, mouth="o") if T > ko else None, extra_a=dict(mouth="teeth"),
              ref_pose=dict(la=(90 + math.sin(T * 10) * 40, 0), ra=(90 - math.sin(T * 10) * 40, 0),
                            mouth="open") if T > ko + 0.4 else None,
              ref_where=fr.anchor("C2", 0.4) if T > ko + 0.4 else "ref2")
    else:
        k = ease_out(seg(T, 43.32, 43.6))
        fr.add(IA, dict(la=(lerp(25, 155, k), 20), ra=(lerp(25, 155, k), 20), props=("beltup",), mouth="teeth",
                        blink=blink(T)), "C2")
        fr.add(WHIT, dict(sit=True, head_dy=-2, mouth="frown", brows="sad", la=(18, -45), ra=(18, -45)),
               fr.anchor("Rfar", 0.1, C.KNEE), shadow=False)
        fr.flush()
    img = fr.img
    phone_lights(img, T, 230, 600, 260, 143, burst=1.0 if T > ko else 0.0)
    camera_flashes(img, T, 120, 520, 20 if T > 43.3 else 6, 61)
    year(img, "2019", T, t0, 1.3)
    if T >= 37.3:
        round_chip(img, "MELBOURNE", T - 37.3, y=440, dur=0.7, col=WHITE)
    if 38.02 <= T < 40.0:
        n = int(seg(T, 38.02, 38.9) ** 0.6 * 57000)
        C.counter(img, "ZUSCHAUER", f"{n:,}".replace(",", "."), T - 38.02, y0=330)
    if T >= 40.1:
        name_plate(img, "ROBERT", "WHITTAKER", T - 40.1, dur=1.2, size=56)
    if T >= 41.32:
        round_chip(img, "RUNDE 2", T - 41.32, y=440, dur=1.0)
    if ko <= T < ko + 0.1:
        img = impact_frame(img, 1 - (T - ko) / 0.1)
    if T >= 42.46:
        stamp(img, "K.O.", W / 2, 620, T - 42.46, size=110, angle=-7, dur=0.85)
    if T >= 43.32:
        confetti(img, T, 43.32, gold=True, n=90)
        stamp(img, "CHAMPION", W / 2, 1080, T - 43.5, size=70, angle=-6, col=GOLD)
    return img


def sc_like(T):
    ax, ay, ppm = plate("oct_melbourne").anc["C2"]
    fr = Frame("oct_melbourne", zoom=lerp(1.4, 1.5, seg(T, 44.7, 48.54)), center=(ax, ay - 0.85 * ppm))
    b = int(T * 3) % 2
    fr.add(IA, dict(la=(150, 15) if b else (60, 90), ra=(60, 90) if b else (150, 15), mouth="teeth", blink=blink(T), bob=math.sin(T * 12)), "C2")
    fr.flush()
    img = fr.img
    confetti(img, T, 44.0, gold=True, n=60)
    if T < 47.2:
        round_chip(img, "KEINER BEWEGT SICH SO", T - 44.7, y=440, dur=2.0, col=WHITE)
    FM.cta_like(img, T - 47.3, cy=620)
    return img


def sc_per_intro(T):
    ax, ay, ppm = plate("oct_miami").anc["Lfar"]
    k = ease(seg(T, 48.54, 55.46))
    fr = Frame("oct_miami", zoom=lerp(1.32, 1.18, k), center=(ax + 40, ay - 1.2 * ppm))
    pose = dict(guard(T), gaze=(1, 0), blink=blink(T), brows="angry", mouth="flat")
    if T >= 54.22:
        kk = ease_out(seg(T, 54.22, 54.5))
        pose.update(la=(lerp(25, 60, kk), lerp(0, 110, kk)), ra=(lerp(25, 60, kk), lerp(0, 110, kk)), mouth="smile")
    fr.add(PER, pose, "Lfar", scale=0.82)
    fr.flush()
    img = fr.img
    phone_lights(img, T, 230, 600, 140, 145)
    round_chip(img, "UND JETZT BIST DU DRAN", T - 48.54, y=440, dur=1.6, col=WHITE)
    if T >= 50.24:
        round_chip(img, "DAS BIST DU", T - 50.24, y=440, dur=1.2, col=YEL)
    name_plate(img, "ALEX", "PEREIRA", T - 50.82, dur=1.2, size=64)
    if T >= 52.16:
        n = 1 + min(2, int(seg(T, 52.4, 53.3) * 3))
        C.counter(img, "SIEGE GEGEN ADESANYA", n, T - 52.16, y0=330)
    if T >= 54.22:
        stamp(img, "2× IM KICKBOXEN", W / 2, 1080, T - 54.22, size=56, angle=-6, col=WHITE, dur=1.2)
    if T < 48.64:
        flash(img, 1 - seg(T, 48.54, 48.64))
    return img


def sc_msg(T):
    t0, t1 = 55.46, 59.08
    ko = 56.9
    fr = C_ring("oct_msg", T, t0, t1, 1.12, 1.24, shake=shake_at(T, [ko], 18))
    if T < 57.7:
        down = T >= ko + 0.25
        fight(fr, T, PER, IA, hits_a=[56.2, 56.5, ko - 0.12], hits_b=[56.0], ref=True,
              extra_b=dict(blink=True, mouth="o", brows="sad") if T > ko else None, extra_a=dict(mouth="teeth"),
              down_b=down)
    else:
        k = ease_out(seg(T, 57.7, 58.0))
        fr.add(PER, dict(la=(lerp(25, 155, k), 20), ra=(lerp(25, 155, k), 20), props=("beltup",), mouth="grin",
                         blink=blink(T)), "C2")
        fr.add(IA, dict(sit=True, head_dy=-2, mouth="frown", brows="sad", la=(18, -45), ra=(18, -45)),
               fr.anchor("Rfar", 0.1, C.KNEE), shadow=False)
        fr.flush()
    img = C.gray(fr.img, (1.0, 0.97, 0.92))
    if T < 56.9:
        stamp(img, "2022 · NEW YORK", W / 2, 520, T - 55.84, size=56, angle=-4, col=WHITE, dur=1.0)
    if ko <= T < ko + 0.1:
        img = impact_frame(img, 1 - (T - ko) / 0.1)
    if T >= 57.84:
        stamp(img, "GÜRTEL WEG", W / 2, 1080, T - 57.9, size=70, angle=-6, col=GOLD)
    return img


def sc_miami(T):
    t0, t1 = 59.08, 75.4
    h1, h2 = 66.86, 67.8
    fall = 68.1
    fr = C_ring("oct_miami", T, t0, t1, 1.04, 1.14, shake=shake_at(T, [h1, h2, fall], 22))
    slow = 66.4 < T < 67.2
    hands = None
    if T < 63.1:
        fight(fr, T, IA, PER, hits_a=[60.4, 61.6], hits_b=[60.0, 61.1, 62.2], ref=True)
    elif T < 68.54:
        # Er hängt am Käfig, du drückst nach – dann zwei rechte Hände
        rot_b = fall_angle(T, fall, side=-1, max_a=88, dur=0.45) if T >= fall else math.sin(T * 9) * 4 * (T > h1)
        press = 0 if T > 66.0 else 0.25
        ex_a = dict(brows="sad", mouth="flat", gaze=(1, 0.2)) if T < 66.0 else dict(mouth="teeth")
        ex_b = dict(blink=True, mouth="o", brows="sad") if T > h1 else dict(mouth="grin")
        fight(fr, T, IA, PER, hits_a=[h1 - 0.12, h2 - 0.12], hits_b=[63.8, 64.6, 65.3] if T < 66.0 else [],
              rot_b=rot_b, dx_a=0.05 - press, dx_b=-0.25, extra_a=ex_a, extra_b=ex_b, ref=True,
              ref_where="ref2")
    elif T < 70.24:
        fr = lying(T, 68.54, 73.72, "stand")
    elif T < 73.72:
        fr = lying(T, 68.54, 73.72, "bow", aim=ease_out(seg(T, 71.6, 72.0)))
    else:
        k = ease_out(seg(T, 73.72, 74.0))
        fr.add(IA, dict(la=(lerp(25, 155, k), 20), ra=(lerp(25, 155, k), 20), props=("beltup",), mouth="teeth",
                        blink=blink(T)), "C2")
        fr.add(PER, dict(sit=True, head_dy=-2, mouth="frown", brows="sad", la=(18, -45), ra=(18, -45)),
               fr.anchor("Rfar", 0.1, C.KNEE), shadow=False)
        fr.flush()
    img = fr.img
    phone_lights(img, T, 230, 600, 200 if T < fall else 280, 147, burst=1.0 if T > fall else 0.0)
    camera_flashes(img, T, 120, 520, 24 if T > fall else 6, 67)
    year(img, "2023", T, t0, 1.6)
    if T >= 61.18:
        round_chip(img, "MIAMI", T - 61.18, y=440, dur=0.7, col=WHITE)
    if T >= 61.94:
        round_chip(img, "RUNDE 2", T - 61.94, y=440, dur=1.2)
    if 63.1 <= T < 66.3:
        stamp(img, "AM KÄFIG", W / 2, 1100, T - 63.2, size=80, angle=-6, col=WHITE, dur=1.2)
    if T >= 64.42 and T < 66.3:
        round_chip(img, "ER IST FERTIG?", T - 64.42, y=440, dur=1.8, col=YEL)
    if slow:
        speedlines(img, T, 0.5)
    for h in (h1, h2):
        if h <= T < h + 0.1:
            img = impact_frame(img, 1 - (T - h) / 0.1)
    if T >= 66.9 and T < 67.74:
        stamp(img, "RECHTE HAND", W / 2, 620, T - 66.9, size=80, angle=-7, dur=0.8)
    if T >= 67.74 and T < 68.54:
        stamp(img, "NOCH EINE", W / 2, 620, T - 67.8, size=84, angle=-7, dur=0.75)
    if 68.54 <= T < 70.24:
        stamp(img, "K.O.", W / 2, 420, T - 68.54, size=110, angle=-7, dur=1.6)
    if 70.24 <= T < 73.72:
        round_chip(img, "ER LEGT SICH NEBEN DICH", T - 70.24, y=440, dur=1.4, col=WHITE)
        if T >= 71.7:
            stamp(img, "PFEIL UND BOGEN", W / 2, 1100, T - 71.7, size=68, angle=-6, col=GOLD)
    if T >= 73.72:
        confetti(img, T, 73.72, gold=True, n=90)
        stamp(img, "WIEDER CHAMPION", W / 2, 1080, T - 73.72, size=60, angle=-6, col=GOLD)
    return img


def lying(T, t0, t1, mode, aim=1.0, tint=None):
    ax, ay, ppm = plate("oct_miami").anc["C2"]
    fr = Frame("oct_miami", zoom=lerp(1.45, 1.55, ease(seg(T, t0, t1))), center=(ax + 0.1 * ppm, ay - 0.2 * ppm))
    sc = LIE_SC
    fr.add(PER, dict(blink=True, mouth="o", brows="sad", la=(10, -10), ra=(10, -10)),
           fr.anchor("C2", 0.75, 0.0), rot=88, shadow=False, scale=sc)
    hands = {}
    if mode == "stand":
        fr.add(IA, dict(la=(30, -60), ra=(30, -60), mouth="flat", blink=blink(T), gaze=(1, 0.5)),
               fr.anchor("C2", -0.4, 0.0), scale=0.85)
        fr.add(C.REF, dict(la=(90 + math.sin(T * 10) * 40, 0), ra=(90 - math.sin(T * 10) * 40, 0), mouth="open"),
               fr.anchor("C2", 0.95, 0.3), scale=0.8)
        fr.flush(tint=tint)
    else:
        fr.add(IA, dict(la=(lerp(10, LA_A, aim), 0), ra=(lerp(10, LA_A, aim), lerp(0, RA_E, aim)), mouth="grin",
                        blink=blink(T), gaze=(0, -1)),
               fr.anchor("C2", 0.75 + LIE_DX, LIE_DZ), rot=LIE_ROT, shadow=False, scale=sc)
        hands = fr.flush(tint=tint)
        if aim > 0.5:
            bow(fr.img, hands, "ia", IA["height"] * fr.anchor("C2")[2] * sc)
    return fr


LIE_SC, LA_A, RA_E, LIE_DX, LIE_DZ, LIE_ROT = 0.8, 92, -150, 0.1, 0.45, 88


def sc_losses(T):
    t0, t1 = 75.4, 77.98
    i = min(4, int(seg(T, 75.9, 77.4) * 5))
    fr = C_ring("oct_riad", T, t0, t1, 1.04, 1.1, shake=shake_at(T, [75.9 + j * 0.3 for j in range(5)], 8))
    fr.add(IA, dict(sit=True, head_dy=-2, mouth="frown", brows="sad", la=(18, -45), ra=(18, -45), blink=True),
           fr.anchor("C2", -0.3, C.KNEE), shadow=False)
    fr.add(LOSS[i % 2], dict(la=(150, 20), ra=(150, 20), mouth="grin", blink=blink(T)), fr.anchor("C2", 0.55))
    fr.flush()
    img = C.gray(fr.img, (0.95, 0.97, 1.02))
    if T >= 76.38:
        C.counter(img, "NIEDERLAGEN IN FOLGE", i + 1, T - 76.38, y0=330)
    return img


def sc_never(T):
    t0, t1 = 77.98, 80.42
    fr = lying(T, t0, t1, "bow", tint=(1.08, 1.0, 0.86))
    img = fr.img
    camera_flashes(img, T, 120, 520, 14, 71)
    stamp(img, "MIAMI", W / 2, 420, T - 78.22, size=110, angle=-6, col=GOLD, dur=0.9)
    if T >= 78.7:
        stamp(img, "VERGISST NIEMAND", W / 2, 1100, T - 78.7, size=64, angle=-6, col=WHITE)
    if T < t0 + 0.1:
        flash(img, 1 - seg(T, t0, t0 + 0.1))
    return img


def sc_end(T):
    t0 = 80.42
    pos = N * 2 + TARGET - 6 + ease_out(seg(T, t0, t0 + 2.7), 2.5) * 6
    img = C.roulette_strip(T, pos)
    C.beams(img, T)
    M.title(img)
    flash(img, 0.45, (0, 0, 0))
    D.cta_end(img, T, t0, 81.86)
    if T < t0 + 0.1:
        flash(img, 1 - seg(T, t0, t0 + 0.1))
    if T > TOTAL - 0.4:
        flash(img, seg(T, TOTAL - 0.4, TOTAL), (0, 0, 0))
    return img


SHOTS = [
    (0.0, "roulette", sc_roulette, None),
    (REVEAL, "reveal", sc_reveal, None),
    (13.74, "teaser", sc_teaser, None),
    (17.76, "lagos", sc_lagos, ("LAGOS · NIGERIA", "KINDHEIT")),
    (22.46, "school", sc_school, ("ROTORUA · NEUSEELAND", None)),
    (25.44, "dance", sc_dance, None),
    (26.48, "kick", sc_kick, ("KICKBOXEN", None)),
    (30.54, "pereira_kb", sc_pereira_kb, ("KICKBOXEN", "ALEX PEREIRA")),
    (35.88, "melbourne", sc_melbourne, ("MELBOURNE · 06.10.2019", "UFC 243")),
    (44.7, "like", sc_like, None),
    (48.54, "per_intro", sc_per_intro, ("DU-PERSPEKTIVE", None)),
    (55.46, "msg", sc_msg, ("NEW YORK · 12.11.2022", "UFC 281")),
    (59.08, "miami", sc_miami, ("MIAMI · 08.04.2023", "UFC 287")),
    (75.4, "losses", sc_losses, ("2023 – 2026", None)),
    (77.98, "never", sc_never, ("MIAMI · 08.04.2023", None)),
    (80.42, "end", sc_end, None),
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


RED_WORDS = {"ausgebrochen", "du.", "durchgebraten.", "adesanya,", "stylebender.", "nichts.", "lagos", "nigeria.",
             "neuseeland.", "gemobbt,", "tanzt", "kickboxen", "siege,", "zweimal.", "k.o.,", "pereira.", "melbourne,",
             "zuschauer.", "whittaker,", "k.o.", "champion.", "like", "dran.", "dreimal", "gürtel.", "miami,",
             "käfig.", "fertig.", "hand,", "eine.", "rücken.", "bogen.", "folge.", "miami", "niemand.", "speicher",
             "video", "freund,", "adesanya"}
FIX = {"Whitaker,": "Whittaker,", "KO,": "K.o.,", "KO.": "K.o.", "KO": "K.o.", "ihn": "ihn", "57": "57.000",
       ".000": None, "Ades": "Adesanya", "Sanya": None}


def load_words():
    raw = json.load(open(os.path.join(C.WORK, "words.json")))
    out = []
    for j, w in enumerate(raw):
        s = w["w"]
        if s == "ihn" and j + 1 < len(raw) and raw[j + 1]["w"] == "den":
            s = "ihm"
        elif s in FIX:
            s = FIX[s]
        if s is None:
            out[-1]["t1"] = w["e"]
            continue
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
        elif s == "komplett":
            cam.hit(w["t0"], 1.4)
            cam.pulse(w["t0"], a=0.55, dur=0.7)
        elif s.startswith("durchgebraten"):
            cam.hit(w["t0"], 0.9)
        elif s == "israel":
            cam.hit(w["t0"], 1.0)
        elif w["red"] and w["t0"] > REVEAL:
            cam.punch(w["t0"], 0.035, 0.18)
    for t0, name, fn, hd in SHOTS:
        if t0 > REVEAL + 0.1 and name != "end":
            cam.whip(t0, 70)
            cam.shake(t0, 8, 0.2)
    for t, s in ((11.74, 0.6), (15.96, 0.8), (17.76, 0.7), (21.46, 0.7), (24.56, 1.0), (27.74, 0.7), (29.1, 1.0),
                 (33.3, 1.6), (34.28, 0.6), (35.88, 0.8), (38.02, 0.6), (40.1, 0.6), (42.3, 1.8), (43.5, 1.0),
                 (50.24, 0.6), (50.82, 0.6), (52.16, 0.5), (54.22, 0.6), (56.9, 1.2), (57.9, 0.8), (59.08, 0.8),
                 (63.2, 0.8), (66.86, 1.8), (67.8, 2.0), (68.54, 1.2), (71.7, 1.0), (73.72, 1.0), (78.22, 1.2),
                 (78.7, 0.6)):
        cam.hit(t, s)
    for t in (42.3, 66.86, 67.8):
        cam.pulse(t, a=0.45, dur=0.5)
    cam.zblur(66.4, 66.86, 0.2)
    cam.punch(77.98, 0.12, 0.9)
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
    elif name in ("end", "like"):
        C.captions(img, GROUPS, T, y=1060, size=60)
    else:
        C.captions(img, GROUPS, T)
    warm = 0.6 if name in ("roulette", "reveal", "teaser") else (0.3 if name in ("pereira_kb", "losses") else 1.0)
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
