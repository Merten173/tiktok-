"""Komponiert alle Frames für „UFC Roulette – Jon Jones“ (2,5D-Look, virale Schnitte).

  python compose.py <work> <outframes> [--range a b] [--frames t1,t2,...] [--jobs N]

Gleiche Bausteine wie das Adesanya-Video. Neu: Rochester mit den NFL-Brüdern, Disqualifikation gegen
Hamill, Diebesjagd am Morgen von UFC 128, Daniel Cormier aus der Du-Sicht (Pressekonferenz, Kopfkick,
annulliert), Gane-Aufgabe, gedrehter Kick gegen Miocic und Rücktritt als Champion.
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
TOTAL = 93.0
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
JJ_SKIN = (104, 66, 44)
JJ_BASE = dict(skin=JJ_SKIN, hair="buzz", hair_col=(18, 14, 12), beard="stubble", beard_col=(20, 15, 12),
               height=1.93, build=1.0, mouth="flat", brows="angry", name="jj")
JJ = F.mma(**JJ_BASE, bottom_col=(20, 20, 24), band_col=(240, 240, 240))
JJ_HW = F.mma(**dict(JJ_BASE, name="jj_hw", build=1.18), bottom_col=(20, 20, 24), band_col=GOLD)
JJ_RED = P.spec(**dict(JJ_BASE, name="jj_red", top="tracksuit", top_col=(120, 122, 128), top_col2=(150, 152, 158),
                       bottom="pants", bottom_col=(105, 107, 112), shoes=(30, 30, 32), eyes="red"))
JJ_TEEN = P.spec(**dict(JJ_BASE, name="jj_teen", beard=None, height=1.8, build=0.85, top="hoodie",
                        top_col=(40, 60, 120), bottom="pants", bottom_col=(40, 40, 46), shoes=(240, 240, 240),
                        brows="normal", mouth="flat"))
JJ_RUN = P.spec(**dict(JJ_BASE, name="jj_run", top="tshirt", top_col=(235, 235, 235), sleeve="short",
                       bottom="pants", bottom_col=(30, 30, 36), shoes=(240, 240, 240), mouth="teeth"))
JJ_SUIT = P.spec(**dict(JJ_BASE, name="jj_suit", top="suit", top_col=(45, 55, 95), bottom="pants",
                        bottom_col=(45, 55, 95), shoes=(15, 15, 15), mouth="smile", brows="normal"))
JJ_SHIRT = P.spec(**dict(JJ_BASE, name="jj_shirt", top="tshirt", top_col=(20, 20, 22), sleeve="short",
                         bottom="pants", bottom_col=(40, 50, 80), shoes=(240, 240, 240)))
BRO = [P.spec(skin=JJ_SKIN, hair="buzz", hair_col=(18, 14, 12), beard=bd, height=1.98, build=1.3, top="tshirt",
              top_col=tc, sleeve="short", bottom="pants", bottom_col=(200, 200, 205), shoes=(240, 240, 240),
              mouth="grin", brows="normal", name=f"bro{i}")
       for i, (bd, tc) in enumerate(((None, (10, 30, 90)), ("stubble", (200, 30, 40))))]
HAMILL = F.mma(skin=P.SKIN["light"], hair="buzz", hair_col=(60, 45, 30), beard=None, height=1.85, build=1.15,
               bottom_col=(200, 30, 30), band_col=(240, 240, 240), name="hamill")
SHOGUN = F.mma(skin=P.SKIN["tan"], hair="short", hair_col=(25, 20, 16), beard=None, height=1.85, build=1.05,
               bottom_col=(30, 110, 60), band_col=(250, 210, 40), name="shogun")
THIEF = P.spec(skin=P.SKIN["light"], hair="short", hair_col=(60, 45, 30), height=1.75, build=0.9, top="hoodie",
               top_col=(50, 50, 56), bottom="pants", bottom_col=(30, 30, 34), shoes=(20, 20, 20), mouth="o",
               brows="sad", name="thief")
DC_BASE = dict(skin=P.SKIN["brown"], hair="buzz", hair_col=(16, 12, 10), beard="full", beard_col=(18, 14, 12),
               height=1.8, build=1.32, mouth="flat", brows="angry", name="dc")
DC = F.mma(**DC_BASE, bottom_col=(245, 245, 245), band_col=(200, 30, 30))
DC_SHIRT = P.spec(**dict(DC_BASE, name="dc_shirt", top="tshirt", top_col=(200, 30, 30), sleeve="short",
                         bottom="pants", bottom_col=(30, 30, 34), shoes=(20, 20, 20)))
GANE = F.mma(skin=P.SKIN["brown"], hair="short", hair_col=(18, 14, 12), beard="stubble", height=1.93, build=1.15,
             bottom_col=(30, 60, 170), band_col=(240, 240, 240), name="gane")
STIPE = F.mma(skin=P.SKIN["pale"], hair="buzz", hair_col=(70, 52, 38), beard="stubble", beard_col=(80, 58, 40),
              height=1.93, build=1.15, bottom_col=(30, 40, 110), band_col=(240, 240, 240), name="stipe")

# ------------------------------------------------------------------ Roulette
_order = [0, 3, 6, 2, 8, 10, 5, "JJ", 7, 9, 11, 13, 4, 12]
_figs = F.roulette_fighters()
C.CELLS = [("JONES", None) if o == "JJ" else _figs[o] for o in _order]
C.N = len(C.CELLS)
N = C.N
TARGET = _order.index("JJ")
SPIN_END = 4.4
REVEAL = 6.1
D.N, D.TARGET, D.SPIN_END, D.REVEAL = N, TARGET, SPIN_END, REVEAL


def roulette_pos(T):
    return ease_out(seg(T, 0.0, SPIN_END), 3.2) * (N + TARGET)


D.roulette_pos = roulette_pos


def header(img, sub, chip=None):
    C.pill(img, W / 2, 178, "UFC ROULETTE · JON JONES", 21)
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
def kick_leg(img, where, sp, target, k):
    """Hohes Bein vom Hüftpunkt der Figur zum Ziel; k=0..1 Ausholen."""
    if k <= 0:
        return
    x, y, ppm = where
    h = sp["height"] * ppm
    hx, hy = x, y - h * 0.47
    tx = lerp(hx + 0.15 * h, target[0], k)
    ty = lerp(y - h * 0.05, target[1], k)
    kx, ky = (hx + tx) / 2, min(hy, ty) - h * 0.06
    th = h * 0.09
    d = ImageDraw.Draw(img)
    d.line([(hx, hy), (kx, ky)], fill=P.OUT, width=int(th * 1.35))
    d.line([(hx, hy), (kx, ky)], fill=sp["bottom_col"], width=int(th * 1.1))
    d.line([(kx, ky), (tx, ty)], fill=P.OUT, width=int(th * 1.05))
    d.line([(kx, ky), (tx, ty)], fill=sp["skin"], width=int(th * 0.8))
    r = th * 0.55
    d.ellipse([tx - r * 1.3, ty - r, tx + r * 1.3, ty + r], fill=sp["skin"], outline=P.OUT, width=3)


def football(img, x, y, s, a=0.0):
    lay = Image.new("RGBA", (int(80 * s), int(50 * s)), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.ellipse([2, 2, 78 * s, 48 * s], fill=(130, 70, 30), outline=P.OUT, width=3)
    d.line([(26 * s, 25 * s), (54 * s, 25 * s)], fill=(250, 250, 250), width=max(2, int(3 * s)))
    for k in range(4):
        xx = (31 + k * 6) * s
        d.line([(xx, 20 * s), (xx, 30 * s)], fill=(250, 250, 250), width=max(2, int(2 * s)))
    lay = lay.rotate(a, expand=True, resample=Image.BICUBIC)
    img.alpha_composite(lay, (int(x - lay.width / 2), int(y - lay.height / 2)))


def year(img, s, T, t0, dur=1.3):
    if t0 <= T < t0 + dur:
        M.big_year(img, s, T - t0)


def win_ref(fr, T, t0, winner, loser, wa="Lfar", wb="Rfar"):
    """Ringrichter hebt die Hand des Siegers."""
    k = ease_out(seg(T, t0, t0 + 0.3))
    fr.add(winner, dict(la=(8, -10), ra=(lerp(45, 165, k), 10), mouth="grin", gaze=(0.5, 0), blink=blink(T)),
           fr.anchor(wa, 0.25))
    fr.add(loser, dict(la=(8, -10), ra=(8, -10), mouth="frown", brows="sad", gaze=(-0.5, -0.5), blink=blink(T)),
           fr.anchor(wb, -0.05))
    fr.add(C.REF, dict(la=(8, -10), ra=(lerp(45, 160, k), 0), mouth="flat"), fr.anchor("C2", 0.0), z=0)
    return fr.flush()


# ------------------------------------------------------------------ Szenen
def sc_roulette(T):
    return D.sc_roulette(T)


def sc_reveal(T):
    fr = Frame("cell", zoom=lerp(1.12, 1.26, ease(seg(T, REVEAL, 12.94))), center=(540, 1010))
    pose = dict(la=(25, -152), ra=(25, -152), bob=math.sin(T * 4) * 0.8, blink=False)
    if T > 8.5:
        k = ease_out(seg(T, 8.5, 8.8))
        pose["ra"] = (lerp(25, 120, k), lerp(-152, -100, k))
        pose["mouth"] = "teeth"
    fr.layer("broken")
    fr.add(JJ_RED, pose, "out", tint=(1.0, 0.85, 0.85))
    fr.flush()
    img = fr.img
    C.beams(img, T)
    if T > 8.5:
        stamp(img, "MAXIMAL COOKED", W / 2, 1110, T - 8.5, size=60, angle=-7, dur=1.8)
    d = ImageDraw.Draw(img)
    k = min(1.0, (T - 10.42) / 0.12)
    if k > 0:
        fs_ = 92
        a, b = "JON ", "JONES"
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
    if T >= 11.84:
        fs = font("mont", 30)
        s1, s2 = "„", "BONES“"
        w1, w2 = text_w(d, s1, fs, 8), text_w(d, s2, fs, 8)
        x = W / 2 - (w1 + w2) / 2
        draw_spaced(d, (x, 890), s1, fs, WHITE, 8, 2, (10, 0, 0))
        draw_spaced(d, (x + w1, 890), s2, fs, (255, 190, 60), 8, 2, (10, 0, 0))
    if T < REVEAL + 0.25:
        img = C.glitch(img, 1 - seg(T, REVEAL, REVEAL + 0.25))
        flash(img, 0.55 * (1 - seg(T, REVEAL, REVEAL + 0.25)), (255, 30, 30))
    return img


def sc_teaser(T):
    fr = Frame("cell", zoom=lerp(1.35, 1.6, ease(seg(T, 12.94, 18.0))), center=(540, 1000))
    pose = dict(la=(120, -60), ra=(120, -60), blink=blink(T), mouth="flat", brows="angry", gaze=(0, 0))
    fr.add(JJ_RED, pose, "in", tint=(1.1, 1.05, 1.05))
    fr.flush()
    fr.layer("bars")
    img = fr.img
    flash(img, 0.18, (20, 40, 90))
    round_chip(img, "BLEIB BIS ZUM ENDE", T - 12.94, y=440, dur=1.4, col=WHITE)
    stamp(img, "NIE WIRKLICH GESCHLAGEN", W / 2, 1080, T - 16.22, size=46, angle=-6)
    return img


def sc_rochester(T):
    t0, t1 = 18.0, 24.3
    k = seg(T, t0, t1)
    fr = Frame("rochester", zoom=lerp(1.05, 1.15, ease(k)), center=(540, 1120))
    bros = T >= 19.74
    alone = T >= 22.16
    fr.add(JJ_TEEN, dict(blink=blink(T), gaze=(0, 0) if not bros or alone else (1, -0.3),
                         la=(10, -30), ra=(10, -30), mouth="flat" if alone else "smile",
                         brows="angry" if alone else "normal"), fr.anchor("C", 0.0 if not bros else -0.15), scale=0.9)
    if bros and not alone:
        q = ease_out(seg(T, 19.74, 20.1))
        for i, (sp, side) in enumerate(zip(BRO, (-1, 1))):
            fr.add(sp, dict(la=(150, 10) if side > 0 else (20, -20), ra=(150, 10) if side < 0 else (20, -20),
                            mouth="grin", blink=blink(T, i * 2), gaze=(-side, 0)),
                   fr.anchor("C", side * lerp(1.8, 0.92, q), 0.1), scale=1.0)
    hands = fr.flush(tint=(0.95, 0.98, 1.05))
    img = fr.img
    if bros and not alone:
        for nm in ("bro0", "bro1"):
            hd = hands.get(nm, {})
            for side in ("L", "R"):
                if side in hd and hd[side][1] < fr.anchor("C")[1] - 200:
                    hx, hy = hd[side]
                    football(img, hx, hy - 20, 1.1, 30 + math.sin(T * 4) * 10)
                    break
    if T < 19.6:
        stamp(img, "ROCHESTER", W / 2, 620, T - t0, size=86, angle=-5, col=WHITE, dur=1.6)
    if bros and not alone:
        round_chip(img, "2 BRÜDER", T - 19.74, y=440, dur=1.4, col=WHITE)
        if T >= 21.2:
            stamp(img, "NFL", W / 2, 620, T - 21.2, size=110, angle=-6, col=(60, 140, 255), dur=0.95)
    if alone:
        round_chip(img, "UND JON?", T - 22.16, y=440, dur=0.9, col=YEL)
        if T >= 23.1:
            stamp(img, "DER KÄFIG", W / 2, 1080, T - 23.1, size=72, angle=-6, col=RED)
    return img


def sc_hamill(T):
    t0, t1 = 24.3, 32.5
    fr = C_ring("oct_vegas_r", T, t0, t1, 1.1, 1.24, shake=shake_at(T, [27.26], 14))
    if T < 30.44:
        # Jones kniet über dem Gegner und schlägt Ellbogen von oben nach unten
        e = (T * 2.6) % 1.0
        k = math.sin(e * math.pi)
        ham = dict(sit=True, head_dy=-2, mouth="o", brows="sad", la=(60, -110), ra=(60, -110), blink=blink(T))
        fr.add(HAMILL, ham, fr.anchor("Rfar", 0.3, C.KNEE), shadow=False)
        el = (lerp(80, 175, k), lerp(-150, -170, k))
        stop = T >= 27.26
        fr.add(JJ, dict(la=(30, -60), ra=el if not stop else (20, -20), mouth="teeth", gaze=(1, 0.6),
                        blink=blink(T), brows="angry" if not stop else "sad"), fr.anchor("Lfar", 0.0))
        ref_x = 0.4 if not stop else 0.1
        fr.add(C.REF, dict(la=(8, -10), ra=(lerp(8, 100, ease_out(seg(T, 27.26, 27.5))), 0) if stop else (8, -10),
                           mouth="open" if stop else "flat"), fr.anchor("C2", ref_x, 0.0), z=0)
        fr.flush()
    else:
        win_ref(fr, T, 30.44, HAMILL, JJ, wa="Rfar", wb="Lfar")
    img = fr.img
    phone_lights(img, T, 230, 600, 150, 151)
    year(img, "2009", T, t0, 1.4)
    if T >= 25.78 and T < 27.26:
        round_chip(img, "EINZIGE NIEDERLAGE", T - 25.78, y=440, dur=2.2, col=WHITE)
    if T >= 27.26:
        stamp(img, "DISQUALIFIKATION", W / 2, 620, T - 27.26, size=62, angle=-6, dur=1.8)
    if T >= 28.76 and T < 30.44:
        round_chip(img, "VERBOTENE ELLBOGEN", T - 28.76, y=440, dur=1.6, col=YEL)
    if T >= 30.44:
        round_chip(img, "ER WAR DABEI ZU GEWINNEN", T - 30.44, y=440, dur=2.0, col=WHITE)
    return img


def sc_thief(T):
    t0, t1 = 32.5, 37.3
    k = seg(T, t0, t1)
    fr = Frame("watford", zoom=1.4, center=(lerp(480, 600, k), 1250))
    walk = T * 3.2
    thx = lerp(-0.6, 1.5, k)
    jjx = lerp(-1.3, 0.9, seg(T, t0, t1) ** 0.9)
    if T >= 35.86:
        thx = lerp(thx, jjx + 0.55, ease_out(seg(T, 35.86, 36.3)))
    fr.add(THIEF, dict(walk=walk * 1.1, gaze=(-1, 0), blink=False, mouth="o", la=(60, 60), ra=(40, -40)),
           fr.anchor("C", thx), scale=0.75)
    jp = dict(walk=walk, gaze=(1, 0), mouth="teeth", brows="angry", blink=blink(T))
    if T >= 35.86:
        jp.update(la=(100, 10), ra=(100, 10), walk=0)
    fr.add(JJ_RUN, jp, fr.anchor("C", jjx), scale=0.75)
    fr.flush(tint=(1.06, 1.0, 0.9))
    img = fr.img
    if T < 34.0:
        flash(img, 0.25 * (1 - seg(T, 32.5, 34.0)), (255, 240, 200))
    year(img, "2011", T, t0, 1.3)
    if T >= 33.82:
        round_chip(img, "AM MORGEN VOR DEM TITELKAMPF", T - 33.82, y=440, dur=2.0, col=WHITE)
    if T >= 35.86:
        stamp(img, "DIEB GESCHNAPPT", W / 2, 620, T - 35.86, size=62, angle=-6, col=YEL)
    return img


def sc_shogun(T):
    t0, t1 = 37.3, 43.96
    ko = 38.6
    fr = C_ring("oct_newark", T, t0, t1, 1.12, 1.26, shake=shake_at(T, [ko], 18))
    if T < 41.3:
        down = T >= ko + 0.3
        fight(fr, T, JJ, SHOGUN, hits_a=[37.9, 38.3, ko - 0.12], hits_b=[37.6], ref=True,
              extra_b=dict(blink=True, mouth="o", brows="sad") if T > ko else None, extra_a=dict(mouth="teeth"),
              down_b=down)
    else:
        k = ease_out(seg(T, 41.3, 41.6))
        fr.add(JJ, dict(la=(lerp(25, 155, k), 20), ra=(lerp(25, 155, k), 20), props=("beltup",), mouth="teeth",
                        blink=blink(T)), "C2")
        fr.add(SHOGUN, dict(sit=True, head_dy=-2, mouth="frown", brows="sad", la=(18, -45), ra=(18, -45)),
               fr.anchor("Rfar", 0.1, C.KNEE), shadow=False)
        fr.flush()
    img = fr.img
    phone_lights(img, T, 230, 600, 230, 153, burst=1.0 if T > 41.3 else 0.0)
    camera_flashes(img, T, 120, 520, 22 if T > 41.3 else 6, 69)
    name_plate(img, "SHOGUN", "RUA", T - 37.4, dur=1.0, size=64)
    if ko <= T < ko + 0.1:
        img = impact_frame(img, 1 - (T - ko) / 0.1)
    if T >= 38.9 and T < 39.76:
        stamp(img, "T.K.O.", W / 2, 620, T - 38.9, size=100, angle=-7, dur=0.85)
    if T >= 39.76:
        n = min(23, int(seg(T, 39.76, 40.5) * 23) + 1)
        C.counter(img, "JAHRE ALT", n, T - 39.76, y0=330, col=GOLD)
    if T >= 41.44:
        confetti(img, T, 41.3, gold=True, n=90)
        stamp(img, "JÜNGSTER CHAMPION", W / 2, 1080, T - 41.44, size=54, angle=-6, col=GOLD)
    return img


def sc_like(T):
    ax, ay, ppm = plate("oct_newark").anc["C2"]
    fr = Frame("oct_newark", zoom=lerp(1.3, 1.4, seg(T, 43.96, 47.42)), center=(ax, ay - 1.2 * ppm))
    fr.add(JJ, dict(la=(150, 15), ra=(150, 15), props=("beltup",), mouth="teeth", blink=blink(T)), "C2")
    fr.flush()
    img = fr.img
    confetti(img, T, 43.0, gold=True, n=60)
    if T < 46.1:
        round_chip(img, "WER SCHLÄGT IHN?", T - 43.96, y=330, dur=2.0, col=WHITE)
    FM.cta_like(img, T - 46.18, cy=620)
    return img


def sc_presser(T):
    t0, t1 = 47.42, 55.7
    brawl = T >= 53.82
    sh = (math.sin(T * 47) * 16, math.cos(T * 39) * 8) if brawl else (0, 0)
    fr = Frame("presser", zoom=lerp(1.15, 1.28, ease(seg(T, t0, t1))), center=(540, 1080), shake=sh)
    jj_in = T >= 51.4
    if not brawl:
        dx_dc = lerp(0.0, -0.45, ease(seg(T, 51.2, 51.7)))
        fr.add(DC_SHIRT, dict(la=(10, -30), ra=(10, -30), mouth="flat", brows="angry", blink=blink(T),
                              gaze=(1 if jj_in else 0, 0)), fr.anchor("C", dx_dc))
        if jj_in:
            q = ease_out(seg(T, 51.4, 51.8))
            fr.add(JJ_SHIRT, dict(la=(10, -30), ra=(10, -30), mouth="grin" if T < 52.9 else "teeth", blink=blink(T),
                                  gaze=(-1, 0)), fr.anchor("C", lerp(1.8, 0.45, q)))
    else:
        hits = [53.9, 54.15, 54.4, 54.7, 55.0, 55.3]
        fr.add(DC_SHIRT, dict(C.punch_pose(guard(T), "R", C.punch_k(T, hits[::2])), mouth="teeth", gaze=(1, 0)),
               fr.anchor("C", -0.3 + math.sin(T * 9) * 0.05), rot=math.sin(T * 11) * 5)
        fr.add(JJ_SHIRT, dict(C.punch_pose(guard(T, 1.7), "L", C.punch_k(T, hits[1::2])), mouth="teeth",
                              gaze=(-1, 0)), fr.anchor("C", 0.3 - math.sin(T * 9) * 0.05), rot=-math.sin(T * 13) * 6)
    fr.flush()
    img = fr.img
    if brawl:
        camera_flashes(img, T, 120, 900, 40, 71)
    if T < 49.3:
        round_chip(img, "UND JETZT BIST DU DRAN", T - 47.42, y=440, dur=1.8, col=WHITE)
    elif T < 51.4:
        round_chip(img, "DAS BIST DU", T - 49.3, y=440, dur=2.0, col=YEL)
    name_plate(img, "DANIEL", "CORMIER", T - 49.96, dur=1.4, size=60)
    if T >= 52.08 and not brawl:
        stamp(img, "IHR HASST EUCH", W / 2, 620, T - 52.08, size=66, angle=-6, dur=1.6)
    if brawl:
        stamp(img, "SCHLÄGEREI", W / 2, 620, T - 53.82, size=86, angle=-7)
    if T < 47.52:
        flash(img, 1 - seg(T, 47.42, 47.52))
    return img


def sc_ufc182(T):
    t0, t1 = 55.7, 59.08
    fr = C_ring("oct_vegas_r", T, t0, t1, 1.12, 1.22)
    if T < 57.6:
        fight(fr, T, JJ, DC, hits_a=[56.2, 56.9, 57.3], hits_b=[56.5, 57.0], ref=True)
    else:
        win_ref(fr, T, 57.6, JJ, DC)
    img = fr.img
    phone_lights(img, T, 230, 600, 200, 155)
    year(img, "2015", T, t0, 1.3)
    if T >= 57.16:
        round_chip(img, "DU VERLIERST NACH PUNKTEN", T - 57.16, y=440, dur=1.9, col=WHITE)
    return img


def sc_ufc214(T):
    t0, t1 = 59.08, 65.64
    kick, fall = 62.6, 63.95
    fr = C_ring("oct_anaheim", T, t0, t1, 1.12, 1.3, shake=shake_at(T, [kick, fall], 24))
    slow = 62.1 < T < 63.0
    if T < 64.7:
        rot_b = fall_angle(T, fall, side=-1, max_a=86, dur=0.45) if T >= fall else (math.sin(T * 9) * 6 if T > kick else 0)
        ex_b = dict(blink=True, mouth="o", brows="sad") if T > kick else None
        fight(fr, T, JJ, DC, hits_a=[60.8, 61.5], hits_b=[60.3, 61.2], rot_b=rot_b, extra_a=dict(mouth="teeth"),
              extra_b=ex_b, ref=True,
              ref_pose=dict(la=(90 + math.sin(T * 10) * 40, 0), ra=(90 - math.sin(T * 10) * 40, 0), mouth="open")
              if T > fall + 0.4 else None, ref_where=fr.anchor("C2", 0.4) if T > fall + 0.4 else "ref2")
    else:
        k = ease_out(seg(T, 64.7, 65.0))
        fr.add(JJ, dict(la=(lerp(25, 155, k), 20), ra=(lerp(25, 155, k), 20), props=("beltup",), mouth="teeth",
                        blink=blink(T)), fr.anchor("Lfar", 0.1))
        fr.add(DC, dict(blink=True, mouth="o", brows="sad"), fr.anchor("Rfar", 0.55, -0.05), rot=86, shadow=False,
               scale=0.8)
        fr.flush()
    img = fr.img
    kq = seg(T, kick - 0.25, kick) if T < kick + 0.35 else 1 - seg(T, kick + 0.35, kick + 0.6)
    if kq > 0 and T < 64.7:
        wa, wb = fr.anchor("Lfar"), fr.anchor("Rfar")
        head = (wb[0] - 0.05 * wb[2], wb[1] - DC["height"] * wb[2] * 0.9)
        kick_leg(img, wa, JJ, head, ease_out(kq))
    phone_lights(img, T, 230, 600, 230 if T < fall else 300, 157, burst=1.0 if T > fall else 0.0)
    camera_flashes(img, T, 120, 520, 26 if T > fall else 6, 73)
    year(img, "2017", T, t0, 1.2)
    if T >= 60.4 and T < 61.38:
        round_chip(img, "RÜCKKAMPF", T - 60.4, y=440, dur=1.0, col=WHITE)
    if T >= 61.38 and T < 62.6:
        round_chip(img, "RUNDE 3", T - 61.38, y=440, dur=1.2)
    if slow:
        speedlines(img, T, 0.5)
    if kick <= T < kick + 0.1:
        img = impact_frame(img, 1 - (T - kick) / 0.1)
    stamp(img, "KOPFKICK", W / 2, 1080, T - kick, size=96, angle=-7, dur=1.2)
    if T >= 64.48:
        stamp(img, "K.O.", W / 2, 620, T - 64.48, size=110, angle=-7, dur=1.1)
    return img


def sc_nc(T):
    t0, t1 = 65.64, 70.46
    fr = C_ring("oct_anaheim", T, t0, t1, 1.2, 1.32)
    fr.add(JJ, dict(la=(155, 20), ra=(155, 20), props=("beltup",), mouth="teeth", blink=blink(T)), fr.anchor("Lfar", 0.1))
    fr.add(DC, dict(blink=True, mouth="o", brows="sad"), fr.anchor("Rfar", 0.55, -0.05), rot=86, shadow=False,
           scale=0.8)
    fr.flush()
    img = C.gray(fr.img, (1.0, 0.97, 0.92))
    if T >= 66.72:
        stamp(img, "ANNULLIERT", W / 2, 1080, T - 66.72, size=90, angle=-8, col=RED)
    if T >= 67.68:
        round_chip(img, "ABER JEDER HAT ES GESEHEN", T - 67.68, y=440, dur=2.6, col=WHITE)
    if T < t0 + 0.12:
        flash(img, 1 - seg(T, t0, t0 + 0.12))
    return img


def sc_gane(T):
    t0, t1 = 70.46, 76.12
    tap = 75.0
    fr = C_ring("oct_vegas_g", T, t0, t1, 1.12, 1.26, shake=shake_at(T, [74.1], 12))
    if T < 74.1:
        fight(fr, T, JJ_HW, GANE, hits_a=[73.0, 73.6], hits_b=[72.6], ref=True, extra_a=dict(mouth="teeth"))
    else:
        tapping = tap <= T
        gp = dict(blink=blink(T), mouth="o", brows="sad", gaze=(0, 1), la=(8, -10),
                  ra=((100 + 50 * math.sin(T * 30)) if tapping else 40, 0))
        fr.add(GANE, gp, fr.anchor("C2", 0.75), rot=88, shadow=False)
        fr.add(JJ_HW, dict(sit=True, head_dy=-1, la=(60, -90), ra=(60, -90), mouth="teeth", brows="angry",
                           gaze=(0.6, -1), blink=blink(T, 2), bob=math.sin(T * 9) * 0.8),
               fr.anchor("C2", -0.25, C.KNEE * 0.6))
        fr.add(C.REF, dict(gaze=(1, 0.5), la=(90, 0) if T > tap + 0.3 else (8, -10), ra=(8, -10),
                           mouth="open" if T > tap + 0.3 else "flat"), fr.anchor("Rfar", 0.3), z=0)
        fr.flush()
    img = fr.img
    phone_lights(img, T, 230, 600, 240, 159, burst=1.0 if T > tap else 0.0)
    year(img, "2023", T, t0, 1.3)
    if T >= 71.96 and T < 72.96:
        round_chip(img, "SCHWERGEWICHT", T - 71.96, y=440, dur=1.0, col=YEL)
    name_plate(img, "CIRYL", "GANE", T - 72.96, dur=1.0, size=64)
    if T >= 74.0:
        M.clock(img, "2:04", min(T - 74.0, 0.3), y=300, col=RED)
    if T >= 75.2:
        stamp(img, "AUFGABE", W / 2, 1080, T - 75.2, size=96, angle=-7, col=GOLD)
    return img


def sc_stipe(T):
    t0, t1 = 76.12, 83.68
    kick, fold = 81.4, 81.6
    fr = C_ring("oct_msg", T, t0, t1, 1.12, 1.3, shake=shake_at(T, [kick, 82.7], 24))
    slow = 80.9 < T < 81.7
    spin = seg(T, 80.9, 81.25)
    if T < 83.0:
        down = T >= fold
        rot_a = (math.sin(spin * math.pi) * 25) if 0 < spin < 1 else 0
        fight(fr, T, JJ_HW, STIPE, hits_a=[78.6, 79.9], hits_b=[78.2, 79.4, 80.2], rot_a=rot_a, ref=True,
              extra_a=dict(mouth="teeth", gaze=(-1, 0) if 0.2 < spin < 0.8 else (1, 0)),
              extra_b=dict(blink=True, mouth="o", brows="sad") if T > kick else None, down_b=down)
    else:
        k = ease_out(seg(T, 83.0, 83.3))
        fr.add(JJ_HW, dict(la=(lerp(25, 155, k), 20), ra=(lerp(25, 155, k), 20), props=("beltup",), mouth="teeth",
                           blink=blink(T)), "C2")
        fr.add(STIPE, dict(sit=True, head_dy=-2, mouth="frown", brows="sad", la=(18, -45), ra=(18, -45)),
               fr.anchor("Rfar", 0.1, C.KNEE), shadow=False)
        fr.flush()
    img = fr.img
    kq = seg(T, kick - 0.2, kick) if T < kick + 0.3 else 1 - seg(T, kick + 0.3, kick + 0.5)
    if kq > 0 and T < 83.0:
        wa, wb = fr.anchor("Lfar"), fr.anchor("Rfar")
        body = (wb[0] - 0.12 * wb[2], wb[1] - STIPE["height"] * wb[2] * 0.55)
        kick_leg(img, wa, JJ_HW, body, ease_out(kq))
    phone_lights(img, T, 230, 600, 260 if T < kick else 330, 161, burst=1.0 if T > kick else 0.0)
    camera_flashes(img, T, 120, 520, 28 if T > 82.7 else 8, 75)
    year(img, "2024", T, t0, 1.6)
    if T >= 77.84 and T < 79.34:
        round_chip(img, "MADISON SQUARE GARDEN", T - 77.84, y=440, dur=1.5, col=WHITE)
    name_plate(img, "STIPE", "MIOCIC", T - 79.34, dur=1.0, size=64)
    if slow:
        speedlines(img, T, 0.5)
    if kick <= T < kick + 0.1:
        img = impact_frame(img, 1 - (T - kick) / 0.1)
    stamp(img, "GEDREHTER KICK", W / 2, 1080, T - kick, size=74, angle=-7, dur=1.2)
    if T >= 82.7:
        stamp(img, "K.O.", W / 2, 620, T - 82.7, size=110, angle=-7, dur=0.95)
    if T >= 83.0:
        confetti(img, T, 83.0, gold=True, n=90)
    return img


def sc_retire(T):
    t0, t1 = 83.68, 87.4
    fr = Frame("spot", zoom=lerp(1.22, 1.32, ease(seg(T, t0, t1))), center=(540, 1060))
    k = ease_out(seg(T, 85.44, 85.8))
    if T < 86.32:
        pose = dict(la=(lerp(150, 20, k), 15), ra=(lerp(150, 20, k), 15), props=("beltup",) if k < 0.5 else (),
                    mouth="smile", brows="normal", blink=blink(T), gaze=(0, 0))
    else:
        pose = dict(la=(10, -20), ra=(150, 10), mouth="smile", brows="normal", blink=blink(T), gaze=(1, 0))
    fr.add(JJ_SUIT, pose, fr.anchor("C"))
    fr.flush(tint=(1.25, 1.2, 1.15))
    img = fr.img
    if k >= 0.5:
        x, y, ppm = fr.anchor("C", 0.55)
        d = ImageDraw.Draw(img)
        bw = 0.6 * ppm
        d.rounded_rectangle([x - bw / 2, y - 0.07 * ppm, x + bw / 2, y], radius=8, fill=(30, 26, 20), outline=P.OUT,
                            width=3)
        d.ellipse([x - 0.12 * ppm, y - 0.13 * ppm, x + 0.12 * ppm, y + 0.03 * ppm], fill=(230, 180, 60),
                  outline=P.OUT, width=3)
        glow_spot(img, x, y - 0.05 * ppm, 0.4 * ppm, (255, 210, 120), 0.35)
    year(img, "2025", T, t0, 1.6)
    if T >= 85.44:
        stamp(img, "RÜCKTRITT", W / 2, 1080, T - 85.44, size=96, angle=-6, col=WHITE, dur=0.86)
    if T >= 86.32:
        stamp(img, "ALS CHAMPION", W / 2, 1080, T - 86.32, size=66, angle=-6, col=GOLD)
        confetti(img, T, 86.32, gold=True, n=50)
    return img


def sc_end(T):
    t0 = 87.4
    pos = N * 2 + TARGET - 6 + ease_out(seg(T, t0, t0 + 2.7), 2.5) * 6
    img = C.roulette_strip(T, pos)
    C.beams(img, T)
    M.title(img)
    flash(img, 0.45, (0, 0, 0))
    D.cta_end(img, T, t0, 88.92)
    if T < t0 + 0.1:
        flash(img, 1 - seg(T, t0, t0 + 0.1))
    if T > TOTAL - 0.4:
        flash(img, seg(T, TOTAL - 0.4, TOTAL), (0, 0, 0))
    return img


SHOTS = [
    (0.0, "roulette", sc_roulette, None),
    (REVEAL, "reveal", sc_reveal, None),
    (12.94, "teaser", sc_teaser, None),
    (18.0, "rochester", sc_rochester, ("ROCHESTER · NEW YORK", "KINDHEIT")),
    (24.3, "hamill", sc_hamill, ("LAS VEGAS · 05.12.2009", "TUF 10 FINALE")),
    (32.5, "thief", sc_thief, ("NEW JERSEY · 19.03.2011", "MORGENS")),
    (37.3, "shogun", sc_shogun, ("NEWARK · 19.03.2011", "UFC 128")),
    (43.96, "like", sc_like, None),
    (47.42, "presser", sc_presser, ("DU-PERSPEKTIVE", None)),
    (55.7, "ufc182", sc_ufc182, ("LAS VEGAS · 03.01.2015", "UFC 182")),
    (59.08, "ufc214", sc_ufc214, ("ANAHEIM · 29.07.2017", "UFC 214")),
    (65.64, "nc", sc_nc, ("ANAHEIM · 29.07.2017", "NO CONTEST")),
    (70.46, "gane", sc_gane, ("LAS VEGAS · 04.03.2023", "UFC 285")),
    (76.12, "stipe", sc_stipe, ("NEW YORK · 16.11.2024", "UFC 309")),
    (83.68, "retire", sc_retire, ("JUNI 2025", None)),
    (87.4, "end", sc_end, None),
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


RED_WORDS = {"ausgebrochen.", "du.", "cooked.", "jones.", "bones.", "geschlagen.", "rochester,", "nfl.", "käfig.",
             "niederlage,", "disqualifikation", "ellbogen.", "gewinnen.", "dieb", "rua.", "jüngster", "champion",
             "like", "dran.", "cormier.", "euch.", "bühne.", "punkten.", "rückkampf.", "kopf.", "k.o.",
             "annulliert.", "gesehen,", "schwergewicht.", "gane.", "aufgabe.", "garden.", "miocic.", "körper.",
             "rücktritt.", "champion.", "speicher", "video.", "freund,", "jones"}
FIX = {"guckt.": "cooked.", "John": "Jon", "Elbogen.": "Ellbogen.", "KO.": "K.o.", "Siril": "Ciryl",
       "Ghan.": "Gane.", "Steve": "Stipe", "Miochic.": "Miocic.", "annuliert.": "annulliert.", "fällst": "fällst."}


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
        elif s.startswith("cooked"):
            cam.hit(w["t0"], 0.9)
        elif s == "jon" and w["t0"] < 12:
            cam.hit(w["t0"], 1.0)
        elif w["red"] and w["t0"] > REVEAL:
            cam.punch(w["t0"], 0.035, 0.18)
    for t0, name, fn, hd in SHOTS:
        if t0 > REVEAL + 0.1 and name not in ("end", "nc"):
            cam.whip(t0, 70)
            cam.shake(t0, 8, 0.2)
    for t, s in ((11.84, 0.6), (16.22, 0.8), (18.0, 0.7), (21.2, 0.9), (23.1, 0.8), (27.26, 1.2), (35.86, 0.9),
                 (38.6, 1.4), (41.44, 1.0), (49.96, 0.6), (52.08, 0.7), (53.82, 1.4), (57.6, 0.6), (62.6, 2.0),
                 (63.95, 1.2), (64.48, 1.2), (66.72, 1.2), (72.96, 0.6), (74.1, 0.8), (75.2, 1.2), (79.34, 0.6),
                 (81.4, 2.0), (82.7, 1.2), (85.44, 1.0), (86.32, 0.9)):
        cam.hit(t, s)
    for t in (38.6, 62.6, 81.4):
        cam.pulse(t, a=0.45, dur=0.5)
    cam.zblur(62.1, 62.6, 0.2)
    cam.zblur(80.9, 81.4, 0.2)
    cam.punch(65.64, 0.12, 0.9)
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
    warm = 0.6 if name in ("roulette", "reveal", "teaser") else (0.3 if name in ("nc", "rochester") else 1.0)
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
